"""Una alarma de caída de escombros por punto. Quien ya salió no figura entre los expuestos."""
import math
from . import conservacion_urbana as CU, estado_redes as ER, nucleo_estado as NE
from . import necesidades_npc as NN, emergencias_edificios as EE
from .i18n import tr
from .menus import Opcion


def _en_calle(p, q):
    return (NN.humano(q) and getattr(q, "mapa", None) in (None, p.mundo.id)
            and not getattr(q, "volando", False) and getattr(q, "_visita_local", None) != "dentro"
            and not NN.dentro(p, q))


def _jugador(p):
    return (not getattr(p, "_combate_interior", None) and p.mundo.tipo not in ("interior", "recinto")
            and abs(p.vuelo_alt()) < 3 and not p.jus_preso())


def _en_radio(e, xy):
    return math.dist(xy, (e["x"], e["y"])) <= e["radio"]


def _aviso(p, segundos):
    p.son("alarma", cat="interfaz", vol=.55)
    p.decir(tr("Caen escombros. Aléjate del edificio o abre un refugio en Servicios urbanos. Quedan {n} segundos.").format(
        n=math.ceil(segundos)), True)


def aviso(p, evento, afectados):
    """Solo se exponen las personas presentes al inicio del derrumbe, nunca quienes acuden después."""
    if (not afectados or not CU.activo(p) or CU.protegida(p) or not CU.opcion(p, "emergencias_edificios")
            or p.mundo.tipo in ("interior", "recinto")):
        return
    claves = {k for k in afectados if not CU.salud(p, k)}
    if not claves:
        return
    d = CU.datos(p)
    caidas = d.setdefault("caidas", {})
    sitios = {CU.edif(l.id): (l.x, l.y) for l in CU.inmuebles(p) if CU.edif(l.id) in claves}
    for k in claves.intersection(ER.SITIOS):
        if k not in ("calzada", "rio", "orilla"):
            sitios[k] = ER.punto(p, k)
    radio = CU.regla(p, "radio", 12)
    segundos = CU.regla(p, "evacuacion", 30)
    personas = [q for q in p.personas if _en_calle(p, q)]
    alerta = False
    for k, (x, y) in sitios.items():
        if k in caidas:
            continue
        e = dict(x=x, y=y, evento=evento, radio=radio, resta=segundos, expuestos=[])
        e["jugador"] = _jugador(p) and _en_radio(e, p.pos())
        for q in personas:
            if not _en_radio(e, (q.x, q.y)):
                continue
            if not getattr(q, "necesidades_id", None):
                NN._preparar(p, q)
            e["expuestos"].append(str(q.necesidades_id))
        caidas[k] = e
        alerta |= e["jugador"]
    if alerta:
        _aviso(p, segundos)


def refugio(p, claves=None):
    caidas = CU._leer(p).get("caidas", {})
    claves = list(caidas if claves is None else claves)
    EE.refugio(p, claves)
    for k in claves:
        caidas.pop(k, None)


def opciones(p):
    caidas = CU._leer(p).get("caidas", {})
    if not caidas or not CU.activo(p) or not CU.opcion(p, "emergencias_edificios"):
        return []
    def abrir():
        if caidas is not CU._leer(p).get("caidas") or not caidas:
            return
        refugio(p)
        p.app.pila[-1].refrescar(False)
        p.decir(tr("Refugio abierto. Has puesto a salvo a la población amenazada por los derrumbes."), True)
    return [Opcion(tr("Abrir un refugio ante los derrumbes"), abrir,
                   ayuda=tr("Evita las víctimas por derrumbe si das el aviso a tiempo. El fuego directo sigue siendo peligroso."))]


def paso(p, dt):
    pendientes = CU._leer(p).get("caidas")
    if not pendientes or not CU.activo(p) or dt <= 0:
        return
    if CU.protegida(p) or not CU.opcion(p, "emergencias_edificios") or not CU.opcion(p, "danos_urbanos"):
        pendientes.clear()
        return
    jugador = aviso_final = False
    expuestos = {}
    for k, e in list(pendientes.items()):
        if CU.salud(p, k) > 0:
            del pendientes[k]
            continue
        antes = e["resta"]
        e["resta"] -= dt
        if e["jugador"] and (not _jugador(p) or not _en_radio(e, p.pos())):
            e["jugador"] = False
        if e["resta"] > 0:
            aviso_final |= e["jugador"] and antes > 10 >= e["resta"]
            continue
        del pendientes[k]
        jugador |= e["jugador"]
        for ident in e["expuestos"]:
            expuestos.setdefault(ident, []).append(e)
    if aviso_final:
        _aviso(p, min((e["resta"] for e in pendientes.values() if e["jugador"]), default=10))
    if expuestos:
        for q in list(p.personas):
            puntos = expuestos.pop(str(getattr(q, "necesidades_id", "")), None)
            if (puntos and _en_calle(p, q) and not NE.miembro(p, q) and not NE.espiritual(p, q)
                    and any(_en_radio(e, (q.x, q.y)) for e in puntos)):
                p.herir_por_otro(q, (100 + q.salud) * 100, None)
    if jugador and not p.transicion and _jugador(p) and not EE.control_protegido(p) and p.j.salud > 0:
        p.danar_jugador((p.j.salud + 100) * 100, p.pos(), causa={"tipo": "otro"})
