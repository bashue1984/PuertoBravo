"""Reacción al aviso urgente. Nunca avanza el reloj desde el propio paso del tiempo."""
from . import pacifismo, posesion_estado
from .i18n import tr


def modo(p):
    valor = getattr(p.cfg, "v", p.cfg).get("bano_reaccion", "normal")
    return valor if valor in ("aqui", "buscar", "dirigir") else "normal"


def fin_busqueda(p):
    """Retira solo el desvío que se puso por este apuro. Respeta cualquier elección posterior."""
    if getattr(p, "_busqueda_bano", None) is None:
        return
    p._busqueda_bano = None
    if (p.gps or {}).get("bano_auto") and not p._volver_del_desvio():
        p.cancelar_gps()


def jugador(p, antes, ganas):
    reaccion = modo(p)
    if reaccion != "buscar":
        fin_busqueda(p)
    if reaccion == "normal" or posesion_estado.activa(p):
        return False
    from . import servicios_calle as sc
    if not sc._disponible(p):
        return False
    if reaccion == "aqui":
        return sc._aqui(p, None, automatico=True)
    if reaccion == "dirigir":
        if pacifismo.activo(p):
            return False
        q = sc._elegido(p)
        return q is not None and sc._aqui(p, q, automatico=True)

    # Solo servicios gratuitos. No comprar nada ni trasladar al jugador por su cuenta.
    servicio = p.sis.bano
    sitio = sc.instalacion(p)
    cabina = None if sitio or p.interior else sc.cerca(p)
    if sc._alcance(p, cabina) or sitio and not servicio.precio(sitio[2]):
        p.decir(servicio.ir(automatico=True))
        return True
    if ganas >= 100:
        fin_busqueda(p)
        return False
    if cabina is None or p.interior:
        return False
    # Una vez por apuro y mapa, incluso si cancela con Mayúsculas G.
    if getattr(p, "_busqueda_bano", None) == p.mundo.id and antes >= sc.bano.AJ("urge"):
        return False
    p._busqueda_bano = p.mundo.id
    nombre = tr("Baño portátil junto a {n}").format(n=cabina.nombre)
    g = p.fijar_gps(cabina.x, cabina.y, nombre, radio=sc._RADIO, desvio=True)
    if g is not None and g is p.gps:
        g.update(cabina=cabina.id, bano_auto=True)
        p.decir(nombre, canal="gps")
    return False
