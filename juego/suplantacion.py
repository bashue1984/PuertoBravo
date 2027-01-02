"""Hacerse pasar por policía (1.8.4, foro): el disfraz de policía y la placa de un agente muerto.

Lo pidió un jugador (coger el uniforme de los agentes que matas para entrar en la comisaría y sacar presos), y otro le
contestó con razón: un uniforme no tapa la cara, los agentes se conocen entre sí y el de un muerto va con sangre y
agujeros. Así que el uniforme de un muerto no se puede usar, y la comisaría no se abre con nada de esto. Lo que hay:

- El disfraz de policía, de venta con los demás uniformes en las tiendas de ropa (disfraces.py; el uniforme con
  «policia» en golpes_oficios.json). Puesto, de lejos la gente de la calle te toma por agente: se aparta a tu paso y,
  si ve algo, a veces no te denuncia. Pero un agente de verdad que se te acerque (o un coche patrulla), y la puerta de
  una comisaría, te calan: suena la sospecha, que sube; al llegar arriba es un delito, suplantar a un agente, te buscan
  y te quitan el disfraz. Opción «Disfraz de policía»: normal, suave (tardan más en calarte), atentos (antes) o no.
- La placa de un agente muerto. Al caer un agente por tu mano, a veces lleva la placa: queda junto al cuerpo y se coge
  con Intro (o al pasar, con «Recoger al pasar»). Con ella en el bolsillo, Intro junto a alguien de la calle o a un
  coche parado con su conductor abre lo que puedes hacer: requisar el vehículo («Policía, necesito su coche»), pedir
  que te dejen pasar o sacarle información. La gente a veces duda (y alguno llama a la policía). Un agente de verdad te
  reconoce siempre. Pasado un tiempo, o antes si alguien se fija al usarla, se descubre que su dueño o su dueña está
  muert[o|a]: empieza una búsqueda especial y dura (nivel de búsqueda alto que no se puede despistar, unidades de
  intervención y controles) hasta que tires la placa (arriba del móvil) o pase su tiempo, y la placa ya no se la cree nadie. Si te detienen con ella, se
  la quedan. Opciones «Placa de un agente muerto» (normal, creíble, dudosa o no) y «Búsqueda especial por la placa
  robada» (normal, suave o dura).

Todo vale igual para protagonistas hombres y mujeres, y los agentes muertos y la gente de la calle son de los dos
sexos. Solo sin conexión: en un servidor la policía la lleva el servidor. Los números y las frases están en
data/datos/policia_golpes.json, sección suplantacion, editables con el editor de mods.
"""
import math
import random

from . import traje_sigilo_estado as TS
from .charla import ficha
from .entidades import Persona
from .entidades import Objeto
from .menus import Menu, Opcion
from .crimen_memoria import huecos
from . import contenido, retransmisiones, policia_personal
from . import pacifismo, placas_recuperadas as PR
from .i18n import tr
from .ajustes import Ajustes, quien_es
from . import golpes_comun as C

