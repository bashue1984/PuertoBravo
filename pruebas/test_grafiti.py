"""Aerosol por teclado, selección expresa, testigos y persistencia de las pintadas."""
import pygame

from ayudas import elegir
from juego import estado_redes as ER, grafiti as G, menus_juego, menus_lugar, menus_partidas as MP
from juego import mundo as M, navegacion_partida as navegacion
from juego import nucleo_estado as NE, seleccion_robo as SR
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida


def _pintor(robot, n=16):
    p = _partida(robot, sin_policia=False, caos_peatones=True, caos_vehiculos=True, fuego_amigo=False)
    p.j.redes.datos["productos"] = {"aerosol": n}
    menus_juego.menu_armas(p)
    elegir(robot, "Productos de limpieza")
    elegir(robot, "Empuñar Bote de pintura")
    assert p.j.arma == "envase_aerosol" and p.arma()["usos"] == n
    p.teletransportar(90, 90)
    return p


def _rociar(robot, p, espera=1.1):
    p.t += espera
    p.j.t_ataque = max(0, p.j.t_ataque - espera)
    robot.tecla(pygame.K_SPACE)


def _fijar(p, q):
    p.objetivo = q
    SR.anotar(p, q, "q")


def test_tos_y_defensa_solo_si_insistes(robot, monkeypatch):
    p = _pintor(robot)
    x, y = p.pos()
    q = Persona("civil", x + 1, y, "Elena")
    p.personas.append(q)
    robot.tecla(pygame.K_q, pygame.KMOD_LSHIFT)
    assert p.objetivo is q
    sonidos = []
    son = p.son
    monkeypatch.setattr(p, "son", lambda nombre, **kw: sonidos.append(nombre) or son(nombre, **kw))
    _rociar(robot, p)
    assert "tos" in sonidos and not q.hostil and q.provocado
    _rociar(robot, p, .1)
    assert p.arma()["usos"] == 15
    _rociar(robot, p, 6)
    _rociar(robot, p)
    assert not q.hostil
    _rociar(robot, p)
    assert q.hostil and q.estado == "ataca" and q.salud == 50 and p.arma()["usos"] == 12
    q.t_disparo = 0
    p.actualizar_personas(.1)
    assert q.ha_resistido and not getattr(q, "agresor", False)


def test_blanco_ausente_protegido_o_lejano_no_gasta(robot):
    p = _pintor(robot, 2)
    x, y = p.pos()
    q = Persona("aliado", x + 1, y)
    p.personas.append(q)
    _fijar(p, q)
    _rociar(robot, p)
    p.cfg["fuego_amigo"] = True
    q.ciclo_vida = {"id": "prueba"}
    p.j.comunidad.nucleo["miembros"] = {"prueba": {"id": "prueba"}}
    assert NE.miembro(p, q)
    _rociar(robot, p)
    p.j.comunidad.nucleo["miembros"].clear()
    q.tipo, q.x = "civil", x + 20
    _rociar(robot, p)
    q.x = x + 1
    p.cfg["caos_peatones"] = False
    _rociar(robot, p)
    p.cfg["caos_peatones"] = True
    p.cfg["pacifismo"] = True
    _rociar(robot, p)
    p.cfg["pacifismo"] = False
    p.personas.remove(q)
    _rociar(robot, p)
    assert p.arma()["usos"] == 2 and not getattr(q, "_pintura", None)
    assert not ER.zona(p).get("grafiti")


