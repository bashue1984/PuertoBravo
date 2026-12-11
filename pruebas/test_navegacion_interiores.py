"""Puertas nativas, guardado por planta y contexto del viaje interior."""
import copy
import json
from types import SimpleNamespace

import pygame
import pytest

from juego import ciclo_vida as C, encuentros, menus_lugar, navegacion_interiores as N
from juego import transiciones_mapa as T, trucos_mundo as TM
from juego.entidades import Jugador, Vehiculo
from juego.menus import Menu, Opcion
from pruebas.ayudas import partida, elegir, al_juego


def nueva(robot):
    p = partida(robot, dinero=10000, horarios="apagado", permitir_trucos=False, vida_realista=False)
    C.estado(p)
    p.j.infancia.datos["fase"] = "adulta"
    p.dia, p.reloj = 1, 600
    return p


def colocar(p, ident):
    l = p.lugares[ident]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    if p.j.veh:
        p.j.veh.x, p.j.veh.y = l.x, l.y
    return l


def abrir(p, ident):
    l = colocar(p, ident)
    menus_lugar.lugar(p, l)
    m = p.app.pila[-1]
    assert isinstance(m, N.PasoInterior)
    assert m.opciones[0].ayuda
    return l, m


def recargar(robot, p):
    d = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(d)
    return robot.p


def test_recorrido_nativo_puerta_escalera_ascensor_y_regreso(robot):
    p = nueva(robot)
    visitar = [
        ("lyons_entrada", "lyons_planta_baja", "lyons_vestibulo"),
        ("lyons_escalera_baja", "lyons_planta_alta", "lyons_escalera_alta"),
        ("lyons_ascensor_alta", "lyons_planta_baja", "lyons_ascensor_baja"),
        ("lyons_ascensor_baja", "lyons_planta_alta", "lyons_ascensor_alta"),
        ("lyons_escalera_alta", "lyons_planta_baja", "lyons_escalera_baja"),
        ("lyons_vestibulo", "puerto_bravo", "lyons_entrada"),
    ]
    for puerta, mapa, llegada in visitar:
        _, m = abrir(p, puerta)
        accion = m.opciones[0].accion
        elegir(robot, m.opciones[0].texto)
        d = p.lugares[llegada]
        assert p.mundo.id == mapa and p.pos() == pytest.approx((d.x, d.y))
        assert p.app.pila[-1] is p
        antes = p.mundo, p.pos(), p.reloj
        accion()
        assert (p.mundo, p.pos(), p.reloj) == antes
    assert p.reloj == 603


@pytest.mark.parametrize("lugar", ["lyons_alimentacion", "lyons_wimpy", "lyons_comedor", "lyons_salon_te"])
def test_planta_real_transitable_y_guardado_conserva_posicion(robot, lugar):
    p = nueva(robot)
    l = colocar(p, lugar)
    assert p.mundo.tipo == "interior" and p.mundo.localidad == "puerto_bravo"
    assert p.mundo.edificio_id == "lyons_entrada" and N.edificio(p, l) is p.lugares["lyons_entrada"]
    assert p.mundo.transitable(l.x, l.y)
    xy, mapa = p.pos(), p.mundo.id
    p = recargar(robot, p)
    assert p.mundo.id == mapa and p.pos() == pytest.approx(xy)
    antes = p.pos()
    assert p.app.pila[-1] is p
    robot.frames(3, mantener=(pygame.K_UP,), dt=.1)
    assert p.pos() != antes


@pytest.mark.parametrize("mapa", ["arena", "galeria_tiro"])
def test_recintos_temporales_siguen_guardando_la_puerta(robot, mapa):
    p = nueva(robot)
    p.cambiar_mapa(mapa, 45, 45)
    esperado = p.vuelta_arena()
    d = p.a_dict()["jugador"]
    assert (d["mapa"], d["x"], d["y"]) == esperado
    assert d["mapa"] != mapa