AJ = Ajustes("suplantacion", {
    # el disfraz de policía
    "disfraz_metros": 14, "disfraz_sube": 30, "disfraz_baja": 20, "comisaria_metros": 22, "disfraz_puntos": 3,
    "suave": 0.5, "atentos": 1.8, "sospecha_cada": 1.0,
    "testigo_prob": 60, "testigo_metros": 12, "aparta_metros": 8, "aparta_cada": 30,
    # la placa
    "placa_prob": 75, "descubre_min": 90, "descubre_max": 240, "uso_visto": 25, "visto_minutos": 10,
    "duda_normal": 25, "duda_creible": 10, "duda_dudosa": 45, "duda_llama": 40, "duda_puntos": 1.5, "placa_puntos": 4,
    "requisa_vel": 6, "requisa_metros": 6, "persona_metros": 3.5,
    # la búsqueda especial
    "caza_nivel_suave": 2, "caza_nivel_normal": 3, "caza_nivel_dura": 4,
    "caza_minutos_suave": 120, "caza_minutos_normal": 240, "caza_minutos_dura": 480,
    "unidad_cada_normal": 90, "unidad_cada_dura": 50, "control_cada": 60, "caza_puntos": 4,
}, {
    "frases_companero": [tr("Un agente se te acerca y te reconoce: «Perdona, {nombre}, no te había reconocido de uniforme. Eres de los nuestros»."),
                         tr("Una patrulla te ve de uniforme, te saluda con la mano y sigue su ronda: eres de los suyos.")],
    "frases_aparta": [tr("La gente se aparta a tu paso: de lejos, te toman por agente."), tr("Un par de personas se hacen a un lado al ver el uniforme.")],
    "frases_testigo": [tr("Quien lo ha visto te toma por agente y no llama a nadie."), tr("Desde lejos, con ese uniforme, nadie piensa en denunciarte.")],
    "frases_mira": [tr("Un agente de verdad se te queda mirando el uniforme. Aléjate."), tr("Notas los ojos de un agente en la gorra y en la placa de plástico.")],
    "frases_calado": [tr("«¿De qué comisaría eres tú?». El agente te ha calado: es un disfraz. Te lo quitan y te buscan por suplantar a un agente."),
                      tr("La agente te mira la placa de plástico y echa mano a la emisora: «Suplantación de agente». Te quitan el disfraz.")],
    "frases_comisaria": [tr("En la puerta de la comisaría se conocen todos: te calan el disfraz en el acto. Te lo quitan y te buscan por suplantar a un agente.")],
    "frases_placa_cuerpo": [tr("{h:El agente|La agente} lleva la placa en el cinturón. Pulsa Intro junto al cuerpo para cogerla.")],
    "frases_placa_coger": [tr("Coges la placa de {h:el agente|la agente} {agente}. Con ella, Intro junto a alguien de la calle o a un coche parado con su conductor. "
                              "Ojo, no dura: entre {min} y {max} minutos del juego después encontrarán el cuerpo; entonces dejará de servir y la policía irá a por ti en serio. Arriba del móvil puedes tirarla.")],
    "frases_placa_coger_otra": [tr("Coges la placa de {h:el agente|la agente} {agente}, pero no te da más tiempo: cuando encuentren el primer cuerpo, ninguna servirá y la policía irá a por ti en serio. Arriba del móvil puedes tirarla.")],
    "frases_placa_coger_tarde": [tr("Coges la placa de {h:el agente|la agente} {agente}, pero ya saben que llevas placas robadas: no te la va a creer nadie.")],
    "frases_descubierta": [tr("La emisora no para: han encontrado a {h:el agente|la agente} {agente}, y su placa no estaba. Saben que la llevas tú. "
                              "Búsqueda especial: unidades de intervención y controles, y no se dejan despistar.")],
    "frases_visto": [tr("Alguien se ha fijado demasiado en la placa. La noticia correrá antes.")],
    "frases_fin_caza": [tr("La búsqueda especial por la placa se afloja. La de siempre sigue, si te buscan.")],
    "frases_tirar": [tr("Tiras la placa a una alcantarilla. Ya no te pueden pillar con ella.")],
    "frases_tirar_caza": [tr(" La búsqueda especial se afloja; la de siempre sigue.")],
    "frases_requisa": [tr("«Policía, necesito su vehículo». {h:El conductor|La conductora} mira la placa, se baja sin rechistar y te deja las llaves puestas."),
                       tr("Enseñas la placa por la ventanilla. {h:El conductor|La conductora} se baja con las manos a la vista: «Todo suyo, agente»."),
                       ],
    "frases_requisa_duda": [tr("{h:El conductor|La conductora} mira la placa, te mira a ti y sube la ventanilla: «¿Y el uniforme?». Arranca y se va."),
                            tr("«Enséñeme otra identificación». No te cree: echa el seguro y se aleja.")],
    "frases_paso": [tr("{Quien} se aparta enseguida: «Perdone, agente»."), tr("{Quien} ve la placa y te deja pasar sin una palabra.")],
    "frases_paso_duda": [tr("{Quien} mira la placa de arriba abajo y no se mueve: «Eso lo vende cualquiera»."),
                         tr("{Quien} se cruza de brazos: «Usted no es policía»."), ],
    "frases_info": [tr("{Quien} baja la voz al ver la placa: «{rumor}»"), tr("{Quien} mira a los lados y te cuenta lo que sabe: «{rumor}»")],
    "frases_info_nada": [tr("Por aquí todo está tranquilo, agente. No he visto nada raro."), tr("Yo no sé nada, de verdad. Pregunte en el bar.")],
    "frases_info_duda": [tr("{Quien} retrocede: «No hablo con nadie que no lleve uniforme»."), tr("{Quien} no se fía de la placa y se marcha sin contestar.")],
    "frases_llama": [tr(" Y saca el móvil para llamar a la policía.")],
    "frases_policia_reconoce": [tr("{h:El agente|La agente} mira la placa y se le cambia la cara: «Esta placa era de {agente}». Echa mano al arma."),
                                tr("«¿De dónde has sacado tú la placa de {agente}?». Te ha reconocido: aquí todos se conocen.")],
    "frases_detenido": [tr(" Te quitan la placa robada: va a la causa.")],
    "frases_disfraz_detenido": [tr(" Y se quedan con el disfraz de policía.")],
    "frases_servidor": [tr("En un servidor en línea no se puede hacer: la policía la lleva el servidor.")],
    "quien_h": [tr("un hombre"), tr("un señor"), tr("un chaval")],
    "quien_m": [tr("una mujer"), tr("una señora"), tr("una chica")],
}, cero=("disfraz_puntos", "testigo_prob", "placa_prob", "uso_visto", "visto_minutos", "duda_normal", "duda_creible", "duda_dudosa", "duda_llama",
         "duda_puntos", "placa_puntos", "caza_puntos", "suave"))

