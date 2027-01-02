"""Ayuda en la calle y en interiores. Una influencia fantástica tiene causa propia."""
import random

from . import aprender_estrella as AE, cabildos, choques_cabildo, estres_personas as EP, justicia_npc
from . import hechiceros_npc, mente, necesidades_npc as N, nucleo_estado as NE, pacifismo, posesion_estado
from . import karma_vidas as K, ultratumba as U
from .i18n import tr

_AZAR = random.Random()


def _habilitado(p, caso):
    if not N.activo(p):
        return False
    if caso == "revision":
        return choques_cabildo.activo(p)
    if caso == "espiritu":
        return p.cfg["influencias_hostiles"] and not pacifismo.activo(p)
    return caso in ("grito", "fragmentos") and p.cfg["crisis_cotidianas"]


def tipo(p, q):
    d = getattr(q, "crisis_cotidiana", None) or {}
    caso = d.get("tipo")
    return caso if caso and _habilitado(p, caso) and N.humano(q) and not hechiceros_npc.maldad_voluntaria(p, q) else ""


def _disponible(p, q):
    return (N.humano(q) and q.activo and not q.hostil and q.estado not in ("huye", "ataca")
            and q.tipo != "animal" and not getattr(q, "de_mision", False)
            and getattr(q, "tag", None) != "ronda_cabildo"
            and not any(getattr(q, k, None) for k in
                        ("veh", "rehen", "reducido", "inconsciente", "ko", "dormido", "t_gas", "paseo_agua"))
            and (q.necesidades_npc or {}).get("fase") != "cuidado"
            and not posesion_estado.controlado(p, q) and not NE.espiritual(p, q)
            and not hechiceros_npc.maldad_voluntaria(p, q))


def _aqui(p, q):
    s = getattr(p, "_combate_interior", None)
    if s:
        return q in s.posiciones and (q in s.gente or q in s.visitantes)
    return (not p.interior and q in p.personas and getattr(q, "mapa", p.mundo.id) == p.mundo.id
            and not N.oculto(p, q))


def _protegido(p, q):
    return NE.miembro(p, q) or NE.protegido_en_prision(p, q) or NE.compartido(p, q, "invencible")


def _avisar(p, q, texto, **campos):
    if p.cfg["avisos_ayuda"] and _aqui(p, q) and q.dist(*p.pos()) <= 25:
        p.decir(texto.format(n=q.nombre, **campos), prioridad="secundario")


def en_silencio(p, q):
    """La reserva es propia del episodio, independiente de diagnósticos y conducta."""
    return bool((getattr(q, "crisis_cotidiana", None) or {}).get("en_silencio")
                and tipo(p, q) in ("grito", "fragmentos") and not NE.miembro(p, q))


def ofrecer(p, q):
    """La decisión se conserva hasta que concluya este episodio, incluso al recargar."""
    if not en_silencio(p, q) or AE.decision(p, q) == "ninguna":
        return ""
    d = q.crisis_cotidiana
    if d.get("ofrecido"):
        return ""
    d["ofrecido"] = True
    if d.get("preferencia") == "espacio":
        return tr("{n} te dice «Ahora no, gracias». Le das espacio.").format(n=q.nombre)
    if d.get("preferencia") == "compania":
        d["acompanada"] = True
        EP.sumar_npc(p, q, -mente.AJE("terapia_alivio"))
        K.registrar(p, acto="ayuda")
        return tr("{n} te pide que te quedes un rato. Le haces compañía.").format(n=q.nombre)
    return ""


def iniciar(p, q, caso, *, espontaneo=False, enlace=None):
    if (caso == "revision" or not _habilitado(p, caso) or not _disponible(p, q) or not _aqui(p, q)
            or tipo(p, q) or caso == "espiritu" and _protegido(p, q)):
        return False
    q.crisis_cotidiana = {"tipo": caso, "minutos": 0.}
    if espontaneo and caso in ("grito", "fragmentos") and not AE.decision(p, q) and not NE.miembro(p, q) and _AZAR.randrange(4) == 0:
        q.crisis_cotidiana.update(en_silencio=True, preferencia=_AZAR.choice(("apoyo", "compania", "espacio")))
        _avisar(p, q, tr("{n} parece angustiarse en silencio. Puedes ofrecerle compañía en Peticiones de ayuda."))
        return True
    if caso == "espiritu":
        q.crisis_cotidiana["origen"] = enlace or U.origen(p)
        if enlace:
            q.crisis_cotidiana["enlace"] = True
    if caso == "grito":
        frase = tr("{n} grita: ¡Necesito un momento! ¿Puede quedarse alguien conmigo?")
    elif caso == "fragmentos":
        frase = tr("{n} habla a fragmentos: El reloj… las calles se doblan… ¿Me ayudas a llamar a alguien?")
    else:
        frase = tr("{n} pide ayuda. Un espíritu hostil le ordena atacar y está tomando el control.")
    if AE.decision(p, q) not in ("ninguna", "aprendida"):
        _avisar(p, q, frase + " " + tr("Abre Peticiones de ayuda en el inventario."))
    return True


