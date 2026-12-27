"""Favores personales y localización de señales de la Aurora."""
import math

from . import alianza_alienigena as AA, epocas, equipo_especial as E, mundo as M
from . import menus_taller_auxilio as talleres, socorro_vial as vial
from .i18n import tr


def recordar(s, clave, civil=None):
    """El rescate, no la afiliación al núcleo, da derecho a un solo favor."""
    p = s.p
    l = p.lugares.get(clave)
    if not l or clave not in AA.TRIPULACION:
        return
    d = s.datos(True).setdefault("favores", {})
    d.setdefault(clave, {"a": E.fuente_id(civil) if civil else "jugador", "usado": False, "mapa": l.mapa})
    r = s.estado().get("senal")
    if r and r["destino"] == clave:
        r["fase"] = "rescate"
        s.publicar("rescate", l.nombre)


def pendiente(s):
    p = s.p
    for k, f in s.datos().get("favores", {}).items():
        if (not f["usado"] and f["a"] == "jugador" and k in AA.TRIPULACION
                and epocas.epoca_mapa(p, f["mapa"]) == epocas.actual(p)):
            return k


def llamada(s):
    p, v = s.p, s.j.veh
    d = s.estado()
    f = d.get("llamada")
    if (f and f.get("piloto") == pendiente(s) and s.calle() and v and vial.averiado(v)
            and getattr(v, "_rv_id", None) == f["vehiculo"]):
        return f


def nombre(s, f):
    k = f["piloto"]
    return tr("{nombre} al habla. Me rescataste en {lugar}. ¿Necesitas transporte o indicaciones?").format(
        nombre=AA.TRIPULACION[k], lugar=s.p.lugares[k].nombre)


def destino(s, hospital=False):
    p = s.p
    if not hospital:
        l = talleres.taller_destino(p, *p.pos())
        if l and epocas.de_aqui(p, l):
            return l
    return min((l for l in p.mundo.lugares.values() if l.tipo == ("hospital" if hospital else "taller")
                and epocas.de_aqui(p, l)), key=lambda l: math.dist(p.pos(), (l.x, l.y)), default=None)


def responder(s, f, accion):
    if not f or llamada(s) is not f:
        return ""
    p, v = s.p, s.j.veh
    k = f["piloto"]
    d = s.estado()
    if accion == "esperar":
        f["espera"] = True
        return tr("Te espero. Vuelve a Ayuda vecinal cuando quieras.")
    if accion == "rechazar":
        d["rechazo"] = f["vehiculo"]
        del d["llamada"]
        return tr("De acuerdo. Hasta la próxima avería.")
    if not s.viaje() or abs(v.vel) > .5 or v.modelo.get("barco") or v.modelo.get("ferroviario"):
        return ocupado()
    l = destino(s, accion == "hospital")
    if l is None or epocas.motivo_destino(p, l):
        return tr("No hay un destino disponible en esta localidad.")
    if accion == "gps":
        p.gps_a_lugar(l, elegido=True)
        return direccion(p, l)
    if accion not in ("hospital", "taller"):
        return ""
    xy = p.mundo.punto_libre(l.x, l.y)
    if not p.mundo.transitable(*xy):
        return ocupado()
    s.datos()["favores"][k]["usado"] = True
    del d["llamada"]
    v.x, v.y = p.j.x, p.j.y = xy
    v.vel, v.aviso_cruce, v._truco_ruta_clave = 0., None, None
    for q in p.personas:
        if p._va_contigo(q) or q in getattr(v, "pasajeros", ()):
            q.x, q.y = xy
    if getattr(v, "remolque", None) and not v.remolque.muerto:
        p._vc_poner_detras(v, v.remolque)
    if v.canal:
        v.canal.mover(*xy)
    p.parar_paseo()
    p.cancelar_gps()
    p.cruce_act, p.lugar_act = p.mundo.cruce(*xy), p.lugar_cercano(7)
    p.son("teletransporte", cat="interfaz")
    return tr("{nombre} te lleva con tu vehículo hasta {lugar}.").format(
        nombre=AA.TRIPULACION[k], lugar=l.nombre)


def ocupado():
    return tr("Ahora no es seguro trasladarte. Termina tus tareas y detente en tierra firme.")


def direccion(p, l):
    x, y = p.pos()
    return tr("{nombre}, a {n} metros al {rumbo}.").format(
        nombre=l.nombre, n=round(math.hypot(l.x - x, l.y - y)), rumbo=M.cardinal(M.rumbo_a(l.x - x, l.y - y)))


def objetivo(s):
    p = s.p
    return next((p.lugares[k] for k in AA._pendientes(p)
                 if p.lugares[k].mapa == p.mundo.id and epocas.de_aqui(p, p.lugares[k])
                 and not epocas.motivo_destino(p, p.lugares[k])), None)


