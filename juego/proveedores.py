"""Mercado local. Los contratos no se comparten entre mapas ni entre épocas."""
import math

from . import conservacion_urbana as CU, estado_redes as ER, estado_infancia
from . import hacienda_local as HL, necesidades_npc as NN, redes_urbanas as R, reservas_locales as RL, trucos_robo
from .i18n import tr


# Año, kbit/s de bajada y suplemento por 30 días. El último tramo equivale a 1 TB/s.
TARIFAS = ((1990, 20, 0), (1998, 56, 2), (1999, 250, 5), (2000, 500, 8),
           (2003, 10000, 20), (2007, 100000, 45), (2010, 1000000, 95),
           (2015, 10000000, 500), (2020, 100000000, 2500), (2026, 1000000000, 10000),
           (2026, 8000000000, 50000))
MARCAS = ("Brisa", "Horizonte")
FUENTES = ("impuestos", "donativos", "dinero", "banco")


def activo(p):
    return (ER.disponible(p) and CU.opcion(p, "proveedores") and p.mundo.tipo != "mar"
            and not estado_infancia.activa(p))


def cuenta(p):
    return ER.zona(p).setdefault("proveedores", {})


def sectores(p):
    anio = ER.era(p)
    return {r["id"]: r for r in p.datos.get("proveedores", ())
            if isinstance(r, dict) and isinstance(r.get("id"), str) and r.get("nombre")
            and type(r.get("desde")) is int and r["desde"] <= anio and (r["id"] != "datos" or anio < 1990)
            and all(type(r.get(k)) is int and 0 < r[k] <= 10**9 for k in ("cuota", "compra"))}


def ofertas(p, k):
    sector = sectores(p).get(k)
    if not sector:
        return {}
    pares = {}
    for marca in MARCAS:
        if k == "internet":
            for desde, v, suplemento in TARIFAS:
                if desde <= ER.era(p) and (v <= 1000000 or marca == MARCAS[1]):
                    pares[marca, v] = sector["cuota"] + suplemento + (1 if marca == MARCAS[1] else 0)
        else:
            pares[marca, 0] = sector["cuota"] + int(marca == MARCAS[1])
    return pares


def disponible(p, k):
    if k in R.SERVICIOS:
        return R.red_publica(p, k)
    if k == "datos":
        return R.red_publica(p, "telefono") and R.red_publica(p, "luz")
    if k == "movil":
        return R.movil(p)
    if k == "gas":
        return RL.publico(p, "gas") and CU.abierto(p, "refineria")
    if k == "saneamiento":
        return R.red_publica(p, "agua") and CU.abierto(p, "depuradora")
    if k == "correo":
        return CU.abierto(p, k)
    return CU.abierto(p, "calzada")


def clientes(p):
    vistos = set()
    for q in NN.actores(p):
        if trucos_robo.practica(q) or getattr(q, "es_animal", False):
            continue
        if not getattr(q, "necesidades_id", None):
            NN._preparar(p, q)
        ident = str(q.necesidades_id)
        if ident not in vistos:
            vistos.add(ident)
            yield ident, q


def efectivo(p, q):
    # El saldo del actor es el que usa el inventario. No convertir en finita su munición al cobrar.
    if trucos_robo.tomado(q) and not isinstance(getattr(q, "tr_bolsillo", None), dict):
        q.tr_bolsillo = {"dinero": 0, "objetos": [], "municion": 0}
    cartera = trucos_robo._bolsillo(p, q)
    dinero = getattr(q, "dinero", cartera.get("dinero", 0))
    saldo = max(0, int(dinero)) if isinstance(dinero, (float, int)) and math.isfinite(dinero) else 0
    cartera["dinero"] = saldo
    return saldo


def cobrar(p, q, monto):
    if type(monto) is not int or monto < 0 or monto > efectivo(p, q):
        return False
    q.tr_bolsillo["dinero"] -= monto
    if hasattr(q, "dinero"):
        q.dinero = q.tr_bolsillo["dinero"]
    return True


def _contratos(p, npc=None):
    d = cuenta(p)
    if npc is None:
        return d.get("hogar", {})
    return d.get("clientes", {}).get(str(getattr(npc, "necesidades_id", "")), {})


