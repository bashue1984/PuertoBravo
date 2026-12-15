"""Más mejoras del taller (issue 58, versión 1.8.0): nitro, turbo, escape deportivo, claxon a elegir de oído,
neumáticos a prueba de balas, detector de radares y compartimento oculto.

- Nitro: la tecla S, al volante, da un empujón corto: más aceleración y más velocidad punta mientras dura. Cada nivel
  da sus cargas; las gastadas van con el vehículo (en sus mejoras, como «nitro_usado») y se recargan en un taller.
- Turbo: más aceleración y algo más de punta. Al soltar el acelerador tras ir a fondo, sopla la válvula: se oye.
- Escape deportivo: un rugido grave que se suma al motor y le sigue el tono; al levantar el pie, petardea. La policía
  te oye de más lejos (sistemas.factor_oido_policia).
- Claxon: se elige de oído entre los de los datos (vida.json, claxones). El nivel de la mejora es el que llevas.
- Neumáticos a prueba de balas: los disparos que dan en tu vehículo pueden reventar una rueda; con estos, no.
- Detector de radares: pita cuando hay policía cerca, más deprisa cuanto más cerca, y lo dice: la policía es la que
  multa por velocidad (realismo.py).
- Compartimento oculto: si un agente te cachea yendo en tu vehículo, o junto a él, puede que no encuentre la mercancía
  ni lo robado (oculto_esconde, que también pueden usar el contrabando y los registros).

Los números y las frases están en los datos (vida.json: tuneo y claxones; las mejoras, en mejoras).
"""
from .i18n import tr
import math
import random

import pygame

from . import mundo as M
from . import robo_vehiculos, sistemas
from .ajustes import Ajustes
from . import sistemas, robo_vehiculos

AJ = Ajustes("tuneo", {
    "nitro_segundos": 3, "nitro_cargas": 2, "nitro_acel": 9, "nitro_recarga": 80, "nitro_espera": 1.5, "nitro_minima": 3,
    "turbo_carga": 1.2, "turbo_velocidad": 30, "petardeo_prob": 55, "petardeo_velocidad": 35, "escape_volumen": 0.35,
    "detector_radio": 140, "detector_cada": 15, "rueda_tiro_pct": 15, "oculto_recuerda": 90,
}, {
    "frases_nitro": [tr("¡Nitro! Te quedan {cargas} cargas.")],
    "frases_nitro_vacio": [tr("No queda nitro. Se recarga en un taller.")],
    "frases_nitro_sin": [tr("Este vehículo no lleva nitro. Se monta en un taller.")],
    "frases_detector": [tr("Detector: policía {donde}.")],
    "frases_rueda_tiro": [tr("¡Un disparo te revienta una rueda! El coche tira hacia un lado y corre menos. En un taller te la cambian.")],
    "frases_antibalas": [tr("Una bala da en una rueda y rebota: tus neumáticos aguantan.")],
    "frases_oculto_salva": [tr("El agente registra el vehículo y no da con el compartimento oculto: lo que llevas sigue a salvo.")],
    "frases_oculto_falla": [tr("El agente golpea el panel, suena a hueco y abre el compartimento oculto.")],
}, cero=("petardeo_prob", "rueda_tiro_pct", "nitro_espera"))

# Los efectos que el taller no ofrece como una mejora más: el claxon se elige de oído y el nitro, además, se recarga.
ESPECIALES = ("claxon", "nitro")
CLAXONES_SERIE = [{"id": "serie", "nombre": tr("Claxon de serie"), "sonido": "claxon", "precio": 0, "desc": tr("El de siempre.")}]
CLAXONES = list(CLAXONES_SERIE)


def configurar(datos):
    lista = [x for x in (datos.get("claxones") or []) if isinstance(x, dict) and x.get("id") and x.get("sonido")]
    CLAXONES[:] = [{"id": str(x["id"]), "nombre": str(x.get("nombre") or x["id"]), "sonido": str(x["sonido"]), "precio": max(0, int(x.get("precio", 0) or 0)),
                    "desc": str(x.get("desc") or "")} for x in lista] or list(CLAXONES_SERIE)


