"""Planes del núcleo: espera persistente sin inventar turnos ni duplicar citas."""
import math

from . import encuentros as E, nucleo_estado as NE, estadio, espectaculos
from .i18n import tr


def _numero(v, defecto=0.0):
    return float(v) if isinstance(v, (int, float)) and math.isfinite(v) else defecto


def _solapa(a, b, c, d):
    return a < d and c < b


def _recordatorios(p, desde, hasta):
    """La agenda personal repite citas diarias/semanales, no crea horas de empleo."""
    for r in p.j.agenda:
        if not isinstance(r, dict) or not isinstance(r.get("min"), (int, float)):
            continue
        inicio = _numero(r["min"])
        paso = {"diaria": 1440, "semanal": 7 * 1440}.get(r.get("repite"))
        if paso and inicio < desde:
            inicio += max(0, int((desde - inicio) // paso)) * paso
        for minuto in (inicio, inicio + paso) if paso else (inicio,):
            if _solapa(desde, hasta, minuto, minuto + 60):
                return True
    return False


def _ocupado(p, con, desde, hasta, plan):
    if int(desde) // 1440 <= p.dia:
        if p.trabajo or p.j.policia.get("turno"):
            return True
        if any(getattr(x, "_turno_manual", None) is x and x.vigente() for x in p.app.pila):
            return True
    for q in p.j.quedadas:
        if q is plan or q.get("estado", "pendiente") != "pendiente":
            continue
        if _solapa(desde, hasta, _numero(q.get("min")), _numero(q.get("min")) + 60):
            return True
    for pid, r in p.j.relaciones.items():
        otra = r.get("invitacion") if isinstance(r, dict) else None
        if pid != con and isinstance(otra, dict) and otra is not plan:
            minuto = _numero(otra.get("min"))
            if _solapa(desde, hasta, minuto, minuto + 60):
                return True
    return _recordatorios(p, desde, hasta)


def _abierto(p, lugar, minuto):
    h = E.horario_propio(p, lugar)
    if h is None and E.modo(p) == "todo" and lugar.id not in p.j.propiedades:
        h = E.horario_local(p, lugar)
    if h is None:
        return True
    abre, cierra, cerrados = h
    dia, hora = (int(minuto) // 1440 - 1) % 7, minuto % 1440
    if not E._en_franja(hora, abre, cierra):
        return False
    if (cierra < abre or cierra > 24) and hora < (cierra % 24) * 60:
        dia = (dia - 1) % 7
    return dia not in cerrados


def _fecha(p, minuto):
    # La marmota repite el mismo día de la semana, no el de mañana.
    return p.dia * 1440 + minuto % 1440 if p.truco("dia_marmota") else minuto


def revisar(p, con, plan):
    if NE.contacto(p, con) is None or not isinstance(plan, dict):
        return
    ahora = E.ahora(p)
    antes = _numero(plan.get("nucleo_reloj_ultimo"), ahora)
    plan["nucleo_reloj_ultimo"] = ahora
    if p.truco("dia_marmota") and ahora < antes:
        plan.pop("nucleo_revisar", None)
        if _numero(plan.get("min")) // 1440 > p.dia:
            plan["min"] = p.dia * 1440 + _numero(plan["min"]) % 1440
    if plan.get("nucleo_pendiente"):
        reprogramar(p, con, plan)


def siguiente(p, con, plan, desde=None):
    pers = p.persona_social(con)
    lugar = p.lug(plan.get("lugar"))
    act = next((a for a in E.planes(p) if a["id"] == plan.get("act")), None)
    miembro = NE.contacto(p, con)
    if (miembro is None or miembro.get("vida", {}).get("muerto") or miembro.get("vida", {}).get("desaparecido")
            or pers is None or lugar is None or act is None):
        return None
    ahora = E.ahora(p)
    inicio = max(ahora + 1, _numero(desde, ahora + 1))
    if estadio.es_plan(act) or espectaculos.es_plan(act):
        candidatos = [m for _, m in E.huecos_plan(p, pers, act) if m >= inicio]
    else:
        paso = max(1, E.AJ.entero("espera_minutos"))
        primero = int(math.ceil(inicio))
        candidatos = [primero] + list(range(int(math.ceil((primero + 1) / paso)) * paso,
                                           int(ahora + (2 if p.truco("dia_marmota") else 8) * 1440), paso))
    return next((minuto for minuto in candidatos if hueco(p, con, plan, minuto)), None)


def hueco(p, con, plan, minuto):
    pers, lugar = p.persona_social(con), p.lug(plan.get("lugar"))
    act = next((a for a in E.planes(p) if a["id"] == plan.get("act")), None)
    if pers is None or lugar is None or act is None:
        return False
    fin = minuto + max(1., _numero(act.get("horas"), 1.) * 60)
    puntos = list(range(int(minuto), int(math.ceil(fin)), 30)) + [fin - .001]
    return (not any(E._trabaja(p, pers, _fecha(p, t)) or not _abierto(p, lugar, _fecha(p, t)) for t in puntos)
            and not _ocupado(p, con, minuto, fin, plan))


def disponible(p, con, plan):
    if NE.contacto(p, con) is None:
        return True
    pers, lugar = p.persona_social(con), p.lug(plan.get("lugar"))
    ahora = E.ahora(p)
    return (pers is not None and lugar is not None and not E._trabaja(p, pers, ahora)
            and _abierto(p, lugar, ahora) and not _ocupado(p, con, ahora, ahora + 1, plan))


def reprogramar(p, con, plan):
    if NE.contacto(p, con) is None:
        return False
    ahora = E.ahora(p)
    plan["nucleo_reloj_ultimo"] = ahora
    if _numero(plan.get("nucleo_revisar")) > ahora:
        return True
    minuto = siguiente(p, con, plan)
    if minuto is None:
        plan["nucleo_pendiente"] = True
        plan["nucleo_revisar"] = ahora + 60
        return True
    plan.pop("nucleo_pendiente", None)
    plan.pop("nucleo_revisar", None)
    plan.update(min=minuto, avisado=False)
    anunciar(p, con, minuto)
    return True


def invitacion(p, relacion, plan):
    con = next((pid for pid, r in p.j.relaciones.items() if r is relacion), None)
    return bool(con and reprogramar(p, con, plan))


def anunciar(p, con, minuto):
    p.decir(tr("{nombre} conserva el plan contigo: ahora espera el día {dia} a las {hora}.").format(
        nombre=NE.contacto(p, con)["nombre"], dia=p.fecha_txt(int(minuto) // 1440),
        hora=E._hora(minuto)))


def confirmar(p, con, plan):
    if NE.contacto(p, con) is None:
        return False
    ahora = E.ahora(p)
    plan["nucleo_reloj_ultimo"] = ahora
    if _numero(plan.get("min")) > ahora and hueco(p, con, plan, plan["min"]):
        anunciar(p, con, plan["min"])
        return True
    return reprogramar(p, con, plan)