def contrato(p, k, npc=None):
    c = _contratos(p, npc).get(k)
    return c if c and c["fin"] > p.dia else None


def gratuito(p, k):
    d = cuenta(p)
    return bool(d.get("cubierto") == p.dia and k in d.get("servicios", ()) and HL.mandato(p))


def tarifa_publica(p):
    v = cuenta(p).get("velocidad", 1000000)
    if v == -1 and not p.trucos_permiso():
        return None
    return max((n for desde, n, _ in TARIFAS if desde <= ER.era(p) and n <= (1000000 if v == -1 else v)), default=20)


def kbps(p, npc=None, *, entidad=False):
    """Velocidad efectiva. Cero sin enlace y None sin límite. Una empresa nunca usa la línea privada del alcalde."""
    personal = npc is None and not entidad
    if not ER.disponible(p):
        return 1000000
    if personal and p.truco_fuente("internet_infinito"):
        return None
    if not (R.suministro(p, "internet") if personal else R.red_publica(p, "internet")):
        return 0
    if not activo(p):
        return 1000000
    if personal and ER.respaldo(p, "internet") and not R.red_publica(p, "internet"):
        return 100000 if R.cobertura_propia(p) else min(contrato(p, "internet")["kbps"], 10000)
    if gratuito(p, "internet"):
        v = tarifa_publica(p)
        if v is not None and not entidad:
            v = max(v, (contrato(p, "internet", npc) or {}).get("kbps", 0))
    elif entidad:
        v = 250
    else:
        v = (contrato(p, "internet", npc) or {}).get("kbps", 20)
    if personal and R.cobertura_propia(p):
        return None if v is None else max(v, 1000000 if "isla" in R.red(p).get("equipo", ()) else 100000)
    if R.averiada(p, "fibra"):
        return min(v if v is not None else 500, 500)
    return v


def _clave(k, marca):
    return k + "/" + marca


def propia(p, k, marca):
    return _clave(k, marca) in cuenta(p).get("propias", ())


def fusionada(p, k, marca):
    return _clave(k, marca) in cuenta(p).get("grupo", ())


def precio(p, k, marca):
    return sectores(p)[k]["compra"] * (2 if marca == MARCAS[1] else 1)


def gobierno(p):
    mid = HL.mandato(p)
    return mid if activo(p) and mid and HL._puede(p, mid) else None


def adquirir(p, k, marca):
    if not gobierno(p) or k not in sectores(p) or marca not in MARCAS or propia(p, k, marca):
        return False
    coste = precio(p, k, marca)
    if p.j.dinero < coste:
        return False
    p.j.dinero -= coste
    cuenta(p).setdefault("propias", []).append(_clave(k, marca))
    return True


def integrar(p, k, marca):
    if not gobierno(p) or not propia(p, k, marca) or fusionada(p, k, marca):
        return False
    cuenta(p).setdefault("grupo", []).append(_clave(k, marca))
    return True


def _facturar(p, k, marca, importe):
    d = cuenta(p)
    clave = _clave(k, marca)
    caja = d.setdefault("ventas", {})
    caja[clave] = caja.get(clave, 0) + importe
    if propia(p, k, marca):
        margen = importe * (3 if fusionada(p, k, marca) else 2) // 4
        d["beneficios"] = d.get("beneficios", 0) + margen


def contratar(p, k, marca, v=0):
    if not activo(p) or gratuito(p, k):
        return False
    precio_plan = ofertas(p, k).get((marca, v))
    if not precio_plan or not disponible(p, k):
        return False
    previo = contrato(p, k)
    if previo and (previo["marca"], previo["kbps"]) == (marca, v):
        return False
    if p.truco("servicios_personales_gratis"):
        precio_plan = 0
    if p.j.dinero < precio_plan:
        return False
    p.j.dinero -= precio_plan
    cuenta(p).setdefault("hogar", {})[k] = dict(marca=marca, kbps=v, fin=p.dia + 30, cuota=precio_plan)
    return True


def cancelar(p, k):
    if activo(p):
        cuenta(p).get("hogar", {}).pop(k, None)


