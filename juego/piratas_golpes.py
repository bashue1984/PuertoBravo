"""Lo que pasa en el mar con los piratas: los tres golpes de una tripulación, la patrullera que te persigue y el asalto.

- Abordaje: un barco que huye y se oye. Te pones a su costado, igualas la velocidad y decides: por las buenas, a la fuerza (el
  asalto, de oído) o dejarles ir. Si tardas mucho, piden ayuda por la radio.
- Contrabando: recoger unos fardos en un punto y llevarlos a otro, con una patrullera que ronda en medio y que oye a quien va
  deprisa. Despacio, pasas a su lado.
- Rescate de carga: unos bultos a la deriva, cada uno con su sonido, que se van hundiendo. Se recogen llegando despacio. A
  veces hay alguien agarrado a una tabla.

Cada golpe lleva su GPS, suena donde está y dice lo que cambia. No se guardan a medias: al cargar la partida, el golpe se
ha quedado en nada, sin castigo. Los números y las frases, en mar_abierto.json, sección piratas_golpes."""
import math
import random

import pygame

from . import accesibilidad
from . import mundo as M
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .piratas_datos import AJG as AJ, PRESAS, num

TIPOS = ("abordaje", "contrabando", "rescate")


def nombres():
    return {"abordaje": tr("Abordar un barco"), "contrabando": tr("Contrabando de fardos"), "rescate": tr("Recoger carga a la deriva")}


def ayudas():
    return {"abordaje": tr("Un barco que huye. Ponte a su costado, iguala la velocidad y decide: por las buenas, a la fuerza o dejarles ir. Es lo que más da, y lo que más ruido hace."),
            "contrabando": tr("Recoges unos fardos en un punto y los llevas a otro barco. En medio ronda una patrullera que oye a quien va deprisa."),
            "rescate": tr("Bultos que flotan, cada uno con su sonido, y que se van hundiendo. Nadie sale herido.")}


class Blanco:
    """Un punto del mar al que se va: un barco, un bulto... El GPS lo sigue, se mueva o no."""
    no_embestir = True
    muerto = False

    def __init__(self, x, y, nombre, sonido=None, vel=0.0):
        self.x, self.y, self.nombre, self.sonido, self.vel = float(x), float(y), nombre, sonido, float(vel)
        self.rumbo = 0.0
        self.canal = None

    def dist(self, x, y):
        return math.hypot(self.x - x, self.y - y)

    def callar(self):
        if self.canal is not None:
            self.canal.parar()
            self.canal = None


def punto(p, cerca, lejos, desde=None):
    """Un punto de agua a esa distancia (de ti, o de «desde»), dentro del mapa y lejos de las rocas."""
    m = p.mundo
    x, y = desde or p.pos()
    mejor = None
    for _ in range(60):
        a, d = random.uniform(0, 2 * math.pi), random.uniform(cerca, lejos)
        px, py = x + math.sin(a) * d, y + math.cos(a) * d
        if not (100 <= px <= m.ancho - 100 and 100 <= py <= m.alto - 100):
            continue
        if all(m.transitable(px + dx, py + dy) for dx, dy in ((0, 0), (40, 0), (-40, 0), (0, 40), (0, -40))):
            return px, py
        mejor = mejor or ((px, py) if m.transitable(px, py) else None)
    return mejor or m.punto_libre(x + cerca, y)