TIPO_PLACA = "placa_policia"


def _cfg(p, k, serie):
    try:
        return p.cfg[k]
    except (KeyError, TypeError):
        return serie


def disfraz_activo(p):
    return _cfg(p, "disfraz_policia", "normal") != "no" and _cfg(p, "disfraces", "normal") != "no" and contenido.permite(p, "suplantacion")


def placa_activa(p):
    return _cfg(p, "placa_policia", "normal") != "no" and contenido.permite(p, "suplantacion") and not _cfg(p, "sin_policia", False)


def _huecos(texto, g, **kw):
    return quien_es(huecos(texto, g, **kw))


def _may(t):
    return t[:1].upper() + t[1:] if t else t


class Suplantacion:
    """Mixin de Partida."""

    def sup(self):
        """Lo que se guarda: {"placa": {"agente", "g", "descubre", "descubierta"} o None, "caza_hasta", "caza"}."""
        return C.estado(self, "suplantacion", placa=None, caza_hasta=0, caza=False)

    def _sup_rt(self):
        r = getattr(self, "_sup_tmp", None)
        if r is None:
            r = self._sup_tmp = {"sospecha": 0.0, "avisado": False, "t_son": 0.0, "t_aparta": 0.0, "t_unidad": 0.0, "t_control": 0.0,
                                 "dicho_cuerpo": False, "saltar": False}
        return r

    # ------------------------------------------------------------------ el disfraz
    def sup_disfraz_puesto(self):
        if not disfraz_activo(self) or not hasattr(self, "dis_puesto"):
            return False
        u = self.dis_puesto()
        return bool(u and u.get("policia"))

    def _sup_factor(self):
        g = _cfg(self, "disfraz_policia", "normal")
        return AJ("suave") if g == "suave" else AJ("atentos") if g == "atentos" else 1.0

    def actualizar_suplantacion(self, dt):
        if not contenido.permite(self, "suplantacion") or getattr(self, "transicion", False):
            return
        self._sup_disfraz(dt)
        self._sup_placa(dt)

    def _sup_disfraz(self, dt):
        if retransmisiones.fuera_de_vista(self):
            return
        rt = self._sup_rt()
        if not self.sup_disfraz_puesto():
            rt["sospecha"], rt["avisado"] = 0.0, False
            return
        j = self.j
        x, y = self.pos()
        r = AJ("disfraz_metros")
        if hasattr(self, "es_agente") and self.es_agente():       # eres agente de verdad: es tu uniforme, no un disfraz (foro 1073)
            cerca = (any(q.tipo == "policia" and not q.muerto and q.dist(x, y) <= r for q in self.personas)
                     or any(not v.muerto and self.es_patrulla(v) and v.dist(x, y) <= r for v in self.vehiculos))
            rt["sospecha"] = 0.0
            if cerca and not rt.get("reconocido"):
                rt["reconocido"] = True
                self.decir(AJ.frase("frases_companero", nombre=self.j.nombre or tr("compañero")))
            elif not cerca:
                rt["reconocido"] = False
            return
        if not j.veh and not self.interior and any(l.tipo == "comisaria" and l.mapa == self.mundo.id and math.hypot(l.x - x, l.y - y) <= AJ("comisaria_metros")
                                                   for l in self.mundo.lugares.values()):
            self.sup_calado(AJ.frase("frases_comisaria"))
            return
        agentes = [p for p in self.personas if policia_personal.en_servicio(self, p) and p.dist(x, y) <= r]
        patrulla = [v for v in self.vehiculos if not v.muerto and self.es_patrulla(v) and v.dist(x, y) <= r]
        s = float(rt["sospecha"])
        if agentes or patrulla:
            s += AJ("disfraz_sube") * self._sup_factor() * dt
            quien = min(agentes + patrulla, key=lambda q: q.dist(x, y))
            if not rt["avisado"]:
                rt["avisado"] = True
                self.decir(AJ.frase("frases_mira"))
            rt["t_son"] -= dt
            if rt["t_son"] <= 0:
                rt["t_son"] = AJ("sospecha_cada")
                self.son("go_sospecha", xy=(quien.x, quien.y), ref=4, maxd=30, vol=0.55 + 0.4 * min(1.0, s / 100.0), tono=0.8 + 0.9 * min(1.0, s / 100.0))
            if s >= 100:
                self.sup_calado(AJ.frase("frases_calado"))
                return
        else:
            s = max(0.0, s - AJ("disfraz_baja") * dt)
            if s <= 0:
                rt["avisado"] = False
        rt["sospecha"] = s
        if not j.veh and j.estrellas == 0:                       # la gente de la calle, de lejos, te toma por agente
            rt["t_aparta"] -= dt
            if rt["t_aparta"] <= 0 and any(p.tipo == "civil" and not p.muerto and p.dist(x, y) <= AJ("aparta_metros") for p in self.personas):
                rt["t_aparta"] = AJ("aparta_cada")
                self.son("murmullo", vol=0.5)
                self.decir(AJ.frase("frases_aparta"))

    def sup_calado(self, frase):
        """Te calan el disfraz: suplantar a un agente es un delito, y te lo quitan."""
        rt = self._sup_rt()
        rt["sospecha"], rt["avisado"] = 0.0, False
        d = self.dis()
        u = self.dis_puesto()
        if u is not None:
            d["tienes"] = [i for i in d["tienes"] if i != u["id"]]
            d["puesto"] = ""
        self.son("go_descubierto", cat="interfaz")
        self.j.stats["disfraz_policia_calado"] = self.j.stats.get("disfraz_policia_calado", 0) + 1
        self.decir(quien_es(frase), True)
        if AJ("disfraz_puntos") > 0:
            self.delito(AJ("disfraz_puntos"), tr("suplantar a un agente"), siempre=True)

    def sup_testigo_calla(self, x, y):
        """Desde combate.delito: con el disfraz, quien te ve de lejos te toma por agente y no denuncia. Un agente de verdad
        cerca, o alguien de la calle muy cerca, sí se da cuenta."""
        if not self.sup_disfraz_puesto() or self.j.veh:
            return False
        if any(policia_personal.en_servicio(self, p) and p.dist(x, y) < 80 for p in self.personas) or \
           any(self.es_patrulla(v) and not v.muerto and v.dist(x, y) < 80 for v in self.vehiculos):
            return False
        if any(p.tipo == "civil" and not p.muerto and p.dist(x, y) < AJ("testigo_metros") for p in self.personas):
            return False
        if random.random() * 100 >= AJ("testigo_prob"):
            return False
        self.decir(AJ.frase("frases_testigo"))
        return True

    # ------------------------------------------------------------------ la placa
    def sup_grado(self):
        return _cfg(self, "placa_policia", "normal")

    def sup_tiene_placa(self):
        return placa_activa(self) and bool(self.sup().get("placa"))

    def sup_placa_activa(self):
        return placa_activa(self)

    def sup_policia_muerto(self, p, culpa=None):
        """Desde combate.danar_persona: ha caído un agente. A veces lleva la placa encima."""
        if not placa_activa(self) or random.random() * 100 >= AJ("placa_prob"):
            return None
        f = ficha(p)
        g = f.get("genero", "h")
        agente = f"{f.get('nombre', '')} {f.get('apellido', '')}".strip()
        o = Objeto(TIPO_PLACA, _huecos(tr("Placa de {h:el agente|la agente} {agente}"), g, agente=agente), p.x, p.y)
        if culpa is None:
            culpa = getattr(p, "_causa_baja_jugador", False)
        o.tag = {"agente": agente, "g": g, "culpa": bool(culpa)}
        self.objetos.append(o)
        rt = self._sup_rt()
        if not rt["dicho_cuerpo"]:
            rt["dicho_cuerpo"] = True
            self.decir(_huecos(AJ.frase("frases_placa_cuerpo"), g))
        return o

    def sup_coger_placa(self, o):
        """partida.recoger: coges la placa del cuerpo."""
        if getattr(o, "_placa_recogida", False):
            return
        o._placa_recogida = True
        tag = o.tag if isinstance(o.tag, dict) else {}
        st = self.sup()
        ahora = C.ahora(self)
        antes = st.get("placa") or {}
        if antes and PR.encontrada(antes) and tag.get("culpa") and PR.devolver_nucleo(self, antes):
            antes = {}
        elif antes and not PR.encontrada(antes) and not tag.get("culpa") and not st.get("caza") and placa_activa(self):
            # Nunca mezclar una nueva devolución con una placa ya comprometida.
            encargado = PR.responsable(self)
            if encargado:
                self.j.stats["placas_encontradas"] = self.j.stats.get("placas_encontradas", 0) + 1
                PR.anotar_entrega(self, 1, encargado)
                return
        descubre = ahora + AJ.entre("descubre_min", "descubre_max")
        if antes and not antes.get("descubierta"):
            descubre = min(descubre, float(antes.get("descubre", descubre)))
        st["placa"] = {"agente": tag.get("agente", ""), "g": tag.get("g", "h"), "descubre": descubre, "descubierta": bool(antes.get("descubierta"))}
        pl = st["placa"]
        pl["cantidad"] = antes.get("cantidad", 1) + 1 if antes else 1
        pl["hallada"] = not tag.get("culpa") and (not antes or PR.encontrada(antes)) and not st.get("caza")
        if PR.encontrada(pl):
            self.j.stats["placas_encontradas"] = self.j.stats.get("placas_encontradas", 0) + 1
            if PR.devolver_nucleo(self, pl):
                return
            self.son("recoger", cat="interfaz")
            self.decir(tr("Has encontrado una placa. Puedes devolverla a la policía sin cargos."), True)
            return
        self.son("recoger", cat="interfaz")
        self.j.stats["placas_robadas"] = self.j.stats.get("placas_robadas", 0) + 1
        clave = "frases_placa_coger" if not antes else "frases_placa_coger_tarde" if antes.get("descubierta") else "frases_placa_coger_otra"
        lo, hi = sorted((AJ.entero("descubre_min"), AJ.entero("descubre_max")))
        self.decir(_huecos(AJ.frase(clave, min=lo, max=hi), st["placa"]["g"], agente=st["placa"]["agente"]), True)

    def _sup_placa(self, dt):
        PR.mostrador_npc(self, dt)
        st = self.sup()
        pl = st.get("placa")
        ahora = C.ahora(self)
        if PR.encontrada(pl):
            if not PR.devolver_nucleo(self, pl):
                PR.buscar(self, pl, dt)
        elif pl and placa_activa(self) and not pl.get("descubierta") and ahora >= float(pl.get("descubre", 0)):
            self.sup_descubrir()
        if st.get("caza"):
            if ahora >= float(st.get("caza_hasta", 0)) or not placa_activa(self):
                st["caza"] = False
                self.son("emisora", cat="interfaz", vol=0.6)
                self.decir(AJ.frase("frases_fin_caza"))
            else:
                self._sup_caza(dt)

    def sup_busqueda_grado(self):
        g = _cfg(self, "placa_busqueda", "normal")
        return g if g in ("suave", "normal", "dura") else "normal"

    def sup_caza_activa(self):
        return bool(self.sup().get("caza"))

    def sup_descubrir(self):
        """Se sabe que el dueño o la dueña de la placa está muerto y que la llevas tú: búsqueda especial."""
        st = self.sup()
        pl = st.get("placa")
        if not pl or pl.get("descubierta") or PR.encontrada(pl) or TS.activo(self):
            return
        pl["descubierta"] = True
        g = self.sup_busqueda_grado()
        st["caza"] = True
        st["caza_hasta"] = C.ahora(self) + AJ("caza_minutos_" + g)
        rt = self._sup_rt()
        rt["t_unidad"], rt["t_control"] = 8.0, 15.0
        self.son("emisora", cat="interfaz")
        self.decir(_huecos(AJ.frase("frases_descubierta"), pl.get("g", "h"), agente=pl.get("agente", "")), True)
        self._motivo_busqueda = tr("la placa de un agente muerto")
        if hasattr(self, "jus_apuntar"):
            self.jus_apuntar(tr("llevar la placa de un agente muerto"), AJ("caza_puntos"))
        self.poner_busqueda(AJ.entero("caza_nivel_" + g))

    def _sup_caza(self, dt):
        """La búsqueda especial: no baja del nivel que toca, no se deja despistar, y manda unidades de intervención y controles."""
        if self.cfg["sin_policia"] or not self.pol_local() or not self.mundo.policia or TS.activo(self):
            return
        from .combate import UMBRAL
        g = self.sup_busqueda_grado()
        nivel = max(1, min(5, AJ.entero("caza_nivel_" + g)))
        if self.j.puntos_busqueda < UMBRAL[nivel - 1]:
            self.poner_busqueda(nivel)
        self.t_evasion = 0.0                                     # mientras dure, no hay quien les despiste
        if not self._pol_ciudad():
            return
        rt = self._sup_rt()
        if g != "suave" and self.cfg["unidades_especiales"]:      # las unidades, solo si están en Opciones
            rt["t_unidad"] -= dt
            if rt["t_unidad"] <= 0:
                rt["t_unidad"] = AJ("unidad_cada_" + g)
                from .persecucion import AJ as PAJ
                if sum(1 for v in self.vehiculos if getattr(v, "especial", False) and not v.muerto) < PAJ.entero("especial_max"):
                    self.pol_unidad_especial()
            rt["t_control"] -= dt
            if rt["t_control"] <= 0 and self.pol_control is None and self._pol_coche() and abs(self.j.veh.vel) >= 3:
                rt["t_control"] = AJ("control_cada")
                self.pol_poner_control()

    def sup_tirar_placa(self):
        st = self.sup()
        if not st.get("placa"):
            return False
        st["placa"] = None
        t = AJ.frase("frases_tirar")
        if st.get("caza"):
            st["caza"], st["caza_hasta"] = False, 0
            t += AJ.frase("frases_tirar_caza")
        self.son("recoger", cat="interfaz", tono=0.8)
        self.decir(t, True)
        return True

    def detener(self, sin_trato=False, rendicion=False, voluntaria=False):
        """Te detienen (combate.detener): lo de siempre, y la placa robada y el disfraz de policía se quedan en comisaría."""
        antes = getattr(self, "transicion", False)
        r = super().detener(sin_trato, rendicion, voluntaria=voluntaria)
        if not antes and getattr(self, "transicion", False):
            t = self.sup_al_detener().strip()
            if t:
                self.decir(t)
        return r

    def sup_al_detener(self):
        """Te detienen: la placa y el disfraz se quedan en comisaría. Devuelve lo que se dice."""
        st = self.sup()
        t = ""
        if st.get("placa"):
            st["placa"] = None
            st["caza"], st["caza_hasta"] = False, 0
            t += AJ.frase("frases_detenido")
        if hasattr(self, "dis"):
            d = self.dis()
            from .disfraces import uniforme
            fuera = [i for i in d.get("tienes", []) if (uniforme(i) or {}).get("policia")]
            if fuera:
                d["tienes"] = [i for i in d["tienes"] if i not in fuera]
                if d.get("puesto") in fuera:
                    d["puesto"] = ""
                t += AJ.frase("frases_disfraz_detenido")
        return t

    # ------------------------------------------------------------------ usar la placa: Intro junto a alguien
    def _sup_duda(self):
        if (self.sup().get("placa") or {}).get("descubierta"):
            return True                                          # ya han encontrado al agente: la placa ha dejado de servir
        return random.random() * 100 < AJ("duda_" + (self.sup_grado() if self.sup_grado() in ("creible", "dudosa") else "normal"))

    def _sup_usada(self):
        """Cada vez que la usas, alguien puede fijarse: se sabe antes que su dueño está muerto."""
        pl = self.sup().get("placa")
        if pl:
            pl["hallada"] = False
        if not pl or pl.get("descubierta") or random.random() * 100 >= AJ("uso_visto"):
            return
        pl["descubre"] = min(float(pl.get("descubre", 0)), C.ahora(self) + AJ("visto_minutos"))
        self.decir(AJ.frase("frases_visto"))

    def _sup_cerca(self):
        x, y = self.pos()
        r = AJ("persona_metros")
        agentes = [p for p in self.personas if p.tipo == "policia" and not p.muerto and not p.hostil and p.dist(x, y) <= r]
        civiles = [p for p in self.personas if p.tipo == "civil" and not p.muerto and not p.hostil and p.estado != "huye" and not getattr(p, "acecha", False)
                   and p.dist(x, y) <= r]
        coches = [v for v in self.vehiculos if v.ia == "trafico" and v.ocupado and not v.muerto and abs(v.vel) <= AJ("requisa_vel") and v.dist(x, y) <= AJ("requisa_metros")]
        cerca = (lambda xs: min(xs, key=lambda q: q.dist(x, y)) if xs else None)
        return cerca(agentes), cerca(civiles), cerca(coches)

    def sup_intro(self):
        """partida.interactuar: con la placa en el bolsillo y a pie, junto a alguien o a un coche parado. True si abre el menú."""
        rt = self._sup_rt()
        if rt["saltar"]:
            rt["saltar"] = False
            return False
        if not self.sup_tiene_placa() or self.j.veh:
            return False
        agente, civil, coche = self._sup_cerca()
        if agente is None and civil is None and coche is None:
            return False
        app = self.app
        pl = self.sup()["placa"]
        ops = []

        def hacer(f, *a):
            def g():
                app.cerrar(m)
                f(*a)
            return g
        if PR.libre(self, pl) and PR.cerca(self, agente):
            ops.append(PR.opcion(self, agente, pl, lambda: app.cerrar(m)))
        pacifico = pacifismo.activo(self)
        if pacifico and not ops:
            return False
        if agente is not None and not pacifico:
            ops.append(Opcion(tr("Enseñarle la placa a {q}").format(q=agente.nombre), hacer(self.sup_placa_a_policia, agente),
                              ayuda=tr("Un agente de verdad conoce a los suyos: te reconocerá, y es un delito.")))
        if coche is not None and not pacifico:
            ops.append(Opcion(tr("Requisar {v}: «Policía, necesito su vehículo»").format(v=coche.nombre), hacer(self.sup_requisar, coche),
                              ayuda=tr("Si se lo cree, se baja y te deja el vehículo sin que sea un robo con violencia. A veces duda, se va y llama a la policía.")))
        if civil is not None and not pacifico:
            ops.append(Opcion(tr("Pedirle que te deje pasar"), hacer(self.sup_paso, civil),
                              ayuda=tr("Se aparta, si se lo cree.")))
            ops.append(Opcion(tr("Sacarle información"), hacer(self.sup_info, civil),
                              ayuda=tr("Te cuenta lo que se dice por la calle, si se lo cree.")))
        if civil is not None or agente is not None:
            def hablar():
                app.cerrar(m)
                rt["saltar"] = True
                self.interactuar()
            ops.append(Opcion(tr("Hablar sin enseñar la placa"), hablar, ayuda=tr("Lo de siempre: hablar con quien tienes al lado.")))
        ops.append(Opcion(tr("Dejarlo"), lambda: app.cerrar(m), ayuda=tr("Guardas la placa. También sirve Escape.")))
        m = Menu(app, _huecos(tr("Llevas la placa de {h:el agente|la agente} {agente}"), pl.get("g", "h"), agente=pl.get("agente", "")), ops)
        app.abrir(m)
        return True

    def _sup_quien(self, persona):
        g = ficha(persona).get("genero", "h")
        return g, AJ.frase("quien_m" if g == "m" else "quien_h")

    def _sup_denuncia(self):
        if random.random() * 100 < AJ("duda_llama"):
            if AJ("duda_puntos") > 0:
                self.delito(AJ("duda_puntos"), tr("usar una placa robada"), denuncia=True)
            pl = self.sup().get("placa")
            if pl and not pl.get("descubierta"):
                pl["descubre"] = min(float(pl.get("descubre", 0)), C.ahora(self) + AJ("visto_minutos"))
            return AJ.frase("frases_llama")
        return ""

    def sup_requisar(self, v):
        if pacifismo.avisar(self):
            return False
        if v.muerto or not v.ocupado:
            return False
        q = Persona("civil", *self.mundo.punto_libre(v.x + 2, v.y + 2), nombre=tr("Conductor"))
        g = ficha(q).get("genero", "h")
        if g == "m":
            q.nombre = tr("Conductora")
        if self._sup_duda():
            self.son("go_sospecha", cat="interfaz", tono=0.7)
            v.vel = max(v.vel, 4.0)
            self.decir(_huecos(AJ.frase("frases_requisa_duda"), g) + self._sup_denuncia(), True)
            self._sup_usada()
            return False
        q.estado = "pasea"
        self.personas.append(q)
        self.son_puerta(v, xy=(v.x, v.y))
        v.ocupado = False
        v.en_marcha = True
        self.j.stats["placa_requisas"] = self.j.stats.get("placa_requisas", 0) + 1
        self.decir(_huecos(AJ.frase("frases_requisa"), g), True)
        self._subir(v, True, callar=True)
        self._sup_usada()
        return True

    def sup_paso(self, civil):
        if pacifismo.avisar(self):
            return False
        g, quien = self._sup_quien(civil)
        if self._sup_duda():
            self.son("go_sospecha", cat="interfaz", tono=0.7)
            self.decir(_may(_huecos(AJ.frase("frases_paso_duda"), g, quien=quien)) + self._sup_denuncia(), True)
        else:
            self.son("murmullo", xy=(civil.x, civil.y))
            x, y = self.pos()
            dx, dy = civil.x - x, civil.y - y
            n = math.hypot(dx, dy) or 1.0
            nx, ny = civil.x + dx / n * 2.0, civil.y + dy / n * 2.0
            if civil.bloque is None and self.mundo.transitable(nx, ny):
                civil.x, civil.y = nx, ny
            self.decir(_may(_huecos(AJ.frase("frases_paso"), g, quien=quien)), True)
        self._sup_usada()

    def sup_info(self, civil):
        if pacifismo.avisar(self):
            return False
        g, quien = self._sup_quien(civil)
        if self._sup_duda():
            self.son("go_sospecha", cat="interfaz", tono=0.7)
            self.decir(_may(_huecos(AJ.frase("frases_info_duda"), g, quien=quien)) + self._sup_denuncia(), True)
        else:
            rumor = ""
            if hasattr(self, "ru_algo"):
                try:
                    rumor = self.ru_algo()
                except Exception:
                    rumor = ""
            rumor = rumor or AJ.frase("frases_info_nada")
            self.son("murmullo", xy=(civil.x, civil.y))
            self.decir(_may(_huecos(AJ.frase("frases_info"), g, quien=quien, rumor=rumor)), True)
        self._sup_usada()

    def sup_placa_a_policia(self, agente):
        if pacifismo.avisar(self):
            return False
        g = ficha(agente).get("genero", "h")
        pl = self.sup().get("placa") or {}
        pl["hallada"] = False
        self.son("go_descubierto", cat="interfaz")
        self.decir(_huecos(AJ.frase("frases_policia_reconoce"), g, agente=pl.get("agente", "")), True)
        if AJ("placa_puntos") > 0:
            self.delito(AJ("placa_puntos"), tr("usar la placa de un agente muerto"), siempre=True)
        self.sup_descubrir()


