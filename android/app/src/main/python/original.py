"""Sesión local del juego con controles táctiles. Ejecutar en un solo hilo."""
from time import monotonic

from movil_entrada import CODIGO, pulsacion
from movil_idioma import t
from movil_motor import crear
from movil_medios import lote_sonoro


_MAX_FILAS = 20
_PULSO = .075          # intervalo de PuertoBravo.pulso en la actividad
# A velocidad normal, ocho fotogramas por paso al andar y seis al correr.
# Partida cuenta la distancia de cada zancada y admite como máximo 50 ms.
_FOTOGRAMA = 1 / 24
# No se ofrece el actualizador de ejecutables, el juego en red ni las opciones
# de programas, dispositivos o ficheros que sólo existen en la edición de PC.
_ESCRITORIO = (
    "Jugar en un servidor", "Jugar con amigos", "Abrir el manual", "Acerca de",
    "Comunidad de jugadores, no oficial", "Clasificaciones", "Jugar en línea",
    "Nueva partida desde Frente Sonoro", "Enlace de personaje con Frente Sonoro",
    "Actualizaciones", "Buscar una opción", "Registro para informar de fallos",
    "Personas e inteligencia artificial", "Pantalla para baja visión", "Voz",
    "Mods: activar o desactivar", "Lo que juegas en línea, a tu medida",
    "Sonido y música", "Mi música: poner tus canciones en la radio",
    "Aprender los sonidos", "Aprender los sonidos del juego",
    "Exportar a un archivo", "Importar una partida desde un archivo", "Abrir la carpeta de partidas exportadas",
    "Exportar e importar tus opciones", "Asistente de configuración",
)
_COSQUILLAS = ("semicolon", "Tickle or accept tickle tag")
_PALMADA = ("quote", "Offer a playful pat or play tag")
_ACCESOS = (
    ("m", "Phone"), ("c", "Where am I?"), ("o", "Current objective"),
    ("l", "Places and GPS"), ("g", "GPS directions"), ("i", "Inventory"),
    ("j", "Talk or vehicle jobs"), ("q", "Select target"),
    ("shift+tab", "Previous radar target"), ("tab", "Next radar target"),
    ("b", "Set radar beacon"), ("f", "Enter or leave vehicle"),
    ("v", "Status"), ("f5", "Quick save"), ("escape", "Pause"),
)


def _paseo_interior(m):
    return (not getattr(m, "a_bordo", False) and m.mundo.plano is not None
            and m.control.host is None and m.control.vehiculo() is None)


def _radar_interior(m):
    yield "shift+tab", "Previous radar target"
    yield "tab", "Next radar target"
    if _paseo_interior(m):
        yield "b", "Set radar beacon"
        yield "u", "Start or stop walking"


def _gesto_orbital(m, accion):
    """El sector es independiente del vehículo, del perro y del GPS de la calle."""
    if accion in ("mirar:w", "mirar:d", "mirar:s", "mirar:a", "pie:i", "pie:c"):
        return accion.split(":")[1]
    if accion == "comma":
        return "shift+q" if m.patrulla else None
    if accion == "o":
        return "home" if m.patrulla else "o"
    if accion == "backspace" and not m.p.truco("velocidad_mundo"):
        return None
    if accion in ("x", "f", "pie:r", "pie:y", "pie:shift+y"):
        return None
    return accion


def _interior(m):
    """Ofrecer las acciones de la sala sin salir al mapa ni abrir un teclado."""
    yield "return", "Interact"
    if getattr(m, "a_bordo", False):
        yield "l", "On board"
        yield "f", "Return to controls or leave"
    elif m.plano is not None:
        yield "l", "Indoor landmarks"
        if m.p.truco("teletransporte_u"):
            yield "backquote", "Teleport to target"
    yield "j", "Talk"
    if getattr(m.control, "host", None) is None and m.control.vehiculo() is None:
        yield _COSQUILLAS
        if getattr(m, "p", None) is not None and m.p.modo_adulto():
            yield _PALMADA
    yield "q", "Select target"
    yield from _radar_interior(m)
    yield "i", "Inventory"
    yield "m", "Phone"
    yield "c", "Where am I?"
    yield "v", "Status"
    yield "0", "Holster or draw weapon"
    yield ("space", "Attack") if m.control.vehiculo() is None else ("lctrl", "Fire from vehicle")
    yield "f1", "Indoor help"
    if not getattr(m, "a_bordo", False) and m.plano is None:
        yield "escape", "Return to building menu"


