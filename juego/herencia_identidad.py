"""Frontera personal del testamento antiguo, sin alterar el mundo heredado."""
import copy

from . import ciclo_vida as C, progreso_protegido as PP, necesidades_npc as N
from . import vehiculos_calle as VC
from .entidades import Jugador


def _coincide(datos, ident):
    c = datos.get("ciclo_vida", {})
    ficha = datos.get("ficha", {})
    social = datos.get("_vida_social_id")
    if not social and isinstance(ficha, dict):
        social = ficha.get("contacto_id")
    return (isinstance(c, dict) and c.get("id") == ident
            or social is not None and "social:" + str(social) == ident)


def _fuente_personal(p, persona):
    """El actor real prima sobre su copia guardada; una identidad ambigua se rechaza."""
    ident = persona["cuerpo"]["id"]
    actores = list(p.personas) + [q for v in p.vehiculos for q in getattr(v, "pasajeros", ())]
    propios = [q for q in actores if _coincide(vars(q), ident)]
    propios = list({id(q): q for q in propios}.values())
    if propios:
        return vars(propios[0]) if len(propios) == 1 else None
    cache = getattr(p, "_necesidades_npc", None)
    mapas = cache.get("mapas", {}) if isinstance(cache, dict) else {}
    guardados = [r for filas in mapas.values() if isinstance(filas, list)
                 for r in filas if isinstance(r, dict) and isinstance(r.get("cuerpo"), dict)
                 and _coincide(r["cuerpo"], ident)] if isinstance(mapas, dict) else []
    if guardados:
        return dict(guardados[0], **guardados[0]["cuerpo"]) if len(guardados) == 1 else None
    fisico = persona.get("fisico", {})
    return dict(fisico if isinstance(fisico, dict) else {}, salud=persona.get("salud"))


def disponible_personal(p, persona):
    c = persona.get("cuerpo", {})
    if (not c.get("id") or c.get("id") == C.cuerpo(p)["id"] or not C.adulto(p, c)
            or any(persona.get(k) or c.get(k) for k in ("muerto", "desaparecido", "pendiente"))):
        return False
    datos = _fuente_personal(p, persona)
    if datos is None or any(datos.get(k) for k in ("muerto", "desaparecido")):
        return False
    salud = datos.get("salud")
    return salud is None or PP.numero(salud) and salud > 0


def pareja_disponible(p, ident):
    """Un cuerpo conocido muerto, desaparecido o ya jugador no es otro heredero."""
    e = getattr(p.j, "ciclo_vida", {}) or {}
    r = e.get("sociales", {}).get("social:" + str(ident))
    return r is None or disponible_personal(p, r)


def candidato(p, relevo):
    if relevo.startswith("f:"):
        x = p.sis.familia_prota.miembro(relevo[2:])
        if x and x.get("familia_id"):
            return C.estado(p)["familia"].get(x["familia_id"])
    return C.social(p, relevo[2:]) if relevo.startswith("p:") else None


def cambio(p):
    # Ningún pico anterior se registra durante el escalado nativo de la herencia.
    return PP.carga(p.j)


def personales_familia(p, persona, base=None):
    """Materializa la salud, el ánimo y las necesidades propios del cuerpo conocido."""
    base = Jugador() if base is None else base
    fisico = persona.get("fisico")
    fisico = fisico if isinstance(fisico, dict) else {}
    datos = _fuente_personal(p, persona)
    if datos is None:
        return None

    def limitado(valor, defecto):
        return min(100., max(0., float(valor if PP.numero(valor) else defecto)))

    valores = {"animo": limitado(persona.get("bienestar"), base.animo)}
    for k in N.CAMPOS:
        valores[k] = limitado(datos.get(k, fisico.get(k)), getattr(base, k))
    valores["salud"] = limitado(datos.get("salud", persona.get("salud")), base.salud)
    lesion = datos.get("lesion_npc", fisico.get("lesion_npc", {}))
    valores["lesion"] = {}
    if (isinstance(lesion, dict) and VC.lesion(lesion.get("id"))
            and PP.numero(lesion.get("hasta")) and lesion["hasta"] > p.dia * 1440 + p.reloj):
        valores["lesion"] = {k: lesion[k] for k in ("id", "hasta")}
    persona["fisico"] = dict(fisico, **{k: valores[k] for k in N.CAMPOS},
                            lesion_npc=copy.deepcopy(valores["lesion"]))
    persona["salud"] = valores["salud"]
    return valores


