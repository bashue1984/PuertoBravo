"""Los hechizos gastan concentración y comparten el tiempo de ataque de las armas."""
import math

from . import ciclo_vida as C, equipo_especial, justicia_npc, magia, necesidades_npc, objetivos_area, pacifismo, reaccion_magia, trucos_armas
from . import blancos_magia, cuidados_nucleo, espectaculo_magia, nucleo_estado, recursos_infinitos as RI, seleccion_robo
from .entidades import Persona, Vehiculo
from .i18n import tr


def _paso(p, metros):
    j = p.j
    if j.veh or p.nadando or p.caida or p.mundo.tipo == "mar" or trucos_armas.posicion(p)[2]:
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


def _curar(p, q, a, lance):
    if isinstance(q, Persona):
        maxima = p.salud_max_aliado(q) if q.tipo == "aliado" else necesidades_npc.salud_referencia(p, q)
    else:
        maxima = q.salud_max
    herido = q.salud < maxima
    if herido:
        q.salud = maxima if lance.pleno else min(maxima, q.salud + lance.fuerza(a["fuerza"]))
    if q is not p.j and isinstance(q, Persona) and nucleo_estado.miembro(p, q):
        return cuidados_nucleo.sanar(p, q) or herido
    return herido


def _cerca(p, centro, q, radio):
    distancia = trucos_armas.distancia_area(p, trucos_armas.posicion(p, centro), trucos_armas.posicion(p, q), jugador=True)
    return distancia <= radio and justicia_npc.linea_visible(p, centro, q)


def _circulo(p, a, lance, centro):
    curados = int(_curar(p, centro, a, lance))
    if centro is not p.j and _cerca(p, centro, p.j, a["radio"]):
        curados += _curar(p, p.j, a, lance)
    for q in necesidades_npc.actores(p):
        if q is centro or q.hostil or not (q.tipo == "aliado" and not q.tag or nucleo_estado.miembro(p, q)):
            continue
        if (not trucos_armas.valido(p, q) or (getattr(q, "ciclo_vida", None) or {}).get("muerto")
                or not _cerca(p, centro, q, a["radio"])):
            continue
        curados += _curar(p, q, a, lance)
    return curados


def _blancos(p, a, lance, centro):
    if centro is not None and isinstance(centro, Persona) and nucleo_estado.miembro(p, centro):
        # Un asalto de entrenamiento jamás provoca daños colaterales.
        return (centro,)
    if lance.pleno:
        enemigos = tuple(q for q in necesidades_npc.actores(p) if q is not centro)
        return enemigos if centro is None else (centro, *enemigos)
    maximo = lance.fuerza(a["maximo"])
    if centro is None:
        return objetivos_area.objetivos(p, a["alcance"], a["radio"], maximo)
    cercanos = [q for q in necesidades_npc.actores(p) if q is not centro
                and objetivos_area.valido(p, q) and _cerca(p, centro, q, a["radio"])]
    pos = trucos_armas.posicion(p, centro)
    cercanos.sort(key=lambda q: trucos_armas.distancia_area(p, pos, trucos_armas.posicion(p, q), jugador=True))
    return (centro, *cercanos[:maximo - 1])


def _cataclismo(p, a, lance, centro):
    blancos = _blancos(p, a, lance, centro)
    mundo, jugador, cuerpo, veh = p.mundo, p.j, C.cuerpo(p), p.j.veh
    golpes = 0
    for q in blancos:
        if (p.mundo is not mundo or p.j is not jugador or C.cuerpo(p) is not cuerpo or jugador.veh is not veh
                or jugador.arma != magia.CATACLISMO or magia.CATACLISMO not in magia.disponibles(p)):
            break
        if q is not centro and not objetivos_area.valido(p, q, mapa_entero=lance.pleno):
            continue
        if blancos_magia.golpear(p, q, lance.fuerza(a["fuerza"]), pleno=lance.pleno):
            if not golpes:
                p.son("trueno", xy=(q.x, q.y), ref=18)
            golpes += 1
        elif q is centro:
            break
    return golpes


def _sin_blanco(p):
    p.decir(tr("Elige con Q, Tab o B una persona o un vehículo visible a tu alcance."), True)


