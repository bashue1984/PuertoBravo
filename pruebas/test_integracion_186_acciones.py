"""Controles y juegos de 1.8.6 con las guardas y los trucos comunitarios."""
import copy
import random

import pygame
import pytest

from juego import tragaperras as T, menus_lugar
from juego.menus import Menu, Opcion, EntradaTexto
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_espiritu_acciones import preparar, pulsar


def maquina(modo):
    return next(m for m in T.maquinas() if m["modo"] == modo)


def semilla_tres(m, gana):
    for semilla in range(10000):
        rng = random.Random(semilla)
        r = [T._tirar(m, rng) for _ in range(3)]
        if bool(T._paga_tres(m, r, m["apuestas"][0])[0]) == gana:
            return semilla
    raise AssertionError("La máquina de serie necesita resultados ganadores y perdedores")


def terminar(j, semilla):
    if j.m["modo"] == "retener" and j.puede_retener:
        j.volver_a_tirar()
    if j.m["modo"] == "escalera" and j.premio:
        if semilla % 2:
            futuro = random.Random()
            futuro.setstate(j.rng.getstate())
            carta = futuro.randint(1, 14)
            while carta == j.carta:
                carta = futuro.randint(1, 14)
            j.doblar(not (carta > j.carta))
        else:
            j.cobrar()


@pytest.mark.parametrize("modo", ["clasica", "retener", "lineas", "rueda", "escalera", "bote"])
def test_seis_maquinas_nativas_conservan_premios_y_devuelven_solo_derrotas(robot, mas_juegos, modo):
    normal, practica = _partida(robot), _partida(mas_juegos())
    normal.j.dinero = practica.j.dinero = 100000
    _poner(practica, "practicar_al_perder")
    m = maquina(modo)
    victorias = derrotas = 0
    for semilla in range(64):
        a = T.Jugada(normal, m, random.Random(semilla))
        b = T.Jugada(practica, m, random.Random(semilla))
        coste = a.apuesta * (a.lineas if modo == "lineas" else 1)
        an, ap = normal.j.dinero, practica.j.dinero
        gn, gp = normal.j.stats["dinero_ganado"], practica.j.stats["dinero_ganado"]
        a.tirar()
        b.tirar()
        terminar(a, semilla)
        terminar(b, semilla)
        assert a.ultima == b.ultima and a.gratis == b.gratis
        premio = normal.j.dinero - an + coste
        gana = premio > 0 or a.gratis > 0
        victorias += int(gana)
        derrotas += int(not gana)
        assert practica.j.dinero - ap == normal.j.dinero - an + (0 if gana else coste)
        assert practica.j.stats["dinero_ganado"] - gp == normal.j.stats["dinero_ganado"] - gn
        antes = practica.j.dinero
        b.cerrar()
        b.cerrar()
        assert practica.j.dinero == antes
    assert victorias and derrotas
    assert practica.tru()["resultados_juegos"]["tragaperras"] == {"victorias": victorias, "practicas": derrotas}


@pytest.mark.parametrize("modo", ["retener", "escalera"])
def test_salir_de_una_apuesta_pendiente_devuelve_una_sola_vez(robot, modo):
    p = _partida(robot)
    _poner(p, "practicar_al_perder")
    m = maquina(modo)
    semilla = semilla_tres(m, modo == "escalera")
    antes = p.j.dinero
    j = T.menu_maquina(p, m, random.Random(semilla))
    j.tirar()
    assert p.j.dinero == antes - j.apuesta and j.coste_pendiente == j.apuesta
    p.app.cerrar(p.app.pila[-1])
    assert p.j.dinero == antes
    j.cerrar()
    j.cobrar()
    j.volver_a_tirar()
    assert p.j.dinero == antes
    assert p.tru()["resultados_juegos"]["tragaperras"] == {"victorias": 0, "practicas": 1}


def test_quitar_permiso_antes_de_liquidar_no_deja_un_reembolso_pendiente(robot):
    p = _partida(robot)
    _poner(p, "practicar_al_perder")
    m = maquina("retener")
    antes = p.j.dinero
    j = T.Jugada(p, m, random.Random(semilla_tres(m, False)))
    j.tirar()
    p.cfg["permitir_trucos"] = False
    j.cerrar()
    p.cfg["permitir_trucos"] = True
    j.cerrar()
    assert p.j.dinero == antes - j.apuesta


