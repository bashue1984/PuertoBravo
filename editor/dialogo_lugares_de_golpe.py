"""Las ventanas de «Añadir muchos lugares de golpe»: donde se pega o se importa la lista, y la vista previa de lo que se va a
crear. La lógica está en lugares_de_golpe.py."""
import wx

from juego.i18n import tr

from . import lugares_de_golpe
from .accesibilidad import voz
from .accesibilidad.dialogos import crear_botonera, mostrar_error, mostrar_mensaje, preparar_dialogo
from .accesibilidad.nombres import crear_campo
from .formulario import con_letra, letra_de


class DialogoLista(wx.Dialog):
    """La localidad y el texto con un lugar en cada línea."""

    def __init__(self, padre, cat, mod, mapa="puerto_bravo", texto=""):
        titulo = tr("Añadir muchos lugares de golpe")
        super().__init__(padre, title=titulo, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER, name=titulo)
        self.cat, self.mod = cat, mod
        usadas = {letra_de(tr("&Cancelar"))}
        self.mapas = cat.opciones("mapa", mod)
        sizer = wx.BoxSizer(wx.VERTICAL)
        _, self.mapa = crear_campo(self, con_letra(tr("Localidad"), usadas) + ":", wx.Choice, choices=[n for _, n in self.mapas], sizer=sizer, ayuda=tr(
            "Dónde van los lugares de las líneas que no digan otra localidad."))
        self.mapa.SetSelection(next((n for n, m in enumerate(self.mapas) if m[0] == mapa), 0))
        _, self.texto = crear_campo(self, con_letra(tr("Lista, un lugar en cada línea: nombre; tipo; sitio"), usadas) + ":", wx.TextCtrl, value=texto, style=wx.TE_MULTILINE | wx.TE_DONTWRAP | wx.TE_RICH2,
                                    size=(700, 280), sizer=sizer, ayuda=tr(
            "Escribe o pega la lista. En cada línea, el nombre, el tipo y el sitio, separados por punto y coma; detrás puede ir una descripción y lo demás escrito campo=valor. "
            "El botón Cómo se escribe trae ejemplos, los barrios y todos los tipos. Con el tabulador sales de este campo."))
        sizer.SetItemMinSize(self.texto, 700, 280)
        fila = wx.BoxSizer(wx.HORIZONTAL)
        for texto_boton, ayuda, accion in (
                (tr("Importar de un archivo..."), tr("Pone en la lista el texto de un archivo txt o de una hoja de cálculo guardada como csv."), self.importar),
                (tr("Cómo se escribe..."), tr("Ejemplos, los barrios de la localidad elegida, todos los tipos de lugar y los campos que se pueden añadir."), self.guia)):
            b = wx.Button(self, label=con_letra(texto_boton, usadas))
            b.SetHelpText(ayuda)
            b.Bind(wx.EVT_BUTTON, lambda e, f=accion: f())
            fila.Add(b, 0, wx.RIGHT, 6)
        sizer.Add(fila, 0, wx.ALL, 5)
        botones = crear_botonera(self, wx.OK | wx.CANCEL)
        b = self.FindWindow(wx.ID_OK)
        b.SetLabel(con_letra(tr("Ver lo que se va a crear"), usadas))
        b.SetHelpText(tr("Revisa la lista y enseña los errores de cada línea y los lugares que saldrían. Todavía no se crea nada."))
        sizer.Add(botones, 0, wx.ALIGN_RIGHT | wx.ALL, 10)
        self.SetSizerAndFit(sizer)
        preparar_dialogo(self, foco_inicial=self.texto)
        self.CentreOnParent()

    def localidad(self):
        return self.mapas[self.mapa.GetSelection()][0]

    def importar(self):
        with wx.FileDialog(self, tr("Elige el archivo con la lista"), wildcard=tr("Listas (*.txt;*.csv;*.tsv)|*.txt;*.csv;*.tsv|Todos los archivos|*.*"), style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as dlg:
            if dlg.ShowModal() == wx.ID_OK:
                self.poner_archivo(dlg.GetPath())
        self.texto.SetFocus()

    def poner_archivo(self, ruta):
        """El texto del archivo, detrás de lo que ya hubiera escrito."""
        try:
            nuevo = lugares_de_golpe.leer_archivo(ruta)
        except (OSError, ValueError) as e:
            mostrar_error(self, tr("No se pudo leer la lista.\n{e}").format(e=e), tr("Importar de un archivo"))
            return
        antes = self.texto.GetValue().rstrip()
        self.texto.SetValue(f"{antes}\n{nuevo}" if antes else nuevo)
        self.texto.SetInsertionPoint(0)
        voz.hablar(tr("Lista importada: {n} lugares").format(n=len(lugares_de_golpe.filas(self.texto.GetValue()))), interrumpir=False)

    def guia(self):
        mostrar_mensaje(self, lugares_de_golpe.guia(self.localidad(), self.cat, self.mod), tr("Cómo se escribe la lista"))
        self.texto.SetFocus()

    def ir_a_linea(self, n):
        """Deja el cursor al principio de esa línea."""
        self.texto.SetFocus()
        self.texto.SetInsertionPoint(max(0, self.texto.XYToPosition(0, n - 1)))
        self.texto.ShowPosition(self.texto.GetInsertionPoint())


class DialogoVistaPrevia(wx.Dialog):
    """Errores, avisos y lo que se va a crear, para leerlo entero antes de decidir."""

    def __init__(self, padre, plan, cat, mod):
        titulo = tr("Vista previa de los lugares")
        super().__init__(padre, title=titulo, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER, name=titulo)
        usadas, n = set(), len(plan.nuevos)
        sizer = wx.BoxSizer(wx.VERTICAL)
        _, self.texto = crear_campo(self, con_letra(tr("Qué se va a crear"), usadas) + ":", wx.TextCtrl, value=lugares_de_golpe.en_texto(plan, cat, mod),
                                    style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2, size=(720, 320), sizer=sizer, ayuda=tr(
            "Primero las líneas con errores, después los avisos y al final los lugares, con el sitio que se ha encontrado para cada uno. Todavía no se ha creado nada."))
        sizer.SetItemMinSize(self.texto, 720, 320)
        botones = crear_botonera(self, (wx.OK if n else 0) | wx.CANCEL, predeterminado=wx.ID_OK if n else wx.ID_CANCEL)
        if n:
            crear = self.FindWindow(wx.ID_OK)
            que = (tr("Crear solo el lugar que está bien") if n == 1 else tr("Crear solo los {n} que están bien").format(n=n)) if plan.errores else (
                tr("Crear el lugar") if n == 1 else tr("Crear los {n} lugares").format(n=n))
            crear.SetLabel(con_letra(que, usadas))
            crear.SetHelpText(tr("Añade estos lugares al mod. Después se pueden quitar todos a la vez con Deshacer, en el menú Mod."))
        volver = self.FindWindow(wx.ID_CANCEL)
        volver.SetLabel(con_letra(tr("Volver a la lista"), usadas))
        volver.SetHelpText(tr("No crea nada y vuelve al texto, para corregirlo."))
        sizer.Add(botones, 0, wx.ALIGN_RIGHT | wx.ALL, 10)
        self.SetSizerAndFit(sizer)
        preparar_dialogo(self, foco_inicial=self.texto)
        self.CentreOnParent()


def anadir(padre, cat, mod, mapa="puerto_bravo"):
    """Abre la lista y la vista previa hasta que se crean los lugares o se cancela. Devuelve la tanda creada, o None."""
    with DialogoLista(padre, cat, mod, mapa) as dlg:
        while dlg.ShowModal() == wx.ID_OK:
            voz.hablar(tr("Buscando sitio para los lugares"), interrumpir=False)
            with wx.BusyCursor():
                plan = lugares_de_golpe.analizar(dlg.texto.GetValue(), dlg.localidad(), cat, mod)
            with DialogoVistaPrevia(dlg, plan, cat, mod) as vista:
                if vista.ShowModal() == wx.ID_OK:
                    return lugares_de_golpe.crear(plan, mod)
            if plan.errores:
                wx.CallAfter(dlg.ir_a_linea, plan.errores[0][0])
    return None
