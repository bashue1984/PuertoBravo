"""Rodear lo que estorba, cruzar sin que te atropellen y que el GPS espere al acabar un desvío. Subsistema p.sis.rodeos.

- Caminando solo con la U (opción «rodear_a_pie»): si un edificio corta el paso, busca por dónde se rodea y sigue. Solo
  busca al quedarse parado o al no avanzar, no en cada fotograma. Con parar, te avisa y te para, como antes.
- En la conducción asistida y con el piloto del GPS (opción «rodear_parados»): el coche parado en tu carril se adelanta por
  la izquierda si cabe antes del cruce y no viene nadie de frente. Las colas de un semáforo no se adelantan. Se mira unas
  cuatro veces por segundo. La A y la D mandan siempre.
- Al cruzar a pie (viene): caminando solo se miran los dos carriles, no solo el de tu lado. Andando tú, con la opción
  «cruzar_aviso», se avisa antes de bajar a la calzada, y con parar, no te deja bajar mientras viene alguien; corriendo, sí.
- Al acabar un desvío (opción «gps_tras_desvio»): el GPS sigue hacia lo de antes, espera unos segundos o espera a la G.

Los números y las frases, en evolucion.json, sección rodeos.
"""
import heapq
import math

import pygame

from . import atascos
from . import mundo as M
from .ajustes import Ajustes
from .i18n import tr
from .subsistemas import Subsistema, registrar

AJ = Ajustes("rodeos", {
    "atasco_pie": 0.6, "sin_avanzar": 4.0, "malla": 1.5, "celdas_max": 5000, "intentos": 3, "intentos_segundos": 40,
    "parado_segundos": 1.5, "ver_metros": 28, "pasar_metros": 8, "frente_margen": 8,
    "cerca_segundos": 4.5, "lejos_margen": 0.8, "bordillo_max": 20, "aviso_metros": 1.8, "aviso_cada": 4, "gps_pausa": 20,
}, {
    "frases_rodeo_pie": [tr("Hay un obstáculo: lo rodeas.")],
    "frases_rodeo_coche": [tr("Adelantas por la izquierda: {vehiculo}, sin moverse.")],
    "frases_rodeo_piloto": [tr("{quien} adelanta por la izquierda: {vehiculo}, sin moverse.")],
    "frases_cruzar": [tr("Viene un vehículo {lado}: espera antes de cruzar.")],
    "frases_cruzar_parar": [tr("Viene un vehículo {lado}: te paras en el bordillo. Corriendo cruzas igual.")],
    "frases_gps_espera": [tr("El GPS espera. Con la G sigue hacia {nombre}.")],
    "frases_gps_pausa": [tr("En un momento, el GPS sigue hacia {nombre}.")],
})
FLECHAS = (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT)


