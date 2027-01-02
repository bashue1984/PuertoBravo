"""Navegación local, vehículos sumergibles y entradas físicas al agua.

Los viajes conservan el mismo vehículo; nunca convierten un coche en una copia
del catálogo de barcos. Los modelos compartidos y los demás conductores no
reciben las capacidades de los trucos del jugador.
"""
import math
import random

import pygame

from . import mundo as M, movimiento_modos as MM, equipo_especial
from .i18n import tr
from .menus import Menu, Opcion
from . import vehiculos_inventario
from . import espiritu_estado as espiritu
from . import alivio_actividades as AA, pecios, mochila, trucos_supervivencia as TS


PROFUNDIDAD = 5.0
MAX_PROFUNDIDAD = 60.0


def _numero(valor, defecto=0.0):
    try:
        n = float(valor)
        return n if math.isfinite(n) else defecto
    except (TypeError, ValueError, OverflowError):
        return defecto


def local(p):
    return (not getattr(p, "en_servidor", False) and not p.online_activo()
            and not p.es_anfitrion() and getattr(p.app, "enlace", None) is None)


def _superficie(p, x=None, y=None):
    if x is None or y is None:
        x, y = p.pos()
    try:
        x, y = float(x), float(y)
        if (not math.isfinite(x) or not math.isfinite(y)
                or not (0 <= x <= p.mundo.ancho and 0 <= y <= p.mundo.alto)):
            return "fuera"
    except (TypeError, ValueError, OverflowError):
        return "fuera"
    return p.mundo.superficie(x, y)


def agua_real(p, x=None, y=None):
    return _superficie(p, x, y) == "agua"


def tierra_firme(p, x=None, y=None):
    """La arena de una isla es suelo para el cuerpo, no para los barcos."""
    return p.mundo.tipo == "mar" and _superficie(p, x, y) == "arena"


def transitable_pie(p, x, y):
    if p.mundo.tipo == "mar":
        # El paso de orilla a agua cambia a nado en Partida; Mar.transitable
        # sigue siendo exclusivamente navegable para el resto del mundo.
        return _superficie(p, x, y) in ("arena", "agua")
    # Las aceras nativas se extienden hasta +/- ACERA fuera de 0..ancho/alto.
    # Conserva ese acceso: borde_paso decide el aviso, bloqueo o salto al agua.
    return p.mundo.transitable(x, y)


def modelo(v):
    return getattr(v, "_truco_modelo", None) or v.modelo


def profundidad(v):
    return min(MAX_PROFUNDIDAD, max(0.0, _numero(getattr(v, "profundidad", 0))))


def profundidad_jugador(p):
    if p.j.veh is not None:
        return profundidad(p.j.veh) if en_agua(p) else 0.
    if p.nadando and p.buceando:
        return min(MAX_PROFUNDIDAD, max(0., _numero(getattr(p, "_agua_profundidad", PROFUNDIDAD), PROFUNDIDAD)))
    return 0.


def estado_salida(p, v):
    """Capturar antes de salir: la salida nativa puede reajustar la altura."""
    if profundidad(v) <= 0:
        return None
    return {"profundidad": profundidad(v), "aire": max(0., min(100., _numero(p.aire, 100))),
            "aguante": max(0., min(100., _numero(p.aguante, 100)))}


def en_agua(p, v=None):
    v = p.j.veh if v is None else v
    return bool(v is not None and not v.muerto and p.mundo.tipo == "mar"
                and p.mundo.superficie(v.x, v.y) == "agua"
                and _numero(getattr(v, "alt", 0)) <= 0
                and getattr(v, "fase", None) != "despegue"
                and (getattr(v, "_agua_libre", False) or modelo(v).get("barco")))


def _navega_de_serie(v):
    # Un sumergible anfibio no pertenece al inventario de barcos del puerto.
    ficha = modelo(v)
    return ficha.get("barco") or ficha.get("submarino")


def en_seco(p, v):
    """Los anfibios y las aeronaves en vuelo no arrastran el casco por el suelo."""
    ficha = modelo(v)
    return bool(ficha.get("barco") and not ficha.get("anfibio") and ficha.get("origen_fs") != "lvt_amtrac"
                and p.mundo.tipo != "mar" and local(p) and _numero(getattr(v, "alt", 0)) <= 0
                and not getattr(v, "volando", False) and getattr(v, "fase", None) != "despegue")


