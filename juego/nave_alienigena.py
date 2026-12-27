"""Entrega local de una aeronave por un contacto alienígena de confianza."""
from . import espiritu_estado as E
from .i18n import tr

ID = "nave_alienigena"


def modelo():
    """Modelo privado del catálogo de la partida. Vuelo vertical sin pista."""
    return dict(id=ID, familia_local=ID, solo_sin_conexion=True, vuela=True,
                nombre=tr("Nave alienígena Aurora"),
                desc=tr("Disco de despegue vertical. Pulsa D para despegar y F para aterrizar. Puedes guardarlo en un hangar."),
                aspecto=tr("Un disco de metal oscuro sin juntas. Un anillo de luz azul rodea la cabina."),
                motor="motor_helicoptero", tono=1.35, vel_max=96, acel=14, freno=16,
                salud=320, deposito=520, precio=320000, valor=0)


def _ya_entregada(p):
    return (any(v.modelo["id"] == ID and not v.muerto for v in p.vehiculos)
            or any(d.get("modelo") == ID for d in p.mis_lejos)
            or any(d.get("modelo") == ID for _, _, d in p.hangares_naves())
            or any(d.get("modelo") == ID for garaje in p.j.garajes.values() for d in garaje))


def _hueco(p):
    """Solo a distancia de F, sin cruzar una pared ni aterrizar sobre alguien."""
    m = p.mundo
    for dx, dy in ((4, 0), (-4, 0), (0, 4), (0, -4), (3, 3), (-3, 3), (3, -3), (-3, -3)):
        x, y = p.j.x + dx, p.j.y + dy
        if not (0 <= x <= m.ancho and 0 <= y <= m.alto):
            continue
        if not m.transitable(x, y) or m.superficie(x, y) == "agua" or not m.transitable(x - dx / 2, y - dy / 2):
            continue
        if any(not v.muerto and v.dist(x, y) < 5 for v in p.vehiculos):
            continue
        if not any(not q.muerto and q.dist(x, y) < 2 for q in p.personas):
            return x, y


def entregar(p, amistad):
    """El encuentro comprueba la amistad al aceptar. Devuelve vehículo o None y texto para el menú."""
    if not amistad:
        return None, tr("Los visitantes aún no confían en ti para entregarte su nave.")
    if not E.local(p) or not E.puede_actuar(p) or p.j.salud <= 0:
        return None, tr("Solo puedes recibir la nave en una partida individual mientras puedas actuar.")
    if (p.j.veh or p.nadando or p.caida or p.vuelo_alt() or p.interior or getattr(p, "_local", None)
            or getattr(p, "_combate_interior", None) or p.mundo.tipo in ("mar", "recinto")):
        return None, tr("Sal a pie a un espacio abierto en tierra firme para recibir la nave.")
    if _ya_entregada(p):
        return None, tr("Ya tienes una nave alienígena. Puedes localizarla en Mis vehículos.")
    if (p.modelos.get(ID) or {}).get("familia_local") != ID:
        return None, tr("El modelo de nave alienígena no está disponible en esta partida.")
    sitio = _hueco(p)
    if sitio is None:
        return None, tr("La nave no tiene sitio para aterrizar a tu lado. Busca un lugar despejado.")
    v = p.crear_vehiculo(ID, *sitio, 0, None)
    if not p.hacer_mio(v, callar=True):
        p.quitar_vehiculo(v)
        return None, tr("No puedes recibir la nave aquí.")
    p.vuelo_prep(v)
    return v, tr("Los visitantes te entregan la nave. {sitio}. Pulsa F para subir y D para despegar con el motor en marcha.").format(
        sitio=p.situar(v.x, v.y, v.nombre))