def camino_a_pie(m, x0, y0, x1, y1, malla, celdas_max):
    """Los puntos para ir andando de un sitio a otro sin atravesar nada, o hasta lo más cerca que se pueda. [] si no hay
    manera de acercarse. La calzada y las vías cuestan más: se prefiere la acera."""
    coste = {}

    def cuesta(c):
        k = coste.get(c)
        if k is None:
            x, y = x0 + c[0] * malla, y0 + c[1] * malla
            s = m.superficie(x, y)
            k = coste[c] = 0.0 if s in ("pared", "fuera", "agua") else 4.0 if m.sobre_vias(x, y) else 1.8 if s == "calzada" else 1.0
        return k
    meta = (round((x1 - x0) / malla), round((y1 - y0) / malla))

    def falta(c):
        return math.hypot(c[0] - meta[0], c[1] - meta[1])
    ini = (0, 0)
    gasto, de, hechos, cola = {ini: 0.0}, {ini: None}, set(), [(falta(ini), ini)]
    mejor = ini
    while cola and len(hechos) < celdas_max:
        _, c = heapq.heappop(cola)
        if c in hechos:
            continue
        hechos.add(c)
        if falta(c) < falta(mejor):
            mejor = c
        if c == meta:
            break
        for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            n = (c[0] + ax, c[1] + ay)
            k = cuesta(n)
            if not k or n in hechos or (ax and ay and not (cuesta((c[0] + ax, c[1])) and cuesta((c[0], c[1] + ay)))):
                continue
            g = gasto[c] + k * (1.414 if ax and ay else 1.0)
            if g < gasto.get(n, 1e18):
                gasto[n], de[n] = g, c
                heapq.heappush(cola, (g + falta(n), n))
    if falta(mejor) > falta(ini) - 1.5:
        return []
    celdas = []
    while mejor is not None:
        celdas.append(mejor)
        mejor = de[mejor]
    celdas.reverse()
    puntos = [celdas[k] for k in range(1, len(celdas)) if k == len(celdas) - 1                      # solo donde se tuerce
              or (celdas[k][0] - celdas[k - 1][0], celdas[k][1] - celdas[k - 1][1]) != (celdas[k + 1][0] - celdas[k][0], celdas[k + 1][1] - celdas[k][1])]
    return [(x0 + a * malla, y0 + b * malla) for a, b in puntos]


