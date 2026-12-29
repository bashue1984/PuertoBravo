"""Páginas históricas, lugares en 1929 y expedientes independientes entre partidas."""
import json

import pygame
import pytest

from juego import cabildos, vidas_epocas as V
from pruebas.test_cabildos import hacer
from pruebas.test_comunidades import elegir, fila
from pruebas.test_diario_guerra import diario
from pruebas.test_rondas_cabildo import _tick
from pruebas.test_sanatorios import preparar, abrir


def andar(robot):
    robot.tecla(pygame.K_u)
    robot.frames(48, dt=.1)
    robot.tecla(pygame.K_RETURN)


@pytest.mark.parametrize("guerra,anio,acto,visita", [
    ("Primera", "1916", "Escribir con el capellán", "Visitar la sala de neurosis"),
    ("Segunda", "1942", "Abrir el refugio", "Visitar el puesto de agotamiento")])
def test_cuidados_voluntarios_y_pasos_sin_gastar_cupones(robot, guerra, anio, acto, visita):
    p = diario(robot)
    elegir(robot, guerra)
    elegir(robot, anio)
    fecha = p.dia, p.reloj, p.j.dinero
    elegir(robot, "Cuidados y refugios")
    elegir(robot, acto)
    elegir(robot, "Acompañar en silencio")
    elegir(robot, visita)
    elegir(robot, "Escuchar en privado")
    d = p.j.comunidad.bienestar["refugios"][anio]
    assert d["culto"] == "silencio" and d["sala"] == "escuchar"
    assert (p.dia, p.reloj, p.j.dinero) == fecha and "guerras" not in V.actual(p)
    elegir(robot, "Recorrer")
    andar(robot)
    elegir(robot, "Escuchar a")
    elegir(robot, "Guardar una copia")
    elegir(robot, "Acompañar a")
    assert d["sala_alta"] and d["sala_copia"]
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1].pausa_mundo
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Sala de lectura histórica")
    assert fila(p, "1521.") and fila(p, "1925.")


def test_campo_y_escuela_solo_en_su_epoca_sin_duplicar_rescate(robot):
    p = diario(robot)
    elegir(robot, "Segunda")
    elegir(robot, "1944")
    elegir(robot, "Cuidados y refugios")
    elegir(robot, "Recorrer")
    for nombre, clave in (("Campo de adoctrinamiento", "escuela"), ("Campo de concentración", "campo")):
        robot.tecla(pygame.K_l)
        elegir(robot, nombre)
        andar(robot)
        elegir(robot, "Escuchar a")
        vieja = fila(p, "Acompañar a").accion
        elegir(robot, "Acompañar a")
        antes = p.j.animo
        vieja()
        assert antes == p.j.animo
        robot.tecla(pygame.K_ESCAPE)
        assert p.j.comunidad.bienestar["refugios"]["1944"][clave + "_alta"]
    datos = json.loads(json.dumps(p.a_dict(), allow_nan=False))
    p.app.empezar_partida(datos)
    q = robot.p
    d = q.j.comunidad.bienestar["refugios"]["1944"]
    assert d["campo_alta"] and d["escuela_alta"] and not d.get("campo_copia")


def test_puerta_del_sanatorio_subsuelo_y_opcion(robot):
    p, l = preparar(robot, "new_calder")
    abrir(p, l)
    elegir(robot, "Cuidados y refugios")
    assert fila(p, "Velar a los ausentes")
    elegir(robot, "Recorrer")
    robot.tecla(pygame.K_g)
    assert not any(o.texto.startswith("Campo de") for o in p.app.pila[-1].opciones)
    elegir(robot, "Celda bajo el templo")
    andar(robot)
    elegir(robot, "Escuchar a")
    vieja = fila(p, "Guardar una copia").accion
    p.cfg["epoca_refugios"] = False
    vieja()
    assert not p.j.comunidad.bienestar["refugios"]["1929"].get("celda_copia")


def test_rondas_implican_una_persona_y_se_retiran_tras_salvarla(robot):
    p, l = preparar(robot, "new_calder")
    p.j.comunidad.nucleo["guerra_religiosa"] = True
    hacer(p, "abrir")
    _tick(p)
    d = cabildos.consultar(p)
    p.eventos.emitir("hora", hora=14)
    r = p.j.comunidad.bienestar["refugios"]["1929"]
    assert r["celda_presion"] == r["sala_presion"] == 1
    abrir(p, l)
    elegir(robot, "Cuidados y refugios")
    elegir(robot, "Recorrer")
    andar(robot)
    elegir(robot, "Escuchar a")
    elegir(robot, "Guardar una copia")
    elegir(robot, "Acompañar a")
    assert d["rondas"]["psiquiatria"]["final"] == "refugio"
    assert d["archivo_abierto"] and not d["rondas"]["inquisicion"]["final"]
