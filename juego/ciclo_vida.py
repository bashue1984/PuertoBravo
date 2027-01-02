"""Edades y enfermedades ficticias locales, con identidades persistentes.

Un año tiene 365 días del calendario del juego. Los saltos del reloj usan la
misma ruta que caminar; las partidas de red nunca simulan este sistema.
"""
import copy
import math
import random

import uuid

from . import nucleo_estado as NE, nucleo_espiritu as NS, edad_velocidad as EV

from . import proteccion_jugador as PJ, espiritu, ciclo_epocas as CE
from . import pacifismo
from .i18n import tr
from .menus import Menu, Opcion, ampliar_menu
from .estado_infancia import en_curso as _infancia_activa
from . import infancia_salud, discapacidad, ultratumba, discernimiento
from .entidades import Objeto
from . import necesidades_npc as N
from . import sucesion_laboral
from . import mochila
from . import herencia_personaje, familia_origen
from . import justicia_npc, contactos_vivos as CV
from . import identidad_prision
from . import trucos_robo
from . import equipo_especial

ANIO = 365.0
AGONIA_MINUTOS = 5.0


def _num(v, defecto=0.0):
    try:
        n = float(v)
        return n if math.isfinite(n) else defecto
    except (ValueError, TypeError, OverflowError):
        return defecto


def local(p):
    return N.local(p)


def historia_activa(p):
    s = getattr(getattr(p, "sis", None), "historica", None)
    return s is not None and s.activa()


def activo(p):
    return local(p) and (historia_activa(p) or _infancia_activa(p) or bool(p.cfg["vida_realista"]) or espiritu.envejecimiento(p) or p.truco("envejecimiento_instantaneo")
                         or p.cfg["brotes_ficticios"] or p.cfg["brotes_delictivos"]
                         or bool(getattr(p.j, "ciclo_vida", {}).get("brote"))
                         or bool(getattr(p.j, "ciclo_vida", {}).get("seguimiento_enfermedad")))


def calendario_activo(p):
    return bool(p.cfg["vida_realista"]) or _infancia_activa(p) or espiritu.envejecimiento(p) or historia_activa(p)


def velocidad(p):
    return EV.velocidad(p)


def cambiar_velocidad(app, direccion):
    EV.cambiar(app, direccion)


def nuevo_cuerpo(p, edad=30, ident=None):
    e = getattr(p.j, "ciclo_vida", {}) or {}
    ident = str(ident or uuid.uuid4())
    return {"id": ident, "reloj_id": e.get("reloj_id") or e.get("jugador", {}).get("id") or ident,
            "epoca_vida": CE.epoca(p), "edad_dias": max(0.0, _num(edad, 30)) * ANIO,
            "limite_dias": random.uniform(80, 100) * ANIO,
            "marca": _num(e.get("tiempo_edad")), "marca_salud": _num(e.get("tiempo_salud")),
            "enfermedad": {}, "muerto": False}


def estado(p):
    if not isinstance(getattr(p.j, "ciclo_vida", None), dict):
        p.j.ciclo_vida = {}
    e = p.j.ciclo_vida
    if not e.get("v"):
        e.update(v=1, dia=p.dia, tiempo_edad=0.0, tiempo_salud=0.0, familia={}, sociales={}, nacimientos=[])
        e["jugador"] = nuevo_cuerpo(p, edad=_num(getattr(p.j, "mente", {}).get("edad"), 30))
    for k in ("familia", "sociales"):
        if not isinstance(e.get(k), dict):
            e[k] = {}
    if not isinstance(e.get("jugador"), dict):
        e["jugador"] = nuevo_cuerpo(p, edad=_num(getattr(p.j, "mente", {}).get("edad"), 30))
    e.setdefault("reloj_id", e["jugador"]["id"])
    return e


def _clave_social(ident):
    # El registro civil y la agenda usan la misma persona que el expediente de Monteferro.
    return ident if isinstance(ident, str) and ident.startswith("prision:") else "social:" + str(ident)


def cuerpo(p, q=None):
    if q is None or q is p.j:
        return estado(p)["jugador"]
    if isinstance(q, dict):
        return canonico(p, q.get("cuerpo", q))
    if getattr(q, "tag", None) == "sucesion_laboral":
        r = sucesion_laboral.registro_actor(p, q)
        if r is not None:
            datos = r.setdefault("cuerpo", {})
            anterior = datos.get("ciclo_vida")
            if not isinstance(anterior, dict) or not anterior.get("id"):
                anterior = getattr(q, "ciclo_vida", None)
                if not isinstance(anterior, dict) or not anterior.get("id"):
                    anterior = nuevo_cuerpo(p, 45 if getattr(q, "_sucesion_jefe", None) else 30, "laboral:" + r["id"])
                datos["ciclo_vida"] = anterior
            datos["ciclo_vida"] = q.ciclo_vida = canonico(p, anterior)
            return q.ciclo_vida
    ficha = getattr(q, "ficha", {})
    ident = getattr(q, "_vida_social_id", None) or (ficha.get("contacto_id") if isinstance(ficha, dict) else None)
    if ident:
        anterior = getattr(p.j, "ciclo_vida", {}).get("sociales", {}).get(_clave_social(ident))
        r = social(p, ident)
        if r is not None:
            previo = getattr(q, "ciclo_vida", None)
            if anterior is None and isinstance(previo, dict) and previo.get("id"):
                r["cuerpo"] = previo
            r["cuerpo"] = q.ciclo_vida = canonico(p, r["cuerpo"])
            return q.ciclo_vida
    if not isinstance(getattr(q, "ciclo_vida", None), dict) or not q.ciclo_vida.get("id"):
        q.ciclo_vida = nuevo_cuerpo(p, edad=max(18, _num(getattr(q, "edad", ficha.get("edad", 30) if isinstance(ficha, dict) else 30), 30)))
    q.ciclo_vida = canonico(p, q.ciclo_vida)
    return CE.vincular(p, q.ciclo_vida, estado(p))


