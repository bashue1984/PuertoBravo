"""Las tripulaciones piratas (tripulacion_pirata, piratas): entrar, los tres golpes, el reparto, la guardia costera, subir, irse y entregarlos."""
import json
import random

import pygame
import pytest

from ayudas.menus import cambiar_opcion
from editor import esquema
from juego import config, menus_lugar, mundo as M, opciones_dep, piratas_datos as PD, piratas_golpes as G, piratas_menus as PM
from juego.menus import Menu

AJ, AJG = PD.AJ, PD.AJG


def embarca(p, x=4000, y=2600):
    p.cambiar_mapa("alta_mar", x, y)
    v = p.crear_vehiculo("lancha_rapida", x, y, 0, None)
    v.propio, v.rumbo = True, 180.0
    p._subir(v, False, callar=True)
    p.t_evento = 1e9
    st = p.j.mar_abierto
    st.fuerza, st.viene = 0, {"cuando": p.dia * 1440 + p.reloj + 900, "fuerza": 0}
    p.evento = None
    return v


@pytest.fixture
def p(robot):
    return robot.nueva_partida()


@pytest.fixture
def s(p):
    """Dentro de la tripulación, en alta mar, sin nada entre manos."""
    embarca(p)
    s = p.sis.piratas
    s.entrar()
    return s


def a_su_lado(p, b, vel=0.0):
    p.j.veh.x, p.j.veh.y, p.j.veh.vel = b.x + 3, b.y, vel


def elige(robot, empieza):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu), robot.dicho()
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto.startswith(empieza))
    robot.tecla(pygame.K_RETURN)


# ====================================================================== entrar
def test_de_la_taberna_a_la_tripulacion(robot, p, monkeypatch):
    """El camino entero: la ronda, la cala, el capitán, la prueba en el mar y el patio."""
    s = p.sis.piratas
    p.j.dinero = 1000
    taberna = p.lug("taberna_puerto")
    assert not s.deja_atracar()
    op = s.opciones_lugar(taberna)[0]
    monkeypatch.setattr(random, "random", lambda: 0.99)
    op.accion()
    assert not s.st().contacto and p.j.dinero == 940
    op.accion()
    assert "Hoy ya has invitado" in robot.dicho() and p.j.dinero == 940
    p.dia += 1
    monkeypatch.setattr(random, "random", lambda: 0.0)
    op.accion()
    assert s.st().contacto and "Isla Ceniza" in robot.dicho() and not s.opciones_lugar(taberna)
    monkeypatch.undo()
    v = embarca(p, 1300, 1560)
    menus_lugar.lugar(p, p.lug("am_cala"))
    assert isinstance(robot.app.pila[-1], Menu)                  # ya dejan atracar
    robot.tecla(pygame.K_ESCAPE)
    PM.patio(s)
    elige(robot, "Decir que quieres entrar")
    assert s.st().prueba and "fardos" in robot.dicho()
    while robot.app.pila[-1] is not p:
        robot.app.cerrar(robot.app.pila[-1])
    v.x, v.y = 4000, 2600
    robot.frames(2)
    assert isinstance(s.golpe, G.Rescate) and s.golpe.prueba and p.gps
    for _ in range(8):
        if s.golpe is None:
            break
        a_su_lado(p, s.golpe.cerca())
        robot.frames(2)
    assert s.golpe is None and s.st().encima and not s.st().nombre
    PM.patio(s)
    elige(robot, "Enseñar lo que has recogido")
    assert s.dentro() and s.rango()["id"] == "grumete" and not s.st().encima and "grumete" in robot.dicho()


def test_sin_conocer_a_nadie_no_se_atraca(robot, p):
    embarca(p, 1300, 1560)
    menus_lugar.lugar(p, p.lug("am_cala"))
    assert "dan el alto" in robot.dicho() and robot.app.pila[-1] is p


def test_la_tripulacion_cambia_entre_partidas(p):
    s = p.sis.piratas
    vistas = set()
    for semilla in range(20):
        p.j.semilla = semilla
        assert s.tripulacion() == s.tripulacion()
        vistas.add(s.tripulacion()["id"])
    assert len(vistas) >= 3


