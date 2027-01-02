"""Amistad entre personas presentes. El jugador no paga ni recibe su confianza."""
import math
from collections import Counter

from . import ciclo_vida as C, cupo_vecinos, justicia_npc, necesidades_npc as N, nucleo_estado as NE
from . import estres_personas as EP, identidad_prision as IP, posesion_estado
from .i18n import tr


def confianza(p, invitante, q):
    """El vínculo pertenece a esta pareja de identidades, no a sus nombres visibles."""
    m = NE.ficha(p, invitante)
    cuerpo = getattr(q, "ciclo_vida", None) or {}
    if not m or invitante is q:
        return 0
    return cuerpo.get("amistades_nucleo", {}).get(m["id"], 0)


def _libre(p, q):
    if (not N.humano(q) or q.tipo not in ("civil", "policia", "banda", "aliado") or not q.activo
            or q.hostil or q.estado not in ("quieto", "pasea")
            or getattr(q, "mapa", None) not in (None, p.mundo.id) or N.oculto(p, q)
            or (getattr(q, "crisis_cotidiana", None) or {}).get("tipo")
            or any(getattr(q, k, None) for k in ("agresor", "provocado", "de_mision", "mision", "veh",
                                                 "rehen", "reducido", "dormido", "inconsciente", "ko",
                                                 "t_gas", "caida_cotidiana"))):
        return False
    vida = getattr(q, "ciclo_vida", None) or {}
    if any(vida.get(k) for k in ("muerto", "desaparecido", "pendiente")):
        return False
    if getattr(q, "prision_id", None):
        sala = getattr(p, "_combate_interior", None)
        return (hasattr(sala, "internos_moviles") and p.mundo is sala.mundo and sala.disponible(q)
                and not (q.necesidades_npc or {}).get("fase"))
    return N.disponible_para_servicio(p, q)


def _vecinos(p, cuerpos, presentes):
    """Primero los vecinos pacíficos, sin descartar los demás encuentros del barrio."""
    pacificos, otros = [], []
    for q in p.personas:
        ident = NE.identidad(p, q)
        if ident in presentes or (ident and cuerpos[ident] != 1) or not _libre(p, q):
            continue
        c = getattr(q, "ciclo_vida", None) or {}
        if p.sis.nucleo.acuerdo_alienigena(c) is False:
            continue
        if getattr(q, "prision_id", None) and not p.sis.nucleo.acepta(q):
            continue
        if getattr(q, "policia_pacifico", False) or c.get("vecino_pacifico") or c.get("oracion_estrella") == "aprendida":
            pacificos.append(q)
        else:
            otros.append(q)
    return pacificos, otros


def _de_turno(p, q):
    return (getattr(q, "puesto", None) is not None or getattr(q, "_cuidados_compartidos", False)
            or getattr(q, "prision_guardia", False) and IP.guardia_de_turno(p, getattr(q, "prision_id", None))
            or posesion_estado.controlado(p, q))


def _ausente(p, b, socios, amistades):
    # Con nueve anfitriones a la vez, expulsar al primero reiniciaría cada comida indefinidamente.
    cerca = {NE.identidad(p, q): q for q in socios if q.dist(b.x, b.y) <= 3}
    for ident in amistades:
        m = NE.miembros(p).get(ident) or {}
        q = cerca.get(m.get("cuerpo", ident))
        if (not q or not _libre(p, q) or _de_turno(p, q) or NE.espiritual(p, q)
                or not justicia_npc.linea_visible(p, b, q) or not justicia_npc.linea_visible(p, q, b)):
            return ident


def _compartir(p, a, b, comer):
    # La charla sucede en tiempo ya transcurrido. No usa el reloj ni la cartera del jugador.
    for q in (a, b):
        if comer and p.vida_realista():
            q.hambre = max(0., getattr(q, "hambre", 0.) - 45.)
            q.sed = max(0., getattr(q, "sed", 0.) - 18.)
        EP.aliviar_actividad(p, EP.preparar_alivio(p, q))
    texto = tr("{a} y {b} comparten una comida.") if comer else tr("{a} y {b} pasan un rato juntos.")
    return texto.format(a=a.nombre, b=b.nombre)


