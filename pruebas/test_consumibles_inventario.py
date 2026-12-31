"""Uso personal con existencias reales, tanto con el truco como sin él."""
import pytest

from juego import arte_musica, cerraduras, menus_adultos
from juego.entidades import Persona
from pruebas.ayudas import elegir
from pruebas.test_180_noches import _adultos
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_240_fallos_foro_1810 import _ante, _con, _texto
from pruebas.test_cerraduras_codigo import nueva, teclado
from pruebas.test_vinculos_encuentros import _club, _fila


def test_botiquin_para_el_herido_del_paso_de_peatones(robot):
    p = _partida(robot)
    opcion = {"pide": "botiquin", "prestigio": 4, "dice": "Llega la ambulancia."}
    p.j.objetos["botiquin"] = 1
    _poner(p, "consumibles_infinitos")
    antes = p.j.stats.get("buenas_acciones", 0)
    p.hon_buena_resolver({}, opcion)
    assert p.j.stats["buenas_acciones"] == antes + 1 and p.j.objetos["botiquin"] == 1
    p.truco_alternar("consumibles_infinitos")
    p.hon_buena_resolver({}, opcion)
    assert p.j.stats["buenas_acciones"] == antes + 2 and p.j.objetos["botiquin"] == 0
    _poner(p, "consumibles_infinitos")
    p.hon_buena_resolver({}, opcion)
    assert p.j.stats["buenas_acciones"] == antes + 2 and p.j.objetos["botiquin"] == 0


def test_ganzua_en_cerradura_y_teclado_con_una_sola_unidad(robot):
    p = nueva(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "consumibles_infinitos")
    p.j.objetos["ganzua"] = 0
    assert not cerraduras.gastar(p, True)
    p.j.objetos["ganzua"] = 1
    assert cerraduras.gastar(p, True)
    teclado(p)
    elegir(robot, "Usar una ganzúa")
    assert p.mundo.id == "datos_puerto" and p.j.objetos["ganzua"] == 1
    p.cfg["permitir_trucos"] = False
    assert cerraduras.gastar(p, True) and p.j.objetos["ganzua"] == 0


@pytest.mark.parametrize("activo,retirar", [(False, False), (True, False), (True, True)])
def test_ganzua_en_vehiculo_revalida_al_terminar(robot, activo, retirar):
    p = robot.nueva_partida()
    p.cfg["permitir_trucos"] = True
    if activo:
        _poner(p, "consumibles_infinitos")
    v = _ante(p, _con(p, "ambulancia", "hospital"))
    p.j.objetos["ganzua"] = 1
    p.entrar_salir()
    _texto(robot, "Robarlo").accion()
    assert p.forzando["ganzua"] and v.cerrado
    if retirar:
        p.j.objetos.pop("ganzua")
    p._forzar(2)
    assert p.forzando is None
    if retirar:
        assert v.cerrado and p.j.veh is None and "ganzua" not in p.j.objetos
    else:
        assert p.j.veh is v and p.j.objetos["ganzua"] == int(activo)


def test_botiquin_corta_sangrado_cura_una_herida_y_luego_al_aliado(robot):
    p = _partida(robot)
    _poner(p, "consumibles_infinitos")
    j = p.j
    j.objetos["botiquin"] = 1
    j.salud = 20
    h = p.sis.heridas
    h._al_tiempo(1, dt=.1)
    j.heridas.zonas.update(brazo=h._ahora(), pierna=h._ahora())
    j.heridas.sangra = 1
    p.usar_botiquin()
    h._al_tiempo(1, dt=.1)
    assert j.salud > 20 and j.heridas.sangra == 0 and list(j.heridas.zonas) == ["pierna"]
    assert j.objetos["botiquin"] == 1
    j.salud = j.salud_max
    aliado = Persona("aliado", *p.pos(), "Leo")
    aliado.salud = 10
    p.personas.append(aliado)
    p.usar_botiquin()
    assert aliado.salud > 10 and j.objetos["botiquin"] == 1
    j.salud = 20
    j.objetos.pop("botiquin")
    p.usar_botiquin()
    assert j.salud == 20 and "botiquin" not in j.objetos
    j.objetos["botiquin"] = 1
    p.cfg["permitir_trucos"] = False
    p.usar_botiquin()
    assert j.salud > 20 and j.objetos["botiquin"] == 0


@pytest.mark.parametrize("activo", [False, True])
def test_preservativos_comprados_y_uso_en_el_club(robot, monkeypatch, activo):
    p, _ = _club(robot)
    p.cfg["vida_realista"] = False
    p.cfg["permitir_trucos"] = True
    if activo:
        _poner(p, "consumibles_infinitos")
    j = p.j
    j.intimos.clear()
    assert not p._proteccion(False) and not j.intimos
    articulo = p.articulo_intimo("preservativos")
    dinero = j.dinero
    assert p.comprar_articulo(articulo)
    n = articulo.get("unidades", 1)
    assert j.intimos["preservativos"] == n and j.dinero == dinero - articulo["precio"]
    assert p._proteccion(False) and j.intimos["preservativos"] == n - int(not activo)
    j.intimos["preservativos"] = 1
    monkeypatch.setattr(menus_adultos.random, "random", lambda: .5)
    _fila(p.app.pila[-1], "Pagar por compañía").accion()
    assert j.stats["pagos"] == 1 and j.intimos["preservativos"] == int(activo)


def test_uso_personal_de_sustancias_sin_crear_existencias(robot):
    with _adultos(robot, permitir_trucos=True) as p:
        _poner(p, "consumibles_infinitos")
        j = p.j
        antes = j.stats.get("consumos", 0)
        j.sustancias["alcohol"] = 0
        p.consumir("alcohol")
        assert j.stats.get("consumos", 0) == antes and not j.sustancias["alcohol"]
        j.sustancias["alcohol"] = 1
        p.consumir("alcohol")
        assert j.stats["consumos"] == antes + 1 and j.sustancias["alcohol"] == 1
        p.cfg["permitir_trucos"] = False
        p.consumir("alcohol")
        assert j.stats["consumos"] == antes + 2 and j.sustancias["alcohol"] == 0


def test_pilas_compartidas_y_municion_especial(robot):
    p = _partida(robot)
    _poner(p, "consumibles_infinitos")
    existencias = p.j.objetos
    arte_musica._estado(p)["fuente"] = "pilas"
    existencias.update(pilas=1, mun_expansiva=1)
    m = {"municion": "expansiva"}
    for _ in range(2):
        assert p.sis.criptas.gastar("pilas") and arte_musica._alimentar(p) == "pilas"
        p.sis.heridas.al_disparar(m, p.armas_d["pistola"])
        assert existencias["pilas"] == existencias["mun_expansiva"] == 1
    existencias.pop("pilas")
    existencias.pop("mun_expansiva")
    assert not p.sis.criptas.gastar("pilas") and arte_musica._alimentar(p) is None
    p.sis.heridas.al_disparar(m, p.armas_d["pistola"])
    assert m["municion"] == "normal" and "mun_expansiva" not in existencias
