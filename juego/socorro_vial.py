"""El conductor conserva el encargo. Los paquetes no son objetos sueltos ni botín."""
import math
import uuid

from . import epocas, equipo_especial as E, justicia_npc as J, mundo as M
from . import necesidades_npc as N, recados, traje_sigilo_estado as TS, vehiculos_delincuentes as VD
from .i18n import tr
from . import karma_vidas


def identidad(v):
    if not getattr(v, "_rv_id", None):
        v._rv_id = uuid.uuid4().hex
    return v._rv_id


def conductor(p, v):
    return VD.conductor(p, v)


def disponible(p, q):
    return (q is not None and q.tipo == "civil" and not q.tag and N.humano(q)
            and not getattr(q, "veh", None) and not getattr(q, "hostil", False)
            and not TS.activo(p, q) and J._despierto(p, q)
            and not p.sis.rutinas_vehiculos.reserva_trayecto(q)
            and not (q.necesidades_npc or {}).get("fase"))


def buscar_civil(p, ident):
    return next((q for q in p.personas if ident and isinstance(getattr(q, "equipo_especial", None), dict)
                 and q.equipo_especial.get("id_fuente") == ident), None)


def voluntario(s, xy):
    p, d = s.p, s.estado()
    reservados = {(d.get(k) or {}).get("civil") for k in ("senal", "encargo")}
    return next((q for q in p.personas if q.dist(*xy) <= 32 and disponible(p, q)
                 and E.fuente_id(q) not in reservados), None)


def averiado(v):
    return (not v.muerto and v.salud > 0 and v.ardiendo < 0 and not getattr(v, "volando", False)
            and any(getattr(v, k, False) for k in ("motor_roto", "rv_averiado", "pinchada", "reventada",
                                                    "seco", "_rv_servicio")))


def _vecino(p, v):
    q = conductor(p, v)
    if q:
        return E.fuente_id(q), q.nombre, getattr(q, "genero", "h")
    # El tráfico genérico no lleva una Persona a bordo. Asocia un único vecino
    # de la agencia a la matrícula, sin inventar un testigo o un sospechoso.
    ident = identidad(v)
    nombres = recados.AJ.lista("vecinos") or ["Remedios|m"]
    vecino = recados.vecino_de(nombres[sum(map(ord, ident)) % len(nombres)])
    return ident, vecino["nombre"], vecino["genero"]


def _civil(p, v):
    return (v is not p.j.veh and v.ia in ("trafico", "rutina") and not v.tag and not v.muerto
            and v.ardiendo < 0 and not v.hostil and not getattr(v, "remolcado_por", None)
            and not getattr(v, "volando", False) and not TS.activo(p, v)
            and not v.modelo.get("barco") and not v.modelo.get("ferroviario")
            and v.modelo.get("id") not in ("ambulancia", "bomberos", "grua"))


def roce(s, v, fuerza):
    p = s.p
    if not _civil(p, v) or v.salud < .6 * v.salud_max or TS.activo(p) or p.sis.mascaras.nombre_callado():
        return
    d = s.estado(True)
    vecino, nombre, _ = _vecino(p, v)
    if d.get("roce") or vecino in d.get("recuerdos", {}):
        return
    d["roce"] = {"vecino": vecino, "nombre": nombre, "coche": identidad(v), "seg": 35.,
                 "importe": max(1, math.ceil(fuerza * 6))}
    s.avisar(tr("Roce leve con {nombre}. Puedes hablar en Ayuda vecinal.").format(nombre=nombre))


def _coche(p, r):
    return next((v for v in p.vehiculos if getattr(v, "_rv_id", "") == r["coche"]
                 and _civil(p, v) and _vecino(p, v)[0] == r["vecino"]), None)


def _recordar(s, r, amable):
    d = s.estado()
    del d["roce"]
    memoria = d.setdefault("recuerdos", {})
    if len(memoria) >= 32:
        memoria.pop(next(iter(memoria)))
    memoria[r["vecino"]] = {"amable": amable, "lejos": False, "nombre": r["nombre"]}


def resolver(s, r, decision):
    if not s.calle() or s.estado().get("roce") is not r:
        return ""
    p = s.p
    v = _coche(p, r)
    if decision == "irse" or not v or v.dist(*p.pos()) > 25 or v.salud < .6 * v.salud_max:
        _recordar(s, r, False)
        return tr("Cada cual sigue su camino.")
    if decision == "pagar":
        if p.j.dinero < r["importe"] or not p.pagar(r["importe"]):
            return tr("Te falta efectivo para la reparación.")
        v.salud = min(v.salud_max, v.salud + r["importe"] / 6 * 1.4)
    _recordar(s, r, True)
    karma_vidas.registrar(p)
    if decision == "pagar":
        return tr("Aceptan tu ayuda con la reparación.")
    if decision == "salud":
        return tr("Te interesas por su salud. Te agradecen que hayas parado.")
    return tr("Aceptan tus disculpas. El incidente queda zanjado entre los dos.")


