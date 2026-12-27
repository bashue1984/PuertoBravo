"""Disfraces y uniformes, y quién te cala (1.8.3). Opción «Disfraces y uniformes» (Opciones, Golpes, oficios y encargos):
normal (lo de serie), suave (tardan más en calarte), atentos (te calan antes) o no (no hay uniformes).

Los uniformes (de repartidor, de basurero, de enfermería, de vigilante, de operario...) se compran en las tiendas de ropa
o se cogen, con riesgo, del vestuario del personal de algunos sitios. Te los pones y te los quitas desde el móvil
(Encargos y oficios, Disfraces). Con uno puesto que valga para un sitio, al acercarte suena su puerta de servicio: Intro
junto a ella te cuela en el almacén, donde hay algo que llevarse. Pero en cada sitio hay quien te cala (el encargado, la
jefa de seguridad...): si se te queda mirando, suena un tono de sospecha que sube a medida que se fía menos. Si te
alejas, se le pasa; si no, te descubre: te busca la policía y en ese sitio ya no te dejan pasar unos días. Con un uniforme
que vale para el sitio de un golpe preparado, se abre el plan de entrar disfrazado (reconocimiento.py). Igual para
protagonistas hombres y mujeres. En un servidor en línea no hay uniformes.

Los números y las frases (sección disfraces_uniformes) y los uniformes, con dónde se compran o se cogen, qué puertas
abren y quién te cala (uniformes), están en data/datos/golpes_oficios.json.
"""
from . import pacifismo
import math
import random

from . import contenido
from .i18n import tr
from .ajustes import Ajustes, quien_es
from . import golpes_comun as C

AJ = Ajustes("disfraces_uniformes", {
    "radio_zona": 35, "metros_mira": 10, "sube": 16, "baja": 14, "suave": 0.6, "atentos": 1.6, "aviso_cada": 1.1, "aviso_pct": 50,
    "busqueda": 1, "veto_dias": 3, "robar_prob": 35, "botin_min": 40, "botin_max": 220, "almacen_sospecha": 35, "puerta_metros": 8,
    "vigila_radio": 9, "vigila_vueltas": 0.05,
}, {
    "frases_comprar": [tr("Te llevas {uniforme}. Desde el móvil, en Encargos y oficios, te lo pones cuando quieras.")],
    "frases_robar_bien": [tr("Te cuelas en el vestuario del personal y sales con {uniforme} bajo el brazo. Nadie te ha visto.")],
    "frases_robar_mal": [tr("Te pillan en el vestuario con {uniforme} en la mano. Sales corriendo y alguien llama a la policía.")],
    "frases_reconocido": [tr("{quien} se fija en ti y te saluda: «Perdona, no te había reconocido con {uniforme}. Eres de los nuestros, adelante»."),
                          tr("{quien} te mira de arriba abajo y asiente: es tu uniforme de verdad. Nadie te pone pegas.")],
    "frases_ponerse": [tr("Te pones {uniforme}. Con él, algunas puertas de servicio se abren solas; pero hay quien se fija.")],
    "frases_quitarse": [tr("Te quitas {uniforme} y vuelves a ser tú.")],
    "frases_mira": [tr("{quien} te mira de arriba abajo. Mejor no quedarte ahí."), tr("Notas los ojos de {quien} clavados en la nuca.")],
    "frases_alejado": [tr("{quien} vuelve a lo suyo. Ya no te mira.")],
    "frases_descubierto": [tr("«¡Tú no trabajas aquí!», grita {quien}. Te han calado: llaman a la policía."),
                           tr("{quien} te sujeta del brazo: «A ver, ¿de qué empresa dices que vienes?». Te zafas y sales corriendo.")],
    "frases_puerta": [tr("La puerta de servicio de {lugar} está entornada. Con {uniforme}, nadie te pregunta.")],
    "frases_almacen": [tr("Recorres el almacén con paso de quien sabe adónde va y te llevas {euros} euros de la caja de la trastienda.")],
    "frases_vetado": [tr("En {lugar} ya te conocen la cara: no te dejan pasar por la puerta de servicio hasta dentro de unos días.")],
}, cero=("busqueda", "veto_dias", "robar_prob", "botin_min", "almacen_sospecha"))

