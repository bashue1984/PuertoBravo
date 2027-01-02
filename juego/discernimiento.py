"""Aprendizaje voluntario. Las decisiones dependen de la conducta de cada personaje."""
import random

from . import ciclo_vida as C, comunidades_datos, espiritu_estado, estado_infancia
from . import karma_vidas, necesidades_npc as N, nucleo_estado as NE, posesion_estado
from . import identidad_ensenanza
from .i18n import tr
from .menus import Opcion


AZAR = random.Random()
_RONDAS = ("inquisicion", "psiquiatria")
_DOCTRINAS = comunidades_datos.CULTOS.union(("humanista",), _RONDAS)
_APERTURA = {"pacifista": .88, "defensa": .68, "moderada": .44, "extrema": .09}


def _vida(q):
    return (q if isinstance(q, dict) else getattr(q, "ciclo_vida", None)) or {}


def _valida(c):
    return not any(c.get(k) for k in ("muerto", "desaparecido", "pendiente", "agonia"))


def doctrina(q):
    c = _vida(q)
    if not c.get("camino_estrella"):
        return c.get("faccion_ronda") or c.get("ensenanza_local") or getattr(q, "ronda_cabildo", "")


def adepto(p, q):
    return q is not None and q is not p.j and NE.local(p) and doctrina(q) in _DOCTRINAS and _valida(_vida(q))


def postura(q):
    valor = getattr(q, "postura_ronda", None) or _vida(q).get("postura_doctrina")
    return valor if valor in _APERTURA else "moderada"


def iniciativa():
    """La postura es personal y no la dicta quien enseña."""
    return AZAR.choice(tuple(_APERTURA))


def _puede_ensenar(p, guia, ident):
    return (N.humano(guia) and adepto(p, guia) and C.adulto(p, guia)
            and ident == doctrina(guia) and not posesion_estado.controlado(p, guia))


def transmitir(p, q, doctrina, postura="moderada", *, guia=None):
    """El oyente ya aceptó. Una nueva etiqueta no otorga alivio, karma ni tratamiento."""
    if (doctrina not in _DOCTRINAS or q is p.j or not NE.local(p) or not N.humano(q)
            or not (p.j.comunidad.nucleo or {}).get("predicacion_rondas", True)
            or posesion_estado.controlado(p, q) or NE.miembro(p, q) or not C.adulto(p, q)):
        return False
    c = C.cuerpo(p, q)
    if (not _valida(c) or c.get("camino_estrella") or c.get("oracion_estrella")
            or c.get("faccion_ronda") or c.get("ensenanza_local") or getattr(q, "ronda_cabildo", None)):
        return False
    if guia is not None:
        if guia is q or not _puede_ensenar(p, guia, doctrina):
            return False
        docente = C.cuerpo(p, guia)
        if docente["id"] == c["id"]:
            return False
        identidad_ensenanza.recordar(p, guia, docente)
        c["guia_doctrina"] = docente["id"]
        docente["transmitio_doctrina"] = True
        docente.setdefault("postura_doctrina", getattr(guia, "postura_ronda", "moderada"))
    identidad_ensenanza.recordar(p, q, c)
    c["origen_doctrina"] = doctrina
    c["faccion_ronda" if doctrina in _RONDAS else "ensenanza_local"] = doctrina
    c["postura_doctrina"] = postura if postura in _APERTURA else "moderada"
    return True


def alinear(p, q):
    """La afiliación termina, pero no cambia su historial ni se borran las consecuencias."""
    if not adepto(p, q):
        return False
    c = C.cuerpo(p, q)
    if c.get("oracion_estrella") in ("practica", "ninguna") and not NE.miembro(p, q):
        return False
    if not NE.miembro(p, c):
        identidad_ensenanza.recordar(p, q, c)
    c.pop("faccion_ronda", None)
    c.pop("ensenanza_local", None)
    c.update(camino_estrella=True, oracion_estrella="aprendida", postura_doctrina="pacifista")
    if hasattr(q, "postura_ronda"):
        q.postura_ronda = "pacifista"
        q.ronda_respuesta = True
        q.ronda_aviso = q.ronda_defensa = None
    m = NE.ficha(p, c)
    if m:
        m["oracion_estrella"] = "aprendida"
    return True