def test_con_placa_no_te_quieren(p):
    s = p.sis.piratas
    p.es_agente = lambda: True
    assert "placa" in s.motivo_no() and "placa" in s.pedir_prueba() and not s.st().prueba


# ====================================================================== los golpes
def test_abordaje_al_costado_y_por_las_buenas(robot, s, monkeypatch):
    p = s.p
    g = s.empezar_golpe("abordaje")
    b = g.b
    xy = (b.x, b.y)
    robot.frames(30)
    assert (b.x, b.y) != xy and p.gps.get("sigue") is b and "iguala la velocidad" in robot.dicho()
    monkeypatch.setattr(random, "random", lambda: 0.0)
    a_su_lado(p, b, b.vel + 15)
    g.paso(0.1)
    assert "frena un poco" in robot.dicho()
    for _ in range(30):
        a_su_lado(p, b, b.vel)
        if robot.app.pila[-1] is not p:
            break
        g.paso(0.1)
    elige(robot, "Por las buenas")
    st = s.st()
    assert s.golpe is None and st.encima["valor"] > 0 and st.golpes == {"abordaje": 1} and st.lealtad > AJ("lealtad_inicio") and st.meritos > 0


def test_dejarles_ir_lo_agradecen_los_vecinos_y_no_la_tripulacion(robot, s):
    g = s.empezar_golpe("abordaje")
    antes, lealtad = s.j.ciudadania, s.st().lealtad
    g.decidir()
    elige(robot, "Dejarles ir")
    assert s.j.ciudadania > antes and s.st().lealtad < lealtad and not s.st().encima


@pytest.mark.parametrize("bien", [True, False])
def test_el_asalto_de_oido(robot, s, monkeypatch, bien):
    p = s.p
    monkeypatch.setitem(AJG.n, "fuerza_patrulla_pct", 0)
    g = s.empezar_golpe("abordaje")
    salud = p.j.salud
    g.decidir()
    elige(robot, "A la fuerza")
    a = robot.app.pila[-1]
    assert isinstance(a, G.Asalto)
    teclas = {"izquierda": pygame.K_LEFT, "derecha": pygame.K_RIGHT, "frente": pygame.K_UP}
    for _ in range(3000):
        if a.acabado:
            break
        robot.frames(1)
        if a.lado and bien:
            robot.tecla(teclas[a.lado])
    assert a.acabado and robot.app.pila[-1] is p
    if bien:
        assert p.j.salud == salud and s.st().encima["valor"] > 0 and "Lo apartas" in robot.dicho()
    else:
        assert p.j.salud < salud and not s.st().encima and s.st().fallados == 1


def test_contrabando_despacio_no_te_oyen_y_deprisa_si(robot, s):
    p = s.p
    g = s.empezar_golpe("contrabando")
    assert g.pat is not None and g.pat.canal is not None
    p.j.veh.vel = 1.0
    cerca = g.alcance_oido()
    p.j.veh.vel = 20.0
    assert g.alcance_oido() > cerca * 2
    for meta in (g.a, g.b):
        g.pat.x, g.pat.y = (meta.x + 1500) % 7800, 300          # lejos
        g.pat.meta = (g.pat.x, g.pat.y)
        for _ in range(60):
            if g.acabado or g.meta is not meta:
                break
            a_su_lado(p, meta)
            g.paso(0.1)
    assert g.acabado and s.st().encima["valor"] > 0 and s.pers is None and "Nadie ha visto nada" in robot.dicho()
    g = s.empezar_golpe("contrabando")
    p.j.veh.x, p.j.veh.y, p.j.veh.vel = g.pat.x + 60, g.pat.y, 20.0
    for _ in range(50):
        g.paso(0.1)
    assert s.pers is not None and s.pers.quien == "guardia" and "Te están oyendo" in robot.dicho()


def test_con_el_cabo_untado_no_hay_patrullera(s):
    s.p.j.dinero = 5000
    s.untar()
    assert s.limpio() and s.empezar_golpe("contrabando").pat is None and not s.llamar_guardia()


