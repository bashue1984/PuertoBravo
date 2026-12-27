"""La administración remota: llevar este servidor desde el panel de Windows de otro equipo o desde un navegador.

Va por su propio puerto, con HTTP sobre TLS, y no toca el protocolo del juego. Está apagada de serie. Lo que hace es lo
de siempre: cada petición es una acción de acciones.py, las mismas que usa el panel con el servidor en su equipo.

Cuándo se abre, y nunca de otra manera:
- la opción remota está en si;
- hay una clave puesta (remota_acceso.py); sin clave no se abre ni en este equipo;
- hay TLS, o la dirección en la que escucha es de este mismo equipo (127.0.0.1).

Lo que se pide:
    GET  /                 la página web, si remota_web lo permite; con /admin.css, /admin.js y /textos.json
    GET  /api/sesion       si hay sesión, su seña contra peticiones ajenas (CSRF) y lo que se puede hacer
    POST /api/entrar       {"clave", "cliente"}: abre la sesión
    POST /api/salir        la cierra
    POST /api/clave        {"actual", "nueva"}: cambia la clave y cierra las demás sesiones
    POST /api/accion       {"accion", "datos", "sola"}: hace una acción

La sesión va en una galleta que la página no puede leer, y cada POST lleva además la seña en la cabecera X-CSRF. Un POST
que diga venir de otra página (Origin o Sec-Fetch-Site) no se atiende.

Mixin del servidor. Solo la biblioteca de serie.
"""
import asyncio
import hmac
import os
import ssl

from . import acciones, remota_acceso as acceso, remota_http as http, remota_web as web
from .idioma import tr
from .registros import una_linea

CADA = 2.0                        # segundos entre dos miradas a si hay que abrir, cerrar o cambiar algo
MAX_CONEXIONES = 64
MAX_POR_ORIGEN = 16
MAX_ENTRAR = 2 * 1024             # el cuerpo de una petición sin sesión
MAX_ACCION = 256 * 1024           # el de una con sesión: caben todas las opciones a la vez
MAX_COMPROBANDO = 2               # claves que se comprueban a la vez: cada una ocupa 32 megas y unas décimas de procesador
MAX_ESPERANDO = 8
CLIENTES = ("web", "panel")


class Remota:
    """Mixin del servidor."""

    async def remota_vigilar(self):
        """Mientras el servidor está en marcha, abre y cierra la administración remota según las opciones y la clave."""
        servicio = self.remota = Servicio(self)
        try:
            while True:
                try:
                    await servicio.poner_al_dia()
                except Exception as e:                        # un fallo aquí no puede parar el servidor de juego
                    self.log(tr("Error en la administración remota: %s: %s") % (type(e).__name__, e))
                await asyncio.sleep(CADA)
        finally:
            servicio.cerrar()


