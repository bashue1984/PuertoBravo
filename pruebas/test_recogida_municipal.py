"""Turnos y recogidas municipales con la planta real y guardado entre jornadas."""
import json

from ayudas import al_juego, elegir
from juego import conservacion_urbana as CU, cubos_edificios as CE, reciclaje_local as R
from juego import menus_trucos, prestigio_vivo, saneamiento as S, servicios_urbanos
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_saneamiento import _ir, _vehiculo


def test_turno_en_camion_y_recuperacion_en_la_planta(robot):
    p = _partida(robot, servicios_urbanos=True)
    p.mision = p.trabajo = None
    _vehiculo(p, "fl_basura")
    S.empezar(p, "basura")
    t = p.trabajo
    for _ in range(12):
        if not t["ruta"]:
            break
        _ir(p, S._destino(t))
        assert S.usar(p, "fl_basura")
        assert not S.descargar(p, t)
    assert not t["ruta"] and sum(t["clasificacion"].values()) == t["hecho"]
    assert all(t["clasificacion"].values())
    d = R.estado(p)
    assert not d["vertedero"] and not d["lotes"]
    _ir(p, "vertedero")
    assert S.usar(p, "fl_basura") and t["descargado"] and not p.trabajo
    assert not S.descargar(p, t) and d["vertedero"] == t["clasificacion"]["resto"]
    menus_trucos.menu_principal(p)
    elegir(robot, "Servicios urbanos y tecnología")
    elegir(robot, "Sin vertedero")
    assert p.truco("reciclaje_total") and p.trucos_marcada()
    al_juego(robot)
    p.j.ciudadania = 20
    S.abrir(p)
    elegir(robot, "Centro de reciclaje")
    elegir(robot, "Recuperar el contenido")
    assert d["rescate"] == t["clasificacion"]["resto"] and not d["vertedero"]
    assert p.j.ciudadania == 21


def test_prestigio_de_la_recogida_automatica_se_conserva_al_cargar(robot):
    p = _partida(robot, servicios_urbanos=True)
    _poner(p, "reciclaje_total")
    p.j.ciudadania = 15
    p.dia += 1
    servicios_urbanos.dia(p)
    rescatado = CE._estado(p)["entrega"]["resto"]
    assert R.estado(p)["rescate"] == rescatado > 0 and p.j.ciudadania == 16
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    assert p.truco("reciclaje_total")
    CE.dia(p)
    R.dia(p)
    assert R.estado(p)["rescate"] == rescatado and p.j.ciudadania == 16
    p.dia += 1
    servicios_urbanos.dia(p)
    assert p.j.ciudadania == 17 and not R.estado(p)["vertedero"]


def test_la_buena_obra_respeta_el_tope_elegido(robot):
    p = _partida(robot, servicios_urbanos=True, prestigio_tope="sin_tope")
    _poner(p, "reciclaje_total")
    p.j.ciudadania = 100
    assert R.entregar(p, resto=3)
    assert 100 < prestigio_vivo.valor(p) <= 101
    p.cfg["prestigio_tope"] = "cien"
    assert R.entregar(p, resto=1)
    assert prestigio_vivo.valor(p) == 100 and R.estado(p)["rescate"] == 4


def test_solo_reconstruir_calzada_derruida_da_aridos(robot):
    p = _partida(robot, servicios_urbanos=True, conservacion_urbana=True)
    assert R.entregar(p, resto=30)
    for dano in (35, 100):
        assert CU.desgaste(p, "calzada", dano, "uso") == dano
        assert CU.reparar(p, "calzada") == dano
        assert not CU.reparar(p, "calzada")
    p.dia += 365
    R.dia(p)
    assert R.estado(p)["materiales"] == {"piedra": 1}
    assert R.estado(p)["vertedero"] == 30