def limitar_en_seco(v):
    """Tres metros por segundo en ambos sentidos. Con el casco al límite queda varado."""
    v.vel = max(-3., min(3., v.vel)) if v.salud > 1 else 0.


def desgastar_casco(v, metros):
    if getattr(v, "vehiculo_inventario", None):
        return
    if metros > 0 and v.salud > 1:
        v.salud = max(1., v.salud - metros)
    if v.salud <= 1:
        v.vel = 0.


def rozar_suelo(p, v, metros):
    if p.truco_veh_intacto(v):
        return
    antes = v.salud
    desgastar_casco(v, metros)
    if antes > 1 >= v.salud:
        p.son("choque_leve", vol=.5)
        p.decir(tr("Has encallado. Pulsa F para desembarcar."), True)


def puede_navegar(p, v):
    return bool(local(p) and v is p.j.veh and v in p.vehiculos and not v.muerto
                and (_navega_de_serie(v) or p.truco("navegar_con_cualquiera")))


def puede_sumergir(p, v):
    return bool(local(p) and v is p.j.veh and en_agua(p, v)
                and (modelo(v).get("submarino") or p.truco("sumergir_vehiculos")))


def _sonido(p, bajo):
    canal = getattr(p, "_agua_veh_canal", None)
    if not bajo and canal is not None:
        canal.parar()
        p._agua_veh_canal = None
    elif bajo and canal is None:
        p._agua_veh_canal = p.son("bajo_agua", bucle=True, vol=.5, cat="ambiente")


def silenciar(p):
    _sonido(p, False)


def _altura(v, metros):
    v.profundidad = min(MAX_PROFUNDIDAD, max(0., _numero(metros)))
    v.alt = -v.profundidad
    v.fase = "tierra"


def al_posarse(p, v):
    """Contacto real con el mar; False deja al llamante aplicar el choque."""
    if (not local(p) or v is not p.j.veh or v not in p.vehiculos or v.muerto
            or p.mundo.tipo != "mar" or p.mundo.superficie(v.x, v.y) != "agua"):
        return False
    if not (puede_navegar(p, v) or p.truco_veh_intacto(v)):
        return False
    v._agua_libre = True
    _altura(v, 0)
    p._fin_agua()
    p.preparar_conduccion()
    return True


def al_despegar(p, v):
    v.profundidad = 0.
    v.alt = max(0., _numero(getattr(v, "alt", 0)))
    v._agua_libre = False
    _sonido(p, False)


def caer_al_agua(p, x, y, antes="", *, estado=None):
    """Tras salir o vender: el cuerpo ocupa las coordenadas de la caída."""
    if not local(p) or p.j.veh is not None:
        return False
    x, y = _numero(x, p.j.x), _numero(y, p.j.y)
    if tierra_firme(p, x, y):
        # Una venta o salida en una isla no manda el cuerpo al punto libre
        # de los barcos. Conserva el lugar seco aunque la salida nativa lo moviera.
        p.j.x, p.j.y = x, y
        p._fin_agua()
        return False
    if not agua_real(p, x, y):
        return False
    p.j.x, p.j.y = x, y
    p._agua_entrada = (x, y)
    _sonido(p, False)
    p.empezar_a_nadar(antes)
    p._agua_profundidad = 0.
    if isinstance(estado, dict):
        _restaurar_cuerpo(p, estado)
        if p.buceando:
            p.decir(tr("Sigues bajo el agua a {metros} metros, con el aire y las fuerzas que tenías.").format(
                metros=int(profundidad_jugador(p))), True)
    return True


def _restaurar_cuerpo(p, estado):
    p.aire = max(0., min(100., _numero(estado.get("aire"), 100)))
    p.aguante = max(0., min(100., _numero(estado.get("aguante"), 100)))
    metros = min(MAX_PROFUNDIDAD, max(0., _numero(estado.get("profundidad"))))
    p._agua_profundidad = metros
    p.buceando = metros > 0
    if p.buceando:
        p.t_fondo = 5.
        if p.agua_canal is None:
            p.agua_canal = p.son("bajo_agua", bucle=True, vol=.6, cat="ambiente")