class Perseguidor:
    """Una lancha que viene a por ti: la guardia costera o piratas. paso() dice «cogido», «perdido» o nada."""

    def __init__(self, s, quien, x, y):
        self.s, self.p, self.quien = s, s.p, quien
        self.b = Blanco(x, y, tr("la patrullera") if quien == "guardia" else tr("la lancha"))
        self.b.canal = s.p.son("guardacostas" if quien == "guardia" else "motor_barco", xy=(x, y), bucle=True, ref=30, maxd=500, vol=0.9)
        self.t = self.t_cerca = 0.0
        self.aviso = self.b.dist(*s.p.pos())

    def fin(self):
        self.b.callar()

    def paso(self, dt):
        p, b = self.p, self.b
        x, y = p.pos()
        v = p.j.veh
        self.t += dt
        d = b.dist(x, y)
        pct = {"suave": AJ("persigue_suave_pct"), "duro": AJ("persigue_duro_pct")}.get(self.s.grado(), AJ("persigue_pct"))
        vel = (float(v.modelo["vel_max"]) if v is not None else 8.0) * pct / 100.0
        if d > 0.01:
            paso = min(d, vel * dt)
            b.x += (x - b.x) / d * paso
            b.y += (y - b.y) / d * paso
            d -= paso
        if b.canal is not None:
            b.canal.mover(b.x, b.y)
        if d <= AJ("persigue_coge"):
            self.t_cerca += dt
            if self.t_cerca >= AJ("persigue_segundos"):
                return "cogido"
        else:
            self.t_cerca = 0.0
        if d >= AJ("persigue_escapa") or self.t >= AJ("persigue_tope"):
            return "perdido"
        for umbral in (200, 120, 60, 30):
            if d <= umbral < self.aviso:
                self.aviso = umbral
                p.decir(AJ.frase("frases_cerca", metros=M.metros(d), donde=p.direccion_txt(b.x, b.y)), prioridad="urgente")
                break
        if d > self.aviso + 80:
            self.aviso = d                                       # se ha alejado: cuando vuelva a acercarse, se dice otra vez
        return None


class Golpe:
    """Lo común: el reloj, el GPS y cómo acaba. Cada golpe pone su paso()."""
    tipo = ""

    def __init__(self, s, prueba=False):
        self.s, self.p, self.prueba = s, s.p, prueba
        self.t = 0.0
        self.gps = None
        self.acabado = False

    def factor(self):
        g = self.s.grado()
        return (AJ("suave_pct") if g == "suave" else AJ("duro_pct") if g == "duro" else 100.0) / 100.0

    def valor(self, a, b):
        azar = AJ("azar_botin_pct") / 100.0
        return int(random.uniform(*sorted((a, b))) * self.factor() * random.uniform(1 - azar, 1 + azar))

    def guiar(self, blanco):
        """El GPS, al blanco. Si tú has marcado otra cosa, lo tuyo manda."""
        p = self.p
        self.gps = p.fijar_gps(blanco.x, blanco.y, blanco.nombre, sigue=blanco, auto=True, callar=True)

    def soltar_gps(self):
        if self.gps is not None and self.p.gps is self.gps:
            self.p.gps = None
        self.gps = None

    def empezar(self):
        raise NotImplementedError

    def paso(self, dt):
        raise NotImplementedError

    def estado_txt(self):
        return ""

    def actualizar(self, dt):
        self.t += dt
        if self.t > AJ("tope_segundos"):
            self.acabar(0, AJ.frase("frases_tarde"))
        else:
            self.paso(dt)

    def callar(self):
        """Se calla lo que suena y se quita el GPS."""
        self.soltar_gps()

    def acabar(self, valor, texto=""):
        if not self.acabado:
            self.acabado = True
            self.callar()
            self.s.fin_golpe(self, int(valor), texto)


