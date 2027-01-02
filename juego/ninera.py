"""La niñera y la guardería (1.8.5, issue 114). Opción «ninera» (Opciones, Vida, reputación y consecuencias), con los hijos.

Entre semana, de día, un bebé no se puede quedar solo, y un niño tampoco los días que no va al colegio. Alguien tiene
que estar con él:

- Tu pareja, si vivís juntos y hoy no trabaja. Algunos días trabaja (se dice por la mañana): ese día hace falta otra cosa.
- Tú: si pasas el día pendiente de él (unos cuantos momentos juntos antes de la tarde), cuenta.
- La niñera: se la llama desde el menú de tu hijo, estés donde estés, antes de la tarde. Va a casa y se queda hasta la
  tarde; cuesta más. Con un niño en edad de colegio, además le lleva y le recoge.
- La guardería, para el bebé: más barata, pero hay que llevarle por la mañana, desde casa, y recogerle por la tarde. Si
  nadie va a recogerle, una educadora se queda con él y te llaman; lo nota.

Si un día no se ocupa nadie, al principio pasa algo leve: llora más. Si sigue pasando, va a más: se le cuida peor, tu
pareja te lo echa en cara y, con «normal», los vecinos acaban avisando a los servicios sociales. Un día con niñera o
guardería corta esa racha. Con «suave», que es lo de serie, pesa la mitad y nunca llegan los servicios sociales; con
«no», como antes. Con «Cuánto te necesitan tus hijos: nada», solo los avisos.

Subsistema p.sis.ninera; lo de cada hijo se guarda con él, en la familia (h["cuida"], h["racha_solo"]). Los números y las
frases, en los datos (evolucion.json, sección ninera) y en el editor.
"""
import random
import zlib

from . import contenido
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Opcion
from . import familia as F
from .encuentros import dia_semana

AJ = Ajustes("ninera", {
    "ninera_precio": 60, "guarderia_precio": 25, "desde": 9, "hasta": 17, "aviso_hora": 8,
    "llevar_desde": 7, "llevar_hasta": 10, "recoger_desde": 16, "recoger_hasta": 19, "minutos_llevar": 30,
    "pareja_trabaja_pct": 60, "momentos_cubren": 2,
    "llora_carino": 3, "racha2_cuidado": 10, "racha2_carino": 5, "racha2_afinidad": 2,
    "racha3_cuidado": 15, "racha3_carino": 8, "racha3_alarma": 12, "olvido_carino": 6, "suave_pct": 50,
}, {
    "frases_pareja_trabaja": [tr("Hoy {pareja} trabaja: ¿quién se queda con {n}? Desde su menú puedes llamar a la niñera o llevarl{lo} a la guardería.")],
    "frases_solo_aviso": [tr("Entre semana, de día, {n} no se puede quedar sin nadie: llama a la niñera, lléval{lo} a la guardería o quédate pendiente de {el}.")],
    "frases_ninera": [tr("Llamas a la niñera. Llega a casa enseguida y se queda con {n} hasta la tarde.")],
    "frases_ninera_colegio": [tr("Llamas a la niñera. Se queda con {n} hasta la tarde, y le lleva y le recoge del colegio.")],
    "frases_guarderia_llevar": [tr("Dejas a {n} en la guardería. Te dice adiós con la mano desde los brazos de la educadora.")],
    "frases_guarderia_recoger": [tr("Recoges a {n} de la guardería. En cuanto te ve, se le ilumina la cara.")],
    "frases_guarderia_olvido": [tr("De la guardería te llaman: nadie ha ido a recoger a {n}. Una educadora se queda con {el} hasta que llega un vecino.")],
    "frases_solo_1": [tr("{n} ha pasado el día llorando: nadie se ha ocupado de {el}.")],
    "frases_solo_2": [tr("Otro día sin nadie con {n}. Se le nota: come mal y llora por todo."), tr("{n} vuelve a pasar el día sin nadie. Está cada vez más apagad{o}.")],
    "frases_solo_2_pareja": [tr("{pareja} te lo echa en cara: otro día sin nadie con {n}.")],
    "frases_solo_3": [tr("Los vecinos han oído llorar a {n} todo el día, otra vez. Alguien habla de llamar a los servicios sociales.")],
    "frases_racha_corta": [tr("Con alguien a su lado todo el día, {n} vuelve a estar tranquil{o}.")],
}, cero=("ninera_precio", "guarderia_precio", "pareja_trabaja_pct", "momentos_cubren", "llora_carino", "racha2_cuidado", "racha2_carino",
         "racha2_afinidad", "racha3_cuidado", "racha3_carino", "racha3_alarma", "olvido_carino", "minutos_llevar"))

