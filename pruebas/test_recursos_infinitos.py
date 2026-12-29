"""La reserva virtual no duplica existencias que se puedan vender o transportar."""
import json

import pygame
import pytest

from ayudas import al_juego, elegir
from juego import constructor as C, fabricacion_vehiculos as F, menus_cocina as MC
from juego import carpinteria_ataudes as CA
from juego import produccion_anexos as A, produccion_objetos as P, realismo_vehiculos as RV
from juego import recursos_infinitos as RI
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_181_vehiculos_calle import _subir, _partida as calle
from pruebas.test_184_constructor import _con_casa, _partida as obra
from pruebas.test_207_issue168_funeraria import _taller, _coger
from pruebas.test_campo_agua_y_sellos import _partida as granja, _sembrar
from pruebas.test_cheats_realismo_vehiculos import _veh
from pruebas.test_produccion_objetos import base, muestra
from pruebas.test_silvicultura import _bosque
from pruebas.test_trapero import puesto, token
from pruebas.test_vehiculos_epocas import _fabrica

TRUCOS = ("agua_infinita", "materiales_infinitos", "piezas_infinitas")


def reservas(p):
    return tuple(RI.disponible(p, clave) for clave in ("agua", "materiales", "piezas"))


def test_gasto_atomico_con_reservas_mixtas(robot):
    p = _partida(robot)
    agua, _, _ = reservas(p)
    assert RI.gastar(p, agua=agua)
    assert RI.abastecer(p, agua=1, materiales=2, piezas=3)
    assert reservas(p) == (1, 2, 3)
    assert not RI.gastar(p, agua=1, materiales=2, piezas=4)
    for invalido in (-1, False, 1.5, None):
        assert not RI.abastecer(p, agua=1, materiales=invalido)
        assert not RI.gastar(p, agua=invalido, materiales=1)
    assert reservas(p) == (1, 2, 3)
    _poner(p, "materiales_infinitos")
    assert not RI.hay(p, agua=2, materiales=999, piezas=3)
    assert RI.hay(p, agua=1, materiales=999, piezas=3)
    assert RI.gastar(p, agua=1, materiales=999, piezas=3)
    assert reservas(p) == (0, 2, 0)
    p.truco_alternar("materiales_infinitos")
    assert not RI.gastar(p, materiales=3)
    assert RI.gastar(p, materiales=2)


def test_teclado_guardado_y_red(robot, monkeypatch):
    p = _partida(robot)
    assert RI.abastecer(p, materiales=2, piezas=1)
    antes = reservas(p)
    robot.tecla(pygame.K_m)
    for opcion in ("Trucos", "Sí, ver los trucos", "Dinero y objetos", "Agua infinita",
                   "Materiales de construcción infinitos", "Piezas de máquinas y tecnología infinitas"):
        elegir(robot, opcion)
    assert all(p.truco(k) for k in TRUCOS) and p.trucos_marcada()
    al_juego(robot)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = p.app.partida
    assert RI.gastar(q, agua=99999, materiales=99999, piezas=99999) and reservas(q) == antes
    for obj, k, valor in ((q, "online_activo", lambda: True), (q, "es_anfitrion", lambda: True),
                          (q.app, "enlace", object()), (q, "en_servidor", True)):
        with monkeypatch.context() as mp:
            mp.setattr(obj, k, valor, raising=False)
            assert not any((RI.agua(q), RI.materiales(q), RI.piezas(q)))
            assert not RI.gastar(q, agua=99999, materiales=99999, piezas=99999)
            assert not RI.abastecer(q, agua=1, materiales=1, piezas=1)
    q.cfg["permitir_trucos"] = False
    assert not RI.gastar(q, agua=99999, materiales=99999, piezas=99999)
    assert reservas(q) == antes


def test_regar_sin_dotacion_y_beber_sin_compra(robot):
    p = granja(robot, vida_realista=True)
    p.cfg["permitir_trucos"] = True
    _sembrar(p, "tomate")
    assert RI.gastar(p, agua=RI.disponible(p, "agua"))
    _poner(p, "agua_infinita")
    for _ in range(2):
        p.parcela()["agua"] = 5.0
        p.parcela_regar()
        assert p.parcela()["agua"] == 100.0 and p.sis.agua_campo.dotacion() == 0
    p.j.encima.clear()
    p.j.sed = 90
    MC.menu_encima(p)
    p.app.voz.registro.clear()
    robot.tecla(pygame.K_F1)
    assert "sin gastar dinero" in robot.dicho()
    elegir(robot, "Beber agua de la reserva")
    assert p.j.sed < 90 and not p.j.encima
    al_juego(robot)
    p.truco_alternar("agua_infinita")
    p.parcela()["agua"] = 5.0
    p.parcela_regar()
    assert p.parcela()["agua"] == 5.0


