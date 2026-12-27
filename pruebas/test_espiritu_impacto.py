"""El umbral de Espíritu se decide en el impacto, antes de aprender o de noquear."""
from juego import proteccion_piezas, trucos_ajustes
from pruebas.test_182_trucos import _partida, _poner, _enemigo


def test_el_perro_policial_hostil_recibe_el_impacto_y_el_jugador_conserva_el_excedente(robot, monkeypatch):
    p = _partida(robot)
    _poner(p, "espiritu_letal", "espiritu_vampiro")
    p.tru()["espiritu"] = 260
    enemigo = p.pol_soltar_perro()
    enemigo.x, enemigo.y = p.pos()
    enemigo.x += 1
    enemigo.salud = 10000
    p.dar_arma("pistola", 10)
    p.j.arma, p.objetivo = "pistola", enemigo
    monkeypatch.setattr("juego.combate.random.random", lambda: 0.)
    p.atacar()
    assert enemigo.muerto and p.pol_perro is None
    q = _enemigo(p, *p.pos(), salud=10000)
    p.danar_persona(q, 1)
    assert q.muerto and p.tru()["espiritu"] == 260


def test_helicoptero_herido_no_rebota_el_golpe_letal(robot):
    p = _partida(robot)
    _poner(p, "espiritu_letal")
    p.tru()["espiritu"] = 100
    p.j.estrellas = 4
    p._heli_llega()
    h = p.heli["veh"]
    h.salud = 4
    p.danar_vehiculo(h, 1)
    assert h.salud == 4 and not h.muerto
    p.danar_vehiculo(h, 1, arma_jugador=True)
    assert h.muerto and h.salud == 0 and p.heli["estado"] == "cae"


def test_espiritu_letal_no_depende_del_porcentaje_que_para_el_casco(robot, monkeypatch):
    p = _partida(robot, enemigos_casco="muchos")
    _poner(p, "espiritu_letal")
    monkeypatch.setitem(proteccion_piezas.AJ.n, "casco_para_pct", 100)
    q = _enemigo(p, *p.pos(), salud=10000)
    q.casco = 80.
    p.tru()["espiritu"] = 99
    p.danar_persona(q, 1)
    assert q.salud == 10000 and q.casco == 79
    p.tru()["espiritu"] = 100
    p.danar_persona(q, 0)
    assert not q.muerto
    p.danar_persona(q, 1)
    assert q.muerto


def test_espiritu_a_cien_con_tope_mayor_no_es_ko_ni_solo_para_personas(robot, monkeypatch):
    p = _partida(robot, noquear="todos")
    _poner(p, "espiritu_letal")
    monkeypatch.setitem(trucos_ajustes.AJ.n, "espiritu_max", 300)
    x, y = p.pos()
    q = _enemigo(p, x + 1, y, salud=10000)
    p.tru()["espiritu"] = 100
    p.sis.noqueo.golpe = p.armas_d["punos"]
    p.danar_persona(q, 1)
    assert q.muerto
    v = p.crear_vehiculo("sedan", x + 20, y, 0, "enemigos")
    v.hostil, v.salud = True, 10000
    p.tru()["espiritu"] = 105
    p.danar_vehiculo(v, 1, arma_jugador=True)
    assert v.salud == 0 and v.ardiendo >= 0


def test_espiritu_casi_lleno_no_se_anuncia_cien_ni_evade_el_ko(robot):
    p = _partida(robot, noquear="todos")
    _poner(p, "espiritu_letal", "espiritu_vampiro")
    p.tru()["espiritu"] = 99.99
    assert "99.99" in p.truco_espiritu_txt().replace(",", ".")
    q = _enemigo(p, *p.pos(), salud=10)
    p.sis.noqueo.golpe = p.armas_d["punos"]
    p.danar_persona(q, 11)
    assert p.truco_espiritu() == 100 and not q.muerto and q.ko > 0