def canonico(p, c):
    """Una copia guardada del mismo cuerpo nunca prima sobre su registro."""
    if not isinstance(c, dict) or not c.get("id"):
        return c
    propio = NS.canonico(p, c)
    if propio is not None:
        return propio
    e = getattr(p.j, "ciclo_vida", {}) or {}
    for grupo in ("familia", "sociales", "personal_cuidados", "residentes", "titulares"):
        for r in e.get(grupo, {}).values():
            b = r.get("cuerpo", {})
            if b.get("id") == c["id"]:
                return b
    for r, b in sucesion_laboral.cuerpos_guardados(p):
        if b.get("id") == c["id"]:
            return b
    return c


def edad(p, q=None):
    return max(0.0, _num(cuerpo(p, q).get("edad_dias"))) / ANIO


def etapa(p, q=None):
    n = edad(p, q)
    return "bebe" if n < 3 else "infancia" if n < 12 else "adolescencia" if n < 18 else "adulto" if n < 65 else "mayor"


def adulto(p, q=None):
    c = cuerpo(p, q)
    return not c.get("muerto") and not c.get("desaparecido") and edad(p, c) >= 18


def social(p, ident):
    ficha = next((f for f in p.dato_adulto("personas") if f.get("id") == ident), None)
    if ficha is None:
        return None
    e = estado(p)
    clave = _clave_social(ident)
    if clave.startswith("prision:"):
        return e["sociales"].get(clave)
    if clave not in e["sociales"]:
        e["sociales"][clave] = {"id": clave, "nombre": ficha.get("nombre", ""),
            "apellido": ficha.get("apellido", ""), "genero": ficha.get("genero", "h"),
            "lugar": ficha.get("lugar"),
            "cuerpo": nuevo_cuerpo(p, max(18, _num(ficha.get("edad"), 30)), clave), "muerto": False}
    return e["sociales"][clave]


def _registros(p):
    e = estado(p)
    yield None, e["jugador"], None
    vistos = {e["jugador"]["id"]}
    reales = list(N.actores(p))
    escena = getattr(p, "_combate_interior", None)
    contexto = getattr(escena, "_contexto", None)
    if contexto:
        exterior = contexto[0]
        candidatos = list(exterior.get("personas", [])) + [q for v in exterior.get("vehiculos", [])
                      if not v.muerto for q in getattr(v, "pasajeros", ())]
        reales += [q for q in candidatos if N.humano(q) and q not in reales]
    por_id = {cuerpo(p, q)["id"]: q for q in reales}
    # Vincular primero avatares ya existentes conserva su edad y enfermedad
    # al registrar por primera vez una identidad del catálogo adulto.
    for f in p.dato_adulto("personas"):
        r = e["sociales"].get(_clave_social(f.get("id")))
        if isinstance(r, dict):
            r.setdefault("lugar", f.get("lugar"))
        if CE.vigente(p, f):
            social(p, f.get("id"))
    for r in (list(e["familia"].values()) + list(e["sociales"].values())
              + list(e.get("personal_cuidados", {}).values()) + list(e.get("residentes", {}).values())):
        if not isinstance(r, dict) or r.get("pendiente") or r.get("desaparecido"):
            continue
        c = r["cuerpo"] = cuerpo(p, r)
        ident = c.get("id")
        if ident and ident not in vistos and not c.get("desaparecido") and CE.vigente(p, r, c):
            vistos.add(ident)
            yield por_id.get(ident), c, r
    for r, c in sucesion_laboral.cuerpos_guardados(p, crear=True):
        c = r["cuerpo"]["ciclo_vida"] = canonico(p, c)
        if c["id"] not in vistos and not r.get("desaparecido") and not c.get("desaparecido") and CE.vigente(p, r, c):
            vistos.add(c["id"])
            yield por_id.get(c["id"]), c, r
    for q in reales:
        c = cuerpo(p, q)
        if c["id"] not in vistos and not c.get("desaparecido"):
            vistos.add(c["id"])
            yield q, c, None
    # Los peatones guardados en otras localidades también tienen la misma vida.
    # Sus cuerpos se actualizan donde se guardan, sin generar actores ni botín
    # fuera de la escena. El siguiente acceso restaura su estado real.
    guardados = getattr(p, "_necesidades_npc", {}) or {}
    for mapa, filas in guardados.get("mapas", {}).items():
        if not CE.vigente(p, mapa=mapa):
            continue
        for r in filas:
            if not NS.instantanea(p, r):
                continue
            datos = r.get("cuerpo", {})
            c = canonico(p, datos.get("ciclo_vida"))
            if isinstance(c, dict):
                datos["ciclo_vida"] = c
            if isinstance(c, dict) and c.get("id") and c["id"] not in vistos and not c.get("desaparecido"):
                vistos.add(c["id"])
                yield None, c, r
    yield from NS.registros(p, vistos)


