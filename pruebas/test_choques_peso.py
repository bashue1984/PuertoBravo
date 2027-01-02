"""Los choques entre vehículos (Opciones, «Choques entre vehículos»): con realista, el golpe se reparte según lo que
pesa cada uno, a quien va en moto o en bici le tiras al suelo como en un atropello y a veces te denuncia; con suave, a ti
te duele la mitad; con normal, lo de siempre. Y una bici destrozada no arde: queda hecha chatarra."""
from juego import caos
from juego import motos


def _partida(robot, choques="realista"):
    p = robot.nueva_partida()
    for k, v in dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada", choques=choques).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.personas = []
    p.t_poblar = 1e9
    return p


def _choque(p, mio, otro, vel=20.0, choques="realista", ia=None):
    """Tu vehículo «mio» a vel metros por segundo contra «otro», parado delante. Devuelve lo que pierde cada uno y tú."""
    p.cfg["choques"] = choques
    p.personas = []
    j = p.j
    j.veh = None
    j.salud = 100.0
    v = p.crear_vehiculo(mio, j.x, j.y, 0, None)
    p._subir(v, False, callar=True)
    v.rumbo, v.vel, v.t_choque = 0.0, vel, 0.0
    o = p.crear_vehiculo(otro, v.x, v.y + 2.0, 0, ia)
    o.vel = 0.0
    if ia == "trafico":
        o.ocupado = True
    p.vehiculos = [v, o]
    p.delito = lambda *a, **k: None
    sv, so, sj = v.salud, o.salud, j.salud
    p._choques_jugador(v)
    return p, v, o, sv - v.salud, so - o.salud, sj - j.salud


def test_con_normal_el_choque_es_el_de_siempre(robot):
    p = _partida(robot)
    _, _, _, mio, otro, _ = _choque(p, "camion", "sedan", 10.0, "normal")
    _, _, _, mio2, otro2, _ = _choque(p, "sedan", "sedan", 10.0, "normal")
    assert mio == mio2 and otro == otro2


def test_con_realista_el_camion_apenas_se_dana_y_el_coche_mucho_mas(robot):
    p = _partida(robot)
    _, _, _, mio, otro, _ = _choque(p, "camion", "sedan", 10.0)
    _, _, _, mio2, otro2, _ = _choque(p, "sedan", "sedan", 10.0)
    assert mio < mio2 * 0.3 and otro > otro2 * 1.5
    # y camión contra camión, lo de siempre
    _, _, _, mio3, otro3, _ = _choque(p, "camion", "camion", 10.0)
    assert mio3 == mio2 and otro3 == otro2


def test_con_realista_en_camion_no_te_haces_dano_y_en_coche_contra_un_camion_mas(robot):
    p = _partida(robot)
    *_, cuerpo_camion = _choque(p, "camion", "sedan", 20.0)
    *_, cuerpo_coche = _choque(p, "sedan", "sedan", 20.0)
    *_, cuerpo_contra = _choque(p, "sedan", "camion", 20.0)
    assert cuerpo_camion == 0 and cuerpo_coche > 0 and cuerpo_contra > cuerpo_coche


def test_con_suave_a_ti_te_duele_la_mitad(robot):
    p = _partida(robot)
    _, _, _, mio, otro, cuerpo = _choque(p, "sedan", "sedan", 40.0, "suave")
    _, _, _, mio2, otro2, cuerpo2 = _choque(p, "sedan", "sedan", 40.0, "normal")
    assert abs(mio - mio2 * 0.5) < 0.01 and otro == otro2 and abs(cuerpo - cuerpo2 * 0.5) < 0.01


def test_con_realista_a_quien_va_en_moto_le_tiras_al_suelo_y_a_veces_te_denuncia(robot, monkeypatch):
    p = _partida(robot)
    monkeypatch.setattr(motos.random, "random", lambda: 0.0)
    p, v, o, *_ = _choque(p, "sedan", "moto", 12.0, ia="trafico")
    monkeypatch.undo()
    q = next(q for q in p.personas if q.tipo == "civil")
    assert o.ia is None and not o.ocupado and o.tumbada and o.vel == 0.0
    assert q.muerto or q.estado == "atropellado"
    assert "sale despedid" in robot.dicho()
    assert any(ev["tipo"] == "denuncia" and ev["texto"] == "atropello" for ev in caos._rt(p)["pendientes"])


