"""Enlace opcional de Frente Sonoro. Solo la actividad local usa el inventario."""
from __future__ import annotations

from copy import copy, deepcopy
import re
from types import SimpleNamespace

from . import pasaporte as P


def _firma(perfil):
    return (perfil["id"], perfil["revision"]) if perfil else (None, 0)


def _nombre(perfil):
    return (perfil["nombre"] + " " + perfil.get("apellido", "")).strip()


class Sesion:
    """Una copia de trabajo, nunca suma dos veces una versión importada."""

    def __init__(self, ruta, perfil, anterior):
        self.ruta = ruta
        self.perfil = deepcopy(perfil)
        self.base = _firma(anterior)
        self.pendiente = not perfil["revision"]
        self.alias = self.auto = self.recuperar = self.reutilizar = False

    @property
    def reemplaza(self):
        return self.base[0] not in (None, self.perfil["id"])

    def enviar(self, confirmado=False):
        if self.reemplaza and not confirmado:
            raise ValueError("reemplazo")
        if _firma(P.leer(self.ruta)) != self.base:
            raise ValueError("revision")
        if not self.pendiente and self.perfil["origen"] == "fs":
            return
        nuevo = P.guardar(self.ruta, deepcopy(self.perfil), "fs", self.base[1],
                          reemplazar=self.reemplaza)
        self.perfil = nuevo
        self.base = _firma(nuevo)
        self.pendiente = False

    def sumar(self, grupo, clave):
        datos = self.perfil[grupo]
        limite = 128 if grupo == "fs" else 512
        if clave not in datos and len(datos) >= limite:
            return False
        if datos.get(clave, 0) >= 1_000_000_000:
            return False
        datos[clave] = min(1_000_000_000, datos.get(clave, 0) + 1)
        self.pendiente = True
        return True


def _activo(s):
    return s is not None and s.vivo and not s.incapacitado and s.vida > 0


def _fuente_local(f, tipo):
    return (type(f) is tipo and f.en_red is False
            and not any(getattr(f, k, False) for k in
                        ("es_espectador", "es_repeticion", "repeticion")))