class Abordaje(Golpe):
    tipo = "abordaje"

    def empezar(self):
        p = self.p
        nivel = self.s.nivel()
        hay = [x for x in PRESAS if num(x, "desde") <= nivel] or PRESAS[:1]
        self.presa = random.choices(hay, weights=[1.0 + num(x, "desde") for x in hay])[0]
        v = p.j.veh
        vel = min(num(self.presa, "vel", 8), float(v.modelo["vel_max"]) * AJ("presa_ritmo_pct") / 100.0)
        x, y = punto(p, AJ("presa_cerca"), AJ("presa_lejos"))
        self.b = Blanco(x, y, self.presa["nombre"], vel=vel)
        self.b.rumbo = random.uniform(0, 360)
        self.b.canal = p.son("motor_barco", xy=(x, y), bucle=True, ref=18, maxd=450, vol=1.0)
        self.t_vira = random.uniform(AJ("presa_vira_min"), AJ("presa_vira_max"))
        self.t_costado = self.t_consejo = self.t_alarma = 0.0
        self.alerta = self.radio = False
        self.sin_buenas = False
        self.guiar(self.b)
        p.decir(AJ.frase("frases_presa", presa=self.b.nombre, situar=p.situar(x, y, tr("Está"))), prioridad="urgente")

    def callar(self):
        self.b.callar()
        super().callar()

    def _mover(self, dt):
        b, m = self.b, self.p.mundo
        self.t_vira -= dt
        r = math.radians(b.rumbo)
        nx, ny = b.x + math.sin(r) * b.vel * dt, b.y + math.cos(r) * b.vel * dt
        lejos = (nx + math.sin(r) * 60, ny + math.cos(r) * 60)
        borde = not (80 <= lejos[0] <= m.ancho - 80 and 80 <= lejos[1] <= m.alto - 80) or not m.transitable(*lejos)
        if borde or self.t_vira <= 0:
            self.t_vira = random.uniform(AJ("presa_vira_min"), AJ("presa_vira_max"))
            antes = M.cardinal(b.rumbo)
            b.rumbo = (M.rumbo_a(m.ancho / 2 - b.x, m.alto / 2 - b.y) if borde else b.rumbo + random.choice((-1, 1)) * random.uniform(30, 75)) % 360
            if M.cardinal(b.rumbo) != antes and b.dist(*self.p.pos()) < 250:
                self.p.decir(AJ.frase("frases_vira", presa=b.nombre, rumbo=M.cardinal(b.rumbo)))
            if borde:
                return
        if m.transitable(nx, ny):
            b.x, b.y = nx, ny
        if b.canal is not None:
            b.canal.mover(b.x, b.y)

    def paso(self, dt):
        p, b = self.p, self.b
        self._mover(dt)
        v = p.j.veh
        d = b.dist(*p.pos())
        if d > AJ("presa_pierde"):
            self.acabar(0, AJ.frase("frases_presa_pierde", presa=b.nombre))
            return
        if d < AJ("alarma_metros") and not self.radio:
            self.t_alarma += dt
            if self.t_alarma >= AJ("alarma_segundos"):
                self.radio = True
                if random.random() * 100 < AJ("alarma_pct") * self.factor():
                    p.decir(AJ.frase("frases_radio_presa", presa=b.nombre), prioridad="urgente")
                    self.s.llamar_guardia(avisar=False)
        self.t_consejo -= dt
        if d <= AJ("costado_metros"):
            dif = abs(v.vel) - b.vel
            if abs(dif) <= AJ("costado_vel"):
                self.t_costado += dt
                if self.t_costado >= AJ("costado_segundos"):
                    p.son("abordaje", xy=(b.x, b.y), ref=10, maxd=80)
                    self.decidir()
            else:
                self.t_costado = 0.0
                if self.t_consejo <= 0:
                    self.t_consejo = 5.0
                    p.decir(AJ.frase("frases_deprisa" if dif > 0 else "frases_despacio", presa=b.nombre), prioridad="urgente")
        else:
            self.t_costado = 0.0

    def estado_txt(self):
        return self.p.situar(self.b.x, self.b.y, self.b.nombre) + "."

    # ------------------------------------------------------------------ al costado
    def buenas_pct(self):
        return max(5.0, min(95.0, AJ("buenas_pct") + AJ("buenas_fama_pct") * min(50.0, float(self.p.j.reputacion)) + AJ("buenas_rango_pct") * self.s.nivel()
                            - 10 * num(self.presa, "dureza") - (15 if self.radio else 0)))

    def decidir(self):
        """Al costado: el mundo espera mientras eliges."""
        app = self.p.app
        self.t_costado = 0.0

        def con(fn):
            def f():
                app.cerrar(m)
                fn()
            return f
        ops = []
        if not self.sin_buenas:
            ops.append(Opcion(tr("Por las buenas: que entreguen la carga"), con(self.buenas), callado=True,
                              ayuda=tr("Nadie sale herido y da algo menos. Cuanta más fama y más rango tengas, más fácil. Si no quieren, aún puedes elegir otra cosa.")))
        ops += [Opcion(tr("A la fuerza"), con(self.fuerza), callado=True, ayuda=tr("El asalto: te vienen por un lado o de frente y respondes con la flecha de ese lado. Da más, pero te pueden herir y llama la atención.")),
                Opcion(tr("Dejarles ir"), con(self.dejar), callado=True, ayuda=tr("Cortas los cabos y se van. Los vecinos lo sabrán; a la tripulación no le gustará."))]
        m = Menu(app, tr("Al costado. {presa}").format(presa=self.b.nombre), ops, intro=AJ.frase("frases_costado", presa=self.b.nombre), escapable=False)
        app.abrir(m)
        return m

    def botin(self):
        return self.valor(*self.presa["botin"]) if isinstance(self.presa.get("botin"), list) and len(self.presa["botin"]) == 2 else self.valor(500, 1000)

    def buenas(self):
        if random.random() * 100 < self.buenas_pct():
            self.acabar(self.botin() * AJ("buenas_parte_pct") / 100.0, AJ.frase("frases_buenas_si"))
            return
        self.sin_buenas = True
        self.p.decir(AJ.frase("frases_buenas_no"), True)
        self.decidir()

    def fuerza(self):
        dureza = int(num(self.presa, "dureza")) + (1 if self.sin_buenas else 0)
        self.p.app.abrir(Asalto(self.p, self.s, dureza, self.tras_asalto))

    def tras_asalto(self, parte):
        """parte: de 0 a 1, los ataques que has parado."""
        p = self.p
        self.s.herido_tuyo(parte)
        if parte * 100 < AJ("asalto_gana_pct"):
            p.cambiar_reputacion(-1)
            self.acabar(0, AJ.frase("frases_asalto_pierde"))
            return
        p.cambiar_reputacion(2)
        self.acabar(self.botin() * (0.6 + 0.6 * parte), AJ.frase("frases_asalto_gana"))
        if random.random() * 100 < AJ("fuerza_patrulla_pct") * self.factor():
            self.s.llamar_guardia()

    def dejar(self):
        p = self.p
        p.cambiar_ciudadania(1)
        p.cambiar_animo(2)
        self.acabar(-1, AJ.frase("frases_dejas"))


