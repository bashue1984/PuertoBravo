"""Ir al baño, con la vida realista (1.8.5, issue 114). Opción «ir_al_bano» (Opciones, Vida realista).

Las ganas suben poco a poco, más deprisa después de beber, y al ritmo de las demás necesidades (necesidades.py: con un
día corto o con el ritmo suave, igual de despacio en tiempo real). El juego avisa al tener ganas y al tener muchas.

- Dónde: en casa (en el baño, gratis), en las casas de tu pareja y de tu familia, en el hotel, el hospital, el gimnasio,
  el ayuntamiento, la biblioteca, el museo, las estaciones y el aeropuerto, gratis; en los bares, restaurantes, cines y
  demás locales, el servicio cuesta algo, de dos a cinco euros según el sitio. Con ganas, «Ir al baño» sale en el menú
  del sitio.
- Con «sin apuros», que es lo de serie, solo los avisos: nunca se te escapa. Con «realista», si llegas al límite se te
  escapa: te quedas sucio, de mal humor, y la gente lo nota hasta que te duchas. Con «no», nada de esto.

Subsistema p.sis.bano; las ganas van en j.bano (estado_bano.py). Lo llama necesidades.py al pasar el tiempo y al beber.
Los números, las frases y los tipos de sitio están en los datos (vida_cotidiana.json, sección bano) y en el editor.
"""
import random

from . import aspersores, trucos_supervivencia as TS
from .i18n import tr
from .menus import Opcion
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar

AJ = Ajustes("bano", {
    "horas": 10, "beber_suma": 35, "durmiendo": 0.5, "aviso": 70, "urge": 90, "muestra": 30, "precio_min": 2, "precio_max": 5,
    "minutos": 5, "accidente_animo": 8, "alivio_animo": 2,
}, {
    "tipos_gratis": ["casa", "casa_pareja", "hotel", "hospital", "gimnasio", "ayuntamiento", "biblioteca", "museo", "estacion", "aeropuerto", "tren",
                     "universidad", "comisaria"],
    "tipos_pago": ["bar", "taberna", "comida", "pizzeria", "cine", "casino", "club", "feria", "tienda", "ropa", "concesionario", "estadio"],
    "frases_aviso": [tr("Tienes ganas de ir al baño.")],
    "frases_urge": [tr("Necesitas un baño ya. Busca un bar o vuelve a casa.")],
    "frases_ir": [tr("Vas al baño. Mucho mejor.")],
    "frases_ir_pago": [tr("Pagas {euros} euros del servicio y vas al baño. Mucho mejor.")],
    "frases_accidente": [tr("No llegas a tiempo. Se te escapa. Te hace falta una ducha y ropa limpia, y la gente lo nota.")],
    "frases_sin_ganas": [tr("Ahora no tienes ganas.")],
}, cero=("beber_suma", "durmiendo", "precio_min", "precio_max", "minutos", "accidente_animo", "alivio_animo", "muestra"))

MODOS = ("sin_apuros", "realista", "no")


def modo(p):
    v = p.cfg["ir_al_bano"]
    return v if v in MODOS else "sin_apuros"


def activo(p):
    return p.vida_realista() and modo(p) != "no" and not p.truco("sin_bano")


