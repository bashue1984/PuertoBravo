"""Excepciones de propiedad durante la pausa, liquidadas con el dueño real."""
import math
import random

from . import ciclo_vida as C, empresa_temporal as ET, espiritu_estado as E
from . import reloj_epocas as RE, vidas_epocas as V, rehabilitacion as RH
from . import locales as LO, constructor as CO, inquilinos_trato as IT
from . import produccion_anexos as PA, propietarios_contratados as PC, hacienda_local as HL
from .imperio import AJ_ARM


def _politica(p, e):
    if RE.consultar(p) and RE.consultar(p).get("pausa") != RE.activo(p):
        RE.guardar(p)
    politica = RE.politica(p)
    revision = politica["revision"]
    if e.get("politica", 0) != revision:
        # La política anterior ya pudo cobrar por la vía diaria nativa.
        # No atribuir ese intervalo a una ausencia nueva ni a otro cuerpo.
        e["salidas"].clear()
        e.pop("fecha_rentas", None)
        e["dias"] = {k: politica["epocas"].get(k.rsplit(":", 1)[-1], 0.)
                     for k in e["dias"]}
    e["politica"] = revision
    return e


def estado(p):
    e = ET.estado(p).setdefault("propiedades_pausa", {"salidas": {}, "dias": {},
        "politica": RE.politica(p)["revision"]})
    return _politica(p, e)


def revisar(p):
    if not E.local(p):
        return
    e = ET.consultar(p).get("propiedades_pausa")
    if isinstance(e, dict):
        _politica(p, e)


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


def _mover_perdon(a, dias):
    trato = a.get("trato") or {}
    if isinstance(trato, dict) and "perdon_hasta" in trato:
        trato["perdon_hasta"] = int(trato["perdon_hasta"] or 0) + dias


def trasladar_perdones(p, ids, fecha_anterior):
    """Conservar los días pendientes al cambiar de calendario, sin ejecutar un día de los inquilinos."""
    desfase = p.dia - fecha_anterior
    if not desfase:
        return
    for lid, a in p.j.alquiladas.items():
        if lid in ids and lid in p.j.propiedades:
            _mover_perdon(a, desfase)


def ingresos(p, ids, dias=1, ausencia=False):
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
            p.hon()["caja"] = p.hon().get("caja", 0) + HL.gravable(p, total, negocios)
            embargo = p._hon_embargar(total)
            for lid, n in negocios.items():
                quitar = min(embargo, n)
                embargo -= quitar
                p.j.cajas[lid] = p.j.cajas.get(lid, 0) + n - quitar
        else:
            HL.repartir(p, total, negocios)
    if locales:
        if p.j.cobro_negocios == "banco":
            p.j.banco += locales
        else:
            p.j.dinero += locales
        p.j.stats["dinero_ganado"] += locales
    rentas = {lid: a for lid, a in p.j.alquiladas.items() if lid in ids and lid in p.j.propiedades}
    # Cada vencimiento consume exactamente un día, incluso con la fecha repetida.
    for _ in range(dias if rentas else 0):
        if ausencia or RE.epoca(p) == V.PASADO:
            for a in rentas.values():
                _mover_perdon(a, -1)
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
            if pr.get("modo") == "alquiler":
                pr["renta_dia"] = int(pr.get("renta_dia", p.dia)) - 1
                if CO._dia_parcela(p, pid, pr):
                    break
            # La rutina nativa nunca presta manos al dueño: exige plantilla,
            # materiales y jornal, y mantiene vigilancia, robo y precintos.
            CO._dia_obra(p, pid, pr, random)
            h = pr.get("hecho")
            if h and not pr.get("obra"):
                h["rentas_dia"] = int(h.get("rentas_dia", p.dia)) - 1
                CO._dia_edificio(p, pid, pr, random)


def salir(p):
    revisar(p)
    if not RE.activo(p):
        return
    # PatrimonioEpocas.preparar ya liquidó el día antes de copiar los títulos.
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
    revisar(p)
    if not RE.activo(p):
        return
    c = C.cuerpo(p)["id"]
    datos = estado(p)
    s = datos["salidas"].get(c)
    resto_activo = s.get("activo_resto", 0.) if isinstance(s, dict) else 0.
    datos["dias"][c + ":" + RE.epoca(p)] = RE.transcurrido(p, RE.epoca(p)) - resto_activo
    datos["fecha_rentas"] = p.dia
    if not isinstance(s, dict) or s.get("epoca") != RE.epoca(p) or s.get("minutos") is None:
        return
    minutos = max(0., RE.transcurrido(p) - s["minutos"]) + s.get("resto", 0.)
    dias = math.floor(minutos / 1440)
    # Consumir antes de cualquier cobro, sonido o trabajo nativo.
    s["minutos"], s["resto"] = None, minutos - dias * 1440
    if not dias:
        return
    for _ in range(dias):
        bienes = set(s["bienes"]) | {CO.lid_de(pid) for pid in s["proyectos"]}
        ingresos(p, bienes - compartidos(p), ausencia=True)
        obras(p, 1, set(s["proyectos"]))
        _bancos(p, 1, set(s.get("talleres", [])))


def dia(p):
    revisar(p)
    if not RE.activo(p) or not E.local(p) or RE.epoca(p) != V.PASADO:
        return
    datos = estado(p)
    # Primero neutralizar el salto de fecha. Solo los minutos transcurridos
    # pueden vencer las rentas, aunque haya varias medianoches en un salto.
    if datos.get("fecha_rentas") != p.dia:
        trasladar_perdones(p, p.j.alquiladas, datos.get("fecha_rentas", p.dia))
        datos["fecha_rentas"] = p.dia
    e = datos["dias"]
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
