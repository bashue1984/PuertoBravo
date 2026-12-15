"""La familia del protagonista (1.8.6, issue 141): madre, hermanos y primos, fuera de Puerto Bravo.

Cada protagonista tiene la suya (Dani, además, a la tía Encarna, en la Gaviota). Viven y trabajan en los pueblos de
alrededor: se les llama por teléfono desde el móvil, en «Tu familia», una vez al día, y se les visita donde están (en el
menú de ese sitio sale «Visitar a...»). Cuentan sus cosas y te piden alguna vez un favor o dinero. Lo que haces se sabe:
si te buscan la policía o sales en el periódico por algo malo, se preocupan, y una madre lo nota la primera. En Navidad
pueden venir a la cena, y en el día de la madre conviene llamar a la tuya.

Los miembros de cada familia están en los datos (evolucion.json, sección familia_protagonista) y en el editor. Opción
«Tu familia» (Opciones, Vida, reputación y consecuencias): sí o no. Subsistema p.sis.familia_prota; el cariño con
cada uno, en j.familia_prota (estado_evolucion.py).
"""
import random

from . import contenido, ciclo_vida, epocas, contactos_vivos as CV
from .i18n import tr
from . import alivio_actividades as AA
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Menu, Opcion
from .formato import euros

AJ = Ajustes("familia_prota_aj", {"llamada_carino": 3, "visita_carino": 8, "visita_animo": 6, "visita_horas": 2, "favor_pct": 6, "favor_min": 100,
                                  "favor_max": 600, "preocupa_carino": 4, "olvido_dias": 14, "olvido_carino": 3},
             {"frases_llamada": [tr("Hablas un rato con {n}. {noticia}")],
              "noticias": [tr("Te cuenta que en el pueblo han arreglado por fin la fuente."), tr("Te pregunta si comes bien."), tr("Te cuenta un chisme de los vecinos que te hace reír."),
                           tr("Te dice que te echa de menos y que a ver cuándo vas."), tr("Te cuenta que ha estado con gripe, pero que ya está bien."),
                           tr("Te cuenta que ha empezado algo nuevo y está ilusionad[o|a]."), tr("Te pregunta por tu vida, y por si hay alguien especial.")],
              "frases_visita": [tr("Pasas un rato con {n}: os ponéis al día, comida casera y alguna risa.")],
              "frases_favor": [tr("Te llama {n}: le hacen falta {euros} para algo urgente. ¿Le ayudas? En el móvil, Tu familia.")],
              "frases_preocupa": [tr("Te llama {n}, preocupad[o|a]: se ha enterado de que andas metido en líos. «Ten cuidado, por favor»."),],
              "frases_olvido": [tr("Hace mucho que no sabes nada de {n}. Una llamada no cuesta nada.")],
              "frases_madre": [tr("Llamas a tu madre por su día. Se le quiebra la voz de la alegría.")]},
             cero=("favor_pct", "preocupa_carino", "olvido_carino"))


# Cada relevo se calcula respecto a quien sigue, nunca por coincidencias de nombres.
_ROL = {"madre": "progenitor", "padre": "progenitor", "hermana": "hermano", "hermano": "hermano",
        "prima": "primo", "primo": "primo", "abuela": "abuelo", "abuelo": "abuelo", "tia": "tio", "tio": "tio"}
_RELEVO = {
    "hijo": {"hijo": "hermano", "progenitor": "abuelo", "hermano": "tio", "abuelo": "bisabuelo",
             "sobrino": "primo", "cunado": "tio", "suegro": "abuelo"},
    "hermano": {**{k: k for k in ("progenitor", "hermano", "abuelo", "tio", "primo", "sobrino")}, "hijo": "sobrino"},
    "pareja": {"progenitor": "suegro", "hermano": "cunado", "sobrino": "sobrino", "cunado": "hermano", "suegro": "progenitor"},
}


def rol_de(x):
    return x.get("rol") or _ROL.get(x["id"], "pariente")


