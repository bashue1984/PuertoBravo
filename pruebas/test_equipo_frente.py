"""Integración de las fichas de ambos motores con el inventario real."""
import json
import pygame
from juego import equipo_frente as E, menus_juego, menus_lugar, menus_trucos, trucos
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_cheats_inventario import _elegir


def test_catalogo_completo_y_compatible(robot):
    p = _partida(robot, sin_policia=True)
    assert len([a for a in p.armas_d.values() if a.get("origen_fs")]) == 278
    assert len([a for a in p.modelos.values() if a.get("origen_fs")]) == 174
    trucos._a_todas_las_armas(p, {})
    for a in E.armas():
        assert a["id"] in p.j.armas
        p.elegir_arma(a["id"])
        assert p.arma()["id"] == a["id"]
    for k, f in E.FS.VEHICULOS.items():
        if f[1] == "fijo":
            E.estado(p)["puesto"] = k
            assert E.puesto(p) == k
            if f[-1]:
                assert E.perfil(p)
        elif f[1] in ("tierra", "aire"):
            assert E.entregar(p, k)
    for k in ("botiquin", "reparacion", "abastecimiento", "prismaticos", "detector", "bengala"):
        assert E.usar(p, k)


def test_equipo_seleccion_y_salida(robot):
    p = _partida(robot, sin_policia=True)
    menus_trucos.menu_principal(p)
    _elegir(robot, "Equipo de Frente Sonoro")
    _elegir(robot, "Clases de soldado")
    _elegir(robot, "Ingeniero")
    assert "fs_fusil" in p.j.armas and E.disponible(p, "reparacion")
    for _ in range(3):
        robot.tecla(pygame.K_ESCAPE)
    anterior = len(p.app.pila)
    menus_juego.menu_armas(p)
    _elegir(robot, "Equipo de Frente Sonoro")
    _elegir(robot, "Armas de fuego")
    _elegir(robot, "Fusil de cerrojo")
    assert p.j.arma == "fs_fusil"
    assert len(p.app.pila) == anterior


def test_entrega_tanque_trae_canon_y_se_conserva(robot):
    p = _partida(robot)
    anterior = p.j.arma
    tanque = E.entregar(p, "tanque")
    assert tanque and p.j.arma == anterior
    assert "fs_canon_tanque" in p.j.armas and "fs_ametralladora_vehiculo" in p.j.armas
    p.j.veh = tanque
    p.elegir_arma("fs_canon_tanque")
    p.atacar()
    assert p.explosiones[-1]["arma"] == "fs_canon_tanque"
    E.todos(p)
    E.estado(p)["puesto"] = "portaaviones"
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = robot.app.partida
    assert "fs_canon_tanque" in q.j.armas
    assert E.puesto(q) == "portaaviones"
    assert q.j.veh and q.j.veh.modelo["id"] == "fs_tanque"


def test_disparos_con_y_sin_proyectil(robot):
    p = _partida(robot, sin_policia=True)
    _poner(p, "minas", "armas_incendio")
    trucos._a_todas_las_armas(p, {})
    for a in E.armas():
        p.j.t_ataque = 0
        p.elegir_arma(a["id"])
        p.atacar()
        assert p.j.t_ataque > 0, a["id"]


def test_cargas_submarinas_son_eficaces_contra_barcos(robot):
    p = _partida(robot)
    x, y = p.pos()
    blanco = p.crear_vehiculo("fs_barca", x + 38, y, 0, None)
    a = p.armas_d["fs_carga_profundidad"]
    assert a["dano"] == 0 < a["contra_fs"]
    p._estallar(dict(arma=a["id"], x=blanco.x, y=blanco.y, radio=a["radio"], dano=0, tr_alcance=False))
    assert blanco.salud < blanco.salud_max or blanco.muerto or blanco.ardiendo >= 0


def test_buques_en_mar_y_fuera_de_red(robot):
    p = _partida(robot)
    assert E.entregar(p, "submarino") is None
    x, y = p.mapas["mar"].punto_libre(800, 1200)
    p.cambiar_mapa("mar", x, y, 0)
    p.transicion = None
    for k, f in E.FS.VEHICULOS.items():
        if f[1] == "agua":
            v = E.entregar(p, k)
            assert v.modelo["barco"] and bool(v.modelo.get("submarino")) == (f[2] == "submarino")
    assert E.entregar(p, "tanque") is None
    p.en_servidor = True
    assert E.entregar(p, "submarino") is None
    assert not E.puesto(p)


def test_armeria_sin_trucos(robot):
    p = _partida(robot, trucos=False)
    local = next(l for l in p.lugares.values() if l.tipo == "armeria" and l.mapa == p.mundo.id)
    p.j.dinero = 1000000
    menus_lugar._armeria(p, local)
    _elegir(robot, "Equipo de Frente Sonoro")
    _elegir(robot, "Cuerpo a cuerpo")
    _elegir(robot, "Cuchillo de combate")
    assert p.j.dinero < 1000000 and "fs_cuchillo" in p.j.armas
    saldo = p.j.dinero
    _elegir(robot, "Cuchillo de combate")
    assert p.j.dinero == saldo
