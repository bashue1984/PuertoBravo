"""Cambio de vista corporal entre mapas nativos, sin viajar con el perfil del alma."""
import copy
import uuid

from . import vista_posesion as VP, vehiculos_vista as VV, posesion_estado as PE
from . import necesidades_npc as N, realismo_vehiculos as RV
from . import riesgos_persistentes, sucesion_laboral, familia_cuidados, transporte
from . import trucos_ferrocarril, trucos_policia, trucos_conflictos, trucos_armas
from .entidades import Objeto
from .i18n import tr
from .subsistemas import Subsistema, registrar


def _objeto(o):
    # Los casetes y las armas arrojadas ya tienen su propietario persistente.
    if o.tipo == "casete" or getattr(o, "_tr_arrojada", None):
        return False
    originales = {k: v for k, v in o.__dict__.items() if k not in ("id", "canal")}
    if not VV._simple(originales):
        return None
    datos = copy.deepcopy(originales)
    datos.setdefault("_vista_id", uuid.uuid4().hex)
    return datos


@registrar
class ViajePoseido(Subsistema):
    nombre = "viaje_poseido"

    def conectar(self, eventos):
        eventos.escuchar("antes_guardar", self.guardar_objetos)
        eventos.escuchar("antes_cambiar_mapa", self.guardar_objetos)
        eventos.escuchar("mapa_cargado", self.restaurar_objetos)
        eventos.escuchar("antes_cambiar_vista_actor", self._salir_servicios)
        eventos.escuchar("vista_actor_cargada", self._entrar_servicios)

    def _salir_servicios(self, actor, origen, destino, recibo):
        p = self.p
        p.sis.nucleo_regalos.cancelar()
        p.sis.interiores_fisicos._salir_mapa()
        p.sis.reparto_leche._guardar_npc()
        p.sis.reparto_leche._npc_persona = p.sis.reparto_leche._npc_vehiculo = None
        p.sis.produccion_sustancias.guardar()
        p.sis.produccion_sustancias.actores.clear()

    def _entrar_servicios(self, actor, origen, destino, recibo):
        p = self.p
        p.sis.interiores_fisicos._mapa_cargado()
        p.sis.reparto_leche._entrar_npc()
        p.sis.produccion_sustancias.mapa()

    def estado(self):
        if not isinstance(self.j.posesion.mundos, dict):
            self.j.posesion.mundos = {}
        return self.j.posesion.mundos

    def guardar_objetos(self):
        p = self.p
        if p.mundo.id not in self.estado():
            return
        filas = []
        for o in p.objetos:
            d = _objeto(o)
            if isinstance(d, dict):
                o._vista_id = d["_vista_id"]
                filas.append(d)
        self.estado()[p.mundo.id]["objetos"] = filas

    def restaurar_objetos(self):
        p = self.p
        if getattr(self, "_mapa_objetos", None) is p.mundo:
            return
        self._mapa_objetos = p.mundo
        e = self.estado().get(p.mundo.id)
        if not isinstance(e, dict):
            return
        existentes = {getattr(o, "_vista_id", None) for o in p.objetos}
        for d in e.get("objetos", ()):
            if (not isinstance(d, dict) or not VV._simple(d)
                    or not VP.recibo(d.get("_vista_id")) or d["_vista_id"] in existentes
                    or not isinstance(d.get("tipo"), str) or d.get("tipo") == "casete"
                    or not all(VP.finito(d.get(k)) for k in ("x", "y"))
                    or not (0 <= d["x"] <= p.mundo.ancho and 0 <= d["y"] <= p.mundo.alto)
                    or any(k in d for k in ("id", "canal"))):
                continue
            o = Objeto(d["tipo"], str(d.get("nombre", "")), d["x"], d["y"], str(d.get("sonido", "loc_objeto")))
            o.__dict__.update(copy.deepcopy(d))
            p.objetos.append(o)
            existentes.add(d["_vista_id"])

    def _preparar(self, q, destino, x, y, v):
        p = self.p
        datos = p.j.posesion.datos
        if not isinstance(datos, dict) or destino is None:
            return False
        if (not PE.dirigido(p, q) or not p.sis.posesion.autorizada() or p.truco_tiempo(1.) <= 0
                or p.sis.posesion._cuerpo != VP.cuerpo_jugador(p)
                or datos.get("mapa") != p.mundo.id
                or datos.get("cuerpo") != getattr(q, "ciclo_vida", {}).get("id")
                or datos.get("necesidades_id") != getattr(q, "necesidades_id", None)
                or "vista" in datos and not VP.valida(p, datos)
                or getattr(q, "veh", None) is not v
                or q not in list(N.actores(p)) or p.sis.posesion.supervisando() or p.j.veh is not None
                or p.transicion or p.mision or p.trabajo or p.pesca or p.forzando or getattr(p, "guerra", None)
                or getattr(p, "pol_control", None) or getattr(p, "pol_salidas", None)
                or getattr(p, "pol_pinchos", None) or p.j.perro and not p.j.perro_en_casa
                or getattr(p, "_combate_interior", None) is not None
                or destino is p.mundo or p.mapas.get(destino.id) is not destino
                or destino.tipo in ("recinto", "interior")
                or getattr(destino, "epoca", None) != getattr(p.mundo, "epoca", None)
                or not p.mapa_jugable(destino.id) or p.sis.mundo_abierto.cerrada(destino.id)
                or not all(VP.finito(n) for n in (x, y))
                or not (0 <= x <= destino.ancho and 0 <= y <= destino.alto)
                or q.muerto or q.salud <= 0):
            return False
        if v is not None and (v not in p.vehiculos or getattr(v, "conductor", None) is not q
                              or q not in getattr(v, "pasajeros", ())
                              or getattr(v, "_rv_id", None) != datos.get("vehiculo")
                              or (getattr(v, "conductor_npc", {}) or {}).get("recibo") != datos.get("viaje")):
            return False
        return self._custodia(q, v)

    def _custodia(self, q=None, v=None):
        p = self.p
        # Los servicios con otro controlador necesitan su propio adaptador:
        # se rechaza antes de tocar ninguna lista, pertenencia o recibo.
        for o in p.vehiculos:
            piloto = q if o is v else getattr(o, "conductor", None) if p.sis.vuelos_npc.conserva(o) else None
            if not o.muerto and VV.preparar(o, piloto) is None:
                return False
        conocidos = set(getattr(p, "_familia_actores", {})) | set(getattr(p, "_sucesion_actores", {}))
        conocidos.update(getattr(p, "_sucesion_empleados", {}))
        conocidos.update(getattr(p, "_tr_conflictos_personas", {}))
        conocidos.update(p.sis.produccion_sustancias.actores.values())
        conocidos.update(p.sis.interiores_fisicos.personal.actores.values())
        for a in N.actores(p):
            if a is not q and a.tag is not None and a not in conocidos:
                return False
        if any(_objeto(o) is None for o in p.objetos):
            return False
        if getattr(p.sis.doble_jugador, "actor", None) is not None:
            return False
        return True

    def cambiar(self, q, destino, x, y, v=None):
        p = self.p
        if not self._preparar(q, destino, x, y, v):
            p.decir(tr("Este traslado corporal no está disponible mientras otro servicio controla personas, vehículos o carga de esta localidad."), True)
            return False
        p.sis.posesion._cerrar_menus()
        origen = p.mundo
        token = uuid.uuid4().hex
        datos = p.j.posesion.datos
        vista = copy.deepcopy(datos.get("vista")) if VP.valida(p, datos) else VP.nueva(p, token)
        vista["recibo"] = token
        self._salir_vista(q, origen, destino, token, v)
        p.personas = [] if v is not None else [q]
        p.vehiculos = [v] if v is not None else []
        p.objetos = []
        p.explosiones, p.reflejos, p.radar_lista = [], [], []
        p.mez.mapa_acustico = None
        p.mundo = destino
        q.x, q.y, q.mapa = x, y, destino.id
        if v is not None:
            v.x, v.y, v.vel = x, y, 0.
        p.sis.posesion._mundo = destino
        datos.update(vista=vista, mapa=destino.id, x=x, y=y)
        p.sis.posesion.cambiar_contexto()
        p.sis.posesion.antes_guardar()
        self._entrar_vista(q, origen, destino, token, x, y)
        return True

    def _salir_vista(self, q, origen, destino, token, v=None):
        p = self.p
        self.estado().setdefault(origen.id, {})
        self.guardar_objetos()
        p.eventos.emitir("antes_cambiar_vista_actor", actor=q, origen=origen.id, destino=destino.id, recibo=token)
        riesgos_persistentes.guardar(p)
        sucesion_laboral.cambiar_mapa(p)
        familia_cuidados.cambiar_mapa(p)
        N.guardar(p, actores=[a for a in N.actores(p) if a is not q], mapa=origen.id, actor_vista=True)
        for o in p.vehiculos:
            if not o.muerto:
                o.vista_npc = True
        RV.cambiar_mapa(p, excluir=(v,) if v is not None else ())
        trucos_ferrocarril.guardar(p, cambio=True)
        trucos_policia.guardar(p)
        trucos_conflictos.guardar(p)
        trucos_armas.guardar(p)
        # Los vehículos propios siguen en el depósito nativo del propietario.
        # No se cobra seguro ni se hace explotar un coche al retirar la vista.
        for o in p.mis_vivos():
            if o is not p.j.veh:
                f = dict(p._veh_fuera_dict(o), n=int(getattr(o, "mio_n", 0)))
                p.mis_lejos = [a for a in p.mis_lejos if a.get("n") != f["n"]]
                p.mis_lejos.append(f)
        for o in p.vehiculos:
            o.callar()
        for o in p.objetos:
            if o.canal:
                o.canal.parar()
        for c in p.canales_lugar.values():
            c.parar()
        p.canales_lugar.clear()
        transporte.callar(p)
        p._transporte_mapa = None
        p.plazas_activas.clear()
        p.plazas_usadas.clear()
        p.ultimo_veh = None
        p.gps = None
        p.ambulancia = p.rendido = p.heli = p.t_heli = None
        p._reacciones = []
        p._air_services = {"flights": {}, "next": {}, "medical_request": None}
        p.vc_cambio_mapa()

    def _entrar_vista(self, q, origen, destino, token, x, y):
        p = self.p
        p.barrio_act = destino.barrio(x, y)["id"]
        p.cruce_act = destino.cruce(x, y)
        p.lugar_act = p.lugar_cercano(22)
        p.sup_act = None
        p._crear_casetes()
        p._reponer_veh_fuera()
        p._reponer_mis_vehiculos()
        N.restaurar(p, aislados=True)
        RV.entrando_mapa(p)
        sucesion_laboral.entrando_mapa(p)
        familia_cuidados.entrando_mapa(p)
        riesgos_persistentes.cargar(p)
        self.estado().setdefault(destino.id, {})
        self.restaurar_objetos()
        p.eventos.emitir("vista_actor_cargada", actor=q, origen=origen.id, destino=destino.id, recibo=token)

    def puede_volver_ancla(self, ancla, q=None):
        p = self.p
        if (not isinstance(ancla, dict) or p.j.veh is not None
                or ancla.get("cuerpo") != VP.cuerpo_jugador(p)
                or ancla.get("mapa") != p.j.mapa
                or not all(VP.finito(ancla.get(k)) and ancla[k] == getattr(p.j, k)
                           for k in ("x", "y", "rumbo"))):
            return False
        destino = p.mapas.get(ancla["mapa"])
        if destino is p.mundo:
            return True
        if (destino is None or p.transicion or getattr(p, "_combate_interior", None) is not None
                or p.mision or p.trabajo or p.pesca or p.forzando or getattr(p, "guerra", None)
                or getattr(p, "pol_control", None) or getattr(p, "pol_salidas", None)
                or getattr(p, "pol_pinchos", None) or p.j.perro and not p.j.perro_en_casa):
            return False
        return self._custodia(q, getattr(q, "veh", None))

    def volver_ancla(self, ancla):
        """Vuelve la vista del alma; ningún cuerpo ni vehículo viaja con ella."""
        p = self.p
        if p.sis.posesion.activa() or not self.puede_volver_ancla(ancla):
            return False
        destino = p.mapas.get(ancla["mapa"])
        if destino is None:
            return False
        if destino is p.mundo:
            return True
        origen, token = p.mundo, uuid.uuid4().hex
        # q=None: los recibos de todos los habitantes permanecen en origen.
        self._salir_vista(None, origen, destino, token)
        p.personas, p.vehiculos, p.objetos = [], [], []
        p.explosiones, p.reflejos, p.radar_lista = [], [], []
        p.mez.mapa_acustico = None
        p.mundo = destino
        self._entrar_vista(None, origen, destino, token, ancla["x"], ancla["y"])
        return True