def _inmune(p, q=None):
    if q is not None and q is not p.j:
        return NE.inmune(p, q)
    return espiritu.en_espiritu(p) or p.truco("inmortal") or p.truco("inmunidad_enfermedades")


def infectar(p, q=None, *, grave=False, origen="natural", causa_jugador=False, autor=None):
    if not local(p) or _inmune(p, q):
        return False
    c = cuerpo(p, q)
    if c.get("muerto") or c.get("enfermedad") or c.get("agonia"):
        return False
    # Parámetros de una afección inventada: no representan un patógeno real.
    c["enfermedad"] = {"id": "fiebre_brava", "dias": 0.0, "duracion": 14.0,
                       "grave": bool(grave), "origen": origen, "causa_jugador": bool(causa_jugador), "autor": autor}
    estado(p)["seguimiento_enfermedad"] = True
    return True


def curar(p, q=None):
    if not local(p):
        return False
    c = cuerpo(p, q)
    if c.get("muerto"):
        return False
    cambio = bool(c.get("enfermedad"))
    c["enfermedad"] = {}
    if c.get("agonia", {}).get("causa") == "enfermedad":
        c.pop("agonia", None)
    return cambio


def _terminal(c, causa):
    if not c.get("muerto") and not c.get("agonia"):
        c["agonia"] = {"causa": causa, "restante": AGONIA_MINUTOS, "sonido": -1}


def _edad_dia(p, c, dias, jugador=False):
    e = estado(p)
    CE.cambiar_dominio(p, c, e, dias, velocidad(p) if calendario_activo(p) else 0.)
    delta = max(0.0, _num(e.get("tiempo_edad")) - _num(c.get("marca")))
    salud = max(0.0, _num(e.get("tiempo_salud")) - _num(c.get("marca_salud")))
    c["marca"], c["marca_salud"] = e["tiempo_edad"], e["tiempo_salud"]
    if c.get("muerto") or NE.espiritual(p, c):
        return
    if jugador and (espiritu.en_espiritu(p) or getattr(p, "_continuacion_hospital_tiempo", False)):
        return
    if jugador and p.truco("inmortal") or NE.compartido(p, c, "inmortal"):
        edad_actual = max(0.0, _num(c.get("edad_dias")))
        c["edad_dias"] = min(18 * ANIO, edad_actual + delta) if edad_actual < 18 * ANIO else edad_actual
        c["enfermedad"] = {}
        c.pop("agonia", None)
        return
    edad_actual = max(0, _num(c.get("edad_dias")))
    c["edad_dias"] = edad_actual + delta
    if jugador and _infancia_activa(p) and p.j.infancia.datos.get("fase") == "infancia":
        c["edad_dias"] = max(edad_actual, min(18 * ANIO, c["edad_dias"]))
    if jugador and espiritu.envejecimiento(p):
        if c.get("agonia", {}).get("causa") == "vejez":
            c.pop("agonia", None)
        if c["edad_dias"] >= espiritu.edad_espiritu() * ANIO:
            c["edad_dias"] = espiritu.edad_espiritu() * ANIO
            p.sis.espiritu.entrar("vejez")
            return
    elif NS.vejez(p, c):
        if NE.espiritual(p, c):
            return
    elif c["edad_dias"] >= _num(c.get("limite_dias"), 90 * ANIO):
        _terminal(c, "vejez")
    discapacidad.cumplir(p, c, int(edad_actual / ANIO), int(c["edad_dias"] / ANIO))
    enfermedad = c.get("enfermedad")
    if _inmune(p, None if jugador else c):
        curar(p, None if jugador else c)
    elif isinstance(enfermedad, dict) and enfermedad:
        enfermedad["dias"] = _num(enfermedad.get("dias")) + salud
        if enfermedad["dias"] >= _num(enfermedad.get("duracion"), 14):
            if enfermedad.get("grave"):
                _terminal(c, "enfermedad")
            else:
                c["enfermedad"] = {}
    elif salud and p.cfg["vida_realista"] and random.random() < 1 - (1 - .00005) ** salud:
        infectar(p, None if jugador else c, grave=random.random() < .05)