def _mejoras(v):
    return getattr(v, "mejoras", None) or {}


def ident_efecto(cual):
    """El identificador de la primera mejora con ese efecto, o None."""
    return next((k for k, m in sistemas.MEJORAS.items() if m["efecto"] == cual), None)


def claxon_elegido(v):
    """El claxon que lleva montado el vehículo, o None si lleva el suyo."""
    k = ident_efecto("claxon")
    n = int(_mejoras(v).get(k, 0) or 0) if k else 0
    return CLAXONES[n - 1] if 0 < n <= len(CLAXONES) else None


def cargas_totales(v):
    return sistemas.nivel_efecto(v, "nitro") * AJ.entero("nitro_cargas")


def cargas(v):
    return max(0, cargas_totales(v) - int(_mejoras(v).get("nitro_usado", 0) or 0))


def mantener_nitro(p):
    """Las botellas instaladas del jugador permanecen llenas con su opción local."""
    v = p.j.veh
    if v is not None and p.truco("nitro_infinito") and cargas_totales(v) > 0:
        v.mejoras = dict(_mejoras(v), nitro_usado=0)


def tiene(v, efecto):
    return sistemas.nivel_efecto(v, efecto) > 0


def resumen_mejora(v, k, n):
    """Cómo se dice una mejora en el resumen del vehículo."""
    m = sistemas.MEJORAS[k]
    if m["efecto"] == "claxon":
        c = claxon_elegido(v)
        return tr("claxon: {nombre}").format(nombre=c["nombre"].lower()) if c else tr("claxon de serie")
    if m["efecto"] == "nitro":
        return tr('{lower} nivel {n}, con {c} de {t} cargas').format(lower=tr(m['nombre']).lower(), n=n, c=cargas(v), t=cargas_totales(v))
    return tr('{lower} nivel {n}').format(lower=(tr(m['nombre']).lower()), n=(n))


# ====================================================================== el taller
def ofrecidas(p, modelo):
    """Las mejoras que el taller monta en un vehículo de ese modelo: a lo que vuela, solo las que valen para aeronaves; la
    seguridad contra el robo, solo con los robos de vehículos. Los barcos no pasan por el taller: tienen el astillero."""
    if modelo.get("barco"):
        return []
    robos = robo_vehiculos.activo(p)
    return [k for k, m in sistemas.MEJORAS.items()
            if (m.get("aeronaves") or not modelo.get("vuela")) and (robos or m["efecto"] not in robo_vehiculos.SEGURIDAD)]


def al_maximo(p, modelo, mejoras):
    """Las mejoras de un vehículo de ese modelo con todas las del taller en su nivel más alto. El claxon se queda el que
    lleva, que se elige de oído, y el nitro sale recargado."""
    nuevas = {k: n for k, n in dict(mejoras or {}).items() if k != "nitro_usado"}
    for k in ofrecidas(p, modelo):
        if sistemas.MEJORAS[k]["efecto"] != "claxon":
            nuevas[k] = sistemas.niveles(k)
    return nuevas


def opciones_taller(p, v, k, Opcion, comprar, texto):
    """Las opciones del taller para el claxon y el nitro."""
    app = p.app
    m = sistemas.MEJORAS[k]
    if m["efecto"] == "claxon":
        def f():
            c = claxon_elegido(v)
            return tr("Elegir el claxon de oído. Llevas: {nombre}").format(nombre=c["nombre"] if c else tr("el de serie"))
        return [Opcion(f, lambda: menu_claxon(p, v, k), ayuda=tr(m["desc"]) + tr(" Se oyen todos antes de elegir: flecha derecha o izquierda lo hace sonar, e Intro te deja montarlo."))]
    ops = [Opcion(texto, comprar, ayuda=tr(m["desc"]) + tr(" Cada nivel da {n} cargas. Al volante se usa con la tecla S.").format(n=AJ.entero("nitro_cargas")))]

    def recargar():
        faltan = cargas_totales(v) - cargas(v)
        if cargas_totales(v) <= 0:
            app.decir(tr("Este vehículo no lleva nitro: monta antes el primer nivel."), True)
        elif faltan <= 0:
            app.decir(tr("El nitro está lleno."), True)
        elif p.pagar(faltan * AJ.entero("nitro_recarga")):
            mej = dict(_mejoras(v))
            mej.pop("nitro_usado", None)
            sistemas.poner(v, mej)
            p.son("nitro", cat="interfaz", vol=0.5)
            app.decir(tr("Nitro recargado: {n} cargas.").format(n=cargas(v)), True)

    ops.append(Opcion(lambda: tr("Recargar el nitro: {c} de {t} cargas. Cada una, {precio} euros").format(c=cargas(v), t=cargas_totales(v), precio=AJ.entero("nitro_recarga")), recargar,
                      ayuda=tr("Llena las botellas de nitro de este vehículo. Solo pagas las cargas que faltan.")))
    return ops


