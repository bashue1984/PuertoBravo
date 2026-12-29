"""Traslado explícito de un vehículo real, con su ficha y sin duplicarlo."""
import copy
import uuid

from . import ciclo_vida as C, empresa_temporal as ET, espiritu_estado as E
from . import viajes_temporales as VT, realismo_vehiculos as RV
from .i18n import tr
from .ajustes import Ajustes

AJ = Ajustes("patrimonio_epocas", {"historial_recibos": 32})
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar


def estado(p):
    d = ET.estado(p).setdefault("vehiculos", {})
    d.setdefault("seleccion", None)
    d.setdefault("traslados", {})
    d.setdefault("instancias", {})
    return d


def ident(v):
    if not getattr(v, "_rv_id", None):
        v._rv_id = uuid.uuid4().hex
    return v._rv_id


def de_ficha(d):
    return d.get("realismo_vehiculo", {}).get("_rv_id") if isinstance(d, dict) else None


def propio(p, v):
    return p.es_mio(v) or (bool(v.modelo.get("barco") and getattr(v, "propio", False))
        and isinstance(p.j.barco_actual, dict) and p.j.barco_actual.get("modelo") == v.modelo["id"])


def motivo(p, v):
    if getattr(v, "vehiculo_inventario", None):
        return p.motivo_ajeno(v)
    if not E.local(p) or not E.puede_actuar(p) or C.edad(p) < 18 or p.j.salud <= 0:
        return tr("El transporte entre épocas requiere una persona adulta que pueda actuar en una partida local.")
    if v is None or v not in p.vehiculos or v.muerto or v.salud <= 0:
        return tr("Ese vehículo ya no está disponible.")
    if v is not p.j.veh and not propio(p, v):
        return tr("Selecciona el vehículo que ocupas o uno de tu propiedad.")
    if v.modelo.get("barco") and propio(p, v) and not any(l.tipo == "embarcadero"
            and ("1929" if getattr(p.mapas[l.mapa], "epoca", None) == 1929 else "presente") != ET.epoca(p)
            for l in p.lugares.values()):
        return tr("No hay un embarcadero disponible en la otra época.")
    if v.tag or getattr(v, "alquilado", False) or getattr(v, "con_chofer", False) or hasattr(v, "_rv_propietario"):
        return tr("Los vehículos prestados, alquilados o de un encargo no se trasladan.")
    if getattr(p, "trabajo", None) or getattr(p, "_tr_ferro_cabina", None):
        return tr("Termina el servicio antes de preparar el transporte.")
    if abs(v.vel) > .1 or RV._altura(p, v) > 0 or v.ardiendo >= 0:
        return tr("Detén y aterriza el vehículo; no puede estar ardiendo.")
    if any(not q.muerto for q in getattr(v, "pasajeros", ())) or any(
            not q.muerto and getattr(q, "veh", None) is v for q in p.personas):
        return tr("Los pasajeros deben bajar antes del viaje.")
    if getattr(v, "id_red", None) is not None or v.ia == "servidor":
        return tr("Un vehículo de red no puede entrar en este transporte.")
    return ""


def seleccionar(p, v):
    razon = motivo(p, v)
    if razon:
        p.decir(razon, True)
        return False
    estado(p)["seleccion"] = {"id": ident(v), "modelo": v.modelo["id"],
        "cuerpo": C.cuerpo(p)["id"], "mapa": p.mundo.id, "era": ET.epoca(p)}
    p.decir(tr("Preparas {nombre} para el próximo cruce real. Hasta entonces sigue aquí y puedes cancelar la selección.").format(nombre=v.nombre), True)
    return True


def cancelar(p):
    if not E.local(p) or not E.puede_actuar(p):
        return False
    d = estado(p)
    if d["seleccion"] is None:
        return False
    d["seleccion"] = None
    return True


