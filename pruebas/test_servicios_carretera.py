"""Servicios reales de carretera: vehículo, pago, sueño y callbacks del mismo cuerpo."""
import copy
import json

import pygame
import pytest

from juego import ciclo_vida as CV, combustible as C, encuentros, i18n
from juego import menus_lugar, menus_lugares, navegacion_interiores as N, servicios_carretera as S
from juego.entidades import Jugador
from juego.menus import Menu, Opcion
from pruebas.ayudas import elegir, al_juego
from pruebas.test_182_trucos import _partida
from pruebas.test_herencia_personaje import hijo, elegir as elegir_heredero

SURTIDOR = "sl_welcome_break_surtidor"
DESCANSO = "sl_welcome_break_descanso"


def nueva(robot, ident=SURTIDOR, vehiculo=True):
    p = _partida(robot, combustible=True, vida_realista=True, horarios="apagado", ciclo_vida=False)
    p.mision = p.trabajo = None
    p.j.infancia.datos["fase"] = "adulta"
    p.j.estrellas = p.j.puntos_busqueda = 0
    p.j.dinero = 10000
    p.reloj = 600
    l = p.lugares[ident]
    p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    p.personas = []
    p.t_poblar = p.t_evento = p.t_policia = 1e9
    if vehiculo:
        v = p.crear_vehiculo("utilitario", l.x, l.y, 0, None)
        p._subir(v, False, callar=True)
        v.litros, v.vel, v.vel_obj, v.motor_apagado = 0., 0., 0., True
    return p, l


def abrir(p, l):
    menus_lugar.lugar(p, l)
    m = p.app.pila[-1]
    assert isinstance(m, S.ServicioCarretera)
    return m


def accion(m, prefijo):
    return next(o.accion for o in m.opciones if o.texto.startswith(prefijo))


def menu_sin_duplicados(m):
    textos = [o.texto for o in m.opciones]
    assert len(textos) == len(set(textos))
    assert textos.count("Volver") == 1
    prefijos = ("Llenar el depósito", "Echar diez litros", "Bidón de gasolina") if m.tipo == "surtidor" else ("Pasar la noche", "Recorrer el local por dentro")
    assert all(sum(t.startswith(prefijo) for t in textos) == 1 for prefijo in prefijos)
    return True


def foto(p):
    v = p.j.veh
    return copy.deepcopy((p.j.dinero, p.j.objetos, p.j.comercio_local.datos, p.dia, p.reloj,
                          getattr(v, "litros", None), getattr(v, "queroseno", None)))


@pytest.mark.parametrize("ident", [SURTIDOR, "mf_venta_surtidor"])
def test_surtidor_usa_pago_y_litros_nativos_sin_truco_de_entrada(robot, ident):
    p, l = nueva(robot, ident)
    v = p.j.veh
    assert not p.truco_en_vehiculo_al_sitio()
    assert not N.presente(p, l) and N.presente(p, l, surtidor=True)
    estado = dict(v.__dict__)
    estado["modelo"] = copy.deepcopy(v.modelo)
    m = abrir(p, l)
    assert menu_sin_duplicados(m)
    assert all(o.ayuda for o in m.opciones)
    f = accion(m, "Echar diez litros")
    elegir(robot, "Echar diez litros")
    precio = max(1, int(round(10 * C.precio_litro(l))))
    assert p.j.dinero == 10000 - precio and p.litros(v) == 10
    assert p.j.veh is v and v.motor_apagado
    assert p.sis.comercio_local.caja(l)["saldo"] == precio
    assert {k: valor for k, valor in v.__dict__.items() if k not in ("litros", "seco")} == {
        k: valor for k, valor in estado.items() if k not in ("litros", "seco")}
    antes = foto(p)
    f()
    assert foto(p) == antes
    elegir(robot, "Echar diez litros")
    assert p.litros(v) == 20 and p.j.dinero == 10000 - 2 * precio
    al_juego(robot)
    assert p.app.pila[-1] is p and p.j.veh is v


def test_modo_de_vuelo_sin_despegar_y_motor_apagado_se_conservan(robot):
    p, l = nueva(robot)
    v = p.j.veh
    v.alt, v.vz, v.fase, v.volando = 0., 0., "tierra", True
    pose = {k: getattr(v, k) for k in ("alt", "vz", "fase", "volando", "motor_apagado")}
    abrir(p, l)
    elegir(robot, "Echar diez litros")
    assert p.litros(v) == 10 and {k: getattr(v, k) for k in pose} == pose


