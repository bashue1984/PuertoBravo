"""Las reglas de los juegos de mesa con baraja española (1.8.3): la brisca, el tute y el mus, con su inteligencia.

Aquí solo hay reglas y decisiones de los rivales, sin menús ni sonidos: así se prueban solas y se juegan partidas enteras
entre rivales del juego para ver que siempre terminan. Los menús, las frases y los sonidos están en ocio_mesa.py, y los
números que se pueden cambiar (los tantos del mus, las cartas del tute, cuánto se equivoca cada nivel), en
data/datos/ocio_mesa.json, sección ocio_mesa.

Una carta es una tupla (número, palo): los números 1 a 7 y 10, 11 y 12 (sota, caballo y rey), y los palos 0 a 3 (oros,
copas, espadas y bastos). Los jugadores se numeran desde 0, que eres tú; con cuatro, juegan por parejas: el 0 con el 2 y
el 1 con el 3, y se habla y se juega en ese orden.
"""
from .i18n import tr
import random

PALOS = (tr("oros"), tr("copas"), tr("espadas"), tr("bastos"))
NUMEROS = (1, 2, 3, 4, 5, 6, 7, 10, 11, 12)
NOMBRE_NUMERO = {1: tr("as"), 2: tr("dos"), 3: tr("tres"), 4: tr("cuatro"), 5: tr("cinco"), 6: tr("seis"), 7: tr("siete"),
                 10: tr("sota"), 11: tr("caballo"), 12: tr("rey")}
# La brisca y el tute: el orden de cada palo, de la que más gana a la que menos, y lo que vale cada carta.
ORDEN_BAZA = (1, 3, 12, 11, 10, 7, 6, 5, 4, 2)
VALOR_BAZA = {1: 11, 3: 10, 12: 4, 11: 3, 10: 2}
# Lo que se equivoca cada nivel, por ciento de jugadas al azar (los datos lo cambian con configurar()).
ERROR = {"facil": 35, "normal": 10, "dificil": 0}


def configurar(aj):
    """Toma de los ajustes de los datos cuánto se equivoca cada nivel."""
    for n in ERROR:
        try:
            ERROR[n] = max(0, min(100, int(aj(f"error_{n}"))))
        except (KeyError, TypeError, ValueError):
            pass


def baraja(rng=random):
    cartas = [(n, p) for p in range(4) for n in NUMEROS]
    rng.shuffle(cartas)
    return cartas


def carta_txt(c):
    return tr("{n} de {p}").format(n=NOMBRE_NUMERO[c[0]], p=PALOS[c[1]])


def cartas_txt(cs):
    return ", ".join(carta_txt(c) for c in cs) if cs else tr("ninguna")


def equipo(i, n):
    """Con cuatro, el 0 y el 2 son un equipo y el 1 y el 3 el otro; con dos, cada uno el suyo."""
    return i % 2 if n == 4 else i


def _se_equivoca(nivel, rng):
    return rng.random() * 100 < ERROR.get(nivel, 10)


