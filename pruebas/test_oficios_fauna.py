"""Jornales y producción local, sin mezclar viveros ni atribuir ingresos ajenos."""
import json

from ayudas import elegir
from juego import ecologia_local as E, oficios_fauna as O, comercio_fauna, fenomenos_locales as FL, servicios_urbanos
from juego import almacen_industrial as A, inventario
from juego.entidades import Jugador, Persona
from juego.menus import Menu
from pruebas.test_182_trucos import _partida


def _vecino(p, nombre):
    q = Persona("civil", *p.pos(), nombre)
    q.dinero = 0
    p.personas.append(q)
    return q


def test_contratar_guardar_despedir_y_recargar(robot):
    p = _partida(robot)
    p.j.dinero = 400
    e = E.Paraje(p)
    antes = e.actual("pulpo")
    carga = O.fauna_viva.bolsa(p, "carne")
    inventario.abrir(p)
    elegir(robot, "Fauna y capturas")
    elegir(robot, "Cuadrillas de pesca")
    elegir(robot, "Pesca")
    elegir(robot, "Guardar las raciones")
    elegir(robot, "Pulpo")
    assert p.j.dinero == 400 and not carga
    O.dia(p)
    assert not carga
    p.dia += 1
    O.dia(p)
    O.dia(p)
    assert p.j.dinero == 400 - O.SALARIO
    raciones = O.catalogo_fauna.ficha(p, "pulpo")["raciones"]
    assert carga == {"pulpo": raciones}
    assert e.actual("pulpo") == antes - 1
    assert e.d["cupos"]["pulpo"] == p.dia
    j = Jugador()
    j.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert j.redes.datos == p.j.redes.datos
    elegir(robot, "Despedir")
    p.dia += 1
    O.dia(p)
    assert carga == {"pulpo": raciones} and p.j.dinero == 400 - O.SALARIO


def test_criadero_con_calendario_propio_y_cosecha_unica(robot):
    p = _partida(robot)
    p.j.dinero = 400
    e = E.Paraje(p)
    inicial = e.actual("gamba")
    e.d["reservas"] = {"costa": True}
    assert not O.contratar(e, "cria", "guardar", "tortuga")
    assert O.contratar(e, "cria", "guardar", "gamba")
    dias = p.sis.acuicultura.especie("gamba")["dias_engorde"]
    carga = O.fauna_viva.bolsa(p, "carne")
    for _ in range(dias - 1):
        p.dia += 1
        O.dia(p)
    assert not carga and p.j.dinero == 400
    p.dia += 1
    O.dia(p)
    O.dia(p)
    assert carga == {"gamba": O.catalogo_fauna.ficha(p, "gamba")["raciones"]}
    assert e.actual("gamba") == inicial and not p.sis.acuicultura.activo()
    assert p.j.dinero == 400 - O.SALARIO


def test_caza_legal_y_venta_segun_cupo_dinero_y_reserva(robot):
    p = _partida(robot, pacifismo=True)
    p.j.dinero = 0
    e = E.Paraje(p)
    assert O.contratar(e, "caza", "fabrica", "ibice")
    n = e.actual("ibice")
    p.dia += 1
    O.dia(p)
    assert e.actual("ibice") == n and not p.j.dinero
    p.j.dinero = 100
    e.d["reservas"] = {"montana": True}
    p.dia += 1
    O.dia(p)
    assert e.actual("ibice") == n and p.j.dinero == 100
    e.d["reservas"].clear()
    e.d["refugio"] = {"ibice": p.dia + 1}
    p.dia += 1
    O.dia(p)
    assert e.actual("ibice") == n and p.j.dinero == 100
    e.d["poblaciones"]["ibice"] = 1
    p.dia += 1
    O.dia(p)
    assert e.actual("ibice") == 1 and p.j.dinero == 100
    e.d["poblaciones"]["ibice"] = n
    p.dia += 1
    precio = comercio_fauna.precio(p, "ibice", "carne", "fabrica")
    O.dia(p)
    assert precio and p.j.dinero == 100 - O.SALARIO + precio * O.catalogo_fauna.ficha(p, "ibice")["raciones"]
    assert e.actual("ibice") == n - 1 and not p.j.estrellas