def _monteferro(m):
    # Se usan las mismas teclas y permisos que con el teclado físico.
    en_modulo = m.ingreso is not None or m.visita is not None
    if en_modulo:
        yield "return", "Interact"
        yield "l", "People on the wing"
        yield "j", "Talk to target or nearest person"
        if m.control.vehiculo() is None:
            yield "g", "Prison directions"
            if getattr(m.control, "host", None) is None:
                yield _COSQUILLAS
                if m.p.modo_adulto():
                    yield _PALMADA
    yield from _radar_interior(m)
    yield "c", "Where am I?"
    yield "shift+h", "Surrender to guards"
    yield "q", "Select target"
    if en_modulo and m.p.truco("teletransporte_u"):
        yield "backquote", "Teleport to target"
    if en_modulo and m.p.truco("convertir_vehiculo"):
        yield "shift+backquote", "Convert target to money"
    yield ("space", "Attack") if m.control.vehiculo() is None else ("lctrl", "Fire from vehicle")
    yield "0", "Holster or draw weapon"
    yield "i", "Inventory"
    yield "m", "Phone"
    yield "f5", "Quick save"
    yield "escape", "Prison menu" if m.ingreso is not None else "Leave prison"


def _indicaciones_cosquillas(p, texto):
    """La invitación tiene un plazo breve. La voz nombra el botón que aparece en pantalla."""
    from juego.i18n import tr
    boton = t(_COSQUILLAS[1])
    ayuda = tr("Punto y coma o eñe para proponer o aceptar cosquillas a pie.")
    if ayuda in texto:
        texto = texto.replace(ayuda, t("On foot, choose {button} to offer or accept tickles.", button=boton))
    propuesta = p.sis.cosquillas.propuesta
    if propuesta:
        nombre = propuesta[3].nombre
        if p.sis.cosquillas.devolver:
            aviso = tr("Te ríes con {n} y se afianza vuestra amistad. ¡Te toca! Pulsa punto y coma en doce segundos para devolverle las cosquillas.")
            pista = t("You laugh with {n} and grow closer. Your turn! Choose {button} within twelve seconds to tickle back.",
                      n=nombre, button=boton)
        else:
            aviso = tr("{n} te pregunta si te puede hacer cosquillas. Pulsa punto y coma en doce segundos para aceptar.")
            pista = t("{n} asks to tickle you. Choose {button} within twelve seconds to accept.", n=nombre, button=boton)
        texto = texto.replace(aviso.format(n=nombre), pista)
    return texto


def _indicaciones(texto):
    from juego.i18n import tr
    for pista, movil in (
        ("Usa las flechas arriba y abajo para moverte y pulsa Intro para elegir",
         "Swipe right or left, then double tap to choose."),
        ("Arriba y abajo para recorrer los datos. Intro para escribir el nombre; izquierda y derecha para cambiar lo demás",
         "Swipe between details. Double tap for a name. Swipe up to adjust other settings."),
        ("Arriba y abajo para recorrer los datos. Intro para escribir el nombre; izquierda y derecha para cambiar la voz",
         "Swipe between details. Double tap for a name. Swipe up to adjust other settings."),
        ("Escribe y pulsa Intro. Escape cancela.", "Choose letters, then Submit. Swipe down to cancel.")):
        original = tr(pista)
        if original and original in texto:
            if not original.endswith((".", "。")):
                texto = texto.replace(original + ".", t(movil)).replace(original + "。", t(movil))
            texto = texto.replace(original, t(movil))
    return texto


