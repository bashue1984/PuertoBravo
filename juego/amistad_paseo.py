"""Puente del paseo social nativo al mismo cuerpo de la amistad infantil."""
import copy
import math
import uuid

from . import ciclo_vida as C, posesion_estado as PE, agua_actor as AA

CAMPOS = ("pid", "nombre", "lugar", "x", "y", "t_paso", "metros", "puntos",
          "px", "py", "hasta", "sitios", "plan", "andar", "aviso_tarde", "amistad_recibo")


def valido(a):
    return (isinstance(a, dict) and isinstance(a.get("pid"), str)
            and all(isinstance(a.get(k), (int, float)) and math.isfinite(a[k])
                    for k in ("x", "y", "t_paso", "metros", "puntos", "px", "py", "hasta"))
            and isinstance(a.get("sitios"), list) and all(isinstance(k, str) for k in a["sitios"])
            and all(a.get(k) is None or isinstance(a.get(k), str) for k in ("nombre", "lugar", "plan", "amistad_recibo")))


def mapa(p):
    return getattr(p, "_necesidades_mapa_exterior", None) or p.mundo.id


class Paseo:
    def __init__(self, amistad):
        self.s = amistad
        self.p = amistad.p
        self.vehiculo = None

    def corresponde(self, pers):
        return pers.get("id") == self.s.datos.get("amistad_persona", {}).get("id")

    def disponible(self, pers):
        if not self.corresponde(pers):
            return False
        q = self.s.restaurar()
        return (q is not None and not q.muerto and not q.hostil and not PE.activa(self.p)
                and q.estado in ("quieto", "pasea") and not q.necesidades_npc.get("fase")
                and not any(q in getattr(v, "pasajeros", ()) for v in self.p.vehiculos)
                and self.s.presencia(pers))

    def iniciar(self, a):
        r, q = self.s.registro_actual(), self.s.actor
        if (r is None or q is None or self.s._actuales(r) != [q] or not valido(a)
                or a["pid"] != self.s.datos.get("amistad_persona", {}).get("id")):
            return False
        recibo = uuid.uuid4().hex
        a["amistad_recibo"] = recibo
        r["paseo"] = {"v": 1, "recibo": recibo, "jugador": C.cuerpo(self.p)["id"],
                       "cuerpo": r["cuerpo"]["id"], "necesidades_id": q.necesidades_id}
        return self.paso(a)

    def estado(self):
        r = self.s.registro_actual()
        estado = r.get("paseo") if r else None
        return estado if isinstance(estado, dict) else None

    def vigente(self, a):
        r, e = self.s.registro_actual(), self.estado()
        return (self.s.vigente() and r is not None and e is not None and not PE.activa(self.p)
                and e.get("v") == 1 and isinstance(e.get("recibo"), str) and bool(e["recibo"])
                and valido(a) and a["pid"] == self.s.datos.get("amistad_persona", {}).get("id")
                and self.p.acompanante is a and e["recibo"] == a.get("amistad_recibo")
                and e.get("jugador") == C.cuerpo(self.p)["id"] and not C.cuerpo(self.p).get("muerto")
                and e.get("cuerpo") == r["cuerpo"]["id"] and not r["cuerpo"].get("muerto")
                and valido(a))

    def preparar_mapa(self):
        """Reanuda solo nuestro recibo tras carga, o tras el cambio nativo de mapa."""
        r, e = self.s.registro_actual(), self.estado()
        if r is None or e is None or not self.s.vigente():
            return
        a = self.p.acompanante
        if a is None:
            datos = e.get("datos")
            if not valido(datos):
                return
            self.p.acompanante = a = copy.deepcopy(datos)
        if not self.vigente(a):
            if a.get("amistad_recibo") == e.get("recibo"):
                self.p.acompanante = None
            r.pop("paseo", None)
            return
        q = self.s.actor
        if q is not None and self.s.registro is r and q.ciclo_vida is r["cuerpo"]:
            if (q not in self.p.personas and r.get("mapa") != mapa(self.p)
                    and not any(q in getattr(v, "pasajeros", ()) for v in self.p.vehiculos)):
                self.p.personas.append(q)  # el mismo objeto cruza con su paseo
        if r.get("mapa") != mapa(self.p):
            a["x"], a["y"] = self.p.pos()
            a["px"], a["py"] = self.p.pos()
        r["mapa"] = mapa(self.p)
        r["x"], r["y"] = a["x"], a["y"]

    def paso(self, a):
        r, q, e = self.s.registro_actual(), self.s.actor, self.estado()
        if not self.vigente(a) or q is None or self.s._actuales(r) != [q]:
            self.cancelar(a)
            return False
        if q.necesidades_id != e.get("necesidades_id") or q.ciclo_vida is not r["cuerpo"]:
            self.cancelar(a)
            return False
        if getattr(self.p, "_necesidades_mapa_exterior", None):
            return True  # el recinto controla su pose temporal, no el paseo exterior
        v = self.p.j.veh
        if not self.asiento(q, v, e):
            self.cancelar(a)
            return False
        q.x, q.y = (v.x, v.y) if v is not None else (a["x"], a["y"])
        q.bloque, q.estado = None, "quieto"
        q.necesidades_lugar = q.necesidades_mapa = None
        r["mapa"] = mapa(self.p)
        e["datos"] = {k: copy.deepcopy(a[k]) for k in CAMPOS if k in a}
        return True

    def asiento(self, q, v, e):
        actual = getattr(q, "veh", None)
        if actual is not None and (actual is not self.vehiculo
                or getattr(q, "_amistad_asiento", None) != e["recibo"]):
            return False  # otro controlador ya tiene la custodia
        if self.vehiculo is not None and self.vehiculo is not v:
            if not self.soltar_asiento(q, e):
                return False
        if v is not None:
            if not hasattr(v, "pasajeros"):
                v.pasajeros = []
            if q not in v.pasajeros:
                v.pasajeros.append(q)
            if q in self.p.personas:
                self.p.personas.remove(q)
            q.veh, q._amistad_asiento, self.vehiculo = v, e["recibo"], v
        return True

    def soltar_asiento(self, q, e):
        v = self.vehiculo
        self.vehiculo = None
        if v is None:
            return True
        if (q is None or getattr(q, "_amistad_asiento", None) != e.get("recibo")
                or getattr(q, "veh", None) is not v or q not in getattr(v, "pasajeros", ())
                or q.ciclo_vida.get("id") != e.get("cuerpo")
                or PE.actor(self.p) is q or getattr(v, "conductor", None) is q):
            return False
        v.pasajeros.remove(q)
        q.__dict__.pop("veh", None)
        q.__dict__.pop("_amistad_asiento", None)
        q.x, q.y = self.p.mundo.punto_libre(v.x + 3., v.y)
        if self.p.mundo.tipo == "mar" and not q.muerto:
            AA.entrar(self.p, q)
        if q not in self.p.personas:
            self.p.personas.append(q)
        return True

    def guardar(self):
        a = self.p.acompanante
        if a is not None and a.get("amistad_recibo"):
            self.paso(a)

    def cancelar(self, a):
        """No concede el premio de un paseo si su cuerpo o controlador desaparece."""
        r = self.s.registro_actual()
        e = r.get("paseo", {}) if r else {}
        if e.get("recibo") and e["recibo"] == a.get("amistad_recibo"):
            self.soltar_asiento(self.s.actor, e)
            r.pop("paseo", None)
        if self.p.acompanante is a:
            self.p.acompanante = None

    def terminar(self, a):
        if not self.vigente(a):
            self.cancelar(a)
            return False
        q, r = self.s.actor, self.s.registro_actual()
        if not self.paso(a):
            return False
        if q is not None:
            if not self.soltar_asiento(q, r["paseo"]):
                self.cancelar(a)
                return False
            l = self.p.lugares.get(r["lugar"])
            if l is not None and l.mapa == mapa(self.p) and q.dist(l.x, l.y) <= 16:
                q.necesidades_lugar, q.necesidades_mapa = l.id, l.mapa
        r.pop("paseo", None)
        self.vehiculo = None
        self.s.guardar()
        return True

    def cambio_cuerpo(self):
        a = self.p.acompanante
        if a is not None and a.get("amistad_recibo"):
            self.cancelar(a)
