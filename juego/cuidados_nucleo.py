"""Cuidados por telepatía sobre los registros del núcleo, sin trasladar a nadie."""
from . import auxilio_nucleo, ayuda_bano, ayuda_cotidiana, crisis_cotidianas, familia_cuidados, karma_vidas
from . import necesidades_npc as N, nucleo_estado as NE, telepatia_nucleo
from .i18n import tr
from .menus import Opcion


def _heridas(p, q, fila):
    """Usa el máximo de esa persona. No altera su detención ni la tarea que tenía asignada."""
    if q is not None:
        meta = p.salud_max_aliado(q) if q.tipo == "aliado" else N.salud_referencia(p, q)
        herido = q.salud < meta
        q.salud = max(q.salud, meta)
        if q.tipo == "aliado" and p.sis.heridos.noqueado(q):
            p.sis.heridos.paso(q, 0.)
            herido = True
        return herido
    if not fila or "salud" not in fila:
        return False
    ficha = fila["cuerpo"]
    equipo = ficha.get("equipo_especial") or {}
    meta = N._num(equipo.get("salud_sin_lesion"), 50.)
    if 0 < fila["salud"] < meta:
        fila["salud"] = meta
        return True
    return False


def sanar(p, q):
    """La magia trata heridas y angustia del aliado real, nunca sus puntos de entrenamiento."""
    m = NE.ficha(p, q)
    if not m or q is p.j:
        return False
    destino = auxilio_nucleo._destino(p, m)
    if destino is None or destino[0] is not q:
        return False
    return _apoyar(p, m, q, None, solo_salud=True)


def _apoyar(p, m, q, fila, *, solo_salud=False, autor=None):
    if not _atender(p, m, q, fila, solo_salud):
        return False
    karma_vidas.socorro(p, autor)
    return True


def _atender(p, m, q, fila, solo_salud):
    vida = m["vida"]
    ficha = (fila or {}).get("cuerpo") or {}
    atendido = crisis_cotidianas.apoyar_a_distancia(q, ficha, p=p)
    d = vida.get("estres_social")
    if isinstance(d, dict) and N._num(d.get("estres")) > 0:
        d["estres"] = 0.
        atendido = True
    if NE.espiritual(p, vida):
        return atendido
    if _heridas(p, q, fila):
        atendido = True
    if q is not None and q.salud > 15 and not getattr(q, "inconsciente", False):
        telepatia_nucleo.atendido(p, m["cuerpo"])
    # Las peticiones normales exigen estar al lado. El vínculo del núcleo alcanza otros mapas.
    motivos = ayuda_cotidiana.motivos(p, q, vida, ayuda_bano._UMBRAL) if p.vida_realista() else ()
    if solo_salud:
        motivos = tuple(motivo for motivo in motivos if motivo[0] in ("caida", "salud", "apoyo", "movilidad"))
    if motivos:
        peticion = ayuda_bano.Peticion(m["nombre"], 0, 0, q, vida, False, motivos)
        if ayuda_cotidiana.atender(p, peticion, motivos, acreditar=False):
            atendido = True
    if solo_salud:
        return atendido
    # Una necesidad pendiente puede estar guardada aunque se haya pausado la simulación.
    for k in N.CAMPOS_NPC:
        if q is not None and N._num(getattr(q, k, 0.)) >= ayuda_bano._UMBRAL:
            setattr(q, k, 0.)
            atendido = True
        for datos in (vida, ficha):
            if N._num(datos.get(k)) >= ayuda_bano._UMBRAL:
                datos[k] = 0.
                atendido = True
    if q is None and ficha:
        caida = ficha.get("caida_cotidiana") or {}
        if N._num(caida.get("resta")) > 0:
            caida["resta"] = 0.
            atendido = True
        if ficha.get("lesion_npc"):
            ficha["lesion_npc"] = {}
            atendido = True
    return atendido


def cuidar(p):
    """Revalidar cuerpo y partida al pulsar. No crear actores ni resucitar a nadie."""
    if not NE.local(p):
        return 0, 0
    familia = {NE.identidad(p, f): f for f in (p.j.ciclo_vida or {}).get("familia", {}).values()
               if isinstance(f, dict)}
    vistos, atendidos = set(), 0
    for m in list(NE.vivos(p)):
        ident = m.get("cuerpo")
        if not ident or ident in vistos:
            continue
        destino = auxilio_nucleo._destino(p, m)
        if destino is None:
            continue
        vistos.add(ident)
        vida = m["vida"]
        familiar = familia.get(ident)
        if familiar is not None:
            familia_cuidados.mejorar_bienestar(familiar, 100.)
        if familiar is None or familiar["cuerpo"] is not vida:
            familia_cuidados.mejorar_bienestar({"cuerpo": vida}, 100.)
        if _apoyar(p, m, *destino):
            atendidos += 1
    return len(vistos), atendidos


def opcion(p, vigente):
    def atender():
        if not vigente():
            return
        total, apoyo = cuidar(p)
        if not total:
            return p.decir(tr("No hay miembros disponibles para recibir cuidados."), True)
        p.son("mision_ok", cat="interfaz", vol=.5)
        p.decir(tr("Bienestar al 100% para {n} miembros. Personas que han recibido ayuda adicional: {a}.").format(
            n=total, a=apoyo), True)

    return Opcion(tr("Cuidar de todo el núcleo"), atender,
        ayuda=tr("Sube el bienestar al 100%, alivia el estrés y atiende las peticiones de ayuda física, mental y espiritual a cualquier distancia."))