def menu_claxon(p, v, k):
    """Los claxones, para oírlos y montar uno."""
    from .menus import Menu
    from .menus import Opcion
    app = p.app

    def oir(c):
        def f(_delta=0):
            p.son(c["sonido"], vol=0.8, cat="interfaz")
        return f

    def montar(n, c):
        def f():
            actual = claxon_elegido(v)
            if actual is c or (actual is None and n == 1 and c["precio"] == 0):
                app.decir(tr("Ya llevas este claxon."), True)
                return
            if v.tag:
                app.son("error")
                app.decir(p.motivo_ajeno(v), True)
                return
            if not p.pagar(c["precio"]):
                return
            mej = dict(_mejoras(v))
            mej[k] = n
            sistemas.poner(v, mej)
            suyo = not p.es_mio(v) and p.hacer_mio(v, callar=True)
            v.robado = False
            p.son(c["sonido"], vol=0.8)
            app.cerrar(menu)
            app.decir(tr("Claxon montado: {nombre}. Suena con la H.").format(nombre=c["nombre"])
                      + (tr(' {nombre} queda a tu nombre: no desaparece aunque lo dejes en la calle, y lo tienes en el móvil, en Mis vehículos.').format(nombre=(v.nombre)) if suyo else ""), True)
        return f
    ops = [Opcion(tr("{nombre}: {precio} euros").format(nombre=c["nombre"], precio=c["precio"]) if c["precio"] else c["nombre"], montar(n, c), ajuste=oir(c), callado=True,
                  ayuda=(c["desc"] + " " if c["desc"] else "") + tr("Flecha derecha o izquierda lo hace sonar. Intro lo monta."))
           for n, c in enumerate(CLAXONES, 1)]
    menu = Menu(app, tr("Claxones"), ops, intro=tr("Flecha derecha o izquierda hace sonar el claxon de cada opción, e Intro lo monta"))
    app.abrir(menu)


