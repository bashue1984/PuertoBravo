"""Conflictos entre rondas. Solo reaccionan a hechos del caso y de la calle actual."""
from . import justicia_npc as J, nucleo_estado as N, pacifismo, posturas_calle, predicacion
from . import trucos_conflictos as T, posesion_estado as PE, espiritu_estado as EE
from .i18n import tr
import random

from . import denuncias_npc as D, justicia_entrega as JE, delitos_peatones as DP, traje_sigilo_estado as TS
from .menus import Opcion


def activo(p):
    return N.local(p) and p.j.comunidad.nucleo.get("guerra_religiosa") is True


def _terminar(p):
    posturas_calle.detener(p)
    viejo = getattr(p, "_choques_cabildo", None)
    if viejo:
        q = viejo.get("atacante")
        if q and not q.muerto and getattr(q, "tag", None) == "ronda_cabildo" and not getattr(q, "provocado", False):
            q.hostil, q.agresor, q.estado = False, False, "quieto"
    p._choques_cabildo = None


def opcion(p):
    cuerpo = p.j

    def texto():
        return tr("Guerra religiosa, activada") if activo(p) else tr("Guerra religiosa, desactivada")

    def cambiar():
        if p.app.partida is p and p.j is cuerpo and N.local(p) and not EE.observador(p):
            cuerpo.comunidad.nucleo["guerra_religiosa"] = not activo(p)
            _terminar(p)
            p.app.decir(texto(), True)
    return Opcion(texto, cambiar, ayuda=tr("Solo en esta partida. En un conflicto, las rondas pueden enfrentarse entre sí, con bandas, infractores y manifestantes. Algunos policías toman partido. Pueden atacarte o detenerte sin pruebas.") + " " +
                  tr("En la calle, los extremistas pueden atacar incluso por guardar silencio. Los moderados defienden a sus compañeros caídos. Los más pacíficos solo se defienden, y los pacifistas nunca atacan. Una asamblea en paz suspende estos enfrentamientos."))


def _alianza(q, d):
    # La lealtad varía de una asamblea a otra. No se cambia la ficha del agente.
    return ("independiente", "inquisicion", "psiquiatria")[(q.id + d["serie"]) % 3]


def _agentes(p, d, estado, cerca, patrulla):
    for oficial in cerca:
        if oficial.tipo != "policia" or oficial in estado["agentes"]:
            continue
        if not any(_visible(p, a, oficial) for a in patrulla):
            continue
        lado = _alianza(oficial, d)
        estado["agentes"][oficial] = lado
        if oficial.dist(*p.pos()) <= 30:
            aviso = {"independiente": tr("{nombre} se opone a las dos rondas."),
                     "inquisicion": tr("{nombre} se une a la ronda inquisitorial."),
                     "psiquiatria": tr("{nombre} se une a la brigada psiquiátrica.")}
            p.decir(aviso[lado].format(nombre=oficial.nombre))


def _abuso(p, d, estado, patrulla):
    if (d.get("abuso_rondas") or p.j.veh or p.j.estrellas or p.j.puntos_busqueda > 0
            or TS.activo(p) or p.jus_preso() or p.rendido or p.j.salud <= 0 or p.mision
            or not p.app.pila or p.app.pila[-1] is not p or p.t < estado["espera"]):
        return
    for q in patrulla:
        if q.hostil or q.dist(*p.pos()) > 8 or not J.linea_visible(p, q, p.j):
            continue
        oficiales = [a for a, lado in estado["agentes"].items()
                     if lado == q.ronda_cabildo and JE.agente(p, a) and a.dist(*p.pos()) < 3
                     and J.linea_visible(p, a, p.j) and _visible(p, a, q)]
        if oficiales and not p.truco_no_detienen() and not D.sospecha(p, p.j) and random.random() < .65:
            caso = D.inventar(p, p.j, q)
            if caso:
                d["abuso_rondas"] = "denuncia"
                if JE.retener_por_denuncia(p, oficiales[0], caso["id"]):
                    d["abuso_rondas"] = "detencion"
                return
        if random.random() < .45:
            estado["atacante"] = q
            q.hostil, q.estado, q.activo = True, "ataca", True
            p.decir(tr("{nombre} te ataca sin provocación.").format(nombre=q.nombre), True)
            d["abuso_rondas"] = "ataque"
        else:
            estado["espera"] = p.t + 35.
        return



def _libre(p, q):
    if (q is p.j or not T._valido(p, q) or q.salud <= 0 or getattr(q, "veh", None)
            or T._propio(p, q) or DP.protegido(p, q) or q.tipo in ("animal", "perro")
            or J.sometido(p, q) or J.reformado(p, q)
            or getattr(q, "prision_id", None) or getattr(q, "de_mision", False)):
        return False
    return True


def _visible(p, q, e):
    return (q is not e and T._dist(q, e) <= 26. and not N.unidos(p, q, e)
            and J.linea_visible(p, q, e))


