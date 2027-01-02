"""Un regalo por modelo y ventas posteriores de la tripulación aliada."""
from . import espiritu_estado as E, nucleo_estado as NE
from .estado_infancia import en_curso as infancia_activa
from .formato import euros
from . import rotulos_vehiculos
from .i18n import tr
from .menus import Opcion

ID = "nave_alienigena"
PLATILLO = "platillo_centella"
LANZADERA = "lanzadera_horizonte"
INODORO = "inodoro_orbital"
FLOTA = (ID, PLATILLO, LANZADERA, INODORO)
# La Aurora conserva su comportamiento y sus partidas anteriores.
PERFILES = {
    INODORO: dict(id=INODORO, crucero=216, alt_crucero=500, techo=1050, autonomia=370, ascenso=17, pista=False),
    PLATILLO: dict(id=PLATILLO, crucero=450, alt_crucero=880, techo=1700, autonomia=220, ascenso=30, pista=False),
    LANZADERA: dict(id=LANZADERA, crucero=310, alt_crucero=2300, techo=3800, autonomia=1600, ascenso=14, pista=True),
}


def modelo(ident=ID):
    """Modelo privado del catálogo de la partida."""
    if ident == INODORO:
        return dict(id=ident, familia_local=ident, solo_sin_conexion=True, vuela=True, submarino=True,
                    nombre=tr("Inodoro orbital"),
                    desc=tr("Inodoro volador y sumergible. Pulsa D para despegar y F para aterrizar o amerizar. En el mar, X para sumergirte o salir a la superficie. Usa el baño de a bordo desde el inventario."),
                    aspecto=tr("Un trono de porcelana bajo una burbuja transparente. Dos aletas plateadas se despliegan al tocar el agua."),
                    motor="motor_helicoptero", tono=1.55, vel_max=60, acel=12, freno=15,
                    salud=190, deposito=250, precio=195000, valor=0)
    if ident == PLATILLO:
        return dict(id=ident, familia_local=ident, solo_sin_conexion=True, vuela=True,
                    nombre=tr("Platillo volante Centella"),
                    desc=tr("Platillo ligero de ascenso rápido y corto alcance. Despega y aterriza en vertical."),
                    aspecto=tr("Un disco de cristal con tres aros que giran alrededor de la cabina."),
                    motor="motor_helicoptero", tono=1.65, vel_max=125, acel=25, freno=27,
                    salud=170, deposito=220, precio=365000, valor=0)
    if ident == LANZADERA:
        return dict(id=ident, familia_local=ident, solo_sin_conexion=True, vuela=True,
                    nombre=tr("Lanzadera Horizonte"),
                    desc=tr("Lanzadera pesada de gran autonomía y techo alto. En vuelo realista necesita pista para aterrizar sin daños."),
                    aspecto=tr("Una nave de alas plegables con dos motores bajo un casco de cerámica negra."),
                    motor="motor_avioneta", tono=.72, vel_max=86, acel=7, freno=11,
                    salud=540, deposito=1360, precio=510000, valor=0)
    if ident != ID:
        raise KeyError(ident)
    return dict(id=ID, familia_local=ID, solo_sin_conexion=True, vuela=True,
                nombre=tr("Nave alienígena Aurora"),
                desc=tr("Disco de despegue vertical. Pulsa D para despegar y F para aterrizar. Puedes guardarlo en un hangar."),
                aspecto=tr("Un disco de metal oscuro sin juntas. Un anillo de luz azul rodea la cabina."),
                motor="motor_helicoptero", tono=1.35, vel_max=96, acel=14, freno=16,
                salud=320, deposito=520, precio=320000, valor=0)


def _alianza(p):
    d = p.j.comunidad.nucleo
    a = d.get("alianza_alienigena") if isinstance(d, dict) else None
    return a if isinstance(a, dict) and a.get("v") == 1 else {}


def _tripulacion(p, a):
    miembros = NE.miembros(p)
    for k, ident in a.get("miembros", {}).items():
        r = miembros.get(ident)
        if (k in a.get("rescatados", ()) and k not in a.get("entregados", ())
                and isinstance(r, dict) and r.get("id") == ident and isinstance(r.get("escolta_alienigena"), dict)
                and not r.get("vida", {}).get("muerto") and not r.get("vida", {}).get("desaparecido")):
            return True
    return False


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