def _reencuentro(s, d):
    p = s.p
    memoria = d.get("recuerdos")
    if not memoria or not s.calle() or TS.activo(p) or p.sis.mascaras.nombre_callado():
        return
    presentes = set()
    for v in p.vehiculos:
        if not _civil(p, v) or v.dist(*p.pos()) > 32:
            continue
        q = conductor(p, v)
        ident = E.fuente_id(q) if q else getattr(v, "_rv_id", "")
        if ident not in memoria:
            continue
        presentes.add(ident)
        r = memoria[ident]
        if not r["lejos"] or v.dist(*p.pos()) > 15:
            continue
        if not r.get("saludo"):
            r["saludo"] = True
            s.avisar((tr("{nombre} te reconoce y te saluda.") if r["amable"] else
                      tr("{nombre} te reconoce y mantiene las distancias.")).format(
                      nombre=r["nombre"]))
        if not r["amable"] and v.ia == "trafico" and _se_acerca(v, p.pos()):
            s.roles.setdefault(v, "distancia")
    for k, r in memoria.items():
        if k not in presentes:
            r["lejos"] = True


def ubicacion(p, r):
    x, y = p.pos()
    dx, dy = r["x"] - x, r["y"] - y
    return dict(n=round(math.hypot(dx, dy)), rumbo=M.cardinal(M.rumbo_a(dx, dy)))


def encargo(s, v):
    p = s.p
    if not _civil(p, v) or not recados.activo(p):
        return
    d = s.estado(True)
    if d.get("encargo") or identidad(v) in d.get("atendidos", ()):
        return
    l = p.rcd_lugar_azar(["tienda", "casa", "comida"])
    if not l or not epocas.de_aqui(p, l) or l.mapa != p.mundo.id or epocas.motivo_destino(p, l):
        return
    vecino, nombre, genero = _vecino(p, v)
    r = d["encargo"] = {"vecino": vecino, "nombre": nombre, "genero": genero, "coche": identidad(v), "lugar": l.id,
                        "x": v.x, "y": v.y, "fase": "oferta", "seg": 24., "hechos": 0}
    d["atendidos"] = (d.get("atendidos", []) + [r["coche"]])[-48:]
    s.avisar(tr("Avería de {nombre}. Hay tres paquetes pendientes en Ayuda vecinal.").format(
        nombre=nombre), (v.x, v.y))


def _delegar(s, r):
    r.update(fase="relevo", seg=6., civil=None)
    q = voluntario(s, (r["x"], r["y"]))
    if q:
        r.update(civil=E.fuente_id(q), ayudante=q.nombre)


def prestar(s, r, accion):
    p, d = s.p, s.estado()
    if not s.activo() or d.get("encargo") is not r:
        return ""
    if accion == "relevo" and r["fase"] in ("oferta", "reparto"):
        _delegar(s, r)
        return tr("Se ha pedido un relevo para lo que falta.")
    if not s.calle() or not recados.activo(p):
        return ""
    l = p.lugares.get(r["lugar"])
    if not l or l.mapa != p.mundo.id or epocas.motivo_destino(p, l):
        return ""
    if accion == "aceptar" and r["fase"] == "oferta":
        if math.dist(p.pos(), (r["x"], r["y"])) > 18:
            return tr("Acércate al vehículo para recoger los paquetes.")
        r.update(fase="reparto", seg=180.)
        return tr("Carga recogida. Lleva los tres paquetes a {lugar}.").format(lugar=l.nombre)
    if accion == "gps" and r["fase"] == "reparto":
        p.gps_a_lugar(l, elegido=True)
        return l.nombre
    if accion != "entregar" or r["fase"] != "reparto":
        return ""
    if math.dist(p.pos(), (l.x, l.y)) > 16:
        return tr("Entrega en {lugar}. Acércate un poco más.").format(lugar=l.nombre)
    r["hechos"] += 1
    if r["hechos"] < 3:
        return tr("Paquete entregado. Faltan {n}.").format(n=3-r["hechos"])
    del d["encargo"]
    d["mensaje"] = dict(nombre=r["nombre"], genero=r["genero"], seg=8.)
    s.publicar("vecino", p.j.nombre)
    karma_vidas.registrar(p)
    p.dar_dinero(45)
    return tr("Reparto terminado. Has cobrado 45 euros.")


def _turno(s, d, dt):
    p = s.p
    aviso = d.get("mensaje")
    if aviso:
        aviso["seg"] -= dt
        if aviso["seg"] <= 0:
            del d["mensaje"]
            plantilla = next((r for r in recados.RECADOS if r["tipo"] == "llevar"), None)
            if plantilla and recados.activo(p):
                p.rcd()["ofertas"].append({"id": plantilla["id"], "vecino": {"nombre": aviso["nombre"], "genero": aviso["genero"]},
                                           "euros": int(plantilla.get("pago_min", 20)), "dia": p.dia})
                s.avisar(tr("{nombre} te ofrece otro turno en los recados del barrio.").format(nombre=aviso["nombre"]))
    r = d.get("encargo")
    if not r:
        return
    r["seg"] -= dt
    if r["fase"] == "relevo":
        if r["civil"] and not disponible(p, buscar_civil(p, r["civil"])):
            _delegar(s, r)
        elif r["seg"] <= 0:
            r["hechos"] += 1
            r["seg"] = 6.
            if r["hechos"] == 3:
                del d["encargo"]
                if r["civil"] and (q := buscar_civil(p, r["civil"])) is not None:
                    karma_vidas.registrar(p, q)
                s.publicar("vecino", r["ayudante"]) if r["civil"] else s.publicar("servicio")
    elif r["seg"] <= 0 or r["fase"] == "oferta" and not _coche(p, r):
        _delegar(s, r)


