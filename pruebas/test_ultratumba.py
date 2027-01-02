"""Recorridos por ambas regiones desde el móvil sin reescribir el mundo mortal."""
import json
from pathlib import Path

import pygame
import pytest

from herramientas.i18n.fusionar import problema
from juego import ciclo_vida as C, espiritu_estado as E, karma_vidas as K, ultratumba as U
from juego import mapas_ultratumba as M, menus_espiritu, necesidades_npc as N, crisis_cotidianas as CC
from pruebas.test_espiritu_core import partida, entrar
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_182_trucos import _poner
from pruebas.test_necesidades_npc import _persona


def _abrir(robot, reino="infierno", con_trucos=False):
    p = partida(robot, vida_realista=True, pacifismo=False)
    if con_trucos:
        _poner(p, "inmortal")
    else:
        entrar(p)
    menus_espiritu.abrir(p)
    _elegir(robot, "Viajar al Infierno" if reino == "infierno" else "Viajar al Cielo")
    s = robot.app.pila[-1]
    assert isinstance(s, M.Mapa) and s.reino == reino
    return p, s


def _ir(robot, s, n):
    s.destino = n
    for _ in range(40):
        if s.pos == s.puntos[n]:
            break
        robot.tecla(pygame.K_u)
    assert s.pos == s.puntos[n]
    robot.tecla(pygame.K_j)
    assert robot.app.pila[-1] is not s


def test_balizas_de_aurora_reencarnacion_y_paz(robot):
    p, s = _abrir(robot)
    e = U.consultar(p)
    assert "aurora:guardia" not in e["almas"]
    _ir(robot, s, 10)
    a = e["almas"]["aurora:guardia"]
    _elegir(robot, "Escuchar a Orun")
    _elegir(robot, "Acompañar a Orun")
    assert a["reino"] == "cielo"
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_m)
    _elegir(robot, "Viajar al Cielo")
    _ir(robot, s, 10)
    _elegir(robot, "Preguntar a Naira")
    _elegir(robot, "Preguntar a Orun")
    assert e["almas"]["aurora:navegante"]["decision"] == "quedarse"
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_m)
    _elegir(robot, "Regresar al mundo mortal")
    U.retornos(p)
    U.retornos(p)
    U.aurora(p)
    assert e["almas"]["aurora:guardia"]["reino"] == "mortal"
    cuerpos = [q for q in p.personas if getattr(q, "ciclo_vida", {}).get("id") == a["cuerpo"]]
    assert len(cuerpos) == 1 and cuerpos[0].ciclo_vida["especie"] == "aurora"


def test_cuerpo_sin_trucos_no_cruza_ni_crea_datos(robot):
    p = partida(robot)
    menus_espiritu.abrir(p)
    assert not U.puede(p) and not U.consultar(p)
    assert not any(t.startswith("Viajar al") for t in _textos(robot))


@pytest.mark.parametrize("reino", ["cielo", "infierno"])
def test_cinco_lugares_con_guia_y_opciones(robot, reino):
    p, s = _abrir(robot, reino)
    for n in range(1, 6):
        _ir(robot, s, n)
        assert len(_textos(robot)) >= 4
        robot.tecla(pygame.K_ESCAPE)
    _ir(robot, s, 6)
    if reino == "infierno":
        _elegir(robot, "Guiarme a")
        assert s.destino in range(1, 6) and s.guia
    assert E.observador(p)


def test_visiones_y_cruce_a_pie_en_ambos_sentidos(robot):
    p, s = _abrir(robot, "cielo")
    _ir(robot, s, 7)
    _elegir(robot, "Hablar con la Diosa")
    _elegir(robot, "Hablar con Dios Padre")
    _elegir(robot, "Hablar con ambos")
    _elegir(robot, "Abrazar")
    _elegir(robot, "Abrazar")
    assert U.consultar(p)["amparo"] == 1
    robot.tecla(pygame.K_ESCAPE)
    _ir(robot, s, 8)
    _elegir(robot, "Recorrer el puente")
    _elegir(robot, "Distinguir la estrella")
    _elegir(robot, "Pisar el umbral")
    assert U.consultar(p)["amparo"] == 2
    _elegir(robot, "Cruzar la cúspide")
    assert s.reino == "infierno" and s.pos == s.puntos[8]
    _ir(robot, s, 7)
    _elegir(robot, "Escuchar a la serpiente")
    _elegir(robot, "Renunciar")
    assert U.consultar(p)["visiones"]["paz"]
    robot.tecla(pygame.K_ESCAPE)
    _ir(robot, s, 8)
    _elegir(robot, "Cruzar la cúspide")
    assert s.reino == "cielo" and s.pos == s.puntos[8]


