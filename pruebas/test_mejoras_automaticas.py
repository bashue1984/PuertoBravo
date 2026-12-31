"""Las mejoras se financian sin duplicar niveles, deudas ni cajas."""
import pytest

from juego import locales, menus_honrado, negocio_legalidad as NL, trucos_mundo as TM
from juego.menus import Menu, Opcion
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_comercio_local import tienda


def _negocio(robot):
    p = _partida(robot)
    l = p.lugares["mf_ferreteria"]
    p.j.propiedades = [l.id]
    p.j.locales = {}
    p.j.empresa = {}
    p.j.cajas = {}
    p.j.titulos = {}
    p.j.ciudadania = 100
    p.j.dinero, p.j.banco = 0, 999999
    return p, l, p.hon_mejora_coste(l, p.hon_mejora(2))


def test_al_activarlo_suben_todos_los_niveles_permitidos_y_cada_uno_se_cobra_una_vez(robot):
    p, l, coste = _negocio(robot)
    p.j.titulos.update(administracion={"ok": True}, direccion={"ok": True})
    importe = sum(p.hon_mejora_coste(l, m) for m in p.hon_mejoras())
    p.j.dinero = importe + 5
    _poner(p, "mejoras_automaticas")
    assert p.hon_emp(l)["nivel"] == 4
    assert p.j.stats["mejoras_negocio"] == 3 and p.j.dinero == 5
    robot.frames(3)
    p.dia_trucos()
    assert p.j.stats["mejoras_negocio"] == 3 and p.j.dinero == 5


@pytest.mark.parametrize("parte", [0, 50, 100])
def test_ingreso_en_menu_se_paga_solo_con_caja_propia_y_efectivo(robot, parte):
    p, l, coste = _negocio(robot)
    caja = coste * parte // 100
    p.j.cajas.update(ajena=coste, mf_ferreteria=0)
    p.j.almacenes.caja = coste
    _poner(p, "mejoras_automaticas")
    p.app.abrir(Menu(p.app, "Caja", [Opcion("Volver", lambda: None)]))
    p.j.cajas[l.id] = caja
    p.j.dinero = coste - caja
    robot.frames(1)
    assert p.hon_emp(l)["nivel"] == 2 and p.j.dinero == p.j.cajas[l.id] == 0
    assert p.j.almacenes.caja == p.j.cajas["ajena"] == coste
    assert p.j.banco == 999999


def test_sin_truco_no_gasta_y_sin_saldo_suficiente_no_cobra_anticipos(robot):
    p, l, coste = _negocio(robot)
    p.j.cajas[l.id] = coste
    robot.frames(1)
    assert p.hon_emp(l)["nivel"] == 1 and p.j.cajas[l.id] == coste
    p.j.cajas[l.id] = coste - 1
    _poner(p, "mejoras_automaticas")
    robot.frames(3)
    assert p.hon_emp(l)["nivel"] == 1 and p.j.cajas[l.id] == coste - 1
    p.truco_alternar("mejoras_automaticas")
    p.j.dinero = coste
    robot.frames(2)
    assert p.j.dinero == coste and p.hon_emp(l)["nivel"] == 1


def test_los_plazos_van_antes_que_la_mejora_y_se_respetan_los_titulos(robot):
    p, l, coste = _negocio(robot)
    p.tru()["deudas"] = {l.id: 123}
    p.j.dinero = 123 + coste
    _poner(p, "mejoras_automaticas")
    robot.frames(1)
    assert p.hon_emp(l)["nivel"] == 1 and p.j.dinero == 123 + coste
    p.dia_trucos()
    assert not TM.deuda_total(p) and p.hon_emp(l)["nivel"] == 2 and p.j.dinero == 0
    p.j.dinero = 10 ** 6
    robot.frames(1)
    seguridad = p.sis.seguridad.de(l.id)
    assert seguridad["id"] == "integral"
    assert p.hon_emp(l)["nivel"] == 2 and p.j.dinero == 10 ** 6 - seguridad["precio"]
    robot.frames(2)
    assert p.j.dinero == 10 ** 6 - seguridad["precio"]
    p.j.titulos["administracion"] = {"ok": True}
    robot.frames(1)
    assert p.hon_emp(l)["nivel"] == 3


