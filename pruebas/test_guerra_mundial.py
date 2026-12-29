"""Represalias en solitario sin fabricar territorios, bajas ni refuerzos infinitos."""
import copy

import pytest

from juego.entidades import Persona
from juego import recoleccion_cuerpos as R
from juego import gente, guerra, menus_juego, trucos_conflictos
from pruebas.test_182_trucos import _partida, _enemigo, _poner


def _inicio(robot, activa=True):
    p = _partida(robot, trucos=False, guerra_calle=False, guerra_mundial=activa,
                 vida_realista=False, mundo_se_abre=False, sin_policia=True)
    banda = gente.nombres_bandas()[0]
    x, y = p.pos()
    q = _enemigo(p, x + 2, y, salud=500., tipo="banda")
    q.banda = banda
    return p, q, p.sis.guerra_mundial


def _provocar(p, q):
    for _ in range(int(guerra.aj("bajas_para_empezar"))):
        p.danar_persona(q, 5)
    p.actualizar_personas(.05)


def test_represalias_hasta_agotar_la_reserva_con_ataques_reales_sin_trucos(robot):
    p, q, gm = _inicio(robot)
    territorios = list(p.j.territorios)
    _provocar(p, q)
    assert q.banda in gm.frentes
    total = 0
    for i in range(int(guerra.aj("oleadas"))):
        ola = gm.perseguidores()
        assert len(ola) == int(guerra.aj("oleada_base")) + i
        for r in ola:
            assert r.hostil and r.activo and r.banda == q.banda and r.tag == "guerra_mundial"
            assert p.personas.count(r) == 1 and trucos_conflictos.objetivo(p, r) is None
            p.danar_persona(r, 2000)
            assert r.muerto
            total += 1
        p.actualizar_personas(.05)
    assert total == 12
    assert not gm.frentes and not gm.perseguidores() and p.guerra is None
    assert p.j.territorios == territorios
    for _ in range(5):
        p.actualizar_personas(.1)
    assert not gm.perseguidores()


@pytest.mark.parametrize("modo", ["apagada", "pacifismo", "propia", "red", "ajeno", "caducado", "sin_dano"])
def test_no_atribuye_dano_ajeno_ni_acumula_golpes_invalidos(robot, monkeypatch, modo):
    p, q, gm = _inicio(robot, activa=modo != "apagada")
    if modo == "pacifismo":
        p.cfg["pacifismo"] = True
    elif modo == "propia":
        p.j.banda_nombre = q.banda
    elif modo == "red":
        monkeypatch.setattr(p.app, "enlace", object())
    if modo == "ajeno":
        for _ in range(3):
            p.herir_por_otro(q, 2., _enemigo(p, *p.pos()))
    elif modo == "sin_dano":
        for _ in range(3):
            p.danar_persona(q, 0.)
    else:
        for _ in range(3):
            gm.golpe(q)
            if modo == "caducado":
                p.t += guerra.aj("ventana_bajas") + 1
    assert not gm.perseguidores() and not gm.frentes


def test_persiste_entre_mapas_y_al_cargar_sin_resucitar_a_los_que_cayeron(robot):
    p, q, gm = _inicio(robot)
    _provocar(p, q)
    banda = q.banda
    a, b, c = gm.perseguidores()
    p.herir_por_otro(a, a.salud, q)
    assert a.muerto
    b.salud = 23.
    b.dinero = 17
    entrada = p.lug(p.lugares["salida_este"].get("a_lugar"))
    p.cambiar_mapa(entrada.mapa, entrada.x, entrada.y)
    gm.paso(.05)
    assert gm.perseguidores() == [b, c]
    for r in (b, c):
        assert r.mapa == p.mundo.id and r.dist(*p.pos()) < 40 and p.personas.count(r) == 1
    assert b.salud == 23. and b.dinero == 17
    assert menus_juego.escribir_ranura(p, "8")
    datos = menus_juego.leer_ranura("8")
    assert datos["guerra_mundial"][banda]["tandas"] == [4, 5]
    robot.app.empezar_partida(datos)
    p = robot.p
    gm = p.sis.guerra_mundial
    gm.paso(.05)
    otros = gm.perseguidores()
    assert len(otros) == 2 and otros[0].salud == 23. and otros[0].dinero == 17
    assert all(p.personas.count(r) == 1 for r in otros)
    assert gm.frentes[banda]["tandas"] == [4, 5]
    datos_malos = copy.deepcopy(datos["guerra_mundial"])
    datos_malos[banda]["tandas"] = [-2]
    gm.cargar(datos_malos)
    assert not gm.perseguidores()


