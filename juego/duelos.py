"""Duelos a navaja por oído (1.8.3). Opción «Duelos a navaja» (Opciones, Golpes, oficios y encargos): normal (lo de
serie), fácil (más margen para reaccionar), difícil (menos) o no (no hay duelos).

El rival anuncia cada ataque con un roce de acero a la izquierda, a la derecha o por arriba (más agudo y en el centro), y tú
esquivas o paras con la flecha de ese lado (arriba para el de arriba), o la cruceta del mando. Si aciertas, el acero choca y
le dejas un hueco: suena un tono suave por el lado por el que se ha descubierto y, si pulsas esa flecha a tiempo, le
alcanzas. Gana quien antes deja al otro sin aguante. La velocidad del juego (Opciones, Combate y dificultad) hace el duelo más
lento y el tiempo de más alarga el margen; con «Los minijuegos de reflejos se resuelven solos», el duelo se resuelve solo
con un resultado medio. Escape es rendirse.

Se juega en ciertos bares y tabernas, donde alguien te reta con una apuesta (una vez al día en cada uno); en el móvil, para
ajustar cuentas a navaja con un rival que te la tiene jurada (rivales.py); y en la cárcel, cuando alguien te provoca en el
patio. Igual para protagonistas hombres y mujeres, y los rivales son de los dos sexos. En un servidor en línea no hay duelos.

Los números y las frases (sección duelos_navaja) y los rivales de los bares (rivales_navaja) están en
data/datos/golpes_oficios.json.
"""
import random

import pygame

from . import contenido
from .i18n import tr
from .ajustes import Ajustes
from . import golpes_comun as C

AJ = Ajustes("duelos_navaja", {
    "aguante": 3, "aguante_rival": 3, "ventana": 0.9, "facil": 1.5, "dificil": 0.7, "nivel_resta": 0.35, "espera_min": 1.0, "espera_max": 2.4,
    "hueco": 0.8, "apuesta_min": 30, "apuesta_max": 150, "fama": 1, "animo": 4, "dano_perder": 15, "resolver": 1,
}, {
    "tipos_reto": ["taberna", "bar"],
    "lugares_reto": [],
    "frases_reto": [tr("{n}, {apodo}, abre una navaja sobre la barra: «¿Te atreves? {euros} euros a que no me tocas».")],
    "frases_empieza": [tr("Os ponéis frente a frente. Escucha el acero: viene por la izquierda, por la derecha o por arriba.")],
    "frases_paras": [tr("¡Paras!"), tr("Acero contra acero."), tr("Lo esquivas por poco.")],
    "frases_te_corta": [tr("Te alcanza en el brazo."), tr("Un tajo te roza el costado."), tr("No llegas: te corta.")],
    "frases_aciertas": [tr("¡Le alcanzas!"), tr("Le tocas en el hombro."), tr("Entras por el hueco.")],
    "frases_fallas": [tr("Lo para."), tr("Se aparta a tiempo.")],
    "frases_ganas": [tr("{n} suelta la navaja y levanta las manos: has ganado."), tr("{n} retrocede sangrando y se rinde. El duelo es tuyo.")],
    "frases_pierdes": [tr("Caes de rodillas y {n} te pone el filo en el cuello. Has perdido."), tr("{n} te desarma de un golpe. Has perdido.")],
    "frases_rindes": [tr("Tiras la navaja al suelo: te rindes.")],
    "frases_resuelto": [tr("Peleas sin pensarlo mucho, a lo que salga.")],
}, cero=("apuesta_min", "apuesta_max", "fama", "animo", "dano_perder", "resolver", "nivel_resta"))

RIVALES_SERIE = [{"id": "tajo", "nombre": "Rufino", "genero": "h", "apodo": tr("el Tajo"), "nivel": 50},
                 {"id": "lija", "nombre": "Lidia", "genero": "m", "apodo": tr("la Lija"), "nivel": 55}]
RIVALES = [dict(x) for x in RIVALES_SERIE]
LADOS = {"I": (pygame.K_LEFT, -0.9, 1.0, tr("por la izquierda")), "D": (pygame.K_RIGHT, 0.9, 1.0, tr("por la derecha")),
         "A": (pygame.K_UP, 0.0, 1.35, tr("por arriba"))}


def configurar(d):
    v = [x for x in d.get("rivales_navaja", []) if isinstance(x, dict) and x.get("id") and x.get("nombre")]
    RIVALES[:] = v or [dict(x) for x in RIVALES_SERIE]


def activo(p):
    return p.cfg["duelos_navaja"] != "no" and contenido.permite(p, "duelos")


def grado(p):
    return {"facil": AJ("facil"), "dificil": AJ("dificil")}.get(p.cfg["duelos_navaja"], 1.0)