class Servicio:
    def __init__(self, srv):
        self.srv = srv
        self.escucha = None
        self.puerto = None                       # el puerto abierto, o None
        self.huella = ""
        self.cifrado = False
        self.clave = None                        # el resumen de la clave
        self._sello = None                       # qué archivo de clave se ha leído
        self._abierta = None                     # con qué puerto, dirección y certificado está abierta
        self._dicho = ""                         # el último motivo por el que no se abre, para decirlo una vez
        self.sesiones, self.intentos, self.ritmo = acceso.Sesiones(), acceso.Intentos(), acceso.Ritmo()
        self._tareas = {}                        # tarea de cada conexión -> su origen
        self._comprobando = None
        self._esperando = 0
        self._cambiando = False                  # una sesión está cambiando la clave: no se cierran todas por ello

    # ------------------------------------------------------------------ abrir y cerrar
    def _n(self, clave):
        return int(self.srv.cfg[clave])

    def _si(self, clave):
        return str(self.srv.cfg.get(clave, "no")) == "si"

    def _leer_clave(self):
        datos = self.srv.cfg["datos"]
        if self._cambiando:
            return
        hecho = acceso.recoger(datos) if self._si("remota") else ""
        if hecho:
            self._una_vez(hecho)
        try:
            st = os.stat(os.path.join(datos, acceso.ARCHIVO))
            sello = (st.st_mtime_ns, st.st_size, st.st_ino)
        except OSError:
            sello = None
        if sello == self._sello:
            return
        self._sello = sello
        antes = self.clave
        try:
            self.clave = acceso.leer(datos)
        except ValueError as e:
            self.clave = None
            self._una_vez(str(e))
        if antes is not None and self.clave != antes and self.sesiones.cerrar_todas():
            self.srv.log(tr("Administración remota: ha cambiado la clave y se cierran las sesiones abiertas."))

    def _una_vez(self, texto):
        if texto != self._dicho:
            self._dicho = texto
            self.srv.log(tr("Administración remota: %s") % texto)

    def _querida(self):
        """Cómo tendría que estar abierta, o None. Los certificados cuentan: si cambian, se abre otra vez con los nuevos."""
        if not self._si("remota"):
            self._dicho = ""
            return None
        if self.clave is None:
            self._una_vez(tr("no se abre porque no tiene clave. Ponla desde el panel, con --clave-administracion, o dejando un archivo %s con la clave "
                             "dentro de la carpeta de datos.") % acceso.ARCHIVO_CLAVE)
            return None
        sello = []
        for ruta in (self.srv.cfg["certificado"] or os.path.join(self.srv.cfg["datos"], "certificado.pem"), self.srv.cfg["llave"]):
            try:
                sello.append(os.stat(ruta).st_mtime_ns if ruta else 0)
            except OSError:
                sello.append(0)
        return (str(self.srv.cfg["remota_interfaz"]), self._n("remota_puerto"), str(self.srv.cfg["cifrado"]) == "no", tuple(sello))

    async def poner_al_dia(self):
        self._leer_clave()
        querida = self._querida()
        if querida == self._abierta:
            return
        if self.escucha is not None:
            self.cerrar()
            self.srv.log(tr("Administración remota cerrada."))
        self._abierta = None
        if querida is None:
            self.sesiones.cerrar_todas()                      # al encenderla otra vez hay que volver a entrar
            return
        interfaz, puerto, sin_cifrar, _ = querida
        de_aqui = acceso.es_de_aqui(interfaz)
        ctx = None
        if not (sin_cifrar and de_aqui):
            try:
                ctx = self.srv._contexto_tls("auto")          # el certificado del servidor, aunque el juego vaya sin cifrar
            except (OSError, ValueError, RuntimeError) as e:  # ssl.SSLError es un OSError
                self._una_vez(tr("el certificado no se puede usar: %s") % e)
            if ctx is None and not de_aqui:
                self._una_vez(tr("no se abre porque no hay certificado para cifrar, y sin cifrar solo se abre en este mismo equipo (127.0.0.1)."))
                return
        if ctx is not None:
            ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        mas = {"ssl": ctx, "ssl_handshake_timeout": 10.0} if ctx is not None else {}
        try:
            self.escucha = await asyncio.start_server(self._atender, interfaz, puerto, limit=http.MAX_CABECERA, backlog=32, **mas)
        except (OSError, OverflowError) as e:
            self._una_vez(tr("no se puede abrir el puerto %s: %s") % (puerto, e))
            return
        self._comprobando = asyncio.Semaphore(MAX_COMPROBANDO)
        self.puerto = self.escucha.sockets[0].getsockname()[1]
        self.cifrado = ctx is not None
        self.huella = self.srv.huella_cert if self.cifrado else ""
        # El certificado se ha podido crear al abrir: se apunta como está ahora, para no volver a abrir sin motivo.
        self._abierta = self._querida()
        self._dicho = ""
        self.srv.log((tr("Administración remota abierta en %s, puerto %s, con cifrado. Huella del certificado: %s") % (interfaz, self.puerto, self.huella))
                     if self.cifrado else tr("Administración remota abierta en %s, puerto %s, sin cifrar: solo desde este equipo.") % (interfaz, self.puerto))

    def cerrar(self):
        if self.escucha is not None:
            self.escucha.close()
        for t in list(self._tareas):
            t.cancel()
        self.escucha = self.puerto = self._abierta = None

    # ------------------------------------------------------------------ cada conexión
    async def _atender(self, lector, escritor):
        tarea = asyncio.current_task()
        peer = escritor.get_extra_info("peername") or ("",)
        origen = acceso.origen(peer[0])
        de_el = sum(1 for o in self._tareas.values() if o == origen)
        try:
            if len(self._tareas) >= MAX_CONEXIONES or de_el >= MAX_POR_ORIGEN:
                return
            self._tareas[tarea] = origen
            ociosa = http.OCIOSA_SIN_SESION
            while ociosa and self._ip_admitida(peer[0]):
                ociosa = await self._una_peticion(lector, escritor, origen, str(peer[0]), ociosa)
        except (OSError, asyncio.TimeoutError, asyncio.CancelledError):
            pass                                              # se ha ido, no recoge la respuesta o el servidor se para
        except Exception as e:                                # nada de lo que llegue de fuera tumba el servicio
            self.srv.log(tr("Error en la administración remota: %s: %s") % (type(e).__name__, e))
        finally:
            self._tareas.pop(tarea, None)
            escritor.close()

    def _ip_admitida(self, ip):
        permitidas = str(self.srv.cfg.get("remota_ips") or "")
        if not permitidas:
            return True
        d = acceso.direccion(ip)
        try:
            return d is not None and (d.is_loopback or any(d in red for red in acceso.redes(permitidas)))
        except ValueError:
            return False

    async def _una_peticion(self, lector, escritor, origen, ip, ociosa):
        """Lee una petición y la contesta. Devuelve los segundos que se espera a la siguiente, o 0 si hay que cerrar."""
        p, cerrar = None, False
        try:
            p = await http.leer(lector, ociosa)
            if p is None or not self._ip_admitida(ip):        # la lista ha podido cambiar con la conexión ya abierta
                return 0
            if not self.ritmo.pasa(origen, self._n("remota_peticiones")):
                raise http.ErrorHTTP(429, "ritmo")
            cerrar = p.cerrar
            datos = await self._contestar(p, lector, escritor, origen, ip)
        except http.ErrorHTTP as e:
            # Tras una petición que no se entiende o que no cabe no se sabe dónde empieza la siguiente: se corta.
            cerrar = cerrar or p is None or e.estado in (400, 408, 411, 413, 415)
            datos = self._error(e.estado, e.codigo, cerrar=cerrar)
        if not cerrar and p.largo:                            # no ha hecho falta leer lo que traía
            cerrar = not await http.tirar(lector, p.largo, MAX_ACCION)
        escritor.write(datos)
        await asyncio.wait_for(escritor.drain(), http.ESPERA_RESPUESTA)
        if cerrar:
            if p is None or p.largo:                          # si queda algo por leer, cerrar de golpe se llevaría la respuesta
                await http.tirar(lector, MAX_ACCION, MAX_ACCION, 1.0)
            return 0
        s, _ = self.sesiones.buscar(self._ident(p), *self._tiempos(), renovar=False)
        return http.OCIOSA if s is not None else http.OCIOSA_SIN_SESION

    def _error(self, estado, codigo, texto="", cerrar=False, extra=()):
        return http.respuesta_json(estado, {"ok": False, "codigo": codigo, "texto": texto or web.texto_error(codigo)}, cerrar=cerrar, extra=extra)

    async def _contestar(self, p, lector, escritor, origen, ip):
        if p.metodo in ("GET", "HEAD"):
            if p.camino == "/api/sesion":
                return self._ver_sesion(p, escritor)
            hecho = web.archivo(p.camino) if self._si("remota_web") else None
            if hecho is None:
                return self._error(404, "no_hay")
            contenido, tipo = hecho
            r = http.respuesta(204 if not contenido else 200, contenido, tipo)
            return r[:r.index(b"\r\n\r\n") + 4] if p.metodo == "HEAD" else r
        if p.metodo != "POST":
            return self._error(405, "metodo", extra=(("Allow", "GET, HEAD, POST"),))
        hacer = {"/api/entrar": self._entrar, "/api/salir": self._salir, "/api/clave": self._cambiar_clave, "/api/accion": self._accion}.get(p.camino)
        if hacer is None:
            return self._error(404, "no_hay")
        self._misma_pagina(p)
        return await hacer(p, lector, escritor, origen, ip)

    def _misma_pagina(self, p):
        """Un POST tiene que venir de la propia página, o de un programa que no dice de dónde viene (el panel)."""
        de = p.cabeceras.get("origin")
        if p.cabeceras.get("sec-fetch-site", "same-origin") != "same-origin" or (
                de is not None and de.split("://", 1)[-1].lower() != p.cabeceras.get("host", "").lower()):
            raise http.ErrorHTTP(403, "otra_pagina")

    # ------------------------------------------------------------------ las sesiones
    def _tiempos(self):
        return 60.0 * self._n("remota_sesion_minutos"), 3600.0 * self._n("remota_sesion_horas")

    def _galleta(self, p, escritor, valor):
        """La galleta de la sesión. Con cifrado, solo viaja cifrada y nadie de otro nombre de la misma máquina la puede poner."""
        segura = escritor.get_extra_info("ssl_object") is not None or p.cabeceras.get("x-forwarded-proto") == "https"
        nombre = "__Host-pb_admin" if segura else "pb_admin"
        return ("Set-Cookie", "%s=%s; Path=/; HttpOnly; SameSite=Strict%s%s" % (nombre, valor, "; Secure" if segura else "", "" if valor else "; Max-Age=0"))

    @staticmethod
    def _ident(p):
        return p.galleta("__Host-pb_admin") or p.galleta("pb_admin")

    def _sesion(self, p, renovar=True):
        """La sesión de la petición, con su seña comprobada. Se mira por las cabeceras, antes de leer el cuerpo."""
        ident = self._ident(p)
        s, porque = self.sesiones.buscar(ident, *self._tiempos(), renovar=False)
        if s is None:
            raise http.ErrorHTTP(401, porque)
        if not hmac.compare_digest(s.csrf.encode(), p.cabeceras.get("x-csrf", "").encode()):
            raise http.ErrorHTTP(403, "sena")
        if renovar:
            self.sesiones.buscar(ident, *self._tiempos())
        return ident, s

    def _de_sesion(self, s):
        return {"ok": True, "dentro": True, "csrf": s.csrf, "queda": self.sesiones.queda(s, *self._tiempos()), "permiso": self.srv.cfg["remota_permisos"],
                "refresco": self._n("remota_refresco"), "nombre": self.srv.cfg["nombre"]}

    def _ver_sesion(self, p, escritor):
        s, porque = self.sesiones.buscar(self._ident(p), *self._tiempos(), renovar=False)
        if s is None:
            return http.respuesta_json(200, {"ok": True, "dentro": False, "codigo": porque})
        return http.respuesta_json(200, self._de_sesion(s))

    def _apuntar(self, s, que, ip="", resto=""):
        """A la auditoría y al registro. La dirección, solo si registro_ip lo permite: el servidor no guarda datos personales."""
        con_ip = str(self.srv.cfg.get("registro_ip")) == "si" and ip
        self.srv._auditar(self._quien(s), que, " ".join(x for x in (resto, ip if con_ip else "") if x))
        return (" (%s)" % ip) if con_ip else ""

    @staticmethod
    def _quien(s):
        """Cómo se nombra en la auditoría: por dónde ha entrado y el número de sesión."""
        return "remota" if s is None else "remota %s %d" % (s.cliente, s.numero)

    async def _comprobar(self, clave, origen, ip):
        """¿Es la clave? Apunta el intento antes de mirarla y bloquea a quien se pasa."""
        espera = self.intentos.espera(origen)
        if espera:
            raise _Bloqueado(espera)
        if self._esperando >= MAX_ESPERANDO:
            raise http.ErrorHTTP(503, "ocupado")
        segundos = 60 * self._n("remota_bloqueo_minutos")
        bloquea = self.intentos.apuntar(origen, self._n("remota_intentos"), segundos)
        guardada = self.clave
        self._esperando += 1
        try:
            async with self._comprobando:
                vale = (guardada is not None and isinstance(clave, str) and len(clave) <= acceso.MAX_CLAVE
                        and await asyncio.get_running_loop().run_in_executor(None, acceso.comprobar, clave, guardada))
        finally:
            self._esperando -= 1
        if vale and guardada is self.clave:
            self.intentos.acierto(origen)
            return
        self.srv.log(tr("Administración remota: alguien ha probado una clave que no es%s.") % self._apuntar(None, "clave mala", ip))
        if bloquea:
            self.srv.log(tr("Administración remota: demasiados fallos seguidos. No se admite a nadie desde ese sitio durante %d minutos.")
                         % self._n("remota_bloqueo_minutos"))
            self._apuntar(None, "bloqueo", ip)
            raise _Bloqueado(segundos)
        raise http.ErrorHTTP(401, "clave")

    async def _entrar(self, p, lector, escritor, origen, ip):
        d = await http.cuerpo(lector, p, MAX_ENTRAR)
        try:
            await self._comprobar(d.get("clave"), origen, ip)
        except _Bloqueado as e:
            return self._bloqueado(e)
        except http.ErrorHTTP as e:
            return self._error(e.estado, e.codigo)
        self.sesiones.cerrar(self._ident(p))                  # la que hubiera en ese navegador: cada entrada, una sesión nueva
        ident, s = self.sesiones.crear(d["cliente"] if d.get("cliente") in CLIENTES else "web")
        self.srv.log(tr("Administración remota: entra alguien, sesión %d%s.") % (s.numero, self._apuntar(s, "entrar", ip)))
        return http.respuesta_json(200, self._de_sesion(s), extra=(self._galleta(p, escritor, ident),))

    def _bloqueado(self, e):
        minutos = (e.segundos + 59) // 60
        return self._error(429, "bloqueo", tr("Demasiados intentos con una clave que no es. Prueba otra vez dentro de %d minutos.") % minutos,
                           extra=(("Retry-After", str(e.segundos)),))

    async def _salir(self, p, lector, escritor, origen, ip):
        ident, s = self._sesion(p)
        await http.cuerpo(lector, p, MAX_ENTRAR)
        self.sesiones.cerrar(ident)
        self._apuntar(s, "salir")
        return http.respuesta_json(200, {"ok": True, "texto": tr("Has salido.")}, extra=(self._galleta(p, escritor, ""),))

    async def _cambiar_clave(self, p, lector, escritor, origen, ip):
        _, s = self._sesion(p)
        d = await http.cuerpo(lector, p, MAX_ENTRAR)
        if not acciones.permite(acciones.TODO, str(self.srv.cfg["remota_permisos"])):
            return self._error(403, "permiso")
        try:
            await self._comprobar(d.get("actual"), origen, ip)
        except _Bloqueado as e:
            return self._bloqueado(e)
        except http.ErrorHTTP as e:
            return self._error(403 if e.codigo == "clave" else e.estado, e.codigo)
        nueva = d.get("nueva")
        try:
            if not isinstance(nueva, str):
                raise ValueError(web.texto_error("peticion"))
            self._cambiando = True
            async with self._comprobando:
                await asyncio.get_running_loop().run_in_executor(None, acceso.poner, self.srv.cfg["datos"], nueva)
            self.clave = acceso.leer(self.srv.cfg["datos"])
        except ValueError as e:
            return self._error(400, "no_vale", str(e))
        except OSError as e:
            self.srv.log(tr("Administración remota: no se ha podido guardar la clave: %s") % e)
            return self._error(500, "fallo")
        finally:
            self._cambiando = False
        self.sesiones.cerrar_todas(menos=s)
        self._apuntar(s, "cambiar la clave", ip)
        self.srv.log(tr("Administración remota: la sesión %d ha cambiado la clave.") % s.numero)
        return http.respuesta_json(200, {"ok": True, "texto": tr("Clave cambiada. Las demás sesiones se han cerrado.")})

    async def _accion(self, p, lector, escritor, origen, ip):
        ident, s = self._sesion(p, renovar=False)
        d = await http.cuerpo(lector, p, MAX_ACCION)
        if d.get("sola") is not True:                         # lo que se refresca solo no alarga la sesión
            self.sesiones.buscar(ident, *self._tiempos())
        nombre = d.get("accion")
        try:
            r = acciones.ejecutar(self.srv, nombre, d.get("datos"), self._quien(s), str(self.srv.cfg["remota_permisos"]))
        except acciones.ErrorAccion as e:
            if e.codigo == "permiso":
                self._apuntar(s, "sin permiso", resto=una_linea(nombre, 40))
            return self._error(403 if e.codigo == "permiso" else 400, e.codigo, str(e))
        except Exception as e:                                # un fallo de una acción se dice y se apunta; el servidor sigue
            self.srv.log(tr("Administración remota: ha fallado %s: %s: %s") % (una_linea(nombre, 40), type(e).__name__, e))
            return self._error(500, "fallo")
        return http.respuesta_json(200, {"ok": True, "texto": r.get("texto", ""), "datos": r.get("datos"), "queda": self.sesiones.queda(s, *self._tiempos())})


class _Bloqueado(Exception):
    def __init__(self, segundos):
        super().__init__(segundos)
        self.segundos = segundos
