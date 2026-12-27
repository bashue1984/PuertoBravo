"""Quién puede entrar en la administración remota: la clave, los intentos y las sesiones.

- La clave no se guarda: en administracion.json, dentro de la carpeta de datos, solo queda su resumen con sal, hecho con
  scrypt (o con PBKDF2 si el Python de esa máquina no trae scrypt). Ese archivo no va en las copias de seguridad.
- Se pone de tres maneras: desde el panel de Windows, con «python -m servidor --clave-administracion», o, sin órdenes,
  dejando un archivo clave_administracion.txt en la carpeta de datos: el servidor guarda el resumen y borra el archivo.
- Tras unos cuantos fallos, la dirección desde la que se prueba queda bloqueada un rato. El intento se apunta antes de
  comprobar la clave, para que no sirva de nada mandar muchos a la vez.
- Las sesiones viven solo en memoria, y de cada una se guarda el resumen de su identificador, no el identificador.

Solo la biblioteca de serie.
"""
import hashlib
import hmac
import ipaddress
import json
import os
import secrets
import time
import unicodedata

from .idioma import tr

ARCHIVO = "administracion.json"
ARCHIVO_CLAVE = "clave_administracion.txt"
MIN_CLAVE, MAX_CLAVE = 12, 200
SCRYPT = {"n": 2 ** 15, "r": 8, "p": 1}
VUELTAS_PBKDF2 = 600000
MAX_APUNTES = 4000                # direcciones con fallos que se recuerdan a la vez
MAX_SESIONES = 16


# ------------------------------------------------------------------ la clave
def normal(clave):
    """La clave en una sola forma: una letra con tilde se puede escribir de dos maneras según el sistema."""
    return unicodedata.normalize("NFC", str(clave))


def problema_de_clave(clave):
    """Por qué no vale una clave nueva, o None si vale."""
    c = normal(clave)
    if len(c) < MIN_CLAVE:
        return tr("La clave tiene que tener al menos %d letras.") % MIN_CLAVE
    if len(c) > MAX_CLAVE:
        return tr("La clave no puede tener más de %d letras.") % MAX_CLAVE
    if any(not x.isprintable() for x in c):
        return tr("La clave no puede llevar saltos de línea ni tabuladores.")
    if len(set(c.lower())) < 6:
        return tr("La clave repite demasiado las mismas letras: usa al menos seis distintas.")
    return None


def _resumen(clave, d):
    sal, datos = bytes.fromhex(d["sal"]), normal(clave).encode("utf-8")
    if d["metodo"] == "scrypt":
        n, r, p = int(d["n"]), int(d["r"]), int(d["p"])
        return hashlib.scrypt(datos, salt=sal, n=n, r=r, p=p, maxmem=256 * n * r, dklen=32)
    return hashlib.pbkdf2_hmac("sha256", datos, sal, int(d["vueltas"]))


def resumir(clave):
    """El resumen de una clave, con todo lo que hace falta para volver a calcularlo."""
    d = {"sal": secrets.token_hex(16)}
    if hasattr(hashlib, "scrypt"):
        d.update(SCRYPT, metodo="scrypt")
    else:
        d.update(metodo="pbkdf2", vueltas=VUELTAS_PBKDF2)
    d["resumen"] = _resumen(clave, d).hex()
    return d


def comprobar(clave, guardado):
    """¿Es esta la clave? Tarda a propósito (unas décimas): se llama fuera del hilo del servidor."""
    return hmac.compare_digest(_resumen(clave, guardado), bytes.fromhex(guardado["resumen"]))


def _valido(d):
    try:
        if d["metodo"] == "scrypt":
            vale = 2 ** 14 <= int(d["n"]) <= 2 ** 20 and 1 <= int(d["r"]) <= 32 and 1 <= int(d["p"]) <= 8
        else:
            vale = d["metodo"] == "pbkdf2" and 100000 <= int(d["vueltas"]) <= 10 ** 8
        return vale and len(bytes.fromhex(d["sal"])) >= 16 and len(bytes.fromhex(d["resumen"])) == 32
    except (KeyError, TypeError, ValueError):
        return False


