"""Fragmentos de 30 s para que suene música en el resumen del año, sin cuenta.

Spotify ya no da fragmentos (su `preview_url` desapareció y el oEmbed no trae audio). La búsqueda pública de iTunes
(`itunes.apple.com/search`, sin cuenta y con CORS) sí: cada canción trae `previewUrl`, un fragmento de 30 s.
Se busca "<artista> <título>" y se elige el resultado cuyo artista y título coinciden (sin «- Remastered»,
paréntesis, tildes ni signos). Si ninguno coincide no se pone nada (la página sigue con la de antes o en silencio).

Privacidad: solo viajan el artista y el título de las canciones de las pantallas que se van a ver, con un
User-Agent genérico. Pocas peticiones por llamada (la página va pidiendo hasta que no queda nada), ≤ 1 por segundo.

Caché `cache/previews.json` (se sincroniza): "<artista>|<título>" normalizados → URL del fragmento, o "" si iTunes no
la tiene (no se vuelve a preguntar). Los fallos de red no se apuntan: la llamada se para con `error`.
"""
import http.client
import json
import re
import threading
import time
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request

from core import config
from core.musicbrainz import UA  # genérico: nunca datos del usuario
from core.red import abrir

CACHE = "previews.json"
PAUSA = 1.0  # segundos entre peticiones (iTunes admite unas 20 por minuto)
POR_LLAMADA = 3
LIMITE = 10  # resultados por búsqueda
_ULTIMA = [0.0]
_LOCK = threading.Lock()
# lo que va detrás de " - " (Remastered 2011, Live, Radio Edit…) y lo de entre paréntesis o corchetes (feat., Remix…)
_VERSION = re.compile(r"\s+-\s+.*$|\(.*?\)|\[.*?\]")


def _texto(s):
    """Sin tildes, mayúsculas ni signos: 'Don't Stop' == 'dont stop'."""
    t = " ".join(re.sub(r"[^\w\s]", "", config.norm(s or "").replace("&", " and ")).split())
    return t or " ".join(re.sub(r"[^\w\s]", "", (s or "").casefold()).split())  # sin letras latinas


def titulo_base(t):
    return _texto(_VERSION.sub(" ", t or "")) or _texto(t)


def clave(artista, titulo):
    return f"{_texto(artista)}|{titulo_base(titulo)}"


def _mismo_artista(suyo, mio):
    """El de iTunes puede traer más artistas ('The Weeknd & ROSALÍA'): vale si contiene al nuestro como palabras."""
    a, b = _texto(suyo), _texto(mio)
    return 2 if a == b else 1 if b and re.search(rf"(^|\s){re.escape(b)}(\s|$)", a) else 0


def elegir(resultados, artista, titulo):
    """previewUrl del resultado que mejor coincide (artista y título), o "" si ninguno coincide."""
    base, exacto = titulo_base(titulo), _texto(titulo)
    mejor, puntos = "", 0
    for r in resultados or []:
        if not isinstance(r, dict) or not r.get("previewUrl") or r.get("kind") not in (None, "song"):
            continue
        if titulo_base(r.get("trackName")) != base:
            continue
        p = _mismo_artista(r.get("artistName"), artista)
        if not p:
            continue
        suyo = _texto(r.get("trackName"))
        # mejor la misma versión (título completo igual) y, si no, la normal (sin remix, directo…)
        p = p * 4 + 2 * (suyo == exacto) + (suyo == titulo_base(r.get("trackName")))
        if p > puntos:
            mejor, puntos = r["previewUrl"], p
    return mejor


def _get(url):
    espera = _ULTIMA[0] + PAUSA - time.time()
    if espera > 0:
        time.sleep(espera)
    try:
        with abrir(Request(url, headers={"User-Agent": UA}), timeout=10) as r:
            return r.read().decode("utf-8", "replace")
    finally:
        _ULTIMA[0] = time.time()


def _buscar_una(artista, titulo):
    q = urlencode({"term": f"{artista} {_VERSION.sub(' ', titulo).strip() or titulo}", "entity": "song",
                   "limit": LIMITE})
    try:
        d = json.loads(_get("https://itunes.apple.com/search?" + q))
    except ValueError:
        raise URLError("respuesta no válida") from None  # no se apunta: se reintenta
    return elegir(d.get("results") if isinstance(d, dict) else None, artista, titulo)


def buscar(canciones=(), maximo=POR_LLAMADA):
    """canciones: [(artista, título)] en el orden en que se van a oír.

    Hace como mucho `maximo` búsquedas y devuelve {"previews": {"artista|título" (tal cual llegó): url},
    "pendientes": n, "error": texto o None}.
    """
    canciones = [(str(a), str(t)) for a, t in dict.fromkeys(tuple(x)[:2] for x in canciones if x and len(x) >= 2)
                 if str(a).strip() and str(t).strip()]
    with _LOCK:
        c = config.cache_json(CACHE)
        hechas, error, antes = 0, None, dict(c)
        try:
            for a, t in canciones:
                if hechas >= maximo:
                    break
                k = clave(a, t)
                if k not in c:
                    hechas += 1
                    c[k] = _buscar_una(a, t)
        except (URLError, OSError, http.client.HTTPException) as e:  # sin conexión, 403/429, 5xx…: se para aquí
            error = str(getattr(e, "reason", None) or e or type(e).__name__)
        if c != antes:
            config.save_cache(CACHE, c)
    return {"previews": {f"{a}|{t}": c[clave(a, t)] for a, t in canciones if c.get(clave(a, t))},
            "pendientes": sum(1 for a, t in canciones if clave(a, t) not in c), "error": error}


def fusionar(mio, otro):
    """Sincronizar: una URL gana a "" (no la tenía cuando se preguntó)."""
    return {**otro, **mio, **{k: v for k, v in otro.items() if v and not mio.get(k)}}
