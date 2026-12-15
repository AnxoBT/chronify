"""Portadas de discos y fotos de artistas para el resumen del año, sin cuenta de Spotify ni Premium.

Exportify no trae imágenes. El oEmbed público de Spotify (lo que usan las webs para incrustar un enlace) da la
portada de una canción o la foto de un artista a partir de su id, sin cuenta. El CSV no trae el id del artista: se
saca de la página para incrustar (embed) de una canción suya. Esa página no permite CORS, así que en la versión web
(Pyodide) no se puede leer y los artistas se quedan con sus iniciales; el oEmbed sí permite CORS (portadas en todas).

Privacidad: a Spotify solo le llegan ids de canciones y artistas (lo mismo que abrir su enlace) y un User-Agent
genérico. Pocas peticiones por llamada (la página va pidiendo hasta que no queda nada) y ≤ 4 por segundo.

Caché `cache/imagenes_spotify.json`, plana para que la sincronización la fusione (`fusionar`):
  "t:<id canción>" → URL de la portada · "n:<nombre del artista>" → id del artista · "a:<id artista>" → URL de la foto.
  NO_HAY ("-") = Spotify dice que no existe (404/400): no se vuelve a preguntar. Un "" (versiones de prueba de la
  1.6.0) no cuenta: se vuelve a preguntar. Los fallos de red (sin conexión, 429, 5xx, respuesta cortada) no se apuntan
  y la llamada se para con `error`. Una respuesta rara (no es JSON, la página no trae el artista) se apunta como
  "f:<clave>" → hora: no cuenta como pendiente hasta pasadas REINTENTO horas y entonces se vuelve a preguntar.
"""
import http.client
import json
import os
import re
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request

from core import config
from core.musicbrainz import UA  # genérico: nunca datos del usuario
from core.red import abrir

CACHE = "imagenes_spotify.json"
PAUSA = 0.25  # segundos entre peticiones (≤ 4/s)
POR_LLAMADA = 6  # peticiones como mucho en cada llamada: la respuesta llega enseguida y la página pide más
NO_HAY = "-"
REINTENTO = 6 * 3600  # segundos hasta volver a preguntar por una respuesta rara
_ULTIMA = [0.0]
_LOCK = threading.Lock()
_ID = re.compile(r"^[A-Za-z0-9]{22}$")
# el oEmbed da tamaños pequeños (300/320 px): el mismo hash con otro prefijo es la de 640 px
TAMANOS = {"ab67616d00001e02": "ab67616d0000b273", "ab67616d00004851": "ab67616d0000b273",
           "ab67616100005174": "ab6761610000e5eb", "ab6761610000f178": "ab6761610000e5eb"}


def grande(url):
    """URL de i.scdn.co en el tamaño grande; si no tiene la forma conocida, la misma."""
    m = re.search(r"/image/([0-9a-f]{16})([0-9a-f]{24})$", url or "")
    if not m:
        return url or ""
    return f"https://i.scdn.co/image/{TAMANOS.get(m[1], m[1])}{m[2]}"


def _get(url):
    espera = _ULTIMA[0] + PAUSA - time.time()
    if espera > 0:
        time.sleep(espera)
    try:
        with abrir(Request(url, headers={"User-Agent": UA}), timeout=10) as r:
            return r.read().decode("utf-8", "replace")
    finally:
        _ULTIMA[0] = time.time()


class Rara(Exception):
    """Spotify ha contestado, pero no con lo esperado: se vuelve a probar pasadas REINTENTO horas."""


def _oembed(tipo, id_):
    """Portada (track) o foto (artist); NO_HAY si Spotify no la conoce. Los fallos de red suben (no se apuntan)."""
    try:
        d = json.loads(_get("https://open.spotify.com/oembed?url=" + quote(f"https://open.spotify.com/{tipo}/{id_}", safe="")))
    except HTTPError as e:
        if e.code in (400, 404):
            return NO_HAY
        raise
    except ValueError:
        raise Rara("no es JSON") from None
    url = grande(d.get("thumbnail_url") or "") if isinstance(d, dict) else ""
    if not url:
        raise Rara("sin imagen")
    return url


