"""Dos cuadrillas del puerto, conversación, pertenencias y prioridad del jugador."""
import copy
from types import SimpleNamespace

import pygame
import pytest

import ayudas
from juego import botin_caidos, ciclo_vida, i18n, mochila, recogida_automatica, veteranos_campanas as V
from juego.entidades import Objeto, Persona
from test_182_trucos import _partida, _poner


def _viajar(p, sitio):
    l = p.lugares[sitio]
    p.cambiar_mapa(l.mapa, l.x, l.y)
    assert p.mundo.id == l.mapa
    p._poblar()


def _puerto(robot):
    p = _partida(robot, vida_realista=False, recoger_al_pasar=False, horarios="apagado")
    _viajar(p, "pdc_salida")
    p.objetos.clear()
    return p


def _vecinos(p):
    s = p.sis.veteranos_campanas
    filas = [(s.miembro(q), q) for q in p.personas if s.miembro(q)]
    assert len(filas) == len(dict(filas))
    return dict(filas)


def _suelto(p, q, tipo="dinero", valor=9):
    o = Objeto(tipo, "Hallazgo", q.x, q.y)
    o.valor = valor
    p.objetos.append(o)
    return o


def test_dos_cuadrillas_en_sus_aceras_con_recuerdos_por_j(robot, azar_fijo):
    p = _puerto(robot)
    p._poblar()
    vecinos = _vecinos(p)
    assert set(vecinos) == set(V.VECINOS) and len(vecinos) == 4
    assert len({q.bloque for q in vecinos.values()}) == 2
    for clave, q in vecinos.items():
        grupo, nombre, _, _, _, oficio, recuerdo = V.VECINOS[clave]
        banda, sitio = V.CUADRILLAS[grupo]
        l = p.lugares[sitio]
        assert q.bloque == p.mundo.bloque(l.x, l.y) and p.mundo.transitable(q.x, q.y)
        assert q.tipo == "civil" and not q.hostil and not q.arma
        assert banda in q.nombre and nombre in q.nombre and q.ficha["oficio"] == oficio
        p.j.x, p.j.y = q.x, q.y
        robot.tecla(pygame.K_j)
        opcion = "Preguntar por los años de servicio de " + banda
        ayudas.elegir(robot, opcion)
        assert recuerdo in robot.dicho()
        confianza = q.ficha["confianza"]
        assert q.ficha["recuerdo_escuchado"] and confianza > 0
        ayudas.elegir(robot, opcion)
        assert q.ficha["confianza"] == confianza
        robot.tecla(pygame.K_ESCAPE)
        assert p.app.pila[-1] is p


@pytest.mark.parametrize("modo", ["al_pasar", "todo"])
def test_el_jugador_siempre_tiene_prioridad(robot, modo):
    p = _puerto(robot)
    q = _vecinos(p)["nela"]
    if modo == "todo":
        _poner(p, "recoger_todo")
    else:
        p.cfg["recoger_al_pasar"] = True
    o = _suelto(p, q)
    antes = p.j.dinero
    p._poblar()
    assert o in p.objetos and q.dinero == 30
    if modo == "todo":
        recogida_automatica.recoger(p)
    else:
        p.recoger(o)
    assert p.j.dinero == antes + o.valor and o not in p.objetos


def test_un_solo_bolsillo_por_hallazgo_incluso_al_volver_y_cargar(robot):
    p = _puerto(robot)
    vecinos = _vecinos(p)
    q, otro = vecinos["nela"], vecinos["bruno"]
    otro.x, otro.y = q.x + 1, q.y
    identidad = q.necesidades_id, q.ciclo_vida["id"]
    antes = p.j.dinero
    o = _suelto(p, q)
    p.objetos.append(o)
    o.canal = SimpleNamespace(parar=lambda: p.recoger(o))
    ident = next(iter(mochila.CATALOGO))
    v = p.moc_soltar(q.x, q.y, ident, True)
    p._poblar()
    p.recoger(o)
    assert o.recogido and v.recogido and o not in p.objetos and v not in p.objetos
    assert q.dinero == 39 and otro.dinero == 30 and p.j.dinero == antes
    _viajar(p, "pb_salida_campanas")
    assert not _vecinos(p)
    _viajar(p, "pdc_salida")
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    p._poblar()
    q = _vecinos(p)["nela"]
    assert (q.necesidades_id, q.ciclo_vida["id"]) == identidad
    assert q.dinero == q.tr_bolsillo["dinero"] == 39
    assert q.tr_bolsillo["objetos"] == [{"id": ident, "robado": True}]
    p.objetos.clear()
    q.muerto, q.salud = True, 0
    assert botin_caidos.soltar(p, q)
    assert not botin_caidos.soltar(p, q)
    assert [o.valor for o in p.objetos if o.tipo == "dinero"] == [39]
    assert [(o.item, o.robado) for o in p.objetos if o.tipo == "valor"] == [(ident, True)]
    assert q.dinero == 0 and not q.tr_bolsillo["objetos"]
    p._poblar()
    assert "nela" not in _vecinos(p)


