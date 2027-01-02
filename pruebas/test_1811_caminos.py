"""Aparcar con su maniobra, la ambulancia tras un salto de horas, lo que falta para subir de nivel y el motor propio que no
baja de volumen cuando habla la voz."""
import math
import types

import pygame
import pytest

from juego import calle, config, opciones_dep
from juego.entidades import Persona
from pruebas.ayudas import partida, texto
from pruebas.ayudas.menus import cambiar_opciones


def _al_volante(robot, metros=20.0, **opciones):
    """Un coche tuyo parado en mitad de la calle, a unos metros de la nave, y tú dentro. Sin tráfico ni gente."""
    p = partida(robot, **opciones)
    l = p.lug("nave")
    (ax, ay), _ = p.mundo.ancla(l.x, l.y)
    t, _, _ = p.mundo.via_cercana(ax, ay)
    x, y = (ax + metros, ay) if t == "H" else (ax, ay + metros)
    v = p.crear_vehiculo("sedan", x, y, 1 if t == "H" else 0, None)
    p.hacer_mio(v, callar=True)
    p._subir(v, False, callar=True)
    v.vel = 0.0
    p._poblar = lambda: None
    return p, v, l


def _aparcar(robot):
    robot.tecla(pygame.K_f, pygame.KMOD_LSHIFT)


# ====================================================================== aparcar
def test_la_opcion_de_aparcar_se_explica_y_viaja_con_la_partida(robot):
    partida(robot)
    c = cambiar_opciones(robot, ["aparcar_acera"])["aparcar_acera"]
    assert c.ayuda and c.antes == config.POR_DEFECTO["aparcar_acera"] == "maniobra" and c.despues in config.OPCIONES["aparcar_acera"]
    assert "aparcar_acera" in opciones_dep.FOTO


def test_aparcar_tarda_unos_segundos_y_luego_se_queda_en_la_acera(robot):
    p, v, l = _al_volante(robot)
    p.gps_a_lugar(l, callar=True)
    x, y, d = p.mundo.plaza_junto_a(l)
    _aparcar(robot)
    robot.frames(1)
    assert math.hypot(v.x - x, v.y - y) > 5 and "Maniobras para aparcar" in robot.dicho()       # no aparece allí de golpe
    saltos, seg = [], 0
    while p.sis.aparcado.maniobra and seg < 15:
        antes = (v.x, v.y)
        robot.frames(1)
        saltos.append(math.dist(antes, (v.x, v.y)))
        seg += 1 / 30
    assert 1.5 < seg < 12 and max(saltos) < 1.0
    assert math.hypot(v.x - x, v.y - y) < 1.0 and v.dir == d and f"Aparcas pegado a la acera de {l.nombre}" in robot.dicho()
    robot.frames(90)
    assert math.hypot(v.x - x, v.y - y) < 1.0                                                   # la conducción asistida no lo devuelve al carril
    robot.frames(40, mantener=(pygame.K_UP,))
    assert math.hypot(v.x - x, v.y - y) > 2.0                                                   # al acelerar, sale


def test_con_una_flecha_dejas_la_maniobra_y_si_hay_alguien_en_medio_espera(robot):
    p, v, l = _al_volante(robot)
    _aparcar(robot)
    robot.frames(10, mantener=(pygame.K_DOWN,))
    assert p.sis.aparcado.maniobra is None and "Dejas la maniobra" in robot.dicho()
    v.vel = 0.0
    _aparcar(robot)
    mn = p.sis.aparcado.maniobra
    px, py = mn["puntos"][0]
    largo = math.dist((px, py), (v.x, v.y))
    q = Persona("civil", v.x + (px - v.x) / largo * 3.0, v.y + (py - v.y) / largo * 3.0)
    q.activo = False
    p.personas.append(q)
    x0, y0 = v.x, v.y
    for _ in range(60):
        q.x, q.y = x0 + (px - x0) / largo * 3.0, y0 + (py - y0) / largo * 3.0
        robot.frames(1)
    assert p.sis.aparcado.maniobra is mn and math.dist((x0, y0), (v.x, v.y)) < 2.0 and not q.muerto


@pytest.mark.parametrize("caso", ["policia", "remolque"])
def test_con_la_policia_detras_o_con_remolque_no_se_aparca(robot, caso):
    p, v, l = _al_volante(robot)
    if caso == "policia":
        p.j.estrellas = 2
        p.j.puntos_busqueda = 6
    else:
        v.remolque = types.SimpleNamespace(remolcado_por=v)
    _aparcar(robot)
    assert p.sis.aparcado.maniobra is None and p.j.veh is v
    assert ("policía detrás" if caso == "policia" else "remolque") in robot.dicho()


def test_con_la_opcion_en_no_mayusculas_f_baja_del_vehiculo(robot):
    p, v, l = _al_volante(robot, aparcar_acera="no")
    _aparcar(robot)
    robot.frames(2)
    assert p.j.veh is None


