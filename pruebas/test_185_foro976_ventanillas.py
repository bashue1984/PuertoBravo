"""Foro 976 (1.8.5): las ventanillas con Mayúsculas P (calle amortiguada, lunas tintadas, hablar por la ventanilla, la banda
que te exige bajarlas y el control policial), desarmar con la E y los puños, los atracos de noche con armas pesadas y las
teclas y los botones del mando por bloques, cada uno con su F1."""
import pygame

from juego import config, defensa, desarme, mando, teclado, ventanillas
from juego.entidades import Persona

from pruebas.test_180_vehiculos import _coche


def _partida(robot, **cfg):
    p = robot.nueva_partida()
    for k, v in dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada").items():
        p.cfg[k] = v
    for k, v in cfg.items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.personas = []
    p.t_poblar = 1e9
    return p


def _oir(robot):
    reg = robot.app.voz.registro
    out = " | ".join(reg)
    del reg[:]
    return out


def test_las_opciones_y_su_valor_de_serie():
    assert config.POR_DEFECTO["ventanillas"] == "realista" and config.OPCIONES["ventanillas"] == ["realista", "sencillo", "no"]
    assert config.POR_DEFECTO["ventanillas_amortiguar"] == "normal"
    assert config.POR_DEFECTO["desarmar"] == "normal" and config.POR_DEFECTO["atracos_noche"] == "a_veces"


def test_mayusculas_p_sube_y_baja_las_ventanillas(robot):
    p = _partida(robot)
    v = _coche(robot, p)
    assert not ventanillas.bajadas(v)
    _oir(robot)
    robot.tecla(pygame.K_p, pygame.KMOD_SHIFT)
    assert ventanillas.bajadas(v) and "Bajas las ventanillas" in _oir(robot)
    robot.tecla(pygame.K_p, pygame.KMOD_SHIFT)
    assert not ventanillas.bajadas(v) and "Subes las ventanillas" in _oir(robot)


def test_con_no_mayusculas_p_hace_lo_de_antes(robot):
    p = _partida(robot, ventanillas="no")
    v = _coche(robot, p)
    _oir(robot)
    robot.tecla(pygame.K_p, pygame.KMOD_SHIFT)
    assert not ventanillas.bajadas(v) and "pesca" in _oir(robot)


def test_una_moto_no_tiene_ventanillas(robot):
    p = _partida(robot)
    _coche(robot, p, modelo="moto")
    _oir(robot)
    robot.tecla(pygame.K_p, pygame.KMOD_SHIFT)
    assert "no tiene ventanillas" in _oir(robot)


def test_subidas_la_calle_se_oye_amortiguada(robot):
    p = _partida(robot)
    v = _coche(robot, p)
    robot.frames(2)
    assert p.mez.cabina == ventanillas.AJ("amortiguar_normal")
    v.ventanillas = True
    robot.frames(2)
    assert p.mez.cabina == 0.0
    v.ventanillas = False
    p.cfg["ventanillas_amortiguar"] = "no"
    robot.frames(2)
    assert p.mez.cabina == 0.0


def test_con_lunas_tintadas_la_banda_no_te_ve_hasta_tenerte_encima(robot):
    from juego import sistemas
    p = _partida(robot)
    v = _coche(robot, p, mejoras={"tintados": 1})
    assert sistemas.MEJORAS["tintados"]["efecto"] == "tintados"
    assert ventanillas.oculto(p)
    assert not ventanillas.ve_banda(p, 20) and ventanillas.ve_banda(p, 5)
    v.ventanillas = True
    assert not ventanillas.oculto(p) and ventanillas.ve_banda(p, 20)


def _pandillero(p, v, d=6):
    q = Persona("banda", v.x + d, v.y, "Pandillero")
    q.banda, q.arma, q.hostil, q.activo = "Los Calaveras", "pistola", True, True
    p.personas.append(q)
    return q


def test_la_banda_exige_bajar_la_ventanilla_y_si_no_dispara(robot, monkeypatch):
    p = _partida(robot)
    v = _coche(robot, p, mejoras={"tintados": 1})
    monkeypatch.setattr(ventanillas.random, "random", lambda: 0.0)
    q = _pandillero(p, v)
    s = p.sis.ventanillas
    s.t_exige = 0.0
    _oir(robot)
    s._al_tiempo(0.1, dt=0.1)
    assert s.exige is not None and "ventanilla" in _oir(robot)
    s._al_tiempo(0.1, dt=ventanillas.AJ("exige_segundos") + 1)
    assert s.exige is None and q.estado == "ataca" and q.avisado
    assert q.arma in ventanillas.AJ.lista("armas_pesadas")


def test_si_bajas_la_ventanilla_te_dejan_pasar(robot, monkeypatch):
    p = _partida(robot)
    v = _coche(robot, p, mejoras={"tintados": 1})
    monkeypatch.setattr(ventanillas.random, "random", lambda: 0.0)
    q = _pandillero(p, v)
    s = p.sis.ventanillas
    s.t_exige = 0.0
    s._al_tiempo(0.1, dt=0.1)
    assert s.exige is not None
    _oir(robot)
    robot.tecla(pygame.K_p, pygame.KMOD_SHIFT)
    assert s.exige is None and "puedes pasar" in _oir(robot) and q.estado != "ataca" and not q.hostil and q.avisado