class Contrabando(Golpe):
    tipo = "contrabando"

    def empezar(self):
        p = self.p
        a = punto(p, AJ("fardos_cerca"), AJ("fardos_lejos"))
        b = punto(p, AJ("entrega_cerca"), AJ("entrega_lejos"), a)
        self.a, self.b = Blanco(*a, tr("Los fardos")), Blanco(*b, tr("El barco que espera"))
        self.meta = self.a
        self.centro = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        self.pat = None
        if not self.s.limpio():
            x, y = punto(p, 0, 120, self.centro)
            self.pat = Blanco(x, y, tr("La patrullera"), vel=AJ("ronda_vel"))
            self.pat.canal = p.son("guardacostas", xy=(x, y), bucle=True, ref=25, maxd=450, vol=0.7)
            self.pat.meta = punto(p, 100, 350, self.centro)
        self.t_para = self.t_oye = self.t_son = 0.0
        self.dicho = set()
        self.guiar(self.meta)
        p.decir(AJ.frase("frases_fardos", situar=p.situar(a[0], a[1], tr("Están"))), prioridad="urgente")

    def callar(self):
        if self.pat is not None:
            self.pat.callar()
        super().callar()

    def alcance_oido(self):
        """A cuántos metros te oye la patrullera, según lo deprisa que vayas."""
        return (AJ("oye_base") + AJ("oye_vel") * abs(self.p.j.veh.vel)) * self.factor()

    def _patrulla(self, dt):
        p, q = self.p, self.pat
        mx, my = q.meta
        d = math.hypot(mx - q.x, my - q.y)
        if d < 10:
            q.meta = punto(p, 100, 350, self.centro)
        else:
            nx, ny = q.x + (mx - q.x) / d * q.vel * dt, q.y + (my - q.y) / d * q.vel * dt
            if p.mundo.transitable(nx, ny):
                q.x, q.y = nx, ny
            else:
                q.meta = punto(p, 100, 350, self.centro)
        if q.canal is not None:
            q.canal.mover(q.x, q.y)
        d = q.dist(*p.pos())
        if d > 420:
            self.dicho.discard("patrulla")
        elif d < 330 and "patrulla" not in self.dicho:
            self.dicho.add("patrulla")
            p.decir(AJ.frase("frases_patrulla", metros=M.metros(d), donde=p.direccion_txt(q.x, q.y)), prioridad="urgente")
        if d > self.alcance_oido():
            self.t_oye = max(0.0, self.t_oye - dt)
            if self.t_oye == 0:
                self.dicho.discard("oye")
            return
        self.t_oye += dt
        if "oye" not in self.dicho:
            self.dicho.add("oye")
            p.son("emisora", cat="interfaz", vol=0.6)
            p.decir(AJ.frase("frases_oye"), prioridad="urgente")
        if self.t_oye >= AJ("oye_segundos"):
            q.callar()
            self.pat = None
            p.decir(AJ.frase("frases_descubierto"), prioridad="urgente")
            self.s.llamar_guardia(avisar=False, desde=(q.x, q.y))

    def paso(self, dt):
        p = self.p
        if self.pat is not None:
            self._patrulla(dt)
        self.t_son -= dt
        if self.t_son <= 0:
            self.t_son = 3.0
            p.son("bulto_flota" if self.meta is self.a else "lugar_boya", xy=(self.meta.x, self.meta.y), ref=12, maxd=260)
        if self.meta.dist(*p.pos()) > AJ("carga_metros"):
            self.t_para = 0.0
            self.dicho.discard("para")
            return
        if abs(p.j.veh.vel) > AJ("carga_vel"):
            self.t_para = 0.0
            if "para" not in self.dicho:
                self.dicho.add("para")
                p.decir(AJ.frase("frases_para"), prioridad="urgente")
            return
        if self.t_para <= 0:
            p.son("carga_cajas", cat="efectos", vol=0.8)
        self.t_para += dt
        if self.t_para < AJ("carga_segundos"):
            return
        self.t_para = 0.0
        if self.meta is self.a:
            self.meta = self.b
            self.soltar_gps()
            self.guiar(self.b)
            self.dicho.discard("para")
            p.decir(AJ.frase("frases_cargas", situar=p.situar(self.b.x, self.b.y, tr("Espera"))), prioridad="urgente")
        else:
            self.acabar(self.valor(AJ("contrabando_min"), AJ("contrabando_max")), AJ.frase("frases_entregado"))

    def estado_txt(self):
        t = self.p.situar(self.meta.x, self.meta.y, self.meta.nombre) + "."
        if self.pat is not None:
            t += " " + self.p.situar(self.pat.x, self.pat.y, self.pat.nombre) + "."
        return t