@pytest.mark.parametrize("cambio", ["marcha", "altitud", "ascenso", "muerto", "sin_salud", "fuera_del_mundo"])
def test_vehiculo_debe_seguir_parado_en_el_surtidor(robot, cambio):
    p, l = nueva(robot)
    v = p.j.veh
    m = abrir(p, l)
    f = accion(m, "Echar diez litros")
    if cambio == "marcha":
        v.vel = 4
    elif cambio == "altitud":
        v.alt = 10
    elif cambio == "ascenso":
        v.vz = 1
    elif cambio == "muerto":
        v.muerto = True
    elif cambio == "sin_salud":
        v.salud = 0
    else:
        p.vehiculos.remove(v)
    antes = foto(p)
    assert not f() and foto(p) == antes


@pytest.mark.parametrize("ocupado", [False, True])
def test_petroleo_de_carretera_no_rellena_queroseno_de_aeronave(robot, ocupado):
    p, l = nueva(robot, vehiculo=False)
    v = p.crear_vehiculo("helicoptero", l.x, l.y, 0, None)
    v.queroseno, v.alt, v.vel, v.propio = 12., 0., 0., True
    if ocupado:
        p._subir(v, False, callar=True)
        v.alt, v.vel = 0., 0.
        antes = foto(p)
        assert not S.preparar(p, l)
        menus_lugar.lugar(p, l)
        assert p.app.pila[-1] is p and foto(p) == antes
    else:
        m = abrir(p, l)
        antes = foto(p)
        accion(m, "Echar diez litros")()
        assert foto(p) == antes
    assert v.queroseno == 12.


def test_bidon_nativo_se_compra_a_pie_y_no_abre_comida_ni_trabajos(robot):
    p, l = nueva(robot, vehiculo=False)
    m = abrir(p, l)
    assert menu_sin_duplicados(m)
    assert all(not o.texto.startswith(("Trabajar", "Atracar", "Comprar el negocio", "Comer")) for o in m.opciones)
    elegir(robot, "Bidón de gasolina")
    assert p.j.objetos["bidon"] == 1 and p.j.dinero == 10000 - C.PRECIO_BIDON
    assert p.sis.comercio_local.caja(l)["saldo"] == C.PRECIO_BIDON


@pytest.mark.parametrize("ident", [SURTIDOR, DESCANSO])
def test_callback_alejado_no_cobra(robot, ident):
    p, l = nueva(robot, ident, vehiculo=ident == SURTIDOR)
    m = abrir(p, l)
    f = accion(m, "Echar diez litros" if ident == SURTIDOR else "Pasar la noche")
    q = p.j.veh or p.j
    q.x += 500
    antes = foto(p)
    assert not f() and foto(p) == antes
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p


@pytest.mark.parametrize("ident", [SURTIDOR, DESCANSO])
@pytest.mark.parametrize("cambio", ["cerrado", "cubierto", "reabierto", "mapa", "cuerpo", "jugador",
                                    "transicion", "caida", "infancia", "horario", "vetado"])
def test_callback_capturado_revalida_contexto_antes_de_cobrar(robot, monkeypatch, ident, cambio):
    p, l = nueva(robot, ident, vehiculo=ident == SURTIDOR)
    m = abrir(p, l)
    f = accion(m, "Echar diez litros" if ident == SURTIDOR else "Pasar la noche")
    if cambio == "cerrado":
        p.app.cerrar(m)
    elif cambio == "cubierto":
        p.app.abrir(Menu(p.app, "Otra pantalla", [Opcion("Dato")]))
    elif cambio == "reabierto":
        p.app.abrir(Menu(p.app, "Otra pantalla", [Opcion("Dato")]))
        p.app.cerrar(p.app.pila[-1])
    elif cambio == "mapa":
        p.cambiar_mapa("puerto_bravo", 40, 40)
    elif cambio == "cuerpo":
        CV.cuerpo(p)["id"] = "otro-cuerpo"
    elif cambio == "jugador":
        p.j = Jugador()
    elif cambio == "transicion":
        p.transicion = True
    elif cambio == "caida":
        p.caida = {"altura": 10}
    elif cambio == "infancia":
        p.j.infancia.datos["fase"] = "infancia"
    elif cambio == "horario":
        p.cfg["horarios"] = "todo"
        monkeypatch.setitem(l.d, "horario_tipo", "tienda")
        h = encuentros.horario_local(p, l)
        p.reloj = ((h[1] % 24) * 60 + 60) % 1440
        assert not encuentros.local_abierto(p, l)[0]
    else:
        p.j.locales_vetados[l.id] = {"hasta": p.dia + 1}
    antes = foto(p)
    assert not f() and foto(p) == antes


