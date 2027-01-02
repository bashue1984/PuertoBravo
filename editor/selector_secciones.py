"""Las secciones del editor en la ventana principal, como lista seguida o en árbol, y la ventana para buscar una por su nombre.
El reparto en grupos está en arbol_secciones.py."""
import wx

from juego.i18n import tr

from . import arbol_secciones
from .accesibilidad import voz
from .accesibilidad.dialogos import crear_botonera, preparar_dialogo
from .accesibilidad.nombres import crear_campo
from .esquema import SECCIONES
from .formulario import con_letra, letra_de

TAMANO = (700, 180)


def _clave_grupo(hijos):
    """Con qué se recuerda un grupo o un subgrupo abierto: la primera de sus secciones, que no cambia con el idioma."""
    return SECCIONES[hijos[0]][0]


class SelectorSecciones(wx.Panel):
    """El control de las secciones. «elegida» es siempre una sección: al pasar por un grupo del árbol se queda la de antes."""

    def __init__(self, padre, etiqueta, al_cambiar, preferencias):
        super().__init__(padre)
        self.etiqueta, self.al_cambiar, self.pref = etiqueta, al_cambiar, preferencias
        self._elegida = 0
        self.control = None
        self._hojas, self._ramas = {}, {}            # número de la sección y clave del grupo: su elemento del árbol
        self._quieto = False                         # montando el control: lo que avise no es de quien edita
        self.SetSizer(wx.BoxSizer(wx.VERTICAL))
        if self.en_arbol:
            self._elegida = next((n for n, x in enumerate(SECCIONES) if x[0] == preferencias["seccion"]), 0)
        self._montar()

    @property
    def en_arbol(self):
        return self.pref["vista_secciones"] == "arbol"

    @property
    def elegida(self):
        """El número de la sección que se está editando. En la lista es la marcada; en el árbol, la última por la que se pasó."""
        if isinstance(self.control, wx.ListBox) and self.control.GetSelection() >= 0:
            return self.control.GetSelection()
        return self._elegida

    # --------------------------------------------------------------- montar
    def _montar(self):
        self._quieto = True
        elegida, self.control = self.elegida, None
        self._elegida = elegida
        sizer = self.GetSizer()
        sizer.Clear(True)
        if self.en_arbol:
            _, self.control = crear_campo(self, self.etiqueta, wx.TreeCtrl, style=wx.TR_HAS_BUTTONS | wx.TR_LINES_AT_ROOT | wx.TR_HIDE_ROOT | wx.TR_SINGLE, size=TAMANO, sizer=sizer, ayuda=tr(
                "Elige qué parte del mod quieres editar. Flecha derecha abre un grupo y flecha izquierda lo cierra o sube a él; asterisco del teclado numérico abre todo lo que tiene dentro. "
                "Intro abre o cierra un grupo y, en una sección, lleva a sus elementos. Control más F busca una sección por su nombre."))
            self._llenar()
            self.control.Bind(wx.EVT_TREE_SEL_CHANGED, self._en_rama)
            self.control.Bind(wx.EVT_TREE_ITEM_ACTIVATED, self._activada)
        else:
            _, self.control = crear_campo(self, self.etiqueta, wx.ListBox, choices=[t for _, t, _ in SECCIONES], style=wx.LB_SINGLE, size=TAMANO, sizer=sizer, ayuda=tr(
                "Elige qué parte del mod quieres editar. Al cambiar de sección cambia la lista de elementos de abajo. Control más F busca una sección por su nombre."))
            self.control.SetSelection(elegida)
            self.control.Bind(wx.EVT_LISTBOX, self._en_lista)
        self._quieto = False
        self.Layout()

    def _llenar(self):
        a = self.control
        raiz = a.AddRoot("")
        self._hojas, self._ramas = {}, {}
        for titulo, subs in arbol_secciones.arbol(SECCIONES):
            g = a.AppendItem(raiz, titulo)
            self._ramas["+" + _clave_grupo(subs[0][1])] = g
            for nombre, numeros in subs:
                s = a.AppendItem(g, nombre)
                self._ramas[_clave_grupo(numeros)] = s
                for n in numeros:
                    self._hojas[n] = a.AppendItem(s, SECCIONES[n][1], data=n)
        for clave, rama in self._ramas.items():
            if clave in self.pref["grupos_abiertos"]:
                a.Expand(rama)
        a.SelectItem(self._hojas[self.elegida])             # abre sus grupos si hace falta
        a.EnsureVisible(self._hojas[self.elegida])

    # --------------------------------------------------------------- eventos
    def _en_lista(self, evento):
        n = self.control.GetSelection()
        if n >= 0:
            self._ahora(n)

    def _en_rama(self, evento):
        evento.Skip()
        item = evento.GetItem()
        if self._quieto or not self.control or not item.IsOk():      # al destruirse, el árbol avisa de cada elemento que pierde
            return
        n = self.control.GetItemData(item)
        if n is not None:
            self._ahora(n)

    def _activada(self, evento):
        item = evento.GetItem()
        if self.control.GetItemData(item) is None:
            self.control.Toggle(item)
        else:
            self.al_cambiar(True)

    def _ahora(self, n):
        self._elegida = n
        self.al_cambiar(False)

    # ------------------------------------------------------------- desde fuera
    def elegir(self, n):
        """Pone esa sección, abriendo sus grupos en el árbol."""
        self._elegida = n
        if self.en_arbol:
            self._quieto = True
            self.control.SelectItem(self._hojas[n])
            self.control.EnsureVisible(self._hojas[n])
            self._quieto = False
        else:
            self.control.SetSelection(n)
        self.al_cambiar(False)

    def poner_vista(self, vista):
        if vista != self.pref["vista_secciones"]:
            self.recordar()
            self.pref["vista_secciones"] = vista
            self._montar()
        self.control.SetFocus()

    def abrir_todo(self, abrir):
        """Abre o cierra todos los grupos. Al cerrarlos, la selección se queda en el grupo grande de la sección elegida."""
        if not self.en_arbol:
            return
        self._quieto = True
        if abrir:
            self.control.ExpandAll()
            self.control.EnsureVisible(self.control.GetSelection())
        else:
            self.control.CollapseAll()
            item = self._hojas[self.elegida]
            self.control.SelectItem(self.control.GetItemParent(self.control.GetItemParent(item)))
        self._quieto = False
        self.control.SetFocus()

    def recordar(self):
        """Deja en las preferencias lo que está abierto y la sección elegida."""
        if self.en_arbol:
            self.pref["grupos_abiertos"] = [k for k, rama in self._ramas.items() if self.control.IsExpanded(rama)]
            self.pref["seccion"] = SECCIONES[self.elegida][0]


