"""Cénit entrega la carga solo una vez y conserva el encargo y los oficios entre viajes."""
import ast
import json
from pathlib import Path

import pygame

from juego import alianza_alienigena as AA, oficios_cenit as O, recursos_infinitos as RI
from pruebas.test_cenit import _abrir, _entrar, _saldos, _viajar
from pruebas.test_comunidades import elegir, fila
from pruebas.test_idiomas_familia_diario import _fragmento, _huecos
from pruebas.test_orbita import telefono


def _tablon(robot, s):
    robot.tecla(pygame.K_o)
    m = s.app.pila[-1]
    assert m is not s and m.titulo == "Oficios de Cénit"
    return m


def _hacer(robot, s, texto):
    _tablon(robot, s)
    elegir(robot, texto)
    assert s.app.pila[-1] is s


def _ir(robot, s, barrio, n):
    if s.clave != barrio:
        _viajar(robot, s, barrio)
    for k in s.camino(n):
        robot.tecla(k)
    assert s.pos == s.puntos[n]


def _silbato(robot, s):
    _hacer(robot, s, "Aceptar. Dos notas")
    assert s.destino == 1
    _ir(robot, s, "muelle", 1)
    _hacer(robot, s, "Recoger el silbato")
    assert s.destino == 2
    _ir(robot, s, "muelle", 2)
    _hacer(robot, s, "Limpiar la sal")
    assert s.destino == 4


def test_tres_encargos_y_dos_rescates_reales_con_recompensas_alternativas(robot):
    p, s = _abrir(robot)
    saldo = _saldos(p)
    _silbato(robot, s)
    _viajar(robot, s, "jardin")
    _hacer(robot, s, "Marcar la ruta")
    assert s.destino == 3
    _ir(robot, s, "jardin", 3)
    assert _saldos(p) == saldo
    _hacer(robot, s, "Entregar a Iralú. Piezas")
    _hacer(robot, s, "Aceptar. Una noche")
    _ir(robot, s, "jardin", 1)
    _hacer(robot, s, "Cortar la fibra")
    _ir(robot, s, "observatorio", 2)
    _hacer(robot, s, "Tejer el filtro")
    _ir(robot, s, "observatorio", 3)
    _hacer(robot, s, "Entregar a Samirén. Agua")
    _hacer(robot, s, "Aceptar. La hora")
    _ir(robot, s, "observatorio", 1)
    _hacer(robot, s, "Recoger los cálculos")
    _ir(robot, s, "jardin", 2)
    _hacer(robot, s, "Grabar las horas")
    _ir(robot, s, "muelle", 3)
    _hacer(robot, s, "Entregar a Narel. Materiales")
    assert s.d["oficios"]["hechos"] == list(O.RUTAS) and not s.d["obras"]
    assert _saldos(p) == (saldo[0], saldo[1] + 3, saldo[2] + 2, saldo[3] + 1)
    for i, (inicio, taller, fin) in enumerate((O.RUTAS, ("jardin", "observatorio", "muelle"))):
        _hacer(robot, s, "Aceptar. Las cajas")
        _ir(robot, s, inicio, 1)
        _hacer(robot, s, "Recuperar el registrador")
        _ir(robot, s, taller, 2)
        m = _tablon(robot, s)
        elegir(robot, "Responder con este número de golpes, 1")
        assert s.app.pila[-1] is m and s.d["oficios"]["paso"] == 1
        robot.tecla(pygame.K_F1)
        assert "Los golpes alternan" in robot.dicho()
        elegir(robot, "Responder con este número de golpes, " + str(i + 2))
        _ir(robot, s, fin, 3)
        _hacer(robot, s, "Entregar a " + s.mapas[fin]["tripulante"] + ". Piezas")
        assert s.d["oficios"]["rescates"] == i + 1
        assert RI.disponible(p, "piezas") == saldo[3] + 1 + 2 * (i + 1)


