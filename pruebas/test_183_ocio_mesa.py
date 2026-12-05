"""Juegos de mesa, karaoke, torneos y el modo exigente de guardar (1.8.3): las reglas de la brisca, el tute, el mus, el
parchís y el ajedrez; partidas enteras entre rivales del juego que siempre terminan; los menús y la pantalla del ajedrez
jugados con teclas; el karaoke; los torneos con su calendario; el modo de guardar; las opciones, los datos, el editor y
los sonidos."""
import random

import pygame
import pytest

from juego import ajedrez as A
from juego import config, guardar_escaso as G, karaoke as K, mesa_reglas as R, ocio_mesa as OM, parchis as PA, torneos as T
from juego import opciones_dep as dep
from juego.menus import Menu
from pruebas import fuentes


def _partida(robot, genero="h", **opciones):
    p = robot.nueva_partida(genero=genero)
    for k, v in dict(dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada"), **opciones).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.personas = [q for q in p.personas if q.tipo == "perro"]
    p.t_poblar = 1e9
    return p


def _cerrar(robot):
    while robot.app.pila[-1] is not robot.p:
        robot.app.pila.pop()


def _elegir(robot, empieza):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu), m
    o = next(o for o in m.opciones if o.texto.startswith(empieza))
    o.accion()


# ====================================================================== opciones
OPCIONES = {"mesa_brisca": True, "mesa_tute": True, "mesa_mus": True, "mesa_parchis": True, "mesa_ajedrez": True, "mesa_dificultad": "rival",
            "mesa_apuestas": True, "mus_senas": True, "karaoke": True, "torneos": "normal", "modo_guardar": "libre"}


def test_las_opciones_nuevas():
    for k, v in OPCIONES.items():
        assert config.POR_DEFECTO[k] == v and k in dep.FOTO, k
    assert config.OPCIONES["mesa_dificultad"] == ["rival", "facil", "normal", "dificil"]
    assert config.OPCIONES["torneos"] == ["normal", "pocos", "muchos", "no"]
    assert config.OPCIONES["modo_guardar"] == ["libre", "casa", "casa_sitios"]
    fuente = fuentes.menus_juego()
    for k in OPCIONES:
        assert f'("{k}"' in fuente, k


# ====================================================================== brisca y tute
def _bazas(juego="brisca", triunfo=0):
    b = R.Bazas(juego, 2, 3, rng=random.Random(1))
    b.triunfo = triunfo
    return b


def test_quien_gana_la_baza():
    b = _bazas(triunfo=0)                                        # pintan oros
    assert b.ganador_mesa([(0, (3, 1)), (1, (1, 1))]) == 1        # el as gana al tres del mismo palo
    assert b.ganador_mesa([(0, (1, 1)), (1, (2, 0))]) == 1        # el dos de triunfo gana al as de otro palo
    assert b.ganador_mesa([(0, (4, 2)), (1, (1, 3))]) == 0        # otro palo que no es triunfo no gana: gana la que salió
    assert b.ganador_mesa([(0, (12, 1)), (1, (3, 1))]) == 1       # el tres gana al rey


