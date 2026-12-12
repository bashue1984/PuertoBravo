"""Reservas físicas finitas en el agua, el calendario y las vidas del jugador."""
import copy
import json
from types import SimpleNamespace

import pygame
import pytest

from juego import ciclo_vida as C, i18n, trucos as T
from juego import trucos_supervivencia as S, vida_protagonista as V
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_herencia_personaje import preparar, hijo
from pruebas.test_infancia_integracion import nueva, elegir


IDENT = "reservas_fisicas"


def test_reservas_apagadas_de_serie_y_sin_curar_otras_estadisticas(robot):
    p = _partida(robot, cuerpo_cambia=False)
    assert T.TIPOS[IDENT] == (T.I, "solo")
    assert T.POR_ID[IDENT]["categoria"] == "salud" and not p.truco(IDENT)
    p.aguante, p.aire, p.j.foco, p.j.salud = 7., 19., 23., 31.
    p.aliento, p.al_agotado, p.al_avisado = 2., True, True
    p.vp()["forma"] = 17.
    p.j.hambre, p.j.sed, p.j.sueno = 41., 43., 47.
    antes = copy.deepcopy((p.j.hab, p.j.stats, p.j.dinero, p.j.banco, p.j.salud_max))
    assert not S.fisico(p)
    assert (p.aguante, p.vp()["forma"]) == (7., 17.)
    _poner(p, IDENT)
    assert (p.aguante, p.vp()["forma"], p.aliento) == (100., 100., 100.)
    assert not p.al_agotado and not p.al_avisado
    assert (p.aire, p.j.foco, p.j.salud, p.j.hambre, p.j.sed, p.j.sueno) == (19., 23., 31., 41., 43., 47.)
    assert (p.j.hab, p.j.stats, p.j.dinero, p.j.banco, p.j.salud_max) == antes
    assert not any(p.truco(i) for i in ("aire_infinito", "invencible", "concentracion_infinita", "sin_necesidades"))


@pytest.mark.parametrize("equipo", [False, True])
@pytest.mark.parametrize("cuerpo", [False, True])
def test_nado_real_no_agota_fuerzas_con_o_sin_botellas_y_se_puede_apagar(robot, equipo, cuerpo):
    p = _partida(robot, cuerpo_cambia=cuerpo)
    p.cambiar_mapa("mar", 1200., 800.)
    robot.frames(2)
    p.j.equipo_buceo = equipo
    _poner(p, IDENT, "aire_infinito")
    robot.tecla(pygame.K_x)
    assert p.buceando
    p.aguante = .001
    salud = p.j.salud
    robot.frames(60, mantener=(pygame.K_RIGHT,))
    assert p.buceando and p.nadando and p.aguante == p.aire == 100.
    assert p.vp()["forma"] == 100. and p.j.salud == salud
    assert not p._aviso_fuerzas
    if equipo:
        assert p.con_propulsor() and p._canal_propulsor is not None
    assert not p.nadar(.05) and p.aguante == 100.
    p.truco_alternar(IDENT)
    robot.frames(30, mantener=(pygame.K_RIGHT,))
    assert 0 < p.aguante < 100. and p.aire == 100. and p.buceando


@pytest.mark.parametrize("equipo", [False, True])
def test_reservas_no_sustituyen_el_truco_del_aire(robot, equipo):
    p = _partida(robot)
    p.cambiar_mapa("mar", 1200., 800.)
    robot.frames(2)
    p.j.equipo_buceo = equipo
    _poner(p, IDENT)
    robot.tecla(pygame.K_x)
    robot.frames(30)
    assert p.buceando and p.aguante == 100. and p.aire < 100.
    assert not p.truco("aire_infinito")