def _id_artista(tid, nombre):
    """Id del artista `nombre` sacado de la página para incrustar de una canción suya (Rara si no sale)."""
    try:
        html = _get(f"https://open.spotify.com/embed/track/{tid}")
    except HTTPError as e:
        if e.code in (400, 404):
            return NO_HAY
        raise
    for n, aid in re.findall(r'"name":"((?:[^"\\]|\\.)*)","uri":"spotify:artist:([A-Za-z0-9]{22})"', html):
        try:
            n = json.loads(f'"{n}"')
        except ValueError:
            continue
        if config.norm(n) == config.norm(nombre):
            return aid
    raise Rara("la página no trae al artista")


def es_web():
    return bool(os.environ.get("CHRONIFY_WEB"))


def _sabido(c, k):
    """Lo que hay apuntado de `k`: URL/id, NO_HAY o None si hay que preguntar ("" de antes no cuenta)."""
    return c.get(k) or None


def _esperando(c, k, ahora):
    """True si `k` dio una respuesta rara hace menos de REINTENTO (no se pregunta todavía)."""
    try:
        return ahora - float(c.get("f:" + k) or 0) < REINTENTO
    except (TypeError, ValueError):
        return False


def _valor(v):
    return v if v and v != NO_HAY else ""


def buscar(pistas=(), artistas=(), maximo=POR_LLAMADA):
    """pistas: ids de canciones (portadas); artistas: [(nombre, id de una canción suya)] (fotos).

    Hace como mucho `maximo` peticiones y devuelve lo que ya se sabe:
    {"portadas": {id: url}, "artistas": {nombre: url}, "pendientes": n, "error": texto o None}.
    Si falla la red se para (error): la página lo vuelve a intentar más tarde y mientras tanto pone las iniciales.
    """
    pistas = [t for t in dict.fromkeys(str(t) for t in pistas) if _ID.match(t)]
    artistas = [] if es_web() else [(str(n), str(t)) for n, t in dict.fromkeys(tuple(x) for x in artistas)
                                    if n and _ID.match(str(t))]
    ahora = time.time()
    with _LOCK:
        c = config.cache_json(CACHE)
        hechas, error, antes = 0, None, dict(c)

        def preguntar(k, f):
            """Pregunta `k` si toca y queda cupo. Devuelve lo sabido (o None)."""
            nonlocal hechas
            if _sabido(c, k) is None and not _esperando(c, k, ahora) and hechas < maximo:
                hechas += 1
                try:
                    c[k] = f()
                    c.pop("f:" + k, None)
                except Rara:
                    c.pop(k, None)
                    c["f:" + k] = int(ahora)
            return _sabido(c, k)

        try:
            for t in pistas:
                preguntar("t:" + t, lambda t=t: _oembed("track", t))
            for nombre, t in artistas:
                aid = _valor(preguntar("n:" + nombre, lambda n=nombre, t=t: _id_artista(t, n)))
                if aid:
                    preguntar("a:" + aid, lambda a=aid: _oembed("artist", a))
        except (URLError, OSError, http.client.HTTPException) as e:  # sin conexión, 429, 5xx, cortada…: se para aquí
            error = str(getattr(e, "reason", None) or e or type(e).__name__)
        if c != antes:
            config.save_cache(CACHE, c)

    def falta(k):
        return _sabido(c, k) is None and not _esperando(c, k, ahora)

    def foto(n):
        aid = _valor(c.get("n:" + n))
        return _valor(c.get("a:" + aid)) if aid else ""

    pend = sum(1 for t in pistas if falta("t:" + t))
    pend += sum(1 for n, _ in artistas if falta("n:" + n) or (_valor(c.get("n:" + n)) and falta("a:" + c["n:" + n])))
    return {"portadas": {t: _valor(c.get("t:" + t)) for t in pistas if _valor(c.get("t:" + t))},
            "artistas": {n: foto(n) for n, _ in artistas if foto(n)},
            "pendientes": pend, "error": error}


def fusionar(mio, otro):
    """Junta la caché de este dispositivo con la de otro (sincronizar): un dato real gana a NO_HAY y a "",
    y de las respuestas raras ("f:") se queda la más reciente."""
    junta = {**otro, **mio}
    for k, v in otro.items():
        m = mio.get(k)
        if k.startswith("f:"):
            try:
                junta[k] = int(max(float(m or 0), float(v or 0)))
            except (TypeError, ValueError):
                junta[k] = v
        elif _valor(v) and not _valor(m):
            junta[k] = v
        elif v == NO_HAY and not m:
            junta[k] = v
    # lo que ya tiene dato no necesita la marca de respuesta rara
    return {k: v for k, v in junta.items() if not (k.startswith("f:") and junta.get(k[2:]))}
