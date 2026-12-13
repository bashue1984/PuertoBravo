"""Moto y casco de una Persona real, sin equipo ni lesiones del alma prestados."""
from . import motos as MT, inventario_npc as I, equipo_especial as E
from . import posesion_estado as PE, necesidades_npc as N, realismo_npc as RN
from .i18n import tr


def tiene_casco(q):
    equipo = getattr(q, "equipo_especial", None)
    return isinstance(equipo, dict) and equipo.get(MT.id_casco()) is True


def precio_casco(p):
    return I.entero((MT.objeto_casco(p) or {}).get("precio"))


def comprar_casco(p, q):
    """El mismo casco y precio del concesionario, pagados por el cuerpo presente."""
    if (p.truco_tiempo(1.) <= 0 or not PE.dirigido(p, q) or q.muerto or q.salud <= 0
            or q not in list(N.actores(p))):
        return False
    if (getattr(q, "veh", None) is not None or getattr(p, "_combate_interior", None) is not None
            or p.mundo.tipo in ("recinto", "interior", "mar")):
        p.decir(tr("Acerca este cuerpo a un concesionario de motos abierto y baja del vehículo para comprar su casco."), True)
        return False
    lugar = next((l for l in p.mundo.lugares.values()
                  if q.dist(l.x, l.y) <= 3 and MT.vende_cascos(p, l) and p.lugar_abierto(l)), None)
    objeto = MT.objeto_casco(p)
    if lugar is None or objeto is None:
        p.decir(tr("Acerca este cuerpo a un concesionario de motos abierto y baja del vehículo para comprar su casco."), True)
        return False
    if tiene_casco(q):
        p.decir(tr("Este cuerpo ya tiene casco y se lo pone al montar."), True)
        return False
    precio = precio_casco(p)
    if not I.pagar(p, q, precio):
        p.decir(tr("Este cuerpo no tiene dinero suficiente para el casco."), True)
        return False
    E.estado(q)[MT.id_casco()] = True
    p.son("casco_moto", cat="interfaz")
    p.decir(tr("{nombre} compra su propio casco por {precio} euros. Se lo pondrá al montar.").format(
        nombre=q.nombre, precio=precio), True)
    return True


def subir(p, q, v):
    if getattr(v, "tumbada", False):
        v.tumbada = False
        p.son("levantarse", vol=.8, tono=.7)
        p.decir(MT._frase("frases_levantar", vehiculo=v.nombre))
    if not (MT.dos_ruedas(v.modelo) or MT.puede_caer(v.modelo)):
        return
    if tiene_casco(q):
        p.son("casco_moto", vol=.7)
        p.decir(MT._frase("frases_ponerse_casco"))
    elif p.cfg["caidas_moto"] != "sin":
        p.decir(tr("Este cuerpo conduce sin casco. Puede comprar el suyo en un concesionario de motos abierto."))


def caer(p, q, v, imp, desmontar):
    """El dueño del mando cierra su recibo; la caída solo modifica ese cuerpo."""
    if (q.muerto or q.salud <= 0 or getattr(q, "veh", None) is not v
            or getattr(v, "conductor", None) is not q or q not in getattr(v, "pasajeros", ())):
        return False
    caida = MT.preparar_caida(p, v, imp)
    if caida is None:
        return False
    casco = tiene_casco(q)
    if not desmontar():
        return False
    v.vel, v.tumbada, v.en_marcha, v.motor_apagado = 0.0, True, False, True
    q.x, q.y = caida["x"], caida["y"]
    p.son("caida_moto", xy=(v.x, v.y), ref=6, maxd=90, vol=1.0)
    p.app.vibrar(1.0, 1.0, 600)
    p.decir(MT._frase("frases_caida", vehiculo=v.nombre) + " " + MT._frase(
        "frases_casco" if casco else "frases_sin_casco"), True)
    salud = q.salud
    p.herir_por_otro(q, MT.dano_caida(imp, caida, casco), None)
    # La protección compartida del núcleo se resuelve en el daño nativo:
    # sin pérdida real de salud tampoco se inventa una lesión.
    if not q.muerto and 0 < q.salud < salud:
        lesion = MT.lesion_caida(p, imp, caida, casco)
        if lesion:
            RN.lesionar(p, q, lesion)
    p.decir(MT._frase("frases_tumbada", vehiculo=v.nombre))
    return True