def test_fachada_propia_senal_publica_y_guardado(robot):
    p = _pintor(robot, 3)
    l = p.mundo.lugares["ayuntamiento"]
    p.teletransportar(l.x, l.y)
    q = Persona("policia", l.x + 1, l.y)
    p.personas.append(q)
    p.j.propiedades.append(l.id)
    _rociar(robot, p)
    assert not p.j.puntos_busqueda and "estrella azul" in G.alrededor(p, l)
    p.j.propiedades.remove(l.id)
    _rociar(robot, p)
    assert p.j.puntos_busqueda and "rayo amarillo" in G.alrededor(p, l)
    assert not getattr(q, "_pintura", None)
    p.teletransportar(90, 90)
    _rociar(robot, p)
    assert p.j.arma == "punos" and not p.j.redes.datos["productos"]["aerosol"]
    assert "señal" in G.alrededor(p)
    assert MP.escribir_ranura(p, "1") and MP.cargar(p.app, "1")
    p = p.app.partida
    assert "rayo amarillo" in G.alrededor(p, l)
    assert "señal" in G.alrededor(p)
    p.mundo = p.mapas["villaseca"]
    assert not G.alrededor(p, l)


def test_pintada_sigue_al_vehiculo_sin_danarlo(robot):
    p = _pintor(robot)
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x + 2, y, 0, "aparcado")
    estado = v.salud
    p.cfg["radar_filtro"] = "vehiculos"
    robot.tecla(pygame.K_TAB)
    assert SR.obtener_seleccion(p) is v
    _rociar(robot, p)
    assert v.salud == estado and not p.j.puntos_busqueda and "estrella azul" in p.vehiculo_estado_txt(v)
    assert p.hacer_mio(v, callar=True)
    p.personas.append(Persona("policia", x, y + 1))
    _rociar(robot, p)
    assert not p.j.puntos_busqueda and "rayo amarillo" in p.vehiculo_estado_txt(v)
    assert MP.escribir_ranura(p, "1") and MP.cargar(p.app, "1")
    p = p.app.partida
    v = next(iter(p.mis_vivos()))
    assert v.salud == estado and "rayo amarillo" in p.vehiculo_estado_txt(v)


def test_mantener_espacio_y_defensa_legitima(robot):
    p = _pintor(robot)
    x, y = p.pos()
    q = Persona("civil", x + 1, y, "Juan")
    q.agresor = True
    q.estado = "quieto"
    p.personas.extend((q, Persona("policia", x - 2, y)))
    p.cfg["radar_filtro"] = "personas"
    robot.tecla(pygame.K_TAB)
    assert SR.obtener_seleccion(p) is q
    robot.frames(68, mantener=(pygame.K_SPACE,))
    assert p.arma()["usos"] == 13 and q.hostil and not q.provocado and not p.j.puntos_busqueda


def test_pared_real_y_seleccion_de_fachada(robot):
    p = _pintor(robot)
    m = p.mundo
    x, y = next((x, y) for i in range(m.NX - 1) for j in range(m.NY - 1)
                for x, y in ((i * M.B + 8, j * M.B + M.B / 2),)
                if m.superficie(x + 2, y) == "pared")
    p.teletransportar(x, y)
    l = m.lugares["ayuntamiento"]
    SR.anotar(p, l, "tab")
    _rociar(robot, p)
    assert p.arma()["usos"] == 16
    SR.anotar(p, None, "tab")
    _rociar(robot, p)
    p.donde()
    assert "pared de la manzana" in robot.dicho() and p.arma()["usos"] == 15
    p.teletransportar(l.x, l.y)
    SR.anotar(p, l, "tab")
    _rociar(robot, p)
    assert "fachada" in G.alrededor(p, l)


def test_aparcado_ajeno_y_repintado_de_taller(robot):
    p = _pintor(robot)
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x + 2, y, 0, "aparcado")
    v.plaza = "prueba-grafiti"
    p.plazas_activas[v.plaza] = v
    SR.anotar(p, v, "tab")
    _rociar(robot, p)
    assert MP.escribir_ranura(p, "1") and MP.cargar(p.app, "1")
    p = p.app.partida
    v = p.plazas_activas["prueba-grafiti"]
    assert "estrella azul" in navegacion._vehiculo_radar(v) and not p.es_mio(v)
    p.app.pila[:] = [p]
    p.personas = []
    p._subir(v, False)
    p.j.dinero = 5000
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "taller")
    menus_lugar._taller(p, l)
    elegir(robot, "Pintar y cambiar")
    assert p.j.dinero < 5000 and not G.carroceria(v)
