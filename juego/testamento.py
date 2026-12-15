"""Lector opcional de The Testament of Truth para el teléfono y el portátil."""
from . import espiritu_estado, sintesis, testamento_archivo as archivo
from .i18n import tr
from .menus import Menu, Opcion

_PAGINA = 48


def _aviso(app, texto):
    app.son("error")
    app.decir(texto, True)


def _guardar(app, ficha, posicion):
    # Las marcas de esta sesión viven en memoria, fuera de la colección y de la partida.
    marcas = app._marcas_testamento
    marcas.pop(ficha, None)
    if posicion > 0:
        if len(marcas) >= 128:
            marcas.pop(next(iter(marcas)))
        marcas[ficha] = posicion


def _activa(menu):
    return bool(menu.app.pila and menu.app.pila[-1] is menu and espiritu_estado.local(menu.p))


class _Carpeta(Menu):
    def __init__(self, p, raiz, partes):
        self.p, self.raiz, self.partes = p, raiz, partes
        self.filas, omitidos, limitada = archivo.listar(raiz, partes)
        self.pagina = 0
        self.paginas = max(1, (len(self.filas) + _PAGINA - 1) // _PAGINA)
        self.nombre = partes[-1] if partes else tr("El Testamento de la Verdad")
        avisos = []
        if not self.filas:
            avisos.append(tr("No hay documentos ni carpetas disponibles aquí."))
        if omitidos:
            avisos.append(tr("Elementos no disponibles o de formato no compatible: {n}.").format(n=omitidos))
        if limitada:
            avisos.append(tr("Carpeta muy grande. Solo se han revisado las primeras entradas."))
        super().__init__(p.app, self._encabezado, self._opciones, intro=" ".join(avisos), espiritu=True)

    def _encabezado(self):
        if self.paginas == 1:
            return self.nombre
        return tr("{nombre}. Página {n} de {total}").format(nombre=self.nombre, n=self.pagina + 1, total=self.paginas)

    def _pasar(self, cambio):
        if _activa(self) and 0 <= self.pagina + cambio < self.paginas:
            self.pagina += cambio
            self.i = 0
            self.al_entrar()

    def _opciones(self):
        opciones = []
        inicio = self.pagina * _PAGINA
        for nombre, tipo, firma in self.filas[inicio:inicio + _PAGINA]:
            ficha = (self.raiz, self.partes + (nombre,), firma)
            if tipo == "carpeta":
                etiqueta = tr("{nombre}. Carpeta").format(nombre=nombre)
                ayuda = tr("Intro abre la carpeta. Escape vuelve a la anterior.")
            elif tipo == "audio":
                etiqueta = tr("{nombre}. Grabación").format(nombre=nombre)
                ayuda = tr("Abre los controles. El audio empieza solo cuando eliges reproducir.")
            else:
                etiqueta = tr("{nombre}. Documento").format(nombre=nombre)
                ayuda = tr("Lee el texto local por fragmentos. No se abren enlaces ni se ejecuta contenido.")
            opciones.append(Opcion(etiqueta, lambda f=ficha, t=tipo: self._abrir(f, t), ayuda=ayuda))
        if self.pagina + 1 < self.paginas:
            opciones.append(Opcion(tr("Página siguiente"), lambda: self._pasar(1), ayuda=tr("Muestra más elementos de esta carpeta.")))
        if self.pagina:
            opciones.append(Opcion(tr("Página anterior"), lambda: self._pasar(-1), ayuda=tr("Recupera los elementos anteriores de esta carpeta.")))
        opciones.append(Opcion(tr("Volver"), self._volver, ayuda=tr("Vuelve atrás. También sirve Escape.")))
        return opciones

    def _abrir(self, ficha, tipo):
        if not _activa(self):
            return
        try:
            if tipo == "carpeta":
                pantalla = _Carpeta(self.p, ficha[0], ficha[1])
            elif tipo == "audio":
                pantalla = _Grabacion(self.p, ficha)
            else:
                pantalla = _Lectura(self.p, ficha)
        except archivo.ERRORES:
            return _aviso(self.app, tr("No se puede abrir este elemento local. Comprueba que esté disponible sin conexión y vuelve a abrir la carpeta."))
        self.app.abrir(pantalla)


class _Lectura(Menu):
    def __init__(self, p, ficha):
        self.p, self.ficha = p, ficha
        partes, recortado, excluida = archivo.fragmentos(ficha)
        self.total = len(partes)
        avisos = []
        if recortado:
            avisos.append(tr("Vista parcial de un documento largo."))
        if excluida:
            avisos.append(tr("Este documento contiene una referencia a la carpeta excluida de la colección."))
        if not partes:
            avisos.append(tr("No hay texto legible en esta vista."))
        ayuda = tr("Intro avanza. Con las flechas recorres el texto. Punto repite. Escape conserva la posición durante esta sesión.")
        opciones = [Opcion(tr("Fragmento {n} de {total}. {texto}").format(n=i, total=self.total, texto=texto),
                           self._siguiente, ayuda=ayuda) for i, texto in enumerate(partes, 1)]
        super().__init__(p.app, ficha[1][-1], opciones, intro=" ".join(avisos), espiritu=True)
        self.i = min(self.total, self.app._marcas_testamento.get(ficha, 0))

    def _siguiente(self):
        if _activa(self):
            self.app.son("pasar_pagina")
            self.i = min(self.i + 1, len(self.opciones) - 1)
            self.leer()

    def cerrado(self):
        _guardar(self.app, self.ficha, self.i if self.i < self.total else 0)


class _Grabacion(Menu):
    def __init__(self, p, ficha):
        self.p, self.ficha = p, ficha
        self.canal = None
        self.desde = p.app._marcas_testamento.get(ficha, 0)
        self.hasta = self.total = 0
        self.usados = set()
        ayuda = tr("Intro reproduce o pausa. Izquierda y derecha saltan treinta segundos. Escape detiene el audio y conserva la posición durante esta sesión.")
        opciones = [
            Opcion(self._accion, self._alternar, ajuste=self._saltar, ayuda=ayuda),
            Opcion(tr("Oír la posición"), self._posicion, ayuda=tr("Anuncia cuánto has escuchado de la grabación.")),
            Opcion(tr("Volver al principio de la grabación"), self._reiniciar, ayuda=tr("Deja la grabación en pausa al principio.")),
            Opcion(tr("Volver a la carpeta"), self._volver, ayuda=tr("Detiene el audio y vuelve a la carpeta. También sirve Escape."))]
        super().__init__(p.app, ficha[1][-1], opciones, espiritu=True)

    def _accion(self):
        if self.canal is not None:
            return tr("Pausar la grabación")
        if self.desde:
            return tr("Reanudar en el segundo {n}").format(n=int(self.desde))
        return tr("Reproducir la grabación local")

    def _segundo(self):
        if self.canal is None:
            return self.desde
        if self.canal.fin:
            return self.hasta
        return min(self.hasta, self.desde + self.app.mez.posicion(self.canal) / sintesis.SR)

    def _posicion(self):
        minutos, segundos = divmod(int(self._segundo()), 60)
        self.app.decir(tr("{m} minutos y {s} segundos.").format(m=minutos, s=segundos), True)

    def _pausar(self):
        if self.canal is not None:
            self.desde = self._segundo()
            self.canal.parar()
            self.canal = None
            if self.desde >= self.total:
                self.desde = 0

    def _alternar(self):
        if not _activa(self):
            return
        if self.canal is None:
            self.app.voz.callar()
            self._tocar()
        else:
            self._pausar()
            self.leer()

    def _saltar(self, cambio):
        if not _activa(self) or not self.total:
            return
        seguir = self.canal is not None
        self._pausar()
        self.desde = min(max(0, self.total - 1), max(0, self.desde + 30 * cambio))
        self._posicion()
        if seguir:
            self._tocar()

    def _reiniciar(self):
        self._pausar()
        self.desde = 0
        self.i = 0
        self.leer()

    def _tocar(self):
        try:
            datos, self.total, self.hasta = archivo.tramo(self.ficha, self.desde)
        except archivo.ERRORES:
            self.canal = None
            self.desde = 0
            return _aviso(self.app, tr("No se ha podido reproducir el MP3 local. Comprueba que esté completo y disponible sin conexión."))
        turno = self.app._turno_testamento = 1 - getattr(self.app, "_turno_testamento", 0)
        nombre = "_testamento_" + str(turno)
        self.usados.add(nombre)
        self.app.mez.registrar(nombre, datos)
        self.canal = self.app.mez.sonar(nombre, cat="interfaz")

    def actualizar(self, dt):
        super().actualizar(dt)
        if self.canal is None:
            return
        if not _activa(self):
            self._pausar()
        elif self.canal.fin:
            self.canal = None
            if self.hasta + .001 >= self.total:
                self.desde = 0
                self.app.decir(tr("Fin de la grabación."), True)
            else:
                self.desde = self.hasta
                self._tocar()

    def cerrado(self):
        self._pausar()
        _guardar(self.app, self.ficha, self.desde)
        for nombre in self.usados:
            self.app.mez.registrar(nombre, ())
            self.app.mez.sonidos.pop(nombre, None)


def menu_testamento(p):
    """Abre la biblioteca instalada por el jugador. No hay descargas ni rutas de la partida."""
    app = p.app
    if not espiritu_estado.local(p):
        return _aviso(app, tr("Esta biblioteca está disponible en partidas sin conexión."))
    if not hasattr(app, "_marcas_testamento"):
        app._marcas_testamento = {}
    raiz = archivo.instalada()
    if raiz:
        try:
            menu = _Carpeta(p, raiz, ())
        except archivo.ERRORES:
            menu = None
        if menu is not None:
            app.abrir(menu)
            return menu
    _aviso(app, tr("La colección local de El Testamento de la Verdad no está disponible. Abre Componentes religiosos aquí o en Opciones, Actualizaciones. También puedes usar tu carpeta truestar."))
