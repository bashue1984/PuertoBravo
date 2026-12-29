"""Los hechizos gastan concentración y comparten el tiempo de ataque de las armas."""
import math

from . import equipo_especial, magia, pacifismo, reaccion_magia, trucos_armas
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
            and trucos_armas.valido(p, o) and equipo_especial.vision(p, p.j, o)
            and (trucos_armas.fijado(p, o) or trucos_armas.distancia(p, o) <= a["alcance"]))


def lanzar(p):
    j = p.j
    k = j.arma
    if (j.t_ataque > 0 or j.veh or p.rendido or k not in magia.aprendidos(p)
            or equipo_especial.incapacitado(p, j) or not p.sis.salud_social.puede_combatir()):
        if k == magia.RAYO and pacifismo.activo(p):
            pacifismo.avisar(p)
        return
    a = magia.ficha(p, k)
    coste = 0 if p.truco("concentracion_infinita") else a["coste"]
    if j.foco < coste:
        return p.decir(tr("Te falta concentración: {int} por ciento. Se recupera sola.").format(int=int(j.foco)), True)
    if k == magia.SUTURA:
        if j.salud >= j.salud_max:
            return p.decir(tr("Ya tienes la salud al máximo."), True)
        j.salud = min(j.salud_max, j.salud + a["fuerza"])
        p.son("curar")
        texto = tr("{hechizo}. Salud, {n}.").format(hechizo=a["nombre"], n=int(j.salud))
    elif k == magia.PASO:
        n = _paso(p, a["fuerza"])
        if not n:
            return p.decir(tr("Sin paso."), True)
        p.son("teletransporte")
        texto = tr("{hechizo}. Avanzas {n} metros.").format(hechizo=a["nombre"], n=n)
    else:
        if not _enemigo(p, a):
            return p.decir(tr("Fija con Q a un enemigo visible a tu alcance."), True)
        o = p.objetivo
        p.son("trueno", xy=(o.x, o.y), ref=14)
        p._t_ultimo_ataque = p.t
        p.danar_persona(o, a["dano"])
        texto = tr("{hechizo} sobre {nombre}.").format(hechizo=a["nombre"], nombre=o.nombre)
    j.foco -= coste
    j.t_ataque = a["cadencia"]
    p.app.vibrar(.2, .35, 85)
    p.decir(texto, canal="combate")
    if k != magia.PASO and p.app.partida is p and p.j is j:
        reaccion_magia.avisar(p)