@registrar
class Rodeos(Subsistema):
    nombre = "rodeos"

    def __init__(self, p):
        super().__init__(p)
        self.puntos = []                                         # a pie: por dónde se rodea
        self._meta = None                                        # adónde iba el paseo al empezar el rodeo
        self._avance = None                                      # [lo más cerca de la meta que has estado, segundos sin mejorarlo]
        self._veces = []                                         # los últimos rodeos: (cuándo, x, y)
        self._fallo = None                                       # donde ya se ha visto que no hay manera
        self.adelanta = None                                     # en coche: {"vehs", "dir"}
        self._t_mirar = 0.0
        self._quieto = (None, 0.0)                               # el parado de delante y desde cuándo
        self._vistos = {}                                        # lo que avanza de verdad cada vehículo que viene
        self._t_cruce, self._t_aviso, self._bordillo = 0.0, -99.0, None

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)

    # ------------------------------------------------------------------ a pie, caminando solo
    def objetivo(self, x, y, dt):
        """El punto al que va el paseo ahora: el del rodeo, si hay uno a medias, o el de la ruta."""
        j = self.p.j
        if self._meta is None or math.hypot(x - self._meta[0], y - self._meta[1]) > 3:
            self._meta, self.puntos, self._avance, self._fallo = (x, y), [], None, None
        while self.puntos and math.hypot(self.puntos[0][0] - j.x, self.puntos[0][1] - j.y) < 0.8:
            self.puntos.pop(0)
            self._avance = None
        ox, oy = self.puntos[0] if self.puntos else (x, y)
        d = math.hypot(ox - j.x, oy - j.y)
        if self._avance is None or d < self._avance[0] - 0.5:
            self._avance = [d, 0.0]
        else:
            self._avance[1] += dt
        return ox, oy

    def espera(self):
        """El paseo espera en el bordillo o ante la vía: no es un atasco."""
        if self._avance:
            self._avance[1] = 0.0

    def rodear(self, parado):
        """Con el paseo parado estos segundos, o dando vueltas sin avanzar, busca por dónde se rodea. True si sigue."""
        p, j = self.p, self.p.j
        vueltas = self._avance is not None and self._avance[1] > AJ("sin_avanzar")
        if p.cfg["rodear_a_pie"] != "rodear" or self._meta is None or not (parado > AJ("atasco_pie") or vueltas):
            return False
        if self._fallo and math.hypot(j.x - self._fallo[0], j.y - self._fallo[1]) < 2:
            return False
        self._veces = [v for v in self._veces if p.t - v[0] < AJ("intentos_segundos") and math.hypot(v[1] - j.x, v[2] - j.y) < 12]
        puntos = [] if len(self._veces) >= AJ("intentos") else camino_a_pie(p.mundo, j.x, j.y, *self._meta, AJ("malla"), AJ.entero("celdas_max"))
        if not puntos:
            self._fallo = (j.x, j.y)
            return False
        if not self._veces:
            p.decir(AJ.frase("frases_rodeo_pie"))
        self._veces.append((p.t, j.x, j.y))
        self.puntos, self._avance = puntos, None
        return True

    # ------------------------------------------------------------------ cruzar a pie
    def viene(self, nx, ny, lejano=True):
        """El vehículo que llegaría al paso (nx, ny) mientras cruzas, o None: por el carril de tu lado, en pocos segundos; por
        el otro, antes de que te dé tiempo a dejarlo atrás. Se mira lo que avanza de verdad, no solo la velocidad que dice
        llevar: uno atascado contra algo, o parado con el motor en marcha, no viene, y no se le espera para siempre."""
        p, j = self.p, self.p.j
        mx, my = nx - j.x, ny - j.y
        n = math.hypot(mx, my) or 1.0
        mx, my = mx / n, my / n
        a_pie = 6.0 if p.corriendo_ahora() else 2.6
        vistos, ahora = self._vistos, p.t
        self._vistos = nuevos = {}
        sale = None
        for v in p.vehiculos:
            if v is j.veh or abs(getattr(v, "vel", 0.0)) < 1.0:
                continue
            rx, ry = nx - v.x, ny - v.y
            alcance = max(60.0, abs(v.vel) * 6.0)                  # uno muy rápido (una moto deportiva) llega desde más lejos
            if rx * rx + ry * ry > alcance * alcance:
                continue
            x0, y0, t0, real = vistos.get(id(v)) or (v.x, v.y, ahora, abs(v.vel))
            if ahora - t0 >= 0.5:                                # cada medio segundo, cuánto ha avanzado de verdad
                x0, y0, t0, real = v.x, v.y, ahora, math.hypot(v.x - x0, v.y - y0) / (ahora - t0)
            nuevos[id(v)] = (x0, y0, t0, real)
            vel = min(abs(v.vel), real)
            if vel < 0.5 or sale is not None:
                continue
            r = math.radians(v.rumbo)
            hx, hy = math.sin(r), math.cos(r)
            if v.vel < 0:
                hx, hy = -hx, -hy
            delante = rx * hx + ry * hy                          # cuánto le falta para llegar a la altura del paso
            lado = abs(rx * hy - ry * hx)                         # a qué distancia pasa del paso
            if delante <= -3:
                continue
            if lado < 5:
                if delante / vel < AJ("cerca_segundos"):
                    sale = v
            elif lejano and lado < 10.5 and abs(hx * mx + hy * my) < 0.5 and -(rx * mx + ry * my) > 0 \
                    and delante / vel < (lado + 2.0) / a_pie + AJ("lejos_margen"):
                sale = v                                         # el otro carril de la calle que cruzas: llega antes de que salgas de él
        return sale

    def bordillo(self, nx, ny):
        """Caminando solo, a punto de bajar a la calzada: ¿hay que esperar? Con tráfico que no para de pasar, al rato se
        cruza en cuanto queda libre el carril de tu lado."""
        ahora = self.p.t
        if self._bordillo is None or ahora - self._bordillo[1] > 1.0:
            self._bordillo = [ahora, ahora]
        si = self.viene(nx, ny, lejano=ahora - self._bordillo[0] < AJ("bordillo_max")) is not None
        if si:
            self._bordillo[1] = ahora
        return si

    def olvidar_trafico(self):
        self._vistos = {}

    def _a_punto(self, x, y):
        """¿Está ese punto en la calzada, estando tú todavía fuera de ella?"""
        m, j = self.p.mundo, self.p.j
        return m.tipo not in ("mar", "recinto") and m.superficie(x, y) == "calzada" and m.superficie(j.x, j.y) != "calzada"

    def _por_donde(self, v):
        j = self.p.j
        g = M.norm180(M.rumbo_a(v.x - j.x, v.y - j.y) - j.rumbo)
        return tr("de frente") if abs(g) < 30 else tr("por detrás") if abs(g) > 150 else tr("por la derecha") if g > 0 else tr("por la izquierda")

    def _aviso_cruce(self, dt):
        """Andando tú, el aviso antes de bajar a la calzada si viene alguien. Cinco veces por segundo como mucho."""
        p, j = self.p, self.p.j
        self._t_cruce -= dt
        if self._t_cruce > 0:
            return
        self._t_cruce = 0.2
        if p.cfg["cruzar_aviso"] == "no" or j.veh or j.estrellas or getattr(p, "paseo_auto", False) or p.t - self._t_aviso < AJ("aviso_cada") \
                or not any(k in p.app.teclas for k in FLECHAS) or p.app.pila[-1:] != [p]:
            return
        dx, dy = self._hacia()
        x, y = j.x + dx * AJ("aviso_metros"), j.y + dy * AJ("aviso_metros")
        v = self.viene(x, y) if self._a_punto(x, y) else None
        if v is not None:
            self._t_aviso = p.t
            p.app.vibrar(0.3, 0.3, 120)
            p.decir(AJ.frase("frases_cruzar_parar" if p.cfg["cruzar_aviso"] == "parar" else "frases_cruzar", lado=self._por_donde(v)), True)

    def _hacia(self):
        """Hacia dónde caminas con las flechas: en brújula, adonde miras; con giros, adelante o hacia atrás."""
        p = self.p
        r = math.radians(p.j.rumbo)
        s = -1 if p.cfg["movimiento"] != "brujula" and pygame.K_DOWN in p.app.teclas and pygame.K_UP not in p.app.teclas else 1
        return math.sin(r) * s, math.cos(r) * s

    def retiene(self, nx, ny):
        """Andando tú, con la opción en parar: ¿no se baja a la calzada porque viene alguien? Corriendo se cruza igual."""
        p = self.p
        if p.cfg["cruzar_aviso"] != "parar" or p.j.estrellas or p.corriendo_ahora() or not self._a_punto(nx, ny):
            return False
        v = self.viene(nx, ny)
        if v is None:
            return False
        if p.t - self._t_aviso > AJ("aviso_cada"):
            self._t_aviso = p.t
            p.decir(AJ.frase("frases_cruzar_parar", lado=self._por_donde(v)), True)
        return True

    # ------------------------------------------------------------------ en coche
    def lateral(self, v, dt, teclas):
        """Lo que se separa del centro de su carril la conducción asistida: -6, el carril de la izquierda, al adelantar."""
        p = self.p
        modo = p.cfg["rodear_parados"]
        if modo == "no" or (modo == "piloto" and not p.piloto_completo()) or v.modelo.get("vuela") or v.modelo.get("barco"):
            self.adelanta = None
            return 0.0
        self._t_mirar -= dt
        if self._t_mirar <= 0:
            self._t_mirar = 0.25
            if self.adelanta is None:
                self._empezar(v, teclas)
            elif not self._sigue(v):
                self.adelanta = None
        return -6.0 if self.adelanta else 0.0

    def _ejes(self, v):
        """La función que da (metros por delante, metros a la derecha del centro de tu carril) de cualquier cosa."""
        m = self.p.mundo
        dx, dy = M.DIRS[v.dir]
        if dx == 0:
            c = m.carril("V", m._idx(v.x, m.NX), v.dir)
            return lambda q: ((q.y - v.y) * dy, (q.x - c) * dy)
        c = m.carril("H", m._idx(v.y, m.NY), v.dir)
        return lambda q: ((q.x - v.x) * dx, (c - q.y) * dx)

    def _sigue(self, v):
        """¿Queda alguno por pasar? Si arranca estando aún detrás de él, o has torcido, vuelves a tu carril."""
        p, a = self.p, self.adelanta
        if v.dir != a["dir"]:
            return False
        ejes = self._ejes(v)
        quedan = [(ejes(o)[0], o) for o in a["vehs"] if o in p.vehiculos and not o.muerto]
        quedan = [(d, o) for d, o in quedan if d > -6.5]
        return bool(quedan) and not all(d > 6 and abs(o.vel) > 1.5 for d, o in quedan)

    def _estorba(self, o):
        """¿Es un vehículo que se puede adelantar? No lo que persigues, ni quien para por ti, ni la fila de un semáforo."""
        p, g = self.p, self.p.gps or {}
        if o is g.get("sigue") or o is g.get("cosa") or o.tag == "objetivo" or o.ia == "huida" or getattr(o, "no_embestir", False):
            return False
        return not atascos._espera_semaforo(p, o)

    def _empezar(self, v, teclas):
        p = self.p
        delante = atascos._delante(p, v, AJ("ver_metros"), 2.3)
        o = delante[1] if delante and abs(delante[1].vel) < 0.5 else None
        if o is None or self._quieto[0] is not o:
            self._quieto = (o, p.t)
            return
        if p.t - self._quieto[1] < AJ("parado_segundos") or not (p.piloto_completo() or pygame.K_UP in teclas or v.vel > 2) or not self._estorba(o):
            return
        ejes = self._ejes(v)
        sitios = [(ejes(q), q) for q in p.vehiculos if q is not v and not q.muerto and not getattr(q, "volando", False) and abs(q.x - v.x) < 120 and abs(q.y - v.y) < 120]
        fin, fila = delante[0], [o]
        for (a, lat), q in sorted(((e, q) for e, q in sitios if abs(e[1]) < 2.3 and e[0] > delante[0]), key=lambda e: e[0]):
            if a - fin > 14:
                break                                            # entre los dos hay sitio para volver al carril
            if abs(q.vel) >= 0.5 or not self._estorba(q):
                return                                           # el de delante se mueve: es una retención, no un coche parado
            fin = a
            fila.append(q)
        largo = fin + AJ("pasar_metros")
        if largo > atascos._hasta_el_cruce(v):
            return                                               # no da tiempo a volver a tu carril antes del cruce
        if p.gps and p.piloto_completo():
            x, y = p.destino_en_calzada(p.gps)
            if math.hypot(x - v.x, y - v.y) < largo + 6:
                return                                           # se para antes de llegar a él, o justo detrás
        tarda = largo / max(abs(v.vel), 5.0) + 1.0
        for (a, lat), q in sitios:
            if -8.8 < lat < -3.2 and a > -6:
                de_frente = abs(q.vel) if abs(q.vel) >= 0.5 and q.dir == (v.dir + 2) % 4 else 0.0
                if a < largo + de_frente * tarda + AJ("frente_margen"):
                    return
        if any(not q.muerto and -3 < ejes(q)[0] < largo and -8.5 < ejes(q)[1] < -2.5 for q in p.personas):
            return
        self.adelanta = {"vehs": fila, "dir": v.dir}
        p.son("intermitente", xy=(v.x, v.y), vol=0.5)
        nombre = str(getattr(o, "nombre", "") or tr("un coche")).lower()
        if p.piloto_completo():
            p.decir(AJ.frase("frases_rodeo_piloto", quien=atascos._quien(p), vehiculo=nombre), canal="gps")
        else:
            p.decir(AJ.frase("frases_rodeo_coche", vehiculo=nombre))

    # ------------------------------------------------------------------ el GPS al acabar un desvío
    def tras_desvio(self, antes, encadena):
        """Acabado un desvío, lo que se dice del destino que esperaba debajo, y si el GPS se calla hasta que tú digas."""
        p, modo = self.p, self.p.cfg["gps_tras_desvio"]
        if modo == "seguir" or encadena:
            antes.pop("espera", None)
            return tr("El GPS vuelve a {nombre}.").format(nombre=antes["nombre"])
        antes["espera"] = True if modo == "esperar" else p.t + AJ("gps_pausa")
        if getattr(p, "paseo_auto", False):
            p.parar_paseo()
        if not getattr(p, "piloto_en_pausa", False) and p.pausar_piloto(antes["nombre"]):
            return ""                                            # ya ha dicho adónde iría y con qué tecla sigue
        return AJ.frase("frases_gps_espera" if modo == "esperar" else "frases_gps_pausa", nombre=antes["nombre"])

    def gps_callado(self, g):
        """¿Está el GPS esperando? Con la pausa, al acabarse sigue solo."""
        if g.get("espera") is True or self.p.t < g["espera"]:
            return True
        self.reanudar()
        return False

    def reanudar(self, callar=False):
        """La G, la U o la Y: el GPS deja de esperar y dice por dónde se va. False si no esperaba."""
        p, g = self.p, self.p.gps
        if not g or not g.pop("espera", None):
            return False
        if not callar:
            p.app.son("notificacion")
            p.decir(tr("El GPS sigue hacia {nombre}.").format(nombre=g["nombre"]), canal="gps")
            p._recalcular_gps()
            if p.gps:
                p.repetir_gps_suave()
        return True

    def _al_tiempo(self, minutos=0.0, dt=0.0):
        self._aviso_cruce(dt)
        if not getattr(self.p, "paseo_auto", False) and self._meta is not None:
            self._meta, self.puntos, self._avance = None, [], None


