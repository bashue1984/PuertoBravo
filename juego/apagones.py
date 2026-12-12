"""Los apagones y tus negocios con el mundo (1.8.5, del estudio de otros juegos accesibles). Opciones «apagones» y
«negocios_mundo» (Opciones, El tiempo, las noticias y las fiestas).

- Tus negocios notan el mundo: lo que dan cada medianoche sube o baja con la gente que hay por la calle, que depende del
  tiempo, de la estación, de las fiestas y de las noticias (el verano llena la ciudad, una gota fría la vacía). Antes solo
  cambiaban los precios de las tiendas; tus negocios daban siempre lo mismo.
- Los apagones: con un temporal o una gota fría, y alguna vez sin más, un barrio se queda sin luz unas horas. Se avisa al
  empezar y al volver la luz; al entrar en el barrio se nota (las farolas apagadas, la calle más quieta). Tus negocios de
  ese barrio dan menos ese día, y un atraco allí deja menos búsqueda: sin corriente no hay alarmas ni cámaras.

Subsistema p.sis.apagones; el estado en j.apagones (estado_evolucion.py). Los números y las frases, en los datos
(evolucion.json, sección apagones) y en el editor.
"""
import random

from . import contenido
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar

AJ = Ajustes("apagones", {
    "temporal_pct": 35, "azar_pct": 4, "horas_min": 3, "horas_max": 9, "negocio_pct": 50, "menos_busqueda": 1,
    "sensibilidad": 60, "factor_min": 70, "factor_max": 140,
}, {
    "temporales": ["temporal", "gota_fria"],
    "frases_empieza": [tr("Se ha ido la luz en {barrio}. Las farolas, los semáforos y las alarmas, apagados.")],
    "frases_vuelve": [tr("Ha vuelto la luz en {barrio}.")],
    "frases_entras": [tr("En {barrio} no hay luz: farolas apagadas y persianas bajadas.")],
    "frases_idea": [tr("Hay un apagón en {barrio}: sin alarmas, un atraco allí deja menos búsqueda.")],
}, cero=("temporal_pct", "azar_pct", "negocio_pct", "menos_busqueda", "sensibilidad"))


def _cfg(p, k, serie):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


