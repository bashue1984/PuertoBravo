"""Con los choques en suave nadie se cae de la moto al darle a otro vehículo; de policía, un roce con otra patrulla no es una
falta (foro 1593); y al coger la placa de un agente muerto se dice que dejará de servir, y es verdad (foro 1580)."""
import pytest

from juego import suplantacion as S, genero
from juego.agente import AJ
from test_184_policia_placa import _placa, ajustes_sup  # noqa: F401
from test_190_policia_refuerzos_traslado import _turno, datos_de_serie  # noqa: F401


def _contra(p, mio, otro, vel, ia="trafico"):
    j = p.j
    v = p.crear_vehiculo(mio, j.x, j.y, 0, None)
    p._subir(v, False, callar=True)
    v.rumbo, v.vel, v.t_choque = 0.0, vel, 0.0
    o = p.crear_vehiculo(otro, v.x, v.y + 2.0, 0, ia)
    o.vel = 0.0
    p.vehiculos = [v, o]
    p._choques_jugador(v)
    return v, o


def _moto(p):
    from juego import motos
    return next(m["id"] for m in p.datos["vehiculos"] if motos.puede_caer(m) and not m.get("electrico"))


@pytest.mark.parametrize("modo,cae", [("suave", False), ("normal", True), ("realista", True)])
def test_en_suave_nadie_se_cae_de_la_moto_al_chocar_con_otro_vehiculo(robot, modo, cae):
    p = robot.nueva_partida()
    p.cfg["choques"], p.cfg["caidas_moto"] = modo, "normal"
    v, _ = _contra(p, _moto(p), "sedan", 20.0)
    assert (p.j.veh is None) == cae and bool(getattr(v, "tumbada", False)) == cae


def test_en_suave_contra_una_pared_si_te_caes(robot):
    p = robot.nueva_partida()
    p.cfg["choques"], p.cfg["caidas_moto"] = "suave", "normal"
    v = p.crear_vehiculo(_moto(p), p.j.x, p.j.y, 0, None)
    p._subir(v, False, callar=True)
    v.vel = 20.0
    assert p.mt_caida(v, 20.0) and p.j.veh is None


@pytest.mark.parametrize("g,dice", [("h", "despedido"), ("m", "despedida")])
def test_el_tren_habla_con_el_genero_de_quien_juega(robot, g, dice):
    import inspect
    from juego import transporte
    p = robot.nueva_partida()
    fuente = inspect.getsource(transporte)
    assert "Sales despedido" not in fuente and fuente.count("Sales despedid[o|a] fuera de las vías.") == 2
    p.j.genero = genero.poner(g)
    try:
        p.decir("¡Te ha arrollado el tren! Sales despedid[o|a] fuera de las vías.")
        assert "Sales " + dice in robot.dicho()
    finally:
        genero.poner("h")


@pytest.mark.usefixtures("datos_de_serie")
def test_de_servicio_un_roce_con_otra_patrulla_no_es_falta_y_un_golpe_fuerte_si(robot):
    p = _turno(robot)
    delitos = []
    p.delito = lambda puntos, texto, **k: delitos.append(texto)
    _contra(p, "sedan", "patrulla", 5.0, "policia")
    assert not delitos and any(f in robot.dicho() for f in AJ.lista("frases_choque_leve"))
    _contra(p, "sedan", "patrulla", 15.0, "policia")
    assert delitos == ["chocar contra un coche patrulla"]


@pytest.mark.usefixtures("datos_de_serie")
def test_en_una_urgencia_o_un_traslado_no_cuenta_ni_el_golpe_fuerte(robot):
    p = _turno(robot)
    s = p.sis.policia_servicio
    assert not s.urgencia()
    p.trabajo["aviso"] = {"tipo": "persecucion", "fase": "seguir", "sospechosos": []}
    assert s.urgencia() and s.choque_perdonado(20.0) and any(f in robot.dicho() for f in AJ.lista("frases_choque_urgente"))
    p.trabajo["aviso"] = {"tipo": "temerario", "fase": "seguir", "sospechosos": []}
    assert not s.choque_perdonado(20.0)                           # solo conduce mal y vas sin sirena
    p.sirena_propia = object()
    assert s.choque_perdonado(20.0)
    p.sirena_propia = None
    p.trabajo["aviso"] = None
    s.custodia().append({"p": None, "nombre": "X", "resta": 50, "bordo": True, "aviso30": False})
    assert s.choque_perdonado(20.0)
    s.custodia().clear()


def test_sin_estar_de_servicio_chocar_con_una_patrulla_sigue_siendo_delito(robot):
    p = robot.nueva_partida()
    assert not p.sis.policia_servicio.choque_perdonado(2.0)


def test_la_placa_avisa_de_que_dejara_de_servir_y_deja_de_servir(robot, ajustes_sup):  # noqa: F811
    p = _placa(robot, ajustes_sup, placa_policia="creible")
    d = robot.dicho()
    assert "dejará de servir" in d and "entre 90 y 240 minutos" in d
    ajustes_sup["duda_creible"] = 0
    assert not p._sup_duda()
    p.sup_descubrir()
    assert p._sup_duda()
    p.sup_coger_placa(type("O", (), {"tag": {"agente": "Otro", "g": "m"}})())
    assert S.AJ.lista("frases_placa_coger_tarde")[0].split("{agente}")[1][:30] in robot.dicho()
