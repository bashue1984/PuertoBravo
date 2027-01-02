"""Visitas voluntarias desde el Cielo, independientes de los vínculos hostiles."""
import math
import random

from . import aprender_estrella as AE, armonia_espiritus as A, crisis_cotidianas as CC, espiritu_estado as E
from . import estado_infancia, estres_personas as EP, magia, necesidades_npc as N, posesion_estado as PE
from . import discernimiento, justicia_npc, ultratumba as U
from .i18n import tr

AZAR = random.Random()


def disponible(p):
    # No exige combate, influencias hostiles ni una visita anterior al más allá.
    return (E.local(p) and p.cfg["epoca_magia"] and not p.transicion and p.j.salud > 0
            and not estado_infancia.en_curso(p) and not PE.activa(p) and not p.jus_preso()
            and not p.interior and not p.j.veh and not getattr(p, "_combate_interior", None)
            and p.mundo.tipo in ("ciudad", "pueblo") and p.mundo.transitable(*p.pos()))


def preparar(p):
    if not disponible(p):
        return
    e = U.estado(p)
    if e.get("mensajeros"):
        return
    for k, nombre, zona in (("luz", "Luz", "cristiana"), ("elio", "Elio", "budista")):
        if len(e["almas"]) < U.capacidad(e):
            e["almas"].setdefault("cielo:" + k, dict(nombre=nombre, reino="cielo", zona=zona,
                paso=2, rebelde=False, prefiere_paz=k == "luz"))
    e["mensajeros"] = True


def visita(p):
    e = U.consultar(p)
    a = e.get("almas", {}).get(e.get("visita_celeste"))
    if a and a.get("reino") == "visita_celeste":
        return a


def opciones(p):
    if visita(p) or not disponible(p):
        return []
    return [(k, a) for k, a in U.consultar(p).get("almas", {}).items()
            if a.get("reino") == "cielo" and not a.get("entregada") and not a.get("enemiga")
            and not a.get("cuerpo") and not a.get("enlace") and a.get("decision") != "volver"]


def _no_ahora(a):
    return (tr("{n} prefiere no comunicarse ahora con otro nivel de conciencia. Madre/Padre Dios, el Poder Soberano de la Luz, recibe al espíritu con un abrazo.").format(n=a["nombre"])
            + " " + tr("«Eres un ser de luz pura. Has dejado atrás el pecado. Puedes ir y venir cuando quieras»."))


def invitar(p, k, a):
    if dict(opciones(p)).get(k) is not a or not a:
        return ""
    e = U.consultar(p)
    # El silencio se respeta durante una hora vivida, también si se repite la fecha.
    if k in e.get("descanso_cielo", {}):
        return _no_ahora(a)
    if AZAR.random() < (.45 if a.get("prefiere_paz") or a.get("decision") == "quedarse" else .15):
        e.setdefault("descanso_cielo", {})[k] = 60.
        return _no_ahora(a)
    e["visita_celeste"] = k
    a.update(reino="visita_celeste", espera_visita=60.)
    grado = magia.dominio(p, magia.INVOCAR)
    avance = magia.anotar(p, magia.INVOCAR, magia.Lance(grado, False), uso_real=True)
    return (tr("{n} ha bajado del Cielo. «Madre/Padre Dios nos espera para darnos un abrazo».").format(n=a["nombre"])
            + " " + avance)


def _despedir(p, a, encarnar=False):
    e = U.consultar(p)
    e.pop("visita_celeste", None)
    a.pop("espera_visita", None)
    if encarnar:
        a.update(reino="espera", decision="volver")
        e["retornos"] = True
        return tr("{n} elige encarnarse. Volverá como adulto en la próxima calle segura.").format(n=a["nombre"])
    a["reino"] = "cielo"
    return tr("{n} se despide y regresa al Cielo.").format(n=a["nombre"])


def _vecinos(p):
    return sorted((q for q in p.personas if q.activo and not q.hostil and not q.muerto
                   and AE.decision(p, q) not in ("practica", "ninguna")
                   and not N.oculto(p, q) and CC._disponible(p, q) and CC._aqui(p, q)
                   and q.dist(*p.pos()) <= 20 and not CC.en_silencio(p, q)),
                  key=lambda q: q.dist(*p.pos()))