def dia(p):
    if not local(p):
        return
    if not activo(p) and not getattr(p.j, "ciclo_vida", None):
        return
    e = estado(p)
    antes = int(_num(e.get("dia"), p.dia))
    if p.dia <= antes or p.truco("dia_marmota"):
        return
    e["dia"] = p.dia
    dias = p.dia - antes
    ultratumba.dia(p, dias)
    if not activo(p):
        return
    if calendario_activo(p):
        e["tiempo_edad"] += dias * velocidad(p)
    e["tiempo_salud"] += dias
    turnos = set()
    for q, c, r in list(_registros(p)):
        if c is not e["jugador"] and discernimiento.seguir(p, c, dias):
            turnos.add(c["id"])
        _edad_dia(p, c, dias, jugador=c is e["jugador"])
    for c in (p.j.comunidad.nucleo or {}).get("vidas_ronda", {}).values():
        if (isinstance(c, dict) and c.get("id") not in turnos and CE.vigente(p, cuerpo=c)
                and discernimiento.seguir(p, c, dias)):
            turnos.add(c["id"])
    brote = e.get("brote", {})
    if brote and p.dia > brote.get("hasta", p.dia):
        e.pop("brote", None)
        brote = {}
    if p.cfg["brotes_ficticios"] and not brote and random.random() < 1 - .998 ** dias:
        provocar_brote(p, criminal=False)
    if p.cfg["brotes_delictivos"] and not brote:
        autores = [q for q in N.actores(p) if q.tipo in ("banda", "enemigo") and adulto(p, q)]
        if autores and random.random() < 1 - .999 ** dias:
            provocar_brote(p, autor=random.choice(autores), criminal=True)
    if e.get("brote"):
        for q, c, r in list(_registros(p)):
            if random.random() < .15:
                infectar(p, None if c is e["jugador"] else c, grave=random.random() < .2,
                         origen=e["brote"]["origen"], causa_jugador=e["brote"].get("causa_jugador", False),
                         autor=e["brote"].get("autor"))
    infancia_salud.atender(p, e, curar)
    e["seguimiento_enfermedad"] = any(c.get("enfermedad") and not c.get("muerto") for _, c, _ in _registros(p))


def _botin(p, q, c):
    if p.sis.nucleo.conservar_bienes(q):
        return
    if c.get("botin_solto"):
        return
    if N.oculto(p, q):
        _guardar_botin(p, c, q=q)
        return
    c["botin_solto"] = True
    bolsillo = getattr(q, "tr_bolsillo", {})
    bolsillo = bolsillo if isinstance(bolsillo, dict) else {}
    dinero = max(0, int(_num(getattr(q, "dinero", bolsillo.get("dinero", 0)))))
    objetos = list(bolsillo.get("objetos", [])) if isinstance(bolsillo.get("objetos"), list) else []
    municion = max(0, int(_num(bolsillo.get("municion"))))
    q.dinero = 0
    bolsillo.update(dinero=0, objetos=[], municion=0)
    q.tr_bolsillo = bolsillo
    q.tr_robo_tomado = True
    if dinero:
        o = Objeto("dinero", tr("Dinero en el suelo"), q.x, q.y)
        o.valor = dinero
        p.objetos.append(o)
    for item in objetos:
        ident = item.get("id") if isinstance(item, dict) else item
        if ident in mochila.CATALOGO:
            p.moc_soltar(q.x, q.y, ident, isinstance(item, dict) and item.get("robado") is True)
    a = p.armas_d.get(q.arma or "")
    if a and a["id"] != "punos":
        o = Objeto("arma", a["nombre"], q.x, q.y)
        o.arma, o.valor = a["id"], municion
        p.objetos.append(o)
        q.arma = None


def _guardar_botin(p, c, r=None, q=None):
    """Conserva solo pertenencias existentes hasta cargar su lugar real."""
    if c.get("botin_solto"):
        return
    c["botin_solto"] = True
    r = r or {}
    # Un contacto social usa un registro canónico sin inventario. Su avatar
    # ausente conserva las pertenencias reales en la instantánea del mapa.
    copias = [f for filas in (getattr(p, "_necesidades_npc", {}) or {}).get("mapas", {}).values()
              for f in filas if f.get("cuerpo", {}).get("ciclo_vida", {}).get("id") == c["id"]]
    if q is None and copias and not any(k in r.get("fisico", r.get("cuerpo", {})) for k in ("tr_bolsillo", "dinero")):
        r = copias[0]
    datos = q.__dict__ if q is not None else r.get("fisico", r.get("cuerpo", {}))
    if p.sis.nucleo.conservar_bienes(c, datos):
        return
    bolsillo = datos.get("tr_bolsillo", {})
    bolsillo = bolsillo if isinstance(bolsillo, dict) else {}
    dinero = max(0, int(_num(datos.get("dinero", r.get("dinero", bolsillo.get("dinero", 0))))))
    objetos = list(bolsillo.get("objetos", [])) if isinstance(bolsillo.get("objetos"), list) else []
    arma = datos.get("arma", r.get("arma"))
    contenido = {"dinero": dinero, "objetos": objetos, "arma": arma,
                 "municion": max(0, int(_num(bolsillo.get("municion"))))}
    # Consumir las dos representaciones nativas del bolsillo antes de exponer
    # el recibo evita que una copia auxiliar vuelva a soltarlo tras cargar.
    datos.update(dinero=0, arma=None, tr_robo_tomado=True,
                 tr_bolsillo={"dinero": 0, "objetos": [], "municion": 0})
    if r:
        r.update(dinero=0, arma=None, tr_robo_tomado=True,
                 tr_bolsillo={"dinero": 0, "objetos": [], "municion": 0})
    for copia in copias:
        copia.update(muerto=True, dinero=0, arma=None)
        copia["cuerpo"].update(dinero=0, tr_robo_tomado=True,
                              tr_bolsillo={"dinero": 0, "objetos": [], "municion": 0})
    if not (dinero or objetos or arma and arma != "punos"):
        return
    traslado = r.get("traslado") if q is None else None
    lugar = datos.get("necesidades_lugar") if "necesidades_lugar" in datos else r.get("lugar")
    if traslado:
        lugar = None
    l = p.lugares.get(lugar)
    mapa = traslado.get("mapa") if traslado else l.mapa if l is not None else datos.get("necesidades_mapa") or r.get("mapa")
    if mapa is None and q is not None:
        mapa = getattr(p, "_necesidades_mapa_exterior", None) or p.mundo.id
    if mapa is None:
        for mid, filas in (getattr(p, "_necesidades_npc", {}) or {}).get("mapas", {}).items():
            if any(f is r for f in filas):
                mapa = mid
                break
    if mapa not in p.mapas:
        return
    x, y = (N.posicion_guardada(p, q) if q is not None else (traslado["x"], traslado["y"]) if traslado
            else (r.get("x", l.x if l else 0), r.get("y", l.y if l else 0)))
    estado(p).setdefault("botin_pendiente", {})[c["id"]] = {
        "mapa": mapa, "lugar": lugar if l is not None else None,
        "x": _num(x), "y": _num(y), "contenido": contenido}


