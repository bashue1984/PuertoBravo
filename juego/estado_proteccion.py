"""j.proteccion: las prendas de protección que llevas puestas y las que llevas quitadas (proteccion_piezas.py). Las que guardas
en casa van con lo demás del armario, en j.almacen.

Cada prenda es un diccionario: {"id", "estado" (lo que aguanta ahora), "max" (lo que aguanta recién reparada) y "rep" (las
veces que se ha reparado)}. Puesta hay una como mucho en cada zona.

j.blindaje es la suma de lo que aguantan las que llevas puestas, y se puede leer y cambiar como un número, que es como lo
usan las misiones, los trucos, la policía, la ropa con refuerzos, la red y los mods: al cambiarlo, se reparte entre las
prendas. En la partida se guarda también esa suma, con su clave de siempre, «blindaje»: una partida que solo trae el número
sale con las prendas que le corresponden."""
from .subsistemas import Estado

ZONAS = ("cuerpo", "cabeza", "brazos", "piernas")
# Las prendas que salen de un número suelto y lo que aguantan nuevas: hasta 100, un chaleco; hasta 150, una pechera; de
# ahí en adelante, la pechera y lo que falte entre el casco, los brazos y las piernas.
CHALECO, PECHERA = ("chaleco", 100.0), ("pechera", 150.0)
OTRAS = (("cabeza", "casco", 40.0), ("brazos", "brazos", 35.0), ("piernas", "piernas", 45.0))
TOPE = 100000.0


def nueva(ident, aguanta, estado=None):
    """Una prenda recién salida de la tienda, o con lo que le quede."""
    aguanta = float(aguanta)
    return {"id": str(ident), "estado": aguanta if estado is None else float(estado), "max": aguanta, "rep": 0}


def leer(x):
    """Una prenda leída de una partida, o None si no se entiende."""
    if not isinstance(x, dict) or not isinstance(x.get("id"), str) or not x["id"]:
        return None
    try:
        aguanta, estado, rep = float(x["max"]), float(x["estado"]), int(x.get("rep", 0))
    except (KeyError, TypeError, ValueError):
        return None
    if not 0 < aguanta <= TOPE or not 0 <= estado <= TOPE:
        return None
    return {"id": x["id"], "estado": min(estado, aguanta), "max": aguanta, "rep": max(0, rep)}


class EstadoProteccion(Estado):
    CAMPOS = (("puesta", "proteccion_puesta", {}),      # {zona: prenda}
              ("encima", "proteccion_encima", []))      # las que llevas quitadas

    def total(self):
        return float(sum(x["estado"] for x in self.puesta.values()))

    def quitar(self, n):
        """Gasta n puntos de lo que llevas puesto, empezando por el cuerpo. Devuelve las prendas que se han roto."""
        rotas = []
        for zona in ZONAS:
            x = self.puesta.get(zona)
            if n <= 0:
                break
            if x is None or x["estado"] <= 0:
                continue
            menos = min(x["estado"], n)
            x["estado"] -= menos
            n -= menos
            if x["estado"] <= 1e-6:
                x["estado"] = 0.0
                rotas.append(x)
        return rotas

    def poner_total(self, n):
        """Deja en n lo que aguanta todo lo que llevas puesto: j.blindaje = n."""
        n = min(TOPE, max(0.0, float(n)))
        falta = n - self.total()
        if abs(falta) < 1e-6:
            return
        if n <= 0:
            self.puesta.clear()
        elif falta < 0:
            self.quitar(-falta)
        else:
            self._subir(falta)

    def _subir(self, falta):
        for zona in ZONAS:                                       # primero, lo que ya llevas, hasta su tope
            x = self.puesta.get(zona)
            if x is not None:
                mas = min(falta, max(0.0, x["max"] - x["estado"]))
                x["estado"] += mas
                falta -= mas
        if falta <= 1e-6:
            return
        cuerpo = self.puesta.get("cuerpo")
        if cuerpo is None:
            ident, aguanta = CHALECO if falta <= CHALECO[1] else PECHERA
            cuerpo = self.puesta["cuerpo"] = nueva(ident, aguanta, min(falta, aguanta))
            falta -= cuerpo["estado"]
            for zona, ident, aguanta in OTRAS:
                if falta > 1e-6 and zona not in self.puesta:
                    self.puesta[zona] = nueva(ident, aguanta, min(falta, aguanta))
                    falta -= self.puesta[zona]["estado"]
        if falta > 1e-6:                                         # y lo que no quepa en ninguna, en la del cuerpo
            cuerpo["estado"] += falta
            cuerpo["max"] = max(cuerpo["max"], cuerpo["estado"])

    # ------------------------------------------------------------------ la partida guardada
    def a_dict(self):
        return dict(super().a_dict(), blindaje=self.total())

    def claves(self):
        return super().claves() + ["blindaje"]

    def de_dict(self, d):
        if "proteccion_puesta" in d or "proteccion_encima" in d:
            puesta, encima = d.get("proteccion_puesta"), d.get("proteccion_encima")
            leidas = {z: leer(x) for z, x in puesta.items() if z in ZONAS} if isinstance(puesta, dict) else {}
            self.puesta = {z: x for z, x in leidas.items() if x is not None}
            self.encima = [x for x in map(leer, encima) if x is not None] if isinstance(encima, list) else []
        elif "blindaje" in d:                                    # una partida que solo trae el número
            self.puesta, self.encima = {}, []
        try:
            n = float(d["blindaje"])
        except (KeyError, TypeError, ValueError):
            return
        if n == n and abs(n - self.total()) > 0.5:               # el número manda: puede venir de otra versión del juego
            self.poner_total(n)
