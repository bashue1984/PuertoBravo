"""Equipos de jardinería y limpieza. El trabajo y el combate gastan la misma reserva."""
import math
import re

from . import baterias_truco, combustible, defensa_propia, epocas, espiritu_estado, estado_infancia, estado_redes
from . import infancia_pertenencias, pacifismo, posesion_estado, productos_limpieza as PL, redes_urbanas, trucos_armas
from .formato import euros
from .i18n import tr
from . import reservas_locales as RL
from .menus import Menu, Opcion


TAREAS = ("segar", "soplar", "aspirar", "pulir", "barrer", "basura", "alcantarilla")
ENERGIAS = ("manual", "bateria", "gasolina")


def _valida(f):
    if (not isinstance(f, dict) or not isinstance(f.get("id"), str) or not re.fullmatch(r"urb_[a-z0-9_]{1,40}", f["id"])
            or f.get("tarea") not in TAREAS or f.get("energia") not in ENERGIAS
            or not all(isinstance(f.get(k), str) and f[k].strip() for k in ("nombre", "desc", "sonido"))):
        return False
    limites = {"precio": (1, 1000000), "cargador": (0, 1000), "recarga": (0, 100000),
               "rendimiento": (1, 3), "dano": (1, 10000)}
    return (all(type(f.get(k)) is int and lo <= f[k] <= hi for k, (lo, hi) in limites.items())
            and all(espiritu_estado.finito(f.get(k)) and .1 <= f[k] <= hi for k, hi in (("alcance", 1000), ("cadencia", 60)))
            and (f["energia"] == "manual") == (f["cargador"] == 0))


def _energia(a):
    return {"manual": tr("A mano"), "bateria": tr("Batería"), "gasolina": tr("Gasolina")}[a["energia"]]


def _ficha(a):
    detalle = tr("{fuente}. Unidades por pasada, {n}.").format(fuente=_energia(a), n=a["rendimiento"])
    if a["energia"] == "manual":
        detalle += " " + tr("Gasta aliento. Lo recuperas al descansar.")
    else:
        detalle += " " + tr("Autonomía, {n} usos. Repón la carga en Equipo de limpieza y jardinería.").format(n=a["cargador"])
    if a["vaiven"]:
        detalle += " " + tr("Pulsa dos veces, una para la ida y otra para la vuelta.")
    return detalle + " " + tr("A pie, elige el equipo en I, Armas. Espacio para iniciar el turno y trabajar. Si fijas un blanco con Q, Espacio ataca. Guarda el equipo con 0.")


def registrar(p):
    """Solo el inventario local. Las herramientas se conservan al desactivar los servicios."""
    if not defensa_propia.local(p):
        return
    for f in p.datos.get("maquinas_limpieza", ()):
        if not _valida(f) or f["id"] in p.armas_d:
            continue
        a = {k: f[k] for k in ("id", "nombre", "tarea", "energia", "precio", "cargador", "recarga", "rendimiento", "dano", "alcance", "cadencia", "sonido")}
        a.update(tipo="cuerpo", especial="limpieza", donde="limpieza", vaiven=f.get("vaiven") is True,
                 precision=1., ruido=0, sonido_acierto="golpe")
        a["desc"] = f["desc"] + " " + _ficha(a)
        p.armas_d[a["id"]] = a
        p.orden_armas.append(a["id"])


def _activo(p):
    return (estado_redes.disponible(p) and espiritu_estado.puede_actuar(p) and not espiritu_estado.en_espiritu(p)
            and not posesion_estado.activa(p) and not estado_infancia.en_curso(p) and not infancia_pertenencias.menor(p)
            and not p.jus_preso() and not p.transicion and not p.rendido and p.j.salud > 0
            and getattr(p, "_cm_autor_npc", None) is None and getattr(p, "_dano_aliado", None) is None
            and not (p.mision and p.mision["def"].get("solo_punos") and not p.truco_gimnasio()))


def vehiculo(p):
    """Máquina al mando del jugador, también al abrir el menú del trabajo."""
    v = p.j.veh
    if (v is None or not v.modelo.get("equipo_limpieza") or not v.modelo.get("familia_local")
            or not _activo(p) or p.chofer_conduce() or getattr(p, "pasajero", None) is not None
            or v.muerto or v.ardiendo >= 0 or v.salud <= 0 or getattr(v, "alt", 0) or v not in p.vehiculos
            or getattr(v, "mapa", p.mundo.id) != p.mundo.id):
        return None
    return v


