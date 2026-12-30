"""Rondas de faroleros. El estado se deriva del reloj local, también después de una ausencia."""
import math

from . import conservacion_urbana as CU, estado_redes as ER, infraestructura_epocas as IE, redes_urbanas as R
from .almacen_industrial import zona
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


MANUALES = ("antorcha", "aceite", "gas")
ORDEN = MANUALES + ("electrica", "led", "orbital")


def disponible(p, e=None):
    return (ER.disponible(p) and CU.opcion(p, "alumbrado")
            and (e is not None or p.mundo.tipo not in ("mar", "recinto", "interior")))


def _modelos(p, anio):
    return [f for f in p.datos.get("alumbrado", ()) if f.get("id") in ORDEN and f.get("nombre")
            and type(f.get("desde")) is int and f["desde"] <= anio
            and type(f.get("paga")) is int and 0 <= f["paga"] <= 500
            and type(f.get("amanecer")) is int and 0 <= f["amanecer"] < 12
            and type(f.get("anochecer")) is int and 12 <= f["anochecer"] < 24]


def _puntos(p, e):
    if e is not None:
        return [(k, nombre, None) for k, nombre in zip(IE.PUNTOS, (
            tr("Fuente"), tr("Plaza de la energía"), tr("Desagüe"), tr("Puesto de comunicaciones")))]
    puntos = list(CU.viales(p))
    if puntos:
        return puntos
    return [("calzada", getattr(p.mundo, "nombre", p.mundo.id), ER.punto(p, "calzada"))]


def _hora(p, e):
    if e is None:
        return p.dia * 1440 + int(p.reloj)
    # Cada turno del capítulo corresponde a una hora de la ronda. Se empieza al atardecer.
    return (18 + IE._cuenta(e).get("turno", 0)) * 60


def _averia(p, e, red, xy):
    if e is not None:
        return not IE.disponible(e, IE.PUNTOS[1])
    if not red:
        return True
    barrio = p.mundo.barrio(*xy) if hasattr(p.mundo, "barrio") else None
    return bool(barrio and p.sis.apagones.en(p.mundo.id, barrio["id"]))


def ronda(p, e=None):
    if not disponible(p, e):
        return []
    anio = e.anio if e else ER.era(p)
    opciones = _modelos(p, anio)
    if not opciones:
        return []
    actual = max(opciones, key=lambda f: f["desde"])
    manual = max((f for f in opciones if f["id"] in MANUALES), key=lambda f: f["desde"], default=actual)
    reloj = _hora(p, e)
    puntos = _puntos(p, e)
    red = e is not None or actual["id"] in MANUALES or R.red_publica(p, "luz")
    hecho = zona(p, e.anio if e else None).get("ronda_faroles", {})
    filas = []
    espera = 60 if e else max(1, min(5, 120 // len(puntos)))
    contador = 0
    for i, (k, nombre, xy) in enumerate(puntos):
        # La red antigua sigue encendida en calles alternas durante la transición a la electricidad.
        f = manual if actual["id"] == "electrica" and anio < 1940 and i % 2 == 0 else actual
        noche = not (60 * f["amanecer"] <= reloj % 1440 < 60 * f["anochecer"])
        hora = f["anochecer" if noche else "amanecer"] * 60
        transcurrido = (reloj - hora) % 1440
        inicio = reloj - transcurrido
        a_mano = f["id"] in MANUALES
        if a_mano:
            contador += 1
        falta = a_mano and transcurrido < contador * espera and hecho.get(k) != inicio
        operativo = CU.abierto(p, k, e.anio if e else None)
        corte = not a_mano and noche and _averia(p, e, red, xy)
        estado = bool(operativo and not corte and (noche != falta))
        filas.append(dict(id=k, lugar=nombre, xy=xy, ficha=f, encendida=estado, falta=falta and operativo,
                          inicio=inicio, corte=corte, operativo=operativo, noche=noche))
    return filas


def _puesto(filas):
    return next((x for x in filas if x["falta"]), None)


def descripcion(f, puesto):
    estado = tr("encendidas") if f["encendida"] else tr("apagadas")
    if not f["operativo"]:
        estado = tr("pendientes de reparación")
    elif f["corte"]:
        estado = tr("apagadas por el corte de luz")
    if puesto is f:
        estado += ". " + (tr("El farolero está encendiendo las luces.") if f["noche"] else tr("El farolero está apagando las luces."))
    return tr("{sitio}. {tipo}, {estado}.").format(sitio=f["lugar"], tipo=tr(f["ficha"]["nombre"]), estado=estado)


def cerca(p):
    if not disponible(p):
        return ""
    filas = ronda(p)
    f = min(filas, key=lambda x: math.dist(p.pos(), x["xy"]), default=None)
    if not f or math.dist(p.pos(), f["xy"]) > 15:
        return ""
    return " " + descripcion(f, _puesto(filas))


def _trabajar(p, e, f):
    punto = _puesto(ronda(p, e))
    if not punto or (punto["id"], punto["inicio"]) != (f["id"], f["inicio"]):
        return ""
    if e is None and (p.j.veh or p.nadando or p.vuelo_alt() or p.caida or math.dist(p.pos(), punto["xy"]) > 12):
        return tr("Acércate al farolero a pie, a doce metros o menos.")
    zona(p, e.anio if e else None).setdefault("ronda_faroles", {})[f["id"]] = f["inicio"]
    pago = punto["ficha"]["paga"]
    if pago:
        p.dar_dinero(pago)
    p.son("menu_ok", cat="interfaz")
    return tr("Gracias por ayudar en la ronda. Cobras {pago}.").format(pago=euros(pago))


def opcion(p, vigente, e=None):
    if not disponible(p, e) or not _modelos(p, e.anio if e else ER.era(p)):
        return []
    j, mundo, app = p.j, p.mundo, p.app

    def abrir():
        if not vigente() or p.j is not j or p.mundo is not mundo or not disponible(p, e):
            return
        if not app.pila or entrada not in getattr(app.pila[-1], "opciones", ()):
            return
        origen = app.pila[-1]

        def activa():
            return (app.partida is p and p.j is j and p.mundo is mundo and app.pila[-2:] == [origen, menu]
                    and vigente() and disponible(p, e) and not p.transicion and j.salud > 0)

        def ayudar(f):
            if activa():
                txt = _trabajar(p, e, f)
                menu.refrescar(False)
                if txt:
                    p.decir(txt, True)

        def localizar(f):
            if activa() and f["xy"] is not None:
                p.fijar_gps(*f["xy"], f["lugar"])

        def filas():
            puntos = ronda(p, e)
            puesto = _puesto(puntos)
            if puesto:
                yield Opcion(tr("Ayudar al farolero en {sitio}").format(sitio=puesto["lugar"]), lambda: ayudar(puesto),
                             ayuda=tr("Ayuda a encender o apagar este tramo. Cada tramo se paga una sola vez por ronda."))
            if e is None:
                puntos.sort(key=lambda f: (f is not puesto, math.dist(p.pos(), f["xy"])))
            for f in puntos:
                yield Opcion(descripcion(f, puesto), (lambda f=f: localizar(f)) if e is None else None, ayuda=ayuda)

        menu = Menu(app, titulo, filas)
        app.abrir(menu)

    titulo = tr("Alumbrado de las calles")
    ayuda = (tr("Las rondas siguen el reloj de la época. Espera turnos locales para ver cómo cambia el alumbrado.") if e else
             tr("Consulta la luz de cada calle. Intro marca el punto en el GPS. Las rondas pasan al anochecer y al amanecer."))
    entrada = Opcion(titulo, abrir, ayuda=ayuda)
    return [entrada]
