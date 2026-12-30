"""Baterías finitas en el mismo consumo nativo del jugador y de los NPC."""
import math

from . import espiritu_estado as E
from .recursos_oficios import AJ
from . import redes_urbanas as RU
from .i18n import tr


def local(p):
    return (not getattr(p, "en_servidor", False) and not p.online_activo()
            and not p.es_anfitrion() and getattr(p.app, "enlace", None) is None)


def electrico(v):
    return v is not None and v.modelo.get("id") in AJ.lista("modelos_electricos")


def capacidad(v):
    return max(.1, AJ("bateria_kwh")) if electrico(v) else 0.


def infinita(p, v):
    return (p is not None and v is not None and not v.muerto
            and p.es_mio(v) and p.truco_fuente("baterias_infinitas"))


def bateria(v, p=None):
    cap = capacidad(v)
    n = cap if infinita(p, v) else getattr(v, "bateria", cap)
    if not isinstance(n, (int, float)) or isinstance(n, bool) or not math.isfinite(n):
        n = 0.
    v.bateria = max(0., min(cap, n))
    return v.bateria


def gastar(p, v, dt, metros=None):
    if not electrico(v):
        return None
    antes = bateria(v, p)
    if not local(p) or not p.combustible_activo() or p.truco_sin_gasto(v) or infinita(p, v):
        v.seco = False
        return True
    if not isinstance(dt, (int, float)) or not math.isfinite(dt) or dt < 0:
        return False
    metros = abs(v.vel) * dt if metros is None else metros
    if not isinstance(metros, (int, float)) or not math.isfinite(metros) or metros < 0:
        return False
    gasto = capacidad(v) * metros / max(1., AJ("autonomia_m"))
    v.bateria = max(0., antes - gasto)
    v.seco = v.bateria <= 0
    if v.seco:
        v.vel = 0.
    if v is p.j.veh and antes > 0 and v.seco:
        p.son("motor_seco", cat="interfaz")
        p.decir(tr("La batería se ha agotado. Aparca junto al depósito de leche para recargar."))
    return not v.seco


def cercano(p, l):
    if l is None or l.mapa != p.mundo.id:
        return None
    candidatos = [v for v in p.vehiculos if electrico(v) and not v.muerto
        and v is not p.j.veh and not v.ocupado
        and math.dist((v.x, v.y), (l.x, l.y)) <= AJ("radio_carga")]
    return min(candidatos, key=lambda v: math.dist((v.x, v.y), p.pos()), default=None)


def cargar(p, v, l):
    if (not E.local(p) or not E.puede_actuar(p) or v is None or cercano(p, l) is not v
            or math.dist(p.pos(), (l.x, l.y)) > 7):
        return False
    if not RU.suministro(p, "luz"):
        p.decir(tr("Sin electricidad. Revisa los servicios urbanos en el inventario."), True)
        return False
    falta = capacidad(v) - bateria(v, p)
    if falta <= .000001:
        return False
    credito = getattr(v, "bateria_credito", 0.)
    credito = credito if isinstance(credito, (int, float)) and math.isfinite(credito) and credito >= 0 else 0.
    nuevo = max(0., falta - credito)
    precio = math.ceil(nuevo * max(0., AJ("precio_kwh")))
    if precio and not p.pagar(precio):
        return False
    v.bateria_credito = credito + nuevo
    horas = falta / max(.1, AJ("carga_kw"))
    antes = p.dia * 1440 + p.reloj
    v.bateria_cargando = True
    try:
        p.pasar_horas(horas)
    finally:
        v.bateria_cargando = False
    pasado = max(0., (p.dia * 1440 + p.reloj - antes) / 60)
    if (v.muerto or getattr(p.app, "partida", None) is not p or v not in p.vehiculos
            or l.mapa != p.mundo.id or v.ocupado or v is p.j.veh
            or math.dist((v.x, v.y), (l.x, l.y)) > AJ("radio_carga")):
        return True
    energia = min(max(0., capacidad(v) - bateria(v)), v.bateria_credito,
                  pasado * max(.1, AJ("carga_kw")))
    v.bateria = min(capacidad(v), bateria(v) + energia)
    v.bateria_credito -= energia
    v.seco = v.bateria <= 0
    p.decir(tr("Recarga: {energia} kWh. Has pagado {precio} euros. El crédito pendiente permanece con este vehículo.").format(
        energia=round(energia, 2), precio=precio), True)
    return True
