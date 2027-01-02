"""Flota de viaje. El catálogo recupera las aeronaves por modelo sin ponerlas en el tráfico."""
from . import equitacion, espiritu_estado, estado_infancia, nave_alienigena
from .formato import euros
from . import compras_flota as CF
from .i18n import tr
from .menus import Menu, Opcion
from .modelos_viajeros import AERONAVES


def _disponible(p):
    return (p.cfg.v.get("flota_viajera", True) and espiritu_estado.local(p) and espiritu_estado.puede_actuar(p)
            and not estado_infancia.en_curso(p) and p.j.salud > 0 and not p.transicion
            and not p.jus_preso() and not p.sis.posesion.vista_remota())


def adquirida(p, ident):
    if ident not in AERONAVES:
        return False
    inventario = p.j.flota_portatil.unidades
    return ((isinstance(inventario, dict) and ident in inventario) or any(v.modelo["id"] == ident for v in p.mis_vivos())
            or any(d.get("modelo") == ident for d in p.mis_lejos)
            or any(d.get("modelo") == ident for _, _, d in p.hangares_naves())
            or any(d.get("modelo") == ident for garaje in p.j.garajes.values() for d in garaje))


def _entregar(p, ficha):
    if (not _disponible(p) or p.app.partida is not p or not ficha.get("vuelo_viajero")
            or p.modelos.get(ficha["id"]) is not ficha or adquirida(p, ficha["id"])):
        return False, tr("Este pedido ya no está disponible.")
    if (p.j.veh or getattr(p, "pasajero", None) or p.nadando or p.caida or p.vuelo_alt()
            or p.interior or getattr(p, "_local", None) or getattr(p, "_combate_interior", None)
            or p.mundo.tipo in ("mar", "recinto", "interior")):
        return False, tr("Sal a pie a un espacio abierto en tierra firme para recibir la nave.")
    sitio = nave_alienigena._hueco(p)
    if sitio is None:
        return False, tr("La nave no tiene sitio para aterrizar a tu lado. Busca un lugar despejado.")
    if p.j.dinero < ficha["precio"]:
        return False, tr("No llevas el importe en efectivo. Necesitas {precio}.").format(precio=euros(ficha["precio"]))
    v = p.crear_vehiculo(ficha["id"], *sitio, 0, None)
    if not p.puede_ser_mio(v) or not p.pagar(ficha["precio"]):
        p.quitar_vehiculo(v)
        return False, tr("No puedes recibir la nave aquí.")
    p.vuelo_prep(v)
    if mensaje := CF.guardar(p, v):
        p.son("trato", cat="interfaz")
        return True, mensaje
    if not p.hacer_mio(v, callar=True):
        p.dar_dinero(ficha["precio"])
        p.quitar_vehiculo(v)
        return False, tr("No puedes recibir la nave aquí.")
    p.ultimo_veh = v
    p.son("trato", cat="interfaz")
    return True, tr("Recibes {nombre}. {sitio}. Pulsa F para subir y D con el motor en marcha para despegar.").format(
        nombre=v.nombre, sitio=p.situar(v.x, v.y, v.nombre))


def _ayuda(m):
    a = m["vuelo_viajero"]
    return tr("{descripcion} Plazas, {plazas}. Crucero, {crucero} kilómetros por hora. "
              "Autonomía, {km} kilómetros. Techo, {techo} metros. Intro compra y entrega en tierra firme.").format(
        descripcion=m["desc"], plazas=m["plazas"], crucero=a["crucero"], km=a["autonomia"], techo=a["techo"])


def opcion(p):
    if not _disponible(p):
        return []
    app, j, mundo = p.app, p.j, p.mundo
    cuerpo = j.comunidad.ciclo_vida.get("jugador")
    titulo = tr("Flota de viaje entre épocas")

    def vigente():
        return (app.partida is p and p.j is j and p.mundo is mundo
                and j.comunidad.ciclo_vida.get("jugador") is cuerpo and _disponible(p))

    def abrir():
        if not vigente():
            return

        def comprar(m):
            if not vigente() or not app.pila or app.pila[-1] is not menu:
                return
            ok, texto = _entregar(p, m)
            if ok:
                while app.pila and isinstance(app.pila[-1], Menu) and app.pila[-1].escapable and not app.pila[-1].al_cerrar:
                    app.cerrar(app.pila[-1])
            app.decir(texto, True)

        def filas():
            yield from equitacion.opciones(p)
            for k in AERONAVES:
                m = p.modelos.get(k)
                if m and m.get("vuelo_viajero"):
                    if adquirida(p, k):
                        texto = tr("{nombre}. En tu flota.").format(nombre=m["nombre"])
                        yield Opcion(texto, ayuda=tr("Consulta Mis vehículos, tus hangares o los vehículos de tu inventario."))
                    else:
                        texto = tr("Comprar {nombre} por {importe}").format(nombre=m["nombre"], importe=euros(m["precio"]))
                        yield Opcion(texto, lambda m=m: comprar(m), ayuda=_ayuda(m))

        menu = Menu(app, titulo, filas)
        app.abrir(menu)

    return [Opcion(titulo, abrir, ayuda=tr("En la cuadra puedes pedir un caballo, camello, vaca, buey o cuádriga. También puedes comprar una aeronave en cualquier época. "
                                          "F permite conducir o subir como pasajero cuando hay más plazas."))]