def _rezar(p, a):
    for k, alma in A.atacantes(p):
        if A.armonizar(p, k):
            return tr("{n} reza las oraciones de la Estrella. Cesa la influencia de {alma}.").format(
                n=a["nombre"], alma=alma["nombre"])
    if U.consultar(p).get("influencia"):
        U.resistir(p)
    else:
        for q in _vecinos(p):
            if CC.tipo(p, q) and CC.resolver(p, q, "estrella"):
                return tr("{n} reza las oraciones de la Estrella junto a {persona} y le ayuda a recuperar la calma.").format(
                    n=a["nombre"], persona=q.nombre)
        EP.aliviar_actividad(p, EP.preparar_alivio(p))
    return tr("{n} reza las oraciones de la Estrella contigo. Recuperas la calma.").format(n=a["nombre"])


def _noticias(p, a):
    otras = [b for b in U.consultar(p)["almas"].values() if b["reino"] == "cielo" and b.get("reformada")]
    if otras and not a.get("noticia_reciente"):
        a["noticia_reciente"] = True
        mensaje = tr("{n}: «Hemos dado la bienvenida a {alma}. Ya tiene compañía».").format(
            n=a["nombre"], alma=otras[-1]["nombre"])
    else:
        a["noticia_reciente"] = False
        mensaje = tr("{n}: «En la cúspide se encuentran la luz y la oscuridad. Madre/Padre Dios nos espera para darnos un abrazo».").format(n=a["nombre"])
    respuesta = discernimiento.testimonio(p, justicia_npc.linea_visible)
    return mensaje + " " + respuesta if respuesta else mensaje


def _consejo(p, a):
    if A.atacantes(p) or U.consultar(p).get("influencia"):
        return tr("{n}: «Si una presencia te hace daño, puedes rezar las oraciones de la Estrella sin esperar a que se vaya».").format(n=a["nombre"])
    return tr("{n}: «Cuando alguien sufra, pregunta qué necesita. A veces basta con escuchar».").format(n=a["nombre"])


def _elegir(p, a):
    acciones = ["quedarse", "volver", "noticias", "consejo", "ayuda", "rezar"]
    if not a.get("prefiere_paz") and a.get("decision") != "quedarse":
        acciones.append("encarnar")
    return AZAR.choice(acciones)


def hablar(p, a, accion):
    if not E.local(p) or not a or visita(p) is not a:
        return ""
    if accion == "volver":
        return _despedir(p, a)
    if not disponible(p):
        return ""
    if accion == "decidir":
        accion = _elegir(p, a)
        if accion in ("volver", "encarnar"):
            return _despedir(p, a, accion == "encarnar")
        if accion == "ayuda":
            vecinos = _vecinos(p)
            if any(CC.tipo(p, q) for q in vecinos):
                return _rezar(p, a)
            if vecinos:
                q = vecinos[0]
                EP.aliviar_actividad(p, EP.preparar_alivio(p, q))
                return tr("{n} comparte noticias del Cielo con {persona}. «Madre/Padre Dios nos espera para darnos un abrazo».").format(
                    n=a["nombre"], persona=q.nombre)
            return _noticias(p, a)
        if accion == "quedarse":
            return tr("{n} decide quedarse un poco más en el mundo mortal.").format(n=a["nombre"])
    if accion == "noticias":
        return _noticias(p, a)
    if accion == "consejo":
        return _consejo(p, a)
    if accion == "rezar":
        return _rezar(p, a)
    return ""


def tiempo(p, minutos):
    e = U.consultar(p)
    if not e or minutos <= 0 or not math.isfinite(minutos) or not E.local(p):
        return
    descanso = e.get("descanso_cielo")
    if descanso:
        for k in tuple(descanso):
            descanso[k] -= minutos
            if descanso[k] <= 0:
                del descanso[k]
    a = visita(p)
    if not a or not disponible(p):
        return
    a["espera_visita"] -= minutos
    if a["espera_visita"] <= 0:
        a["espera_visita"] = 60.
        mensaje = hablar(p, a, "decidir")
        if mensaje:
            p.decir(mensaje, prioridad="secundario")
