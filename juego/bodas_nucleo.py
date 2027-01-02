"""Registro de matrimonios del núcleo. La pareja habitual conserva su ficha y su hogar."""
import math
import random

from . import afinidad_nucleo as AN, amistades, ciclo_vida as C, espiritu_estado, familia_cuidados, identidad_prision as IP
from . import cita_nucleo, contactos_vivos, embarque_pasaje, invitados_nucleo, nucleo_espiritu, vinculos_encuentros
from . import necesidades_npc, noches, nucleo_estado as NE, posesion_estado
from .i18n import tr
from .menus import Menu, Opcion


def _activo(p):
    return (NE.local(p) and p.vida_sentimental() and p.j.salud > 0 and not p.transicion
            and not posesion_estado.activa(p) and not espiritu_estado.en_espiritu(p) and C.adulto(p))


def conyuge(p, pid):
    if not isinstance(pid, str) or not pid:
        return False
    r = p.j.relaciones.get(pid) or {}
    return bool(r.get("compromiso") == "casados" and not r.get("sep")
                and (p.j.pareja == pid or r.get("boda_nucleo") and NE.contacto(p, pid)))


def otras_parejas(p, pid):
    """La primera relación puede seguir siendo la habitual aunque no haya boda."""
    claves = [p.j.pareja] if p.j.pareja and p.j.pareja != pid else []
    claves.extend(k for k in p.j.relaciones if k != pid and k != p.j.pareja and amistades.es_pareja(p, k))
    return claves


def _acuerdo(p, pid):
    r = p.j.relaciones.get(pid) or {}
    return all(f.get("acepta_otras_parejas", True) and f.get("acepta_otras_bodas", True)
               for f in (r, r.get("contacto") or {}, p.persona_social(pid) or {}))


def admite_pareja(p, pid, otras):
    miembro = amistades.miembro_nucleo(p, pid)
    if not miembro or not _activo(p) or miembro.get("social") != pid or not AN.compatible(p, pid=pid, m=miembro):
        return False
    perfil = _perfil(p, miembro, boda=False)
    r = p.j.relaciones.get(pid) or {}
    return bool(perfil and not r.get("sep") and not r.get("parentesco") and not r.get("solo_amigos")
                and all(f.get("interes", True) and f.get("quiere_pareja", True) for f in (perfil, r))
                and noches.atraccion_contacto(p, perfil)
                and (not otras or (_acuerdo(p, pid) and all(_acuerdo(p, k) for k in otras))))


def permite(p, pid, q=None, *, anfitrion=None):
    """La primera boda normal no pide entrar. Cada nuevo cónyuge sí debe haberse unido."""
    if not AN.compatible(p, q, pid=pid, m=NE.ficha(p, anfitrion) if anfitrion else None, boda=True):
        return False
    relacion = p.j.relaciones.get(pid) or {}
    fuentes = (relacion, relacion.get("contacto") or {}, getattr(q, "ficha", None) or {})
    if any(not f.get("quiere_casarse", True) or not f.get("interes", True) for f in fuentes):
        return False
    parejas = otras_parejas(p, pid)
    otros = [k for k, r in p.j.relaciones.items() if isinstance(r, dict) and r.get("compromiso") == "casados"]
    if pid in otros:
        return False
    if not otros and not parejas:
        return True
    if any(not f.get("acepta_otras_bodas", True) or not f.get("acepta_otras_parejas", True) for f in fuentes):
        return False
    if not (pid == p.j.pareja or NE.contacto(p, pid) or q is not None and NE.miembro(p, q)
            or anfitrion and NE.miembro(p, anfitrion)):
        return False
    if not all(_acuerdo(p, k) for k in parejas):
        return False
    return all(conyuge(p, k) and p.j.relaciones[k].get("acepta_otras_bodas", True)
               and (p.persona_social(k) or {}).get("acepta_otras_bodas", True) for k in otros)


def celebrar(p, pers, frase):
    pid = pers["id"]
    r = p.j.relaciones[pid]
    if p.j.pareja and p.j.pareja != pid:
        r["boda_nucleo"] = True
    else:
        p.j.pareja = pid
    r["estado"] = "pareja"
    r.setdefault("pareja_dia", p.dia)
    p.hon_boda_celebrar(pers, frase=frase, horas=0)
    cambio = vinculos_encuentros.formar_pareja(p, pid)
    if cambio:
        p.decir(cambio)