def test_obra_sin_descarga_y_sin_consumir_el_material_que_ya_habia(robot):
    p = obra(robot, constructor_inspecciones="nunca", permitir_trucos=True)
    pr = _con_casa(p)
    pid = pr["parcela"]
    assert C.empezar_obra(p, pid, "tu")
    o = pr["obra"]
    o["material"]["cemento"] = 1
    C.avanzar(p, pid, o["total"], 1.0)
    assert C.falta_fase(pr) and C.motivo_jornada(p, pr)
    _poner(p, "materiales_infinitos")
    assert not C.motivo_jornada(p, pr)
    assert C.falta_total(pr) and not C.falta_total(pr, p=p)
    fase = C.FASES[C.fase_actual(pr)]["nombre"]
    p.app.voz.registro.clear()
    assert C.avanzar(p, pid, o["total"], 1.0) > 0
    assert fase in robot.dicho()
    assert pr["hecho"] and o["material"] == {"cemento": 1}


@pytest.mark.parametrize("historica", [False, True])
def test_anexo_gasta_tiempo_sin_gastar_material(robot, monkeypatch, historica):
    p, l = base(robot, monkeypatch, historica)
    m, _ = muestra(p, "producto")
    assert P.introducir(p, l, m)
    d = A.taller(p, l)
    assert not P.fabricar(p, l, m.categoria, m.ident)
    p.cfg["permitir_trucos"] = True
    _poner(p, "materiales_infinitos")
    antes = p.reloj
    menu = P.MenuProduccion(p, l)
    assert any("sin gastar materiales" in str(o.ayuda) for o in menu.filas())
    assert P.fabricar(p, l, m.categoria, m.ident)
    assert p.reloj != antes and d["material"] == 0 and len(d["stock"]) == 1
    p.truco_alternar("materiales_infinitos")
    assert not P.fabricar(p, l, m.categoria, m.ident)


def test_fabricar_y_reparar_sin_componentes_no_exime_del_pago(robot, monkeypatch):
    p, l = _fabrica(robot)
    p.cfg["permitir_trucos"] = True
    p.j.objetos.pop(RV.COMPONENTES, None)
    _poner(p, "piezas_infinitas")
    modelo = p.modelos["taxi"]
    p.j.dinero = 0
    assert F.fabricar(p, l, modelo) is None
    p.j.dinero = 50000
    pagos = []
    pagar = p.pagar_sin_fiar

    def cobrar(euros):
        antes = p.j.dinero
        ok = pagar(euros)
        pagos.append(antes - p.j.dinero)
        return ok

    monkeypatch.setattr(p, "pagar_sin_fiar", cobrar)
    v = F.fabricar(p, l, modelo)
    assert v and p.es_mio(v) and pagos[-1] == F.coste(modelo)[1]
    v = _veh(p)
    v.salud = v.salud_max / 2
    r = RV.reparar_con_componentes(p, v)
    assert r["ok"] and r["usados"] == 0 and v.salud == v.salud_max
    assert RV.COMPONENTES not in p.j.objetos
    p.truco_alternar("piezas_infinitas")
    v.salud = v.salud_max / 2
    assert not RV.reparar_con_componentes(p, v)["ok"]


def test_reparacion_con_piezas_virtuales_no_crea_mercancia(puesto):
    p, l, s = puesto
    x = {"id": "mueble_silla", "condicion": 40, "robado": False}
    p.j.mochila.append(x)
    _poner(p, "piezas_infinitas")
    oferta = next(o for o in s.ofertas(l, "vender") if o["id"] == x["id"])
    antes = p.j.dinero
    coste = s.reparacion(l, oferta)
    assert s.reparar(l, token(p, l, s, oferta))["ok"]
    assert p.j.dinero == antes - coste["precio"] and x["condicion"] == 100
    assert not p.j.objetos and not any(o["id"] == RI.COMPONENTES for o in s.ofertas(l, "vender"))


def test_la_manguera_funciona_con_deposito_vacio_sin_rellenarlo(robot):
    p = calle(robot)
    v = _subir(robot, p, "bomberos")
    p.cfg["permitir_trucos"] = True
    v.agua = 0.0
    _poner(p, "agua_infinita")
    robot.tecla(pygame.K_x)
    robot.frames(10)
    assert p.vc_manguera and v.agua == 0
    p.truco_alternar("agua_infinita")
    robot.frames(2)
    assert p.vc_manguera is None and v.agua == 0


def test_carpinteria_no_descuenta_madera_ni_cobra_por_tablas(robot):
    p, _ = _taller(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "materiales_infinitos")
    st = p.sis.carpinteria.st()
    st["buenos"], st["taller"] = CA.AJ.entero("taller_buenos"), True
    robot.app.pila[-1].refrescar(False)
    elegir(robot, "Por tu cuenta")
    elegir(robot, "Mesa de comedor")
    dinero = p.j.dinero
    _coger(robot, "Roble")
    assert p.j.dinero == dinero and not p.j.bosque.tablones
    assert p.sis.carpinteria.obra.madera["id"] == "roble"


def test_silvicultura_cubre_tablones_pero_no_alimentos(robot):
    p = _bosque(robot, {"pino": 30})
    p.cfg["permitir_trucos"] = True
    _poner(p, "materiales_infinitos")
    s = p.sis.silvicultura
    s.elaborar("pinones")
    s.elaborar("barrica")
    assert p.j.silvicultura.productos == {"barrica": 1} and not p.j.bosque.tablones