def test_tute_cantes_tute_y_arrastre():
    b = R.Bazas("tute", 2, 8, rng=random.Random(3))
    b.triunfo = 2
    b.manos[0] = [(12, 1), (11, 1), (12, 2), (11, 2), (4, 0), (5, 0), (6, 0), (7, 3)]
    b.puede_cantar = 0
    b.turno = 0
    assert set(b.cantes_posibles(0)) == {1, 2}
    antes = b.puntos[0]
    assert b.cantar(0, 2) == 40 and b.cantar(0, 1) == 20 and b.puntos[0] == antes + 60
    assert b.cantes_posibles(0) == []                            # cada palo se canta una vez
    b.puede_cantar = 0
    b.manos[0] = [(12, 0), (12, 1), (12, 2), (12, 3)]
    assert b.puede_tute(0) and b.cantar_tute(0) and b.fin and b.ganador() == 0
    # el arrastre: sin mazo hay que seguir el palo y ganar si se puede; sin palo, triunfo
    a = R.Bazas("tute", 2, 8, rng=random.Random(4))
    a.triunfo = 0
    a.mazo = []
    a.turno = 1
    a.mesa = [(0, (5, 1))]
    a.manos[1] = [(4, 1), (7, 1), (1, 0), (2, 3)]
    assert a.jugables(1) == [(7, 1)]                             # del palo y que gane
    a.manos[1] = [(4, 1), (1, 0), (2, 3)]
    assert a.jugables(1) == [(4, 1)]                             # del palo aunque no gane
    a.manos[1] = [(1, 0), (2, 0), (2, 3)]
    assert set(a.jugables(1)) == {(1, 0), (2, 0)}                # sin palo, triunfo
    with pytest.raises(ValueError):
        a.jugar(1, (2, 3))                                       # una carta que no se puede jugar


def test_partidas_enteras_de_cartas_terminan():
    for seed in range(80):
        for juego, n, c in (("brisca", 2, 3), ("brisca", 4, 3), ("tute", 2, 8)):
            b = R.Bazas(juego, n, c, rng=random.Random(seed), niveles={i: random.Random(seed + i).choice(["facil", "normal", "dificil"]) for i in range(n)})
            for _ in range(200):
                if b.fin:
                    break
                if not b.mesa:
                    b.decidir_extras(b.turno)
                    if b.fin:
                        break
                b.jugar(b.turno, b.elegir(b.turno))
            assert b.fin
            if b.tute_de is None:
                cantes = sum(40 if p == b.triunfo else 20 for p in b.cantes)
                assert sum(b.puntos) == 120 + (10 if juego == "tute" else 0) + cantes


# ====================================================================== mus
def test_mus_pares_juego_y_grande():
    duples = [(12, 0), (3, 1), (1, 2), (2, 3)]                   # rey y tres son reyes; as y dos son ases
    assert R.pares_de(duples)[0] == 3
    assert R.pares_de([(7, 0), (7, 1), (7, 2), (4, 0)])[0] == 2
    assert R.pares_de([(7, 0), (5, 1), (6, 2), (4, 0)])[0] == 0
    assert R.suma_mus([(12, 0), (11, 1), (10, 2), (1, 0)]) == 31 and R.juego_de([(12, 0), (11, 1), (10, 2), (1, 0)]) == (True, 8)
    assert R.juego_de([(12, 0), (11, 1), (10, 2), (2, 0)])[1] > R.juego_de([(12, 0), (11, 1), (10, 2), (5, 0)])[1]    # la 31 gana a la 35
    m = R.Mus(rng=random.Random(2), humano=None)
    m.cartas = [[(12, 0), (12, 1), (5, 0), (4, 0)], [(11, 0), (11, 1), (7, 0), (6, 0)], [(1, 0), (1, 1), (4, 1), (4, 2)], [(7, 1), (6, 1), (5, 1), (4, 3)]]
    m.mano = 0
    assert m.mejor("grande", [0, 1, 2, 3]) == 0 and m.mejor("chica", [0, 1, 2, 3]) == 2
    assert m.mejor("pares", m.participan("pares")) == 2           # duples de ases y cuatros


def test_mus_ordago_y_no_quiero():
    m = R.Mus(rng=random.Random(5), humano=None)
    m.cartas = [[(12, 0), (12, 1), (12, 2), (3, 0)], [(4, 0), (5, 0), (6, 0), (7, 0)], [(4, 1), (5, 1), (6, 1), (7, 1)], [(4, 2), (5, 2), (6, 2), (7, 2)]]
    m.fase = "lances"
    m.lances_pendientes = ["chica", "pares", "juego"]
    m.lance = "grande"
    m.apuesta = None
    m.hablar(0, "ordago")
    m.responder(1, "quiero")
    assert m.fin and m.ganador == 0 and m.tantos[0] >= m.objetivo
    m2 = R.Mus(rng=random.Random(6), humano=None)
    m2.fase = "lances"
    m2.lances_pendientes = ["chica", "pares", "juego"]
    m2.lance = "grande"
    m2.apuesta = None
    m2.hablar(1, "envido", 2)
    m2.responder(0, "no")
    assert m2.tantos == [0, 1] and m2.registro["grande"]["tipo"] == "no_querido"


