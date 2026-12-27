"""La policía de una localidad puede salir en moto o en cuatrimoto: un campo más en el perfil de la policía del mapa,
«vehiculo», y la patrulla que sale a la calle en lo que diga su localidad, con dos agentes en la moto y en el cuatrimoto.
Sin el campo, o con «serie», todo como siempre: el coche patrulla del tipo de agente de los datos."""
import pytest

from juego import gente as G
from juego import motos, mundo as M, persecucion
from juego import policia_mapa as PM


@pytest.fixture(autouse=True)
def datos_de_serie():
    yield
    M.cargar_datos()


def _empezar(robot):
    p = robot.nueva_partida()
    for k, v in {"sucesos": False, "patrullas_calle": False, "ambulancias": False, "charla_peatones": "nada",
                 "invulnerable": True}.items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.personas = []
    p.t_poblar = 1e9
    return p


def test_el_perfil_lee_el_vehiculo_y_lo_que_no_conoce_es_lo_de_serie():
    assert PM.perfil(True)["vehiculo"] == "serie"
    assert PM.perfil(False)["vehiculo"] == "serie"
    for cual in ("patrulla", "moto", "cuatrimoto"):
        assert PM.perfil({"vehiculo": cual})["vehiculo"] == cual
    assert PM.perfil({"vehiculo": "avion"})["vehiculo"] == "serie"


def test_sin_perfil_la_patrulla_sigue_saliendo_en_el_coche():
    e = G.agentes_nivel(1)
    assert e["vehiculo"] == "patrulla"
    assert e["ocupantes"] == 2                                  # los que diga su tipo de agente
    assert G.agentes_nivel(1, perfil=PM.perfil(True))["vehiculo"] == "patrulla"
    assert G.agentes_nivel(1, perfil=PM.perfil({"vehiculo": "serie"}))["vehiculo"] == "patrulla"
    assert G.agentes_nivel(1, perfil=PM.perfil({"vehiculo": "patrulla"}))["ocupantes"] == 2


def test_en_moto_y_en_cuatrimoto_van_dos():
    moto = G.agentes_nivel(1, perfil=PM.perfil({"vehiculo": "moto"}))
    assert moto["vehiculo"] == "patrulla_moto"
    assert moto["ocupantes"] == 2
    quad = G.agentes_nivel(3, perfil=PM.perfil({"vehiculo": "cuatrimoto"}))
    assert quad["vehiculo"] == "patrulla_quad"
    assert quad["ocupantes"] == 2


def test_la_unidad_de_asalto_sale_siempre_en_su_furgon(monkeypatch):
    monkeypatch.setitem(G.POLICIA, 5, {"tipos": ["asalto"]})
    e = G.agentes_nivel(5, perfil=PM.perfil({"vehiculo": "moto"}))
    assert e["vehiculo"] == "furgon_asalto" and e["ocupantes"] == 3


def test_los_dos_vehiculos_son_de_la_policia_y_no_tocan_los_servidores():
    d = M.cargar_datos()
    mods = {v["id"]: v for v in d["vehiculos"]}
    for ident in ("patrulla_moto", "patrulla_quad"):
        v = mods[ident]
        assert v["sirena"] == "sirena" and v["trabajo"] == "vigilante" and not v["valor"] and not v.get("precio")
        assert ident in M.solo_sin_conexion(d, "vehiculos") and motos.dos_ruedas(v)
        assert ident in persecucion.vehiculos_con_radio()
    pueblos = {m["id"]: PM.perfil(m.get("policia", True))["vehiculo"] for m in d["mapas"]}
    assert pueblos["costa_dorada"] == "moto" and pueblos["valdeolmos"] == "cuatrimoto" and pueblos["puerto_bravo"] == "serie"


def test_la_opcion_y_un_servidor_dejan_el_coche(robot, monkeypatch):
    p = _empezar(robot)
    monkeypatch.setattr(p.mundo, "perfil_policia", PM.perfil({"vehiculo": "moto", "densidad": 0.5}))
    assert PM.en_la_calle(p)["vehiculo"] == "moto"
    p.cfg["policia_moto"] = False
    assert PM.en_la_calle(p)["vehiculo"] == "serie" and PM.en_la_calle(p)["densidad"] == 0.5
    p.cfg["policia_moto"] = True
    with monkeypatch.context() as m:                              # solo aquí: al cerrar la partida ya no está en un servidor
        m.setattr(p, "en_servidor", True)
        assert PM.en_la_calle(p)["vehiculo"] == "serie"


def test_la_patrulla_que_te_persigue_tambien(robot, monkeypatch):
    p = _empezar(robot)
    monkeypatch.setattr(p.mundo, "perfil_policia", PM.perfil({"vehiculo": "cuatrimoto"}))
    p.j.estrellas = 1
    antes = len(p.vehiculos)
    for _ in range(20):
        p._llegar_patrulla(*p.pos())
        if len(p.vehiculos) > antes:
            break
    v = p.vehiculos[-1]
    assert v.modelo["id"] == "patrulla_quad" and v.hostil and p.es_patrulla(v) and v.agentes["ocupantes"] == 2


def test_la_patrulla_que_sale_a_la_calle_sale_en_lo_que_diga_su_localidad(robot, monkeypatch):
    p = _empezar(robot)
    monkeypatch.setattr(p.mundo, "perfil_policia", PM.perfil({"vehiculo": "moto"}))
    v = p._crear_patrulla(*p.pos())
    assert v is not None, "no ha salido ninguna patrulla: la prueba no ha mirado lo que dice"
    assert v.modelo["id"] == "patrulla_moto"


def test_sin_decir_nada_la_patrulla_de_la_calle_sigue_siendo_el_coche(robot, monkeypatch):
    p = _empezar(robot)
    monkeypatch.setattr(p.mundo, "perfil_policia", PM.perfil(True))
    v = p._crear_patrulla(*p.pos())
    assert v is not None, "no ha salido ninguna patrulla: la prueba no ha mirado lo que dice"
    assert v.modelo["id"] == "patrulla"
