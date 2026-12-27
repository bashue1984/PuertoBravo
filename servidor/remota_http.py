"""Lo justo de HTTP/1.1 para la administración remota, con límites en todo lo que llega.

El servidor solo usa la biblioteca de serie, y el http.server de Python no es para exponerlo: aquí se lee la petición con
topes de tamaño y de tiempo, se rechaza lo que sea ambiguo (dos longitudes, trozos, líneas dobladas) y cada respuesta
sale con las cabeceras de seguridad puestas. No hay redirecciones, ni archivos por su ruta, ni nada que dependa de lo que
diga la petición más allá de su método, su camino y su cuerpo.
"""
import asyncio
import json

MAX_CABECERA = 8 * 1024           # la primera línea y todas las cabeceras juntas
MAX_CABECERAS = 50
ESPERA_CABECERA = 10.0            # segundos para mandar la cabecera, una vez empezada
ESPERA_CUERPO = 15.0
ESPERA_RESPUESTA = 20.0           # segundos para que quien pide recoja la respuesta
OCIOSA = 90.0                     # una conexión abierta sin pedir nada se cierra a los tantos segundos
OCIOSA_SIN_SESION = 15.0          # y mucho antes si no es de alguien que ya ha entrado
TEXTOS_ESTADO = {200: "OK", 204: "No Content", 400: "Bad Request", 401: "Unauthorized", 403: "Forbidden", 404: "Not Found", 405: "Method Not Allowed",
                 408: "Request Timeout", 411: "Length Required", 413: "Content Too Large", 415: "Unsupported Media Type", 429: "Too Many Requests",
                 431: "Request Header Fields Too Large", 500: "Internal Server Error", 503: "Service Unavailable", 505: "HTTP Version Not Supported"}
SEGURIDAD = (
    ("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; form-action 'self'; base-uri 'none'; "
                                "frame-ancestors 'none'; require-trusted-types-for 'script'; trusted-types 'none'"),
    ("X-Frame-Options", "DENY"),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"),
    ("Cache-Control", "no-store"),
    ("Cross-Origin-Opener-Policy", "same-origin"),
    ("Cross-Origin-Resource-Policy", "same-origin"),
    ("Permissions-Policy", "camera=(), geolocation=(), microphone=(), payment=(), usb=()"),
    ("X-Robots-Tag", "noindex, nofollow"),
)
_DE_NOMBRE = frozenset("!#$%&'*+-.^_`|~0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")


class ErrorHTTP(Exception):
    """La petición no se atiende. Tras una mal formada se cierra la conexión: no se sabe dónde empieza la siguiente."""

    def __init__(self, estado, codigo="peticion"):
        super().__init__(codigo)
        self.estado, self.codigo = estado, codigo


class Peticion:
    __slots__ = ("metodo", "camino", "cabeceras", "largo", "cerrar")

    def __init__(self, metodo, camino, cabeceras, largo, cerrar):
        self.metodo, self.camino, self.cabeceras, self.largo, self.cerrar = metodo, camino, cabeceras, largo, cerrar

    def galleta(self, nombre):
        """El valor de una galleta, o "". Si viene repetida no vale ninguna."""
        valores = [v.strip() for k, sep, v in (x.partition("=") for x in self.cabeceras.get("cookie", "").split(";")) if sep and k.strip() == nombre]
        return valores[0] if len(valores) == 1 and len(valores[0]) <= 200 else ""


def _entender(bruto):
    try:
        lineas = bruto[:-4].decode("ascii").split("\r\n")
    except UnicodeDecodeError:
        raise ErrorHTTP(400)
    partes = lineas[0].split(" ")
    if len(partes) != 3 or not partes[0].isalpha() or not partes[1].startswith("/"):
        raise ErrorHTTP(400)
    if partes[2] not in ("HTTP/1.1", "HTTP/1.0"):
        raise ErrorHTTP(505 if partes[2].startswith("HTTP/") else 400)
    if len(lineas) - 1 > MAX_CABECERAS:
        raise ErrorHTTP(431)
    cabeceras = {}
    for linea in lineas[1:]:
        nombre, sep, valor = linea.partition(":")
        if not sep or not nombre or not set(nombre) <= _DE_NOMBRE or any(ord(c) < 32 and c != "\t" or ord(c) == 127 for c in valor):
            raise ErrorHTTP(400)
        nombre = nombre.lower()
        if nombre in cabeceras:
            if nombre in ("content-length", "host", "origin", "content-type", "x-csrf", "transfer-encoding"):
                raise ErrorHTTP(400)
            cabeceras[nombre] += ("; " if nombre == "cookie" else ", ") + valor.strip()
        else:
            cabeceras[nombre] = valor.strip()
    if "transfer-encoding" in cabeceras or "upgrade" in cabeceras and "http2" in cabeceras["upgrade"].lower():
        raise ErrorHTTP(400)
    if partes[2] == "HTTP/1.1" and not cabeceras.get("host"):
        raise ErrorHTTP(400)
    largo = cabeceras.get("content-length", "0")
    if not (largo.isascii() and largo.isdigit() and len(largo) <= 10):
        raise ErrorHTTP(400)
    cerrar = partes[2] == "HTTP/1.0" or "close" in cabeceras.get("connection", "").lower()
    return Peticion(partes[0], partes[1].split("?", 1)[0].split("#", 1)[0], cabeceras, int(largo), cerrar)


