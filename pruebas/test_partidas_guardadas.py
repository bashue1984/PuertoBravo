"""Guardar y cargar una partida entera, y cargar partidas guardadas por versiones antiguas del juego (issue 125, C7).

Las partidas antiguas de pruebas/partidas_antiguas son archivos de verdad, escritos por el juego de cada versión:
- partida_1_6.json: formato 2, de la 1.6 (antes de la 1.6.2, que trajo el formato 3).
- partida_1_7.json: formato 3, de la 1.7.1.
- partida_1_8_2.json: formato 3, de la 1.8.2, escrita por su escribir_ranura (el código de esa versión sacado del
  repositorio, jugando un rato con la protagonista de serie: 1234 euros, 500 en el banco y la misión m01 hecha).
No llevan datos de nadie: la protagonista de serie y lo que se juega en un minuto. No se cambian: si una versión nueva
ya no las carga igual, el fallo es del juego, no del archivo.
"""
import json
import math
import os

import pygame
import pytest

from juego import menus_partidas as MP
from juego.partida import FORMATO, migrar

CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "partidas_antiguas")
# Lo que escribe escribir_ranura alrededor de la partida, o cambia con la hora del guardado: no es la partida.
DEL_GUARDADO = {"momento", "fecha", "resumen", "id_partida", "opciones_juego", "ranura", "lugar"}


def _antigua(nombre):
    with open(os.path.join(CARPETA, nombre), encoding="utf-8") as f:
        return json.load(f)


def _a_la_ranura(d, ranura="1"):
    """Pone una partida en una ranura como estaría en disco, para cargarla por el camino del menú Cargar partida."""
    ruta = MP._archivo(ranura)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)


def _sin_guardado(d):
    return {k: v for k, v in d.items() if k not in DEL_GUARDADO}


def _diferencias(a, b, ruta=""):
    """Las rutas de las claves que no son iguales en los dos diccionarios (los números, con un margen de redondeo)."""
    if isinstance(a, dict) and isinstance(b, dict):
        return [x for k in sorted(set(a) | set(b), key=str) for x in _diferencias(a.get(k, "<falta>"), b.get(k, "<falta>"), f"{ruta}.{k}")]
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)) and len(a) == len(b):
        return [x for i, (u, v) in enumerate(zip(a, b)) for x in _diferencias(u, v, f"{ruta}[{i}]")]
    if isinstance(a, float) and isinstance(b, (int, float)) and not isinstance(b, bool):
        return [] if math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-6) else [ruta]
    return [] if a == b else [ruta]


# ------------------------------------------------------------------ ida y vuelta de una partida jugada
def test_una_partida_jugada_se_guarda_en_disco_y_se_carga_igual(robot):
    app = robot.app
    p = robot.nueva_partida()
    p.cfg["sucesos"] = False
    # jugar un rato: andar, que pase el tiempo, ganar y gastar, cambiar cosas de varias mecánicas
    robot.frames(45, mantener=(pygame.K_UP,))
    p.pasar_horas(7)
    p.j.dinero += 3210
    p.j.banco = 777
    p.j.objetos["botiquin"] = p.j.objetos.get("botiquin", 0) + 2
    p.j.stats["enemigos"] = p.j.stats.get("enemigos", 0) + 4
    p.j.hambre, p.j.sed = 31.5, 12.25
    p.completadas.append("m01")
    p.decisiones["prueba"] = "a"
    p.j.loteria.bote = 45678
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x + 3, y, 0, None)
    p._subir(v, False, callar=True)                                      # se guarda montado: el coche va con la partida
    robot.frames(30)
    antes = p.a_dict()
    assert antes["veh"]["modelo"] == "sedan" and antes["jugador"]["banda_paga"] == "normal"
    assert MP.escribir_ranura(p, "1")
    en_disco = MP.leer_ranura("1")
    assert en_disco["version"] == FORMATO and en_disco["id_partida"] and en_disco["ranura"] == "1"
    assert not _diferencias(_sin_guardado(antes), _sin_guardado(en_disco))
    # cargarla por el camino del menú, en una partida nueva
    assert MP.cargar(app, "1")
    q = app.partida
    assert q is not p and q.ranura == "1"
    despues = q.a_dict()
    distinto = _diferencias(_sin_guardado(en_disco), _sin_guardado(despues))
    assert not distinto, f"Al cargar ha cambiado: {distinto[:20]}"
    assert (q.j.dinero, q.j.banco, q.dia, q.mundo.id) == (p.j.dinero, 777, p.dia, p.mundo.id)
    assert q.j.loteria.bote == 45678 and "m01" in q.completadas and q.decisiones["prueba"] == "a"
    # y guardada otra vez desde la cargada, sale lo mismo
    assert MP.escribir_ranura(q, "1")
    assert not _diferencias(_sin_guardado(en_disco), _sin_guardado(MP.leer_ranura("1")))


# ------------------------------------------------------------------ partidas de versiones antiguas
@pytest.mark.parametrize("nombre, formato, dinero, banco, completadas", [
    ("partida_1_6.json", 2, 50, 0, []),
    ("partida_1_7.json", 3, 2420, 0, []),
    ("partida_1_8_2.json", 3, 1234, 500, ["m01"]),
])
def test_una_partida_antigua_se_carga_y_conserva_lo_suyo(robot, nombre, formato, dinero, banco, completadas):
    app = robot.app
    vieja = _antigua(nombre)
    assert vieja["version"] == formato
    _a_la_ranura(vieja)
    assert MP.cargar(app, "1"), robot.dicho()
    q = app.partida
    assert q is not None and app.pila[-1] is q or any(x is q for x in app.pila)
    jv = vieja["jugador"]
    assert (q.j.dinero, q.j.banco, q.dia, q.mundo.id) == (dinero, banco, vieja["dia"], jv["mapa"])
    assert list(q.completadas) == completadas
    assert math.hypot(q.j.x - jv["x"], q.j.y - jv["y"]) < 1.0                # donde la dejaste
    assert q.j.salud == jv["salud"] and q.j.arma == jv["arma"]
    assert {k: v for k, v in q.j.stats.items() if k in jv["stats"]} == jv["stats"]
    assert q.j.propiedades == jv["propiedades"]
    # lo que trae la conversión de formato, puesto
    d = q.a_dict()
    assert d["version"] == FORMATO and isinstance(d["fallos"], dict) and isinstance(d["decisiones"], dict)
    # y ya cargada, guardar y volver a cargar no cambia nada más
    assert MP.escribir_ranura(q, "1")
    en_disco = MP.leer_ranura("1")
    assert MP.cargar(app, "1")
    distinto = _diferencias(_sin_guardado(en_disco), _sin_guardado(app.partida.a_dict()))
    assert not distinto, f"{nombre}: al volver a cargar ha cambiado {distinto[:20]}"


def test_la_conversion_de_formato_no_toca_el_archivo_leido():
    vieja = _antigua("partida_1_6.json")
    copia = json.loads(json.dumps(vieja))
    nueva = migrar(vieja)
    assert vieja == copia and nueva["version"] == FORMATO and nueva["fallos"] == {} and nueva["jugador"]["rep_bandas"] == {}