class Ronda:
    """Solo eventos propios y adversarios incluidos en la instantánea local."""

    def __init__(self, sesion, fuente, tipo, clases):
        if not _fuente_local(fuente, tipo):
            raise ValueError("fuente")
        self.sesion, self.f, self.tipo, self.clases = sesion, fuente, tipo, clases
        self.jid = fuente.jugador_id
        self.robados = set()
        self.documentos = set()
        self.iniciada = self.cerrada = False

    def _local(self):
        return (not self.cerrada and _fuente_local(self.f, self.tipo)
                and self.f.jugador_id == self.jid)

    def _yo(self):
        if self._local() and not self.f.estado.get("terminada"):
            s = self.f.sim.soldados.get(self.jid)
            if _activo(s) and not s.es_bot:
                return s
        return None

    def _maximo(self, s):
        return max(1, self.clases.get(s.clase, {}).get("vida", 100))

    def _recordar(self, s):
        porcentaje = max(1, min(100, round(100 * s.vida / self._maximo(s))))
        if porcentaje != self.sesion.perfil["salud"]:
            self.sesion.perfil["salud"] = porcentaje
            self.sesion.pendiente = True

    def paso(self, eventos):
        s = self._yo()
        if s is None:
            return
        if not self.iniciada:
            s.vida = min(s.vida, self._maximo(s) * self.sesion.perfil["salud"] / 100)
            self.iniciada = True
        if self.sesion.recuperar:
            s.vida = self._maximo(s)
        self._recordar(s)
        for ev in eventos:
            if ev.get("tipo") == "secreto" and ev.get("clase") == "documento" and ev.get("para") == self.jid:
                llave = (ev.get("mapa"), ev.get("id"))
                if (all(type(x) in (str, int) and x != "" for x in llave)
                        and llave not in self.documentos and self.sesion.sumar("objetos", "fs_documentos")):
                    self.documentos.add(llave)
                continue
            if ev.get("quien") != self.jid:
                continue
            if (ev.get("tipo") == "kit" and ev.get("para") == self.jid
                    and ev.get("clase") == s.clase and re.fullmatch(r"[a-zA-Z0-9_.-]{1,57}", s.clase)):
                clave = "fs_kit_" + s.clase
                if not self.sesion.perfil["objetos"].get(clave):
                    self.sesion.sumar("objetos", clave)
            elif ev.get("tipo") == "recoger":
                oid = ev.get("objetivo")
                ob = self.f.sim.objetivos.get(oid)
                if (ob and ob.tipo == "documentos" and ob.destruido and oid not in self.documentos
                        and self.sesion.sumar("objetos", "fs_documentos")):
                    self.documentos.add(oid)

    def botiquin(self):
        s = self._yo()
        inventario = self.sesion.perfil["objetos"]
        if not self.iniciada or s is None or s.vida >= self._maximo(s) or not inventario.get("botiquin"):
            return False
        if not self.sesion.reutilizar:
            inventario["botiquin"] -= 1
        s.vida = min(self._maximo(s), s.vida + self._maximo(s) / 4)
        self.sesion.pendiente = True
        self._recordar(s)
        return True

    def recoger(self, blanco=None, *, automatico=False):
        s = self._yo()
        if s is None or not self.iniciada or (automatico and not self.sesion.auto):
            return 0
        if not automatico and type(blanco) is not int:
            return 0
        total = 0
        perfil = self.sesion.perfil
        for visible in self.f.estado.get("soldados", ()):
            sid = visible.get("id")
            if (type(sid) is not int or sid in self.robados or (not automatico and sid != blanco)
                    or not visible.get("detectado") or not visible.get("bot") or not visible.get("vivo")):
                continue
            bot = self.f.sim.soldados.get(sid)
            if (not _activo(bot) or not bot.es_bot or bot.equipo == s.equipo
                    or visible.get("equipo") != bot.equipo):
                continue
            if perfil["dinero"] > 9_000_000_000_000_000 - 25 or not self.sesion.sumar("fs", "robos"):
                break
            self.robados.add(sid)
            perfil["dinero"] += 25
            total += 25
        return total

    def cerrar(self):
        if self._local() and self.f.estado.get("terminada"):
            self.sesion.sumar("fs", "rondas")
        self.cerrada = True


def nombre_campana(app, original, campana, mision):
    """Alias opcional para el soldado genérico, sin renombrar personajes de la historia."""
    c = getattr(app, "_enlace_frente", None)
    if (not c or not c.sesion or not c.sesion.alias or not c.local()
            or (original or "").strip().casefold() not in ("", "soldado", "soldier")):
        return original
    roles = ("jugador", "nombre_jugador", "personaje", "personaje_jugador",
             "protagonista", "nombre_protagonista")
    for ficha in (campana, mision):
        if not isinstance(ficha, dict) or any(ficha.get(k) for k in roles):
            return original
    return _nombre(c.sesion.perfil)


class _AppLocal:
    """Aísla el perfil, el progreso y los ajustes de la partida de práctica."""

    def __init__(self, control):
        self.control = control
        self.cfg = copy(control.app.cfg)
        self.cfg.datos = deepcopy(control.app.cfg.datos)
        self.cfg.oyentes = []
        self.cfg.guardar = lambda: False
        self.cfg.cargar = lambda: None
        self.cfg.quitar_forzadas()
        self.cfg.poner("general.nombre_jugador", _nombre(control.sesion.perfil), guardar=False)

    def poner(self, pantalla):
        # Intercalar la entrada antes de que el lector de pantalla diga cuántas hay.
        partida = self.__dict__.get("_abriendo_pausa")
        c = self.control
        if partida is not None and isinstance(pantalla, c.u.m.Menu):
            self._abriendo_pausa = None
            ops = pantalla.opciones
            ops.insert(1, c.u.m.Opcion(c.t("Personaje y trucos", "Character and cheats"),
                                       lambda: c.menu_ronda(partida)))
            pantalla.poner_opciones(ops)
        self.control.app.poner(pantalla)

    def __getattr__(self, nombre):
        return getattr(self.control.app, nombre)


