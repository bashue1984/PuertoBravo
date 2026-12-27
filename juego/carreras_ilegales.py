"""Carreras callejeras ilegales (1.8.3). Dos opciones (Opciones, Golpes, oficios y encargos): «Carreras ilegales» (cuántas
noches hay: normal, lo de serie; muchas; pocas; nunca) y «Riesgo de las carreras ilegales» (cuánto aparece la policía:
normal, lo de serie; mucho; poco).

Algunas noches te llega un mensaje: hay carrera, en tal sitio, a partir de las diez. Y en ciertos sitios (los talleres,
de serie) siempre hay alguien con ganas de un pique por la noche. Llegas con tu coche o tu moto y, al pararte cerca, te
preguntan si corres y cuánto apuestas. Los rivales tienen nombre, apodo y coche, hombres y mujeres. La carrera son unos
puntos por la ciudad que te marca el GPS (el piloto automático también sirve, como en las carreras de siempre); en cada
punto te dicen cómo vas. Al acabar, se compara tu tiempo con el de los rivales: si ganas, te llevas el bote y fama. En
cada tramo puede aparecer la policía: suena la sirena y te busca. Si te bajas del vehículo o te alejas mucho, abandonas.
En un servidor en línea no hay carreras ilegales.

Los números y las frases (sección carreras_ilegales) y los pilotos (pilotos_ilegales) están en data/datos/golpes_oficios.json.
"""
import math
import random

from . import contenido
from .i18n import tr
from .ajustes import Ajustes, quien_es
from . import golpes_comun as C

AJ = Ajustes("carreras_ilegales", {
    "prob": 45, "muchas": 1.8, "pocas": 0.4, "desde": 22, "hasta": 4, "aviso": 20, "radio_salida": 25, "puntos": 4, "tramo_min": 180,
    "tramo_max": 650, "radio_punto": 16, "apuesta_min": 100, "apuesta_max": 600, "rivales_min": 1, "rivales_max": 3, "policia_pct": 15,
    "mucha": 2.0, "poca": 0.4, "busqueda": 1, "fama": 3, "sin_coche_seg": 12, "rechazo_min": 20,
}, {
    "tipos_siempre": ["taller"],
    "lugares_quedada": [],
    "frases_mensaje": [tr("Mensaje sin firma: «Esta noche hay carrera en {lugar}, a partir de las {hora}. Trae algo que corra.»"),
                       tr("Te escriben desde un número que no conoces: «{lugar}, esta noche desde las {hora}. Se apuesta fuerte.»")],
    "frases_propuesta": [tr("Hay motores rugiendo y gente alrededor. {rivales} te miran: «¿Corres? El bote es de {euros} euros cada uno.»")],
    "frases_salida": [tr("Alguien levanta los brazos en medio de la calle. Tres, dos, uno... ¡ya!")],
    "frases_punto": [tr("Punto {n} de {de}. Vas {puesto}.")],
    "frases_policia": [tr("¡Sirenas! Una patrulla se ha unido a la fiesta.")],
    "frases_gana": [tr("¡Llegas primer[o|a]! Te llevas el bote: {euros} euros. {rival} escupe al suelo: «La próxima es mía»."),
                    tr("¡Ganas! La gente grita tu nombre y {rival} te da la mano de mala gana. Bote: {euros} euros.")],
    "frases_pierde": [tr("Llegas {puesto}. {rival} se lleva el bote y te guiña un ojo."),
                      tr("{rival} cruza la meta antes que tú. Llegas {puesto}; el dinero se queda en otro bolsillo.")],
    "frases_abandona": [tr("Abandonas la carrera. Tu apuesta se queda en el bote.")],
    "frases_no": [tr("Dices que esta noche no. Alguien se ríe; otra vez será.")],
}, cero=("policia_pct", "busqueda", "fama", "rechazo_min"))