class DialogoBuscarSeccion(wx.Dialog):
    """Se escribe parte del nombre y la lista se queda con las secciones que lo tienen; Intro va a la elegida."""

    def __init__(self, padre):
        titulo = tr("Buscar una sección")
        super().__init__(padre, title=titulo, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER, name=titulo)
        usadas = {letra_de(tr("&Cancelar"))}
        self.caminos = {n: f"{g}, {s}" for g, subs in arbol_secciones.arbol(SECCIONES) for s, ns in subs for n in ns}
        self.encontradas = []
        sizer = wx.BoxSizer(wx.VERTICAL)
        _, self.texto = crear_campo(self, con_letra(tr("Buscar"), usadas) + ":", wx.TextCtrl, sizer=sizer, ayuda=tr(
            "Escribe una o varias palabras del nombre de la sección o de su grupo, con o sin tildes. Con flecha abajo pasas a la lista de las encontradas; Intro va a la que esté elegida."))
        _, self.lista = crear_campo(self, con_letra(tr("Secciones encontradas"), usadas) + ":", wx.ListBox, style=wx.LB_SINGLE, size=(640, 240), sizer=sizer, ayuda=tr(
            "Las secciones que tienen lo que has escrito, con su grupo. Intro va a la elegida."))
        botones = crear_botonera(self, wx.OK | wx.CANCEL)
        self.boton = self.FindWindow(wx.ID_OK)
        self.boton.SetLabel(con_letra(tr("Ir a la sección"), usadas))
        self.boton.SetHelpText(tr("Cierra esta ventana y deja elegida esa sección."))
        sizer.Add(botones, 0, wx.ALIGN_RIGHT | wx.ALL, 10)
        self.SetSizerAndFit(sizer)
        self.texto.Bind(wx.EVT_TEXT, lambda e: self.filtrar())
        self.texto.Bind(wx.EVT_KEY_DOWN, self._tecla)
        self.lista.Bind(wx.EVT_LISTBOX_DCLICK, lambda e: self.EndModal(wx.ID_OK))
        preparar_dialogo(self, foco_inicial=self.texto)
        self.filtrar(False)
        self.CentreOnParent()

    def _tecla(self, evento):
        if evento.GetKeyCode() == wx.WXK_DOWN and evento.GetModifiers() == wx.MOD_NONE and self.encontradas:
            self.lista.SetFocus()
        else:
            evento.Skip()

    def filtrar(self, decir=True):
        self.encontradas = arbol_secciones.buscar(SECCIONES, self.texto.GetValue())
        self.lista.Set([f"{SECCIONES[n][1]} ({self.caminos[n]})" for n in self.encontradas])
        if self.encontradas:
            self.lista.SetSelection(0)
        self.boton.Enable(bool(self.encontradas))
        if decir:                                       # el lector no dice que la lista de abajo ha cambiado
            voz.hablar(tr("{n} encontradas. La primera, {nombre}").format(n=len(self.encontradas), nombre=SECCIONES[self.encontradas[0]][1]) if self.encontradas
                       else tr("Ninguna sección con ese nombre"), interrumpir=False)

    def elegida(self):
        s = self.lista.GetSelection()
        return self.encontradas[s] if 0 <= s < len(self.encontradas) else None