def puede_salir_nadando(p):
    """Una caída/venta junto al muelle no se convierte en rescate automático."""
    inicio = getattr(p, "_agua_entrada", None)
    if inicio is not None:
        if math.dist(p.pos(), inicio) < 1.:
            return False
        p._agua_entrada = None
    return True


def _aqui(p, l):
    return (local(p) and p.app.partida is p and p.lugares.get(l.id) is l and l.mapa == p.mundo.id
            and math.dist(p.pos(), (l.x, l.y)) <= 30 and not p.transicion
            and p.j.salud > 0)


def _destino(p, l, mar):
    # La recalada la lleva mar_abierto. Un vehículo anfibio debe pasar el mismo
    # control de los piratas que los barcos de puerto antes de entrar en su cala.
    if l.get("mar_abierto") or (l.get("refugio") and not p.sis.piratas.deja_atracar()):
        return None
    dest = p.lug(l.get("a_lugar"))
    if (dest is None or dest.mapa not in p.mapas or not p.mapa_jugable(dest.mapa)
            or (p.mapas[dest.mapa].tipo == "mar") != mar):
        return None
    return dest


def zarpar(p, l, v=None):
    """Traslada el vehículo ocupado exacto, incluidos dueño, carga y daños."""
    v = p.j.veh if v is None else v
    dest = _destino(p, l, True)
    if (not _aqui(p, l) or dest is None or not puede_navegar(p, v)
            or abs(v.vel) > 3 or _numero(getattr(v, "alt", 0)) > 0):
        return False
    mar = p.mapas[dest.mapa]
    x, y, _ = mar.plaza_junto_a(dest)
    if mar.superficie(x, y) != "agua":
        return False
    p.cambiar_mapa(mar.id, x, y)
    if p.j.veh is not v or p.mundo is not mar:
        return False
    v._agua_libre = True
    _altura(v, 0)
    v.vel = v.vel_obj = 0.
    _situar_pasajeros(v)
    v.rumbo = M.rumbo_a(mar.ancho / 2 - x, mar.alto / 2 - y)
    v.dir = M.dir_de_rumbo(v.rumbo)
    p._fin_agua()
    p.preparar_conduccion()
    if not _navega_de_serie(v):
        p.trucos_usar()
    p.son("salpicadura", vol=.7)
    p.decir(tr("Zarpas con {nombre}. La X permite sumergirlo si tiene esa capacidad.").format(nombre=v.nombre), True)
    return True


def nadar_desde(p, l):
    dest = _destino(p, l, True)
    if not _aqui(p, l) or p.j.veh is not None or dest is None:
        return False
    mar = p.mapas[dest.mapa]
    x, y, _ = mar.plaza_junto_a(dest)
    # Separarse de la zona de salida evita que el siguiente fotograma deshaga
    # inmediatamente la elección al aplicar el regreso nativo a menos de 14m.
    dx, dy = x - dest.x, y - dest.y
    if math.hypot(dx, dy) < .01:
        dx, dy = mar.ancho / 2 - dest.x, mar.alto / 2 - dest.y
    n = math.hypot(dx, dy) or 1.
    candidatos = [(dest.x + dx / n * r, dest.y + dy / n * r) for r in (22., 18., 30.)]
    punto = next(((a, b) for a, b in candidatos if mar.superficie(a, b) == "agua"), None)
    if punto is None:
        return False
    p.cambiar_mapa(mar.id, *punto)
    if p.mundo is not mar:
        return False
    return caer_al_agua(p, *punto, tr("Te tiras al agua desde el embarcadero."))


def opciones_embarcadero(p, l, Opcion):
    if not _aqui(p, l) or _destino(p, l, True) is None:
        return []
    v = p.j.veh
    def hacer(accion):
        anteriores = tuple(p.app.pila)
        if accion():
            for pantalla in reversed(anteriores):
                if pantalla is p or p.app.partida is not p:
                    break
                if pantalla in p.app.pila:
                    p.app.cerrar(pantalla)
        else:
            p.decir(tr("Acércate al embarcadero, detente y comprueba la capacidad del vehículo."), True)
    if v is None:
        return [Opcion(tr("Entrar al mar nadando"), lambda: hacer(lambda: nadar_desde(p, l)),
                       ayuda=tr("Sales a nadar desde este muelle. Conservas tus necesidades de aire y fuerzas."))]
    if not puede_navegar(p, v):
        return []
    return [Opcion(tr("Zarpar con {nombre}").format(nombre=v.nombre),
                   lambda: hacer(lambda: zarpar(p, l, v)),
                   ayuda=tr("El mismo vehículo entra al mar con sus daños, carga y propietario. Debe estar parado."))]


