"""El espectáculo nunca comparte la ruta de daño del lanzador."""
import copy
import json
from pathlib import Path

import pygame

from juego import menus_lugar, pirotecnia as PF
from pruebas.ayudas import elegir
from pruebas.test_nucleo_leal import miembro, partida, persona


def _grupo(robot):
    robot.tecla(pygame.K_i)
    elegir(robot, "Armas")
    elegir(robot, "Fuego y explosivos")
    return robot.app.pila[-1]


def _sonidos(p, monkeypatch):
    nombres = []
    monkeypatch.setattr(p, "son", lambda nombre, *args, **kw: nombres.append(nombre))
    return nombres


def test_armeria_recarga_guardado_y_seleccion(robot):
    p = partida(robot)
    p.j.dinero = 10000
    local = next(l for l in p.lugares.values() if l.tipo == "armeria")
    menus_lugar._armeria(p, local)
    elegir(robot, "Lanzador de fuegos artificiales")
    a = p.armas_d[PF.ID]
    assert p.j.dinero < 10000 and p.j.armas[PF.ID]["reserva"] == a["balas"]
    elegir(robot, "Munición para Lanzador de fuegos artificiales")
    robot.tecla(pygame.K_ESCAPE)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    assert p.j.armas[PF.ID]["reserva"] == 2 * a["balas"]
    p.elegir_arma("punos")
    _grupo(robot)
    elegir(robot, "Lanzador de fuegos artificiales")
    assert p.j.arma == PF.ID and p.app.pila[-1] is p


def test_espectaculo_pacifista_sin_dano_ni_alerta_y_sin_repetir(robot, monkeypatch):
    p = partida(robot, pacifismo=True)
    q = persona(p)
    p.objetivo = q
    p.dar_arma(PF.ID, 1)
    p.j.animo = 35
    mun = p.j.armas[PF.ID]
    mun.update(cargador=0, reserva=1)
    sonidos = _sonidos(p, monkeypatch)
    salud = q.salud, p.j.salud, p.j.estrellas
    grupo = _grupo(robot)
    vieja = next(o for o in grupo.opciones if "Exhibición de fuegos" in o.texto)
    elegir(robot, "Exhibición de fuegos")
    assert mun["reserva"] == 0 and p.j.animo > 35 and sonidos.count(PF.SONIDO) == 1
    elegir(robot, "Exhibición de fuegos")
    assert "sin_balas" in sonidos and sonidos.count(PF.SONIDO) == 1
    mun["reserva"] = 2
    vieja.accion()
    assert mun["reserva"] == 2 and sonidos.count(PF.SONIDO) == 1
    p.atacar()
    assert (q.salud, p.j.salud, p.j.estrellas) == salud and not q.hostil and p.objetivo is q
    assert mun["reserva"] == 2 and sonidos.count(PF.SONIDO) == 1


def test_todas_las_armas_municion_infinita_y_asalto_del_nucleo(robot, monkeypatch):
    p = partida(robot)
    p.truco_hacer("todas_las_armas")
    if not p.truco("municion_infinita"):
        p.truco_alternar("municion_infinita")
    q = miembro(p)
    p.objetivo = q
    mun = p.j.armas[PF.ID]
    antes = mun.copy()
    salud = q.salud
    sonidos = _sonidos(p, monkeypatch)
    _grupo(robot)
    elegir(robot, "Exhibición de fuegos")
    assert mun == antes and getattr(p.sis.nucleo, "asalto", None) is None
    elegir(robot, "Lanzador de fuegos artificiales")
    p.atacar()
    assert q.salud == salud and p.sis.nucleo.asalto.puntos[1] == 100 - p.armas_d[PF.ID]["dano"]
    assert sonidos.count(PF.SONIDO) == 2 and mun == antes


def test_disparo_normal_sobre_un_enemigo(robot, monkeypatch):
    p = partida(robot)
    q = persona(p, tipo="enemigo")
    q.hostil = True
    p.objetivo = q
    p.dar_arma(PF.ID)
    p.elegir_arma(PF.ID)
    salud = q.salud
    n = p.j.armas[PF.ID]["cargador"]
    sonidos = _sonidos(p, monkeypatch)
    monkeypatch.setattr("juego.combate.random.random", lambda: .01)
    p.atacar()
    assert p.j.armas[PF.ID]["cargador"] == n - 1
    assert q.salud < salud and PF.SONIDO in sonidos


def test_fiesta_de_casa_sin_arma_y_sin_regalo_si_no_paga(robot, monkeypatch):
    p = partida(robot, pacifismo=True)
    casa = next(l for l in p.lugares.values() if l.tipo == "casa" and l.id in p.j.propiedades)
    p.reloj = 11 * 60
    p.j.dinero = p.j.banco = 0
    sonidos = _sonidos(p, monkeypatch)
    menus_lugar._casa(p, casa)
    elegir(robot, "Fiesta con fuegos")
    assert PF.SONIDO not in sonidos and PF.ID not in p.j.armas
    p.j.dinero = 1000
    elegir(robot, "Fiesta con fuegos")
    assert p.j.dinero < 1000 and sonidos.count(PF.SONIDO) == 1 and PF.ID not in p.j.armas
    assert not p.j.estrellas


def test_textos_en_siete_idiomas():
    from herramientas.i18n.fusionar import problema
    from juego import i18n
    claves = None
    for idioma in ("de", "en", "pl", "pt", "ru", "vi", "zh"):
        ruta = Path(__file__).resolve().parents[1] / "data/idiomas" / idioma / "mods/pirotecnia.json"
        textos = json.loads(ruta.read_text(encoding="utf-8"))["textos"]
        claves = claves or set(textos)
        assert len(claves) == 9 and set(textos) == claves
        cargados = i18n._textos_de_mods(idioma, {})
        for es, texto in textos.items():
            assert not problema(es, texto), (idioma, es, texto)
            assert cargados[es] == texto
