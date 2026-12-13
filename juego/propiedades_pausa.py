"""Excepciones de propiedad durante la pausa, liquidadas con el dueño real."""
import copy
import math
import random

from . import ciclo_vida as C, empresa_temporal as ET, espiritu_estado as E
from . import reloj_epocas as RE, vidas_epocas as V, rehabilitacion as RH
from . import locales as LO, constructor as CO, inquilinos_trato as IT
from . import produccion_anexos as PA, propietarios_contratados as PC
from .imperio import AJ_ARM


def estado(p):
    return ET.estado(p).setdefault("propiedades_pausa", {"salidas": {}, "dias": {}})


def propios(p):
    return set(p.j.propiedades) | {k for k, e in p.j.locales.items() if e.get("modo") == "propio"}


def compartidos(p):
    l = V.actual(p)
    if l is None:
        return set()
    return set(ET.consultar(p).get("patrimonio", {}).get("lineas", {}).get(l["id"], {}).get("titulos", {}))


def _negocio(p, l):
    if l.id in p.j.propiedades and (l.tipo == "negocio" or RH.restaurado(p, l)):
        return max(0, int(p.ingreso_negocio(l) * p.sis.apagones.factor_negocio(l)
            * p.sis.negocios.factor(l) * p.sis.desgaste.factor_negocio(l)
            * p.sis.clientela.factor(l) * p.sis.negocios_mas.factor(l)))
    return 0


def ingresos(p, ids, dias=1):
    """Solo cobros propios: no despierta inquilinos, bandas, familia ni contratos."""
    negocios, locales = {}, 0
    for lid in ids & propios(p):
        l = p.lugares.get(lid)
        if l is None:
            continue
        n = _negocio(p, l)
        if n:
            negocios[lid] = n * dias
        elif p.j.locales.get(lid, {}).get("modo") == "propio":
            locales += max(0, int(LO.ingreso(p, l) * p.sis.clientela.factor(l))) * dias
    total = sum(negocios.values())
    if total:
        if p.j.cobro_negocios == "recoger":
            p.hon()["caja"] = p.hon().get("caja", 0) + total
            embargo = p._hon_embargar(total)
            for lid, n in negocios.items():
                quitar = min(embargo, n)
                embargo -= quitar
                p.j.cajas[lid] = p.j.cajas.get(lid, 0) + n - quitar
        else:
            p.repartir_ingresos_negocios(total)
    if locales:
        if p.j.cobro_negocios == "banco":
            p.j.banco += locales
        else:
            p.j.dinero += locales
        p.j.stats["dinero_ganado"] += locales
    rentas = {lid: a for lid, a in p.j.alquiladas.items() if lid in ids and lid in p.j.propiedades}
    for _ in range(dias if rentas else 0):
        p._dia_rentas(rentas, IT)


def _bancos(p, dias, talleres=None):
    """Solo los bancos existentes; conservan material, cola, precintos y redadas."""
    lugares = [l for l in p.imp_tuyos("taller_armas")
               if PA.lugar_armas(p, l) and (talleres is None or l.id in talleres)]
    for _ in range(dias if lugares else 0):
        p.arm()["calor"] = max(0., float(p.arm().get("calor", 0.)) - AJ_ARM("calor_baja"))
        for l in lugares:
            for aviso in p._arm_noche(l):
                if aviso:
                    p.decir(aviso)


def obras(p, dias, proyectos):
    """La ausencia no presta manos ni materiales: trabaja la plantilla contratada."""
    if not CO.activo(p):
        return
    st = CO.estado(p)
    for ped in st["pedidos"]:
        if ped.get("parcela") in proyectos:
            ped["dia"] = max(p.dia, int(ped.get("dia", p.dia)) - dias)
    CO._entregas(p)
    for pid in proyectos:
        pr = st["proyectos"].get(pid)
        if not isinstance(pr, dict):
            continue
        for _ in range(dias):
            o = pr.get("obra")
            if not o or pr.get("precinto"):
                break
            empresa = (CO.constructora(o.get("constructora")) or {}).get("tipo") == "empresa"
            if not empresa and not o.get("obreros"):
                break
            CO._dia_obra(p, pid, pr, random)


def salir(p):
    if not RE.activo(p):
        return
    dia(p)
    c = C.cuerpo(p)["id"]
    viejo = estado(p)["salidas"].get(c, {})
    estado(p)["salidas"][c] = {
        "cuerpo": c, "epoca": RE.epoca(p), "minutos": RE.transcurrido(p),
        "resto": viejo.get("resto", 0.), "bienes": sorted(propios(p) - compartidos(p)),
        "activo_resto": max(0., RE.transcurrido(p, RE.epoca(p))
            - estado(p)["dias"].get(c + ":" + RE.epoca(p), RE.transcurrido(p, RE.epoca(p)))),
        "proyectos": list(CO.estado(p)["proyectos"]),
        "talleres": [l.id for l in p.imp_tuyos("taller_armas")],
    }


def volver(p):
    if not RE.activo(p):
        return
    c = C.cuerpo(p)["id"]
    s = estado(p)["salidas"].get(c)
    resto_activo = s.get("activo_resto", 0.) if isinstance(s, dict) else 0.
    estado(p)["dias"][c + ":" + RE.epoca(p)] = RE.transcurrido(p, RE.epoca(p)) - resto_activo
    if not isinstance(s, dict) or s.get("epoca") != RE.epoca(p) or s.get("minutos") is None:
        return
    minutos = max(0., RE.transcurrido(p) - s["minutos"]) + s.get("resto", 0.)
    dias = math.floor(minutos / 1440)
    # Consumir antes de cualquier cobro, sonido o trabajo nativo.
    s["minutos"], s["resto"] = None, minutos - dias * 1440
    if not dias:
        return
    ingresos(p, set(s["bienes"]) - compartidos(p), dias)
    obras(p, dias, set(s["proyectos"]))
    _bancos(p, dias, set(s.get("talleres", [])))


def dia(p):
    if not RE.activo(p) or not E.local(p) or RE.epoca(p) != V.PASADO:
        return
    e = estado(p)["dias"]
    k = C.cuerpo(p)["id"] + ":" + RE.epoca(p)
    ahora = RE.transcurrido(p, RE.epoca(p))
    antes = e.setdefault(k, ahora)
    dias = max(0, math.floor((ahora - antes) / 1440))
    e[k] = antes + dias * 1440
    if not dias:
        return
    ingresos(p, propios(p), dias)
    for _ in range(dias):
        CO.dia(p)
    _bancos(p, dias)
    PC.dia(p)