def soltar_pendientes(p, lugar=None):
    """Entrada real en mapa o recinto; jamás genera el NPC fallecido."""
    if not local(p):
        return
    e = getattr(p.j, "ciclo_vida", {}) or {}
    pendientes = e.get("botin_pendiente", {})
    mapa = lugar.mapa if lugar is not None else p.mundo.id
    for ident, r in list(pendientes.items()):
        if r.get("mapa") != mapa or r.get("lugar") != (lugar.id if lugar is not None else None):
            continue
        d = r["contenido"]
        x, y = (44., 50.) if lugar is not None else p.mundo.punto_libre(r["x"], r["y"])
        pendientes.pop(ident)           # una sola entrega, sin inventar actores
        if d.get("dinero", 0) > 0:
            o = Objeto("dinero", tr("Dinero en el suelo"), x, y)
            o.valor = d["dinero"]
            p.objetos.append(o)
        for item in d.get("objetos", []):
            clave = item.get("id") if isinstance(item, dict) else item
            p.moc_soltar(x, y, clave, isinstance(item, dict) and item.get("robado") is True)
        a = p.armas_d.get(d.get("arma") or "")
        if a and a["id"] != "punos":
            o = Objeto("arma", a["nombre"], x, y)
            o.arma, o.valor = a["id"], d.get("municion", 0)
            p.objetos.append(o)


def _dano_natural(p, q, dano, causa_jugador=False):
    anterior = getattr(p, "_rn_lesion_en_curso", None)
    causa_anterior = getattr(p, "_ciclo_causa_jugador", None)
    p._rn_lesion_en_curso = q
    p._ciclo_causa_jugador = q if causa_jugador else None
    try:
        p.herir_por_otro(q, dano, None)
    finally:
        if anterior is None:
            p.__dict__.pop("_rn_lesion_en_curso", None)
        else:
            p._rn_lesion_en_curso = anterior
        if causa_anterior is None:
            p.__dict__.pop("_ciclo_causa_jugador", None)
        else:
            p._ciclo_causa_jugador = causa_anterior


def baja(p, q, causa_jugador, autor=None):
    """La muerte física también cierra su cuerpo y contacto persistentes."""
    if not local(p) or not getattr(q, "muerto", False):
        return
    if not isinstance(getattr(q, "ciclo_vida", None), dict) and not activo(p) and not getattr(p.j, "ciclo_vida", None):
        return
    cerrar_cuerpo(p, cuerpo(p, q), causa_jugador, nombre=q.nombre)


def cerrar_cuerpo(p, c, causa_jugador=False, causa="violencia", nombre=None):
    """Una muerte comprobada cierra el cuerpo canónico y sus alias guardados."""
    if not local(p) or not isinstance(c, dict) or not c.get("id"):
        return False
    c["muerto"] = True
    CV.baja(p, c)
    c.setdefault("causa_muerte", c.get("agonia", {}).get("causa", causa))
    c["causa_jugador"] = bool(causa_jugador)
    e = getattr(p.j, "ciclo_vida", {}) or {}
    for grupo in ("familia", "sociales", "personal_cuidados", "residentes"):
        for r in e.get(grupo, {}).values():
            if r.get("cuerpo", {}).get("id") == c["id"]:
                nombre = nombre or r.get("nombre")
                r["cuerpo"], r["muerto"] = c, True
                if grupo == "sociales":
                    identidad_prision.baja(p, r, c)
    ultratumba.despedir(p, c, nombre)
    herencias = getattr(getattr(p, "sis", None), "herencias_hogares", None)
    if herencias is not None:
        herencias.fallecimiento(c)
    return True


