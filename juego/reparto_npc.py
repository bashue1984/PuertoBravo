"""Repartidores reales: ruta física, carga finita y salario reservado una sola vez."""
import copy
import math
import uuid

from . import ciclo_vida as C, necesidades_npc as N, realismo_vehiculos as RV
from . import energia_vehiculos as EV, envases_leche as EL
from .entidades import Persona
from .recursos_oficios import AJ
from . import redes_urbanas as RU
from .i18n import tr


def estado(s, crear=False):
    b = s._libro()
    if b is None:
        return None
    r = b.get("reparto_npc")
    if r is None and not crear:
        return None
    if r is None:
        r = b["reparto_npc"] = {"v": 1, "habilitado": True, "ultimo": -1, "ronda": None, "salarios": 0}
    if (not isinstance(r, dict) or r.get("v") != 1 or type(r.get("habilitado")) is not bool
            or type(r.get("ultimo")) is not int or type(r.get("salarios")) is not int or r["salarios"] < 0
            or any(not isinstance(r.get(k, 0), (int, float)) or isinstance(r.get(k, 0), bool)
                   or not math.isfinite(r.get(k, 0)) or r.get(k, 0) < 0 for k in ("carga", "electricidad"))
            or type(r.get("flota_perdida", False)) is not bool):
        return None
    vuelta = r.get("ronda")
    if vuelta is not None:
        cfg = s.configuracion()
        pedidos = cfg["clientes"]
        ids = {x["lugar"] for x in pedidos}
        if (not isinstance(vuelta, dict) or vuelta.get("estado") not in ("activo", "cobrado", "interrumpido")
                or vuelta.get("clientes") != pedidos or vuelta.get("modelo") not in AJ.lista("modelos_electricos")
                or not isinstance(vuelta.get("mapa"), str) or vuelta.get("mapa") not in s.p.mapas or not isinstance(vuelta.get("id"), str)
                or not isinstance(vuelta.get("nombre"), str) or vuelta.get("genero") not in ("h", "m")
                or not isinstance(vuelta.get("cuerpo"), dict) or vuelta["cuerpo"].get("id") != vuelta["id"]
                or not isinstance(vuelta.get("bolsillo"), dict) or type(vuelta["bolsillo"].get("dinero")) is not int
                or vuelta["bolsillo"]["dinero"] < 0 or type(vuelta.get("precio")) is not int or not 0 < vuelta["precio"] <= 1000000
                or not isinstance(vuelta.get("entregados"), list)
                or any(not isinstance(x, str) for x in vuelta["entregados"]) or not set(vuelta["entregados"]) <= ids
                or len(set(vuelta["entregados"])) != len(vuelta["entregados"])
                or type(vuelta.get("carga")) is not int or not 0 <= vuelta["carga"] <= sum(x["cantidad"] for x in pedidos)
                or type(vuelta.get("reserva")) is not int or not 0 <= vuelta["reserva"] <= cfg["salario"]
                or vuelta["estado"] != "activo" and vuelta["reserva"] != 0
                or any(not isinstance(vuelta.get(k), (int, float)) or not math.isfinite(vuelta[k])
                       or vuelta[k] < 0 for k in ("x", "y", "bateria", "salud", "salud_vehiculo"))
                or not isinstance(vuelta.get("ruta"), list)
                or any(not isinstance(x, (list, tuple)) or len(x) != 2
                       or any(not isinstance(n, (int, float)) or not math.isfinite(n) for n in x) for x in vuelta["ruta"])):
            return None
    return r


def ronda(s):
    e = estado(s)
    r = e.get("ronda") if e else None
    return r if isinstance(r, dict) and r.get("estado") == "activo" else None


