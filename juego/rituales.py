"""Los rituales del oficio (1.8.3). Opción «Rituales con los compañeros» (Opciones, Golpes, oficios y encargos): normal (lo de
serie), a menudo, pocas veces o nunca.

Al acabar un turno de trabajo (una jornada, un servicio, un turno del taller o del museo...), a veces los compañeros te
proponen uno de sus rituales: la apuesta del café (quien tarde más en llegar a la cafetera cuando pita, paga la ronda), la
carrera de carretillas por el muelle (flecha izquierda y derecha, alternando, para empujar más deprisa) o el concurso de
pesca entre turnos (cuando pica, Intro). Te lo dicen al salir, sin abrir nada encima de lo que hagas, y te esperan un
rato: te apuntas en el móvil, Encargos y oficios. Si te apuntas y ganas, sube tu relación con los compañeros de ese oficio, y con
una relación buena te invitan de vez en cuando y te animan el día. Puedes decir que no sin que pase nada. Igual para
protagonistas hombres y mujeres. En un servidor en línea no hay rituales.

Aquí también está la pantalla de juegos de oído que usan estos rituales y las asignaturas sueltas de la universidad
(asignaturas.py): esperar una señal, alternar flechas, repetir una serie de sonidos o seguir un compás. Respeta la
velocidad del juego, el tiempo de más y los reflejos que se resuelven solos de Opciones, Accesibilidad.

Los números y las frases (sección rituales_turno) y los rituales (rituales_oficio) están en data/datos/golpes_oficios.json.
"""
import random

import pygame

from . import contenido
from .i18n import tr
from . import alivio_actividades as AA
from .ajustes import Ajustes, quien_es
from . import golpes_comun as C

AJ = Ajustes("rituales_turno", {
    "prob": 35, "a_menudo": 1.8, "poco": 0.4, "rel_gana": 8, "rel_pierde": 2, "rel_max": 100, "umbral": 40, "animo": 3,
    "invitan_pct": 30, "invitan_animo": 4, "espera_min": 90, "senal_min": 1.5, "senal_max": 4.5, "ventana": 0.8, "rival_min": 0.35, "rival_max": 0.75,
    "rondas": 3, "ritmo_seg": 6, "compas_seg": 0.8, "compas_golpes": 8, "compas_margen": 0.18,
}, {
    "frases_aviso": [tr("Al acabar el turno, tus compañeros te proponen {nombre}. Si te apuntas, en el móvil, Encargos y oficios: te esperan {min} minutos.")],
    "frases_propuesta": [tr("Tus compañeros te miran: «{nombre}. ¿Te apuntas?»")],
    "frases_gana": [tr("¡Has ganado! Los compañeros te dan palmadas en la espalda.")],
    "frases_pierde": [tr("Has perdido. Las risas se oyen hasta en la calle, pero ya eres de la cuadrilla.")],
    "frases_no": [tr("Les dices que hoy no. «Otro día», contestan.")],
    "frases_invitan": [tr("Tus compañeros te invitan a algo al salir. Da gusto trabajar así.")],
    "frases_relacion": [tr("Relación con los compañeros de este oficio: {n} de 100.")],
}, cero=("animo", "invitan_pct", "invitan_animo", "rel_pierde"))

# {"id", "nombre", "juego" (senal, ritmo, orden o compas), "oficios" (principios de la clave del turno: jornada:, oficio:taxi,
# taller:...; vacío, todos), "intro", "sonido" (la señal o el golpe), "fondo" (lo que suena mientras), "objetivo" (en ritmo,
# golpes que hacen falta; en orden, largo de la serie), "apuesta" (lo que se juega, 0 nada), "premio"}
RITUALES_SERIE = [
    {"id": "cafe", "nombre": tr("la apuesta del café"), "juego": "senal", "oficios": [], "intro": tr("Cuando pite la cafetera, Intro: quien llegue el último paga la ronda."),
     "sonido": "go_moneda", "fondo": "charla", "objetivo": 0, "apuesta": 6, "premio": 0},
]
RITUALES = [dict(x) for x in RITUALES_SERIE]