def propuesta_presencial(p, nombre, origen, disponible, obtener_contacto):
    """Una petición y una confirmación explícita. Revalidar también al volver del diálogo."""
    j, pareja = p.j, p.j.pareja

    def vigente():
        return (p.app.pila and p.app.pila[-1] is origen and p.j is j and j.pareja == pareja
                and _activo(p) and disponible() and not p.sin_consentimiento(nombre))

    def confirmar():
        if not p.app.pila or p.app.pila[-1] is not pregunta:
            return
        p.app.cerrar(pregunta)
        if not vigente():
            return
        pers = obtener_contacto()
        if not pers or not permite(p, pers["id"]):
            return
        motivo = p.sep_motivo_boda(pers["id"])
        if motivo:
            return p.decir(motivo, True)
        celebrar(p, pers, tr("{nombre} y tú aceptáis los votos.").format(nombre=nombre))
        origen.refrescar(False)

    if not vigente():
        return
    pregunta = Menu(p.app, tr("{nombre} acepta la propuesta. ¿Quieres celebrar la boda?").format(nombre=nombre), [
        Opcion(tr("No, volver"), lambda: p.app.cerrar(pregunta), ayuda=tr("Conserva la relación.")),
        Opcion(tr("Sí, acepto"), confirmar, ayuda=tr("La boda no sustituye a ningún cónyuge anterior.")),
        invitados_nucleo.opcion(p, lambda: pregunta)])
    p.app.abrir(pregunta)


def tras_coqueteo(p, q, obtener_origen, vigente):
    """La invitación privada es independiente de la boda. Los internos tienen su propio registro."""
    f = q.ficha
    if not f.get("interes") or getattr(q, "prision_id", None):
        return []
    pid = f.get("contacto_id") or getattr(q, "_vida_social_id", None)

    def disponible():
        if (not _activo(p) or q.ficha is not f or not p._interes_mutuo(f)
                or not familia_cuidados.romance_permitido(p, q) or not C.adulto(p, q)
                or q.hostil or q.muerto or f.get("solo_amigos") or f.get("parentesco")
                or not f.get("quiere_pareja", True) or not p.puede_proponer(q)
                or (f.get("contacto_id") or getattr(q, "_vida_social_id", None)) != pid):
            return False
        r = p.j.relaciones.get(pid) or {}
        if pid and (not noches.atraccion_contacto(p, p.persona_social(pid) or {})
                    or p.sis.agresion_social.le_teme(pid) or p.fp_retenido("pareja", pid)):
            return False
        miembro = NE.ficha(p, q)
        if miembro and (miembro.get("social") not in (None, pid) or not _perfil(p, miembro)):
            return False
        return (r.get("estado") != "ex" and not r.get("sep") and not r.get("parentesco")
                and not r.get("solo_amigos") and r.get("quiere_pareja", True) and permite(p, pid, q))

    def contacto():
        if not pid and not p.intercambiar_numero(q):
            return None
        return p.persona_social(pid or f["contacto_id"])

    def proponer():
        propuesta_presencial(p, f["nombre"], obtener_origen(), lambda: vigente() and disponible(), contacto)

    if not disponible():
        return []
    return [Opcion(AN.propuesta(p, pid, f["nombre"]), proponer,
                   ayuda=tr("Si ambos queréis, podéis casaros aquí mismo. Otra boda requiere el acuerdo de todos y que la nueva pareja pertenezca al núcleo."))]


def _actor(p, miembro):
    if miembro.get("prision_id"):
        for q in getattr(getattr(p, "_combate_interior", None), "gente", ()):
            if getattr(q, "prision_id", None) == miembro["prision_id"] and NE.identidad(p, q) == miembro.get("cuerpo"):
                return q
    for grupo in (necesidades_npc.actores(p), embarque_pasaje.a_bordo(p)):
        for q in grupo:
            if NE.identidad(p, q) == miembro.get("cuerpo"):
                return q


