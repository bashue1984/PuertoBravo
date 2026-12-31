"""Alcance local sobre Q y un arma cuerpo a cuerpo real que se lanza y recupera."""
import copy
import math
import random

from .entidades import Persona, Vehiculo, Objeto
from .i18n import tr
from .trucos_ajustes import AJ
from . import posesion_estado as PE
from . import pacifismo, nucleo_combate


def local(p):
    return (not p.en_servidor and not p.online_activo() and not p.es_anfitrion()
            and getattr(p.app, "enlace", None) is None)


def activo(p, ident):
    return local(p) and p.truco(ident)


def altura_libre(p, *, jugador=False, alcance=None):
    """El alcance de un efecto se captura al crearlo, sin concedérselo a PNJ."""
    return bool(local(p) and jugador and
                (activo(p, "alcance_mapa") if alcance is None else alcance is True))


def distancia_area(p, origen, destino, *, jugador=False, alcance=None):
    if altura_libre(p, jugador=jugador, alcance=alcance):
        return math.hypot(origen[0] - destino[0], origen[1] - destino[1])
    return math.dist(origen, destino)


def alcance_impacto(p, jugador=False):
    contexto = getattr(p, "_tr_area_contexto", None)
    capturado = (contexto.get("alcance", False) if contexto.get("jugador") else False) if contexto is not None else None
    return altura_libre(p, jugador=jugador, alcance=capturado)


def con_area(p, jugador, alcance, funcion, *args, **kwargs):
    anterior = getattr(p, "_tr_area_contexto", None)
    p._tr_area_contexto = {"jugador": bool(jugador),
                           "alcance": altura_libre(p, jugador=jugador, alcance=alcance)}
    try:
        return funcion(*args, **kwargs)
    finally:
        if anterior is None:
            p.__dict__.pop("_tr_area_contexto", None)
        else:
            p._tr_area_contexto = anterior


def area_vehiculo(p, v):
    from . import riesgos_persistentes as R
    jugador = (R.jugador(v._world_fire_owner) if hasattr(v, "_world_fire_owner")
               else getattr(v, "_rn_causa_jugador", None) is True)
    return jugador, getattr(v, "_tr_alcance_area", False) is True


def autor_vehiculo(p, v):
    """El origen del incendio prevalece sobre un golpe anterior, incluso si ya no está su autor."""
    from . import riesgos_persistentes as R
    fuente = getattr(v, "_world_fire_owner", getattr(v, "_rn_autor", None))
    return fuente if isinstance(fuente, Persona) else R.autor(p, fuente) if not R.jugador(fuente) else None


def con_vehiculo(p, v, funcion, *args):
    # El contacto del jugador es una activación real sin golpe fatal previo.
    if not hasattr(v, "_tr_alcance_area") and getattr(p, "_tr_contacto_explosion", None) is not None:
        v._rn_causa_jugador = True
        v._tr_alcance_area = alcance_impacto(p, True)
    anterior = getattr(p, "_tr_area_vehiculo", None)
    p._tr_area_vehiculo = v
    try:
        return con_area(p, *area_vehiculo(p, v), funcion, *args)
    finally:
        if anterior is None:
            p.__dict__.pop("_tr_area_vehiculo", None)
        else:
            p._tr_area_vehiculo = anterior


