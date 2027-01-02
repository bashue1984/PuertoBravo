"""Fija la identidad de quien dio su respuesta, sin iniciar una charla ni pedirle su número."""
import random
from types import SimpleNamespace

from . import gente, necesidades_npc as N, nucleo_estado as NE
from .i18n import tr


def _etiqueta(q, nombre):
    return (NE.anonimo(nombre) or q.tipo == "policia" and nombre == tr("Policía")
            or q.tipo == "banda" and nombre == tr("Calavera") or q.tipo == "enemigo" and nombre == tr("Enemigo"))


def _nombre(p, q, c, m):
    f = getattr(q, "ficha", None) or {}
    pid = getattr(q, "_vida_social_id", None) or f.get("contacto_id")
    nombre = next((n for n in (q.nombre, f.get("nombre"), c.get("nombre"), m.get("nombre"),
                               p.nombre_social(pid, "") if pid else "") if not _etiqueta(q, n)), None)
    if not nombre:
        genero = f.get("genero") or getattr(q, "genero", None) or ("m" if q.tono > 1.1 else "h")
        nombres = gente.nombres(genero)
        usados = {a.nombre for a in p.personas}
        nombre = random.Random(c["id"]).choice([n for n in nombres if n not in usados] or nombres)
    if _etiqueta(q, q.nombre):
        q.nombre = nombre
    if _etiqueta(q, c.get("nombre")):
        c["nombre"] = nombre
    if m and _etiqueta(q, m.get("nombre")):
        m["nombre"] = nombre
    if f:
        if _etiqueta(q, f.get("nombre")):
            f["nombre"] = nombre
    elif (not q.tag and not getattr(q, "_familia_id", None) and not getattr(q, "prision_id", None)
          and c.get("edad_dias", 0) >= 18 * 365):
        # Usa la misma ficha que J, con la edad que ya tenía antes del encuentro.
        f = p.sis.nombres_gente.bautizar(q, nombre)
        f["edad"] = int(c["edad_dias"] // 365)
        if q.tipo == "civil":
            f["oficio"] = gente.oficio_para(f["edad"], f["genero"], random.Random(c["id"]))
    c["vecino_recordado"] = True
    return nombre


def recordar(p, q, c):
    """El identificador del cuerpo, nunca el nombre, enlaza con el peatón guardado."""
    if (not NE.local(p) or not isinstance(c, dict) or not c.get("id") or c["id"] == NE.identidad(p, p.j)
            or any(c.get(k) for k in ("muerto", "desaparecido", "pendiente"))):
        return ""
    m = NE.ficha(p, c) or {}
    if q is None:
        vivos = [a for a in N.actores(p) if NE.identidad(p, a) == c["id"]]
        if len(vivos) > 1:
            return ""
        q = vivos[0] if vivos else None
    if q is not None:
        if not N.humano(q) or getattr(q, "ciclo_vida", None) is not c:
            return ""
        return _nombre(p, q, c, m)

    # Una enseñanza a distancia no hace aparecer a nadie ni crea una segunda fila.
    mapas = (getattr(p, "_necesidades_npc", None) or {}).get("mapas", {})
    filas = [r for grupo in mapas.values() for r in grupo if isinstance(r, dict)
             and NE.identidad(p, (r.get("cuerpo") or {}).get("ciclo_vida")) == c["id"]]
    if len(filas) != 1:
        return ""
    fila, datos = filas[0], filas[0]["cuerpo"]
    vida = datos["ciclo_vida"]
    if (fila.get("muerto") or fila.get("salud", 0) <= 0 or datos.get("desaparecido")
            or vida.get("muerto") or vida.get("desaparecido")):
        return ""
    ficha = SimpleNamespace(tipo=fila["tipo"], nombre=fila.get("nombre"), tag=fila.get("tag"),
                            tono=fila.get("tono", 1.), ciclo_vida=c, ficha=datos.get("ficha"),
                            _vida_social_id=datos.get("_vida_social_id"))
    nombre = _nombre(p, ficha, c, m)
    fila["nombre"], datos["ficha"] = ficha.nombre, ficha.ficha
    vida["nombre"] = c["nombre"]
    return nombre