# {"id", "nombre" (con su artículo: «el uniforme de repartidor»), "desc", "precio", "tienda" (tipos de lugar donde se compra),
# "robar_en" (tipos donde se coge del vestuario), "abre" (tipos de lugar cuya puerta de servicio abre), "calan" (quién te cala),
# y, desde la 1.8.6 (foro 1073), cuándo es tu uniforme de verdad y no un disfraz: "legitimo_agente" (eres agente), "legitimo_empleos",
# "legitimo_titulos" y "legitimo_negocios" (clases de negocio nuevo tuyo): con cualquiera de ellos, te reconocen en vez de calarte}
UNIFORMES_SERIE = [
    {"id": "repartidor", "nombre": tr("el uniforme de repartidor"), "desc": tr("Gorra, polo con logotipo y una caja de cartón vacía."), "precio": 60,
     "tienda": ["ropa"], "robar_en": ["comida", "pizzeria"], "abre": ["tienda", "comida", "pizzeria", "farmacia"], "calan": [tr("el encargado"), tr("la encargada")]},
]
UNIFORMES = [dict(x) for x in UNIFORMES_SERIE]


def configurar(d):
    v = [x for x in d.get("uniformes", []) if isinstance(x, dict) and x.get("id") and x.get("nombre")]
    UNIFORMES[:] = v or [dict(x) for x in UNIFORMES_SERIE]


def activo(p):
    return p.cfg["disfraces"] != "no" and contenido.permite(p, "disfraces")


def uniforme(ident):
    return C.por_id(UNIFORMES, ident)


