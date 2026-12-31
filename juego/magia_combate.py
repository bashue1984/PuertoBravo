"""Los hechizos gastan concentración y comparten el tiempo de ataque de las armas."""
import math

from . import ciclo_vida as C, equipo_especial, justicia_npc, magia, necesidades_npc, objetivos_area, pacifismo, reaccion_magia, trucos_armas
from . import recursos_infinitos as RI, nucleo_combate
from .entidades import Persona
from .i18n import tr


def _paso(p, metros):
    j = p.j
    if p.nadando or p.caida or p.mundo.tipo == "mar" or trucos_armas.posicion(p)[2]:
        return 0
    angulo = math.radians(j.rumbo)
    dx, dy = math.sin(angulo), math.cos(angulo)
    avance = 0
    for i in range(1, metros + 1):
        x, y = j.x + dx * i, j.y + dy * i
        if not p.mundo.transitable(x, y) or p.mundo.superficie(x, y) == "agua":
            break
        avance = i
    if avance:
        # La patrulla tiene que ver la salida. La llegada puede quedar fuera de su campo de visión.
        reaccion_magia.avisar(p)
        p.parar_paseo()
        p.teletransportar(j.x + dx * avance, j.y + dy * avance)
    return avance


def _enemigo(p, a):
    o = p.objetivo
    return (isinstance(o, Persona) and o.hostil and o.tipo not in ("aliado", "perro", "jugador")
            and trucos_armas.valido(p, o) and not nucleo_combate.blanco_protegido(p, o) and equipo_especial.vision(p, p.j, o)
            and (trucos_armas.fijado(p, o) or trucos_armas.distancia(p, o) <= a["alcance"]))


def _circulo(p, a, lance):
    j = p.j
    curados = int(j.salud < j.salud_max)
    if curados:
        j.salud = j.salud_max if lance.pleno else min(j.salud_max, j.salud + lance.fuerza(a["fuerza"]))
    for q in necesidades_npc.actores(p):
        if (q.tipo != "aliado" or q.hostil or q.tag or not trucos_armas.valido(p, q)
                or (getattr(q, "ciclo_vida", None) or {}).get("muerto")
                or trucos_armas.distancia(p, q) > a["radio"] or not justicia_npc.linea_visible(p, j, q)):
            continue
        maxima = p.salud_max_aliado(q)
        if q.salud < maxima:
            q.salud = maxima if lance.pleno else min(maxima, q.salud + lance.fuerza(a["fuerza"]))
            curados += 1
    return curados


def _cataclismo(p, a, lance):
    blancos = (tuple(necesidades_npc.actores(p)) if lance.pleno else
               objetivos_area.objetivos(p, a["alcance"], a["radio"], lance.fuerza(a["maximo"])))
    mundo, jugador, cuerpo = p.mundo, p.j, C.cuerpo(p)
    golpes = 0
    for q in blancos:
        if (p.mundo is not mundo or p.j is not jugador or C.cuerpo(p) is not cuerpo or jugador.veh
                or jugador.arma != magia.CATACLISMO or magia.CATACLISMO not in magia.aprendidos(p)):
            break
        if objetivos_area.valido(p, q, mapa_entero=lance.pleno):
            if not golpes:
                p.son("trueno", xy=(q.x, q.y), ref=18)
                p._t_ultimo_ataque = p.t
            if lance.pleno:
                p.danar_persona(q, q.salud, contacto_letal=True)
            else:
                p.danar_persona(q, lance.fuerza(a["fuerza"]))
            golpes += 1
    return golpes


def lanzar(p):
    j = p.j
    k = j.arma
    if (j.t_ataque > 0 or j.veh or p.rendido or k not in magia.aprendidos(p)
            or equipo_especial.incapacitado(p, j) or not p.sis.salud_social.puede_combatir()):
        if k in magia.VIOLENTOS and pacifismo.activo(p):
            pacifismo.avisar(p)
        return
    a = magia.ficha(p, k)
    coste = magia.coste(p, a)
    if coste is None:
        return
    firma = magia.firma(p, k)
    lance = magia.intento(p, k, getattr(p, "_percance_magia", None) == firma)
    if k == magia.SUTURA:
        if j.salud >= j.salud_max:
            return p.decir(tr("Ya tienes la salud al máximo."), True)
        j.salud = j.salud_max if lance.pleno else min(j.salud_max, j.salud + lance.fuerza(a["fuerza"]))
        p.son("curar")
        texto = tr("{hechizo}. Salud, {n}.").format(hechizo=a["nombre"], n=int(j.salud))
    elif k == magia.PASO:
        n = _paso(p, lance.fuerza(a["fuerza"]))
        if not n:
            return p.decir(tr("Sin paso."), True)
        p.son("teletransporte")
        texto = tr("{hechizo}. Avanzas {n} metros.").format(hechizo=a["nombre"], n=n)
    elif k == magia.CATACLISMO:
        n = _cataclismo(p, a, lance)
        if not n:
            if lance.pleno:
                return p.decir(tr("No quedan combatientes enemigos al alcance del hechizo en este mapa."), True)
            return p.decir(tr("Fija con Q a un enemigo visible a tu alcance."), True)
        texto = tr("{hechizo}. Enemigos alcanzados, {n}.").format(hechizo=a["nombre"], n=n)
    elif k == magia.COSECHA:
        n = lance.fuerza(a["fuerza"])
        if not RI.abastecer(p, agua=n, materiales=n, piezas=n):
            return p.decir(tr("No se han podido añadir suministros a tus reservas."), True)
        p.son("teletransporte")
        texto = tr("{hechizo}. Recibes {n} de agua, {n} materiales y {n} piezas.").format(hechizo=a["nombre"], n=n)
    elif k == magia.CIRCULO:
        n = _circulo(p, a, lance)
        if not n:
            return p.decir(tr("Nadie necesita curación en el círculo."), True)
        p.son("curar")
        texto = tr("{hechizo}. Personas curadas, {n}. Salud, {s}.").format(hechizo=a["nombre"], n=n, s=int(j.salud))
    elif k == magia.GUARDIA:
        n = p.sis.sombras.invocar(a, lance)
        if not n:
            return p.decir(tr("No hay sombras disponibles. Cada enemigo caído solo puede acudir una vez."), True)
        p.son("teletransporte")
        texto = tr("{hechizo}. Acuden {n} sombras durante {s} segundos.").format(hechizo=a["nombre"], n=n, s=a["duracion"])
    else:
        if not _enemigo(p, a):
            return p.decir(tr("Fija con Q a un enemigo visible a tu alcance."), True)
        o = p.objetivo
        p.son("trueno", xy=(o.x, o.y), ref=14)
        p._t_ultimo_ataque = p.t
        if lance.pleno:
            p.danar_persona(o, o.salud, contacto_letal=True)
        else:
            p.danar_persona(o, lance.fuerza(a["dano"]))
        texto = tr("{hechizo} sobre {nombre}.").format(hechizo=a["nombre"], nombre=o.nombre)
    j.foco -= coste
    j.t_ataque = a["cadencia"] * (2 if lance.percance else 1)
    p._percance_magia = None
    if p.app.partida is p and magia.firma(p, k) == firma:
        texto += " " + magia.anotar(p, k, lance)
    p.app.vibrar(.2, .35, 85)
    p.decir(texto, canal="combate")
    if k != magia.PASO and p.app.partida is p and p.j is j:
        reaccion_magia.avisar(p)