def opciones(si_no, lista_p, D):
    """Las opciones, en Movimiento y conducción (opciones_mas.py)."""
    return [
        lista_p("rodear_a_pie", tr("Caminando solo, si hay un obstáculo"), {"rodear": tr("lo rodea"), "parar": tr("se para y te avisa")},
                tr("Al caminar solo con la U. Con lo rodea, que es lo de serie, si un edificio corta el paso busca por dónde seguir. Con se para, como antes: te lo dice y sigues tú con las flechas.")),
        lista_p("rodear_parados", tr("Adelantar solo a los coches parados"), {"siempre": tr("siempre"), "piloto": tr("solo el piloto"), "no": tr("no")},
                tr("En la conducción asistida, cuando hay un vehículo parado en tu carril. Si cabe antes del cruce y no viene nadie de frente, se adelanta por la izquierda y se vuelve al carril. "
                   "A la cola de un semáforo no se la adelanta. Con siempre, que es lo de serie, también cuando conduces tú y aceleras. Con no, se espera detrás, como antes, y adelantas tú con la A.")),
        lista_p("cruzar_aviso", tr("Al cruzar a pie, si viene un vehículo"), {"avisar": tr("avisa"), "parar": tr("avisa y te para en el bordillo"), "no": tr("no dice nada")},
                tr("Andando tú, antes de bajar a la calzada. Con avisa, que es lo de serie, dice por dónde viene. Con te para, además no bajas mientras venga; corriendo cruzas igual, y con la policía detrás también. "
                   "Con no dice nada, como antes. Caminando solo con la U manda la opción de esperar a que pasen los vehículos.")),
        lista_p("gps_tras_desvio", tr("El GPS al acabar un desvío"), {"seguir": tr("sigue hacia el destino de antes"), "pausa": tr("espera unos segundos y sigue"), "esperar": tr("espera a que pulses la G")},
                tr("Al llegar a un objeto, a tu coche o a un sitio que marcaste como desvío. Con sigue, que es lo de serie, el GPS vuelve enseguida al destino de antes. Con las otras dos se calla, para que recojas o "
                   "mires lo que quieras. La G lo reanuda; la U y la Y también.")),
    ]
