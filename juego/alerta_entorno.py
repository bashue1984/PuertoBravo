"""Consultas sin avanzar el reloj ni iniciar un desastre al leer el precio de un comercio."""
from . import entorno_activo, estado_redes as ER, conservacion_urbana as CU
from .i18n import tr


def riesgos(p, lugar_id=""):
    if not entorno_activo.fenomenos(p):
        return {}
    lugar = getattr(p, "lugares", {}).get(lugar_id) if lugar_id else None
    mapa = str(lugar.mapa if lugar is not None else p.mundo.id).split("::interior::", 1)[0]
    mid = str(ER.era(p)) + ":" + mapa
    zona = ER.cuenta(p).get("zonas", {}).get(mid, {})
    r = zona.get("ecologia", {}).get("riesgos", {})
    if r.get("actual") in ("forestal", "matorral") and not CU.opcion(p, "incendios_campo"):
        return {}
    return r


def activo(p):
    r = riesgos(p)
    if r and r.get("hasta", 0) > p.dia:
        return r.get("actual", "")
    return ""


def corte(p, servicio):
    r = riesgos(p)
    return bool(r and not CU.protegida(p) and servicio in ("luz", "agua") and r.get("hasta", 0) > p.dia
                and r.get("corte") in ("ambos", servicio) and not r.get("reparado"))


def recargo(p, lugar_id):
    r = riesgos(p, lugar_id)
    if not r or r.get("hasta", 0) <= p.dia:
        return 1.
    nivel = r.get("alimento", 100)
    if r.get("actual") == "hambruna" and nivel < 60:
        return 1.60
    return 1.25 if nivel < 50 else 1.


def cielo(p):
    actual = activo(p)
    k = actual or riesgos(p).get("previsto")
    if k:
        for f in p.datos.get("fenomenos_locales", ()):
            if f.get("id") == k and f.get("nombre"):
                if actual:
                    return tr("Alerta local. {nombre}.").format(nombre=tr(f["nombre"]))
                return tr("Aviso para mañana. {nombre}.").format(nombre=tr(f["nombre"]))
    return ""


def mar_cerrado(p):
    if activo(p) in ("tsunami", "huracan", "tornado", "tormenta", "ventisca"):
        return tr("El puerto suspende el servicio durante la alerta.")
    return ""
