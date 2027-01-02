"""El auxilio mental no cambia la custodia, las tareas ni el dueño de los objetos."""
from . import alianza_alienigena as AA, banda_propia as BP, ciclo_epocas, contactos_vivos as CV
from . import escolta_alienigena as EA, espiritu_estado as ES, estado_infancia
from . import estres_personas as EP, identidad_prision as IP, justicia_npc, mente
from . import necesidades_npc as N, nucleo_banda as NB, nucleo_estado as NE
from . import nucleo_espiritu as NS, posesion_estado, sistemas, karma_vidas
from .i18n import tr


def _destino(p, m):
    """Busca un único cuerpo vivo, también si el menú pausó un interior."""
    if (not CV.disponible_nucleo(p, m) or not ES.puede_actuar(p) or p.transicion
            or posesion_estado.activa(p) or estado_infancia.activa(p)
            or p.j.salud <= 0 or NE.identidad(p, p.j) == m["cuerpo"]):
        return None
    gente = NS._actores(p, m["cuerpo"])
    sala = getattr(p, "_combate_interior", None)
    # N.actores omite tanto a los muertos como a los aliados vivos que aún
    # están en el suelo con salud cero. No usar su última copia en ninguno.
    for grupo in (p.personas, getattr(sala, "gente", ())):
        gente += [q for q in grupo if q not in gente and NE.identidad(p, q) == m["cuerpo"]]
    if len(gente) > 1:
        return None
    if gente:
        q = gente[0]
        caido = q.tipo == "aliado" and q.salud == 0 and p.sis.heridos.noqueado(q)
        if (q.muerto or getattr(q, "desaparecido", False) or not (N.humano(q) or caido)
                or m.get("necesidades_id") not in (None, getattr(q, "necesidades_id", None))):
            return None
        return q, None
    filas = NS._filas(p, m)
    if len(filas) > 1:
        return None
    fila = None
    if filas:
        fila = filas[0][1]
        if not NS.instantanea(p, fila):
            return None
    elif m.get("prision_id"):
        r = IP.expediente(p, m["prision_id"])
        if r.get("cuerpo") is m["vida"]:
            fila = r
    elif m["id"] in AA.estado(p).get("miembros", {}).values():
        r = m.get(EA.TAG)
        if (isinstance(r, dict) and isinstance(r.get("cuerpo"), dict)
                and r["cuerpo"].get("necesidades_id") == m.get("necesidades_id")
                and NE.identidad(p, r["cuerpo"].get("ciclo_vida")) == m["cuerpo"]):
            fila = r
    if fila and (fila.get("muerto") or fila.get("desaparecido") or
                 "salud" in fila and NS._num(fila["salud"]) <= 0):
        return None
    return None, fila


def _acompanar(p, m, q):
    """Solo se llama al aliado elegido y solo por su vía de escolta habitual."""
    if (m.get("prision_id") or NE.espiritual(p, m["vida"]) or ES.en_espiritu(p)
            or p.j.veh or not AA._calle(p) or p.mundo.tipo not in ("ciudad", "pueblo")
            or not p.mundo.transitable(*p.pos())):
        return False
    if q is not None and (q not in p.personas or not EA._disponible(p, q) or N.oculto(p, q)
                          or justicia_npc.sometido(p, q) or getattr(q, "prision_id", None)):
        return False
    a = AA.estado(p)
    if m["id"] in a.get("miembros", {}).values():
        if EA.llamar(p, m["id"]) is None:
            return False
        if m["id"] not in a["escoltas"]:
            a["escoltas"].append(m["id"])
        return True
    if not m.get("banda") or not p.j.banda:
        return False
    f = next((f for f in p.j.banda_gente if NE.banda(p, f) is m), None)
    if (not f or f.get("detenido") or f.get("det") or f.get("baja", 0) >= p.dia
            or p.bp_tarea(f)[0] not in ("", "acompanar", "escoltar")):
        return False
    presentes = sistemas.miembros_presentes(p)
    if q is not None:
        return q in presentes and not (q.puesto or q.espera)
    if (len(presentes) >= BP.AJ.entero("acompanan_max")
            or any(getattr(a, "bid", None) == f["id"] for a in presentes)):
        return False
    return NB.llamar(p, f) is not None


def _estabilizar(p, m, q, fila):
    if NE.espiritual(p, m["vida"]):
        return False
    if q is not None:
        referencia = p.salud_max_aliado(q) if q.tipo == "aliado" else N.salud_referencia(p, q)
        if q.salud < referencia / 2:
            q.salud = referencia / 2
            if q.tipo == "aliado" and p.sis.heridos.noqueado(q):
                p.sis.heridos.paso(q, 0.)
            return True
    elif fila and "salud" in fila:
        equipo = fila["cuerpo"].get("equipo_especial") or {}
        referencia = NS._num(equipo.get("salud_sin_lesion"), 50.)
        if fila["salud"] < referencia / 2:
            fila["salud"] = referencia / 2
            return True
    return False


def _aliviar(p, vida):
    if ciclo_epocas.vigente(p, cuerpo=vida):
        return EP.aliviar_actividad(p, EP.preparar_alivio(p, vida))
    # En una época pausada no se actualizan relojes de vida ni rutinas sociales.
    # Solo se descuenta la sesión de apoyo solicitada al cuerpo ya validado.
    d = vida.get("estres_social")
    if isinstance(d, dict) and NS._num(d.get("estres")) > 0:
        antes = d["estres"]
        d["estres"] = max(0., antes - max(0., mente.AJE("terapia_alivio")))
        return antes - d["estres"]
    return 0.


def enviar_carino(p, m):
    if _destino(p, m) is None:
        return tr("Esa persona ya no está disponible para hablar.")
    if _aliviar(p, m["vida"]):
        karma_vidas.socorro(p)
    EP.aliviar_actividad(p, EP.preparar_alivio(p))
    p.cambiar_animo(6)
    return tr("Envías cariño a {n} por telepatía. Te responde con un abrazo mental. Seguís juntos a cualquier distancia.").format(n=m["nombre"])


def ayuda_jugador(p, m):
    destino = _destino(p, m)
    if destino is None:
        return tr("Esa persona ya no está disponible para hablar.")
    texto = tr("{n} te presta apoyo por telepatía.").format(n=m["nombre"])
    atendido = False
    if not ES.en_espiritu(p):
        sangra = p.sis.heridas.st().sangra > 0
        if sangra:
            p.sis.heridas.curar()
        if sangra or p.j.salud < p.j.salud_max / 2:
            p.j.salud = max(p.j.salud, p.j.salud_max / 2)
            atendido = True
            texto += tr(" Tu estado se ha estabilizado.")
    if EP.aliviar_actividad(p, EP.preparar_alivio(p)):
        atendido = True
        texto += tr(" Tu estrés ha disminuido.")
    if atendido:
        karma_vidas.socorro(p, m["vida"])
    if _acompanar(p, m, destino[0]):
        texto += tr(" Te acompaña como escolta.")
    return texto


def ayudar_miembro(p, m):
    destino = _destino(p, m)
    if destino is None:
        return tr("Esa persona ya no está disponible para hablar.")
    texto = tr("Prestas apoyo a {n} por telepatía.").format(n=m["nombre"])
    atendido = _estabilizar(p, m, *destino)
    if atendido:
        texto += tr(" Su estado se ha estabilizado.")
    if _aliviar(p, m["vida"]):
        atendido = True
        texto += tr(" Su estrés ha disminuido.")
    if atendido:
        karma_vidas.socorro(p)
    return texto