@pytest.mark.parametrize("cambio", [
    "cerrar", "cubrir", "reabrir", "jugador", "cuerpo", "partida", "mundo", "lejos",
    "lugar", "edificio", "registro_mapa", "edificio_desvinculado", "destino", "reciproco", "destino_sin_paso", "muerto", "incapaz", "transicion", "infancia", "vehiculo",
])
def test_callback_antiguo_no_cambia_mapa_tiempo_ni_pila(robot, cambio):
    p = nueva(robot)
    l, m = abrir(p, "lyons_entrada")
    accion = m.opciones[0].accion
    if cambio == "cerrar":
        p.app.cerrar(m)
    elif cambio in ("cubrir", "reabrir"):
        otro = Menu(p.app, "Otro", [Opcion("Esperar")])
        p.app.abrir(otro)
        if cambio == "reabrir":
            p.app.cerrar(otro)
    elif cambio == "jugador":
        p.j = Jugador()
    elif cambio == "cuerpo":
        p.j.ciclo_vida["jugador"] = C.nuevo_cuerpo(p, edad=25)
    elif cambio == "partida":
        p.app.partida = object()
    elif cambio == "mundo":
        p.mundo = p.mapas["lyons_planta_baja"]
    elif cambio == "lejos":
        p.j.x += 50
    elif cambio in ("lugar", "edificio"):
        p.lugares = dict(p.lugares, lyons_entrada=copy.copy(l))
    elif cambio == "registro_mapa":
        p.mapas = dict(p.mapas, puerto_bravo=copy.copy(p.mundo))
    elif cambio == "edificio_desvinculado":
        p.mundo.lugares = dict(p.mundo.lugares, lyons_entrada=copy.copy(l))
    elif cambio == "destino":
        p.lugares = dict(p.lugares, lyons_vestibulo=copy.copy(p.lugares["lyons_vestibulo"]))
    elif cambio == "reciproco":
        d = p.lugares["lyons_vestibulo"]
        d.d = dict(d.d, a_lugar="salida_norte")
    elif cambio == "destino_sin_paso":
        d = p.lugares["lyons_vestibulo"]
        d.d = dict(d.d, a_pie=False)
    elif cambio == "muerto":
        p.j.salud = 0
    elif cambio == "incapaz":
        p.j.equipo_especial = {"aturdido": 10}
    elif cambio == "transicion":
        p.transicion = True
    elif cambio == "infancia":
        p.j.infancia.datos["fase"] = "transicion"
    else:
        p.j.veh = Vehiculo(p.modelos["utilitario"], l.x, l.y)
    antes = p.mundo, p.pos(), p.reloj, list(p.app.pila)
    accion()
    assert (p.mundo, p.pos(), p.reloj, p.app.pila) == antes


def test_cubrir_y_volver_durante_el_trayecto_no_completa_el_paso(robot, monkeypatch):
    p = nueva(robot)
    _, m = abrir(p, "lyons_entrada")
    pasar = p.pasar_horas
    def interrumpir(horas):
        pasar(horas)
        otro = Menu(p.app, "Interrupción", [Opcion("Seguir")])
        p.app.abrir(otro)
        p.app.cerrar(otro)
    monkeypatch.setattr(p, "pasar_horas", interrumpir)
    m.opciones[0].accion()
    assert p.mundo.id == "puerto_bravo" and p.app.pila[-1] is m


def test_horario_configurado_y_cierre_tardio_no_impiden_regresar(robot):
    p = nueva(robot)
    p.cfg["horarios"] = "todo"
    l = colocar(p, "lyons_entrada")
    h = encuentros.horario_local(p, l)
    assert h is not None
    normal = p.lugares["tienda_paco"]
    assert normal.get("horario_tipo") is None and encuentros.horario_local(p, normal) is not None
    p.reloj = h[0] * 60 + 30
    _, m = abrir(p, "lyons_entrada")
    p.reloj = (h[1] % 24) * 60 + 1
    antes = p.reloj
    m.opciones[0].accion()
    assert p.mundo.id == "puerto_bravo" and p.reloj == antes
    al_juego(robot)
    p.cfg["horarios"] = "apagado"
    _, m = abrir(p, "lyons_entrada")
    m.opciones[0].accion()
    _, m = abrir(p, "lyons_escalera_baja")
    m.opciones[0].accion()
    p.cfg["horarios"] = "todo"
    p.reloj = (h[1] % 24) * 60 + 1
    assert not N.presente(p, colocar(p, "lyons_salon_te"))
    for puerta in ("lyons_escalera_alta", "lyons_vestibulo"):
        _, m = abrir(p, puerta)
        m.opciones[0].accion()
    assert p.mundo.id == "puerto_bravo"