def _voz(p, m):
    """La ficha del billete sirve solo para el cuerpo que subió al transporte."""
    f = m.get("perfil_llamada")
    if (not isinstance(f, dict) or not f or m.get("cuerpo_llamada") != m.get("cuerpo")
            or not isinstance(f.get("edad"), (int, float)) or not math.isfinite(f["edad"]) or f["edad"] < 18
            or not cita_nucleo._valido(p, m) or nucleo_espiritu._filas(p, m)
            or f.get("contacto_id") not in (None, m.get("social"))
            or any(cita_nucleo._coincide(m, vars(a)) for a in necesidades_npc.actores(p))):
        return None
    return f


def interlocutor(p, m):
    """El teléfono no añade otro peatón al mapa ni sortea otra identidad."""
    q = _actor(p, m)
    if q is not None:
        return q
    f = _voz(p, m)
    if f:
        q = cita_nucleo._pasajero(p, m)
        if q is not None:
            q.ficha = f
            return q


def _guardia(p, miembro):
    clave = miembro.get("prision_id") if miembro else None
    return bool(clave and any(f.get("id") == clave and f.get("guardia") in ("h", "m") and not f.get("accion")
                              for f in p.datos.get("prision_prologo", ())))


def _libre(p, m, q):
    """El mismo expediente vale en el módulo y como escolta. Los turnos opuestos se relevan."""
    if not _guardia(p, m):
        return False
    r = IP.expediente(p, m["prision_id"])
    if (not m.get("cuerpo") or r.get("cuerpo", {}).get("id") != m.get("cuerpo") or r.get("fuga_ayudada")
            or any(f.get(k) for f in (r, r["cuerpo"]) for k in ("muerto", "desaparecido"))):
        return False
    if r.get("decision_guardia") == "fuera":
        if q is None or q.tipo != "aliado" or not IP.escolta_voluntaria(p, q):
            return False
    elif not IP.disponible(p, m["prision_id"]):
        return False
    if q is None:
        return r.get("salud", 100) > 0
    return (not q.hostil and not q.muerto and q.salud > 0 and q.estado not in ("huye", "ataca")
            and not any(getattr(q, k, False) for k in ("ko", "reducido", "rehen", "inconsciente", "dormido", "t_gas", "desaparecido")))


def _perfil(p, miembro, *, boda=True):
    """No se deducen ni la edad ni los gustos del nombre, del trabajo o de la lealtad."""
    cuerpo = miembro.get("vida") or {}
    ident = miembro.get("id", "")
    if (not ident or miembro.get("familia") or miembro.get("parentesco")
            or ident.startswith(("hogar:hijo:", "locutorio:", "familia:", "visita:"))
            or cuerpo.get("id") != miembro.get("cuerpo") or not C.adulto(p, cuerpo)
            or miembro.get("espiritual", {}).get("forma") == "espiritu"
            or cuerpo.get("id") == C.cuerpo(p)["id"]):
        return None
    for f in C.estado(p)["familia"].values():
        if f.get("cuerpo", {}).get("id") in (ident, cuerpo["id"]):
            return None
    pid = miembro.get("social")
    if pid:
        perfil = p.persona_social(pid)
        if not perfil or p.fp_retenido("pareja", pid) or p.sis.agresion_social.le_teme(pid):
            return None
        perfil = dict(perfil)
    else:
        perfil = dict(miembro.get("perfil_boda", {}))
    actor = _actor(p, miembro)
    actual = getattr(actor, "ficha", None) or (_voz(p, miembro) if actor is None else None) or {}
    requisitos = ("disponible", "quiere_casarse") if boda else ("disponible", "quiere_pareja")
    if _guardia(p, miembro):
        if not _libre(p, miembro, actor):
            return None
        # En las partidas anteriores los guardias no tenían perfil_boda. Consultar la
        # ficha del turno cuando no está visible, sin crear otra identidad social.
        perfil.setdefault("genero", miembro.get("genero"))
        if actor is None:
            actual = IP.expediente(p, miembro["prision_id"]).get("perfil_guardia", {})
        relacion = p.j.relaciones.get(IP.clave(miembro["prision_id"])) or {}
        for f in (perfil, actual, relacion, relacion.get("contacto") or {}):
            if (any(f.get(k) for k in ("parentesco", "solo_amigos", "ofendido", "calabazas"))
                    or any(not f.get(k, True) for k in (*requisitos, "interes", "acepta_otras_bodas"))):
                return None
    elif miembro.get("prision_id"):
        clave = miembro["prision_id"]
        if not IP.disponible(p, clave) or IP.expediente(p, clave).get("fuga_ayudada"):
            return None
    if actor is not None:
        if (not familia_cuidados.romance_permitido(p, actor) or actor.hostil or actor.salud <= 0
                or any(getattr(actor, k, False) for k in ("ko", "reducido", "rehen", "inconsciente", "dormido", "t_gas"))):
            return None
    if actual:
        if any(not perfil.get(k, True) for k in requisitos):
            return None
        if "le_atraen" in perfil and "le_atraen" in actual:
            if any(not isinstance(f["le_atraen"], (str, list, tuple)) for f in (perfil, actual)):
                return None
            gustos = "".join(g for g in "hmx" if g in perfil["le_atraen"] and g in actual["le_atraen"])
            perfil.update(actual, le_atraen=gustos)
        else:
            perfil.update(actual)
    edad = perfil.get("edad", int(C.edad(p, cuerpo)))
    if (not perfil or not isinstance(edad, (int, float)) or not math.isfinite(edad) or edad < 18
            or not perfil.get("disponible", True) or perfil.get("ofendido") or perfil.get("calabazas")
            or perfil.get("parentesco") or perfil.get("solo_amigos") or not perfil.get(requisitos[1], True)):
        return None
    perfil.setdefault("genero", miembro.get("genero"))
    perfil.setdefault("le_atraen", "hm")
    perfil.setdefault("edad", edad)
    if (perfil["genero"] not in ("h", "m", "x") or not isinstance(perfil["le_atraen"], (str, tuple, list))
            or not perfil["le_atraen"]):
        return None
    return perfil