def escuchar(p, q, testimonio=False):
    if not adepto(p, q):
        return False
    c = _vida(q)
    if c.get("oracion_estrella") in ("practica", "ninguna"):
        return False
    probabilidad = _APERTURA[postura(q)] + (.10 if testimonio else 0.)
    return AZAR.random() < probabilidad and alinear(p, q)


def _elegir(c):
    """Ante la orden de negar auxilio a un disidente, puede cuestionarla y socorrerlo."""
    deuda = int(N._num(c.get("obediencia")))
    # Las órdenes aceptadas sin cuestionar pesan en decisiones futuras. Hay salida incluso entonces.
    ayuda = (c.get("camino_estrella") or c.get("oracion_estrella") == "aprendida"
             or AZAR.random() < max(.03, _APERTURA[postura(c)] - .06 * deuda))
    c["obediencia"] = max(0, deuda - 1) if ayuda else min(10, deuda + 1)
    c["ultima_eleccion"] = "ayudar" if ayuda else "negar"
    return ayuda


def seguir(p, c, dias):
    """No se juzga al jugador por su afiliación. Sus actos ya se registran al realizarlos."""
    if (not c.get("id") or not (c.get("faccion_ronda") or c.get("ensenanza_local") or c.get("camino_estrella")
                                 or c.get("oracion_estrella") == "aprendida" and not NE.miembro(p, c))
            or not _valida(c) or not (p.j.comunidad.nucleo or {}).get("predicacion_rondas", True)
            or not NE.local(p) or c is p.j.ciclo_vida.get("jugador") or c.get("edad_dias", 0) < 18 * C.ANIO):
        return False
    karma_vidas.decisiones_anuales(p, c, dias, lambda: _elegir(c))
    return True


def testimonio(p, linea_visible):
    """Solo un testigo presente oye la noticia del Cielo y puede cambiar de rumbo."""
    if (not NE.local(p) or not espiritu_estado.puede_actuar(p) or p.transicion or p.interior
            or estado_infancia.en_curso(p) or posesion_estado.activa(p) or p.j.veh
            or not (p.j.comunidad.nucleo or {}).get("predicacion_rondas", True)):
        return ""
    presentes = [q for q in p.personas if q.tipo == "civil" and q.activo and N.humano(q) and not q.hostil
                 and adepto(p, q) and not N.oculto(p, q) and q.dist(*p.pos()) <= 20
                 and _vida(q).get("oracion_estrella") not in ("practica", "ninguna")
                 and not any(getattr(q, k, None) for k in ("veh", "rehen", "inconsciente", "ko", "dormido", "t_gas"))
                 and getattr(q, "mapa", None) in (None, p.mundo.id) and linea_visible(p, q, p.j)]
    if presentes:
        q = min(presentes, key=lambda a: a.dist(*p.pos()))
        if escuchar(p, q, testimonio=True):
            return tr("{n} escucha cómo es el Cielo. «Las oraciones de la Estrella no exigen nada. Elijo el camino de Madre/Padre Dios».").format(n=q.nombre)
    return ""


def opciones(p, q, obtener_menu, disponible):
    """Permite seguir la evolución de una persona sin volver a ofrecer la lección."""
    c = _vida(q)
    if not q or not (c.get("camino_estrella") or adepto(p, q)):
        return []

    def contar():
        menu = obtener_menu()
        if (not p.app.pila or p.app.pila[-1] is not menu or not disponible()
                or not _valida(c) or _vida(q) is not c or not NE.local(p)):
            return
        if c.get("camino_estrella"):
            historia = tr("He dejado la doctrina del grupo. Elijo las oraciones de la Estrella y el camino de Madre/Padre Dios.")
        elif postura(q) == "extrema":
            historia = tr("Para mí, obedecer al grupo está por encima de todo.")
        else:
            historia = tr("Creo de corazón en lo que enseño. No quiero imponerlo a nadie.")
        if c.get("ultima_eleccion") == "negar":
            historia += " " + tr("Me ordenaron negar ayuda a quien discrepaba y obedecí.")
        elif c.get("ultima_eleccion") == "ayudar":
            historia += " " + tr("Ayudé a alguien que pensaba de otra manera.")
        p.decir(historia, True)

    return [Opcion(tr("Escuchar su camino"), contar,
                   ayuda=tr("Escucha qué cree y cómo respondió cuando alguien necesitó ayuda."))]