def test_rescate_y_reencarnacion_real_de_un_espiritu(robot):
    p, s = _abrir(robot)
    k = "eco:cristiana"
    a = U.consultar(p)["almas"][k]
    a.update(rebelde=True, prefiere_paz=False)
    antes = p.j.salud, p.j.dinero, p.mundo, p.pos()
    _ir(robot, s, 1)
    _elegir(robot, "Escuchar a Alba")
    assert a.get("enemiga")
    _elegir(robot, "Enemigo: Alba")
    _elegir(robot, "Escuchar a Alba")
    assert U.presion(p) == .8
    premio = next(o for o in robot.app.pila[-1].opciones if o.texto.startswith("Acompañar"))
    premio.accion()
    saldo = K.balance(p)
    premio.accion()
    assert saldo == K.balance(p) == 2 and a["reino"] == "cielo"
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_m)
    _elegir(robot, "Viajar al Cielo")
    _ir(robot, s, 1)
    _elegir(robot, "Preguntar a Alba")
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_m)
    _elegir(robot, "Regresar al mundo mortal")
    assert robot.app.pila[-1] is p and E.observador(p)
    assert (p.j.salud, p.j.dinero, p.mundo, p.pos()) == antes
    U.retornos(p)
    assert a["reino"] == "mortal"
    assert len([q for q in p.personas if getattr(q,"ciclo_vida",{}).get("id") == a["cuerpo"]]) == 1


@pytest.mark.parametrize("trucos", [False, True])
def test_reencarnar_desde_el_mapa_sin_doble_premio(robot, trucos):
    p, s = _abrir(robot, con_trucos=trucos)
    assert E.en_espiritu(p) != trucos
    cuerpo = C.cuerpo(p)["id"]
    robot.tecla(pygame.K_m)
    _elegir(robot, "Reencarnar desde aquí")
    aceptar = next(o for o in robot.app.pila[-1].opciones if o.texto.startswith("Sí, reencarnar"))
    aceptar.accion()
    aceptar.accion()
    assert E.datos(p)["reencarnaciones"] == 1 and not E.en_espiritu(p)
    assert C.cuerpo(p)["id"] != cuerpo and C.edad(p) == 18
    assert robot.app.pila == [p]


def test_caidas_no_matan_a_nadie_ni_dan_botin(robot):
    p, s = _abrir(robot)
    antes = p.j.salud, p.j.dinero, p.j.estrellas, len(p.objetos)
    e = U.consultar(p)
    for n, nombre in ((1, "Alba"), (2, "Joel")):
        _ir(robot, s, n)
        for _ in range(2):
            _elegir(robot, "Combatir con " + nombre)
        robot.tecla(pygame.K_ESCAPE)
    assert e["bajas"] == 3 and e["visitante"]["fuerza"] == 100
    assert e["visitante"]["caidas"] == 1
    _ir(robot, s, 6)
    _elegir(robot, "Presenciar un duelo")
    assert e["bajas"] == 4
    assert (p.j.salud, p.j.dinero, p.j.estrellas, len(p.objetos)) == antes
    assert all(a.get("fuerza", 100)==100 for a in e["almas"].values())
    assert p.j.stats["bajas_infierno"] == 2 and K.balance(p) == -3
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    assert U.consultar(p.app.partida)["bajas"] == 4


def test_historia_npc_y_presion_por_anos_reales(robot, monkeypatch):
    p = partida(robot, vida_realista=True, pacifismo=False, estres="fuerte")
    p.cfg["influencias_hostiles"] = True
    q = _persona(p)
    c = C.cuerpo(p,q)
    monkeypatch.setattr(U.AZAR, "random", lambda: 0.)
    for i in range(10):
        K.registrar(p, q, "muerte")
        K.registrar(p, acto="muerte")
        assert not U.consultar(p).get("influencia")
        U.dia(p, 365)
    assert K.destino(p) == K.destino(p,c) == "infierno"
    assert U.consultar(p).get("influencia")
    U.resistir(p)
    _poner(p, "inmortal")
    # Una partida marcada no oculta el intento. Se conserva la protección personal.
    salud = p.j.salud
    U.dia(p, 1)
    assert U.consultar(p).get("influencia") and p.j.salud == salud
    U.resistir(p)
    p.cfg["influencias_hostiles"] = False
    U.dia(p, 1)
    assert not U.consultar(p).get("influencia")
    q.muerto = True
    C.baja(p,q,False)
    C.baja(p,q,False)
    assert len(U.consultar(p)["almas"]) == 1
    assert U.consultar(p)["almas"]["vida:"+c["id"]]["nombre"] == q.nombre


def test_cortar_influencia_antes_de_golpe(robot):
    p, s = _abrir(robot, con_trucos=True)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    q = _persona(p)
    assert CC.iniciar(p,q,"espiritu")
    clave = q.crisis_cotidiana["origen"]
    U.consultar(p)["almas"][clave]["rebelde"] = False
    assert U.auxilio(p,clave,"escuchar")
    CC.pasar(p,[q],5)
    assert q.crisis_cotidiana["via"] == "liberacion"


def test_catalogo_de_las_dos_regiones():
    textos = json.loads(Path("data/idiomas/en/mods/ultratumba.json").read_bytes())["textos"]
    for k,v in textos.items():
        assert not problema(k,v), k