# ====================================================================== brisca y tute
class Bazas:
    """La brisca y el tute: se juega una carta cada uno y la baza se la lleva la mejor. Tras cada baza se roba del mazo,
    primero quien la ha ganado; la última carta del mazo es la muestra, que dice qué palo es el triunfo.

    - Brisca: tres cartas en la mano, sin obligación de seguir el palo. 120 puntos en las cartas; gana quien pasa de 60.
    - Tute: más cartas (las de los datos), y cuando se acaba el mazo hay que seguir el palo y ganar si se puede (el arrastre).
      Quien gana una baza puede cantar las veinte (rey y caballo de un palo) o las cuarenta (del triunfo), y con los cuatro
      reyes o los cuatro caballos canta tute y gana. La última baza vale diez de más (las diez de últimas).
    - En los dos, quien tiene el siete del triunfo lo puede cambiar por la muestra, cuando le toca salir y queda mazo."""

    def __init__(self, juego="brisca", jugadores=2, cartas=3, rng=None, niveles=None):
        self.juego = juego
        self.n = jugadores
        self.cartas = cartas
        self.rng = rng or random.Random()
        self.niveles = niveles or {}
        self.tute = juego == "tute"
        self.mazo = baraja(self.rng)
        self.manos = [[] for _ in range(self.n)]
        for _ in range(self.cartas):
            for i in range(self.n):
                self.manos[i].append(self.mazo.pop())
        self.muestra = self.mazo[0] if self.mazo else None          # boca arriba, debajo del mazo: es la última que se roba
        self.triunfo = self.muestra[1] if self.muestra else 0
        self.mesa = []                    # [(jugador, carta)] de la baza en curso
        self.salida = 0                   # quien sale en esta baza
        self.turno = 0
        self.puntos = [0] * (2 if self.n == 4 else self.n)
        self.ganadas = [[] for _ in range(self.n)]
        self.cantes = {}                  # palo -> jugador que lo ha cantado
        self.puede_cantar = None          # quien acaba de ganar una baza y aún no ha salido
        self.ultima = None                # (ganador, cartas) de la última baza cerrada
        self.fin = False
        self.tute_de = None               # quien ha cantado tute

    # ------------------------------------------------------------------ las reglas
    def fuerza(self, c, palo_salida):
        """Para comparar cartas en una baza: el triunfo gana a todo, luego el palo de salida; lo demás no gana."""
        orden = len(ORDEN_BAZA) - ORDEN_BAZA.index(c[0])
        if c[1] == self.triunfo:
            return 200 + orden
        if c[1] == palo_salida:
            return 100 + orden
        return orden

    def ganador_mesa(self, mesa=None):
        mesa = self.mesa if mesa is None else mesa
        palo = mesa[0][1][1]
        return max(mesa, key=lambda x: self.fuerza(x[1], palo))[0]

    def arrastre(self):
        return self.tute and not self.mazo

    def jugables(self, i):
        mano = self.manos[i]
        if not self.mesa or not self.arrastre():
            return list(mano)
        palo = self.mesa[0][1][1]
        mejor = max((c for _, c in self.mesa), key=lambda c: self.fuerza(c, palo))
        del_palo = [c for c in mano if c[1] == palo]
        if del_palo:
            if mejor[1] == palo:
                ganan = [c for c in del_palo if self.fuerza(c, palo) > self.fuerza(mejor, palo)]
                return ganan or del_palo
            return del_palo                                      # han fallado con triunfo: no se puede ganar con el palo
        triunfos = [c for c in mano if c[1] == self.triunfo]
        if triunfos:
            if mejor[1] == self.triunfo:
                ganan = [c for c in triunfos if self.fuerza(c, palo) > self.fuerza(mejor, palo)]
                return ganan or list(mano)                       # no se puede montar: cualquiera
            return triunfos
        return list(mano)

    def puede_cambiar_siete(self, i):
        siete = (7, self.triunfo)
        return (not self.fin and self.turno == i and not self.mesa and len(self.mazo) > 1 and siete in self.manos[i]
                and self.muestra is not None and self.muestra != siete)

    def cambiar_siete(self, i):
        if not self.puede_cambiar_siete(i):
            return False
        siete = (7, self.triunfo)
        self.manos[i].remove(siete)
        self.manos[i].append(self.muestra)
        self.mazo[0] = siete
        self.muestra = siete
        return True

    def cantes_posibles(self, i):
        """Los palos que puede cantar ahora: tiene rey y caballo, acaba de ganar una baza y no se han cantado."""
        if not self.tute or self.fin or self.puede_cantar != i or self.mesa:
            return []
        return [p for p in range(4) if p not in self.cantes and (12, p) in self.manos[i] and (11, p) in self.manos[i]]

    def puede_tute(self, i):
        if not self.tute or self.fin or self.puede_cantar != i or self.mesa:
            return False
        return sum(1 for c in self.manos[i] if c[0] == 12) == 4 or sum(1 for c in self.manos[i] if c[0] == 11) == 4

    def cantar(self, i, palo):
        if palo not in self.cantes_posibles(i):
            return 0
        self.cantes[palo] = i
        v = 40 if palo == self.triunfo else 20
        self.puntos[equipo(i, self.n)] += v
        return v

    def cantar_tute(self, i):
        if not self.puede_tute(i):
            return False
        self.tute_de = i
        self.fin = True
        return True

    # ------------------------------------------------------------------ el juego
    def jugar(self, i, c):
        """Juega una carta. Devuelve None, o el resultado de la baza si se ha cerrado: (ganador, puntos, cartas)."""
        if self.fin or i != self.turno or c not in self.jugables(i):
            raise ValueError("jugada no válida")
        self.manos[i].remove(c)
        self.mesa.append((i, c))
        if self.puede_cantar == i:
            self.puede_cantar = None
        if len(self.mesa) < self.n:
            self.turno = (self.turno + 1) % self.n
            return None
        g = self.ganador_mesa()
        pts = sum(VALOR_BAZA.get(x[0], 0) for _, x in self.mesa)
        ultima_baza = not self.mazo and not any(self.manos)
        if ultima_baza and self.tute:
            pts += 10                                            # las diez de últimas
        self.puntos[equipo(g, self.n)] += pts
        cartas = [x for _, x in self.mesa]
        self.ganadas[g] += cartas
        self.ultima = (g, cartas, pts)
        self.mesa = []
        for k in range(self.n):                                  # roba primero quien gana, y siguen en orden
            if self.mazo:
                self.manos[(g + k) % self.n].append(self.mazo.pop())
        self.salida = self.turno = g
        self.puede_cantar = g if self.tute else None
        if not any(self.manos):
            self.fin = True
        return g, pts, cartas

    def ganador(self):
        """El equipo (o jugador) que gana, o None si hay empate. El tute cantado gana siempre."""
        if self.tute_de is not None:
            return equipo(self.tute_de, self.n)
        mejor = max(self.puntos)
        if self.puntos.count(mejor) > 1:
            return None
        return self.puntos.index(mejor)

    # ------------------------------------------------------------------ la inteligencia
    def _companero(self, i):
        return (i + 2) % 4 if self.n == 4 else None

    def elegir(self, i, nivel=None):
        """La carta que juega un rival: razonable, sin hacer trampas (solo ve su mano, la mesa y la muestra)."""
        nivel = nivel or self.niveles.get(i, "normal")
        jug = self.jugables(i)
        if len(jug) == 1:
            return jug[0]
        if _se_equivoca(nivel, self.rng):
            return self.rng.choice(jug)
        valor = lambda c: VALOR_BAZA.get(c[0], 0)
        barata = lambda c: (valor(c), c[1] == self.triunfo, -ORDEN_BAZA.index(c[0]))
        if not self.mesa:                                        # sale: la más barata que no sea triunfo; guarda las buenas
            no_triunfo = [c for c in jug if c[1] != self.triunfo]
            if self.tute and nivel == "dificil":                 # en el tute guarda el rey y el caballo que se pueden cantar
                pareja = [c for c in no_triunfo if c[0] in (11, 12) and ((23 - c[0], c[1]) in self.manos[i]) and c[1] not in self.cantes]
                no_triunfo = [c for c in no_triunfo if c not in pareja] or no_triunfo
            return min(no_triunfo or jug, key=barata)
        palo = self.mesa[0][1][1]
        g = self.ganador_mesa()
        en_mesa = sum(valor(c) for _, c in self.mesa)
        comp = self._companero(i)
        ultimo = len(self.mesa) == self.n - 1
        if comp is not None and g == comp:                       # va ganando el compañero: le carga puntos si es seguro
            if ultimo or self.fuerza(dict(self.mesa)[comp], palo) >= 200 + len(ORDEN_BAZA) - 2:
                cargar = [c for c in jug if c[1] != self.triunfo and valor(c) >= 10]
                if cargar:
                    return max(cargar, key=valor)
            return min(jug, key=barata)
        mejor = max((c for _, c in self.mesa), key=lambda c: self.fuerza(c, palo))
        ganan = [c for c in jug if self.fuerza(c, palo) > self.fuerza(mejor, palo)]
        if ganan:
            sin_triunfo = [c for c in ganan if c[1] != self.triunfo]
            if sin_triunfo:
                return max(sin_triunfo, key=valor) if ultimo else min(sin_triunfo, key=lambda c: (-valor(c), ORDEN_BAZA.index(c[0])))
            if en_mesa >= (4 if nivel == "dificil" else 10) or not self.mazo:
                return min(ganan, key=lambda c: (valor(c), -ORDEN_BAZA.index(c[0])))
        return min(jug, key=barata)

    def decidir_extras(self, i):
        """Lo que hace un rival antes de salir: cambiar el siete y cantar. Devuelve [(qué, valor)]."""
        hecho = []
        if self.puede_tute(i):
            self.cantar_tute(i)
            return [("tute", 0)]
        for palo in sorted(self.cantes_posibles(i), key=lambda p: p != self.triunfo):
            hecho.append(("cante", (palo, self.cantar(i, palo))))
            break                                                # un cante por baza ganada
        if self.puede_cambiar_siete(i):
            self.cambiar_siete(i)
            hecho.append(("siete", 0))
        return hecho


