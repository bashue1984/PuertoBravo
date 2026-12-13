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

from . import contenido, ciclo_vida, epocas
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


def _f(**kw):
    return kw


# Las familias de serie: por protagonista, cada uno con su sitio (donde está de día).
FAMILIA_SERIE = [
    _f(personaje="dani", id="madre", nombre="Carmen", parentesco=tr("tu madre"), genero="m", lugar="vs_cooperativa",
       desc=tr("Trabaja en la cooperativa de Villaseca desde que se fue de la ciudad. Fuerte, cariñosa y con mucho genio.")),
    _f(personaje="dani", id="hermano", nombre="Nico", parentesco=tr("tu hermano pequeño"), genero="h", lugar="sl_universidad",
       desc=tr("Estudia en la universidad de San Lucero. El listo de la familia, y lo sabe.")),
    _f(personaje="dani", id="prima", nombre="Lola", parentesco=tr("tu prima"), genero="m", lugar="mf_meson",
       desc=tr("Lleva el mesón de Monteferro. Siempre tiene un plato caliente para ti.")),
    _f(personaje="alex", id="madre", nombre="Rosa", parentesco=tr("tu madre"), genero="m", lugar="vs_tienda", desc=tr("Tiene la tienda de Villaseca. Nunca le gustaron las carreras.")),
    _f(personaje="alex", id="hermana", nombre="Irene", parentesco=tr("tu hermana"), genero="m", lugar="sl_mercado", desc=tr("Vende fruta en el mercado de San Lucero.")),
    _f(personaje="sam", id="padre", nombre="Julián", parentesco=tr("tu padre"), genero="h", lugar="cb_taberna", desc=tr("Pescador retirado en Cala Brava. De pocas palabras.")),
    _f(personaje="sam", id="primo", nombre="Toni", parentesco=tr("tu primo"), genero="h", lugar="mf_taberna", desc=tr("Minero en Monteferro. Cuenta chistes malísimos.")),
    _f(personaje="cris", id="madre", nombre="Pilar", parentesco=tr("tu madre"), genero="m", lugar="ff_meson", desc=tr("Lleva el mesón de Fuentefría con mano de hierro.")),
    _f(personaje="cris", id="hermano", nombre="Rubén", parentesco=tr("tu hermano"), genero="h", lugar="sl_bocateria", desc=tr("Trabaja en la bocatería de San Lucero mientras termina sus estudios.")),
]
_DATOS = {"familia": [dict(x) for x in FAMILIA_SERIE]}
_AZAR = random.Random()                                         # sus tiradas no tocan el azar del resto del juego


def configurar(d):
    v = [x for x in d.get("familia_protagonista", []) if isinstance(x, dict) and x.get("id") and x.get("personaje")]
    _DATOS["familia"] = v or [dict(x) for x in FAMILIA_SERIE]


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
        if not self.activo():
            return []
        pj = getattr(self.p.j, "personaje", "dani")
        if epocas.actual(self.p) is not None:
            return []
        e = ciclo_vida.estado(self.p)
        padres = [e["familia"].get(k, {}) for k in e["jugador"].get("padres", [])]
        parentescos = {r.get("parentesco") for r in padres}
        return [x for x in _DATOS["familia"] if x.get("personaje") == pj
                and not (x.get("id") in ("madre", "padre") and x["id"] in parentescos)]

    def reg(self, x):
        return self.st().gente.setdefault(x["id"], {"carino": 60, "llamada": -1, "visita": -1, "ultimo": self.p.dia})

    def quien(self, x):
        return tr("{n}, {p}").format(n=x["nombre"], p=x["parentesco"])

    # ------------------------------------------------------------------ llamar y visitar
    def llamar(self, x):
        p = self.p
        r = self.reg(x)
        if r["llamada"] == p.dia:
            return tr("Hoy ya has hablado con {n}.").format(n=x["nombre"])
        alivio = AA.preparar(p)
        r["llamada"] = r["ultimo"] = p.dia
        madre = x["id"] == "madre" and hasattr(p.sis, "fiestas_mas") and p.sis.fiestas_mas.es_hoy("dia_madre")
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
        return [Opcion_(tr("Tu familia"), self.menu, ayuda=tr("Tu madre, tus hermanos o tus primos: llamarles, saber cómo están y lo que te piden."))]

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
                lista.append(Opcion(tr("Llamar a {q}. Estáis {c}").format(q=self.quien(x), c=como), llamar(x), ayuda=x.get("desc", "")))
            lista.append(Opcion(tr("Volver"), lambda: p.app.cerrar(m)))
            return lista
        m = Menu(p.app, tr("Tu familia"), ops)
        p.app.abrir(m)

    # ------------------------------------------------------------------ cada día
    def _al_dia(self, dia, azar=_AZAR):
        p, st = self.p, self.st()
        gente = self.miembros()
        if not gente:
            return
        malo = bool(p.j.estrellas) or (p.hon_antecedentes() if hasattr(p, "hon_antecedentes") else False)
        if malo and int(st.preocupada) < dia - 7:
            st.preocupada = dia
            x = next((y for y in gente if y["id"] == "madre"), gente[0])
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
