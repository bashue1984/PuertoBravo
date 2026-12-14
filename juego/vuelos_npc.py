"""Continuación física de una aeronave al abandonar a su piloto real."""
import copy
import uuid

from . import ciclo_vida as C, necesidades_npc as N, nucleo_espiritu as NS
from . import vehiculo_actor as VA, vuelo_actor_estado as VE, vista_posesion as VP
from . import control_actor as A, vuelo_libre as VL
from .entidades import Persona
from .subsistemas import Subsistema, registrar


@registrar
class VuelosNPC(Subsistema):
    nombre = "vuelos_npc"

    def __init__(self, p):
        super().__init__(p)
        self.actuales = {}

    def conectar(self, eventos):
        eventos.escuchar("mapa_cargado", self._mapa)
        eventos.escuchar("vista_actor_cargada", self._vista)

    @property
    def datos(self):
        d = self.p.j.comunidad.vuelos_npc
        if not isinstance(d, dict):
            return {}
        d.setdefault("recibos", {})
        return d["recibos"] if isinstance(d["recibos"], dict) else {}

    def _mapa(self):
        self.actuales = {k: par for k, par in self.actuales.items() if par[1] in self.p.vehiculos}

    def _vista(self, actor, origen, destino, recibo):
        self._mapa()

    def registro(self, v):
        token = getattr(v, "vuelo_npc", None)
        r = self.datos.get(token)
        if (not isinstance(r, dict) or r.get("estado") != "activo" or r.get("v") != 1
                or r.get("id") != token or r.get("mapa") != self.p.mundo.id
                or r.get("vehiculo") != getattr(v, "_rv_id", None)):
            return None
        return r

    def controlado(self, v, q):
        r = self.registro(v)
        return bool(r and self.actuales.get(r["id"]) == (q, v)
                    and r["cuerpo"] == getattr(q, "ciclo_vida", {}).get("id")
                    and r["necesidades_id"] == getattr(q, "necesidades_id", None)
                    and getattr(v, "conductor", None) is q and getattr(q, "veh", None) is v
                    and q in getattr(v, "pasajeros", ()) and not getattr(v, "conductor_npc", None))

    def conserva(self, v):
        q = getattr(v, "conductor", None)
        return q is not None and self.controlado(v, q)

    def soltar_control(self, q):
        p = self.p
        v = VA.vehiculo(p, q)
        if (v is None or not v.modelo.get("vuela") or v.muerto or v.alt <= 0
                or VE.guardar(v) is None):
            return False
        anterior = v.conductor_npc["recibo"]
        token = uuid.uuid4().hex
        r = {"v": 1, "id": token, "estado": "activo", "mapa": p.mundo.id,
             "vehiculo": v._rv_id, "cuerpo": C.cuerpo(p, q)["id"],
             "necesidades_id": q.necesidades_id, "anterior": anterior}
        self.datos[token] = r
        self.actuales[token] = q, v
        v.viajes_npc_cerrados = sorted(VA.historial(getattr(v, "viajes_npc_cerrados", ())) | {anterior})
        v.__dict__.pop("conductor_npc", None)
        v.vuelo_npc, v.viaje_npc = token, True
        # No se toca posición, altura, fase, motor, velocidad ni bienes.
        return True

    def despegar(self, q, v):
        return VA.vehiculo(self.p, q) is v and VL.despegar(self.p, v, actor=q)

    def paso(self, v, dt):
        q = getattr(v, "conductor", None)
        if q is None or not self.controlado(v, q):
            return False
        VA.conducir(self.p, q, v, dt, teclas=())
        return True

    def posado(self, v, q):
        if self.controlado(v, q):
            self.terminar(v)
        elif VA.vehiculo(self.p, q) is v and getattr(v, "bajar_al_tocar", False):
            v.bajar_al_tocar = False
            VA.salir(self.p, q, forzado=True)

    def terminar(self, v):
        r = self.registro(v)
        if r is None:
            return False
        par = self.actuales.get(r["id"])
        if par is None or par[1] is not v or not self.controlado(v, par[0]):
            return False
        q = par[0]
        if not v.muerto and float(getattr(v, "alt", 0.) or 0.) > 0:
            return False
        r["estado"] = "cerrado"
        v.viajes_npc_cerrados = sorted(VA.historial(getattr(v, "viajes_npc_cerrados", ())) | {r["id"]})
        self.actuales.pop(r["id"], None)
        v.__dict__.pop("vuelo_npc", None)
        if q in v.pasajeros:
            v.pasajeros.remove(q)
        if getattr(q, "veh", None) is v:
            q.__dict__.pop("veh", None)
        if v.conductor is q:
            v.conductor = None
        v.ocupado = bool(v.pasajeros)
        if not q.muerto:
            q.x, q.y = self.p.mundo.punto_libre(v.x + 3, v.y)
            A.estado(q)["rumbo"] = v.rumbo
            if q not in self.p.personas:
                self.p.personas.append(q)
        return True

    def guardar_vehiculo(self, v):
        q = getattr(v, "conductor", None)
        if q is None or not self.controlado(v, q):
            return None
        fila = {k: copy.deepcopy(getattr(q, k)) for k in N._BASE if hasattr(q, k)}
        fila.update(x=v.x, y=v.y, muerto=bool(q.muerto), cuerpo=N.guardar_persona(q), ficha=copy.deepcopy(getattr(q, "ficha", None)))
        return {"v": 1, "vinculo": copy.deepcopy(self.registro(v)), "persona": fila,
                "motor_apagado": bool(getattr(v, "motor_apagado", False)),
                "en_marcha": bool(getattr(v, "en_marcha", False)),
                "arranque": max(0., A.numero(getattr(v, "arranque_npc", 0.)))}

    def fila_valida(self, fila):
        p = self.p
        d = fila.get("vuelo_npc")
        if (not isinstance(d, dict) or d.get("v") != 1 or "conductor_npc" in fila
                or not isinstance(fila.get("realismo_vehiculo"), dict)):
            return False
        r, persona = d.get("vinculo"), d.get("persona")
        c = persona.get("cuerpo") if isinstance(persona, dict) else None
        vida = c.get("ciclo_vida") if isinstance(c, dict) else None
        prueba = copy.deepcopy(persona)
        actual = isinstance(vida, dict) and NS.instantanea(p, prueba)
        migrada = prueba["cuerpo"]["ciclo_vida"].get("id") if actual else None
        if (not isinstance(r, dict) or not VP.recibo(r.get("id"))
                or type(r.get("v")) is not int or r["v"] != 1
                or not isinstance(r.get("cuerpo"), str) or not r["cuerpo"]
                or not isinstance(r.get("necesidades_id"), str) or not r["necesidades_id"]
                or self.datos.get(r["id"]) != r or r.get("estado") != "activo"
                or r.get("mapa") != p.mundo.id or not isinstance(vida, dict)
                or not actual or migrada != vida.get("id") or vida.get("desaparecido")
                or r.get("cuerpo") != vida.get("id") or r.get("necesidades_id") != c.get("necesidades_id")
                or r.get("vehiculo") != fila.get("realismo_vehiculo", {}).get("_rv_id")
                or not p.modelos.get(fila.get("modelo"), {}).get("vuela")
                or not VE.valido(fila.get("vuelo_fisico"), fila.get("modelo"))
                or fila["vuelo_fisico"]["alt"] <= 0 or not VA.fila_valida(p, fila)
                or persona.get("tag") is not None or persona.get("tipo") not in ("civil", "banda", "enemigo", "policia")
                or type(persona.get("muerto")) is not bool or not VE.finito(persona.get("salud"))
                or bool(vida.get("muerto")) != bool(persona.get("muerto"))
                or (persona["salud"] <= 0) != bool(persona.get("muerto"))
                or r.get("anterior") not in fila.get("viajes_npc_cerrados", ())
                or r["id"] in fila.get("viajes_npc_cerrados", ())):
            return False
        def competidor(f):
            if not isinstance(f, dict):
                return False
            veh = f.get("realismo_vehiculo")
            control = f.get("vuelo_npc")
            vinculo = control.get("vinculo") if isinstance(control, dict) else None
            return (isinstance(veh, dict) and veh.get("_rv_id") == r["vehiculo"]
                    or isinstance(vinculo, dict) and vinculo.get("cuerpo") == r["cuerpo"])
        if sum(competidor(f) for f in getattr(p, "_rv_pendientes", ())) > 1:
            return False
        actuales = [q for q in VA.presentes(p) if getattr(q, "ciclo_vida", {}).get("id") == r["cuerpo"]
                    or getattr(q, "necesidades_id", None) == r["necesidades_id"]]
        return len(actuales) <= 1 and all(getattr(q, "ciclo_vida", {}).get("id") == r["cuerpo"]
            and getattr(q, "necesidades_id", None) == r["necesidades_id"]
            and q.muerto == persona["muerto"] and (getattr(q, "veh", None) is None
                or getattr(q.veh, "_rv_id", None) == r["vehiculo"]) for q in actuales)

    def cargar_vehiculo(self, v, fila):
        if not self.fila_valida(fila) or v not in self.p.vehiculos or v.muerto:
            return False
        d, p = fila["vuelo_npc"], self.p
        r, persona = d["vinculo"], d["persona"]
        actuales = [q for q in VA.presentes(p) if getattr(q, "ciclo_vida", {}).get("id") == r["cuerpo"]]
        if getattr(v, "conductor", None) is not None or getattr(v, "pasajeros", ()) or v.ocupado:
            return len(actuales) == 1 and self.controlado(v, actuales[0])
        if actuales:
            q = actuales[0]
        else:
            q = Persona(persona["tipo"], v.x, v.y, persona["nombre"])
            for k in N._BASE:
                if k in persona:
                    setattr(q, k, copy.deepcopy(persona[k]))
            N.cargar_persona(q, persona["cuerpo"])
            q.muerto = persona["muerto"]
            q.ficha = copy.deepcopy(persona.get("ficha"))
        if q in p.personas:
            p.personas.remove(q)
        v.conductor, v.pasajeros, q.veh = q, [q], v
        q.x, q.y = v.x, v.y
        v.vuelo_npc, v.ocupado = r["id"], True
        v.motor_apagado, v.en_marcha = d.get("motor_apagado") is True, d.get("en_marcha") is True
        v.arranque_npc = max(0., A.numero(d.get("arranque")))
        self.actuales[r["id"]] = q, v
        return True