def limpiar_fichas(p, token):
    p.mis_lejos[:] = [f for f in p.mis_lejos if de_ficha(f) != token]
    if de_ficha(p.veh_fuera) == token:
        p.veh_fuera = None
    for datos in getattr(p, "_rv_mapas", {}).values():
        if isinstance(datos, dict):
            datos["vehiculos"] = [f for f in datos.get("vehiculos", []) if de_ficha(f) != token]
    if hasattr(p, "_rv_pendientes"):
        p._rv_pendientes[:] = [f for f in p._rv_pendientes if de_ficha(f) != token]


def prototipo(p, modelo):
    """Un ejemplar traído permite fabricar; su mera llegada no publica el plano."""
    instancias = ET.consultar(p).get("vehiculos", {}).get("instancias", {})
    vivo = next((v for v in p.vehiculos if not v.muerto and v.salud > 0
        and v.modelo["id"] == modelo and getattr(v, "_rv_id", None) in instancias
        and instancias[v._rv_id].get("era") == ET.epoca(p)), None)
    return vivo or next((b for b in p.j.barcos if b.get("modelo") == modelo and b.get("salud", 0) > 0
        and de_ficha(b) in instancias and instancias[de_ficha(b)].get("era") == ET.epoca(p)), None)


def puerto(p):
    era = ET.epoca(p)
    puertos = [l for l in p.lugares.values() if l.tipo == "embarcadero"
        and ("1929" if getattr(p.mapas[l.mapa], "epoca", None) == 1929 else "presente") == era]
    return min(puertos, key=lambda l: (l.mapa != p.mundo.id, (l.x-p.j.x)**2 + (l.y-p.j.y)**2, l.id)) if puertos else None


def amarrar(p, ficha, barco):
    l = puerto(p)
    if l is None:
        return None
    d = copy.deepcopy(barco or {})
    d.update(copy.deepcopy(ficha))
    d.update(en=l.id, mapa=l.mapa, x=l.x, y=l.y)
    token = de_ficha(d)
    previo = next((b for b in p.j.barcos if token and de_ficha(b) == token), None)
    if previo is not None:
        return previo
    p.j.barcos.append(d)
    return d


def resumir(estado, fila, viaje):
    token = fila["id"]
    fila.clear()
    fila.update(id=token, viaje=viaje["id"], numero=viaje["numero"], entregado=True)
    anteriores = sorted((k for k, f in estado["traslados"].items() if f.get("entregado") and k != viaje["id"]),
        key=lambda k: estado["traslados"][k].get("numero", 0))
    limite = max(1, AJ.entero("historial_recibos"))
    for k in anteriores[:max(0, len(anteriores) + 1 - limite)]:
        estado["traslados"].pop(k)