def _pretendiente(p, miembro):
    """Las parejas de prisión sin contacto social conservan la vía presencial."""
    if (miembro.get("prision_id") and not miembro.get("social")
            or not contactos_vivos.disponible_nucleo(p, miembro)):
        return False
    perfil = _perfil(p, miembro)
    if not perfil or not p.me_atrae(perfil["genero"]) or not AN.compatible(p, m=miembro, perfil=perfil, boda=True):
        return False
    pid = miembro.get("social")
    if not pid:
        q = _actor(p, miembro)
        f = getattr(q, "ficha", None) if q is not None else _voz(p, miembro)
        if not f or any(r.get("cuerpo", {}).get("id") == miembro["cuerpo"]
                        for r in p.j.ciclo_vida.get("sociales", {}).values()):
            return False
        otras = otras_parejas(p, None)
        return bool(not f.get("contacto_id") and not getattr(q, "_vida_social_id", None)
                    and f.get("confianza", 0) >= 85 and f.get("disponible") and f.get("interes")
                    and not f.get("solo_amigos") and not f.get("parentesco") and f.get("quiere_pareja", True)
                    and (not otras or f.get("acepta_otras_parejas", True) and f.get("acepta_otras_bodas", True))
                    and p._interes_mutuo(perfil) and permite(p, None, q, anfitrion=miembro["vida"]))
    r = p.j.relaciones.get(pid) or {}
    return (r.get("estado") != "ex" and not r.get("sep") and not r.get("parentesco")
            and not r.get("solo_amigos") and perfil.get("interes", True)
            and noches.atraccion_contacto(p, perfil) and permite(p, pid, _actor(p, miembro)))


def _uniones(p):
    return p.sis.nucleo.estado().get("matrimonios", [])


def _casados(p, a, b):
    return any({m["a"], m["b"]} == {a["id"], b["id"]} for m in _uniones(p))


def _compatibles(a, b):
    return (a and b and b["genero"] in a["le_atraen"] and a["genero"] in b["le_atraen"]
            and b.get("acepta_otras_bodas", True) and a.get("acepta_otras_bodas", True))


def _registrar(p, a, b):
    """La boda entre dos miembros no modifica al cónyuge ni la ficha del jugador."""
    if a["id"] == b["id"] or _casados(p, a, b):
        return ""
    boda = {"a": a["id"], "b": b["id"], "dia": p.dia}
    p.sis.nucleo.estado().setdefault("matrimonios", []).append(boda)
    invitados = invitados_nucleo.celebrar(p, None, boda, pareja=(a["cuerpo"], b["cuerpo"]))
    aviso = invitados_nucleo.convocar(p, boda, a["nombre"], b["nombre"])
    return tr("{a} y {b} se eligen mutuamente y celebran su boda.").format(a=a["nombre"], b=b["nombre"]) + invitados + aviso


