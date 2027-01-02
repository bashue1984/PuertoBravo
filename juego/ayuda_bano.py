"""Peticiones de ayuda práctica, individuales y de grupo. La lista se comparte entre el inventario y Baños."""
import math
from typing import NamedTuple

from . import ayuda_cotidiana as AC, contactos_vivos, encuentros, necesidades_npc as N, servicios_calle as SC
from . import aprender_estrella as AE, armonia_espiritus, crisis_cotidianas as CC
from .i18n import tr
from .menus import Menu, Opcion

_UMBRAL = 50
_RADIO = 15


class Peticion(NamedTuple):
    nombre: str
    ganas: int
    metros: int
    persona: object
    cuerpo: object
    cerca: bool
    motivos: tuple

    def clave(self):
        return id(self.persona), id(self.cuerpo)


def contacto(q):
    f = getattr(q, "ficha", None) or {}
    c = getattr(q, "conocido", None) or {}
    return (getattr(q, "_vida_social_id", None) or f.get("contacto_id")
            or ((c.get("datos") or {}).get("id") if c.get("tipo") == "social" else None))


def _fichas(p):
    return (p.j.ciclo_vida or {}).get("sociales", {})


def pasar(p, gente, minutos):
    """Solo avanza el cuerpo social cuando no existe su actor. Un reloj parado no añade minutos."""
    CC.pasar(p, gente, minutos)
    tiempo = getattr(p, "_minutos_bano_social", 0.) + minutos * p.ritmo_cuerpo()
    if tiempo >= 1:
        p._minutos_bano_social = 0.
        reales = {pid: q for q in gente if (pid := contacto(q))}
        AC.pasar(p, _fichas(p), reales, tiempo)
    else:
        p._minutos_bano_social = tiempo
    avisar(p)


def aliviar(p, q):
    q.ganas_bano = 0.
    a = q.necesidades_npc or {}
    if a.get("fase") == "camino" and a.get("necesidad") == "ganas_bano":
        N.interrumpir(p, q)
    pid = contacto(q)
    if pid:
        f = _fichas(p).get("social:" + pid)
        if f and contactos_vivos.disponible(p, f):
            f["cuerpo"]["ganas_bano"] = 0.


def _disponible(p, q):
    if (not N.humano(q) or not q.activo or q.hostil or q.estado in ("huye", "ataca")
            or any(getattr(q, k, None) for k in
            ("rehen", "reducido", "inconsciente", "ko", "dormido", "t_gas"))):
        return False
    a = q.necesidades_npc or {}
    if a.get("fase") == "cuidado":
        return False
    pid = contacto(q)
    return not pid or contactos_vivos.social(p, pid)


def escena(p):
    """La misma sala, calle o cabina para las peticiones y sus posibles voluntarios."""
    s = getattr(p, "_combate_interior", None)
    sitio = SC.instalacion(p)
    v = sitio[1] if sitio and sitio[0] == "vehiculo" else None
    lugar = sitio[2] if sitio and sitio[0] == "local" else None
    if s:
        gente = list(s.gente) + list(getattr(s, "visitantes", ()))
    elif v:
        gente = list(getattr(v, "pasajeros", ())) + [getattr(v, "conductor", None)]
    elif sitio or p.interior or SC.local_de_visita(p):
        gente = []
    else:
        gente = p.personas
    return s, v, lugar, gente