# ====================================================================== el mus
LANCES = ("grande", "chica", "pares", "juego")
NOMBRE_LANCE = {"grande": tr("la grande"), "chica": tr("la chica"), "pares": tr("los pares"), "juego": tr("el juego"), "punto": tr("el punto")}


def rango_mus(n):
    """El mus a ocho reyes: el tres vale como rey y el dos como as."""
    return 12 if n == 3 else 1 if n == 2 else n


def puntos_mus(c):
    r = rango_mus(c[0])
    return 10 if r >= 10 else r


def suma_mus(mano):
    return sum(puntos_mus(c) for c in mano)


def clave_grande(mano):
    return sorted((rango_mus(c[0]) for c in mano), reverse=True)


def clave_chica(mano):
    return [-x for x in sorted(rango_mus(c[0]) for c in mano)]


def pares_de(mano):
    """(tipo, clave): tipo 0 sin pares, 1 par, 2 medias, 3 duples; la clave compara dentro del tipo."""
    cuenta = {}
    for c in mano:
        r = rango_mus(c[0])
        cuenta[r] = cuenta.get(r, 0) + 1
    grupos = sorted(((n, r) for r, n in cuenta.items() if n >= 2), reverse=True)
    if not grupos:
        return (0, ())
    if grupos[0][0] == 4:
        return (3, (grupos[0][1], grupos[0][1]))
    if len(grupos) == 2:
        return (3, tuple(sorted((grupos[0][1], grupos[1][1]), reverse=True)))
    if grupos[0][0] == 3:
        return (2, (grupos[0][1],))
    return (1, (grupos[0][1],))