def _golpe(p, q, gente):
    # La agresión es del espíritu, nunca una consecuencia de la salud de la persona.
    if not _disponible(p, q) or _protegido(p, q) or q not in p.personas:
        return
    if q.crisis_cotidiana.get("enlace"):
        # El golpe lo da la sombra. No inculpar a su huésped ni provocar represalias.
        if q.dist(*p.pos()) <= 2.5 and justicia_npc.linea_visible(p, q, p.j):
            _avisar(p, q, tr("El espíritu obliga a {n} a dar un golpe a {otra}."), otra=p.j.nombre)
            p.danar_jugador(4, (q.x, q.y))
        return
    for otra in gente:
        if (otra is q or otra not in p.personas or q.dist(otra.x, otra.y) > 2.5
                or not _aqui(p, otra) or not _disponible(p, otra) or _protegido(p, otra)
                or not justicia_npc.linea_visible(p, q, otra)):
            continue
        p.herir_por_otro(otra, 4, q)
        _avisar(p, q, tr("El espíritu obliga a {n} a dar un golpe a {otra}."), otra=otra.nombre)
        return


def _patrulla(p, q):
    if (not p.cfg["intervencion_patrullas"] or not choques_cabildo.activo(p)
            or pacifismo.activo(p) or p.interior or getattr(p, "_combate_interior", None)):
        return ""
    d = cabildos.consultar(p)
    if not d.get("activa") or not d.get("guerra") or d.get("tregua") or _protegido(p, q):
        return ""
    rondas = p.sis.cabildos.rondas
    cercanas = []
    for grupo in ("inquisicion", "psiquiatria"):
        if d.get("rondas", {}).get(grupo, {}).get("final"):
            continue
        agente = rondas.agente(d, grupo)
        if (agente and agente.dist(q.x, q.y) <= 6 and justicia_npc.linea_visible(p, agente, q)):
            cercanas.append((agente.dist(q.x, q.y), grupo))
    return min(cercanas)[1] if cercanas else ""


def _intervenir(p, q, grupo):
    # El expediente nunca se convierte en culpa, estrellas ni delitos de la víctima.
    pagada = _AZAR.random() < .35
    q.crisis_cotidiana = {"tipo": "revision", "via": grupo, "pagada": pagada, "minutos": 0.}
    EP.sumar_npc(p, q, 18 if pagada else 12, fuente="salud")
    if grupo == "inquisicion":
        texto = tr("La ronda acusa a {n} de brujería. Ignora su declaración de inocencia y exige una confesión.")
    else:
        texto = tr("La brigada usa una acusación falsa contra {n} para justificar un experimento sin consentimiento en el sanatorio.")
    if pagada:
        texto += " " + tr("Un recibo revela que alguien cobró por la denuncia.")
    _avisar(p, q, texto + " " + tr("Puedes solicitar una revisión independiente en Peticiones de ayuda."))


def _descanso(via):
    return {"via": via, "descanso": 360.}


def origenes(p):
    """Almas que ya están influyendo en alguna persona de la escena."""
    for q in N.actores(p):
        d = getattr(q, "crisis_cotidiana", None) or {}
        if d.get("tipo") == "espiritu" and d.get("origen"):
            yield d["origen"]


def liberar_enlace(p, clave):
    """Devuelve el control también si se acaba de desactivar la vida realista."""
    for q in N.actores(p):
        d = getattr(q, "crisis_cotidiana", None) or {}
        if d.get("enlace") and d.get("origen") == clave:
            q.crisis_cotidiana = _descanso("liberacion")


def _retirar(p, d):
    if d.get("enlace"):
        a = U.consultar(p).get("almas", {}).get(d.get("origen"), {})
        if a.get("enlace") == "posesion":
            a["enlace"] = "vinculo"


def apoyar_a_distancia(q, ficha, *, p=None):
    """Atiende también la petición conservada en una escena en pausa. No anula denuncias."""
    d = getattr(q, "crisis_cotidiana", None) if q is not None else ficha.get("crisis_cotidiana")
    if not isinstance(d, dict) or d.get("tipo") not in ("grito", "fragmentos", "espiritu"):
        return False
    if p is not None:
        _retirar(p, d)
    d.clear()
    d.update(_descanso("telepatia"))
    return True


def resolver(p, q, via="profesional", aliviar=True):
    caso = tipo(p, q)
    if not caso or via == "estrella" and AE.decision(p, q) in ("ninguna", "practica"):
        return False
    d = q.crisis_cotidiana
    if en_silencio(p, q) and (not d.get("ofrecido") or d.get("preferencia") != "apoyo"):
        return False
    if caso == "revision" and via == "estrella":
        if d.get("acompanada"):
            return False
        d["acompanada"] = True
    else:
        _retirar(p, d)
        q.crisis_cotidiana = _descanso(via)
    if aliviar and via in ("profesional", "estrella"):
        EP.sumar_npc(p, q, -mente.AJE("terapia_alivio"))
    return True


