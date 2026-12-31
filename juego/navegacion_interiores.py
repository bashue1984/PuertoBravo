"""Puertas, escaleras y ascensores entre mapas de un mismo edificio."""
import math

from . import acceso_vehiculo, combustible, encuentros, equipo_especial, movilidad_personal, necesidades_npc, cafeterias
from . import cerraduras_codigo, ciclo_vida
from .estado_infancia import activa as infancia_activa
from .i18n import tr
from .menus import Menu, Opcion
from .transiciones_mapa import localidad

_AUSENTE = object()
_VUELO = ("alt", "vz", "fase", "volando", "rumbo", "dir")


def edificio(p, l):
    """La misma dirección exterior para todos los servicios y plantas."""
    if cafeterias.edificio(p, l):
        return l
    ident = l.get("edificio_id") if l is not None else None
    e = p.lugares.get(ident)
    mapa = p.mapas.get(e.mapa) if e is not None else None
    if e is None or mapa is None or mapa.lugares.get(e.id) is not e or e.get("edificio_id") != ident:
        return None
    return e


def cuerpo_actual(p):
    """Leer la identidad sin crear un cuerpo ni cambiar la partida."""
    return (getattr(p.j, "ciclo_vida", {}) or {}).get("jugador", {}).get("id")


def vehiculo_repostable(p, v):
    """Solo el vehículo de gasolina presente y parado, también al elegirlo a pie."""
    return (v is not None and v in p.vehiculos and not v.muerto and v.salud > 0
            and p.gasta(v) and combustible.deposito(v.modelo) > 0
            and all(isinstance(getattr(v, k, 0), (int, float))
                    and not isinstance(getattr(v, k, 0), bool)
                    and math.isfinite(getattr(v, k, 0)) for k in ("vel", "alt", "vz"))
            and abs(v.vel) <= 3 and getattr(v, "alt", 0) == 0 and abs(getattr(v, "vz", 0)) == 0)


def presente(p, l, *, jugador=None, cuerpo=_AUSENTE, origen=None, vehiculo=_AUSENTE, horario=True, surtidor=False):
    """Presencia física y estado vigente; no cobra, viaja ni cambia el inventario."""
    j, m = p.j, p.mundo
    if (getattr(p.app, "partida", None) is not p or not necesidades_npc.local(p)
            or jugador is not None and j is not jugador or origen is not None and m is not origen
            or l is None or p.lugares.get(l.id) is not l or m.lugares.get(l.id) is not l
            or p.mapas.get(m.id) is not m or l.mapa != m.id or p.transicion or j.salud <= 0 or p.caida
            or infancia_activa(p) or equipo_especial.incapacitado(p, j)
            or movilidad_personal.activo(p)):
        return False
    vida = getattr(j, "ciclo_vida", {}) or {}
    c = vida.get("jugador", {})
    if (c.get("muerto") or c.get("desaparecido") or vida.get("muerte_pendiente")
            or cuerpo is not _AUSENTE and cuerpo_actual(p) != cuerpo):
        return False
    v = j.veh
    if vehiculo is not _AUSENTE and v is not vehiculo:
        return False
    if v is not None:
        if v.muerto or v.salud <= 0:
            return False
        if surtidor:
            if (l.get("servicio_carretera") != "surtidor" or l.tipo != "tienda"
                    or not combustible.tiene_surtidor(l) or not vehiculo_repostable(p, v)):
                return False
        elif not p.truco_en_vehiculo_al_sitio() and not (m.tipo == "interior" and l.get("puerta_interior")):
            return False
    # Desde dentro debe seguir siendo posible volver aunque se apague el truco.
    radio = acceso_vehiculo.radio(p, l, 16) if v is not None else 7
    if math.hypot(l.x - p.pos()[0], l.y - p.pos()[1]) > radio:
        return False
    e = edificio(p, l)
    if e is None or m.tipo == "interior" and getattr(m, "edificio_id", None) != e.id:
        return False
    if horario:
        for sitio in (e, l):
            veto = j.locales_vetados.get(sitio.id, {})
            if (veto and p.dia <= int(veto.get("hasta", 0)) or not p.lugar_abierto(sitio)
                    or not encuentros.local_abierto(p, sitio)[0]):
                return False
    return True