def _montada(p, v):
    a = p.armas_d.get(v.modelo["equipo_limpieza"])
    if a and a.get("especial") == "limpieza":
        return dict(a, id=v.modelo["familia_local"], nombre=v.nombre, desc=v.modelo["desc"], vaiven=False,
                    energia="bateria" if v.modelo.get("electrico") else "gasolina", rendimiento=3,
                    dano=a["dano"] * 2, alcance=max(3., a["alcance"]), vehiculo=True)


def portatiles(p):
    return [a for a in p.armas_d.values() if a.get("especial") == "limpieza"]


def disponibles(p):
    if p.j.veh:
        v = vehiculo(p)
        a = _montada(p, v) if v else None
        return [a] if a else []
    if not _activo(p) or p.nadando or p.caida or getattr(p, "pasajero", None) is not None:
        return []
    return [a for a in portatiles(p) if a["id"] in p.j.armas and infancia_pertenencias.permitido(p, "armas", a["id"])]


def _equipo(p, ident):
    return next((a for a in disponibles(p) if a["id"] == ident), None)


def _sin_gasto(p, a):
    if a["energia"] == "manual":
        return not p.al_activo()
    if a.get("vehiculo"):
        return (not p.gasta(p.j.veh) or p.truco_sin_gasto(p.j.veh)
                or a["energia"] == "bateria" and p.es_mio(p.j.veh) and baterias_truco.activo(p))
    return baterias_truco.activo(p) if a["energia"] == "bateria" else p.truco("combustible_infinito")


def _cargas(p, a):
    n = p.j.armas[a["id"]].get("cargador", 0)
    return min(a["cargador"], max(0, n)) if type(n) is int else 0


def _estado(p, a):
    if _sin_gasto(p, a):
        return tr("{fuente}, sin consumo").format(fuente=_energia(a))
    if a.get("vehiculo"):
        return tr("{fuente}, {n} por ciento").format(fuente=_energia(a), n=round(100 * p.litros(p.j.veh) / combustible.capacidad(p.j.veh)))
    if a["energia"] == "manual":
        return tr("Aliento, {n} por ciento").format(n=int(p.al_valor()))
    return tr("{fuente}, {n} de {total} usos").format(fuente=_energia(a), n=_cargas(p, a), total=a["cargador"])


def etiqueta(p, ident):
    a = _equipo(p, ident)
    if a:
        return a["nombre"] + ", " + _estado(p, a)
    return " ".join((p.armas_d.get(ident, {}).get("nombre", ""), tr("Equipo no disponible."))).strip()


def _aviso(p, texto):
    p.son("error", cat="interfaz", vol=.45)
    p.decir(texto, True)
    return False


def _vaiven(p, a, blanco):
    """El primer movimiento no hace trabajo. La vuelta pertenece a este cuerpo, herramienta y lugar."""
    ida = getattr(p, "_ida_limpieza", None)
    vuelta = (p.j, p.mundo, a["id"], blanco, p.j.armas[a["id"]])
    if (ida and ida[0] == vuelta and ida[0][-1] is vuelta[-1] and math.dist(ida[1], p.pos()) <= a["alcance"]
            and 0 <= p.t - ida[2] <= 15):
        p._ida_limpieza = None
        return True
    p._ida_limpieza = (vuelta, p.pos(), p.t)
    p.son(a["sonido"], vol=.38, tono=.8)
    p.decir(tr("Abres el fuelle. Repite para cerrarlo y soplar.") if a["tarea"] == "soplar"
            else tr("Empujas hacia delante. Repite para tirar hacia atrás y completar la pasada."), True)
    return False