def test_la_carga_a_la_deriva_se_hunde_y_suena(robot, s, monkeypatch):
    p = s.p
    sonidos = []
    original = p.son
    monkeypatch.setattr(p, "son", lambda n, *a, **k: (sonidos.append(n), original(n, *a, **k))[1])
    monkeypatch.setitem(AJG.n, "naufrago_pct", 100)
    g = s.empezar_golpe("rescate")
    assert len(g.bultos) == AJG.entero("bultos") and g.naufrago is not None
    for _ in range(40):
        g.paso(0.1)
    assert "bulto_flota" in sonidos and "naufrago_silbato" in sonidos or sonidos.count("bulto_flota") >= 2
    b = g.bultos[0]
    a_su_lado(p, b, 20.0)
    g.paso(0.01)
    assert b in g.bultos and "Demasiado deprisa" in robot.dicho()
    antes = p.j.ciudadania
    a_su_lado(p, g.naufrago)
    while g.naufrago is not None:
        a_su_lado(p, g.cerca() if g.cerca() is not g.naufrago else g.naufrago)
        g.paso(0.01)
    assert p.j.ciudadania > antes
    g.t = 1e6
    g.paso(0.01)
    assert g.acabado and not g.bultos


def test_el_golpe_se_acaba_si_sales_de_alta_mar_o_naufragas(robot, s):
    p = s.p
    g = s.empezar_golpe("abordaje")
    p.cambiar_mapa("mar", 1200, 700)
    robot.frames(2)
    assert g.acabado and g.b.canal is None and s.golpe is None
    embarca(p)
    s.st().encima = {"valor": 500, "golpe": "abordaje"}
    g = s.empezar_golpe("rescate")
    p.naufragar()
    assert s.golpe is None and s.st().encima is None and p.mundo.tipo != "mar"


# ====================================================================== el reparto y la lealtad
def test_el_reparto_segun_el_rango_y_quien_manda(s, monkeypatch):
    p, st = s.p, s.st()
    p.j.dinero = 0
    for caracter, parte in (("justo", 14), ("codicioso", 6), ("supersticioso", 10)):
        monkeypatch.setattr(s, "caracter", lambda c=caracter: c)
        assert s.parte() == parte
    st.encima = {"valor": 1000, "golpe": "abordaje"}
    s.repartir()
    assert p.j.dinero == 100 and st.encima is None and st.botin == 100
    assert p.hon().get("negro", 0) >= 100


def test_guardarse_una_parte_puede_salir_mal(s, monkeypatch):
    p, st = s.p, s.st()
    monkeypatch.setattr(s, "caracter", lambda: "supersticioso")
    p.j.dinero = 0
    st.encima = {"valor": 1000, "golpe": "abordaje"}
    monkeypatch.setattr(random, "random", lambda: 0.999)
    assert "Nadie parece notarlo" in s.repartir(50)
    assert p.j.dinero == 550 and st.sospecha > 0
    st.encima, lealtad = {"valor": 1000, "golpe": "abordaje"}, st.lealtad
    monkeypatch.setattr(random, "random", lambda: 0.0)
    assert "no habías declarado" in s.repartir(50)
    assert p.j.dinero == 600 and st.lealtad < lealtad


def test_se_sube_de_rango_y_a_mandar_por_votacion(s, monkeypatch):
    st = s.st()
    for r in PD.RANGOS[1:4]:
        st.meritos, st.lealtad = r["meritos"], 100
        st.encima = {"valor": 10, "golpe": "abordaje"}
        t = s.repartir()
        assert st.rango == r["id"] and "parte" in t or "por ciento" in t
    st.meritos, st.lealtad = 400, 100
    assert s._subir() == "" and s.puede_votar()                  # a mandar no se sube solo
    monkeypatch.setattr(random, "random", lambda: 0.99)
    assert "Otro día" in s.votar() and st.rango == "segundo" and "Aún es pronto" in s.votar()
    st.voto, st.lealtad = -1, 100
    monkeypatch.setattr(random, "random", lambda: 0.0)
    s.votar()
    assert st.rango == "capitan" and s.parte() == 60 and len(s.golpes_hoy()) == 3