def test_vehiculo_exige_truco_y_viaja_sin_clon_ni_perder_vuelo(robot):
    p = nueva(robot)
    l = colocar(p, "lyons_entrada")
    v = Vehiculo(p.modelos["utilitario"], l.x, l.y)
    p.j.veh = v
    p.vehiculos.append(v)
    antes = p.mundo, p.pos(), p.reloj
    assert N.menu(p, l) is None
    assert (p.mundo, p.pos(), p.reloj) == antes
    p.cfg["permitir_trucos"] = True
    p.truco_alternar("edificios_desde_vehiculo")
    assert p.truco_en_vehiculo_al_sitio()
    p.truco_alternar("volar_con_cualquiera")
    TM.volar_sincronizar(p)
    assert v.modelo["vuela"] and p.tr_volador is v
    v.alt, v.vz, v.fase, v.volando, v.rumbo = 30.0, 2.0, "vuelo", True, 37.5
    v.vel, v.vel_obj = 12.0, 15.0
    vuelo = v.alt, v.vz, v.fase, v.volando, v.rumbo
    m = N.menu(p, l)
    m.opciones[0].accion()
    assert p.mundo.id == "lyons_planta_baja" and p.j.veh is v
    assert sum(q is v for q in p.vehiculos) == 1
    assert (v.alt, v.vz, v.fase, v.volando, v.rumbo) == vuelo
    assert v.vel == v.vel_obj == 0
    _, m = abrir(p, "lyons_ascensor_baja")
    m.opciones[0].accion()
    assert p.mundo.id == "lyons_planta_alta" and p.j.veh is v
    assert (v.alt, v.vz, v.fase, v.volando, v.rumbo) == vuelo


@pytest.mark.parametrize("cambio", ["otro", "quitar", "truco"])
def test_vehiculo_capturado_se_revalida_antes_de_viajar(robot, cambio):
    p = nueva(robot)
    l = colocar(p, "lyons_entrada")
    p.cfg["permitir_trucos"] = True
    p.truco_alternar("edificios_desde_vehiculo")
    p.j.veh = Vehiculo(p.modelos["utilitario"], l.x, l.y)
    m = N.menu(p, l)
    if cambio == "otro":
        p.j.veh = Vehiculo(p.modelos["utilitario"], l.x, l.y)
    elif cambio == "quitar":
        p.j.veh = None
    else:
        p.truco_alternar("edificios_desde_vehiculo")
    antes = p.mundo, p.pos(), p.reloj
    m.opciones[0].accion()
    assert (p.mundo, p.pos(), p.reloj) == antes


def test_cambio_nativo_de_planta_conserva_turno_pero_salir_de_localidad_lo_termina(robot, monkeypatch):
    p = nueva(robot)
    fin = []
    monkeypatch.setattr(p, "terminar_trabajo", fin.append)
    p.trabajo = {"tipo": "reparto"}
    d = p.lugares["lyons_vestibulo"]
    p.cambiar_mapa(d.mapa, d.x, d.y)
    assert not fin and p.trabajo == {"tipo": "reparto"}
    d = p.lugares["lyons_comedor"]
    p.cambiar_mapa(d.mapa, d.x, d.y)
    assert not fin
    d = p.lugares["lyons_entrada"]
    p.cambiar_mapa(d.mapa, d.x, d.y)
    assert not fin
    p.cambiar_mapa("arena", 45, 45)
    assert fin == ["Al salir de la localidad se acaba el trabajo."]


@pytest.mark.parametrize("tipo,fase,termina", [("camion", "", False), ("limpieza", "zarpar", False),
                                              ("limpieza", "recoger", True), ("taxi", "", True)])
def test_reglas_nativas_de_trabajo_al_dejar_localidad(tipo, fase, termina):
    fin = []
    p = SimpleNamespace(mundo=SimpleNamespace(id="a"), mapas={"b": SimpleNamespace(id="b")},
                        trabajo={"tipo": tipo, "fase": fase}, terminar_trabajo=fin.append,
                        limpieza_resumen=lambda trabajo, texto: texto)
    T.trabajo_al_cambiar(p, "b")
    assert bool(fin) is termina


def test_interior_no_genera_lluvia_pajaros_ni_trafico(robot, monkeypatch):
    p = nueva(robot)
    colocar(p, "lyons_alimentacion")
    p.lluvia = True
    p.reloj = 23 * 60
    p.t_azar = 0
    p._ambiente(1)
    assert p.lluvia_canal is None and p.lluvia_capa is None and p.noche_canal is None
    assert p.t_azar > 0
    p._situar_oyente(forzar=True)
    assert p.mez.entorno == "interior"
    # Forzar una geometría grande para que la distancia no oculte el contador de tráfico cero.
    p.mundo.ancho = p.mundo.alto = 1000
    p.mundo.NX = p.mundo.NY = 12
    p.mundo.peatones = 0
    p.j.x = p.j.y = 500
    monkeypatch.setattr(p.mundo, "cruce", lambda *a: None)
    monkeypatch.setattr(p.mundo, "barrio", lambda *a: {"vehiculos": ["utilitario"]})
    p._poblar()
    assert not any(v.ia == "trafico" for v in p.vehiculos)


