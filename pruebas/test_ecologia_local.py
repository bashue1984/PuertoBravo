"""Poblaciones, recursos y acuerdos con el poblado en las dos clases de mapa."""
import json

from ayudas import elegir
from juego import ecologia_local as E, estado_redes as ER, inventario, naturaleza
from juego.almacen_industrial import existencias
from juego.entidades import Jugador
from pruebas.test_182_trucos import _partida


def test_comercio_justo_y_registro(robot):
    p = _partida(robot)
    p.j.dinero = 1000
    p.teletransportar(*ER.punto(p, "selva"))
    inventario.abrir(p)
    elegir(robot, "Servicios urbanos, agua")
    elegir(robot, "Naturaleza y poblados")
    elegir(robot, "Selva")
    elegir(robot, "Tala de comercio justo")
    zona = E.Paraje(p)
    assert existencias(p)["madera"] == 3
    assert zona.d["bosque"] == 96
    assert zona.d["confianza"] == 1
    assert p.j.dinero == 988
    j = Jugador()
    j.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert j.redes.datos == p.j.redes.datos


def test_tala_furtiva_y_reforestacion(robot):
    p = _partida(robot)
    zona = E.Paraje(p)
    p.teletransportar(*ER.punto(p, "selva"))
    p.cfg["pacifismo"] = True
    zona.talar(True)
    assert zona.d["bosque"] == 100 and not existencias(p)
    p.cfg["pacifismo"] = False
    for i in range(5):
        zona.talar(True)
    assert zona.d["bosque"] == 0
    assert existencias(p)["madera"] == 40
    assert zona.actual("jaguar") == 0
    zona.talar(True)
    assert existencias(p)["madera"] == 40
    zona.plantar()
    assert zona.d["bosque"] > 0
    p.dia += 4
    E.dia(p)
    assert zona.actual("jaguar") == 0
    assert zona.d["bosque"] > 15


def test_vedas_y_capturas(robot):
    p = _partida(robot)
    zona = E.Paraje(p)
    p.teletransportar(*ER.punto(p, "rio"))
    zona.capturar("ballena", True)
    assert not existencias(p)
    zona.capturar("trucha", False)
    assert existencias(p)["pescado"] == 2
    zona.capturar("trucha", False)
    assert existencias(p)["pescado"] == 2
    p.teletransportar(*ER.punto(p, "costa"))
    ini = zona.actual("ballena")
    zona.capturar("ballena", False)
    p.cfg["caza_furtiva"] = "no"
    zona.capturar("ballena", True)
    assert zona.actual("ballena") == ini
    p.cfg["caza_furtiva"] = "todo"
    zona.capturar("ballena", True)
    assert zona.actual("ballena") == ini - 1
    assert existencias(p)["aceite_ballena"] == 5
    p.teletransportar(*ER.punto(p, "poblado"))
    zona.vender("aceite_ballena")
    assert existencias(p)["aceite_ballena"] == 0


def test_especies_del_tomo(robot):
    from pruebas.test_cronicas_mundo import tomo
    from pruebas.test_comunidades import elegir as menu
    p = tomo(robot)
    antes = p.pos(), p.reloj, p.dia
    menu(robot, "Roma, año")
    menu(robot, "Naturaleza y poblados")
    menu(robot, "Selva")
    menu(robot, "Censar especies")
    assert E.Paraje(p, 410).d["censos"]["selva"] == p.dia
    assert (p.pos(), p.reloj, p.dia) == antes
    assert not existencias(p)
    assert "dodo" in E.Paraje(p, 1521).fichas
    assert "mamut" in E.Paraje(p, -300000).fichas
    assert "olivo" in E.Paraje(p, 1929).fichas
    assert not {"olivo", "dodo", "mamut"}.intersection(E.Paraje(p).fichas)


def test_turnos_de_cuadrilla(robot):
    p = _partida(robot)
    p.j.dinero = 1000
    p.teletransportar(*ER.punto(p, "poblado"))
    zona = E.Paraje(p)
    zona.contratar()
    p.dia += 1
    E.dia(p)
    E.dia(p)
    assert existencias(p)["madera"] == 3
    assert existencias(p)["fibra"] == 2
    p.dia += 1
    p.cfg["servicios_urbanos"] = False
    E.dia(p)
    assert existencias(p)["madera"] == 3
    p.cfg["servicios_urbanos"] = True
    zona.contratar()
    p.dia += 1
    E.dia(p)
    assert existencias(p)["madera"] == 3


def test_encuentros_de_agua_y_cautela_tras_rescate(robot, monkeypatch):
    p = _partida(robot)
    p.teletransportar(*ER.punto(p, "costa"))
    oidos = []
    monkeypatch.setattr(p, "son", lambda sonido, **opciones: oidos.append((sonido, opciones)))
    p.sis.naturaleza._al_tiempo(dt=10000)
    assert oidos and oidos[-1][1]["cat"] == "ambiente"
    p.cfg["naturaleza_sonidos"] = "no"
    oidos.clear()
    p.sis.naturaleza._al_tiempo(dt=10000)
    assert not oidos
    paraje = E.Paraje(p)
    assert "ballena_canto" in naturaleza.ambiente(p, "costa")["sonidos"]
    for _ in range(paraje.actual("ballena")):
        paraje.capturar("ballena", True)
    assert "ballena_canto" not in naturaleza.ambiente(p, "costa")["sonidos"]
    paraje.censar("costa")
    paraje.restaurar("ballena")
    antes = paraje.actual("ballena")
    assert antes > 0
    paraje.capturar("ballena", True)
    assert paraje.actual("ballena") == antes


def test_colaborar_con_las_familias(robot):
    p = _partida(robot)
    p.teletransportar(*ER.punto(p, "poblado"))
    paraje = E.Paraje(p)
    existencias(p)["fibra"] = 2
    paraje.ayudar()
    assert existencias(p)["fibra"] == 1 and paraje.d["confianza"] == 3
    paraje.ayudar()
    assert existencias(p)["fibra"] == 1 and paraje.d["confianza"] == 3
    p.dia += 1
    paraje.ayudar()
    assert existencias(p)["fibra"] == 0 and paraje.d["confianza"] == 6
