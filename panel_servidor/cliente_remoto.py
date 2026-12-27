"""Hablar con la administración remota de un servidor de otro equipo (servidor/remota.py), sin ventanas.

- El certificado del servidor es suyo, sin ninguna autoridad detrás: lo que se comprueba es su huella. La primera vez hay
  que darla por buena; si un día es otra, no se manda nada (ni la clave) hasta que quien administra lo decida.
- La huella se comprueba en cada conexión, antes de escribir nada en ella.
- Sin cifrar solo se habla con este mismo equipo.
- La libreta guarda los servidores. La clave, solo si se pide, y protegida con la cuenta de Windows (juego/dpapi.py).
"""
from juego.i18n import tr
import base64
import hashlib
import hmac
import http.client
import ipaddress
import json
import os
import re
import ssl

from juego import dpapi

PUERTO = 47830
MAX_RESPUESTA = 32 * 1024 * 1024
ARCHIVO = "servidores_remotos.json"


class ErrorRemoto(Exception):
    """No se ha podido: ``codigo`` dice de qué clase es («red», «huella», «clave», «bloqueo», «caducada», «sin_sesion»...)."""

    def __init__(self, codigo, texto):
        super().__init__(texto)
        self.codigo = codigo


class HuellaDistinta(ErrorRemoto):
    """La huella no se conoce todavía (``antes`` vacía) o no es la guardada."""

    def __init__(self, antes, ahora):
        super().__init__("huella", tr("La huella del certificado del servidor no es la que estaba guardada.") if antes else
                         tr("Es la primera vez que te conectas a ese servidor y todavía no se conoce la huella de su certificado."))
        self.antes, self.ahora = antes, ahora


def entender_direccion(texto, puerto=PUERTO):
    """(equipo, puerto) de lo que se escribe: un nombre, una dirección, con o sin https:// delante y puerto detrás.
    ValueError si no se entiende."""
    t = str(texto).strip()
    t = re.sub(r"^https?://", "", t, flags=re.I).split("/", 1)[0]
    m = re.fullmatch(r"\[([0-9A-Fa-f:.%]+)\](?::(\d{1,5}))?", t) or re.fullmatch(r"([^:\s\[\]@]+)(?::(\d{1,5}))?", t)
    if m:
        equipo, suyo = m.group(1), m.group(2)
    else:
        try:
            equipo, suyo = str(ipaddress.IPv6Address(t)), None
        except ValueError:
            raise ValueError(tr("Esa dirección no se entiende. Escribe un nombre o una dirección, como 192.168.1.20 o casa.ejemplo.net."))
    n = int(suyo or puerto)
    if not 1 <= n <= 65535:
        raise ValueError(tr("El puerto tiene que estar entre 1 y 65535."))
    return equipo, n


def es_este_equipo(equipo):
    try:
        return ipaddress.ip_address(equipo).is_loopback
    except ValueError:
        return equipo.lower() == "localhost"


def huella_legible(huella):
    """La huella en grupos de cuatro, para compararla de viva voz o en braille."""
    return " ".join(huella[i:i + 4] for i in range(0, len(huella), 4))