@registrar
class VehiculosEpocas(Subsistema):
    nombre = "vehiculos_epocas"

    def conectar(self, eventos):
        eventos.escuchar("viaje_temporal_preparar", self.preparar)
        eventos.escuchar("viaje_temporal_completado", self.completado)

    def preparar(self, viaje):
        p = self.p
        if not VT.salida_vigente(p, viaje):
            return
        d = estado(p)
        d["traslados"] = {k: f for k, f in d["traslados"].items() if f.get("entregado") or k == viaje["id"]}
        s = d["seleccion"]
        if not isinstance(s, dict) or viaje["id"] in d["traslados"]:
            return
        if (s.get("cuerpo") != C.cuerpo(p)["id"] or s.get("mapa") != p.mundo.id
                or s.get("era") != ET.epoca(p)):
            return
        v = next((v for v in p.vehiculos if getattr(v, "_rv_id", None) == s["id"]), None)
        razon = motivo(p, v)
        if razon:
            p.decir(razon, True)
            return
        f = copy.deepcopy(p._veh_fuera_dict(v))
        RV.guardar_vehiculo(v, f, movimiento=True)
        n = getattr(v, "mio_n", 0)
        dueño = bool(getattr(v, "propio", False))
        barco = copy.deepcopy(p.j.barco_actual) if v.modelo.get("barco") and dueño else None
        fila = {"id": s["id"], "ficha": f, "mio": p.es_mio(v), "n": n,
            "propio": dueño, "barco": barco, "entregado": False, "viaje": viaje["id"]}
        d["traslados"][viaje["id"]] = fila
        d["seleccion"] = None
        if p.j.veh is v:
            p.salir_vehiculo(forzado=True)
        if barco:
            p.j.barco_actual = None
        if p.ultimo_veh is v:
            p.ultimo_veh = None
        limpiar_fichas(p, s["id"])
        p.quitar_vehiculo(v)

    def completado(self, viaje):
        p = self.p
        if not VT.vigente(p, viaje):
            return
        d = estado(p)
        fila = d["traslados"].get(viaje["id"])
        if not fila or fila.get("entregado"):
            return
        f = copy.deepcopy(fila["ficha"])
        if f["modelo"] not in p.modelos:
            return
        token = fila["id"]
        if fila["barco"]:
            era = ET.epoca(p)
            documento = amarrar(p, f, fila["barco"])
            if documento is None:
                return
            amarre = p.lugares[documento["en"]]
            resumir(d, fila, viaje)
            d["instancias"][token] = {"modelo": f["modelo"], "era": era,
                "origen": viaje["origen"], "viaje": viaje["id"], "cuerpo": C.cuerpo(p)["id"]}
            p.decir(tr("{nombre} queda amarrado en {puerto}, con su estado y contenido conservados. Tu otro barco permanece registrado.").format(
                nombre=documento.get("nombre", f["modelo"]), puerto=amarre.nombre), True)
            return
        actual = next((v for v in p.vehiculos if getattr(v, "_rv_id", None) == token), None)
        limpiar_fichas(p, token)
        if actual is None:
            x, y = p.pos()
            actual = p._veh_de_dict(f, x, y)
        actual.mio, actual.propio = fila["mio"], fila["propio"]
        if actual.mio:
            p.mio_sec = max([p.mio_sec] + [int(getattr(v, "mio_n", 0)) for v in p.vehiculos if v is not actual]) + 1
            actual.mio_n = p.mio_sec
            fila["destino_n"] = p.mio_sec
        actual.ia, actual.vel, actual.ocupado = None, 0., False
        actual.plaza = None
        p.ultimo_veh = actual
        resumir(d, fila, viaje)
        d["instancias"][token] = {"modelo": f["modelo"], "era": ET.epoca(p),
            "origen": viaje["origen"], "viaje": viaje["id"], "cuerpo": C.cuerpo(p)["id"]}
        p.decir(tr("{nombre} llega contigo, estacionado y con su estado y contenido conservados. Transportarlo todavía no desbloquea su fabricación.").format(nombre=actual.nombre), True)


def opciones_transporte(p):
    if not E.local(p) or not E.puede_actuar(p) or C.edad(p) < 18:
        return []
    return [Opcion(tr("Vehículo para el próximo viaje"), lambda: menu_transporte(p),
        ayuda=tr("Elige explícitamente un vehículo detenido y sin pasajeros. El vehículo no seleccionado se queda en su época. El traslado conserva sus mejoras, combustible, averías y contenido nativo."))]


def menu_transporte(p):
    jugador, cuerpo, mapa = p.j, C.cuerpo(p), p.mundo

    def vigente():
        return E.local(p) and p.j is jugador and C.cuerpo(p) is cuerpo and p.mundo is mapa

    def elegir(v):
        if vigente():
            seleccionar(p, v)
            m.refrescar(False)

    def quitar():
        if vigente():
            cancelar(p)
            m.refrescar(False)

    def opciones():
        if not vigente():
            return []
        ops = [Opcion(v.nombre, lambda v=v: elegir(v),
            ayuda=tr("Marca este ejemplar para el próximo cruce. Se comprobará otra vez su disponibilidad antes de retirarlo; no se sustituye por otro del mismo modelo."))
            for v in p.vehiculos if not motivo(p, v)]
        if estado(p)["seleccion"]:
            ops.append(Opcion(tr("Cancelar el transporte seleccionado"), quitar,
                ayuda=tr("Quita la selección. El vehículo sigue físicamente donde lo dejaste.")))
        return ops or [Opcion(tr("No hay vehículos que puedas trasladar ahora."))]
    m = Menu(p.app, tr("Transporte de vehículos entre épocas"), opciones)
    p.app.abrir(m)