# {"id", "nombre", "genero", "apodo", "coche", "velocidad" (metros por segundo de media), "dice" (al ganarte)}
PILOTOS_SERIE = [
    {"id": "rayo", "nombre": tr("Toni"), "genero": "h", "apodo": tr("el Rayo"), "coche": tr("un deportivo amarillo con el escape trucado"), "velocidad": 22},
    {"id": "nieves", "nombre": tr("Nieves"), "genero": "m", "apodo": tr("la Bala"), "coche": tr("un compacto bajado que suena como un avispero"), "velocidad": 23},
]
PILOTOS = [dict(x) for x in PILOTOS_SERIE]
PUESTOS = [tr("primer[o|a]"), tr("segund[o|a]"), tr("tercer[o|a]"), tr("cuart[o|a]"), tr("quint[o|a]")]


def configurar(d):
    v = [x for x in d.get("pilotos_ilegales", []) if isinstance(x, dict) and x.get("id") and x.get("nombre")]
    PILOTOS[:] = v or [dict(x) for x in PILOTOS_SERIE]


def activo(p):
    return p.cfg["carreras_ilegales"] != "nunca" and contenido.permite(p, "carreras_ilegales")


def puesto_txt(n):
    return quien_es(PUESTOS[max(0, min(len(PUESTOS) - 1, n - 1))])


def riesgo(p):
    return {"mucha": AJ("mucha"), "poca": AJ("poca")}.get(p.cfg["carreras_riesgo"], 1.0)