def destino(p, l):
    """Solo enlaces recíprocos del mismo edificio y la misma localidad."""
    if l.tipo != "salida" or l.get("puerta_interior") is not True or l.get("a_pie") is not True:
        return None
    # El visitante usa el código de cortesía por su cuenta. Al salir nunca se necesita.
    codigo = l.get("codigo_puerta")
    if p.mundo.tipo != "interior" and codigo not in (None, "") and not cerraduras_codigo.habilitado(p, codigo):
        return None
    d = p.lugares.get(l.get("a_lugar"))
    m = p.mapas.get(d.mapa) if d is not None else None
    e = edificio(p, l)
    if (d is None or m is None or e is None or m.lugares.get(d.id) is not d
            or d.tipo != "salida" or d.get("puerta_interior") is not True or d.get("a_pie") is not True
            or d.get("a_lugar") != l.id or d.get("edificio_id") != e.id
            or p.mundo.id == m.id or localidad(p.mundo) != localidad(m)
            or not p.mapa_jugable(m.id) or p.sis.mundo_abierto.cerrada(m.id)):
        return None
    if m.tipo == "interior" and getattr(m, "edificio_id", None) != e.id:
        return None
    try:
        horas = float(l.get("horas", 0))
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(horas) or not 0 <= horas <= 1:
        return None
    return d, m, horas


def _entrada(p, l):
    e = edificio(p, l)
    if e is None or p.entrada_vetada(e):
        return False
    impedimento = p.portero_no_deja(e)
    if impedimento:
        p.decir(impedimento, True)
        return False
    return not p.hon_negativa(e)


class PasoInterior(Menu):
    """Una acción capturada deja de valer al cubrir, cerrar o reabrir el menú."""
    def __init__(self, *args, **kwargs):
        self.generacion = 0
        super().__init__(*args, **kwargs)

    def al_entrar(self):
        self.generacion += 1
        super().al_entrar()


def menu(p, l):
    """Abrir una puerta; el regreso sigue disponible después del cierre."""
    entrada = p.mundo.tipo != "interior"
    if not presente(p, l, horario=entrada) or (enlace := destino(p, l)) is None:
        p.decir(tr("No puedes cruzar esta puerta ahora."), True)
        return None
    if entrada and not _entrada(p, l):
        return None
    app, jugador, origen, v = p.app, p.j, p.mundo, p.j.veh
    d, mapa, horas = enlace
    padre = app.pila[-1]
    codigo = l.get("codigo_puerta") if entrada else None
    con_teclado = codigo not in (None, "")
    cuerpo = ciclo_vida.cuerpo(p)["id"] if con_teclado else cuerpo_actual(p)
    edificio_inicial = edificio(p, l)

    def vigente():
        return (presente(p, l, jugador=jugador, cuerpo=cuerpo, origen=origen, vehiculo=v, horario=entrada)
                and edificio(p, l) is edificio_inicial and destino(p, l) == (d, mapa, horas)
                and (not entrada or l.get("codigo_puerta") == codigo))

    def accion(generacion):
        usado = False

        def en_puerta():
            return (app.pila and (app.pila[-1] is padre if con_teclado else
                    app.pila[-1] is m and m.generacion == generacion)
                    and vigente() and (not entrada or _entrada(p, l)))

        def ir():
            nonlocal usado
            if usado or not en_puerta():
                return
            usado = True
            pose = {k: getattr(v, k, _AUSENTE) for k in _VUELO} if v is not None else {}
            p.pasar_horas(horas)
            if not en_puerta():
                return
            if not con_teclado:
                app.cerrar(m)
            if not app.pila or app.pila[-1] is not padre or not vigente():
                return
            if entrada:
                p.sis.puerta_sucio.asear_titular(edificio(p, l))
            p.cambiar_mapa(mapa.id, d.x, d.y, salida=l)
            if p.mundo is not mapa or p.j is not jugador or p.j.veh is not v:
                return
            if v is not None:
                for k, valor in pose.items():
                    if valor is _AUSENTE:
                        v.__dict__.pop(k, None)
                    else:
                        setattr(v, k, valor)
                v.vel = v.vel_obj = 0.0
                p.oy_rumbo = v.rumbo
            p.son(l.get("sonido_paso") or "lugar_salida", cat="interfaz")
            p.decir(tr("Llegas a {lugar}. Son las {hora}.").format(lugar=d.nombre, hora=p.hora_txt()), True)

        return ir

    if con_teclado:
        teclado = cerraduras_codigo.abrir(p, l.nombre, codigo, lambda: vigente() and _entrada(p, l), accion(None))
        if teclado is None:
            p.decir(tr("No puedes cruzar esta puerta ahora."), True)
        return teclado

    texto = tr(l.get("opcion") or "Cruzar la puerta")
    ayuda = tr("Cruza al otro lado sin cambiar de vehículo. Los servicios pueden cerrar; siempre puedes volver a la calle.")
    m = PasoInterior(app, l.nombre, [], intro=l.desc)
    m._fuente = lambda: [Opcion(texto, accion(m.generacion), ayuda=ayuda)]
    app.abrir(m)
    return m