def _agonia(p, q, c, r, minutos, jugador):
    a = c.get("agonia")
    if not a or c.get("muerto"):
        return
    if NE.compartido(p, c, "inmortal") or a.get("causa") == "enfermedad" and NE.inmune(p, c):
        c.pop("agonia", None)
        return
    if jugador and (espiritu.en_espiritu(p) or getattr(p, "_continuacion_hospital_tiempo", False)
                    or p.truco("inmortal") or a.get("causa") == "enfermedad" and _inmune(p)
                    or a.get("causa") == "vejez" and espiritu.envejecimiento(p)):
        c.pop("agonia", None)
        return
    if not jugador and a.get("causa") == "vejez" and NS.vejez(p, c):
        return
    restante = max(0.0, _num(a.get("restante"), AGONIA_MINUTOS) - minutos)
    causa_jugador = a.get("causa") == "enfermedad" and c.get("enfermedad", {}).get("causa_jugador") is True
    a["restante"] = restante
    nucleo = getattr(getattr(p, "sis", None), "nucleo", None)
    if restante <= 0 and not jugador and nucleo is not None and nucleo.ultima_decision(c, r, q):
        return
    if q is not None or jugador:
        real = p.j if jugador else q
        a.setdefault("salud", max(1.0, _num(real.salud)))
        deseada = a["salud"] * restante / AGONIA_MINUTOS
        golpe = max(0, _num(real.salud) - deseada)
        # Un aviso por minuto del juego, no una voz por fotograma.
        escalon = int(math.ceil(restante))
        if jugador:
            real.salud = max(1.0, min(real.salud, deseada))
            if a.get("sonido") != escalon:
                p.son("dolor", vol=.7)
        elif a.get("sonido") != escalon and golpe > 0:
            if restante <= 0:
                p.voz_persona(q, "dolor")
            _dano_natural(p, q, max(real.salud, golpe) if restante <= 0 else min(golpe, max(0, real.salud - 1)), causa_jugador)
        a["sonido"] = escalon
    if restante > 0:
        return
    c["muerto"], c["causa_muerte"] = True, a.get("causa", "vejez")
    if r is not None:
        if q is None:
            sucesion_laboral.baja_guardada(p, r, c, causa_jugador, c.get("enfermedad", {}).get("autor"))
            _guardar_botin(p, c, r=r)
            identidad_prision.baja(p, r, c, fuera_de_escena=True)
        r["muerto"] = True
    herencias = getattr(getattr(p, "sis", None), "herencias_hogares", None)
    if not jugador:
        ultratumba.despedir(p, c, getattr(q, "nombre", None) or (r or {}).get("nombre"))
        CV.baja(p, c)
        if herencias is not None:
            herencias.fallecimiento(c)
    if jugador:
        estado(p)["muerte_pendiente"] = True
        p.decir(tr("Tu vida llega a su fin por una causa natural."), True)
    elif q is not None:
        if not q.muerto:
            _dano_natural(p, q, max(1, q.salud), causa_jugador)
        _botin(p, q, c)


def siguiente_plazo(p, maximo):
    """El salto de reloj termina también en cada transición vital real."""
    plazo = max(0., _num(maximo))
    if not activo(p) or plazo <= 0:
        return plazo
    e, rapido = estado(p), p.truco("envejecimiento_instantaneo")
    for _, c, _ in _registros(p):
        if c.get("muerto") or NE.espiritual(p, c) or NE.compartido(p, c, "inmortal"):
            continue
        jugador = c is e["jugador"]
        a = c.get("agonia", {})
        if a:
            if (a.get("rapida") and not rapido or jugador and p.truco("inmortal")
                    or jugador and a.get("causa") == "enfermedad" and _inmune(p)):
                continue
            restante = _num(a.get("restante"), AGONIA_MINUTOS)
            plazo = min(plazo, 1., restante if restante > 0 else 1.)
        elif rapido and not (jugador and p.truco("inmortal")):
            hasta = 55. - min(55., max(0., _num(c.get("minutos_rapidos"))))
            plazo = min(plazo, hasta if hasta > 0 else 1.)
    return plazo


