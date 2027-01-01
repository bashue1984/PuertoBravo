"""Fichas personales y de Frente Sonoro por daño. Ninguna página intermedia."""
import pygame

from juego import equipo_frente, maquinas_limpieza, menus_juego
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _partida


def _textos(p):
    return [o.texto for o in p.app.pila[-1].opciones]


def test_arsenal_completo_orden_y_todas_las_fichas(robot):
    p = _partida(robot)
    p.truco_hacer("todas_las_armas")
    robot.tecla(pygame.K_i)
    elegir(robot, "Armas")
    raiz = p.app.pila[-1]
    grupos = ["Hechizos", "Armas de Frente Sonoro", "Cuerpo a cuerpo", "A distancia", "Fuego y explosivos", "Productos de limpieza"]
    assert _textos(p)[:6] == grupos and all(o.ayuda for o in raiz.opciones[:6])
    reunidos = []
    for grupo in grupos[2:] + ["Vigilancia"]:
        elegir(robot, grupo)
        armas = [o for o in p.app.pila[-1].opciones if getattr(o, "arma_id", None)]
        datos = [p.armas_d[o.arma_id] for o in armas]
        assert datos and all(o.ayuda for o in armas)
        assert [a["dano"] for a in datos] == sorted(a["dano"] for a in datos)
        reunidos.extend(a["id"] for a in datos)
        robot.tecla(pygame.K_ESCAPE)
        assert p.app.pila[-1] is raiz
    assert sorted(reunidos) == sorted(k for k in p.j.armas if not p.armas_d[k].get("origen_fs"))
    elegir(robot, "Armas de Frente Sonoro")
    assert all(o.ayuda for o in p.app.pila[-1].opciones)
    vistos = []
    for grupo in ("Cuerpo a cuerpo", "Armas de fuego", "Explosivos"):
        elegir(robot, grupo)
        ops = p.app.pila[-1].opciones[:-1]
        assert ops and all(o.texto.startswith("FS · ") and o.ayuda for o in ops)
        ids = [o.arma_id for o in ops]
        assert ids == sorted(ids, key=lambda k: p.armas_d[k]["dano"])
        vistos.extend(ids)
        robot.tecla(pygame.K_ESCAPE)
    assert sorted(vistos) == sorted(a["id"] for a in equipo_frente.armas())
    elegir(robot, "Armas de fuego")
    elegir(robot, p.armas_d["fs_fusil"]["nombre"])
    assert p.j.arma == "fs_fusil" and p.app.pila[-1] is p


def test_pistola_y_granada_en_grupos_distintos_y_cancelacion(robot):
    p = _partida(robot)
    for k in ["pistola", "granada", "rifle", "subfusil"]:
        p.dar_arma(k, 10)
    menus_juego.menu_armas(p)
    elegir(robot, "A distancia")
    assert [o.arma_id for o in p.app.pila[-1].opciones[:-1]] == ["subfusil", "pistola", "rifle"]
    vieja = p.app.pila[-1].opciones[1].accion
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Fuego y explosivos")
    menu, arma = p.app.pila[-1], p.j.arma
    vieja()
    assert p.app.pila[-1] is menu and p.j.arma == arma
    elegir(robot, "Granada")
    assert p.j.arma == "granada" and p.app.pila[-1] is p, (robot.dicho(), [getattr(q, "titulo", "") for q in p.app.pila], [o.texto for o in menu.opciones])


def test_envases_y_maquinas_se_ordenan_juntos(robot):
    p = _partida(robot)
    p.j.redes.datos["productos"] = {"detergente": 3, "aerosol": 4}
    for a in maquinas_limpieza.portatiles(p):
        p.dar_arma(a["id"], 1)
    menus_juego.menu_armas(p)
    elegir(robot, "Productos de limpieza")
    ops = p.app.pila[-1].opciones[:-1]
    assert all(o.ayuda for o in ops)
    assert len(ops) == 2 + len(maquinas_limpieza.portatiles(p))
    danos = [o.dano_base for o in ops]
    assert danos == sorted(danos)
    elegir(robot, "Empuñar Detergente")
    assert p.j.arma == "envase_detergente" and p.app.pila[-1] is p