def _situar_pasajeros(v):
    for q in getattr(v, "pasajeros", ()):
        if getattr(q, "veh", None) is v:
            q.x, q.y = v.x, v.y


def amarrar_al_bajar(p, v):
    """Al dejar el timón en tierra solo se registra un barco, en el amarre más cercano."""
    if (not local(p) or p.mundo.tipo == "mar" or not modelo(v).get("barco")
            or v.muerto or v.ardiendo >= 0 or v.salud <= 0
            or v not in p.vehiculos or p.j.veh is not None):
        return ""
    puertos = [l for l in p.mundo.lugares.values() if l.tipo == "embarcadero"]
    dest = (min(puertos, key=lambda l: v.dist(l.x, l.y)) if puertos else
            next((l for l in p.lugares.values() if l.tipo == "embarcadero"), None))
    if dest is None:
        return ""
    b = p.j.barco_actual
    if b and b.get("modelo") == modelo(v)["id"] and getattr(v, "propio", False):
        from . import astillero
        ficha = p.averias_a_dict(v, astillero.guardar(b, v, dest.id))
        p.j.barcos.append(ficha)
        p.j.barco_actual = None
        extra = tr(' Tu barco queda amarrado en {nombre}.').format(nombre=dest.nombre)
    else:
        extra = p.sis.alquileres.al_atracar(v, dest)
        if not extra and not getattr(v, "barco_de_puerto", False):
            return ""
    if p.ultimo_veh is v:
        p.ultimo_veh = None
    p.quitar_vehiculo(v)
    return extra


def atracar(p, l, v=None):
    v = p.j.veh if v is None else v
    dest = _destino(p, l, False)
    if (not _aqui(p, l) or dest is None or v is not p.j.veh or not en_agua(p, v)
            or v not in p.vehiculos or profundidad(v) > 0 or abs(v.vel) > 3):
        return False
    if not traer_a_tierra(p, v, dest):
        return False
    p.son("lugar_embarcadero", cat="interfaz")
    aviso = tr("Sales del agua con {nombre} en {lugar}.").format(nombre=v.nombre, lugar=dest.nombre)
    if en_seco(p, v) and not p.truco("barcos_en_tierra") and not p.truco_veh_intacto(v):
        aviso += " " + tr("En tierra, el casco pierde un punto por metro. A un punto queda varado. Con F desembarcas.")
    p.decir(aviso, True)
    p.practica_evento("atracar")
    return True


def traer_a_tierra(p, v, dest):
    """Atracar y el remolque de alta mar devuelven el mismo vehículo a tierra."""
    # Las partidas antiguas aún no marcaban el alquiler. Una embarcación física
    # que vino de tierra por su cuenta conserva el indicador de agua libre.
    del_puerto = (modelo(v).get("barco") and getattr(v, "propio", False)
                  and not getattr(v, "_agua_libre", False) and not p.j.barco_actual)
    x, y = p.mapas[dest.mapa].punto_libre(dest.x, dest.y)
    p.cambiar_mapa(dest.mapa, x, y)
    if p.mundo.id != dest.mapa or p.j.veh is not v:
        return False
    p.sis.mundo_abierto.llegar(dest.mapa)
    if del_puerto:
        v.barco_de_puerto = True
    v._agua_libre = False
    _altura(v, 0)
    v.vel = v.vel_obj = v.vz = v._vl_vel_caida = 0.
    v.volando = v._vl_despegue_directo = v._vl_aterrizar_aqui = v.bajar_al_tocar = False
    v.giro = 0
    p._fin_agua()
    _sonido(p, False)
    _situar_pasajeros(v)
    p.preparar_conduccion()
    return True


def quedarse(p, l, v, menu):
    """A diferencia del desembarco, la ficha activa no vuelve al inventario."""

    def aceptar():
        m = menu()
        if not p.app.pila or p.app.pila[-1] is not m:
            return
        if atracar(p, l, v):
            p.app.cerrar(m)
        else:
            p.decir(tr("Detente junto al muelle para salir del agua."), True)

    return Opcion(tr("Atracar y seguir a bordo de {nombre}").format(nombre=v.nombre), aceptar,
                  ayuda=tr("Sigues al mando en el embarcadero. Pulsa F para bajar o Intro para volver a zarpar. En tierra puedes conducir los vehículos compatibles."))


