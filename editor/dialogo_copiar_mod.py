"""La ventana «Copiar de otro mod»: se elige el mod, la sección y lo que se quiere, y luego se repasa todo lo que va a venir
antes de traerlo. La lógica está en copiar_mod.py."""
import os

import wx

from juego import gestor_mods, rutas
from juego.i18n import tr

from . import copiar_mod
from .accesibilidad import voz
from .accesibilidad.dialogos import crear_botonera, mostrar_error, mostrar_mensaje, preparar_dialogo
from .accesibilidad.nombres import crear_campo
from .formulario import con_letra, letra_de


def _botones(dialogo, texto_aceptar, ayuda, usadas):
    """Aceptar, con el nombre de lo que hace, y Cancelar."""
    usadas.add(letra_de(tr("&Cancelar")))
    sizer = crear_botonera(dialogo, wx.OK | wx.CANCEL)
    b = dialogo.FindWindow(wx.ID_OK)
    b.SetLabel(con_letra(texto_aceptar, usadas))
    b.SetHelpText(ayuda)
    return sizer, b


class _ConCasillas(wx.Dialog):
    """Lo común de las dos ventanas: una lista de casillas y el botón que las marca o desmarca todas."""

    def _lista(self, etiqueta, ayuda, sizer, usadas, alto):
        _, self.lista = crear_campo(self, con_letra(etiqueta, usadas) + ":", wx.CheckListBox, size=(680, alto), ayuda=ayuda, sizer=sizer)
        self.boton_todos = wx.Button(self, label=con_letra(tr("Marcar o desmarcar todo"), usadas))
        self.boton_todos.SetHelpText(tr("Si queda algo sin marcar, lo marca todo; si ya está todo marcado, lo desmarca."))
        self.boton_todos.Bind(wx.EVT_BUTTON, lambda e: self.todos())
        sizer.Add(self.boton_todos, 0, wx.LEFT | wx.BOTTOM, 5)

    def todos(self):
        n = self.lista.GetCount()
        marcar = len(self.lista.GetCheckedItems()) < n
        for i in range(n):
            self.lista.Check(i, marcar)
        self._marcado()
        voz.hablar(tr("Todo marcado: {n}").format(n=n) if marcar else tr("Nada marcado"))

    def _marcado(self):
        pass


