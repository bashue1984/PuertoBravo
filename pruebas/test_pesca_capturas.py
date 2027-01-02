"""Qué has pescado: la especie, lo que pesa, los récords, la pizarra de la lonja y el libro de capturas."""
import json
import random

import pytest

from ayudas.menus import cambiar_opcion
from editor import esquema
from juego import config, mundo as M, opciones_dep, pesca_capturas as PC

LUBINA = {"nombre": "una lubina", "valor": 32, "peso": 12, "aguas": ["mar"], "kg_min": 0.4, "kg_max": 7, "cm_min": 28, "cm_max": 85}


def _saca(robot, pez=LUBINA, suerte=None, **cfg):
    """Saca ese pez de verdad (partida.tirar_pesca) y devuelve lo que se ha dicho."""
    p = robot.app.partida
    for k, v in cfg.items():
        p.cfg[k] = v
    p.datos["peces"] = [pez]
    p.cfg["limpieza_agua"] = False
    p.pesca = {"fase": "pica", "agua": "mar", "mapa": p.mundo.id, "muelle": False}
    antes = len(robot.app.voz.registro)
    if suerte is None:
        p.tirar_pesca()
    else:
        aleatorio = PC.random.uniform
        PC.random.uniform = lambda a, b: suerte
        try:
            p.tirar_pesca()
        finally:
            PC.random.uniform = aleatorio
    return " ".join(str(x) for x in robot.app.voz.registro[antes:])


@pytest.fixture
def p(robot):
    p = robot.nueva_partida()
    peces = p.datos["peces"]
    p.sis.pesca_mas.en_veda = lambda n: False
    yield p
    p.datos["peces"] = peces


def test_se_dice_la_especie_lo_que_pesa_y_lo_que_vale(robot, p):
    t = _saca(robot, suerte=1.0, pesca_detalle="normal")
    c = p.j.pescado[-1]
    assert "Una lubina" in t and PC.kilos(c["kg"]) in t and f"Vale {c['valor']}" in t
    assert "primero de su especie" in t or "No habías sacado" in t
    assert 0.4 <= c["kg"] <= 7 and 28 <= c["cm"] <= 85


def test_el_grande_pesa_mas_y_vale_mas(robot, p):
    _saca(robot, suerte=PC.AJ("suerte_min"))
    _saca(robot, suerte=PC.AJ("suerte_max"))
    chico, grande = p.j.pescado[-2:]
    assert chico["kg"] == pytest.approx(0.4) and grande["kg"] == pytest.approx(7) and grande["valor"] > chico["valor"] and grande["cm"] > chico["cm"]


def test_los_grados(robot, p):
    _saca(robot, suerte=0.85)
    corto = _saca(robot, suerte=0.9, pesca_detalle="corto")
    assert "Una lubina" in corto and "gramos" in corto
    assert "Vale" not in corto and "capturas" not in corto
    completo = _saca(robot, suerte=0.95, pesca_detalle="completo")
    assert "centímetros" in completo and "El anterior pesaba" in completo and "pescadería" in completo
    antes = _saca(robot, suerte=1.0, pesca_detalle="como_antes")
    assert "¡Has pescado una lubina! Llevas 4 capturas" in antes and "kilos" not in antes


def test_el_record_propio_y_la_pizarra(robot, p):
    _saca(robot, suerte=0.8, pesca_detalle="normal")
    dinero = p.j.dinero
    assert "récord" not in _saca(robot, suerte=0.8)               # igual de grande no es un récord
    t = _saca(robot, suerte=1.299)                               # el mayor que hay: bate el propio y el de la lonja
    quien, kg = p.sis.capturas.marca("una lubina")
    assert p.j.pescado[-1]["kg"] > kg and quien in t and p.j.dinero >= dinero + PC.AJ("premio_min")
    assert p.j.capturas.pizarra == ["una lubina"]
    dinero = p.j.dinero
    _saca(robot, suerte=1.3)
    assert p.j.dinero == dinero                                  # el premio, una vez por especie


def test_la_pizarra_cambia_entre_partidas_y_es_fija_en_la_tuya(p):
    c = p.sis.capturas
    p.datos["peces"] = [LUBINA]
    marcas = set()
    for semilla in range(12):
        p.j.semilla = semilla
        assert c.marca("una lubina") == c.marca("una lubina")
        marcas.add(c.marca("una lubina"))
    assert len(marcas) > 6


def test_la_veda_se_dice_con_la_captura(robot, p):
    p.sis.pesca_mas.en_veda = lambda n: True
    t = _saca(robot, suerte=1.0)
    assert p.j.pescado[-1]["veda"] and "veda" in t.lower() and "Una lubina" in t


def test_lo_que_no_dice_cuanto_pesa_no_rompe(robot, p):
    t = _saca(robot, {"nombre": "un pez raro", "valor": 10, "peso": 1}, pesca_detalle="normal")
    assert "Un pez raro" in t and "kilo" not in t and "kg" not in p.j.pescado[-1]
    assert "Un pez raro" in p.sis.capturas.ficha_txt("un pez raro")


def test_que_pican_tambien_se_dice(robot, p):
    x, y = p.pos()
    p.pesca = {"fase": "espera", "t": 0.01, "x": x, "y": y, "agua": "mar", "mapa": p.mundo.id, "muelle": False}
    n = len(robot.app.voz.registro)
    robot.frames(20)
    assert p.pesca is None or p.pesca["fase"] == "pica"
    assert any("Pican" in str(x) for x in robot.app.voz.registro[n:])


def test_el_libro_se_guarda_y_una_partida_antigua_carga_sin_el(robot, p):
    from juego import entidades
    _saca(robot, suerte=1.0)
    d = json.loads(json.dumps(p.j.a_dict()))
    j = entidades.Jugador()
    j.de_dict(d)
    assert j.capturas.especies == p.j.capturas.especies and j.capturas.especies
    d.pop("pz_especies")
    j = entidades.Jugador()
    j.de_dict(d)
    assert j.capturas.especies == {}


def test_el_menu_de_capturas_y_el_libro(robot, p):
    _saca(robot, suerte=1.0)
    m = p.sis.capturas.menu_capturas()
    assert "Una lubina" in m.opciones[0].texto
    m = p.sis.capturas.menu_libro()
    assert "récord de la lonja" in m.opciones[0].ayuda
    from juego.menus import Opcion
    assert p.sis.capturas.opciones_campo(Opcion)


def test_el_concurso_dice_la_especie(robot, p):
    t = p.sis.capturas.de_concurso(2.0, random.Random(1))
    assert "2 kilos" in t and "¡Un" in t and any(f["kg"] == 2.0 for f in p.j.capturas.especies.values())


def test_los_datos_la_opcion_y_el_editor(robot):
    d = M.cargar_datos(con_mods=False, traducir=False)
    assert set(d["pesca_capturas"][0]) == set(PC.AJ._n) | set(PC.AJ._l) | {"id"}
    for x in d["peces"]:
        if x["valor"] > 0 and "cofre" not in x["nombre"]:
            assert 0 < x["kg_min"] < x["kg_max"] and 0 < x["cm_min"] < x["cm_max"], x["nombre"]
    assert {"kg_min", "kg_max", "cm_min", "cm_max"} <= {c["k"] for c in esquema.ESQUEMAS["pez"]["campos"]}
    assert "pesca_detalle" in opciones_dep.FOTO and config.POR_DEFECTO["pesca_detalle"] == "normal"
    robot.nueva_partida()
    r = cambiar_opcion(robot, "pesca_detalle")
    assert r.seccion.startswith("El campo") and len(r.ayuda) > 200