@registrar
class Bano(Subsistema):
    nombre = "bano"

    def pasar(self, minutos, durmiendo=False):
        """Lo llama necesidades.pasar_necesidades con los minutos ya ajustados al ritmo del cuerpo."""
        if not activo(self.p) or minutos <= 0:
            return
        st = self.j.bano
        antes = st.ganas
        st.ganas = min(100.0, st.ganas + minutos * 100.0 / (max(1.0, AJ("horas")) * 60) * (AJ("durmiendo") if durmiendo else 1.0))
        if durmiendo:
            st.ganas = min(st.ganas, AJ("urge"))                 # en la cama no se escapa: te despiertas con ganas
        self._avisar(antes)

    def bebe(self, sed):
        """Beber llena antes: lo llama necesidades.py con la sed que se ha quitado."""
        if not activo(self.p) or sed <= 0:
            return
        st = self.j.bano
        antes = st.ganas
        st.ganas = min(100.0, st.ganas + float(sed) * AJ("beber_suma") / 100.0)
        self._avisar(antes)

    def _avisar(self, antes):
        p, st = self.p, self.j.bano
        if antes < AJ("aviso") <= st.ganas:
            p.son("animo_baja", cat="interfaz", vol=0.5)
            p.decir(AJ.frase("frases_aviso"))
        if antes < AJ("urge") <= st.ganas:
            p.son("animo_baja", cat="interfaz", vol=0.7)
            p.decir(AJ.frase("frases_urge"))
        if st.ganas >= 100 and modo(p) == "realista":
            self._accidente()

    def _accidente(self):
        p, j = self.p, self.j
        j.bano.ganas = 0.0
        limpio = TS.higiene(p)
        if not limpio:
            j.suciedad = 100.0
        if AJ.entero("accidente_animo"):
            p.cambiar_animo(-AJ.entero("accidente_animo"))
        p.son("error")
        p.decir(tr("No llegas a tiempo, pero sigues limpio.") if limpio else AJ.frase("frases_accidente"))

    # ------------------------------------------------------------------ ir
    def precio(self, l, *, jugador=True):
        """Lo que cuesta el servicio de este sitio: nada en los de tipos_gratis y en lo tuyo; en los de pago, siempre lo mismo en cada sitio."""
        if l is None or (jugador and l.id in self.j.propiedades) or l.tipo in AJ.lista("tipos_gratis"):
            return 0
        a, b = sorted((AJ.entero("precio_min"), AJ.entero("precio_max")))
        return random.Random(f"bano-{l.id}").randint(a, b)

    def tiene(self, l):
        return l is not None and (l.id in self.j.propiedades or l.tipo in AJ.lista("tipos_gratis") or l.tipo in AJ.lista("tipos_pago"))

    def ir(self, l=None):
        p, st = self.p, self.j.bano
        if st.ganas < 1:
            return AJ.frase("frases_sin_ganas")
        euros = self.precio(l) if l is not None else 0
        if euros and not p.pagar(euros):
            return ""
        alivio = st.ganas >= AJ("urge")
        st.ganas = 0.0  # Ya has llegado. No puede ocurrir un accidente mientras usas el baño.
        if AJ("minutos"):
            p.pasar_horas(AJ("minutos") / 60.0)
        st.ganas = 0.0
        if alivio and AJ.entero("alivio_animo"):
            p.cambiar_animo(AJ.entero("alivio_animo"))
        p.son("cisterna", cat="interfaz", vol=0.6)
        p.j.stats["banos"] = p.j.stats.get("banos", 0) + 1
        return AJ.frase("frases_ir_pago", euros=euros) if euros else AJ.frase("frases_ir")

    def estado_txt(self):
        if not activo(self.p):
            return ""
        g = self.j.bano.ganas
        if g >= AJ("urge"):
            return tr(" Necesitas un baño ya.")
        if g >= AJ("aviso"):
            return tr(" Tienes ganas de ir al baño.")
        return ""

    def opciones_recarga(self, l=None, *, vigente=None):
        """También para servicios portátiles. Un uso permite elegir un único depósito."""
        p = self.p
        minimo = max(1, AJ("muestra"))
        if not activo(p) or self.j.bano.ganas < minimo or (l is not None and not self.tiene(l)):
            return []
        euros = self.precio(l)

        def consumir():
            if (not activo(p) or self.j.bano.ganas < minimo or self.precio(l) != euros
                    or (l is not None and not self.tiene(l)) or (vigente is not None and not vigente())):
                return None
            return self.ir(l) or None

        filas = []
        for ident in (aspersores.ABONO, aspersores.HIERBA):
            if not aspersores.admite_recarga(p, ident):
                continue
            nombre = p.armas_d[ident]["nombre"]
            texto = (tr("Recargar {nombre} al ir al baño, {euros} euros").format(nombre=nombre, euros=euros)
                     if euros else tr("Recargar {nombre} al ir al baño, gratis").format(nombre=nombre))
            ayuda = tr("Vas al baño y recuperas una carga para el depósito elegido. Tardas lo mismo y pagas la tarifa habitual. Si prefieres no recargar, usa la opción normal.")
            filas.append(aspersores.opcion_recarga(p, ident, texto, ayuda, consumir))
        return filas

    def _ir_desde_menu(self, l):
        p = self.p
        menu = p.app.pila[-1] if p.app.pila else None
        texto = self.ir(l)
        if texto:
            if menu is not None and menu in p.app.pila and hasattr(menu, "refrescar"):
                menu.refrescar(False)
            p.decir(texto, True)

    def opciones_lugar(self, l):
        """«Ir al baño» en el menú de un sitio con servicio, cuando hay ganas."""
        if not activo(self.p) or not self.tiene(l) or self.j.bano.ganas < AJ("muestra"):
            return []
        euros = self.precio(l)
        texto = tr("Ir al baño: {euros} euros").format(euros=euros) if euros else tr("Ir al baño")
        normal = Opcion(texto, lambda: self._ir_desde_menu(l), ayuda=tr("Unos minutos. En los bares y los locales el servicio cuesta algo; en casa, en el hotel y en los sitios públicos, nada."))
        return [normal] + self.opciones_recarga(l)

    def opcion_casa(self, Opcion):
        """«Usar el váter», en el baño de casa."""
        if not activo(self.p):
            return []
        normal = Opcion(tr("Usar el váter"), lambda: self._ir_desde_menu(None), ayuda=tr("Gratis, cuando tengas ganas. Con la opción Ir al baño, en Vida realista."))
        return [normal] + self.opciones_recarga()


def opciones(lista_p, D):
    """La opción, con la vida realista (menus_opciones.py)."""
    return [lista_p("ir_al_bano", tr("Ir al baño"),
                    {"sin_apuros": tr("sí, sin apuros"), "realista": tr("realista"), "no": tr("no")},
                    tr("Con la vida realista, el ritmo del cuerpo regula las ganas de ir al baño de todos. Beber las aumenta. "
                       "El juego te avisa y ofrece Ir al baño en los sitios con servicio. En casa y en edificios públicos es gratis. En bares y otros locales pagas de dos a cinco euros. "
                       "Si tienes un aspersor agrícola puedes recargarlo al ir al baño. Sin apuros solo da avisos. Con realista, un accidente puede ensuciarte y bajarte el ánimo. "
                       "Nadie tiene la culpa de un accidente. Con no, se desactiva esta necesidad."),
                    depende=D("vida_realista"))]