def trato_guardias(p, a, b):
    """Un encuentro por día de calendario, también tras guardar, salir o cambiar de turno."""
    if (not NE.local(p) or not a or not b or a["id"] == b["id"]
            or any(NE.miembros(p).get(m["id"]) is not m or not _guardia(p, m) for m in (a, b))):
        return ""
    estado = p.sis.nucleo.estado()
    trato = next((v for v in estado.get("amistades_guardias", ()) if {v["a"], v["b"]} == {a["id"], b["id"]}), None)
    if trato and trato["dia"] == p.dia:
        return ""
    if any(m.get("espiritual", {}).get("forma") == "espiritu" or not _libre(p, m, _actor(p, m)) for m in (a, b)):
        return ""
    if not trato:
        trato = {"a": a["id"], "b": b["id"], "etapa": 0}
        estado.setdefault("amistades_guardias", []).append(trato)
    trato["dia"] = p.dia
    frase = tr("{a} y {b} se cuentan cómo les ha ido el día.")
    if _activo(p) and not _casados(p, a, b) and _compatibles(_perfil(p, a), _perfil(p, b)):
        trato["etapa"] += 1
        if trato["etapa"] == 2:
            frase = tr("{a} y {b} deciden empezar a salir.")
        elif trato["etapa"] >= 3:
            return _registrar(p, a, b)
    else:
        trato["etapa"] = 0
    return frase.format(a=a["nombre"], b=b["nombre"])


def _noviazgos(p):
    """Los guardias siguen su calendario. Una boda sustituye solo ese noviazgo."""
    estado = p.sis.nucleo.estado()
    vistos = {frozenset((v["a"], v["b"])) for v in _uniones(p)}
    for grupo in ("amistades_guardias", "parejas"):
        for v in estado.get(grupo, ()):
            if grupo == "amistades_guardias" and v["etapa"] != 2:
                continue
            clave = frozenset((v["a"], v["b"]))
            if clave not in vistos:
                vistos.add(clave)
                yield v


def _perfil_miembro(p, m, boda):
    perfil = _perfil(p, m, boda=boda)
    if not perfil:
        return None
    r = p.j.relaciones.get(m.get("social")) or {}
    for f in (perfil, m.get("perfil_boda") or {}, r, r.get("contacto") or {}):
        if (f.get("parentesco") or f.get("solo_amigos") or not f.get("interes", True)
                or not f.get("acepta_otras_parejas", True) or not f.get("acepta_otras_bodas", True)
                or not f.get("quiere_casarse" if boda else "quiere_pareja", True)):
            return None
    return perfil


def _pareja(p, origen, *, boda=True):
    """Cada miembro elige entre quienes le corresponden, sin aplicar los gustos del jugador."""
    miembros = NE.miembros(p)
    if not _activo(p) or miembros.get(origen["id"]) is not origen:
        return None
    a = _perfil_miembro(p, origen, boda)
    if not a:
        return None
    usados = {frozenset((v["a"], v["b"])) for v in _uniones(p)}
    if not boda:
        usados.update(frozenset((v["a"], v["b"])) for v in _noviazgos(p))
    posibles = []
    for otro in miembros.values():
        if (otro is origen or otro.get("cuerpo") == origen.get("cuerpo")
                or frozenset((origen["id"], otro["id"])) in usados):
            continue
        b = _perfil_miembro(p, otro, boda)
        if _compatibles(a, b):
            posibles.append(otro)
    if posibles:
        return random.Random(f"boda:{p.j.semilla}:{origen['id']}:{p.dia}").choice(posibles)
    return None


def _filas_noviazgos(p, ayuda):
    miembros = NE.miembros(p)
    for v in _noviazgos(p):
        a, b = miembros.get(v["a"]), miembros.get(v["b"])
        if a and b and _compatibles(_perfil_miembro(p, a, False), _perfil_miembro(p, b, False)):
            yield Opcion(tr("{a} y {b} están saliendo.").format(a=a["nombre"], b=b["nombre"]), ayuda=ayuda)