def paso(p, minutos):
    if not activo(p) or minutos <= 0:
        return
    e = estado(p)
    infancia_salud.atender(p, e, curar)
    rapido = p.truco("envejecimiento_instantaneo")
    for q, c, r in list(_registros(p)):
        if c.get("muerto") or NE.espiritual(p, c) or NE.compartido(p, c, "inmortal"):
            continue
        jugador = c is e["jugador"]
        if jugador and (espiritu.en_espiritu(p) or getattr(p, "_continuacion_hospital_tiempo", False)):
            continue
        if _inmune(p, None if jugador else c):
            curar(p, None if jugador else c)
        restantes = minutos
        if rapido and not (jugador and p.truco("inmortal")) and not c.get("agonia"):
            antes = min(55.0, max(0.0, _num(c.get("minutos_rapidos"))))
            despues = min(55.0, antes + minutos)
            c.setdefault("edad_rapida_inicial", _num(c.get("edad_dias")))
            c["minutos_rapidos"] = despues
            normal = (espiritu.edad_espiritu() * ANIO if jugador and espiritu.envejecimiento(p)
                      else _num(c.get("limite_dias"), 90 * ANIO))
            limite = max(NS.limite(p, c, normal), c["edad_rapida_inicial"])
            c["edad_dias"] = max(c["edad_dias"], c["edad_rapida_inicial"] + (limite - c["edad_rapida_inicial"]) * despues / 55)
            if despues >= 55 and jugador and espiritu.envejecimiento(p):
                p.sis.espiritu.entrar("vejez")
                continue
            if despues >= 55 and not jugador and NS.vejez(p, c):
                continue
            if despues >= 55:
                _terminal(c, "vejez")
                c["agonia"]["rapida"] = True
                restantes = max(0, minutos - (55 - antes))
        if c.get("agonia", {}).get("rapida") and not rapido:
            continue
        if c.get("agonia") and restantes > 0:
            escena = getattr(p, "_combate_interior", None)
            if (q is not None and getattr(escena, "_contexto", None)
                    and q not in list(N.actores(p))):
                escena.guardado(lambda: _agonia(p, q, c, r, restantes, jugador))
            else:
                _agonia(p, q, c, r, restantes, jugador)


def procesar_muerte(p):
    if not local(p) or not getattr(p.j, "ciclo_vida", {}).get("muerte_pendiente"):
        return False
    if PJ.evitar_muerte(p, natural=True):
        return False
    if p.transicion or not p.app.pila or p.app.pila[-1] is not p:
        return False
    herencia_personaje.muerte_natural(p, automatico=True)
    return True


def hijos(p):
    e = estado(p)
    ident = e["jugador"]["id"]
    salida = []
    for r in e["familia"].values():
        if (isinstance(r, dict) and ident in r.get("padres", []) and not r.get("muerto")
                and not familia_origen.sin_parentesco(p, r)
                and not r.get("pendiente") and not r.get("desaparecido")
                and not cuerpo(p, r).get("muerto") and not cuerpo(p, r).get("desaparecido")):
            salida.append(dict(r, edad=edad(p, r), etapa=etapa(p, r)))
    return salida


def preparar_heredero(p, ident):
    actual = next((r for r in hijos(p) if r.get("id") == ident), None)
    if actual is None:
        raise ValueError("El heredero no es un hijo vivo de este personaje")
    e = copy.deepcopy(estado(p))
    r = e["familia"][ident]
    viejo = e["jugador"]
    padre = e["familia"].setdefault(viejo["id"], {"id": viejo["id"], "padres": []})
    padre.update(nombre=p.j.nombre, apellido=p.j.apellido, genero=p.j.genero, cuerpo=viejo, muerto=True, jugador=False)
    viejo["muerto"] = True
    c = r["cuerpo"]
    salto = max(0, int(math.ceil((18 * ANIO - _num(c.get("edad_dias"))) / velocidad(p))))
    if salto:
        aumento = salto * velocidad(p)
        e["tiempo_edad"] += aumento
        e["tiempo_salud"] += salto
        for familiar in (list(e["familia"].values()) + list(e["sociales"].values())
                         + list(e.get("personal_cuidados", {}).values()) + list(e.get("residentes", {}).values())):
            b = familiar.get("cuerpo", {})
            if not b.get("muerto"):
                b["edad_dias"] = _num(b.get("edad_dias")) + aumento
                b["marca"], b["marca_salud"] = e["tiempo_edad"], e["tiempo_salud"]
                if b is not c and b["edad_dias"] >= _num(b.get("limite_dias"), 90 * ANIO):
                    b["muerto"] = familiar["muerto"] = True
    r["jugador"] = True
    e["jugador"] = c
    e.pop("muerte_pendiente", None)
    e["dia"] = p.dia + salto
    c.pop("agonia", None)
    c.pop("minutos_rapidos", None)
    c.pop("edad_rapida_inicial", None)
    from .vida import personaje_propio
    perfil = personaje_propio(r.get("nombre", ""), r.get("apellido", ""), r.get("genero", "h"), {}, "ninguna", r.get("voz", p.j.voz), "")
    return {"personaje": perfil, "ciclo_vida": e, "dia": e["dia"], "reloj": 540}