def _debate(p, d, estado, cerca, agentes):
    # Se debate la petición municipal. La afiliación personal no interviene.
    if not d.get("guerra") or p.t < estado["proximo"]:
        return
    estado["proximo"] = p.t + 6.
    voceros = estado["voceros"]
    for q in list(voceros):
        if q not in cerca or not any(_visible(p, a, q) for a in agentes):
            voceros.pop(q)
    nuevos = [q for q in cerca if q.tipo == "civil" and not q.tag and not q.hostil
              and not q.arma and not getattr(q, "ficha", None) and q not in voceros and not J.denunciado(p, q)
              and any(_visible(p, a, q) for a in agentes)]
    for lado in (0, 1):
        if not nuevos or any(v[0] == lado for v in voceros.values()):
            continue
        voceros[nuevos.pop(0)] = (lado, 0)
    for q, (lado, n) in tuple(voceros.items()):
        if n >= 3:
            continue
        voceros[q] = lado, n + 1
        txt = (tr("{nombre} interrumpe la asamblea a gritos para defender la petición.")
               if not lado else tr("{nombre} interrumpe la asamblea a gritos para rechazar la petición."))
        if q.dist(*p.pos()) < 32:
            p.decir(txt.format(nombre=q.nombre))


def _motivo(p, estado, q, e, guerra):
    if getattr(e, "ronda_cabildo", None) == q.ronda_cabildo:
        return
    if getattr(e, "_tr_conflictos_objetivo", None) is q and getattr(e, "_tr_conflictos_hasta", 0) > p.t:
        return 0
    if getattr(e, "ronda_cabildo", None):
        return 4 if guerra else None
    if e.tipo == "policia" and e in estado["agentes"]:
        return 3 if guerra and estado["agentes"][e] != q.ronda_cabildo else None
    if J.denunciado(p, e) or getattr(e, "agresor", False):
        return 1
    if guerra and T._banda(p, e):
        return 2
    if guerra and estado["voceros"].get(e, (0, 0))[1] >= 3:
        return 3


def paso(p, d, agentes, dt):
    """Dos advertencias antes de un altercado verbal. Cada participante actúa una sola vez por turno."""
    if (d and d.get("predicacion") and not d.get("activa") and not d.get("tregua") and d["mapa"] == p.mundo.id
            and activo(p) and not pacifismo.activo(p) and predicacion.permitida(p)):
        return posturas_calle.paso(p, agentes, dt, _libre)
    if (not activo(p) or dt <= 0 or not d or not d.get("activa") or not d.get("guerra")
            or d.get("tregua") or d.get("mapa") != p.mundo.id
            or not N.local(p) or pacifismo.activo(p) or p.transicion or p.interior
            or EE.observador(p) or PE.activa(p) or p.cfg["politica_municipal"] != "efectos"):
        _terminar(p)
        return set()
    clave = (p.j, p.mundo, d.get("serie"), d.get("caso"), bool(d.get("guerra")))
    estado = getattr(p, "_choques_cabildo", None)
    if not estado or estado["clave"] != clave:
        _terminar(p)
        estado = p._choques_cabildo = dict(clave=clave, proximo=p.t + 5., voceros={}, evaluar=0., pares={}, espera=p.t + 3., agentes={})
    patrulla = tuple(q for q in agentes if _libre(p, q) and q.dist(*p.pos()) < 100
                     and not d.get("rondas", {}).get(q.ronda_cabildo, {}).get("final"))
    if not patrulla:
        estado["pares"].clear()
        return set()
    if p.t >= estado["evaluar"]:
        estado["evaluar"] = p.t + .6
        cerca = [e for e in p.personas if e not in patrulla and e.dist(*p.pos()) < 126.
                 and not getattr(e, "ronda_cabildo", None)
                 and any(T._dist(a, e) <= 26. for a in patrulla) and _libre(p, e)]
        if d.get("guerra"):
            _agentes(p, d, estado, cerca, patrulla)
            _abuso(p, d, estado, patrulla)
            if p.transicion:
                return set(patrulla)
        _debate(p, d, estado, cerca, patrulla)
        pares = estado["pares"] = {}
        for q in patrulla:
            if q.hostil:
                continue
            candidatos = []
            for e in (*cerca, *patrulla):
                motivo = _motivo(p, estado, q, e, d.get("guerra"))
                if motivo is not None and _visible(p, q, e):
                    candidatos.append((motivo, T._dist(q, e), e.id, e))
            if candidatos:
                pares[q] = min(candidatos, key=lambda x: x[:3])[-1]
    ocupados = set()
    for q, e in tuple(estado["pares"].items()):
        if (q.hostil or q not in patrulla or not _libre(p, e) or T._dist(q, e) > 28.
                or (getattr(e, "ronda_cabildo", None) and e not in patrulla)):
            continue
        ocupados.add(q)
        T.combatir(p, q, e, dt)
        if e in patrulla or e in ocupados or not _libre(p, e) or not _libre(p, q):
            continue
        ocupados.add(e)
        T.combatir(p, e, q, dt)
    # Un agente aliado puede apoyar a su ronda aunque no haya recibido un golpe.
    if d.get("guerra"):
        for oficial, lado in tuple(estado["agentes"].items()):
            if oficial not in p.personas or oficial.muerto:
                estado["agentes"].pop(oficial)
                continue
            if oficial in ocupados or oficial.tipo != "policia" or not _libre(p, oficial):
                continue
            objetivos = [a for a in patrulla if a.ronda_cabildo != lado and not a.muerto
                         and _visible(p, oficial, a)]
            if objetivos:
                objetivo = min(objetivos, key=lambda e: e.dist(oficial.x, oficial.y))
                ocupados.add(oficial)
                T.combatir(p, oficial, objetivo, dt)
    return ocupados
