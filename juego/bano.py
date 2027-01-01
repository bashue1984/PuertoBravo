"""Ir al baño, con la vida realista (1.8.5, issue 114). Opción «ir_al_bano» (Opciones, Baños).

Las ganas suben poco a poco, más deprisa después de beber, y al ritmo de las demás necesidades (necesidades.py: con un
día corto o con el ritmo suave, igual de despacio en tiempo real). El juego avisa al tener ganas y al tener muchas.

- Dónde: en todos los edificios, en la prisión y en cualquier vehículo. El servicio es gratuito salvo en los
  locales de pago, que conservan su tarifa. Las cabinas exteriores y el equipo de a bordo se usan desde el inventario.
- Con «sin apuros», que es lo de serie, solo los avisos: nunca se te escapa. Con «realista», si llegas al límite se te
  escapa: te quedas sucio, de mal humor, y la gente lo nota hasta que te duchas. Con «no», nada de esto.

Subsistema p.sis.bano; las ganas van en j.bano (estado_bano.py). Lo llama necesidades.py al pasar el tiempo y al beber.
Los números, las frases y los tipos de sitio están en los datos (vida_cotidiana.json, sección bano) y en el editor.
"""
import random

from . import aspersores, bano_reaccion, saneamiento, trucos_supervivencia as TS
from .i18n import tr
from .edificios import es_edificio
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
        self._avisar(antes, durmiendo)

    def bebe(self, sed):
        """Beber llena antes: lo llama necesidades.py con la sed que se ha quitado."""
        if not activo(self.p) or sed <= 0:
            return
        st = self.j.bano
        antes = st.ganas
        st.ganas = min(100.0, st.ganas + float(sed) * AJ("beber_suma") / 100.0)
        self._avisar(antes)

    def _avisar(self, antes, durmiendo=False):
        p, st = self.p, self.j.bano
        if antes < AJ("aviso") <= st.ganas:
            p.son("animo_baja", cat="interfaz", vol=0.5)
            p.decir(AJ.frase("frases_aviso"))
        if antes < AJ("urge") <= st.ganas:
            p.son("animo_baja", cat="interfaz", vol=0.7)
            p.decir(AJ.frase("frases_urge"))
        if durmiendo or modo(p) != "realista":
            return
        if st.ganas >= AJ("urge") and bano_reaccion.jugador(p, antes, st.ganas):
            return
        if st.ganas >= 100 and not aspersores.recarga_automatica(p):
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
        if (l is None or (jugador and l.id in self.j.propiedades) or l.tipo in AJ.lista("tipos_gratis")
                or l.tipo not in AJ.lista("tipos_pago")):
            return 0
        a, b = sorted((AJ.entero("precio_min"), AJ.entero("precio_max")))
        return random.Random(f"bano-{l.id}").randint(a, b)

    def tiene(self, l):
        return l is not None and (l.id in self.j.propiedades or l.tipo in AJ.lista("tipos_gratis")
                                  or l.tipo in AJ.lista("tipos_pago") or es_edificio(l))

    def ir(self, l=None, *, automatico=False):
        p, st = self.p, self.j.bano
        if st.ganas < 1:
            return AJ.frase("frases_sin_ganas")
        euros = self.precio(l) if l is not None else 0
        if euros and not p.pagar(euros):
            return ""
        alivio = st.ganas >= AJ("urge")
        st.ganas = 0.0  # Ya has llegado. No puede ocurrir un accidente mientras usas el baño.
        bano_reaccion.fin_busqueda(p)
        if not automatico and AJ("minutos"):
            p.pasar_horas(AJ("minutos") / 60.0)
            st.ganas = 0.0
        if alivio and AJ.entero("alivio_animo"):
            p.cambiar_animo(AJ.entero("alivio_animo"))
        p.son("cisterna", cat="interfaz", vol=0.6)
        saneamiento.cisterna(p)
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
        """El acceso durante una visita no depende del nivel de necesidad."""
        from . import servicios_calle
        if not self.tiene(l):
            return []
        sitio = servicios_calle.local_de_visita(self.p)
        menu = servicios_calle.opciones(self.p) if sitio is l else []
        if (sitio is l and any(getattr(pantalla, "_hogar_compartido", None) is l for pantalla in self.p.app.pila)
                and servicios_calle.menu_disponible(self.p)):
            return self.opcion_casa(Opcion, siempre=True)
        if not activo(self.p) or self.j.bano.ganas < 1:
            return menu
        euros = self.precio(l)
        texto = tr("Ir al baño: {euros} euros").format(euros=euros) if euros else tr("Ir al baño")
        normal = Opcion(texto, lambda: self._ir_desde_menu(l), ayuda=tr("Unos minutos. En los bares y los locales el servicio cuesta algo; en casa, en el hotel y en los sitios públicos, nada."))
        return [normal] + self.opciones_recarga(l) + menu

    def opcion_casa(self, Opcion, *, siempre=False):
        """«Usar el váter», en el baño de casa."""
        from . import servicios_calle
        menu = servicios_calle.opciones(self.p)
        if not activo(self.p) and not siempre:
            return menu
        normal = Opcion(tr("Usar el váter"), lambda: servicios_calle._usar(self.p), ayuda=tr("Gratis, cuando tengas ganas. Con la opción Ir al baño, en Baños."))
        return [normal] + self.opciones_recarga() + menu


def opciones(lista_p, si_no):
    """Sección Baños. Puede prepararse antes de activar Vida realista."""
    return [lista_p("ir_al_bano", tr("Ir al baño"),
                    {"sin_apuros": tr("sí, sin apuros"), "realista": tr("realista"), "no": tr("no")},
                    tr("Con la vida realista, el ritmo del cuerpo regula las ganas de ir al baño de todos. Beber las aumenta. "
                       "El juego te avisa y ofrece Ir al baño en los sitios con servicio. En casa y en edificios públicos es gratis. En bares y otros locales pagas de dos a cinco euros. "
                       "Si tienes un aspersor agrícola puedes recargarlo al ir al baño. Sin apuros solo da avisos. Con realista, un accidente puede ensuciarte y bajarte el ánimo. "
                       "Nadie tiene la culpa de un accidente. Con no, se desactiva esta necesidad.")),
            lista_p("bano_reaccion", tr("Qué hacer cuando urge ir al baño"),
                    {"normal": tr("Por defecto"), "aqui": tr("Ir siempre aquí"),
                     "buscar": tr("Buscar siempre un baño"), "dirigir": tr("Apuntar siempre a alguien")},
                    tr("Activa Vida realista y elige realista en Ir al baño. Todos reaccionan al aviso urgente. Por defecto se mantiene la conducta habitual. "
                       "Buscar marca un baño gratuito en el GPS y debes ir hasta allí. Apuntar espera a que tengas seleccionada a una persona válida y cercana. "
                       "Los NPC eligen según sus reglas habituales. Si llegas a 100 sin aliviarte, se aplica la recarga automática o el resultado normal.")),
            si_no("bano_recarga_auto", tr("Recargar el esparcidor o el pulverizador antes de un accidente"),
                  tr("Activa Vida realista y elige realista en Ir al baño. Antes de un accidente, tanto el jugador como los NPC pueden recuperar una carga. "
                     "Se recarga primero la herramienta equipada si tiene espacio. Si no, se usa el depósito menos lleno. "
                     "Sin herramienta disponible, con los depósitos llenos o con munición infinita, ocurre lo habitual. De serie, no."))]
