"""Una baja ya retirada no tiene que producir otra asistencia ni un servicio cumplido."""
import json
from types import SimpleNamespace

import pytest

from juego import air_services as A, calle, necesidades_npc as N, recoleccion_cuerpos as R
from juego import vigilancia_bugs, trucos_mundo
from juego.entidades import Persona
from pruebas.test_182_trucos import _poner
from pruebas.test_cheats_servicios_aereos import _hospital
from pruebas.test_equipo_especial import enemigo


def _inicio(robot, monkeypatch, vuelo):
    p, _ = _hospital(robot)
    p.cfg["ambulancias"] = True
    monkeypatch.setitem(calle.AJUSTES, "ambulancia_prob", 100)
    monkeypatch.setattr(p, "_punto_llegada", lambda x, y: (x + 60, y, 0))
    _poner(p, "recoger_todo")
    if vuelo:
        _poner(p, "helicopteros_medicos")
    return p


def _aviso(p, vuelo):
    return A._state(p)["medical_request"] if vuelo else p.ambulancia


def _en_camino(p, vuelo):
    if vuelo:
        _aviso(p, True)["wait"] = 0
        A.step(p, .1)
        return A._state(p)["flights"][A.MEDICAL]
    p.ambulancia["t"] = 0
    p._ambulancia(.1)
    assert p.ambulancia["estado"] == "viene"
    return p.ambulancia


def test_sin_servicio_no_inventa_avisos_ni_necesita_vehiculos():
    p = SimpleNamespace()
    A.retirar_paciente(p, object())
    assert not vars(p)


def test_llamada_de_tierra_y_vuelo_ya_despachado_a_la_misma_persona(robot, monkeypatch):
    p = _inicio(robot, monkeypatch, True)
    q = enemigo(p, p.j.x + 135, p.j.y)
    p.herir_por_otro(q, q.salud, None)
    ficha = _en_camino(p, True)
    p.ambulancia = dict(estado="espera", t=1., x=q.x, y=q.y, veh=None, limite=150.)
    assert R.recoger(p, q)
    assert p.ambulancia is None and ficha["phase"] == "leave"
    assert not A._state(p)["medical_request"]


@pytest.mark.parametrize("vuelo", [False, True])
@pytest.mark.parametrize("fase", ["espera", "viaje", "atencion"])
def test_cancelar_sin_cura_ni_recompensa(robot, monkeypatch, vuelo, fase):
    p = _inicio(robot, monkeypatch, vuelo)
    q = enemigo(p, p.j.x + 135, p.j.y)
    p.herir_por_otro(q, q.salud, None)
    assert _aviso(p, vuelo)
    if fase != "espera":
        ficha = _en_camino(p, vuelo)
        v = ficha["veh"]
        if fase == "atencion":
            if vuelo:
                v.x, v.y = ficha["destination"]
                A.step(p, .1)
                A.step(p, 5)
                assert ficha["phase"] == "attend"
            else:
                v.x, v.y, v.vel = q.x, q.y, 0
                p._ia_ambulancia(v, 100, .1)
                assert ficha["estado"] == "atiende"
    # Tras desaparecer de la simulación normal sigue en Todos los caídos.
    p.personas.remove(q)
    avisos = []
    monkeypatch.setattr(vigilancia_bugs, "servicio_completado", lambda *args: avisos.append("premio"))
    monkeypatch.setattr(trucos_mundo, "noticia", lambda p, tipo, **kw: avisos.append(tipo))
    assert R.recoger(p, q)
    if fase == "espera":
        assert not _aviso(p, vuelo) and not p.tr_medico
    elif vuelo:
        assert ficha["phase"] == "leave" and v.volando
    else:
        assert ficha["estado"] == "se_va" and not v.sirena
    p._ambulancia(46.)
    A.step(p, 13.)
    assert p.ambulancia is None
    if fase != "espera":
        assert v not in p.vehiculos
    assert "premio" not in avisos and "noticias_medico" not in avisos


@pytest.mark.parametrize("vuelo", [False, True])
def test_recoleccion_de_incapacitado_y_segundo_aviso_tras_cargar(robot, monkeypatch, vuelo):
    p = _inicio(robot, monkeypatch, vuelo)
    q = enemigo(p)
    q.ko = 3
    assert R.recoger(p, q) and not p.ambulancia and not A._state(p)["medical_request"]
    datos = json.loads(json.dumps(N.guardar_persona(q)))
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    p.cfg["ambulancias"] = True
    p.personas.clear()
    copia = enemigo(p)
    N.cargar_persona(copia, datos)
    copia.muerto = True
    copia.cuerpo_recolectado = False  # La identidad persistente también basta por sí sola.
    assert R.tomado(p, copia)
    p.aviso_ambulancia(copia.x, copia.y)
    assert not p.ambulancia and not A._state(p)["medical_request"]


@pytest.mark.parametrize("vuelo", [False, True])
@pytest.mark.parametrize("herido", [False, True])
def test_atender_a_otra_victima_y_cancelar_solo_al_retirar_la_ultima(robot, monkeypatch, vuelo, herido):
    p = _inicio(robot, monkeypatch, vuelo)
    q = enemigo(p)
    p.herir_por_otro(q, q.salud, None)
    ficha = _en_camino(p, vuelo)
    otro = Persona("civil", q.x + 8, q.y)
    otro.muerto, otro.atrop_suelo = not herido, 5 if herido else 0
    p.personas.append(otro)
    assert R.recoger(p, q)
    assert ficha["paciente"] is otro
    assert ficha.get("phase", ficha.get("estado")) == ("arrive" if vuelo else "viene")
    for distancia, etiqueta in ((31, None), (0, "paciente_mision")):
        ajeno = Persona("civil", q.x + distancia, q.y)
        ajeno.muerto, ajeno.tag = True, etiqueta
        p.personas.append(ajeno)
    assert R.recoger(p, otro)
    assert ficha.get("phase", ficha.get("estado")) == ("leave" if vuelo else "se_va")


@pytest.mark.parametrize("vuelo", [False, True])
def test_la_recogida_no_se_lleva_tambien_las_bajas_de_otra_pelea(robot, monkeypatch, vuelo):
    p = _inicio(robot, monkeypatch, vuelo)
    q = enemigo(p)
    p.herir_por_otro(q, q.salud, None)
    ficha = _en_camino(p, vuelo)
    otro = enemigo(p, q.x + 3, q.y)
    p.herir_por_otro(otro, otro.salud, None)
    if vuelo:
        ficha.update(phase="attend", attend=0.)
        A.step(p, .1)
    else:
        ficha.update(estado="atiende", t=0.)
        p._ambulancia(.1)
    assert not R.valido(p, q) and q not in p.personas
    assert otro in p.personas and R.recoger(p, otro)
