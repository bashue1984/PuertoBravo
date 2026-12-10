"""Las reglas de dinero de la vida honrada, con cifras puestas a mano (issue 124, C9).

Las demás pruebas calculan lo que esperan con los mismos ajustes y a veces con la misma fórmula que el juego: si la fórmula
está mal, la prueba está mal igual y aprueba. Aquí cada ajuste se fija a un número redondo, y lo esperado está echado a mano,
con la cuenta en el comentario. Los ajustes se ponen con monkeypatch, que los deja como estaban al acabar."""
import pytest

from juego.honrado import AJ


@pytest.fixture
def p(robot, monkeypatch):
    p = robot.nueva_partida()
    for k, v in dict(sucesos=False, patrullas_calle=False, ambulancias=False, consecuencias="normal", impuestos_facturas=True).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.personas = []
    monkeypatch.setattr(type(p), "po_factor", lambda self, que: 1.0)      # sin lo que decida el ayuntamiento
    assert p.hon_nivel() == 2 and p.hon_f() == 1.0                        # nivel normal: las penalizaciones tal cual
    return p


def _poner(monkeypatch, **ajustes):
    for k, v in ajustes.items():
        assert k in AJ.n, k
        monkeypatch.setitem(AJ.n, k, v)


def _de_tipo(p, tipo):
    return next(l for l in p.lugares.values() if l.tipo == tipo)


def test_la_extorsion_pide_una_parte_de_lo_que_da_el_negocio_en_una_semana(p, monkeypatch):
    _poner(monkeypatch, extorsion_pct=10, extorsion_minimo=100)
    l = _de_tipo(p, "negocio")
    monkeypatch.setattr(type(p), "negocios_tuyos", lambda self: [l])
    monkeypatch.setattr(type(p), "hon_protegido", lambda self: False)
    h = p.hon()
    for ingreso_dia, esperado in ((400, 280),          # 7 días x 400 = 2800; el 10 %: 280
                                  (100, 100)):         # 7 x 100 = 700; el 10 % son 70, menos que el mínimo: 100
        monkeypatch.setattr(type(p), "ingreso_negocio", lambda self, l, detalle=False, n=ingreso_dia: n)
        h["asuntos"], h["prox_extorsion"] = [], p.dia
        p._hon_dia_extorsion()
        assert [a["euros"] for a in h["asuntos"] if a["tipo"] == "extorsion"] == [esperado], ingreso_dia


def test_la_tapadera_blanquea_su_cupo_y_cobra_su_comision(p, monkeypatch):
    _poner(monkeypatch, negro_decae=4, tapadera_capacidad=400, tapadera_comision=15)
    l = _de_tipo(p, "negocio")
    monkeypatch.setattr(type(p), "negocios_tuyos", lambda self: [l])
    monkeypatch.setattr(type(p), "_hon_inspeccion", lambda self: None)
    e = p.hon_emp(l)
    e["tapadera"] = True
    h, j = p.hon(), p.j
    h["negro"] = 1000.0
    j.dinero, j.banco = 500, 0
    blanqueado = j.stats.get("blanqueado", 0)
    p._hon_dia_empresa()
    # 1000 pierde un 4 % por la noche: 960; la tapadera pasa 400 y quedan 560; la comisión, el 15 % de 400: 60
    assert h["negro"] == 560.0
    assert j.dinero == 440 and j.banco == 0
    assert j.stats["blanqueado"] == blanqueado + 400


def test_las_facturas_y_los_impuestos_del_periodo(p, monkeypatch):
    _poner(monkeypatch, factura_casa=40, impuesto_casa=20, impuesto_negocio=5)
    casa = _de_tipo(p, "casa")
    monkeypatch.setitem(casa.d, "precio", 100000)
    monkeypatch.setattr(type(p), "alquilada", lambda self, i: False)
    j, h = p.j, p.hon()
    j.propiedades = [casa.id]
    h["caja"], h["deuda"], h["fiado"] = 2000, 0, 0
    detalle = p.hon_cobro_detalle()
    # luz y agua de una vivienda: 40; contribución: 100000 x 20 / 10000 = 200; negocios: el 5 % de 2000 de caja = 100
    assert sorted(e for _, e in detalle) == [40, 100, 200], detalle


def test_el_credito_y_su_cuota(p, monkeypatch):
    _poner(monkeypatch, credito_min_solvencia=25, credito_por_punto=150, credito_cuotas=8, interes_bueno=10, cuota_dias=7)
    monkeypatch.setattr(type(p), "hon_solvencia", lambda self: 80.0)
    j = p.j
    j.creditos, j.banco = [], 0
    # lo más que presta: (80 - 25 + 10) x 150 / 100 = 97,5 cientos, que se queda en 9700
    assert p.hon_credito_maximo() == 9700
    assert not p.hon_pedir_credito(9800)
    assert p.hon_pedir_credito(4000)
    # 4000 más el 10 % son 4400, en 8 cuotas de 550 justas: el redondeo hacia arriba no añade nada si sale exacto
    c = j.creditos[-1]
    assert j.banco == 4000 and c["cuota"] == 550 and c["quedan"] == 8 and c["prox"] == p.dia + 7


def test_cobrar_de_las_cuentas_saca_primero_del_banco(p):
    j = p.j
    j.banco, j.dinero = 300, 500
    assert p.hon_cobrar_de_cuentas(450) == 0 and (j.banco, j.dinero) == (0, 350)       # 300 del banco y 150 del bolsillo
    assert p.hon_cobrar_de_cuentas(400) == 50 and (j.banco, j.dinero) == (0, 0)        # no llega: faltan 50

