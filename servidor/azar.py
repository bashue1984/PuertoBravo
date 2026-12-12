"""El azar con semilla del servidor (issue 154, apartado 6): el mismo archivo, byte a byte, en juego/azar_comun.py y en
servidor/azar.py, como ed25519.py y firma.py.

En un servidor que lleva el azar de los juegos de dinero, el juego no tira los dados con su propio azar: pide una semilla
al servidor y cada tirada sale de esa semilla y de su número. Así el servidor puede repetir la tirada y saber cuánto pudo
pagar de verdad antes de reconocer el premio.

El generador es propio (un contador y SHA-256), sin el módulo random, para que dé lo mismo en cualquier versión de Python
desde la 3.8 y en cualquier máquina. Solo usa la biblioteca de serie.
"""
import hashlib

# Las diez líneas de la máquina de cinco rodillos: la fila de cada rodillo, de izquierda a derecha.
DIBUJOS = ((1, 1, 1, 1, 1), (0, 0, 0, 0, 0), (2, 2, 2, 2, 2), (0, 1, 2, 1, 0), (2, 1, 0, 1, 2),
           (0, 0, 1, 2, 2), (2, 2, 1, 0, 0), (1, 0, 0, 0, 1), (1, 2, 2, 2, 1), (0, 1, 0, 1, 0))


class Generador:
    """Números al azar que salen siempre iguales de la misma semilla y el mismo número de tirada."""

    def __init__(self, semilla, idx):
        self._base = hashlib.sha256(("puertobravo-azar|%s|%d" % (semilla, int(idx))).encode("utf-8")).digest()
        self._n = 0
        self._resto = b""

    def _u64(self):
        if len(self._resto) < 8:
            self._resto += hashlib.sha256(self._base + self._n.to_bytes(8, "big")).digest()
            self._n += 1
        trozo, self._resto = self._resto[:8], self._resto[8:]
        return int.from_bytes(trozo, "big")

    def random(self):
        return (self._u64() >> 11) / float(1 << 53)

    def randint(self, a, b):
        return int(a) + min(int(b) - int(a), int(self.random() * (int(b) - int(a) + 1)))

    def uniform(self, a, b):
        return a + (b - a) * self.random()

    def choice(self, seq):
        return seq[min(len(seq) - 1, int(self.random() * len(seq)))]

    def choices(self, poblacion, weights=None, k=1):
        pesos = [max(0.0, float(w)) for w in (weights if weights is not None else [1] * len(poblacion))]
        total = sum(pesos)
        out = []
        for _ in range(k):
            if total <= 0:
                out.append(self.choice(poblacion))
                continue
            x, acum = self.random() * total, 0.0
            elegido = poblacion[-1]
            for elem, w in zip(poblacion, pesos):
                acum += w
                if x < acum:
                    elegido = elem
                    break
            out.append(elegido)
        return out


def simbolo(rng, maquina):
    """Un símbolo de un rodillo, según su peso."""
    sims = maquina["simbolos"]
    return rng.choices(sims, weights=[max(0, s.get("peso", 1)) for s in sims])[0]


def paga_tres(maquina, r, apuesta):
    """Lo que paga una tirada de tres rodillos."""
    if r[0]["id"] == r[1]["id"] == r[2]["id"]:
        return apuesta * int(r[0].get("paga", 0) or 0)
    if r[0]["id"] == r[1]["id"] or r[1]["id"] == r[2]["id"] or r[0]["id"] == r[2]["id"]:
        return apuesta * int(maquina.get("dobles", 0) or 0)
    return 0


def paga_lineas(filas, apuesta, lineas):
    """Lo que pagan las líneas jugadas de la máquina de cinco rodillos, y cuántas estrellas han salido."""
    total = 0
    for d in DIBUJOS[:max(1, int(lineas))]:
        simbolos = [filas[d[c]][c] for c in range(5)]
        primero = simbolos[0]
        if primero.get("dispersa"):
            continue
        n = 1
        while n < 5 and simbolos[n]["id"] == primero["id"]:
            n += 1
        if n >= 3:
            total += apuesta * int(primero.get("paga", 0) or 0) * (n - 2)
    return total, sum(1 for f in filas for s in f if s.get("dispersa"))


def tirada(semilla, idx, maquina, apuesta, lineas=1, decisiones=None, giros_gratis=0, doblar_max=5):
    """Repite una tirada entera de una máquina y dice lo que pudo cobrar: {"paga", "gratis", "bote"}.

    decisiones: en la de retener, los rodillos retenidos antes de volver a tirar (o None si no se volvió a tirar); en la
    escalera, las apuestas a alto (True) o bajo (False) de cada vez que se dobló, en orden."""
    rng = Generador(semilla, idx)
    modo = maquina.get("modo", "clasica")
    apuesta = max(0, int(apuesta))
    out = {"paga": 0, "gratis": 0, "bote": False}
    if modo == "rueda":
        out["paga"] = apuesta * int(simbolo(rng, maquina).get("paga", 0) or 0)
        return out
    if modo == "lineas":
        filas = [[simbolo(rng, maquina) for _ in range(5)] for _ in range(3)]
        out["paga"], estrellas = paga_lineas(filas, apuesta, lineas)
        if estrellas >= 3:
            out["gratis"] = max(0, int(giros_gratis))
        return out
    r = [simbolo(rng, maquina) for _ in range(3)]
    if modo == "bote":
        if all(s.get("bote") for s in r):
            out["bote"] = True
            return out
        out["paga"] = paga_tres(maquina, [s if not s.get("bote") else dict(s, paga=0) for s in r], apuesta)
        return out
    g = paga_tres(maquina, r, apuesta)
    if modo == "retener":
        if not g and decisiones is not None:
            quedan = {int(i) for i in decisiones if str(i).isdigit()}
            r = [r[i] if i in quedan else simbolo(rng, maquina) for i in range(3)]
            g = paga_tres(maquina, r, apuesta)
        out["paga"] = g
        return out
    if modo == "escalera" and g:
        premio, carta = g, rng.randint(2, 13)
        tope = apuesta * int(maquina.get("dobles", 2) or 2) * 2 ** max(0, int(doblar_max))
        for alto in decisiones or ():
            nueva = rng.randint(1, 14)
            while nueva == carta:
                nueva = rng.randint(1, 14)
            if (nueva > carta) if alto else (nueva < carta):
                premio, carta = premio * 2, nueva
                if premio >= tope:
                    break
            else:
                premio = 0
                break
        out["paga"] = premio
        return out
    out["paga"] = g
    return out