@pytest.mark.parametrize("ident", [SURTIDOR, DESCANSO])
def test_cambio_de_precio_exige_nueva_confirmacion(robot, monkeypatch, ident):
    p, l = nueva(robot, ident, vehiculo=ident == SURTIDOR)
    m = abrir(p, l)
    prefijo = "Echar diez litros" if ident == SURTIDOR else "Pasar la noche"
    f = accion(m, prefijo)
    monkeypatch.setitem(l.d, "precio_litro" if ident == SURTIDOR else "precio_noche", 3 if ident == SURTIDOR else 60)
    antes = foto(p)
    assert not f() and foto(p) == antes
    assert "El servicio ha cambiado." in robot.dicho()
    elegir(robot, prefijo)
    assert p.j.dinero == 10000 - (30 if ident == SURTIDOR else 60)


@pytest.mark.parametrize("ident", [SURTIDOR, DESCANSO])
@pytest.mark.parametrize("edad,fase", [(17.99, "adulta"), (30, "infancia")])
def test_menor_o_etapa_guiada_no_accede_por_entrada_directa(robot, ident, edad, fase):
    p, l = nueva(robot, ident, vehiculo=ident == SURTIDOR)
    CV.cuerpo(p)["edad_dias"] = edad * CV.ANIO
    p.j.infancia.datos["fase"] = fase
    antes = foto(p)
    assert S.menu_lugar(p, l, menus_lugar._surtidor) is None
    assert p.app.pila[-1] is p and foto(p) == antes


@pytest.mark.parametrize("campo,valor", [("servicio_carretera", "otro"), ("sin_conexion", False),
                                       ("edificio_id", "bar_puerto"), ("surtidor", False)])
def test_marcador_invalido_no_se_convierte_en_tienda_generica(robot, monkeypatch, campo, valor):
    p, l = nueva(robot)
    monkeypatch.setitem(l.d, campo, valor)
    antes = foto(p)
    menus_lugar.lugar(p, l)
    assert p.app.pila[-1] is p and foto(p) == antes


def test_hotel_exige_bajarse_normalmente_y_no_se_compra_como_negocio(robot):
    p, l = nueva(robot, DESCANSO, vehiculo=True)
    assert not S.preparar(p, l) and not p.truco_en_vehiculo_al_sitio()
    assert not N.presente(p, l, surtidor=True)
    p.salir_vehiculo(forzado=True)
    p.j.x, p.j.y = l.x, l.y
    m = abrir(p, l)
    assert menu_sin_duplicados(m) and all(o.ayuda for o in m.opciones)
    assert m.opciones[0].texto.startswith("Pasar la noche: 45")
    assert p.j.comercio_local.datos == {}


def test_noche_completa_conserva_efectos_nativos_y_cobra_una_vez(robot):
    p, l = nueva(robot, DESCANSO, vehiculo=False)
    p.j.salud, p.j.sed, p.j.suciedad = 30, 80, 90
    antes = p.dia * 1440 + p.reloj
    m = abrir(p, l)
    f = accion(m, "Pasar la noche")
    assert not m.dormir(m.generacion, 45) and p.j.dinero == 10000
    elegir(robot, "Pasar la noche")
    assert p.j.dinero == 9955 and p.dia * 1440 + p.reloj == pytest.approx(antes + 480)
    assert p.j.salud == p.j.salud_max and p.j.sed == 0 and p.j.suciedad == 0
    assert p.sis.comercio_local.caja(l)["saldo"] == 45
    despues = foto(p)
    f()
    assert foto(p) == despues
    guardado = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(guardado)
    nuevo = p.app.partida
    assert nuevo.j.dinero == 9955 and nuevo.j.salud == nuevo.j.salud_max
    assert nuevo.sis.comercio_local.caja(nuevo.lug(l.id))["saldo"] == 45
    assert nuevo.mundo.id == l.mapa


