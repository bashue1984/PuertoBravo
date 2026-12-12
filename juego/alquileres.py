"""Alquileres (1.8.6, issue 141): un coche, una bici, un scooter o una moto de agua, por un día.

- Un coche de alquiler, en los aeropuertos y las estaciones de tren: te lo dejan en la calle de al lado.
- Una bici o un scooter, en la plaza Mayor y en las pistas de la Playa Dorada. El scooter pide el carné de moto si la
  opción de carnés lo pide (carnes.py).
- Una moto de agua, en los embarcaderos, como la lancha de alquiler: se devuelve sola al atracar.

Se paga el día y una fianza. A medianoche la empresa recoge lo alquilado allí donde esté (si vas montado, en cuanto te
bajes) y te devuelve la fianza; si lo has destrozado, la fianza se la quedan.

Opción «Alquileres» (Opciones, Vida, reputación y consecuencias): sí o no. Subsistema p.sis.alquileres; el estado en
j.alquiler (estado_evolucion.py).
"""
from . import contenido
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Opcion
from .formato import euros
from . import cruces

AJ = Ajustes("alquileres", {"coche": 60, "bici": 8, "scooter": 25, "moto_agua": 45, "fianza": 200},
             {"frases_alquila": [tr("Alquilas {que} por {euros}, más {fianza} de fianza. Lo tienes {donde}.")],
              "frases_recogen": [tr("La empresa de alquiler ha recogido {que}. Te devuelven la fianza: {fianza}.")],
              "frases_destrozado": [tr("{que} ha acabado destrozado: la empresa se queda con la fianza.")],
              "frases_ya": [tr("Ya tienes algo alquilado: {que}.")]},
             cero=("fianza",))

TIERRA = {"coche": ("utilitario", tr("un coche de alquiler")), "bici": ("bici", tr("una bici de alquiler")), "scooter": ("scooter", tr("un scooter de alquiler"))}
LUGARES = {"aeropuerto": ("coche",), "tren": ("coche",)}
LUGARES_ID = {"plaza_mayor": ("bici", "scooter"), "pistas_playa": ("bici", "scooter")}


def _cfg(p, k, serie):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


@registrar
class Alquileres(Subsistema):
    nombre = "alquileres"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)
        eventos.escuchar("tiempo", self._al_tiempo)
        self._v = None

    def activo(self):
        return _cfg(self.p, "alquileres", True) is not False and contenido.permite(self.p, "alquileres")

    def st(self):
        return self.j.alquiler

    def que_hay(self, l):
        if l is None:
            return ()
        return LUGARES_ID.get(l.id) or LUGARES.get(getattr(l, "tipo", ""), ())

    def opciones_lugar(self, l):
        if not self.activo():
            return []
        ops = []
        for que in self.que_hay(l):
            modelo, nombre = TIERRA[que]
            ops.append(Opcion(tr("Alquilar {n}: {e} el día, más {f} de fianza").format(n=nombre, e=euros(AJ.entero(que)), f=euros(AJ.entero("fianza"))),
                              (lambda que=que: self.alquilar(que)),
                              ayuda=tr("Te lo dejan en la calle de al lado. A medianoche lo recogen y te devuelven la fianza, si no lo has destrozado.")))
        return ops

    def alquilar(self, que):
        p, st = self.p, self.st()
        if st.que:
            return p.app.decir(AJ.frase("frases_ya", que=st.nombre), True)
        if que == "scooter" and hasattr(p.sis, "carnes") and not p.sis.carnes.tiene("moto"):
            p.decir(tr("Para el scooter hace falta el carné de moto: si te para un agente, es un delito."))
        precio = int(AJ.entero(que) * cruces.factor_alquiler(p)) + AJ.entero("fianza")      # la huelga y los alquileres (cruces.py)
        if not p.pagar(precio):
            return None
        modelo, nombre = TIERRA[que]
        x, y, di = p.plaza_cercana()
        v = p.crear_vehiculo(modelo, x, y, di, None, nombre.capitalize(), "alquiler")
        v.propio = True
        self._v = v
        st.que, st.nombre, st.dia = que, nombre, p.dia
        p.son("puerta_coche", cat="interfaz")
        return p.app.decir(AJ.frase("frases_alquila", que=nombre, euros=euros(AJ.entero(que)), fianza=euros(AJ.entero("fianza")), donde=p.situar(x, y, tr("Está"))), True)

    def moto_agua(self, zarpar):
        """En el embarcadero (menus_lugares.embarcadero): alquilar una moto de agua, como la lancha."""
        p = self.p
        if not self.activo():
            return []

        def f():
            if p.pagar(AJ.entero("moto_agua")):
                zarpar("moto_agua", tr("Moto de agua de alquiler"))
        return [Opcion(tr("Alquilar una moto de agua: {e}").format(e=euros(AJ.entero("moto_agua"))), f,
                       ayuda=tr("Como la lancha de alquiler: se devuelve sola al atracar en cualquier muelle."))]

    def _recoger(self):
        p, st = self.p, self.st()
        v = self._v
        destrozado = v is not None and (getattr(v, "muerto", False) or v not in p.vehiculos)
        if v is not None and v in p.vehiculos:
            p.quitar_vehiculo(v)
        if destrozado and v is not None and getattr(v, "muerto", False):
            p.decir(AJ.frase("frases_destrozado", que=st.nombre.capitalize()))
        else:
            contenido.ingreso(p, "alquileres", AJ.entero("fianza"))      # en un servidor que lo tiene en privado, se justifica (contenido.py)
            p.j.banco += AJ.entero("fianza")
            p.decir(AJ.frase("frases_recogen", que=st.nombre, fianza=euros(AJ.entero("fianza"))))
        self._v = None
        st.que, st.nombre, st.dia = "", "", -1

    def _al_dia(self, dia):
        st = self.st()
        if st.que and int(st.dia) < dia and (self._v is None or self.p.j.veh is not self._v):
            self._recoger()

    def _al_tiempo(self, minutos, dt=0.0):
        st = self.st()
        if st.que and int(st.dia) < self.p.dia and self._v is not None and self.p.j.veh is not self._v:
            self._recoger()                                      # ibas montado a medianoche: lo recogen al bajarte


def opciones(si_no):
    return [si_no("alquileres", tr("Alquileres"),
                  tr("Con sí, que es lo de serie, alquilas un coche en los aeropuertos y las estaciones de tren, una bici o un scooter en la plaza Mayor y en las pistas de "
                     "la Playa Dorada, y una moto de agua en los embarcaderos. Se paga el día y una fianza, y a medianoche lo recogen y te la devuelven. Con no, no salen."))]