def test_no_siempre_te_denuncia_ni_se_cae_si_vas_despacio_o_con_normal(robot, monkeypatch):
    p = _partida(robot)
    monkeypatch.setattr(motos.random, "random", lambda: 0.99)
    p, _, o, *_ = _choque(p, "sedan", "moto", 12.0, ia="trafico")
    monkeypatch.undo()
    assert o.tumbada and not any(ev["tipo"] == "denuncia" for ev in caos._rt(p)["pendientes"])
    caos._rt(p)["pendientes"].clear()
    p, _, o, *_ = _choque(p, "sedan", "moto", 5.0, ia="trafico")
    assert not getattr(o, "tumbada", False) and o.ocupado and not p.personas
    p, _, o, *_ = _choque(p, "sedan", "moto", 12.0, "normal", ia="trafico")
    assert not getattr(o, "tumbada", False) and o.ocupado and not p.personas


def test_una_bici_destrozada_no_arde_y_una_moto_si(robot):
    p = _partida(robot, "normal")
    b = p.crear_vehiculo("bici", p.j.x + 5, p.j.y, 0, "aparcado")
    m = p.crear_vehiculo("moto", p.j.x + 8, p.j.y, 0, "aparcado")
    p.danar_vehiculo(b, 999)
    p.danar_vehiculo(m, 999)
    assert b.muerto and b.ardiendo < 0 and b not in p.vehiculos
    assert not m.muerto and m.ardiendo >= 0


def test_si_destrozas_tu_bici_te_bajas_y_queda_en_chatarra(robot):
    p = _partida(robot, "normal")
    b = p.crear_vehiculo("bici", p.j.x, p.j.y, 0, None)
    p._subir(b, False, callar=True)
    p.danar_vehiculo(b, 999)
    assert p.j.veh is None and b.muerto and b.ardiendo < 0 and "chatarra" in robot.dicho()


def _en_la_via(robot, p, modelo, choques):
    p.cfg["choques"] = choques
    j = p.j
    j.veh = None
    j.salud = 100.0
    v = p.crear_vehiculo(modelo, j.x, j.y, 0, None)
    p._subir(v, False, callar=True)
    return v


def test_con_realista_el_tranvia_es_como_un_camion_sin_tope(robot):
    p = _partida(robot)
    v = _en_la_via(robot, p, "sedan", "realista")
    antes = v.salud
    assert p.mt_tranvia(v, 22.0)
    assert antes - v.salud > 16 and p.j.salud < 100
    v = _en_la_via(robot, p, "sedan", "normal")
    assert not p.mt_tranvia(v, 22.0)


def test_con_realista_en_moto_contra_el_tranvia_te_caes(robot):
    p = _partida(robot)
    v = _en_la_via(robot, p, "moto", "realista")
    p.mt_tranvia(v, 15.0)
    assert p.j.veh is None and v.tumbada


def test_con_realista_el_tren_destroza_un_coche_y_deja_tocado_un_camion(robot):
    p = _partida(robot)
    v = _en_la_via(robot, p, "sedan", "realista")
    assert p.mt_tren(v, p.j.x + 5, p.j.y, (p.j.x, p.j.y), 17.0, "arrollado")
    assert v.salud <= 0 and p.j.salud < 100
    c = _en_la_via(robot, p, "camion", "realista")
    assert p.mt_tren(c, p.j.x + 5, p.j.y, (p.j.x, p.j.y), 17.0, "arrollado")
    assert 0 < c.salud < c.salud_max * 0.6
    c = _en_la_via(robot, p, "camion", "suave")
    assert not p.mt_tren(c, p.j.x + 5, p.j.y, (p.j.x, p.j.y), 17.0, "arrollado")


def test_con_realista_el_tren_te_arrolla_si_vas_en_bici(robot):
    p = _partida(robot)
    b = _en_la_via(robot, p, "bici", "realista")
    p.mt_tren(b, p.j.x + 5, p.j.y, (p.j.x, p.j.y), 17.0, "arrollado")
    assert p.j.veh is None and b.muerto and b.ardiendo < 0
    assert p.j.stats.get("atropellado") or "arrollado" in robot.dicho()
