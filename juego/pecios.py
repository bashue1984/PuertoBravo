"""Buceo con propulsor y pecios (issue 58, versión 1.8.0).

- El equipo de buceo con propulsor se compra en las tiendas náuticas (j.equipo_buceo). Con él, al bucear con la X,
  tienes aire para mucho más rato, el propulsor te lleva deprisa (se oye su zumbido mientras te mueves) y te cansas menos.
- En el fondo del mar hay pecios (pecios, en vida.json): barcos y aparatos hundidos, cada uno con lo que guarda. Buceando
  con el equipo, el sonar del propulsor da un ping desde el pecio más cercano que aún tiene algo, cada vez más a menudo al
  acercarte. Dentro del pecio, cada pocos segundos encuentras una de sus cosas: un objeto de valor para la mochila, que se
  vende en las casas de empeños, o dinero. Lo encontrado no vuelve a salir y se ve en el móvil.

Los números y las frases están en los datos (vida.json: buceo y pecios).
"""
from .i18n import tr
from . import infancia_pertenencias as IP
import math
import random

from .ajustes import Ajustes

AJ = Ajustes("buceo", {
    "precio_equipo": 1800, "aire_segundos": 240, "vel_propulsor": 3.4, "cansancio": 35, "deteccion": 260, "cada": 4, "ping_min": 0.6, "ping_max": 3.0,
}, {
    "frases_llegas": [tr("Llegas a {nombre}. {desc}")],
    "frases_encuentras": [tr("Entre los restos encuentras {cosa}.")],
    "frases_vacio": [tr("Ya no queda nada en {nombre}.")],
    "frases_todos": [tr("¡Has registrado todos los pecios del mar!")],
})
PECIOS = []


def configurar(datos):
    PECIOS.clear()
    for p in datos.get("pecios") or []:
        try:
            x, y = float(p["xy"][0]), float(p["xy"][1])
        except (KeyError, TypeError, ValueError, IndexError):
            continue
        cosas = [{"id": str(c.get("id")), "nombre": str(c.get("nombre") or c.get("id")), "objeto": str(c.get("objeto") or ""), "euros": max(0, int(c.get("euros", 0) or 0))}
                 for c in (p.get("cosas") or []) if isinstance(c, dict) and c.get("id")]
        PECIOS.append({"id": str(p.get("id")), "nombre": str(p.get("nombre") or p.get("id")), "mapa": str(p.get("mapa") or "mar"), "x": x, "y": y,
                       "radio": max(5.0, float(p.get("radio", 25) or 25)), "desc": str(p.get("desc") or ""), "cosas": cosas})


def total_cosas():
    return sum(len(p["cosas"]) for p in PECIOS)


def opcion_nautica(p):
    from .menus import Opcion
    j = p.j

    def comprar():
        if j.equipo_buceo:
            return p.app.decir(tr("Ya tienes el equipo de buceo con propulsor."), True)
        if p.pagar(AJ.entero("precio_equipo")):
            j.equipo_buceo = True
            p.son("recoger", cat="interfaz")
            p.app.decir(tr("Equipo de buceo con propulsor comprado: botellas, aletas y un propulsor con sonar. En el agua, la X te sumerge."), True)
    return Opcion(lambda: tr("Equipo de buceo con propulsor: ya es tuyo") if j.equipo_buceo else tr("Equipo de buceo con propulsor: {precio} euros").format(precio=AJ.entero("precio_equipo")), comprar,
                  ayuda=tr("Con él aguantas bajo el agua unos {s} segundos, buceas deprisa y su sonar te lleva a los pecios del fondo del mar, que guardan objetos de valor. "
                           "Para bucear, bájate del barco en el mar y pulsa X.").format(s=AJ.entero("aire_segundos")))


def equipo_disponible(p):
    return bool(p.j.equipo_buceo and IP.permitido(p, "equipo", "equipo_buceo"))


class Pecios:
    """Mixin de Partida."""

    def pecios_iniciar(self):
        self._t_ping = 0.0
        self._t_hallazgo = 0.0
        self._pecio_dentro = None
        self._canal_propulsor = None

    def con_propulsor(self):
        return bool(self.buceando and equipo_disponible(self))

    def propulsor_sonido(self, moviendo):
        quiere = self.con_propulsor() and moviendo
        if quiere and self._canal_propulsor is None:
            self._canal_propulsor = self.son("propulsor", bucle=True, vol=0.5)
        elif not quiere and self._canal_propulsor is not None:
            self._canal_propulsor.parar()
            self._canal_propulsor = None

    def _pendientes(self, pe):
        return [c for c in pe["cosas"] if pe["id"] + ":" + c["id"] not in self.j.pecios]

    def pecios_paso(self, dt):
        """Buceando con el equipo: el sonar y los hallazgos."""
        if not self.con_propulsor():
            self._pecio_dentro = None
            return
        j = self.j
        cand = [(math.hypot(pe["x"] - j.x, pe["y"] - j.y), pe) for pe in PECIOS if pe["mapa"] == self.mundo.id and self._pendientes(pe)]
        if not cand:
            return
        d, pe = min(cand, key=lambda c: c[0])
        if d <= pe["radio"]:
            if self._pecio_dentro is not pe["id"]:
                self._pecio_dentro = pe["id"]
                self._t_hallazgo = AJ("cada")
                self.son("pecio_cruje", xy=(pe["x"], pe["y"]), vol=0.8)
                self.decir(AJ.frase("frases_llegas", nombre=pe["nombre"], desc=pe["desc"]).strip())
            self._t_hallazgo -= dt
            if self._t_hallazgo <= 0:
                self._t_hallazgo = AJ("cada")
                self._hallazgo(pe)
            return
        self._pecio_dentro = None
        if d > AJ("deteccion"):
            return
        self._t_ping -= dt
        if self._t_ping <= 0:
            self._t_ping = AJ("ping_min") + (AJ("ping_max") - AJ("ping_min")) * d / AJ("deteccion")
            self.son("pecio_sonar", xy=(pe["x"], pe["y"]), ref=40, maxd=AJ("deteccion") + 60, vol=0.8)

    def _hallazgo(self, pe, cosa=None):
        j = self.j
        pendientes = self._pendientes(pe)
        if not pendientes or (cosa is not None and cosa not in pendientes):
            return False
        c = random.choice(pendientes) if cosa is None else cosa
        if c["objeto"]:
            if not self.moc_meter(c["objeto"], False):
                return False                                  # la mochila va llena: la cosa sigue ahí
        if c["euros"]:
            if self.en_servidor:
                self.decir(tr("En un servidor en línea el dinero del fondo no cuenta: el dinero lo lleva el servidor."))
            else:
                self.dar_dinero(c["euros"])
        j.pecios.append(pe["id"] + ":" + c["id"])
        self.son("recoger", cat="interfaz")
        self.decir(AJ.frase("frases_encuentras", cosa=c["nombre"]) + (tr(" A la mochila: en una casa de empeños te lo compran.") if c["objeto"] else ""))
        if not self._pendientes(pe):
            self.decir(AJ.frase("frases_vacio", nombre=pe["nombre"]))
            if all(not self._pendientes(q) for q in PECIOS):
                self.decir(AJ.frase("frases_todos"))
        return True

    def pecios_txt(self):
        n = sum(1 for x in self.j.pecios if any(x == pe["id"] + ":" + c["id"] for pe in PECIOS for c in pe["cosas"]))
        return tr("Pecios: {n} de {t} hallazgos").format(n=n, t=total_cosas())