def posicion(p, o=None):
    cuerpo = PE.actor(p)
    if cuerpo is not None and (o is None or o is p.j):
        return posicion(p, cuerpo)
    if o is None or o is p.j or o is p.j.veh:
        x, y = p.pos()
        v = p.j.veh
        interior = getattr(p, "_combate_interior", None)
        alt = p.vuelo_alt() if v else float((getattr(p, "caida", None) or {}).get("alt", 0.0))
        if not v:
            from . import movilidad_personal, agua_libre
            alt = max(alt, movilidad_personal.altura(p))
            if p.nadando and p.buceando and not movilidad_personal.activo(p):
                alt = -agua_libre.profundidad_jugador(p)
        else:
            from . import agua_libre
            if agua_libre.en_agua(p, v):
                alt = -agua_libre.profundidad(v)
        if interior and interior._contexto is not None:
            alt = 0.0
        return x, y, alt
    if isinstance(o, Persona):
        v = next((v for v in p.vehiculos if not v.muerto and o in getattr(v, "pasajeros", ())), None)
        if v is not None:
            return posicion(p, v)
    alto = float(getattr(o, "alt", 0) or 0)
    if getattr(o, "volando", False):
        from .calle import aj
        alto = max(alto, aj("helicoptero_altura"))
    return float(o.x), float(o.y), alto


def distancia(p, o):
    return math.dist(posicion(p), posicion(p, o))


def valido(p, o):
    if not isinstance(o, (Persona, Vehiculo)) or o.muerto or getattr(o, "mapa", p.mundo.id) != p.mundo.id:
        return False
    if isinstance(o, Vehiculo):
        return o is not p.j.veh and o in p.vehiculos
    from . import necesidades_npc
    if necesidades_npc.oculto(p, o):
        return False
    return o in p.personas or any(not v.muerto and o in getattr(v, "pasajeros", ()) for v in p.vehiculos)


def fijado(p, o=None):
    o = p.objetivo if o is None else o
    return activo(p, "alcance_mapa") and valido(p, o)


def _lista(p):
    return p.tru().setdefault("arrojadas", [])


def pendiente(p, ident=None):
    ident = p.j.arma if ident is None else ident
    return ident not in p.j.armas and any(f.get("arma") == ident for f in getattr(p.j, "trucos", {}).get("arrojadas", []))


def guardar(p):
    # La ficha es la fuente única de propiedad, incluso antes de tocar el suelo.
    # Nunca se guardan referencias a actores ni a canales de sonido.
    for o in p.objetos:
        token = getattr(o, "_tr_arrojada", None)
        if token:
            for f in getattr(p.j, "trucos", {}).get("arrojadas", []):
                if f.get("id") == token and f.get("mapa") == p.mundo.id and f.get("estado") == "suelo":
                    f.update(x=o.x, y=o.y)


def lanzar(p, a):
    if not activo(p, "armas_arrojadizas") or a.get("tipo") != "cuerpo" or a["id"] == "punos":
        return False
    ident = a["id"]
    if ident not in p.j.armas:
        return True
    origen = posicion(p)
    objetivo = p.objetivo
    alcance = AJ("lanzamiento_metros")
    if not valido(p, objetivo) or (not fijado(p, objetivo) and distancia(p, objetivo) > alcance):
        objetivo = None
    if objetivo is not None:
        destino = posicion(p, objetivo)
    else:
        rad = math.radians(p.j.veh.rumbo if p.j.veh else p.j.rumbo)
        destino = (origen[0] + math.sin(rad) * alcance, origen[1] + math.cos(rad) * alcance, 0.0)
    d = math.dist(origen, destino)
    prob = a.get("precision", 1.0) * (0.75 if p.j.veh else 1.0)
    if p.cfg["dificultad"] == "facil":
        prob = min(1.0, prob + .12)
    prob = max(.05, min(1.0, prob + .012 * p.nivel("punteria") + p.mod_punteria() + p.vc_punteria()))
    if getattr(p, "cubierto", None):
        prob *= .85
    token = int(p.tru().get("arrojada_n", 0)) + 1
    p.tru()["arrojada_n"] = token
    from . import defensa_propia
    defensa = defensa_propia.iniciar(p, objetivo)
    ficha = dict(defensa_uso=defensa, id=token, mapa=p.mundo.id, arma=ident, datos=copy.deepcopy(p.j.armas.pop(ident)),
                 estado="vuelo", x=origen[0], y=origen[1], z=origen[2], destino=list(destino),
                 quedan=max(.05, d / max(1.0, AJ("lanzamiento_velocidad"))), dano=a["dano"] * p.vp_fuerza(),
                 precision=prob, sonido=a.get("sonido_acierto", a["sonido"]))
    _lista(p).append(ficha)
    p._tr_arrojados_objetivos = getattr(p, "_tr_arrojados_objetivos", {})
    p._tr_arrojados_objetivos[token] = objetivo
    p.j.t_ataque = a["cadencia"]
    p.son("golpe_aire", vol=.6)
    p.decir(tr("Lanzas {arma}. Puedes recuperarla cuando caiga.").format(arma=a["nombre"]))
    return True