def test_correr_mantenido_recupera_agotamiento_y_el_aire_no_cambia(robot):
    p = _partida(robot, cuerpo_cambia=False, aguante_correr="normal", correr_alternar=False, movimiento="brujula")
    p.aliento, p.al_agotado = .001, False
    robot.frames(10, mantener=(pygame.K_RIGHT, pygame.K_LSHIFT))
    assert p.al_sin_aliento() and not p.corriendo_ahora()
    metros = p.j.stats["metros_pie"]
    _poner(p, IDENT)
    assert p.aliento == 100. and not p.al_sin_aliento()
    robot.frames(60, mantener=(pygame.K_RIGHT, pygame.K_LSHIFT))
    assert p.j.stats["metros_pie"] > metros and p.aliento == 100.
    assert not p.al_agotado and p.cfg["aguante_correr"] == "normal"
    p.al_marcar(True)
    p.actualizar_aliento(.05)
    assert p.aliento == 100.
    p.truco_alternar(IDENT)
    p.al_marcar(True)
    p.actualizar_aliento(1.)
    assert p.aliento < 100.
    p.aliento = .001
    p.al_marcar(True)
    p.actualizar_aliento(1.)
    assert p.al_sin_aliento()


@pytest.mark.parametrize("cuerpo", [False, True])
def test_la_forma_resiste_el_calendario_y_al_apagar_sigue_sus_reglas(robot, cuerpo):
    p = _partida(robot, cuerpo_cambia=cuerpo)
    _poner(p, IDENT)
    p.vp()["forma"] = 11.
    p.aguante = 3.
    S.paso(p, .02)
    assert p.vp()["forma"] == p.aguante == 100.
    for _ in range(3):
        p.dia += 1
        p.dia_vida_prot()
        assert p.j.vida_prot["forma"] == 100.
    p.truco_alternar(IDENT)
    p.dia_vida_prot()
    esperado = 100. - V.AJ("forma_baja_dia") if cuerpo else 100.
    assert p.vp()["forma"] == esperado


@pytest.mark.parametrize("modo", ["servidor", "pendiente", "anfitrion", "amigos", "maestro"])
def test_reservas_no_se_aplican_en_red_o_con_trucos_apagados(robot, monkeypatch, modo):
    p = _partida(robot, cuerpo_cambia=False, trucos_amigos=True)
    _poner(p, IDENT)
    if modo == "servidor":
        p.en_servidor = True
        p.sv = {"info": {"trucos": True, "trucos_nivel": "personaje"}}
    elif modo == "pendiente":
        p.app.enlace = object()
    elif modo == "anfitrion":
        monkeypatch.setattr(p, "es_anfitrion", lambda: True)
    elif modo == "amigos":
        p.red = SimpleNamespace(conectado=True)
        p._trucos_anfitrion = True
    else:
        p.cfg["permitir_trucos"] = False
    p.aguante, p.aliento = 23., 31.
    p.j.vida_prot["forma"] = 29.
    assert not S.fisico(p) and not p.truco(IDENT) and p.truco_guardado(IDENT)
    assert p.aguante == 23. and p.vp()["forma"] == 29. and p.aliento == 31.


@pytest.mark.parametrize("edad", [0, 10, 17])
def test_el_telefono_infantil_ofrece_el_truco_y_su_f1_sin_avanzar_edad(robot, edad):
    p = nueva(robot)
    p.cfg["permitir_trucos"] = True
    p.cfg["cuerpo_cambia"] = False
    C.cuerpo(p)["edad_dias"] = edad * C.ANIO
    p.tru()["avisado"] = True
    p.aguante = 4.
    p.vp()["forma"] = 15.
    antes = (p.dia, p.reloj, C.edad(p))
    robot.tecla(pygame.K_m)
    elegir(p.app, "Trucos")
    elegir(p.app, "Salud, cuerpo y habilidades")
    menu = p.app.pila[-1]
    menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto.startswith(T.POR_ID[IDENT]["nombre"]))
    robot.tecla(pygame.K_F1)
    assert T.POR_ID[IDENT]["ayuda"] in robot.dicho()
    elegir(p.app, T.POR_ID[IDENT]["nombre"])
    assert p.truco(IDENT) and p.aguante == p.vp()["forma"] == 100.
    assert (p.dia, p.reloj, C.edad(p)) == antes


def test_guardar_cargar_conserva_el_interruptor_y_solo_numeros_finitos(robot):
    p = _partida(robot, cuerpo_cambia=False)
    _poner(p, IDENT)
    guardado = copy.deepcopy(p.a_dict())
    json.dumps(guardado, allow_nan=False)
    p.app.empezar_partida(guardado)
    q = p.app.partida
    assert q is not p and q.truco(IDENT)
    assert q.aguante == q.vp()["forma"] == 100.
    q.truco_alternar(IDENT)
    q.vp()["forma"] = 37.
    guardado = copy.deepcopy(q.a_dict())
    json.dumps(guardado, allow_nan=False)
    q.app.empezar_partida(guardado)
    assert not q.app.partida.truco(IDENT)
    assert q.app.partida.vp()["forma"] == 37.


