"""Las reglas del ajedrez y su inteligencia (1.8.3). Sin pantalla ni sonidos: la pantalla de oído está en ocio_mesa.py.

Todas las reglas: los movimientos de cada pieza, el jaque (no se puede dejar al rey en jaque), el enroque corto y largo
(sin haber movido el rey ni la torre, sin piezas en medio y sin pasar por casillas atacadas), la captura al paso, la
promoción (a dama, torre, alfil o caballo), el jaque mate, el rey ahogado y las tablas por material insuficiente, por las
cincuenta jugadas y por repetir tres veces la posición.

La inteligencia busca unas pocas jugadas por delante (minimax con poda alfa-beta), más o menos según el nivel, con un
tope de tiempo de los datos (data/datos/ocio_mesa.json, ocio_mesa): no es un gran maestro, pero no regala piezas.

Las casillas van de 0 (a1) a 63 (h8): columna + 8 * fila. Las piezas, letras: PNBRQK las blancas y pnbrqk las negras.
"""
from .i18n import tr
import random
import time

VALOR = {"p": 100, "n": 320, "b": 330, "r": 500, "q": 900, "k": 0}
NOMBRE = {"p": tr("peón"), "n": tr("caballo"), "b": tr("alfil"), "r": tr("torre"), "q": tr("dama"), "k": tr("rey")}
PLURAL = {"p": tr("peones"), "n": tr("caballos"), "b": tr("alfiles"), "r": tr("torres"), "q": tr("damas"), "k": tr("reyes")}
INICIAL = "RNBQKBNR" + "P" * 8 + "." * 32 + "p" * 8 + "rnbqkbnr"
SALTOS_N = ((1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2))
REY = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))
DIAG = ((1, 1), (1, -1), (-1, 1), (-1, -1))
RECTO = ((1, 0), (-1, 0), (0, 1), (0, -1))
MATE = 100000