def iniciar(s):
    if not N.local(s.p) or not s.p.cfg["vida_realista"] or s.p.sis.presente.pausado():
        return False
    p, b, cfg, e = s.p, s._libro(), s.configuracion(), estado(s, crear=True)
    if (not N.local(p) or e is None or not e["habilitado"] or not p.cfg["vida_realista"]
            or e["ultimo"] >= p.dia or p.reloj < AJ("hora_salida") or ronda(s)
            or b.get("contrato") and b["contrato"].get("estado") == "activo"):
        return False
    depot = p.lugares.get(cfg["deposito"])
    modelo = AJ.lista("modelos_electricos")[0]
    if depot is None or modelo not in p.modelos:
        return False
    pedidos = copy.deepcopy(cfg["clientes"])
    n = sum(x["cantidad"] for x in pedidos)
    precio = p.precio_producto(depot, p.producto(cfg["producto"]))
    fianza = int(AJ("fianza_envase"))
    if (b["stock"] < n or b["caja"] < cfg["salario"]
            or any(b["clientes"][x["lugar"]] < (precio + fianza) * x["cantidad"] for x in pedidos)):
        return False
    # Se usa la ruta real del mapa; una dirección inválida no reserva nada.
    mapa = p.mapas[depot.mapa]
    if any(x["lugar"] not in mapa.lugares for x in pedidos):
        return False
    anterior = e.get("ronda")
    bateria = anterior.get("bateria", AJ("bateria_kwh")) if isinstance(anterior, dict) else AJ("bateria_kwh")
    if (e.get("flota_perdida") or bateria < AJ("bateria_kwh") - .001
            or isinstance(anterior, dict) and (anterior["cuerpo"].get("muerto") or anterior["salud"] <= 0)):
        return False
    retirar(s)
    ident = "leche:" + uuid.uuid4().hex
    indice = (p.dia - 1) % min(len(AJ.lista("nombres_reparto")), len(AJ.lista("generos_reparto")))
    e["ronda"] = {"id": ident, "estado": "activo", "mapa": depot.mapa,
        "x": depot.x, "y": depot.y, "ruta": [], "destino": None,
        "clientes": pedidos, "entregados": [], "carga": n, "precio": precio,
        "reserva": cfg["salario"], "modelo": modelo, "bateria": bateria,
        "cuerpo": C.nuevo_cuerpo(p, max(18, AJ("edad_repartidor")), ident),
        "nombre": AJ.lista("nombres_reparto")[indice], "genero": AJ.lista("generos_reparto")[indice],
        "bolsillo": {"dinero": 0}, "salud": 100., "salud_vehiculo": p.modelos[modelo]["salud"]}
    if isinstance(anterior, dict):
        for k in ("id", "cuerpo", "nombre", "genero", "bolsillo", "salud", "salud_vehiculo", "necesidades", "fisico"):
            if k in anterior:
                e["ronda"][k] = copy.deepcopy(anterior[k])
    b["stock"] -= n
    b["caja"] -= cfg["salario"]
    e["ultimo"] = p.dia
    restaurar(s)
    return True


def guardar(s):
    e = estado(s)
    r = e.get("ronda") if e else None
    q, v = getattr(s, "_npc_persona", None), getattr(s, "_npc_vehiculo", None)
    if r is None or v is None:
        return
    r.update(x=v.x, y=v.y, bateria=EV.bateria(v), salud_vehiculo=v.salud,
             fisico=RV.guardar_vehiculo(v, {}))
    if q is not None:
        r.update(cuerpo=copy.deepcopy(C.cuerpo(s.p, q)), bolsillo=copy.deepcopy(q.tr_bolsillo), salud=q.salud,
                 necesidades=N.guardar_persona(q))
    if v.muerto or v is s.p.j.veh:
        e["flota_perdida"] = True
        cancelar(s)
    elif r["estado"] == "activo" and (q is None or q.muerto or q.salud <= 0 or C.cuerpo(s.p, q).get("muerto") or not v.ocupado):
        cancelar(s)


