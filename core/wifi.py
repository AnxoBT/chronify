"""Sincronizar por Wi-Fi (en casa) entre dos Chronify: PC ↔ móvil, o PC ↔ PC. Hace lo mismo que por USB (sincro.py):
junta los datos de los dos en ambos sentidos, pasa el zip de Exportify más nuevo y, si uno es el móvil y el otro
tiene una versión más nueva de la app, se la pasa para instalarla.

Uno **recibe** (abre un puerto en la red local solo 2 minutos y enseña un código y su dirección) y el otro **conecta**
escribiendo el código. Todo va cifrado y autenticado con ese código (core/cifrado.py); 5 intentos fallidos cierran la
espera. Recomendado: que reciba el móvil y conecte el PC (así el cortafuegos de Windows no pregunta nada).

Descubrimiento automático (para no tener que escribir la dirección): el que conecta pregunta por difusión UDP en la red
local (puerto PUERTO_DESCUBRIR, propio de Chronify) "¿hay algún Chronify recibiendo?" y el que recibe contesta solo a
él con un anuncio: app, versión, puerto y un nombre genérico ("PC", "Android"). Ni la pregunta ni el anuncio llevan el
código ni datos personales: el código sigue siendo el secreto. Se hace así (pregunta → respuesta) y no con anuncios que
el otro escucha porque Windows deja pasar la respuesta a una difusión propia sin abrir el cortafuegos, y escuchar en un
puerto fijo sí lo haría saltar. Si no contesta nadie (redes que bloquean la difusión), se pide la dirección.
"""
import json
import secrets
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen

from core import actualizar, cifrado, config, sincro

PUERTOS = (8767, 8768, 8769)
PUERTO_DESCUBRIR = 48766  # UDP, solo para encontrarse en la red (distinto del de UniSync)
PREGUNTA = b"CHRONIFY?1"
ANUNCIO = b"CHRONIFY!1"
DESCUBRIR_SEG = 2.5  # lo que espera respuestas el que conecta
ESPERA = 120  # segundos que se queda abierto
MAX_FALLOS = 5
MAX_CUERPO = 120_000_000
MAX_INICIAL = 1_000_000  # antes de la primera petición autenticada
_UNA = threading.Lock()
GANCHOS = {"bloqueo": threading.Lock(), "recargar": lambda: None}  # web/server.py pone su LOCK y recargar()
ESTADO = {"esperando": False, "direccion": "", "codigo": "", "hasta": 0, "fallos": 0, "conectando": False,
          "log": [], "error": None, "resultado": None, "apk_listo": None, "pedir_direccion": False}
_SRV = {"srv": None, "ks": None, "sal": b"", "ultimo_id": 0}


def _android():
    import os
    return bool(os.environ.get("CHRONIFY_ANDROID"))


def ip_local():
    """IP de este dispositivo en la red de casa (no envía nada: solo pregunta la ruta)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


# ---------- descubrimiento en la red local (UDP) ----------

class SinDescubrir(RuntimeError):
    """Nadie ha contestado a la pregunta por la red: hay que escribir la dirección."""


def nombre_dispositivo():
    return "Android" if _android() else "PC"


def _destinos(puerto=None):
    """A dónde se manda la pregunta: difusión general y la de cada red de este equipo (supuesta /24: en Windows la
    general solo sale por una tarjeta de red)."""
    puerto = puerto or PUERTO_DESCUBRIR
    ips = {ip_local()}
    try:
        ips |= {i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)}
    except OSError:
        pass
    redes = sorted({ip.rsplit(".", 1)[0] + ".255" for ip in ips if ip.count(".") == 3 and not ip.startswith("127.")})
    return [("255.255.255.255", puerto), *((r, puerto) for r in redes)]


def _anuncio(puerto_tcp):
    from core.version import VERSION
    return ANUNCIO + json.dumps({"app": "chronify", "version": VERSION, "puerto": puerto_tcp,
                                 "nombre": nombre_dispositivo()}).encode()


def _contestar(srv, puerto_tcp):
    """Mientras se recibe: contesta a las preguntas de la red con el anuncio (solo a quien pregunta)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("", PUERTO_DESCUBRIR))
    except OSError:
        s.close()
        return  # otro programa usa el puerto: el otro tendrá que escribir la dirección
    s.settimeout(0.5)
    try:
        while ESTADO["esperando"] and _SRV["srv"] is srv:
            try:
                datos, quien = s.recvfrom(256)
            except (socket.timeout, OSError):
                continue
            if datos == PREGUNTA:
                try:
                    s.sendto(_anuncio(puerto_tcp), quien)
                except OSError:
                    pass
    finally:
        s.close()


