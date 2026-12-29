"""Recorridos de turno por los muelles. El reloj común evita duplicar a un viajero al cambiar de sector."""
from . import frentes_plano
from .i18n import tr


def ayuda():
    return tr("J o N localizan a los tripulantes. Pulsa punto para esperar un turno.")


def circuito(m):
    """El itinerario conserva cada casilla y ambos lados de las puertas."""
    puntos = {}
    suelo = set()
    for y, fila in enumerate(m["filas"]):
        for x, c in enumerate(fila):
            if c != "#":
                suelo.add((x, y))
            if c.isdigit():
                puntos[int(c)] = (x, y)
    xy = puntos[0]
    pasos = [(m["id"], xy, 0, 0)]
    for n in (1, 2, 3, 5, 4):
        if n not in puntos:
            continue
        for tecla in frentes_plano._ruta(suelo, xy, puntos[n]):
            dx, dy = frentes_plano.FLECHAS[tecla]
            xy = xy[0] + dx, xy[1] + dy
            pasos.append((m["id"], xy, 0, n))
        if n != 4:
            pasos.extend([(m["id"], xy, n, n)] * 3)
            pasos.append((m["id"], xy, 0, n))
    return pasos


class Tripulacion:
    def __init__(self, s, sectores):
        self.s = s
        self.demora = 0
        self.ruta = []
        self.personal = []
        for clave in sectores:
            m = s.mapas[clave]
            nombre = m.get("tripulante")
            if isinstance(nombre, str) and nombre.strip():
                self.personal.append((nombre.strip(), len(self.ruta)))
            self.ruta.extend(circuito(m))
        t = s.d.get("segundo_tripulacion")
        self.t = t if type(t) is int and t >= 0 else 0

    def posiciones(self):
        if self.s.p.cfg["viajeros_epocas"]:
            for nombre, origen in self.personal:
                yield nombre, self.ruta[(origen + self.t) % len(self.ruta)]

    def localizar(self):
        partes = []
        for nombre, (clave, xy, dentro, rumbo) in self.posiciones():
            m = self.s.mapas[clave]
            prefijo = nombre + ". " + tr(m["nombre"]) + ". "
            if dentro:
                texto = tr("Dentro de {lugar}.").format(lugar=tr(m["paradas"][dentro - 1]))
            elif not rumbo:
                texto = tr("Inicio del recorrido")
            else:
                texto = tr("En camino a {lugar}.").format(lugar=tr(m["paradas"][rumbo - 1]))
            if clave == self.s.clave:
                pasos = self.s.camino_hasta(xy)
                texto += " " + (tr("A {n} pasos, {rumbo}.").format(n=len(pasos), rumbo=self.s.direcciones[pasos[0]][2])
                                if pasos else tr("Aquí"))
            partes.append(prefijo + texto)
        if partes:
            self.s.anunciar(" ".join(partes))

    def avanzar(self, dt):
        s = self.s
        if not self.personal or not s.p.cfg["viajeros_epocas"]:
            return
        self.demora += dt
        if self.demora < 1:
            return
        previo = dict(self.posiciones())
        self.t += int(self.demora)
        self.demora %= 1
        s.d["segundo_tripulacion"] = self.t
        for nombre, (clave, xy, dentro, _) in self.posiciones():
            if clave != s.clave or len(s.camino_hasta(xy)) > 2:
                continue
            anterior, pos, antes, _ = previo[nombre]
            if anterior != clave:
                s.app.son("paso_acera0", vol=.24)
            elif antes != dentro:
                frase = tr("{nombre} entra en {lugar}.") if dentro else tr("{nombre} sale de {lugar}.")
                s.app.decir(frase.format(nombre=nombre, lugar=s.nombre(antes or dentro)), False, prioridad="secundario")
            elif pos != xy:
                s.app.son("paso_acera" + str(self.t % 2), vol=.2)