def retirar(s):
    guardar(s)
    p = s.p
    q, v = getattr(s, "_npc_persona", None), getattr(s, "_npc_vehiculo", None)
    if q in p.personas:
        p.personas.remove(q)
    if v in p.vehiculos and v is not p.j.veh:
        p.quitar_vehiculo(v)
    s._npc_persona = s._npc_vehiculo = None


def cancelar(s):
    r, b = ronda(s), s._libro()
    if r is None:
        return
    r["estado"] = "interrumpido"
    b["caja"] += r["reserva"]
    r["reserva"] = 0
    # La carga perdida no vuelve mágicamente al depósito.
    r["carga"] = 0


def restaurar(s):
    if not s.j.reparto_leche.datos:
        return
    e = estado(s)
    p, r = s.p, e.get("ronda") if e else None
    if r is None or r["mapa"] != p.mundo.id or not N.local(p) or e.get("flota_perdida"):
        return
    if r.get("estado") not in ("activo", "cobrado"):
        return
    if getattr(s, "_npc_vehiculo", None) in p.vehiculos:
        return
    v = p.crear_vehiculo(r["modelo"], r["x"], r["y"], 0)
    q = Persona("civil", r["x"], r["y"], r["nombre"])
    q.genero, q.estado, q.tag = r["genero"], "quieto", "reparto_leche"
    N.cargar_persona(q, r.get("necesidades"))
    q.ciclo_vida, q.tr_bolsillo = copy.deepcopy(r["cuerpo"]), copy.deepcopy(r["bolsillo"])
    q.salud, q.salud_max = r["salud"], 100.
    RV.cargar_vehiculo(v, r.get("fisico", {}))
    v.tag = "reparto_leche"
    v.ia, v.ocupado, v.bateria, v.salud = None, r["estado"] == "activo", r["bateria"], r["salud_vehiculo"]
    v.pasajeros = [q] if v.ocupado else []
    p.personas.append(q)
    s._npc_persona, s._npc_vehiculo = q, v


def destino(s, r):
    cfg = s.configuracion()
    return next((x["lugar"] for x in r["clientes"] if x["lugar"] not in r["entregados"]), cfg["deposito"])


def llegada(s, r, lugar):
    p, b, e = s.p, s._libro(), estado(s)
    if lugar.mapa != r["mapa"] or math.dist((r["x"], r["y"]), (lugar.x, lugar.y)) > 7:
        return False
    if lugar.id == s.configuracion()["deposito"]:
        if len(r["entregados"]) == len(r["clientes"]):
            paga = r["reserva"]
            r["reserva"], r["estado"] = 0, "cobrado"
            r["bolsillo"]["dinero"] += paga
            e["salarios"] += paga
            q, v = getattr(s, "_npc_persona", None), getattr(s, "_npc_vehiculo", None)
            if q is not None:
                q.tr_bolsillo = copy.deepcopy(r["bolsillo"])
            if v is not None:
                v.ocupado, v.vel = False, 0.
            return True
        return False
    pedido = next((x for x in r["clientes"] if x["lugar"] == lugar.id), None)
    if pedido is None or lugar.id in r["entregados"]:
        return False
    cantidad = pedido["cantidad"]
    total = cantidad * r["precio"]
    fianza = cantidad * int(AJ("fianza_envase"))
    if r["carga"] < cantidad or b["clientes"][lugar.id] < total + fianza:
        cancelar(s)
        return False
    lote = p._lote_de(p.producto(s.configuracion()["producto"]), cantidad)
    b["clientes"][lugar.id] -= total
    b["caja"] += total
    p._meter(b["despensas"][lugar.id], lote)
    EL.emitir(s, b, lugar.id, cantidad)
    r["carga"] -= cantidad
    r["entregados"].append(lugar.id)
    return True