MODOS = ("suave", "normal", "no")
_NO_CUENTAN = ("colegio", "recoger", "sin_colegio", "visita")         # lo que no es estar con él en casa


def _h(clave, h, **kw):
    return F.huecos(AJ.frase(clave), h, **kw)


def _n(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float(serie)


@registrar
class Ninera(Subsistema):
    nombre = "ninera"

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)

    # ------------------------------------------------------------------ cuándo cuenta
    def modo(self):
        try:
            v = self.p.cfg["ninera"]
        except (KeyError, TypeError, AttributeError):
            v = "suave"
        return v if v in MODOS else "suave"

    def activa(self):
        p = self.p
        return self.modo() != "no" and contenido.permite(p, "ninera") and F.activo(p)

    def _hora(self):
        return int(self.p.reloj // 60) % 24

    def lectivo(self, dia=None):
        return dia_semana(self.p, self.p.dia if dia is None else dia) < 5

    def necesita(self, h, dia=None):
        """¿Necesita hoy a alguien de día? Un bebé, o un niño que hoy no va al colegio, que vive contigo y tiene casa."""
        p = self.p
        dia = p.dia if dia is None else dia
        if not self.lectivo(dia) or not p.fam_contigo(h) or p.fam_casa(h) is None:
            return False
        e = p.fam_etapa(h)["id"]
        if e == "bebe":
            return True
        return e == "nino" and (h.get("hoy") or {}).get("sin_colegio") == dia

    def de_cuidado(self, h):
        """¿Cuida de él hoy alguien con edad de que haga falta? (bebé o niño)"""
        return self.p.fam_etapa(h)["id"] in ("bebe", "nino")

    def pareja_trabaja(self, h, dia=None):
        """Si hoy trabaja tu pareja (la de este hijo, si vivís juntos). Fijo para cada día de cada partida."""
        p = self.p
        dia = p.dia if dia is None else dia
        if not h.get("pareja") or p.fam_custodia(h) != "comun":
            return True                                          # sin pareja en casa, como si trabajara: no hay nadie
        rng = random.Random(zlib.crc32(f"trabaja:{p.j.semilla}:{h.get('pareja')}:{dia}".encode("utf-8")))
        return rng.random() * 100 < AJ("pareja_trabaja_pct")

    def cuida_hoy(self, h, dia=None):
        """Quién se ocupa hoy: «ninera», «guarderia», «pareja», «tu» o cadena vacía."""
        p = self.p
        dia = p.dia if dia is None else dia
        c = h.get("cuida") or {}
        if c.get("dia") == dia and c.get("tipo") in ("ninera", "guarderia", "abuelos"):
            return c["tipo"]
        fija = self.p.sis.ninera_fija.cubre(h, dia)              # quien viene cada día (ninera_fija.py)
        if fija == "entera":
            return "fija"
        if not self.pareja_trabaja(h, dia):
            return "pareja"
        hechos = sum(1 for k, v in (h.get("hoy") or {}).items() if v == dia and k not in _NO_CUENTAN)
        if AJ("momentos_cubren") and hechos >= AJ.entero("momentos_cubren") - (1 if fija else 0):      # con media jornada, basta con un rato
            return "tu"
        return ""

    def _pareja(self, h):
        p = self.p
        return p.persona_social(h.get("pareja")) if h.get("pareja") and p.fam_custodia(h) == "comun" else None

    # ------------------------------------------------------------------ cada hora
    def _al_tiempo(self, minutos, dt=0.0):
        if not self.activa():
            return
        p = self.p
        f = p.fam()
        ahora = p.dia * 24 + self._hora()
        ultima = f.get("ninera_hora")
        if not isinstance(ultima, (int, float)) or ultima > ahora:
            ultima = ahora - 1
        ultima = max(int(ultima), ahora - 24 * 7)
        if ultima >= ahora:
            return
        f["ninera_hora"] = ahora
        for k in range(ultima + 1, ahora + 1):
            self._hora_llega(k % 24, k // 24, avisar=k == ahora)

    def _hora_llega(self, hora, dia, avisar=True):
        p = self.p
        if not self.lectivo(dia):
            return
        for h in p.fam_hijos():
            if p.fam_es_adulto(h) or not self.de_cuidado(h):
                continue
            c = h.get("cuida") or {}
            if hora == AJ.entero("aviso_hora") and avisar and self.necesita(h, dia) and not self.cuida_hoy(h, dia):
                pers = self._pareja(h)
                if pers:
                    p.decir(_h("frases_pareja_trabaja", h, pareja=pers["nombre"]))
                else:
                    p.decir(_h("frases_solo_aviso", h))
            if (hora == AJ.entero("recoger_hasta") and c.get("dia") == dia and c.get("tipo") == "guarderia" and not c.get("recogido")):
                c["recogido"] = True                             # nadie fue: una educadora se queda con él hasta que llega un vecino
                if p.fam_cuidados():
                    h["carino"] = max(0.0, _n(h.get("carino"), 50) - AJ("olvido_carino") * self._peso())
                p.son("movil", cat="interfaz", vol=0.6)
                p.decir(_h("frases_guarderia_olvido", h))
            if hora == AJ.entero("hasta"):
                self._balance(h, dia)

    def _peso(self):
        return (AJ("suave_pct") / 100.0 if self.modo() == "suave" else 1.0) * self.p.fam_cuidados()

    def _balance(self, h, dia):
        """A la hora de la tarde: si nadie se ha ocupado hoy, la racha crece y se nota; si alguien, se corta."""
        p = self.p
        if not self.necesita(h, dia):
            return
        quien = self.cuida_hoy(h, dia)
        if quien:
            if int(h.get("racha_solo") or 0) > 0 and quien in ("ninera", "guarderia", "abuelos", "fija"):
                p.decir(_h("frases_racha_corta", h))
            h["racha_solo"] = 0
            return
        h["racha_solo"] = racha = int(h.get("racha_solo") or 0) + 1
        peso = self._peso()
        p.son("bebe_llanto" if p.fam_etapa(h)["id"] == "bebe" else "notificacion", cat="interfaz", vol=0.6)
        if racha == 1 or not peso:
            h["carino"] = max(0.0, _n(h.get("carino"), 50) - AJ("llora_carino") * peso)
            p.decir(_h("frases_solo_1", h))
            return
        if racha == 2:
            h["cuidado"] = max(0.0, _n(h.get("cuidado"), 50) - AJ("racha2_cuidado") * peso)
            h["carino"] = max(0.0, _n(h.get("carino"), 50) - AJ("racha2_carino") * peso)
            p.decir(_h("frases_solo_2", h))
            pers = self._pareja(h)
            if pers and AJ("racha2_afinidad"):
                p._fam_reproche(pers["id"], max(1, int(AJ("racha2_afinidad") * peso)))
                p.decir(_h("frases_solo_2_pareja", h, pareja=pers["nombre"]))
            return
        h["cuidado"] = max(0.0, _n(h.get("cuidado"), 50) - AJ("racha3_cuidado") * peso)
        h["carino"] = max(0.0, _n(h.get("carino"), 50) - AJ("racha3_carino") * peso)
        p.decir(_h("frases_solo_3", h))
        if self.modo() == "normal":                              # con suave, nunca llegan los servicios sociales por esto
            f = p.fam()
            f["alarma"] = _n(f.get("alarma"), 0) + AJ("racha3_alarma")

    # ------------------------------------------------------------------ lo que haces
    def llamar_ninera(self, h):
        p = self.p
        dia = p.dia
        if (h.get("cuida") or {}).get("dia") == dia:
            return False, tr("Hoy ya está cubierto.")
        if not self.lectivo() or self._hora() >= AJ.entero("hasta"):
            return False, tr("La niñera viene entre semana, hasta la tarde.")
        if not p.pagar(AJ.entero("ninera_precio")):
            return False, ""
        h["cuida"] = {"dia": dia, "tipo": "ninera"}
        p.son("movil", cat="interfaz", vol=0.6)
        p.son("timbre", cat="interfaz", vol=0.5)
        if p.fam_etapa(h)["id"] == "nino":                       # le lleva y le recoge del colegio
            hoy = h.setdefault("hoy", {})
            hoy.setdefault("colegio", dia)
            hoy["recoger"] = dia
            return True, _h("frases_ninera_colegio", h)
        return True, _h("frases_ninera", h)

    def llevar_guarderia(self, h):
        p = self.p
        if (h.get("cuida") or {}).get("dia") == p.dia:
            return False, tr("Hoy ya está cubierto.")
        if not p.pagar(AJ.entero("guarderia_precio")):
            return False, ""
        h["cuida"] = {"dia": p.dia, "tipo": "guarderia", "recogido": False}
        p.son("colegio_timbre", cat="interfaz", vol=0.5)
        if AJ("minutos_llevar"):
            p.pasar_horas(AJ("minutos_llevar") / 60.0)
        return True, _h("frases_guarderia_llevar", h)

    def recoger_guarderia(self, h):
        p = self.p
        h["cuida"]["recogido"] = True
        h["carino"] = min(100.0, _n(h.get("carino"), 50) + 2)
        p.son("bebe_balbuceo", cat="interfaz", vol=0.6)
        if AJ("minutos_llevar"):
            p.pasar_horas(AJ("minutos_llevar") / 60.0)
        return True, _h("frases_guarderia_recoger", h)

    def opciones_hijo(self, h, en_casa, refrescar):
        """Lo que se añade al menú de tu hijo (menus_familia.menu_hijo)."""
        p = self.p
        if not self.activa() or p.fam_es_adulto(h) or not self.de_cuidado(h) or not p.fam_contigo(h) or p.fam_casa(h) is None:
            return []

        def hacer(f):
            def g():
                ok, t = f(h)
                if t:
                    p.app.decir(t, True)
                if ok:
                    refrescar()
            return g
        out = []
        hora = self._hora()
        c = h.get("cuida") or {}
        hoy_cubierto = c.get("dia") == p.dia
        n = h.get("nombre") or tr("el bebé")
        if self.lectivo():
            quien = self.cuida_hoy(h)
            txt = {"ninera": tr("hoy está con la niñera"), "guarderia": tr("hoy está en la guardería"), "pareja": tr("hoy se queda con tu pareja"), "abuelos": tr("hoy está con los abuelos"), "fija": tr("hoy está con su niñera de siempre"),
                   "tu": tr("hoy estás pendiente de {n}").format(n=n)}.get(quien, tr("hoy no tiene a nadie de día") if self.necesita(h) else "")
            if txt:
                out.append(Opcion(tr("Quién cuida de {n}: {txt}").format(n=n, txt=txt),
                                  ayuda=tr("Entre semana, de día, un bebé no se puede quedar solo, y un niño tampoco si no va al colegio. Tu pareja, si hoy no trabaja; tú, si pasas el día "
                                           "pendiente; la niñera; o la guardería, para el bebé.")))
        if self.lectivo() and not hoy_cubierto and hora < AJ.entero("hasta"):
            out.append(Opcion(tr("Llamar a la niñera para hoy: {e} euros").format(e=AJ.entero("ninera_precio")), hacer(self.llamar_ninera), callado=True,
                              ayuda=tr("Va a casa y se queda hasta la tarde, estés donde estés. Cuesta más que la guardería. Con un niño en edad de colegio, además le lleva y le recoge.")))
            if p.fam_etapa(h)["id"] == "bebe" and en_casa and AJ.entero("llevar_desde") <= hora < AJ.entero("llevar_hasta"):
                out.append(Opcion(tr("Llevar a {n} a la guardería: {e} euros").format(n=n, e=AJ.entero("guarderia_precio")), hacer(self.llevar_guarderia), callado=True,
                                  ayuda=tr("Más barata que la niñera, pero hay que llevarle por la mañana y recogerle por la tarde. Pasa un rato.")))
        if c.get("dia") == p.dia and c.get("tipo") == "guarderia" and not c.get("recogido") and AJ.entero("recoger_desde") <= hora < AJ.entero("recoger_hasta"):
            out.append(Opcion(tr("Recoger a {n} de la guardería").format(n=n), hacer(self.recoger_guarderia), callado=True,
                              ayuda=tr("Por la tarde, estés donde estés: vas, le recoges y volvéis a casa. Si no va nadie, te llaman.")))
        return out


def opciones(lista_p, depende=None):
    return [
        lista_p("ninera", tr("La niñera y la guardería"),
                {"suave": tr("suave"), "normal": tr("normal"), "no": tr("no")},
                tr("Con hijos pequeños: entre semana, de día, un bebé no se puede quedar solo, y un niño tampoco los días que no va al colegio. Se ocupa tu pareja si hoy no "
                   "trabaja, o tú si pasas el día pendiente; si no, desde el menú de tu hijo llamas a la niñera, que va a casa y cuesta más, o llevas al bebé a la guardería, "
                   "más barata, y le recoges por la tarde. Si un día no se ocupa nadie, llora más; si sigue pasando, va a más, y un día con niñera o guardería corta la racha. "
                   "Con suave, que es lo de serie, pesa la mitad y nunca llegan los servicios sociales; con normal, si se repite mucho, los vecinos acaban avisándoles; "
                   "con no, como antes."), depende=depende),
    ]