def desembarco(p, l, v, menu, salida):
    """La misma decisión que con F, pero primero lleva el vehículo a tierra."""
    def llevar():
        if p.app.pila and p.app.pila[-1] is menu and atracar(p, l, v):
            p.app.cerrar(menu)
            return True
        return False

    if not vehiculos_inventario.preguntar(p, v, salida, llevar):
        salida()


def muelle(p, l):
    """Los barcos de inventario usan su menú; vehículos físicos no se borran."""
    v = p.j.veh
    if not _aqui(p, l) or not en_agua(p, v):
        return False
    if profundidad(v) > 0:
        p.decir(tr("Sube a la superficie con X antes de atracar."), True)
        return True
    if (not getattr(v, "_agua_libre", False) or getattr(v, "barco_de_puerto", False)
            or modelo(v).get("barco") and bool(p.j.barco_actual)):
        return False
    dest = _destino(p, l, False)
    if dest is None:
        return False

    def bajar():
        if p.app.pila and p.app.pila[-1] is menu and atracar(p, l, v):
            p.app.cerrar(menu)
            p.salir_vehiculo()
        else:
            p.decir(tr("Detente junto al muelle para salir del agua."), True)

    seguir = quedarse(p, l, v, lambda: menu)
    menu = Menu(p.app, l.nombre, [
        Opcion(tr("Salir del agua con el vehículo"), seguir.accion, ayuda=seguir.ayuda),
        Opcion(tr('Atracar y desembarcar en {nombre}').format(nombre=p.mapas[dest.mapa].nombre), lambda: desembarco(p, l, v, menu, bajar),
               ayuda=tr("Bájate del vehículo con F y pulsa Intro."))])
    p.app.abrir(menu)
    return True


def tecla(p, ev):
    if p.j.veh is None and MM.modo(p) == "agua" and ev.key in MM.FLECHAS and local(p):
        if equipo_especial.incapacitado(p, p.j):
            return True
        if MM.giro(p, ev):
            return True
        if MM.cardinal(p) and getattr(ev, "nueva_pulsacion", False):
            MM.fluido(p, 0., _velocidad_nado(p), p.app.teclas)
        return MM.manual(p, ev, lambda dt: nadar(p, dt))
    v = p.j.veh
    if (ev.key != pygame.K_x or ev.mod & (pygame.KMOD_SHIFT | pygame.KMOD_CTRL | pygame.KMOD_ALT)
            or not local(p) or v is None or not en_agua(p, v)):
        return False
    if not getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False)):
        return True
    if profundidad(v) > 0:
        _altura(v, 0)
        _sonido(p, False)
        p.son("salpicadura", vol=.7)
        p.decir(tr("El vehículo sale a la superficie."), True)
    elif not puede_sumergir(p, v):
        p.decir(tr("Este vehículo no puede sumergirse. Activa el truco de vehículos submarinos."), True)
    elif _numero(p.aire, 100) < 20:
        from .trucos_supervivencia import aire
        if aire(p):
            _altura(v, PROFUNDIDAD)
        else:
            p.decir(tr("Recupera el aire antes de sumergirte."), True)
            return True
    else:
        _altura(v, PROFUNDIDAD)
    if profundidad(v) > 0:
        _sonido(p, True)
        if not modelo(v).get("submarino"):
            p.trucos_usar()
        p.decir(tr("Vehículo sumergido a {metros} metros. Con X vuelves a la superficie.").format(metros=int(profundidad(v))), True)
    return True


def paso(p, dt):
    if not local(p):
        return
    dt = max(0., _numero(dt))
    v = p.j.veh
    if v is None or not en_agua(p, v):
        _sonido(p, False)
        return
    if profundidad(v) <= 0:
        _sonido(p, False)
        p.aire = min(100., _numero(p.aire, 100) + dt * 12.)
        return
    if not puede_sumergir(p, v):
        _altura(v, 0)
        _sonido(p, False)
        p.decir(tr("Sin la capacidad submarina, el vehículo vuelve a la superficie."), True)
        return
    _sonido(p, True)
    from .trucos_supervivencia import aire
    if espiritu.en_espiritu(p) or aire(p) or modelo(v).get("submarino"):
        return
    from . import pecios
    segundos = max(30., pecios.AJ("aire_segundos")) if pecios.equipo_disponible(p) else 30.
    p.aire = max(0., _numero(p.aire, 100) - dt * 100. / segundos)
    if p.aire <= 0:
        _altura(v, 0)
        _sonido(p, False)
        p.danar_jugador(15, None)
        p.decir(tr("Sin aire, subes el vehículo a la superficie."), True)