def descubrir(segundos=None, destinos=None):
    """Chronify que están recibiendo en la red: [{"direccion": "ip:puerto", "nombre", "version"}]. Pregunta por
    difusión cada medio segundo y recoge las respuestas."""
    segundos = DESCUBRIR_SEG if segundos is None else segundos
    destinos = destinos or _destinos()
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    s.settimeout(0.25)
    vistos, hasta, siguiente = {}, time.time() + segundos, 0
    try:
        while time.time() < hasta:
            if time.time() >= siguiente:
                for d in destinos:
                    try:
                        s.sendto(PREGUNTA, d)
                    except OSError:
                        pass
                siguiente = time.time() + 0.5
            try:
                datos, (ip, _) = s.recvfrom(1024)
            except (socket.timeout, OSError):
                continue
            if not datos.startswith(ANUNCIO):
                continue
            try:
                a = json.loads(datos[len(ANUNCIO):])
                puerto = int(a["puerto"])
            except (ValueError, KeyError, TypeError):
                continue
            if a.get("app") == "chronify" and 0 < puerto < 65536:
                vistos[f"{ip}:{puerto}"] = {"direccion": f"{ip}:{puerto}", "nombre": str(a.get("nombre", ""))[:20],
                                            "version": str(a.get("version", ""))[:20]}
    finally:
        s.close()
    return list(vistos.values())


# ---------- mensajes: cabecera JSON + "\n" + datos binarios, todo sellado ----------

def _empaquetar(cabecera, carga=b""):
    return json.dumps(cabecera, ensure_ascii=False).encode() + b"\n" + carga


def _desempaquetar(b):
    i = b.index(b"\n")
    return json.loads(b[:i]), b[i + 1:]


# ---------- quien espera ----------

def _info():
    from core.version import VERSION
    _, mtime = sincro.zip_reciente()
    return {"version": VERSION, "android": _android(), "zip": mtime}


def _atender(cab, carga):
    """Una operación del otro dispositivo. Devuelve (cabecera, carga) de la respuesta."""
    op = cab.get("op")
    if op == "hola":
        return _info(), b""
    if op == "datos":
        from core import escuchas  # sin el historial de escuchas si el otro ya tiene lo mismo
        return {}, json.dumps(escuchas.aligerar(sincro.datos(), cab.get("escuchas")), ensure_ascii=False).encode()
    if op == "recibir":
        with GANCHOS["bloqueo"]:
            cambios = sincro.recibir(json.loads(carga))
        return {"cambios": cambios}, b""
    if op == "zip_bajar":
        p, mtime = sincro.zip_reciente()
        return ({"nombre": p.name, "mtime": mtime}, p.read_bytes()) if p else ({"nombre": None}, b"")
    if op == "zip_subir":
        sincro.guardar_zip(cab.get("nombre", ""), carga, cab.get("mtime"))
        GANCHOS["recargar"]()
        return {"ok": True}, b""
    if op == "apk_bajar":  # el móvil pide la versión nueva al PC
        apk = sincro.apk_local()
        return ({"ok": True}, apk.read_bytes()) if apk else ({"ok": False}, b"")
    if op == "apk_subir":  # el PC pasa la versión nueva al móvil: se instala desde Ajustes
        if not _android():
            return {"ok": False}, b""
        (config.DATOS / "Chronify.apk").write_bytes(carga)
        ESTADO["apk_listo"] = cab.get("version")
        return {"ok": True}, b""
    if op == "fin":
        ESTADO["resultado"] = {"aqui": cab.get("alli", []), "alli": cab.get("aqui", []), "t": time.strftime("%d/%m %H:%M")}
        threading.Timer(0.5, parar).start()  # después de contestar
        return {"ok": True}, b""
    raise ValueError("operación desconocida")