def test_partidas_enteras_de_mus_terminan():
    for seed in range(12):
        m = R.Mus(rng=random.Random(seed), humano=None, niveles={i: ("facil", "normal", "dificil")[seed % 3] for i in range(4)}, sims=12)
        m.avanzar()
        assert m.fin and m.ganador in (0, 1) and max(m.tantos) >= m.objetivo


# ====================================================================== parchís
def test_parchis_sacar_comer_barrera_y_meta():
    g = PA.Parchis(jugadores=2, rng=random.Random(1))            # tú amarillo (salida 5); el rival rojo (salida 39)
    assert g.opciones_tirada(0, 3) == []                         # todo en casa: sin cinco no se mueve
    assert g.opciones_tirada(0, 5)[0][2] == "sacar"
    g.mover(0, 0, 0)
    g.fichas[1][0] = (10 - 39) % 68                              # una ficha roja en la casilla 10, que no es seguro
    movs = g.movimientos(0, 5)
    assert (0, 5, "comer") in movs
    que, comido = g.mover(0, 0, 5)
    assert que == "comer" and comido == (1, 0) and g.fichas[1][0] == -1 and g.premio == 20
    # una barrera roja en la 15 no deja pasar
    g.premio = 0
    g.fichas[1][0] = g.fichas[1][1] = (15 - 39) % 68
    assert g.barrera(15) and g.destino(0, 0, 7) is None and g.destino(0, 0, 4) is not None
    # a la meta, con el número justo, y cuenta diez
    g.fichas[1] = [-1] * 4
    g.fichas[0][0] = PA.META - 3
    assert g.destino(0, 0, 4) is None and g.destino(0, 0, 3) == PA.META
    assert g.mover(0, 0, PA.META)[0] == "meta" and g.premio == 10
    # en un seguro no se come
    s = PA.Parchis(jugadores=2, rng=random.Random(2))
    s.fichas[0][0] = 0
    s.fichas[1][0] = (12 - 39) % 68
    assert s.seguro(12) and all(m[2] != "comer" for m in s.movimientos(0, 7))


def test_partidas_enteras_de_parchis_terminan():
    for seed in range(40):
        g = PA.Parchis(jugadores=2 + seed % 3, rng=random.Random(seed), niveles={i: ("facil", "normal", "dificil")[i % 3] for i in range(4)})
        for _ in range(4000):
            if g.fin:
                break
            g.turno_ia()
        assert g.fin and g.ganador is not None and all(x == PA.META for x in g.fichas[g.ganador])


# ====================================================================== ajedrez
def _perft(a, d):
    if d == 0:
        return 1
    n = 0
    for m in a.legales():
        u = a.hacer(m)
        n += _perft(a, d - 1)
        a.deshacer(u)
    return n


def test_ajedrez_movimientos_legales():
    assert [_perft(A.Ajedrez(), d) for d in (1, 2, 3)] == [20, 400, 8902]
    kiwi = A.Ajedrez("r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1")      # enroques, al paso y promociones
    assert [_perft(kiwi, d) for d in (1, 2)] == [48, 2039]
    assert _perft(A.Ajedrez("8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1"), 3) == 2812


