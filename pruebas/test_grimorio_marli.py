"""El libro y las clases aportan al mismo dominio personal, también fuera de la cabaña."""
import json

import pygame

from juego import alianza_alienigena as AA, ciclo_vida as C, magia as M, marli as MR, menus_juego
from juego import poderes_orbita as PO
from pruebas.test_historica import ir, partida, pasado
from pruebas.test_hogar_aurora import tripulacion
from pruebas.test_226_marli_curandera import _entrar, _p
from pruebas.test_comunidades import elegir, fila


ESCUELA = "Grimorio y clases de Marli"
LIBRO = "Grimorio de Marli"


def escuela(robot):
    p = _p(robot, voces_grabadas=False)
    _entrar(robot, p)
    elegir(robot, ESCUELA)
    return p


def nombre(p, k):
    return M.ficha(p, k)["nombre"]


def test_comprar_no_es_leer_y_practica_a_distancia(robot):
    p = escuela(robot)
    dinero = p.j.dinero
    comprar = fila(p, "Comprar el grimorio").accion
    elegir(robot, "Comprar el grimorio")
    comprar()
    assert p.j.dinero == dinero - MR.AJ("consulta_precio")
    assert not M.aprendidos(p)
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Despedirte")
    menus_juego.menu_armas(p)
    elegir(robot, "Hechizos")
    elegir(robot, LIBRO)
    elegir(robot, "Leer el grimorio")
    assert M.aprendidos(p) == list(M.IDS) and all(M.dominio(p, k) == 5 for k in M.IDS)
    k = M.SUTURA
    foco = p.j.foco = 100
    elegir(robot, "Practicar " + nombre(p, k))
    assert M.dominio(p, k) == 10 and p.j.foco == foco - M.ficha(p, k)["coste"]
    elegir(robot, "Leer el grimorio")
    assert M.dominio(p, k) == 10
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, nombre(p, k))
    assert p.j.arma == k
    p.j.salud = 20.
    robot.tecla(pygame.K_SPACE)
    assert p.j.salud > 20 and M.dominio(p, k) == 15
    assert all(M.dominio(p, otra) == 5 for otra in M.IDS if otra != k)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    nuevo = p.app.partida
    assert C.cuerpo(nuevo)["magia"]["libro_marli"]
    assert nuevo.j.arma == k and M.dominio(nuevo, k) == 15 and k in M.aprendidos(nuevo)


def test_clase_antes_o_despues_del_libro_y_progreso_superior(robot):
    p = escuela(robot)
    uno, dos = M.PASO, M.CIRCULO
    antes = p.j.dinero
    clase = "Aprender " + nombre(p, uno) + " con Marli"
    vieja = fila(p, clase).accion
    elegir(robot, clase)
    vieja()
    assert M.aprendidos(p) == [uno] and M.dominio(p, uno) == 25
    assert p.j.dinero == antes - MR.AJ("consulta_precio")
    elegir(robot, "Comprar el grimorio")
    elegir(robot, "Leer el grimorio")
    assert M.dominio(p, uno) == 25 and M.dominio(p, dos) == 5
    p.j.foco = 100
    elegir(robot, "Practicar " + nombre(p, dos))
    assert M.dominio(p, dos) == 10
    elegir(robot, "Aprender " + nombre(p, dos) + " con Marli")
    assert M.dominio(p, dos) == 25
    elegir(robot, "Practicar " + nombre(p, uno))
    elegir(robot, "Leer el grimorio")
    assert M.dominio(p, uno) == 30 and M.dominio(p, dos) == 25
    assert p.j.dinero == antes - 3 * MR.AJ("consulta_precio")


def test_sin_dinero_sin_magia_y_ordenes_antiguas(robot):
    p = escuela(robot)
    p.j.dinero = 0
    elegir(robot, "Comprar el grimorio")
    elegir(robot, "Aprender " + nombre(p, M.RAYO))
    assert not C.cuerpo(p).get("magia")
    p.j.dinero = 900
    comprar = fila(p, "Comprar el grimorio").accion
    p.cfg["epoca_magia"] = False
    comprar()
    p.cfg["epoca_magia"] = True
    robot.tecla(pygame.K_ESCAPE)
    comprar()
    assert p.j.dinero == 900 and not C.cuerpo(p).get("magia")