class Disfraces:
    """Mixin de Partida."""

    def dis(self):
        return C.estado(self, "disfraces", tienes=[], puesto="", vetos={}, sospecha=0.0, zona="", avisado=False, t_aviso=0.0)

    def dis_puesto(self):
        u = uniforme(self.dis()["puesto"]) if activo(self) else None
        if u and pacifismo.activo(self) and not self.dis_legitimo(u):
            return None
        if u and u.get("policia") and self.cfg["disfraz_policia"] == "no":
            return None                                          # el disfraz de policía, apagado en Opciones (suplantacion.py, 1.8.4)
        return u if u and u["id"] in self.dis()["tienes"] else None

    def dis_vale_en(self, l):
        """¿El uniforme que llevas abre la puerta de servicio de ese lugar?"""
        u = self.dis_puesto()
        return bool(u and l is not None and l.tipo in (u.get("abre") or []) and int(self.dis()["vetos"].get(l.id, 0)) <= self.dia)

    def dis_dar(self, ident):
        d = self.dis()
        if ident not in d["tienes"]:
            d["tienes"].append(ident)

    def dis_poner(self, ident):
        d = self.dis()
        u = uniforme(ident)
        if not u or ident not in d["tienes"]:
            return
        if pacifismo.activo(self) and not self.dis_legitimo(u):
            pacifismo.avisar(self)
            return
        d["puesto"] = ident
        d["sospecha"] = 0.0
        self.son("go_uniforme", cat="interfaz")
        self.decir(quien_es(AJ.frase("frases_ponerse", uniforme=u["nombre"])), True)

    def dis_quitar(self):
        d = self.dis()
        u = uniforme(d["puesto"])
        d["puesto"], d["sospecha"], d["zona"] = "", 0.0, ""
        C.quitar(self, "puerta_servicio")
        if u:
            self.son("go_uniforme", cat="interfaz", tono=0.85)
            self.decir(quien_es(AJ.frase("frases_quitarse", uniforme=u["nombre"])), True)

    def dis_legitimo(self, u=None):
        """¿Es tu uniforme de verdad? Si eres de ese oficio (eres agente, tienes el contrato, el título o el negocio que dicen
        los datos del uniforme, «legitimo»), no es un disfraz: te reconocen en lugar de calarte (1.8.6, foro 1073)."""
        u = u if u is not None else self.dis_puesto()
        leg = dict((u or {}).get("legitimo") or {})
        for k in ("agente", "empleos", "titulos", "negocios"):    # o en campos sueltos, como los escribe el editor
            if (u or {}).get("legitimo_" + k):
                leg[k] = u["legitimo_" + k]
        if not leg or not hasattr(self, "j"):
            return False
        if leg.get("agente") and hasattr(self, "es_agente") and self.es_agente():
            return True
        if (self.j.contrato or {}).get("empleo") in (leg.get("empleos") or []):
            return True
        if hasattr(self, "hon_titulos") and set(self.hon_titulos()) & set(leg.get("titulos") or []):
            return True
        clases = set(leg.get("negocios") or [])
        if clases and any((self.lugares.get(i) is not None and (self.lugares[i].get("especial") in clases)) for i in self.j.propiedades):
            return True
        return False

    def dis_reconocido(self, quien):
        """Quien podía calarte ve que eres de los suyos: lo dice una vez por sitio y no sube la sospecha."""
        d = self.dis()
        if d.get("reconocido") == d.get("zona"):
            return
        d["reconocido"] = d.get("zona")
        self.decir(_may(AJ.frase("frases_reconocido", quien=quien, uniforme=(self.dis_puesto() or {}).get("nombre", ""))))

    def _dis_factor(self):
        return {"suave": AJ("suave"), "atentos": AJ("atentos")}.get(self.cfg["disfraces"], 1.0)

    def _dis_vigilante(self, l):
        """Dónde está ahora quien te puede calar: da vueltas despacio delante del sitio."""
        a = self.t * AJ("vigila_vueltas") * 2 * math.pi + (hash(l.id) % 628) / 100.0
        return l.x + math.cos(a) * AJ("vigila_radio"), l.y + math.sin(a) * AJ("vigila_radio")

    def actualizar_disfraces(self, dt):
        d = self.dis()
        u = self.dis_puesto()
        if u is None:
            if d.get("zona"):
                d["zona"] = ""
                C.quitar(self, "puerta_servicio")
            return
        x, y = self.pos()
        zona = None
        if not self.j.veh:
            cerca = [l for l in C.lugares_de(self, u.get("abre") or []) if math.hypot(l.x - x, l.y - y) <= AJ("radio_zona")]
            zona = min(cerca, key=lambda l: math.hypot(l.x - x, l.y - y)) if cerca else None
        if zona is None or not self.dis_vale_en(zona):
            if d.get("zona"):
                C.quitar(self, "puerta_servicio")
                d["zona"] = ""
            d["sospecha"] = max(0.0, float(d.get("sospecha", 0.0)) - AJ("baja") * dt)
            return
        if d.get("zona") != zona.id:
            d["zona"] = zona.id
            d["quien"] = random.choice(C.textos(u.get("calan")) or [tr("el encargado")])
            C.quitar(self, "puerta_servicio")
            px, py = C.punto_cerca(self, zona.x, zona.y, 5, AJ("puerta_metros"))
            C.poner(self, "puerta_servicio", tr("Puerta de servicio de {l}").format(l=zona.nombre), px, py, "go_puerta_servicio", lugar=zona.id)
        vx, vy = self._dis_vigilante(zona)
        mira = math.hypot(vx - x, vy - y) <= AJ("metros_mira")
        if mira and self.dis_legitimo(u):                         # es tu uniforme de verdad: te reconocen (foro 1073)
            d["sospecha"] = 0.0
            return self.dis_reconocido(d.get("quien") or tr("el encargado"))
        s = float(d.get("sospecha", 0.0))
        if mira:
            s += AJ("sube") * self._dis_factor() * dt
        else:
            s = max(0.0, s - AJ("baja") * dt)
        quien = d.get("quien") or tr("el encargado")
        if mira and s >= AJ("aviso_pct") and not d.get("avisado"):
            d["avisado"] = True
            self.decir(_may(AJ.frase("frases_mira", quien=quien)))
        elif d.get("avisado") and s <= 0:
            d["avisado"] = False
            self.decir(_may(AJ.frase("frases_alejado", quien=quien)))
        d["t_aviso"] = float(d.get("t_aviso", 0.0)) - dt
        if mira and s > 0 and d["t_aviso"] <= 0:
            d["t_aviso"] = AJ("aviso_cada")
            self.son("go_sospecha", xy=(vx, vy), ref=4, maxd=30, vol=0.55 + 0.4 * min(1.0, s / 100.0), tono=0.8 + 0.9 * min(1.0, s / 100.0))
        d["sospecha"] = s
        if s >= 100:
            self.dis_descubierto(zona, quien)

    def dis_descubierto(self, l, quien):
        d = self.dis()
        d["sospecha"], d["avisado"] = 0.0, False
        d["vetos"][l.id] = self.dia + AJ.entero("veto_dias")
        C.quitar(self, "puerta_servicio")
        d["zona"] = ""
        self.son("go_descubierto", cat="interfaz")
        self.j.stats["disfraz_calado"] = self.j.stats.get("disfraz_calado", 0) + 1
        self.decir(_may(AJ.frase("frases_descubierto", quien=quien)), True)
        if AJ.entero("busqueda"):
            self.poner_busqueda(max(self.j.estrellas, AJ.entero("busqueda")))

    def dis_puerta(self, o):
        """Intro junto a la puerta de servicio: colarse en el almacén, o no."""
        from .menus import Menu, Opcion
        l = self.lug(o.tag.get("lugar"))
        u = self.dis_puesto()
        if l is None or u is None:
            return
        app = self.app
        if not self.dis_vale_en(l):
            app.son("error")
            return self.decir(AJ.frase("frases_vetado", lugar=l.nombre), True)
        d = self.dis()

        def entrar():
            if pacifismo.avisar(self):
                return
            app.cerrar(m)
            hoy = d.setdefault("almacen", {})
            if hoy.get(l.id) == self.dia:
                return self.decir(tr("En el almacén de {l} ya no queda nada que llevarse hoy.").format(l=l.nombre), True)
            hoy[l.id] = self.dia
            n = int(round(random.uniform(*sorted((AJ("botin_min"), AJ("botin_max"))))))
            self.son("puerta_entrar", cat="interfaz")
            self.dar_dinero(n)
            d["sospecha"] = float(d.get("sospecha", 0.0)) + AJ("almacen_sospecha") * self._dis_factor()
            self.j.stats["disfraz_almacen"] = self.j.stats.get("disfraz_almacen", 0) + 1
            if hasattr(self, "cm_suceso"):
                try:
                    self.cm_suceso("robo", lugar=l)
                except Exception:
                    pass
            self.decir(quien_es(AJ.frase("frases_almacen", euros=n)), True)
        m = Menu(app, quien_es(AJ.frase("frases_puerta", lugar=l.nombre, uniforme=u["nombre"])),
                 [Opcion(tr("Colarte en el almacén"), entrar, ayuda=tr("Te llevas algo de la trastienda. Quien te puede calar se fía un poco menos de ti.")),
                  Opcion(tr("Dejarlo"), lambda: app.cerrar(m))])
        app.abrir(m)