class Original:
    def __init__(self, carpeta, posiciones=True, detalles=False):
        self._ultimo_pulso = None
        self._escena_pulso = None
        self._flechas_nuevas = set()
        self.sonidos = []
        self.app = crear(carpeta, self.sonidos, _ESCRITORIO, posiciones, detalles)
        from juego import menus, prision_prologo, cerraduras, ventanillas, combate_interiores, mejoras_automaticas
        from juego import espera_prision, sistemas, carretera_viaje, ferrocarril, vuelo_pantalla
        from juego import senderos, cronicas_mundo, orbita, frentes_plano
        self.mapas = (senderos.Senda, frentes_plano.Plano)
        self.frente, self.cronica, self.orbita = frentes_plano.Plano, cronicas_mundo.Recorrido, orbita.Expedicion
        self.conduccion = (carretera_viaje.Viaje, ferrocarril.Cabina, vuelo_pantalla.Crucero)
        self.espera = espera_prision.Espera
        self.casa = sistemas.Interior
        self.interior = combate_interiores.Escena
        self.revisar_mejoras = mejoras_automaticas.actualizar
        self.menus = menus
        self.medios = self.app.mez.biblioteca
        self.prision = prision_prologo.Escena
        self.cerradura = cerraduras.Intento
        self.ventanillas = ventanillas
        self.ultimo = ""
        self.vista = None
        self.en_vehiculo = None
        self.conduciendo = False
        self.serie = 0
        self.campo = 0
        self.filas = ()

    def configurar_voz(self, posiciones, detalles, subtitulos=True, seguidas=False, fin_voz=0, locucion=-1):
        self.app.posiciones = bool(posiciones)
        self.app.detalles = bool(detalles)
        self.app.cfg.v.update(menu_posicion=bool(posiciones), detalle_voz="normal",
                              voces_seguidas=bool(seguidas), voces_subtitulos="siempre" if subtitulos else "no")
        pantalla = self.app.pila[-1] if self.app.pila else None
        self.medios.subtitulos = bool(subtitulos)
        self.medios.locucion = int(locucion)
        cambio = self.medios.seguidas != bool(seguidas)
        self.medios.seguidas = bool(seguidas)
        if not isinstance(pantalla, self.menus.Dialogo):
            return
        if cambio:
            self.vista = None  # Añadir o retirar el botón de pausa al volver de los ajustes.
            pantalla._hueco = 0.
            if not seguidas:
                pantalla.pausado = False
        canal = pantalla.canal
        # Un evento de la frase que se saltó nunca debe terminar la siguiente.
        if fin_voz and canal is not None and canal.activo and canal.identificador == abs(fin_voz):
            canal.parar()
            if fin_voz < 0 and not subtitulos:
                pantalla._como = "lector"
                pantalla._t = 0.
                self.app.voz.registro.append(self.ultimo)

    def _menu(self, m):
        filas = tuple(o.texto for o in m.opciones)
        if self.vista is not m or self.filas != filas:
            self.serie += 1
            self.filas = filas
        pagina = m.i // _MAX_FILAS * _MAX_FILAS
        fin = min(len(filas), pagina + _MAX_FILAS)
        if pagina:
            yield [f"pagina:{self.serie}:{pagina - _MAX_FILAS}", "Previous page"]
        for i in range(pagina, fin):
            yield [f"fila:{self.serie}:{i}", filas[i]]
        if fin < len(filas):
            yield [f"pagina:{self.serie}:{fin}", "Next page"]

    def _elegir(self, m, clave):
        partes = clave.split(":")
        if (len(partes) != 3 or partes[1] != str(self.serie) or not partes[2].isascii()
                or not partes[2].isdecimal() or len(partes[2]) > 7 or m is not self.vista
                or not isinstance(m, self.menus.Menu)):
            return
        i = int(partes[2])
        # Una fila encolada antes de cambiar de página conserva la misma serie.
        if partes[0] != "pagina" and i // _MAX_FILAS != m.i // _MAX_FILAS:
            return
        if i >= len(m.opciones) or i >= len(self.filas) or self.filas[i] != m.opciones[i].texto:
            self.app.decir(t("This menu has changed. Choose again."), True)
            return
        m.i = i
        if partes[0] == "foco":
            return
        if partes[0] == "pagina":
            m.leer()
        else:
            self.app.inyectar(CODIGO["return"])

    def _movimiento(self, m):
        if isinstance(m, self.interior):
            return not (getattr(m, "a_bordo", False) and getattr(m, "tipo", "") == "asiento")
        return m is self.app.partida or isinstance(m, (self.prision, *self.conduccion, *self.mapas))

    def _en_vehiculo(self, m):
        if m is self.app.partida:
            return bool(m.j.veh)
        if isinstance(m, self.orbita):
            return False
        if isinstance(m, (self.prision, self.interior)):
            return m.control.vehiculo() is not None
        return None

    def _conduciendo(self, m):
        return (m is self.app.partida and m.j.veh is not None and not m.j.veh.muerto
                and getattr(m, "pasajero", None) is None and not m.chofer_conduce())

    def _radar(self, m):
        return (m is self.app.partida or isinstance(m, self.orbita)
                or (isinstance(m, (self.prision, self.interior)) and _paseo_interior(m)))

    def _avanzar(self, m, toque=False):
        # El reloj conserva la fracción de fotograma entre llamadas. Un retraso
        # de Android no debe cambiar la longitud de las zancadas ni acumular
        # una cola de movimientos al volver de una pausa.
        ahora = monotonic()
        anterior = self._ultimo_pulso
        if anterior is None or ahora - anterior > .4:
            anterior = ahora - _FOTOGRAMA
        pasos = round((ahora - anterior) / _FOTOGRAMA)
        if toque:
            # Un gesto que empieza y termina entre pulsos toma prestado un
            # fotograma del mismo reloj. Nunca encadenar adelantos.
            if pasos < 0:
                return
            anterior = max(anterior, ahora - _FOTOGRAMA)
            pasos = 1
        elif pasos > 3:
            pasos = 3
            anterior = ahora - pasos * _FOTOGRAMA
        for _ in range(pasos):
            self._flechas_nuevas.clear()
            anterior += _FOTOGRAMA
            self._ultimo_pulso = anterior
            # Guardar el instante de la pisada aunque un pulso recupere varios
            # fotogramas. El reproductor usa diferencias, no el reloj de Python.
            self.app.mez.instante_paso = round(anterior * 1000)
            try:
                self.app.paso(_FOTOGRAMA)
            finally:
                self.app.mez.instante_paso = None
            if not self.app.activo or not self.app.pila or self.app.pila[-1] is not m:
                self._ultimo_pulso = None
                break

    def _entrada(self, m, clave):
        a = self.app
        if clave == "tecla:pie:y" and m is a.partida and not m.j.veh and not m.j.perro:
            # Usar las mismas ofertas, donativo y límites que en la protectora.
            from juego.menus_extra import protectora
            x, y = m.pos()
            refugio = min((l for l in m.lugares.values() if l.tipo == "protectora"),
                          key=lambda l: (l.mapa != m.mundo.id, (l.x-x)**2 + (l.y-y)**2), default=None)
            if refugio:
                protectora(m, refugio)
                return
            # En un mundo sin protectora, conservar la indicación de Y.
            clave = "tecla:y"
        if clave.startswith("tecla:mirar:"):
            # Los atajos de vuelo, las marchas y los cambios de carril comparten
            # W/A/S/D. El gesto siempre consulta, incluso con un vehículo en marcha.
            direccion = clave.removeprefix("tecla:mirar:")
            if direccion in ("w", "d", "s", "a") and self._radar(m):
                grados = "wdsa".index(direccion) * 90
                p = a.partida
                if m is p:
                    p.mirar((p.frente() + grados) % 360)
                elif isinstance(m, (self.prision, self.interior)) and not m.terminada and m.control_valido():
                    with m.contexto():
                        p.mirar((p.frente() + grados) % 360)
            return
        if clave == "tecla:g" and isinstance(m, (self.prision, self.interior)) and self._radar(m):
            m.guia()
            return
        if clave in ("tecla:turno", "tecla:radio", "tecla:velocidad", "tecla:ventanillas"):
            if not self._conduciendo(m):
                return
            if clave == "tecla:turno":
                from juego import trucos_trabajos
                if not trucos_trabajos.menu_j(m):
                    m.alternar_trabajo()
            elif clave == "tecla:radio":
                m.sis.radio_propia.tecla_r(False)
            elif clave == "tecla:ventanillas":
                if not m.sis.ventanillas.tecla():
                    m.decir(t("Vehicle windows") + ", " + t("off"), True)
            else:
                from juego.i18n import tr
                v = m.j.veh
                m.decir(tr("{int} kilómetros por hora.").format(int=int(abs(v.vel) * 3.6)) + m.altura_txt(v), True)
            return
        if clave == "audio":
            if self.medios.fichas and (m is a.pila[0] or m is a.partida):
                self.medios.menu(a)
            return
        if clave == "tecla:b" and isinstance(m, (self.prision, self.interior)) and _paseo_interior(m):
            # Tab ya marca el punto de la sala. Confirmarlo sin modificar el GPS exterior.
            if m.destino:
                from juego.i18n import tr
                m.p.decir(tr(m.destino["nombre"]), True)
            else:
                m.guia()
            return
        if clave.startswith("foco:"):
            self._elegir(m, clave)
            return
        if clave.startswith(("fila:", "pagina:")):
            self._elegir(m, clave)
            return
        tipo, _, valor = clave.partition(":")
        if tipo == "texto":
            if isinstance(m, self.menus.EntradaTexto):
                m.texto = "".join(c for c in valor if c.isprintable())[:m.maximo]
                a.inyectar(CODIGO["return"])
            return
        if clave == "repetir":
            a.voz.registro.append(self.ultimo)
            return
        if clave == "inicio":
            return
        if clave == "estado" and m is not a.partida:
            if isinstance(m, self.menus.Menu):
                m.leer()
            else:
                a.voz.registro.append(self.ultimo)
            return
        tecla = pulsacion(valor if tipo in ("pulsar", "soltar", "tecla") else clave)
        if not tecla:
            return
        k, mod, texto = tecla
        if tipo == "soltar":
            if k in self._flechas_nuevas and k in a.teclas:
                self._avanzar(m, toque=True)
            self._flechas_nuevas.discard(k)
            a.teclas.discard(k)
            if k == CODIGO["escape"]:
                a._saliendo_menus = False
            return
        if k == CODIGO["escape"] and m is a.pila[0] and not a.partida:
            a.salir()
            return
        if k == CODIGO["f10"]:
            a.decir(t("The Android preview is offline."), True)
            return
        if tipo != "pulsar" or k not in a.teclas:
            flecha = k in (CODIGO["left"], CODIGO["up"], CODIGO["right"], CODIGO["down"])
            movimiento = flecha and self._movimiento(m)
            a.inyectar(k, mod, texto, soltar=tipo != "pulsar" and not movimiento)
            if movimiento and a.pila[-1] is m:
                if tipo == "pulsar":
                    self._flechas_nuevas.add(k)
                else:
                    self._avanzar(m, toque=True)
                    a.teclas.discard(k)

    def _ruta(self, m):
        frente = isinstance(m, self.frente)
        orbita = isinstance(m, self.orbita)
        yield "return", "Interact"
        yield "l", "Choose a stop"
        if orbita:
            yield "shift+tab", "Previous radar target"
            yield "tab", "Next radar target"
            yield "shift+f6", "Previous radar category"
            yield "f6", "Next radar category"
            yield "b", "Set radar beacon"
        yield "u", "Start or stop walking"
        if m.p.truco("teletransporte_u"):
            yield "backquote", "Teleport to target"
        yield "c", "Where am I?"
        viajeros = m.p.cfg["viajeros_epocas"] and (m.tripulacion.personal if orbita else m.viajeros)
        if viajeros:
            yield "n" if orbita else "j", "Locate travellers"
        if m.p.cfg["prisiones_epocas"] and (frente or orbita or m.prision) and not getattr(m, "sin_prision", False):
            yield "p", "Visit prison"
        if orbita:
            from juego import cenit, laboratorio_orbital, poderes_orbita
            yield "m", "Orbital actions"
            yield "v", "Status"
            yield "i", "Orbital powers"
            if isinstance(m, cenit.Distrito):
                if viajeros:
                    yield "j", "Talk to a nearby resident"
                yield "o", "Jobs in Zenith"
            else:
                yield "o", "Current objective"
                if laboratorio_orbital.activo(m):
                    yield "x", "Orbital laboratory"
            if m.p.truco("velocidad_mundo"):
                yield "backspace", "World speed"
            yield "period", "Wait one turn"
            if m.patrulla:
                yield "q", "Select target"
                yield "shift+q", "Previous enemy"
                yield "home", "Read selected enemy"
                yield "space", "Attack"
                yield "t", "Negotiate a truce"
            if poderes_orbita.paso(m.p, m.d):
                for tecla, rumbo in (("up", "North"), ("down", "South"), ("left", "West"), ("right", "East")):
                    yield "shift+" + tecla, t("Long stride") + ". " + t(rumbo)
        elif frente and m.combate:
            yield "z", "Take cover"
            yield "space", "Attack"
            yield "v", "Use relic"
        elif isinstance(m, self.cronica):
            from juego import magia
            if m.cuaderno:
                yield "i", "Expedition journal"
                if m.pagina.d["paso"] < 3:
                    yield "r", "Restock one ration"
            yield "v", "Use relic"
            if m.pagina.f["anio"] >= -300000 and magia.paso_en_relato(m.p):
                yield "comma", "Prepare or put away Mist Step"
                if m.niebla:
                    yield "space", "Cast Mist Step"
        yield "f1", "Game help"
        yield "escape", "Back"

    def _pantalla(self, m):
        # Las sendas heredan de Menu, pero aceptan movimiento y no tienen filas.
        if isinstance(m, self.mapas):
            titulo = str(m.ficha["anio"]) if isinstance(m, self.frente) else m.titulo
            return titulo, [["tecla:" + k, nombre] for k, nombre in self._ruta(m)]
        if isinstance(m, self.menus.Menu):
            botones = list(self._menu(m))
            if isinstance(m, self.cerradura) and m.recinto is not None:
                botones.append(["tecla:shift+h", "Surrender to guards"])
            return m.titulo, botones
        if isinstance(m, self.prision):
            return "Monteferro Prison", [["tecla:" + k, nombre] for k, nombre in _monteferro(m)]
        if isinstance(m, self.interior):
            return m.l.nombre, [["tecla:" + k, nombre] for k, nombre in _interior(m)]
        if getattr(m, "permite_paseo", False):
            return "On board", [["tecla:f", "Walk around on board"], ["aceptar", "Continue journey"],
                                ["atras", "Back"], ["tecla:i", "Inventory"], ["repetir", "Repeat"]]
        if isinstance(m, self.menus.Dialogo):
            botones = [["aceptar", "Next line"], ["repetir", "Repeat line"]]
            if m.seguida():
                botones.append(["pausaHistoria", "Pause or resume story"])
            return "Story", botones + [["atras", "Skip scene"]]
        if isinstance(m, self.menus.EntradaTexto):
            return m.titulo, [["tecla:tab", "Suggestion"]] if m.propuestas() else []
        if m is self.app.partida:
            botones = []
            for k, nombre in _ACCESOS:
                botones.append(["tecla:" + k, nombre])
                if k == "b":
                    botones.append(["tecla:y", "GPS autopilot"] if m.j.veh else ["tecla:u", "Start or stop walking"])
                if k == "j" and not m.j.veh:
                    tecla, rotulo = _COSQUILLAS
                    botones.append(["tecla:" + tecla, rotulo])
                    if m.modo_adulto():
                        botones.append(["tecla:" + _PALMADA[0], _PALMADA[1]])
                if k == "j" and self.ventanillas.tiene(m):
                    botones.append(["tecla:shift+p", "Vehicle windows"])
            if m.truco("teletransporte_u"):
                botones.append(["tecla:backquote", "Teleport to target"])
            if m.truco("convertir_vehiculo"):
                botones.append(["tecla:shift+backquote", "Convert target to money"])
            botones.append(["tecla:lctrl", "Fire from vehicle"] if m.j.veh else ["tecla:space", "Attack"])
            botones.append(["tecla:0", "Holster or draw weapon"])
            if not m.j.veh:
                botones += [["tecla:comma", "Next weapon or spell"], ["tecla:r", "Reload"]]
            if self.medios.fichas:
                botones.append(["audio", "Game audio"])
            return "Puerto Bravo", botones
        botones = [["repetir", "Repeat"], ["tecla:space", "Space"]]
        if isinstance(m, self.casa) or getattr(m, "sanitario_a_bordo", None) is not None:
            botones.append(["tecla:i", "Inventory"])
        return "Puerto Bravo", botones

    def accion(self, clave):
        a = self.app
        antes = a.pila[-1]
        p = a.partida
        andando = bool(p and getattr(p, "paseo_auto", False))
        mision = p.mision if p else None
        a.mez.llegada = False
        if clave == "pausaHistoria":
            if not isinstance(antes, self.menus.Dialogo) or not antes.seguida():
                return {}
            clave = "tecla:space"
        if clave in ("inicio", "pausa", "reanudar", "tick") or id(antes) != self._escena_pulso:
            self._ultimo_pulso = None
            self._escena_pulso = id(antes)
            self._flechas_nuevas.clear()
        if clave.startswith("calle:"):
            # Un gesto iniciado en la calle no debe mover el cursor ni aceptar una
            # pregunta que se abrió mientras esperaba su turno en el hilo del juego.
            clave = clave.removeprefix("calle:")
            if not clave.startswith("soltar:") and (not clave.startswith(("tecla:", "pulsar:"))
                    or not self._movimiento(antes)):
                return {}
            if clave == "tecla:f" and antes is not a.partida:
                return {}
            if clave in ("tecla:y", "tecla:shift+y", "tecla:turno", "tecla:radio",
                         "tecla:velocidad", "tecla:ventanillas") and not self._conduciendo(antes):
                return {}
            if isinstance(antes, self.orbita) and clave.startswith("tecla:"):
                accion = _gesto_orbital(antes, clave.removeprefix("tecla:"))
                if accion is None:
                    return {}
                clave = "tecla:" + accion
            if clave.startswith("tecla:pie:"):
                # Un gesto encolado a pie nunca cambia el piloto al subir a un vehículo.
                tecla = clave.removeprefix("tecla:pie:")
                if tecla not in ("i", "c", "y", "shift+y", "r") or not self._radar(antes) or self._en_vehiculo(antes):
                    return {}
                if tecla in ("y", "shift+y") and antes is not a.partida:
                    a.decir(t("Use dog controls outside on foot."), True)
                    clave = "inicio"
                elif tecla != "y" or antes.j.perro:
                    clave = "tecla:" + tecla
            if clave in ("tecla:tab", "tecla:shift+tab", "tecla:b", "tecla:u", "tecla:shift+f6", "tecla:f6",
                         "tecla:g", "tecla:o", "tecla:v", "tecla:m") or clave.startswith("tecla:mirar:"):
                if not self._radar(antes):
                    return {}
                # Al volante U daría media vuelta. Y activa o reanuda el piloto del GPS.
                if clave == "tecla:u" and antes is a.partida and antes.j.veh:
                    clave = "tecla:y"
        if clave.startswith("barrido:"):
            # Un doble toque rápido puede llegar antes de que Android pinte la nueva fila.
            # Usar el cursor del juego, nunca el índice viejo ni otro menú que ya lo sustituyó.
            serie, _, tecla = clave.removeprefix("barrido:").partition(":")
            if (serie != str(self.serie) or tecla not in ("up", "down", "return")
                    or antes is not self.vista or not isinstance(antes, self.menus.Menu)
                    or isinstance(antes, self.mapas) or not antes.opciones):
                return {}
            if tecla == "return" and (not 0 <= antes.i < min(len(antes.opciones), len(self.filas))
                                      or antes.opciones[antes.i].texto != self.filas[antes.i]):
                a.decir(t("This menu has changed. Choose again."), True)
                clave = "inicio"
            else:
                # Misma voz, efectos de borde y navegación que las flechas y la tecla Intro.
                clave = "tecla:" + tecla
        if clave == "pausa":
            self.medios.anterior = None
            a.teclas.clear()
            a._saliendo_menus = False
            a.cfg.guardar()
            return {}
        if clave == "reanudar":
            # Los menús no tienen pulsos, pero deben recuperar el audio tras apagar la pantalla.
            self.medios.anterior = None
            return self.medios.entorno(a, antes)
        if clave == "impulso":
            self._avanzar(antes)
            clave = "tick"
        elif clave == "tick":
            # Partida limita cada paso a 50 ms. Dos medios pasos conservan los
            # 75 ms de la actividad y no acumulan tiempo al volver de una pausa.
            a.paso(_PULSO / 2)
            if a.activo and a.pila and a.pila[-1] is antes:
                a.paso(_PULSO / 2)
        else:
            self._entrada(antes, clave)
        if not a.activo or not a.pila:
            a.cfg.guardar()
            return {"salir": True, "reloj": False}
        m = a.pila[-1]
        # Android suspende los pulsos mientras el menú está abierto. Una operación de caja
        # debe aplicar las mejoras antes de presentar de nuevo los importes, sin avanzar el reloj.
        if (isinstance(m, self.menus.Menu) and not isinstance(m, self.mapas) and a.partida and clave not in ("inicio", "tick", "repetir")
                and not clave.startswith(("soltar:", "foco:"))):
            self.revisar_mejoras(a.partida)
        if m is a.partida and m is not antes and not a.voz.registro:
            a.partida.donde(False)
        if isinstance(m, self.menus.Menu) and a.partida not in a.pila and self.medios.ajustes["fondo"]:
            # Sin avanzar el reloj de la partida ni esperar a un primer fotograma.
            a._musica(0)
        entorno = self.medios.entorno(a, m)
        if p is not None and a.partida is p:
            # Llegar a una etapa puede dejar el destino en el GPS. No seguir
            # caminando bajo el aviso ni arrastrar la ruta a la misión siguiente.
            aceptada = bool(p.mision and p.mision is not mision)
            parada = andando and (a.mez.llegada or not p.gps or not p.paseo_auto)
            cambio = self._movimiento(antes) and (m is not antes or self._en_vehiculo(m) and not self.en_vehiculo)
            if parada or aceptada or cambio:
                if andando and (parada or aceptada):
                    p.parar_paseo()
                entorno["detenerPasos"] = True
                # Solo las capas del propio paso llevan el quinto campo. Las
                # voces, el aviso de llegada y los peatones se oyen completos.
                self.sonidos[:] = [fila for fila in self.sonidos if len(fila) < 5]
        mensajes = a.voz.registro
        sonidos = lote_sonoro(self.sonidos, entorno)
        self.sonidos.clear()
        en_vehiculo = self._en_vehiculo(m)
        conduciendo = self._conduciendo(m)
        # Evitar reconstruir el árbol de accesibilidad doce veces por segundo.
        # Si cambia el vehículo, actualizar también el disparador aunque no haya locución.
        if ((clave == "tick" or clave.startswith(("soltar:", "foco:"))) and m is self.vista
                and en_vehiculo == self.en_vehiculo and conduciendo == self.conduciendo and not mensajes):
            if sonidos:
                entorno["sonidos"] = sonidos
            return entorno
        titulo, opciones = self._pantalla(m)
        if getattr(m, "reloj_actividad", False) and a.partida and a.partida.truco("velocidad_mundo"):
            from juego.i18n import tr
            opciones.append(["tecla:backspace", tr("Velocidad del mundo")])
        if isinstance(m, (self.prision, self.menus.Dialogo)) or getattr(m, "permite_paseo", False):
            titulo = t(titulo)
        opciones = [[k, v if k.startswith("fila:") else t(v)] for k, v in opciones]
        entrada = isinstance(m, self.menus.EntradaTexto)
        if entrada and m is not self.vista:
            self.campo += 1
        self.vista = m
        self.en_vehiculo = en_vehiculo
        self.conduciendo = conduciendo
        texto = ""
        locuciones = []
        if mensajes:
            for mensaje in mensajes:
                canal = getattr(mensaje, "canal", "gps" if clave == "tecla:g" else
                                "avisos" if clave == "tick" and self._movimiento(m) else "principal")
                if locuciones and locuciones[-1][0] == canal:
                    locuciones[-1][1] += " " + mensaje
                else:
                    locuciones.append([canal, str(mensaje)])
            self.ultimo = " ".join(mensajes)
            if m is a.partida or isinstance(m, self.interior):
                self.ultimo = _indicaciones_cosquillas(a.partida, self.ultimo)
            texto = self.ultimo
            mensajes.clear()
        elif clave == "inicio":
            texto = self.ultimo
        menu = isinstance(m, self.menus.Menu) and not isinstance(m, self.mapas)
        datos = dict(titulo=titulo, texto=texto, opciones=opciones, sonidos=sonidos,
                     caminar=not (entrada or isinstance(m, self.menus.Dialogo)),
                     calle=self._movimiento(m), escribir=entrada,
                     # La espera avanza en primer plano. Su menú ya ofrece Baños como fila hablada.
                     reloj=isinstance(m, (self.cerradura, self.espera)) or not (menu or entrada))
        if en_vehiculo is not None:
            datos["enVehiculo"] = en_vehiculo
            datos["radar"] = self._radar(m)
            if isinstance(m, self.orbita):
                datos["orbital"] = True
            datos["accesoVehiculo"] = m is self.app.partida
            datos["conduciendo"] = conduciendo
        datos.update(entorno)
        if a.abrir_voz:
            datos["abrirVoz"] = True
            a.abrir_voz = False
        if locuciones:
            if m is a.partida or isinstance(m, self.interior):
                for fila in locuciones:
                    fila[1] = _indicaciones_cosquillas(a.partida, fila[1])
            datos["locuciones"] = locuciones
        if texto and isinstance(m, (self.menus.Menu, self.menus.EntradaTexto)):
            tactil = _indicaciones(texto)
            if tactil != texto:
                datos["textoGestos"] = tactil
        if (isinstance(m, self.menus.Dialogo) and getattr(m, "canal", None) and m.canal.activo
                and self.medios.ajustes["dialogo"] and self.medios.fichas and clave != "repetir"):
            datos["grabada"] = True
            datos["leerSubtitulo"] = self.medios.subtitulos
        if menu and m.opciones:
            datos["seleccion"] = f"fila:{self.serie}:{m.i}"
            datos["totalFilas"] = len(m.opciones)
            if a.detalles:
                datos["ayudas"] = {k: m.opciones[int(k.rsplit(":", 1)[1])].ayuda or ""
                                   for k, _ in opciones if k.startswith("fila:")}
        if entrada:
            datos.update(maximo=m.maximo, campo=self.campo, valor="" if m.secreto else m.texto, secreto=m.secreto)
        return datos
