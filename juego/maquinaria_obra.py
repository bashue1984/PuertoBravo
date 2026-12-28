"""Uso de la flota de obra en el modo constructor local."""
from . import efectos_personales, flota_local
from .i18n import tr


def vehiculo(p):
    """Como en los portes, también cuenta la máquina alquilada que dejas al lado."""
    if p.j.veh:
        return p.j.veh
    v = p.tu_vehiculo(60)
    if v:
        return v
    alquileres = getattr(p.sis, "alquileres", None)
    return alquileres.maquina_obra(60) if alquileres else None


def maquina(p):
    v = vehiculo(p)
    if (v and v.modelo.get("familia_local") in flota_local.OBRA and flota_local.local(p)
            and not v.muerto and v.ardiendo < 0 and v.salud > 0 and not getattr(v, "alt", 0)):
        return v
    return None


def _sonar(p, v):
    sonido = efectos_personales.preparar(p.mez, "obra_hidraulica", v.modelo["sonido_obra"])
    p.son(sonido, cat="interfaz", vol=.65)


def rendimiento(p, unidades, obra, tramo):
    """En la fase indicada se tarda la mitad; el tiempo que sobra vuelve a su ritmo normal."""
    v = maquina(p)
    _, fin, fase = tramo
    if not v or fase["id"] not in v.modelo["fases_obra"]:
        return unidades, ""
    if fase["id"] == "terreno":
        tarea = tr("nivelar el terreno con {nombre}")
    elif fase["id"] in ("cimientos", "instalaciones"):
        tarea = tr("excavar con {nombre}")
    elif fase["id"] == "acabados":
        tarea = tr("acercar las puertas y ventanas con {nombre}")
    else:
        tarea = tr("izar la carga con {nombre}")
    _sonar(p, v)
    queda = max(0., fin * obra["total"] - obra["avance"])
    return unidades + min(unidades, queda / 2), tarea.format(nombre=v.nombre)


def suplemento(p, trabajar=False):
    """La promotora paga el uso de la máquina, sea tuya, alquilada o robada."""
    v = maquina(p)
    if not v:
        return 0, ""
    n = v.modelo["alquiler_obra"]
    if trabajar:
        _sonar(p, v)
    return n, tr("El pago incluye {n} euros por usar {nombre}.").format(n=n, nombre=v.nombre) + " "
