"""1.8.5, del estudio de otros juegos accesibles: el aviso de «a tiro», la voz tras el sonido, el parte de la noche
agrupado, buscar en lo dicho, Control F7 y F8, qué puedo hacer ahora y los retos de la semana (avisos_juego.py); los
apagones y los negocios que notan el mundo (apagones.py)."""
import copy

import pygame

from juego.menus import Menu


def _enemigo(p, metros):
    e = p.crear_aliado()
    e.tipo, e.hostil = "enemigo", True
    x, y = p.pos()
    e.x, e.y = x + metros, y
    return e


def test_suena_al_entrar_y_al_salir_del_alcance_de_tu_arma(robot):
    p = robot.nueva_partida()
    p.j.armas["pistola"] = {"cargador": 12, "reserva": 0}
    p.j.arma = "pistola"
    sonidos = []
    p.son = lambda n, **kw: sonidos.append(n)
    e = _enemigo(p, 20)                                           # la pistola llega a 35
    p.sis.avisos._al_tiempo(0.1, 0.1)
    assert sonidos[-1] == "a_tiro_entra"
    e.x += 40
    p.sis.avisos._al_tiempo(0.1, 0.1)
    assert sonidos[-1] == "a_tiro_sale"
    p.cfg["aviso_a_tiro"] = False
    e.x -= 40
    n = len(sonidos)
    p.sis.avisos._al_tiempo(0.1, 0.1)
    assert len(sonidos) == n


def test_la_voz_espera_a_que_acabe_el_sonido(robot):
    p = robot.nueva_partida()
    dicho = []
    p.decir = lambda t, *a, **kw: dicho.append(t)
    p.sis.avisos.sonar_y_decir("logro", "Un logro")
    assert not dicho
    p.sis.avisos._al_tiempo(0.1, 1.0)
    assert dicho == ["Un logro"]
    del p.decir


def test_el_parte_de_la_noche_se_junta_sin_repetir_y_se_vuelve_a_oir(robot):
    p = robot.nueva_partida()
    p.voz.historial.clear()

    def medianoche():
        for t in ("Tus negocios dan 100.", "Tu banda cobra.", "Tus negocios dan 100.", "El banco te da 5."):
            p.decir(t)
    p.sis.avisos.agrupar(medianoche)
    dicho = list(p.voz.historial)
    assert p.j.avisos.parte == ["Tus negocios dan 100.", "Tu banda cobra.", "El banco te da 5."]
    assert len([t for t in dicho if "Tus negocios" in t]) == 1 and any(t.startswith("Esta noche") for t in dicho)
    assert "decir" not in vars(p)                                 # se devuelve el decir de siempre
    p.sis.avisos.menu_parte()
    assert isinstance(robot.app.pila[-1], Menu) and len(robot.app.pila[-1].opciones) == 4


def test_buscar_en_lo_dicho(robot):
    p = robot.nueva_partida()
    p.voz.historial.append("La caja de la banda tiene 300 euros.")
    p.voz.historial.append("Hace sol.")
    assert p.sis.avisos.buscar("caja") == ["La caja de la banda tiene 300 euros."]


def test_control_f7_calla_la_musica_y_el_ambiente_y_control_f8_los_devuelve(robot):
    p = robot.nueva_partida()
    p.cfg["vol_musica"], p.cfg["vol_ambiente"] = .37, .61
    robot.app.mez.vols["musica"] = p.cfg["vol_musica"]
    robot.app.mez.vols["ambiente"] = p.cfg["vol_ambiente"]
    preferencias = copy.deepcopy(p.cfg.v)
    robot.tecla(pygame.K_F7, pygame.KMOD_LCTRL)
    assert robot.app.mez.vols["musica"] == 0 and robot.app.mez.vols["ambiente"] == 0
    assert p.cfg.v == preferencias
    robot.tecla(pygame.K_F8, pygame.KMOD_LCTRL)
    assert robot.app.mez.vols["musica"] == preferencias["vol_musica"]
    assert robot.app.mez.vols["ambiente"] == preferencias["vol_ambiente"]
    assert p.cfg.v == preferencias


def test_que_puedo_hacer_ahora_y_los_retos_de_la_semana(robot):
    p = robot.nueva_partida()
    assert p.sis.avisos.ideas_txt()
    p.sis.avisos._al_dia(p.dia)
    retos = p.j.avisos.retos
    assert retos and "Retos de la semana" in p.sis.avisos.ideas_txt()
    r = retos[0]
    from juego.avisos_juego import _RETOS
    d = next(x for x in _RETOS["lista"] if x["id"] == r["id"])
    p.j.stats[d["stat"]] = int(p.j.stats.get(d["stat"], 0) or 0) + r["n"]
    dinero = p.j.dinero
    p.sis.avisos._al_dia(p.dia + 1)
    assert r["hecho"] and p.j.dinero == dinero + r["euros"]


def test_un_apagon_baja_lo_que_dan_tus_negocios_del_barrio_y_la_busqueda(robot):
    from juego import apagones
    p = robot.nueva_partida()
    l = next(x for x in p.lugares.values() if x.tipo == "negocio" and x.mapa == p.mundo.id)
    b = p.sis.apagones._barrio_de(l)
    st = p.j.apagones
    st.mapa, st.barrio, st.desde, st.hasta = p.mundo.id, b, p.dia * 1440, p.dia * 1440 + 600
    p.reloj = 60
    p.cfg["negocios_mundo"] = False
    assert p.sis.apagones.factor_negocio(l) == apagones.AJ("negocio_pct") / 100
    assert p.sis.apagones.menos_busqueda(l) == apagones.AJ.entero("menos_busqueda")
    assert "apagón" in p.sis.apagones.idea()
    p.cfg["apagones"] = False
    assert p.sis.apagones.factor_negocio(l) == 1.0


def test_los_negocios_notan_la_gente_de_la_calle(robot):
    p = robot.nueva_partida()
    l = next(x for x in p.lugares.values() if x.tipo == "negocio")
    p.mc_factor = lambda que: 1.5
    alto = p.sis.apagones.factor_negocio(l)
    p.mc_factor = lambda que: 0.5
    bajo = p.sis.apagones.factor_negocio(l)
    assert alto > 1.0 > bajo
