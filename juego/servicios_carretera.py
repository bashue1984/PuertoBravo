"""Surtidores y alojamiento de carretera con identidad, presencia y menú vigentes."""
import math

from . import afecto_cotidiano as AC
from . import areas_servicio, ciclo_vida, combustible as C, menus_lugares, navegacion_interiores as N, sistemas
from . import acceso_propietarios
from .i18n import tr
from .menus import Menu, Opcion


def es_suyo(l):
    return l is not None and l.get("servicio_carretera") not in (None, "")


def _tipo(l):
    if l is None or l.get("sin_conexion") is not True or l.get("edificio_id") != l.id:
        return None
    tipo = l.get("servicio_carretera")
    if tipo == "surtidor" and l.tipo == "tienda" and C.tiene_surtidor(l):
        return tipo
    if tipo == "descanso" and l.tipo == "hotel":
        return tipo
    return None


def preparar(p, l):
    tipo = _tipo(l)
    if (tipo is None or not N.presente(p, l, surtidor=tipo == "surtidor")
            or ciclo_vida.cuerpo(p)["edad_dias"] < 18 * ciclo_vida.ANIO):
        return False
    return N._entrada(p, l)


def menu_lugar(p, l, surtidor):
    if not preparar(p, l):
        return None
    m = ServicioCarretera(p, l, surtidor)
    p.app.abrir(m)
    return m


def _numero(n):
    return isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n)


class ServicioCarretera(Menu):
    def __init__(self, p, l, surtidor):
        self.p, self.l, self.surtidor = p, l, surtidor
        self.jugador, self.cuerpo, self.mapa = p.j, N.cuerpo_actual(p), p.mundo
        self.vehiculo, self.edificio, self.tipo = p.j.veh, N.edificio(p, l), _tipo(l)
        self.generacion, self.ocupado = 0, False
        super().__init__(p.app, lambda: tr("{nombre}. Tienes {dinero} euros").format(
            nombre=l.nombre, dinero=self.jugador.dinero), self.opciones_servicio, intro=l.desc)

    def aqui(self, horario=True):
        return (self.tipo == _tipo(self.l)
                and N.presente(self.p, self.l, jugador=self.jugador, cuerpo=self.cuerpo, origen=self.mapa,
                               vehiculo=self.vehiculo, horario=horario, surtidor=self.tipo == "surtidor")
                and N.edificio(self.p, self.l) is self.edificio
                and ciclo_vida.cuerpo(self.p)["edad_dias"] >= 18 * ciclo_vida.ANIO)

    def vigente(self, generacion, horario=True):
        return (self.app.partida is self.p and self.app.pila and self.app.pila[-1] is self
                and self.generacion == generacion and self.aqui(horario))

    def refrescar(self, hablar=True):
        self.generacion += 1
        super().refrescar(False)
        for o in self.opciones:
            if o.accion and getattr(o.accion, "__wrapped__", o.accion) != self._volver and not getattr(o, "_carretera_servicio", False):
                hacer = getattr(o, "_carretera_original", o.accion)
                o._carretera_original = hacer
                o.accion = self.accion(lambda g, hacer=hacer: hacer(), True, lambda: True)
        self._opciones_base = tuple(self.opciones)
        if hablar:
            self.leer()

    def al_entrar(self):
        if not self.aqui():
            if self.app.pila and self.app.pila[-1] is self:
                self.app.cerrar(self)
            return
        super().al_entrar()

    def _volver(self):
        if not self.ocupado and self.app.pila and self.app.pila[-1] is self:
            super()._volver()

    def precio_noche(self):
        n = self.l.get("precio_noche", self.p.precio("hotel_noche", 70))
        return int(n) if _numero(n) and 0 <= n <= 2 ** 31 - 1 else None

    def combustible_actual(self):
        v = self.p.vehiculo_para_repostar()
        precio = C.precio_litro(self.l)
        if not _numero(precio) or precio <= 0 or not _numero(C.PRECIO_BIDON) or C.PRECIO_BIDON <= 0:
            return None
        if not N.vehiculo_repostable(self.p, v):
            v = None
        return (v, precio, C.PRECIO_BIDON, C.capacidad(v) if v else None, self.p.litros(v) if v else None)

    def accion(self, hacer, precio, cotizar):
        generacion, usado = self.generacion, False
        def ejecutar():
            nonlocal usado
            if usado or self.ocupado or not self.vigente(generacion):
                return False
            usado = True
            if not N._entrada(self.p, self.l) or not self.vigente(generacion):
                return False
            if precio is None or cotizar() != precio:
                self.refrescar(False)
                self.app.decir(tr("El servicio ha cambiado. Revisa el menú antes de confirmar."), True)
                return False
            self.ocupado = True
            try:
                return hacer(generacion)
            finally:
                self.ocupado = False
                if self.vigente(generacion):
                    self.refrescar(False)
        return ejecutar

    def opciones_servicio(self):
        if not self.aqui():
            return []
        if self.tipo == "surtidor":
            precio = self.combustible_actual()
            if precio is None:
                return []
            opciones = []
            for o in self.surtidor(self.p, self.l):
                hacer = o.accion
                opciones.append(Opcion(o._texto,
                    self.accion(lambda g, hacer=hacer: areas_servicio.servicio(self.p, self.l, hacer), precio, self.combustible_actual),
                    ayuda=o.ayuda, callado=o.callado,
                    varios=self.varios(o.varios, precio) if o.varios else None))
            for o in opciones:
                o._carretera_servicio = True
            return opciones + areas_servicio.informacion(self.p, self.l)
        precio = self.precio_noche()
        if precio is None:
            return []
        opciones = [Opcion(tr("Pasar la noche: {int} euros").format(int=precio),
                       self.accion(lambda g: self.dormir(g, precio), precio, self.precio_noche),
                       ayuda=tr("Pagas al comenzar y duermes ocho horas. Al terminar recuperas la salud, te duchas y quitas la sed. Una interrupción conserva el pago de la habitación y cancela la recuperación pendiente. No se admite a quien tiene a la policía detrás."))]
        opciones[0]._carretera_servicio = True
        if self.jugador.veh is None or self.p.truco_en_vehiculo_al_sitio():
            opciones.append(Opcion(tr("Recorrer el local por dentro"),
                lambda: self.app.abrir(RecorridoCarretera(self)),
                ayuda=tr("Entras y vas de una sala a otra con las flechas izquierda y derecha. En el mostrador te atienden: vuelves a este menú, que es donde se compra o se pide. Dentro, F1 te explica dónde estás.")))
        return opciones + areas_servicio.informacion(self.p, self.l)

    def varios(self, hacer, precio):
        generacion = self.generacion
        def comprar(n):
            if (isinstance(n, int) and not isinstance(n, bool) and 1 <= n <= 100000
                    and self.vigente(generacion)):
                return self.accion(lambda g: areas_servicio.servicio(self.p, self.l, hacer, n),
                                   precio, self.combustible_actual)()
            return False
        return comprar

    def dormir(self, generacion, precio):
        p, j = self.p, self.jugador
        if not self.ocupado or not self.vigente(generacion):
            return False
        if j.estrellas and not acceso_propietarios.permite(p, self.l):
            self.app.son("error")
            self.app.decir(tr("El recepcionista no admite huéspedes con la policía detrás."), True)
            return False
        dinero = j.dinero
        if not _numero(dinero) or not self.vigente(generacion) or self.precio_noche() != precio or not p.pagar(precio):
            return False
        areas_servicio.ingreso(p, self.l, max(0, dinero - j.dinero))
        if not self.vigente(generacion):
            return False
        transcurrido, valido = 0.0, True
        def tiempo(minutos=0.0, dt=0.0):
            nonlocal transcurrido, valido
            valido = valido and self.vigente(generacion, horario=False)
            if valido and _numero(minutos) and minutos > 0:
                transcurrido += minutos
        eventos = p.eventos
        eventos.escuchar("tiempo", tiempo)
        try:
            p.pasar_horas(8, dormir=True)
        finally:
            eventos.dejar("tiempo", tiempo)
        if not valido or not self.vigente(generacion, horario=False) or transcurrido < 480 - 1e-7:
            return False
        AC.premiar(p)
        menus_lugares.recuperar_hotel(p, self.l, j)
        return True


