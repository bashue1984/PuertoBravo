"""Monturas locales para recorrer un mapa con los mandos de conducción."""
import math

from . import espiritu_estado as E
from .estado_infancia import en_curso as infancia
from .i18n import tr
from .menus import Menu, Opcion

# Identificador, plazas, velocidad, aceleración y distancia de cada reserva.
MONTURAS = {
    "eq_caballo": ("caballo", 1, 14, 4.5, 5000, 3500),
    "eq_camello": ("camello", 1, 10, 3.5, 6000, 12000),
    "eq_carruaje": ("carruaje", 3, 11, 3.0, 4200, 3200),
    "eq_diligencia": ("diligencia", 6, 9, 2.5, 4000, 3000),
    "eq_vaca": ("vaca", 1, 7, 2.2, 3200, 2500),
    "eq_buey": ("buey", 1, 6, 1.8, 5500, 4000),
    "eq_cuadriga": ("cuadriga", 2, 17, 5.2, 3700, 2900),
}


def modelo(ident):
    especie, plazas, vel, acel, _, _ = MONTURAS[ident]
    referencia = {"vaca": 1850, "buey": 2400, "cuadriga": 22500}.get(especie)
    nombres = {"caballo": tr("Caballo de silla"), "camello": tr("Camello del desierto"),
               "carruaje": tr("Carruaje de paseo"), "diligencia": tr("Diligencia de posta"),
               "vaca": tr("Vaca de la dehesa"), "buey": tr("Buey de tiro"), "cuadriga": tr("Cuádriga de carreras")}
    return dict(id=ident, nombre=nombres[especie], desc=ayuda(), plazas=plazas, valor_real_euros=referencia,
                solo_sin_conexion=True, sin_motor=True, montura=True, motor="caballos_galope", tono=.78,
                claxon="vaca" if especie in ("vaca", "buey") else "tranvia_campana" if especie == "camello" else "caballo_relincho",
                vel_max=vel, acel=acel, freno=8, salud=80 + plazas * 10, deposito=0, precio=0, valor=0)


def tipo(v):
    ficha = MONTURAS.get(getattr(v, "modelo", {}).get("id"))
    return ficha[0] if ficha else None


def _reservas(p, v):
    return p.j.deportes.cuadra.setdefault(v.modelo["id"], {"agua": 100., "pienso": 100.})


def resumen(p, v):
    d = _reservas(p, v)
    return tr("{nombre}. Pienso al {pienso} por ciento. Agua al {agua} por ciento.").format(
        nombre=v.nombre, pienso=math.ceil(d["pienso"]), agua=math.ceil(d["agua"]))


def _propio(p, v):
    caballo = p.j.deportes.caballo
    return caballo if caballo and tipo(v) == "caballo" and caballo.get("n") == v.nombre else None


def cuidar(p, v, recurso):
    if not tipo(v) or recurso not in ("agua", "pienso") or v.muerto:
        return ""
    d = _reservas(p, v)
    propio = _propio(p, v)
    if propio and d[recurso] <= 90:
        propio["carino"] = min(100, int(propio["carino"]) + 2)
        propio["forma"] = min(100, int(propio["forma"]) + 3)
        propio["ultimo"] = p.dia
    d[recurso] = 100.
    p.mez.sonar("beber" if recurso == "agua" else "comer", cat="interfaz")
    return resumen(p, v)


def recorrer(p, v, metros):
    if not tipo(v) or metros <= 0 or not p.cfg.v.get("epoca_caballos", True):
        return
    _, _, _, _, pienso, agua = MONTURAS[v.modelo["id"]]
    d = _reservas(p, v)
    antes = min(d["agua"], d["pienso"])
    d["agua"] = max(0., d["agua"] - 100 * metros / agua)
    d["pienso"] = max(0., d["pienso"] - 100 * metros / pienso)
    propio = _propio(p, v)
    if propio:
        propio["ultimo"] = p.dia
    if antes > 20 >= min(d["agua"], d["pienso"]):
        p.decir(resumen(p, v) + " " + tr("Bajas al paso. Busca un abrevadero en el móvil."))