@registrar
class Apagones(Subsistema):
    nombre = "apagones"

    def __init__(self, p):
        super().__init__(p)
        self._barrio_visto = None

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)
        eventos.escuchar("tiempo", self._al_tiempo)

    def _ahora(self):
        return self.p.dia * 1440 + self.p.reloj

    def activo(self):
        return bool(_cfg(self.p, "apagones", True)) and contenido.permite(self.p, "apagones")

    def en(self, mapa, barrio):
        """¿Hay apagón ahora en ese barrio de esa localidad?"""
        st = self.j.apagones
        return (self.activo() and st.barrio and st.barrio == barrio and st.mapa == mapa and st.desde <= self._ahora() < st.hasta)

    def _barrio_de(self, l):
        """El barrio de un lugar: el que trae, o el de su sitio si es de la localidad en la que estás."""
        b = getattr(l, "barrio_id", None)
        if b is None and getattr(l, "mapa", None) == getattr(self.p.mundo, "id", None):
            try:
                b = self.p.mundo.barrio(l.x, l.y)["id"]
            except (AttributeError, KeyError, IndexError, TypeError, ValueError):
                b = None
        return b

    def en_lugar(self, l):
        return l is not None and self.en(getattr(l, "mapa", None), self._barrio_de(l))

    def nombre_barrio(self):
        st = self.j.apagones
        try:
            return next((b["nombre"] for b in self.p.mundo.barrios if b["id"] == st.barrio), st.barrio)
        except (AttributeError, KeyError, IndexError, TypeError, ValueError):
            return st.barrio

    # ------------------------------------------------------------------ cada día
    def _al_dia(self, dia):
        p, st = self.p, self.j.apagones
        if not self.activo() or getattr(p.mundo, "tipo", "") in ("mar", "recinto"):
            return
        t = p.cl_tiempo() if hasattr(p, "cl_tiempo") else None
        temporal = bool(t) and t.get("id") in AJ.lista("temporales")
        prob = AJ("temporal_pct") if temporal else AJ("azar_pct")
        if random.random() * 100 >= prob:
            return
        barrios = [b for b in getattr(p.mundo, "barrios", []) if b.get("id")]
        if not barrios:
            return
        b = random.choice(barrios)
        desde = dia * 1440 + random.randint(0, 20) * 60
        st.mapa, st.barrio, st.desde = p.mundo.id, b["id"], desde
        st.hasta = desde + 60 * random.randint(AJ.entero("horas_min"), max(AJ.entero("horas_min"), AJ.entero("horas_max")))
        st.dicho = 0

    def _al_tiempo(self, minutos, dt=0.0):
        p, st = self.p, self.j.apagones
        if not st.barrio or not self.activo():
            return
        ahora = self._ahora()
        if st.dicho == 0 and ahora >= st.desde:
            st.dicho = 1
            if p.mundo.id == st.mapa:
                p.son("apagon", cat="ambiente", vol=0.7)
                p.decir(AJ.frase("frases_empieza", barrio=self.nombre_barrio()))
        if st.dicho == 1 and ahora >= st.hasta:
            st.dicho = 2
            if p.mundo.id == st.mapa:
                p.decir(AJ.frase("frases_vuelve", barrio=self.nombre_barrio()))
            st.barrio = ""
            return
        if st.dicho == 1 and p.mundo.id == st.mapa and p.j.veh is None:
            try:
                b = p.mundo.barrio(*p.pos())["id"]
            except (AttributeError, KeyError, IndexError, TypeError, ValueError):
                return
            if b != self._barrio_visto:
                self._barrio_visto = b
                if b == st.barrio:
                    p.decir(AJ.frase("frases_entras", barrio=self.nombre_barrio()))

    # ------------------------------------------------------------------ lo que cambia
    def factor_negocio(self, l):
        """Lo que multiplica lo que da un negocio tuyo esta medianoche: la gente en la calle y el apagón (partida._cobrar_negocios)."""
        p = self.p
        if p.en_servidor:
            return 1.0
        f = 1.0
        if _cfg(p, "negocios_mundo", True) and hasattr(p, "mc_factor"):
            try:
                gente = float(p.mc_factor("peatones"))
            except (AttributeError, KeyError, IndexError, TypeError, ValueError):
                gente = 1.0
            f = 1.0 + (gente - 1.0) * AJ("sensibilidad") / 100.0
            f = max(AJ("factor_min") / 100.0, min(AJ("factor_max") / 100.0, f))
        st = self.j.apagones
        if self.activo() and st.barrio and getattr(l, "mapa", None) == st.mapa and self._barrio_de(l) == st.barrio and st.desde < p.dia * 1440 + 1440:
            f *= AJ("negocio_pct") / 100.0
        return f

    def menos_busqueda(self, l):
        """Lo que baja la búsqueda de un atraco en un barrio sin luz (atracos.py)."""
        return AJ.entero("menos_busqueda") if self.en_lugar(l) else 0

    def idea(self):
        st = self.j.apagones
        if st.barrio and st.desde <= self._ahora() < st.hasta and self.activo():
            return AJ.frase("frases_idea", barrio=self.nombre_barrio())
        return ""


def opciones(si_no):
    return [
        si_no("negocios_mundo", tr("Tus negocios notan el tiempo, la estación y las fiestas"),
              tr("Con sí, que es lo de serie, lo que dan tus negocios cada medianoche sube o baja con la gente que hay por la calle: el verano y las fiestas la "
                 "llenan, una gota fría o un temporal la vacían. Con no, dan siempre lo mismo, como antes. En un servidor en línea no cuenta.")),
        si_no("apagones", tr("Apagones"),
              tr("Con sí, que es lo de serie, con un temporal o una gota fría, y alguna vez sin más, un barrio se queda sin luz unas horas. Se avisa al empezar y "
                 "al volver la luz, y se nota al entrar en el barrio. Tus negocios de ese barrio dan la mitad ese día, y un atraco allí deja menos búsqueda: sin "
                 "corriente no hay alarmas. Con no, nunca se va la luz. En un servidor en línea no hay apagones.")),
    ]