class CarrerasIlegales:
    """Mixin de Partida."""

    def ci(self):
        return C.estado(self, "carreras", convocada=None, actual=None, preguntado={}, ganadas=0, corridas=0)

    def ci_noche(self):
        return C.en_franja(self, AJ("desde"), AJ("hasta"))

    def dia_carreras_ilegales(self):
        """A medianoche: quizá hay convocatoria para la noche que empieza este día."""
        d = self.ci()
        d["convocada"] = None
        d["preguntado"] = {}
        if not activo(self):
            return
        prob = AJ("prob") * {"muchas": AJ("muchas"), "pocas": AJ("pocas")}.get(self.cfg["carreras_ilegales"], 1.0)
        if random.random() * 100 >= prob:
            return
        ls = C.lugares_de(self, [], AJ.lista("lugares_quedada")) or [l for l in self.lugares.values() if l.mapa == self.mundo.id and not getattr(l, "interior", False)
                                                                       and l.tipo in ("taller", "concesionario", "monumento", "negocio", "comida")]
        if not ls:
            return
        d["convocada"] = {"lugar": random.choice(ls).id, "dia": self.dia, "avisado": False}

    def ci_sitio_valido(self, l):
        d = self.ci()
        cv = d.get("convocada")
        return (cv and cv["lugar"] == l.id) or l.tipo in AJ.lista("tipos_siempre")

    def actualizar_carreras_ilegales(self, dt):
        d = self.ci()
        a = d.get("actual")
        if a:
            return self._ci_correr(a, dt)
        if not activo(self):
            return
        cv = d.get("convocada")
        h = C.hora(self)
        if cv and not cv["avisado"] and cv["dia"] == self.dia and h >= AJ("aviso"):
            cv["avisado"] = True
            l = self.lug(cv["lugar"])
            if l is not None:
                self.son("red_notificacion", cat="interfaz", vol=0.7)
                self.decir(AJ.frase("frases_mensaje", lugar=l.nombre, hora=f"{AJ.entero('desde')}:00"))
        if not self.j.veh or self.mision or self.trabajo or not self.ci_noche() or self.app.pila and self.app.pila[-1] is not self:
            return
        if abs(getattr(self.j.veh, "vel", 0.0)) > 2.0:
            return
        x, y = self.pos()
        for l in self.lugares.values():
            if l.mapa != self.mundo.id or not self.ci_sitio_valido(l) or C.ahora(self) < d["preguntado"].get(l.id, -9999):
                continue
            if not self._cerca_lugar(l, x, y, AJ("radio_salida")):   # si la quedada está lejos de la calle, vale pararse en la calzada de enfrente
                continue
            d["preguntado"][l.id] = C.ahora(self) + AJ("rechazo_min")
            return self.ci_proponer(l)

    def ci_proponer(self, l):
        from .menus import Menu, Opcion
        app = self.app
        if not PILOTOS:
            return
        rng = random.Random()
        n = rng.randint(max(1, AJ.entero("rivales_min")), max(1, AJ.entero("rivales_min"), AJ.entero("rivales_max")))
        rivales = rng.sample(PILOTOS, min(n, len(PILOTOS)))
        apuesta = int(round(rng.uniform(*sorted((AJ("apuesta_min"), AJ("apuesta_max")))) / 10.0) * 10)
        nombres = C.lista_txt([f"{r['nombre']}, {r.get('apodo', '')}" for r in rivales])

        def correr():
            app.cerrar(m)
            if not self.pagar(apuesta):
                return
            self.ci_empezar(l, rivales, apuesta)

        def no():
            app.cerrar(m)
            self.decir(AJ.frase("frases_no"))
        app.son("motor_deportivo", vol=0.6)
        detalle = " ".join(C.huecos(tr("{n} lleva {coche}."), r, n=r["nombre"], coche=r.get("coche", "")) for r in rivales)
        m = Menu(app, AJ.frase("frases_propuesta", rivales=nombres, euros=apuesta), [
            Opcion(tr("Correr: apuestas {e}").format(e=C.euros(apuesta)), correr, callado=True,
                   ayuda=detalle + " " + tr("Unos puntos por la ciudad con el GPS. Si ganas, el bote entero; la policía puede aparecer.")),
            Opcion(tr("Esta noche no"), no, callado=True, ayuda=tr("Rechazas la carrera y no apuestas nada."))])
        app.abrir(m)

    def ci_empezar(self, l, rivales, apuesta):
        d = self.ci()
        pts, ant = [], (l.x, l.y)
        candidatos = [x for x in self.lugares.values() if x.mapa == self.mundo.id and not getattr(x, "interior", False) and x.id != l.id]
        for _ in range(max(1, AJ.entero("puntos"))):
            ok = [x for x in candidatos if AJ("tramo_min") <= math.hypot(x.x - ant[0], x.y - ant[1]) <= AJ("tramo_max") and (x.x, x.y) not in pts]
            if not ok:
                break
            sig = random.choice(ok)
            pts.append((sig.x, sig.y, sig.nombre))
            ant = (sig.x, sig.y)
        if not pts:
            self.dar_dinero(apuesta)
            return self.decir(tr("No hay por dónde correr aquí. Te devuelven la apuesta."), True)
        tramos, ant = [], (l.x, l.y)
        for x, y, _n in pts:
            tramos.append(math.hypot(x - ant[0], y - ant[1]) * 1.35)          # las calles no van en línea recta
            ant = (x, y)
        tiempos = {r["id"]: [t / max(5.0, C.num(r.get("velocidad"), 20)) * random.uniform(0.9, 1.12) for t in tramos] for r in rivales}
        d["actual"] = {"pts": pts, "idx": 0, "t": 0.0, "marcas": [], "rivales": rivales, "tiempos": tiempos, "apuesta": apuesta, "sin_coche": 0.0, "lugar": l.id}
        d["corridas"] += 1
        self.son("go_salida_carrera", cat="interfaz", vol=0.9)
        self.decir(AJ.frase("frases_salida"), True)
        self._ci_punto(d["actual"])

    def _ci_punto(self, a):
        x, y, nombre = a["pts"][a["idx"]]
        g = self.fijar_gps(x, y, tr("Carrera ilegal, punto {n} de {de}: {l}").format(n=a["idx"] + 1, de=len(a["pts"]), l=nombre), auto=True, radio=AJ("radio_punto"), callar=True)
        if g is not None and a["idx"] < len(a["pts"]) - 1:
            g["de_paso"] = True

    def _ci_en_punto(self, a):
        """¿Has pasado por el punto que toca? Si el sitio queda lejos de la calle (una playa, el cementerio), vale la calzada
        de enfrente, que es adonde te llevan el GPS y su piloto: un coche no puede acercarse más."""
        x, y = self.pos()
        px, py, _n = a["pts"][a["idx"]]
        if math.hypot(px - x, py - y) <= AJ("radio_punto"):
            return True
        if self.gps is not None and tuple(self.gps["dest"]) == (px, py) and self._llegado_a(self.gps):
            return True                                          # el piloto ya se da por llegado
        if self.j.veh is None or self.mundo.tipo == "mar":
            return False
        cx, cy, _ = self.mundo.plaza_en(px, py)
        return math.hypot(cx - x, cy - y) <= AJ("radio_punto")

    def _ci_puesto(self, a):
        """Tu puesto ahora: cuántos rivales han pasado ya por este punto antes que tú."""
        k = a["idx"]
        delante = sum(1 for r in a["rivales"] if sum(a["tiempos"][r["id"]][:k + 1]) < a["t"])
        return delante + 1

    def _ci_correr(self, a, dt):
        from . import accesibilidad
        a["t"] += accesibilidad.reloj(self, dt)
        if not self.j.veh:
            a["sin_coche"] += dt
            if a["sin_coche"] > AJ("sin_coche_seg"):
                return self.ci_abandonar()
        else:
            a["sin_coche"] = 0.0
        if not self._ci_en_punto(a):
            return
        puesto = self._ci_puesto(a)
        a["marcas"].append(a["t"])
        a["idx"] += 1
        self.son("go_pista", cat="interfaz", vol=0.6)
        if a["idx"] >= len(a["pts"]):
            return self._ci_meta(a, puesto)
        self.decir(quien_es(AJ.frase("frases_punto", n=a["idx"], de=len(a["pts"]), puesto=puesto_txt(puesto))))
        if random.random() * 100 < AJ("policia_pct") * riesgo(self) * self.sis.palmares.factor_policia(self.j.veh):      # un coche robado conocido por sus piques
            self.son("sirena", vol=0.8)
            self.decir(AJ.frase("frases_policia"))
            if AJ.entero("busqueda"):
                self.poner_busqueda(max(self.j.estrellas, AJ.entero("busqueda")))
        self._ci_punto(a)

    def _ci_meta(self, a, puesto):
        d = self.ci()
        d["actual"] = None
        self.cancelar_gps()
        mejor = min(a["rivales"], key=lambda r: sum(a["tiempos"][r["id"]]))
        bote = a["apuesta"] * (len(a["rivales"]) + 1)
        if puesto == 1:
            d["ganadas"] += 1
            self.dar_dinero(bote)
            if AJ("fama"):
                self.cambiar_reputacion(AJ("fama"))
            self.son("mision_ok", cat="interfaz")
            self.j.stats["carreras_ilegales_ganadas"] = self.j.stats.get("carreras_ilegales_ganadas", 0) + 1
            suma = self.sis.palmares.ganada("ilegales", a.get("lugar") or "calle")      # uno más en el palmarés del coche (palmares.py)
            return self.decir(quien_es(C.huecos(AJ.frase("frases_gana", euros=bote, rival=mejor["nombre"]), mejor)) + suma, True)
        self.app.son("error")
        self.decir(quien_es(C.huecos(AJ.frase("frases_pierde", puesto=puesto_txt(puesto), rival=mejor["nombre"]), mejor)), True)

    def ci_abandonar(self):
        d = self.ci()
        if not d.get("actual"):
            return
        d["actual"] = None
        self.cancelar_gps()
        self.decir(AJ.frase("frases_abandona"), True)


def opciones_movil(p, Opcion):
    if not activo(p):
        return []
    d = p.ci()
    if d.get("actual"):
        return [Opcion(tr("Carrera ilegal: abandonar"), lambda: p.ci_abandonar(), ayuda=tr("Abandonas la carrera ilegal que tienes en marcha."))]
    cv = d.get("convocada")
    l = p.lug(cv["lugar"]) if cv and cv.get("avisado") else None
    if l is None:
        return [Opcion(tr("Carreras ilegales: esta noche no te han avisado de ninguna"),
                       ayuda=tr("Algunas noches llega un mensaje con el sitio. En los talleres, de noche, siempre hay alguien con ganas de un pique: párate cerca con tu vehículo."))]
    return [Opcion(tr("Carrera ilegal esta noche en {l}, desde las {h}:00: marcar en el GPS").format(l=l.nombre, h=AJ.entero("desde")), lambda: p.gps_a_lugar(l),
                   ayuda=tr("Llega con tu coche o tu moto y párate cerca: te preguntarán si corres."))]
