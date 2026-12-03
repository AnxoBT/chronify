"""Crear lista: canciones de las listas que elijas filtradas por género y/o años, sin duplicados y por fecha real.

Géneros: los de Spotify (vienen en el zip de Exportify, uno o varios por canción, según sus artistas). Son muy finos
("rock clásico", "glam metal"…), así que se agrupan en familias con reglas por palabras, iguales para todos los
usuarios; en la pantalla solo salen las familias y subgéneros que tienen las canciones de quien usa la app.

Canciones sin género de Spotify: si están en una de tus listas de género (Ajustes → Tus listas), heredan la familia que
domina en esa lista según sus canciones que sí tienen género (≥ MINIMO_DEDUCIR de ellas, y ≥ CUOTA de esas en la
familia). Sin IA: siempre el mismo resultado con los mismos datos. Además cada lista de género se puede marcar tal cual.
"""
import re
import unicodedata
from collections import Counter

from core import analisis
from core.config import norm
from core.fechas import Fechas

# (clave, nombre en español, nombre en inglés, patrones). Un género puede caer en varias familias ("rap metal" →
# Metal y Rap): la canción sale en las dos, pero en la lista nueva solo una vez. Se compara sin tildes ni mayúsculas.
FAMILIAS = [
    ("rock", "Rock", "Rock", r"rock|grunge|punk|new wave|\baor\b|garage|shoegaze|britpop|\bemo\b|(?<!happy )(?<!techno )hardcore(?! hip)|screamo|surf\b|dark ?wave|cold ?wave"),
    ("metal", "Metal", "Metal", r"metal|djent|deathcore|grindcore|thrash"),
    ("pop", "Pop", "Pop", r"pop|boy band|girl group|euro ?vision|schlager|idol|variete|adult standards"),
    ("hiphop", "Rap / Hip hop", "Rap / Hip hop", r"\brap|hip ?hop|trap|drill|grime|boom bap|phonk|crunk"),
    ("electronica", "Electrónica / Dance", "Electronic / Dance",
     r"electr|\bedm\b|house|techno|trance|dubstep|drum and bass|\bdnb\b|eurodance|dance|synth|hardstyle|\bidm\b|"
     r"breakbeat|ambient|chillwave|vaporwave|lo-?fi|downtempo|big beat|\bbass\b|step\b|gabber|tekno|hi-?nrg|big room|"
     r"moombahton|nightcore|bounce|rave|trip hop|happy hardcore"),
    ("latino", "Latino", "Latin",
     r"latin|reggaeton|urbano|salsa|bachata|cumbia|merengue|dembow|corrido|banda\b|mariachi|ranchera|bolero|tango|"
     r"\bmpb\b|bossa|sertanejo|funk carioca|perreo|vallenato|soca|chachacha|\baxe\b|brega|son cubano"),
    ("flamenco", "Flamenco / Copla", "Flamenco / Copla", r"flamenco|rumba|copla|sevillana|cante"),
    ("soul", "R&B / Soul / Funk", "R&B / Soul / Funk", r"r&b|\brnb\b|soul|funk|motown|disco|gospel|new jack|doo-?wop|quiet storm"),
    ("jazz", "Jazz / Blues", "Jazz / Blues", r"jazz|blues|swing|bebop|big band|ragtime|boogie"),
    ("folk", "Folk / Cantautor / Country", "Folk / Singer-songwriter / Country",
     r"folk|cantautor|singer-songwriter|country|americana|bluegrass|celtic|celta|acustic|acoustic|trova"),
    ("indie", "Indie / Alternativo", "Indie / Alternative", r"indie|alternativ|alternative|bedroom|dream pop"),
    ("asia", "Anime / J-pop / K-pop", "Anime / J-pop / K-pop",
     r"anime|\bj-|\bk-|\bc-|vocaloid|japones|japanese|korean|corean|city pop|seiyu|visual kei|kayokyoku|enka"),
    ("reggae", "Reggae / Ska", "Reggae / Ska", r"reggae(?!ton)|\bska\b|\bdub\b|dancehall|rocksteady|afrobeat"),
    ("clasica", "Clásica / Bandas sonoras", "Classical / Soundtracks",
     r"classical|\bclasica\b|musica clasica|orquest|orchestr|opera|soundtrack|banda sonora|\bbso\b|score|"
     r"broadway|musical|romantic era|new age|gregorian|gregoriano"),
    ("infantil", "Infantil", "Children's", r"infantil|children|kids|nursery|disney"),
]
OTROS = ("otros", "Otros", "Other")
_PATRONES = [(c, re.compile(p)) for c, _, _, p in FAMILIAS]
MINIMO_DEDUCIR = 5  # canciones con género que necesita una lista de género para deducir su familia
CUOTA = 0.7  # parte de esas canciones que debe tener la familia (con 0.5 una lista de ambiente, p. ej. "chill", pasaba por rock)


