"""Contratación de la seguridad integral de las viviendas y negocios del protagonista."""
from . import acceso_propietarios, comercio_catalogo, espiritu_estado, negocio_legalidad
from . import oferta_propietario, posesion_estado, premisas_identidad, rehabilitacion


def titulos(j):
    """Un contrato por escritura, en orden de adquisición, aunque figure en dos registros."""
    propios = dict.fromkeys(j.propiedades)
    propios.update(dict.fromkeys(lid for lid, e in j.locales.items()
                                 if isinstance(e, dict) and e.get("modo") == "propio"))
    propios.update(dict.fromkeys((j.imperio or {}).get("locales", ())))
    return propios


def asegurable(p, l):
    """El mostrador de un edificio y la puerta de otra época no generan una segunda cuota."""
    if l is None or premisas_identidad.es_alias(l) or p.lugares.get(l.id) is not l:
        return False
    if l.tipo == "casa":
        return l.id in p.j.propiedades and acceso_propietarios.permite(p, l)
    return (sede_contrato(p, l) is l and acceso_propietarios.permite(p, l)
            and (oferta_propietario.comercial(p, l) or negocio_legalidad.titular(p, l) or rehabilitacion.restaurado(p, l)))


def sede_contrato(p, l):
    """Un mostrador se cubre desde la sede si también pertenece al mismo titular."""
    sede = negocio_legalidad.origen(p, l)
    if sede is not None and sede is not l and acceso_propietarios.permite(p, sede):
        return sede
    return l


def asegurar(p):
    """Compra paquetes completos que quepan en el efectivo disponible, sin fiado ni anticipos."""
    if (not espiritu_estado.local(p) or not espiritu_estado.puede_actuar(p) or posesion_estado.activa(p)
            or not p.sis.seguridad.activo() or p.j.salud <= 0 or not espiritu_estado.finito(p.j.dinero)):
        return 0
    j, seguridad = p.j, p.sis.seguridad
    compras, total = [], 0
    with comercio_catalogo.consulta(p):
        for lid in titulos(j):
            l = p.lugares.get(lid)
            if l is None or (l.tipo != "casa" and j.seguridad.contratos.get(lid) == "integral"):
                continue
            cuenta = seguridad.presupuesto_integral(l)
            if cuenta is None:
                continue
            precio, _, faltan = cuenta
            if j.seguridad.contratos.get(lid) == "integral" and not faltan:
                continue
            if 0 <= precio <= j.dinero - total:
                compras.append((lid, faltan))
                total += precio
    if not compras or p.j is not j or not p.pagar_sin_fiar(total):
        return 0
    for lid, faltan in compras:
        seguridad.instalar_integral(lid, faltan)
    return len(compras)
