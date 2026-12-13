"""Las sustancias que quitan la voluntad un rato (foro, mensaje 1152): con el contenido para adultos.

Una sustancia de los datos (adultos.json) puede llevar «voluntad»: {"fase", "segundos", "acciones"}. Al llegar a esa
fase de su efecto (subida, pico o bajada), durante unos segundos tu cuerpo va solo: vaga, corre, se para, se ríe, se
tumba y, con la opción completa, grita o golpea a quien tenga al lado, con las mismas consecuencias de siempre (delitos y
testigos). La que viene de serie es la Niebla, inventada para el juego, con el arquetipo «anulador» (sustancias.json).

Cómo va: en cada vuelta del reloj de la partida («tiempo», antes de que la partida lea las teclas para caminar) se vacían
las teclas que tienes pulsadas y se ponen las que manda el cuerpo; las acciones de una vez se hacen con una tecla falsa,
como si la pulsaras tú. Mientras dura, App.evento_tecla pregunta a bloquea(): pasan Escape (la pausa, que para el
trance), F1 (qué pasa y cuánto queda), la H y la T, y el historial; las demás, error y «tu cuerpo no te obedece». Nunca
conduce por ti ni actúa en un menú o en una misión: empieza solo a pie, sin misión ni trabajo, en la calle y en tierra.
Se corta si tu salud baja mucho. Nada sexual, y nadie te droga: solo lo que tomas tú.

Subsistema p.sis.voluntad, sin Estado: la toma que ya ha hecho lo suyo lleva la marca «voluntad_hecha». Los números y las
frases están en data/datos/suenos_noche.json (ajuste_voluntad) y en el editor. Solo sin conexión.
"""
import random

import pygame

from . import registro, espiritu_estado as espiritu, risa_personaje
from .ajustes import Ajustes
from .i18n import tr
from .subsistemas import Subsistema, registrar

AJ = Ajustes("ajuste_voluntad", {"max_segundos": 45, "salud_corta": 30, "accion_min": 3, "accion_max": 7, "aviso_cada": 3, "radio_golpe": 2.5,
                                 "desorienta_pct": 50}, {
    "frases_pierde": [tr("Ya no mandas en tu cuerpo. Se mueve solo y tú vas dentro, mirando.")],
    "frases_vuelve": [tr("Vuelves en ti, de golpe, con la boca seca.")],
    "frases_no_obedece": [tr("Tu cuerpo no te obedece.")],
    "frases_desorienta": [tr("No sabes bien hacia dónde miras.")],
    "frases_vagar": [tr("Tus piernas echan a andar solas.")],
    "frases_correr": [tr("De pronto echas a correr, sin saber por qué.")],
    "frases_quieto": [tr("Te quedas quiet[o|a], mirando a la nada.")],
    "frases_reir": [tr("Te entra una risa que no puedes parar.")],
    "frases_tumbarse": [tr("Te dejas caer al suelo y te quedas ahí.")],
    "frases_gritar": [tr("Gritas a pleno pulmón, a nadie en concreto.")],
    "frases_atacar": [tr("Tu brazo se lanza contra quien tienes al lado.")],
}, cero=("desorienta_pct",))

SUAVES = ("vagar", "correr", "quieto", "reir", "tumbarse")
COMPLETAS = SUAVES + ("gritar", "atacar")
LIBRES = (pygame.K_ESCAPE, pygame.K_F1, pygame.K_h, pygame.K_t, pygame.K_PAGEUP, pygame.K_PAGEDOWN, pygame.K_F12)
NOMBRES = {"vagar": tr("vagaste sin rumbo"), "correr": tr("corriste"), "quieto": tr("te quedaste parad[o|a]"), "reir": tr("te reíste sin motivo"),
           "tumbarse": tr("te tumbaste en el suelo"), "gritar": tr("gritaste"), "atacar": tr("golpeaste a alguien")}


class _Tecla:
    """Una pulsación falsa, como las de App.inyectar: la acción la hace la partida como si la tecla fuera tuya."""
    def __init__(self, key):
        self.key, self.mod, self.unicode = key, 0, ""