def configurar(d):
    v = [x for x in d.get("rituales_oficio", []) if isinstance(x, dict) and x.get("id") and x.get("juego") in ("senal", "ritmo", "orden", "compas")]
    RITUALES[:] = v or [dict(x) for x in RITUALES_SERIE]


def activo(p):
    return p.cfg["rituales_oficio"] != "nunca" and contenido.permite(p, "rituales")


def oficio_de(clave):
    """El oficio al que pertenece un turno: lo que va antes de los dos puntos y lo que sigue, «jornada:marinero»."""
    return str(clave or "turno")


def vale(r, clave):
    of = C.textos(r.get("oficios"))
    return not of or any(str(clave).startswith(x) for x in of)


# ====================================================================== la pantalla de juegos de oído
class PantallaOido:
    """Un juego corto de oído. juego: senal (Intro al oír la señal antes que el rival), ritmo (alternar flechas izquierda y
    derecha), orden (repetir una serie con las cuatro flechas) o compas (Intro a cada golpe). al_acabar(gana, puntos)."""
    pausa_mundo = True
    reloj_actividad = True
    FLECHAS = (pygame.K_LEFT, pygame.K_UP, pygame.K_RIGHT, pygame.K_DOWN)
    PAN = (-0.8, 0.0, 0.8, 0.0)
    TONO = (0.9, 1.15, 1.0, 0.8)

    def __init__(self, p, titulo, juego, al_acabar, intro="", sonido="", fondo="", objetivo=0, sonidos_orden=None, rng=None, ayuda_clave="oido", aliviar=False):
        from . import accesibilidad
        self.p, self.app = p, p.app
        self.titulo, self.juego, self.al_acabar = titulo, juego, al_acabar
        self.alivio = AA.preparar(p) if aliviar else None
        self.intro, self.sonido, self.fondo_son = intro, sonido or "go_moneda", fondo
        self.rng = rng or random.Random()
        self.lento = 1.0 / max(0.4, accesibilidad.factor_mundo(p))
        self.extra = accesibilidad.factor_tiempo(p)
        self.objetivo = int(objetivo or 0)
        self.sonidos_orden = list(sonidos_orden or ["simon_0", "simon_1", "simon_2", "simon_3"])[:4]
        while len(self.sonidos_orden) < 4:
            self.sonidos_orden.append("simon_%d" % len(self.sonidos_orden))
        self.ayuda_clave = ayuda_clave
        self.acabado = self.entrado = False
        self.canal = None
        self.puntos = self.ronda = 0
        self.fase, self.t = "inicio", 1.2 * self.lento
        self.serie, self.pos, self.ultimo = [], 0, None
        self.golpes = self.aciertos = 0

    # --------------------------------------------------------------------------
    def al_entrar(self):
        if self.entrado:
            return
        self.entrado = True
        if self.fondo_son:
            try:
                self.canal = self.app.son(self.fondo_son, vol=0.25, bucle=True)
            except Exception:
                self.canal = None
        self.app.decir(f"{self.titulo}. {self.intro} " + tr("F1 dice las teclas."), True)

    def _fin_fondo(self):
        try:
            if self.canal:
                self.canal.parar()
        except Exception:
            pass

    def terminar(self, gana, abandonado=False):
        if self.acabado:
            return
        self.acabado = True
        self._fin_fondo()
        self.app.cerrar(self)
        self.al_acabar(gana, self.puntos)
        AA.terminar(self.p, self.alivio, not abandonado)

    # --------------------------------------------------------------------------
    def actualizar(self, dt):
        if self.acabado:
            return
        self.t -= dt
        j = self.juego
        if self.fase == "inicio" and self.t <= 0:
            return self._siguiente()
        if j == "senal":
            if self.fase == "espera" and self.t <= 0:
                self.app.son(self.sonido, vol=0.9)
                self.fase, self.t = "senal", self.rival
            elif self.fase == "senal" and self.t <= 0:
                self.app.decir(tr("¡Se te han adelantado!"))
                self._ronda(False)
        elif j == "ritmo":
            if self.fase == "juego" and self.t <= 0:
                self.terminar(self.golpes >= self.objetivo)
        elif j == "orden":
            if self.fase == "oir" and self.t <= 0:
                if self.pos < len(self.serie):
                    k = self.serie[self.pos]
                    self.app.son(self.sonidos_orden[k], pan=self.PAN[k], tono=self.TONO[k] if self.sonidos_orden[k].startswith("simon") else 1.0)
                    self.pos += 1
                    self.t = 0.7 * self.lento
                else:
                    self.fase, self.pos, self.t = "repetir", 0, 0
                    self.app.decir(tr("Repite."))
        elif j == "compas":
            if self.fase == "juego" and self.t <= 0:
                if self.golpes >= self.objetivo:
                    return self.terminar(self.aciertos >= max(1, int(self.objetivo * 0.6)))
                self.golpes += 1
                self.ultimo = 0.0
                self.app.son(self.sonido, vol=0.8)
                self.t = AJ("compas_seg") * self.lento
            if self.ultimo is not None:
                self.ultimo += dt

    def _siguiente(self):
        j = self.juego
        if j == "senal":
            self.ronda += 1
            self.fase = "espera"
            self.t = self.rng.uniform(AJ("senal_min"), max(AJ("senal_min"), AJ("senal_max"))) * self.lento
            self.rival = self.rng.uniform(AJ("rival_min"), max(AJ("rival_min"), AJ("rival_max"))) * self.lento * self.extra
            self.app.decir(quien_es(tr("Ronda {n}. Atent[o|a]...")).format(n=self.ronda))
        elif j == "ritmo":
            self.objetivo = self.objetivo or 18
            self.fase, self.t = "juego", AJ("ritmo_seg") * self.extra
            self.app.son("menu_ok")
            self.app.decir(tr("¡Ya! Izquierda y derecha, alternando."))
        elif j == "orden":
            self.ronda += 1
            largo = max(2, (self.objetivo or 3) + self.ronda - 1)
            self.serie = [self.rng.randrange(4) for _ in range(largo)]
            self.fase, self.pos, self.t = "oir", 0, 0.6 * self.lento
            self.app.decir(tr("Ronda {n}: escucha.").format(n=self.ronda))
        elif j == "compas":
            self.objetivo = self.objetivo or AJ.entero("compas_golpes")
            self.fase, self.t = "juego", 0.5 * self.lento

    def _ronda(self, gana):
        if gana:
            self.puntos += 1
        rondas = AJ.entero("rondas") if self.juego == "senal" else 3
        quedan = rondas - self.ronda
        necesito = rondas // 2 + 1
        if self.puntos >= necesito:
            return self.terminar(True)
        if self.ronda - self.puntos >= necesito or quedan <= 0:
            return self.terminar(self.puntos >= necesito)
        self.fase, self.t = "inicio", 1.0 * self.lento

    # --------------------------------------------------------------------------
    def tecla(self, ev):
        k = ev.key
        if self.acabado:
            return
        if k == pygame.K_ESCAPE:
            self.app.decir(tr("Lo dejas."))
            return self.terminar(False, abandonado=True)
        if k == pygame.K_F1:
            from . import ayuda as AY
            return self.app.decir(". ".join(f"{a}: {b}" for a, b in AY.TECLAS_OCIO.get(self.ayuda_clave, AY.TECLAS_OCIO.get("oido", []))) + ".", True)
        if k == pygame.K_TAB:
            return self.app.decir(self._estado(), True)
        j = self.juego
        if j == "senal" and k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if self.fase == "espera":
                self.app.son("error")
                self.app.decir(tr("¡Te has adelantado!"))
                return self._ronda(False)
            if self.fase == "senal":
                self.app.son("menu_ok")
                self.app.decir(quien_es(tr("¡Primer[o|a]!")))
                return self._ronda(True)
        elif j == "ritmo" and self.fase == "juego" and k in (pygame.K_LEFT, pygame.K_RIGHT):
            if k != self.ultimo:
                self.golpes += 1
                self.ultimo = k
                self.app.son("menu_ajuste", vol=0.4, pan=-0.6 if k == pygame.K_LEFT else 0.6)
                if self.golpes == self.objetivo:
                    self.app.son("menu_ok")
        elif j == "orden" and self.fase == "repetir" and k in self.FLECHAS:
            i = self.FLECHAS.index(k)
            self.app.son(self.sonidos_orden[i], pan=self.PAN[i], tono=self.TONO[i] if self.sonidos_orden[i].startswith("simon") else 1.0)
            if i != self.serie[self.pos]:
                self.app.son("error")
                self.app.decir(tr("No era ese."))
                return self.terminar(self.puntos >= 2)
            self.pos += 1
            if self.pos >= len(self.serie):
                self.puntos += 1
                if self.ronda >= 3:
                    return self.terminar(True)
                self.app.decir(tr("Bien."))
                self.fase, self.t = "inicio", 0.8 * self.lento
        elif j == "compas" and self.fase == "juego" and k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            margen = AJ("compas_margen") * self.extra * self.lento
            if self.ultimo is not None and self.ultimo <= margen:
                self.aciertos += 1
                self.puntos = self.aciertos
                self.ultimo = None
                self.app.son("menu_ajuste", vol=0.5)
            else:
                self.app.son("error", vol=0.4)

    def _estado(self):
        j = self.juego
        if j == "ritmo":
            return tr("Llevas {a} empujones de {b}.").format(a=self.golpes, b=self.objetivo)
        if j == "compas":
            return tr("Llevas {a} golpes a tiempo de {b}.").format(a=self.aciertos, b=self.objetivo)
        return tr("Ronda {r}; llevas {a} ganadas.").format(r=self.ronda, a=self.puntos)


