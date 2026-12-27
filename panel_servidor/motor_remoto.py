"""Un servidor de otro equipo, llevado desde la ventana del panel como si fuera el de aquí.

Ofrece lo mismo que ``motor.Motor`` (estado, foto, accion, orden, parar...), pero lo que hay detrás es la administración
remota. La ventana nunca espera: un hilo propio habla con el servidor y avisa con ``avisar(que, dato)``:

- ("estado", estado): los de Motor. Parado es sin conexión; arrancando, conectando.
- ("error", explicación): no se ha podido conectar, o se ha perdido la conexión del todo.
- ("huella", HuellaDistinta): hay que decidir si la huella es de fiar.
- ("pide_clave", explicación): hace falta la clave, porque no es esa o porque la sesión ha caducado.

Si el servidor se reinicia, se sigue intentando unos minutos con la misma clave, que solo está en memoria.
"""
from juego.i18n import tr
import queue
import threading
import time

from juego import registro

from .cliente_remoto import ClienteRemoto, ErrorRemoto, HuellaDistinta
from .motor import ARRANCANDO, EN_MARCHA, PARADO

INSISTIR = 300.0                  # segundos que se sigue probando tras perder la conexión
ENTRE_INTENTOS = 3.0


class MotorRemoto:
    ruta_conf = None

    def __init__(self, servidor, registrar=None, avisar=None):
        self.servidor = servidor                 # el apunte de la libreta
        self.registrar = registrar or (lambda texto: None)
        self.avisar = avisar or (lambda que, dato: None)
        self.estado, self.foto, self.permiso = PARADO, None, "ver"
        self.detalle = ""                        # qué se está haciendo mientras no hay conexión
        self.ultimo_error, self.causa_parada = "", None
        self.fin_de = ""                         # por qué se ha acabado: "" si se ha pedido, o «error», «huella», «pide_clave»
        self.perdida = self.apagado = False      # se ha cortado la conexión; se ha mandado parar el servidor
        self.clave = ""
        self.cliente = None
        self.cola = queue.Queue()
        self.hilo = None
        self._fin = threading.Event()
        self._desde = 0

    # ------------------------------------------------------------------ lo que la ventana espera de un motor
    def anotar(self):
        return None

    def orden_pendiente(self):
        return ""

    def leer_config(self):
        return {}, []

    def en_marcha(self):
        return self.estado == EN_MARCHA

    def esperar_parado(self, segundos=20):
        if self.hilo is not None:
            self.hilo.join(segundos)
        return self.hilo is None or not self.hilo.is_alive()

    def _poner_estado(self, estado):
        if estado != self.estado:
            self.estado = estado
            self.avisar("estado", estado)

    # ------------------------------------------------------------------ conectar y desconectar
    def arrancar(self, clave=None):
        """Conecta. Vuelve enseguida: el resultado llega por ``avisar``."""
        if self.estado != PARADO:
            return False
        if clave is not None:
            self.clave = clave
        self.esperar_parado(5)
        self._fin = threading.Event()
        self.cola = queue.Queue()
        self.foto, self._desde, self.ultimo_error = None, 0, ""
        self.perdida = self.apagado = False
        self.detalle = tr("Conectando con %s.") % self.servidor["nombre"]
        self._poner_estado(ARRANCANDO)
        self.hilo = threading.Thread(target=self._correr, args=(self._fin, self.cola), name="remoto", daemon=True)
        self.hilo.start()
        return True

    def desconectar(self):
        """Sale del servidor, que sigue en marcha."""
        self._fin.set()
        self.cola.put(None)

    def _entrar(self):
        s = self.servidor
        self.cliente = ClienteRemoto(s["equipo"], s["puerto"], s["huella"], s["cifrado"])
        d = self.cliente.entrar(self.clave)
        self.permiso = str(d.get("permiso") or "ver")
        return max(1.0, min(60.0, float(d.get("refresco") or 5)))

    def _mirar(self):
        r = self.cliente.accion("estado", {"registro_desde": self._desde}, sola=True)["datos"]
        if r["registro_n"] < self._desde:
            self._desde = 0                      # otro arranque del servidor: su registro empieza de nuevo
        for linea in r.pop("registro"):
            self.registrar(linea)
        self._desde = r.pop("registro_n")
        if r.get("inicio"):                      # con el reloj de este equipo, que puede no ir como el del servidor
            r["inicio"] += time.time() - r.pop("ahora")
        self.foto = r

    def _correr(self, fin, cola):
        conectado = False                        # si ha llegado a entrar alguna vez
        limite = 0.0
        try:
            while not fin.is_set():
                try:
                    cada = self._entrar()
                    self._mirar()
                    conectado, limite, self.perdida = True, 0.0, False
                    self._poner_estado(EN_MARCHA)
                    self._atender(fin, cola, cada)
                except HuellaDistinta as e:
                    return self._acabar("huella", e, fin)
                except ErrorRemoto as e:
                    if e.codigo in ("clave", "caducada"):
                        return self._acabar("pide_clave", str(e), fin)
                    if fin.is_set() or (self.apagado and e.codigo == "red"):
                        break
                    if not conectado or e.codigo not in ("red", "sin_sesion", "ritmo", "ocupado"):
                        return self._acabar("error", str(e), fin)
                    ahora = time.monotonic()
                    limite = limite or ahora + INSISTIR
                    if ahora > limite:
                        return self._acabar("error", str(e), fin)
                    self.foto, self.perdida = None, True
                    self.detalle = tr("Se ha perdido la conexión con %s. Puede que se esté reiniciando: se sigue intentando.") % self.servidor["nombre"]
                    self._poner_estado(ARRANCANDO)
                    self._vaciar(cola)
                    if e.codigo != "sin_sesion":
                        fin.wait(ENTRE_INTENTOS)
        except Exception as e:                   # un fallo del panel, no de la red: se apunta y se dice
            registro.excepcion("panel", "administrando un servidor remoto")
            return self._acabar("error", "%s: %s" % (type(e).__name__, e), fin)
        if self.cliente is not None:
            self.cliente.salir()
        self._acabar("", "", fin)

    def _acabar(self, que, dato, fin):
        if self.cliente is not None:
            self.cliente.cerrar()
        self._vaciar(self.cola)
        self.foto, self.fin_de = None, que
        if que == "error":
            self.ultimo_error = dato
        self._poner_estado(PARADO)
        if que and not fin.is_set():
            self.avisar(que, dato)

    @staticmethod
    def _vaciar(cola):
        while True:
            try:
                pedido = cola.get_nowait()
            except queue.Empty:
                return
            if pedido is not None and pedido[2]:
                pedido[2](None, "parado")

    def _atender(self, fin, cola, cada):
        """Con la conexión hecha: lo que pida la ventana, en orden, y cada poco cómo está el servidor."""
        proxima = time.monotonic() + cada
        while not fin.is_set():
            try:
                pedido = cola.get(timeout=max(0.05, proxima - time.monotonic()))
            except queue.Empty:
                self._mirar()
                proxima = time.monotonic() + cada
                continue
            if pedido is None:
                return
            nombre, datos, al_terminar, sola = pedido
            try:
                r = self.cliente.cambiar_clave(**datos) if nombre == "_clave" else self.cliente.accion(nombre, datos, sola=sola)
                if nombre == "_clave":
                    self.clave = datos["nueva"]
            except ErrorRemoto as e:
                if al_terminar:
                    al_terminar(None, str(e))
                if e.codigo in ("red", "sin_sesion", "caducada", "huella"):
                    raise
                continue
            self.apagado = self.apagado or nombre == "apagar"
            if al_terminar:
                al_terminar({"texto": r.get("texto") or "", "datos": r.get("datos")}, None)
            if not sola:
                self._mirar()
                proxima = time.monotonic() + cada

    # ------------------------------------------------------------------ pedir
    def accion(self, nombre, datos=None, al_terminar=None, sola=False):
        if self.estado != EN_MARCHA:
            if al_terminar:
                al_terminar(None, "parado")
            return False
        self.cola.put((nombre, datos or {}, al_terminar, sola))
        return True

    def orden(self, texto, al_terminar=None):
        return self.accion("orden", {"texto": texto}, (lambda r, error: al_terminar(r and r["texto"], error)) if al_terminar else None)

    def cambiar_clave(self, actual, nueva, al_terminar):
        return self.accion("_clave", {"actual": actual, "nueva": nueva}, al_terminar)