def parentesco_txt(rol, gen):
    nombres = {
        "progenitor": (tr("tu padre"), tr("tu madre")),
        "hermano": (tr("tu hermano"), tr("tu hermana")),
        "abuelo": (tr("tu abuelo"), tr("tu abuela")),
        "bisabuelo": (tr("tu bisabuelo"), tr("tu bisabuela")),
        "tio": (tr("tu tío"), tr("tu tía")),
        "primo": (tr("tu primo"), tr("tu prima")),
        "sobrino": (tr("tu sobrino"), tr("tu sobrina")),
        "cunado": (tr("tu cuñado"), tr("tu cuñada")),
        "suegro": (tr("tu suegro"), tr("tu suegra")),
        "su_progenitor": (tr("su padre"), tr("su madre")),
        "pariente": (tr("un pariente tuyo"), tr("una pariente tuya")),
    }
    return nombres.get(rol, nombres["pariente"])[int(gen == "m")]


def _f(**kw):
    return kw


# Las familias de serie: por protagonista, cada uno con su sitio (donde está de día).
FAMILIA_SERIE = [
    _f(personaje="dani", id="madre", nombre="Carmen", parentesco=tr("tu madre"), genero="m", lugar="vs_cooperativa",
       desc=tr("Trabaja en la cooperativa de Villaseca desde que se fue de la ciudad. Fuerte, cariñosa y con mucho genio.")),
    _f(personaje="dani", id="hermano", nombre="Nico", edad=21, parentesco=tr("tu hermano pequeño"), genero="h", lugar="sl_universidad",
       desc=tr("Estudia en la universidad de San Lucero. El listo de la familia, y lo sabe.")),
    _f(personaje="dani", id="prima", nombre="Lola", parentesco=tr("tu prima"), genero="m", lugar="mf_meson",
       desc=tr("Lleva el mesón de Monteferro. Siempre tiene un plato caliente para ti.")),
    _f(personaje="alex", id="madre", nombre="Rosa", parentesco=tr("tu madre"), genero="m", lugar="vs_tienda", desc=tr("Tiene la tienda de Villaseca. Nunca le gustaron las carreras.")),
    _f(personaje="alex", id="hermana", nombre="Irene", edad=36, parentesco=tr("tu hermana"), genero="m", lugar="sl_mercado", desc=tr("Vende fruta en el mercado de San Lucero.")),
    _f(personaje="sam", id="padre", nombre="Julián", parentesco=tr("tu padre"), genero="h", lugar="cb_taberna", desc=tr("Pescador retirado en Cala Brava. De pocas palabras.")),
    _f(personaje="sam", id="primo", nombre="Toni", parentesco=tr("tu primo"), genero="h", lugar="mf_taberna", desc=tr("Minero en Monteferro. Cuenta chistes malísimos.")),
    _f(personaje="cris", id="madre", nombre="Pilar", parentesco=tr("tu madre"), genero="m", lugar="ff_meson", desc=tr("Lleva el mesón de Fuentefría con mano de hierro.")),
    _f(personaje="cris", id="hermano", nombre="Rubén", edad=23, parentesco=tr("tu hermano"), genero="h", lugar="sl_bocateria", desc=tr("Trabaja en la bocatería de San Lucero mientras termina sus estudios.")),
]
_DATOS = {"familia": [dict(x) for x in FAMILIA_SERIE]}
_AZAR = random.Random()                                         # sus tiradas no tocan el azar del resto del juego


def configurar(d):
    v = [x for x in d.get("familia_protagonista", []) if isinstance(x, dict) and x.get("id") and x.get("personaje")]
    edades = {(x["personaje"], x["id"], x["nombre"]): x["edad"] for x in FAMILIA_SERIE if "edad" in x}
    _DATOS["familia"] = [dict(x, edad=x.get("edad", edades.get((x["personaje"], x["id"], x.get("nombre")))))
                         for x in v] or [dict(x) for x in FAMILIA_SERIE]


def _cfg(p, k, serie):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