def activo(p):
    return (not espiritu.en_espiritu(p) and p.cfg["drogas_voluntad"] != "no" and bool(p.cfg["adultos"]) and not getattr(p, "en_servidor", False) and not p.online_activo())


def acciones_permitidas(p, ficha):
    """Las acciones que puede hacer tu cuerpo: las de la sustancia, recortadas a las de la opción."""
    tope = COMPLETAS if p.cfg["drogas_voluntad"] == "completa" else SUAVES
    pedidas = [a for a in (ficha.get("acciones") or []) if a in tope]
    return pedidas or [a for a in SUAVES]


@registrar
class Voluntad(Subsistema):
    nombre = "voluntad"

    def __init__(self, p):
        super().__init__(p)
        self.trance = None          # {"id", "nombre", "queda", "accion", "t_accion", "hechas", "acciones", "canal"}
        self.t_aviso = -99.0

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)
        eventos.escuchar("espiritu_entrando", self._al_espiritu)

    def _al_espiritu(self, motivo):
        self.terminar()

    def puede(self):
        """Solo a pie, sin nada entre manos, en la calle y en tierra, sin un menú encima."""
        p = self.p
        return (p.j.veh is None and not p.mision and not p.trabajo and not p.caida and not p.nadando and not p.pesca
                and p.mundo.tipo not in ("recinto", "mar") and not p.jus_preso() and bool(p.app.pila) and p.app.pila[-1] is p)

    def _al_tiempo(self, minutos, dt):
        if self.trance is not None:
            self._paso(dt)
            return
        if not activo(self.p) or not self.puede():
            return
        for e in self.j.efectos:
            if e.get("bajon") or e.get("voluntad_hecha"):
                continue
            s = self.p.sustancia(e.get("id"))
            v = (s or {}).get("voluntad")
            if isinstance(v, dict) and e.get("fase", "subida") == (v.get("fase") or "pico"):
                e["voluntad_hecha"] = True
                self.empezar(s, v)
                return

    def empezar(self, s, v, rng=random):
        p = self.p
        if espiritu.en_espiritu(p):
            return
        try:
            segundos = float(v.get("segundos", 40))
        except (TypeError, ValueError):
            segundos = 40.0
        self.trance = {"id": s.get("id"), "nombre": s.get("nombre", ""), "queda": max(3.0, min(segundos, AJ("max_segundos"))), "accion": "",
                       "t_accion": 0.0, "hechas": [], "acciones": acciones_permitidas(p, v), "canal": None}
        if "voluntad_pierde" in p.mez.sonidos:
            p.app.mez.sonar("voluntad_pierde", cat="interfaz", vol=0.9)
        if "amb_sin_voluntad" in p.mez.sonidos:
            self.trance["canal"] = p.app.mez.sonar("amb_sin_voluntad", cat="interfaz", vol=0.3, bucle=True)
        p.app.teclas.clear()
        p.decir(AJ.frase("frases_pierde") + " " + tr("Dura unos {n} segundos. F1 dice cuánto queda.").format(n=int(self.trance["queda"])), True)
        registro.info("voluntad", "Empieza el trance", sustancia=s.get("id"), segundos=self.trance["queda"])
        self._nueva_accion(rng)

    def _nueva_accion(self, rng=random):
        tr_ = self.trance
        p = self.p
        a = rng.choice(tr_["acciones"])
        tr_["accion"], tr_["t_accion"] = a, rng.uniform(AJ("accion_min"), AJ("accion_max"))
        if a not in tr_["hechas"]:
            tr_["hechas"].append(a)
        p.j.agachado = a == "tumbarse"
        if a in ("vagar", "correr"):
            p.j.rumbo = (p.j.rumbo + rng.choice((-90, -45, 0, 45, 90))) % 360
        elif a == "reir" and "risa" in p.mez.sonidos:
            risa_personaje.efecto(p, lambda: p.son("risa", vol=0.8))
        elif a == "gritar":
            p.son("grito", vol=0.9)
        elif a == "atacar":
            x, y = p.pos()
            cerca = [q for q in p.personas if not q.muerto and q.tipo == "civil" and q.dist(x, y) <= AJ("radio_golpe")]
            if cerca:
                q = min(cerca, key=lambda q: q.dist(x, y))
                p.objetivo = q
                p.tecla(_Tecla(pygame.K_SPACE))               # como si pulsaras tú: el delito y los testigos, los de siempre
            else:
                a = tr_["accion"] = "vagar"
        p.decir(AJ.frase("frases_" + a), True)

    def _teclas(self):
        """Las teclas que manda el cuerpo para la acción de ahora."""
        a = self.trance["accion"]
        if a == "vagar":
            return {pygame.K_UP}
        if a == "correr":
            return {pygame.K_UP, pygame.K_LSHIFT}
        return set()

    def _paso(self, dt, rng=random):
        p, tr_ = self.p, self.trance
        tr_["queda"] -= dt
        if tr_["queda"] <= 0 or p.j.salud < AJ("salud_corta") or not activo(p) or p.j.veh is not None or p.mision:
            self.terminar()
            return
        tr_["t_accion"] -= dt
        if tr_["t_accion"] <= 0:
            self._nueva_accion(rng)
        if p.app.pila and p.app.pila[-1] is p:
            p.app.teclas.clear()
            p.app.teclas.update(self._teclas())

    def terminar(self):
        p, tr_ = self.p, self.trance
        if tr_ is None:
            return
        self.trance = None
        if tr_["canal"] is not None:
            tr_["canal"].parar()
        p.app.teclas.clear()
        p.j.agachado = False
        if "voluntad_vuelve" in p.mez.sonidos:
            p.app.mez.sonar("voluntad_vuelve", cat="interfaz", vol=0.9)
        hechas = [NOMBRES[a] for a in tr_["hechas"] if a in NOMBRES]
        resumen = tr("Mientras no mandabas: {lista}.").format(lista=", ".join(hechas)) if hechas else ""
        p.decir((AJ.frase("frases_vuelve") + " " + resumen).strip(), True)
        registro.info("voluntad", "Acaba el trance")

    def estado_txt(self):
        tr_ = self.trance
        return tr("No mandas en tu cuerpo: {nombre}. Quedan unos {n} segundos. Escape pone el juego en pausa.").format(
            nombre=tr_["nombre"], n=max(1, int(tr_["queda"])))

    def bloquea(self, ev, rng=random):
        """App.evento_tecla, con la partida delante: True si la tecla no hace nada porque tu cuerpo no te obedece."""
        p = self.p
        if espiritu.en_espiritu(p):
            self.terminar()
            return False
        if self.trance is None or not p.app.pila or p.app.pila[-1] is not p:
            return False
        k = ev.key
        if k == pygame.K_F1:
            p.decir(self.estado_txt(), True)
            return True
        if k == pygame.K_c and rng.uniform(0, 100) < AJ("desorienta_pct"):
            p.decir(AJ.frase("frases_desorienta"), True)
            return True
        if k in LIBRES or k == pygame.K_c:
            return False
        if p.t - self.t_aviso >= AJ("aviso_cada"):
            self.t_aviso = p.t
            p.app.son("error")
            p.decir(AJ.frase("frases_no_obedece"), True)
        return True


def opciones(lista_p, D):
    """La opción, en Contenido para adultos (menus_opciones.py)."""
    return [lista_p("drogas_voluntad", tr("Sustancias que te quitan la voluntad"),
                    {"suave": tr("sí, tu cuerpo va solo un rato"), "completa": tr("sí, y puede hacer cosas que tienen consecuencias"), "no": tr("no")},
                    tr("Con el contenido para adultos. Hay sustancias, como la Niebla, que en lo más fuerte de su efecto te quitan la voluntad unos segundos: tu cuerpo va solo, "
                       "y tú lo oyes todo pero no mandas. Con sí, tu cuerpo va solo, que es lo de serie, vaga, corre, se para, se ríe o se tumba. Con sí, y puede hacer cosas, "
                       "además grita o golpea a quien tenga al lado, con las consecuencias de siempre. Con no, ninguna sustancia te quita la voluntad. Mientras dura, F1 dice "
                       "cuánto queda y Escape pone el juego en pausa. Solo empieza a pie y sin misión: nunca conduce por ti. Cámbialo con las flechas izquierda y derecha."),
                    depende=D("adultos", cuando=lambda c: c["adultos"]))]
