"""Aviso preventivo y disculpa de cierre sin adelantar el diálogo de la historia."""
import json

import pygame

from ayudas import elegir
from juego import nucleo_estado as NE, entrenamiento_nucleo as EN
from juego.menus import Dialogo
from pruebas.test_nucleo_leal import partida, miembro
from pruebas.test_recompensa_lozano import _oferta, _aparecer, IVAN
from juego import ciclo_vida as C, i18n, pacto_recompensa as PR, voces_dialogo


def _historia(robot):
    p = partida(robot)
    a, b = miembro(p, nombre="Iris"), miembro(p, nombre="Vera")
    m = dict(id="ensayo", titulo="Encubierto", pasos=[dict(tipo="dialogo",
             lineas=[["Narrador", "Primer aviso."], ["Narrador", "La misión exige una traición."]]),
             dict(tipo="ir", lugar="tienda_paco")])
    p.mision = dict(paso=-1, **{"def": m}, enemigos=[])
    p._siguiente_paso()
    return p, a, b


def test_aviso_en_segunda_frase_y_disculpa_individual(robot):
    p, a, b = _historia(robot)
    dialogo = p.app.pila[-1]
    robot.tecla(pygame.K_RETURN)
    assert dialogo.i == 1
    robot.tecla(pygame.K_n, pygame.KMOD_SHIFT)
    elegir(robot, "Iris")
    aviso = p.app.pila[-1]
    assert isinstance(aviso, Dialogo) and "perdón" in aviso.lineas[0][1].lower()
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is dialogo and dialogo.i == 1 and p.mision["paso"] == 0
    assert p.mision["avisados_nucleo"] == [NE.identidad(p, a)]
    p._limpiar_mision()
    assert NE.ficha(p, a)["disculpa_encargo"]["alias"] == "Encubierto"
    assert not NE.ficha(p, b).get("disculpa_encargo")
    p.sis.nucleo.menu()
    elegir(robot, "Pedir disculpas a Iris")
    assert len(p.app.pila[-1].lineas) == 4
    robot.tecla(pygame.K_ESCAPE)
    assert not NE.ficha(p, a).get("disculpa_encargo")


def test_aviso_colectivo_y_sin_repetir(robot):
    p, a, b = _historia(robot)
    robot.tecla(pygame.K_n, pygame.KMOD_SHIFT)
    elegir(robot, "Avisar a todo el núcleo")
    robot.tecla(pygame.K_ESCAPE)
    assert len(p.mision["avisados_nucleo"]) == 2
    assert set(p.mision["avisados_nucleo"]) == set(NE.miembros(p))
    assert not any(o.texto.startswith("Avisar a todo el núcleo") for o in p.app.pila[-1].opciones)
    robot.tecla(pygame.K_ESCAPE)
    p._limpiar_mision()
    assert all(NE.ficha(p, q).get("disculpa_encargo") for q in (a, b))
    p.sis.nucleo.menu()
    elegir(robot, "Disculpas por Encubierto")
    elegir(robot, "Pedir disculpas a todos juntos")
    assert len(p.app.pila[-1].lineas) == 2
    robot.tecla(pygame.K_ESCAPE)
    assert all(not NE.ficha(p, q).get("disculpa_encargo") for q in (a, b))


def test_entrenar_hasta_la_rendicion_y_disculpa_tras_cargar(robot):
    p = partida(robot)
    p.cfg["entrenamiento_nucleo"] = True
    assert p.sis.nucleo._registrar(C.nuevo_cuerpo(p, 34, IVAN), "Iván Lozano")
    assert p.caza_aceptar(_oferta(p))
    q = _aparecer(p)
    p.j.x, p.j.y = q.x, q.y
    q.dinero = 147
    antes = q.salud, q.arma, q.dinero
    for _ in range(3):
        assert EN.golpe(p, p.j, q, 50)
    assert p.caza_intro() and (q.salud, q.arma, q.dinero) == antes
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    p.sis.nucleo.menu()
    elegir(robot, "Pedir disculpas a Iván Lozano")
    assert "taller" in p.app.pila[-1].lineas[1][1]
    robot.tecla(pygame.K_ESCAPE)
    assert not NE.miembros(p)[IVAN].get("disculpa_encargo")


def test_abandonar_mantiene_al_aliado(robot):
    p = partida(robot)
    assert p.sis.nucleo._registrar(C.nuevo_cuerpo(p, 34, IVAN), "Iván Lozano")
    assert p.caza_aceptar(_oferta(p))
    q = _aparecer(p)
    p.j.x, p.j.y = q.x, q.y
    assert p.caza_alto()
    saldo = p.j.dinero
    p.caza_dejar()
    assert q in p.personas and NE.miembro(p, q) and not q.rendido and not q.caza
    assert p.j.dinero == saldo and not p.caza_intro()


def test_aviso_de_recompensa_desde_pausa_con_reparto_propio(robot, monkeypatch):
    p = partida(robot)
    assert p.sis.nucleo._registrar(C.nuevo_cuerpo(p, 34, IVAN), "Iván Lozano")
    assert p.caza_aceptar(_oferta(p))
    guion = []
    monkeypatch.setattr(voces_dialogo, "preparar", lambda p, clave, lineas: guion.extend(lineas))
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Avisar al núcleo antes de actuar")
    elegir(robot, "Iván Lozano")
    assert p.j.caza["avisados_nucleo"] == [IVAN]
    assert guion[-1][0] == "Paco" and p.app.pila[-1].lineas[-1][0] == "Iván Lozano"
    assert PR.papeles(dict(id="prision:chispas", nombre="Kevin Ruiz")) == {"Kevin Ruiz": "Chispas"}
    texto = guion[-1][1]
    en = i18n.en_idioma(texto, "en")
    assert "staged" in en and i18n.original(en) == texto