def test_un_local_propio_tiene_su_escala_sin_duplicar_mostradores_ni_tributos(robot):
    p, l, coste = _negocio(robot)
    tienda = p.lugares["tienda_paco"]
    e = p.j.locales[tienda.id] = {"modo": "propio", "nivel": 1}
    p.j.locales[l.id] = {"modo": "comprado", "nivel": 1}
    p.j.locales["bar_gaviota"] = {"modo": "tributo", "nivel": 1}
    p.j.cajas[tienda.id] = locales.coste_mejora(p, tienda, e)
    p.j.dinero = coste
    _poner(p, "mejoras_automaticas")
    assert p.hon_emp(l)["nivel"] == 2 and e["nivel"] == 2
    assert p.j.cajas[tienda.id] == 0 and p.j.dinero == 0
    assert p.j.locales[l.id]["nivel"] == p.j.locales["bar_gaviota"]["nivel"] == 1


def test_reserva_y_tope_de_caja_no_se_saltan_ni_se_recobra_dinero_marcado(robot):
    p, l, coste = _negocio(robot)
    p.j.almacenes.politicas[l.id] = {"activa": True, "reserva": 100, "tope_diario": coste - 100}
    p.j.cajas[l.id] = coste
    NL.datos(p).setdefault("cajas", {})[l.id] = coste
    _poner(p, "mejoras_automaticas")
    assert p.j.cajas[l.id] == coste and p.hon_emp(l)["nivel"] == 1
    p.j.dinero = 100
    robot.frames(1)
    assert p.j.cajas[l.id] == 100 and p.j.dinero == 0
    assert p.j.almacenes.gastos[l.id] == [p.dia, coste - 100]
    assert NL.datos(p)["cajas"][l.id] == 100


def test_no_pagar_el_siguiente_nivel_desde_una_oferta_anterior(robot):
    p, l, coste = _negocio(robot)
    antigua = menus_honrado.opciones_negocio(p, l, lambda: None)[2]
    p.j.dinero = coste
    _poner(p, "mejoras_automaticas")
    assert p.hon_emp(l)["nivel"] == 2
    assert p.hon_mejora_motivo(l) and p.hon_mejora_motivo(l) in antigua.texto
    p.j.titulos["administracion"] = {"ok": True}
    p.j.dinero = nuevo = p.hon_mejora_coste(l, p.hon_mejora(3))
    antigua.accion()
    assert p.hon_emp(l)["nivel"] == 2 and p.j.dinero == nuevo
    menus_honrado.opciones_negocio(p, l, lambda: None)[2].accion()
    robot.frames(2)
    assert p.hon_emp(l)["nivel"] == 3 and p.j.dinero == 0


def test_venta_en_mostrador_se_invierte_sin_volver_a_cobrarla(tienda):
    p, l, c = tienda
    p.j.dinero = 0
    e = p.j.locales[l.id] = {"modo": "propio", "nivel": 1}
    importe = locales.coste_mejora(p, l, e)
    assert c.negocio(l) is l
    caja = dict(ventas=importe, saldo=importe, cobrado=0)
    p.j.comercio_local.datos.setdefault("cajas", {})[l.id] = caja
    _poner(p, "mejoras_automaticas")
    assert e["nivel"] == 2 and p.j.dinero == 0
    assert caja == dict(ventas=importe, saldo=0, cobrado=importe)


def test_no_recorrer_el_catalogo_todos_los_fotogramas(robot, monkeypatch):
    p, l, coste = _negocio(robot)
    p.j.dinero = coste
    _poner(p, "mejoras_automaticas")
    antes = p.hon_emp(l)["nivel"]
    consultas = []
    actual = p.hon_mejora_motivo

    def contar(lugar):
        consultas.append(lugar.id)
        return actual(lugar)

    monkeypatch.setattr(p, "hon_mejora_motivo", contar)
    robot.frames(50)
    assert len(consultas) <= 1 and p.hon_emp(l)["nivel"] == antes == 2