def empezar(p, rival, al_acabar, rng=None, apuesta=False):
    """Un duelo contra rival ({"nombre", "genero", "nivel"}); al_acabar(gana). Con los reflejos que se resuelven solos, al momento
    (nunca si hay dinero apostado, como en el resto de minijuegos)."""
    from . import accesibilidad
    if AJ.entero("resolver") and accesibilidad._cfg(p)["reflejos_solos"] and not apuesta:
        p.decir(AJ.frase("frases_resuelto"), True)
        al_acabar((rng or random).random() < accesibilidad.medio())
        return None
    pant = PantallaDuelo(p, rival, al_acabar, rng)
    p.app.abrir(pant)
    return pant


def _desenlace(p, rival, gana):
    n = rival.get("nombre", "")
    p.j.stats["duelos_navaja"] = p.j.stats.get("duelos_navaja", 0) + 1
    if gana:
        p.j.stats["duelos_ganados"] = p.j.stats.get("duelos_ganados", 0) + 1
        if AJ("fama"):
            p.cambiar_reputacion(AJ("fama"))
        if AJ("animo"):
            p.cambiar_animo(AJ.entero("animo"))
        return C.huecos(AJ.frase("frases_ganas", n=n), rival)
    if AJ("dano_perder"):
        p.j.salud = max(5.0, p.j.salud - AJ("dano_perder"))
    if AJ("animo"):
        p.cambiar_animo(-AJ.entero("animo"))
    return C.huecos(AJ.frase("frases_pierdes", n=n), rival)


class PantallaDuelo:
    """El duelo: el rival ataca por un lado, tú paras con esa flecha, y luego atacas por el hueco que deja."""
    pausa_mundo = True
    reloj_actividad = True

    def __init__(self, p, rival, al_acabar, rng=None):
        from . import accesibilidad
        self.p, self.app = p, p.app
        self.rival = rival
        self.al_acabar = al_acabar
        self.rng = rng or random.Random()
        self.lento = 1.0 / max(0.4, accesibilidad.factor_mundo(p))        # la velocidad del juego: todo más despacio
        nivel = max(0.0, min(100.0, C.num(rival.get("nivel"), 50))) / 100.0
        self.ventana = AJ("ventana") * grado(p) * accesibilidad.factor_tiempo(p) * self.lento * (1.0 - AJ("nivel_resta") * nivel)
        self.mio, self.suyo = AJ.entero("aguante"), AJ.entero("aguante_rival")
        self.fase = "espera"                     # espera (a que ataque), defensa (viene el acero), ataque (hay hueco)
        self.lado = None
        self.t = 1.5 * self.lento
        self.acabado = False
        self.entrado = False

    def al_entrar(self):
        if self.entrado:
            return
        self.entrado = True
        self.app.decir(tr("Duelo a navaja contra {n}. ").format(n=self.rival.get("nombre", "")) + AJ.frase("frases_empieza") + " " + tr("F1 dice las teclas."), True)

    def _espera(self):
        self.fase, self.lado = "espera", None
        self.t = self.rng.uniform(AJ("espera_min"), max(AJ("espera_min"), AJ("espera_max"))) * self.lento

    def actualizar(self, dt):
        if self.acabado:
            return
        self.t -= dt
        if self.t > 0:
            return
        if self.fase == "espera":
            self.lado = self.rng.choice("IDA")
            _, pan, tono, _t = LADOS[self.lado]
            self.app.son("go_acero", pan=pan, tono=tono, vol=0.9)
            self.fase, self.t = "defensa", self.ventana
        elif self.fase == "defensa":
            self._te_alcanza()
        elif self.fase == "ataque":
            self.app.son("go_parada", vol=0.4, tono=0.8)
            self.app.decir(AJ.frase("frases_fallas"))
            self._espera()

    def _te_alcanza(self):
        self.mio -= 1
        self.app.son("go_tajo", vol=0.8)
        self.app.son("dolor_mujer" if getattr(self.p.j, "genero", "h") == "m" else "dolor", vol=0.6)
        self.app.decir(AJ.frase("frases_te_corta"))
        if self.mio <= 0:
            return self.terminar(False)
        self._espera()

    def tecla(self, ev):
        k = ev.key
        if self.acabado:
            return
        if k == pygame.K_ESCAPE:
            self.app.decir(AJ.frase("frases_rindes"))
            return self.terminar(False)
        if k == pygame.K_F1:
            from . import ayuda as AY
            return self.app.decir(". ".join(f"{a}: {b}" for a, b in AY.TECLAS_OCIO.get("duelo", [])) + ".", True)
        if k == pygame.K_TAB:
            return self.app.decir(tr("Te quedan {a} de aguante; a {n}, {b}.").format(a=self.mio, n=self.rival.get("nombre", ""), b=self.suyo), True)
        lado = {pygame.K_LEFT: "I", pygame.K_RIGHT: "D", pygame.K_UP: "A", pygame.K_DOWN: "A"}.get(k)
        if lado is None:
            return
        if self.fase == "defensa":
            if lado == self.lado:
                self.app.son("go_parada", vol=0.9)
                self.app.decir(AJ.frase("frases_paras"))
                self.lado = self.rng.choice("IDA")                # el hueco que deja
                _, pan, tono, _t = LADOS[self.lado]
                self.app.son("go_hueco", pan=pan, tono=tono, vol=0.7)
                self.fase, self.t = "ataque", AJ("hueco") / max(0.3, AJ("ventana")) * self.ventana
            else:
                self._te_alcanza()
        elif self.fase == "ataque":
            if lado == self.lado:
                self.suyo -= 1
                self.app.son("go_tajo", vol=0.9, tono=1.1)
                self.app.decir(AJ.frase("frases_aciertas"))
                if self.suyo <= 0:
                    return self.terminar(True)
            else:
                self.app.son("go_parada", vol=0.5, tono=0.8)
                self.app.decir(AJ.frase("frases_fallas"))
            self._espera()

    def terminar(self, gana):
        if self.acabado:
            return
        self.acabado = True
        self.app.cerrar(self)
        self.al_acabar(gana)