def buscar(s, l, accion):
    """La persona que escucha decide si sigue el pulso, pide indicaciones o delega."""
    p = s.p
    if not s.activo() or objetivo(s) is not l:
        return ""
    if accion == "texto":
        return direccion(p, l)
    if not s.viaje() or p.j.veh or p.nadando or p.guerra or p.j.estrellas:
        return ocupado()
    d = s.estado(True)
    if d.get("senal"):
        return ""
    r = dict(destino=l.id, fase=accion, demora=0., pulsos=0)
    if accion == "seguir":
        r["origen"] = list(p.pos())
        d["senal"] = r
        p.gps_a_lugar(l, elegido=True)
        r["gps"] = p.gps.get("nombre") if p.gps else None
        return direccion(p, l) + " " + tr("Sigue los pulsos. En Ayuda vecinal puedes regresar de inmediato.")
    if accion == "explorar":
        q = vial.voluntario(s, p.pos())
        r.update(demora=12., civil=E.fuente_id(q) if q else None)
        d["senal"] = r
        return tr("La Aurora envía a un explorador. Puedes seguir a lo tuyo.")
    return ""


def terminar(s, r, regresar=False):
    p = s.p
    if s.estado().get("senal") is not r:
        return ""
    if regresar:
        if not r.get("origen") or not s.viaje() or p.j.veh or p.nadando or p.guerra or p.j.estrellas:
            return ocupado()
        p.teletransportar(*r["origen"])
        p.son("teletransporte", cat="interfaz")
    if r.get("gps") and p.gps and p.gps.get("nombre") == r["gps"] and not p.mision:
        p.cancelar_gps()
    if r["fase"] == "seguir" and AA.estado(p).get("baliza") == r["destino"]:
        AA.estado(p).pop("baliza")
    del s.estado()["senal"]
    if regresar:
        return tr("Has vuelto al punto de partida.")
    return tr("Búsqueda cerrada.")


def _seguir(s, r, dt):
    p = s.p
    l = p.lugares.get(r["destino"])
    if l is None or l.mapa != p.mundo.id or not epocas.de_aqui(p, l):
        return
    if l.id not in AA._pendientes(p):
        r["fase"] = "senal"
        s.publicar("senal", l.nombre)
        return
    if r["fase"] == "explorar":
        r["demora"] -= dt
        if r["demora"] > 0:
            return
        q = vial.buscar_civil(p, r["civil"])
        if q is not None and vial.disponible(p, q):
            # No se otorgan confianza ni escolta por el rescate ajeno.
            AA.estado(p, True).setdefault("civiles", []).append(l.id)
            recordar(s, l.id, q)
            s.avisar(s.ultimo())
        else:
            s.publicar("senal", l.nombre)
            s.avisar(s.ultimo())
        del s.estado()["senal"]
        return
    if not s.viaje() or p.j.veh:
        return
    r["demora"] -= dt
    if AA._cerca(p, l.id):
        AA.estado(p, True)["baliza"] = l.id
    elif r["demora"] <= 0 and s.puede_oir():
        x, y = p.pos()
        dx, dy = l.x - x, l.y - y
        escala = 8. / max(1., math.hypot(dx, dy))
        p.son("notificacion", xy=(x + dx * escala, y + dy * escala), ref=8)
        r["pulsos"] = (r["pulsos"] + 1) % 3
        r["demora"] = .35 if r["pulsos"] else 7.


def actualizar(s, dt):
    p, v = s.p, s.j.veh
    d = s.estado()
    r = d.get("senal")
    if r and r["fase"] in ("seguir", "explorar"):
        _seguir(s, r, dt)
    a = AA.estado(p)
    if not (a.get("rescatados") or a.get("civiles")):
        return
    for k in a.get("rescatados", ()):
        if k not in s.datos().get("favores", {}):
            recordar(s, k)
    for f in s.datos().get("favores", {}).values():
        if f["usado"] or f["a"] == "jugador" or epocas.epoca_mapa(p, f["mapa"]) != epocas.actual(p):
            continue
        for coche in p.vehiculos:
            if coche is v or not vial.averiado(coche):
                continue
            civil = vial.conductor(p, coche)
            if civil and E.fuente_id(civil) == f["a"]:
                f["usado"] = True
                coche.rv_asistencia = 0.
                s.publicar("civil", civil.nombre)
                break
    if not v or not s.calle():
        return
    if not vial.averiado(v):
        d.pop("rechazo", None)
        d.pop("llamada", None)
        return
    piloto = pendiente(s)
    if not piloto or d.get("rechazo") == getattr(v, "_rv_id", "sin_id") or llamada(s):
        return
    d = s.estado(True)
    f = d["llamada"] = {"piloto": piloto, "vehiculo": vial.identidad(v)}
    s.avisar(nombre(s, f) + " " + tr("Abre Ayuda vecinal en el móvil."))