def _novios(p, a, b):
    p.sis.nucleo.estado().setdefault("parejas", []).append({"a": a["id"], "b": b["id"], "dia": p.dia})
    return tr("{a} y {b} deciden empezar a salir.").format(a=a["nombre"], b=b["nombre"])


def iniciativas(p, minutos):
    """Una decisión por jornada vivida. El reloj sigue avanzando aunque se repita la fecha."""
    miembros = NE.miembros(p)
    if minutos <= 0 or len(miembros) < 2 or not NE.local(p) or not p.vida_sentimental():
        return ""
    estado = p.sis.nucleo.estado()
    tiempo = estado.get("minutos_parejas", 0) + minutos
    estado["minutos_parejas"] = tiempo % 1440
    if tiempo < 1440 or not _activo(p):
        return ""
    # No se empareja a partir de un nombre ni se usa la orientación del protagonista.
    # Para plantillas grandes se alternan los participantes en cada ronda.
    ronda = estado.get("ronda_parejas", 0)
    estado["ronda_parejas"] = ronda + 1
    azar = random.Random(f"parejas:{p.j.semilla}:{ronda}")
    vistos = {frozenset((v["a"], v["b"])) for v in _uniones(p)}
    citas = [v for v in estado.get("parejas", ()) if frozenset((v["a"], v["b"])) not in vistos]
    perfiles = {}

    def perfil(m, boda):
        if not m or not contactos_vivos.disponible_nucleo(p, m):
            return None
        k = (m["id"], boda)
        if k not in perfiles:
            # No presumir preferencias para quien no tiene ficha de trato.
            if not (m.get("social") or m.get("perfil_boda") or m.get("prision_id")):
                perfiles[k] = None
                return None
            perfiles[k] = _perfil_miembro(p, m, boda)
        return perfiles[k]

    def mutuo(a, b, boda):
        return (a and b and a["cuerpo"] != b["cuerpo"]
                and not (_guardia(p, a) and _guardia(p, b))
                and _compatibles(perfil(a, boda), perfil(b, boda)))

    # Los relevos de guardias tienen su propio ritmo. Solo deciden los dos interesados.
    for v in azar.sample(citas, min(12, len(citas))):
        a, b = miembros.get(v["a"]), miembros.get(v["b"])
        if mutuo(a, b, False) and mutuo(a, b, True):
            return _registrar(p, a, b)
    vistos.update(frozenset((v["a"], v["b"])) for v in _noviazgos(p))
    grupo = azar.sample(list(miembros.values()), min(24, len(miembros)))
    for i, a in enumerate(grupo):
        for b in grupo[i + 1:]:
            if frozenset((a["id"], b["id"])) not in vistos and mutuo(a, b, False):
                return _novios(p, a, b)
    return ""


def _menu_parejas(p, registro, ayuda):
    j = p.j

    def invitar(m):
        if p.j is not j or p.app.pila[-2:] != [registro, citas]:
            return
        otro = _pareja(p, m, boda=False)
        if not otro:
            return p.decir(tr("Por ahora no hay dos personas que quieran empezar a salir."), True)
        mensaje = _novios(p, m, otro)
        citas.refrescar(False)
        p.decir(mensaje, True)

    def filas():
        yield from _filas_noviazgos(p, ayuda)
        for m in NE.miembros(p).values():
            if _perfil_miembro(p, m, False):
                yield Opcion(tr("Invitar a {nombre} a elegir con quién salir").format(nombre=m["nombre"]),
                             lambda x=m: invitar(x), ayuda=ayuda)

    citas = Menu(p.app, tr("Parejas entre miembros del núcleo"), filas)
    p.app.abrir(citas)