@pytest.mark.parametrize("impedimento", ["dinero", "policia"])
def test_hotel_no_cobra_ni_avanza_sin_admision(robot, impedimento):
    p, l = nueva(robot, DESCANSO, vehiculo=False)
    m = abrir(p, l)
    if impedimento == "dinero":
        p.j.dinero = 0
    else:
        p.j.estrellas = 2
    antes = foto(p)
    assert not accion(m, "Pasar la noche")() and foto(p) == antes


@pytest.mark.parametrize("interrupcion", ["mover", "cubrir", "cuerpo", "muerte", "incompleto"])
def test_interrupcion_tras_pago_no_regala_recuperacion_ni_cobra_otra_vez(robot, monkeypatch, interrupcion):
    p, l = nueva(robot, DESCANSO, vehiculo=False)
    p.j.salud, p.j.sed, p.j.suciedad = 30, 70, 60
    m = abrir(p, l)
    f = accion(m, "Pasar la noche")
    original = p.pasar_horas
    oyentes = p.eventos.oyentes("tiempo")
    def interrumpido(horas, dormir=False):
        assert horas == 8 and dormir
        original(1, dormir=True)
        if interrupcion == "mover":
            p.j.x += 500
        elif interrupcion == "cubrir":
            p.app.abrir(Menu(p.app, "Interrupción", [Opcion("Dato")]))
        elif interrupcion == "cuerpo":
            CV.cuerpo(p)["id"] = "otra-identidad"
        elif interrupcion == "muerte":
            p.j.salud = 0
        if interrupcion != "incompleto":
            original(7, dormir=True)
    monkeypatch.setattr(p, "pasar_horas", interrumpido)
    assert not f()
    assert p.eventos.oyentes("tiempo") == oyentes
    assert p.j.dinero == 9955 and p.j.salud < p.j.salud_max and p.j.sed > 0 and p.j.suciedad > 0
    antes = foto(p)
    f()
    assert foto(p) == antes


def test_heredero_real_no_recibe_la_recuperacion_del_menu_antiguo(robot, monkeypatch):
    from juego import herencia_personaje as H
    p, l = nueva(robot, DESCANSO, vehiculo=False)
    hijo(p)
    viejo = p.j
    cuerpo_viejo = CV.cuerpo(p)
    m = abrir(p, l)
    f = accion(m, "Pasar la noche")
    original = p.pasar_horas
    def heredar(horas, dormir=False):
        original(1, dormir=True)
        viejo.salud = 0
        assert H.muerte_natural(p)
        elegir_heredero(robot, "Continuar como Elena")
        robot.saltar_dialogos()
        assert robot.p is p and CV.cuerpo(p)["id"] != cuerpo_viejo["id"]
        robot.p.j.salud, robot.p.j.sed, robot.p.j.suciedad = 31, 57, 66
    monkeypatch.setattr(p, "pasar_horas", heredar)
    assert not f() and viejo.dinero == 9955 and cuerpo_viejo["muerto"]
    heredero = robot.p.j
    assert (heredero.salud, heredero.sed, heredero.suciedad) == (31, 57, 66)
    antes = heredero.dinero
    f()
    assert heredero.dinero == antes


def test_hotel_ordinario_conserva_pago_tiempo_y_efectos(robot):
    p = _partida(robot, vida_realista=True)
    p.j.estrellas = 0
    l = next(l for l in p.lugares.values() if l.tipo == "hotel" and not l.get("servicio_carretera"))
    p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    p.j.dinero, p.j.salud, p.j.sed, p.j.suciedad = 10000, 30, 70, 80
    antes = p.dia * 1440 + p.reloj
    menus_lugares.hotel(p, l)
    elegir(robot, "Pasar la noche")
    assert p.j.dinero == 10000 - int(l.get("precio_noche", p.precio("hotel_noche", 70)))
    assert p.dia * 1440 + p.reloj == pytest.approx(antes + 480)
    assert p.j.salud == p.j.salud_max and p.j.sed == p.j.suciedad == 0


