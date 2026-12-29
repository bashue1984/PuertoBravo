"""Paseos del diario. El tablero y el enfrentamiento pertenecen al turno, no a la calle."""
from collections import deque

import pygame

from .i18n import tr
from . import senderos, viajeros_epocas
from . import prisiones_epocas, reliquias
from .menus import Menu, Opcion

# Norte arriba. S es el acceso, A y B son los dos puntos de servicio, # no se pisa.
PLANOS = {
    "puerto": (
        "A...#...B",
        ".##.#.##.",
        ".#.....#.",
        "...#.#...",
        ".#..S..#.",
    ),
    "via": (
        "B...#..",
        "###.#.A",
        ".......",
        ".##.##.",
        ".#...#.",
        "S..#...",
    ),
}
FLECHAS = {pygame.K_UP: (0, -1), pygame.K_DOWN: (0, 1), pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0)}


def ficha_refugio(p, anio):
    inicio = 1914 if anio <= 1918 else 1939 if anio >= 1939 else 1929
    return next((d for d in senderos.reglas(p).get("cuidados", ()) if isinstance(d, dict) and d.get("anio") == inicio
                 and all(isinstance(d.get(k), str) and d[k] for k in ("acto", "culto", "visita", "sala", "paciente", "testigo"))), None)


def plano_refugio(anio):
    plano = ["1..#..2", ".#...#.", "...0..."]
    if anio >= 1939:
        plano += [".##.##.", "3.....4"]
    return plano


def _nombres(puerto):
    return {"S": tr("Acceso al puerto") if puerto else tr("Acceso a la vía"),
            "A": tr("Tinglado del puerto") if puerto else tr("Estación de campaña"),
            "B": tr("Embarcadero") if puerto else tr("Paso a nivel")}


def ronda(p, anio, mapa):
    """El frente y el refugio de un año comparten itinerario y reloj."""
    reglas = senderos.reglas(p)
    rutas = []
    if p.cfg["epoca_guerras"]:
        terreno = next((d.get("mapa") for d in reglas.get("guerras", ()) if isinstance(d, dict) and d.get("anio") == anio), None)
        if terreno in ("via", "puerto"):
            nombres = _nombres(terreno == "puerto")
            filas = [fila.translate(str.maketrans("SAB", "012")) for fila in PLANOS[terreno]]
            rutas.append(("frente", nombres["S"], "", filas, [(nombres["A"], ""), (nombres["B"], "")]))
    if p.cfg["epoca_refugios"] and ficha_refugio(p, anio):
        paradas = [(tr("Sala cerrada del sanatorio"), ""), (tr("Celda bajo el templo"), "")]
        rutas.append(("refugio", tr("Pasadizos y refugios"), "", plano_refugio(anio), paradas))
    return viajeros_epocas.Ronda(p, "diario_" + str(anio), mapa, reglas.get("viajeros_epocas"), rutas)


def _ruta(casillas, salida, meta):
    cola = deque([(salida, [])])
    vistos = {salida}
    while cola:
        (x, y), pasos = cola.popleft()
        if (x, y) == meta:
            return pasos
        for tecla, (dx, dy) in FLECHAS.items():
            vecina = x + dx, y + dy
            if vecina in casillas and vecina not in vistos:
                vistos.add(vecina)
                cola.append((vecina, pasos + [tecla]))
    return []


def abrir(p, ficha, rol, turno, vigente, terminar):
    if vigente() and turno.get("paso") != 2:
        p.app.abrir(Plano(p, ficha, rol, turno, vigente, terminar))