def peticiones(p, solo_cerca=False):
    if not p.vida_realista() or not SC.menu_disponible(p):
        return []
    s, v, lugar, gente = escena(p)
    vistos, presentes, filas = set(), set(), []
    for q in gente:
        if q is None or id(q) in vistos:
            continue
        vistos.add(id(q))
        pid = contacto(q)
        if pid and pid in presentes:
            continue
        if pid:
            presentes.add(pid)
        if not N.humano(q):
            continue
        if s:
            if q not in s.posiciones:
                continue
            d = math.dist(s.xy, s.posiciones[q])
        elif v:
            d = 0.
        else:
            if (getattr(q, "veh", None) or N.oculto(p, q) or getattr(q, "mapa", p.mundo.id) != p.mundo.id):
                continue
            d = q.dist(*p.pos())
        if d > _RADIO and solo_cerca:
            continue
        if not _disponible(p, q):
            continue
        c = getattr(q, "ciclo_vida", None) or {}
        motivos = AC.motivos(p, q, c, _UMBRAL)
        if motivos:
            filas.append(Peticion(q.nombre, int(N._num(getattr(q, "ganas_bano", 0))), round(d), q, c or None, d <= _RADIO, motivos))
    if lugar:
        for pid in p.j.relaciones:
            f = _fichas(p).get("social:" + pid)
            if pid in presentes or not f or not contactos_vivos.disponible(p, f):
                continue
            cuerpo = f["cuerpo"]
            motivos = AC.motivos(p, None, cuerpo, _UMBRAL)
            if not motivos:
                continue
            pers = p.persona_social(pid)
            if pers and not encuentros.retenida(p, pers) and (encuentros.en_el_lugar(p, pers, lugar)
                    or p.acompanante and p.acompanante.get("pid") == pid):
                filas.append(Peticion(pers["nombre"], int(N._num(cuerpo.get("ganas_bano"))), 0, None, cuerpo, True, motivos))
    return sorted(filas, key=lambda r: (not r.cerca, -max(n if n is not None else 100 for k, n in r.motivos), r.metros))


def avisar(p):
    """Una frase para el grupo. No habla durante los menús ni repite cada fotograma."""
    ahora = p._t_audio
    if not p.cfg["avisos_ayuda"] or ahora < getattr(p, "_revisar_ayuda_bano", 0.) or not p.app.pila:
        return
    p._revisar_ayuda_bano = ahora + 2.
    if p.app.pila[-1] not in (p, getattr(p, "_combate_interior", None)):
        return
    filas = []
    for r in peticiones(p, solo_cerca=True):
        if CC.en_silencio(p, r.persona):
            # No atribuirle una petición verbal. Conserva los avisos de otras necesidades.
            otros = tuple(m for m in r.motivos if m[0] not in ("grito", "fragmentos", "estres", "apoyo"))
            if not otros:
                continue
            r = r._replace(motivos=otros)
        filas.append(r)
    antes, desde = getattr(p, "_aviso_ayuda_bano", (set(), -60.))
    actuales = {r.clave() for r in filas}
    if not filas:
        p._aviso_ayuda_bano = set(), desde
    elif actuales - antes and (ahora - desde >= 45 or len(antes) == 1 and len(actuales) > 1):
        p._aviso_ayuda_bano = actuales, ahora
        if len(filas) == 1:
            texto = tr("{n} pide ayuda. {motivos}. Abre Peticiones de ayuda en el inventario.").format(
                n=filas[0].nombre, motivos=AC.texto(filas[0].motivos))
        else:
            texto = tr("{n} personas piden ayuda. Abre Peticiones de ayuda en el inventario.").format(n=len(filas))
        p.decir(texto, prioridad="secundario")