def rezar(p, q):
    caso = tipo(p, q)
    if caso in ("fragmentos", "grito", "espiritu") and AE.decision(p, q) == "aprendida":
        return AE.juntos(p, q)
    if not resolver(p, q, "estrella"):
        return ""
    if NE.miembro(p, q):
        K.socorro(p)
    else:
        K.registrar(p, acto="ayuda")
    if caso == "revision":
        return tr("Rezas las oraciones de la Estrella por {n}. Se siente acompañado. La denuncia aún necesita una revisión independiente.").format(n=q.nombre)
    if caso == "espiritu":
        return tr("Rezas las oraciones de la Estrella por {n}. El espíritu se retira y recupera el control.").format(n=q.nombre)
    return tr("Rezas las oraciones de la Estrella por {n}. Se tranquiliza y decide hablar con un profesional.").format(n=q.nombre)


def _avanzar(p, q, gente, tiempo):
    d = q.crisis_cotidiana
    if "descanso" in d:
        AE.por_su_cuenta(p, q, tiempo)
        d["descanso"] -= tiempo
        if d["descanso"] <= 0:
            del q.crisis_cotidiana
        return
    caso = tipo(p, q)
    if not caso or posesion_estado.controlado(p, q) or NE.espiritual(p, q):
        _retirar(p, d)
        del q.crisis_cotidiana
        return
    if caso != "revision" and AE.por_su_cuenta(p, q, tiempo, episodio=True) and q.crisis_cotidiana is not d:
        return
    antes = d["minutos"]
    if d.get("enlace"):
        a = U.consultar(p).get("almas", {}).get(d.get("origen"), {})
        if a.get("enlace") != "posesion" or _protegido(p, q) or not _disponible(p, q):
            resolver(p, q, "liberacion")
            return
    elif caso == "espiritu" and not U.influye(p, d.get("origen")):
        resolver(p, q, "liberacion")
        return
    d["minutos"] += tiempo
    presente = _aqui(p, q)
    if caso == "revision":
        if d["minutos"] >= 120:
            resolver(p, q)
            _avisar(p, q, tr("Una defensora consigue que se retire la acusación contra {n} y organiza una consulta independiente."))
        return
    if caso == "espiritu" and antes < 5 <= d["minutos"] and presente and tiempo < 30:
        _golpe(p, q, gente)
    if en_silencio(p, q):
        if d["minutos"] >= 30:
            q.crisis_cotidiana = _descanso("compania" if d.get("acompanada") else "pausa")
        return
    if not d.get("enlace") and 10 <= d["minutos"] < 30 and presente and _disponible(p, q) and (grupo := _patrulla(p, q)):
        _intervenir(p, q, grupo)
    elif d["minutos"] >= 30:
        resolver(p, q)
        _avisar(p, q, tr("{n} consigue hablar con el equipo de salud mental y recibe apoyo."))


def pasar(p, gente, tiempo):
    """Un encuentro nuevo como máximo por intervalo, sin ráfagas al saltar años."""
    if tiempo <= 0 or not N.activo(p):
        return
    for q in gente:
        if getattr(q, "crisis_cotidiana", None):
            _avanzar(p, q, gente, tiempo)
        else:
            AE.por_su_cuenta(p, q, tiempo)
    reloj = getattr(p, "_siguiente_crisis_calle", 10.) - tiempo
    p._siguiente_crisis_calle = reloj if reloj > 0 else 20.
    if reloj > 0 or tiempo >= 30 or p.j.veh or not p.app.pila or p.app.pila[-1] not in (p, getattr(p, "_combate_interior", None)):
        return
    # Dos sorteos independientes. Ninguno consulta discapacidad, enfermedad o diagnóstico.
    caso = ""
    if _habilitado(p, "espiritu") and (intento := _AZAR.random()) < .30 * U.presion(p):
        candidatos = [q for q in gente if q.dist(*p.pos()) <= 15 and not getattr(q, "crisis_cotidiana", None)
                      and _aqui(p, q) and _disponible(p, q) and not _protegido(p, q)
                      and intento < (.06 + .24 * K.riesgo(p, q)) * U.presion(p)]
        if candidatos:
            iniciar(p, _AZAR.choice(candidatos), "espiritu")
            return
    if _habilitado(p, "grito") and _AZAR.random() < .35:
        caso = _AZAR.choice(("grito", "fragmentos"))
    if caso:
        opciones = [q for q in gente if q.dist(*p.pos()) <= 15 and not getattr(q, "crisis_cotidiana", None)
                    and _aqui(p, q) and _disponible(p, q)]
        if opciones:
            iniciar(p, _AZAR.choice(opciones), caso, espontaneo=True)