class ClienteRemoto:
    """Una conexión con la administración de un servidor. Se usa desde un solo hilo."""

    def __init__(self, equipo, puerto, huella="", cifrado=True, espera=10.0):
        if not cifrado and not es_este_equipo(equipo):
            raise ErrorRemoto("sin_cifrar", tr("Sin cifrar solo se puede administrar un servidor de este mismo equipo."))
        self.equipo, self.puerto, self.huella, self.cifrado, self.espera = equipo, int(puerto), huella, cifrado, espera
        self._con = None
        self._galleta = self._csrf = ""
        self.sesion = None                       # lo que dijo el servidor al entrar

    # ------------------------------------------------------------------ la conexión
    def _conectar(self):
        if not self.cifrado:
            con = http.client.HTTPConnection(self.equipo, self.puerto, timeout=self.espera)
            con.auto_open = 0
            con.connect()
            return con
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        ctx.check_hostname = False               # se comprueba la huella, que es más estricto que el nombre
        ctx.verify_mode = ssl.CERT_NONE
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        con = http.client.HTTPSConnection(self.equipo, self.puerto, timeout=self.espera, context=ctx)
        con.auto_open = 0                        # que http.client no abra otra por su cuenta, sin comprobar la huella
        buena = False
        try:
            con.connect()
            vista = hashlib.sha256(con.sock.getpeercert(True)).hexdigest()
            buena = bool(self.huella) and hmac.compare_digest(vista, self.huella)
            if not buena:
                raise HuellaDistinta(self.huella, vista)
        finally:
            if not buena:
                con.close()
        return con

    def cerrar(self):
        if self._con is not None:
            self._con.close()
            self._con = None

    def _pedir(self, camino, cuerpo, repetible=False):
        """Un POST y su respuesta. Si la conexión que había se había cerrado, se repite solo lo que se puede repetir: de
        lo demás no se sabe si el servidor llegó a hacerlo, y se dice."""
        bruto = json.dumps(cuerpo).encode("utf-8")
        cabeceras = {"Content-Type": "application/json", "X-CSRF": self._csrf}
        if self._galleta:
            cabeceras["Cookie"] = self._galleta
        reusada = self._con is not None
        mandado = False
        try:
            if self._con is None:
                self._con = self._conectar()
            self._con.request("POST", camino, body=bruto, headers=cabeceras)
            mandado = True
            r = self._con.getresponse()
            datos = r.read(MAX_RESPUESTA + 1)
            galleta = r.getheader("Set-Cookie")
            if r.will_close:
                self.cerrar()
        except HuellaDistinta:
            self.cerrar()
            raise
        except (OSError, http.client.HTTPException) as e:      # ssl.SSLError y el tiempo agotado son OSError
            self.cerrar()
            if reusada and repetible:
                return self._pedir(camino, cuerpo)
            if mandado and not repetible:
                raise ErrorRemoto("red", tr("Se ha cortado la conexión antes de que el servidor contestara: puede que lo haya hecho. Compruébalo antes de "
                                            "repetirlo."))
            raise ErrorRemoto("red", tr("No hay conexión con el servidor: %s") % (e or type(e).__name__))
        try:
            if len(datos) > MAX_RESPUESTA:
                raise ValueError("larga")
            d = json.loads(datos.decode("utf-8"))
            if not isinstance(d, dict):
                raise ValueError("no es un objeto")
        except (ValueError, RecursionError):
            self.cerrar()
            raise ErrorRemoto("otro", tr("Lo que contesta en esa dirección no es la administración de un servidor de Puerto Bravo."))
        if galleta:
            self._galleta = galleta.split(";", 1)[0]
        if not d.get("ok"):
            raise ErrorRemoto(str(d.get("codigo") or "otro"), str(d.get("texto") or tr("El servidor no lo ha hecho.")))
        return d

    # ------------------------------------------------------------------ lo que se pide
    def entrar(self, clave):
        self._galleta = self._csrf = ""
        d = self._pedir("/api/entrar", {"clave": clave, "cliente": "panel"})
        self._csrf = str(d.get("csrf") or "")
        self.sesion = d
        return d

    def accion(self, nombre, datos=None, sola=False):
        """Hace una acción de servidor/acciones.py. ``sola``: la pide el panel por su cuenta y no alarga la sesión."""
        return self._pedir("/api/accion", {"accion": nombre, "datos": datos or {}, "sola": sola}, repetible=sola)

    def cambiar_clave(self, actual, nueva):
        return self._pedir("/api/clave", {"actual": actual, "nueva": nueva})

    def salir(self):
        try:
            if self._galleta:
                self._pedir("/api/salir", {})
        except ErrorRemoto:
            pass                                 # si no hay conexión, la sesión caduca sola en el servidor
        self._galleta = self._csrf = ""
        self.cerrar()


# ------------------------------------------------------------------ la libreta
class Libreta:
    """Los servidores guardados: [{nombre, equipo, puerto, cifrado, huella, clave}]. ``clave``, protegida o vacía."""

    def __init__(self, carpeta):
        self.ruta = os.path.join(carpeta, ARCHIVO)
        self.aviso = ""                          # por qué no se ha podido leer, para decirlo
        self.servidores = self._leer()

    def _leer(self):
        try:
            with open(self.ruta, encoding="utf-8") as f:
                d = json.load(f)
            return [self._limpio(x) for x in d["servidores"]]
        except FileNotFoundError:
            return []
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            self.aviso = tr("No se ha podido leer la lista de servidores remotos: %s. Se ha guardado aparte, terminada en .danada, y se empieza otra.") % e
            try:
                os.replace(self.ruta, self.ruta + ".danada")
            except OSError:
                self.aviso = tr("No se ha podido leer la lista de servidores remotos: %s.") % e
            return []

    @staticmethod
    def _limpio(x):
        equipo, puerto = entender_direccion("[%s]" % x["equipo"] if ":" in x["equipo"] else x["equipo"], int(x["puerto"]))
        huella = str(x.get("huella") or "")
        if huella and not re.fullmatch(r"[0-9a-f]{64}", huella):
            raise ValueError("huella")
        return {"nombre": str(x["nombre"])[:60], "equipo": equipo, "puerto": puerto, "cifrado": bool(x.get("cifrado", True)), "huella": huella,
                "clave": str(x.get("clave") or "")}

    def guardar(self):
        temporal = self.ruta + ".nuevo"
        with open(temporal, "w", encoding="utf-8") as f:
            json.dump({"servidores": self.servidores}, f, ensure_ascii=False, indent=1)
        os.replace(temporal, self.ruta)

    @staticmethod
    def puede_guardar_clave():
        return dpapi.disponible()

    @staticmethod
    def proteger(clave):
        return base64.b64encode(dpapi.proteger(clave.encode("utf-8"))).decode("ascii")

    @staticmethod
    def clave_de(servidor):
        """La clave guardada, o "" si no hay o no la puede leer esta cuenta de Windows: entonces se pide."""
        if not servidor.get("clave"):
            return ""
        try:
            return dpapi.desproteger(base64.b64decode(servidor["clave"], validate=True)).decode("utf-8")
        except (OSError, ValueError):
            return ""
