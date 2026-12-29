"""La carrera tiene su propia prensa y oyentes sin cambiar la reputación policial."""
import copy
import json

import pygame

from juego import ciclo_vida, charla, prensa_trayectoria as prensa, vidas_epocas
from juego.entidades import Persona
from pruebas.test_historica import ir, partida, pasado


def preparar(robot):
    p = partida(robot, epoca_presente="pausa")
    pasado(p)
    linea = vidas_epocas.actual(p)
    linea["titanic"] = {"cuerpo": ciclo_vida.cuerpo(p)["id"], "trayectoria": {}}
    return p


def publicar(p):
    for anio in range(1913, 1929):
        assert prensa.registrar(p, anio, "Transatlántico", "El convoy llega a puerto.", 1200)


def test_prensa_por_vida_sin_repeticion_ni_pago(robot):
    p = preparar(robot)
    antes = p.j.dinero, p.j.reputacion, p.j.estrellas
    assert not prensa.fama(p) and not prensa.titulares(p)
    assert not prensa.registrar(p, 1929, "Tren", "Llegada.", 8)
    assert prensa.registrar(p, 1913, "Tren", "Llegada.", 8)
    assert 0 < prensa.fama(p) < 100
    assert not prensa.registrar(p, 1913, "Tren", "Duplicado.", 8)
    for anio in range(1914, 1929):
        assert prensa.registrar(p, anio, "Barco", "A salvo.", 10)
    noticias = prensa.titulares(p)
    assert prensa.fama(p) == 100 and len(noticias) == 16
    assert noticias[0].startswith("1928.") and "1913." in noticias[-1]
    assert "Tren" in noticias[-1] and "Duplicado" not in noticias[-1]
    assert (p.j.dinero, p.j.reputacion, p.j.estrellas) == antes
    datos = json.loads(json.dumps(copy.deepcopy(p.a_dict())))
    p.app.empezar_partida(datos)
    p = robot.p
    assert prensa.fama(p) == 100 and prensa.titulares(p) == noticias
    ir(p, "casa_abuela")
    assert not prensa.fama(p) and not prensa.titulares(p)
    assert noticias[0] not in p.vp_noticias()
    assert noticias[0] not in p.pe_diario()["secciones"]["portada"]
    pasado(p)
    assert prensa.fama(p) == 100 and prensa.titulares(p) == noticias
    vidas_epocas.actual(p)["titanic"]["cuerpo"] = "otra vida"
    assert not prensa.fama(p) and not prensa.titulares(p)


def test_radio_periodico_y_tele_no_mezclan_epocas(robot, monkeypatch):
    p = preparar(robot)
    guardado = copy.deepcopy(p.pe_diario())
    publicar(p)
    noticias = prensa.titulares(p)
    assert p.pe_diario()["secciones"]["portada"][0] == noticias[0]
    assert p.pe_guardar()["secciones"]["portada"].count(noticias[0]) == 1
    assert p.mc()["diario"] == guardado
    assert p.noticia() in noticias and any(t in noticias for t in p.vp_noticias())
    monkeypatch.setattr(p.sis.radio_propia, "noticias_por", lambda: "radio")
    p.t_noticia = 0
    p._noticias(1)
    assert noticias[0] in robot.dicho()
    p.t_noticia = 0
    p._noticias(1)
    assert noticias[1] in robot.dicho() and p.pe_diario()["secciones"]["portada"][0] == noticias[0]
    p.dia += 3
    assert p.noticia() not in noticias and len(prensa.titulares(p)) == 16
    p.t_noticia = 0
    p._noticias(1)
    assert p.t_noticia == 0


def test_j_reconoce_una_vez_y_respeta_a_quien_no_sigue_las_noticias(robot):
    p = preparar(robot)
    publicar(p)
    p.personas.clear()
    q = Persona("civil", *p.pos())
    p.personas.append(q)
    f = charla.ficha(q)
    oyentes = [k for k in range(1000) if prensa.reconoce(p, dict(f, nombre=str(k)))]
    assert 850 < len(oyentes) < 1000
    f["nombre"] = str(next(k for k in range(1000) if k not in oyentes))
    assert not prensa.reconoce(p, f)

    def conversar():
        antes = len(p.app.voz.registro)
        robot.tecla(pygame.K_j)
        voz = " ".join(p.app.voz.registro[antes:])
        assert "Hablas con" in voz
        robot.tecla(pygame.K_ESCAPE)
        return voz

    assert "Te reconozco" not in conversar()
    q = Persona("civil", *p.pos())
    p.personas[:] = [q]
    q.ficha = dict(f, nombre=str(oyentes[0]), presentado=False)
    p.j.equipo_especial["traje_sigilo"] = {"puesto": True, "minutos": 60}
    assert "Te reconozco" not in conversar()
    p.j.equipo_especial["traje_sigilo"]["puesto"] = False
    voz = conversar()
    assert "Te reconozco por las noticias" in voz and "El convoy llega a puerto." in voz
    assert "Te reconozco" not in conversar()
