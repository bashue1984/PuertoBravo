"""Lista confirmada en su escena, autoría, existencias y atajos de venta."""
import pygame
import pytest

from juego import recoleccion_cuerpos as R
from pruebas.test_equipo_especial import preparar, enemigo
from pruebas.test_182_trucos import _elegir, _poner


def test_automatica_independiente_y_venta_por_tipo(robot):
    from juego import trucos_mundo as TM
    p = preparar(robot)
    p.cfg["mercado_negro"] = True
    x, y = p.pos()
    a, b, c = (enemigo(p, x + d, y) for d in (90, 180, 240))
    b.ko = 20.
    TM._recoger(p)
    assert not b.muerto
    _poner(p, "recoleccion_automatica")
    p.herir_por_otro(a, a.salud, c)
    p.cfg["pacifismo"] = True
    TM._recoger(p)
    assert not b.muerto and not R.tomado(p, a)
    p.cfg["pacifismo"] = False
    TM._recoger(p)
    TM._recoger(p)
    assert b.muerto and not c.muerto and R.tomado(p, a)
    assert p.j.objetos[R.CARNE] == p.j.objetos[R.ORGANOS] == 2
    antes = p.j.dinero
    for clave, precio, texto in [(R.CARNE, R.PRECIO_CARNE, "Vender toda la carne"),
                                 (R.ORGANOS, R.PRECIO_ORGANO, "Vender todos los órganos")]:
        next(o for o in R.opciones_mercado(p) if o.texto.startswith(texto)).accion()
        antes += 2 * precio
        assert p.j.objetos[clave] == 0 and p.j.dinero == antes
    assert not R.opciones_mercado(p)


def _abrir(robot):
    p = preparar(robot)
    _poner(p, "recoger_todo")
    x, y = p.pos()
    a, b, c = (enemigo(p, x + d, y) for d in (90, 180, 240))
    p.herir_por_otro(a, a.salud, c)
    b.ko = 20.
    robot.tecla(pygame.K_i)
    _elegir(robot, "Todos los caídos del mapa")
    return p, a, b, c


def test_confirmacion_y_lote_conservan_la_autoria_y_el_inventario(robot):
    p, a, b, c = _abrir(robot)
    lista, antes = p.app.pila[-1], p.pos()
    _elegir(robot, "Recolectar de todos (2)")
    confirmar = p.app.pila[-1]
    assert "Con vida, 1." in confirmar.titulo and "morirán" in confirmar.titulo
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is lista and not b.muerto and not R.tomado(p, a)
    _elegir(robot, "Recolectar de todos")
    _elegir(robot, "Sí, recolectar de todos")
    assert p.app.pila[-1] is lista and p.pos() == antes
    assert not a._causa_baja_jugador and b.muerto and b._causa_baja_jugador
    assert not c.muerto and not R.recoger(p, a) and not R.recoger(p, b)
    assert p.j.objetos[R.CARNE] == p.j.objetos[R.ORGANOS] == 2
    assert not any(o.texto.startswith("Recolectar de todos") for o in lista.opciones)
    p.cfg["vida_realista"] = True
    p.j.hambre = 70.
    _elegir(robot, "Comer carne recolectada")
    assert p.j.objetos[R.CARNE] == 1 and p.j.hambre < 70
    antes = p.j.dinero
    _elegir(robot, "Vender carne recolectada")
    assert p.j.dinero == antes + R.PRECIO_CARNE and p.j.objetos[R.CARNE] == 0
    assert not any(o.texto.startswith("Vender carne") for o in lista.opciones)
    _elegir(robot, "Vender órganos")
    assert p.j.objetos[R.ORGANOS] == 1


def test_solo_fallecidos_no_incluye_otros_que_caen_despues(robot):
    p, a, b, c = _abrir(robot)
    _elegir(robot, "Recolectar de todos")
    c.muerto = True
    _elegir(robot, "Solo de los fallecidos")
    assert R.tomado(p, a) and not b.muerto and not R.tomado(p, c)
    assert p.j.objetos[R.CARNE] == p.j.objetos[R.ORGANOS] == 1


@pytest.mark.parametrize("cambio", ("pacifismo", "sin_truco", "recuperado", "red"))
def test_al_confirmar_el_lote_se_vuelve_a_comprobar_cada_persona(robot, monkeypatch, cambio):
    p, a, b, c = _abrir(robot)
    _elegir(robot, "Recolectar de todos")
    if cambio == "pacifismo":
        p.cfg["pacifismo"] = True
    elif cambio == "sin_truco":
        p.cfg["permitir_trucos"] = False
    elif cambio == "red":
        monkeypatch.setattr(p.app, "enlace", object())
    else:
        b.ko = 0
        a.tipo = "aliado"
    _elegir(robot, "Sí, recolectar de todos")
    assert not b.muerto and not R.tomado(p, a) and not p.j.objetos.get(R.CARNE)


def test_venta_desde_el_movil_respeta_cantidad_y_mercado(robot):
    p = preparar(robot)
    p.cfg["mercado_negro"] = True
    p.cfg["movil_categorias"] = "categorias"
    p.cfg["cuadro_windows"] = "no"
    p.j.objetos.update({R.CARNE: 4, R.ORGANOS: 3})
    dinero = p.j.dinero
    robot.tecla(pygame.K_m)
    _elegir(robot, "Trabajo y calle")
    _elegir(robot, "Mercado negro.")
    m = p.app.pila[-1]
    vender = next(o.varios for o in m.opciones if o.texto.startswith("Vender carne recolectada"))
    for n in (5, -1, 0):
        vender(n)
    assert p.j.dinero == dinero
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith("Vender carne recolectada"))
    robot.tecla(pygame.K_RETURN, pygame.KMOD_SHIFT)
    entrada = p.app.pila[-1]
    assert entrada is not m
    entrada.texto = "3"
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is m
    assert p.j.objetos[R.CARNE] == 1 and p.j.dinero == dinero + 3 * R.PRECIO_CARNE
    p.cfg["mercado_negro"] = False
    vender(1)
    assert p.j.objetos[R.CARNE] == 1 and not R.opciones_mercado(p)
    assert not R.vender(p)
    p.cfg["mercado_negro"] = True
    p.cfg["pacifismo"] = True
    assert not R.vender(p, R.CARNE) and not R.vender(p)
    assert p.j.objetos[R.ORGANOS] == 3 and p.j.objetos[R.CARNE] == 1