def casilla_txt(s):
    return "abcdefgh"[s % 8] + str(s // 8 + 1)


def casilla_de(txt):
    return "abcdefgh".index(txt[0]) + 8 * (int(txt[1]) - 1)


def blanca(pz):
    return pz.isupper()


def color_de(pz):
    return "w" if pz.isupper() else "b"


def pieza_txt(pz):
    return NOMBRE[pz.lower()]


def color_txt(c):
    return tr("blancas") if c == "w" else tr("negras")


class Ajedrez:
    def __init__(self, fen=None):
        self.tablero = [c if c != "." else "" for c in INICIAL]
        self.turno = "w"
        self.enroques = "KQkq"
        self.al_paso = None
        self.cincuenta = 0
        self.jugada = 1
        self.historial = []          # [(movimiento, deshacer)]
        self.posiciones = {}
        self.capturadas = {"w": [], "b": []}        # lo que ha perdido cada color
        if fen:
            self.poner_fen(fen)
        self._contar_posicion()

    # ------------------------------------------------------------------ posición
    def poner_fen(self, fen):
        partes = fen.split()
        filas = partes[0].split("/")
        self.tablero = [""] * 64
        for k, fila in enumerate(filas):
            r = 7 - k
            c = 0
            for ch in fila:
                if ch.isdigit():
                    c += int(ch)
                else:
                    self.tablero[r * 8 + c] = ch
                    c += 1
        self.turno = partes[1] if len(partes) > 1 else "w"
        self.enroques = partes[2] if len(partes) > 2 and partes[2] != "-" else ""
        self.al_paso = casilla_de(partes[3]) if len(partes) > 3 and partes[3] != "-" else None
        self.cincuenta = int(partes[4]) if len(partes) > 4 else 0
        self.jugada = int(partes[5]) if len(partes) > 5 else 1
        self.posiciones = {}

    def clave(self):
        return "".join(x or "." for x in self.tablero) + self.turno + self.enroques + str(self.al_paso)

    def _contar_posicion(self):
        k = self.clave()
        self.posiciones[k] = self.posiciones.get(k, 0) + 1

    def rey(self, color):
        r = "K" if color == "w" else "k"
        return self.tablero.index(r) if r in self.tablero else None

    # ------------------------------------------------------------------ ataques
    def atacada(self, s, por):
        """¿Ataca alguna pieza del color «por» la casilla s?"""
        t = self.tablero
        f, r = s % 8, s // 8
        mio = str.isupper if por == "w" else str.islower
        # peones
        dr = -1 if por == "w" else 1
        for dc in (-1, 1):
            ff, rr = f + dc, r + dr
            if 0 <= ff < 8 and 0 <= rr < 8:
                pz = t[rr * 8 + ff]
                if pz and mio(pz) and pz.lower() == "p":
                    return True
        for dc, dd in SALTOS_N:
            ff, rr = f + dc, r + dd
            if 0 <= ff < 8 and 0 <= rr < 8:
                pz = t[rr * 8 + ff]
                if pz and mio(pz) and pz.lower() == "n":
                    return True
        for dc, dd in REY:
            ff, rr = f + dc, r + dd
            if 0 <= ff < 8 and 0 <= rr < 8:
                pz = t[rr * 8 + ff]
                if pz and mio(pz) and pz.lower() == "k":
                    return True
        for dirs, tipos in ((DIAG, "bq"), (RECTO, "rq")):
            for dc, dd in dirs:
                ff, rr = f + dc, r + dd
                while 0 <= ff < 8 and 0 <= rr < 8:
                    pz = t[rr * 8 + ff]
                    if pz:
                        if mio(pz) and pz.lower() in tipos:
                            return True
                        break
                    ff += dc
                    rr += dd
        return False

    def en_jaque(self, color=None):
        color = color or self.turno
        k = self.rey(color)
        return k is not None and self.atacada(k, "b" if color == "w" else "w")

    # ------------------------------------------------------------------ movimientos
    def pseudo(self, color=None):
        """Los movimientos sin mirar si dejan al rey en jaque: [(desde, hasta, promoción)]."""
        color = color or self.turno
        t = self.tablero
        mio = str.isupper if color == "w" else str.islower
        suyo = str.islower if color == "w" else str.isupper
        out = []
        for s in range(64):
            pz = t[s]
            if not pz or not mio(pz):
                continue
            f, r = s % 8, s // 8
            tipo = pz.lower()
            if tipo == "p":
                dr = 1 if color == "w" else -1
                ult = 7 if color == "w" else 0
                ini = 1 if color == "w" else 6
                rr = r + dr
                if 0 <= rr < 8 and not t[rr * 8 + f]:
                    self._peon(out, s, rr * 8 + f, rr == ult)
                    if r == ini and not t[(r + 2 * dr) * 8 + f]:
                        out.append((s, (r + 2 * dr) * 8 + f, None))
                for dc in (-1, 1):
                    ff = f + dc
                    if 0 <= ff < 8 and 0 <= rr < 8:
                        d = rr * 8 + ff
                        if (t[d] and suyo(t[d])) or d == self.al_paso:
                            self._peon(out, s, d, rr == ult)
            elif tipo in "nk":
                for dc, dd in (SALTOS_N if tipo == "n" else REY):
                    ff, rr = f + dc, r + dd
                    if 0 <= ff < 8 and 0 <= rr < 8:
                        d = rr * 8 + ff
                        if not t[d] or suyo(t[d]):
                            out.append((s, d, None))
                if tipo == "k":
                    self._enroques(out, s, color)
            else:
                dirs = DIAG if tipo == "b" else RECTO if tipo == "r" else DIAG + RECTO
                for dc, dd in dirs:
                    ff, rr = f + dc, r + dd
                    while 0 <= ff < 8 and 0 <= rr < 8:
                        d = rr * 8 + ff
                        if t[d]:
                            if suyo(t[d]):
                                out.append((s, d, None))
                            break
                        out.append((s, d, None))
                        ff += dc
                        rr += dd
        return out

    @staticmethod
    def _peon(out, s, d, corona):
        if corona:
            for pr in "qrbn":
                out.append((s, d, pr))
        else:
            out.append((s, d, None))

    def _enroques(self, out, s, color):
        t = self.tablero
        otro = "b" if color == "w" else "w"
        base = 0 if color == "w" else 56
        if s != base + 4:
            return
        corto, largo = ("K", "Q") if color == "w" else ("k", "q")
        torre = "R" if color == "w" else "r"
        if corto in self.enroques and t[base + 7] == torre and not t[base + 5] and not t[base + 6]:
            if not any(self.atacada(x, otro) for x in (base + 4, base + 5, base + 6)):
                out.append((s, base + 6, None))
        if largo in self.enroques and t[base] == torre and not t[base + 1] and not t[base + 2] and not t[base + 3]:
            if not any(self.atacada(x, otro) for x in (base + 4, base + 3, base + 2)):
                out.append((s, base + 2, None))

    def hacer(self, m):
        """Hace el movimiento (sin comprobar que sea legal). Devuelve lo necesario para deshacerlo."""
        s, d, pr = m
        t = self.tablero
        pz = t[s]
        captura = t[d]
        deshacer = (s, d, pz, captura, self.enroques, self.al_paso, self.cincuenta, self.turno, None, None)
        extra_cap = None
        torre_mov = None
        if pz.lower() == "p" and d == self.al_paso and not captura:      # al paso: el peón comido está detrás
            cap_s = d - 8 if pz == "P" else d + 8
            extra_cap = (cap_s, t[cap_s])
            t[cap_s] = ""
        if pz.lower() == "k" and abs(d - s) == 2:                        # enroque: también la torre
            if d > s:
                torre_mov = (s + 3, s + 1)
            else:
                torre_mov = (s - 4, s - 1)
            t[torre_mov[1]] = t[torre_mov[0]]
            t[torre_mov[0]] = ""
        t[d] = (pr.upper() if pz.isupper() else pr) if pr else pz
        t[s] = ""
        # derechos de enroque
        e = self.enroques
        if pz == "K":
            e = e.replace("K", "").replace("Q", "")
        elif pz == "k":
            e = e.replace("k", "").replace("q", "")
        for casi, letra in ((0, "Q"), (7, "K"), (56, "q"), (63, "k")):
            if s == casi or d == casi:
                e = e.replace(letra, "")
        self.enroques = e
        self.al_paso = (s + d) // 2 if pz.lower() == "p" and abs(d - s) == 16 else None
        self.cincuenta = 0 if pz.lower() == "p" or captura or extra_cap else self.cincuenta + 1
        if self.turno == "b":
            self.jugada += 1
        self.turno = "b" if self.turno == "w" else "w"
        return deshacer[:8] + (extra_cap, torre_mov)

    def deshacer(self, u):
        s, d, pz, captura, enroques, al_paso, cincuenta, turno, extra_cap, torre_mov = u
        t = self.tablero
        t[s] = pz
        t[d] = captura
        if extra_cap:
            t[extra_cap[0]] = extra_cap[1]
        if torre_mov:
            t[torre_mov[0]] = t[torre_mov[1]]
            t[torre_mov[1]] = ""
        if turno == "b":
            self.jugada -= 1
        self.enroques, self.al_paso, self.cincuenta, self.turno = enroques, al_paso, cincuenta, turno

    def legales(self, color=None):
        color = color or self.turno
        out = []
        for m in self.pseudo(color):
            u = self.hacer(m)
            if not self.en_jaque(color):
                out.append(m)
            self.deshacer(u)
        return out

    def legales_desde(self, s):
        return [m for m in self.legales() if m[0] == s]

    # ------------------------------------------------------------------ jugar
    def mover(self, m):
        """Hace un movimiento legal y lo apunta. Devuelve el texto hablado de la jugada, o None si no es legal."""
        if m not in self.legales():
            return None
        txt = self.jugada_txt(m)
        captura = self.tablero[m[1]]
        if self.tablero[m[0]].lower() == "p" and m[1] == self.al_paso and not captura:
            captura = "p" if self.turno == "w" else "P"
        u = self.hacer(m)
        if captura:
            self.capturadas[color_de(captura)].append(captura.lower())
        self.historial.append((m, u, captura))
        self._contar_posicion()
        estado = self.estado()
        if estado == "mate":
            txt += ". " + tr("¡Jaque mate!")
        elif self.en_jaque():
            txt += ". " + tr("¡Jaque!")
        return txt

    def deshacer_ultima(self):
        if not self.historial:
            return False
        k = self.clave()
        self.posiciones[k] = self.posiciones.get(k, 1) - 1
        m, u, captura = self.historial.pop()
        self.deshacer(u)
        if captura:
            self.capturadas[color_de(captura) if captura.isupper() or captura.islower() else "w"].pop()
        return True

    def jugada_txt(self, m):
        """«caballo de g1 a f3», «el peón de e5 come al paso en d6», «enroque corto», «peón de e7 a e8, corona dama»."""
        s, d, pr = m
        pz = self.tablero[s]
        tipo = pz.lower()
        if tipo == "k" and abs(d - s) == 2:
            return tr("enroque corto") if d > s else tr("enroque largo")
        cap = self.tablero[d]
        if tipo == "p" and d == self.al_paso and not cap:
            t = tr("peón de {a} come al paso en {b}").format(a=casilla_txt(s), b=casilla_txt(d))
        elif cap:
            t = tr("{p} de {a} come {c} en {b}").format(p=pieza_txt(pz), a=casilla_txt(s), c=tr("el {x}").format(x=pieza_txt(cap)) if cap.lower() not in "qr" else tr("la {x}").format(x=pieza_txt(cap)), b=casilla_txt(d))
        else:
            t = tr("{p} de {a} a {b}").format(p=pieza_txt(pz), a=casilla_txt(s), b=casilla_txt(d))
        if pr:
            t += ", " + tr("corona {x}").format(x=NOMBRE[pr])
        return t

    def estado(self):
        """jugando, mate, ahogado, material, cincuenta o repeticion."""
        if not self.legales():
            return "mate" if self.en_jaque() else "ahogado"
        if self.material_insuficiente():
            return "material"
        if self.cincuenta >= 100:
            return "cincuenta"
        if self.posiciones.get(self.clave(), 0) >= 3:
            return "repeticion"
        return "jugando"

    def material_insuficiente(self):
        piezas = [p for p in self.tablero if p and p.lower() != "k"]
        if not piezas:
            return True
        if len(piezas) == 1 and piezas[0].lower() in "nb":
            return True
        if all(p.lower() == "b" for p in piezas):                         # solo alfiles del mismo color de casilla
            colores = {(s % 8 + s // 8) % 2 for s in range(64) if self.tablero[s] and self.tablero[s].lower() == "b"}
            return len(colores) == 1
        return False

    # ------------------------------------------------------------------ la inteligencia
    def evaluar(self):
        """Del lado de quien mueve: material, centro y avance de los peones, y un poco de movilidad del rey al final."""
        v = 0
        t = self.tablero
        for s in range(64):
            pz = t[s]
            if not pz:
                continue
            tipo = pz.lower()
            f, r = s % 8, s // 8
            x = VALOR[tipo]
            centro = 3.5 - max(abs(f - 3.5), abs(r - 3.5))
            if tipo in "nb":
                x += int(centro * 8)
            elif tipo == "p":
                avance = r if pz == "P" else 7 - r
                x += avance * 6 + (10 if 2 <= f <= 5 and avance >= 2 else 0)
            elif tipo == "q":
                x += int(centro * 3)
            v += x if pz.isupper() else -x
        return v if self.turno == "w" else -v

    def _ordenar(self, movs):
        t = self.tablero

        def k(m):
            cap = t[m[1]]
            return -(VALOR[cap.lower()] * 10 - VALOR[t[m[0]].lower()] if cap else 0) - (900 if m[2] == "q" else 0)
        return sorted(movs, key=k)

    def _buscar(self, prof, alfa, beta, tope):
        if time.monotonic() > tope:
            raise TimeoutError
        color = self.turno
        movs = self._ordenar(self.pseudo(color))
        hay = False
        for m in movs:
            u = self.hacer(m)
            if self.en_jaque(color):
                self.deshacer(u)
                continue
            hay = True
            if prof <= 1:
                v = -self.evaluar()
            else:
                v = -self._buscar(prof - 1, -beta, -alfa, tope)
            self.deshacer(u)
            if v > alfa:
                alfa = v
                if alfa >= beta:
                    break
        if not hay:
            return -MATE - prof if self.en_jaque(color) else 0
        return alfa

    def mejor(self, prof=2, segundos=1.5, error=0, rng=None):
        """El movimiento que elige la inteligencia. Con error (por ciento), a veces uno al azar de los legales."""
        rng = rng or random
        movs = self.legales()
        if not movs:
            return None
        if error and rng.random() * 100 < error:
            return rng.choice(movs)
        tope = time.monotonic() + max(0.05, segundos)
        elegido = None
        for p in range(1, max(1, prof) + 1):                   # cada vez más hondo, mientras quede tiempo
            try:
                mejores = []
                mejor_v = -10 ** 9
                for m in self._ordenar(movs):
                    u = self.hacer(m)
                    v = -self._buscar(p - 1, -10 ** 9, -mejor_v + 1, tope) if p > 1 else -self.evaluar()
                    if self.estado_rapido_mate():
                        v = MATE * 2
                    self.deshacer(u)
                    if v > mejor_v:
                        mejor_v, mejores = v, [m]
                    elif v == mejor_v:
                        mejores.append(m)
                elegido = rng.choice(mejores)
            except TimeoutError:
                break
        return elegido or rng.choice(movs)

    def estado_rapido_mate(self):
        """Tras mover: ¿el rival está en jaque mate? (para no dejar escapar un mate en una)."""
        if not self.en_jaque():
            return False
        color = self.turno
        for m in self.pseudo(color):
            u = self.hacer(m)
            ok = not self.en_jaque(color)
            self.deshacer(u)
            if ok:
                return False
        return True

    # ------------------------------------------------------------------ textos
    def piezas_txt(self, color):
        """Las piezas de un color, agrupadas: «rey en g1; dama en d1; torres en a1 y f1; ...»."""
        partes = []
        for tipo in "kqrbnp":
            pz = tipo.upper() if color == "w" else tipo
            cs = [casilla_txt(s) for s in range(64) if self.tablero[s] == pz]
            if not cs:
                continue
            if len(cs) == 1:
                partes.append(tr("{p} en {c}").format(p=NOMBRE[tipo], c=cs[0]))
            else:
                partes.append(tr("{p} en {c}").format(p=PLURAL[tipo], c=", ".join(cs[:-1]) + " " + tr("y") + " " + cs[-1]))
        return "; ".join(partes)

    def material(self, color):
        return sum(VALOR[p.lower()] for p in self.tablero if p and color_de(p) == color) // 100