def consumir(p, ident, *, blanco=None):
    """Una operación válida. Un fallo o la ida de un vaivén no liquidan el trabajo."""
    a = _equipo(p, ident)
    if not a:
        return _aviso(p, tr("Equipo no disponible."))
    libre = _sin_gasto(p, a)
    if a.get("vehiculo"):
        v = p.j.veh
        if (getattr(v, "motor_apagado", False) or getattr(v, "arranque_hasta", None) is not None
                or getattr(v, "rv_averiado", False) and not p.truco_veh_intacto(v)):
            return _aviso(p, tr("Necesitas el motor en marcha y sin averías."))
        if not libre:
            coste = combustible.capacidad(v) / 100
            if p.litros(v) < coste:
                return _aviso(p, tr("Falta energía. Usa una gasolinera o pide asistencia en carretera."))
            v.litros -= coste
            v.seco = v.litros <= 0
    elif a["energia"] == "manual":
        gasto = min(100., 12 * p._al_factores()[0]) if not libre else 0.
        if gasto and (p.al_sin_aliento() or p.al_valor() < gasto):
            return _aviso(p, tr("Te falta aliento. Descansa unos segundos antes de volver a intentarlo."))
        if a["vaiven"] and not _vaiven(p, a, blanco):
            return False
        if gasto:
            p.aliento = max(0., p.al_valor() - gasto)
    elif not libre:
        n = _cargas(p, a)
        if not n:
            return _aviso(p, tr("Sin carga. Abre Equipo de limpieza y jardinería para recargar o repostar."))
        p.j.armas[ident]["cargador"] = n - 1
    if blanco is None:
        p.son(a["sonido"], vol=.7)
    return True


def _fila(p, a):
    ident, j, mundo = a["id"], p.j, p.mundo
    ficha = j.armas.get(ident)
    compra = ficha is None
    repostar = a["energia"] == "gasolina"
    if compra:
        precio = a["precio"]
        texto = tr("Comprar {nombre}, {precio}").format(nombre=a["nombre"], precio=euros(precio))
    else:
        texto = a["nombre"] + ", " + _estado(p, a)
        n = _cargas(p, a)
        if n >= a["cargador"] or _sin_gasto(p, a):
            return Opcion(texto, ayuda=a["desc"])
        precio = math.ceil(a["recarga"] * (a["cargador"] - n) / a["cargador"])
        plantilla = tr("Repostar {equipo}, {precio}") if repostar else tr("Recargar {equipo}, {precio}")
        texto = plantilla.format(equipo=texto, precio=euros(precio))

    def elegir():
        menu = p.app.pila[-1] if p.app.pila else None
        if (j is not p.j or mundo is not p.mundo or not _activo(p) or fila not in getattr(menu, "opciones", ())
                or p.armas_d.get(ident) is not a or j.armas.get(ident) is not ficha or trucos_armas.pendiente(p, ident)):
            return
        if compra:
            if not p.pagar(precio):
                return
            p.dar_arma(ident)
        else:
            if _sin_gasto(p, a) or _cargas(p, a) != n:
                return menu.refrescar(False)
            if not repostar and not redes_urbanas.suministro(p, "luz"):
                return _aviso(p, tr("No hay electricidad para cargar la batería."))
            if not (RL.repostar(p, precio) if repostar else p.pagar(precio)):
                return
            ficha["cargador"] = a["cargador"]
            p.son("repostar" if repostar else "carga_electrica", cat="interfaz")
            p.decir(a["nombre"] + ", " + _estado(p, a), True)
        menu.refrescar(False)

    fila = Opcion(texto, elegir, ayuda=a["desc"], callado=True)
    return fila