def test_ayuda_y_reconfirmacion_se_traducen_al_ingles(robot, monkeypatch):
    p, l = nueva(robot, DESCANSO, vehiculo=False)
    previo = dict(i18n._estado)
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
    try:
        assert i18n.cargar() == "en"
        m = abrir(p, l)
        assert "Pay at the start and sleep for eight hours." in m.opciones[0].ayuda
        f = m.opciones[0].accion
        monkeypatch.setitem(l.d, "precio_noche", 60)
        assert not f()
        assert "The service has changed. Review the menu before confirming." in robot.dicho()
    finally:
        i18n._estado.clear()
        i18n._estado.update(previo)


def test_marcador_vacio_conserva_la_tienda_ordinaria(robot, monkeypatch):
    p = _partida(robot, horarios="apagado")
    p.mision = p.trabajo = None
    l = p.lugares["tienda_playa"]
    monkeypatch.setitem(l.d, "servicio_carretera", "")
    p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    assert not S.es_suyo(l)
    menus_lugar.lugar(p, l)
    m = p.app.pila[-1]
    assert isinstance(m, Menu) and not isinstance(m, S.ServicioCarretera)
    assert any(o.texto.startswith("Tinta de Mar, en el Bazar Las Olas") for o in m.opciones)


@pytest.mark.parametrize("cambio", ["parado", "marcha", "altitud", "ascenso", "muerto", "sin_salud"])
def test_surtidor_a_pie_solo_reposta_vehiculo_parado_pero_siempre_vende_bidon(robot, cambio):
    p, l = nueva(robot)
    v = p.j.veh
    p.salir_vehiculo(forzado=True)
    p.j.x, p.j.y = l.x, l.y
    v.propio = True
    v.x, v.y = l.x, l.y
    if cambio == "marcha":
        v.vel = 4
    elif cambio == "altitud":
        v.alt = 10
    elif cambio == "ascenso":
        v.vz = 1
    elif cambio == "muerto":
        v.muerto = True
    elif cambio == "sin_salud":
        v.salud = 0
    m = abrir(p, l)
    assert p.j.veh is None and menu_sin_duplicados(m)
    elegir(robot, "Echar diez litros")
    precio = max(1, int(round(10 * C.precio_litro(l)))) if cambio == "parado" else 0
    assert p.j.dinero == 10000 - precio
    assert v.litros == (10 if cambio == "parado" else 0)
    elegir(robot, "Bidón de gasolina")
    assert p.j.objetos["bidon"] == 1
    assert p.j.dinero == 10000 - precio - C.PRECIO_BIDON
    assert p.sis.comercio_local.caja(l)["saldo"] == precio + C.PRECIO_BIDON


@pytest.mark.parametrize("ident", [SURTIDOR, DESCANSO])
def test_combate_interior_nativo_vuelve_sin_perder_servicio(robot, ident):
    from juego import combate_interiores as CI
    p, l = nueva(robot, ident, vehiculo=False)
    m = abrir(p, l)
    for _ in range(3):
        m.refrescar(False)
        assert sum(o.texto == "Combatir dentro del edificio" for o in m.opciones) == 1
    elegir(robot, "Combatir dentro del edificio")
    assert isinstance(p.app.pila[-1], CI.Escena) and p.app.pila[-1].l is l
    robot.tecla(pygame.K_ESCAPE, pygame.KMOD_SHIFT)
    assert p.app.pila[-1] is m
    prefijo = "Bidón de gasolina" if ident == SURTIDOR else "Pasar la noche"
    elegir(robot, prefijo)
    assert p.j.dinero == 10000 - (C.PRECIO_BIDON if ident == SURTIDOR else 45)


@pytest.mark.parametrize("cambio", ["mover", "cuerpo", "cubrir", "reabrir"])
@pytest.mark.parametrize("prefijo", ["Combatir dentro del edificio", "Recorrer el local por dentro"])
def test_vida_nativa_del_hotel_rechaza_callback_obsoleto(robot, cambio, prefijo):
    p, l = nueva(robot, DESCANSO, vehiculo=False)
    m = abrir(p, l)
    f = accion(m, prefijo)
    if cambio == "mover":
        p.j.x += 500
    elif cambio == "cuerpo":
        CV.cuerpo(p)["id"] = "otra-identidad"
    else:
        p.app.abrir(Menu(p.app, "Otra pantalla", [Opcion("Dato")]))
        if cambio == "reabrir":
            p.app.cerrar(p.app.pila[-1])
    antes = list(p.app.pila), foto(p)
    assert not f()
    assert (p.app.pila, foto(p)) == antes