def leer(datos):
    """El resumen guardado, o None si aún no hay clave. ValueError si el archivo está pero no se entiende."""
    try:
        with open(os.path.join(datos, ARCHIVO), encoding="utf-8") as f:
            d = json.load(f)
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as e:
        raise ValueError(tr("No se puede leer %s: %s") % (ARCHIVO, e))
    if not isinstance(d, dict) or not _valido(d):
        raise ValueError(tr("El archivo %s está dañado: pon la clave otra vez.") % ARCHIVO)
    return d


def poner(datos, clave):
    """Guarda el resumen de una clave nueva. ValueError, con la explicación, si la clave no vale."""
    problema = problema_de_clave(clave)
    if problema:
        raise ValueError(problema)
    os.makedirs(datos, exist_ok=True)
    ruta = os.path.join(datos, ARCHIVO)
    temporal = "%s.%s.tmp" % (ruta, secrets.token_hex(4))
    texto = json.dumps(resumir(clave))
    with os.fdopen(os.open(temporal, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:
        f.write(texto)
        f.flush()
        os.fsync(f.fileno())
    if hasattr(os, "chown") and os.geteuid() == 0:            # puesta por root (docker exec): que la pueda leer el servidor
        st = os.stat(datos)
        os.chown(temporal, st.st_uid, st.st_gid)
    os.replace(temporal, ruta)


def recoger(datos):
    """Si hay un archivo clave_administracion.txt, toma de él la clave y lo borra. Devuelve qué ha pasado, para el
    registro, o "" si no había nada. El archivo se borra antes de dar la clave por buena, y también si no vale: lleva una
    clave a la vista. Si no se deja borrar, no se usa."""
    ruta = os.path.join(datos, ARCHIVO_CLAVE)
    if not os.path.isfile(ruta):
        return ""
    try:
        with open(ruta, "rb") as f:
            bruto = f.read(4096)
        os.remove(ruta)
    except OSError as e:
        return tr("No se puede leer y borrar %s, así que no se usa esa clave: %s") % (ARCHIVO_CLAVE, e)
    try:
        texto = bruto.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = bruto.decode("cp1252", errors="replace")
    clave = (texto.strip().splitlines() or [""])[0].strip()
    try:
        poner(datos, clave)
    except (ValueError, OSError) as e:
        return tr("La clave de %s no vale y no se ha puesto. El archivo se ha borrado. %s") % (ARCHIVO_CLAVE, e)
    return tr("Clave de la administración remota puesta desde %s. El archivo se ha borrado.") % ARCHIVO_CLAVE


# ------------------------------------------------------------------ las direcciones
def direccion(texto):
    """La dirección de red de quien se conecta, o None. Una IPv4 escrita como IPv6 es la misma IPv4."""
    try:
        ip = ipaddress.ip_address(str(texto).split("%")[0])
    except ValueError:
        return None
    return getattr(ip, "ipv4_mapped", None) or ip


def origen(texto):
    """Lo que se cuenta como un mismo sitio: la dirección IPv4, o la red /64 entera en IPv6, que es la de una sola casa."""
    ip = direccion(texto)
    if ip is None:
        return "?"
    return str(ipaddress.ip_network("%s/64" % ip, strict=False)) if ip.version == 6 else str(ip)


def redes(texto):
    """Las direcciones o redes de una lista separada por comas. ValueError si alguna no lo es."""
    return [ipaddress.ip_network(x.strip(), strict=False) for x in str(texto or "").split(",") if x.strip()]


def es_de_aqui(interfaz):
    """¿Es una dirección a la que solo se llega desde este mismo equipo?"""
    ip = direccion(interfaz)
    return ip is not None and ip.is_loopback


class Intentos:
    """Los fallos al entrar de cada dirección, y hasta cuándo queda bloqueada."""

    def __init__(self, reloj=time.monotonic):
        self.reloj = reloj
        self._de = {}                            # origen -> [fallos, momento del primero, bloqueado hasta]

    def espera(self, quien):
        """Los segundos que le quedan de bloqueo, o 0."""
        d = self._de.get(quien)
        return max(0, int(d[2] - self.reloj()) + 1) if d and d[2] > self.reloj() else 0

    def apuntar(self, quien, tope, segundos):
        """Un intento más. Se llama antes de comprobar la clave. Devuelve si con este queda bloqueado."""
        ahora = self.reloj()
        d = self._de.get(quien)
        if d is None or (ahora - d[1] > segundos and d[2] <= ahora):
            if d is None and len(self._de) >= MAX_APUNTES:
                self._podar(ahora, segundos)
            d = self._de[quien] = [0, ahora, 0.0]
        d[0] += 1
        if d[0] >= tope:
            d[2] = ahora + segundos
            return True
        return False

    def acierto(self, quien):
        self._de.pop(quien, None)

    def _podar(self, ahora, segundos):
        """Olvida lo que ya no cuenta; si aun así está lleno, la mitad más antigua de quienes no están bloqueados."""
        self._de = {k: d for k, d in self._de.items() if d[2] > ahora or ahora - d[1] <= segundos}
        if len(self._de) >= MAX_APUNTES:
            por_edad = sorted(self._de, key=lambda k: (self._de[k][2] > ahora, self._de[k][1]))
            for k in por_edad[:MAX_APUNTES // 2]:
                del self._de[k]


class Ritmo:
    """Cuántas peticiones por minuto puede hacer cada dirección. Admite un arranque rápido de la mitad del tope."""

    def __init__(self, reloj=time.monotonic):
        self.reloj = reloj
        self._de = {}                            # origen -> [fichas, momento]

    def pasa(self, quien, por_minuto):
        ahora = self.reloj()
        tope = max(10.0, por_minuto / 2.0)
        if len(self._de) >= MAX_APUNTES and quien not in self._de:
            self._de = {k: d for k, d in self._de.items() if ahora - d[1] < 60}
            if len(self._de) >= MAX_APUNTES:
                return False
        d = self._de.setdefault(quien, [tope, ahora])
        d[0] = min(tope, d[0] + (ahora - d[1]) * por_minuto / 60.0)
        d[1] = ahora
        if d[0] < 1:
            return False
        d[0] -= 1
        return True


# ------------------------------------------------------------------ las sesiones
class Sesion:
    __slots__ = ("csrf", "creada", "usada", "cliente", "numero")

    def __init__(self, ahora, cliente, numero):
        self.csrf = secrets.token_urlsafe(32)
        self.creada = self.usada = ahora
        self.cliente, self.numero = cliente, numero


class Sesiones:
    def __init__(self, reloj=time.monotonic):
        self.reloj = reloj
        self._de = {}                            # resumen del identificador -> Sesion
        self._caducadas = []                     # resúmenes de las que caducaron hace poco, para poder decirlo
        self._n = 0

    @staticmethod
    def _clave(ident):
        return hashlib.sha256(str(ident).encode("utf-8", "replace")).hexdigest()

    def crear(self, cliente):
        """Abre una sesión. Devuelve (identificador, Sesion). Si hay demasiadas, se cierra la que lleva más sin usarse."""
        while len(self._de) >= MAX_SESIONES:
            del self._de[min(self._de, key=lambda k: self._de[k].usada)]
        ident = secrets.token_urlsafe(32)
        self._n += 1
        s = self._de[self._clave(ident)] = Sesion(self.reloj(), cliente, self._n)
        return ident, s

    def buscar(self, ident, inactiva, total, renovar=True):
        """(Sesion, "") o (None, «caducada» o «sin_sesion»). ``inactiva`` y ``total``, en segundos. Lo que la página o el
        panel piden solos, sin que nadie toque nada, no la renueva."""
        k = self._clave(ident)
        s = self._de.get(k)
        if s is None:
            return None, "caducada" if k in self._caducadas else "sin_sesion"
        ahora = self.reloj()
        if ahora - s.usada > inactiva or ahora - s.creada > total:
            del self._de[k]
            self._caducadas = (self._caducadas + [k])[-50:]
            return None, "caducada"
        if renovar:
            s.usada = ahora
        return s, ""

    def queda(self, s, inactiva, total):
        """Los segundos que le quedan a una sesión si nadie hace nada."""
        ahora = self.reloj()
        return max(0, int(min(s.usada + inactiva, s.creada + total) - ahora))

    def cerrar(self, ident):
        return self._de.pop(self._clave(ident), None)

    def cerrar_todas(self, menos=None):
        """Cierra todas, menos una si se dice. Devuelve cuántas."""
        fuera = [k for k, s in self._de.items() if s is not menos]
        for k in fuera:
            del self._de[k]
        return len(fuera)

    def __len__(self):
        return len(self._de)
