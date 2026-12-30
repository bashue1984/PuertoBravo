"""Los patrocinios salen del cierre real, nunca de las apuestas, el abandono ni la práctica."""
import random

import pygame

from juego import ferias_vivas, ingresos_juegos, menus_vida_prot, ocio, ocio_juegos, ocio_mesa, pantallas
from juego import vida_protagonista
from juego.menus import Menu
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_187_deportes import _elegir_todo
from pruebas.test_carreras_epocas import abrir, completar, partida
from pruebas.test_ferias_vivas import llegar


def _ultimos(p):
    return ingresos_juegos._archivo(p).get("noticias", [])


def _preparar(robot):
    p = _partida(robot)
    p.cfg["patrocinios_juegos"] = "todos"
    p.j.dinero = 5000
    return p


def test_liga_surf_y_club(robot):
    p = _preparar(robot)
    dp = p.sis.deportes
    dp.apuntarse()
    dp.partido(liga=True, azar=random.Random(17))
    antigua = p.app.pila[-1].opciones[0].accion
    _elegir_todo(robot)
    antigua()
    assert len(_ultimos(p)) == 1 and _ultimos(p)[0]["nombre"] == "Liga de fútbol del barrio"
    assert _ultimos(p)[0]["rival"]
    dp.surf(azar=random.Random(3))
    _elegir_todo(robot)
    assert _ultimos(p)[0]["nombre"] == "Sesión de surf"
    p.combate_club_ganado({"club": {"id": "boxeo"}, "titulo": "Boxeo"})
    assert _ultimos(p)[0]["nombre"] == "Boxeo"
    assert len(ingresos_juegos.boletines(p, "deportes")) == 3


def test_juegos_con_un_amigo_cobran_ambos_una_vez(robot):
    p = _preparar(robot)
    amigo = {"nombre": "Luz", "amistad": 75}
    otro = dict(amigo)
    p.j.conocidos.extend([otro, amigo])
    rival = dict(ocio.rival_de_amigo(amigo), ficha=amigo)
    for juego in ("billar", "dardos", "bolos", "golf", "tenis", "pulsos"):
        ctx = {"juego": juego, "rival": rival}
        antes = p.j.dinero
        ocio.terminar(p, ctx, "empate")
        ocio.terminar(p, ctx, "empate")
        assert p.j.dinero == antes + _ultimos(p)[0]["pagos"]["jugador"]
        assert _ultimos(p)[0]["rival"] == "Luz"
    rival = ocio_mesa.rival_amigo(amigo)
    ocio_mesa.terminar(p, {"juego": "ajedrez", "rival": rival, "rivales": [rival]}, "empate")
    assert len(_ultimos(p)) == 7 and otro["amistad"] == 75
    assert amigo["ingresos_juegos"] == sum(r["pagos"]["rival"] for r in _ultimos(p))
    assert "ingresos_juegos" not in otro


def test_mesa_sin_apuesta_y_rechazo_de_practica(robot):
    p = _preparar(robot)
    for resultado, modo in (("pierde", "derrota"), ("gana", "victoria"), ("empate", "empate")):
        ctx = {"juego": "ajedrez"}
        ocio_mesa.terminar(p, ctx, resultado)
        assert _ultimos(p)[0]["resultado"] == modo
    assert _ultimos(p)[0]["nombre"] == "Ajedrez"
    _poner(p, "practicar_al_perder")
    ocio_mesa.terminar(p, {"juego": "mus"}, "pierde")
    ocio.terminar(p, {"juego": "tenis"}, "pierde")
    ocio.terminar(p, {"juego": "tenis"}, "gana")
    assert len(_ultimos(p)) == 4 and _ultimos(p)[0]["nombre"] == "Tenis"


def test_apuestas_retos_abandonos_y_modo_festival_no_cobran(robot):
    p = _preparar(robot)
    for ctx in ({"juego": "bolos", "apuesta": 10}, {"juego": "caballos"}, {"juego": "poquer"},
                {"juego": "dardos", "desafio": True}, {"juego": "golf", "practica": True}):
        ocio.terminar(p, ctx, "gana")
    ocio.terminar(p, {"juego": "tenis"}, "abandona")
    ocio.terminar(p, {"juego": "golf"}, "solo")
    ocio_mesa.terminar(p, {"juego": "brisca", "apuesta": 20}, "gana")
    ocio_mesa.terminar(p, {"juego": "ajedrez"}, "abandona")
    for modo in ("festival", "no"):
        p.cfg["patrocinios_juegos"] = modo
        ocio_mesa.terminar(p, {"juego": "parchis"}, "gana")
    assert not _ultimos(p)