def opcion(p, vigente):
    titulo = tr("Peticiones de ayuda")
    cerca = sum(r.cerca for r in peticiones(p))
    ayuda = tr("Intro atiende las necesidades indicadas de una persona o de todo el grupo a quince metros o menos. El GPS localiza a quienes están más lejos en la calle. La ayuda es gratuita.")

    def abrir():
        if not vigente():
            return
        padre, j, mapa = p.app.pila[-1], p.j, p.mundo
        jugador = (j.ciclo_vida or {}).get("jugador")
        s, v = getattr(p, "_combate_interior", None), j.veh
        sitio = SC.instalacion(p)

        def actual():
            ahora = SC.instalacion(p)
            return (p.app.pila[-2:] == [padre, menu] and p.j is j and p.mundo is mapa and p.j.veh is v
                    and (j.ciclo_vida or {}).get("jugador") is jugador
                    and (ahora is sitio or ahora and sitio and ahora[1] is sitio[1])
                    and s is getattr(p, "_combate_interior", None) and SC.menu_disponible(p)
                    and (not s or s in p.app.pila and not s.terminada and s.control_valido()))

        def atender(elegidas):
            if not actual():
                return
            previas = {r.clave(): r.motivos for r in elegidas}
            nombres, atendidas, respuestas = [], set(), []
            for r in peticiones(p, solo_cerca=True):
                if r.clave() not in previas:
                    continue
                ofrecidas = previas[r.clave()]
                if CC.en_silencio(p, r.persona):
                    if (any(k in ("grito", "fragmentos") for k, _ in ofrecidas)
                            and (respuesta := CC.ofrecer(p, r.persona))):
                        respuestas.append(respuesta)
                    if r.persona.crisis_cotidiana.get("preferencia") != "apoyo":
                        ofrecidas = tuple(m for m in ofrecidas if m[0] not in ("grito", "fragmentos", "estres", "apoyo"))
                hechas = AC.atender(p, r, ofrecidas)
                if hechas:
                    nombres.append(r.nombre)
                    atendidas.update(hechas)
            menu.refrescar(False)
            padre.refrescar(False)
            if nombres:
                p.son("cisterna" if atendidas == {"ganas_bano"} else "mision_ok", cat="interfaz", vol=.5)
                respuestas.append(AC.resultado(nombres, atendidas))
            p.decir(" ".join(respuestas) or tr("La petición ya no está activa."), True)

        def marcar(r):
            if not actual() or s or sitio:
                return
            if not any(f.clave() == r.clave() for f in peticiones(p)):
                menu.refrescar(False)
                return p.decir(tr("La petición ya no está activa."), True)
            q = r.persona
            p.fijar_gps(q.x, q.y, r.nombre, sigue=q, desvio=True, cosa=q, radio=5)

        def rezar(r, caso):
            if not actual():
                return
            texto = ""
            if (AE.decision(p, r.persona) not in ("practica", "ninguna")
                    and getattr(r.persona, "crisis_cotidiana", None) is caso
                    and any(f.clave() == r.clave() for f in peticiones(p, solo_cerca=True))):
                if caso.get("enlace") and caso.get("origen") == armonia_espiritus.activa(p):
                    texto = armonia_espiritus.rezar(p, caso["origen"])
                else:
                    texto = CC.rezar(p, r.persona)
            menu.refrescar(False)
            padre.refrescar(False)
            p.decir(texto or tr("La petición ya no está activa."), True)

        def lista():
            if not p.vida_realista():
                return [Opcion(tr("Activa la vida realista para recibir peticiones."))]
            todas = peticiones(p)
            grupo = [r for r in todas if r.cerca]
            ops = []
            if len(grupo) > 1:
                ops.append(Opcion(tr("Ayudar a todos los que están cerca ({n})").format(n=len(grupo)),
                                  lambda: atender(grupo), ayuda=ayuda))
            for r in todas:
                if r.cerca:
                    texto = tr("{n}, {motivos}, a {m} metros").format(n=r.nombre, motivos=AC.texto(r.motivos), m=r.metros)
                    if CC.en_silencio(p, r.persona) and not r.persona.crisis_cotidiana.get("ofrecido"):
                        texto += ". " + tr("No ha pedido ayuda. Puedes ofrecérsela.")
                    ops.append(Opcion(texto, lambda r=r: atender([r]), ayuda=ayuda))
                    if (AE.decision(p, r.persona) not in ("practica", "ninguna")
                            and CC.tipo(p, r.persona) and not CC.en_silencio(p, r.persona)
                            and not r.persona.crisis_cotidiana.get("acompanada")):
                        ops.append(Opcion(tr("Rezar las oraciones de la Estrella por {n}").format(n=r.nombre),
                                          lambda r=r, caso=r.persona.crisis_cotidiana: rezar(r, caso)))
                elif s:
                    texto = tr("Acércate a {n}, a {m} metros").format(n=r.nombre, m=r.metros)
                    ops.append(Opcion(texto + ". " + AC.texto(r.motivos), ayuda=tr("Puedes ayudar a quince metros o menos.")))
                else:
                    texto = tr("Marcar a {n} en el GPS, a {m} metros").format(n=r.nombre, m=r.metros)
                    ops.append(Opcion(texto + ". " + AC.texto(r.motivos), lambda r=r: marcar(r), ayuda=tr("Puedes ayudar a quince metros o menos.")))
            return ops or [Opcion(tr("Nadie ha pedido ayuda aquí."))]

        menu = Menu(p.app, titulo, lista)
        p.app.abrir(menu)

    return Opcion(titulo + ". " + tr("Cerca: {n}").format(n=cerca), abrir, ayuda=ayuda)