def test_con_mas_rango_hay_mas_donde_elegir(s, monkeypatch):
    monkeypatch.setattr(s, "caracter", lambda: "justo")
    assert len(s.golpes_hoy()) == 1
    s.st().rango = "contramaestre"
    assert len(s.golpes_hoy()) == 3
    s.st().dia_golpe, s.st().hoy = s.p.dia, AJ.entero("golpes_dia")
    assert s.golpes_hoy() == []


def test_los_martes_no_zarpa_quien_es_supersticioso(s, monkeypatch):
    monkeypatch.setattr(s, "caracter", lambda: "supersticioso")
    while (s.p.dia - 1) % 7 != 1:
        s.p.dia += 1
    assert s.golpes_hoy() == [] and "martes" in s.sin_golpes_txt()


def test_si_no_apareces_te_avisan_y_te_echan(robot, s):
    p, st = s.p, s.st()
    st.lealtad = AJ("aviso_lealtad") + 3
    for _ in range(40):
        p.dia += 1
        s._al_dia(p.dia)
        if not st.nombre:
            break
    dicho = " ".join(str(x) for x in robot.app.voz.registro)
    assert "preguntan por ti" in dicho and "te buscas otro barco" in dicho and "ya no eres de" in dicho
    assert st.historial[-1]["como"] == "echado" and st.vetado > p.dia and not s.deja_atracar()


def test_la_gente_y_la_ronda(s):
    p = s.p
    p.j.dinero = 1000
    c = s.companeros()[0]
    antes, lealtad = c["lealtad"], s.st().lealtad
    s.charlar(c)
    assert c["lealtad"] > antes and "Hoy ya" in s.charlar(c)
    s.convidar()
    assert s.st().lealtad > lealtad and {x["g"] for x in s.companeros()} == {"h", "m"}


# ====================================================================== la guardia costera
def test_la_patrullera_te_coge_o_la_pierdes(robot, s):
    p, st = s.p, s.st()
    p.j.dinero = 5000
    st.encima = {"valor": 1000, "golpe": "abordaje"}
    assert s.llamar_guardia() and "patrullera" in robot.dicho()
    for _ in range(3000):
        if s.pers is None:
            break
        p.j.veh.vel = 0.0
        robot.frames(1)
    assert s.pers is None and st.encima is None and p.j.dinero < 5000 and "requisan" in robot.dicho()
    st.encima = {"valor": 1000, "golpe": "abordaje"}
    s.llamar_guardia()
    s.pers.b.x = p.j.veh.x + AJG("persigue_escapa") + 50
    robot.frames(2)
    assert s.pers is None and st.encima and "La has perdido" in robot.dicho()


def test_huyendo_a_toda_maquina_se_escapa(robot, s, monkeypatch):
    """Con el barco a tope la patrullera no llega a alcanzarte en normal."""
    p = s.p
    p.cfg["movimiento_agua"] = "giro"  # Arriba acelera hacia el oeste, no gira hacia el norte
    p.j.veh.x, p.j.veh.y, p.j.veh.rumbo = 7000, 2500, 270.0
    s.st().encima = {"valor": 1000, "golpe": "abordaje"}
    s.llamar_guardia(desde=(7260, 2500))
    for _ in range(4500):
        if s.pers is None:
            break
        robot.frames(1, mantener=(pygame.K_UP,))
    assert s.pers is None and s.st().encima


def test_tirar_la_carga(robot, s):
    s.st().encima = {"valor": 1000, "golpe": "abordaje"}
    s.llamar_guardia()
    m = s.p.sis.mar_abierto.menu()
    assert any(o.texto.startswith("Tirar la carga") for o in m.opciones)
    elige(robot, "Tirar la carga")
    assert s.pers is None and s.st().encima is None and robot.app.pila[-1] is s.p


# ====================================================================== irse
def test_salir_en_paz_o_por_las_bravas(s):
    p, st = s.p, s.st()
    p.j.dinero = 10000
    s.salir_en_paz()
    assert not st.nombre and p.j.dinero == 10000 - AJ.entero("salida_precio") and st.vetado <= p.dia and st.venganza == -1
    s.entrar()
    st.lealtad = 90
    s.salir_en_paz()
    assert p.j.dinero == 10000 - AJ.entero("salida_precio") and not st.nombre
    s.entrar()
    s.salir_bravas()
    assert st.vetado > p.dia and st.venganza > p.dia and s.rencor()