def test_vecinos_trabajan_y_cobran_sin_cargar_al_protagonista(robot):
    p = _partida(robot)
    antes = p.j.dinero
    muerto = _vecino(p, "Ausente")
    muerto.muerto = True
    menor = _vecino(p, "Estudiante")
    menor.edad = 14
    vecinos = [_vecino(p, n) for n in ("Mar", "Flor", "Sol")]
    O.dia(p)
    d = A.zona(p)["oficios_fauna"]
    assert {"pesca", "caza", "cria"} <= set(d["cooperativa"])
    assert sum(q.dinero > 0 for q in vecinos) == 2
    assert not muerto.dinero and not menor.dinero
    assert p.j.dinero == antes and not p.j.estrellas
    assert sum(r.get("entregadas", 0) for r in d["cooperativa"].values()) >= 2
    saldos = [q.dinero for q in vecinos]
    O.dia(p)
    assert saldos == [q.dinero for q in vecinos]


def test_otra_epoca_y_protecciones(robot):
    p = _partida(robot)
    p.j.dinero = 400
    assert not O.opciones(p, -150000000)
    e = E.Paraje(p, 410)
    assert O.contratar(e, "pesca", "guardar", "atun")
    assert not O.contratar(e, "pesca", "guardar", "ballena")
    FL.paso(e)
    assert p.j.dinero == 400 - O.SALARIO
    O.dia(p, 410)
    assert p.j.dinero == 400 - O.SALARIO
    assert O.cupo_agotado(e, "atun")
    e.d["cupos"]["perca"] = p.dia
    assert not A.zona(p).get("oficios_fauna")
    p.cfg["oficios_fauna"] = False
    FL.paso(e)
    assert not O.cupo_agotado(e, "atun") and O.cupo_agotado(e, "perca")
    O.dia(p, 410)
    assert not O.opciones(p, 410) and p.j.dinero == 400 - O.SALARIO
    p.cfg["oficios_fauna"] = True
    p.en_servidor = True
    O.dia(p, 410)
    assert not O.opciones(p, 410) and p.j.dinero == 400 - O.SALARIO


def test_turno_del_mapa_con_pieza_entera_y_menu_cerrado(robot):
    p = _partida(robot)
    p.j.dinero = 400
    e = E.Paraje(p)
    assert O.contratar(e, "pesca", "pieza", "cangrejo")
    assert not O.contratar(e, "pesca", "guardar", "atun")
    p.dia += 1
    servicios_urbanos.dia(p)
    assert O.fauna_viva.cantidad(p, "cangrejo", "pieza") == 1
    assert not O.fauna_viva.cantidad(p, "cangrejo", "carne")
    assert O.fauna_viva.despiece(p, "cangrejo")
    assert not O.fauna_viva.cantidad(p, "cangrejo", "pieza")
    assert O.fauna_viva.cantidad(p, "cangrejo", "carne") == O.catalogo_fauna.ficha(p, "cangrejo")["raciones"]
    p.app.abrir(Menu(p.app, "Campo", O.opciones(p)))
    elegir(robot, "Cuadrillas de pesca")
    vieja = next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith("Despedir"))
    p.app.cerrar()
    vieja()
    assert O._datos(e)["contratos"]["pesca"]["especie"] == "cangrejo"


def test_venta_en_el_mar_y_especies_del_vivero(robot, monkeypatch):
    p = _partida(robot)
    e = E.Paraje(p)
    acuaticas = {s["id"] for s in p.sis.acuicultura.especies()} - {"tortuga"}
    assert set(O._catalogo(e)["cria"]) == acuaticas
    monkeypatch.setattr(p.mundo, "tipo", "mar")
    assert not O._catalogo(e)["caza"]
    assert "pulpo" in O._catalogo(e)["cria"] and "carpa" not in O._catalogo(e)["cria"]
    p.j.dinero = 500
    assert O.contratar(e, "pesca", "restaurante", "pulpo")
    p.dia += 1
    O.dia(p)
    f = O.catalogo_fauna.ficha(p, "pulpo")
    assert p.j.dinero == 500 - O.SALARIO + f["raciones"] * f["precio"]
    assert dict((k, n) for k, _, n, _ in comercio_fauna.ofertas(p))["pulpo"] == f["raciones"]
