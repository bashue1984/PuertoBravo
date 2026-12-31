"""Inversión voluntaria en los niveles de las empresas y locales propios."""
import time

from . import almacenes_locales as AL, espiritu_estado as E, locales
from . import negocio_legalidad as NL, pacifismo, premisas_identidad as PI
from .formato import euros
from .i18n import tr
from .trucos_ajustes import _num


def deuda_total(p):
    return sum(max(0, int(_num(v))) for v in ((getattr(p.j, "trucos", None) or {}).get("deudas") or {}).values())


def _firma(p):
    """Sin consultar catálogos ni abrir menús en cada fotograma."""
    j = p.j
    return (id(j), p.dia, j.dinero, int(j.ciudadania), tuple(j.propiedades), tuple(j.cajas.items()),
            tuple((k, e.get("modo")) for k, e in j.locales.items() if isinstance(e, dict)),
            tuple((k, e.get("ok")) for k, e in j.titulos.items() if isinstance(e, dict)),
            tuple((j.universidad or {}).get("graduados", ())), p.cfg["vida_universidad"],
            pacifismo.activo(p), p.truco_sin_prestigio(),
            tuple((k, e.get("saldo")) for k, e in j.comercio_local.datos.get("cajas", {}).items() if isinstance(e, dict)),
            tuple((k, e.get("restaurado")) for k, e in j.rehabilitaciones.items() if isinstance(e, dict)),
            tuple((k, e.get("activa"), e.get("reserva"), e.get("tope_diario")) for k, e in j.almacenes.politicas.items()))


def _marcado(p, marcas, lid, gasto, saldo):
    """Lo ya reinvertido no vuelve a contar al retirar el resto de la caja."""
    cantidad = min(saldo, max(0, int(_num(marcas.get(lid)))))
    if cantidad and gasto:
        usado = min(cantidad, gasto)
        marcas[lid] = cantidad - usado
        p.hon_negro(usado)


def _pagar(p, l, coste):
    """Solo esta caja y el efectivo del titular. El banco y el fondo común quedan fuera."""
    if coste <= 0:
        return False
    j, lid = p.j, l.id
    saldo = max(0, AL.caja_local(p, lid))
    comercio = j.comercio_local.datos
    caja = comercio.get("cajas", {}).get(lid, {})
    ventas = max(0, int(_num(caja.get("saldo")))) if isinstance(caja, dict) else 0
    if ventas and (not E.finito(caja.get("saldo")) or not E.finito(caja.get("cobrado"))
                   or p.sis.comercio_local.negocio(l) is not l):
        ventas = 0
    plan = AL.politica_de(p, lid)
    limite, reserva = coste, 0
    if plan.get("activa"):
        limite = max(0, int(_num(plan.get("tope_diario"), coste)) - AL.gastado_hoy(p, lid, p.dia))
        reserva = max(0, int(_num(plan.get("reserva"))))
    propia = min(coste, limite, max(0, saldo - reserva))
    mostrador = min(coste - propia, limite - propia, ventas)
    efectivo = coste - propia - mostrador
    if efectivo > max(0, _num(j.dinero)):
        return False
    if propia:
        j.cajas[lid] = saldo - propia
        _marcado(p, NL.datos(p).get("cajas", {}), lid, propia, saldo)
    if mostrador:
        caja["saldo"] -= mostrador
        caja["cobrado"] += mostrador
        _marcado(p, comercio.get("ventas_delictivas", {}), lid, mostrador, ventas)
    if propia or mostrador:
        j.almacenes.gastos[lid] = [p.dia, AL.gastado_hoy(p, lid, p.dia) + propia + mostrador]
    j.dinero -= efectivo
    return True


def _propios(p):
    """Los mostradores comprados comparten nivel con su empresa."""
    vistos = set()
    for l in p.negocios_tuyos():
        if l.id not in vistos and not PI.es_alias(l):
            vistos.add(l.id)
            yield l, None
    for lid, e in p.j.locales.items():
        if lid in vistos or not isinstance(e, dict) or e.get("modo") != "propio":
            continue
        l = p.lugares.get(lid)
        if l is not None and not PI.es_alias(l) and locales.clase_de(p, l):
            yield l, e


