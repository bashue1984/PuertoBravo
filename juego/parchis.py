"""Las reglas del parchís (1.8.3), con la inteligencia de los rivales. Sin menús ni sonidos: eso está en ocio_mesa.py.

El tablero de siempre: 68 casillas en la vuelta, cuatro colores con su casilla de salida y la de entrada a su pasillo, un
pasillo de siete casillas y la meta. Se saca ficha con un cinco; con un seis se vuelve a tirar (y, con todas las fichas
fuera de casa, el seis cuenta siete); al tercer seis seguido, la última ficha movida vuelve a casa. Se come cayendo en la
casilla de una ficha de otro color que no esté en un seguro, y se cuentan veinte con cualquier ficha; al llegar a la
meta se cuentan diez. Dos fichas del mismo color en una casilla son una barrera que nadie puede pasar. Gana quien mete
todas sus fichas en la meta. Los colores, las casillas y los números están en data/datos/ocio_mesa.json (ocio_mesa).

La posición de una ficha es lo que ha avanzado desde su salida: -1 en casa; de 0 (la salida) a 63 (la entrada a su
pasillo) en la vuelta; de 64 a 70 en su pasillo; 71 en la meta.
"""
from .i18n import tr
import random

CASILLAS = 68
ENTRADA = 63          # lo avanzado al llegar a la casilla de entrada al pasillo
META = 71
SEGUROS = (5, 12, 17, 22, 29, 34, 39, 46, 51, 56, 63, 68)
# Los colores de serie: (id, nombre, casilla de salida)
COLORES = [("amarillo", tr("amarillo"), 5), ("azul", tr("azul"), 22), ("rojo", tr("rojo"), 39), ("verde", tr("verde"), 56)]


