"""Sesión local del juego con controles táctiles. Ejecutar en un solo hilo."""
from movil_entrada import CODIGO, pulsacion
from movil_motor import crear


_MAX_FILAS = 20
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
        self.app = crear(carpeta, self.sonidos)
        from juego import menus
        from juego.i18n import tr
        self.menus = menus
        self.ocultas = frozenset(tr(t) for t in _ESCRITORIO)
        self.ultimo = ""
        self.vista = None
        self.serie = 0
        self.filas = ()
        self.seleccion = 0
        self._filtrar()

    def _filtrar(self):
        m = self.app.pila[-1]
        if not isinstance(m, self.menus.Menu) or getattr(m, "_movil_filtrada", None) is m.opciones:
            return
        antes = len(m.opciones)
        if antes:
            m.opciones = [o for o in m.opciones if o.texto not in self.ocultas]
            m.i = min(m.i, max(0, len(m.opciones) - 1))
            if antes != len(m.opciones):
                m._opciones_base = tuple(m.opciones)
                if self.app.voz.registro:
                    n = len(m.opciones)
                    texto = self.app.voz.registro[-1]
                    if texto.endswith(f" of {antes}"):
                        self.app.voz.registro[-1] = texto[:-len(str(antes))] + str(n)
        m._movil_filtrada = m.opciones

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
        if partes[0] == "pagina":
            m.leer()
        else:
            self.app.inyectar(CODIGO["return"])

    def _entrada(self, m, clave):
        a = self.app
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
            a.inyectar(k, mod, texto, soltar=tipo != "pulsar")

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
            a.paso(1 / 12)
        else:
            self._entrada(antes, clave)
        if not a.activo or not a.pila:
            a.cfg.guardar()
            return {"salir": True, "reloj": False}
        m = a.pila[-1]
        self._filtrar()
        mensajes = a.voz.registro
        sonidos = self.sonidos[:12]
        self.sonidos.clear()
        # Evitar reconstruir el árbol de accesibilidad doce veces por segundo.
        # Cuando sólo suena un efecto se conserva el foco y el texto de la vista.
        if (clave == "tick" or clave.startswith("soltar:")) and m is self.vista and not mensajes:
            return {"sonidos": sonidos} if sonidos else {}
        titulo, opciones = self._pantalla(m)
        self.vista = m
        if mensajes:
            self.ultimo = " ".join(mensajes[-5:])
            mensajes.clear()
        entrada = isinstance(m, self.menus.EntradaTexto)
        menu = isinstance(m, self.menus.Menu)
        return dict(titulo=titulo, texto=self.ultimo, opciones=opciones, sonidos=sonidos,
                    caminar=not (entrada or isinstance(m, self.menus.Dialogo)),
                    escribir=entrada, reloj=not (menu or entrada))