def _subir(p, l, local):
    if local is None:
        e = p.hon_emp(l)
        nivel = int(e["nivel"]) + 1
        m = p.hon_mejora(nivel)
        if not m or p.hon_mejora_motivo(l):
            return False
        coste = p.hon_mejora_coste(l, m)
    else:
        e = local
        nivel = int(e.get("nivel", 1)) + 1
        if nivel > locales.AJ.entero("niveles"):
            return False
        coste = locales.coste_mejora(p, l, e)
    if not _pagar(p, l, coste):
        return False
    e["nivel"] = nivel
    if local is None:
        p.j.stats["mejoras_negocio"] = p.j.stats.get("mejoras_negocio", 0) + 1
    return nivel


def actualizar(p, *, forzar=False):
    """Después de la operación en curso, incluso con la partida en pausa."""
    if p is None:
        return
    niveles = p.truco("mejoras_automaticas")
    opciones = (p.truco("seguridad_automatica"), p.truco("bonos_automaticos"), p.truco("alquiler_automatico"))
    if not niveles and not any(opciones):
        return
    if p.transicion or p.en_servidor or not E.puede_actuar(p) or p.j.salud <= 0:
        p._firma_mejoras = None
        p._estado_titular = None
        return
    deuda = deuda_total(p)
    if deuda:
        p._firma_mejoras = None
    elif niveles:
        _niveles(p, forzar)
    if any(opciones) and E.local(p):
        _gestionar(p, opciones, deuda, forzar)


def _gestionar(p, opciones, deuda, forzar):
    """Agrupa los cambios de una acción. No repasa el catálogo en cada fotograma."""
    # Los registros de propiedad se inicializan después del catálogo de trucos.
    from . import alquiler_titular, bonos_titular, seguridad_titular

    seguridad, bonos, alquiler = opciones
    j = p.j

    def estado():
        return (id(j), p.dia, opciones, deuda, j.dinero, len(j.propiedades), len(j.locales),
                len(j.seguridad.contratos), len(j.alquiladas))

    ahora = time.monotonic()
    if (not forzar and getattr(p, "_estado_titular", None) == estado()
            and ahora < getattr(p, "_revision_titular", 0)):
        return
    antes = j.dinero
    s = seguridad_titular.asegurar(p) if seguridad and not deuda else 0
    b = bonos_titular.bonos(p) if bonos and not deuda else 0
    a = alquiler_titular.alquilar(p) if alquiler else 0
    # Una sustitución de personal o una bajada de ánimo puede no cambiar las cuentas.
    p._estado_titular = estado()
    p._revision_titular = ahora + 2
    if s or b or a:
        p.decir(tr("Gestión automática. Seguridad instalada en {s} propiedades. Pagas extra: {b}. Nuevos alquileres: {a}. Gasto: {g}.").format(
            s=s, b=b, a=a, g=euros(antes - j.dinero)))


def _niveles(p, forzar):
    if not forzar and getattr(p, "_firma_mejoras", None) == _firma(p):
        return
    pendientes = [(l, e) for l, e in _propios(p) if not p.sis.licitaciones.precintado(l)
                  and not (pacifismo.activo(p) and NL.criminal(p, l))]
    cambios = {}
    # Una vuelta por nivel da a todos los negocios la misma prioridad de compra.
    while pendientes:
        siguientes = []
        for l, e in pendientes:
            nivel = _subir(p, l, e)
            if nivel:
                cambios[l.id] = l.nombre, nivel
                siguientes.append((l, e))
        pendientes = siguientes
    p._firma_mejoras = _firma(p)
    if cambios:
        p.son("mision_ok", cat="interfaz")
        for nombre, nivel in cambios.values():
            p.decir(tr("Con lo ganado, {nombre} sube al nivel {nivel}.").format(nombre=nombre, nivel=nivel))
