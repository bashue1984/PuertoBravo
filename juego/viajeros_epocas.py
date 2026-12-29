"""Recorridos de ida y vuelta en tableros de una misma época."""
from collections import deque, namedtuple

from . import ciclo_vida as C
from .i18n import tr


Paso = namedtuple("Paso", "mapa xy dentro destino espera", defaults=[False])


def _camino(suelo, inicio, meta):
    """Entre dos puntos transitables, sin pasar por paredes ni cortar esquinas."""
    cola = deque([inicio])
    anterior = {inicio: None}
    while cola:
        x, y = cola.popleft()
        if (x, y) == meta:
            camino = [(x, y)]
            while camino[-1] != inicio:
                camino.append(anterior[camino[-1]])
            return camino[::-1]
        for vecina in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
            if vecina in suelo and vecina not in anterior:
                anterior[vecina] = (x, y)
                cola.append(vecina)
    return []


def _tramos(datos, rutas):
    if not isinstance(datos, list):
        return
    fichas = {f["id"]: f for f in datos if isinstance(f, dict) and isinstance(f.get("id"), str)}
    for clave, titulo, _, filas, paradas in rutas:
        f = fichas.pop(clave, {})
        n, pausa, nombre = f.get("parada"), f.get("espera"), f.get("nombre")
        if (type(n) is not int or not 1 <= n <= len(paradas) or type(pausa) is not int or not 1 <= pausa <= 60
                or not isinstance(nombre, str) or not nombre.strip() or f.get("lugar") not in ("aire", "interior")):
            continue
        suelo = {(x, y): c for y, fila in enumerate(filas) for x, c in enumerate(fila) if c != "#"}
        puntos = {int(c): xy for xy, c in suelo.items() if c.isdigit()}
        camino = _camino(suelo, puntos[0], puntos[n])
        if camino:
            yield clave, titulo, nombre, paradas[n-1][0], camino, pausa, f["lugar"] == "interior", suelo.keys()


class Ronda:
    """Cada nombre recorre el mismo circuito desde su propia entrada.

    Solo se guarda el reloj por cuerpo y época. Al abrir el otro extremo de
    un paso entre mapas se encuentra a cada viajero en un único sitio.
    """
    def __init__(self, p, grupo, mapa, datos, rutas):
        self.p, self.grupo, self.mapa = p, grupo, mapa
        self.pasos, self.salidas = [], {}
        self.fraccion = 0.
        tramos = list(_tramos(datos, rutas)) if p.cfg["viajeros_epocas"] else []
        for i, (clave, _, nombre, lugar, camino, pausa, interior, suelo) in enumerate(tramos):
            if mapa == clave:
                self.suelo = suelo
            self.salidas[clave] = (nombre, len(self.pasos))
            self.pasos.extend(Paso(clave, xy, False, lugar) for xy in camino)
            self.pasos.extend([Paso(clave, camino[-1], interior, lugar, True)] * pausa)
            destino = tramos[(i+1) % len(tramos)][1] if len(tramos) > 1 else tr("Inicio del recorrido")
            self.pasos.extend(Paso(clave, xy, False, destino) for xy in reversed(camino))

    def activa(self):
        return self.mapa in self.salidas and self.p.cfg["viajeros_epocas"]

    def _tiempo(self):
        cuerpo = C.cuerpo(self.p)
        if not isinstance(cuerpo.get("viajeros_epocas"), dict):
            cuerpo["viajeros_epocas"] = {}
        reloj = cuerpo["viajeros_epocas"]
        t = reloj.get(self.grupo)
        return t if type(t) is int else 0

    def _aqui(self, t):
        for nombre, salida in self.salidas.values():
            paso = self.pasos[(salida + t) % len(self.pasos)]
            if paso.mapa == self.mapa:
                yield nombre, paso, self.pasos[(salida + t - 1) % len(self.pasos)]

    def actualizar(self, dt, pos):
        if not self.activa():
            return
        self.fraccion += dt
        segundos = int(self.fraccion)
        if not segundos:
            return
        self.fraccion -= segundos
        t = (self._tiempo() + segundos) % len(self.pasos)
        C.cuerpo(self.p)["viajeros_epocas"][self.grupo] = t
        for _, paso, antes in self._aqui(t):
            if paso.dentro != antes.dentro:
                sonido = "puerta_entrar" if paso.dentro else "puerta_salir"
            elif paso.mapa != antes.mapa or paso.xy != antes.xy:
                sonido = "paso_npc"
            else:
                continue
            dx, dy = paso.xy[0] - pos[0], paso.xy[1] - pos[1]
            distancia = abs(dx) + abs(dy)
            if distancia <= 6:
                self.p.app.son(sonido, vol=.4 / (1 + distancia * .4), pan=dx / 6)

    def ayuda(self):
        return " " + tr("J o N indica quién está aquí y adónde va.") if self.activa() else ""

    def _guia(self, pos, destino):
        camino = _camino(self.suelo, pos, destino)
        if len(camino) < 2:
            return tr("Estáis en la misma casilla.")
        dx, dy = camino[1][0] - pos[0], camino[1][1] - pos[1]
        rumbo = {(1, 0): tr("este"), (-1, 0): tr("oeste"), (0, 1): tr("sur"), (0, -1): tr("norte")}
        return tr("Pasos hasta allí: {n}. Sigue al {rumbo}.").format(n=len(camino)-1, rumbo=rumbo[dx, dy])

    def localizar(self, pos):
        if not self.activa():
            return
        voces = []
        for nombre, paso, _ in self._aqui(self._tiempo()):
            if paso.dentro:
                voz = tr("{nombre} está dentro de {lugar}.").format(nombre=nombre, lugar=paso.destino)
            elif paso.espera:
                voz = tr("{nombre} descansa al aire libre en {lugar}.").format(nombre=nombre, lugar=paso.destino)
            else:
                voz = tr("{nombre} va hacia {destino}.").format(nombre=nombre, destino=paso.destino)
            x, y = paso.xy
            voces.extend((voz, tr("Columna {x}, fila {y}.").format(x=x+1, y=y+1), self._guia(pos, paso.xy)))
        self.p.app.decir(" ".join(voces) or tr("Ahora no pasa nadie por aquí."), True)
