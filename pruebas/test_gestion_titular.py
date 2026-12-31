"""Ajustes heredados, cobros y renovación de los servicios de las propiedades."""
from juego import mejoras_automaticas, negocios_vida, trucos
from pruebas.test_182_trucos import _partida, _poner


def test_guardado_anterior_y_decision_explicita(robot):
    p = _partida(robot)
    _poner(p, "mochila_ilimitada")
    assert not p.truco("consumibles_infinitos")
    _poner(p, "conservar_inventario", "mejoras_automaticas")
    assert not p.truco("alquiler_automatico")
    for ident in ("seguridad_automatica", "bonos_automaticos", "consumibles_infinitos"):
        assert p.truco(ident) and p.truco_guardado(ident) and trucos.puestos(p).count(ident) == 1
        p.truco_alternar(ident)
        assert not p.truco(ident) and ident not in trucos.puestos(p)
    d = p.a_dict()
    p.app.empezar_partida(d)
    p = p.app.partida
    for ident in ("seguridad_automatica", "bonos_automaticos", "consumibles_infinitos"):
        assert not p.truco_guardado(ident)
        _poner(p, ident)
        assert trucos.puestos(p).count(ident) == 1
        p.cfg["permitir_trucos"] = False
        assert not p.truco(ident)
        p.cfg["permitir_trucos"] = True


def test_sin_doble_cuota_en_los_mostradores(robot):
    p = _partida(robot, seguridad_privada=True)
    j = p.j
    j.propiedades = ["lyons_entrada", "lyons_comedor", "lyons_salon_te", "lyons_alimentacion", "lyons_wimpy"]
    j.dinero = 100000
    _poner(p, "seguridad_automatica")
    assert all(p.sis.seguridad.de(i)["id"] == "integral" for i in j.propiedades)
    assert set(j.seguridad.contratos) == {"lyons_entrada"}
    antes = j.dinero
    p.sis.seguridad._al_dia(p.dia)
    assert antes - j.dinero == p.sis.seguridad.de("lyons_entrada")["cuota"]


def test_revision_de_animo_y_reanudacion_sin_cobros_dobles(robot):
    p = _partida(robot, negocios_vida=True)
    l = p.lugares["mf_ferreteria"]
    j = p.j
    j.propiedades = [l.id]
    j.dinero = 0
    p.hon_emp(l).update(emp=1, nivel=2)
    persona = p.sis.negocios.plantilla(l)[0]
    persona["animo"] = 99
    _poner(p, "bonos_automaticos")
    assert persona["animo"] == 99
    precio = negocios_vida.AJ.entero("paga_precio")
    j.dinero = 4 * precio
    mejoras_automaticas.actualizar(p)
    assert persona["animo"] == 100 and j.dinero == 3 * precio
    mejoras_automaticas.actualizar(p, forzar=True)
    assert j.dinero == 3 * precio
    persona["animo"] = 98
    p._revision_titular = 0
    mejoras_automaticas.actualizar(p)
    assert persona["animo"] == 100 and j.dinero == 2 * precio
    p.truco_alternar("bonos_automaticos")
    persona["animo"] = 90
    mejoras_automaticas.actualizar(p, forzar=True)
    assert persona["animo"] == 90 and j.dinero == 2 * precio