def test_circuito_con_puesto_que_no_es_primero(robot):
    p = _preparar(robot)
    ficha = p.datos["pruebas_deportivas"][0]
    c = ocio_juegos.Prueba(p.app, p, {"juego": "pruebas", "prueba": ficha, "rival": {"tipo": "solo"}})
    p.app.abrir(c)
    c.t = max(r["total"] for r in c.rivales) + 1
    c._meta()
    assert _ultimos(p)[0]["resultado"] == "derrota"
    assert _ultimos(p)[0]["nombre"] == ficha["nombre"]


def test_aurora_solo_la_meta(robot):
    p = partida(robot)
    p.cfg["patrocinios_juegos"] = "todos"
    abrir(p, 2186, True)
    elegir(robot, "Copa orbital")
    elegir(robot, "Cápsulas de carreras")
    c = p.app.pila[-1]
    c.meta(1)
    assert not _ultimos(p)
    completar(robot)
    c.meta(1)
    assert len(_ultimos(p)) == 1
    assert ingresos_juegos._archivo(p)["sedes"]["aurora"]["eventos"] == 1


def test_feria_en_tres_turnos_y_sin_cobrar_por_salir(robot):
    p = llegar(robot, "recinto_ferial")
    p.cfg["patrocinios_juegos"] = "todos"
    elegir(robot, "Comprar cinco")
    elegir(robot, "Pesca de patitos")
    robot.tecla(pygame.K_ESCAPE)
    assert not _ultimos(p)
    elegir(robot, "Laberinto de espejos")
    pantalla = p.app.pila[-1]
    for i in pantalla.serie:
        elegir(robot, ferias_vivas.lados()[i])
    pantalla.elegir(0, 2)
    assert len(_ultimos(p)) == 1 and _ultimos(p)[0]["resultado"] == "victoria"


def test_memoria_tiro_y_consola(robot):
    p = _preparar(robot)
    for clase in (pantallas.SimonSonoro, pantallas.TiroAlBlanco):
        pantalla = clase(p.app, p)
        p.app.abrir(pantalla)
        pantalla.aciertos, pantalla.sec = 10, [1] * 8
        pantalla._fin()
        pantalla._fin()
    juego = menus_vida_prot.JuegoRitmo(p, vida_protagonista.JUEGOS[0])
    p.app.abrir(juego)
    for _ in range(juego.rondas):
        juego.actualizar(10)
        robot.tecla(juego.nota[0])
    juego.actualizar(10)
    juego.acabar()
    assert juego.puntos == juego.rondas and _ultimos(p)[0]["nombre"] == juego.jg["nombre"]
    otro = menus_vida_prot.JuegoEsquivar(p, vida_protagonista.JUEGOS[1])
    p.app.abrir(otro)
    robot.tecla(pygame.K_ESCAPE)
    assert len(_ultimos(p)) == 3 and len(ingresos_juegos.boletines(p, "juegos")) == 2


def test_concurso_television(robot):
    p = _preparar(robot)
    escena = menus_vida_prot.concurso(p, vida_protagonista.CANALES[1], None, False)
    for _ in range(80):
        pantalla = p.app.pila[-1]
        if pantalla is escena:
            robot.tecla(pygame.K_RETURN)
            robot.frames(1)
        elif isinstance(pantalla, Menu) and pantalla.titulo.startswith("Pregunta"):
            pregunta = pantalla.titulo.split(": ", 1)[1]
            pantalla.i = int(next(x["correcta"] for x in vida_protagonista.PREGUNTAS if x["pregunta"] == pregunta))
            robot.tecla(pygame.K_RETURN)
        else:
            break
    assert len(_ultimos(p)) == 1 and _ultimos(p)[0]["resultado"] == "victoria"
