"""Llevar desde el panel un servidor que está en otro equipo: la lista de servidores guardados y su ventana.

La ventana es la misma del panel (``ventana.VentanaPanel``) con otro motor detrás (``motor_remoto``): los mismos apartados,
las mismas teclas y las mismas acciones. Aquí solo está lo que cambia: conectarse, la huella del certificado, la clave y
la configuración, que se lee y se guarda en el otro equipo.
"""
from juego.i18n import tr
import re

import wx

from editor.accesibilidad.dialogos import confirmar, crear_botonera, elegir_opcion, mostrar_error, mostrar_mensaje, pedir_texto, preparar_dialogo
from editor.accesibilidad.nombres import crear_campo
from servidor import opciones

from . import NOMBRE, carpeta_servidor
from .cliente_remoto import PUERTO, Libreta, entender_direccion, es_este_equipo, huella_legible
from .configuracion import DialogoConfiguracion
from .motor import ARRANCANDO, EN_MARCHA, PARADO
from .motor_remoto import MotorRemoto
from .ventana import TECLAS, DialogoCopias, VentanaPanel, pedir_clave_nueva, texto_estado

PUESTA = "********"                      # lo que se ve en lugar de una opción secreta que tiene algo puesto
PERMISOS = {"todo": tr("hacer todo"), "moderar": tr("moderar, pero no cambiar opciones, ni parar el servidor, ni borrar cuentas"), "ver": tr("solo mirar")}


class DialogoServidor(wx.Dialog):
    """Los datos de un servidor remoto: para añadirlo o para cambiarlo."""

    def __init__(self, padre, servidor=None):
        s = servidor or {"nombre": "", "equipo": "", "puerto": PUERTO, "cifrado": True, "huella": "", "clave": ""}
        titulo = tr("Cambiar un servidor remoto") if servidor else tr("Añadir un servidor remoto")
        super().__init__(padre, title=titulo, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER, name=titulo)
        self.antes, self.servidor = s, None
        sizer = wx.BoxSizer(wx.VERTICAL)
        _, self.nombre = crear_campo(self, tr("&Nombre para reconocerlo:"), wx.TextCtrl, value=s["nombre"], size=(460, -1), sizer=sizer,
                                     ayuda=tr("El que quieras. Solo se ve en este panel."))
        self.nombre.SetMaxLength(60)
        _, self.direccion = crear_campo(self, tr("&Dirección del servidor:"), wx.TextCtrl, value=s["equipo"], sizer=sizer,
                                        ayuda=tr("La dirección de red o el nombre del equipo del servidor, como 192.168.1.20 o casa.ejemplo.net. Es la misma que usan los jugadores."))
        self.direccion.SetMaxLength(200)
        _, self.puerto = crear_campo(self, tr("&Puerto de la administración:"), wx.SpinCtrl, min=1, max=65535, initial=s["puerto"], size=(140, -1), sizer=sizer,
                                     horizontal=True, expandir=False,
                                     ayuda=tr("El de la administración remota, que no es el del juego. De serie, %d. Es la opción remota_puerto del servidor.") % PUERTO)
        _, self.huella = crear_campo(self, tr("&Huella del certificado, si la conoces:"), wx.TextCtrl, value=huella_legible(s["huella"]), sizer=sizer,
                                     ayuda=tr("Sesenta y cuatro letras y números, con o sin espacios. El servidor la dice en su registro al abrir la administración remota. "
                                              "Si la dejas vacía, se te enseñará la que tenga al conectar para que la compruebes."))
        self.sin_cifrar = wx.CheckBox(self, label=tr("Sin ci&frar, solo para un servidor de este mismo equipo"), name=tr("Sin cifrar"))
        self.sin_cifrar.SetHelpText(tr("Márcalo solo si el servidor está en este equipo, o si llegas a él por un túnel, y tiene el cifrado apagado."))
        self.sin_cifrar.SetValue(not s["cifrado"])
        sizer.Add(self.sin_cifrar, 0, wx.ALL, 6)
        self.guardar = wx.CheckBox(self, label=tr("&Guardar la clave en este equipo"), name=tr("Guardar la clave en este equipo"))
        self.guardar.SetHelpText(tr("Con la casilla marcada no se te pide cada vez. Se guarda cifrada con tu cuenta de Windows: solo la puede leer tu usuario en este equipo. "
                                    "Se guarda la próxima vez que la escribas."))
        self.guardar.SetValue(bool(s["clave"]))
        self.guardar.Enable(Libreta.puede_guardar_clave())
        sizer.Add(self.guardar, 0, wx.ALL, 6)
        sizer.Add(crear_botonera(self, wx.OK | wx.CANCEL), 0, wx.ALIGN_RIGHT | wx.ALL, 10)
        self.SetSizerAndFit(sizer)
        self.Bind(wx.EVT_BUTTON, self._aceptar, id=wx.ID_OK)
        preparar_dialogo(self, foco_inicial=self.nombre)
        self.CentreOnParent()

    def _mal(self, control, texto):
        mostrar_error(self, texto, tr("Hay un valor que no vale"))
        control.SetFocus()

    def _aceptar(self, evento):
        try:
            equipo, puerto = entender_direccion(self.direccion.GetValue(), self.puerto.GetValue())
        except ValueError as e:
            return self._mal(self.direccion, str(e))
        huella = re.sub(r"[\s:]", "", self.huella.GetValue()).lower()
        if huella and not re.fullmatch(r"[0-9a-f]{64}", huella):
            return self._mal(self.huella, tr("La huella son sesenta y cuatro letras y números, de la a a la f y del 0 al 9. Si no la conoces, déjala vacía."))
        cifrado = not self.sin_cifrar.GetValue()
        if not cifrado and not es_este_equipo(equipo):
            return self._mal(self.sin_cifrar, tr("Sin cifrar solo se puede administrar un servidor de este mismo equipo."))
        a = self.antes
        if (equipo, puerto) != (a["equipo"], a["puerto"]) and huella == a["huella"]:
            huella = ""                          # es otro servidor: la huella del de antes no dice nada de este
        clave = a["clave"] if self.guardar.GetValue() and (equipo, puerto) == (a["equipo"], a["puerto"]) else ""
        self.servidor = {"nombre": " ".join(self.nombre.GetValue().split()) or equipo, "equipo": equipo, "puerto": puerto, "cifrado": cifrado, "huella": huella,
                         "clave": clave, "recordar": self.guardar.GetValue()}
        self.EndModal(wx.ID_OK)