# ====================================================================== dónde se juega
def puede_reto(p, l):
    return activo(p) and (l.tipo in AJ.lista("tipos_reto") or l.id in AJ.lista("lugares_reto"))


def opciones_lugar(p, l):
    """El reto de un bar: una vez al día en cada uno."""
    from .menus import Opcion
    if not puede_reto(p, l) or not RIVALES:
        return []
    d = C.estado(p, "duelos", retos={})
    if d["retos"].get(l.id) == p.dia:
        return []
    rng = random.Random(f"{p.dia}:{l.id}")
    rival = rng.choice(RIVALES)
    euros = int(round(rng.uniform(*sorted((AJ("apuesta_min"), AJ("apuesta_max"))))))

    def aceptar():
        if euros and not p.pagar(euros):
            return
        d["retos"][l.id] = p.dia
        while p.app.pila and p.app.pila[-1] is not p:
            p.app.cerrar(p.app.pila[-1])

        def fin(gana):
            if gana and euros:
                p.dar_dinero(euros * 2)
            p.decir(_desenlace(p, rival, gana) + ((" " + tr("Te llevas {e}.").format(e=C.euros(euros * 2))) if gana and euros else ""), True)
        p.decir(C.huecos(AJ.frase("frases_reto", n=rival["nombre"], apodo=rival.get("apodo", ""), euros=euros), rival), True)
        empezar(p, rival, fin, apuesta=bool(euros))
    return [Opcion(tr("Aceptar el reto a navaja de {n}, {apodo}: {e} de apuesta").format(n=rival["nombre"], apodo=rival.get("apodo", ""), e=C.euros(euros)), aceptar, callado=True,
                   ayuda=tr("Un duelo de oído: paras con la flecha del lado por el que suena el acero y atacas por el hueco. Si ganas, te llevas el doble; si pierdes, la apuesta y algo de salud."))]


def opciones_rivales(p, Opcion):
    """En el móvil: ajustar cuentas a navaja con quien te la tiene jurada (rivales.py)."""
    if not activo(p) or not hasattr(p, "rv_lista"):
        return []
    try:
        lista = p.rv_lista()
    except Exception:
        return []
    ops = []
    for r in lista:
        rival = {"nombre": r.get("nombre", ""), "genero": r.get("genero", "h"), "apodo": r.get("apodo", ""), "nivel": 50 + 5 * int(r.get("veces", 0) or 0)}

        def citar(r=r, rival=rival):
            while p.app.pila and p.app.pila[-1] is not p:
                p.app.cerrar(p.app.pila[-1])

            def fin(gana):
                p.decir(_desenlace(p, rival, gana), True)
                (p.rv_vencido if gana else p.rv_gana)(r["id"])
            empezar(p, rival, fin)
        ops.append(Opcion(tr("Ajustar cuentas a navaja con {n}, {apodo}").format(n=rival["nombre"], apodo=rival["apodo"]), citar, callado=True,
                          ayuda=tr("Os citáis en un descampado. Si ganas, se acaba lo que había entre vosotros; si pierdes, su fama crece.")))
    return ops


def carcel(p, e, x, estado, final, seg):
    """En el patio de la cárcel, sacar el pincho: el duelo decide la pelea."""
    rival = {"nombre": x.get("apodo", ""), "genero": x.get("genero", "h"), "nivel": 50}
    estado["hecho"] = True
    e.esperando = True

    def fin(gana):
        estado["puntos"] = 2 if gana else -2
        e.esperando = False
        e.paso(seg, tr("el final"), final)
    empezar(p, rival, fin)