def opcion(p):
    titulo = tr("Equipo de limpieza y jardinería")
    j, mundo = p.j, p.mundo

    def abrir():
        if j is not p.j or mundo is not p.mundo or not _activo(p):
            return _aviso(p, tr("Equipo no disponible."))

        def concesionario():
            if not _activo(p) or j is not p.j or mundo is not p.mundo or not p.app.pila or p.app.pila[-1] is not menu:
                return
            tiendas = (l for l in mundo.lugares.values() if l.tipo == "concesionario" and p.lugar_abierto(l))
            l = min(tiendas, key=lambda t: math.dist(p.pos(), (t.x, t.y)), default=p.lug("concesionario"))
            if l is None or not epocas.de_aqui(p, l) or not p.lugar_abierto(l):
                return _aviso(p, tr("No hay un concesionario disponible en esta época."))
            p.gps_a_lugar(l, elegido=True, desvio=True)
            if l.mapa == mundo.id:
                p.repetir_gps_suave()

        def filas():
            ops = [_fila(p, a) for a in portatiles(p) if not trucos_armas.pendiente(p, a["id"])]
            for m in p.modelos.values():
                if m.get("equipo_limpieza") and epocas.se_vende_aqui(p, m, "vehiculo"):
                    texto = tr("Concesionario, {nombre}, {precio}").format(nombre=m["nombre"], precio=euros(m["precio"]))
                    ayuda = tr("Intro marca el concesionario en el GPS. Allí, elige Flota local de carretera.")
                    ops.append(Opcion(texto, concesionario, ayuda=" ".join((m["desc"], mandos(), ayuda))))
            return ops

        menu = Menu(p.app, titulo, filas, intro=tr("Intro para comprar o reponer la carga. F1 explica cada equipo."))
        p.app.abrir(menu)

    return Opcion(titulo, abrir, ayuda=tr("Compra útiles de mano, repón la batería o el combustible y consulta los precios de los vehículos de la flota local."))


def mandos():
    return tr("Selecciona los puños y pulsa Control para iniciar el turno y trabajar. Con un blanco fijado con Q, Control ataca.")


def es_producto(p, ident):
    return isinstance(ident, str) and ident.startswith("envase_") and ident not in p.armas_d


def productos(p):
    if not _activo(p) or pacifismo.activo(p):
        return []
    return ["envase_" + d["id"] for d in PL.disponibles(p, "arma") if es_producto(p, "envase_" + d["id"])]


def guardado(p, ident):
    """Durante la carga aún no se ha asignado la partida a la aplicación."""
    if not es_producto(p, ident) or not estado_redes.disponible(p):
        return False
    clave = ident.removeprefix("envase_")
    datos = estado_redes.cuenta(p).get("productos")
    return (isinstance(datos, dict) and type(datos.get(clave)) is int and datos[clave] > 0
            and any(d["id"] == clave and "arma" in d["tareas"] for d in PL.catalogo(p)))


def producto(p, ident):
    """Ranura virtual. La única cantidad real es la del armario de limpieza de este protagonista."""
    if not es_producto(p, ident):
        return None
    clave = ident.removeprefix("envase_")
    d = next((d for d in PL.disponibles(p, "arma") if d["id"] == clave), None)
    if not d:
        return None
    return dict(id=ident, producto=clave, nombre=d["nombre"], usos=d["usos"], tipo="cuerpo", especial="envase",
                dano=d["dano"], alcance=d["alcance"], cadencia=d["cadencia"], precision=1., ruido=0,
                sonido="lanzar", sonido_acierto="salpicon", desc=d["desc"], automatica=clave == "aerosol")


def opciones_productos(p, cerrar=None):
    j, mundo = p.j, p.mundo

    def crear(ident):
        a = producto(p, ident)

        def elegir():
            cima = p.app.pila[-1] if p.app.pila else None
            if (j is not p.j or mundo is not p.mundo or fila not in getattr(cima, "opciones", ())
                    or ident not in productos(p) or producto(p, ident) != a):
                return
            if cerrar:
                if cerrar() is False:
                    return
            else:
                p.app.cerrar(cima)
            if j is p.j and _activo(p):
                p.elegir_arma(ident)

        texto = tr("Empuñar {nombre}. Usos restantes, {n}").format(nombre=a["nombre"], n=a["usos"])
        ayuda = tr("A pie, fija un blanco con Q y pulsa Espacio para lanzar una dosis. Daño, {dano}. Alcance, {alcance} metros. "
                   "Compartes las existencias con la limpieza de casa y la colada.").format(dano=a["dano"], alcance=a["alcance"])
        if ident == "envase_aerosol":
            ayuda = tr("A pie, pulsa Espacio junto a una fachada o señal, o elige a alguien o un vehículo con Q, Tab o B. Si insistes, la persona toserá y puede defenderse.")
        fila = Opcion(texto + (tr(", en la mano") if ident == j.arma else ""), elegir, ayuda=ayuda)
        fila.arma_id, fila.dano_base = ident, a["dano"]
        return fila

    return [crear(i) for i in productos(p)]