def _plano(t):
    t = unicodedata.normalize("NFKD", t or "").casefold()
    return "".join(c for c in t if not unicodedata.combining(c))


def familias_de(genero):
    """Claves de familia de un género de Spotify (["otros"] si no encaja en ninguna)."""
    g = _plano(genero)
    fams = [c for c, p in _PATRONES if p.search(g)]
    return fams or [OTROS[0]]


def _nombre_familia(clave, en=False):
    for c, es, en_, _ in [*FAMILIAS, (*OTROS, "")]:
        if c == clave:
            return en_ if en else es
    return clave


def _buscar(listas, nombre):
    if nombre in listas:
        return listas[nombre]
    return next((l for l in listas.values() if norm(l.nombre) == norm(nombre)), None)


def fuentes_disponibles(listas, R):
    """Listas que se pueden usar como origen: las tuyas (y Liked) por nombre, sin las ajenas."""
    return [l for l in listas.values() if not l.ajena]


def _ids(listas, nombres):
    vistos, out = set(), []
    for n in nombres:
        l = _buscar(listas, n)
        if not l or l.ajena:
            continue
        for t in l.pistas:
            if t not in vistos:
                vistos.add(t)
                out.append(t)
    return out


def deducidas(listas, cat, R):
    """{nombre de lista de género: [familias]} deducidas de sus canciones con género de Spotify."""
    out = {}
    for n in R.get("generos") or []:
        l = _buscar(listas, n)
        if not l:
            continue
        con = [cat[t] for t in set(l.pistas) if t in cat and cat[t].generos]
        if len(con) < MINIMO_DEDUCIR:
            continue
        cuenta = Counter(f for p in con for f in {f for g in p.generos for f in familias_de(g)})
        fams = [f for f, k in cuenta.most_common() if f != OTROS[0] and k / len(con) >= CUOTA]
        if fams:
            out[l.nombre] = fams
    return out


def _generos(ids, listas, cat, R):
    """{id: (subgéneros, familias, familias deducidas de tus listas)}."""
    ded = deducidas(listas, cat, R)
    en_listas = {}
    for n, fams in ded.items():
        for t in set(_buscar(listas, n).pistas):
            en_listas.setdefault(t, set()).update(fams)
    out = {}
    for t in ids:
        p = cat.get(t)
        subs = set(p.generos) if p else set()
        fams = {f for g in subs for f in familias_de(g)}
        out[t] = (subs, fams, set() if subs else en_listas.get(t, set()))
    return out


