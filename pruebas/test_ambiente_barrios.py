"""El fondo de cada barrio, que se funde con el del siguiente, y el general de la localidad (ambiente_barrios.py), con los dos
motores de sonido. Se juega con fotogramas y con las opciones de Opciones, Sonido y música."""
import numpy as np
import pygame
import pytest

from ayudas.menus import cambiar_opcion
from juego import ambiente_barrios as AB, audio, config, mundo as M
from pruebas.test_171_calle import _empezar
from pruebas.test_tiroteo_caer_y_sonido import _mez_al

DT = 1 / 30


@pytest.fixture
def ajustes_de_serie():
    yield
    AB.AJ.configurar({})


def _barrio(p, sonido):
    """Te planta en un barrio con ese fondo."""
    b = next(b for b in p.mundo.barrios if b["ambiente"] == sonido)
    p.j.x, p.j.y = (b["i"][0] + 0.5) * M.B, (b["j"][0] + 0.5) * M.B
    assert p.mundo.barrio(*p.pos())["ambiente"] == sonido


def _fondos(p):
    return [c for c in p.app.mez.canales if not c.fin and c.cat == "ambiente" and c.nombre in {b["ambiente"] for b in p.mundo.barrios} and c.bucle and c.xy is None]


def _suenan(p):
    return sorted(c.nombre for c in _fondos(p))


def _jugar(robot, **opciones):
    p = _empezar(robot, **opciones)
    p.hora = 12 * 60
    _barrio(p, "amb_ciudad")
    robot.frames(int(4 / DT))
    assert _suenan(p) == ["amb_ciudad"]
    return p


def test_de_un_barrio_a_otro_los_dos_se_cruzan_y_el_de_antes_acaba(robot):
    p = _jugar(robot)
    assert p.cfg["ambiente_fundido"] == "suave"
    viejo = _fondos(p)[0]
    _barrio(p, "amb_parque")
    robot.frames(int(AB.AJ("suave") / 2 / DT))
    nuevo = next(c for c in _fondos(p) if c is not viejo)
    assert _suenan(p) == ["amb_ciudad", "amb_parque"]
    assert 0.3 < viejo.fundido < 0.7 and 0.3 < nuevo.fundido < 0.7
    # se cruzan sin bache: entre los dos suman la misma potencia que uno solo
    potencia = sum((c.gl_obj / c.vol) ** 2 for c in (viejo, nuevo))
    robot.frames(int(AB.AJ("suave") / DT))
    assert _suenan(p) == ["amb_parque"] and viejo.fin and nuevo.fundido == 1.0
    assert potencia == pytest.approx((nuevo.gl_obj / nuevo.vol) ** 2, rel=0.05)


@pytest.mark.parametrize("grado, segundos", [("golpe", 0.0), ("suave", 3.0), ("muy_suave", 8.0)])
def test_cada_grado_tarda_lo_suyo(robot, grado, segundos):
    p = _jugar(robot, ambiente_fundido=grado)
    robot.frames(int(9 / DT))
    _barrio(p, "amb_parque")
    robot.frames(2)
    if not segundos:
        assert _suenan(p) == ["amb_parque"] and _fondos(p)[0].fundido == 1.0
        return
    robot.frames(int((segundos - 0.5) / DT))
    assert len(_suenan(p)) == 2
    robot.frames(int(1 / DT))
    assert _suenan(p) == ["amb_parque"]


def test_cruzar_barrios_deprisa_no_deja_canales_y_volver_recupera_el_suyo(robot):
    p = _jugar(robot)
    ciudad = _fondos(p)[0]
    _barrio(p, "amb_parque")
    robot.frames(15)
    _barrio(p, "amb_ciudad")                                         # vuelves a medio fundido
    robot.frames(2)
    assert _fondos(p).count(ciudad) == 1 and _suenan(p) == ["amb_ciudad", "amb_parque"] and p.sis.ambiente_barrios.barrio.canal is ciudad
    for vuelta in range(6):
        for s in ("amb_parque", "amb_puerto", "amb_playa", "amb_industrial", "amb_residencial", "amb_ciudad"):
            _barrio(p, s)
            robot.frames(3)
    robot.frames(int(0.5 / DT))
    assert len(_fondos(p)) <= 1 + AB.AJ.entero("salientes")
    robot.frames(int(4 / DT))
    assert _suenan(p) == ["amb_ciudad"]


def test_en_pausa_espera_y_al_guardar_cargar_o_salir_no_queda_nada(robot):
    p = _jugar(robot)
    _barrio(p, "amb_parque")
    robot.frames(30)
    antes = {c: c.fundido for c in _fondos(p)}
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is not p
    robot.frames(200)
    assert {c: c.fundido for c in _fondos(p)} == antes               # el mundo está en pausa: ni avanza ni se pierde
    robot.app.cerrar(robot.app.pila[-1])
    robot.frames(int(4 / DT))
    assert _suenan(p) == ["amb_parque"]
    _barrio(p, "amb_ciudad")
    robot.frames(10)
    colgados = _fondos(p)
    guardado = p.a_dict()
    robot.app.empezar_partida(guardado)
    robot.frames(30)
    q = robot.p
    assert q is not p and all(c.fin for c in colgados) and len(_fondos(q)) == 1
    colgados = _fondos(q)
    robot.app.volver_al_menu()
    robot.frames(30)
    assert all(c.fin for c in colgados)