def _se_acerca(v, xy):
    dx, dy = M.DIRS[v.dir]
    return (xy[0] - v.x) * dx + (xy[1] - v.y) * dy > 0


def _paso(s, v, cerca):
    p, xy = s.p, (v.x, v.y)
    d = s.estado(True)
    cola = d.get("cola")
    if not cola or cola["coche"] != identidad(v):
        # La granja de Villaseca tiene la puerta en la cooperativa agrícola.
        granja = any((l.id == "vs_cooperativa" or l.tipo == "granja") and v.dist(l.x, l.y) < 40
                     for l in p.mundo.lugares.values())
        cola = d["cola"] = {"coche": identidad(v), "aviso": False, "animal": bool(granja), "seg": 8.}
    urgencia = any(o.ia == "ambulancia" and not o.muerto and o.dist(*xy) < 40 for o in p.vehiculos)
    for i, o in enumerate(cerca[:3]):
        rol = ("aviso", "desvio", "ayuda")[i]
        s.roles[o] = "apartarse" if urgencia else rol
        if rol == "aviso" and not cola["aviso"] and s.puede_oir():
            cola["aviso"] = True
            o.t_claxon = p.t + 12.
            s.avisar(tr("Tráfico detenido al {rumbo}. Se prepara un desvío.").format(
                rumbo=M.cardinal(M.rumbo_a(v.x - p.pos()[0], v.y - p.pos()[1]))), xy, o.modelo.get("claxon", "claxon"))
        if rol == "ayuda" and getattr(v, "_rv_servicio", None):
            v.rv_asistencia = min(v.rv_asistencia, 8.)
    if urgencia:
        for o in cerca[3:]:
            s.roles[o] = "apartarse"
    if cola["animal"]:
        s.roles.update({o: "distancia" for o in cerca if not urgencia})


def despejar(s, cola):
    if not s.calle() or s.estado().get("cola") is not cola or not cola["animal"]:
        return ""
    v = next((o for o in s.p.vehiculos if getattr(o, "_rv_id", None) == cola["coche"]), None)
    if not v or v.dist(*s.p.pos()) > 30:
        return ""
    cola["animal"] = False
    return tr("Llamas al granjero. El animal reconoce su voz y se aparta del cruce.")


def actualizar(s, dt):
    p, d = s.p, s.estado()
    s.roles.clear()
    _turno(s, d, dt)
    r = d.get("roce")
    if r:
        r["seg"] -= dt
        v = _coche(p, r)
        if r["seg"] <= 0 or not v or v.dist(*p.pos()) > 25 or v.salud < .6 * v.salud_max:
            _recordar(s, r, False)
        elif v.ia == "trafico":
            s.roles[v] = "hablar"
    _reencuentro(s, d)
    cola = d.get("cola")
    if cola and cola["animal"]:
        cola["seg"] -= dt
        if cola["seg"] <= 0:
            cola["animal"] = False
            s.avisar(tr("El granjero ha calmado al animal y ha despejado el cruce."))
    candidatos = [v for v in p.vehiculos if _civil(p, v) and (averiado(v) or v.t_parado > 5)]
    for v in candidatos:
        if averiado(v):
            encargo(s, v)
    obstruccion = next((v for v in candidatos if averiado(v)), None)
    if obstruccion is None and s.calle() and s.j.veh and abs(s.j.veh.vel) < .5 and candidatos:
        obstruccion = s.j.veh
    if obstruccion:
        xy = (obstruccion.x, obstruccion.y)
        cerca = sorted((o for o in p.vehiculos if o is not obstruccion and o.ia == "trafico"
                        and o.dist(*xy) < 28 and _civil(p, o) and o not in s.roles
                        and _se_acerca(o, xy)), key=lambda o: o.dist(*xy))
        if cerca:
            _paso(s, obstruccion, cerca)
            return
    if d.pop("cola", None):
        s.publicar("despejado")


def desvio(p, v, i, j):
    """En el cruce usa una salida lateral legal sin cortar el paso al que viene de frente."""
    opciones = p._validas(v, i, j)
    for d in ((v.dir + 1) % 4, (v.dir - 1) % 4):
        if d in opciones and (d == (v.dir + 1) % 4 or not p._viene_de_frente(v)):
            return d
    return p._decidir_trafico(v, i, j)
