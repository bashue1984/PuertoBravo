"""Recepción elegida, horarios reales, audio nativo y propiedad del contexto."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, encuentros, emisoras_locales as L, inventario
from juego import menus_juego, retransmisiones as R
from juego.menus import Menu
from pruebas.test_182_trucos import _partida
from pruebas.test_familia_cuidados import _recargar


def base(robot):
    p = _partida(robot, trucos=False, vida_realista=False, horarios="apagado",
                 suenos_noche=False, musica_ambiente=False)
    p.mision = p.trabajo = None
    p.app.pila[:] = [p]
    p.reloj = 19 * 60
    C.cuerpo(p)["edad_dias"] = 25 * C.ANIO
    return p


def elegir(robot, prefijo):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu)
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith(prefijo))
    robot.tecla(pygame.K_RETURN)


def escuchar(robot, p, aparato="movil", medio="Radio"):
    p.sis.emisoras_locales.abrir(aparato)
    elegir(robot, medio + ": Onda Brava")
    assert isinstance(p.app.pila[-1], L.Receptor)
    return p.app.pila[-1]


def test_no_se_enciende_al_cargar_ni_al_listar_y_funciona_sin_trucos(robot):
    p = base(robot)
    assert not p.cfg["permitir_trucos"]
    antes = p.app.radio.actual, p.app.radio._pedido
    assert len(p.sis.emisoras_locales.catalogo()) >= 2
    assert p.sis.emisoras_locales.opciones_movil()
    p.sis.emisoras_locales.abrir()
    assert (p.app.radio.actual, p.app.radio._pedido) == antes
    assert not p.j.objetos.get(R.TELEVISOR, 0)
    elegir(robot, "Radio: Onda Brava")
    assert p.app.radio.id_actual() == "calma"
    assert isinstance(p.app.pila[-1], L.Receptor)


@pytest.mark.parametrize("hora,radio,club", [(10, False, False), (18, True, True), (21, True, True),
                                            (22, True, False), (2, True, False), (6, False, False)])
def test_horarios_de_emision_y_cierre_del_local_cruzan_medianoche(robot, hora, radio, club):
    p = base(robot)
    p.reloj = hora * 60
    s = p.sis.emisoras_locales
    assert (not s.motivo(s.estacion("onda_brava_noche"))) is radio
    assert (not s.motivo(s.estacion("radio_lager"))) is club


def test_horario_nativo_del_anfitrion_tiene_prioridad_y_config_no_lo_anula(robot, monkeypatch):
    p = base(robot)
    monkeypatch.setitem(encuentros.HORARIOS, "negocio", dict(abre=0, cierra=24, cierra_dias=[]))
    s = p.sis.emisoras_locales
    assert "atendiendo" in s.motivo(s.estacion("onda_brava_noche"))
    s.abrir()
    elegir(robot, "Radio: Onda Brava")
    assert not isinstance(p.app.pila[-1], L.Receptor)
    assert p.app.radio.id_actual() == "apagada"


@pytest.mark.parametrize("medio", ["Radio", "Televisión"])
def test_movil_y_regreso_no_cambian_la_posicion_ni_disparan_y_avanzan_una_vez(robot, medio):
    p = base(robot)
    menus_juego.movil(p)
    movil = p.app.pila[-1]
    elegir(robot, "Emisoras de locales")
    listado = p.app.pila[-1]
    elegir(robot, medio + ": Onda Brava")
    xy, t, reloj, balas = p.pos(), p.t, p.reloj, copy.deepcopy(p.j.armas)
    robot.frames(10, mantener=(pygame.K_UP, pygame.K_SPACE, pygame.K_LCTRL), dt=.03)
    assert p.t == pytest.approx(t + .3)
    assert p.reloj == pytest.approx(reloj + .15)
    assert p.pos() == pytest.approx(xy) and p.j.armas == balas
    robot.tecla(pygame.K_F1)
    assert "sin fingir sonidos en directo" in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is listado and not p.app.teclas
    assert p.app.radio.id_actual() == "apagada" and p.app.radio.canal is None
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is movil


def test_reloj_parado_conserva_la_recepcion_sin_mover_el_mundo(robot):
    p = base(robot)
    p.cfg["permitir_trucos"] = True
    p.truco_alternar("velocidad_mundo")
    p.tru()["velocidad"] = 0
    receptor = escuchar(robot, p)
    antes = p.t, p.reloj, p.pos()
    robot.frames(10)
    assert (p.t, p.reloj, p.pos()) == antes
    assert receptor in p.app.pila and p.app.radio.id_actual() == "calma"


def test_inventario_conserva_reproductor_y_directo_y_anade_emisoras_normales(robot):
    p = base(robot)
    p.j.objetos["walkman"] = 1
    p.j.objetos[R.TELEVISOR] = 1
    inventario.multimedia(p)
    nombres = [o.texto for o in p.app.pila[-1].opciones]
    assert "Reproductor con auriculares" in nombres and "Televisor portátil" in nombres
    assert "Emisoras de locales en el televisor portátil" in nombres
    elegir(robot, "Emisoras de locales en el televisor portátil")
    elegir(robot, "Televisión: Onda Brava")
    assert p.app.radio.id_actual() == "calma"


@pytest.mark.parametrize("cambio", ["hora", "opcion", "mapa", "cuerpo", "espiritu", "bateria", "red"])
def test_perder_contexto_apaga_audio_e_invalida_cargas_pendientes(robot, cambio):
    p = base(robot)
    receptor = escuchar(robot, p)
    p.app.radio.esperar()
    canal = p.app.radio.canal
    assert canal is not None
    pedido = p.app.radio._pedido
    if cambio == "hora":
        p.reloj = 6 * 60
    elif cambio == "opcion":
        p.cfg["emisoras_locales"] = False
    elif cambio == "mapa":
        p.cambiar_mapa("mar", 1200, 800)
    elif cambio == "cuerpo":
        p = _recargar(robot, p)
    elif cambio == "espiritu":
        p.sis.espiritu.desbloquear_1929()
        assert p.sis.espiritu.entrar()
    elif cambio == "bateria":
        p.cfg["movil_bateria"] = "apaga"
        p.j.movil_vivo.bateria = 0
    else:
        p.app.enlace = object()
    receptor.actualizar(.03)
    assert receptor not in receptor.app.pila
    assert not canal.activo and receptor.app.radio.canal is None
    assert receptor.app.radio._pedido > pedido and not receptor.app.radio.pendiente
    assert not receptor.app.teclas
    p.app.enlace = None


def test_callbacks_guardados_no_sintonizan_otro_cuerpo_o_mapa(robot):
    p = base(robot)
    s = p.sis.emisoras_locales
    opcion = s.opciones_movil()[0]
    menu = s.abrir()
    accion = menu.opciones[0].accion
    p.sis.espiritu.desbloquear_1929()
    assert p.sis.espiritu.entrar()
    pila = list(p.app.pila)
    opcion.accion()
    accion()
    assert p.app.pila == pila and p.app.radio.id_actual() == "apagada"
    # El nuevo contexto puede recibir sin permitir acciones físicas.
    receptor = escuchar(robot, p)
    assert receptor.valido()
    assert p.sis.espiritu.reencarnar()
    receptor.actualizar(.03)
    assert receptor not in p.app.pila and p.app.radio.id_actual() == "apagada"


def test_informes_solo_leen_hechos_guardados_sin_inventar_audio_ni_premios(robot):
    p = base(robot)
    p.pe_apuntar("noticia", texto="Un suceso real de prueba")
    receptor = escuchar(robot, p)
    antes = copy.deepcopy((p.j.dinero, p.j.stats, p.mc()))
    sonido = p.app.radio._pedido
    R.emitir(p, "Un disparo no destinado a este receptor", "disparo_pistola")
    robot.tecla(pygame.K_h)
    assert "Informes guardados del mundo" in robot.dicho()
    assert "Un suceso real de prueba" in robot.dicho()
    assert (p.j.dinero, p.j.stats, p.mc()) == antes
    assert p.app.radio._pedido == sonido
    assert not isinstance(receptor, R.Directo)


def test_desactivar_opcion_no_toca_la_radio_ordinaria(robot):
    p = base(robot)
    p.cfg["emisoras_locales"] = False
    p.j.objetos["walkman"] = 1
    p.walkman()
    actual, pedido = p.app.radio.actual, p.app.radio._pedido
    assert p.app.radio.id_actual() != "apagada"
    assert not p.sis.emisoras_locales.opciones_movil()
    assert p.sis.emisoras_locales.abrir() is None
    assert (p.app.radio.actual, p.app.radio._pedido) == (actual, pedido)


def test_viajar_a_1929_cierra_el_receptor_y_no_emite_estaciones_modernas(robot):
    p = base(robot)
    receptor = escuchar(robot, p)
    l = p.lugares["nc_volver"]
    p.cambiar_mapa("new_calder", l.x, l.y)
    assert p.mundo.epoca == 1929
    receptor.actualizar(.03)
    assert receptor not in p.app.pila and p.app.radio.id_actual() == "apagada"
    assert not p.sis.emisoras_locales.catalogo()
    p.sis.emisoras_locales.abrir()
    assert any("No hay emisoras" in o.texto for o in p.app.pila[-1].opciones)


def test_vehiculo_en_marcha_sigue_su_simulacion_nativa(robot):
    p = base(robot)
    v = p.crear_vehiculo("sedan", p.j.x, p.j.y, 0, None)
    p._subir(v, False, callar=True)
    v.vel = 4
    p.gps = None
    p.cfg["conduccion"] = "libre"
    receptor = escuchar(robot, p)
    antes = p.pos()
    robot.frames(3, dt=.03)
    assert p.j.veh is v and 0 < v.vel < 4 and p.pos() != antes
    assert receptor in p.app.pila and not p._directo_portatil


def test_receptor_del_movil_conserva_el_consumo_nativo_de_bateria(robot):
    p = base(robot)
    p.cfg["movil_bateria"] = "apaga"
    p.j.movil_vivo.bateria = 50
    escuchar(robot, p)
    robot.frames(20, dt=.03)
    assert 0 < p.j.movil_vivo.bateria < 50