@registrar
class FamiliaProta(Subsistema):
    nombre = "familia_prota"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    def activo(self):
        return _cfg(self.p, "familia_prota", True) is not False and contenido.permite(self.p, "familia_prota")

    def st(self):
        return self.j.familia_prota

    def miembros(self):
        if not self.activo() or epocas.actual(self.p) is not None:
            return []
        return self._todos()

    def _todos(self):
        p = self.p
        e = ciclo_vida.estado(p)
        padres = [e["familia"].get(k, {}) for k in e["jugador"].get("padres", [])]
        parentescos = {r.get("parentesco") for r in padres}
        todos = [x for x in _DATOS["familia"] if x.get("personaje") == p.j.personaje and epocas.actual(p) is None
                 and not (x.get("id") in ("madre", "padre") and x["id"] in parentescos)]
        for x in self.st().extra or []:
            if not isinstance(x, dict) or not x.get("id") or x.get("muerto") or x.get("desaparecido"):
                continue
            if x.get("familia_id"):
                r = e["familia"].get(x["familia_id"])
                if not CV.disponible(p, r) or r.get("jugador") or r["cuerpo"]["id"] == e["jugador"]["id"]:
                    continue
            todos.append(dict(x, parentesco=parentesco_txt(x["rol"], x.get("genero"))))
        return todos

    def miembro(self, ident):
        return next((x for x in self.miembros() if x["id"] == ident), None)

    def edad(self, x):
        if x.get("familia_id"):
            r = ciclo_vida.estado(self.p)["familia"].get(x["familia_id"])
            return int(ciclo_vida.edad(self.p, r)) if r else 0
        if x.get("hijo"):
            return self.p.vs_anios_hijo(x["hijo"])
        return int(x["edad"]) if isinstance(x.get("edad"), (int, float)) else 0

    def es_adulto(self, x):
        return self.edad(x) >= 18

    def familiar_conocido(self, ident):
        """La familia que no conoces queda disponible en la notaría, sin sustituir al hospital."""
        st = self.st()
        r = st.gente.get(ident, {})
        return (any(x.get("id") == ident for x in st.extra) or r.get("llamada", -1) >= 0
                or r.get("visita", -1) >= 0)

    def hermanos_adultos(self):
        return sorted((x for x in self.miembros() if rol_de(x) == "hermano" and self.es_adulto(x)),
                      key=lambda x: -self.edad(x))

    def _pariente(self, h, rol):
        base = "hijo_" + str(h["id"]) + "_"
        i = 1
        while base + str(i) in self.st().gente:
            i += 1
        x = {"id": base + str(i), "nombre": h.get("nombre") or parentesco_txt(rol, h.get("genero")), "genero": h.get("genero", "h"), "rol": rol,
             "hijo": {k: h[k] for k in ("id", "nacio", "edad", "edad_dia", "aspecto") if k in h}}
        self.reg(x)["carino"] = int(max(0, min(100, h.get("carino", 60) or 0)))
        return x

    def _tutor(self, h, abuelos):
        p, pid = self.p, h.get("pareja")
        otro = p.persona_social(pid) if pid and CV.social(p, pid) else None
        if otro:
            return tr("{n}, {que}").format(n=otro["nombre"], que=parentesco_txt("su_progenitor", otro.get("genero")))
        return self.quien(abuelos[0]) if abuelos else ""

    def al_relevo(self, tipo, quita="", heredero=None):
        """Conserva el registro físico de cada familiar. Los demás usan la ficha de su familia."""
        p, st = self.p, self.st()
        tabla = _RELEVO[tipo]
        nuevos, abuelos, frases = [], [], []
        for x in self._todos():
            if x["id"] == quita:
                continue
            rol = tabla.get(rol_de(x), "pariente")
            y = dict(x, rol=rol, parentesco=parentesco_txt(rol, x.get("genero")))
            y.pop("personaje", None)
            nuevos.append(y)
            if rol_de(x) == "progenitor":
                abuelos.append(y)
        if tipo != "pareja":
            for r in ciclo_vida.hijos(p):
                if r["id"] != heredero and CV.disponible(p, r):
                    nuevos.append({"id": "vida:" + r["id"], "familia_id": r["id"], "rol": tabla["hijo"],
                                   "nombre": r["nombre"], "genero": r.get("genero", "h")})
            for h in p.fam_hijos():
                if h.get("muerto") or h.get("desaparecido") or h.get("pendiente"):
                    continue
                rol = tabla.get(h.get("tutela") or "hijo", "pariente")
                que = parentesco_txt(rol, h.get("genero"))
                nombre = h.get("nombre") or que
                adulto = p.fam_es_adulto(h)
                tutor = "" if adulto else self._tutor(h, abuelos)
                if not adulto and not tutor:
                    h.update(tutela=rol, custodia="tuya", pareja="")
                    frases.append(tr("{n}, {que}, vive contigo bajo tu tutela hasta la mayoría de edad.").format(n=nombre, que=que))
                    continue
                nuevos.append(dict(self._pariente(h, rol), vive_con=tutor))
                p.fam()["hijos"].remove(h)
                if adulto:
                    frases.append(tr("{n}, {que}, ya es mayor de edad y hace su vida.").format(n=nombre, que=que))
                else:
                    frases.append(tr("{n}, {que}, aún es menor de edad y vive con {tutor}.").format(n=nombre, que=que, tutor=tutor))
        st.extra = nuevos
        if st.favor and all(x["id"] != st.favor.get("id") for x in nuevos):
            st.favor = {}
        return frases

    def _mayores_a_cargo(self):
        if not isinstance(self.j.familia, dict) or not self.j.familia.get("hijos"):
            return
        for h in self.p.fam_hijos():
            if h.get("tutela") and self.p.fam_es_adulto(h) and not any(h.get(k) for k in ("muerto", "desaparecido", "pendiente")):
                x = self._pariente(h, h["tutela"])
                self.st().extra.append(x)
                self.p.fam()["hijos"].remove(h)
                self.p.decir(tr("{n}, {que}, ya es mayor de edad y se va a vivir por su cuenta.").format(
                    n=x["nombre"], que=parentesco_txt(x["rol"], x["genero"])))

    def reg(self, x):
        return self.st().gente.setdefault(x["id"], {"carino": 60, "llamada": -1, "visita": -1, "ultimo": self.p.dia})

    def quien(self, x):
        return tr("{n}, {p}").format(n=x["nombre"], p=x["parentesco"])

    # ------------------------------------------------------------------ llamar y visitar
    def llamar(self, x):
        p = self.p
        if self.miembro(x["id"]) is None:
            return tr("Esa persona ya no está disponible.")
        r = self.reg(x)
        if r["llamada"] == p.dia:
            return tr("Hoy ya has hablado con {n}.").format(n=x["nombre"])
        alivio = AA.preparar(p)
        r["llamada"] = r["ultimo"] = p.dia
        madre = rol_de(x) == "progenitor" and x.get("genero") == "m" and hasattr(p.sis, "fiestas_mas") and p.sis.fiestas_mas.es_hoy("dia_madre")
        r["carino"] = min(100, int(r["carino"]) + AJ.entero("llamada_carino") * (3 if madre else 1))
        p.son("movil", cat="interfaz", vol=0.5)
        AA.terminar(p, alivio)
        if madre:
            p.cambiar_animo(5)
            return AJ.frase("frases_madre")
        noticia = _AZAR.choice(AJ.lista("noticias")) if AJ.lista("noticias") else ""
        return AJ.frase("frases_llamada", n=x["nombre"], noticia=noticia)

    def visitar(self, x):
        p = self.p
        r = self.reg(x)
        if r["visita"] == p.dia:
            return tr("Hoy ya has estado con {n}.").format(n=x["nombre"])
        r["visita"] = r["ultimo"] = p.dia
        r["carino"] = min(100, int(r["carino"]) + AJ.entero("visita_carino"))
        p.cambiar_animo(AJ.entero("visita_animo"))
        alivio = AA.pasar(p, AJ.entero("visita_horas"))
        p.son("comer", cat="interfaz")
        AA.terminar(p, alivio)
        return AJ.frase("frases_visita", n=x["nombre"])

    def opciones_lugar(self, l):
        if l is None or not self.activo():
            return []
        return [Opcion(tr("Visitar a {q}").format(q=self.quien(x)), (lambda x=x: self.p.app.decir(self.visitar(x), True)),
                       ayuda=x.get("desc", "")) for x in self.miembros() if x.get("lugar") == l.id]

    def opciones_movil(self, Opcion_):
        if not self.miembros():
            return []
        return [Opcion_(tr("Tu familia"), self.menu,
            ayuda=tr("Llama o visita a tu familia. Si no dejas hijos adultos, con muerte permanente y la opción de preguntar, podrás continuar como un hermano adulto que conozcas."))]

    def menu(self):
        p, st = self.p, self.st()

        def llamar(x):
            def f():
                p.app.decir(self.llamar(x), True)
                m.refrescar(False)
            return f

        def favor(dar):
            def f():
                x = next((y for y in self.miembros() if y["id"] == st.favor.get("id")), None)
                n = int(st.favor.get("euros", 0))
                st.favor = {}
                if x is None:
                    return
                r = self.reg(x)
                alivio = AA.preparar(p)
                if dar and p.pagar(n):
                    r["carino"] = min(100, int(r["carino"]) + 10)
                    AA.terminar(p, alivio, n > 0)
                    p.app.decir(tr("Le mandas {e} a {n}. Te lo agradece de corazón.").format(e=euros(n), n=x["nombre"]), True)
                else:
                    r["carino"] = max(0, int(r["carino"]) - 5)
                    p.app.decir(tr("Le dices a {n} que ahora no puedes.").format(n=x["nombre"]), True)
                m.refrescar(False)
            return f

        def ops():
            lista = []
            if st.favor:
                x = next((y for y in self.miembros() if y["id"] == st.favor.get("id")), None)
                if x is not None:
                    lista.append(Opcion(tr("Ayudar a {n} con {e}").format(n=x["nombre"], e=euros(int(st.favor.get("euros", 0)))), favor(True), ayuda=tr("Te lo agradece.")))
                    lista.append(Opcion(tr("Decirle que ahora no puedes"), favor(False), ayuda=tr("Lo entiende, pero le duele.")))
            for x in self.miembros():
                r = self.reg(x)
                como = tr("muy unidos") if r["carino"] >= 75 else tr("bien") if r["carino"] >= 45 else tr("algo distanciados")
                ayuda = x.get("desc", "")
                if x.get("vive_con") and not self.es_adulto(x):
                    ayuda = tr("Vive con {q}.").format(q=x["vive_con"])
                elif x.get("hijo") and self.es_adulto(x):
                    ayuda = tr("Ya es mayor de edad y hace su vida.")
                lista.append(Opcion(tr("Llamar a {q}. Estáis {c}").format(q=self.quien(x), c=como), llamar(x), ayuda=ayuda))
            lista.append(Opcion(tr("Volver"), lambda: p.app.cerrar(m)))
            return lista
        m = Menu(p.app, tr("Tu familia"), ops)
        p.app.abrir(m)

    # ------------------------------------------------------------------ cada día
    def _al_dia(self, dia, azar=_AZAR):
        p, st = self.p, self.st()
        if epocas.actual(p) is None:
            self._mayores_a_cargo()
        gente = self.miembros()
        if not gente:
            return
        malo = bool(p.j.estrellas) or (p.hon_antecedentes() if hasattr(p, "hon_antecedentes") else False)
        if malo and int(st.preocupada) < dia - 7:
            st.preocupada = dia
            x = next((y for y in gente if rol_de(y) == "progenitor" and y.get("genero") == "m"), gente[0])
            self.reg(x)["carino"] = max(0, int(self.reg(x)["carino"]) - AJ.entero("preocupa_carino"))
            p.son("movil", cat="interfaz", vol=0.5)
            p.decir(AJ.frase("frases_preocupa", n=x["nombre"]))
            return
        if not st.favor and azar.random() * 100 < AJ("favor_pct"):
            x = azar.choice(gente)
            st.favor = {"id": x["id"], "euros": azar.randint(*sorted((AJ.entero("favor_min"), AJ.entero("favor_max"))))}
            p.son("movil", cat="interfaz", vol=0.5)
            p.decir(AJ.frase("frases_favor", n=x["nombre"], euros=euros(st.favor["euros"])))
            return
        for x in gente:
            r = self.reg(x)
            if dia - int(r["ultimo"]) == AJ.entero("olvido_dias"):
                r["carino"] = max(0, int(r["carino"]) - AJ.entero("olvido_carino"))
                p.decir(AJ.frase("frases_olvido", n=self.quien(x)))
                break

    def para_la_cena(self):
        """fiestas_mas.cena: los de la familia con quien estás bien vienen a la cena de Nochebuena."""
        return [x["nombre"] for x in self.miembros() if int(self.reg(x)["carino"]) >= 60]


def opciones(si_no):
    return [si_no("familia_prota", tr("Tu familia"),
                  tr("Con sí, que es lo de serie, tu protagonista tiene madre, hermanos o primos en los pueblos de alrededor: les llamas desde el móvil, en Tu familia, "
                     "les visitas donde están, te cuentan sus cosas, te piden algún favor y se preocupan si andas en líos. En Navidad vienen a la cena. Con no, no salen."))]