def test_lectura_respeta_pacifismo_y_la_practica_cuesta_foco(robot):
    p = escuela(robot)
    p.cfg["pacifismo"] = True
    elegir(robot, "Comprar el grimorio")
    elegir(robot, "Leer el grimorio")
    assert not set(M.VIOLENTOS).intersection(C.cuerpo(p)["magia"]["hechizos"])
    p.j.foco = 0
    elegir(robot, "Practicar " + nombre(p, M.SUTURA))
    assert M.dominio(p, M.SUTURA) == 5
    p.cfg["pacifismo"] = False
    elegir(robot, "Leer el grimorio")
    assert set(M.aprendidos(p)) == set(M.IDS)



def test_el_libro_pasa_por_el_baul_sin_traspasar_lo_demas(robot):
    p = partida(robot, voces_grabadas=False)
    _entrar(robot, p)
    elegir(robot, ESCUELA)
    elegir(robot, "Comprar el grimorio")
    elegir(robot, "Leer el grimorio")
    elegir(robot, "Aprender " + nombre(p, M.PASO) + " con Marli")
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Despedirte")
    antes = C.cuerpo(p)
    assert not p.truco("legado_epocas") and not p.truco("inventario_epocas")
    pasado(p)
    assert C.cuerpo(p)["id"] != antes["id"]
    assert M.dominio(p, M.PASO) == 25
    robot.tecla(pygame.K_m)
    elegir(robot, "Vida de otras épocas")
    elegir(robot, LIBRO)
    p.j.foco = 100
    elegir(robot, "Practicar " + nombre(p, M.PASO))
    assert M.dominio(p, M.PASO) == 30
    ir(p, "casa_abuela")
    assert C.cuerpo(p)["id"] == antes["id"] and M.dominio(p, M.PASO) == 30
    robot.tecla(pygame.K_m)
    elegir(robot, "Vida de otras épocas")
    elegir(robot, "Viajes por la historia")
    elegir(robot, "Roma, año")
    elegir(robot, LIBRO)
    assert "30%" in fila(p, "Practicar " + nombre(p, M.PASO)).texto


def test_aurora_mantiene_psionica_y_no_confunde_las_dos_reservas(robot):
    p = tripulacion(robot)
    C.cuerpo(p)["magia"] = dict(v=1, oficio="bruja", hechizos=[M.PASO], dominio={M.PASO: 15},
                                libro_marli=True, formulas_marli=[M.PASO])
    p.j.foco = 100
    elegir(robot, "Viajar a Aurora")
    s = p.app.pila[-1]
    robot.tecla(pygame.K_i)
    elegir(robot, "Elegir Psiónica")
    elegir(robot, "Aprender Pantalla")
    energia = s.d["energia"]
    elegir(robot, "Hechizos")
    elegir(robot, "Practicar " + nombre(p, M.PASO))
    assert M.dominio(p, M.PASO) == 20 and s.d["energia"] == energia
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Activar Pantalla")
    assert PO.blindaje(p, s.d) == 8
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    menus_juego.menu_armas(p)
    elegir(robot, "Hechizos")
    elegir(robot, "Psiónica")
    elegir(robot, "Aurora, mundo natal")
    assert p.app.pila[-1].e is AA.estado(p)["aurora"] is s.d
    assert "pantalla" in PO._equipo(s.d)["aprendidos"]
    elegir(robot, "Aprender Senda")
    assert "senda" in PO._equipo(s.d)["aprendidos"]


def test_revisitar_aurora_conserva_poderes_sin_reiniciar_batalla(robot):
    p = tripulacion(robot)
    elegir(robot, "Viajar a Aurora")
    s = p.app.pila[-1]
    robot.tecla(pygame.K_i)
    elegir(robot, "Elegir Psiónica")
    elegir(robot, "Aprender Pantalla")
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    a = AA.estado(p)
    d = a["aurora"]
    d.update(repatriacion=True, sector=0)
    p.app.pila[-1].refrescar(False)
    elegir(robot, "Visitar El delta")
    paseo = p.app.pila[-1]
    assert paseo.visita and paseo.d is not s.d and not paseo.patrulla
    robot.tecla(pygame.K_i)
    elegir(robot, "Activar Pantalla")
    energia = paseo.d["energia"]
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    assert PO.blindaje(p, d) == 8 and d["energia"] == energia and d["repatriacion"]