def menu(p, *, propuesta=None, desde=None, llamada=None):
    j = p.j

    def vigente():
        return (p.app.pila and p.app.pila[-1] is registro and p.j is j and _activo(p)
                and (llamada is None or llamada()))

    def sigue(m):
        return vigente() and NE.miembros(p).get(m["id"]) is m

    def proponer(m):
        if not sigue(m) or not _pretendiente(p, m) or p.sin_consentimiento(m["nombre"]):
            return
        pid = m.get("social")
        anterior, cuerpo = j.pareja, m["cuerpo"]
        presente = _actor(p, m)
        def confirmar():
            if not p.app.pila or p.app.pila[-1] is not pregunta:
                return
            p.app.cerrar(pregunta)
            if (not sigue(m) or anterior != j.pareja or m["cuerpo"] != cuerpo or _actor(p, m) is not presente
                    or m.get("social") != pid or not _pretendiente(p, m)
                    or p.sin_consentimiento(m["nombre"])):
                return
            pareja = pid
            if not pareja:
                actor = interlocutor(p, m)
                if not actor or not p.intercambiar_numero(actor):
                    return
                pareja = actor.ficha["contacto_id"]
                if not p.persona_social(pareja):
                    return
                m["social"] = pareja
                if m.get("perfil_llamada"):
                    m["perfil_llamada"]["contacto_id"] = pareja
            motivo = p.sep_motivo_boda(pareja)
            if motivo:
                return p.decir(motivo, True)
            celebrar(p, p.persona_social(pareja), tr("{nombre} y tú aceptáis los votos del núcleo.").format(nombre=m["nombre"]))
            registro.refrescar(False)
        pregunta = Menu(p.app, tr("{nombre} acepta la propuesta. ¿Quieres celebrar la boda?").format(nombre=m["nombre"]), [
            Opcion(tr("No, volver"), lambda: p.app.cerrar(pregunta), ayuda=tr("Conserva la relación.")),
            Opcion(tr("Sí, acepto"), confirmar, ayuda=tr("La boda no sustituye a ningún cónyuge anterior.")),
            invitados_nucleo.opcion(p, lambda: pregunta)])
        p.app.abrir(pregunta)

    def planes(m):
        if not sigue(m):
            return
        elegido = _pareja(p, m)
        if not elegido:
            return p.decir(tr("Por ahora no hay una propuesta mutua."), True)
        frase = _registrar(p, m, elegido)
        registro.refrescar(False)
        p.decir(frase, True)

    def opciones():
        miembros = NE.miembros(p)
        ayuda = tr("Se conservan los matrimonios anteriores. Para otra boda, la nueva pareja debe aceptar primero la invitación al núcleo.")
        yield Opcion(tr("Matrimonios de tu personaje"), ayuda=ayuda)
        for pid, r in j.relaciones.items():
            if conyuge(p, pid):
                yield Opcion(tr("Casados con {nombre} desde el día {dia}.").format(
                    nombre=p.nombre_social(pid), dia=r.get("boda_dia", p.dia)), ayuda=ayuda)
        for m in miembros.values():
            pid = m.get("social")
            if pid and (j.relaciones.get(pid) or {}).get("compromiso") == "prometidos":
                yield Opcion(tr("Compromiso con {nombre}.").format(nombre=m["nombre"]), ayuda=ayuda)
            if _pretendiente(p, m):
                yield Opcion(AN.propuesta(p, pid, m["nombre"]), lambda x=m: proponer(x),
                             ayuda=tr("Ambos debéis aceptar. Hace falta una relación con al menos 85 de afinidad."))
        yield Opcion(tr("Matrimonios entre miembros del núcleo"), ayuda=ayuda)
        citas = tr("Cada persona elige con quién salir. Si ambas aceptan, conservan sus otras parejas y matrimonios.")
        yield Opcion(tr("Parejas entre miembros del núcleo"), lambda: vigente() and _menu_parejas(p, registro, citas),
                     ayuda=citas)
        yield from _filas_noviazgos(p, citas)
        for boda in _uniones(p):
            a, b = miembros.get(boda["a"]), miembros.get(boda["b"])
            if a and b:
                yield Opcion(tr("{a} y {b}, desde el día {dia}.").format(a=a["nombre"], b=b["nombre"], dia=boda["dia"]), ayuda=ayuda)
        for m in miembros.values():
            if _perfil_miembro(p, m, True):
                yield Opcion(tr("Invitar a {nombre} a elegir pareja para casarse").format(nombre=m["nombre"]), lambda x=m: planes(x),
                             ayuda=tr("Si dos personas se eligen y ambas aceptan, celebran su boda sin dejar otras relaciones."))

    if _activo(p) and propuesta is not None:
        registro = desde
        if registro is not None:
            proponer(propuesta)
    elif _activo(p):
        registro = Menu(p.app, tr("Matrimonios del núcleo"), opciones)
        p.app.abrir(registro)
