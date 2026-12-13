"""Puerto de pose del recinto: escribe únicamente en el cuerpo que lo ocupa."""
import math

from . import ciclo_vida as C, control_actor as A, posesion_estado as PE
from . import necesidades_npc as N


class Control:
    def __init__(self, escena):
        self.s = escena
        self.p = escena.p
        self.j = self.p.j
        self.host = PE.actor(self.p)
        self.cuerpo = C.cuerpo(self.p, self.host)["id"] if self.host is not None else C.cuerpo(self.p)["id"]
        self.firma = PE.firma(self.p)
        self.mundo = escena.mundo.origen

    def actor(self):
        return self.host if self.host is not None else self.j

    def vigente(self):
        p = self.p
        q = self.host
        return (p.app.partida is p and p.j is self.j and PE.firma(p) == self.firma
                and PE.actor(p) is q and C.cuerpo(p, q)["id"] == self.cuerpo)

    def pose(self):
        q = self.actor()
        return q.x, q.y, A.numero(A.estado(q).get("rumbo")) if self.host is not None else q.rumbo

    def poner(self, x, y, rumbo):
        q = self.actor()
        q.x, q.y = x, y
        if self.host is not None:
            A.estado(q)["rumbo"] = rumbo
        else:
            q.rumbo = rumbo

    def vehiculo(self):
        return self.j.veh if self.host is None else None

    def guardar(self):
        s = self.s
        xy = self.pose()[:2] if s._contexto is not None else s.xy
        rumbo = self.pose()[2] if s._contexto is not None else s.rumbo
        return {"mapa": s.l.mapa, "lugar": s.l.id, "cuerpo": self.cuerpo,
                "x": xy[0], "y": xy[1], "rumbo": rumbo}


def pertenece(p, q, escena=None):
    s = escena or getattr(p, "_combate_interior", None)
    return (s is not None and not s.terminada and getattr(s, "control", None) is not None
            and s.control.host is q and s.control.vigente()
            and p.mundo in (s.mundo, s.mundo.origen))


def publico(l):
    """Solo puertas nativas de cliente sin derechos personales pendientes."""
    return (l.tipo in ("bar", "taberna", "comida", "pizzeria", "tienda", "farmacia", "hospital", "ong")
            and not any(l.get(k) for k in ("requiere", "privado", "puerta_interior")))


def valida_guardado(p, q, d, recinto=None):
    if not isinstance(d, dict) or d.get("cuerpo") != C.cuerpo(p, q)["id"]:
        return None
    l = p.mundo.lugares.get(d.get("lugar"))
    if l is None or l.mapa != d.get("mapa") or q.dist(l.x, l.y) > 7:
        return None
    if not all(isinstance(d.get(k), (int, float)) and math.isfinite(d[k]) for k in ("x", "y", "rumbo")):
        return None
    if recinto is not None and (not 0 <= d["x"] <= recinto.ancho or not 0 <= d["y"] <= recinto.alto
                               or not recinto.transitable(d["x"], d["y"])):
        return None
    return l


def cerrar(p, q):
    s = getattr(p, "_combate_interior", None)
    if s is None or getattr(s, "control", None) is None or s.control.host is not q:
        return
    s.restaurar()
    while s in p.app.pila and p.app.pila[-1] is not s:
        menu = p.app.pila[-1]
        for nombre in ("al_cerrar", "al_terminar", "al_aceptar"):
            if hasattr(menu, nombre):
                setattr(menu, nombre, None)
        p.app.cerrar(menu)
    if s in p.app.pila:
        p.app.cerrar(s)
    else:
        s.cerrado()


def sin_paso(p, q):
    """La puerta no permite adelantar tiempo ni usar el movimiento del alma."""
    return (q is None or q.muerto or p.transicion or p.mision or p.trabajo
            or p.sis.posesion.supervisando() or N.oculto(p, q)
            or any(q in getattr(v, "pasajeros", ()) for v in p.vehiculos))
