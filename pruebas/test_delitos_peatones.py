"""Los hurtos de la calle usan los actores, los bienes y los testigos reales."""
import pytest

from juego import caos, delitos_peatones as D, denuncias_npc, equipo_especial as E, estres_personas
from juego import justicia_npc as J, tactica, traje_sigilo_estado as sigilo, trucos_conflictos
from pruebas.test_184_caos import _coche
from pruebas.test_182_trucos import _poner
from pruebas.test_cheats_justicia_npc import _base, _actor
from pruebas.test_rutinas_vehiculos import preparar as rutina


def _preparar(p, q):
    p.cfg["sucesos"] = p.cfg["caos_peatones"] = p.cfg["coches_a_la_vista"] = True
    estres_personas.estado(p, q)["actitud_delito"] = "disfruta"
    q.tr_bolsillo = {"dinero": 15, "objetos": []}
    q.dinero = 15
    v = _coche(p, dx=4.)
    v.a_la_vista = tactica.A_LA_VISTA[0]["id"]
    return v


def _jugador(p):
    return p.j.dinero, p.j.banco, p.j.puntos_busqueda, p.j.estrellas, p.j.stats.get("ventanillas", 0)


def test_ambiente_hurta_una_vez_y_el_agente_persigue_al_autor_real(robot, monkeypatch):
    p = _base(robot)
    q = _actor(p)
    v = _preparar(p, q)
    botin = p._vista_de(v)[1]["id"]
    _actor(p, "policia", dx=8)
    antes = _jugador(p)
    monkeypatch.setattr(D.random, "random", lambda: 0.)
    trucos_conflictos.paso(p, 0)
    assert v.a_la_vista
    trucos_conflictos.paso(p, 3.)
    assert v.a_la_vista is None and q.tr_bolsillo["objetos"] == [{"id": botin, "robado": True}]
    assert q in p._agresores(q.x, q.y, 10) and J.nivel(p, q) == 1
    h, = denuncias_npc._estado(p)["hechos"]
    assert h["autor"] == E.fuente_id(q) and h["victima"] == J._identidad(p, v)
    assert "jugador" in h["testigos"] and _jugador(p) == antes
    assert not D.hurtar(p, q, v) and J.nivel(p, v) == 0
    assert len(J._estado(q)["confesables"]) == 1


def test_hurto_no_observado_no_activa_la_policia(robot):
    p = _base(robot)
    q = _actor(p)
    v = _preparar(p, q)
    p.j.x += 90
    antes = _jugador(p)
    assert D.hurtar(p, q, v)
    assert not J.denunciado(p, q) and _jugador(p) == antes
    assert not denuncias_npc._estado(p)["hechos"][0]["testigos"]
    assert not J._estado(q)["confesables"][0]["denunciado"]


def test_el_traje_oculta_al_autor_incluso_con_un_agente_cerca(robot):
    p = _base(robot)
    q = _actor(p)
    v = _preparar(p, q)
    _actor(p, "policia", dx=7)
    E.estado(q)[sigilo.ID] = {"puesto": True, "minutos": 10}
    assert D.hurtar(p, q, v) and not J.denunciado(p, q)
    assert not denuncias_npc._estado(p).get("hechos")
    assert not J._estado(q)["confesables"][0]["denunciado"]


def test_carterista_solo_apunta_a_un_delincuente_visible_y_conserva_el_dinero(robot):
    p = _base(robot)
    q = _actor(p)
    _preparar(p, q)
    otro = _actor(p, dx=4)
    otro.dinero = 70
    otro.tr_bolsillo = {"dinero": 70, "objetos": []}
    assert not D.hurtar(p, q, otro)
    assert J.registrar(p, otro, p.j, testigo=True, evento="agresion_real")
    E.estado(otro)[sigilo.ID] = {"puesto": True, "minutos": 10}
    assert not D.hurtar(p, q, otro)
    E.estado(otro)[sigilo.ID]["puesto"] = False
    antes = _jugador(p)
    assert D.hurtar(p, q, otro) and not D.hurtar(p, q, otro)
    assert q.dinero == q.tr_bolsillo["dinero"] == 45
    assert otro.dinero == otro.tr_bolsillo["dinero"] == 40
    assert _jugador(p) == antes and J.denunciado(p, q) and J.legal(p, otro, q)