def provocar_brote(p, autor=None, *, criminal=False, instantanea=False):
    if autor is None and (criminal or instantanea) and pacifismo.avisar(p):
        return False
    if not local(p):
        return False
    if criminal:
        if not p.cfg["brotes_delictivos"]:
            return False
        if autor is not None and (autor not in list(N.actores(p)) or autor.tipo not in ("banda", "enemigo")):
            return False
        if autor is None and (not adulto(p) or not p.pagar(p.precio("plaga_delictiva", 5000))):
            return False
    e = estado(p)
    origen = "delictivo" if criminal else "truco" if instantanea else "natural"
    e["brote"] = {"origen": origen, "inicio": p.dia, "hasta": p.dia + 21,
                  "autor": cuerpo(p, autor)["id"] if criminal else None,
                  "causa_jugador": criminal and autor is None}
    if criminal:
        if autor is None:
            testigos = testigos_brote(p)
            if testigos:
                p.delito(5, tr("provocar una plaga ficticia"), siempre=True)
        else:
            autor.plaga_criminal = True
            autor.plaga_denunciada = bool(testigos_brote(p, autor))
            justicia_npc.registrar(p, autor, p.j, puntos=5, tipo="plaga", testigo=autor.plaga_denunciada,
                                   evento="brote:%s:%s:%s" % (e["brote"]["autor"], p.dia, p.t), justificable=False)
    for q, c, r in list(_registros(p)):
        if instantanea or random.random() < .4:
            if c is e["jugador"] and criminal and autor is not None:
                trucos_robo.al_atacar(p, autor)
            infectar(p, None if c is e["jugador"] else c, grave=random.random() < .2, origen=origen,
                     causa_jugador=e["brote"]["causa_jugador"], autor=e["brote"]["autor"])
    texto = tr("Las noticias informan de un brote de fiebre brava, una enfermedad ficticia del juego.")
    noticias = p.tru().setdefault("noticias", [])
    noticias.append({"dia": p.dia, "texto": texto})
    del noticias[:-30]
    p.decir(texto, True)
    return True


def testigos_brote(p, autor=None):
    def posicion(q):
        if q is None:
            return (*p.pos(), p.vuelo_alt())
        v = trucos_robo.portador(p, q)
        a = v if v is not None else q
        return a.x, a.y, _num(getattr(a, "alt", 0))
    x, y, altura = posicion(autor)
    return [q for q in N.actores(p) if q is not autor and q.tipo in ("civil", "policia")
            and not getattr(q, "de_banda", False) and not N.oculto(p, q) and getattr(q, "t_gas", 0) <= 0
            and not equipo_especial.incapacitado(p, q)
            and math.dist((x, y, altura), posicion(q)) < 30
            and equipo_especial.vision(p, q, p.j if autor is None else autor)
            and p._linea_libre(x, y, *posicion(q)[:2])]


def descripcion(p, q=None):
    if not activo(p):
        return ""
    c = cuerpo(p, q)
    texto = tr("Edad: {edad} años.").format(edad=int(edad(p, q)))
    fiebre = tr("Tiene fiebre brava.") if c.get("enfermedad") else ""
    return " ".join(filter(None, (texto, fiebre, discapacidad.descripcion(p, c))))


def menu(p):
    if not local(p):
        return
    texto = descripcion(p) or tr("La vida realista está desactivada.")
    ayuda = texto + " " + discapacidad.ayuda() if discapacidad.descripcion(p) else texto
    opciones = [Opcion(texto, ayuda=ayuda), EV.opcion(p, lambda: m)]
    from . import familia_cuidados
    opciones.append(Opcion(tr("Familia, escuela y cuidados"), lambda: familia_cuidados.menu(p),
                           ayuda=tr("Revisa los familiares reales, dónde están y sus cuidados.")))
    if p.cfg["brotes_delictivos"]:
        def confirmar():
            def hacer():
                p.app.cerrar(m)
                provocar_brote(p, criminal=True)
            m = Menu(p.app, lambda: tr("Provocar una plaga ficticia cuesta {precio} euros y puede perjudicar a toda la población. ¿Continuar?").format(precio=p.precio("plaga_delictiva", 5000)), [Opcion(tr("Sí"), hacer,
                ayuda=tr("Una acción criminal abstracta del juego. Los testigos pueden denunciarte. La inmunidad solo protege al jugador.")),
                Opcion(tr("No"), lambda: p.app.cerrar(m))])
            p.app.abrir(m)
        opciones.append(Opcion(lambda: tr("Provocar una plaga ficticia: {precio} euros").format(precio=p.precio("plaga_delictiva", 5000)), confirmar,
            ayuda=tr("Una acción criminal abstracta del juego. Los testigos pueden denunciarte. La inmunidad solo protege al jugador.")))
    m = Menu(p.app, tr("Edad, salud y familia"), opciones)
    p.app.abrir(m)


def opciones_lugar(p, l, menu):
    if not local(p) or l.tipo != "hospital" or getattr(menu, "_ciclo_vida_anadido", False):
        return
    menu._ciclo_vida_anadido = True
    def tratar():
        if not cuerpo(p).get("enfermedad"):
            p.decir(tr("No tienes fiebre brava."), True)
            return
        if p.pagar(p.precio("fiebre_brava_tratamiento", 250)):
            curar(p)
            p.decir(tr("Recibes tratamiento para la enfermedad ficticia."), True)
    ampliar_menu(menu, "tratar_fiebre", lambda: [Opcion(lambda: tr("Tratar la fiebre brava: {precio} euros").format(precio=p.precio("fiebre_brava_tratamiento", 250)), tratar,
        ayuda=tr("Recibes tratamiento para la enfermedad ficticia."))])


def plaga_instantanea(p):
    provocar_brote(p, instantanea=True)
    return tr("Plaga ficticia iniciada. La inmunidad y la inmortalidad protegen al jugador.")