class _Manejador(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _responder(self, codigo, cuerpo, tipo="application/octet-stream"):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        if self.path == "/wifi/sal" and ESTADO["esperando"]:  # la sal no es secreta
            return self._responder(200, json.dumps({"sal": _SRV["sal"].hex()}).encode(), "application/json")
        self._responder(404, b"")

    def do_POST(self):
        # Una petición cada vez (el protocolo va por turnos): nadie de la red puede llenar la memoria con muchas a la vez.
        with _UNA:
            self._post()

    def _post(self):
        n = int(self.headers.get("Content-Length") or 0)
        # Hasta que llegue la primera petición con el código bueno, solo cuerpos pequeños (el "hola" ocupa poco).
        tope = MAX_CUERPO if _SRV["ultimo_id"] else MAX_INICIAL
        if self.path != "/wifi" or not ESTADO["esperando"] or not 0 < n <= tope or time.time() > ESTADO["hasta"]:
            return self._responder(404, b"")
        ks = _SRV["ks"]  # la de esta petición (al terminar, "fin" cierra la espera y la borra)
        if not ks:
            return self._responder(404, b"")
        try:
            cab, carga = _desempaquetar(cifrado.abrir(ks, b"c", self.rfile.read(n)))
        except ValueError:
            ESTADO["fallos"] += 1
            if ESTADO["fallos"] >= MAX_FALLOS:
                ESTADO["error"] = "Demasiados intentos con un código incorrecto: se ha cerrado la espera"
                threading.Thread(target=parar, daemon=True).start()
            return self._responder(403, b"")
        # contra repeticiones: cada petición lleva un número mayor que la anterior y la hora
        ts = cab.get("ts")
        if not isinstance(cab.get("id"), int) or cab["id"] <= _SRV["ultimo_id"] or not isinstance(ts, (int, float)) \
                or abs(time.time() - ts) > 300:
            return self._responder(409, b"")
        _SRV["ultimo_id"] = cab["id"]
        ESTADO["hasta"] = max(ESTADO["hasta"], time.time() + 60)  # mientras se sincroniza no se corta
        try:
            rc, rcarga = _atender(cab, carga)
            rc["id"] = cab["id"]
        except Exception as e:  # noqa: BLE001 — se le cuenta al otro lado
            rc, rcarga = {"id": cab["id"], "error": str(e)}, b""
        self._responder(200, cifrado.sellar(ks, b"s", _empaquetar(rc, rcarga)))


def esperar():
    """Abre la espera (2 min): devuelve el estado con la dirección y el código que hay que escribir en el otro."""
    parar()
    codigo, sal = cifrado.codigo_nuevo(), secrets.token_bytes(16)
    _SRV.update(ks=cifrado.claves(codigo, sal), sal=sal, ultimo_id=0)
    for puerto in PUERTOS:
        try:
            srv = ThreadingHTTPServer(("0.0.0.0", puerto), _Manejador)
            break
        except OSError:
            continue
    else:
        raise RuntimeError("No hay ningún puerto libre para esperar la conexión")
    _SRV["srv"] = srv
    ESTADO.update(esperando=True, direccion=f"{ip_local()}:{puerto}", codigo=codigo, hasta=time.time() + ESPERA,
                  fallos=0, error=None, resultado=None, pedir_direccion=False)
    threading.Thread(target=srv.serve_forever, daemon=True, name="wifi").start()
    threading.Thread(target=_contestar, args=(srv, puerto), daemon=True, name="wifi-descubrir").start()
    threading.Thread(target=_vigilar, daemon=True).start()
    return estado()


def _vigilar():
    while ESTADO["esperando"]:
        if time.time() > ESTADO["hasta"]:
            if not ESTADO["resultado"]:
                ESTADO["error"] = ESTADO["error"] or "Se acabó el tiempo sin que se conectara nadie"
            parar()
            return
        time.sleep(1)


def parar():
    srv = _SRV["srv"]
    _SRV.update(srv=None, ks=None)
    ESTADO.update(esperando=False, codigo="")
    if srv:
        srv.shutdown()
        srv.server_close()


def estado():
    return {**{k: v for k, v in ESTADO.items() if k != "hasta"},
            "quedan": max(0, int(ESTADO["hasta"] - time.time())) if ESTADO["esperando"] else 0}


# ---------- quien conecta ----------

def conectar(direccion, codigo, log=print):
    """Sincroniza con el dispositivo que recibe en 'direccion' (IP:puerto). Sin dirección, lo busca en la red
    (descubrir) y, si no encuentra a nadie, lanza SinDescubrir. Devuelve {aqui, alli, t, direccion}."""
    direccion = (direccion or "").strip()
    if direccion:
        return _conectar(direccion, codigo, log)
    log("Buscando el otro dispositivo en la red…")
    hallados = descubrir()
    if not hallados:
        raise SinDescubrir("No encuentro el otro dispositivo en la red: escribe la dirección que enseña")
    error = None
    for h in hallados:  # normalmente uno; con varios, el que acepte el código
        try:
            return _conectar(h["direccion"], codigo, log)
        except RuntimeError as e:
            error = e
            if str(e) != "Código incorrecto":
                raise
    raise error


def _conectar(direccion, codigo, log):
    from core.version import VERSION
    direccion = direccion.strip().removeprefix("http://").rstrip("/")
    if ":" not in direccion:
        direccion += f":{PUERTOS[0]}"
    base = f"http://{direccion}"
    log(f"Conectando con {direccion}…")
    try:
        with urlopen(base + "/wifi/sal", timeout=10) as r:
            sal = bytes.fromhex(json.load(r)["sal"])
    except OSError:
        raise RuntimeError(f"No encuentro Chronify esperando en {direccion}: comprueba la dirección y que los dos estéis "
                           "en el mismo Wi-Fi, y que el otro siga esperando")
    ks = cifrado.claves(codigo, sal)
    contador = [int(time.time() * 1000)]

    def pedir(op, extra=None, carga=b"", timeout=60):
        contador[0] += 1
        cab = {"op": op, "id": contador[0], "ts": time.time(), **(extra or {})}
        req = Request(base + "/wifi", data=cifrado.sellar(ks, b"c", _empaquetar(cab, carga)), method="POST",
                      headers={"Content-Type": "application/octet-stream"})
        try:
            with urlopen(req, timeout=timeout) as r:
                rc, rcarga = _desempaquetar(cifrado.abrir(ks, b"s", r.read()))
        except OSError as e:
            if getattr(e, "code", None) == 403:
                raise RuntimeError("Código incorrecto")
            raise RuntimeError(f"Se cortó la conexión ({e})")
        if rc.get("id") != cab["id"]:
            raise RuntimeError("Respuesta que no corresponde a la petición")
        if rc.get("error"):
            raise RuntimeError(f"El otro dispositivo dice: {rc['error']}")
        return rc, rcarga

    otro, _ = pedir("hola")
    log("Leyendo sus datos…")
    from core import escuchas
    _, b = pedir("datos", {"escuchas": escuchas.cargar().huella()}, timeout=180)
    suyos = json.loads(b)
    with GANCHOS["bloqueo"]:
        aqui = sincro.recibir(suyos)
    log("Pasándole los datos de aquí…")
    mios = escuchas.aligerar(sincro.datos(), (suyos.get("escuchas") or {}).get("huella"))
    alli = pedir("recibir", carga=json.dumps(mios, ensure_ascii=False).encode(), timeout=180)[0].get("cambios", [])

    p, mtime = sincro.zip_reciente()
    if p and mtime > (otro.get("zip") or 0) + 1:
        log(f"Pasándole el zip de Exportify ({p.name})…")
        pedir("zip_subir", {"nombre": p.name, "mtime": mtime}, p.read_bytes(), timeout=300)
        alli.append("zip de Exportify")
    elif (otro.get("zip") or 0) > mtime + 1:
        log("Trayendo su zip de Exportify, más nuevo…")
        rc, z = pedir("zip_bajar", timeout=300)
        if rc.get("nombre") and z:
            sincro.guardar_zip(rc["nombre"], z, rc.get("mtime"))
            GANCHOS["recargar"]()
            aqui.append("zip de Exportify")

    # versión de la app: el móvil recibe la más nueva y se instala desde la propia app (Ajustes)
    mia, suya = actualizar.version_tupla(VERSION), actualizar.version_tupla(otro.get("version", "0"))
    if otro.get("android") and not _android() and mia > suya and sincro.apk_local():
        log(f"Pasándole Chronify v{VERSION} (unos 25 MB)…")
        pedir("apk_subir", {"version": VERSION}, sincro.apk_local().read_bytes(), timeout=600)
        alli.insert(0, f"Chronify v{VERSION} (instálala allí desde Ajustes)")
    elif _android() and not otro.get("android") and suya > mia:
        log(f"Trayendo Chronify v{otro['version']} (unos 25 MB)…")
        rc, apk = pedir("apk_bajar", timeout=600)
        if rc.get("ok") and apk:
            (config.DATOS / "Chronify.apk").write_bytes(apk)
            ESTADO["apk_listo"] = otro["version"]
            aqui.insert(0, f"Chronify v{otro['version']} (pulsa Instalar)")

    pedir("fin", {"aqui": aqui, "alli": alli})
    return {"aqui": aqui, "alli": alli, "t": time.strftime("%d/%m %H:%M"), "direccion": direccion}