def test_el_ultimo_destino_caduca_por_tiempo_y_al_alejarte(robot):
    p, v, l = _al_volante(robot)
    ap = p.sis.aparcado
    for olvidar in ("tiempo", "lejos"):
        p.gps_a_lugar(l, callar=True)
        robot.frames(1)
        p.gps = None
        robot.frames(1)
        assert ap._destino[1] == l.nombre
        if olvidar == "tiempo":
            p.t += 1000
        else:
            v.x += 300
        robot.frames(1)
        assert ap._destino is None, olvidar
        v.x -= 300 if olvidar == "lejos" else 0


# ====================================================================== la ambulancia
def test_tras_el_calabozo_no_llega_la_ambulancia_del_atracador(robot):
    p = partida(robot, ambulancias=True, calle_ausencia="no")
    x, y = p.pos()
    q = Persona("civil", x + 5, y)
    q.muerto = True
    p.personas.append(q)
    p.ambulancia = {"estado": "espera", "t": 5.0, "x": x + 5, "y": y, "limite": 150.0, "veh": None}
    p.pasar_horas(8)
    assert p.ambulancia is None and q not in p.personas                    # ya vino y se fue, aunque la calle no siga sin ti
    assert "ambulancia" not in robot.dicho().lower()
    p.ambulancia = {"estado": "espera", "t": 5.0, "x": x, "y": y, "limite": 150.0, "veh": None}
    p.pasar_horas(0.25)
    assert p.ambulancia is not None                                        # en un cuarto de hora, aún viene de camino
    assert calle.aj("ambulancia_prob")


# ====================================================================== los cursos
def test_el_curso_dice_cuanto_falta_para_subir(robot):
    p = partida(robot, dinero=5000)
    h = p.sis.habilidades
    p.j.hab["pesca"] = 60.0 * 81
    assert p.nivel("pesca") == 9 and h.falta("pesca") == 1140
    assert h.falta_txt("pesca", curso=True) == "Para el nivel 10 te faltan 1140 puntos de experiencia. Son unos 4 cursos más, o practicando."
    p.curso("pesca")
    assert p.nivel("pesca") == 9 and "te faltan 820 puntos" in robot.dicho() and "unos 3 cursos" in robot.dicho()
    p.cfg["ritmo_experiencia"] = "lento"
    assert "unos 5 cursos" in h.falta_txt("pesca", curso=True)             # cuenta con el ritmo de Opciones
    p.j.hab["pesca"] = 6000.0
    assert h.falta_txt("pesca") == "Tienes el nivel máximo."


def test_todos_los_cursos_de_la_academia_dicen_lo_que_falta(robot):
    from juego import menus_vida
    p = partida(robot)
    vistos = set()
    for l in [l for l in p.lugares.values() if l.tipo == "academia" and l.get("cursos")]:
        menus_vida.academia(p, l)
        ops = [texto(o) for o in robot.app.pila[-1].opciones if texto(o).startswith("Curso de ") and "nivel es" in texto(o)]
        assert len(ops) == len(l.get("cursos")) and all("Para el nivel" in t for t in ops)
        vistos |= set(l.get("cursos"))
        robot.app.cerrar(robot.app.pila[-1])
    assert vistos >= {"conduccion", "punteria", "resistencia", "pesca"}


# ====================================================================== el motor propio
def test_la_voz_y_las_senales_no_bajan_tu_motor_pero_si_el_trafico(robot):
    import time
    p, v, l = _al_volante(robot)
    mez = p.mez
    tuyo = mez.sonar("motor_camion", bucle=True)
    otro = mez.sonar("motor_camion", bucle=True, xy=(v.x + 5, v.y), ref=7, maxd=95)
    mez.duck, mez.aviso_hasta, mez.combate_hasta = 1.0, 0.0, 0.0
    antes, antes_otro = mez.mezcla_escena(tuyo)[0], mez.mezcla_escena(otro)[0]
    mez.duck, mez.aviso_hasta, mez.combate_hasta = 0.4, time.monotonic() + 5, time.monotonic() + 5
    assert mez.mezcla_escena(tuyo)[0] == pytest.approx(antes)
    assert mez.mezcla_escena(otro)[0] < antes_otro * 0.8


# ====================================================================== «Necesitan atención»
def test_necesitan_atencion_dice_el_precio_con_la_moneda_de_alli(robot, monkeypatch):
    from juego import desgaste, formato
    p = partida(robot)
    casa = p.lug("nave")
    p.j.propiedades.append(casa.id)
    p.j.desgaste.locales[casa.id] = "una gotera en el techo"
    monkeypatch.setitem(desgaste.AJ.n, "averia_local_precio", 1)
    m = p.sis.desgaste.menu_atencion()
    assert texto(m.opciones[0]).endswith("Arreglarlo, 1 euro")
    monkeypatch.setattr(formato, "euros", lambda n: "un doblón")
    m.refrescar(False)
    assert texto(m.opciones[0]).endswith("Arreglarlo, un doblón")