def guardar_vehiculo(v, d):
    if getattr(v, "barco_de_puerto", False):
        d["barco_de_puerto"] = True
    if getattr(v, "_agua_libre", False) or profundidad(v):
        d["agua_libre"] = {"v": 1, "activo": bool(getattr(v, "_agua_libre", False)),
                           "profundidad": profundidad(v)}
    return d


def cargar_vehiculo(v, d):
    if d.get("barco_de_puerto") is True and modelo(v).get("barco"):
        v.barco_de_puerto = True
    e = d.get("agua_libre")
    if isinstance(e, dict) and e.get("v") == 1:
        v._agua_libre = e.get("activo") is True
        _altura(v, e.get("profundidad", 0))


def guardar(p, d):
    if local(p) and (p.nadando or en_agua(p)):
        d["agua_jugador"] = {"v": 1, "mapa": p.mundo.id, "nadando": bool(p.nadando),
                              "buceando": bool(p.buceando), "aire": max(0., min(100., _numero(p.aire, 100))),
                              "aguante": max(0., min(100., _numero(p.aguante, 100))),
                              "profundidad": profundidad_jugador(p)}


def cargar(p, d):
    e = d.get("agua_jugador")
    if not local(p) or p.mundo.tipo != "mar":
        return
    from . import movilidad_personal
    if movilidad_personal.activo(p):
        return
    v = p.j.veh
    ficha = d.get("veh")
    if v is not None and isinstance(ficha, dict) and ficha.get("modelo") == v.modelo.get("id"):
        cargar_vehiculo(v, ficha)
    if p.j.veh is None:
        jugador = d.get("jugador", {})
        x = _numero(jugador.get("x"), p.j.x) if isinstance(jugador, dict) else p.j.x
        y = _numero(jugador.get("y"), p.j.y) if isinstance(jugador, dict) else p.j.y
        if not (0 <= x <= p.mundo.ancho and 0 <= y <= p.mundo.alto):
            x, y = p.j.x, p.j.y
        if tierra_firme(p, x, y):
            p.j.x, p.j.y = x, y
            p._fin_agua()
            return
        caer_al_agua(p, x, y)
    if isinstance(e, dict) and e.get("v") == 1 and e.get("mapa") == p.mundo.id:
        p.aire = max(0., min(100., _numero(e.get("aire"), 100)))
        p.aguante = max(0., min(100., _numero(e.get("aguante"), 100)))
        if p.j.veh is None and e.get("buceando") is True:
            _restaurar_cuerpo(p, dict(e, profundidad=e.get("profundidad", PROFUNDIDAD)))



def _velocidad_nado(p):
    return (pecios.AJ("vel_propulsor") if p.con_propulsor() else 1.1) if p.buceando else 1.7