def test_el_control_policial(robot, monkeypatch):
    p = _partida(robot)
    v = _coche(robot, p)
    monkeypatch.setattr(ventanillas.random, "random", lambda: 0.0)
    s = p.sis.ventanillas
    v.vel = 10.0
    s.t_control = 0.0
    _oir(robot)
    s._al_tiempo(0.1, dt=0.1)
    assert s.control is not None and "Control policial" in _oir(robot)
    v.vel, v.ventanillas = 0.0, True
    s._al_tiempo(0.1, dt=0.1)
    assert s.control is None and "Todo en orden" in _oir(robot) and not p.j.estrellas
    v.vel, v.ventanillas = 10.0, False
    s.t_control = 0.0
    s._al_tiempo(0.1, dt=0.1)
    assert s.control is not None
    s._al_tiempo(0.1, dt=ventanillas.AJ("control_segundos") + 1)
    assert s.control is None and "Te saltas el control" in _oir(robot)


def test_con_sencillo_no_hay_exigencias_ni_controles(robot, monkeypatch):
    p = _partida(robot, ventanillas="sencillo")
    v = _coche(robot, p, mejoras={"tintados": 1})
    monkeypatch.setattr(ventanillas.random, "random", lambda: 0.0)
    _pandillero(p, v)
    s = p.sis.ventanillas
    v.vel = 10.0
    s.t_control = 0.0
    s._al_tiempo(0.1, dt=0.1)
    assert s.exige is None and s.control is None


def test_por_la_ventanilla_se_habla_con_quien_esta_al_lado(robot):
    from juego.menus import Menu
    p = _partida(robot)
    v = _coche(robot, p)
    q = Persona("civil", v.x + 2, v.y, "Marta")
    p.personas.append(q)
    _oir(robot)
    robot.tecla(pygame.K_j)
    assert not isinstance(robot.app.pila[-1], Menu) or robot.app.pila[-1] is p      # subidas: la J de siempre
    v.ventanillas = True
    robot.tecla(pygame.K_j)
    assert robot.app.pila[-1] is not p                                              # bajadas: la conversación


def test_desarmar_con_los_punos(robot, monkeypatch):
    p = _partida(robot)
    q = Persona("enemigo", p.j.x + 1.5, p.j.y, "Atracador")
    q.arma, q.hostil, q.estado = "navaja", True, "ataca"
    p.personas.append(q)
    p.j.arma = "punos"
    monkeypatch.setattr(desarme.random, "random", lambda: 0.0)
    _oir(robot)
    robot.tecla(pygame.K_e)
    assert q.arma == "punos" and "navaja" in p.j.armas and p.j.stats.get("desarmes") == 1


def test_desarmar_que_falla_te_cuesta_un_golpe(robot, monkeypatch):
    p = _partida(robot)
    q = Persona("enemigo", p.j.x + 1.5, p.j.y, "Atracador")
    q.arma, q.hostil, q.estado = "pistola", True, "ataca"
    p.personas.append(q)
    p.j.arma = "punos"
    salud = p.j.salud
    monkeypatch.setattr(desarme.random, "random", lambda: 0.999)
    robot.tecla(pygame.K_e)
    assert q.arma == "pistola" and p.j.salud < salud


def test_la_probabilidad_sube_con_la_forma_y_el_gimnasio_y_el_gas(robot):
    p = _partida(robot)
    q = Persona("enemigo", p.j.x + 1.5, p.j.y, "Atracador")
    q.arma, q.hostil = "pistola", True
    s = p.sis.desarme
    antes = s.probabilidad(q)
    p.j.stats["boxeo"] = 5
    assert s.probabilidad(q) > antes
    q.t_gas = 5
    assert s.probabilidad(q) > antes + desarme.AJ("gas_pct") - 1
    p.cfg["desarmar"] = "no"
    p.personas.append(q)
    assert s.objetivo() is None


def test_de_noche_a_veces_un_arma_pesada(robot, monkeypatch):
    p = _partida(robot)
    monkeypatch.setattr(p, "es_noche", lambda: True)
    monkeypatch.setattr(defensa.random, "random", lambda: 0.0)
    arma, pesada = defensa.arma_atracador(p, ["navaja"])
    assert pesada and arma in defensa.AJ.lista("armas_noche")
    p.cfg["atracos_noche"] = "no"
    assert defensa.arma_atracador(p, ["navaja"]) == ("navaja", False)
    p.cfg["atracos_noche"] = "a_menudo"
    monkeypatch.setattr(p, "es_noche", lambda: False)
    assert defensa.arma_atracador(p, ["navaja"]) == ("navaja", False)


def test_las_teclas_van_por_bloques_sin_perder_ninguna():
    todas = teclado.funciones()
    bloques = teclado.por_categorias(todas)
    assert len(bloques) >= 5
    vistas = [f[0] for _, _, _, dentro in bloques for f in dentro]
    assert sorted(vistas) == sorted(f[0] for f in todas) and len(vistas) == len(set(vistas))
    assert all(que for _, _, que, _ in bloques)