def cobrar_beneficios(p):
    if not activo(p):
        return 0
    n = cuenta(p).pop("beneficios", 0)
    p.j.banco += n
    return n


# Una visita de reparación por suministro y período. No repone las reservas subterráneas.
EQUIPOS = {
    "luz": ("linea", "nudo", *R.CENTRALES), "internet": ("fibra", "centralita", "cobre"),
    "movil": ("repetidor", "centralita"), "telefono": ("centralita", "cobre"),
    "agua": ("presa",), "saneamiento": ("presa", "depuradora"), "gas": ("refineria", "equipo:gas", "plataforma"),
    "residuos": ("calzada",), "correo": ("correo", "calzada"), "datos": ("centralita", "cobre"),
}


def averia(p, k):
    c = contrato(p, k)
    if not activo(p) or not c or c.get("visita"):
        return None
    return next((x for x in EQUIPOS.get(k, ()) if x in R.averias(p) or CU.salud(p, x) < 100), None)


def asistencia(p, k):
    x = averia(p, k)
    if not x:
        return False
    if x in R.averias(p):
        R.averias(p).remove(x)
    CU.reparar(p, x)
    contrato(p, k)["visita"] = True
    return True


def _poblacion(p):
    vecinos = sum(1 for q in NN.actores(p) if not trucos_robo.practica(q))
    entidades = sum(1 for l in CU.inmuebles(p) if l.tipo != "casa" and CU.abierto(p, CU.edif(l.id)))
    return vecinos + 1, entidades


