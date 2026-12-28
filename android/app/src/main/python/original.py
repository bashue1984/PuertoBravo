"""Sesión local del juego con controles táctiles. Ejecutar en un solo hilo."""
from movil_entrada import CODIGO, pulsacion
from movil_motor import crear


_MAX_FILAS = 20
_PULSO = .075          # intervalo de PuertoBravo.pulso en la actividad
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
_ACCESOS = (
    ("m", "Phone"), ("c", "Where am I?"), ("o", "Current objective"),
    ("l", "Places and GPS"), ("g", "GPS directions"), ("i", "Inventory"),
    ("tab", "Next radar target"), ("b", "Set radar beacon"), ("f", "Enter or leave vehicle"),
    ("v", "Status"), ("f5", "Quick save"), ("escape", "Pause"),
)


class Original:
    def __init__(self, carpeta):
        self.sonidos = []
        self.app = crear(carpeta, self.sonidos, _ESCRITORIO)
        from juego import menus
        self.menus = menus
        self.ultimo = ""
        self.vista = None
        self.serie = 0
        self.campo = 0
        self.filas = ()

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
        if i >= len(m.opciones) or i >= len(self.filas) or self.filas[i] != m.opciones[i].texto:
            self.app.decir("This menu has changed. Choose again.", True)
            return
        m.i = i
        if partes[0] == "foco":
            return
        if partes[0] == "pagina":
            m.leer()
        else:
            self.app.inyectar(CODIGO["return"])

    def _entrada(self, m, clave):
        a = self.app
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
            a.teclas.discard(k)
            if k == CODIGO["escape"]:
                a._saliendo_menus = False
            return
        if k == CODIGO["escape"] and m is a.pila[0] and not a.partida:
            a.salir()
            return
        if k == CODIGO["f10"]:
            a.decir("The Android preview is offline.", True)
            return
        if tipo != "pulsar" or k not in a.teclas:
            flecha = k in (CODIGO["left"], CODIGO["up"], CODIGO["right"], CODIGO["down"])
            movimiento = flecha and m is a.partida
            a.inyectar(k, mod, texto, soltar=tipo != "pulsar" and not movimiento)
            if movimiento and a.pila[-1] is m:
                # Una pulsación táctil muy breve puede terminar entre dos fotogramas.
                # Tiene que existir al menos un fotograma con la flecha pulsada.
                a.paso(.05)
                if tipo != "pulsar":
                    a.teclas.discard(k)

    def _pantalla(self, m):
        if isinstance(m, self.menus.Menu):
            return m.titulo, list(self._menu(m))
        if isinstance(m, self.menus.Dialogo):
            return "Story", [["aceptar", "Next line"], ["repetir", "Repeat line"], ["atras", "Skip scene"]]
        if isinstance(m, self.menus.EntradaTexto):
            return m.titulo, [["tecla:tab", "Suggestion"]] if m.propuestas() else []
        if m is self.app.partida:
            return "Puerto Bravo", [["tecla:" + k, nombre] for k, nombre in _ACCESOS]
        return "Puerto Bravo", [["repetir", "Repeat"], ["tecla:space", "Space"]]

    def accion(self, clave):
        a = self.app
        antes = a.pila[-1]
        if clave == "pausa":
            a.teclas.clear()
            a._saliendo_menus = False
            a.cfg.guardar()
            return {}
        if clave == "tick":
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
        if m is a.partida and m is not antes and not a.voz.registro:
            a.partida.donde(False)
        mensajes = a.voz.registro
        sonidos = self.sonidos[:12]
        self.sonidos.clear()
        # Evitar reconstruir el árbol de accesibilidad doce veces por segundo.
        # Cuando sólo suena un efecto se conserva el foco y el texto de la vista.
        if (clave == "tick" or clave.startswith(("soltar:", "foco:"))) and m is self.vista and not mensajes:
            return {"sonidos": sonidos} if sonidos else {}
        titulo, opciones = self._pantalla(m)
        entrada = isinstance(m, self.menus.EntradaTexto)
        if entrada and m is not self.vista:
            self.campo += 1
        self.vista = m
        texto = ""
        if mensajes:
            self.ultimo = " ".join(mensajes[-5:])
            texto = self.ultimo
            mensajes.clear()
        elif clave == "inicio":
            texto = self.ultimo
        menu = isinstance(m, self.menus.Menu)
        datos = dict(titulo=titulo, texto=texto, opciones=opciones, sonidos=sonidos,
                     caminar=not (entrada or isinstance(m, self.menus.Dialogo)),
                     calle=m is a.partida, escribir=entrada, reloj=not (menu or entrada))
        if menu and m.opciones:
            datos["seleccion"] = f"fila:{self.serie}:{m.i}"
        if entrada:
            datos.update(maximo=m.maximo, campo=self.campo, valor="" if m.secreto else m.texto, secreto=m.secreto)
        return datos