def test_monteferro_lleva_su_viento_debajo_y_calla_donde_el_barrio_ya_lo_tiene(robot):
    p = _jugar(robot)
    assert p.mundo.ambiente_general is None and p.sis.ambiente_barrios.general.canal is None
    ciudad = _fondos(p)[0]
    p.cambiar_mapa("monteferro", 100, 100)
    _barrio(p, "amb_industrial")
    robot.saltar_dialogos()
    robot.frames(int(4 / DT))
    assert ciudad.fin and _suenan(p) == ["amb_industrial", "amb_montana"]
    capa = p.sis.ambiente_barrios
    assert capa.general.canal.nombre == "amb_montana" and capa.general.canal.vol == pytest.approx(0.4 * capa.barrio.canal.vol)
    p.cfg["vol_ambiente_general"] = 0.5
    robot.frames(2)
    assert capa.general.canal.vol == pytest.approx(0.2 * capa.barrio.canal.vol)
    _barrio(p, "amb_montana")
    robot.frames(int(4 / DT))
    assert _suenan(p) == ["amb_montana"] and capa.general.canal is None      # el mismo sonido, una vez
    _barrio(p, "amb_ciudad")
    robot.frames(int(4 / DT))
    assert _suenan(p) == ["amb_ciudad", "amb_montana"]
    p.cambiar_mapa("puerto_bravo", 100, 100)
    _barrio(p, "amb_ciudad")
    robot.saltar_dialogos()
    robot.frames(int(4 / DT))
    assert _suenan(p) == ["amb_ciudad"]


def test_el_campo_de_la_localidad_aguanta_lo_que_le_echen():
    assert M.ambiente_general({}) == (None, 0.4)
    assert M.ambiente_general({"ambiente_general": " amb_mar ", "ambiente_general_volumen": 25}) == ("amb_mar", 0.25)
    for malo in ("mucho", True, None, -3, 900, [1]):
        assert M.ambiente_general({"ambiente_general": "amb_mar", "ambiente_general_volumen": malo}) == ("amb_mar", 0.4)
    assert M.ambiente_general({"ambiente_general": 7})[0] is None and M.ambiente_general({"ambiente_general": ""})[0] is None


def test_los_segundos_se_cambian_en_los_datos(robot, ajustes_de_serie):
    datos = M.cargar_datos(con_mods=False)
    assert datos["ambiente_barrios"][0]["suave"] == 3
    p = _jugar(robot)
    AB.AJ.configurar({"ambiente_barrios": [{"id": "general", "suave": 1}]})
    _barrio(p, "amb_parque")
    robot.frames(int(1.3 / DT))
    assert _suenan(p) == ["amb_parque"]
    AB.AJ.configurar({})                                             # unos datos antiguos, sin la sección
    assert AB.AJ("suave") == 3 and AB.AJ("muy_suave") == 8


def test_las_dos_opciones_estan_en_sonido_y_musica(robot):
    assert config.OPCIONES["ambiente_fundido"] == ["golpe", "suave", "muy_suave"] and config.POR_DEFECTO["vol_ambiente_general"] == 1.0
    cambiar_opcion(robot, "ambiente_fundido")
    cambiar_opcion(robot, "vol_ambiente_general")


@pytest.mark.parametrize("motor", ["clasico", "envolvente"])
def test_los_dos_motores_llevan_el_fundido(motor):
    m = audio.Mezclador(dispositivo=False) if motor == "clasico" else _mez_al(8)
    for n in ("amb_uno", "amb_dos"):
        m.registrar(n, np.full(audio.SR, 0.2, np.float32))
    uno = m.sonar("amb_uno", bucle=True, cat="ambiente", vol=0.5)
    m.actualizar(0.1)
    m.render(64)
    dos = m.sonar("amb_dos", bucle=True, cat="ambiente", vol=0.5, entrada=1.0)
    assert dos.fundido == 0.0 and dos.gl_obj == 0.0                  # entra desde el silencio
    uno.fundir(1.0, 0.0, parar=True)
    for _ in range(5):
        m.actualizar(0.1)
        m.render(64)
    assert uno.fundido == pytest.approx(0.5) and dos.fundido == pytest.approx(0.5)
    m.mundo_pausado = True
    for _ in range(20):
        m.actualizar(0.1)
    assert uno.fundido == pytest.approx(0.5) and not uno.fin
    m.mundo_pausado = False
    for _ in range(20):
        m.actualizar(0.1)
        m.render(64)
    m.actualizar(0.1)
    assert uno.fin and m.canales == [dos] and dos.fundido == 1.0
    if motor == "envolvente":
        assert not uno._src and dos._src