class _PartidaEnlace:
    # ComplementoRed omite registro, puntuación y grabación en esta pantalla local.
    _pasaporte_local = True

    def __init__(self, app, fuente, info):
        self.control = c = app.control
        if not c.local() or any(info.get(k) for k in ("campana", "mision_id", "tutorial", "operacion")):
            raise ValueError("actividad")
        self.ronda = Ronda(c.sesion, fuente, c.u.partida.FuenteLocal, c.u.partida.datos.clases())
        super().__init__(app, fuente, dict(info, revancha=None))
        self.fin_mostrado = True  # Resumen propio sin abrir el progreso de la campaña.
        fuente.oyentes.append(self.ronda.paso)

    def _pausa(self):
        self.app._abriendo_pausa = self
        try:
            super()._pausa()
        finally:
            self.app._abriendo_pausa = None

    def _cerrar_ronda(self):
        if self.ronda.paso in self.f.oyentes:
            self.f.oyentes.remove(self.ronda.paso)
        self.ronda.cerrar()

    def salir_partida(self):
        self._cerrar_ronda()
        super().salir_partida()

    def actualizar(self, dt):
        if self.ronda.cerrada:
            return
        super().actualizar(dt)
        if self not in self.app.pila or self.ronda.cerrada:
            return
        c = self.control
        if self.estado.get("terminada"):
            self._cerrar_ronda()
            m = c.u.m
            ops = [m.Opcion(c.t("Enviar a Puerto Bravo", "Send to Puerto Bravo"), c.enviar),
                   m.Opcion(c.t("Volver al menú principal", "Return to the main menu"), self.salir_partida)]
            self.app.poner(m.Menu(self.app, c.t("Fin de la práctica", "Practice complete") + ". " + c.resumen(),
                                  ops, al_escape=self.salir_partida, con_volver=False))
        elif c.sesion.auto and not self.f.pausada:
            euros = self.ronda.recoger(automatico=True)
            if euros:
                self.app.voz.aviso(c.t("Recogidos ", "Collected ") + f"{euros} euros", 1, 4)