class DialogoElegir(_ConCasillas):
    """De qué mod, qué sección y qué cosas."""

    def __init__(self, padre, mod):
        super().__init__(padre, title=tr("Copiar de otro mod"), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER, name=tr("Copiar de otro mod"))
        self.fuente = None
        self.marcas = set()                      # {(sección, posición)}: se conservan al cambiar de sección
        self.claves = []
        propio = os.path.normcase(os.path.abspath(mod.ruta)) if mod.ruta else None
        self.rutas = [(self._nombre(n, activo), os.path.join(rutas.MODS, n)) for n, activo in gestor_mods.listar()
                      if os.path.normcase(os.path.join(rutas.MODS, n)) != propio]
        self.propio = propio
        usadas = {letra_de(tr("&Cancelar"))}
        sizer = wx.BoxSizer(wx.VERTICAL)
        _, self.mods = crear_campo(self, con_letra(tr("Mod del que copiar"), usadas) + ":", wx.Choice, choices=[n for n, _ in self.rutas],
                                   ayuda=tr("Los mods de la carpeta data, mods. Si el tuyo está en otro sitio, usa el botón Elegir un archivo."), sizer=sizer)
        self.boton_archivo = wx.Button(self, label=con_letra(tr("Elegir un archivo..."), usadas))
        self.boton_archivo.SetHelpText(tr("Abre un mod de cualquier carpeta, en formato pbm o json. Si lleva al lado sus carpetas de sonidos y de voces, también se copian."))
        sizer.Add(self.boton_archivo, 0, wx.LEFT, 5)
        _, self.ficha = crear_campo(self, con_letra(tr("De quién es y qué permite"), usadas) + ":", wx.TextCtrl, style=wx.TE_MULTILINE | wx.TE_READONLY, size=(680, 90),
                                    ayuda=tr("El autor, la licencia y los créditos que dice el propio mod. Se recorre con las flechas."), sizer=sizer)
        _, self.secciones = crear_campo(self, con_letra(tr("Sección"), usadas) + ":", wx.Choice,
                                        ayuda=tr("Solo salen las secciones en las que ese mod tiene algo. Lo que marques en una se conserva al pasar a otra."), sizer=sizer)
        self._lista(tr("Qué quieres copiar"), tr("Marca con la barra espaciadora lo que quieres. Lo que haga falta para que funcione viene solo: lo repasas en la ventana siguiente."), sizer, usadas, 190)
        _, self.politica = crear_campo(self, con_letra(tr("Si algo ya existe en tu mod"), usadas) + ":", wx.Choice,
                                       choices=[tr("dejar el mío"), tr("sustituirlo por el de ese mod"), tr("traerlo con otro nombre")],
                                       ayuda=tr("Vale para lo que tenga el mismo identificador en los dos mods. Con otro nombre, lo que venga y apunte a ello se cambia también."), sizer=sizer)
        self.politica.SetSelection(0)
        botonera, self.boton_ver = _botones(self, tr("Ver lo que se va a traer"), tr("Abre la lista de todo lo que vendría, con lo que falta. Todavía no copia nada."), usadas)
        sizer.Add(botonera, 0, wx.ALIGN_RIGHT | wx.ALL, 10)
        self.SetSizerAndFit(sizer)
        self.mods.Bind(wx.EVT_CHOICE, lambda e: self.cargar(self.rutas[self.mods.GetSelection()][1]))
        self.boton_archivo.Bind(wx.EVT_BUTTON, lambda e: self._archivo())
        self.secciones.Bind(wx.EVT_CHOICE, lambda e: self._seccion())
        self.lista.Bind(wx.EVT_CHECKLISTBOX, lambda e: self._marcado())
        self.boton_ver.Bind(wx.EVT_BUTTON, self._aceptar)
        preparar_dialogo(self, foco_inicial=self.mods)
        self.CentreOnParent()
        if self.rutas:
            self.mods.SetSelection(0)
            self.cargar(self.rutas[0][1])
        else:
            self._pintar([tr("No hay otros mods en la carpeta data, mods. Usa el botón Elegir un archivo.")])

    @staticmethod
    def _nombre(archivo, activo):
        nombre = archivo.split(".")[0].replace("_", " ")
        return nombre if activo else tr("{nombre}, desactivado").format(nombre=nombre)

    def _archivo(self):
        with wx.FileDialog(self, tr("Elige el mod del que copiar"), wildcard=tr("Mods (*.pbm;*.json;*.desactivado)|*.pbm;*.json;*.desactivado|Todos los archivos|*.*"),
                           style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            ruta = dlg.GetPath()
        self.elegir_archivo(ruta)

    def elegir_archivo(self, ruta):
        """Pone en la lista de mods uno de cualquier carpeta y lo abre."""
        if self.propio and os.path.normcase(os.path.abspath(ruta)) == self.propio:
            mostrar_error(self, tr("Ese es el mod que estás editando. Para repetir algo tuyo, usa Duplicar."), tr("Copiar de otro mod"))
            return
        i = next((n for n, (_, r) in enumerate(self.rutas) if os.path.normcase(r) == os.path.normcase(ruta)), None)
        if i is None:
            i = len(self.rutas)
            self.rutas.append((os.path.basename(ruta), ruta))
            self.mods.Append(os.path.basename(ruta))
        self.mods.SetSelection(i)
        self.cargar(ruta)
        self.mods.SetFocus()

    def cargar(self, ruta):
        self.marcas.clear()
        self.fuente = None
        try:
            with wx.BusyCursor():
                self.fuente = copiar_mod.Fuente(ruta)
        except (OSError, ValueError) as e:
            texto = tr("No se puede leer ese mod. {motivo}").format(motivo=e)
            self._pintar([texto])
            voz.hablar(texto)
            return
        self._pintar(self.fuente.ficha())

    def _pintar(self, lineas):
        self.ficha.SetValue("\n".join(lineas))
        self.ficha.SetInsertionPoint(0)
        self.claves = [c for c in copiar_mod.TITULOS if self.fuente and self.fuente.elementos[c]]
        self.secciones.Set([f"{copiar_mod.TITULOS[c]} ({len(self.fuente.elementos[c])})" for c in self.claves])
        if self.claves:
            self.secciones.SetSelection(0)
        self.boton_ver.Enable(bool(self.claves))
        self._seccion()

    def _clave(self):
        i = self.secciones.GetSelection()
        return self.claves[i] if 0 <= i < len(self.claves) else None

    def elegir_seccion(self, clave):
        if clave in self.claves:
            self.secciones.SetSelection(self.claves.index(clave))
            self._seccion()

    def _seccion(self):
        clave = self._clave()
        elementos = self.fuente.elementos[clave] if clave else []
        self.lista.Set([copiar_mod.titulo(clave, d) for d in elementos])
        for i in range(len(elementos)):
            self.lista.Check(i, (clave, i) in self.marcas)
        if elementos:
            self.lista.SetSelection(0)
        self.boton_todos.Enable(bool(elementos))

    def _marcado(self):
        clave = self._clave()
        self.marcas = {m for m in self.marcas if m[0] != clave} | {(clave, i) for i in self.lista.GetCheckedItems()}

    def elegidos(self):
        orden = list(copiar_mod.TITULOS)
        return sorted(self.marcas, key=lambda m: (orden.index(m[0]), m[1]))

    def politica_elegida(self):
        return (copiar_mod.SALTAR, copiar_mod.SUSTITUIR, copiar_mod.RENOMBRAR)[self.politica.GetSelection()]

    def _aceptar(self, evento):
        if not self.marcas:
            mostrar_mensaje(self, tr("No has marcado nada. Marca en la lista, con la barra espaciadora, lo que quieres copiar."), tr("Copiar de otro mod"))
            self.lista.SetFocus()
            return
        evento.Skip()


class DialogoRepasar(_ConCasillas):
    """Todo lo que va a venir, para quitar lo que no se quiera, y lo que falta."""

    def __init__(self, padre, plan):
        super().__init__(padre, title=tr("Lo que se va a traer"), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER, name=tr("Lo que se va a traer"))
        self.piezas = plan.vienen()
        usadas = {letra_de(tr("&Cancelar"))}
        sizer = wx.BoxSizer(wx.VERTICAL)
        self._lista(tr("Se va a traer"), tr("Está todo marcado. Desmarca con la barra espaciadora lo que no quieras; si algo lo necesita, tendrás que ponerlo tú."), sizer, usadas, 230)
        self.lista.Set([p.texto() for p in self.piezas])
        for i in range(len(self.piezas)):
            self.lista.Check(i, True)
        if self.piezas:
            self.lista.SetSelection(0)
        self.boton_todos.Enable(bool(self.piezas))
        _, self.notas = crear_campo(self, con_letra(tr("Avisos"), usadas) + ":", wx.TextCtrl, value="\n".join(plan.lineas()), style=wx.TE_MULTILINE | wx.TE_READONLY, size=(680, 150),
                                    ayuda=tr("Los sonidos y las voces que vienen, lo que falta y a quién pertenece. Se recorre con las flechas."), sizer=sizer)
        botonera, self.boton_traer = _botones(self, tr("Traerlo a mi mod"), tr("Lo pone en el mod que estás editando. No se guarda en el disco hasta que uses Guardar."), usadas)
        self.boton_traer.Enable(bool(self.piezas))
        sizer.Add(botonera, 0, wx.ALIGN_RIGHT | wx.ALL, 10)
        self.SetSizerAndFit(sizer)
        preparar_dialogo(self, foco_inicial=self.lista if self.piezas else self.notas)
        self.CentreOnParent()

    def quitados(self):
        return [p.par for i, p in enumerate(self.piezas) if not self.lista.IsChecked(i)]


def copiar(ventana):
    """El recorrido entero desde la ventana del editor. Devuelve el plan aplicado, o None si se ha cancelado."""
    mod, cat = ventana.mod, ventana.cat
    with DialogoElegir(ventana, mod) as elegir:
        while elegir.ShowModal() == wx.ID_OK:
            pedido = (elegir.fuente, elegir.elegidos(), mod, cat, elegir.politica_elegida())
            with DialogoRepasar(elegir, copiar_mod.planificar(*pedido)) as repasar:
                if repasar.ShowModal() != wx.ID_OK:
                    continue                     # Escape vuelve a la elección, con las marcas como estaban
                plan = copiar_mod.quitar(copiar_mod.planificar(*pedido), repasar.quitados())
            n = copiar_mod.aplicar(plan)
            if not n:
                mostrar_mensaje(ventana, tr("No has dejado nada marcado, así que no se ha copiado nada."), tr("Copiar de otro mod"))
                return None
            texto = [tr("Se han traído {n} elementos de {mod}. Todavía no está guardado: si no te convence, cierra el mod sin guardar.").format(n=n, mod=elegir.fuente.nombre)]
            rotas = copiar_mod.sin_resolver(plan, cat)
            if rotas:
                texto += ["", tr("Esto apunta a cosas que no están y tendrás que arreglarlo:")] + rotas
            mostrar_mensaje(ventana, "\n".join(texto), tr("Copiar de otro mod"))
            return plan
    return None