def paso(p, minutos):
    """Solo una charla cada cinco minutos. Dormir o saltar días no fabrica encuentros."""
    if (minutos <= 0 or not math.isfinite(minutos) or not NE.local(p) or not NE.miembros(p)
            or p.transicion or p.explosiones or p.vc_fuegos):
        return ""
    estado = p.sis.nucleo.estado()
    total = estado.get("minutos_invitacion", 0.) + minutos
    estado["minutos_invitacion"] = total % 5
    if total < 5:
        return ""

    cuerpos = Counter(NE.identidad(p, q) for q in N.actores(p))
    presentes = {m.get("cuerpo", k) for k, m in NE.miembros(p).items() if isinstance(m, dict) and m.get("id") == k}
    socios = [q for q in p.personas if (ident := NE.identidad(p, q)) in presentes and cuerpos[ident] == 1]
    if not socios:
        return ""
    turno = estado.get("turno_invitacion", 0) % len(socios)
    descartados = set()
    for grupo in _vecinos(p, cuerpos, presentes):
        if not grupo:
            continue
        for avance in range(len(socios)):
            i = (turno + avance) % len(socios)
            a = socios[i]
            if not _libre(p, a) or NE.espiritual(p, a):
                continue
            cerca = ((d, q) for q in grupo if q not in descartados and (d := a.dist(q.x, q.y)) <= 3)
            for _, b in sorted(cerca, key=lambda par: par[0]):
                # El cupo es común a todos los anfitriones. La visibilidad depende de cada pareja.
                if not cupo_vecinos.puede_socializar(p, b) or NE.estate(p, b):
                    descartados.add(b)
                    continue
                if not justicia_npc.linea_visible(p, a, b) or not justicia_npc.linea_visible(p, b, a):
                    continue
                resultado = _encuentro(p, a, b, socios)
                if resultado is not None:
                    estado["turno_invitacion"] = i + 1
                    return resultado
    estado["turno_invitacion"] = turno + 1
    return ""


def _encuentro(p, a, b, socios):
    """Devuelve None si se puede probar otra pareja. Una charla sin anuncio sí consume el turno."""
    # Al conocer al vecino se fija su identidad. Solo quedan sus últimos ocho vínculos.
    cuerpo = C.cuerpo(p, b)
    if NE.estate(p, b) or cuerpo.get("id") == NE.identidad(p, p.j):
        return None
    clave = NE.ficha(p, a)["id"]
    conoce = cuerpo.get("oracion_estrella") == "aprendida"
    if conoce and (_de_turno(p, a) or _de_turno(p, b)):
        return None
    encuentros = cuerpo.get("encuentros_estrella", {})
    etapa = encuentros.get(clave, 0)
    compartir = conoce and etapa < 2
    if compartir or not p.sis.nucleo.acepta(b):
        amistades = cuerpo.setdefault("amistades_nucleo", {})
        if len(amistades) >= 8 and clave not in amistades:
            anterior = _ausente(p, b, socios, amistades) if conoce else next(iter(amistades))
            if anterior is None:
                return None
            del amistades[anterior]
            encuentros.pop(anterior, None)
        amistades[clave] = min(100, amistades.pop(clave, 0) + 20)
        if compartir:
            # Una comida y un rato de compañía por vínculo, también si se conocían de antes.
            encuentros[clave] = etapa + 1
            cuerpo["encuentros_estrella"] = encuentros
            return _compartir(p, a, b, etapa == 0)
        if amistades[clave] < 100:
            return ""
    if p.sis.nucleo.agregar(b, invitante=a):
        return tr("{a} invita a {b}, que acepta unirse al núcleo leal.").format(a=a.nombre, b=b.nombre)
    return ""