def test_ajedrez_jaque_mate_ilegales_enroque_al_paso_y_promocion():
    a = A.Ajedrez()
    assert a.mover((A.casilla_de("e2"), A.casilla_de("e5"), None)) is None          # ilegal
    for j in ("f2f3", "e7e5", "g2g4"):
        assert a.mover((A.casilla_de(j[:2]), A.casilla_de(j[2:]), None))
    t = a.mover((A.casilla_de("d8"), A.casilla_de("h4"), None))                       # el mate del loco
    assert "mate" in t and a.estado() == "mate"
    c = A.Ajedrez("4k3/8/8/8/8/8/8/4K2R w K - 0 1")
    assert "enroque corto" == c.jugada_txt((4, 6, None)) and (4, 6, None) in c.legales()
    bloq = A.Ajedrez("4k3/8/8/8/8/8/5r2/4K2R w K - 0 1")                             # la torre ataca f1: no se enroca
    assert (4, 6, None) not in bloq.legales()
    ep = A.Ajedrez("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1")
    m = (A.casilla_de("e5"), A.casilla_de("d6"), None)
    assert "al paso" in ep.mover(m) and ep.tablero[A.casilla_de("d5")] == ""
    pr = A.Ajedrez("8/4P2k/8/8/8/8/8/4K3 w - - 0 1")
    coronas = [x for x in pr.legales() if x[0] == A.casilla_de("e7")]
    assert {x[2] for x in coronas} == {"q", "r", "b", "n"}
    assert "corona dama" in pr.mover((A.casilla_de("e7"), A.casilla_de("e8"), "q")) and pr.tablero[A.casilla_de("e8")] == "Q"
    ahog = A.Ajedrez("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")
    assert ahog.estado() == "ahogado"
    assert A.Ajedrez("8/8/4k3/8/8/4K3/8/8 w - - 0 1").estado() == "material"
    assert A.Ajedrez().mover((A.casilla_de("g1"), A.casilla_de("f3"), None)) == "caballo de g1 a f3"


def test_la_inteligencia_no_regala_y_ve_el_mate():
    a = A.Ajedrez("6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1")       # mate en una: torre a a8
    assert a.mejor(2, 2.0) == (A.casilla_de("a1"), A.casilla_de("a8"), None)
    b = A.Ajedrez("4k3/8/8/3q4/8/8/8/3RK3 w - - 0 1")            # la dama colgando: se la come
    assert b.mejor(2, 2.0) == (A.casilla_de("d1"), A.casilla_de("d5"), None)


def test_partidas_enteras_de_ajedrez_terminan():
    for seed in range(4):
        rng = random.Random(seed)
        a = A.Ajedrez()
        for _ in range(600):
            if a.estado() != "jugando":
                break
            a.mover(a.mejor(1 + seed % 2, 0.2, error=30, rng=rng))
        assert a.estado() != "jugando" or len(a.historial) >= 600


# ====================================================================== en el juego, con menús y teclas
def test_brisca_en_el_bar_con_apuesta(robot):
    p = _partida(robot)
    l = p.lugares["bar_gaviota"]
    assert any(o.texto.startswith("Jugar a la brisca") for o in OM.opciones_lugar(p, l))
    p.j.dinero = 500
    g = OM.juego_def(p, "brisca")
    OM.menu_preparar(p, l, g)
    m = robot.app.pila[-1]
    next(o for o in m.opciones if o.texto.startswith("Jugar con")).accion()
    assert "Las reglas" not in robot.dicho()
    next(o for o in robot.app.pila[-1].opciones if o.texto.startswith("Explicar las reglas")).accion()
    assert "muestra" in robot.dicho()
    _elegir(robot, "Empezar")
    assert p.j.dinero == 490                                     # diez de apuesta, la de serie
    for _ in range(80):
        cima = robot.app.pila[-1]
        if cima is p:
            break
        o = next((o for o in cima.opciones if o.texto.startswith(("Jugar el", "Volver"))), None)
        assert o is not None, [x.texto for x in cima.opciones]
        o.accion()
    assert robot.app.pila[-1] is p
    d = robot.dicho()
    assert "Se acaba la partida" in d or "tute" in d
    assert p.j.dinero in (490, 500, 510)


