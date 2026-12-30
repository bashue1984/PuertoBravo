"""Los cuatro puntos de un capítulo comparten el almacén y el año de sus expediciones."""
from . import conservacion_urbana as CU, discos, entorno_activo, equipos_mineros, estado_redes as ER
from .almacen_industrial import zona
from .i18n import tr


PUNTOS = ("ruta:fuente", "ruta:energia", "ruta:saneamiento", "ruta:enlace")
NUBE = "archivo"


def _local(e):
    return (e.anio is not None and e.j is e.p.j and e.mundo is e.p.mundo and ER.disponible(e.p)
            and e.valido() and ER.cuenta(e.p).get("historicas", {}).get(str(e.anio), {}).get("ecologia") is e.d)


def protegida(p, anio):
    return anio is not None and CU.protegido(p, PUNTOS[0], anio)


def desastre(e, evento, intensidad):
    """Un impacto fuerte corta la vía más expuesta. Un impacto extremo corta también el enlace."""
    p = e.p
    if (not _local(e) or not CU.mantenimiento(p) or not CU.opcion(p, "desastres_urbanos")
            or intensidad <= 0 or evento in ("sequia", "hambruna", "calor") or protegida(p, e.anio)):
        return {}
    fuerte = 0 if evento in ("inundacion", "tsunami", "huracan", "glaciacion") else 1
    danos = {}
    for i, k in enumerate(PUNTOS):
        n = 100 if (i == fuerte and intensidad >= 8 or i == 3 and intensidad >= 13) else intensidad * 3
        if aplicado := CU.desgaste(p, k, n, "desastre", e.anio):
            danos[k] = aplicado
    return danos


def restablecer(e, r):
    """La brigada deshace solo el daño de la alerta. Conserva el desgaste previo."""
    if not _local(e) or not CU.mantenimiento(e.p):
        return
    d = CU.datos(e.p, e.anio)
    for k, dano in r.get("danos", {}).items():
        if k not in PUNTOS or d.get("causas", {}).get(k) != "desastre":
            continue
        previo = CU.reparar(e.p, k, e.anio) - dano
        if previo > 0:
            CU.desgaste(e.p, k, previo, "uso", e.anio)


def _cuenta(e):
    return zona(e.p, e.anio).setdefault("servicios", {})


def turno(e, restaurado=None):
    if not _local(e):
        return
    d = _cuenta(e)
    d["turno"] = d.get("turno", 0) + 1
    if CU.opcion(e.p, "proveedores"):
        for k, contrato in d.get("planes", {}).items():
            if k != NUBE or CU.opcion(e.p, "almacenamiento"):
                contrato["restan"] = max(0, contrato["restan"] - 1)
    if not CU.mantenimiento(e.p) or protegida(e.p, e.anio):
        return
    r = e.d.get("riesgos", {})
    pendientes = r.get("danos", {}) if not r.get("reparado") and r.get("hasta", 0) > r.get("ultimo", 0) else {}
    for k in PUNTOS:
        if k == restaurado or (k in pendientes and CU._leer(e.p, e.anio).get("causas", {}).get(k) == "desastre"):
            continue
        CU.desgaste(e.p, k, CU.regla(e.p, "deterioro", 1), "uso", e.anio)


def contrato(e, k):
    if not CU.opcion(e.p, "proveedores") or (k == NUBE and not CU.opcion(e.p, "almacenamiento")):
        return None
    c = _cuenta(e).get("planes", {}).get(k)
    return c if c and c.get("restan", 0) > 0 else None