ORDEN_JUEGO = (31, 32, 40, 37, 36, 35, 34, 33)


def juego_de(mano):
    """(tiene juego, clave para comparar): con juego, 31 es lo mejor y luego 32, 40, 37... Sin juego, el punto: más es mejor."""
    s = suma_mus(mano)
    if s >= 31:
        return True, len(ORDEN_JUEGO) - ORDEN_JUEGO.index(s)
    return False, s


def valor_pares(mano):
    return pares_de(mano)[0]                                    # par 1, medias 2, duples 3


def valor_juego(mano):
    return 3 if suma_mus(mano) == 31 else 2


def pares_txt(mano):
    t, k = pares_de(mano)
    if t == 0:
        return tr("sin pares")
    nombre = lambda r: {1: tr("ases"), 12: tr("reyes"), 11: tr("caballos"), 10: tr("sotas")}.get(r, tr("{n}").format(n=NOMBRE_NUMERO.get(r, r)))
    if t == 3:
        return tr("duples de {a} y {b}").format(a=nombre(k[0]), b=nombre(k[1])) if k[0] != k[1] else tr("duples de {a}").format(a=nombre(k[0]))
    if t == 2:
        return tr("medias de {a}").format(a=nombre(k[0]))
    return tr("pareja de {a}").format(a=nombre(k[0]))


def juego_txt(mano):
    s = suma_mus(mano)
    if s >= 31:
        return tr("juego de {n}").format(n=s) if s != 31 else tr("la treinta y una")
    return tr("sin juego: {n} al punto").format(n=s)


