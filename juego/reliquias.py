"""Una carga sirve en el mapa del relato o en la calle, nunca en ambos."""
from . import armas_epocas, arsenal_epocas as AR, ciclo_vida as C, objetivos_area as zona, trucos_armas
from .i18n import tr
from .menus import Opcion


def _ficha(p, k):
    a = p.armas_d.get(k)
    if (k in AR.IDS and a and a.get("reliquia") and a["id"] == k and not trucos_armas.pendiente(p, k)
            and armas_epocas.disponible(p) and zona.permitido(p)):
        return a


def opcion(p, anio, vigente):
    k = AR.ident(anio)
    a = _ficha(p, k)
    recogidas = p.j.comunidad.nucleo.get("reliquias_recogidas", [])
    if not a or k in p.j.armas or not isinstance(recogidas, list) or k in recogidas:
        return []
    j, mundo, cuerpo = p.j, p.mundo, C.cuerpo(p)

    def reclamar():
        if (not vigente() or p.j is not j or p.mundo is not mundo or C.cuerpo(p) is not cuerpo
                or not p.app.pila or fila not in getattr(p.app.pila[-1], "opciones", ())
                or _ficha(p, k) is not a or k in j.armas):
            return
        lista = j.comunidad.nucleo.setdefault("reliquias_recogidas", [])
        if not isinstance(lista, list) or k in lista:
            return
        lista.append(k)
        menu = p.app.pila[-1]
        p.dar_arma(k, a["balas"])
        p.app.son("recoger_municion")
        menu.refrescar(False)

    fila = Opcion(tr("Reclamar reliquia de época") + ". " + a["nombre"], reclamar, ayuda=a["desc"])
    return [fila]


def ayuda(p, anio, guerra=False):
    a = _ficha(p, AR.ident(anio))
    if not a or a["id"] not in p.j.armas:
        return ""
    texto = (tr("Pulsa V durante la defensa del segundo puesto para repeler los ataques con una carga de {nombre}.")
             if guerra else tr("Pulsa V para abrir paso hasta el siguiente objetivo con una carga de {nombre}. Pulsa Intro al llegar."))
    return " " + texto.format(nombre=a["nombre"])


def _gastar(p, a, relato):
    m = p.j.armas.get(a["id"])
    if not isinstance(m, dict) or not all(type(m.get(k)) is int and m[k] >= 0 for k in ("cargador", "reserva")):
        return False
    if p.truco_municion(a):
        return True
    if m["cargador"]:
        m["cargador"] -= 1
        return True
    if m["reserva"]:
        if relato:
            m["reserva"] -= 1
            return True
        p.recargar()
    else:
        p.app.son("sin_balas")
        p.decir(tr("Sin munición."), True)
    return False


def activar(p, anio):
    k = AR.ident(anio)
    a = _ficha(p, k)
    if not a:
        return False
    if k not in p.j.armas:
        p.decir(tr("Reclama primero la reliquia de esta época."), True)
        return False
    if not _gastar(p, a, True):
        return False
    p.app.son(a["sonido"], vol=.55)
    return True


def disparar(p):
    j = p.j
    a = _ficha(p, j.arma)
    if not a or j.veh or j.t_ataque > 0 or not p.sis.salud_social.puede_combatir():
        return
    blancos = zona.objetivos(p, a["alcance"], a["radio"], a["maximo"])
    if not blancos:
        p.decir(tr("Fija con Q a un enemigo visible a tu alcance."), True)
        return
    if not _gastar(p, a, False):
        return
    mundo, cuerpo = p.mundo, C.cuerpo(p)

    def vigente():
        return (p.app.partida is p and p.j is j and p.mundo is mundo and C.cuerpo(p) is cuerpo
                and j.arma == a["id"] and j.arma in j.armas and not j.veh)

    p._t_ultimo_ataque = p.t
    j.t_ataque = a["cadencia"]
    p.son(a["sonido"], xy=(blancos[0].x, blancos[0].y), ref=14)
    p.app.vibrar(.25, .4, 100)
    alcanzados = 0
    for q in blancos:
        if not vigente():
            return
        if zona.valido(p, q):
            p.danar_persona(q, a["dano"])
            alcanzados += 1
    if vigente():
        p._ruido_disparo(*p.pos())
        p.decir(tr("{nombre}. Enemigos alcanzados: {n}.").format(nombre=a["nombre"], n=alcanzados), canal="combate")
