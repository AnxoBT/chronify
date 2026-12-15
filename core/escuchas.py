"""Historial de escuchas de Spotify («Historial de reproducción ampliado», gratis: Cuenta → Privacidad → Descargar
tus datos). Hasta ahora Chronify solo sabía lo que hay en tus listas; con esto sabe lo que escuchas.

Formatos que se aceptan (por el selector «Importar zip…» o dejándolos en las carpetas de Exportify del PC):
- El zip (`my_spotify_data.zip` o con otro nombre) con `Spotify Extended Streaming History/
  Streaming_History_Audio_<años>_<n>.json` (los `Streaming_History_Video_*` se ignoran) o el antiguo `endsong_<n>.json`.
  Cada archivo es una lista de objetos con `ts` (fin de la reproducción, ISO UTC), `ms_played`,
  `master_metadata_*`, `spotify_track_uri`, `episode_*`, `audiobook_*`, `reason_start/end`, `skipped`, `shuffle`,
  `platform`, `conn_country`, `offline`…
- Los JSON sueltos o la carpeta descomprimida.
- El historial «normal» de un año (`StreamingHistory_music_N.json`, `StreamingHistory_podcast_N.json` o el viejo
  `StreamingHistoryN.json`: `endTime` "2024-01-01 12:34" UTC, `artistName`, `trackName`, `msPlayed`): modo reducido,
  sin ids, saltos ni plataformas. Si luego llega el ampliado, lo reducido de esas fechas se descarta.

Privacidad: solo se guarda lo que hace falta para las estadísticas (hora, ms escuchados, id/nombre de canción, artista
y disco, motivo de inicio/fin, saltada, aleatorio, sin conexión, plataforma genérica —móvil/PC/web/otro— y país de
conexión). Se descartan la IP, el user agent, el modo incógnito, la hora sin conexión y el dispositivo concreto.
Nunca se guarda el zip original. Todo va en `cache/escuchas.json.gz` (local, en la copia y en la sincronización).

Formato guardado (compacto, por columnas y con gzip): textos repetidos (canciones, motivos, plataformas, países) en
tablas, y las filas como columnas de números ordenadas por hora (la hora como diferencia con la anterior).
"""
import base64
import gzip
import hashlib
import io
import json
import os
import re
import threading
import time
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from core import config

ARCHIVO = "escuchas.json.gz"
FUENTES = "escuchas_fuentes.json"  # archivos ya importados de las carpetas del PC (ruta → tamaño y fecha)
FORMATO = 1
MIN_REPRODUCCION = 30_000  # ms: a partir de aquí cuenta como reproducción (lo mismo que usa Spotify)
MAX_TEXTO = 200

# flags de cada fila
SALTADA, NO_SALTADA, ALEATORIO, SIN_CONEXION, REDUCIDO = 1, 2, 4, 8, 16

RE_AMPLIADO = re.compile(r"^(Streaming_History_Audio_.*|endsong(_\d+)?)\.json$", re.I)
RE_REDUCIDO = re.compile(r"^StreamingHistory(_music|_podcast)?_?\d*\.json$", re.I)
RE_PAIS = re.compile(r"^[A-Z]{2}$")
RE_MOTIVO = re.compile(r"^[a-z_-]{1,24}$")
PLATAFORMAS = ("movil", "pc", "web", "otro")
# Del paquete «Datos de la cuenta» solo se abren estos archivos (nunca Userdata, Identity, Payments, Inferences…)
CUENTA = {"yourlibrary.json": "biblioteca", "marquee.json": "marquee", "searchqueries.json": "busquedas"}
EXTRAS = tuple(CUENTA.values())
TECNICO = "technical log"  # «Spotify Technical Log Information»: IPs, dispositivos, ubicaciones → no se abre

_LOCK = threading.RLock()
_MEM = {"firma": None, "h": None}


# ---------- modelo en memoria ----------