def test_conserva_origen_en_entrega_aplazada(robot):
    p = _puerto(robot)
    q = _vecinos(p)["saul"]
    ident = next(iter(mochila.CATALOGO))
    p.moc_soltar(q.x, q.y, ident, True)
    p._poblar()
    ciclo_vida._guardar_botin(p, q.ciclo_vida, q=q)
    assert not p.objetos
    ciclo_vida.soltar_pendientes(p)
    ciclo_vida.soltar_pendientes(p)
    assert [(o.item, o.robado) for o in p.objetos if o.tipo == "valor"] == [(ident, True)]


def test_equipo_nativo_sin_sustituir_ni_duplicar(robot):
    p = _puerto(robot)
    q = _vecinos(p)["vera"]
    a, b = [k for k, d in p.armas_d.items() if d.get("cargador", 0)][:2]
    primero, segundo = _suelto(p, q, "arma", 2), _suelto(p, q, "arma", 5)
    primero.arma, segundo.arma = a, b
    sirve, otra = _suelto(p, q, "municion", 3), _suelto(p, q, "municion", 7)
    sirve.arma, otra.arma = a, b
    p._poblar()
    p._poblar()
    assert p.objetos == [segundo, otra]
    assert q.arma == a and q.tr_bolsillo["municion"] == 5
    q.muerto, q.salud = True, 0
    assert botin_caidos.soltar(p, q)
    assert [o.valor for o in p.objetos if getattr(o, "arma", None) == a] == [5]


def test_no_toca_misiones_duenos_terceros_ni_espacios_no_locales(robot, monkeypatch):
    p = _puerto(robot)
    q = _vecinos(p)["saul"]
    s = p.sis.veteranos_campanas
    fichado, protegido, ajeno, mision = [_suelto(p, q) for _ in range(4)]
    fichado.tag, protegido.no_auto, ajeno.propietario = "encargo", True, "alguien"
    p.mision = {"objeto": mision}
    placa = _suelto(p, q, "placa_policia")
    s.poblar()
    assert p.objetos == [fichado, protegido, ajeno, mision, placa]
    p.mision = None
    p.objetos.clear()
    imitador = Persona("civil", q.x, q.y, q.nombre)
    imitador.ficha = copy.deepcopy(q.ficha)
    p.personas.append(imitador)
    assert not s.miembro(imitador) and not s.opciones(imitador)
    o = _suelto(p, q)
    for campo, valor in (("hostil", True), ("tag", "encargo"), ("tr_robo_tomado", True), ("estado", "huye")):
        with monkeypatch.context() as m:
            m.setattr(q, campo, valor, raising=False)
            s.poblar()
            assert o in p.objetos
    for campo, valor in (("en_servidor", True), ("_combate_interior", object())):
        with monkeypatch.context() as m:
            m.setattr(p, campo, valor, raising=False)
            assert s.poblar() == () and not s.opciones(q)
    assert q.dinero == 30 and o in p.objetos


def test_catalogo_en_ingles(monkeypatch):
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
    monkeypatch.setattr(i18n, "_estado", dict(i18n._estado))
    assert i18n.cargar() == "en"
    for grupo, nombre, _, _, _, oficio, recuerdo in V.VECINOS.values():
        assert i18n.tr(oficio) != oficio and i18n.tr(recuerdo) != recuerdo
        texto = i18n.tr("{nombre}, de {grupo}. {recuerdo}")
        assert texto.format(nombre=nombre, grupo=V.CUADRILLAS[grupo][0], recuerdo=i18n.tr(recuerdo)).startswith(nombre + " from ")