def test_observador_no_gasta_ni_juega_giros_gratis(robot):
    p = preparar(robot)
    j = T.Jugada(p, maquina("lineas"), random.Random(7))
    j.gratis = 2
    antes = copy.deepcopy(p.j.a_dict())
    assert j.tirar() == ""
    assert j.gratis == 2 and p.j.a_dict() == antes


def test_casino_nativo_abre_las_maquinas_del_lugar(robot):
    p = _partida(robot)
    p.cfg["tragaperras"] = "variadas"
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "casino")
    menus_lugar._casino(p, l)
    menu = p.app.pila[-1]
    next(o for o in menu.opciones if o.texto == "Las tragaperras").accion()
    assert isinstance(p.app.pila[-1], Menu)
    assert p.app.pila[-1] is not menu


def test_gps_acepta_identificadores_de_lugar_y_un_id_ausente_no_lo_borra(robot):
    p = _partida(robot)
    l = next(iter(p.mundo.lugares.values()))
    p.gps_a_lugar(l.id)
    gps = p.gps
    assert gps is not None
    p.gps_a_lugar("lugar_inexistente_186")
    assert p.gps is gps


def test_control_m_lee_notificacion_y_espiritu_abre_movil_sin_bateria(robot):
    p = _partida(robot)
    p.cfg["movil_bateria"] = "apaga"
    p.sis.movil.st().bateria = 100
    p.sis.movil.notificar("Aviso de integración 186")
    pulsar(p, pygame.K_m, pygame.KMOD_CTRL)
    assert "Aviso de integración 186" in robot.dicho()
    assert p.sis.movil.st().notifs[-1]["leida"]
    p.sis.espiritu.desbloquear_1929()
    assert p.sis.espiritu.entrar()
    p.sis.movil.st().bateria = 0
    pulsar(p, pygame.K_m)
    assert p.app.pila[-1].titulo == "Móvil del espíritu"
    p.app.pila[-1].opciones[0].accion()
    assert any(o.texto == "Reencarnar" for o in p.app.pila[-1].opciones)


def test_cantidad_nativa_se_ejecuta_y_su_callback_se_bloquea_al_volverse_espiritu(robot):
    p = _partida(robot)
    p.cfg["cuadro_windows"] = "no"
    antes = p.j.dinero
    menu = Menu(p.app, "Cantidad", [Opcion("Añadir", varios=lambda n: p.dar_dinero(n))])
    p.app.abrir(menu)
    robot.tecla(pygame.K_RETURN, mod=pygame.KMOD_SHIFT)
    entrada = p.app.pila[-1]
    assert isinstance(entrada, EntradaTexto)
    entrada.texto = "3"
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == antes + 3
    robot.tecla(pygame.K_RETURN, mod=pygame.KMOD_SHIFT)
    entrada = p.app.pila[-1]
    pendiente = entrada.al_aceptar
    p.sis.espiritu.desbloquear_1929()
    assert p.sis.espiritu.entrar()
    pendiente("500")
    menu.opciones[0].varios(500)
    assert p.j.dinero == antes + 3


@pytest.mark.parametrize("poderes", [False, True])
def test_la_voluntad_del_cuerpo_no_controla_al_espiritu(robot, poderes):
    p = _partida(robot)
    p.mision = p.trabajo = None
    p.app.pila[:] = [p]
    p.cfg["adultos"], p.cfg["drogas_voluntad"] = True, "suave"
    sustancia = next(s for s in p.dato_adulto("sustancias") if s.get("voluntad"))
    ficha = sustancia["voluntad"]
    p.j.efectos.append({"id": sustancia["id"], "fase": ficha.get("fase", "pico")})
    sistema = p.sis.voluntad
    sistema._al_tiempo(0, .05)
    assert sistema.trance is not None
    p.sis.espiritu.desbloquear_1929()
    assert p.sis.espiritu.entrar()
    if poderes:
        _poner(p, "espiritu_poderes")
    assert sistema.trance is None
    p.app.teclas.add(pygame.K_RIGHT)
    sistema.empezar(sustancia, ficha)
    sistema._al_tiempo(0, .05)
    assert sistema.trance is None
    assert pygame.K_RIGHT in p.app.teclas
    ev = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m, mod=0, unicode="")
    assert not sistema.bloquea(ev)
    assert p.sis.espiritu.reencarnar()
    sistema.empezar(sustancia, ficha)
    assert sistema.trance is not None