class Historial:
    """pistas: [clave, nombre, artista, disco, tipo] (tipo m = música, p = podcast, a = audiolibro);
    textos: motivos, plataformas y países; filas: (ts UTC, ms, pista, motivo inicio, motivo fin, flags, plataforma,
    país) con los índices de las tablas."""

    def __init__(self):
        self.pistas, self.idx = [], {}
        self.textos, self.tidx = [""], {"": 0}
        self.filas = []
        # del paquete «Datos de la cuenta»: biblioteca, Marquee y búsquedas. {clave: {"t": importado, ...}}
        self.extra = {}
        self._local = self._huella = None

    def pista(self, clave, nombre, artista, disco, tipo):
        i = self.idx.get(clave)
        if i is None:
            i = self.idx[clave] = len(self.pistas)
            self.pistas.append([clave, nombre[:MAX_TEXTO], artista[:MAX_TEXTO], disco[:MAX_TEXTO], tipo])
        return i

    def texto(self, t):
        i = self.tidx.get(t)
        if i is None:
            i = self.tidx[t] = len(self.textos)
            self.textos.append(t)
        return i

    def unir_extra(self, otro):
        """Biblioteca, Marquee y búsquedas: de cada una se queda la importada más recientemente. True si cambia algo."""
        cambia = False
        for k, v in otro.extra.items():
            if k in EXTRAS and isinstance(v, dict) and v.get("t", 0) > self.extra.get(k, {}).get("t", 0):
                self.extra[k] = v
                cambia = True
        if cambia:
            self._huella = None
        return cambia

    def unir(self, otro):
        """Añade las filas de otro historial sin duplicar (misma hora y misma canción). Devuelve cuántas son nuevas."""
        vistas = {(f[0], f[2]) for f in self.filas}
        nuevas = 0
        for f in otro.filas:
            p = self.pista(*otro.pistas[f[2]])
            if (f[0], p) in vistas:
                continue
            vistas.add((f[0], p))
            self.filas.append((f[0], f[1], p, self.texto(otro.textos[f[3]]), self.texto(otro.textos[f[4]]), f[5],
                               self.texto(otro.textos[f[6]]), self.texto(otro.textos[f[7]])))
            nuevas += 1
        if nuevas:
            antes = len(self.filas)
            self._canonizar()
            self._quitar_reducidas()
            nuevas -= antes - len(self.filas)
            self.filas.sort()
            self._local = self._huella = None
        return nuevas

    def _canonizar(self):
        """Filas sin id (historial de un año) de una canción que sí tiene id en el ampliado → esa canción (para que no
        salga dos veces en los rankings)."""
        con_id = {}
        for i, x in enumerate(self.pistas):
            if x[0].startswith("t:"):
                con_id.setdefault(f"n:{_k(x[2])}|{_k(x[1])}", i)
        mapa = {i: con_id[x[0]] for i, x in enumerate(self.pistas) if x[0] in con_id}
        if mapa:
            self.filas = [f if f[2] not in mapa else (f[0], f[1], mapa[f[2]], *f[3:]) for f in self.filas]
            vistas, filas = set(), []
            for f in self.filas:
                if (f[0], f[2]) not in vistas:
                    vistas.add((f[0], f[2]))
                    filas.append(f)
            self.filas = filas

    def _quitar_reducidas(self):
        """El historial de un año (sin segundos ni ids) solapa con el ampliado: en sus fechas manda el ampliado."""
        amp = [f[0] for f in self.filas if not f[5] & REDUCIDO]
        if amp and len(amp) < len(self.filas):
            desde, hasta = min(amp) - 60, max(amp) + 60
            self.filas = [f for f in self.filas if not (f[5] & REDUCIDO and desde <= f[0] <= hasta)]

    def local(self):
        """(año, mes, día de la semana 0=lunes, hora, día absoluto) de cada fila en la hora de este dispositivo."""
        if self._local is None:
            out = []
            for f in self.filas:
                t = time.localtime(f[0])
                out.append((t.tm_year, t.tm_mon, t.tm_wday, t.tm_hour, (f[0] + t.tm_gmtoff) // 86400))
            self._local = out
        return self._local

    def huella(self):
        """Resumen de qué filas hay (para no mandar el historial al sincronizar si el otro ya tiene lo mismo)."""
        if self._huella is None:
            h = hashlib.sha1()
            for ts, p in sorted((f[0], self.pistas[f[2]][0]) for f in self.filas):
                h.update(f"{ts}|{p}\n".encode())
            for k in sorted(self.extra):
                h.update(f"{k}|{self.extra[k].get('t')}\n".encode())
            self._huella = f"{len(self.filas)}-{h.hexdigest()[:16]}" if self.filas or self.extra else ""
        return self._huella


def a_dict(h):
    filas, t, prev = sorted(h.filas), [], 0
    for f in filas:
        t.append(f[0] - prev)
        prev = f[0]
    col = lambda k: [f[k] for f in filas]  # noqa: E731
    return {"v": FORMATO, "extra": h.extra, "pistas": h.pistas, "textos": h.textos, "t": t, "ms": col(1), "p": col(2), "ri": col(3),
            "rf": col(4), "f": col(5), "pl": col(6), "pa": col(7)}


def de_dict(d):
    h = Historial()
    if not isinstance(d, dict) or d.get("v") != FORMATO:
        return h
    cols = [d.get(k) or [] for k in ("t", "ms", "p", "ri", "rf", "f", "pl", "pa")]
    n = len(cols[0])
    if any(len(c) != n for c in cols):
        raise ValueError("historial de escuchas dañado")
    for p in d.get("pistas") or []:
        h.pista(*[str(x) for x in p[:5]])
    h.extra = {k: v for k, v in (d.get("extra") or {}).items() if k in EXTRAS and isinstance(v, dict)}
    h.textos = [str(x) for x in d.get("textos") or [""]]
    h.tidx = {x: i for i, x in enumerate(h.textos)}
    ts = 0
    np_, nt = len(h.pistas), len(h.textos)
    for dt, ms, p, ri, rf, f, pl, pa in zip(*cols):
        ts += int(dt)
        if 0 <= p < np_ and all(0 <= x < nt for x in (ri, rf, pl, pa)):
            h.filas.append((ts, int(ms), p, ri, rf, int(f), pl, pa))
    h._canonizar()
    return h


def comprimir(h):
    return gzip.compress(json.dumps(a_dict(h), ensure_ascii=False, separators=(",", ":")).encode(), mtime=0)


def descomprimir(b):
    return de_dict(json.loads(gzip.decompress(b)))


# ---------- guardar y cargar ----------

def _ruta():
    return config.CACHE / ARCHIVO


def cargar():
    """El historial guardado (en memoria mientras el archivo no cambie)."""
    p = _ruta()
    with _LOCK:
        try:
            st = p.stat()
            firma = (str(p), st.st_mtime_ns, st.st_size)
        except OSError:
            firma = (str(p), None, None)
        if _MEM["firma"] != firma:
            try:
                _MEM["h"] = descomprimir(p.read_bytes()) if firma[1] is not None else Historial()
            except (OSError, ValueError, EOFError, gzip.BadGzipFile):
                _MEM["h"] = Historial()
            _MEM["firma"] = firma
        return _MEM["h"]


def guardar(h):
    p = _ruta()
    with _LOCK:
        config.CACHE.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(f"{p.name}.{threading.get_ident()}.tmp")
        tmp.write_bytes(comprimir(h))
        config._reintentar(lambda: tmp.replace(p))
        _MEM["firma"] = None


def hay():
    h = cargar()
    return bool(h.filas or h.extra)


# ---------- leer lo que da Spotify ----------

def _texto(x):
    return " ".join(str(x).split()) if isinstance(x, str) else ""


def _k(x):
    return " ".join(x.casefold().split())


def _id(uri, tipo):
    """Id de un `spotify:<tipo>:<id>` (solo letras y números) o ""."""
    if isinstance(uri, str) and uri.startswith(f"spotify:{tipo}:"):
        x = uri.rsplit(":", 1)[-1]
        return x if x.isalnum() and len(x) <= 40 else ""
    return ""


def plataforma(s):
    """Plataforma genérica: el texto de Spotify lleva modelo y versión del dispositivo, que no se guardan."""
    s = (s or "").casefold() if isinstance(s, str) else ""
    if not s:
        return ""
    if s.startswith("partner") or any(k in s for k in ("cast", "sonos", "tv", "alexa", "echo", "speaker", "car",
                                                        "playstation", "xbox", "watch", "wear")):
        return "otro"
    if any(k in s for k in ("android", "ios", "iphone", "ipad")):
        return "movil"
    if "web" in s:  # el reproductor web dice también el sistema: "web_player windows 10;chrome;desktop"
        return "web"
    if any(k in s for k in ("windows", "os x", "osx", "macos", "mac os", "linux", "desktop")):
        return "pc"
    return "otro"


def _ts_iso(s):
    return int(datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp())


def _ts_reducido(s):
    return int(datetime.strptime(s[:16], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc).timestamp())


def _anadir(h, r):
    """Una fila de Spotify → fila del historial (solo los campos que se guardan). False si no vale."""
    if not isinstance(r, dict):
        return False
    try:
        if "ts" in r:
            ts, ms = _ts_iso(r["ts"]), int(r.get("ms_played") or 0)
            cancion, artista = _texto(r.get("master_metadata_track_name")), _texto(r.get("master_metadata_album_artist_name"))
            episodio, libro = _texto(r.get("episode_name")), _texto(r.get("audiobook_title"))
            if cancion:
                tid = _id(r.get("spotify_track_uri"), "track")
                clave = f"t:{tid}" if tid else f"n:{_k(artista)}|{_k(cancion)}"
                p = h.pista(clave, cancion, artista, _texto(r.get("master_metadata_album_album_name")), "m")
            elif episodio or _id(r.get("spotify_episode_uri"), "episode"):
                eid = _id(r.get("spotify_episode_uri"), "episode")
                serie = _texto(r.get("episode_show_name"))
                p = h.pista(f"e:{eid}" if eid else f"n:{_k(serie)}|{_k(episodio)}", episodio, serie, "", "p")
            elif libro or r.get("audiobook_uri") or r.get("audiobook_chapter_uri"):
                cid = _id(r.get("audiobook_chapter_uri"), "chapter") or _id(r.get("audiobook_uri"), "audiobook")
                capitulo = _texto(r.get("audiobook_chapter_title"))
                p = h.pista(f"b:{cid}" if cid else f"n:{_k(libro)}|{_k(capitulo)}", capitulo or libro, libro, "", "a")
            else:
                return False  # sin canción ni episodio (Spotify deja filas vacías)
            f = (SALTADA if r.get("skipped") is True else NO_SALTADA if r.get("skipped") is False else 0)
            f |= (ALEATORIO if r.get("shuffle") is True else 0) | (SIN_CONEXION if r.get("offline") is True else 0)
            motivo = lambda x: x if isinstance(x, str) and RE_MOTIVO.match(x) else ("otro" if x else "")  # noqa: E731
            pais = r.get("conn_country") if isinstance(r.get("conn_country"), str) and RE_PAIS.match(r["conn_country"]) \
                and r["conn_country"] != "ZZ" else ""
            fila = (ts, ms, p, h.texto(motivo(r.get("reason_start"))), h.texto(motivo(r.get("reason_end"))), f,
                    h.texto(plataforma(r.get("platform"))), h.texto(pais))
        elif "endTime" in r:
            ts, ms = _ts_reducido(r["endTime"]), int(r.get("msPlayed") or 0)
            cancion, artista = _texto(r.get("trackName")), _texto(r.get("artistName"))
            episodio, serie = _texto(r.get("episodeName")), _texto(r.get("podcastName"))
            if cancion:
                p = h.pista(f"n:{_k(artista)}|{_k(cancion)}", cancion, artista, "", "m")
            elif episodio:
                p = h.pista(f"n:{_k(serie)}|{_k(episodio)}", episodio, serie, "", "p")
            else:
                return False
            fila = (ts, ms, p, 0, 0, REDUCIDO, 0, 0)
        else:
            return False
    except (TypeError, ValueError):
        return False
    if ms < 0:
        return False
    h.filas.append(fila)
    return True


def nombre_historial(n):
    """¿Es un archivo de historial por su nombre? (el de vídeo no)."""
    b = Path(n.replace("\\", "/")).name
    return bool(RE_AMPLIADO.match(b) or RE_REDUCIDO.match(b))


def tipo_archivo(n):
    """Qué es un archivo de los paquetes de Spotify: "historial", "biblioteca", "marquee", "busquedas" o None (no se
    abre). Nada del paquete técnico se abre aunque se llame igual."""
    if TECNICO in n.casefold():
        return None
    if nombre_historial(n):
        return "historial"
    return CUENTA.get(Path(n.replace("\\", "/")).name.casefold())


def _paquetes(nombres):
    """Paquetes de Spotify que hay en un zip (por sus carpetas y archivos): ampliado, cuenta y técnico."""
    out = set()
    for n in nombres:
        c = n.casefold()
        if TECNICO in c:
            out.add("tecnico")
        elif "extended streaming history" in c or RE_AMPLIADO.match(Path(n).name):
            out.add("ampliado")
        elif "account data" in c or RE_REDUCIDO.match(Path(n).name) or Path(n).name.casefold() in (
                *CUENTA, "userdata.json", "identity.json", "playlist1.json", "follow.json", "inferences.json"):
            out.add("cuenta")
    return out


def _parece_historial(datos):
    cab = datos[:4000].lstrip(b"\xef\xbb\xbf \t\r\n")
    return cab[:1] == b"[" and any(k in cab for k in (b'"ms_played"', b'"msPlayed"'))


def _abrir_zip(fuente):
    return zipfile.ZipFile(io.BytesIO(fuente) if isinstance(fuente, (bytes, bytearray)) else fuente)


def _es_zip(fuente):
    return zipfile.is_zipfile(io.BytesIO(fuente) if isinstance(fuente, (bytes, bytearray)) else fuente)


def examinar(nombre, fuente):
    """(paquetes, [(nombre, tipo)] a leer) de un zip o JSON (bytes o ruta). Solo nombres: no abre nada."""
    if _es_zip(fuente):
        with _abrir_zip(fuente) as z:
            nombres = z.namelist()
        return _paquetes(nombres), [(n, t) for n in nombres if (t := tipo_archivo(n))]
    if not nombre.lower().endswith(".json"):
        return set(), []
    t = tipo_archivo(nombre)
    if not t and isinstance(fuente, (bytes, bytearray)) and _parece_historial(fuente):
        t = "historial"
    return ({"cuenta"} if t and t != "historial" else set()), ([(nombre, t)] if t else [])


def es_historial(nombre, datos):
    """¿Es algo de los paquetes de datos de Spotify (y no un zip de Exportify)? Se mira el contenido, no el nombre."""
    try:
        paquetes, leer_ = examinar(nombre, datos)
        return bool(paquetes or leer_)
    except (zipfile.BadZipFile, OSError):
        return False


def _cadena(x, n=MAX_TEXTO):
    return _texto(x)[:n]


def _extra(tipo, d, t):
    """Lo que se guarda de la biblioteca, Marquee y las búsquedas (nada más de esos archivos)."""
    if tipo == "biblioteca" and isinstance(d, dict):
        canciones = [[i, _cadena(x.get("track")), _cadena(x.get("artist")), _cadena(x.get("album"))]
                     for x in d.get("tracks") or [] if isinstance(x, dict) and (i := _id(x.get("uri"), "track"))]
        discos = [[_cadena(x.get("album")), _cadena(x.get("artist"))] for x in d.get("albums") or []
                  if isinstance(x, dict) and x.get("album")]
        artistas = [_cadena(x.get("name")) for x in d.get("artists") or [] if isinstance(x, dict) and x.get("name")]
        return {"t": t, "canciones": canciones, "discos": discos, "artistas": artistas}
    if tipo == "marquee" and isinstance(d, list):
        return {"t": t, "artistas": [[_cadena(x.get("artistName")), _cadena(x.get("segment"), 40)] for x in d
                                     if isinstance(x, dict) and x.get("artistName") and x.get("segment")]}
    if tipo == "busquedas" and isinstance(d, list):  # solo el texto buscado, contado (ni hora, ni plataforma, ni qué abriste)
        q = Counter(_k(_cadena(x.get("searchQuery"), 100)) for x in d if isinstance(x, dict) and _texto(x.get("searchQuery")))
        return {"t": t, "q": [[k, v] for k, v in q.most_common(300)]}
    return None


def leer(lista_archivos):
    """Lee [(nombre, bytes o ruta)] (zips o JSON) → Historial nuevo, sin guardar nada. h.paquetes = lo encontrado."""
    h = Historial()
    h.paquetes = set()
    for nombre, fuente in lista_archivos:
        paquetes, a_leer = examinar(nombre, fuente)
        h.paquetes |= paquetes
        if not a_leer:
            continue
        zz = _abrir_zip(fuente) if _es_zip(fuente) else None
        try:
            for n, tipo in a_leer:
                if zz:
                    info = zz.getinfo(n)
                    if info.file_size > 300_000_000:
                        continue
                    b, t = zz.read(n), datetime(*info.date_time).timestamp()
                else:
                    b = fuente if isinstance(fuente, (bytes, bytearray)) else Path(fuente).read_bytes()
                    t = time.time() if isinstance(fuente, (bytes, bytearray)) else Path(fuente).stat().st_mtime
                try:
                    d = json.loads(b.decode("utf-8-sig"))
                except (UnicodeDecodeError, ValueError):
                    continue
                if tipo == "historial":
                    for r in d if isinstance(d, list) else []:
                        _anadir(h, r)
                elif (e := _extra(tipo, d, t)) and e.get("t", 0) > h.extra.get(tipo, {}).get("t", 0):
                    h.extra[tipo] = e
        finally:
            if zz:
                zz.close()
    h._canonizar()
    h.filas.sort()
    h._quitar_reducidas()
    return h


def importar(lista_archivos):
    """Importa y fusiona con lo guardado. Devuelve qué se ha importado de cada paquete:
    {nuevas, total, desde, hasta, paquetes, biblioteca: [canciones, discos, artistas] | None, marquee, busquedas, tecnico}."""
    n = leer(lista_archivos)
    if not n.filas and not n.extra:
        if "tecnico" in n.paquetes:
            return {"nuevas": 0, "total": len(cargar().filas), "paquetes": sorted(n.paquetes), "tecnico": True,
                    "biblioteca": None, "marquee": None, "busquedas": None, **_cobertura(cargar())}
        raise ValueError("No hay escuchas en ese archivo (¿es el historial de Spotify?)")
    with _LOCK:
        h = cargar()
        nuevas = h.unir(n)
        cambia = h.unir_extra(n)
        if nuevas or cambia:
            guardar(h)
        b, m, q = n.extra.get("biblioteca"), n.extra.get("marquee"), n.extra.get("busquedas")
        return {"nuevas": nuevas, "total": len(h.filas), **_cobertura(h), "paquetes": sorted(n.paquetes),
                "tecnico": "tecnico" in n.paquetes,
                "biblioteca": [len(b["canciones"]), len(b["discos"]), len(b["artistas"])] if b else None,
                "marquee": len(m["artistas"]) if m else None, "busquedas": len(q["q"]) if q else None}


def _cobertura(h):
    if not h.filas:
        return {"desde": "", "hasta": ""}
    f = lambda ts: time.strftime("%d/%m/%Y", time.localtime(ts))  # noqa: E731
    return {"desde": f(h.filas[0][0]), "hasta": f(h.filas[-1][0])}


def detectar():
    """En el PC: importa lo nuevo de los paquetes de Spotify que haya en las carpetas de Exportify (Descargas…): los
    zips, los JSON sueltos o la carpeta descomprimida (hasta 2 niveles). Cada archivo se mira una vez (por tamaño y
    fecha); del paquete técnico solo se leen los nombres. Devuelve la lista de resultados de `importar`."""
    if os.environ.get("CHRONIFY_ANDROID") or os.environ.get("CHRONIFY_WEB"):
        return []
    vistos = config.cache_json(FUENTES)
    nuevos = []
    for d in config.export_dirs():
        if not d.is_dir():
            continue
        for p in [*d.glob("*.zip"), *d.glob("*/*.zip"), *d.glob("*.json"), *d.glob("*/*.json"), *d.glob("*/*/*.json")]:
            try:
                st = p.stat()
                firma = [st.st_size, int(st.st_mtime)]
                if vistos.get(str(p)) == firma:
                    continue
                if p.suffix.lower() == ".json":
                    if not tipo_archivo(str(p)):
                        continue
                else:
                    paquetes, a_leer = examinar(p.name, p)
                    if not paquetes and not a_leer:
                        continue  # zip de Exportify u otra cosa: ni se apunta (puede cambiar)
                    if not a_leer:  # p. ej. solo el paquete técnico: no se usa
                        vistos[str(p)] = firma
                        continue
                nuevos.append((p, firma))
            except (OSError, zipfile.BadZipFile):
                continue
    out = []
    for p, firma in nuevos:
        try:
            out.append(importar([(str(p), p)]))
        except ValueError:
            pass
        except (OSError, zipfile.BadZipFile):
            continue
        vistos[str(p)] = firma
    config.save_cache(FUENTES, vistos)
    return out


# ---------- sincronización (core/sincro.py y core/wifi.py) ----------

def para_sincro():
    h = cargar()
    if not h.filas and not h.extra:
        return {}
    return {"huella": h.huella(), "z": base64.b64encode(comprimir(h)).decode()}


def aligerar(datos, huella_otro):
    """Quita el historial de lo que se manda si el otro ya tiene exactamente lo mismo."""
    e = datos.get("escuchas") if isinstance(datos, dict) else None
    if e and huella_otro and e.get("huella") == huella_otro:
        datos["escuchas"] = {"huella": e["huella"]}
    return datos


def recibir(e):
    """Fusiona el historial de otro dispositivo. True si ha cambiado algo."""
    if not isinstance(e, dict) or not e.get("z"):
        return False
    with _LOCK:
        h = cargar()
        if e.get("huella") and e["huella"] == h.huella():
            return False
        otro = descomprimir(base64.b64decode(e["z"]))
        if h.unir(otro) | h.unir_extra(otro):
            guardar(h)
            return True
    return False


# ---------- estadísticas ----------

def _clave_cancion(nombre, artista):
    from core.analisis import clave_cancion
    return clave_cancion(SimpleNamespace(titulo=nombre, artistas=artista))


def _fecha(dia):
    return datetime.fromtimestamp(dia * 86400, timezone.utc).strftime("%d/%m/%Y")


def _horas(ms):
    return round(ms / 3_600_000, 1)


def _saltada(h, f):
    if f[5] & SALTADA:
        return True
    if f[5] & (NO_SALTADA | REDUCIDO):
        return False
    return h.textos[f[4]] == "fwdbtn" and f[1] < MIN_REPRODUCCION


def _cancion(h, p, **extra):
    clave, nombre, artista, disco, _ = h.pistas[p]
    return {"id": clave[2:] if clave.startswith("t:") else "", "t": f"{artista} - {nombre}" if artista else nombre,
            "buscar": f"{artista} {nombre}".strip(), **extra}


def _racha(dias):
    mejor, ini, fin = 0, None, None
    orden = sorted(dias)
    i = 0
    while i < len(orden):
        j = i
        while j + 1 < len(orden) and orden[j + 1] == orden[j] + 1:
            j += 1
        if j - i + 1 > mejor:
            mejor, ini, fin = j - i + 1, orden[i], orden[j]
        i = j + 1
    return {"dias": mejor, "desde": _fecha(ini), "hasta": _fecha(fin)} if mejor else None


def calcular(anio=None, ids_listas=None, cat=None, n=10):
    """Estadísticas de escuchas de un año (o de siempre si anio es None). ids_listas/cat: canciones de tus listas
    (para el cruce: lo que escuchas y no tienes, y lo que tienes y no escuchas)."""
    h = cargar()
    if not h.filas:
        return {"hay": bool(h.extra), "anios": [], "anio": None, "cuenta": _cuenta(h, Counter(), n)} if h.extra else {"hay": False}
    L = h.local()
    anios = sorted({x[0] for x in L})
    if anio not in anios:
        anio = None
    P = h.pistas
    sel = [i for i, x in enumerate(L) if anio is None or x[0] == anio]
    mus = [i for i in sel if P[h.filas[i][2]][4] == "m"]
    ms_p = Counter()  # ms de podcasts y audiolibros
    for i in sel:
        t = P[h.filas[i][2]][4]
        if t != "m":
            ms_p[t] += h.filas[i][1]
    rep, ms_c, ms_art, rep_art, ms_disco, rep_disco = Counter(), Counter(), Counter(), Counter(), Counter(), Counter()
    dias, ms_dia, rep_dia_cancion = set(), Counter(), Counter()
    semana, horas_dia, calor = [0] * 7, [0] * 24, [[0] * 24 for _ in range(7)]
    por_mes = Counter()
    saltos, con_info, aleatorio, offline = Counter(), 0, 0, 0
    plat, paises = Counter(), Counter()
    total_ms, n_rep, n_saltadas = 0, 0, 0
    reducido = True
    for i in mus:
        f, (y, m, wd, hr, dia) = h.filas[i], L[i]
        p, ms = f[2], f[1]
        _, nombre, artista, disco, _ = P[p]
        total_ms += ms
        ms_c[p] += ms
        ms_art[artista] += ms
        if disco:
            ms_disco[(disco, artista)] += ms
        if ms > 0:
            dias.add(dia)
        ms_dia[dia] += ms
        semana[wd] += ms
        horas_dia[hr] += ms
        calor[wd][hr] += ms
        por_mes[(y, m) if anio is None else m] += ms
        if ms >= MIN_REPRODUCCION:
            n_rep += 1
            rep[p] += 1
            rep_art[artista] += 1
            if disco:
                rep_disco[(disco, artista)] += 1
            rep_dia_cancion[(dia, p)] += 1
        if not f[5] & REDUCIDO:
            reducido = False
            con_info += 1
            if _saltada(h, f):
                saltos[p] += 1
                n_saltadas += 1
            aleatorio += bool(f[5] & ALEATORIO)
            offline += bool(f[5] & SIN_CONEXION)
            plat[h.textos[f[6]] or "otro"] += ms
            if h.textos[f[7]]:
                paises[h.textos[f[7]]] += ms
    # primera vez que escuchaste a cada artista (en todo el historial)
    primera = {}
    for i, f in enumerate(h.filas):
        x = P[f[2]]
        if x[4] == "m" and f[1] >= MIN_REPRODUCCION and x[2] and x[2] not in primera:
            primera[x[2]] = i
    desc_anio = Counter(L[i][0] for i in primera.values())
    en_periodo = [a for a, i in primera.items() if anio is None or L[i][0] == anio]
    out = {
        "hay": True, "anios": anios, "anio": anio, "reducido": reducido, **_cobertura(h),
        "resumen": {
            "horas": _horas(total_ms), "reproducciones": n_rep, "canciones": len(rep), "artistas": len(rep_art),
            "dias": len(dias), "min_dia": round(total_ms / 60000 / len(dias)) if dias else 0,
            "horas_podcast": _horas(ms_p["p"]), "horas_audiolibro": _horas(ms_p["a"]),
            "pct_saltadas": round(100 * n_saltadas / con_info) if con_info else None,
            "pct_aleatorio": round(100 * aleatorio / con_info) if con_info else None,
            "pct_sin_conexion": round(100 * offline / con_info) if con_info else None,
            "nuevos_artistas": len(en_periodo),
        },
        "semana": [_horas(x) for x in semana], "horas_dia": [_horas(x) for x in horas_dia],
        "calor": [[round(x / 60000) for x in fila] for fila in calor],
        "racha": _racha(dias),
    }
    if anio is None:
        out["por_anio"] = [{"anio": y, "horas": _horas(sum(v for k, v in por_mes.items() if k[0] == y))} for y in anios]
        y0, m0 = min(por_mes) if por_mes else (anios[0], 1)
        y1, m1 = max(por_mes) if por_mes else (anios[-1], 12)
        meses = []
        while (y0, m0) <= (y1, m1):
            meses.append({"mes": f"{y0}-{m0:02d}", "horas": _horas(por_mes.get((y0, m0), 0))})
            y0, m0 = (y0 + 1, 1) if m0 == 12 else (y0, m0 + 1)
        out["meses"] = meses
    else:
        out["por_mes"] = [_horas(por_mes.get(m, 0)) for m in range(1, 13)]
    clave_orden = lambda c: lambda k: (-c[k], str(k).casefold())  # noqa: E731
    out["canciones"] = [_cancion(h, p, n=rep[p], min=round(ms_c[p] / 60000)) for p in sorted(rep, key=clave_orden(rep))[:n]]
    out["canciones_tiempo"] = [_cancion(h, p, n=rep[p], min=round(ms_c[p] / 60000))
                               for p in sorted(ms_c, key=clave_orden(ms_c))[:n]]
    fecha_primera = lambda a: _fecha(L[primera[a]][4]) if a in primera else ""  # noqa: E731
    out["artistas"] = [{"nombre": a or "?", "n": rep_art[a], "min": round(ms_art[a] / 60000), "desde": fecha_primera(a)}
                       for a in sorted(rep_art, key=clave_orden(rep_art))[:n]]
    out["artistas_tiempo"] = [{"nombre": a or "?", "n": rep_art[a], "min": round(ms_art[a] / 60000)}
                              for a in sorted(ms_art, key=clave_orden(ms_art))[:n]]
    out["discos"] = [{"nombre": d, "artista": a, "n": rep_disco[(d, a)], "min": round(ms_disco[(d, a)] / 60000)}
                     for d, a in sorted(rep_disco, key=lambda k: (-rep_disco[k], k[0].casefold()))[:n]]
    out["descubrimientos"] = {
        "por_anio": [{"anio": y, "n": desc_anio.get(y, 0)} for y in anios],
        "nuevos": [{"nombre": a, "desde": fecha_primera(a), "n": rep_art[a]}
                   for a in sorted(en_periodo, key=lambda a: (-rep_art[a], primera[a]))[:12]],
        "primeros": [{"nombre": a, "desde": fecha_primera(a)} for a in sorted(primera, key=primera.get)[:5]],
    }
    if not reducido:
        out["saltos"] = [_cancion(h, p, saltos=s, n=rep[p] + s, pct=round(100 * s / max(1, rep[p] + s)))
                         for p, s in sorted(saltos.items(), key=lambda kv: (-kv[1], -kv[1] / max(1, rep[kv[0]] + kv[1])))
                         if s >= 3][:n]
        out["plataformas"] = [{"nombre": k, "horas": _horas(v)} for k, v in plat.most_common()]
        out["paises"] = [{"codigo": k, "horas": _horas(v)} for k, v in paises.most_common(8)]
    repetidas = sorted(rep_dia_cancion.items(), key=lambda kv: (-kv[1], -kv[0][0]))[:5]
    out["repetidas_dia"] = [_cancion(h, p, n=v, fecha=_fecha(d)) for (d, p), v in repetidas if v > 1]
    if ms_dia:
        d, v = max(ms_dia.items(), key=lambda kv: (kv[1], kv[0]))
        out["dia_record"] = {"fecha": _fecha(d), "horas": _horas(v)}
    if mus:
        out["primera_cancion"] = _cancion(h, h.filas[mus[0]][2], fecha=_fecha(L[mus[0]][4]))
    if ms_p["p"]:
        series = Counter()
        for i in sel:
            x = P[h.filas[i][2]]
            if x[4] == "p":
                series[x[2]] += h.filas[i][1]
        out["podcasts"] = [{"nombre": s or "?", "horas": _horas(v)} for s, v in series.most_common(5)]
    if ids_listas is not None or h.extra.get("biblioteca"):
        out["cruce"] = _cruce(h, rep, set(ids_listas or ()), cat or {}, n)
    if h.extra:
        out["cuenta"] = _cuenta(h, rep_art, n)
    return out


MARQUEE = ("Super Listeners", "Moderate Listeners", "Light Listeners", "Recently Active Listeners",
           "Previously Active Listeners", "Lapsed Listeners")


def _cuenta(h, rep_art, n):
    """Lo del paquete «Datos de la cuenta»: biblioteca, cómo te clasifica Spotify con cada artista y lo que buscas."""
    out = {}
    b = h.extra.get("biblioteca")
    if b:
        oidos = {x[0][2:] for x in h.pistas if x[0].startswith("t:")}
        oidos_art = {x[2] for x in h.pistas if x[4] == "m"}
        escuchadas = sum(1 for c in b["canciones"] if c[0] in oidos)
        sin = [a for a in b["artistas"] if a not in oidos_art]
        out["biblioteca"] = {"canciones": len(b["canciones"]), "discos": len(b["discos"]), "artistas": len(b["artistas"]),
                             "pct_escuchadas": round(100 * escuchadas / len(b["canciones"])) if b["canciones"] and h.filas else None,
                             "artistas_sin_escuchar": {"n": len(sin), "muestra": sin[:n]} if h.filas else None,
                             "artistas_mas": [{"nombre": a, "n": rep_art[a]} for a in
                                              sorted(b["artistas"], key=lambda a: (-rep_art[a], a.casefold()))[:5] if rep_art[a]]}
    m = h.extra.get("marquee")
    if m:
        grupos = defaultdict(list)
        for a, seg in m["artistas"]:
            grupos[seg].append(a)
        orden = {k.casefold(): i for i, k in enumerate(MARQUEE)}
        out["marquee"] = [{"segmento": seg, "artistas": sorted(xs, key=lambda a: (-rep_art[a], a.casefold()))[:12], "n": len(xs)}
                          for seg, xs in sorted(grupos.items(), key=lambda kv: (orden.get(kv[0].casefold(), 99), kv[0]))]
    q = h.extra.get("busquedas")
    if q:
        out["busquedas"] = {"n": len(q["q"]), "top": [{"q": k, "n": v} for k, v in q["q"][:n]]}
    return out


def _cruce(h, rep, ids, cat, n):
    """Lo que escuchas mucho y no tienes (ni en tus listas ni guardado en tu biblioteca), y lo que tienes y nunca o casi
    nunca escuchas. Misma canción = mismo id o mismo artista + título (otra copia de la misma canción también vale)."""
    from core.analisis import clave_cancion
    tienes = {t: (cat[t], cat[t].anadida or "9999") for t in ids if t in cat}
    for i, titulo, artista, _ in (h.extra.get("biblioteca") or {}).get("canciones", []):
        tienes.setdefault(i, (SimpleNamespace(titulo=titulo, artistas=artista,
                                              etiqueta=lambda a=artista, t=titulo: f"{a} - {t}"), "9999"))
    claves = {clave_cancion(p) for p, _ in tienes.values()}
    P = h.pistas
    fuera = []
    for p, v in sorted(rep.items(), key=lambda kv: (-kv[1], kv[0])):
        if v < 5:
            break
        clave, nombre, artista, _, _ = P[p]
        if (clave.startswith("t:") and clave[2:] in tienes) or _clave_cancion(nombre, artista) in claves:
            continue
        fuera.append(_cancion(h, p, n=v))
    por_id, por_clave = Counter(), Counter()  # escuchas de siempre de cada canción
    for f in h.filas:
        x = P[f[2]]
        if x[4] == "m" and f[1] >= MIN_REPRODUCCION:
            if x[0].startswith("t:"):
                por_id[x[0][2:]] += 1
            por_clave[_clave_cancion(x[1], x[2])] += 1
    nunca, poco = [], []
    for t, (p, _) in tienes.items():
        v = max(por_id[t], por_clave[clave_cancion(p)])
        if v == 0:
            nunca.append(t)
        elif v <= 2:
            poco.append(t)
    orden = lambda t: (tienes[t][1], t)  # noqa: E731  las que llevan más tiempo en tus listas, primero
    muestra = lambda ts: [{"id": t, "t": tienes[t][0].etiqueta()} for t in sorted(ts, key=orden)[:n]]  # noqa: E731
    return {"fuera": fuera[:n + 5], "n_fuera": len(fuera), "total": len(tienes),
            "nunca": {"n": len(nunca), "muestra": muestra(nunca)}, "poco": {"n": len(poco), "muestra": muestra(poco)}}


def por_anios():
    """Escuchas de cada año para el resumen del año (estadisticas.tu_anio): horas, minutos, reproducciones y lo más
    escuchado. {año: {...}}; vacío si no hay historial."""
    h = cargar()
    if not h.filas:
        return {}
    L, P = h.local(), h.pistas
    por = defaultdict(lambda: {"ms": 0, "rep": Counter(), "ms_c": Counter(), "art": Counter(), "ms_art": Counter(),
                               "dias": set(), "podcast": 0})
    for f, x in zip(h.filas, L):
        d = por[x[0]]
        p = P[f[2]]
        if p[4] != "m":
            d["podcast"] += f[1]
            continue
        d["ms"] += f[1]
        d["ms_c"][f[2]] += f[1]
        d["ms_art"][p[2]] += f[1]
        if f[1] > 0:
            d["dias"].add(x[4])
        if f[1] >= MIN_REPRODUCCION:
            d["rep"][f[2]] += 1
            d["art"][p[2]] += 1
    out = {}
    for y, d in por.items():
        top_c = sorted(d["rep"], key=lambda p: (-d["rep"][p], -d["ms_c"][p], p))[:5]
        top_a = sorted(d["art"], key=lambda a: (-d["art"][a], -d["ms_art"][a], a.casefold()))[:5]
        out[y] = {
            "horas": _horas(d["ms"]), "minutos": round(d["ms"] / 60000), "reproducciones": sum(d["rep"].values()),
            "canciones": len(d["rep"]), "artistas": len(d["art"]), "dias": len(d["dias"]),
            "racha": (_racha(d["dias"]) or {}).get("dias", 0), "horas_podcast": _horas(d["podcast"]),
            "canciones_top": [_cancion(h, p, n=d["rep"][p], min=round(d["ms_c"][p] / 60000), titulo=P[p][1],
                                       artista=P[p][2]) for p in top_c],
            "artistas_top": [{"nombre": a, "n": d["art"][a], "min": round(d["ms_art"][a] / 60000)} for a in top_a],
        }
        out[y]["top_cancion"] = out[y]["canciones_top"][0] if top_c else None
        out[y]["top_artista"] = out[y]["artistas_top"][0] if top_a else None
    return out