def entregar(p, amistad, ident=ID, *, precio=None):
    """Solo una fila con el precio visible puede cobrar por una entrega posterior."""
    a = _alianza(p)
    if ident not in FLOTA:
        return None, tr("El modelo de nave alienígena no está disponible en esta partida.")
    if (not amistad or (a and not _tripulacion(p, a)) or (ident != ID and a.get("confianza", 0) < 100)):
        return None, tr("Los visitantes aún no confían en ti para entregarte su nave.")
    if (not E.local(p) or not E.puede_actuar(p) or p.j.salud <= 0 or infancia_activa(p)
            or p.transicion or p.jus_preso() or p.sis.posesion.vista_remota()):
        return None, tr("Solo puedes recibir la nave en una partida individual mientras puedas actuar.")
    if (p.j.veh or p.nadando or p.caida or p.vuelo_alt() or p.interior or getattr(p, "_local", None)
            or getattr(p, "_combate_interior", None) or p.mundo.tipo in ("mar", "recinto")):
        return None, tr("Sal a pie a un espacio abierto en tierra firme para recibir la nave.")
    ficha = p.modelos.get(ident) or {}
    if ficha.get("familia_local") != ident:
        return None, tr("El modelo de nave alienígena no está disponible en esta partida.")
    # El recibo del regalo se conserva incluso si se vende o pierde el vehículo.
    recibido = ident in p.j.comunidad.nucleo.get("naves_recibidas", ())
    if recibido:
        if type(precio) is not int or precio <= 0 or precio != ficha.get("precio"):
            return None, tr("Este pedido ya no está disponible.")
        if p.j.dinero < precio:
            return None, tr("No llevas el importe en efectivo. Necesitas {precio}.").format(precio=euros(precio))
    elif precio is not None:
        return None, tr("Este pedido ya no está disponible.")
    sitio = _hueco(p)
    if sitio is None:
        return None, tr("La nave no tiene sitio para aterrizar a tu lado. Busca un lugar despejado.")
    v = p.crear_vehiculo(ident, *sitio, 0, None)
    if recibido and (not p.puede_ser_mio(v) or not p.pagar(precio)):
        p.quitar_vehiculo(v)
        return None, tr("No puedes recibir la nave aquí.")
    p.vuelo_prep(v)
    # El catálogo de mundo importa este módulo antes de inicializar Partida.
    from . import compras_flota as CF
    if recibido and (mensaje := CF.guardar(p, v)):
        return v, mensaje
    if not p.hacer_mio(v, callar=True):
        if recibido:
            p.j.dinero += precio
        p.quitar_vehiculo(v)
        return None, tr("No puedes recibir la nave aquí.")
    if not recibido:
        p.sis.nucleo.estado().setdefault("naves_recibidas", []).append(ident)
    return v, tr("Los visitantes te entregan la nave. {sitio}. Pulsa F para subir y D para despegar con el motor en marcha.").format(
        sitio=p.situar(v.x, v.y, v.nombre))


def opciones_flota(p, ejecutar=None):
    """El menú del encuentro puede añadir su comprobación de contacto al seleccionar."""
    a = _alianza(p)
    if not E.local(p) or not _tripulacion(p, a):
        return []
    jugador, mapa = p.j, p.mundo

    def crear(ident, nombre):
        ficha = modelo(ident)
        precio = ficha["precio"] if ident in jugador.comunidad.nucleo.get("naves_recibidas", ()) else None
        if precio:
            nombre = tr("Comprar {nombre} por {precio}").format(nombre=ficha["nombre"], precio=euros(precio))
            nombre = rotulos_vehiculos.rotular(p, ident, nombre)

        def pedir():
            return entregar(p, _tripulacion(p, _alianza(p)), ident, precio=precio)[1]

        def elegir():
            menu = p.app.pila[-1] if p.app.pila else None
            if p.j is not jugador or p.mundo is not mapa or opcion not in getattr(menu, "opciones", ()):
                return
            if ejecutar is not None:
                return ejecutar(pedir, True)
            mensaje = pedir()
            p.app.cerrar(menu)
            p.decir(mensaje, True)

        ayuda = ficha["desc"] + " " + tr("La primera unidad de cada modelo es gratis. Las siguientes se pagan en efectivo. Pídela a pie al aire libre.")
        opcion = Opcion(nombre, elegir, ayuda=ayuda)
        return opcion

    ops = [crear(ID, tr("Pedir la nave Aurora"))]
    if a.get("confianza", 0) >= 100:
        ops.append(crear(PLATILLO, tr("Pedir el platillo volante Centella")))
        ops.append(crear(LANZADERA, tr("Pedir la lanzadera Horizonte")))
        ops.append(crear(INODORO, tr("Aceptar el inodoro orbital de regalo")))
    return ops