def mente_personal(cuerpo):
    """Solo la carga mental conocida del heredero, nunca la del fallecido."""
    estado = cuerpo.get("estres_social", {})
    if not isinstance(estado, dict):
        return {}
    valores = {}
    if PP.numero(estado.get("estres")):
        valores["estres"] = min(100., max(0., float(estado["estres"])))
    if estado.get("actitud_delito") in ("rechaza", "indiferente", "disfruta"):
        valores["actitud_delito"] = estado["actitud_delito"]
    return valores


def cambiar(p, edad, persona=None):
    e = C.estado(p)
    viejo = e["jugador"]
    viejo["muerto"] = True
    for grupo in ("familia", "sociales", "personal_cuidados", "residentes"):
        for r in e.get(grupo, {}).values():
            if isinstance(r, dict) and r.get("cuerpo", {}).get("id") == viejo["id"]:
                r.update(cuerpo=viejo, muerto=True, jugador=False)
    anterior = {"cuerpo": copy.deepcopy(viejo),
                "infancia_datos": copy.deepcopy(p.j.infancia.datos)}
    nuevo = persona["cuerpo"] if persona is not None else C.nuevo_cuerpo(p, edad=edad)
    e["jugador"] = nuevo
    e.pop("muerte_pendiente", None)
    if persona is not None:
        persona["jugador"] = True
        retirar_contraparte(p, nuevo["id"])
    p.j.infancia.datos = {}
    # Una referencia retenida de la vida anterior ya no modifica los mapas actuales.
    for nombre in PP.MAPAS:
        setattr(p.j, nombre, copy.deepcopy(getattr(p.j, nombre)))
    return anterior


def retirar_contraparte(p, ident):
    """El personaje adoptado deja de ocupar un segundo cuerpo físico."""
    def coincide(q):
        c = getattr(q, "ciclo_vida", {})
        ficha = getattr(q, "ficha", {})
        social = getattr(q, "_vida_social_id", None)
        if not social and isinstance(ficha, dict):
            social = ficha.get("contacto_id")
        return (isinstance(c, dict) and c.get("id") == ident
                or social is not None and "social:" + str(social) == ident)

    retirar_guardados(p, ident)
    retirados = [q for q in p.personas if coincide(q)]
    p.personas[:] = [q for q in p.personas if q not in retirados]
    for v in p.vehiculos:
        pasajeros = getattr(v, "pasajeros", None)
        if isinstance(pasajeros, list):
            retirados += [q for q in pasajeros if coincide(q)]
            pasajeros[:] = [q for q in pasajeros if not coincide(q)]
    familia = getattr(p, "_familia_actores", {})
    for q in retirados:
        familia.pop(q, None)
    if p.objetivo in retirados:
        p.objetivo = None


def retirar_guardados(p, ident):
    """Las ciudades aún sin cargar tampoco conservan un doble del heredero."""
    cache = getattr(p, "_necesidades_npc", None)
    mapas = cache.get("mapas", {}) if isinstance(cache, dict) else {}
    if not isinstance(mapas, dict):
        return

    def coincide(r):
        cuerpo = r.get("cuerpo", {}) if isinstance(r, dict) else {}
        if not isinstance(cuerpo, dict):
            return False
        c = cuerpo.get("ciclo_vida", {})
        social = cuerpo.get("_vida_social_id")
        return (isinstance(c, dict) and c.get("id") == ident
                or social is not None and "social:" + str(social) == ident)

    for filas in mapas.values():
        if isinstance(filas, list):
            filas[:] = [r for r in filas if not coincide(r)]
