"""El conductor es una persona, no una copia ni una detención automática."""
import pytest

from juego import estres_personas, expulsion_vehiculos as EV, justicia_npc as J
from juego import policia_personal as PP, vehiculos_inventario as VI
from pruebas.test_180_policia import _buscado, _en_coche
from pruebas.test_182_trucos import _poner
from pruebas.test_184_caos import _coche
from pruebas.test_cheats_justicia_npc import _base, _actor
from pruebas.test_rutinas_vehiculos import preparar


def _cerca(p, v, tipo):
    q = _actor(p, tipo)
    q.x, q.y = v.x + .5, v.y
    q.activo = True
    if tipo == "enemigo":
        q.estado, q.hostil = "ataca", True
    return q


def _conductor(p, tipo="civil"):
    v = _coche(p, ia="trafico")
    q = _cerca(p, v, tipo)
    p.personas.remove(q)
    v.conductor, v.pasajeros, q.veh = q, [q], v
    return v, q


def _ladron(p, v):
    q = _cerca(p, v, "civil")
    q.estado, q.hostil = "quieto", False
    p.cfg["sucesos"] = p.cfg["caos_peatones"] = True
    estres_personas.estado(p, q)["actitud_delito"] = "disfruta"
    return q


def test_dos_agentes_no_heredan_el_tiempo_del_coche_ni_de_los_pasos(robot, monkeypatch):
    p = _base(robot)
    v = _en_coche(p)
    _buscado(p, 1)
    agentes = [_cerca(p, v, "policia") for _ in range(2)]
    for a in agentes:
        a.t_arresto = 1.59
    llamadas = []
    monkeypatch.setattr(p, "detener", lambda: llamadas.append(True))
    p.actualizar_personas(2.)
    assert p.j.veh is None and v in p.vehiculos and not llamadas
    assert all(a.t_arresto == 0 for a in agentes)
    for a in agentes:
        a.x, a.y = p.pos()
    for _ in range(12):
        p.j.y += .05
        p.actualizar_personas(.25)
    assert not llamadas
    for _ in range(6):
        p.actualizar_personas(.25)
    assert not llamadas
    p.actualizar_personas(.25)
    assert llamadas == [True]


def test_policia_respeta_estrellas_y_no_detienen(robot):
    p = _base(robot)
    v = _en_coche(p)
    a = _cerca(p, v, "policia")
    p.actualizar_personas(.1)
    assert p.j.veh is v
    p.cfg["permitir_trucos"] = True
    _poner(p, "no_detienen")
    _buscado(p, 1)
    p.actualizar_personas(.1)
    assert p.j.veh is None
    a.x, a.y = p.pos()
    p.actualizar_personas(2.)
    assert not p.j.estrellas and not p.j.stats["detenciones"]


def test_pacifico_avisa_antes_de_sacar_y_no_esposa_al_abrir(robot):
    p = _base(robot)
    v = _en_coche(p)
    v.ventanillas = True
    a = _cerca(p, v, "policia")
    PP.marcar(p, a)
    _buscado(p, 2)
    p.actualizar_personas(19.)
    assert p.j.veh is v and a.pacifico_espera == 19.
    p.actualizar_personas(1.)
    assert p.j.veh is None and not a.hostil and not p.j.stats["detenciones"]


def test_golpe_el_agente_saca_antes_de_poner_las_esposas(robot):
    p = _base(robot)
    v = _en_coche(p)
    _buscado(p, 2)
    a = _cerca(p, v, "policia")
    p._pd_empezar(None)
    assert p.pd_activo()
    a.t_arresto = 1.59
    p.actualizar_personas(.2)
    assert p.j.veh is None and not a.t_arresto and p.pd_activo()
    assert not p.j.stats["detenciones"] and not p.transicion


@pytest.mark.parametrize("caso", ["sin_policia", "sin_busqueda", "sin_estrellas"])
def test_sin_persecucion_no_se_abre_la_puerta(robot, caso):
    p = _base(robot)
    v = _en_coche(p)
    _cerca(p, v, "policia")
    if caso != "sin_estrellas":
        _buscado(p, 1)
    if caso == "sin_busqueda":
        p.cfg["permitir_trucos"] = True
        _poner(p, "sin_busqueda")
    if caso == "sin_policia":
        p.cfg["sin_policia"] = True
    p.actualizar_personas(.1)
    assert p.j.veh is v