def test_siguen_al_jugador_sin_duplicarse_y_paran_al_desactivar(robot):
    p, q, gm = _inicio(robot)
    _provocar(p, q)
    iniciales = gm.perseguidores()
    p.teletransportar(p.lugares["salida_este"].x, p.lugares["salida_este"].y)
    gm.paso(2.)
    assert gm.perseguidores() == iniciales
    assert all(r.dist(*p.pos()) < 40 and p.personas.count(r) == 1 for r in iniciales)
    p.cfg["guerra_mundial"] = False
    gm.paso(.1)
    assert all(r not in p.personas for r in iniciales) and not gm.frentes


def test_muerte_real_termina_la_persecucion_pero_no_la_inmunidad(robot):
    p, q, gm = _inicio(robot)
    _provocar(p, q)
    p.cfg["permitir_trucos"] = True
    _poner(p, "inmortal")
    p.morir()
    assert gm.perseguidores()
    p.cfg["permitir_trucos"] = False
    p.j.salud = 0
    p.morir()
    assert not gm.frentes and not gm.golpes


def test_recolectar_tras_una_pelea_ajena_adelanta_refuerzos_pero_no_duplica_la_guerra(robot):
    p, q, gm = _inicio(robot)
    rival = _enemigo(p, *p.pos())
    p.herir_por_otro(q, q.salud, rival)
    assert not gm.frentes and not q._causa_baja_jugador
    bajas, antes = p.j.stats["enemigos"], p.rep_banda(q.banda)
    assert R.recoger(p, q)
    assert p.rep_banda(q.banda) < antes and p.j.stats["enemigos"] == bajas
    ola = gm.perseguidores()
    assert len(ola) == 4 and gm.frentes[q.banda]["tandas"] == [4, 4]
    gm.paso(.05)
    _activar_recogida(p)
    for r in ola:
        p.herir_por_otro(r, r.salud, rival)
    assert R.recoger(p, ola[0]) and not R.recoger(p, ola[0])
    assert gm.frentes[q.banda]["tandas"] == [5, 3]
    siguiente = gm.perseguidores()
    assert len(siguiente) == 5
    for r in siguiente:
        r.muerto = True
    for r in gm.perseguidores():
        r.muerto = True
    assert not gm.perseguidores() and not gm.frentes
    assert R.recoger(p, ola[1])
    assert not gm.frentes and not q._causa_baja_jugador


def _activar_recogida(p):
    p.cfg["permitir_trucos"] = True
    _poner(p, "recoger_todo")


def test_testigo_ve_el_delito_no_cambia_la_autoria_y_el_solo_hecho_de_mirar_no_cuenta(robot):
    p, q, gm = _inicio(robot, activa=False)
    p.cfg["sin_policia"] = False
    x, y = p.pos()
    agente = Persona("policia", x, y + 2, "Agente")
    civil = Persona("civil", x, y + 1, "Vecina")
    civil.estado = "pasea"
    p.personas.extend((agente, civil))
    p.herir_por_otro(q, q.salud, agente)
    antes = p.j.puntos_busqueda
    R.menu(p)
    assert p.j.puntos_busqueda == antes
    assert R.recoger(p, q)
    assert p.j.puntos_busqueda > antes and "recolección" in p._motivo_busqueda
    assert civil.estado == "huye" and not q._causa_baja_jugador
    assert not gm.frentes
    puntos = p.j.puntos_busqueda
    assert not R.recoger(p, q) and p.j.puntos_busqueda == puntos
