"""Frontera personal del testamento antiguo, sin alterar el mundo heredado."""
import copy

from . import ciclo_vida as C, progreso_protegido as PP, necesidades_npc as N


def pareja_disponible(p, ident):
    """Un cuerpo conocido muerto, desaparecido o ya jugador no es otro heredero."""
    e = getattr(p.j, "ciclo_vida", {}) or {}
    r = e.get("sociales", {}).get("social:" + str(ident))
    if r is None:
        return True
    c = r.get("cuerpo", {}) if isinstance(r, dict) else {}
    return (bool(c.get("id")) and c.get("id") != e.get("jugador", {}).get("id")
            and not any(r.get(k) or c.get(k) for k in ("muerto", "desaparecido", "pendiente")))


def candidato(p, relevo):
    return C.social(p, relevo[2:]) if relevo.startswith("p:") else None


def cambio(p):
    # Ningún pico anterior se registra durante el escalado nativo de la herencia.
    return PP.carga(p.j)


def personales_familia(p, persona, base):
    """Materializa el ánimo y las necesidades propios, sin usar los del fallecido."""
    fisico = persona.get("fisico")
    fisico = fisico if isinstance(fisico, dict) else {}
    ident = persona["cuerpo"]["id"]
    actores = [q for q in N.actores(p) if getattr(q, "ciclo_vida", {}).get("id") == ident]
    actor = actores[0] if len(actores) == 1 else None

    def limitado(valor, defecto):
        return min(100., max(0., float(valor if PP.numero(valor) else defecto)))

    valores = {"animo": limitado(persona.get("bienestar"), base.animo)}
    for k in N.CAMPOS:
        valor = getattr(actor, k, fisico.get(k)) if actor is not None else fisico.get(k)
        valores[k] = limitado(valor, getattr(base, k))
    valores["salud"] = limitado(getattr(actor, "salud", persona.get("salud")), base.salud)
    persona["fisico"] = dict(fisico, **{k: valores[k] for k in N.CAMPOS})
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