# ====================================================================== el móvil y Opciones
def opciones_movil(p, Opcion, refrescar=None):
    """Arriba del móvil, con la placa robada: tirarla."""
    if not p.sup_tiene_placa():
        return []
    pl = p.sup()["placa"]

    def tirar():
        p.sup_tirar_placa()
        if refrescar:
            refrescar()
    texto = _huecos(tr("Tirar la placa de {h:el agente|la agente} {agente}"), pl.get("g", "h"), agente=pl.get("agente", ""))
    ayuda = tr("Te deshaces de ella. Si ya te buscan por ella, la búsqueda especial se afloja; la de siempre sigue.") if p.sup_caza_activa() else \
        tr("Te deshaces de ella antes de que se descubra que su dueño o su dueña está muerto.")
    if PR.encontrada(pl):
        texto = tr("Tirar las placas encontradas ({n})").format(n=pl["cantidad"])
        ayuda = tr("Puedes devolverlas sin cargos. Pulsa Intro junto a un agente para entregarlas.")
    return [Opcion(texto, tirar, ayuda=ayuda)]


SERVIDOR = tr("Solo sin conexión: en un servidor la policía la lleva el servidor.")


def opciones(lista_p, si_no, D, depende=None):
    """Las de Opciones, en La calle: gente, policía y bandas."""
    CON_PLACA = D("placa_policia", "sin_policia", cuando=lambda c: c["placa_policia"] != "no" and not c["sin_policia"])
    CON_DISFRACES = D("disfraces", "sin_policia", cuando=lambda c: c["disfraces"] != "no" and not c["sin_policia"])
    return [
        lista_p("disfraz_policia", tr("Disfraz de policía"),
                {"normal": tr("normal"), "suave": tr("suave, los agentes tardan más en calarte"), "atentos": tr("atentos, te calan antes"), "no": tr("no")},
                (tr("En las tiendas de ropa, con los demás uniformes, se vende un disfraz de policía; te lo pones en el móvil, Encargos y oficios, Disfraces. "
                   "No abre ninguna puerta, y la comisaría tampoco: en su puerta te calan en el acto. De lejos, la gente de la calle te toma por agente: se aparta "
                   "a tu paso y, si ve algo, a veces no te denuncia. Pero si un agente de verdad o un coche patrulla se te acerca, suena una sospecha que sube de tono; "
                   "si no te alejas, te cala: es un delito, suplantar a un agente, te buscan y te quitan el disfraz. Con normal, que es lo de serie, como se ha dicho; "
                   "con suave, la sospecha sube más despacio; con atentos, más deprisa; con no, no hay disfraz. Necesita los disfraces y uniformes encendidos. " ) + SERVIDOR),
                depende=CON_DISFRACES),
        lista_p("placa_policia", tr("Placa de un agente muerto"),
                {"normal": tr("normal"), "creible": tr("creíble, la gente duda poco"), "dudosa": tr("dudosa, la gente duda a menudo"), "no": tr("no")},
                (tr("El uniforme de un agente muerto no sirve: va con sangre y agujeros, y los agentes se conocen entre sí. Pero su placa sí: a veces queda junto al cuerpo "
                   "de un agente que has abatido, y se coge con Intro. Con ella en el bolsillo, Intro junto a alguien de la calle o a un coche parado con su conductor: "
                   "requisar el vehículo, pedir que te dejen pasar o sacarle información. A veces duda, y alguno llama a la policía. Un agente de verdad te reconoce siempre. "
                   "Pasado un rato, o antes si alguien se fija al usarla, se descubre que su dueño o su dueña está muerto, y empieza una búsqueda especial (la opción de debajo). "
                   "Arriba del móvil la puedes tirar; si te detienen, se la quedan. Con normal, que es lo de serie, la gente duda a veces; con creíble, poco; con dudosa, a menudo; "
                   "con no, no hay placas. " ) + SERVIDOR), depende=depende),
        lista_p("placa_busqueda", tr("Búsqueda especial por la placa robada"),
                {"normal": tr("normal"), "suave": tr("suave"), "dura": tr("dura")},
                (tr("Cuando se descubre que llevas la placa de un agente muerto, la policía va a por ti en serio: el nivel de búsqueda no baja de un mínimo y no te dejas despistar "
                   "hasta que tires la placa o pase su tiempo. Con normal, que es lo de serie, nivel {n} durante {mn} minutos del juego, con unidades de intervención y controles; "
                   "con suave, nivel {s} durante {ms} minutos y sin unidades ni controles; con dura, nivel {d} durante {md} minutos, con unidades más a menudo. "
                   "Las cifras se cambian en el editor de mods. " ) + SERVIDOR).format(
                    n=AJ.entero("caza_nivel_normal"), mn=AJ.entero("caza_minutos_normal"), s=AJ.entero("caza_nivel_suave"), ms=AJ.entero("caza_minutos_suave"),
                    d=AJ.entero("caza_nivel_dura"), md=AJ.entero("caza_minutos_dura")), depende=CON_PLACA),
    ]
