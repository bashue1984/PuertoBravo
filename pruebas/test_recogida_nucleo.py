"""El núcleo recoge lo no reservado, sin duplicar ingresos ni atribuir delitos al jugador."""
import copy
from types import SimpleNamespace

import pytest

from juego import mochila, seleccion_robo, trucos_mundo as TM, incendios_persistentes as IP, combate_interiores as CI
from juego.entidades import Objeto
from pruebas.test_182_trucos import _poner
from pruebas.test_nucleo_leal import partida, miembro


def _objeto(p, tipo, valor=0):
    o = Objeto(tipo, "Hallazgo", 40., 37.)
    o.valor = valor
    p.objetos.append(o)
    return o


def _placa(p, culpa=False):
    o = _objeto(p, "placa_policia")
    o.tag = {"agente": "Unidad", "g": "m", "culpa": culpa}
    return o


def _inicio(robot, **opciones):
    p = partida(robot, placa_policia="normal", sin_policia=False, **opciones)
    p.objetos.clear()
    return p


def test_placas_excluidas_con_incendios_en_vuelo_y_sin_agentes_cercanos(robot):
    p = _inicio(robot, recoger_al_pasar=True)
    q = miembro(p, tipo="policia")
    p.personas.remove(q)
    _poner(p, "recoger_todo", "excluir_placas", "velocidad_mundo", "fuego_propagable")
    assert IP.ignite(p, 40, 37, radius=160, owner=None, culpable=False)
    p.tru()["velocidad"] = 0
    v = p.crear_vehiculo("inodoro_orbital", *p.pos(), 0, None)
    p._subir(v, False)
    v.alt, v.volando = 1050., True
    p.j.estrellas = 5
    placas = [_placa(p, bool(i % 2)) for i in range(25)]
    paradas = []
    placas[0].canal = SimpleNamespace(parar=lambda: (paradas.append(1), p.recoger(placas[0])))
    p.objetos.append(placas[0])
    _objeto(p, "dinero", 11)
    antes = (p.j.dinero, p.j.puntos_busqueda, p.j.estrellas)
    TM.paso_jugador_parado(p)
    assert all(o.recogido and o not in p.objetos for o in placas)
    assert not p.sup_tiene_placa() and not p.j.stats.get("placas_robadas")
    assert (p.j.dinero - 11, p.j.puntos_busqueda, p.j.estrellas) == antes
    assert paradas == [1] and robot.dicho().count("25 placas del suelo") == 1
    TM._recoger(p)
    assert robot.dicho().count("25 placas del suelo") == 1


def test_prioridad_de_las_placas_y_dinero_del_jugador(robot):
    p = _inicio(robot)
    q = miembro(p)
    _poner(p, "recoger_todo")
    placa, dinero = _placa(p), _objeto(p, "dinero", 88)
    antes = p.j.dinero, copy.deepcopy(q.tr_bolsillo)
    TM._recoger(p)
    assert p.sup_tiene_placa() and p.j.stats["placas_encontradas"] == 1
    assert placa.recogido and dinero.recogido and p.j.dinero == antes[0] + 88 and q.tr_bolsillo == antes[1]


def test_sin_trucos_el_nucleo_recoge_lo_util_sin_tocar_marcas_ni_encargos(robot):
    p = _inicio(robot, trucos=False, recoger_al_pasar=False)
    q = miembro(p)
    p.j.trucos = {}
    placa = _placa(p, True)
    dinero = _objeto(p, "dinero", 9)
    municion = _objeto(p, "municion", 31)
    municion.arma = q.arma
    otra = _objeto(p, "municion", 20)
    otra.arma = "escopeta"
    ident = next(iter(mochila.CATALOGO))
    valor = p.moc_soltar(40, 37, ident, False)
    elegido = _placa(p)
    seleccion_robo.anotar(p, elegido, "b")
    gps = _objeto(p, "dinero", 77)
    p.gps = {"cosa": gps}
    encargo = _objeto(p, "mision")
    dedicado = _objeto(p, "dinero", 40)
    dedicado.no_auto = True
    saldo = p.j.dinero
    p.actualizar_trucos(.5)
    assert all(o not in p.objetos for o in (placa, dinero, municion, valor))
    assert all(o in p.objetos for o in (elegido, gps, encargo, dedicado, otra))
    assert q.dinero == 82 and q.tr_bolsillo["municion"] == 35
    assert q.tr_bolsillo["objetos"] == [{"id": ident, "robado": False}]
    p.recoger(dinero)
    p.recoger(placa)
    assert p.j.dinero == saldo and not p.sup_tiene_placa() and not p.j.stats.get("placas_robadas")


@pytest.mark.parametrize("modo", ["conservar", "caido", "servidor", "transicion"])
def test_ningun_retiro_si_no_procede(robot, modo):
    p = _inicio(robot)
    q = miembro(p)
    if modo == "conservar":
        _poner(p, "conservar_placas")
    elif modo == "caido":
        q.muerto = True
    elif modo == "servidor":
        p.en_servidor = True
    else:
        p.transicion = True
    o = _placa(p)
    TM._recoger(p)
    assert o in p.objetos and not p.sup_tiene_placa()


def test_un_solo_bolsillo_para_arma_y_municion_y_el_dinero_al_pasar_es_del_jugador(robot):
    p = _inicio(robot, recoger_al_pasar=True)
    q = miembro(p)
    q.arma, q.tr_bolsillo["municion"] = None, 0
    r = miembro(p)
    r.arma, r.tr_bolsillo["municion"] = None, 0
    q.x, q.y, r.x, r.y = 44, 37, 40, 38
    arma = _objeto(p, "arma", 9)
    arma.arma = "pistola"
    p.objetos.append(arma)
    municion = _objeto(p, "municion", 4)
    municion.arma = "pistola"
    dinero = _objeto(p, "dinero", 9)
    dinero.x, dinero.y = p.pos()
    saldo = p.j.dinero
    TM._recoger(p)
    assert arma not in p.objetos and municion not in p.objetos
    assert r.arma == "pistola" and r.tr_bolsillo["municion"] == 13
    assert q.arma is None and q.tr_bolsillo["municion"] == 0
    assert dinero in p.objetos and p.j.dinero == saldo


def test_companero_a_distancia_con_placas_en_una_casa(robot):
    p = _inicio(robot)
    miembro(p)
    _poner(p, "recoger_todo", "excluir_placas")
    l = p.lugares["casa_abuela"]
    p.j.x, p.j.y = l.x, l.y
    calle = _placa(p)
    assert CI.abrir(p, l)
    sala = p.app.pila[-1]
    with sala.contexto():
        dentro = _placa(p)
        TM._recoger(p)
        assert dentro.recogido and dentro not in sala.objetos
    assert calle in p.objetos and not p.sup_tiene_placa()