def test_tute_mus_y_parchis_se_juegan_hasta_el_final(robot):
    random.seed(183)                                             # el reparto de cartas y los dados, siempre los mismos: sin azar en la prueba
    p = _partida(robot, mesa_apuestas=False, mus_senas=True)
    l = p.lugares["bar_gaviota"]
    senas = []
    for ident, prefijos in (("tute", ("Cantar tute", "Cantar las", "Jugar el")), ("mus", ("No hay mus", "Paso", "No quiero", "Descartarte", "la descartas")),
                            ("parchis", ("Tirar el dado", "Ficha", "Sacar"))):
        r = OM.rival_de_datos(OM.rivales_para(p, ident)[0])
        ctx = {"juego": ident, "rival": r, "rivales": [r] if ident != "mus" else [r, OM.rival_de_datos(OM.RIVALES_SERIE[1]), OM.rival_de_datos(OM.RIVALES_SERIE[2])],
               "companero": None, "apuesta": 0, "lugar": l.id, "en_casa": False, "al_terminar": None, "horas": 0}
        if ident == "mus":
            ctx["companero"] = ctx["rivales"][1]
        OM.lanzar(p, ctx)
        for _ in range(3000):
            cima = robot.app.pila[-1]
            if cima is p:
                break
            o = next((o for o in cima.opciones if o.texto.startswith(prefijos) and o.accion), None)
            if o is None and ident == "mus":                        # descartarse: marca la primera y se descarta
                o = cima.opciones[0]
            assert o is not None, (ident, [x.texto for x in cima.opciones])
            o.accion()
            if ident == "mus" and "seña" in robot.dicho():
                senas.append(1)
        assert robot.app.pila[-1] is p, ident
    assert senas                                                 # tu compañero te dice sus señas


def test_ajedrez_con_las_teclas(robot):
    from juego import mesa_ajedrez as MA
    p = _partida(robot)
    r = OM.rival_de_datos(OM.rivales_para(p, "ajedrez")[0])
    pant = MA.PantallaAjedrez(p, {"juego": "ajedrez", "rival": r, "rivales": [r], "apuesta": 0, "color": "w", "horas": 0})
    robot.app.abrir(pant)
    assert pant.cursor == A.casilla_de("e2")
    robot.tecla(pygame.K_RETURN)                                 # coge el peón de e2
    assert pant.cogida == A.casilla_de("e2") and "e4" in robot.dicho()
    robot.tecla(pygame.K_UP)
    robot.tecla(pygame.K_UP)
    assert "Puedes mover aquí" in robot.dicho()
    robot.tecla(pygame.K_RETURN)
    assert pant.partida.tablero[A.casilla_de("e4")] == "P" and "peón de e2 a e4" in robot.dicho().lower()
    robot.frames(int(30 * (OM.AJ("ajedrez_pausa") + 2.5)))
    assert pant.partida.turno == "w"                             # ya ha movido el rival
    robot.tecla(pygame.K_TAB)
    assert "Material" in robot.dicho()
    robot.tecla(pygame.K_d)
    assert "Tus piezas" in robot.dicho()
    # un movimiento ilegal: el rey no puede ir a e3
    pant.cursor = A.casilla_de("e1")
    robot.tecla(pygame.K_RETURN)
    pant.cursor = A.casilla_de("e3")
    robot.tecla(pygame.K_RETURN)
    assert "ilegal" in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)                                 # suelta
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)                                 # dos veces: te rindes
    assert robot.app.pila[-1] is p and "Te rindes" in robot.dicho()


def test_jugar_en_casa_con_tu_hijo_sube_el_carino(robot):
    p = _partida(robot)
    h = {"nombre": "Lucía", "genero": "m", "carino": 50}
    p.fam_etapa = lambda _h: {"id": "nino"}
    r = OM.rival_hijo(p, h)
    assert r["nivel"] == "facil" and r["tipo"] == "hijo"
    OM.terminar(p, {"juego": "parchis", "rival": r, "rivales": [r], "apuesta": 0, "horas": 0}, "pierde")
    assert h["carino"] == 50 + OM.AJ("carino_hijo") and "Lucía" in robot.dicho()


