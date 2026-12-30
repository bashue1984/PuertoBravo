"""El festival y la difusión entre mundos se prueban con los menús de una partida local."""
import json
import random

import pygame

from ayudas import al_juego
from juego import festival as F, hogar_aurora, juegos_plaza
from pruebas.test_comunidades import entrar, elegir, fila
from pruebas.test_cronicas_mundo import tomo
from pruebas.test_historica import partida, pasado, _poner


def volver(robot, n=1):
    for _ in range(n):
        robot.tecla(pygame.K_ESCAPE)


def abrir(robot, tecla=pygame.K_i):
    robot.tecla(tecla)
    elegir(robot, "Deportes, juegos y culturas")
    return robot.p.app.pila[-1]


def terminar(robot):
    m = robot.p.app.pila[-1]
    assert isinstance(m, F.PartidaCorta)
    for _ in range(100):
        if m.final:
            return m
        robot.tecla(pygame.K_RETURN)
    raise AssertionError(m.titulo)


def aurora(p):
    p.cfg["hogar_aurora"] = True
    a = p.j.comunidad.nucleo.setdefault("alianza_alienigena", {})
    a["aurora"] = {"aterrizaje": True, "repatriacion": True, "distritos": list(hogar_aurora.DISTRITOS)}
    hogar_aurora._abrir(p, a)


def test_menu_deporte_reglas_premio_unico_y_repeticion(robot):
    p = partida(robot)
    sede = abrir(robot)
    assert len(list(F.catalogo(p))) >= 120
    elegir(robot, "Deportes del mundo")
    elegir(robot, "Kabaddi")
    m = p.app.pila[-1]
    robot.tecla(pygame.K_F1)
    assert m.f["reglas"][:25] in robot.dicho()
    vieja = m.opciones[0]
    robot.tecla(pygame.K_RETURN)
    situacion = m.titulo
    vieja.accion()
    assert m.titulo == situacion
    terminar(robot)
    assert sede.marcas["kabaddi"]["total"] == 1
    assert "kabaddi" in sede.aprendidos
    elegir(robot, "Jugar de nuevo")
    assert p.app.pila[-1] is not m
    volver(robot)
    assert sede.marcas["kabaddi"]["total"] == 1
    elegir(robot, "Goalball")
    terminar(robot)
    assert sede.marcas["goalball"]["total"] == 1


def test_intercambio_entre_aurora_y_roma_con_guardado(robot):
    p = tomo(robot)
    elegir(robot, "Roma, año")
    elegir(robot, "Deportes, juegos y culturas")
    roma = p.app.pila[-1]
    assert not any(o.texto.startswith("Cine del mundo") for o in roma.opciones)
    elegir(robot, "Tableros y juegos")
    elegir(robot, "Juego real de Ur")
    terminar(robot)
    assert roma.marcas["tb_ur"]["total"] == 1
    al_juego(robot)
    aurora(p)
    elegir(robot, "Deportes, juegos y culturas")
    planetario = p.app.pila[-1]
    elegir(robot, "Introducir en esta época")
    elegir(robot, "Juego real de Ur")
    assert planetario.importados == {"tb_ur": "410"}
    elegir(robot, "Deportes de Aurora")
    elegir(robot, "Remo de las campanas")
    terminar(robot)
    al_juego(robot)
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    sede = abrir(robot, pygame.K_m)
    elegir(robot, "Introducir en esta época")
    vieja = fila(p, "Remo de las campanas")
    dinero = p.j.dinero
    elegir(robot, "Remo de las campanas")
    vieja.accion()
    assert p.j.dinero == dinero and sede.importados == {"aurora_remo": "aurora"}
    elegir(robot, "Deportes de Aurora")
    elegir(robot, "Remo de las campanas")
    terminar(robot)
    sedes = F.archivo(p)["sedes"]
    assert sedes["aurora"]["resultados"]["aurora_remo"]["total"] == 1
    assert sedes["2026"]["resultados"]["aurora_remo"]["total"] == 1
    assert "aurora_remo" not in sedes["410"]["introducidos"]


