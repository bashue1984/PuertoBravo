"""El directorio del mapa y la fila de puertas comparten las mismas direcciones."""
import math
from . import distritos as D, entradas_justicia as EJ, estacionamiento, espiritu_estado, epocas
from .i18n import tr
from .menus import Menu, Opcion


def _ayuda():
    return tr("Desde la calle, Mayúsculas Intro abre las puertas del distrito. Las entradas de la misma fila se pueden visitar a pie. Para las demás, marca el GPS.")


def _nombre(l):
    return l.nombre if l else tr("Depósito municipal de vehículos")


def _xy(p, l):
    return (l.x, l.y) if l else estacionamiento.entrada(p)


def _titulo(m, clave):
    if clave == "justicia" and not EJ.puertas(m):
        return tr("Distrito de justicia")
    return tr("Distrito de {nombre}").format(nombre=D.nombre(clave))


def _por_grupo(p, m):
    if m is p.mundo and p.sis.sedes.activo():
        p.sis.sedes.colocar()
    grupos = {}
    for l in m.lugares.values():
        clave = D.grupo(l)
        if clave and not epocas.motivo_destino(p, l):
            grupos.setdefault(clave, []).append(l)
    if m is p.mundo and estacionamiento.entrada(p):
        grupos.setdefault("justicia", []).append(None)
    return grupos


def _vigente(p, m, l, xy):
    if p.app.partida is not p or p.mapas.get(m.id) is not m:
        return False
    if l is None:
        return m is p.mundo and estacionamiento.entrada(p) == xy
    return m.lugares.get(l.id) is l and (l.x, l.y) == xy and not epocas.motivo_destino(p, l)


def _marcar(p, l):
    if l is None:
        estacionamiento._marcar_deposito(p)
    elif l.tipo == "base_rival":
        p.sis.sedes.marcar_base(l)
    else:
        p.gps_a_lugar(l, elegido=True)


def _cerca(p, m, l):
    if not l:
        return estacionamiento.en_deposito(p)
    return m is p.mundo and l is p.lugar_al_alcance()


def _a_pie(p, a, b):
    if (p.j.veh or p.pasajero or p.jus_preso() or p.interior or p.vuelo_alt() > 0 or p.transicion
            or getattr(p, "_combate_interior", None) or getattr(p, "_local", None)
            or espiritu_estado.observador(p)):
        return False
    # Solo una acera continua. Nunca cruzar una pared, trasladarse a otra manzana o salir de un recinto.
    x, y = a
    dx, dy = b[0] - x, b[1] - y
    pasos = math.ceil(math.hypot(dx, dy))
    return (0 < pasos <= 65 and min(abs(dx), abs(dy)) < .1
            and all(p.mundo.superficie(x + dx * i / pasos, y + dy * i / pasos) == "acera"
                    and p.mundo.transitable(x + dx * i / pasos, y + dy * i / pasos) for i in range(pasos + 1)))


def _abrir(p, m, clave, puertas, cerrar=None, entrar=None, origen=None):
    j = p.j
    inicio = _xy(p, origen) if entrar else None
    def accion(l, xy, modo):
        def ir():
            if (not p.app.pila or p.app.pila[-1] is not menu or p.j is not j or not _vigente(p, m, l, xy)):
                return p.decir(tr("Ese destino no está disponible."), True)
            if cerrar:
                if cerrar(menu) and _vigente(p, m, l, xy):
                    _marcar(p, l)
                return
            if (not _vigente(p, m, origen, inicio) or not _cerca(p, m, origen) or p.transicion
                    or p.jus_preso() or (modo == "pie" and not _a_pie(p, inicio, xy))):
                return p.decir(tr("Ese destino no está disponible."), True)
            p.app.cerrar(menu)
            if not p.app.pila or p.app.pila[-1] is not p or not _vigente(p, m, l, xy):
                return
            if modo == "gps":
                return _marcar(p, l)
            if modo == "pie":
                p.j.x, p.j.y = xy
                p.lugar_act = l
            if l is None:
                return estacionamiento.abrir_deposito(p)
            entrar(p, l)
        return ir

    def orden(l):
        d = math.dist(p.pos(), _xy(p, l)) if m is p.mundo else 0
        return (not (entrar and l is origen), d, _nombre(l).casefold())

    ops = []
    for l in sorted(puertas, key=orden):
        xy = _xy(p, l)
        if not xy:
            continue
        modo = "entrar" if entrar and l is origen else "pie" if entrar and _a_pie(p, inicio, xy) else "gps"
        verbo = (tr("Entrar en {nombre}") if modo == "entrar" else tr("Ir a pie a {nombre} y entrar")
                 if modo == "pie" else tr("Marcar {nombre} en el GPS"))
        ayuda = p.situar(*xy, _nombre(l)) if m is p.mundo else m.nombre
        ops.append(Opcion(verbo.format(nombre=_nombre(l)), accion(l, xy, modo), ayuda=ayuda))
    menu = Menu(p.app, _titulo(m, clave), ops, intro=_ayuda())
    p.app.abrir(menu)


def opcion(p, m, cerrar):
    if p.en_servidor or m.tipo in ("mar", "interior"):
        return []
    def mostrar():
        grupos = _por_grupo(p, m)
        if not grupos:
            return p.decir(tr("Ese destino no está disponible."), True)
        def distancia(k):
            return min(math.dist(p.pos(), _xy(p, l)) for l in grupos[k]) if m is p.mundo else 0
        ops = [Opcion(_titulo(m, k), lambda k=k: _abrir(p, m, k, grupos[k], cerrar=cerrar), ayuda=_ayuda())
               for k in sorted(grupos, key=lambda k: (distancia(k), D.nombre(k).casefold()))]
        p.app.abrir(Menu(p.app, tr("Distritos"), ops))
    return [Opcion(tr("Distritos"), mostrar, ayuda=tr("Elige un distrito y una entrada para marcarla en el GPS."))]


def puerta(p, l, entrar, *, todas=False):
    """Intro abre la fila judicial. Mayúsculas Intro sirve también en los demás distritos."""
    if (p.en_servidor or p.transicion or p.jus_preso() or p.interior or getattr(p, "_combate_interior", None)
            or not p.app.pila or p.app.pila[-1] is not p or espiritu_estado.observador(p)):
        return False
    m = p.mundo
    fila = EJ.puertas(m)
    if l is None and not estacionamiento.en_deposito(p):
        return False
    if fila and (l is None or l in fila[:2]):
        clave, puertas = "justicia", [fila[0], fila[1], None]
    elif todas:
        clave = D.grupo(l) if l else "justicia"
        puertas = _por_grupo(p, m).get(clave, [])
    else:
        return False
    if not puertas or l not in puertas:
        return False
    _abrir(p, m, clave, puertas, entrar=entrar, origen=l)
    return True