class Control:
    def __init__(self, app, u):
        self.app, self.u = app, u
        self.sesion = None

    def t(self, es, en):
        return es if self.u.i18n.actual().lower().startswith("es") else en

    def decir(self, texto):
        self.app.voz.decir(texto, True, 3)

    def local(self):
        return self.u.partida.servidor_activo() is None and not any(
            getattr(getattr(p, "f", None), k, False)
            for p in self.app.pila for k in ("en_red", "es_espectador", "es_repeticion", "repeticion"))

    def disponible(self):
        if self.local():
            return True
        self.decir(self.t("Cierra la conexión o el servidor para usar el enlace.",
                          "Close the connection or server before using the link."))
        return False

    def resumen(self):
        p = self.sesion.perfil
        texto = (f"{_nombre(p)}. {p['dinero']} euros. " + self.t("Salud ", "Health ") +
                 f"{p['salud']}%. " + self.t("Botiquines ", "First aid kits ") +
                 str(p["objetos"].get("botiquin", 0)))
        if self.sesion.pendiente:
            texto += self.t(". Cambios sin enviar.", ". Unsent changes.")
        return texto

    def inventario(self):
        t, m = self.t, self.u.m
        perfil = self.sesion.perfil
        fs = perfil["fs"]
        resumen = (self.resumen() + ". " + t("Prácticas completadas ", "Completed rounds ") +
                   str(fs.get("rondas", 0)) + ". " + t("Robos ", "Robberies ") + str(fs.get("robos", 0)))
        filas = [resumen]
        for clave, cantidad in sorted(perfil["objetos"].items()):
            if clave.startswith("fs_kit_"):
                nombre = t("Equipo de ", "Kit for ") + clave[7:]
            elif clave == "fs_documentos":
                nombre = t("Documentos", "Documents")
            else:
                nombre = t("Objeto guardado, ", "Stored item, ") + clave.replace("_", " ")
            if cantidad:
                filas.append(f"{nombre}. {cantidad}")
        for clave, equipo in sorted(perfil["armas"].items()):
            filas.append(t("Equipo guardado, ", "Stored equipment, ") + clave.replace("_", " ") +
                         ". " + str(equipo["cargador"] + equipo["reserva"]))
        for clave, valor in sorted(perfil["habilidades"].items()):
            filas.append(t("Habilidad, ", "Skill, ") + clave.replace("_", " ") + f". {valor:g}")
        self.app.poner(m.Menu(self.app, t("Taquilla compartida", "Shared locker"),
                              [m.Opcion(x, lambda x=x: self.decir(x)) for x in filas]))

    def _cambiar(self, accion):
        if self.sesion and self.sesion.pendiente:
            self.u.m.confirmar(self.app, self.t("¿Descartar los cambios sin enviar?",
                                               "Discard unsent changes?"), accion)
        else:
            accion()

    def _abrir(self, nombre=None, genero="h"):
        if not self.disponible():
            return
        try:
            ruta = P.ruta_frente(self.u.rutas.base())
            anterior = P.leer(ruta)
            if nombre is None:
                if not anterior:
                    self.decir(self.t("Primero envía un personaje desde Puerto Bravo o crea uno aquí.",
                                      "Send a character from Puerto Bravo first or create one here."))
                    return
                perfil = anterior
            else:
                pila, _, apellido = nombre.strip().partition(" ")
                perfil = P.nuevo(pila, apellido.strip(), genero)
                perfil["objetos"]["botiquin"] = 2
        except (ValueError, OSError):
            self.decir(self.t("Revisa el nombre y el archivo de intercambio. No se cambió el personaje.",
                              "Check the name and exchange file. Your character is unchanged."))
            return
        self.sesion = Sesion(ruta, perfil, anterior)
        self.decir(self.resumen())

    def crear(self):
        m, t = self.u.m, self.t

        def elegir(valor):
            if not valor.strip():
                self.decir(t("Escribe un nombre.", "Enter a name."))
                return

            def crear_con(genero):
                self.app.quitar(menu)
                self._abrir(valor, genero)

            menu = m.Menu(self.app, t("Personaje nuevo", "New character"), [
                m.Opcion(t("Mujer", "Female"), lambda: crear_con("m")),
                m.Opcion(t("Hombre", "Male"), lambda: crear_con("h"))])
            self.app.poner(menu)

        self.app.poner(m.EntradaTexto(self.app, t("Nombre y apellido opcional", "Name and optional surname"),
                                     elegir, maximo=40))

    def enviar(self):
        sesion = self.sesion
        t = self.t

        def guardar():
            if not self.disponible() or sesion is not self.sesion:
                return
            try:
                sesion.enviar(confirmado=True)
            except (ValueError, OSError):
                self.decir(t("No se envió. Revisa el archivo y su versión antes de volver a cargarlo.",
                             "Could not send. Check the file and its revision before reloading."))
                return
            self.decir(t("Listo. Carga el personaje en Puerto Bravo.",
                         "Ready. Load this character in Puerto Bravo."))

        if sesion.reemplaza:
            self.u.m.confirmar(self.app, t("¿Reemplazar al otro personaje del archivo compartido por ",
                                          "Replace the other shared character with ") +
                               _nombre(sesion.perfil) + "?", guardar)
        else:
            guardar()

    def _casilla(self, clave, titulo, ayuda=""):
        s = self.sesion
        return self.u.m.Opcion(titulo, lambda: setattr(s, clave, not getattr(s, clave)), ayuda,
                               casilla=lambda: getattr(s, clave))

    def trucos(self):
        t = self.t
        return [self._casilla("auto", t("Recoger monedas de los bots rivales automáticamente",
                                        "Automatically collect opposing bots’ coins"),
                              t("25 euros por rival visible, una vez por práctica.",
                                "25 euros per visible opponent, once per round.")),
                self._casilla("recuperar", t("Recuperar salud mientras estés en pie",
                                             "Restore health while active")),
                self._casilla("reutilizar", t("Botiquín reutilizable", "Reusable first aid kit"),
                              t("Necesitas al menos un botiquín y seguir en pie.",
                                "You need at least one kit and must still be active."))]

    def menu_ronda(self, juego):
        m, t = self.u.m, self.t

        def robar():
            euros = juego.ronda.recoger(juego.blanco)
            self.decir(t("Has recogido 25 euros.", "Collected 25 euros.") if euros else
                       t("Elige con Tab un bot rival visible al que aún no hayas robado.",
                         "Use Tab to select a visible opposing bot you have yet to rob."))

        def curar():
            self.decir(self.resumen() if juego.ronda.botiquin() else
                       t("Necesitas un botiquín y estar en pie con salud reducida.",
                         "You need a first aid kit and must be active with reduced health."))

        ops = [m.Opcion(t("Robar al bot seleccionado", "Rob selected bot"), robar),
               m.Opcion(t("Usar un botiquín", "Use a first aid kit"), curar),
               *self.trucos(), m.Opcion(self.resumen, self.inventario),
               m.Opcion(t("Enviar a Puerto Bravo", "Send to Puerto Bravo"), self.enviar)]
        self.app.poner(m.Menu(juego.app, t("Práctica sin clasificación", "Unranked practice"), ops))

    def mapas(self):
        m, t = self.u.m, self.t

        def iniciar(ficha):
            if self.disponible():
                self.u.partida.iniciar_local(_AppLocal(self), ficha, "conquista", bots=8,
                                             pantalla_local=self.u.JuegoLocal)

        opciones = [m.Opcion(f.get("nombre") or f.get("id", "?"), lambda f=f: iniciar(f))
                    for f in self.u.partida.catalogo.fichas()]
        self.app.poner(m.Menu(self.app, t("Mapa para la práctica", "Practice map"), opciones,
                              intro=t("Durante la práctica pulsa Escape para usar el personaje y los trucos.",
                                      "During practice press Escape for your character and cheats.")))

    def opciones(self):
        m, t = self.u.m, self.t
        ops = [m.Opcion(t("Cargar el personaje compartido", "Load shared character"),
                        lambda: self._cambiar(self._abrir)),
               m.Opcion(t("Nuevo personaje de Frente Sonoro", "New Frente Sonoro character"),
                        lambda: self._cambiar(self.crear))]
        if self.sesion:
            ops.extend([m.Opcion(self.resumen, self.inventario),
                        m.Opcion(t("Práctica sin clasificación", "Unranked practice"), self.mapas),
                        *self.trucos(),
                        self._casilla("alias", t("Usar el nombre en campañas locales", "Use name in local campaigns"),
                                      t("Elige Jugar y después Campañas. Solo cambia el nombre genérico.",
                                        "Choose Play, then Campaigns. Only the default name changes.")),
                        m.Opcion(t("Enviar a Puerto Bravo", "Send to Puerto Bravo"), self.enviar)])
        return ops

    def abrir(self):
        if self.disponible():
            self.app.poner(self.u.m.Menu(self.app, self.t("Personaje compartido", "Shared character"),
                                         self.opciones,
                                         intro=self.t("Envía los cambios antes de cerrar el juego.",
                                                      "Send your changes before quitting the game.")))


def opcion_principal(app):
    # El paquete de Puerto Bravo también contiene este módulo. Solo Frente Sonoro
    # carga la interfaz del otro juego, al construir su propio menú principal.
    from juego.interfaz import menus, partida
    from juego.nucleo import i18n, rutas

    class PantallaJuego(_PartidaEnlace, partida.PantallaJuego):
        pass

    control = getattr(app, "_enlace_frente", None)
    if control is None:
        u = SimpleNamespace(m=menus, partida=partida, rutas=rutas, i18n=i18n, JuegoLocal=PantallaJuego)
        control = app._enlace_frente = Control(app, u)
    return menus.Opcion(control.t("Puerto Bravo. Personaje y práctica local",
                                  "Puerto Bravo. Character and local practice"), control.abrir)