def test_sin_la_opcion_no_sale_el_juego(robot):
    p = _partida(robot)
    l = p.lugares["bar_gaviota"]
    p.cfg["mesa_brisca"] = False
    assert not any(o.texto.startswith("Jugar a la brisca") for o in OM.opciones_lugar(p, l))
    p.cfg["mesa_dificultad"] = "dificil"
    assert OM.nivel_de(p, {"nivel": "facil"}) == "dificil"


# ====================================================================== karaoke
def test_karaoke_acertando_todo_aplauden(robot):
    p = _partida(robot)
    l = p.lugares["bar_gaviota"]
    assert K.tiene_karaoke(p, l) and any(o.texto.startswith("Cantar en el karaoke") for o in OM.opciones_lugar(p, l))
    c = dict(K.canciones(p)[0], patron="ICD-C", bpm=120)
    pant = K.empezar(p, l, c, random.Random(1))
    teclas = {"I": pygame.K_LEFT, "C": pygame.K_UP, "D": pygame.K_RIGHT}
    for _ in range(600):
        if pant.acabado:
            break
        antes = pant.nota
        robot.frames(1)
        if pant.nota is not None and pant.nota is not antes:
            robot.tecla(teclas[pant.nota[0]])
    assert pant.acabado and pant.aciertos == pant.notas == 4
    assert "100 por ciento" in robot.dicho() and K.estado(p)["karaoke"][c["id"]] == 100
    assert robot.app.pila[-1] is p


def test_karaoke_fallando_abuchean_y_resolver_por_mi(robot):
    p = _partida(robot, genero="m")
    l = p.lugares["bar_gaviota"]
    c = dict(K.canciones(p)[0], patron="IIII", bpm=120)
    pant = K.empezar(p, l, c)
    for _ in range(400):
        if pant.acabado:
            break
        robot.frames(1)
        if pant.nota is not None:
            robot.tecla(pygame.K_RIGHT)                          # siempre al lado equivocado
    assert pant.aciertos == 0 and "0 por ciento" in robot.dicho()
    assert "[o|a]" not in robot.dicho()
    p.cfg["reflejos_solos"] = True
    assert K.empezar(p, l, c) is None
    assert "ni bien ni mal" in robot.dicho().lower() or "apañado" in robot.dicho()
    p.cfg["karaoke"] = False
    assert not K.tiene_karaoke(p, l)


# ====================================================================== torneos
def test_calendario_de_los_torneos(robot):
    p = _partida(robot)
    t = next(x for x in T.lista(p) if x["juego"] == "mus")
    d = T.fecha(p, t)
    assert p.dia <= d < p.dia + T.periodo(p, t)
    p.cfg["torneos"] = "muchos"
    assert T.periodo(p, t) < 7
    p.cfg["torneos"] = "pocos"
    assert T.periodo(p, t) > 7
    p.cfg["torneos"] = "no"
    assert not T.opciones_lugar(p, p.lugares["bodega"])
    p.cfg["torneos"] = "normal"
    p.en_servidor = True
    assert not T.activo(p)
    p.en_servidor = False


def test_inscribirse_ganar_el_torneo_y_quedar_campeon(robot, monkeypatch):
    p = _partida(robot)
    t = next(x for x in T.lista(p) if x["juego"] == "ajedrez")
    l = p.lugares[t["lugares"][0]]
    p.dia = T.fecha(p, t)
    p.reloj = (t["hora"] + 0.5) * 60
    assert any(o.texto.startswith("Jugar el torneo") for o in T.opciones_lugar(p, l))
    T.menu_tablon(p)
    p.j.dinero = 1000
    next(o for o in robot.app.pila[-1].opciones if o.texto.startswith(t["nombre"])).accion()
    assert T.estado(p)["inscrito"][t["id"]] == p.dia and p.j.dinero == 1000 - t["inscripcion"]
    _cerrar(robot)
    lanzados = []
    monkeypatch.setattr(OM, "lanzar", lambda p_, ctx: (lanzados.append(ctx["rival"]["nivel"]), ctx["al_terminar"]("gana")))
    T.entrar(p, l, t)
    assert len(lanzados) == t["rondas"] and lanzados[-1] == "dificil"
    e = T.estado(p)
    assert e["ganados"][t["id"]] == 1 and e["campeones"][-1]["quien"] == "tú" and p.j.dinero == 1000 - t["inscripcion"] + t["premios"][0]
    assert "campeón" in robot.dicho().lower()


