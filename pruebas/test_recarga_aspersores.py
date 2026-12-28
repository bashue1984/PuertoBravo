"""Usos del baño y productos caducados. Cada operación gasta el recurso real una sola vez."""
import pygame
import pytest

from ayudas import elegir
from juego import i18n, menus_cocina, sistemas
from juego.aspersores import ABONO, HIERBA
from juego.menus import Menu
from pruebas.test_182_trucos import _partida, _poner


def partida(robot, **cfg):
    p = _partida(robot, vida_realista=True, comida_peligrosa=True, **cfg)
    p.dia = 20
    p.j.dinero = 200
    for ident in (ABONO, HIERBA):
        p.dar_arma(ident)
        p.j.armas[ident]["cargador"] = 0
    return p


def cargas(p):
    return [p.j.armas[i]["cargador"] for i in (ABONO, HIERBA)]


def bar(p):
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "bar")
    p.app.abrir(Menu(p.app, l.nombre, lambda: p.sis.bano.opciones_lugar(l)))
    return l


def filas(p):
    return [o for o in p.app.pila[-1].opciones if o.texto.startswith("Recargar ")]


def test_servicio_de_pago_un_solo_deposito_y_la_tarifa_de_un_vecino(robot):
    p = partida(robot)
    p.j.bano.ganas = 82
    l = bar(p)
    precio = p.sis.bano.precio(l)
    assert len(filas(p)) == 2 and precio > 0
    otra = filas(p)[0]
    assert str(precio) in otra.texto and otra.ayuda
    elegir(robot, "Recargar Pulverizador")
    assert p.j.dinero == 200 - precio and p.j.stats["banos"] == 1 and p.j.bano.ganas == 0
    assert cargas(p) == [0, 1] and not filas(p)
    otra.accion()
    assert p.j.dinero == 200 - precio and cargas(p) == [0, 1]
    p.j.propiedades.append(l.id)
    assert p.sis.bano.precio(l) == 0 and p.sis.bano.precio(l, jugador=False) == precio


def test_bano_de_casa_y_el_uso_normal_siguen_separados(robot):
    p = partida(robot, ir_al_bano="realista")
    p.j.bano.ganas = 99.99
    interior = sistemas.Interior(p, p.lugares["casa_abuela"], {"descansar": lambda: None, "garaje": lambda: None})
    p.app.abrir(interior)
    interior.i = next(k for k, h in enumerate(interior.habitaciones) if h[2] == "bano")
    robot.tecla(pygame.K_RETURN)
    elegir(robot, "Recargar Esparcidor")
    assert p.j.dinero == 200 and p.j.suciedad < 100 and p.j.bano.ganas == 0
    assert not filas(p) and cargas(p) == [1, 0]
    p.j.bano.ganas = 75
    p.app.pila[-1].refrescar(False)
    elegir(robot, "Usar el váter")
    assert not filas(p) and cargas(p) == [1, 0] and p.j.stats["banos"] == 2


def test_sin_dinero_no_se_gasta_la_necesidad_y_sin_bano_no_hay_recarga(robot):
    p = partida(robot)
    p.j.dinero = 0
    p.j.bano.ganas = 70
    bar(p)
    elegir(robot, "Recargar Esparcidor")
    assert cargas(p) == [0, 0] and p.j.bano.ganas == 70 and not p.j.stats.get("banos")
    p.j.dinero = 100
    accion = filas(p)[0].accion
    _poner(p, "sin_bano")
    accion()
    p.app.pila[-1].refrescar(False)
    assert p.j.bano.ganas == 0 and p.j.dinero == 100 and not filas(p) and cargas(p) == [0, 0]


def test_recargar_con_caducados_gasta_una_unidad_sin_comer_y_se_guarda(robot):
    p = partida(robot, pacifismo=True)
    pan, leche = {"id": "pan", "n": 2, "cad": 19}, {"id": "leche", "n": 1, "cad": 19}
    p.j.encima.extend([pan, leche])
    p.j.hambre = p.j.sed = 80
    menus_cocina.menu_encima(p)
    assert len(filas(p)) == 2 and all(o.ayuda for o in filas(p))
    vieja = filas(p)[0].accion
    elegir(robot, "Recargar Esparcidor")
    vieja()
    assert cargas(p) == [1, 0] and pan["n"] == 1
    elegir(robot, "Recargar Pulverizador")
    assert cargas(p) == [1, 1] and p.j.encima == [pan] and p.j.hambre == p.j.sed == 80
    assert not p.j.efectos and p.j.dinero == 200
    robot.tecla(pygame.K_ESCAPE)
    robot.app.empezar_partida(p.a_dict())
    q = robot.app.partida
    assert cargas(q) == [1, 1] and q.j.encima == [{"id": "pan", "n": 1, "cad": 19}]


