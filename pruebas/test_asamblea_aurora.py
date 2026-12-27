"""Turnos de la colonia, pertenencias y progreso de la tripulación tras guardar."""
import json

import pygame
import pytest

from juego import alianza_alienigena as A, asamblea_aurora as AS, i18n, inventario
from pruebas.test_182_trucos import _partida, _elegir
from pruebas.test_alianza_alienigena import _a_pie


def _base(robot, **cfg):
    p = _partida(robot, trucos=False, **cfg)
    _a_pie(p)
    assert A.rescatar(p, "mirador_puerto")
    return p


def test_asamblea_sin_rescate_informa_y_no_regala_recursos(robot):
    p = _partida(robot)
    A.menu(p)
    _elegir(robot, "Asamblea de la Aurora")
    assert "una señal de auxilio" in p.app.pila[-1].opciones[0].texto
    assert AS.trabajar(p, "salud") and not AS.suministros(p) and not A.estado(p)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1].titulo == "Contacto alienígena"


def test_una_persona_rescatada_puede_llegar_al_nucleo_sin_violencia_ni_conversion(robot):
    p = _base(robot, pacifismo=True)
    A.menu(p)
    _elegir(robot, "Asamblea de la Aurora")
    hora = p.reloj
    for tarea in ("Clínica", "Taller", "Archivo", "Clínica", "Clínica"):
        _elegir(robot, tarea)
    assert (p.reloj - hora) % 1440 == pytest.approx(300)
    a = A.estado(p)
    assert a["confianza"] == 100 and list(a["miembros"]) == ["mirador_puerto"]
    d = a["asamblea"]
    assert d["jornadas"] == 5 and d["sector"] == "salud"
    assert d["bienes"] == {"salud": 5, "taller": 2, "archivo": 2}
    assert AS.prioridad(d) == "archivo"
    robot.tecla(pygame.K_ESCAPE)
    assert any(o.texto.startswith("Pedir el platillo") for o in p.app.pila[-1].opciones)
    assert not any("Lanza del Alba" in o.texto for o in p.app.pila[-1].opciones)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    assert A.estado(p)["asamblea"] == d and AS.suministros(p)
    assert len(A.estado(p)["miembros"]) == 1


def test_guardar_el_equipo_si_no_tiene_efecto_e_inventario_real(robot):
    p = _base(robot, estres="fuerte")
    for k in AS.SECTORES:
        assert AS.trabajar(p, k)
    d = A.estado(p)["asamblea"]
    bienes = d["bienes"]
    j = p.j
    j.salud = j.salud_max
    inventario.abrir(p)
    _elegir(robot, "Suministros de la Aurora")
    _elegir(robot, "Usar: Semilla")
    assert bienes["salud"] == 2
    j.salud -= 10
    _elegir(robot, "Usar: Semilla")
    assert j.salud == j.salud_max and bienes["salud"] == 1
    j.animo = 70
    p.mv()["estres"] = 40
    _elegir(robot, "Usar: Prisma")
    assert p.mv()["estres"] == 15 and j.animo == 80 and bienes["archivo"] == 1
    _elegir(robot, "Usar: Parche")
    assert bienes["taller"] == 2
    v = p.crear_vehiculo("sedan", *p.pos(), 0)
    j.veh = v
    v.salud = v.salud_max / 4
    v.ardiendo = 2
    _elegir(robot, "Usar: Parche")
    assert v.salud == v.salud_max / 4 and bienes["taller"] == 2
    v.ardiendo = -1
    _elegir(robot, "Usar: Parche")
    assert v.salud == pytest.approx(v.salud_max * .75) and bienes["taller"] == 1
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1].titulo == "Inventario"


def test_un_turno_no_atraviesa_una_partida_en_red_una_mision_ni_una_pantalla_cerrada(robot):
    p = _base(robot)
    A.menu(p)
    _elegir(robot, "Asamblea de la Aurora")
    m = p.app.pila[-1]
    hora = p.reloj
    op = m.opciones[1]
    p.mision = {"def": {}}
    op.accion()
    p.mision = None
    p.en_servidor = True
    assert not AS.suministros(p)
    op.accion()
    p.en_servidor = False
    robot.tecla(pygame.K_ESCAPE)
    op.accion()
    assert p.reloj == hora and "asamblea" not in A.estado(p) and A.estado(p)["confianza"] == 50


def test_la_cena_necesita_a_los_tres_barrios_y_no_se_repite_con_intro(robot):
    p = _base(robot)
    for k in ("salud", "taller", "taller"):
        AS.trabajar(p, k)
    assert not AS.cenar(p)
    AS.trabajar(p, "archivo")
    p.j.hambre = p.j.sed = 60
    A.menu(p)
    _elegir(robot, "Asamblea de la Aurora")
    _elegir(robot, "Cenar con los tres barrios")
    assert p.j.hambre == p.j.sed == 20 and "pan de luna" in robot.dicho()
    assert not AS.cenar(p)
    assert not any(o.texto.startswith("Cenar con") for o in p.app.pila[-1].opciones)


def test_los_dos_canales_se_abren_por_contacto_y_cuentan_turnos_reales(robot):
    p = _base(robot, emisoras_locales=True)
    AS.trabajar(p, "taller")
    A.menu(p)
    for nombre in ("Radio Aurora", "Televisión Aurora"):
        _elegir(robot, nombre)
        robot.tecla(pygame.K_LEFT)
        assert "taller" in robot.dicho() and "1" in robot.dicho()
        robot.tecla(pygame.K_ESCAPE)
        assert p.app.pila[-1].titulo == "Contacto alienígena"


def test_asamblea_en_ingles_con_ayuda_y_tienda_tras_recargar(robot, monkeypatch):
    p = _base(robot, emisoras_locales=True)
    _a_pie(p, "faro")
    assert A.rescatar(p, "faro")
    guardado = json.loads(json.dumps(p.a_dict()))
    anterior = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        p.app.empezar_partida(guardado)
        p = robot.p
        A.menu(p)
        lista = [o.texto for o in p.app.pila[-1].opciones]
        for inicio in ("Request the Centella", "Request the Horizonte", "Radio Aurora", "Aurora TV",
                       "Buy Dawn Lance", "Buy Nebula Repeater", "Aurora Assembly"):
            assert sum(t.startswith(inicio) for t in lista) == 1, lista
        _elegir(robot, "Aurora Assembly")
        robot.tecla(pygame.K_DOWN)
        robot.tecla(pygame.K_F1)
        assert "beds open like flowers" in robot.dicho()
        _elegir(robot, "Vela")
        assert "Light seed" in robot.dicho() and "110" in robot.dicho()
        robot.tecla(pygame.K_ESCAPE)
        robot.tecla(pygame.K_ESCAPE)
        inventario.abrir(p)
        _elegir(robot, "Aurora supplies")
        assert p.app.pila[-1].opciones[0].texto.startswith("Use Light seed")
    finally:
        i18n.cargar(anterior)