def test_perder_la_final_da_premio_de_finalista_y_campeona(robot, monkeypatch):
    p = _partida(robot, genero="m")
    t = next(x for x in T.lista(p) if x["juego"] == "mus")
    l = p.lugares[t["lugares"][0]]
    p.dia = T.fecha(p, t)
    p.reloj = (t["hora"] + 0.5) * 60
    p.j.dinero = 1000
    res = iter(["gana"] * (t["rondas"] - 1) + ["pierde"])
    monkeypatch.setattr(OM, "lanzar", lambda p_, ctx: ctx["al_terminar"](next(res)))
    T.entrar(p, l, t)
    assert p.j.dinero == 1000 - t["inscripcion"] + t["premios"][1] and T.estado(p)["mejor"][t["id"]] == "finalista"
    T.resultado_ronda(p, {"t": t, "l": l, "ronda": 1, "rondas": 1, "rng": random.Random(1), "usados": set()}, "gana")
    assert "campeona" in robot.dicho().lower() and "[" not in robot.dicho().split("|")[-1]


def test_no_presentarse_y_la_radio(robot):
    p = _partida(robot)
    t = T.lista(p)[0]
    d = T.fecha(p, t)
    T.estado(p)["inscrito"][t["id"]] = d
    p.dia = d + 1
    p.dia_torneos()
    assert "no te presentaste" in robot.dicho().lower() or "no fuiste" in robot.dicho().lower()
    p.dia = d
    p.reloj = T.AJ("anuncio_hora") * 60 + 5
    T.estado(p)["anunciado"] = 0
    p.j.walkman = False
    p.actualizar_torneos(0.1)
    assert T.estado(p)["anunciado"] == 0                    # sin la radio puesta no se oye el anuncio: se espera
    p.j.objetos["walkman"], p.j.walkman = 1, True            # con los auriculares y una emisora, sí
    p.app.radio.actual = next(i for i, e in enumerate(p.app.radio.emisoras) if e["id"] != "apagada")
    p.actualizar_torneos(0.1)
    assert T.estado(p)["anunciado"] == d


def test_concurso_de_pesca(robot):
    p = _partida(robot)
    t = next(x for x in T.lista(p) if x["juego"] == "pesca")
    l = p.lugares[t["lugares"][0]]
    pant = T.ConcursoPesca(p, l, t, random.Random(2))
    robot.app.abrir(pant)
    for _ in range(int(30 * (T.AJ("pesca_segundos") + 2))):
        if pant.acabado:
            break
        robot.frames(1)
        if pant.pica is not None:
            robot.tecla(pygame.K_RETURN)
    assert pant.acabado and pant.piezas > 0 and "Clasificación" in robot.dicho()
    assert T.estado(p)["campeones"]