def _objeto(p, f):
    if any(getattr(o, "_tr_arrojada", None) == f["id"] for o in p.objetos):
        return
    a = p.armas_d.get(f["arma"])
    if a is None:
        return
    o = Objeto("arma", a["nombre"], f["x"], f["y"])
    o.arma, o.valor, o.tag = f["arma"], 0, "tr_arma_arrojada"
    o._tr_arrojada = f["id"]
    o.alt = f.get("z", 0.0)
    p.objetos.append(o)


def paso(p, dt):
    if not local(p):
        return
    lista = getattr(p.j, "trucos", {}).get("arrojadas", [])
    for f in list(lista):
        if f.get("mapa") != p.mundo.id:
            continue
        if f.get("estado") == "vuelo" and dt > 0:
            queda = max(0.0, float(f["quedan"]))
            fraccion = min(1.0, dt / queda) if queda else 1.0
            f["x"], f["y"], f["z"] = [actual + (meta - actual) * fraccion
                for actual, meta in zip((f["x"], f["y"], f["z"]), f["destino"])]
            f["quedan"] = max(0.0, queda - dt)
            if f["quedan"] > 0:
                continue
            # La transición precede al daño: una muerte, cambio de mapa o
            # guardado desde un callback no repite el impacto ni crea otra arma.
            f["estado"] = "suelo"
            o = getattr(p, "_tr_arrojados_objetivos", {}).pop(f["id"], None)
            # Si se activó durante el vuelo, el arma cae y se puede recuperar sin hacer daño.
            if (not pacifismo.activo(p) and valido(p, o) and not nucleo_combate.blanco_protegido(p, o) and math.dist(posicion(p, o), f["destino"]) <= 2.5
                    and random.random() <= f["precision"]):
                p.son(f["sonido"], xy=(f["x"], f["y"]), ref=6)
                if isinstance(o, Vehiculo):
                    p.danar_vehiculo(o, f["dano"] * .55, arma_jugador=True)
                else:
                    p.ganar_xp("punteria", 4)
                    p.danar_persona(o, f["dano"])
        if f.get("mapa") == p.mundo.id and f.get("estado") == "suelo":
            _objeto(p, f)


def recoger(p, o):
    token = getattr(o, "_tr_arrojada", None)
    if token is None:
        return False
    if not local(p):
        return True
    f = next((f for f in getattr(p.j, "trucos", {}).get("arrojadas", [])
              if f.get("id") == token and f.get("mapa") == p.mundo.id and f.get("estado") == "suelo"), None)
    if f is None:
        if o in p.objetos:
            p.objetos.remove(o)
        return True                                             # objeto viejo: nunca crea otra copia
    if f["arma"] in p.j.armas:
        return True                                             # conservas ambas fichas; no se pisa un arma comprada después
    p.j.armas[f["arma"]] = copy.deepcopy(f["datos"])
    _lista(p).remove(f)
    if o.canal:
        o.canal.parar()
    if o in p.objetos:
        p.objetos.remove(o)
    o.recogido = True
    p.son("recoger", cat="interfaz")
    p.decir(tr("Recuperas {arma}.").format(arma=p.armas_d[f["arma"]]["nombre"]))
    return True