def jugar(p, titulo, juego, al_acabar, **kw):
    """Abre la pantalla, o lo resuelve al momento si los reflejos se resuelven solos (Opciones, Accesibilidad)."""
    from . import accesibilidad
    if accesibilidad._cfg(p)["reflejos_solos"] and not kw.pop("apuesta", False):        # nunca con dinero en juego
        gana = (kw.get("rng") or random).random() < accesibilidad.medio()
        p.decir(tr("Se resuelve solo: {r}.").format(r=tr("ganas") if gana else tr("pierdes")), True)
        alivio = AA.preparar(p) if kw.get("aliviar") else None
        al_acabar(gana, 1 if gana else 0)
        AA.terminar(p, alivio)
        return None
    kw.pop("apuesta", None)
    pant = PantallaOido(p, titulo, juego, al_acabar, **kw)
    p.app.abrir(pant)
    return pant


# ====================================================================== el mixin
class Rituales:
    """Mixin de Partida."""

    def rit(self):
        return C.estado(self, "rituales", relacion={}, hoy=-1, ganados=0)

    def rit_relacion(self, clave):
        return int(self.rit()["relacion"].get(oficio_de(clave).split(":")[0], 0))

    def rit_tras_turno(self, clave):
        """Llamada al apuntar un turno (honrado.hon_turno): quizá los compañeros te proponen un ritual."""
        if not activo(self) or not RITUALES:
            return
        d = self.rit()
        grupo = oficio_de(clave).split(":")[0]
        rel = int(d["relacion"].get(grupo, 0))
        if rel >= AJ("umbral") and random.random() * 100 < AJ("invitan_pct"):
            self.cambiar_animo(AJ.entero("invitan_animo"))
            self.decir(AJ.frase("frases_invitan"))
        if d["hoy"] == self.dia:
            return
        prob = AJ("prob") * {"poco": AJ("poco"), "a_menudo": AJ("a_menudo")}.get(self.cfg["rituales_oficio"], 1.0)
        if random.random() * 100 >= prob:
            return
        lista = [r for r in RITUALES if vale(r, clave)]
        if not lista:
            return
        d["hoy"] = self.dia
        d["pendiente"] = {"id": random.choice(lista)["id"], "grupo": grupo, "hasta": C.ahora(self) + AJ("espera_min"), "avisado": False}

    def actualizar_rituales(self):
        """El aviso del ritual, al volver a la calle: no abre nada encima de lo que estés haciendo; te apuntas desde el móvil."""
        d = self.rit()
        pend = d.get("pendiente")
        if not pend:
            return
        r = C.por_id(RITUALES, pend.get("id"))
        if r is None or not activo(self) or C.ahora(self) > pend.get("hasta", 0):
            d["pendiente"] = None
            return
        if not pend.get("avisado") and not (self.app.pila and self.app.pila[-1] is not self):
            pend["avisado"] = True
            self.son("charla", cat="interfaz", vol=0.4)
            self.decir(quien_es(AJ.frase("frases_aviso", nombre=quien_es(r.get("nombre", "")), min=AJ.entero("espera_min"))))

    def rit_proponer(self, r, grupo):
        from .menus import Menu, Opcion
        app = self.app
        apuesta = int(C.num(r.get("apuesta"), 0))

        def si():
            app.cerrar(m)
            if apuesta and self.j.dinero < apuesta:
                app.son("error")
                return self.decir(tr("No llevas ni para la apuesta."), True)
            self.rit_jugar(r, grupo)

        def no():
            app.cerrar(m)
            self.decir(AJ.frase("frases_no"))
        app.son("charla", vol=0.5)
        m = Menu(app, quien_es(AJ.frase("frases_propuesta", nombre=quien_es(r.get("nombre", "")).capitalize())), [
            Opcion(tr("Me apunto") + (": " + tr("se juegan {e}").format(e=C.euros(apuesta)) if apuesta else ""), si, callado=True, ayuda=quien_es(r.get("intro", ""))),
            Opcion(tr("Hoy no"), no, callado=True, ayuda=tr("Rechazas la propuesta y hoy no juegas."))])
        app.abrir(m)

    def rit_jugar(self, r, grupo):
        d = self.rit()
        apuesta = int(C.num(r.get("apuesta"), 0))

        def fin(gana, _pts):
            rel = int(d["relacion"].get(grupo, 0))
            if gana:
                d["ganados"] += 1
                rel += AJ.entero("rel_gana")
                if apuesta:
                    contenido.ingreso(self, "oficios", apuesta * 2)      # en un servidor que lo tiene en privado, se justifica (contenido.py)
                    self.dar_dinero(apuesta * 2)
                premio = int(C.num(r.get("premio"), 0))
                if premio:
                    contenido.ingreso(self, "oficios", premio)      # en un servidor que lo tiene en privado, se justifica (contenido.py)
                    self.dar_dinero(premio)
                self.cambiar_animo(AJ.entero("animo"))
                txt = AJ.frase("frases_gana")
            else:
                rel += AJ.entero("rel_pierde")                      # aunque pierdas, ya eres de la cuadrilla
                txt = AJ.frase("frases_pierde")
            d["relacion"][grupo] = max(0, min(AJ.entero("rel_max"), rel))
            self.j.stats["rituales"] = self.j.stats.get("rituales", 0) + 1
            self.decir(quien_es(txt) + " " + AJ.frase("frases_relacion", n=d["relacion"][grupo]), True)
        if apuesta and not self.pagar(apuesta):
            return
        jugar(self, quien_es(r.get("nombre", "")).capitalize(), r["juego"], fin, intro=quien_es(r.get("intro", "")), sonido=r.get("sonido", ""), fondo=r.get("fondo", ""),
              objetivo=int(C.num(r.get("objetivo"), 0)), apuesta=bool(apuesta), aliviar=True)


def opciones_movil(p, Opcion):
    """En el móvil, Encargos y oficios: el ritual que te han propuesto tus compañeros, mientras te esperan."""
    if not activo(p):
        return []
    pend = p.rit().get("pendiente")
    r = C.por_id(RITUALES, pend.get("id")) if pend else None
    if r is None:
        return []

    def ir():
        p.rit()["pendiente"] = None
        while p.app.pila and p.app.pila[-1] is not p:
            p.app.cerrar(p.app.pila[-1])
        p.rit_proponer(r, pend.get("grupo", "turno"))
    return [Opcion(tr("Tus compañeros te proponen {n}").format(n=quien_es(r.get("nombre", ""))), ir, callado=True, ayuda=quien_es(r.get("intro", "")))]
