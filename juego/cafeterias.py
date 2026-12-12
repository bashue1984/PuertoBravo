"""Comedores anexos: usan el mismo stock, caja y compras que los demás locales."""
from . import areas_catalogo, espiritu_estado
from .i18n import tr


def plantilla(p, l):
    if not espiritu_estado.local(p) or not p.cfg.v.get("instalaciones_ocio", True) or l is None or l.get("carta") or l.get("sin_cafeteria"):
        return None
    especial = next((t for t in p.datos.get("tipos_negocio_mas", ())
                     if isinstance(t, dict) and t.get("id") == l.get("especial")), {})
    if any(isinstance(s, dict) and (s.get("hambre") or s.get("sed")) for s in especial.get("servicios", ())):
        return None
    originales = p.datos.get("comercios_historicos", ())
    if any(isinstance(s, dict) and l.id in (s.get("lugar"), s.get("negocio")) for s in originales):
        return None
    return next((s for s in p.datos.get("cafeterias", ())
                 if isinstance(s, dict) and l.tipo in s.get("tipos", ())
                 and isinstance(s.get("productos"), list)), None)


def edificio(p, l):
    """Un local original sin plantas explícitas es su propio edificio."""
    return (l is not None and not l.get("edificio_id") and plantilla(p, l) is not None
            and p.lugares.get(l.id) is l and p.mapas.get(l.mapa) is not None
            and p.mapas[l.mapa].lugares.get(l.id) is l)


def registros(p):
    if not espiritu_estado.local(p) or not p.cfg.v.get("instalaciones_ocio", True):
        return []
    clave = (repr(p.datos.get("areas_servicio", ())), repr(p.datos.get("cafeterias", ())), repr(p.datos.get("tipos_negocio_mas", ())),
             tuple((r.get("id"), r.get("lugar"), r.get("negocio")) for r in p.datos.get("comercios_historicos", ()) if isinstance(r, dict)),
             tuple((id(l), l.tipo, l.nombre, repr(l.get("carta")), l.get("sin_cafeteria"), l.get("edificio_id"), l.get("especial")) for l in p.lugares.values()))
    previo = getattr(p, "_cafeterias_catalogo", None)
    if previo is not None and previo[0] == clave:
        return previo[1]
    out = []
    for l in p.lugares.values():
        s = plantilla(p, l)
        if s is None:
            continue
        area = areas_catalogo.negocio(p, l)
        out.append(dict(id="cafeteria:" + l.id, lugar=l.id, negocio=area.id if area is not None else l.get("edificio_id") or l.id,
                        nombre=tr("Cafetería de {lugar}").format(lugar=l.nombre),
                        ayuda=tr("Comida y bebida del propio local, con existencias, compras y caja compartidas por clientes y personal."),
                        productos=list(s["productos"]), modos=["comer", "llevar"],
                        existencias=s.get("existencias", 24), reposicion=s.get("reposicion", 24),
                        estilo="mostrador", minutos=0, anexo=True))
    p._cafeterias_catalogo = (clave, out)
    return out