def nadar(self, dt):
    """Un fotograma en el agua sin barco. Devuelve True si ha cambiado el mapa (te has ahogado o has llegado a tierra)."""
    if tierra_firme(self):
        self._fin_agua()
        return False
    dt = MM.tiempo(self, dt)
    if dt <= 0:
        return False
    sin_limite, sin_fatiga = TS.aire(self), TS.fisico(self)
    j = self.j
    if not self.nadando:
        self.empezar_a_nadar()
    t = MM.entrada(self, self.app.teclas)
    vel = _velocidad_nado(self)
    if equipo_especial.incapacitado(self, j):
        self._marcha_fluida = None
        dx = dy = 0.
    elif MM.cardinal(self):
        dx, dy = MM.fluido(self, dt, vel, t)
    else:
        av = int(pygame.K_UP in t) - .6 * int(pygame.K_DOWN in t)
        rad = math.radians(j.rumbo)
        dx, dy = math.sin(rad) * av * vel * dt, math.cos(rad) * av * vel * dt
    se_mueve = bool(dx or dy)
    if se_mueve:
        ox, oy = j.x, j.y
        nx, ny = ox + dx, oy + dy
        if self.mundo.transitable(nx, ny) or (not self.buceando and tierra_firme(self, nx, ny)):
            j.x, j.y = nx, ny
            AA._estres().aliviar_continuo(self, dt)
        elif MM.cardinal(self):
            # No se acumula velocidad empujando contra una orilla bajo el agua.
            # Conservamos el crédito temporal de una pulsación manual.
            self._marcha_fluida = None
        distancia = math.hypot(j.x - ox, j.y - oy)
        j.stats["metros_nadando"] = j.stats.get("metros_nadando", 0.0) + distancia
        if tierra_firme(self):
            self._fin_agua()
            self.son("salpicadura", vol=.6)
            return False
        self.t_brazada -= dt
        if self.t_brazada <= 0:
            self.t_brazada = 0.85
            self.son("brazada", vol=0.3 if self.buceando else 0.7, tono=(0.6 if self.buceando else 1.0) * random.uniform(0.93, 1.07),
                     pan=-0.3 if int(self.t / 0.85) % 2 else 0.3)
    self.propulsor_sonido(se_mueve)                          # el zumbido del propulsor, buceando con el equipo (pecios.py)
    if self.con_propulsor():
        if not sin_fatiga: self.aguante -= (1.1 if se_mueve else 0.35) * dt * pecios.AJ("cansancio") / 100.0 * self.vp_factor_aguante()
        if not sin_limite:
            self.aire -= dt * 100.0 / max(30.0, pecios.AJ("aire_segundos"))
        self.pecios_paso(dt)
    else:
        if not sin_fatiga: self.aguante -= (1.1 if se_mueve else 0.35) * dt * self.vp_factor_aguante()
    if self.buceando:
        if not self.con_propulsor() and not sin_limite:
            self.aire -= dt * 100.0 / 30.0
        self.t_fondo -= dt
        if self.t_fondo <= 0:                                # mirando el fondo, a veces aparece algo
            self.t_fondo = 5.0
            hallazgo = mochila.de("buceo") if random.random() * 100 < mochila.AJ("buceo_prob") else None
            if hallazgo is not None:                         # lo que encuentras va a la mochila, y se vende en una casa de empeños
                if self.moc_meter(hallazgo["id"], False):
                    self.son("recoger", cat="interfaz")
                    self.decir(tr('En el fondo encuentras {nombre}. A la mochila: en una casa de empeños te lo compran.').format(nombre=(hallazgo['nombre'])))
                    j.stats["buceo"] = j.stats.get("buceo", 0) + 1
        if self.aire <= 25 and "aire" not in getattr(self, "_avisos_agua", set()):
            self._avisos_agua = {"aire"}
            self.decir(tr("Te queda poco aire. Sube con la X."))
        if self.aire <= 0:
            self.aire = 0.0
            self.alternar_buceo()
            self.danar_jugador(15, None)
            self.decir(tr("Subes a la superficie tragando agua."))
    else:
        self.aire = min(100.0, self.aire + 12.0 * dt)
        if self.aire > 60:
            self._avisos_agua = set()
    if self.aguante <= 25 and not getattr(self, "_aviso_fuerzas", False):
        self._aviso_fuerzas = True
        self.decir(tr("Te estás quedando sin fuerzas. Busca un barco o un muelle."))
    if self.aguante > 40:
        self._aviso_fuerzas = False
    if self.aguante <= 0 or j.salud <= 0:
        self._fin_agua()
        self.naufragar()
        return True
    if not self.buceando and puede_salir_nadando(self):
        for l in self.mundo.lugares.values():               # llegar nadando a un muelle te saca a tierra
            if l.get("mar_abierto") or l.get("refugio"):
                continue
            dest = self.lug(l.get("a_lugar")) if l.get("a_mapa") in self.mapas else None
            if dest is not None and math.hypot(l.x - j.x, l.y - j.y) < 14:
                self._fin_agua()
                remolque = self.remolcar_barco(dest.mapa)
                self.cambiar_mapa(dest.mapa, dest.x, dest.y, None, tr('Llegas nadando a {nombre} y sales del agua, chorreando, en {nombre2}.').format(nombre=(l.nombre), nombre2=(dest.nombre))
                                  + (" " + remolque if remolque else ""))
                return True
    return False

