"""Las tres puertas de justicia se recorren a pie y conservan sus efectos originales."""
import copy
import math

from juego import entradas_justicia as EJ, estacionamiento as E
from juego.mundo import Lugar
from pruebas.test_182_trucos import _partida
from pruebas.test_favores_prision import preparar as preso


def test_monteferro_tres_puertas_separadas_en_la_acera(robot):
    p = _partida(robot)
    m = p.mapas["monteferro"]
    carcel, comisaria, deposito = EJ.puertas(m)
    assert carcel is p.lug("mf_prision") and comisaria is p.lug("mf_comisaria")
    assert (carcel.x, carcel.y) == (45., 367.5)
    assert (comisaria.x, comisaria.y) == (25., carcel.y)
    assert deposito == (65., carcel.y)
    assert all(m.superficie(x, carcel.y) == "acera" for x in range(25, 66))
    assert (p.lug("mf_estacion").x, p.lug("mf_estacion").y) == (315., 187.5)
    for l in m.lugares.values():
        if l not in (carcel, comisaria):
            assert min(math.dist((l.x, l.y), punto) for punto in
                       ((carcel.x, carcel.y), (comisaria.x, comisaria.y), deposito)) >= 7
    p.cambiar_mapa(m.id, carcel.x, carcel.y)
    p._entrada_deposito = m, (260., 220.)
    assert E.entrada(p) == deposito
    for l in (carcel, comisaria):
        p.j.x, p.j.y = l.x, l.y
        assert p.lugar_al_alcance() is l
        assert not E.en_deposito(p)
    E._marcar_deposito(p)
    assert p.gps["dest"] == deposito
    p.j.x, p.j.y = deposito
    assert E.en_deposito(p)
    assert p.lugar_al_alcance() is None


def test_reutilizar_mapas_y_entrar_en_red_no_mueve_los_datos(robot, monkeypatch):
    p = _partida(robot)
    m = p.mapas["monteferro"]
    fila = EJ.puertas(m)
    carcel, comisaria, _ = fila
    datos = copy.deepcopy(comisaria.d)
    original = Lugar(comisaria.d, m)
    assert (original.x, original.y) != (comisaria.x, comisaria.y)
    EJ.preparar(p)
    assert EJ.puertas(m) == fila
    monkeypatch.setattr(p.app, "enlace", object(), raising=False)
    EJ.preparar(p)
    assert EJ.puertas(m) is None
    assert (comisaria.x, comisaria.y) == (original.x, original.y)
    monkeypatch.setattr(p.app, "enlace", None)
    EJ.preparar(p)
    assert EJ.puertas(m) == fila
    assert (carcel.x, carcel.y) == (45., 367.5)
    assert comisaria.d == datos
    monkeypatch.delitem(m.lugares, comisaria.id)
    assert EJ.puertas(m) is None


def test_otra_prision_en_acera_vertical_y_un_extremo_ocupado(robot, monkeypatch):
    p = _partida(robot)
    m = p.mundo
    assert EJ.puertas(m) is None
    estacion = next(l for l in m.lugares.values() if l.tipo == "comisaria")
    prision = Lugar(dict(id="otra_prision", tipo="prision", nombre="Prisión", xy=[7.5, 19], lado="O"), m)
    monkeypatch.setattr(m, "lugares", {estacion.id: estacion, prision.id: prision})
    monkeypatch.setattr(m, "lugares_todos", dict(m.lugares))
    monkeypatch.setattr(p, "mapas", {m.id: m})
    monkeypatch.setattr(estacion, "x", estacion.x)
    monkeypatch.setattr(estacion, "y", estacion.y)
    monkeypatch.setattr(m, "_puertas_justicia", None, raising=False)
    monkeypatch.setattr(m, "_comisaria_anterior", None, raising=False)
    EJ.preparar(p)
    assert EJ.puertas(m) == (prision, estacion, (7.5, 59.))
    assert (estacion.x, estacion.y) == (7.5, 39.)


def test_guardar_y_cargar_condena_conserva_puerta_y_saldo(robot):
    p = preso(robot)
    salida = p.jus_salida_dia()
    p.jus_preso()["peculio"] = 477
    datos = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(datos)
    p = p.app.partida
    assert p.jus_preso()["peculio"] == 477
    assert p.jus_salida_dia() == salida
    assert EJ.puertas(p.mapas["monteferro"])[0] is p.lug("mf_prision")