class Mus:
    """Una partida de mus a cuatro, por parejas, hasta los tantos de los datos (de serie, 40).

    Cada mano: el mus (quien quiere cambiar cartas dice mus; si los cuatro lo dicen, cada uno se descarta y roba; en cuanto
    uno corta, se juega), y los cuatro lances en orden: grande, chica, pares y juego (o punto si nadie tiene juego). En cada
    lance se puede pasar, envidar (dos tantos), subir o echar el órdago, que se juega la partida entera; se quiere o no se
    quiere. Al final se cuentan los tantos en orden y gana la pareja que llega primero.

    Se avanza con avanzar(): juegan los rivales y tu compañero hasta que te toca decidir a ti (self.pregunta) o se acaba.
    Lo que va pasando se apunta en self.relato, para decirlo."""

    def __init__(self, rng=None, niveles=None, objetivo=40, humano=0, envite=2, sims=40):
        self.rng = rng or random.Random()
        self.niveles = niveles or {}
        self.objetivo = max(5, int(objetivo))
        self.humano = humano                                   # None: los cuatro los lleva el juego (las pruebas)
        self.envite = max(1, int(envite))
        self.sims = max(8, int(sims))
        self.tantos = [0, 0]
        self.mano = self.rng.randrange(4)
        self.relato = []
        self.fin = False
        self.ganador = None
        self.manos_jugadas = 0
        self.ordago = None
        self.nueva_mano()

    # ------------------------------------------------------------------ utilidades
    def orden(self):
        return [(self.mano + k) % 4 for k in range(4)]

    def es_humano(self, i):
        return self.humano is not None and i == self.humano

    def _decir(self, t):
        self.relato.append(t)

    def mejor(self, lance, jugadores):
        """El jugador que gana el lance entre esos; a igualdad, el más cercano a la mano."""
        def clave(i):
            m = self.cartas[i]
            cerca = -((i - self.mano) % 4)
            if lance == "grande":
                return (clave_grande(m), cerca)
            if lance == "chica":
                return (clave_chica(m), cerca)
            if lance == "pares":
                return (pares_de(m), cerca)
            if lance == "juego":
                return (juego_de(m), cerca)
            return (suma_mus(m), cerca)                          # el punto
        return max(jugadores, key=clave)

    def participan(self, lance):
        if lance == "pares":
            return [i for i in self.orden() if pares_de(self.cartas[i])[0]]
        if lance == "juego":
            return [i for i in self.orden() if juego_de(self.cartas[i])[0]]
        return self.orden()

    def sumar(self, eq, n, motivo=""):
        if self.fin or n <= 0:
            return
        self.tantos[eq] += n
        if self.tantos[eq] >= self.objetivo:
            self.fin = True
            self.ganador = eq

    # ------------------------------------------------------------------ cada mano
    def nueva_mano(self):
        self.mazo = baraja(self.rng)
        self.descartes = []
        self.cartas = [[self.mazo.pop() for _ in range(4)] for _ in range(4)]
        self.fase = "mus"
        self.cola = self.orden()                                 # quien habla en el mus
        self.dijeron_mus = 0
        self.lance = None
        self.registro = {}
        self.pregunta = None
        self.descartar_humano = set()
        self.senas_dichas = False

    def _robar(self):
        if not self.mazo:
            self.mazo = self.descartes
            self.descartes = []
            self.rng.shuffle(self.mazo)
        return self.mazo.pop()

    def descartar(self, i, cartas):
        cartas = [c for c in cartas if c in self.cartas[i]]
        if not cartas:
            cartas = [min(self.cartas[i], key=lambda c: (rango_mus(c[0]) == 12, rango_mus(c[0])))]
        for c in cartas:
            self.cartas[i].remove(c)
            self.descartes.append(c)
        for _ in cartas:
            self.cartas[i].append(self._robar())
        return len(cartas)

    # ------------------------------------------------------------------ la inteligencia
    def prob(self, i, lance):
        """La probabilidad, de 0 a 1, de que su pareja gane ese lance, jugando muchas manos de mentira con las cartas que
        no ve. No hace trampas: solo conoce las suyas."""
        vistas = set(self.cartas[i])
        resto = [c for c in baraja(random.Random(0)) if c not in vistas]
        gana = 0
        mi_eq = i % 2
        for _ in range(self.sims):
            saca = self.rng.sample(resto, 12)
            manos = {i: self.cartas[i]}
            otros = [x for x in range(4) if x != i]
            for k, x in enumerate(otros):
                manos[x] = saca[4 * k:4 * k + 4]
            guardadas = self.cartas
            self.cartas = [manos[x] for x in range(4)]
            if lance in ("pares", "juego"):
                jug = self.participan(lance)
                if lance == "juego" and not jug:
                    jug, lance_real = self.orden(), "punto"
                else:
                    lance_real = lance
                if not jug or all(x % 2 != mi_eq for x in jug):
                    self.cartas = guardadas
                    continue
                g = self.mejor(lance_real, jug)
            else:
                g = self.mejor(lance, self.orden())
            self.cartas = guardadas
            gana += 1 if g % 2 == mi_eq else 0
        return gana / float(self.sims)

    def _farol(self, i):
        return {"facil": 0.02, "normal": 0.06, "dificil": 0.1}.get(self.niveles.get(i, "normal"), 0.06)

    def ia_mus(self, i):
        """¿Dice mus? No, si tiene algo bueno de verdad."""
        m = self.cartas[i]
        reyes = sum(1 for c in m if rango_mus(c[0]) == 12)
        t, _ = pares_de(m)
        s = suma_mus(m)
        bueno = s == 31 or t >= 2 or reyes >= 3 or (t == 1 and s >= 31) or (reyes >= 2 and s >= 31)
        if _se_equivoca(self.niveles.get(i, "normal"), self.rng):
            bueno = not bueno
        return not bueno

    def ia_descarte(self, i):
        m = self.cartas[i]
        cuenta = {}
        for c in m:
            cuenta[rango_mus(c[0])] = cuenta.get(rango_mus(c[0]), 0) + 1
        quedan = [c for c in m if rango_mus(c[0]) == 12 or cuenta[rango_mus(c[0])] >= 2]
        if suma_mus(m) == 31:
            quedan = list(m)
        fuera = [c for c in m if c not in quedan]
        if not fuera:
            fuera = [min(m, key=lambda c: (rango_mus(c[0]) == 12, cuenta[rango_mus(c[0])], rango_mus(c[0])))]
        return fuera

    def _quiere_hablar(self, i, lance):
        """Un rival o tu compañero, cuando nadie ha envidado: (qué, cuánto). paso, envido u ordago."""
        p = self.prob(i, lance)
        nivel = self.niveles.get(i, "normal")
        umbral = {"facil": 0.78, "normal": 0.68, "dificil": 0.62}.get(nivel, 0.68)
        if p > 0.93 and self.rng.random() < (0.15 if nivel != "facil" else 0.05):
            return ("ordago", 0)
        if p > umbral or self.rng.random() < self._farol(i):
            return ("envido", self.envite)
        return ("paso", 0)

    def _responde(self, eq, lance, cantidad, es_ordago):
        """La pareja eq responde a un envite: quiero, no, subir u ordago. Rivales: con señas, deciden con la mejor mano."""
        jug = [x for x in (self.participan(lance) if lance in ("pares", "juego") else self.orden()) if x % 2 == eq] or [x for x in range(4) if x % 2 == eq]
        jug = [x for x in jug if not self.es_humano(x)] or jug
        p = max(self.prob(x, lance) for x in jug)
        nivel = self.niveles.get(jug[0], "normal")
        contrario = self.tantos[1 - eq]
        if es_ordago:
            umbral = 0.72 if contrario < self.objetivo - 10 else 0.5
            return ("quiero", 0) if p > umbral else ("no", 0)
        if p > 0.9 and self.rng.random() < 0.12 and nivel != "facil":
            return ("ordago", 0)
        if p > 0.8 and cantidad < 10 and self.rng.random() < 0.4:
            return ("subir", self.envite)
        if p > 0.42 + 0.025 * min(cantidad, 12) or (p > 0.3 and self.rng.random() < self._farol(jug[0])):
            return ("quiero", 0)
        return ("no", 0)

    # ------------------------------------------------------------------ las señas
    def sena(self, i):
        """La seña que hace un jugador a su compañero: lo mejor que lleva, o nada."""
        m = self.cartas[i]
        t, _ = pares_de(m)
        reyes = sum(1 for c in m if rango_mus(c[0]) == 12)
        ases = sum(1 for c in m if rango_mus(c[0]) == 1)
        if suma_mus(m) == 31:
            return tr("la treinta y una: se muerde el labio")
        if t == 3:
            return tr("duples: se muerde el labio inferior por un lado")
        if t == 2:
            return tr("medias: saca la lengua de lado")
        if reyes >= 2:
            return tr("dos reyes o más: se muerde el labio inferior")
        if ases >= 2:
            return tr("dos ases o más: saca la punta de la lengua")
        return ""

    # ------------------------------------------------------------------ el bucle
    def avanzar(self):
        """Juegan los demás hasta que te toca a ti o se acaba la partida. Devuelve True si te toca."""
        for _ in range(500):
            if self.fin:
                self.pregunta = None
                return False
            if self.pregunta is not None:
                return True
            if self.fase == "mus":
                self._paso_mus()
            elif self.fase == "descarte":
                self._paso_descarte()
            elif self.fase == "lances":
                self._paso_lance()
            elif self.fase == "conteo":
                self._conteo()
        return self.pregunta is not None

    def _paso_mus(self):
        if not self.cola:
            self.fase = "descarte"
            self.cola = self.orden()
            self._decir(tr("Los cuatro piden mus: cada uno se descarta."))
            return
        i = self.cola[0]
        if self.es_humano(i):
            self.pregunta = {"tipo": "mus"}
            return
        self.cola.pop(0)
        self.hablar_mus(i, self.ia_mus(i))

    def hablar_mus(self, i, mus):
        if mus:
            self._decir(tr("{q}: mus.").format(q=self.nombre(i)))
            return
        self._decir(tr("{q}: no hay mus.").format(q=self.nombre(i)) if not self.es_humano(i) else tr("Cortas: no hay mus."))
        self._empezar_lances()

    def _paso_descarte(self):
        if not self.cola:
            self.fase = "mus"
            self.cola = self.orden()
            return
        i = self.cola[0]
        if self.es_humano(i):
            self.pregunta = {"tipo": "descarte"}
            return
        self.cola.pop(0)
        n = self.descartar(i, self.ia_descarte(i))
        self._decir(tr("{q} se descarta de {n}.").format(q=self.nombre(i), n=n))

    def _empezar_lances(self):
        self.fase = "lances"
        self.lances_pendientes = list(LANCES)
        self._abrir_lance()

    def _abrir_lance(self):
        if not self.lances_pendientes:
            self.fase = "conteo"
            return
        lance = self.lances_pendientes.pop(0)
        self.lance = lance
        self.apuesta = None
        jug = self.participan(lance)
        if lance == "pares":
            self._decir(tr("Pares: ") + ", ".join(tr("{q}, sí").format(q=self.nombre(i)) if i in jug else tr("{q}, no").format(q=self.nombre(i)) for i in self.orden()) + ".")
        elif lance == "juego":
            if not jug:
                self.lance = lance = "punto"
                jug = self.orden()
                self._decir(tr("Nadie tiene juego: se juega al punto."))
            else:
                self._decir(tr("Juego: ") + ", ".join(tr("{q}, sí").format(q=self.nombre(i)) if i in jug else tr("{q}, no").format(q=self.nombre(i)) for i in self.orden()) + ".")
        equipos = {i % 2 for i in jug}
        if not jug:
            self.registro[lance] = {"tipo": "nadie"}
            self._abrir_lance()
            return
        if len(equipos) == 1:
            self.registro[lance] = {"tipo": "solo", "equipo": jug[0] % 2}
            self._decir(tr("Solo tiene {l} una pareja: no se envida.").format(l=NOMBRE_LANCE[lance]))
            self._abrir_lance()
            return
        self.cola = list(jug)
        self._decir(tr("A {l}.").format(l=NOMBRE_LANCE[lance]))

    def _paso_lance(self):
        lance = self.lance
        if self.apuesta is None:
            if not self.cola:
                self.registro[lance] = {"tipo": "paso"}
                self._decir(tr("Todos pasan: {l} queda en paso.").format(l=NOMBRE_LANCE[lance]))
                self._abrir_lance()
                return
            i = self.cola[0]
            if self.es_humano(i):
                self.pregunta = {"tipo": "hablar", "lance": lance}
                return
            self.cola.pop(0)
            que, n = self._quiere_hablar(i, lance)
            self.hablar(i, que, n)
            return
        eq = 1 - self.apuesta["equipo"]                          # responde la otra pareja
        jug = [x for x in (self.participan(lance) if lance in ("pares", "juego") else self.orden()) if x % 2 == eq] or [x for x in range(4) if x % 2 == eq]
        if any(self.es_humano(x) for x in jug):
            self.pregunta = {"tipo": "responder", "lance": lance, "cantidad": self.apuesta["cantidad"], "ordago": self.apuesta["ordago"]}
            return
        que, n = self._responde(eq, lance, self.apuesta["cantidad"], self.apuesta["ordago"])
        self.responder(jug[0], que, n)

    def nombre(self, i):
        return getattr(self, "nombres", {}).get(i, tr("Jugador {n}").format(n=i + 1))

    def hablar(self, i, que, n=0):
        """Alguien habla sin envite abierto: paso, envido (n tantos) u ordago."""
        self.pregunta = None
        if i in self.cola:
            self.cola.remove(i)
        q = self.nombre(i)
        if que == "paso":
            self._decir(tr("{q}: paso.").format(q=q) if not self.es_humano(i) else tr("Pasas."))
            return
        if que == "ordago":
            self.apuesta = {"equipo": i % 2, "cantidad": 0, "aceptado": 0, "ordago": True, "quien": i}
            self._decir(tr("¡{q}: órdago!").format(q=q) if not self.es_humano(i) else tr("¡Echas un órdago!"))
            self.ordago = i
            return
        self.apuesta = {"equipo": i % 2, "cantidad": max(1, n), "aceptado": 0, "ordago": False, "quien": i}
        self._decir(tr("{q}: envido {n}.").format(q=q, n=max(1, n)) if not self.es_humano(i) else tr("Envidas {n}.").format(n=max(1, n)))

    def responder(self, i, que, n=0):
        """Responde la pareja de i a la apuesta abierta: quiero, no, subir (n más) u ordago."""
        self.pregunta = None
        lance = self.lance
        a = self.apuesta
        q = self.nombre(i)
        yo = self.es_humano(i)
        if que == "quiero":
            self._decir(tr("{q}: quiero.").format(q=q) if not yo else tr("Quieres."))
            if a["ordago"]:
                self._resolver_ordago()
                return
            self.registro[lance] = {"tipo": "querido", "cantidad": a["cantidad"]}
            self._abrir_lance()
            return
        if que == "no":
            gana = a["aceptado"] or 1
            self._decir((tr("{q}: no quiero.").format(q=q) if not yo else tr("No quieres.")) + " " + tr("{n} para {e}.").format(n=gana, e=self.nombre_equipo(a["equipo"])))
            self.registro[lance] = {"tipo": "no_querido"}
            self.sumar(a["equipo"], gana)
            self.ordago = None
            self._abrir_lance()
            return
        if que == "ordago":
            self.apuesta = {"equipo": i % 2, "cantidad": a["cantidad"], "aceptado": a["cantidad"], "ordago": True, "quien": i}
            self.ordago = i
            self._decir(tr("¡{q}: órdago!").format(q=q) if not yo else tr("¡Echas un órdago!"))
            return
        sube = max(1, n)
        self.apuesta = {"equipo": i % 2, "cantidad": a["cantidad"] + sube, "aceptado": a["cantidad"], "ordago": False, "quien": i}
        self._decir(tr("{q}: {n} más.").format(q=q, n=sube) if not yo else tr("Subes {n} más.").format(n=sube))

    def _resolver_ordago(self):
        lance = self.lance
        jug = self.participan(lance) if lance in ("pares", "juego") else self.orden()
        g = self.mejor(lance, jug)
        self._decir(tr("Se ven las cartas. ") + self.cartas_todos() + " " + tr("{l} la gana {q}.").format(l=NOMBRE_LANCE[lance].capitalize(), q=self.nombre(g)))
        self.fin = True
        self.ganador = g % 2
        self.tantos[g % 2] = max(self.tantos[g % 2], self.objetivo)

    def cartas_todos(self):
        return " ".join(tr("{q}: {c}.").format(q=self.nombre(i), c=cartas_txt(self.cartas[i])) for i in self.orden())

    def _conteo(self):
        partes = []
        for lance in ("grande", "chica", "pares", "juego", "punto"):
            r = self.registro.get(lance)
            if r is None or r["tipo"] in ("nadie", "no_querido"):
                continue
            jug = self.participan(lance) if lance in ("pares", "juego") else self.orden()
            if r["tipo"] == "solo":
                jug = [x for x in jug if x % 2 == r["equipo"]]
            g = self.mejor(lance, jug)
            eq = g % 2
            n = r.get("cantidad", 0) if r["tipo"] == "querido" else (1 if r["tipo"] == "paso" and lance in ("grande", "chica", "punto") else 0)
            if lance == "pares":
                n += sum(valor_pares(self.cartas[x]) for x in jug if x % 2 == eq)
            elif lance == "juego":
                n += sum(valor_juego(self.cartas[x]) for x in jug if x % 2 == eq)
            elif lance == "punto":
                n += 0 if r["tipo"] == "paso" else 1
            if n:
                partes.append(tr("{l}: {n} para {q}").format(l=NOMBRE_LANCE[lance].capitalize(), n=n, q=self.nombre_equipo(eq)))
                self.sumar(eq, n)
                if self.fin:
                    break
        self._decir(tr("Se enseñan las cartas. ") + self.cartas_todos() + " " + (". ".join(partes) + "." if partes else tr("Nadie se lleva nada.")) +
                    " " + self.marcador_txt())
        self.manos_jugadas += 1
        if not self.fin:
            self.mano = (self.mano + 1) % 4
            self.nueva_mano()

    def nombre_equipo(self, eq):
        return getattr(self, "equipos", {}).get(eq, tr("la pareja {n}").format(n=eq + 1))

    def marcador_txt(self):
        return tr("Van {a} a {b}, a {o} tantos.").format(a=self.tantos[0], b=self.tantos[1], o=self.objetivo)

    # ------------------------------------------------------------------ lo que hace quien juega
    def humano_mus(self, mus):
        if self.pregunta is None or self.pregunta["tipo"] != "mus":
            return
        self.pregunta = None
        i = self.cola.pop(0)
        self.hablar_mus(i, mus)

    def humano_descarte(self, cartas):
        if self.pregunta is None or self.pregunta["tipo"] != "descarte":
            return 0
        self.pregunta = None
        i = self.cola.pop(0)
        n = self.descartar(i, cartas)
        self._decir(tr("Te descartas de {n}. Tus cartas nuevas: {c}.").format(n=n, c=cartas_txt(self.cartas[i])))
        return n
