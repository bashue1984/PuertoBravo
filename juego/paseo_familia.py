"""Paseos peatonales familiares sobre las calles reales de la localidad natal."""
import math

import pygame

from . import ciclo_vida as C, familia_origen as F, infancia_salud as salud, mundo as M
from . import movimiento_modos as MM
from .i18n import tr


def disponible(s, r=None):
    if (s.datos.get("fase") != "infancia" or s.avanzando or s.edad >= 18
            or C.cuerpo(s.p).get("muerto") or s.p.app.partida is not s.p):
        return False
    hogar = s.p.lugares.get(s.datos.get("hogar"))
    if hogar is None or hogar.mapa != s.p.mundo.id or s.p.mundo.tipo != "ciudad":
        return False
    return (r is None or r.get("id") in s.datos.get("familia_ids", ())
            and C.estado(s.p)["familia"].get(r["id"]) is r and F.vivo(r)
            and C.edad(s.p, r) >= 18 and not r.get("cuerpo", {}).get("agonia"))


def ayuda():
    return tr("Flechas para caminar, Mayús para correr. W indica tu posición, L el lugar más cercano e Intro lo visita. M llama al servicio médico familiar. Escape vuelve a casa.")


class Paseo:
    """La persona adulta conserva su identidad. La ficha infantil nunca controla el mundo adulto."""
    pausa_mundo = True

    def __init__(self, s, r):
        self.s, self.r, self.p, self.app = s, r, s.p, s.p.app
        self.j, self.d, self.m = s.j, s.datos, s.p.mundo
        self.nombre = F.nombre(r)
        hogar = self.p.lugares[s.datos["hogar"]]
        self.x, self.y = self.m.punto_libre(hogar.x, hogar.y)
        self.rumbo, self.pie, self.espera, self.tiempo = 0, 0, 0., 0.
        self.ultima = None
        self.avisado = ""

    def vigente(self):
        return (self.app.partida is self.p and self.p.j is self.j and self.s.datos is self.d
                and self.p.mundo is self.m and self.app.pila and self.app.pila[-1] is self
                and disponible(self.s, self.r))

    def al_entrar(self):
        if self.vigente():
            self.app.decir(self.posicion() + ". " + ayuda(), True)

    def posicion(self):
        return tr("{nombre}. {calle}. Rumbo {rumbo}. {hora}.").format(
            nombre=self.nombre, calle=self.m.describir(self.x, self.y),
            rumbo=M.cardinal(self.rumbo), hora=self.p.hora_txt())

    def cercano(self):
        return min(((math.hypot(l.x - self.x, l.y - self.y), l) for l in self.m.lugares.values()
                    if l.tipo not in ("salida", "embarcadero")), key=lambda x: x[0])

    def indicar(self):
        distancia, l = self.cercano()
        self.app.decir(tr("{nombre}, aquí mismo").format(nombre=l.nombre) if distancia <= 2.5
                       else ", ".join((l.nombre, M.metros(distancia), M.cardinal(M.rumbo_a(l.x - self.x, l.y - self.y)))), True)

    def consulta(self):
        n = salud.atender(self.p, C.estado(self.p), C.curar)
        self.app.decir(tr("El servicio médico ha atendido a {n} familiares.").format(n=n)
                       if n else tr("Nadie en casa necesita tratamiento ahora."), True)

    def visitar(self):
        distancia, l = self.cercano()
        if distancia > 2.5:
            return self.indicar()
        if l.tipo in ("hospital", "clinica", "centro_salud"):
            return self.consulta()
        if self.s.avanzar(15) and self.vigente():
            salud.anotar(self.p, "visita", l.nombre)
            self.r["bienestar"] = min(100., self.r.get("bienestar", 50.) + 1)
            self.app.decir(tr("{nombre} visita {lugar} durante quince minutos.").format(
                nombre=self.nombre, lugar=l.nombre), True)

    def caminar(self, k, correr):
        self.espera = .13 if correr else .28
        if MM.preferencia(self.p, "pie") == "brujula":
            self.rumbo = MM.RUMBOS[k]
        elif k in (pygame.K_LEFT, pygame.K_RIGHT):
            self.rumbo = (self.rumbo + (90 if k == pygame.K_RIGHT else -90)) % 360
            self.app.decir(M.cardinal(self.rumbo), True)
            return
        angulo = self.rumbo + (180 if k == pygame.K_DOWN and MM.preferencia(self.p, "pie") != "brujula" else 0)
        x = self.x + round(math.sin(math.radians(angulo)))
        y = self.y + round(math.cos(math.radians(angulo)))
        if not self.m.transitable(x, y):
            self.app.son("menu_borde")
            return
        cruce = self.m.cruce(x, y)
        if cruce and cruce != self.m.cruce(self.x, self.y):
            self.app.decir(self.m.describir(x, y), True)
        self.x, self.y = x, y
        self.pie ^= 1
        paso = f"paso_{self.m.superficie(x, y)}{self.pie}"
        self.app.son(paso if paso in self.p.mez.sonidos else f"paso_acera{self.pie}")
        distancia, l = self.cercano()
        lid = l.id if distancia <= 2.5 else ""
        if lid and self.avisado != lid:
            self.app.decir(l.nombre, True)
        self.avisado = lid

    def tecla(self, ev):
        if ev.key == pygame.K_ESCAPE:
            self.app.cerrar(self)
            return
        if not self.vigente() or not getattr(ev, "nueva_pulsacion", True):
            return
        if ev.key in MM.FLECHAS:
            self.ultima = ev.key
            self.caminar(ev.key, ev.mod & pygame.KMOD_SHIFT)
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self.visitar()
        elif ev.key == pygame.K_m:
            self.consulta()
        elif ev.key == pygame.K_w:
            self.app.decir(self.posicion(), True)
        elif ev.key == pygame.K_l:
            self.indicar()
        elif ev.key == pygame.K_F1:
            self.app.decir(ayuda(), True)

    def actualizar(self, dt):
        if self.vigente():
            self.tiempo += max(0., dt) * self.p.ritmo_reloj()
            if self.tiempo >= 1.:
                minutos = int(self.tiempo)
                self.tiempo -= minutos
                self.s.avanzar(minutos)
        if not self.vigente():
            self.app.cerrar(self)
            return
        self.espera -= dt
        teclas = self.app.teclas
        if self.espera <= 0 and teclas & MM.FLECHAS:
            k = self.ultima if self.ultima in teclas else next(k for k in MM.ORDEN if k in teclas)
            self.caminar(k, teclas & {pygame.K_LSHIFT, pygame.K_RSHIFT})