class DialogoServidores(wx.Dialog):
    """Los servidores remotos guardados. Al cerrarse con Conectar, ``elegido`` es el servidor."""

    def __init__(self, padre, libreta):
        titulo = tr("Conectar con un servidor remoto")
        super().__init__(padre, title=titulo, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER, name=titulo)
        self.libreta, self.elegido = libreta, None
        sizer = wx.BoxSizer(wx.VERTICAL)
        _, self.lista = crear_campo(self, tr("&Servidores guardados:"), wx.ListBox, style=wx.LB_SINGLE, size=(560, 200), sizer=sizer,
                                    ayuda=tr("Los servidores de otros equipos que has guardado. Intro se conecta con el elegido. El otro servidor tiene que tener encendida su "
                                             "administración remota y una clave puesta; la guía lo explica, con F1 en la ventana del panel."))
        fila = wx.BoxSizer(wx.HORIZONTAL)
        self.botones = []
        for etiqueta, ayuda, hacer in ((tr("&Añadir..."), tr("Guarda los datos de otro servidor."), self.anadir),
                                       (tr("Ca&mbiar..."), tr("Cambia los datos del servidor elegido."), self.cambiar),
                                       (tr("&Quitar..."), tr("Quita de la lista el servidor elegido. Al servidor no le pasa nada."), self.quitar)):
            b = wx.Button(self, label=etiqueta)
            b.SetHelpText(ayuda)
            b.Bind(wx.EVT_BUTTON, lambda e, f=hacer: f())
            fila.Add(b, 0, wx.ALL, 6)
            self.botones.append(b)
        fila.AddStretchSpacer()
        self.b_conectar = wx.Button(self, wx.ID_OK, label=tr("&Conectar"))
        self.b_conectar.SetHelpText(tr("Abre una ventana para llevar el servidor elegido."))
        fila.Add(self.b_conectar, 0, wx.ALL, 6)
        fila.Add(wx.Button(self, wx.ID_CANCEL, label=tr("C&errar")), 0, wx.ALL, 6)
        sizer.Add(fila, 0, wx.EXPAND)
        self.SetSizerAndFit(sizer)
        self.b_conectar.SetDefault()
        self.Bind(wx.EVT_BUTTON, self._conectar, id=wx.ID_OK)
        self.lista.Bind(wx.EVT_LISTBOX_DCLICK, self._conectar)
        self._poner(0)
        preparar_dialogo(self, foco_inicial=self.lista if libreta.servidores else self.botones[0])
        self.CentreOnParent()

    def _poner(self, cual):
        s = self.libreta.servidores
        self.lista.Set([tr("%s, en %s, puerto %d%s") % (x["nombre"], x["equipo"], x["puerto"], tr(", con la clave guardada") if x["clave"] else "") for x in s])
        if s:
            self.lista.SetSelection(max(0, min(cual, len(s) - 1)))
        for control in self.botones[1:] + [self.b_conectar]:
            control.Enable(bool(s))

    def _guardar(self, cual):
        try:
            self.libreta.guardar()
        except OSError as e:
            mostrar_error(self, tr("No se ha podido guardar la lista de servidores.\n%s") % e, tr("Error al guardar"))
        self._poner(cual)
        (self.lista if self.libreta.servidores else self.botones[0]).SetFocus()

    def _editar(self, servidor=None):
        dlg = DialogoServidor(self, servidor)
        r = dlg.servidor if dlg.ShowModal() == wx.ID_OK else None
        dlg.Destroy()
        return r

    def anadir(self):
        s = self._editar()
        if s is not None:
            self.libreta.servidores.append(s)
            self._guardar(len(self.libreta.servidores) - 1)

    def cambiar(self):
        i = self.lista.GetSelection()
        if i < 0:
            return
        s = self._editar(self.libreta.servidores[i])
        if s is not None:
            self.libreta.servidores[i] = s
            self._guardar(i)

    def quitar(self):
        i = self.lista.GetSelection()
        if i >= 0 and confirmar(self, tr("¿Quitar %s de la lista? Al servidor no le pasa nada.") % self.libreta.servidores[i]["nombre"], tr("Quitar un servidor")) == wx.ID_YES:
            del self.libreta.servidores[i]
            self._guardar(i)

    def _conectar(self, evento):
        i = self.lista.GetSelection()
        if i >= 0:
            self.elegido = self.libreta.servidores[i]
            self.EndModal(wx.ID_OK)


