"""Los interruptores locales consultan la misma titularidad y estado que la guía municipal."""
from . import conservacion_urbana as CU, estado_redes as ER, espiritu_estado
from . import menus_conservacion as MC, proveedores as P
from .i18n import tr


MAPA = {"blindaje_mapa": "blindaje", "renovables_mapa": "renovable"}
LOCALES = (*MAPA, "blindaje_equipos", "internet_municipal")


def guardado(p, ident):
    if not ER.disponible(p):
        return False
    if ident == "internet_municipal":
        return P.activo(p) and ER.zona(p, crear=False).get("proveedores", {}).get("velocidad") == -1
    d = CU._leer(p)
    if ident in MAPA:
        return bool(CU.activo(p) and d.get("propiedad") and d.get(MAPA[ident]))
    propios = d.get("equipos_propios", {})
    return bool(CU.mantenimiento(p) and propios and all(propios.values()))


def motivo(p, ident):
    if (not ER.disponible(p) or not espiritu_estado.puede_actuar(p) or p.transicion or p.jus_preso()
            or p.mundo.tipo == "recinto" or getattr(p, "_combate_interior", None)):
        return tr("Vuelve al mapa y activa los servicios urbanos.")
    if ident == "internet_municipal":
        if not P.gobierno(p) or "internet" not in P.sectores(p) or P.gratuito(p, "internet"):
            return tr("Necesitas la alcaldía y acceso a Internet. Elige la velocidad antes de financiar el día.")
    elif not CU.mantenimiento(p):
        return tr("Activa el mantenimiento de la ciudad.")
    elif ident in MAPA and (not MC.disponible(p) or not CU._leer(p).get("propiedad")):
        return tr("Compra primero la infraestructura de este mapa en la alcaldía.")
    elif ident == "blindaje_equipos" and not CU._leer(p).get("equipos_propios"):
        return tr("Compra primero un equipo en Canteras, minas, petróleo y gas.")
    return ""


def alternar(p, t):
    ident = t["id"]
    fallo = p.trucos_motivo(t) or motivo(p, ident)
    if fallo:
        p.app.son("error")
        return fallo
    encender = not guardado(p, ident)
    if ident in MAPA:
        return MC.alternar(p, MAPA[ident])
    if ident == "internet_municipal":
        cuenta = P.cuenta(p)
        opciones = {v for _, v in P.ofertas(p, "internet")}
        anterior = cuenta.get("velocidad_anterior")
        if anterior not in opciones:
            anterior = max((v for v in opciones if v <= 1000000), default=20)
        if not P.fijar_velocidad(p, -1 if encender else anterior):
            return tr("No se puede cambiar la velocidad municipal.")
    else:
        propios = CU.datos(p)["equipos_propios"]
        for k in propios:
            propios[k] = encender
            if encender:
                CU.reparar(p, k)
        if encender:
            p.trucos_usar()
    p.son("truco_activar" if encender else "truco_desactivar", cat="interfaz")
    texto = tr("{nombre}: puesto.") if encender else tr("{nombre}: quitado.")
    return texto.format(nombre=t["nombre"])