# ====================================================================== el modo exigente de guardar
def test_modo_de_guardar(robot):
    from juego import menus_juego as mj
    p = _partida(robot)
    casa = next(l for l in p.lugares.values() if l.tipo == "casa" and l.mapa == p.mundo.id)
    if casa.id not in p.j.propiedades:
        p.j.propiedades.append(casa.id)
    assert G.permitido(p)[0]
    p.cfg["modo_guardar"] = "casa"
    assert not G.permitido(p)[0]
    mj.menu_guardar(p)
    assert robot.app.pila[-1] is p and "durmiendo" in robot.dicho()
    mj.guardado_rapido(p)
    assert robot.app.pila[-1] is p
    escritas = []
    monkey = mj.escribir_ranura
    from juego import menus_partidas                             # autoguardar vive allí desde la 1.8.5 (issue 102): se cambia en los dos
    mj.escribir_ranura = menus_partidas.escribir_ranura = lambda p_, r: escritas.append(r) or True
    try:
        mj.autoguardar(p)
        assert not escritas                                      # sin guardado automático
        assert G.al_dormir(p, casa) and escritas                 # durmiendo en casa, sí
        hotel = next(l for l in p.lugares.values() if l.tipo == "hotel")
        escritas.clear()
        assert G.al_dormir(p, hotel) == "" and not escritas      # en un hotel, solo con los sitios contados
        p.cfg["modo_guardar"] = "casa_sitios"
        assert G.al_dormir(p, hotel) and escritas
        assert G.al_dormir(p, tienda=True)
        p.en_servidor = True
        assert G.permitido(p)[0]                                 # en un servidor no cuenta
        p.en_servidor = False
    finally:
        mj.escribir_ranura = menus_partidas.escribir_ranura = monkey
    # la recuperación tras un cierre sigue funcionando con el modo exigente
    assert mj.guardar_por_si_acaso(p) in ("aparte", True)


def test_dormir_en_casa_guarda_de_verdad(robot):
    from juego import menus_juego as mj
    p = _partida(robot, modo_guardar="casa")
    casa = next(l for l in p.lugares.values() if l.tipo == "casa" and l.mapa == p.mundo.id)
    if casa.id not in p.j.propiedades:
        p.j.propiedades.append(casa.id)
    p.j.estrellas = 0
    mj._casa(p, casa)
    o = next(o for o in robot.app.pila[-1].opciones if o.texto.startswith("Descansar"))
    o.accion()
    assert "queda guardada" in robot.dicho()
    assert getattr(p, "ranura", None) in mj.NUMERADAS and mj.leer_ranura(p.ranura) is not None


# ====================================================================== datos, editor, sonidos y partidas antiguas
def test_datos_editor_sonidos_y_teclas(robot):
    p = _partida(robot)
    assert {g["id"] for g in OM._lista(p, "juegos_mesa")} == set(OM.JUEGOS)
    rivales = OM._lista(p, "rivales_mesa")
    assert len(rivales) >= 10 and {r["nivel"] for r in rivales} == {"facil", "normal", "dificil"}
    assert {r["genero"] for r in rivales} == {"h", "m"}
    assert all(OM.caracter(p, r["caracter"]).get("id") == r["caracter"] for r in rivales)
    assert len(K.canciones(p)) >= 5 and {x["juego"] for x in T.lista(p)} >= {"mus", "tute", "brisca", "parchis", "ajedrez", "billar", "dardos", "pesca"}
    from editor import esquema
    for e in ("ajuste_ocio_mesa", "juego_mesa", "rival_mesa", "caracter_mesa", "ajuste_karaoke", "cancion_karaoke", "ajuste_torneos", "torneo", "ajuste_guardar"):
        assert e in esquema.ESQUEMAS, e
    from juego import ayuda, catalogo_sonidos
    for s in ("mesa_barajar", "mesa_repartir", "mesa_carta", "mesa_cante", "mesa_dado", "parchis_avanza", "parchis_come", "parchis_casa", "ajedrez_mueve",
              "ajedrez_captura", "ajedrez_jaque", "mus_ordago", "aplausos", "abucheos", "karaoke_izq", "karaoke_centro", "karaoke_der", "karaoke_fallo",
              "karaoke_base_1", "karaoke_base_2", "karaoke_base_3", "torneo_anuncio"):
        assert s in catalogo_sonidos.FICHAS and s in robot.app.mez.sonidos, s
    for k in ("ajedrez", "karaoke", "pesca"):
        assert ayuda.TECLAS_OCIO[k]


def test_partida_antigua_sin_mesa(robot):
    p = _partida(robot)
    d = p.a_dict()
    d["jugador"].pop("mesa", None)
    robot.app.empezar_partida(d)
    q = robot.app.partida
    assert T.estado(q)["campeones"] == [] and K.estado(q)["karaoke"] == {}