def _ayuda_policia():
    return tr("No abre ninguna puerta. De lejos, la gente de la calle te toma por agente: se aparta y, si ve algo, a veces no te denuncia. "
              "Un agente de verdad que se te acerque, o la puerta de una comisaría, te cala: es un delito, suplantar a un agente, y te lo quitan.")


def _may(t):
    t = quien_es(t)
    return t[:1].upper() + t[1:] if t else t


# ====================================================================== en los menús
def opciones_lugar(p, l):
    """En una tienda de ropa, comprar uniformes; en los sitios de su vestuario, cogerlos con riesgo."""
    from .menus import Opcion
    if not activo(p):
        return []
    d = p.dis()
    ops = []
    for u in UNIFORMES:
        if u["id"] in d["tienes"] or (u.get("policia") and p.cfg["disfraz_policia"] == "no"):
            continue
        if l.tipo in (u.get("tienda") or []):
            def comprar(u=u):
                if u["id"] in d["tienes"]:                       # el menú sigue abierto: otra pulsación no vuelve a cobrar
                    return p.decir(tr("Ese ya lo tienes."), True)
                if p.pagar(int(C.num(u.get("precio"), 50))):
                    p.dis_dar(u["id"])
                    p.decir(quien_es(AJ.frase("frases_comprar", uniforme=u["nombre"])), True)
            ops.append(Opcion(tr("Comprar {u}: {e}").format(u=u["nombre"], e=C.euros(C.num(u.get("precio"), 50))), comprar,
                              ayuda=quien_es(u.get("desc", "")) + " " + (_ayuda_policia() if u.get("policia") else
                                                                       tr("Abre la puerta de servicio de: {t}.").format(t=", ".join(u.get("abre") or [])))))
        if l.tipo in (u.get("robar_en") or []):
            def robar(u=u):
                if pacifismo.avisar(p):
                    return
                if random.random() * 100 < AJ("robar_prob") * p._dis_factor():
                    p.son("go_descubierto", cat="interfaz")
                    p.decir(quien_es(AJ.frase("frases_robar_mal", uniforme=u["nombre"])), True)
                    p.poner_busqueda(max(p.j.estrellas, 1))
                    return
                p.dis_dar(u["id"])
                p.son("recoger", cat="interfaz")
                p.decir(quien_es(AJ.frase("frases_robar_bien", uniforme=u["nombre"])), True)
            ops.append(Opcion(tr("Coger {u} del vestuario del personal").format(u=u["nombre"]), robar,
                              ayuda=tr("Gratis, pero si te pillan, te busca la policía.")))
    return ops