def test_clima_interior_no_aplica_inundacion_ni_sonido_exterior(robot, monkeypatch):
    p = nueva(robot)
    colocar(p, "lyons_alimentacion")
    pasos = []
    monkeypatch.setattr(p, "cl_tiempo", lambda: {"sonido": "", "sirena": True, "mar_peligro": True, "inunda": True})
    monkeypatch.setattr(p, "_cl_cada", lambda *a: pasos.append(a))
    p.cl_paso(1)
    assert not pasos
    p.mundo = p.mapas["puerto_bravo"]
    p.cl_paso(1)
    assert {a[0] for a in pasos} == {"sirena", "ola", "calado", "saqueo"}


def test_menu_recubierto_rechaza_accion_vieja_pero_intro_actual_funciona(robot):
    p = nueva(robot)
    _, m = abrir(p, "lyons_entrada")
    anterior = m.opciones[0].accion
    p.app.abrir(Menu(p.app, "Otra pantalla", [Opcion("Esperar")]))
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is m and m.opciones[0].accion is not anterior
    anterior()
    assert p.mundo.id == "puerto_bravo"
    elegir(robot, m.opciones[0].texto)
    assert p.mundo.id == "lyons_planta_baja"


def test_f1_en_puerta_no_inutiliza_la_accion_actual(robot):
    p = nueva(robot)
    _, m = abrir(p, "lyons_entrada")
    robot.tecla(pygame.K_F1)
    for _ in range(8):
        if p.app.pila[-1] is m:
            break
        robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is m
    elegir(robot, m.opciones[0].texto)
    assert p.mundo.id == "lyons_planta_baja"


@pytest.mark.parametrize("lugar", ["lyons_alimentacion", "lyons_comedor"])
def test_plantas_pueblan_compradores_nativos_sin_vehiculos(robot, lugar, azar_fijo):
    p = nueva(robot)
    colocar(p, lugar)
    assert p.mundo.peatones == 3 and p.mundo.trafico == 0
    p.j.x = p.j.y = 45
    p.lluvia = False
    esperados = max(1, round(p.mundo.peatones * p.azar_factor("peatones")))
    for _ in range(40):
        p._poblar()
    civiles = [q for q in p.personas if q.tipo == "civil" and not q.tag and not q.muerto]
    assert esperados <= len(civiles) <= esperados + 1 and esperados > 0
    if len(civiles) > esperados:
        assert any(a is not b and a.bloque == b.bloque and a.vel == b.vel
                   and abs(b.u - (a.u - 1.4 * a.sentido)) < 1e-8
                   for a in civiles for b in civiles)
    assert all(p.mundo.transitable(q.x, q.y) for q in civiles)
    assert not any(v.ia == "trafico" for v in p.vehiculos)


@pytest.mark.parametrize("modo_vuelo", [False, True])
def test_motor_apagado_y_modo_vuelo_sin_despegar_conservan_el_mismo_vehiculo(robot, modo_vuelo):
    p = nueva(robot)
    l = colocar(p, "lyons_entrada")
    v = Vehiculo(p.modelos["utilitario"], l.x, l.y)
    p.j.veh = v
    p.vehiculos.append(v)
    p.cfg["permitir_trucos"] = True
    p.truco_alternar("edificios_desde_vehiculo")
    if modo_vuelo:
        p.truco_alternar("volar_con_cualquiera")
        TM.volar_sincronizar(p)
    v.motor_apagado = True
    modelo = v.modelo
    fase, alt = getattr(v, "fase", None), getattr(v, "alt", None)
    m = N.menu(p, l)
    elegir(robot, m.opciones[0].texto)
    assert p.mundo.id == "lyons_planta_baja" and p.j.veh is v
    assert v.motor_apagado is True and v.modelo is modelo
    assert (getattr(v, "fase", None), getattr(v, "alt", None)) == (fase, alt)
    assert v.vel == v.vel_obj == 0 and sum(q is v for q in p.vehiculos) == 1
    if modo_vuelo:
        assert p.tr_volador is v and v.fase == "tierra" and v.alt == 0


@pytest.mark.parametrize("estado", ["bandera", "salud"])
def test_vehiculo_destruido_no_cruza_ni_abre_otra_puerta(robot, estado):
    p = nueva(robot)
    l = colocar(p, "lyons_entrada")
    p.cfg["permitir_trucos"] = True
    p.truco_alternar("edificios_desde_vehiculo")
    v = Vehiculo(p.modelos["utilitario"], l.x, l.y)
    p.j.veh = v
    p.vehiculos.append(v)
    m = N.menu(p, l)
    if estado == "bandera":
        v.muerto = True
    else:
        v.salud = 0
        assert v.muerto is False
    antes = p.mundo, p.pos(), p.reloj
    m.opciones[0].accion()
    assert (p.mundo, p.pos(), p.reloj) == antes
    p.app.cerrar(m)
    assert N.menu(p, l) is None
    assert (p.mundo, p.pos(), p.reloj) == antes
