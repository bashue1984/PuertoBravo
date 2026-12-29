"""La ayuda de la calle no resuelve señales marcadas ni altera la reputación del jugador."""
import copy
import json

import pytest

from juego import alianza_alienigena as A, ayuda_alienigena as AV, ciclo_vida as C
from juego import equipo_especial, flota_visitantes, necesidades_npc as N, nucleo_estado as NE
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida
from pruebas.test_alianza_alienigena import _a_pie
from pruebas.test_nave_alienigena import _campo


def calle(robot, actitud="rechaza"):
    p = _partida(robot, sucesos=True)
    _a_pie(p)
    x, y = p.mundo.punto_libre(p.j.x + 12, p.j.y)
    q = Persona("civil", x, y, "Sol")
    q.edad = 28
    p.personas.append(q)
    C.cuerpo(p, q)["estres_social"] = {"actitud_delito": actitud}
    return p, q


def test_bando_por_ultimo_acto_valido_y_migracion_sin_orden(robot):
    p = _partida(robot)
    assert not AV.bando(p) and not A.estado(p)
    A.conversion(p)
    assert not AV.bando(p)
    _a_pie(p)
    assert A.rescatar(p, "mirador_puerto")
    assert AV.bando(p) == "ayuda"
    a = A.estado(p)
    del a["bando"]
    assert AV.bando(p) == "ayuda" and "bando" not in a
    assert not A._entregar(p, "desguace") and AV.bando(p) == "ayuda"
    _a_pie(p, "desguace")
    assert A._entregar(p, "desguace") and AV.bando(p) == "captura"
    assert not A.rescatar(p, "desguace") and AV.bando(p) == "captura"
    datos = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(datos)
    p = robot.p
    assert AV.bando(p) == "captura"
    del A.estado(p)["bando"]
    assert not AV.bando(p)
    _a_pie(p, "faro")
    assert A._entregar(p, "faro") and AV.bando(p) == "captura"
    del A.estado(p)["bando"]
    assert AV.bando(p) == "captura"


@pytest.mark.parametrize("actitud,lado", [("rechaza", "ayuda"), ("disfruta", "captura")])
def test_senal_independiente_sin_desviar_baliza_ni_cobrar_favores(robot, monkeypatch, actitud, lado):
    p, q = calle(robot, actitud)
    a = A.estado(p, True)
    a["baliza"] = "desguace"
    antes = copy.deepcopy(a)
    vuelos = []
    monkeypatch.setattr(flota_visitantes, "entregar", lambda p, actor: vuelos.append(actor))
    A.paso(p, 60.)
    A.paso(p, 0.)
    assert "bando_alienigena" not in q.ciclo_vida
    A.paso(p, 4.)
    assert q.ciclo_vida["bando_alienigena"] == lado
    assert not AV.bando(p) and not NE.miembro(p, q) and not p.j.estrellas
    assert a == antes and A._pendientes(p) == list(A.TRIPULACION)
    assert not p.sis.socorro.datos().get("favores")
    datos = json.loads(json.dumps(N.guardar_persona(q)))
    dup = Persona("civil", q.x, q.y)
    N.cargar_persona(dup, datos)
    assert dup.ciclo_vida["bando_alienigena"] == lado
    A.paso(p, 60.)
    A.paso(p, 4.)
    assert vuelos == ([q] if lado == "ayuda" else [])
    assert A.rescatar(p, "mirador_puerto")
    assert NE.miembro(p, q) is (lado == "ayuda")
    _a_pie(p, "desguace")
    assert A._entregar(p, "desguace")
    assert NE.miembro(p, q) and not q.hostil


def test_coincidencia_antes_del_vuelo_y_nunca_se_repite(robot, monkeypatch):
    p, q = calle(robot)
    assert A.rescatar(p, "mirador_puerto")
    altas = []
    monkeypatch.setattr(flota_visitantes, "entregar", lambda p, q: altas.append(NE.miembro(p, q)))
    p.sis.nucleo._tiempo(0, dt=60.)
    p.sis.nucleo._tiempo(0, dt=4.)
    assert altas == [True] and NE.miembro(p, q)
    assert A.estado(p)["confianza"] == 50
    p.sis.nucleo._tiempo(0, dt=60.)
    p.sis.nucleo._tiempo(0, dt=4.)
    assert altas == [True]


def test_solo_adultos_libres_de_la_calle(robot):
    p, q = calle(robot, "disfruta")
    assert AV._libre(p, q)
    for campo, nombre in (("edad", 17), ("muerto", True), ("tag", "mision"), ("veh", object()),
                          ("dormido", True), ("estado", "ataca"), ("rehen", True)):
        previo = getattr(q, campo, None)
        setattr(q, campo, nombre)
        assert not AV._libre(p, q), campo
        setattr(q, campo, previo)
    s = p.sis.socorro.estado(True)
    s["senal"] = {"civil": equipo_especial.fuente_id(q)}
    assert not AV._libre(p, q)
    del s["senal"]
    q.ciclo_vida["confianza"] = 100
    assert p.sis.nucleo.agregar(q)
    assert not AV._libre(p, q)
    assert not q.hostil and not q.ciclo_vida.get("bando_alienigena")


def test_aviso_interrumpido_no_cambia_el_bando(robot):
    p, q = calle(robot, "disfruta")
    for obj, k, valor in ((p, "interior", p.lugares["faro"]), (p, "en_servidor", True),
                          (p, "mision", {"def": {}}), (q, "salud", 0)):
        A.paso(p, 60.)
        anterior = getattr(obj, k)
        setattr(obj, k, valor)
        A.paso(p, 4.)
        setattr(obj, k, anterior)
        A.paso(p, .1)
        assert not q.ciclo_vida.get("bando_alienigena")
    p.cfg["sucesos"] = False
    A.paso(p, 60.)
    A.paso(p, 4.)
    assert not q.ciclo_vida.get("bando_alienigena")
    assert not A.estado(p)


def test_rescate_real_sube_al_civil_vuela_y_lo_deja_en_tierra(robot):
    p = _campo(robot)
    p.cfg["sucesos"] = True
    x, y = p.pos()
    q = Persona("civil", x + 8, y, "Luz")
    q.edad = 42
    p.personas.append(q)
    C.cuerpo(p, q)["estres_social"] = {"actitud_delito": "rechaza"}
    A.paso(p, 60.)
    A.paso(p, 4.)
    assert q.ciclo_vida["bando_alienigena"] == "ayuda" and not A.estado(p)
    v = q.veh
    assert v in p.vehiculos and v.conductor is q and not p.es_mio(v)
    A.paso(p, 3.5)
    assert v.alt > 0 and v.fase == "vuelo"
    A.paso(p, 6.)
    assert not q.veh and v.alt == 0 and p.personas.count(q) == 1
    assert not p.mis_vivos() and not A.estado(p) and not p.j.estrellas
