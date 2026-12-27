"""Reacciones de testigos presenciales ante agresiones reiteradas en solitario."""
from . import calle, caos, charla, ciclo_vida, defensa_propia, denuncias_npc, gente
from . import justicia_npc as J, necesidades_npc as N, nucleo_estado as NE, posesion_estado, testigos
from .i18n import tr

UMBRAL = 3
VENTANA = 120.  # Segundos del mundo desde el primer ataque, sin prolongarla con cada golpe.


def reiniciar(p):
    p.__dict__.pop("_antichauvinismo", None)


def _genero(q):
    return getattr(q, "genero", None) or calle.genero_de(q)


def _persona(p, q):
    return (N.humano(q) and not N.oculto(p, q) and not NE.unidos(p, p.j, q)
            and not NE.espiritual(p, q) and q.tipo != "aliado"
            and not any(getattr(q, k, False) for k in ("de_banda", "inofensivo", "deportivo"))
            and getattr(q, "mapa", None) in (None, p.mundo.id))


def _testigo(p, q, victima, genero):
    if (q is victima or q.tipo not in ("civil", "policia") or q.tag is not None or not q.activo
            or q.tipo == "civil" and (_genero(q) != ("m" if genero == "h" else "h") or q.hostil)
            or q.estado == "sigue" or getattr(q, "puesto", None) is not None
            or any(getattr(q, k, False) for k in ("ko", "reducido", "rehen", "acecha", "caos_suelo",
                                                  "atrop_suelo", "prision_id", "_familia_id"))
            or not _persona(p, q) or not p.tm_disponible(q)
            or q.tipo == "policia" and not denuncias_npc._agente_valido(p, q)):
        return False
    # Hay que reconocer tanto al agresor como a la víctima, incluso con alcance ilimitado.
    return J._ve(p, q, p.j) and J._ve(p, q, victima)


def _opinion(q):
    f = charla.ficha(q)
    confianza = max(N._num(f.get("confianza")), N._num(f.get("lealtad")), N._num(getattr(q, "lealtad", 0)))
    valor = N._num(gente.caracter(f.get("caracter")).get("valor"))
    return confianza, valor


def _reaccion(p, genero, presentes):
    agente, defensores, informantes = None, [], []
    for q in sorted(presentes, key=lambda a: a.dist(*p.pos())):
        confianza, valor = _opinion(q)
        if q.tipo == "policia":
            if agente is None:
                agente = confianza, valor
        elif confianza < 40:
            if (valor >= .5 and len(defensores) < 2 and ciclo_vida.adulto(p, q)
                    and p.sis.salud_social.puede_combatir(q) and not q.necesidades_npc.get("fase")
                    and not p.sis.rutinas_vehiculos.reserva_trayecto(q)):
                defensores.append(q)
            else:
                informantes.append(q)
    for q in defensores:
        caos._atacar_tu(q, q.arma)
        p.voz_persona(q, "grito", vol=.9)
    if defensores:
        p.decir(tr("Has agredido a tres mujeres. Testigos de las agresiones se vuelven contra ti.") if genero == "m"
                else tr("Has agredido a tres hombres. Testigos de las agresiones se vuelven contra ti."))
    if not p.pol_local() or not p.mundo.policia or p.truco_sin_busqueda():
        return bool(defensores)
    motivo = tr("agresiones reiteradas por razón de género")
    if agente is not None:
        confianza, valor = agente
        # El cuerpo decide la respuesta al nivel de búsqueda y respeta una rendición.
        p.delito(6 if confianza < 40 and valor >= .6 else 2, motivo, siempre=True)
        return True
    if informantes and testigos.modo(p) != "no" and not p.sis.mascaras.te_tapa(2):
        caos._denuncia_luego(p, 2, motivo, informantes[0])
        return True
    return bool(defensores)


def ataque(p, victima):
    """Antes del daño ya aceptado. Una ráfaga contra una persona cuenta una sola vez."""
    if not p.cfg["antichauvinismo"] or not defensa_propia.local(p):
        reiniciar(p)
        return
    if (victima not in p.personas or not _persona(p, victima) or defensa_propia.legitima(p, victima)
            or getattr(victima, "agresor", False) and not getattr(victima, "provocado", False)
            or getattr(p, "_cm_autor_npc", None) is not None or getattr(p, "_dano_aliado", None) is not None
            or getattr(p, "_riesgo_sin_testigo", False) or posesion_estado.activa(p)
            or any((p.mision or {}).get("def", {}).get(k) for k in ("tutorial", "operacion_policial"))
            or p.de_servicio() and getattr(victima, "sospechoso", False)):
        return
    genero = _genero(victima)
    if genero not in ("h", "m"):
        return
    clave = (ciclo_vida.cuerpo(p)["id"], J._escena(p), genero)
    ahora = J._tiempo(p)
    r = getattr(p, "_antichauvinismo", None)
    if (not r or r["clave"] != clave or not 0 <= p.t - r["t"] < VENTANA
            or not 0 <= ahora - r["minuto"] < 60):
        r = p._antichauvinismo = dict(clave=clave, t=p.t, minuto=ahora, victimas=set(), testigos={}, avisado=False)
    ident = ciclo_vida.cuerpo(p, victima)["id"]
    if r["avisado"] or ident in r["victimas"]:
        return
    r["victimas"].add(ident)
    presentes = []
    vistos = set()
    for q in p.personas:
        if not _testigo(p, q, victima, genero):
            continue
        testigo = J._identidad(p, q)
        if testigo in vistos:
            continue
        vistos.add(testigo)
        n = r["testigos"][testigo] = r["testigos"].get(testigo, 0) + 1
        if n >= UMBRAL:
            presentes.append(q)
    if presentes:
        r["avisado"] = _reaccion(p, genero, presentes)