# ====================================================================== al volante
class Tuneo:
    """Mixin de Partida."""

    def tuneo_iniciar(self):
        self._escape_canal = None
        self._nitro_t = 0.0
        self._t_nitro_usado = -99.0
        self._turbo_carga = 0.0
        self._acelerando = False
        self._t_detector = 0.0
        self._t_detector_voz = -99.0
        self._oculto = None              # (momento, lo escondió o no): un cacheo se decide una vez

    def claxon_de(self, v):
        c = claxon_elegido(v)
        return c["sonido"] if c else v.modelo.get("claxon", "claxon")

    def usar_nitro(self):
        """La tecla S al volante."""
        mantener_nitro(self)
        v = self.j.veh
        if v is None:
            return
        if not tiene(v, "nitro"):
            self.son("error", cat="interfaz")
            return self.decir(AJ.frase("frases_nitro_sin"), True)
        if v.modelo.get("vuela") or getattr(v, "motor_apagado", False) or getattr(v, "seco", False):
            self.son("error", cat="interfaz")
            return self.decir(tr("Ahora no se puede usar el nitro."), True)
        if self._nitro_t > 0 or self.t - self._t_nitro_usado < AJ("nitro_espera"):
            return
        if cargas(v) <= 0:
            self.son("error", cat="interfaz")
            return self.decir(AJ.frase("frases_nitro_vacio"), True)
        if v.vel * 3.6 < AJ("nitro_minima"):
            self.son("error", cat="interfaz")
            return self.decir(tr("Arranca antes: el nitro empuja cuando ya vas rodando."), True)
        mej = dict(_mejoras(v))
        mej["nitro_usado"] = 0 if self.truco("nitro_infinito") else int(mej.get("nitro_usado", 0) or 0) + 1
        v.mejoras = mej
        self._nitro_t = AJ("nitro_segundos")
        self._t_nitro_usado = self.t
        self.son("nitro", vol=0.9)
        self.app.vibrar(0.8, 0.6, int(AJ("nitro_segundos") * 1000))
        self.decir(AJ.frase("frases_nitro", cargas=cargas(v)), True)

    def factor_nitro(self, v):
        return 1.0 + sistemas.efecto(v, "nitro") if self._nitro_t > 0 and v is self.j.veh else 1.0

    def tuneo_paso(self, v, dt, teclas):
        """Cada fotograma al volante, antes del tope de velocidad: el nitro empuja, el turbo sopla, el escape ruge y el detector pita."""
        if self._nitro_t > 0:
            self._nitro_t -= dt
            v.vel += AJ("nitro_acel") * dt
        acelera = pygame.K_UP in teclas
        if acelera and v.vel > 0:
            self._turbo_carga += dt
        elif self._acelerando and not acelera:                  # sueltas el acelerador
            if tiene(v, "turbo") and self._turbo_carga >= AJ("turbo_carga") and v.vel * 3.6 >= AJ("turbo_velocidad"):
                self.son("turbo", vol=0.6)
            if tiene(v, "deportivo") and v.vel * 3.6 >= AJ("petardeo_velocidad") and random.random() * 100 < AJ("petardeo_prob"):
                self.son("petardeo", vol=0.7)
            self._turbo_carga = 0.0
        self._acelerando = acelera
        if tiene(v, "deportivo") and v.canal is not None:
            vol = AJ("escape_volumen") * (1.0 + sistemas.efecto(v, "deportivo"))
            if self._escape_canal is None:
                self._escape_canal = self.son("motor_escape_deportivo", bucle=True, vol=vol, tono=0.6)
            self._escape_canal.volumen(vol * (0.7 + (0.3 if acelera else 0.0)))
            self._escape_canal.tono(v.modelo["tono"] * (0.55 + 1.1 * abs(v.vel) / max(1.0, v.modelo["vel_max"])))
        elif self._escape_canal is not None:
            self._parar_escape()
        if tiene(v, "detector") and self.mundo.tipo != "mar" and self.cfg["detector_aviso"] != "no":
            self._detector(v, dt)

    def _parar_escape(self):
        if self._escape_canal is not None:
            self._escape_canal.parar()
            self._escape_canal = None

    def actualizar_tuneo(self, dt):
        """Cada fotograma: sin vehículo, o con el motor parado, el escape deportivo deja de sonar."""
        mantener_nitro(self)
        v = self.j.veh
        if self._escape_canal is not None and (v is None or v.canal is None or not tiene(v, "deportivo")):
            self._parar_escape()
        if v is None:
            self._nitro_t = 0.0

    def _detector(self, v, dt):
        self._t_detector -= dt
        if self._t_detector > 0:
            return
        radio = AJ("detector_radio") * (1.0 + sistemas.efecto(v, "detector"))
        cerca = [(e.dist(v.x, v.y), e.x, e.y) for e in self.personas if e.tipo == "policia" and not e.muerto]
        cerca += [(o.dist(v.x, v.y), o.x, o.y) for o in self.vehiculos if o is not v and not o.muerto and self.es_patrulla(o)]
        cerca = [c for c in cerca if c[0] <= radio]
        if not cerca:
            self._t_detector = 0.4
            return
        d, x, y = min(cerca)
        rel = M.norm180(M.rumbo_a(x - v.x, y - v.y) - v.rumbo)
        aviso = self.cfg["detector_aviso"]                   # pitido, voz o los dos (Opciones, 1.8.4, foro)
        if aviso != "voz":
            self.son("detector_radar", cat="interfaz", vol=0.55, pan=max(-1.0, min(1.0, rel / 90.0)), tono=1.0 + 0.4 * (1.0 - d / radio))
        self._t_detector = max(0.25, 1.6 * d / radio)
        if aviso != "pitido" and self.t - self._t_detector_voz >= AJ("detector_cada"):
            self._t_detector_voz = self.t
            self.decir(AJ.frase("frases_detector", donde=self.situar(x, y, "").lstrip(", ")))

    # ------------------------------------------------------------------ disparos y cacheos
    def tiro_a_ruedas(self, v):
        """Una bala ha dado en tu vehículo: a veces, en una rueda."""
        if v is None or self.truco_veh_intacto(v) or v.modelo.get("vuela") or v.modelo.get("barco") or getattr(v, "pinchada", False):
            return
        if random.random() * 100 >= AJ("rueda_tiro_pct"):
            return
        if tiene(v, "antibalas"):
            if self.t - getattr(self, "_t_antibalas", -99) > 20:
                self._t_antibalas = self.t
                self.decir(AJ.frase("frases_antibalas"))
            return
        v.pinchada = True
        v.reventada = True                                       # se nota aunque no juegues con averías
        self.son("pinchazo", xy=(v.x, v.y))
        self.app.vibrar(0.7, 0.2, 400)
        self.decir(AJ.frase("frases_rueda_tiro"))

    def oculto_esconde(self):
        """¿Esconde el compartimento oculto lo que llevas ante un cacheo? Solo yendo en tu vehículo con compartimento, o a
        su lado. Se decide una vez por cacheo: lo mismo vale luego al detenerte. El contrabando puede preguntarlo igual."""
        if self._oculto is not None and self.t - self._oculto[0] < AJ("oculto_recuerda"):
            return self._oculto[1]
        v = self.j.veh or self.tu_vehiculo(15)
        nivel = sistemas.efecto(v, "oculto") if v is not None else 0.0
        if nivel <= 0:
            return False
        sale = random.random() < min(0.95, nivel)
        self._oculto = (self.t, sale)
        return sale

    def oculto_cacheo(self, lleva):
        """Lo que encuentra el agente que te cachea, con el compartimento oculto de por medio. Dice lo que pasa."""
        v = self.j.veh or self.tu_vehiculo(15)
        if not lleva or v is None or not tiene(v, "oculto"):
            return lleva
        if self.oculto_esconde():
            self.son("compartimento", cat="interfaz", vol=0.6)
            self.decir(AJ.frase("frases_oculto_salva"))
            return ""
        self.decir(AJ.frase("frases_oculto_falla"))
        return lleva


def ofrecidas(p, modelo):
    """Las mejoras que el taller monta en un vehículo de ese modelo: a lo que vuela, solo las que valen para aeronaves; la
    seguridad contra el robo, solo con los robos de vehículos. Los barcos no pasan por el taller: tienen el astillero."""
    if modelo.get("barco"):
        return []
    # Sin partida, una consulta de prestaciones solo puede exigir las mejoras incondicionales.
    robos = p is not None and robo_vehiculos.activo(p)
    return [k for k, m in sistemas.MEJORAS.items()
            if (m.get("aeronaves") or not modelo.get("vuela")) and (robos or m["efecto"] not in robo_vehiculos.SEGURIDAD)]


def al_maximo(p, modelo, mejoras):
    """Las mejoras de un vehículo de ese modelo con todas las del taller en su nivel más alto. El claxon se queda el que
    lleva, que se elige de oído, y el nitro sale recargado."""
    nuevas = {k: n for k, n in dict(mejoras or {}).items() if k != "nitro_usado"}
    for k in ofrecidas(p, modelo):
        if sistemas.MEJORAS[k]["efecto"] != "claxon":
            nuevas[k] = sistemas.niveles(k)
    return nuevas