def test_recorrido_nativo_hotel_salon_y_regreso(robot):
    p, l = nueva(robot, DESCANSO, vehiculo=False)
    m = abrir(p, l)
    elegir(robot, "Recorrer el local por dentro")
    sala = p.app.pila[-1]
    assert isinstance(sala, S.RecorridoCarretera)
    antes = p.dia * 1440 + p.reloj
    sala.i = next(i for i, fila in enumerate(sala.habitaciones) if fila[2] == "sentarse")
    robot.tecla(pygame.K_RETURN)
    assert p.dia * 1440 + p.reloj == pytest.approx(antes + 30)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is m and p.j.dinero == 10000
    for _ in range(3):
        m.refrescar(False)
        for prefijo in ("Pasar la noche", "Recorrer el local por dentro", "Combatir dentro del edificio"):
            assert sum(o.texto.startswith(prefijo) for o in m.opciones) == 1
        elegir(robot, "Recorrer el local por dentro")
        sala = p.app.pila[-1]
        assert isinstance(sala, S.RecorridoCarretera)
        sala.i = next(i for i, fila in enumerate(sala.habitaciones) if fila[2] == "aseo")
        robot.tecla(pygame.K_RETURN)
        robot.tecla(pygame.K_ESCAPE)
        assert p.app.pila[-1] is m
    elegir(robot, "Combatir dentro del edificio")
    robot.tecla(pygame.K_ESCAPE, pygame.KMOD_SHIFT)
    assert p.app.pila[-1] is m
    elegir(robot, "Pasar la noche")
    assert p.j.dinero == 9955 and p.j.salud == p.j.salud_max


@pytest.mark.parametrize("cambio", ["mover", "cuerpo", "cubrir", "tiempo_incompleto"])
def test_salon_no_aplica_animo_a_contexto_cambiado(robot, monkeypatch, cambio):
    p, l = nueva(robot, DESCANSO, vehiculo=False)
    abrir(p, l)
    elegir(robot, "Recorrer el local por dentro")
    sala = p.app.pila[-1]
    sala.i = next(i for i, fila in enumerate(sala.habitaciones) if fila[2] == "sentarse")
    original = p.pasar_horas
    llamadas = []
    monkeypatch.setattr(p, "cambiar_animo", lambda n: llamadas.append(n))
    def interrumpido(horas):
        original(horas if cambio != "tiempo_incompleto" else .1)
        if cambio == "mover":
            p.j.x += 500
        elif cambio == "cuerpo":
            CV.cuerpo(p)["id"] = "otra-identidad"
        elif cambio == "cubrir":
            p.app.abrir(Menu(p.app, "Otra pantalla", [Opcion("Dato")]))
        llamadas.clear()
    monkeypatch.setattr(p, "pasar_horas", interrumpido)
    oyentes = p.eventos.oyentes("tiempo")
    assert not sala._usar()
    assert llamadas == [] and p.eventos.oyentes("tiempo") == oyentes and p.j.dinero == 10000


def test_familia_sigue_disponible_con_callback_del_cuerpo_actual(robot):
    from juego import familia_cuidados as F
    p, l = nueva(robot, DESCANSO, vehiculo=False)
    f = hijo(p)
    origen = p.lugares["sl_hotel"] if "sl_hotel" in p.lugares else l
    f["lugar"], f["mapa"] = origen.id, origen.mapa
    # Una persona de la familia realmente presente se puede recoger.
    f["lugar"], f["mapa"] = l.id, l.mapa
    f["cuidado"] = {"programa": "residencia"}
    m = abrir(p, l)
    capturada = accion(m, "Recoger a Elena")
    CV.cuerpo(p)["id"] = "otra-identidad"
    assert not capturada() and f["cuidado"] is not None
    CV.cuerpo(p)["id"] = m.cuerpo
    m.refrescar(False)
    elegir(robot, "Recoger a Elena")
    assert f["cuidado"] is None and p.j.dinero == 10000
