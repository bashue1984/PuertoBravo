"""Un bono cuenta para ambos indicadores. Solo se paga al personal propio."""
import pytest

from juego import bonos_titular, locales, mejoras_automaticas as MA, negocios_vida as NV, recompra_encargado
from juego.menus import Menu
from pruebas.test_182_trucos import _partida, _poner, _elegir
from pruebas.test_bonos_titular import _plantilla


def test_dos_indicadores_un_solo_cobro_y_reanuda_por_cualquiera(robot, monkeypatch):
    p = _partida(robot, negocios_vida=True)
    l, otro = [l for l in p.lugares.values() if l.tipo == "negocio"][:2]
    p.j.propiedades = [l.id, l.id]
    a, b, c = _plantilla(p, l, 99, 100, 60)
    a["satisfaccion"], b["satisfaccion"], c["satisfaccion"] = 100, 39, 60
    ajeno, = _plantilla(p, otro, 10)
    ajeno["satisfaccion"] = 30
    precio = NV.AJ.entero("paga_precio")
    p.j.dinero = 10 * precio
    cobros, pagar = [], p.pagar
    monkeypatch.setattr(p, "pagar", lambda importe: cobros.append(importe) or pagar(importe))
    _poner(p, "bonos_automaticos")
    assert cobros == [7 * precio]  # Una, cuatro y dos. No dos por el mismo déficit.
    assert all(x["animo"] == x["satisfaccion"] == 100 for x in (a, b, c))
    assert (ajeno["animo"], ajeno["satisfaccion"]) == (10, 30)
    MA.actualizar(p, forzar=True)
    assert p.j.dinero == 3 * precio
    for campo in ("satisfaccion", "animo"):
        c[campo] = 99
        p._revision_titular = 0
        MA.actualizar(p)
        assert c["animo"] == c["satisfaccion"] == 100
    assert cobros == [7 * precio, precio, precio] and p.j.dinero == precio
    p.truco_alternar("bonos_automaticos")
    c["satisfaccion"] = 14
    MA.actualizar(p, forzar=True)
    assert c["satisfaccion"] == 14 and p.j.dinero == precio


def test_efectivo_limitado_sin_fiado_y_sin_tocar_la_caja_ni_el_banco(robot, monkeypatch):
    p = _partida(robot, negocios_vida=True)
    l = p.lugares["mf_ferreteria"]
    p.j.propiedades = [l.id]
    a, b = _plantilla(p, l, 20, 100)
    a["satisfaccion"], b["satisfaccion"] = 100, 80
    precio = NV.AJ.entero("paga_precio")
    p.j.dinero, p.j.banco, p.j.cajas[l.id] = 2 * precio, 1000, 500
    monkeypatch.setattr(p, "hon_fiar", lambda n: pytest.fail("No pedir crédito para bonificaciones"))
    _poner(p, "bonos_automaticos")
    assert (a["animo"], b["satisfaccion"]) == (40, 100)
    assert (p.j.dinero, p.j.banco, p.j.cajas[l.id]) == (0, 1000, 500)
    p.j.trucos["deudas"] = {"prueba": precio}
    p.j.dinero = 3 * precio
    MA.actualizar(p, forzar=True)
    assert p.j.dinero == 3 * precio and a["animo"] == 40
    p.j.trucos["deudas"].clear()
    MA.actualizar(p)
    assert p.j.dinero == 0 and a["animo"] == 100


def test_oficina_menu_manual_horas_extra_y_guardado(robot):
    p = _partida(robot, negocios_vida=True, trucos=False)
    l = p.lugares["mf_ferreteria"]
    p.j.propiedades = [l.id]
    p.j.dinero = 2000
    oficina = p.sis.plantilla_oficina
    oficina.contratar(l, {"n": "Iris", "g": "m", "rasgo": "normal"})
    x, = oficina.gente(l)
    assert x["satisfaccion"] == x["animo"] == 70
    x["satisfaccion"] = 49
    assert "49" in oficina.describir(x) and "49" in p.sis.negocios.plantilla_txt(l)
    precio, subida = NV.AJ.entero("paga_precio"), NV.AJ.entero("paga_animo")
    antes = p.j.dinero
    MA.actualizar(p, forzar=True)
    assert p.j.dinero == antes and x["animo"] == 70 and x["satisfaccion"] == 49
    p.app.abrir(Menu(p.app, "Plantilla", p.sis.negocios.opciones_lugar(l)))
    _elegir(robot, "Paga extra a la plantilla")
    assert p.j.dinero == antes - precio
    assert (x["animo"], x["satisfaccion"]) == (70 + subida, 49 + subida)
    recompra_encargado._animo(p, l, -1)
    assert (x["animo"], x["satisfaccion"]) == (70, 49)
    p.app.empezar_partida(p.a_dict())
    p = p.app.partida
    x, = p.sis.negocios.plantilla(p.lugares[l.id])
    assert (x["animo"], x["satisfaccion"]) == (70, 49)


def test_plantilla_antigua_y_operacion_rechazada(robot, monkeypatch):
    p = _partida(robot, negocios_vida=True)
    l = p.lugares["mf_ferreteria"]
    p.j.propiedades = [l.id]
    p.j.dinero = 1000
    a, b = _plantilla(p, l, 99, 100)
    a.pop("satisfaccion", None)
    b.pop("satisfaccion", None)
    assert NV.satisfaccion(a) == 99 and NV.satisfaccion(b) == 100
    b["satisfaccion"] = 1
    antes = dict(a), dict(b)
    monkeypatch.setattr(p, "pagar", lambda _: False)
    assert bonos_titular.bonos(p) == 0 and antes == (a, b)


def test_local_propio_con_turnos_y_sin_pago_si_lo_lleva_el_otro_titular(robot):
    p = _partida(robot, negocios_vida=True)
    l = p.lug("bar_puerto")
    p.j.dinero = 5000
    locales.tomar(p, l, "deuda", elegir=False)
    locales.cambiar_modo(p, l, "propio")
    locales.empleado(p, l, 1)
    precio = NV.AJ.entero("paga_precio")
    antes = p.j.dinero
    _poner(p, "bonos_automaticos")
    x, = p.sis.negocios.plantilla(l)
    assert x["animo"] == x["satisfaccion"] == 100
    assert p.j.dinero == antes - 2 * precio
    locales.menu_local(p, l)
    assert any("satisfacción laboral 100" in o.texto for o in p.app.pila[-1].opciones)
    p.app.cerrar(p.app.pila[-1])
    p.sis.negocios._al_dia(p.dia + 1)
    assert x["animo"] < 100 and x["satisfaccion"] == 100
    locales.cambiar_modo(p, l, "tributo")
    antes = p.j.dinero
    MA.actualizar(p, forzar=True)
    assert x["animo"] < 100 and p.j.dinero == antes