def explosion(p, e):
    """Proyectiles locales: radio horizontal o esfera según su modo capturado."""
    if "tr_alcance" not in e or e.get("jugador", True) is not True:
        return False
    if pacifismo.explosivo(p, e):
        return True
    if not local(p):
        return bool(e.get("tr_alcance"))
    return con_area(p, True, e["tr_alcance"], _explosion, p, e)


def _explosion(p, e):
    e = p.truco_explosion(e)
    o = e.get("sigue")
    punto = posicion(p, o) if valido(p, o) else (e["x"], e["y"], e.get("z", 0))
    x, y, z = punto
    r = max(.1, float(e["radio"]))
    efecto = p.armas_d.get(e.get("arma"), {}).get("sonido_explosion", "explosion")
    canal = p.son(efecto, xy=(x, y), ref=30, maxd=400)
    canal.alto = z
    from . import defensa_propia
    if not defensa_propia.uso(p, e):
        p.delito(3, tr("uso de explosivos"), siempre=p.mundo.policia and random.random() < .5)
    if z < r or altura_libre(p, jugador=True, alcance=e["tr_alcance"]):
        # El catálogo de armas también se importa antes de cargar el mundo.
        from . import impactos_urbanos, trucos_mundo
        if e["dano"] > 0:
            impactos_urbanos.explosion(p, x, y, radio=r, potencia=e["dano"])
        trucos_mundo.explosion(p, x, y)
    for q in list(p.personas):
        if q.muerto or p._va_contigo(q) or (q.tipo in ("aliado", "perro") and not p.cfg["fuego_amigo"]):
            continue
        d = distancia_area(p, posicion(p, q), punto, jugador=True, alcance=e["tr_alcance"])
        if d < r and e["dano"] > 0:
            p.danar_persona(q, e["dano"] * (1 - .6 * d / r), crecimiento_aplicado=e.get("crecimiento_aplicado", False))
        elif q.tipo == "civil" and d < 50:
            p.asustar(q, 12)
    for v in list(p.vehiculos):
        if v.muerto:
            continue
        d = distancia_area(p, posicion(p, v), punto, jugador=True, alcance=e["tr_alcance"])
        if d < r + 2:
            impacto = p.armas_d.get(e.get("arma"), {}).get("contra_fs", e["dano"] * 1.3)
            p.danar_vehiculo(v, impacto * (1 - .5 * d / (r + 2)), arma_jugador=True, crecimiento_aplicado=e.get("crecimiento_aplicado", False))
    d = distancia_area(p, posicion(p), punto, jugador=True, alcance=e["tr_alcance"])
    if d < r and e["dano"] > 0 and not p.j.veh:
        p.danar_jugador(e["dano"] * .5 * (1 - d / r), (x, y))
    return True


def llama(p, a):
    """La munición/sonido ya los gestionó _llama; aquí solo el blanco exacto."""
    if pacifismo.activo(p):
        return True
    if not activo(p, "alcance_mapa"):
        return False
    o = p.objetivo
    if not valido(p, o):
        p._ruido_disparo(*p.pos(), defensa=False)
        p.decir(tr("Las llamas no alcanzan a nadie."))
        return True
    from . import defensa_propia
    p._ruido_disparo(*p.pos(), defensa=defensa_propia.iniciar(p, o))
    punto = posicion(p, o)
    for q in list(p.personas):
        if not q.muerto and q.tipo not in ("aliado", "perro") and distancia_area(p, posicion(p, q), punto, jugador=True) < 2.5:
            p.danar_persona(q, AJ("llama_dano"))
    for v in list(p.vehiculos):
        if v is not p.j.veh and not v.muerto and distancia_area(p, posicion(p, v), punto, jugador=True) < 3:
            p.danar_vehiculo(v, AJ("llama_dano") * 2, arma_jugador=True)
    if (random.random() * 100 < AJ("llama_fuego_pct") or p.truco("fuego_propagable")):
        from .trucos_mundo import prender
        prender(p, punto[0], punto[1], tr("las llamas del lanzallamas"))
    return True
