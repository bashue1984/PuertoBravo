"""Issue 141 (1.8.6): un móvil que se nota vivo: notificaciones, no leídas, Control M, desconocidos, buzón, modos y batería."""
import random

import pygame

from juego import config, movil_vivo as MV
from juego.menus import Opcion


def test_las_opciones_existen():
    assert config.POR_DEFECTO["llamadas_desconocidos"] == "si" and config.OPCIONES["llamadas_desconocidos"] == ["si", "pocas", "no"]
    assert config.POR_DEFECTO["movil_bateria"] == "avisa" and config.OPCIONES["movil_bateria"] == ["avisa", "apaga", "no"]


def test_lo_que_llega_al_movil_queda_en_notificaciones_y_control_m_lo_lee(robot):
    p = robot.nueva_partida()
    p.son("movil", cat="interfaz")
    p.decir("Te llama tu encargado: se ha acabado el pan.")
    for _ in range(20):
        robot.frames(1)
    st = p.j.movil_vivo
    assert st.notifs and "se ha acabado el pan" in st.notifs[-1]["t"] and p.sis.movil.sin_leer() == 1
    robot.app.voz.registro.clear()
    robot.tecla(pygame.K_m, pygame.KMOD_CTRL)
    assert "se ha acabado el pan" in robot.dicho() and p.sis.movil.sin_leer() == 0


def test_los_modos_cambian_el_sonido(robot):
    p = robot.nueva_partida()
    st = p.j.movil_vivo
    kw = {}
    st.modo = "no_molestar"
    p.sis.movil.al_sonar(kw)
    assert kw["vol"] == 0.0
    st.modo, kw = "vibracion", {}
    assert p.sis.movil.al_sonar(kw) in ("movil_vibra", "notificacion") and kw["vol"] <= 0.35
    st.modo, st.tono = "sonido", "timbre"
    assert p.sis.movil.al_sonar({}) == "timbre"


def test_un_desconocido_llama_y_si_no_contestas_queda_perdida_y_en_el_buzon(robot):
    p = robot.nueva_partida()
    st = p.j.movil_vivo
    p.reloj = 12 * 60
    MV.AJ.n["desconocida_pct"] = 6000
    MV.AJ.n["estafa_pct"] = 0
    try:
        for semilla in range(50):
            p.sis.movil._quizas_desconocido(random.Random(semilla))
            if st.llamada and st.llamada.get("recado"):
                break
            st.llamada = {}
    finally:
        MV.AJ.n["desconocida_pct"], MV.AJ.n["estafa_pct"] = MV.AJ._n["desconocida_pct"], MV.AJ._n["estafa_pct"]
    assert st.llamada.get("recado")
    assert any("número que no conoces" in o.texto for o in p.sis.movil.opciones_movil(Opcion, lambda: None))
    st.llamada["hasta"] = 0
    p.sis.movil._al_tiempo(0, dt=0.0)
    assert not st.llamada and int(st.perdidas) == 1 and st.buzon


def test_caer_en_una_estafa_cuesta_dinero(robot):
    p = robot.nueva_partida()
    p.j.banco = 5000
    p.j.movil_vivo.llamada = {"tipo": "estafa", "hasta": 10 ** 9}
    assert p.sis.movil.contestar() == "estafa"
    p.sis.movil.menu_estafa()
    m = robot.app.pila[-1]
    m.opciones[1].accion()
    assert p.j.banco < 5000


def test_la_bateria_se_gasta_avisa_y_con_se_apaga_no_enciende(robot):
    p = robot.nueva_partida()
    p.cfg["movil_bateria"] = "apaga"
    st = p.j.movil_vivo
    st.bateria = 21.0
    robot.app.voz.registro.clear()
    p.sis.movil.gastar(2)
    assert "poca batería" in robot.dicho()
    p.sis.movil.gastar(50)
    assert p.sis.movil.sin_bateria()
    robot.app.voz.registro.clear()
    robot.tecla(pygame.K_m)
    assert "no enciende" in robot.dicho() and robot.app.pila[-1] is p
    p.sis.movil.cargar(8)
    assert not p.sis.movil.sin_bateria()
    p.cfg["movil_bateria"] = "avisa"
    st.bateria = 0.0
    assert not p.sis.movil.sin_bateria()