class Rescate(Golpe):
    tipo = "rescate"

    def empezar(self):
        p = self.p
        n = max(1, AJ.entero("bultos"))
        lento = {"suave": 1.4, "duro": 0.8}.get(self.s.grado(), 1.0) * accesibilidad.factor_tiempo(p)
        desde = punto(p, AJ("bulto_cerca"), AJ("bulto_lejos"))
        self.bultos = []
        for k in range(n):
            x, y = desde if k == 0 else punto(p, 40, 170, desde)
            b = Blanco(x, y, tr("El bulto"), "bulto_flota")
            b.hunde = (AJ("bulto_primero") + AJ("bulto_cada") * k) * lento
            self.bultos.append(b)
        self.naufrago = None
        if random.random() * 100 < AJ("naufrago_pct"):
            self.naufrago = Blanco(*punto(p, 40, 170, desde), tr("El de la tabla"), "naufrago_silbato")
            self.naufrago.hunde = (AJ("bulto_primero") + AJ("bulto_cada") * n) * lento
        self.cogidos = 0
        self.t_son = self.t_consejo = 0.0
        self.turno = 0
        self._apuntar()
        b = self.cerca()
        t = AJ.frase("frases_bultos", n=n, situar=p.situar(b.x, b.y, tr("está")))
        if self.naufrago is not None:
            t += " " + AJ.frase("frases_naufrago_ve", situar=p.situar(self.naufrago.x, self.naufrago.y, tr("Está")))
        p.decir(t, prioridad="urgente")

    def _vivos(self):
        return self.bultos + ([self.naufrago] if self.naufrago is not None else [])

    def cerca(self):
        x, y = self.p.pos()
        return min(self._vivos(), key=lambda b: b.dist(x, y), default=None)

    def _apuntar(self):
        b = self.cerca()
        self.soltar_gps()
        if b is not None:
            self.guiar(b)
        return b

    def paso(self, dt):
        p = self.p
        hundidos = [b for b in self._vivos() if self.t >= b.hunde]
        for b in hundidos:
            if b is self.naufrago:
                self.naufrago = None
                p.cambiar_ciudadania(-AJ("naufrago_prestigio"))
                p.decir(AJ.frase("frases_naufrago_no"))
            else:
                self.bultos.remove(b)
                p.son("salpicadura", xy=(b.x, b.y), ref=10, maxd=200)
                p.decir(AJ.frase("frases_hunde"))
        vivos = self._vivos()
        if not vivos:
            self.fin()
            return
        if hundidos:
            self._apuntar()
        self.t_son -= dt
        self.t_consejo -= dt
        if self.t_son <= 0:                                      # uno cada vez, y el que llevas en el GPS más a menudo
            self.t_son = 1.3
            self.turno += 1
            meta = self.gps.get("sigue") if self.gps else None
            b = meta if meta in vivos and self.turno % 2 else vivos[self.turno // 2 % len(vivos)]
            p.son(b.sonido, xy=(b.x, b.y), ref=10, maxd=260)
        b = self.cerca()
        if b.dist(*p.pos()) > AJ("bulto_metros"):
            return
        if abs(p.j.veh.vel) > AJ("bulto_vel"):
            if self.t_consejo <= 0:
                self.t_consejo = 4.0
                p.decir(AJ.frase("frases_bulto_rapido"), prioridad="urgente")
            return
        if b is self.naufrago:
            self.naufrago = None
            p.cambiar_ciudadania(AJ("naufrago_prestigio"))
            p.cambiar_animo(AJ("naufrago_animo"))
            p.j.stats["naufragos"] = p.j.stats.get("naufragos", 0) + 1
            texto = AJ.frase("frases_naufrago_sube")
        else:
            self.bultos.remove(b)
            self.cogidos += 1
            texto = AJ.frase("frases_enganchas")
        p.son("salpicadura", vol=0.7)
        b = self._apuntar()
        if b is None:
            self.fin(texto)
        else:
            p.decir(texto + " " + p.situar(b.x, b.y, b.nombre) + ".", prioridad="urgente")

    def fin(self, antes=""):
        valor = sum(self.valor(AJ("bulto_min"), AJ("bulto_max")) for _ in range(self.cogidos))
        self.acabar(valor, (antes + " " + (AJ.frase("frases_bultos_fin", n=self.cogidos) if self.cogidos else AJ.frase("frases_bultos_nada"))).strip())

    def estado_txt(self):
        return " ".join(self.p.situar(b.x, b.y, b.nombre) + "." for b in sorted(self._vivos(), key=lambda b: b.dist(*self.p.pos())))


CLASES = {"abordaje": Abordaje, "contrabando": Contrabando, "rescate": Rescate}


class Asalto:
    """El asalto en cubierta, de oído: te vienen por un lado o de frente, y respondes con la flecha de ese lado a tiempo."""
    pausa_mundo = True

    def __init__(self, p, s, dureza, al_acabar, rng=None):
        self.p, self.app, self.s, self.al_acabar = p, p.app, s, al_acabar
        self.rng = rng or random.Random()
        factor = {"suave": 1.35, "duro": 0.8}.get(s.grado(), 1.0)
        self.total = max(1, AJ.entero("asalto_golpes") + int(dureza) - (1 if s.con_tuyo() else 0))
        self.ventana = AJ("asalto_segundos") * factor * accesibilidad.factor_tiempo(p)
        self.hechos = self.parados = 0
        self.lado = None
        self.t = AJ("asalto_pausa") * 2.5
        self.entrado = self.acabado = False

    def al_entrar(self):
        if self.entrado:
            return
        self.entrado = True
        if accesibilidad._cfg(self.p)["reflejos_solos"]:
            self.hechos = self.total
            self.parados = int(round(self.total * max(accesibilidad.medio(), AJ("asalto_gana_pct") / 100.0)))
            self.terminar()
            return
        self.app.decir(AJ.frase("frases_asalto"), True)

    def actualizar(self, dt):
        if self.acabado:
            return
        self.t -= dt
        if self.t > 0:
            return
        if self.lado is not None:
            self._fallo()
        elif self.hechos >= self.total:
            self.terminar()
        else:
            self._ataque()

    def _ataque(self):
        self.lado = self.rng.choice(("izquierda", "derecha", "frente"))
        self.t = self.ventana
        x, y = self.p.pos()
        r = math.radians(self.p.frente() + {"izquierda": -90, "derecha": 90, "frente": 0}[self.lado])
        self.p.son("golpe_aire", xy=(x + math.sin(r) * 2.5, y + math.cos(r) * 2.5), ref=3, maxd=20)
        self.app.decir(AJ.frase("frases_" + self.lado), True)

    def _fallo(self):
        self.lado = None
        self.hechos += 1
        self.t = AJ("asalto_pausa")
        self.app.son("golpe", vol=0.9)
        self.app.vibrar(0.5, 0.5, 200)
        dano = AJ("asalto_dano")
        if dano > 0:                                             # aquí no se muere nadie: con poca salud, te echan al agua
            self.p.j.salud = max(5.0, self.p.j.salud - dano)
        self.app.decir(AJ.frase("frases_recibes"))

    def _paras(self):
        self.lado = None
        self.hechos += 1
        self.parados += 1
        self.t = AJ("asalto_pausa")
        self.app.son("choque_leve", vol=0.7)
        self.app.decir(AJ.frase("frases_paras"))

    def tecla(self, ev):
        k = ev.key
        if self.acabado:
            return
        lados = {pygame.K_LEFT: "izquierda", pygame.K_RIGHT: "derecha", pygame.K_UP: "frente"}
        if k in lados:
            if self.lado is None:
                return                                           # adelantarse no cuenta: aún no viene nadie
            if lados[k] == self.lado:
                self._paras()
            else:
                self._fallo()
        elif k == pygame.K_TAB:
            self.app.decir(tr("Has parado {n} de {hechos}. Quedan {quedan}.").format(n=self.parados, hechos=self.hechos, quedan=self.total - self.hechos), True)
        elif k == pygame.K_F1:
            self.app.decir(AJ.frase("frases_asalto") + " " + tr("Tabulador dice cómo vas. Escape, te retiras."), True)
        elif k == pygame.K_ESCAPE:
            self.parados = 0
            self.terminar()

    def terminar(self):
        if self.acabado:
            return
        self.acabado = True
        self.app.cerrar(self)
        self.al_acabar(self.parados / float(max(1, self.total)))


def frase_botin(n):
    return AJ.frase("frases_botin", valor=euros(n))