def paso(p, v, metros):
    recorrer(p, v, metros)
    if abs(v.vel) <= .1:
        if v.canal:
            v.canal.parar()
            v.canal = None
        return
    if not v.canal:
        v.canal = p.son("caballos_galope", vol=.32, bucle=True)
    if v.canal:
        escala = {"vaca": .84, "buey": .72, "cuadriga": 1.22}.get(tipo(v), 1.)
        v.canal.tono(escala * (.55 + .6 * abs(v.vel) / max(1., v.modelo["vel_max"])))


def limite(p, v):
    d = _reservas(p, v)
    return 2.5 if p.cfg.v.get("epoca_caballos", True) and min(d["agua"], d["pienso"]) <= 20 else v.modelo["vel_max"]


def retirada(p, v):
    """Al agotarse la salud, la cuadra recoge la montura sin explosión de combustible."""
    if v.muerto:
        return
    v.salud, v.muerto, v.ardiendo = 0, True, -1.
    v.callar()
    if v is p.j.veh:
        p.salir_vehiculo(forzado=True)
    if p.ultimo_veh is v:
        p.ultimo_veh = None
    p.decir(tr("La cuadra ha retirado a {nombre} para atender al animal.").format(nombre=v.nombre), True)


def _disponible(p):
    return (E.local(p) and p.cfg.v.get("epoca_caballos", True) and E.puede_actuar(p) and not infancia(p)
            and not p.transicion and p.j.salud > 0 and p.mundo.tipo not in ("recinto", "mar")
            and getattr(p, "_combate_interior", None) is None)


def _abrevadero(l):
    return (l.id in ("hipodromo", "vs_coto", "ff_coto", "vs_granja")
            or l.tipo in ("estacion", "granja", "hotel")
            or {"plaza", "parque", "granja", "posada"}.intersection(l.id.split("_"))
            or l.get("montar_caballo") or l.get("cuadra_caballos"))


def _abrevaderos(p):
    x, y = p.pos()
    return sorted(((math.hypot(l.x - x, l.y - y), l) for l in p.mundo.lugares.values() if _abrevadero(l)),
                  key=lambda par: par[0])


def _cerca(p):
    if tipo(p.j.veh):
        return p.j.veh
    return min((v for v in p.vehiculos if tipo(v) and not v.muerto and v.dist(*p.pos()) <= 6),
               key=lambda v: v.dist(*p.pos()), default=None)


def _nombre(p, ident):
    propio = p.j.deportes.caballo
    if ident == "eq_caballo" and propio:
        return propio["n"]
    return p.modelos[ident]["nombre"]


def _ofrecida(p, ident):
    return ident not in ("eq_vaca", "eq_buey", "eq_cuadriga") or p.cfg.v.get("flota_viajera", True)


def _llamar(p, ident):
    """El animal vuelve a quien lo llama. No se crea uno nuevo al volver a llamar."""
    if p.j.veh or getattr(p, "pasajero", None) or p.nadando or not p.mundo.transitable(*p.pos()):
        return tr("Para llamar a la cuadra tienes que estar a pie y en tierra firme.")
    portatiles = p.j.flota_portatil.unidades
    if isinstance(portatiles, dict) and ident in portatiles:
        return tr("Tu montura ya está guardada. Abre Vehículos en el inventario para recuperarla.")
    if any(x["ficha"].get("modelo") == ident for x in p.pd_deposito()):
        return tr("Acude a cualquier comisaría para recoger el vehículo.")
    v = next((v for v in p.vehiculos if not v.muerto and v.modelo["id"] == ident), None)
    if v and (v.ocupado or v.ardiendo >= 0 or v.tag or v.ia not in ("aparcado", None)):
        return tr("La montura está ocupada.")
    if not v:
        v = p.crear_vehiculo(ident, *p.pos(), 0)
    v.nombre = _nombre(p, ident)
    v.x, v.y = p.pos()
    v.rumbo = p.j.rumbo
    v.propio, v.traido, v.robado, v.cerrado = True, True, False, False
    v.vel = 0.
    p.ultimo_veh = v
    p.son(v.modelo["claxon"], cat="interfaz")
    return resumen(p, v) + " " + tr("Pulsa F para subir.")