async def tirar(lector, cuanto, tope, segundos=ESPERA_CUERPO):
    """Lee y olvida lo que no hacía falta. Devuelve si se ha leído entero."""
    async def leer_todo():
        queda = cuanto
        while queda > 0:
            trozo = await lector.read(min(queda, 65536))
            if not trozo:
                return False
            queda -= len(trozo)
        return True
    if cuanto > tope:
        return False
    try:
        return await asyncio.wait_for(leer_todo(), segundos)
    except asyncio.TimeoutError:
        return False


async def leer(lector, ociosa=OCIOSA):
    """La cabecera de la petición siguiente, o None si quien estaba al otro lado se ha ido o no pide nada."""
    try:
        primero = await asyncio.wait_for(lector.read(1), ociosa)
    except asyncio.TimeoutError:
        return None
    if not primero:
        return None
    try:
        resto = await asyncio.wait_for(lector.readuntil(b"\r\n\r\n"), ESPERA_CABECERA)
    except asyncio.TimeoutError:
        raise ErrorHTTP(408)
    except asyncio.LimitOverrunError:
        raise ErrorHTTP(431)
    except asyncio.IncompleteReadError:
        return None
    if len(resto) >= MAX_CABECERA:
        raise ErrorHTTP(431)
    return _entender(primero + resto)


async def cuerpo(lector, peticion, tope):
    """El cuerpo, que tiene que ser un objeto JSON y no pasar del tope: se mira antes de leer nada."""
    if peticion.cabeceras.get("content-type", "").split(";")[0].strip().lower() != "application/json":
        raise ErrorHTTP(415)
    if "content-length" not in peticion.cabeceras:
        raise ErrorHTTP(411)
    if peticion.largo > tope:
        raise ErrorHTTP(413, "grande")
    try:
        bruto = await asyncio.wait_for(lector.readexactly(peticion.largo), ESPERA_CUERPO)
    except asyncio.TimeoutError:
        raise ErrorHTTP(408)
    except asyncio.IncompleteReadError:
        raise ErrorHTTP(400)
    peticion.largo = 0
    try:
        d = json.loads(bruto.decode("utf-8"), parse_constant=_no_vale)
    except (ValueError, RecursionError):                       # UnicodeDecodeError es un ValueError
        raise ErrorHTTP(400, "json")
    if not isinstance(d, dict):
        raise ErrorHTTP(400, "json")
    return d


def _no_vale(nombre):
    raise ValueError(nombre)


def respuesta(estado, contenido=b"", tipo="text/plain; charset=utf-8", cerrar=False, extra=()):
    """La respuesta entera, en bytes. ``extra``: cabeceras propias de esta respuesta, escritas por el servidor."""
    lineas = ["HTTP/1.1 %d %s" % (estado, TEXTOS_ESTADO.get(estado, "Error"))]
    lineas += ["%s: %s" % kv for kv in SEGURIDAD + tuple(extra)]
    if estado != 204:
        lineas += ["Content-Type: " + tipo, "Content-Length: %d" % len(contenido)]
    lineas.append("Connection: " + ("close" if cerrar else "keep-alive"))
    return ("\r\n".join(lineas) + "\r\n\r\n").encode("ascii") + contenido


def respuesta_json(estado, objeto, cerrar=False, extra=()):
    return respuesta(estado, json.dumps(objeto, ensure_ascii=False).encode("utf-8", "replace"), "application/json; charset=utf-8", cerrar, extra)