def tarifa(e, k):
    """Aportación del poblado o tarifa de red según la tecnología disponible."""
    if e.anio < -300000 or not CU.opcion(e.p, "proveedores"):
        return None
    if k == NUBE:
        if e.anio < 1990 or not CU.opcion(e.p, "almacenamiento"):
            return None
        return min((f["precio"] for f in discos.catalogo(e.p).values() if f["tipo"] == "nube"), default=None)
    servicio = {
        PUNTOS[0]: "agua",
        PUNTOS[1]: "luz" if e.anio >= 1880 else "gas" if e.anio >= 1840 else "agua",
        PUNTOS[2]: "saneamiento",
        PUNTOS[3]: "internet" if e.anio >= 1990 else "telefono" if e.anio >= 1875 else "correo",
    }.get(k)
    for f in e.p.datos.get("proveedores", ()):
        if (isinstance(f, dict) and f.get("id") == servicio and type(f.get("desde")) is int and f["desde"] <= e.anio
                and type(f.get("cuota")) is int and 0 < f["cuota"] <= 10**9):
            return f["cuota"]


def precio(e, k):
    cuota = tarifa(e, k)
    return 0 if cuota and e.p.truco("servicios_personales_gratis") else cuota


def contratar(e, k, importe):
    if (not _local(e) or k not in (*PUNTOS, NUBE) or importe is None or precio(e, k) != importe
            or contrato(e, k) or (k == NUBE and not conexion(e))):
        return ""
    if e.j.dinero < importe:
        return tr("Necesitas el importe completo en efectivo.")
    e.j.dinero -= importe
    _cuenta(e).setdefault("planes", {})[k] = dict(restan=discos.PERIODO, visita=False)
    return tr("Plan contratado por {n} turnos de esta época.").format(n=discos.PERIODO)


def corte(e, k):
    r = e.d.get("riesgos", {})
    if (not entorno_activo.fenomenos(e.p) or r.get("reparado") or r.get("hasta", 0) <= r.get("ultimo", 0)
            or r.get("actual") in ("forestal", "matorral") and not CU.opcion(e.p, "incendios_campo")):
        return False
    red = "agua" if k in (PUNTOS[0], PUNTOS[2]) else "luz"
    return r.get("corte") in (red, "ambos")


def disponible(e, k):
    if protegida(e.p, e.anio):
        return True
    if CU.mantenimiento(e.p) and not CU.salud(e.p, k, e.anio):
        return False
    return not corte(e, k) or bool(contrato(e, k))


def conexion(e):
    return e.anio >= 1990 and all(disponible(e, k) for k in (PUNTOS[1], PUNTOS[3]))


def reparar(e, k, visita=False):
    if not _local(e) or k not in PUNTOS or not CU.mantenimiento(e.p) or CU.salud(e.p, k, e.anio) == 100:
        return ""
    if visita:
        c = contrato(e, k)
        if not c or c["visita"]:
            return ""
        c["visita"] = True
    CU.reparar(e.p, k, e.anio)
    return tr("Punto restaurado.")


def comprar(e, importe):
    if not _local(e) or not CU.mantenimiento(e.p) or CU.regla(e.p, "precio_mapa", 150000) != importe:
        return ""
    d = CU.datos(e.p, e.anio)
    if d.get("propiedad"):
        return ""
    if e.j.dinero < importe:
        return tr("Necesitas el importe completo en efectivo.")
    e.j.dinero -= importe
    d["propiedad"] = True
    return tr("Has adquirido las instalaciones de este capítulo.")


def blindaje(e):
    if not _local(e) or not CU.mantenimiento(e.p) or e.p.trucos_motivo():
        return ""
    d = CU.datos(e.p, e.anio)
    if not d.get("propiedad"):
        return ""
    d["blindaje"] = not d.get("blindaje")
    if not d["blindaje"]:
        return tr("Protección desactivada.")
    e.p.trucos_usar()
    for k in (*PUNTOS, *equipos_mineros.instalaciones(e.p, e.anio)):
        CU.reparar(e.p, k, e.anio)
    e.d.get("riesgos", {})["reparado"] = True
    return tr("Instalaciones restauradas y protegidas en este mapa.")


def archivar(e):
    if not _local(e) or not contrato(e, NUBE) or not conexion(e):
        return ""
    d = _cuenta(e)
    d["informe"] = {"turno": d.get("turno", 0), "estado": [CU.salud(e.p, k, e.anio) for k in PUNTOS]}
    return tr("Informe guardado en la nube de esta época.")