@pytest.mark.parametrize("modo", ["heredero", "hospital"])
def test_cambio_de_cuerpo_conserva_truco_solo_para_el_jugador_actual(robot, modo):
    p = preparar(robot)
    p.cfg["muerte_permanente"] = True
    p.cfg["muerte_permanente_relevo"] = "heredero"
    p.cfg["cuerpo_cambia"] = False
    _poner(p, IDENT)
    anterior = C.cuerpo(p)["id"]
    heredero = hijo(p, "Sucesora", 24) if modo == "heredero" else None
    p.j.salud = 0
    p.morir()
    robot.saltar_dialogos()
    q = robot.p
    assert q is p and C.cuerpo(q)["id"] != anterior
    assert q.truco(IDENT)
    if heredero:
        assert C.cuerpo(q)["id"] == heredero["id"] and C.edad(q) == 24
        assert q.j.herencia_personaje["modo"] == "heredero"
    else:
        assert C.edad(q) == 18
    robot.frames(4)
    assert q.vp()["forma"] == 100. and q.aguante == 100.
    assert q.j.salud == q.j.salud_max
    json.dumps(q.a_dict(), allow_nan=False)


def test_ngplus_manual_conserva_reservas_segun_truco_nativo(robot, monkeypatch, tmp_path):
    from juego import menus_partidas as MP
    p = preparar(robot)
    _poner(p, IDENT, "partida_nueva_con_estudios")
    monkeypatch.setattr(MP, "CARPETA", str(tmp_path / "partidas"))
    assert MP.escribir_ranura(p, "1")
    MP.partida_mas(p.app)
    p.app.pila[-1].i = 0
    robot.tecla(pygame.K_RETURN)
    q = robot.p
    assert q is not p and q.truco(IDENT)
    robot.frames(4)
    assert q.vp()["forma"] == 100. and q.aguante == 100.
    assert q.j.salud == q.j.salud_max
    json.dumps(q.a_dict(), allow_nan=False)


@pytest.mark.parametrize("edad", [5, 30])
@pytest.mark.parametrize("cuerpo", [False, True])
def test_ejercicio_real_suma_forma_sin_cambiar_experiencia_salud_ni_reloj(robot, edad, cuerpo):
    p = _partida(robot, cuerpo_cambia=cuerpo)
    C.cuerpo(p)["edad_dias"] = edad * C.ANIO
    p.vp()["forma"] = 35.
    antes = copy.deepcopy((p.j.hab, p.j.salud, p.j.salud_max, p.dia, p.reloj))
    assert "de 35 a 37" in p.vp_ganar_forma(2)
    assert p.vp()["forma"] == 37.
    assert (p.j.hab, p.j.salud, p.j.salud_max, p.dia, p.reloj) == antes
    p.vp()["forma"] = 99.
    assert "de 99 a 100" in p.vp_ganar_forma(2)
    assert p.vp()["forma"] == 100.
    for puntos in (0, -1, None, "mal", float("nan"), float("inf")):
        assert p.vp_ganar_forma(puntos) == ""
        assert p.vp()["forma"] == 100.


def test_catalogo_ingles_del_truco_tiene_nombre_y_limites_reales(monkeypatch):
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        i18n.cargar("en")
        assert i18n.tr("Fuerzas infinitas y forma física máxima") == "Unlimited stamina and peak fitness"
        texto = i18n.tr("Mantiene en cien el aliento al correr, las fuerzas para nadar y la forma física del jugador, con o sin equipo de buceo, a cualquier edad y aunque Un cuerpo que cambia esté apagado. La salud, el aire, la concentración y las habilidades aprendidas conservan sus propios trucos y reglas. Solo sin conexión.")
        assert "swimming strength/stamina" in texto and "Offline only" in texto and "learned skills" in texto
    finally:
        i18n.cargar(anterior)