def recargar(s, minutos):
    if not RU.suministro(s.p, "luz", publico=True):
        return
    v = getattr(s, "_npc_vehiculo", None)
    if v is not None and getattr(v, "bateria_cargando", False):
        return
    e = estado(s)
    r = e.get("ronda") if e else None
    if not r or r.get("estado") != "cobrado" or e.get("flota_perdida"):
        return
    deposito = s.p.lugares[s.configuracion()["deposito"]]
    if math.dist((r["x"], r["y"]), (deposito.x, deposito.y)) > 1:
        return
    falta = max(0., AJ("bateria_kwh") - r["bateria"])
    if falta <= 0:
        return
    b = s._libro()
    credito = e.get("carga", 0.)
    if credito <= 0:
        precio = math.ceil(falta * AJ("precio_kwh"))
        if b["caja"] < precio:
            return
        b["caja"] -= precio
        e["electricidad"] = e.get("electricidad", 0) + precio
        credito = falta
    energia = min(falta, credito, minutos / 60 * max(.1, AJ("carga_kw")))
    r["bateria"] += energia
    e["carga"] = credito - energia
    v = getattr(s, "_npc_vehiculo", None)
    if v is not None and not v.muerto and v is not s.p.j.veh:
        v.bateria = r["bateria"]


def actualizar(s, minutos, dt):
    p = s.p
    if not N.local(p) or getattr(p.app, "partida", None) is not p or minutos <= 0 or p.sis.presente.pausado():
        return
    if not isinstance(s.j.reparto_leche.datos, dict):
        return
    if not p.cfg["vida_realista"] and not s.j.reparto_leche.datos:
        return
    EL.consumir(s)
    guardar(s)
    recargar(s, minutos)
    iniciar(s)
    guardar(s)
    r = ronda(s)
    if r is None:
        return
    restaurar(s)
    v, q = getattr(s, "_npc_vehiculo", None), getattr(s, "_npc_persona", None)
    mapa = p.mapas[r["mapa"]]
    segundos = max(0., dt if dt > 0 else minutos * p.segundos_por_minuto())
    distancia = segundos * max(.1, AJ("velocidad_reparto"))
    if p.combustible_activo():
        distancia = min(distancia, max(0., r["bateria"]) / max(.1, AJ("bateria_kwh")) * AJ("autonomia_m"))
    while distancia > 0 and ronda(s) is r:
        ident = destino(s, r)
        lugar = p.lugares[ident]
        if r["destino"] != ident:
            r["destino"] = ident
            r["ruta"] = [list(x) for x in mapa.ruta(r["x"], r["y"], lugar.x, lugar.y)]
        if not r["ruta"]:
            if not llegada(s, r, lugar):
                cancelar(s)
                break
            r["destino"] = None
            continue
        punto = r["ruta"][0]
        metros = math.dist((r["x"], r["y"]), punto)
        avance = min(distancia, metros)
        if metros <= .00001:
            r["ruta"].pop(0)
            continue
        r["x"] += (punto[0] - r["x"]) * avance / metros
        r["y"] += (punto[1] - r["y"]) * avance / metros
        distancia -= avance
        if avance >= metros:
            r["ruta"].pop(0)
        # El mismo consumo que cualquier vehículo, sin otro movimiento de IA.
        if v is not None and v in p.vehiculos:
            v.x, v.y, v.vel = r["x"], r["y"], AJ("velocidad_reparto")
            p.gastar_combustible(v, avance / max(.1, AJ("velocidad_reparto")), metros=avance)
            r["bateria"] = EV.bateria(v)
            if q is not None:
                q.x, q.y = v.x, v.y
        elif p.combustible_activo():
            r["bateria"] = max(0., r["bateria"] - AJ("bateria_kwh") * avance / max(1., AJ("autonomia_m")))
    if v is not None:
        v.vel = 0. if not ronda(s) or r["bateria"] <= 0 else AJ("velocidad_reparto")
        if v.vel > 0 and v.dist(*p.pos()) < 100:
            p._motor(v, False)
            if v.canal is not None:
                v.canal.mover(v.x, v.y)
                v.canal.tono(v.modelo["tono"])
        elif v.canal is not None:
            v.canal.parar()
            v.canal = None