def presupuesto(p, activos=None):
    """Precio diario por lote de diez conexiones, también para servicios de titularidad ajena."""
    todos = sectores(p)
    if activos is None:
        activos = [k for k in todos if disponible(p, k)]
    if not activos:
        return 0
    personas, entidades = _poblacion(p)
    tarifa = tarifa_publica(p)
    adicional = next((i for _, v, i in TARIFAS if v == tarifa), 0)
    total = 0
    for k in activos:
        precio_base = todos[k]["cuota"]
        if k == "internet":
            precio_base += adicional
        total += precio_base * (3 if any(fusionada(p, k, m) for m in MARCAS) else 4)
    return max(1, (total * (personas + entidades) + 119) // 120)


def fijar_velocidad(p, v):
    if not gobierno(p) or "internet" not in sectores(p) or gratuito(p, "internet"):
        return False
    if v == -1:
        if p.trucos_motivo():
            return False
        if cuenta(p).get("velocidad") != -1:
            cuenta(p)["velocidad_anterior"] = cuenta(p).get("velocidad")
        p.trucos_usar()
    elif v not in {n for a, n, _ in TARIFAS if a <= ER.era(p)}:
        return False
    cuenta(p)["velocidad"] = v
    return True


def _aprecio(p, mid):
    """Un reconocimiento por día financiado. No crea contactos ni relaciones sentimentales."""
    p._alc_tocar(mid, todos=2)
    p.cambiar_ciudadania(1)
    vistos = set()
    for _, q in clientes(p):
        f = getattr(q, "ficha", None)
        if not isinstance(f, dict):
            f = getattr(q, "ciclo_vida", None)
        if not isinstance(f, dict) or id(f) in vistos:
            continue
        vistos.add(id(f))
        for k in ("afecto", "confianza"):
            if f.get(k, 0) < 100:
                f[k] = min(100, f.get(k, 0) + 1)
    d = cuenta(p)
    for k in ("afecto", "confianza"):
        d[k] = min(100, d.get(k, 0) + 1)


def _pagar(p, mid, fuente):
    d = cuenta(p)
    if d.get("cubierto") == p.dia:
        return True
    servicios = [k for k in sectores(p) if disponible(p, k)]
    if not servicios:
        return False
    coste = presupuesto(p, servicios)
    if fuente in ("impuestos", "donativos"):
        if HL.voluntaria(p, mid) != (fuente == "donativos"):
            return False
        arcas = p.alc_l(mid)
        if int(arcas.get("arcas") or 0) < coste:
            return False
        arcas["arcas"] -= coste
    elif fuente in ("banco", "dinero") and getattr(p.j, fuente) >= coste:
        setattr(p.j, fuente, getattr(p.j, fuente) - coste)
    else:
        return False
    d.update(cubierto=p.dia, servicios=servicios, gasto=coste, pagador=fuente)
    # Una sola prórroga en el momento del pago, incluso si el alcalde lo activa a mediodía.
    for contratos in (d.get("hogar", {}), *d.get("clientes", {}).values()):
        for k, c in contratos.items():
            if k in servicios and c["fin"] > p.dia:
                c["fin"] += 1
    _aprecio(p, mid)
    return True


def financiar(p, fuente):
    mid = gobierno(p)
    if not mid or fuente not in FUENTES:
        return False
    if fuente in ("impuestos", "donativos") and HL.voluntaria(p, mid) != (fuente == "donativos"):
        return False
    if not _pagar(p, mid, fuente):
        return False
    cuenta(p)["fuente"] = fuente
    return True


def _renovar(p, k, c):
    if gratuito(p, k) or c["fin"] > p.dia:
        return True
    nueva = ofertas(p, k).get((c["marca"], c["kbps"]))
    if nueva and p.truco("servicios_personales_gratis"):
        nueva = 0
    if nueva is None or not disponible(p, k) or nueva > p.j.dinero:
        return False
    p.j.dinero -= nueva
    c.update(fin=p.dia + 30, cuota=nueva, visita=False)
    return True


def _alta_npc(p, q, ident, tarifas, anteriores, gratuitos):
    """Reserva para comida y vivienda. Los hogares comparan precios sin activar trucos ajenos."""
    planes = {}
    for k, c in anteriores.items():
        if c["fin"] > p.dia:
            planes[k] = c
    if all(k in planes or k in gratuitos for k in tarifas):
        return planes
    saldo = efectivo(p, q)
    limite = max(0, (saldo - 12) // 4)
    for k, opciones in tarifas.items():
        if k in planes or k in gratuitos or limite <= 0:
            continue
        # Cada usuario elige la velocidad más alta que se puede permitir.
        preferencia = (sum(map(ord, ident + k)) + p.dia // 30) % 3 == 0
        candidatos = [(v, marca, cuota) for (marca, v), cuota in opciones.items() if cuota <= limite]
        if not candidatos:
            continue
        v, marca, cuota = max(candidatos, key=lambda t: (t[0], preferencia and t[1] == MARCAS[1], -t[2]))
        if cobrar(p, q, cuota):
            limite -= cuota
            planes[k] = dict(marca=marca, fin=p.dia + 30, kbps=v, cuota=cuota)
            _facturar(p, k, marca, cuota)
    return planes


def dia(p):
    if not activo(p) or p.mundo.tipo == "recinto":
        return
    d = cuenta(p)
    if d.get("dia", -1) >= p.dia:
        return
    d["dia"] = p.dia
    mid = HL.mandato(p)
    fuente = d.get("fuente")
    if fuente and (not mid or not _pagar(p, mid, fuente)):
        d.pop("fuente", None)
        p.decir(tr("Se suspende la gratuidad. Comprueba el mandato, el presupuesto y el origen de los fondos."), True)
    hogar = d.get("hogar", {})
    for k, c in list(hogar.items()):
        if not _renovar(p, k, c):
            del hogar[k]
            p.decir(tr("Un contrato ha vencido sin cobro. Vuelves a la tarifa básica."), True)
    if not CU.opcion(p, "clientes_servicios") or d.get("revision", 0) > p.dia:
        return
    activos = [k for k in sectores(p) if disponible(p, k)]
    gratuitos = {k for k in activos if gratuito(p, k)}
    tarifas = {k: ofertas(p, k) for k in sorted(activos, key=lambda k: k != "internet")}
    anteriores = d.get("clientes", {})
    d["clientes"] = {ident: _alta_npc(p, q, ident, tarifas, anteriores.get(ident, {}), gratuitos)
                     for ident, q in clientes(p)}
    fechas = [c["fin"] for x in d["clientes"].values() for c in x.values()]
    d["revision"] = min([p.dia + (1 if gratuitos else 30), *fechas])