def test_cocina_cine_y_ensenanza_en_bloque(robot):
    p = partida(robot, horarios="nada")
    sede = abrir(robot)
    elegir(robot, "Sabores del mundo")
    p.j.salud, p.j.dinero = 60, 0
    elegir(robot, "Palov")
    assert "com_palov" not in sede.aprendidos
    p.j.dinero = 100
    vieja = fila(p, "Palov")
    elegir(robot, "Palov")
    vieja.accion()
    assert p.j.salud > 60 and p.j.dinero == 92 and sede.marcas["com_palov"]["total"] == 1
    volver(robot)
    elegir(robot, "Cine del mundo")
    elegir(robot, "El andén que falta")
    assert p.j.dinero == 84
    elegir(robot, "Repetir escena")
    assert "Escena 1 de 3" in robot.dicho()
    vieja = fila(p, "Siguiente escena")
    elegir(robot, "Siguiente escena")
    vieja.accion()
    assert "fm_tren" not in sede.aprendidos
    elegir(robot, "Siguiente escena")
    elegir(robot, "Repetir escena")
    assert sede.marcas["fm_tren"]["total"] == 1 and p.j.dinero == 84
    al_juego(robot)
    aurora(p)
    elegir(robot, "Deportes, juegos y culturas")
    planeta = p.app.pila[-1]
    elegir(robot, "Introducir en esta época")
    elegir(robot, "Enseñar todo lo aprendido")
    assert set(planeta.importados) == {"com_palov", "fm_tren"}
    elegir(robot, "Cine del mundo")
    assert "Introducido por ti" in fila(p, "El andén que falta").texto
    volver(robot)
    elegir(robot, "Sabores del mundo")
    assert "Introducido por ti" in fila(p, "Palov").texto


def test_salas_y_restaurantes_reales(robot):
    p = partida(robot, horarios="nada")
    entrar(p, "cine_pb")
    elegir(robot, "Cartelera del mundo")
    elegir(robot, "Escenario y tradición oral")
    elegir(robot, "El farol de papel")
    assert "garza de papel" in p.app.pila[-1].titulo
    volver(robot, 3)
    al_juego(robot)
    entrar(p, "bar_gaviota")
    elegir(robot, "Carta de otras culturas")
    elegir(robot, "Sabores del mundo")
    p.j.salud = 30
    elegir(robot, "Palov")
    assert p.j.salud > 30
    assert set(F.archivo(p)["aprendidos"]) == {"com_palov"}


def test_desactivar_partida_caducada_y_practica(robot):
    p = partida(robot)
    _poner(p, "practicar_al_perder")
    sede = abrir(robot)
    elegir(robot, "Juegos de plaza")
    elegir(robot, "Ecos del refugio")
    m = p.app.pila[-1]
    for _ in range(5):
        indice = m.estado["paso"]
        m.i = (m.estado["secuencia"][indice] + 1) % 3
        robot.tecla(pygame.K_RETURN)
    assert sede.marcas["plaza_palmas"] == {"total": 1, "practica": 1}
    elegir(robot, "Jugar de nuevo")
    m = p.app.pila[-1]
    p.cfg["encuentros_mundo"] = False
    robot.tecla(pygame.K_RETURN)
    assert m.estado["paso"] == 0
    al_juego(robot)
    p.cfg["sabores_mundo"] = p.cfg["relatos_mundo"] = False
    assert not F.opciones(p)
    p.cfg["sabores_mundo"] = True
    p.en_servidor = True
    assert not F.opciones(p)


def test_menu_de_1929_y_opciones_independientes(robot):
    p = partida(robot, deportes=False)
    pasado(p)
    sede = abrir(robot)
    assert sede.zona == "1929"
    assert not any(o.texto.startswith("Deportes del mundo") for o in sede.opciones)
    elegir(robot, "Cine del mundo")
    assert fila(p, "Silencio en el muelle")
    assert not any(o.texto.startswith("El andén que falta") for o in p.app.pila[-1].opciones)


def test_juegos_de_plaza_terminan_y_no_admiten_un_sexto_turno():
    azar = random.Random(612)
    for modo in juegos_plaza.MODALIDADES:
        f = {"modalidad": modo}
        resultados = set()
        for _ in range(500):
            e = juegos_plaza.iniciar(f, azar)
            for i in range(5):
                assert juegos_plaza.situacion(f, e)
                clave = azar.choice(juegos_plaza.acciones(f, e))[0]
                texto, final = juegos_plaza.jugar(f, e, clave, azar)
                assert texto and bool(final) == (i == 4)
            assert not juegos_plaza.acciones(f, e)
            assert juegos_plaza.jugar(f, e, clave, azar) == ("", None)
            resultados.add(final)
        assert resultados == {"victoria", "derrota"}, modo
