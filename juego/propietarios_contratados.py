"""El antiguo titular conserva su identidad y un puesto remunerado nativo."""
import copy

from . import vidas_epocas as V, locales as LO, rehabilitacion as RH, oferta_propietario, recompra_encargado
from . import sucesion_laboral as SL, reloj_epocas as RE
from .honrado import AJ as HON
from .ajustes import Ajustes

AJ = Ajustes("patrimonio_epocas", {"historial_recibos": 32})


def origen(p, l):
    era = V.PASADO if getattr(p.mapas[l.mapa], "epoca", None) == 1929 else V.PRESENTE
    actual = SL.estados(p).get(l.id)
    if actual is None:
        linea = V.actual(p) or {}
        actual = linea.get("perfiles", {}).get(era, {}).get("honra", {}).get(SL.CLAVE, {}).get(l.id)
    if not isinstance(actual, dict) or actual.get("muerto") or actual.get("desaparecido"):
        actual = None
    return era, actual


def contratar(p, l, precio, vendedor=None):
    """Se llama después del único pago; no crea actores ni busca por nombre."""
    era, anterior = origen(p, l)
    e = p.hon_emp(l)
    if not vendedor and (e.get("antiguo_propietario") or oferta_propietario.sin_suplente(p, l)):
        return
    if vendedor and vendedor[0] != "jefe":
        anterior = None
        oferta_propietario.pagar_vendedor(p, l, vendedor, precio)
    nombre = vendedor[3] if vendedor else None
    puesto = {"id": anterior.get("id") if anterior else None,
        "nombre": nombre or (anterior["nombre"] if anterior else LO.dueno_de(p, l)),
        "lugar": l.id, "era": era, "rol": "encargado", "desde": p.dia,
        "ultimo": p.dia, "cobrado": 0, "recibos": [],
        "dias_epoca": {RE.epoca(p): p.dia} if RE.activo(p) else {}}
    puesto["ultimo_minuto"] = RE.transcurrido(p)
    if vendedor:
        puesto.update(tipo_titular=vendedor[0], clave_titular=vendedor[2])
    puesto["precio_venta"] = precio
    e["antiguo_propietario"] = puesto
    e["encargado"] = True
    local = p.j.locales.get(l.id)
    if isinstance(local, dict) and local.get("modo") == "propio":
        local["antiguo_propietario"] = copy.deepcopy(puesto)
        local["encargado"] = True
    if anterior:
        anterior["empleo_temporal"] = copy.deepcopy(puesto)
        anterior["precio_pagado"] = anterior.get("precio_pagado", 0) + precio
        anterior["dinero"] = anterior.get("dinero", 0) + precio
        anterior.pop("oferta", None)
        if p.j.contrato.get("sucesion_jefe") == anterior["id"]:
            SL.cerrar_turnos(p, p.j.contrato)
            p.j.contrato = {}
        for q, registro in getattr(p, "_sucesion_actores", {}).items():
            if registro is anterior and getattr(q, "_sucesion_jefe", None) == anterior["id"]:
                q.empleo_temporal = copy.deepcopy(puesto)
                q.ficha = dict(getattr(q, "ficha", None) or {}, empleo=l.id)
                q.dinero = getattr(q, "dinero", 0) + precio


def sueldo(p, l):
    if LO.gestionado(p, l):
        return 0
    if l.tipo == "negocio" or RH.restaurado(p, l):
        return max(0, int(RH.dato_negocio(p, l, "ingresos", 0) * HON("encargado_sueldo") / 100))
    e = p.j.locales.get(l.id, {})
    if e.get("modo") == "propio":
        return max(0, int(LO.base(p, l) * LO.AJ("encargado_pct") / 100))
    # Una propiedad sin actividad conserva al cuidador, pero no inventa nómina
    # de una explotación inexistente ni convierte un monumento en un negocio.
    return 0


def abonar(p, l, dias, recibo):
    e = p.j.empresa.get(l.id, {})
    puesto = e.get("antiguo_propietario")
    if not isinstance(puesto, dict) or recibo in puesto["recibos"] or dias <= 0:
        return 0
    puesto["recibos"].append(recibo)
    del puesto["recibos"][:-max(1, AJ.entero("historial_recibos"))]
    n = sueldo(p, l) * dias
    puesto["cobrado"] += n
    _, anterior = origen(p, l)
    if puesto.get("tipo_titular") in ("conocido", "regalo", "social", "residente", "local", "historia"):
        oferta_propietario.abonar_sueldo(p, puesto, n)
    elif anterior and anterior.get("id") == puesto.get("id"):
        anterior["dinero"] = anterior.get("dinero", 0) + n
        anterior["empleo_temporal"] = copy.deepcopy(puesto)
        for q, registro in getattr(p, "_sucesion_actores", {}).items():
            if registro is anterior and not q.muerto:
                q.dinero = getattr(q, "dinero", 0) + n
                q.empleo_temporal = copy.deepcopy(puesto)
    local = p.j.locales.get(l.id)
    if isinstance(local, dict) and local.get("modo") == "propio":
        local["antiguo_propietario"] = copy.deepcopy(puesto)
    return n


def dia(p):
    for lid, e in list(p.j.empresa.items()):
        puesto = e.get("antiguo_propietario")
        l = p.lugares.get(lid)
        if not isinstance(puesto, dict) or l is None or lid not in p.j.propiedades:
            continue
        if RE.consultar(p):
            ahora = RE.transcurrido(p)
            antes = puesto.setdefault("ultimo_minuto", ahora)
            dias = max(0, int((ahora - antes) // 1440))
            puesto["ultimo_minuto"] = antes + dias * 1440
            puesto["ultimo"] = p.dia
            recibo = "minuto:" + str(puesto["ultimo_minuto"])
        elif RE.activo(p):
            era = RE.epoca(p)
            marcas = puesto.setdefault("dias_epoca", {})
            dias = max(0, p.dia - marcas.get(era, p.dia - 1))
            marcas[era] = max(p.dia, marcas.get(era, p.dia))
            recibo = "dia:" + era + ":" + str(p.dia)
        else:
            dias = max(0, p.dia - puesto["ultimo"])
            puesto["ultimo"] = max(p.dia, puesto["ultimo"])
            recibo = "dia:" + str(p.dia)
        if dias:
            abonar(p, l, dias, recibo)
            recompra_encargado.dia(p, l, puesto)