class RecorridoCarretera(sistemas.Local):
    """Recorrido nativo del hotel con la identidad y la presencia del huésped."""
    def __init__(self, menu):
        self.menu, self.ocupado = menu, False
        super().__init__(menu.p, menu.l)

    def vigente(self):
        return (self.menu.aqui() and len(self.app.pila) >= 2
                and self.app.pila[-1] is self and self.app.pila[-2] is self.menu)

    def tecla(self, ev):
        if not self.vigente():
            if self.app.pila and self.app.pila[-1] is self:
                self.app.cerrar(self)
            return
        super().tecla(ev)

    def _usar(self):
        if self.ocupado or not self.vigente():
            return False
        if self.habitaciones[self.i][2] != "sentarse":
            return super()._usar()
        valido, transcurrido = True, 0.
        def tiempo(minutos=0., dt=0.):
            nonlocal valido, transcurrido
            valido = valido and self.vigente()
            if valido and _numero(minutos) and minutos > 0:
                transcurrido += minutos
        eventos = self.p.eventos
        eventos.escuchar("tiempo", tiempo)
        self.ocupado = True
        try:
            self.p.pasar_horas(.5)
        finally:
            self.ocupado = False
            eventos.dejar("tiempo", tiempo)
        if not valido or not self.vigente() or transcurrido < 30 - 1e-7:
            return False
        self.p.cambiar_animo(2)
        self.app.son("pasan_horas")
        self.app.decir(tr('Te sientas un rato. Son las {hora_txt}.').format(hora_txt=self.p.hora_txt()), True)
        return True