def opciones(listas, cat, R, fuentes=None, idioma="es"):
    """Lo que se enseña para elegir: listas de origen, familias con sus subgéneros, tus listas de género y años.
    Los números cuentan canciones (sin duplicados por id) de las fuentes marcadas."""
    en = idioma == "en"
    todas = fuentes_disponibles(listas, R)
    if fuentes is None:
        fuentes = [l.nombre for l in todas if not l.solo_lectura]
    ids = _ids(listas, fuentes)
    G = _generos(ids, listas, cat, R)
    F = Fechas()
    fam_n, fam_ded, sub_n = Counter(), Counter(), {}
    for t, (subs, fams, ded) in G.items():
        for f in fams | ded:
            fam_n[f] += 1
        for f in ded - fams:
            fam_ded[f] += 1
        for g in subs:
            for f in familias_de(g):
                sub_n.setdefault(f, Counter())[g] += 1
    familias = [{"clave": f, "nombre": _nombre_familia(f, en), "n": n, "deducidas": fam_ded.get(f, 0),
                 "subgeneros": [{"nombre": g, "n": k} for g, k in sorted(sub_n.get(f, {}).items(), key=lambda x: (-x[1], x[0]))]}
                for f, n in fam_n.most_common() if f != OTROS[0]]
    if fam_n.get(OTROS[0]):
        familias.append({"clave": OTROS[0], "nombre": _nombre_familia(OTROS[0], en), "n": fam_n[OTROS[0]], "deducidas": 0,
                         "subgeneros": [{"nombre": g, "n": k} for g, k in sorted(sub_n[OTROS[0]].items(), key=lambda x: (-x[1], x[0]))]})
    sel = set(ids)
    listas_gen = []
    ded = deducidas(listas, cat, R)
    for n in R.get("generos") or []:
        l = _buscar(listas, n)
        if l:
            listas_gen.append({"nombre": l.nombre, "n": len(sel & set(l.pistas)),
                               "familias": [_nombre_familia(f, en) for f in ded.get(l.nombre, [])]})
    anios = Counter(a for a in (F.anio(t, cat.get(t)) for t in ids) if a)
    return {
        "fuentes": [{"nombre": l.nombre, "n": len(set(l.pistas)), "solo_lectura": l.solo_lectura,
                     "marcada": l.nombre in fuentes} for l in sorted(todas, key=lambda l: (l.solo_lectura, -len(set(l.pistas)), norm(l.nombre)))],
        "total": len(ids), "sin_genero": sum(1 for s, f, d in G.values() if not s and not d),
        "familias": familias, "listas_genero": listas_gen,
        "anios": {"min": min(anios) if anios else None, "max": max(anios) if anios else None,
                  "decadas": [{"d": d, "n": sum(k for a, k in anios.items() if a // 10 * 10 == d)}
                              for d in sorted({a // 10 * 10 for a in anios})]},
    }


def _entero(x):
    try:
        return int(x) if x not in (None, "") else None
    except (TypeError, ValueError):
        return None


def filtrar(listas, cat, R, filtro, F=None):
    """Ids de la lista nueva en orden cronológico (fecha real). filtro = {fuentes, familias, subgeneros, listas,
    desde, hasta}. Géneros: basta con uno de los marcados (ninguno marcado = todos). Años: desde/hasta incluidos
    (las canciones sin fecha quedan fuera si hay rango). Sin duplicados: ni el mismo id ni dos copias de la misma
    canción (mismo ISRC o mismo artista y título; se queda la más escuchada)."""
    F = F or Fechas()
    fuentes = filtro.get("fuentes")
    if not fuentes:
        fuentes = [l.nombre for l in fuentes_disponibles(listas, R) if not l.solo_lectura]
    ids = _ids(listas, fuentes)
    fams, subs = set(filtro.get("familias") or []), set(filtro.get("subgeneros") or [])
    por_lista = set()
    for n in filtro.get("listas") or []:
        l = _buscar(listas, n)
        if l:
            por_lista.update(l.pistas)
    desde, hasta = _entero(filtro.get("desde")), _entero(filtro.get("hasta"))
    if desde and hasta and desde > hasta:
        desde, hasta = hasta, desde
    hay_genero = bool(fams or subs or filtro.get("listas"))
    G = _generos(ids, listas, cat, R) if hay_genero else {}
    elegidas = []
    for t in ids:
        if hay_genero:
            s, f, d = G[t]
            if not (s & subs or (f | d) & fams or t in por_lista):
                continue
        if desde or hasta:
            a = F.anio(t, cat.get(t))
            if a is None or (desde and a < desde) or (hasta and a > hasta):
                continue
        elegidas.append(t)
    elegidas = sin_copias(elegidas, cat)
    return sorted(elegidas, key=lambda t: F.clave(t, cat.get(t)))


def sin_copias(ids, cat):
    """Quita copias de la misma canción (mismo ISRC o mismo artista + título sin versión): se queda la más escuchada
    (la primera si empatan)."""
    grupos, orden = {}, []
    for t in ids:
        p = cat.get(t)
        claves = []
        if p and p.isrc:
            claves.append(("isrc", p.isrc.upper()))
        if p and all(analisis.clave_cancion(p)):
            claves.append(("cancion", analisis.clave_cancion(p)))
        g = next((grupos[k] for k in claves if k in grupos), None)
        if g is None:
            g = [t]
            orden.append(g)
        else:
            g.append(t)
        for k in claves:
            grupos.setdefault(k, g)
    pop = lambda t: (cat[t].popularidad if t in cat and cat[t].popularidad is not None else -1)
    return [max(g, key=lambda t: (pop(t), -g.index(t))) for g in orden]


def muestra(ids, cat, F=None, n=40):
    F = F or Fechas()
    return [{"id": t, "t": cat[t].etiqueta() if t in cat else t, "fecha": F.info(t, cat.get(t))[0]} for t in ids[:n]]


def nombre_sugerido(filtro, listas, cat, R, idioma="es"):
    """Nombre por defecto: lo elegido + años ("Rock · 1980–1989")."""
    en = idioma == "en"
    partes = [_nombre_familia(f, en) for f in filtro.get("familias") or []]
    partes += list(filtro.get("subgeneros") or []) + list(filtro.get("listas") or [])
    nombre = ", ".join(partes[:3]) + ("…" if len(partes) > 3 else "")
    desde, hasta = _entero(filtro.get("desde")), _entero(filtro.get("hasta"))
    if desde and hasta and desde > hasta:
        desde, hasta = hasta, desde
    if desde or hasta:
        anios = f"{desde or '…'}–{hasta or '…'}" if desde != hasta else str(desde)
        if desde and hasta and desde % 10 == 0 and hasta == desde + 9:
            anios = f"{'' if en else 'años '}{str(desde)[2:]}" + ("s" if en else "")
        nombre = f"{nombre} · {anios}" if nombre else anios
    return nombre or ("My list" if en else "Mi lista")


# ---------- listas guardadas (para rehacerlas y para pasarlas del móvil al PC al sincronizar) ----------
# cache/listas_filtro.json = {nombre: {"filtro": {...}, "m": segundos}} o {"borrada": true, "m": …} (para que olvidar
# una en un dispositivo también la olvide en el otro). Las de la 1.4.0 eran {nombre: filtro}: se leen igual (m = 0).
GUARDADAS = "listas_filtro.json"


def _guardadas_crudas():
    from core import config
    out = {}
    for n, v in config.cache_json(GUARDADAS).items():
        if isinstance(v, dict) and ("m" in v and ("filtro" in v or v.get("borrada"))):
            out[n] = v
        elif isinstance(v, dict):
            out[n] = {"filtro": v, "m": 0}
    return out


def guardadas():
    """{nombre: filtro} de las listas guardadas (sin las olvidadas)."""
    return {n: v["filtro"] for n, v in _guardadas_crudas().items() if not v.get("borrada")}


def guardar(nombre, filtro):
    import time
    from core import config
    g = _guardadas_crudas()
    g[nombre] = {"filtro": filtro, "m": time.time()}
    config.save_cache(GUARDADAS, g)


def olvidar(nombre):
    import time
    from core import config
    g = _guardadas_crudas()
    if nombre in g:
        g[nombre] = {"borrada": True, "m": time.time()}
        config.save_cache(GUARDADAS, g)


def fusionar_guardadas(aqui, otro):
    """Por nombre gana el cambio más reciente (también olvidarla)."""
    out = dict(aqui)
    for n, v in (otro or {}).items():
        if not isinstance(v, dict):
            continue
        v = v if "m" in v else {"filtro": v, "m": 0}
        if n not in out or v.get("m", 0) > out[n].get("m", 0):
            out[n] = v
    return out