def test_las_acciones_del_mando_van_por_bloques_y_con_ayuda():
    bloques = mando.por_categorias()
    vistas = [a for _, _, ids in bloques for a in ids]
    assert sorted(vistas) == sorted(mando.ACCIONES) and len(vistas) == len(set(vistas))
    assert "ventanillas" in mando.ACCIONES and mando.ACCIONES["ventanillas"][1:3] == (pygame.K_p, pygame.KMOD_SHIFT)
    assert all(mando.ayuda_accion(a) for a in mando.ACCIONES)
    assert len(mando.ayuda_accion("donde")) > len(mando.ACCIONES["donde"][0])


def test_las_opciones_del_teclado_abren_por_bloques(robot):
    from juego.menus import Menu
    from juego.menus_ajustes import opciones_teclado
    app = robot.app
    opciones_teclado(app)
    m = app.pila[-1]
    assert isinstance(m, Menu)
    textos = [o.texto for o in m.opciones]
    assert any(t.startswith("Moverse") for t in textos) and any(t.startswith("Vehículos") for t in textos)
    m.i = next(k for k, t in enumerate(textos) if t.startswith("Vehículos"))
    robot.tecla(pygame.K_RETURN)
    dentro = app.pila[-1]
    assert dentro is not m and all(o.ayuda for o in dentro.opciones)


# ---------------------------------------------------------------------- los golpes a mano contra quien va en un vehículo (issue 325)
def _pandillero_encima(p, v):
    q = Persona("banda", v.x + 1.5, v.y, "pandillero")
    q.arma, q.salud, q.banda = "navaja", 60, "Los Calaveras"
    q.activo = q.avisado = q.hostil = q.agresor = q.provocado = True
    p.personas = [q]
    return q


def _golpes(robot, p, v, n=60, vel=0.0):
    """Le lanzan n golpes seguidos: lo que baja tu salud y la del vehículo."""
    # Enganchado a la grúa no pueden quitarte el asiento antes de dar el golpe.
    # La ventanilla y el atacante conservan su comportamiento real.
    if not getattr(v, "remolcado_por", None):
        v.remolcado_por = p.crear_vehiculo("grua", v.x - 6, v.y, 0, None)
        v.remolcado_por.remolque = v
    q = _pandillero_encima(p, v)
    tuyo = suyo = 0.0
    for _ in range(n):
        p.j.salud, v.salud, v.ardiendo = 1000.0, v.salud_max, -1.0
        q.x, q.y, q.t_disparo, v.vel = v.x + 1.5, v.y, 0.0, vel
        p.actualizar_personas(0.01)
        assert p.j.veh is v
        tuyo += 1000.0 - p.j.salud
        suyo += v.salud_max - v.salud
    return tuyo, suyo


def test_dentro_del_coche_los_golpes_se_los_lleva_la_chapa(robot, monkeypatch):
    p = _partida(robot)
    assert config.POR_DEFECTO["golpes_vehiculo"] == "realista" and config.OPCIONES["golpes_vehiculo"] == list(ventanillas.GOLPES)
    v = _coche(robot, p)
    _oir(robot)
    tuyo, suyo = _golpes(robot, p, v)
    dicho = _oir(robot)
    assert tuyo == 0 and suyo > 0 and dicho.count("se los lleva la chapa") == 1      # con las ventanillas subidas, ni uno; y se explica una vez
    p.cfg["golpes_vehiculo"] = "suave"
    assert _golpes(robot, p, v)[1] < suyo                                            # el vehículo apenas lo nota
    p.cfg["golpes_vehiculo"] = "antes"
    como_a_pie = _golpes(robot, p, v)
    assert como_a_pie[0] > 0 and como_a_pie[1] == 0
    p.cfg["golpes_vehiculo"] = "realista"
    v.ventanillas = True
    bajada = _golpes(robot, p, v)
    assert 0 < bajada[0] < como_a_pie[0] and bajada[1] > 0                           # con ellas bajadas, unas veces tú y otras la puerta
    son = []
    monkeypatch.setattr(p, "son", lambda n, *a, **k: son.append(n))
    assert _golpes(robot, p, v, vel=ventanillas.AJ("golpe_kmh") / 3.6 + 1.0)[0] == 0 and "golpe_aire" in son      # en marcha no aciertan


def test_en_moto_te_alcanzan_parado_pero_no_en_marcha(robot):
    p = _partida(robot)
    v = _coche(robot, p, modelo="moto")
    tuyo, suyo = _golpes(robot, p, v)
    assert tuyo > 0 and suyo == 0
    assert _golpes(robot, p, v, vel=ventanillas.AJ("golpe_kmh") / 3.6 + 1.0)[0] == 0

def test_sin_remolque_el_mismo_agresor_puede_sacarte_del_vehiculo(robot):
    p = _partida(robot)
    v = _coche(robot, p)
    _pandillero_encima(p, v)
    assert p.j.veh is v
    p.actualizar_personas(0.01)
    assert p.j.veh is None