def lanzar(p):
    j = p.j
    k = j.arma
    if (j.t_ataque > 0 or p.rendido or k not in magia.disponibles(p)
            or equipo_especial.incapacitado(p, j) or not p.sis.salud_social.puede_combatir()):
        if k in magia.VIOLENTOS and pacifismo.activo(p):
            pacifismo.avisar(p)
        return
    if getattr(p, "_prestamo_magia", None) == magia.firma(p, k) and k not in magia.aprendidos(p):
        return
    a = magia.ficha(p, k)
    coste = magia.coste(p, a)
    if coste is None:
        return
    firma = magia.firma(p, k)
    lance = magia.intento(p, k, getattr(p, "_percance_magia", None) == firma)
    centro = None
    if k in (magia.SUTURA, magia.CIRCULO, magia.CATACLISMO):
        elegido, q = seleccion_robo.estado(p)
        if elegido and (q is None or isinstance(q, (Persona, Vehiculo))):
            ofensivo = k == magia.CATACLISMO
            alcance = a["alcance"] if ofensivo else (magia.ficha(p, magia.RAYO) or {}).get("alcance", 0)
            centro = blancos_magia.objetivo(p, alcance, ofensivo=ofensivo)
            if centro is None:
                return _sin_blanco(p)
    if k == magia.SUTURA:
        if _curar(p, centro or j, a, lance):
            p.son("curar")
            texto = tr("{hechizo}. Salud, {n}.").format(hechizo=a["nombre"], n=int((centro or j).salud))
        elif isinstance(centro, Persona) and nucleo_estado.miembro(p, centro):
            texto = espectaculo_magia.actuar(p, centro)
        else:
            return p.decir(tr("Ya tienes la salud al máximo.") if centro is None else tr("El objetivo ya está al máximo."), True)
    elif k == magia.PASO:
        n = _paso(p, lance.fuerza(a["fuerza"]))
        if not n:
            return p.decir(tr("Sin paso."), True)
        p.son("teletransporte")
        texto = tr("{hechizo}. Avanzas {n} metros.").format(hechizo=a["nombre"], n=n)
    elif k == magia.CATACLISMO:
        n = _cataclismo(p, a, lance, centro)
        if not n:
            if lance.pleno:
                return p.decir(tr("No quedan combatientes enemigos al alcance del hechizo en este mapa."), True)
            return _sin_blanco(p)
        texto = tr("{hechizo}. Objetivos alcanzados, {n}.").format(hechizo=a["nombre"], n=n)
    elif k == magia.COSECHA:
        n = lance.fuerza(a["fuerza"])
        if not RI.abastecer(p, agua=n, materiales=n, piezas=n):
            return p.decir(tr("No se han podido añadir suministros a tus reservas."), True)
        p.son("teletransporte")
        texto = tr("{hechizo}. Recibes {n} de agua, {n} materiales y {n} piezas.").format(hechizo=a["nombre"], n=n)
    elif k == magia.CIRCULO:
        n = _circulo(p, a, lance, centro or j)
        if n:
            p.son("curar")
            texto = tr("{hechizo}. Objetivos atendidos, {n}. Tu salud, {s}.").format(hechizo=a["nombre"], n=n, s=int(j.salud))
        elif isinstance(centro, Persona) and nucleo_estado.miembro(p, centro):
            texto = espectaculo_magia.actuar(p, centro)
        else:
            return p.decir(tr("Nadie necesita curación en el círculo."), True)
    elif k == magia.GUARDIA:
        n = p.sis.sombras.invocar(a, lance)
        if not n:
            return p.decir(tr("No hay sombras disponibles. Cada enemigo caído solo puede acudir una vez."), True)
        p.son("teletransporte")
        texto = tr("{hechizo}. Acuden {n} sombras durante {s} segundos.").format(hechizo=a["nombre"], n=n, s=a["duracion"])
    else:
        o = blancos_magia.objetivo(p, a["alcance"], ofensivo=True)
        if o is None or not blancos_magia.golpear(p, o, lance.fuerza(a["dano"]), pleno=lance.pleno):
            return _sin_blanco(p)
        p.son("trueno", xy=(o.x, o.y), ref=14)
        texto = tr("{hechizo} sobre {nombre}.").format(hechizo=a["nombre"], nombre=o.nombre)
    j.foco -= coste
    j.t_ataque = a["cadencia"] * (2 if lance.percance else 1)
    p._percance_magia = None
    if p.app.partida is p and magia.firma(p, k) == firma:
        texto += " " + magia.anotar(p, k, lance, uso_real=True)
    p.app.vibrar(.2, .35, 85)
    p.decir(texto, canal="combate")
    if k != magia.PASO and p.app.partida is p and p.j is j:
        reaccion_magia.avisar(p)