def test_el_enemigo_saca_pero_no_roba_un_vehiculo_de_inventario(robot):
    p = _base(robot)
    v = _en_coche(p)
    v.vehiculo_inventario = "sedan"
    q = _cerca(p, v, "enemigo")
    p.actualizar_personas(.1)
    assert p.j.veh is None and v not in p.vehiculos and q in p.personas
    assert VI.registros(p)["sedan"]["modelo"] == "sedan" and not p.j.estrellas


@pytest.mark.parametrize("caso", ["rapido", "vuelo", "lejos", "nucleo", "aliado", "parado", "red", "herido"])
def test_limites_de_la_puerta(robot, caso):
    p = _base(robot)
    v = _en_coche(p)
    q = _cerca(p, v, "enemigo")
    if caso == "rapido":
        v.vel = -10.
    elif caso == "vuelo":
        v.alt = 30.
    elif caso == "lejos":
        q.x += 7.
    elif caso == "nucleo":
        q.ficha = {"confianza": 100}
        q.hostil = False
        assert p.sis.nucleo.agregar(q)
        q.hostil = True
    elif caso == "aliado":
        q.de_banda = True
    elif caso == "red":
        v.tr_id = 15
    elif caso == "herido":
        q.ko = 4.
    p.actualizar_personas(0. if caso == "parado" else .1)
    assert p.j.veh is v


def test_policia_contra_conductor_buscado_respeta_al_pasajero(robot):
    p = _base(robot)
    v, otro = _conductor(p)
    pasajero = _cerca(p, v, "civil")
    p.personas.remove(pasajero)
    v.pasajeros.append(pasajero)
    pasajero.veh = v
    _cerca(p, v, "policia")
    p.actualizar_personas(.1)
    assert v.conductor is otro
    assert J.registrar(p, otro, p.j, testigo=True, evento="golpe")
    p.actualizar_personas(.3)
    assert not v.ocupado and v.conductor is None and otro.veh is None
    assert v.pasajeros == [pasajero] and pasajero.veh is v and pasajero not in p.personas
    assert p.personas.count(otro) == 1 and J.denunciado(p, otro) and not p.j.estrellas


@pytest.mark.parametrize("jugador", [False, True])
def test_hurto_cambia_de_manos_sin_duplicar_ni_inculpar_al_jugador(robot, jugador):
    p = _base(robot)
    v, otro = (_en_coche(p), p.j) if jugador else _conductor(p)
    q = _ladron(p, v)
    p.actualizar_personas(.1)
    assert v.conductor is q and v.pasajeros == [q] and v.ocupado
    assert q.veh is v and q not in p.personas and otro.veh is None
    assert p.personas.count(otro) == (0 if jugador else 1)
    assert not p.j.estrellas and J.denunciado(p, q)


def test_el_ladron_no_desplaza_a_un_miembro_del_nucleo(robot):
    p = _base(robot)
    v = _coche(p, ia="trafico")
    q = _cerca(p, v, "civil")
    q.ficha = {"confianza": 100}
    assert p.sis.nucleo.agregar(q)
    p.personas.remove(q)
    v.conductor, v.pasajeros, q.veh = q, [q], v
    ladron = _ladron(p, v)
    p.actualizar_personas(.1)
    assert v.conductor is q and v.pasajeros == [q] and q.veh is v
    assert ladron in p.personas and not J.denunciado(p, ladron)


def test_propietario_recupera_solo_su_coche_robado(robot):
    p, _, s, r, q, v = preparar(robot)
    v.cerrado = False
    p._subir(v, True)
    q.x, q.y = v.x, v.y
    EV.paso(p, .1, True)
    assert p.j.veh is None and not v.robado and not v.propio
    assert s.propietario(v) is r and p.personas.count(q) == 1 and not J.denunciado(p, q)


def test_enemigo_se_defiende_de_otro_conductor_sin_acusar_al_jugador(robot):
    p = _base(robot)
    v, otro = _conductor(p, "banda")
    q = _cerca(p, v, "enemigo")
    assert J.registrar(p, otro, q, testigo=True, evento="asalto")
    p.actualizar_personas(.1)
    assert otro.veh is None and p.personas.count(otro) == 1 and not v.ocupado
    assert not J.denunciado(p, q) and not p.j.estrellas
