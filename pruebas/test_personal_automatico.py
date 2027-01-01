"""Personal real, guardados anteriores, negocios y locales sin nóminas duplicadas."""
import copy

from juego import locales, mejoras_automaticas as MA
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_mejoras_automaticas import _negocio
from pruebas.test_rehabilitacion import _fabrica


def test_guardado_anterior_nivel_cuatro_sin_esperar_a_medianoche(robot):
    p, l, _ = _negocio(robot)
    p.cfg["negocios_vida"] = True
    empresa = p.hon_emp(l)
    empresa.update(nivel=4, emp=0)
    _poner(p, "personal_automatico")
    antes = p.dia
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = p.app.partida
    l = p.lugares[l.id]
    robot.frames(1)
    e = p.j.empresa[l.id]
    assert p.dia == antes and e["encargado"] and e["emp"] == p.hon_max_empleados(e) == 5
    lista = p.j.negocios_vida.plantilla[l.id]
    assert len(lista) == 5 and all(x["n"] for x in lista)
    assert p.ingreso_negocio(l, detalle=True)[1] > 0
    encargado = p.sis.llamar_encargado.encargado(l)
    assert encargado["n"]
    MA.actualizar(p, forzar=True)
    assert all(a is b for a, b in zip(lista, p.sis.negocios.plantilla(l), strict=True))
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = p.app.partida
    robot.frames(1)
    l = p.lugares[l.id]
    assert p.sis.llamar_encargado.encargado(l) == encargado
    assert p.sis.negocios.plantilla(l) == lista


def test_nivel_nuevo_conserva_empleados_y_encargado_y_paga_una_vez(robot):
    p, l, _ = _negocio(robot)
    p.cfg["negocios_vida"] = True
    p.j.propiedades.append(l.id)
    mostrador = p.j.locales[l.id] = {"modo": "comprado", "nivel": 1, "emp": 0}
    e = p.hon_emp(l)
    vendedor = {"nombre": "Iris Costa", "rol": "encargado"}
    e.update(emp=1, antiguo_propietario=vendedor)
    original, = p.sis.negocios.plantilla(l)
    original.update(n="Vera", uid="empleada", rasgo="normal")
    p.j.dinero = 2_000_000
    p.j.titulos.update(administracion={"ok": True}, direccion={"ok": True})
    _poner(p, "personal_automatico", "mejoras_automaticas")
    assert e["nivel"] == 4 and e["encargado"] and e["antiguo_propietario"] is vendedor
    assert p.sis.llamar_encargado.encargado(l)["n"] == "Iris Costa"
    assert mostrador["emp"] == 0 and not mostrador.get("encargado")
    lista = p.sis.negocios.plantilla(l)
    assert lista[0] is original and original["uid"] == "empleada"
    assert len(lista) == e["emp"] == 5 and all(x["animo"] == x["satisfaccion"] == 100 for x in lista)
    antes = p.j.dinero
    p.dia_trucos()
    assert p.j.dinero == antes and len(lista) == 5


def test_local_propio_y_tributo(robot):
    p = _partida(robot)
    l = p.lugares["bar_puerto"]
    locales.tomar(p, l, "deuda", elegir=False)
    locales.cambiar_modo(p, l, "tributo")
    _poner(p, "personal_automatico")
    robot.frames(1)
    e = p.j.locales[l.id]
    assert not e["emp"] and not e["encargado"]
    locales.cambiar_modo(p, l, "propio")
    p._revision_titular = 0
    robot.frames(1)
    assert e["encargado"] and e["emp"] == locales.AJ.entero("empleados_max")
    assert len(p.j.negocios_vida.plantilla[l.id]) == e["emp"]
    assert p.sis.llamar_encargado.encargado(l)["n"] and locales.sueldos(p, l, e) > 0
    assert not p.j.empresa.get(l.id, {}).get("emp")


def test_restaurada_y_encargado_de_banda(robot, monkeypatch):
    p, l = _fabrica(robot)
    p.cfg["permitir_trucos"] = True
    p.j.propiedades = [l.id]
    monkeypatch.setattr(p.sis.banda_negocios, "lleva", lambda lugar: lugar is l)
    _poner(p, "personal_automatico")
    robot.frames(1)
    e = p.hon_emp(l)
    assert e["emp"] == p.hon_max_empleados(e) and not e.get("encargado")


def test_sin_permiso_sin_titular_o_cerrado_no_contrata(robot, monkeypatch):
    p, l, _ = _negocio(robot)
    e = p.hon_emp(l)
    e["nivel"] = 4
    _poner(p, "mejoras_automaticas")
    assert not e["emp"] and not e.get("encargado")
    _poner(p, "personal_automatico")
    p.cfg["permitir_trucos"] = False
    robot.frames(1)
    assert not e["emp"] and not e.get("encargado")
    p.cfg["permitir_trucos"] = True
    p.j.propiedades.clear()
    MA.actualizar(p, forzar=True)
    assert not e["emp"] and not e.get("encargado")
    p.j.propiedades.append(l.id)
    monkeypatch.setattr(p.sis.licitaciones, "precintado", lambda lugar: True)
    MA.actualizar(p, forzar=True)
    assert not e["emp"] and not e.get("encargado")
    monkeypatch.setattr(p.sis.licitaciones, "precintado", lambda lugar: False)
    monkeypatch.setattr(p.sis.herencias_hogares, "ajena", lambda lid: True)
    MA.actualizar(p, forzar=True)
    assert not e["emp"] and not e.get("encargado")


def test_se_revisa_al_reabrir_y_no_se_recorre_cada_fotograma(robot, monkeypatch):
    p, l, _ = _negocio(robot)
    e = p.hon_emp(l)
    e["nivel"] = 4
    consultas = []
    monkeypatch.setattr(MA.CU, "abierto", lambda p, k: False)
    _poner(p, "personal_automatico")
    MA.actualizar(p, forzar=True)
    assert not e["emp"] and not e.get("encargado")
    monkeypatch.setattr(MA.CU, "abierto", lambda p, k: True)
    monkeypatch.setattr(MA.pacifismo, "activo", lambda p: True)
    monkeypatch.setattr(MA.NL, "criminal", lambda p, l: True)
    MA.actualizar(p, forzar=True)
    assert not e["emp"] and not e.get("encargado")
    monkeypatch.setattr(MA.NL, "criminal", lambda p, l: False)
    originales = MA._propios
    monkeypatch.setattr(MA, "_propios", lambda p: consultas.append(p) or originales(p))
    p._revision_titular = 0
    for _ in range(30):
        MA.actualizar(p)
    assert consultas == [p] and e["emp"] == 5 and e["encargado"]