def test_entregarlos_paga_y_luego_te_buscan(robot, s, monkeypatch):
    p, st = s.p, s.st()
    comisaria = next(l for l in p.lugares.values() if l.tipo == "comisaria")
    assert s.opciones_lugar(comisaria)
    assert "Vuelva" in s.entregar() and st.nombre
    st.golpes = {"abordaje": AJ.entero("trato_golpes")}
    tripulacion, dinero, prestigio = s.tripulacion()["id"], p.j.dinero, p.j.ciudadania
    s.opciones_lugar(comisaria)[0].accion()
    elige(robot, "Sí, contarlo todo")
    assert not st.nombre and p.j.dinero > dinero and p.j.ciudadania > prestigio
    assert s.tripulacion()["id"] != tripulacion and not s.opciones_lugar(comisaria)      # en estas aguas mandan ya otros
    monkeypatch.setattr(random, "random", lambda: 0.0)
    p.dia = st.venganza
    s._al_dia(p.dia)
    assert p.j.represalias and st.venganza == -1


# ====================================================================== el peaje
def test_el_peaje(robot, p):
    embarca(p)
    s = p.sis.piratas
    p.j.dinero = 2000
    s.t_peaje = 0.01
    robot.frames(2)
    assert s.pers is not None and s.pers.quien == "piratas" and "lancha rápida sin bandera" in robot.dicho()
    for _ in range(3000):
        if s.pers is None:
            break
        p.j.veh.vel = 0.0
        robot.frames(1)
    elige(robot, "Pagar")
    assert p.j.dinero == 2000 - int(2000 * AJ("peaje_pct") / 100)
    PM.peaje(s)
    elige(robot, "Pedir hablar")
    assert s.st().contacto and "Isla Ceniza" in robot.dicho()


# ====================================================================== con tu banda, guardar, datos, opción
def test_uno_de_tu_banda_viene_contigo(s, monkeypatch):
    p = s.p
    assert not s.tuyos()
    p.j.banda = 2
    f = s.tuyos()[0]
    sin = G.Asalto(p, s, 0, None).total
    s.st().uno_tuyo = f["n"]
    assert G.Asalto(p, s, 0, None).total == sin - 1
    monkeypatch.setattr(random, "random", lambda: 0.99)
    s.herido_tuyo(0.0)
    assert f["baja"] > p.dia and s.con_tuyo() is None and p.j.banda == 2


def test_se_guarda_y_con_la_opcion_en_no_queda_en_pausa(s):
    from juego import entidades
    p = s.p
    d = json.loads(json.dumps(p.j.a_dict()))
    j = entidades.Jugador()
    j.de_dict(d)
    assert j.piratas.nombre == s.st().nombre and j.piratas.rango == "grumete"
    p.cfg["piratas"] = "no"
    assert not s.dentro() and not s.en_movil() and not s.opciones_lugar(p.lug("cz_patio")) and s.st().nombre
    p.cfg["piratas"] = "normal"
    p.cfg["mar_abierto"] = "no"
    assert not s.activo()


def test_los_datos_la_opcion_y_el_editor(robot, p):
    d = M.cargar_datos(con_mods=False, traducir=False)
    assert set(d["piratas"][0]) == set(AJ._n) | set(AJ._l) | {"id"} and set(d["piratas_golpes"][0]) == set(AJG._n) | set(AJG._l) | {"id"}
    for clave, tipo in (("piratas_tripulaciones", "tripulacion_pirata"), ("piratas_rangos", "rango_pirata"), ("piratas_presas", "presa_pirata")):
        campos = {c["k"] for c in esquema.ESQUEMAS[tipo]["campos"]}
        assert d[clave] and all(set(x) <= campos for x in d[clave]), clave
    assert all(l in p.lugares for l in AJ.lista("lugares_contacto"))
    assert config.POR_DEFECTO["piratas"] == "normal" and "piratas" in opciones_dep.FOTO
    r = cambiar_opcion(robot, "piratas")
    assert r.seccion.startswith("El campo") and len(r.ayuda) > 200