@pytest.mark.parametrize("producto,sitio,esperado", [("zumo", "nevera", [0, 1]), ("patatas", "despensa", [1, 0])])
def test_desde_la_cocina_se_gasta_el_lote_correcto(robot, producto, sitio, esperado):
    p = partida(robot)
    casa = p.lugares["casa_abuela"]
    lote = {"id": producto, "n": 1, "cad": 18}
    p.despensa(casa).append(lote)
    menus_cocina.menu_sitio(p, casa, sitio)
    elegir(robot, p.lote_txt(lote))
    elegir(robot, "Recargar ")
    assert not p.despensa(casa) and cargas(p) == esperado


def test_solo_lotes_validos_y_depositos_con_hueco(robot):
    p = partida(robot)
    for ident, cad in (("pan", 20), ("pan", 21), ("gel", 19), ("arroz", 0)):
        p.j.encima.append({"id": ident, "n": 1, "cad": cad})
    p.j.encima.append({"id": "zumo", "n": 1, "cad": 18, "comida_alterada": {"id": "marca", "tipo": "veneno"}})
    menus_cocina.menu_encima(p)
    assert not filas(p)
    lote = {"id": "pan", "n": 1, "cad": 18}
    p.j.encima.append(lote)
    m = p.app.pila[-1]
    m.refrescar(False)
    recargar = filas(p)[0].accion
    p.j.encima[-1] = dict(lote)
    recargar()
    assert cargas(p) == [0, 0] and p.j.encima[-1]["n"] == 1
    m.refrescar(False)
    p.j.armas[ABONO]["cargador"] = 12
    filas(p)[0].accion()
    assert cargas(p) == [12, 0] and p.j.encima[-1]["n"] == 1
    m.refrescar(False)
    assert not filas(p)


def test_municion_infinita_no_gasta_productos_ni_necesidades(robot):
    p = partida(robot)
    _poner(p, "municion_infinita")
    p.j.bano.ganas = 70
    bar(p)
    assert not filas(p) and p.j.bano.ganas == 70
    robot.tecla(pygame.K_ESCAPE)
    p.j.encima.append({"id": "pan", "n": 2, "cad": 19})
    menus_cocina.menu_encima(p)
    assert not filas(p) and p.j.encima[0]["n"] == 2


def test_el_accidente_sin_suciedad_no_llena_depositos_ni_culpa_al_jugador(robot):
    p = partida(robot, ir_al_bano="realista")
    _poner(p, "sin_suciedad")
    p.j.bano.ganas = 99
    p.sis.bano.pasar(60)
    assert p.j.bano.ganas == p.j.suciedad == p.j.puntos_busqueda == 0
    assert cargas(p) == [0, 0] and not p.j.stats.get("banos")
    assert "ropa limpia" not in robot.dicho()


def test_se_distinguen_dos_lotes_caducados_iguales_y_solo_se_gasta_el_elegido(robot):
    p = partida(robot)
    lote1 = {"id": "pan", "n": 1, "cad": 18}
    lote2 = {"id": "pan", "n": 1, "cad": 19}
    p.j.encima.extend([lote1, lote2])
    menus_cocina.menu_encima(p)
    opciones = filas(p)
    assert len(opciones) == 2 and opciones[0].texto != opciones[1].texto
    elegir(robot, opciones[1].texto)
    assert p.j.encima == [lote1] and cargas(p) == [1, 0]


def test_ayuda_en_ingles_y_cabina_gratuita(robot, monkeypatch):
    anterior = i18n.actual()
    try:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
        assert i18n.cargar("en") == "en"
        p = partida(robot)
        p.j.bano.ganas = 65
        p.app.abrir(Menu(p.app, "WC", lambda: p.sis.bano.opciones_recarga(None)))
        fila = p.app.pila[-1].opciones[0]
        assert fila.texto.startswith("Refill Manure spreader") and "for free" in fila.texto and "one charge" in fila.ayuda
        elegir(robot, "Refill Manure spreader")
        assert cargas(p) == [1, 0] and p.j.dinero == 200 and p.j.bano.ganas == 0
        robot.tecla(pygame.K_ESCAPE)
        p.j.encima.append({"id": "leche", "n": 2, "cad": 19})
        menus_cocina.menu_encima(p)
        fila = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Refill Urine sprayer"))
        assert "expired item" in fila.ayuda and "batch" in fila.texto
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", anterior)
        assert i18n.cargar(anterior) == anterior


def test_cabina_que_ya_no_se_alcanza_no_consume_la_visita(robot):
    p = partida(robot)
    p.j.bano.ganas = 60
    en_alcance = True
    p.app.abrir(Menu(p.app, "WC", lambda: p.sis.bano.opciones_recarga(None, vigente=lambda: en_alcance)))
    en_alcance = False
    elegir(robot, "Recargar Pulverizador")
    assert cargas(p) == [0, 0] and p.j.bano.ganas == 60 and not p.j.stats.get("banos")
    en_alcance = True
    elegir(robot, "Recargar Pulverizador")
    assert cargas(p) == [0, 1] and p.j.bano.ganas == 0 and p.j.stats["banos"] == 1