def ayuda():
    return tr("F para subir o bajar, flechas para conducir. El caballo propio conserva su nombre. La cuadra presta las demás monturas. El pienso y el agua se reponen en los abrevaderos.")


def opciones(p, lugar=None):
    if (lugar is not None and not _abrevadero(lugar)) or not _disponible(p):
        return []
    jugador, mundo = p.j, p.mundo

    def abrir():
        if _disponible(p) and mundo is p.mundo and jugador is p.j:
            _menu(p)

    return [Opcion(tr("Caballos, camellos y carruajes"), abrir, ayuda=ayuda())]


def _menu(p):
    app, j, mundo = p.app, p.j, p.mundo

    def vigente(m):
        return (_disponible(p) and p.j is j and p.mundo is mundo and app.pila and app.pila[-1] is m)

    def llamar(ident):
        if vigente(menu) and _ofrecida(p, ident):
            texto = _llamar(p, ident)
            if _cerca(p) and _cerca(p).modelo["id"] == ident and j.veh is None:
                volver()
            else:
                menu.refrescar(False)
            app.decir(texto, True)

    def volver():
        for m in reversed(tuple(app.pila)):
            if not isinstance(m, Menu) or not m.escapable or app.pila[-1] is not m or m.al_cerrar:
                break
            app.cerrar(m)

    def dar(v, recurso):
        if vigente(menu) and v is _cerca(p) and _en_posta(p) and abs(v.vel) < .1:
            texto = cuidar(p, v, recurso)
            menu.refrescar(False)
            app.decir(texto, True)

    def sitios():
        def marcar(l):
            if vigente(lista):
                volver()
                if p.j is j and p.mundo is mundo and _disponible(p):
                    p.gps_a_lugar(l)

        if vigente(menu):
            filas = [Opcion(tr("{nombre}. A {metros} metros.").format(nombre=l.nombre, metros=round(d)),
                            lambda l=l: marcar(l), ayuda=ayuda()) for d, l in _abrevaderos(p)]
            lista = Menu(app, tr("Abrevaderos"), filas)
            app.abrir(lista)

    def filas():
        v = _cerca(p)
        if v:
            yield Opcion(resumen(p, v), ayuda=ayuda())
            if _en_posta(p):
                if abs(v.vel) < .1:
                    yield Opcion(tr("Dar pienso del comedero"), lambda: dar(v, "pienso"), ayuda=ayuda())
                    yield Opcion(tr("Dar agua del abrevadero"), lambda: dar(v, "agua"), ayuda=ayuda())
                else:
                    yield Opcion(tr("Detente para usar el abrevadero."), ayuda=ayuda())
        if not j.veh:
            for ident in MONTURAS:
                if not _ofrecida(p, ident):
                    continue
                nombre = p.modelos[ident]["nombre"]
                if _nombre(p, ident) != nombre:
                    nombre += ". " + _nombre(p, ident)
                yield Opcion(tr("Llamar. {nombre}").format(nombre=nombre), lambda i=ident: llamar(i), ayuda=ayuda())
        if _abrevaderos(p):
            yield Opcion(tr("Abrevaderos"), sitios, ayuda=tr("Elige uno para marcarlo en el GPS."))
        else:
            yield Opcion(tr("En este mapa no hay abrevaderos."), ayuda=ayuda())

    menu = Menu(app, tr("Caballos, camellos y carruajes"), filas)
    app.abrir(menu)


def _en_posta(p):
    abrevaderos = _abrevaderos(p)
    return bool(abrevaderos and abrevaderos[0][0] <= 15)