def test_conductor_real_conserva_el_expediente_al_bajarse_y_puede_delinquir(robot, monkeypatch):
    p = _base(robot)
    q = _actor(p)
    v = _preparar(p, q)
    coche = _coche(p, ia="trafico", dx=2.)
    persona = E.fuente_id(q)
    p.personas.remove(q)
    q.veh, coche.conductor, coche.pasajeros = coche, q, [q]
    assert J.registrar(p, q, p.j, evento="antes", testigo=True)
    assert not D.hurtar(p, q, v)
    monkeypatch.setattr(caos, "_elegir", lambda *args: "conductor_baja")
    caos._conductor(p, coche, False)
    assert p.personas == [q] and q.veh is None and coche.conductor is None and not coche.pasajeros
    assert not D.hurtar(p, q, v)  # primero huye
    q.estado = "quieto"
    q.x, q.y = v.x + 1, v.y
    antes = _jugador(p)
    assert D.hurtar(p, q, v)
    assert E.fuente_id(q) == persona and len(J._estado(q)["confesables"]) == 2
    assert _jugador(p) == antes


@pytest.mark.parametrize("remoto", [False, True])
def test_al_tomar_el_vehiculo_no_se_duplica_ni_suplanta_al_conductor(robot, remoto):
    p = _base(robot)
    p.cfg["confirmar_robo"] = False
    q = _actor(p)
    v = _preparar(p, q)
    coche = _coche(p, ia="trafico", dx=2.)
    coche.cerrado, coche.vel = False, 0.
    p.personas.remove(q)
    q.veh, coche.conductor, coche.pasajeros = coche, q, [q]
    if remoto:
        p.cfg["permitir_trucos"] = True
        _poner(p, "entrar_en_cualquiera")
        p.objetivo = coche
    p.entrar_salir()
    assert p.j.veh is coche and q.veh is None and not coche.pasajeros and coche.conductor is None
    assert [a for a in p.personas if a.tipo == "civil"] == [q]
    q.estado = "quieto"
    q.x, q.y = v.x + 1., v.y
    antes = _jugador(p)
    assert D.hurtar(p, q, v) and _jugador(p) == antes


def test_quien_aparca_de_vuelta_a_casa_tambien_participa(robot):
    p, _, s, r, q, coche = rutina(robot)
    v = _preparar(p, q)
    q.x, q.y = coche.x, coche.y
    assert s._subir(r, q, coche)
    assert not D.hurtar(p, q, v)
    s._bajar(q, coche)
    v.x, v.y = q.x, q.y
    assert D.hurtar(p, q, v) and s.propietario(coche) is r


@pytest.mark.parametrize("motivo", ["servidor", "sin_sucesos", "familia", "menor", "nucleo", "rehabilitado",
                                    "trabajo", "posesion", "coche_propio", "ocupado", "lejos", "rechaza"])
def test_no_atribuye_delitos_ni_transfiere_bienes_si_no_corresponde(robot, monkeypatch, motivo):
    p = _base(robot)
    q = _actor(p)
    v = _preparar(p, q)
    antes = _jugador(p)
    if motivo == "servidor":
        monkeypatch.setattr(p, "en_servidor", True)
    elif motivo == "sin_sucesos":
        p.cfg["sucesos"] = False
    elif motivo == "familia":
        q._familia_id = "padre"
    elif motivo == "menor":
        q.edad = 17
    elif motivo == "nucleo":
        monkeypatch.setattr(D.nucleo_estado, "estate", lambda partida, actor: actor is q)
    elif motivo == "rehabilitado":
        J._estado(q, True)["custodia"] = {"fase": "libre", "rehabilitado": True}
    elif motivo == "trabajo":
        v.de_trabajo = True
    elif motivo == "posesion":
        monkeypatch.setattr(D.posesion_estado, "dirigido", lambda partida, actor: actor is q)
    elif motivo == "coche_propio":
        v.propio = True
    elif motivo == "ocupado":
        v.ocupado = True
    elif motivo == "lejos":
        q.x += 30
    elif motivo == "rechaza":
        estres_personas.estado(p, q)["actitud_delito"] = "rechaza"
    assert not D.hurtar(p, q, v)
    assert v.a_la_vista and not q.tr_bolsillo["objetos"] and not J.denunciado(p, q)
    assert _jugador(p) == antes