class Plano:
    pausa_mundo = True

    def __init__(self, p, ficha, rol, turno, vigente, terminar):
        self.p, self.app, self.ficha = p, p.app, ficha
        self.t, self.vigente, self.terminar = turno, vigente, terminar
        self.combate = rol == "combatiente"
        self.acciones = ficha[rol]
        self.puerto = ficha["mapa"] == "puerto"
        plano = PLANOS[ficha["mapa"]]
        self.casillas = {(x, y): c for y, fila in enumerate(plano) for x, c in enumerate(fila) if c != "#"}
        self.puntos = {c: xy for xy, c in self.casillas.items() if c != "."}
        self.nombres = _nombres(self.puerto)
        self.viajeros = ronda(p, ficha["anio"], "frente")
        self.paseo = deque()
        self.demora = 0.
        self.inicio = True
        t = self.t
        t["paso"] = 1 if t.get("paso") == 1 else 0
        x, y = t.get("x"), t.get("y")
        if not (type(x) is int and type(y) is int and (x, y) in self.casillas):
            t["x"], t["y"] = self.puntos["S"]
        if t.get("destino") not in ("S", "A", "B"):
            t["destino"] = self.meta()
        t["defendidos"] = t.get("defendidos") if self.combate and t.get("defendidos") in (1, 2) else 0
        t["golpes"] = int(t.get("golpes") == 1)
        t["cubierto"] = self.en_defensa() and t.get("cubierto") is True

    def meta(self):
        return "B" if self.t["paso"] else "A"

    def xy(self):
        return self.t["x"], self.t["y"]

    def en_defensa(self):
        return self.combate and self.t["paso"] == 1 and self.xy() == self.puntos["B"] and self.t["defendidos"] < 2

    def al_entrar(self):
        if not self.vigente():
            self.app.cerrar(self)
            return
        if self.inicio:
            self.inicio = False
            self.app.son("nc_sirena_vapor" if self.puerto else "tren_silbato", vol=.35)
            self.decir(tr("{anio}. {titular} Flechas para andar, U para ir al objetivo. F1 para las teclas.").format(
                anio=self.ficha["anio"], titular=tr(self.ficha["titular"])) + " " + self.informe())
        else:
            self.decir(self.informe())

    def decir(self, texto):
        self.app.decir(texto, True)

    def ayuda(self):
        texto = tr("Flechas para andar. G o L elige destino. U inicia o detiene el paseo. Con el truco, acento grave o Mayúsculas U te lleva allí. "
                   "Tab o C dice la posición. Intro actúa en cada punto. F o Escape vuelve al diario sin perder el progreso.")
        if self.p.cfg["prisiones_epocas"]:
            texto += " " + prisiones_epocas.ayuda()
        if self.combate:
            texto += " " + tr("En el segundo punto, Z para cubrirte y Espacio para disparar. Repite con cada ataque. Dos impactos te obligan a retroceder.")
            texto += reliquias.ayuda(self.p, self.ficha["anio"], guerra=True)
        return texto + self.viajeros.ayuda()

    def guia(self, punto):
        nombre = self.nombres[punto]
        ruta = _ruta(self.casillas, self.xy(), self.puntos[punto])
        if not ruta:
            return tr("{nombre}, aquí.").format(nombre=nombre)
        direccion = {pygame.K_UP: tr("norte"), pygame.K_DOWN: tr("sur"), pygame.K_LEFT: tr("oeste"), pygame.K_RIGHT: tr("este")}
        return tr("{nombre}. Pasos: {n}. Sigue al {rumbo}.").format(nombre=nombre, n=len(ruta), rumbo=direccion[ruta[0]])

    def informe(self):
        x, y = self.xy()
        texto = tr("Columna {x}, fila {y}.").format(x=x+1, y=y+1)
        marca = self.casillas[x, y]
        if marca != "." and marca != self.t["destino"]:
            texto += " " + self.nombres[marca] + "."
        return texto + " " + self.guia(self.t["destino"]) + " " + self.orden()

    def orden(self):
        if self.en_defensa():
            if self.t["cubierto"]:
                return tr("A cubierto. Espacio para disparar.")
            return tr("¡Te disparan! Z para cubrirte.")
        return tr("{nombre}. {accion} Pulsa Intro.").format(
            nombre=self.nombres[self.meta()], accion=tr(self.acciones[self.t["paso"]]))

    def lista(self):
        self.paseo.clear()

        def elegir(punto):
            if self.app.pila[-2:] == [self, menu] and self.vigente():
                self.t["destino"] = punto
                self.app.cerrar(menu)

        opciones = [Opcion(self.guia(k), lambda k=k: elegir(k), ayuda=self.ayuda) for k in self.nombres]
        menu = Menu(self.app, tr("Plano del diario. Intro fija el destino."), opciones)
        menu.i = list(self.nombres).index(self.t["destino"])
        self.app.abrir(menu)

    def andar(self, tecla, automatico=False):
        dx, dy = FLECHAS[tecla]
        x, y = self.xy()
        if (x + dx, y + dy) not in self.casillas:
            self.app.son("golpe", vol=.3)
            self.decir(tr("Paso cerrado.") + " " + self.guia(self.t["destino"]))
            return
        pie = str((x + y) % 2)
        self.app.son(("paso_muelle" if self.puerto else "paso_via") + pie)
        self.situar((x + dx, y + dy), automatico)

    def situar(self, xy, automatico=False):
        self.t["x"], self.t["y"] = xy
        self.t["cubierto"] = False
        if self.en_defensa():
            self.app.son("disparo_fusil", vol=.4)
        if not automatico or not self.paseo:
            self.decir(self.informe() if xy in self.puntos.values() else self.guia(self.t["destino"]))

    def ir(self, salto):
        if self.paseo:
            self.paseo.clear()
            if not salto:
                return self.decir(tr("Dejas de caminar solo."))
        meta = self.puntos[self.t["destino"]]
        if self.xy() == meta:
            return self.decir(self.informe())
        if salto:
            if not self.p.truco("teletransporte_u"):
                return self.decir(tr("Necesitas el truco de teletransporte. Pulsa U para caminar."))
            self.p.trucos_usar()
            self.app.son("teletransporte")
            return self.situar(meta)
        self.paseo.extend(_ruta(self.casillas, self.xy(), meta))
        self.demora = 0.
        self.app.son("menu_ok")

    def defender(self, cubrir):
        if not self.en_defensa():
            return self.decir(self.orden())
        t = self.t
        if cubrir:
            self.app.son("menu_ok")
            t["cubierto"] = True
            return self.decir(self.orden())
        self.app.son("disparo_rifle", vol=.55)
        if t["cubierto"]:
            t["cubierto"] = False
            t["defendidos"] += 1
            if t["defendidos"] == 2:
                return self.decir(tr("Se retiran. Paso libre.") + " " + self.orden())
            return self.decir(tr("Rechazas el primer ataque. Vuelven por el otro lado.") + " " + self.orden())
        if not t["golpes"]:
            t["golpes"] = 1
            return self.decir(tr("Te alcanzan. Otro impacto y tendrás que retroceder. Z para cubrirte."))
        t.update(golpes=0, defendidos=0, destino="B")
        t["x"], t["y"] = self.puntos["A"]
        self.decir(tr("Tu gente te pone a salvo. Vuelve a intentar la defensa.") + " " + self.informe())

    def actuar(self):
        if not self.app.pila or self.app.pila[-1] is not self or not self.vigente():
            return
        if self.xy() != self.puntos[self.meta()] or self.en_defensa():
            return self.decir(self.informe())
        if not self.t["paso"]:
            self.app.son("recoger_municion" if self.combate else "recoger")
            self.t.update(paso=1, destino="B")
            return self.decir(tr("Primer objetivo cumplido.") + " " + self.informe())
        self.app.son("menu_ok")
        self.t["paso"] = 2
        self.app.cerrar(self)
        self.terminar()

    def tecla(self, ev):
        if not self.app.pila or self.app.pila[-1] is not self:
            return
        k, mod = ev.key, getattr(ev, "mod", 0)
        if not self.vigente() or k in (pygame.K_ESCAPE, pygame.K_f):
            return self.app.cerrar(self)
        if mod & (pygame.KMOD_CTRL | pygame.KMOD_ALT):
            return
        if k in FLECHAS:
            self.paseo.clear()
            return self.andar(k)
        if not getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False)):
            return
        if k == pygame.K_F1:
            self.decir(self.ayuda())
        elif k in (pygame.K_j, pygame.K_n):
            self.viajeros.localizar(self.xy())
        elif k == pygame.K_p:
            self.paseo.clear()
            prisiones_epocas.abrir(self.p, self.ficha["anio"], self.vigente)
        elif k in (pygame.K_TAB, pygame.K_c):
            self.decir(self.informe())
        elif k in (pygame.K_g, pygame.K_l):
            self.lista()
        elif k == pygame.K_u or (k == pygame.K_BACKQUOTE and not mod & pygame.KMOD_SHIFT):
            self.ir(k == pygame.K_BACKQUOTE or bool(mod & pygame.KMOD_SHIFT))
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.paseo.clear()
            self.actuar()
        elif k == pygame.K_v and self.en_defensa():
            if reliquias.activar(self.p, self.ficha["anio"]):
                self.paseo.clear()
                self.t.update(defendidos=2, cubierto=False)
                self.decir(tr("Se retiran. Paso libre.") + " " + self.orden())
        elif k in (pygame.K_z, pygame.K_SPACE):
            self.paseo.clear()
            self.defender(k == pygame.K_z)

    def actualizar(self, dt):
        if not self.app.pila or self.app.pila[-1] is not self:
            return
        if not self.vigente():
            return self.app.cerrar(self)
        self.viajeros.actualizar(dt, self.xy())
        self.demora -= dt
        if self.paseo and self.demora <= 0:
            self.demora = .18
            self.andar(self.paseo.popleft(), automatico=True)