class Parchis:
    def __init__(self, jugadores=4, fichas=4, rng=None, niveles=None, seis_siete=True, comer=20, meta=10, colores=None, seguros=None):
        self.n = max(2, min(4, jugadores))
        self.nf = max(1, min(4, fichas))
        self.rng = rng or random.Random()
        self.niveles = niveles or {}
        self.seis_siete = seis_siete
        self.premio_comer = comer
        self.premio_meta = meta
        self.colores = list(colores or COLORES)
        self.seguros = tuple(seguros or SEGUROS)
        # con dos jugadores, colores enfrentados (amarillo y rojo), como se juega en casa
        orden = [0, 2] if self.n == 2 else list(range(self.n))
        self.color_de = [self.colores[k] for k in orden]
        self.fichas = [[-1] * self.nf for _ in range(self.n)]
        self.turno = 0
        self.dado = None
        self.seises = 0
        self.ultima = None             # (jugador, ficha) movida la última, para el tercer seis
        self.premio = 0                # casillas que hay que contar tras comer o llegar a la meta
        self.fin = False
        self.ganador = None
        self.relato = []
        self.pendientes = None         # los movimientos entre los que hay que elegir ahora
        self.en_premio = 0             # si son para contar 20 o 10, cuántas
        self.repite = False

    # ------------------------------------------------------------------ el tablero
    def salida(self, j):
        return self.color_de[j][2]

    def nombre_color(self, j):
        return self.color_de[j][1]

    def casilla(self, j, pos):
        """La casilla de la vuelta (1 a 68) de una posición, o None si está en casa, en el pasillo o en la meta."""
        if pos < 0 or pos > ENTRADA:
            return None
        return (self.salida(j) - 1 + pos) % CASILLAS + 1

    def en(self, cas):
        """[(jugador, ficha)] en una casilla de la vuelta."""
        return [(j, f) for j in range(self.n) for f in range(self.nf) if self.casilla(j, self.fichas[j][f]) == cas]

    def en_pasillo(self, j, pos):
        return [(j, f) for f in range(self.nf) if self.fichas[j][f] == pos]

    def barrera(self, cas):
        o = self.en(cas)
        return len(o) == 2 and o[0][0] == o[1][0]

    def seguro(self, cas):
        return cas in self.seguros

    def en_casa(self, j):
        return [f for f in range(self.nf) if self.fichas[j][f] < 0]

    def todas_fuera(self, j):
        return not self.en_casa(j)

    # ------------------------------------------------------------------ los movimientos
    def valor_dado(self, j, d):
        return 7 if d == 6 and self.seis_siete and self.todas_fuera(j) else d

    def destino(self, j, f, pasos):
        """Adonde llega una ficha que avanza esos pasos, o None si no puede (barrera, se pasa de la meta, casilla llena)."""
        pos = self.fichas[j][f]
        if pos < 0 or pos >= META:
            return None
        nueva = pos + pasos
        if nueva > META:
            return None
        for k in range(pos + 1, min(nueva, ENTRADA) + 1):       # no se pasa por encima de una barrera, ni se cae en ella
            cas = self.casilla(j, k)
            if self.barrera(cas):
                return None
        if nueva <= ENTRADA:
            ocupa = self.en(self.casilla(j, nueva))
            if len(ocupa) >= 2:
                return None
        elif nueva < META and len(self.en_pasillo(j, nueva)) >= 2:
            return None
        return nueva

    def movimientos(self, j, pasos=None, sacar=False):
        """[(ficha, destino, qué)] que puede hacer el jugador. qué: sacar, mover, comer, meta o pasillo."""
        if sacar:
            sal = self.salida(j)
            ocupa = self.en(sal)
            if not self.en_casa(j) or (len(ocupa) >= 2 and all(o[0] == j for o in ocupa)):
                return []
            f = self.en_casa(j)[0]
            come = len(ocupa) >= 2 and any(o[0] != j for o in ocupa)
            return [(f, 0, "comer" if come else "sacar")]
        out = []
        for f in range(self.nf):
            d = self.destino(j, f, pasos)
            if d is None:
                continue
            que = "mover"
            if d == META:
                que = "meta"
            elif d > ENTRADA:
                que = "pasillo"
            else:
                cas = self.casilla(j, d)
                otros = [o for o in self.en(cas) if o[0] != j]
                if otros and not self.seguro(cas):
                    que = "comer"
            out.append((f, d, que))
        return out

    def mover(self, j, f, d):
        """Mueve la ficha y devuelve lo que ha pasado: (qué, a quién come o None)."""
        antes = self.fichas[j][f]
        comido = None
        if d <= ENTRADA:
            cas = self.casilla(j, d)
            otros = [o for o in self.en(cas) if o[0] != j]
            if otros and (not self.seguro(cas) or (antes < 0 and len(self.en(cas)) >= 2)):
                comido = otros[-1]
                self.fichas[comido[0]][comido[1]] = -1
        self.fichas[j][f] = d
        self.ultima = (j, f)
        if comido is not None:
            self.premio += self.premio_comer
            que = "comer"
        elif d == META:
            self.premio += self.premio_meta
            que = "meta"
        elif antes < 0:
            que = "sacar"
        else:
            que = "pasillo" if d > ENTRADA else "mover"
        if all(x == META for x in self.fichas[j]):
            self.fin = True
            self.ganador = j
        return que, comido

    def opciones_tirada(self, j, d):
        """Lo que se puede hacer con el dado: sacar con el cinco si se puede (es obligatorio), o mover."""
        if d == 5:
            s = self.movimientos(j, sacar=True)
            if s:
                return s
        movs = self.movimientos(j, self.valor_dado(j, d))
        if d == 6:                                               # con un seis hay que abrir la barrera propia, si se puede
            de_barrera = [m for m in movs if self.casilla(j, self.fichas[j][m[0]]) is not None and self.barrera(self.casilla(j, self.fichas[j][m[0]]))]
            if de_barrera:
                return de_barrera
        return movs

    def tirar(self):
        self.dado = self.rng.randint(1, 6)
        return self.dado

    def tercer_seis(self, j):
        """Al tercer seis seguido, la última ficha movida vuelve a casa (si no está ya en el pasillo o en la meta)."""
        if self.ultima and self.ultima[0] == j:
            f = self.ultima[1]
            if 0 <= self.fichas[j][f] <= ENTRADA:
                self.fichas[j][f] = -1
                return f
        return None

    def siguiente(self):
        self.turno = (self.turno + 1) % self.n
        self.seises = 0
        self.premio = 0

    # ------------------------------------------------------------------ el turno, paso a paso
    def empezar_tirada(self):
        """Tira el dado quien tiene el turno. Devuelve (dado, sucesos). Si hay que elegir, quedan en self.pendientes."""
        j = self.turno
        d = self.tirar()
        self.pendientes = None
        self.en_premio = 0
        sucesos = []
        if d == 6:
            self.seises += 1
            if self.seises >= 3:
                sucesos.append(("tercer_seis", self.tercer_seis(j)))
                self.siguiente()
                return d, sucesos
        movs = self.opciones_tirada(j, d)
        if not movs:
            sucesos.append(("sin_movimiento", None))
            self._fin_tirada()
        else:
            self.pendientes = movs
        return d, sucesos

    def elegir_movimiento(self, mov):
        """Hace uno de los movimientos pendientes. Devuelve los sucesos; si hay que contar 20 o 10, quedan pendientes."""
        j = self.turno
        f, dst, _ = mov
        que, comido = self.mover(j, f, dst)
        sucesos = [("mueve", (j, f, dst, que, comido))]
        self.pendientes = None
        self.en_premio = 0
        if self.fin:
            return sucesos
        if self.premio:
            n, self.premio = self.premio, 0
            movs = self.movimientos(j, n)
            if movs:
                self.pendientes = movs
                self.en_premio = n
                return sucesos
            sucesos.append(("premio_perdido", n))
        self._fin_tirada()
        return sucesos

    def _fin_tirada(self):
        if self.dado == 6 and 0 < self.seises < 3 and not self.fin:
            self.repite = True                                   # vuelve a tirar el mismo
        else:
            self.repite = False
            self.siguiente()

    def turno_ia(self):
        """Juega entero el turno de un rival (con sus seises y sus premios). Devuelve la lista de sucesos."""
        j = self.turno
        todo = []
        for _ in range(20):
            d, suc = self.empezar_tirada()
            todo.append(("dado", (j, d)))
            todo += suc
            while self.pendientes and not self.fin:
                todo += self.elegir_movimiento(self.elegir(j, self.pendientes))
            if self.fin or self.turno != j:
                break
        return todo

    # ------------------------------------------------------------------ la inteligencia
    def peligro(self, j, cas):
        """¿Puede comerse una ficha en esa casilla alguien que venga detrás (a menos de un dado)?"""
        if cas is None or self.seguro(cas):
            return False
        for k in range(self.n):
            if k == j:
                continue
            for pos in self.fichas[k]:
                c = self.casilla(k, pos)
                if c is None:
                    continue
                atras = (cas - c) % CASILLAS
                if 1 <= atras <= 7 and pos + atras <= ENTRADA:
                    return True
        return False

    def elegir(self, j, movs, nivel=None):
        """El movimiento de un rival: comer, meter en la meta, sacar, ponerse a salvo y avanzar la más adelantada."""
        nivel = nivel or self.niveles.get(j, "normal")
        if not movs:
            return None
        from .mesa_reglas import _se_equivoca
        if _se_equivoca(nivel, self.rng):
            return self.rng.choice(movs)

        def puntos(m):
            f, d, que = m
            antes = self.fichas[j][f]
            v = {"comer": 100, "meta": 80, "sacar": 50, "pasillo": 35}.get(que, 0)
            cas_d = self.casilla(j, d)
            cas_a = self.casilla(j, antes)
            if cas_d is not None and self.seguro(cas_d):
                v += 25
            if self.peligro(j, cas_a):
                v += 20
            if self.peligro(j, cas_d) and que != "comer":
                v -= 40 if nivel != "facil" else 10
            if cas_a is not None and self.barrera(cas_a) and nivel == "dificil":
                v -= 8                                           # deshacer su barrera
            return v + d * 0.2 + self.rng.random()
        return max(movs, key=puntos)

    # ------------------------------------------------------------------ textos
    def pos_txt(self, j, f, pos=None):
        pos = self.fichas[j][f] if pos is None else pos
        if pos < 0:
            return tr("en casa")
        if pos >= META:
            return tr("en la meta")
        if pos > ENTRADA:
            return tr("en su pasillo, a {n} de la meta").format(n=META - pos)
        cas = self.casilla(j, pos)
        return tr("en la casilla {c}{s}, a {n} de la meta").format(c=cas, s=tr(", un seguro") if self.seguro(cas) else "", n=META - pos)

    def tablero_txt(self, yo=0):
        """El tablero leído por casillas: dónde hay fichas, de la casilla más baja a la más alta, y las de los pasillos."""
        partes = []
        for cas in range(1, CASILLAS + 1):
            o = self.en(cas)
            if o:
                quien = ", ".join((tr("tu ficha {f}").format(f=f + 1) if j == yo else tr("{c} {f}").format(c=self.nombre_color(j), f=f + 1)) for j, f in o)
                partes.append(tr("{c}{s}: {q}").format(c=cas, s=tr(" (seguro)") if self.seguro(cas) else "", q=quien))
        for j in range(self.n):
            for f in range(self.nf):
                pos = self.fichas[j][f]
                if ENTRADA < pos < META:
                    partes.append(tr("pasillo {c}: {q}").format(c=self.nombre_color(j), q=tr("tu ficha {f}").format(f=f + 1) if j == yo else tr("ficha {f}").format(f=f + 1)))
        casa = ", ".join(tr("{c}, {n}").format(c=self.nombre_color(j), n=len(self.en_casa(j))) for j in range(self.n) if self.en_casa(j))
        meta = ", ".join(tr("{c}, {n}").format(c=self.nombre_color(j), n=sum(1 for x in self.fichas[j] if x >= META)) for j in range(self.n) if any(x >= META for x in self.fichas[j]))
        t = ". ".join(partes) + "." if partes else tr("No hay fichas en la vuelta.")
        if casa:
            t += " " + tr("En casa: {v}.").format(v=casa)
        if meta:
            t += " " + tr("En la meta: {v}.").format(v=meta)
        return t