def test_los_pagos_se_revalidan_al_guardar_salir_y_cambiar_de_lugar(robot):
    p, s = _abrir(robot)
    _silbato(robot, s)
    robot.tecla(pygame.K_ESCAPE)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    p = robot.p
    p.app.pila[:] = [p]
    telefono(robot)
    s = _entrar(robot)
    assert s.d["oficios"]["paso"] == 2
    antes = _saldos(p)
    m = _tablon(robot, s)
    assert not any(o.texto.startswith("Entregar a") for o in m.opciones)
    robot.tecla(pygame.K_ESCAPE)
    _ir(robot, s, "jardin", 3)
    _tablon(robot, s)
    cobrar = fila(p, "Entregar a Iralú. Materiales").accion
    s.pos = s.puntos[0]
    cobrar()
    s.pos = s.puntos[3]
    a = AA.estado(p)["aurora"]
    a["repatriacion"] = False
    cobrar()
    a["repatriacion"] = True
    robot.tecla(pygame.K_ESCAPE)
    cobrar()
    assert _saldos(p) == antes and s.d["oficios"]["paso"] == 2
    _tablon(robot, s)
    otro = fila(p, "Entregar a Iralú. Agua").accion
    elegir(robot, "Entregar a Iralú. Materiales")
    cobrar()
    otro()
    assert _saldos(p) == (antes[0], antes[1], antes[2] + 2, antes[3])
    assert not any("Dos notas" in o.texto for o in _tablon(robot, s).opciones)


def test_cancelar_y_reintentar_no_fabrica_bienes_ni_pierde_un_envio_si_falla_el_pago(robot, monkeypatch):
    p, s = _abrir(robot)
    saldo = _saldos(p)
    _hacer(robot, s, "Aceptar. Dos notas")
    _ir(robot, s, "muelle", 1)
    _hacer(robot, s, "Recoger el silbato")
    _hacer(robot, s, "Devolver el envío")
    assert not s.d["oficios"]["activo"] and not s.d["oficios"]["hechos"]
    _silbato(robot, s)
    _ir(robot, s, "jardin", 3)
    m = _tablon(robot, s)
    with monkeypatch.context() as cambios:
        cambios.setattr(RI, "abastecer", lambda *args, **kw: False)
        elegir(robot, "Entregar a Iralú. Agua")
    assert p.app.pila[-1] is m and s.d["oficios"]["paso"] == 2 and _saldos(p) == saldo
    elegir(robot, "Entregar a Iralú. Agua")
    assert _saldos(p) == (saldo[0], saldo[1] + 3, saldo[2], saldo[3])


def test_no_hay_pago_al_abrir_datos_invalidos_o_sin_licencia(robot):
    p, s = _abrir(robot)
    saldo = _saldos(p)
    for clave, paso in (("muelle", 3), ("rescate", 2), ("", 2), ("inexistente", 2)):
        s.d["oficios"] = dict(v=1, hechos=[], activo=clave, paso=paso, rescates=0)
        robot.tecla(pygame.K_o)
        assert p.app.pila[-1] is s and _saldos(p) == saldo


def test_el_vale_sustituye_el_pago_y_se_canjea_una_vez_en_otro_cafe(robot):
    p, s = _abrir(robot)
    saldo = _saldos(p)
    _silbato(robot, s)
    _ir(robot, s, "jardin", 3)
    _hacer(robot, s, "Entregar a Iralú. Vale de trueque")
    assert _saldos(p) == saldo and s.d["oficios"]["vale"] == "jardin"
    m = _tablon(robot, s)
    assert not any(o.texto.startswith("Canjear") for o in m.opciones)
    elegir(robot, "Marcar el enlace")
    assert s.destino == 4
    _viajar(robot, s, "muelle")
    _hacer(robot, s, "Marcar el café")
    assert s.destino == 3
    _ir(robot, s, "muelle", 3)
    _tablon(robot, s)
    anterior = fila(p, "Canjear el vale").accion
    elegir(robot, "Canjear el vale")
    anterior()
    assert _saldos(p) == (saldo[0], saldo[1], saldo[2] + 1, saldo[3] + 2)
    assert not s.d["oficios"]["vale"] and s.d["oficios"]["hechos"] == ["muelle"]


def test_todos_los_textos_tienen_traduccion_inglesa():
    codigo = ast.parse(Path(O.__file__).read_text(encoding="utf-8"))
    originales = {n.args[0].value for n in ast.walk(codigo) if isinstance(n, ast.Call)
                  and isinstance(n.func, ast.Name) and n.func.id == "tr"}
    ingles = _fragmento("en", "oficios_cenit")
    assert ingles.keys() == originales and ingles["Oficios de Cénit"] == "Jobs in Zenith"
    assert all(t.strip() and _huecos(k) == _huecos(t) for k, t in ingles.items())