def conectar(padre):
    """Pregunta con qué servidor y abre su ventana. Devuelve la ventana, o None si se ha cancelado."""
    libreta = Libreta(carpeta_servidor())
    if libreta.aviso:
        mostrar_error(padre, libreta.aviso)
    dlg = DialogoServidores(padre, libreta)
    s = dlg.elegido if dlg.ShowModal() == wx.ID_OK else None
    dlg.Destroy()
    if s is None:
        return None
    v = VentanaRemota(s, libreta, hablar=padre.hablar)
    v.Show()
    wx.CallAfter(v.arrancar)
    return v


class VentanaRemota(VentanaPanel):
    REMOTA = True

    def __init__(self, servidor, libreta, hablar=True):
        self.servidor, self.libreta = servidor, libreta
        self.dialogo = None                      # la configuración, mientras está abierta
        super().__init__(hablar=hablar)

    def _crear_motor(self, ruta_conf, registrar, avisar):
        return MotorRemoto(self.servidor, registrar=registrar, avisar=avisar)

    def _direccion(self):
        return self.servidor["equipo"]

    def _titulo(self, estado, n):
        return "%s: %s. %s" % (self.servidor["nombre"], {PARADO: tr("sin conexión"), ARRANCANDO: tr("conectando")}.get(estado) or tr("en marcha, jugadores: %d") % n, NOMBRE)

    def _texto_parado(self):
        return tr("No hay conexión con el servidor: conéctate con F5 para poder hacer eso.")

    def _texto_estado(self):
        m, s = self.motor, self.servidor
        lineas = [tr("Servidor remoto: %s, en %s, puerto de administración %d.") % (s["nombre"], s["equipo"], s["puerto"])]
        if m.estado == EN_MARCHA and m.foto:
            # Lo mismo que dice el panel de un servidor de aquí, menos la última línea, que es la carpeta de este equipo.
            suyo = texto_estado(m.estado, m.foto, {}, self.local).split("\n")[:-1]
            return "\n".join(suyo[:1] + lineas + [tr("Lo que se te deja hacer: %s.") % PERMISOS.get(m.permiso, m.permiso)] + suyo[1:])
        if m.estado == ARRANCANDO:
            return "\n".join([m.detalle] + lineas)
        lineas = [tr("Sin conexión. Para conectarte pulsa F5 o el botón Conectar.")] + lineas
        return "\n".join(lineas + ([tr("La última vez: ") + m.ultimo_error] if m.ultimo_error else []))

    # ------------------------------------------------------------ la conexión
    def arrancar(self):
        if self.motor.estado != PARADO:
            return
        clave = self.motor.clave or Libreta.clave_de(self.servidor) or self._pedir_clave("")
        if clave:
            self.SetStatusText(tr("Conectando con %s...") % self.servidor["nombre"])
            self.motor.arrancar(clave)

    def _pedir_clave(self, porque):
        return pedir_texto(self, (porque + "\n" if porque else "") + tr("&Clave de administración de %s:") % self.servidor["nombre"], tr("Clave del servidor remoto"),
                           contrasena=True, max_caracteres=200,
                           ayuda=tr("La que se puso en ese servidor para la administración remota. No es la contraseña de entrada de los jugadores."))

    def _guardar_libreta(self):
        try:
            self.libreta.guardar()
        except OSError as e:
            self._linea(tr("No se ha podido guardar la lista de servidores: %s") % e)

    def _recordar_clave(self):
        """Si se ha pedido guardar la clave, guarda la que acaba de valer, protegida con la cuenta de Windows."""
        s = self.servidor
        if (s.get("clave") or s.get("recordar")) and Libreta.puede_guardar_clave() and Libreta.clave_de(s) != self.motor.clave:
            try:
                s["clave"] = Libreta.proteger(self.motor.clave)
            except OSError as e:
                self._linea(tr("Windows no ha podido proteger la clave, así que no se guarda: %s") % e)
                return
            self._guardar_libreta()

    def _aviso_motor(self, que, dato):
        if not self:
            return
        m = self.motor
        self.refrescar(todo=True, forzar=True)
        if que == "estado":
            if dato == EN_MARCHA:
                self._recordar_clave()
                self.anunciar(tr("Conectado con %s. Jugadores dentro: %d.") % ((m.foto or {}).get("nombre") or self.servidor["nombre"], len((m.foto or {}).get("jugadores", []))))
            elif dato == PARADO and m.fin_de == "":
                self.anunciar(tr("El servidor se ha parado.") if m.apagado else tr("Desconectado de %s.") % self.servidor["nombre"])
            elif dato == ARRANCANDO and m.perdida:
                self.anunciar(m.detalle)
        elif que == "error":
            mostrar_error(self, dato, tr("No hay conexión con el servidor"))
        elif que == "pide_clave":
            m.clave = ""
            clave = self._pedir_clave(dato)
            if clave:
                m.arrancar(clave)
        elif que == "huella":
            self._decidir_huella(dato)

    def _decidir_huella(self, h):
        if h.antes:
            r = elegir_opcion(self, tr("Atención: el certificado de %s no es el de siempre. Puede que en ese servidor lo hayan cambiado o restaurado una copia, o puede que alguien "
                                       "se esté poniendo en medio para quedarse con tu clave. No se le ha mandado nada.\n\nHuella de siempre:\n%s\n\nHuella de ahora:\n%s\n\n"
                                       "No sigas si no sabes por qué ha cambiado.") % (self.servidor["nombre"], huella_legible(h.antes), huella_legible(h.ahora)),
                              tr("La huella del servidor ha cambiado"), [tr("&No conectar"), tr("&Dar por buena la nueva y conectar")])
            vale = r == 1
        else:
            r = elegir_opcion(self, tr("Es la primera vez que te conectas a %s. Comprueba que la huella de su certificado es la misma que dice el servidor en su registro, al abrir la "
                                       "administración remota:\n%s\n\nSi es la misma, se guarda y no se vuelve a preguntar. Todavía no se le ha mandado nada.") % (
                                  self.servidor["nombre"], huella_legible(h.ahora)),
                              tr("Comprobar el servidor"), [tr("&Es la misma: conectar"), tr("&No conectar")])
            vale = r == 0
        if not vale:
            self.anunciar(tr("No se ha conectado."))
            return
        self.servidor["huella"] = h.ahora
        self._guardar_libreta()
        self.arrancar()

    def parar(self, preguntar=True, causa="apagado"):
        if not self._necesita_marcha():
            return False
        n, reinicio = len(self.jugadores), causa == "reinicio"
        texto = (tr("Se avisa a los jugadores, se guarda todo y el servidor vuelve a arrancar solo. Esta ventana se conecta otra vez cuando esté listo.") if reinicio else
                 tr("Se avisa a los jugadores, se guarda todo y el servidor se para. Desde aquí no lo podrás volver a arrancar: hay que hacerlo en su equipo, salvo que allí algo "
                    "lo arranque solo, como Docker."))
        if preguntar and confirmar(self, texto + "\n\n" + tr("Jugadores dentro: %d. ¿Sigues?") % n, tr("Reiniciar el servidor remoto") if reinicio else tr("Parar el servidor remoto"),
                                   peligroso=True) != wx.ID_YES:
            return False
        self._accion("reiniciar" if reinicio else "apagar")
        return True

    def reiniciar(self, preguntar=True):
        self.parar(preguntar=preguntar, causa="reinicio")

    def cerrar(self):
        """Sale del servidor y cierra la ventana. El servidor sigue como estaba."""
        self.reloj.Stop()
        self.motor.desconectar()
        self.motor.clave = ""
        self.Destroy()

    def _al_cerrar(self, evento):
        self.cerrar()

    def copiar_direccion(self):
        direccion = "%s:%s" % (self.servidor["equipo"], (self.motor.foto or {}).get("puerto") or "")
        if self._necesita_marcha():
            self._al_portapapeles(direccion)
            self.decir(tr("Copiada la dirección %s.") % direccion)

    def clave_remota(self):
        if not self._necesita_marcha():
            return
        actual = pedir_texto(self, tr("Clave &actual de administración:"), tr("Clave de la administración remota"), contrasena=True, max_caracteres=200)
        nueva = pedir_clave_nueva(self) if actual else None
        if nueva is None:
            return

        def hecho(r, error):
            if not self:
                return
            if error is None:
                self._recordar_clave()
            self._respuesta("clave", r, error, None, False)
        self.motor.cambiar_clave(actual, nueva, lambda r, error: wx.CallAfter(hecho, r, error))

    # ------------------------------------------------------ mensaje del día y configuración
    def mensaje_dia(self):
        if self._necesita_marcha():
            super().mensaje_dia()

    def configurar(self):
        if self._necesita_marcha():
            self._accion("opciones", tras=self._abrir_configuracion, callar=True)

    def _abrir_configuracion(self, r):
        if self.dialogo is not None:
            return
        cfg = {}
        for s in r["datos"]:
            for o in s["opciones"]:
                if o["clave"] in opciones.POR_CLAVE:           # el servidor puede ser de una versión con opciones que aquí no se conocen
                    cfg[o["clave"]] = o.get("pendiente", o.get("valor", "")) if o["tipo"] != "secreto" else (PUESTA if o.get("puesto") else "")
        dlg = self.dialogo = DialogoConfiguracion(self, cfg, al_aplicar=self._mandar_config, en_marcha=True, claves=set(cfg))
        dlg.SetTitle(tr("Configuración de %s") % self.servidor["nombre"])
        dlg.partida = dlg.crudo()                # lo que hay en los controles sin tocar nada: solo se manda lo que cambie
        try:
            dlg.ShowModal()
        finally:
            self.dialogo = None
            dlg.Destroy()
        self.refrescar(forzar=True)

    def _mandar_config(self, valores):
        dlg = self.dialogo
        crudo = dlg.crudo()
        cambios = {c: valores[c] for c in valores if crudo[c] != dlg.partida[c]}
        if not cambios:
            self.decir(tr("No hay nada que cambiar."))
            return True
        delicadas = [opciones.POR_CLAVE[c].etiqueta for c in cambios if c in opciones.DELICADAS]
        if delicadas and confirmar(dlg, tr("Con estas opciones te puedes quedar fuera, o dejar fuera a los jugadores: %s. ¿Las guardas?") % ", ".join(delicadas),
                                   tr("Opciones delicadas"), peligroso=True) != wx.ID_YES:
            return False
        self.motor.accion("ajustar", {"cambios": cambios}, lambda r, error: wx.CallAfter(self._config_contestada, dlg, crudo, r, error))
        return None

    def _config_contestada(self, dlg, crudo, r, error):
        if not self:
            return
        abierto = dlg is self.dialogo
        if error:
            texto = self._texto_parado() if error == "parado" else error
            mostrar_error(dlg if abierto else self, texto, tr("No se ha podido guardar"))
            if abierto:
                dlg.aplicado({"": texto})
            return
        errores = r["datos"].get("errores") or {}
        if errores:
            if abierto:
                dlg.aplicado(errores)
            else:
                mostrar_error(self, r["texto"])
            return
        self.decir(r["texto"])
        if abierto:
            dlg.partida = crudo
            dlg.aplicado()
        if r["datos"].get("reinicio") and elegir_opcion(wx.GetActiveWindow() or self, r["texto"], tr("Hay cambios que piden reiniciar"), [tr("&Reiniciar ahora"), tr("&Más tarde")]) == 0:
            self.reiniciar(preguntar=False)

    # ------------------------------------------------------------------ copias
    def copia(self):
        if self._necesita_marcha():
            self._accion("copia")

    def restaurar(self):
        if self._necesita_marcha():
            self._accion("copias", tras=self._elegir_copia, callar=True)

    def _elegir_copia(self, r):
        dlg = DialogoCopias(self, [(c["nombre"], c["momento"], c["bytes"], c["automatica"]) for c in r["datos"]], otro_archivo=False)
        nombre = dlg.elegida() if dlg.ShowModal() == wx.ID_OK else None
        con_conf = dlg.con_conf.GetValue()
        dlg.Destroy()
        if nombre and elegir_opcion(self, tr("El servidor avisa a los jugadores, se para, cambia sus datos por los de la copia %s y vuelve a arrancar solo. Lo que hay ahora se guarda antes "
                                            "en otra copia.") % nombre, tr("Restaurar una copia de seguridad"), [tr("&Restaurar"), tr("&No restaurar")]) == 0:
            self._accion("restaurar", copia=nombre, con_conf=con_conf)

    def teclas(self):
        mostrar_mensaje(self, tr("En la ventana de un servidor remoto, F5 se conecta con él y Control+Q cierra la ventana sin pararlo. Las demás teclas son las del panel, menos "
                                 "Control+T.") + "\n\n" + TECLAS, tr("Teclas del panel"))
