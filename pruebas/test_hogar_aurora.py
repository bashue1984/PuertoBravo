"""Viajar por invitación, salvar el progreso y devolver la superficie a sus habitantes."""
import json

import pygame
import pytest

from juego import alianza_alienigena as AA, ayuda_alienigena, hogar_aurora as H, nave_alienigena as N
from juego import socorro_aurora, espiritu
from pruebas.ayudas import elegir
from pruebas.test_alianza_alienigena import _a_pie
from pruebas.test_nave_alienigena import _campo
from pruebas.test_orbita import visitar


def tripulacion(robot, nave=N.ID):
    p = _campo(robot)
    _a_pie(p)
    AA.conversion(p)
    assert AA.rescatar(p, "mirador_puerto")
    v, texto = N.entregar(p, True, nave)
    assert v and v.propio, texto
    robot.tecla(pygame.K_f)
    assert p.j.veh is v
    return p


@pytest.mark.parametrize("modelo", [N.ID, N.PLATILLO, N.LANZADERA])
def test_oferta_al_subir_y_otra_vez_desde_el_telefono(robot, modelo):
    p = tripulacion(robot, modelo)
    assert p.app.pila[-1].titulo == "Aurora, mundo natal"
    elegir(robot, "Seguir a bordo")
    assert p.app.pila[-1] is p
    AA.paso(p, 1.)
    assert p.app.pila[-1] is p
    AA.menu(p)
    elegir(robot, "Recuperar Aurora")
    elegir(robot, "Viajar a Aurora")
    s = p.app.pila[-1]
    assert isinstance(s, H.Superficie)
    robot.tecla(pygame.K_F1)
    assert "negocia" in robot.dicho()
    assert s.clave == "delta" and "humano" in s.patrulla
    robot.tecla(pygame.K_RIGHT)
    robot.tecla(pygame.K_q)
    robot.tecla(pygame.K_SPACE)
    assert s.patrulla["humano"]["salud"] < s.reglas["salud"]
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Reanudar la misión")
    assert p.app.pila[-1].patrulla["humano"] == s.patrulla["humano"]


def test_sin_oferta_al_subir_al_inodoro(robot):
    p = tripulacion(robot, N.INODORO)
    assert p.app.pila[-1] is p and not H.opciones(p, AA.estado(p))


def test_regreso_por_teclado_una_sola_vez_y_cierre_de_senales(robot):
    p = tripulacion(robot)
    a = AA.estado(p)
    antes = p.mundo, p.pos(), p.j.veh, dict(a["miembros"])
    orbital = espiritu.estado(p).setdefault("meridiano", {"v": 1, "sector": 2})
    pendiente = AA._pendientes(p)[0]
    a["baliza"] = pendiente
    p.sis.socorro.estado(True)["senal"] = dict(destino=pendiente, fase="explorar")
    assert p.sis.socorro.datos()["favores"]
    elegir(robot, "Viajar a Aurora")
    s = p.app.pila[-1]
    visitar(robot, s, 4)
    assert s.clave == "delta"
    visitar(robot, s, 1)
    visitar(robot, s, 4)
    assert s.clave == "delta" and "hostiles" in robot.dicho()
    for i, sector in enumerate(H.DISTRITOS):
        assert s.clave == sector
        assert not H.liberada(a) and AA._pendientes(p)
        if i:
            assert "sable" in s.patrulla
        robot.tecla(pygame.K_t)
        if i:
            visitar(robot, s, 1)
        visitar(robot, s, 4)
    assert H.liberada(a) and a["aurora"]["distritos"] == list(H.DISTRITOS)
    assert "Hemos vuelto" in robot.dicho()
    assert not AA._pendientes(p) and not socorro_aurora.objetivo(p.sis.socorro)
    assert not p.sis.socorro.estado().get("senal") and "baliza" not in a
    assert p.sis.socorro.datos()["favores"] and orbital == {"v": 1, "sector": 2}
    assert antes == (p.mundo, p.pos(), p.j.veh, a["miembros"])
    assert not AA.rescatar(p, pendiente)
    p.sis.nucleo._auxilio_visitante = {"mapa": p.mundo, "espera": 4}
    ayuda_alienigena.paso(p, 1)
    assert p.sis.nucleo._auxilio_visitante is None
    for nombre in ("Arena de Aurora", "Carreras de Aurora"):
        plaza = p.app.pila[-1]
        elegir(robot, nombre)
        assert p.app.pila[-1] is not plaza
        robot.tecla(pygame.K_ESCAPE)
        assert p.app.pila[-1] is plaza
    elegir(robot, "Visitar El delta")
    paseo = p.app.pila[-1]
    assert paseo.visita and not paseo.patrulla and len(paseo.tripulacion.personal) == 4
    robot.tecla(pygame.K_j)
    assert robot.dicho()
    visitar(robot, paseo, 4)
    robot.tecla(pygame.K_ESCAPE)
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    assert H.liberada(AA.estado(p)) and not AA._pendientes(p)
    AA.menu(p)
    elegir(robot, "Aurora, mundo natal")
    elegir(robot, "Visitar Puerto de los tres soles")
    assert not p.app.pila[-1].patrulla


def test_gancho_caducado_y_opcion_conservan_avance(robot):
    p = tripulacion(robot)
    plaza = p.app.pila[-1]
    accion = plaza.opciones[0].accion
    robot.tecla(pygame.K_ESCAPE)
    accion()
    assert p.app.pila[-1] is p
    p.cfg["hogar_aurora"] = False
    assert H.opciones(p, AA.estado(p)) == []
    p.cfg["hogar_aurora"] = True
    AA.menu(p)
    elegir(robot, "Recuperar Aurora")
    elegir(robot, "Viajar a Aurora")
    s = p.app.pila[-1]
    robot.tecla(pygame.K_t)
    visitar(robot, s, 1)
    visitar(robot, s, 4)
    robot.tecla(pygame.K_ESCAPE)
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    AA.menu(p)
    elegir(robot, "Recuperar Aurora")
    elegir(robot, "Reanudar la misión")
    assert p.app.pila[-1].clave == "diques"


def test_recuperacion_por_combate_y_visita_despues_de_guardar(robot):
    p = tripulacion(robot)
    elegir(robot, "Viajar a Aurora")
    s = p.app.pila[-1]
    bajas = []
    for sector in H.DISTRITOS:
        assert s.clave == sector and s.patrulla
        for _ in range(50):
            if not s.patrulla:
                break
            if not s.blanco:
                robot.tecla(pygame.K_q)
            k = s.blanco
            if len(s.ruta(k)) > s.alcance("distancia"):
                robot.tecla(s.ruta(k)[0])
            else:
                robot.tecla(pygame.K_SPACE)
                if k not in s.patrulla:
                    bajas.append(k)
        assert not s.patrulla
        visitar(robot, s, 1)
        visitar(robot, s, 4)
    assert len(bajas) == 6 and set(bajas) == {"humano", "sable"}
    assert H.liberada(AA.estado(p))
    robot.tecla(pygame.K_ESCAPE)
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    assert H.liberada(AA.estado(p)) and not AA._pendientes(p)
    AA.menu(p)
    elegir(robot, "Aurora, mundo natal")
    elegir(robot, "Visitar El delta")
    paseo = p.app.pila[-1]
    assert paseo.visita and not paseo.patrulla