def menu_movil(p):
    from .menus import Menu, Opcion
    app = p.app
    d = p.dis()

    def ops():
        lista = []
        if not activo(p):                                        # sin uniformes, solo con qué taparse la cara (mascaras.py)
            return p.sis.mascaras.opciones_movil(lambda: m.refrescar(False))
        if d["puesto"]:
            lista.append(Opcion(tr("Quitarte {u}").format(u=uniforme(d["puesto"])["nombre"] if uniforme(d["puesto"]) else ""), lambda: (p.dis_quitar(), m.refrescar(False)),
                                 ayuda=tr("Te quitas el uniforme que llevas puesto y vuelves a tu ropa de siempre.")))
        for i in d["tienes"]:
            u = uniforme(i)
            if u and i != d["puesto"]:
                if u.get("policia") and p.cfg["disfraz_policia"] == "no":
                    continue
                lista.append(Opcion(tr("Ponerte {u}").format(u=u["nombre"]), (lambda i=i: (p.dis_poner(i), m.refrescar(False))),
                                    ayuda=_ayuda_policia() if u.get("policia") else
                                    tr("Abre la puerta de servicio de: {t}. Te puede calar: {q}.").format(t=", ".join(u.get("abre") or []), q=C.lista_txt(C.textos(u.get("calan"))))))
        if not lista:
            lista.append(Opcion(tr("No tienes ningún uniforme"), ayuda=tr("Se compran en las tiendas de ropa o se cogen del vestuario del personal de algunos sitios.")))
        return lista + p.sis.mascaras.opciones_movil(lambda: m.refrescar(False))
    m = Menu(app, tr("Disfraces y uniformes"), ops)
    app.abrir(m)
