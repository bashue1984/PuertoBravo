"""Citas locales, sin hoteles, también al nadar y en los recintos de otras épocas."""
import pygame
import pytest

from juego import charla, citas_entorno as CE, encuentros_bano, noches, sanatorios_datos, seleccion_robo
from juego import menus_adultos, sistemas
from juego.entidades import Persona
from pruebas.test_180_noches import _adultos, _cerrar_hasta, _elegir, _lucia
from pruebas.test_comunidades import elegir, entrar, fila
from pruebas.test_encuentros_viaje import preparar
from pruebas.test_trato_universal import opciones


def persona(p, agua=False):
    q = Persona("civil", *p.pos(), nombre="Sara")
    charla.ficha(q).update(nombre="Sara", edad=32, genero="m", confianza=90, interes=True,
                           le_atraen="hm", disponible=True, calabazas=False)
    q.nadando = agua
    p.personas[:] = [q]
    return q


def test_cada_sede_tiene_tres_relatos_sin_repetir_y_el_ajuste_solo_quita_los_de_culto(robot):
    with _adultos(robot, citas_culto=False, vida_comunidades=True, vida_iglesias=True) as p:
        for f in p.datos["comunidades"]:
            if f["id"] in ("humanista", "cultural"):
                continue
            for clave in ("presente", "pasado"):
                l = p.lugares[f[clave]]
                assert CE.sede(l) == "patio", l.id
                assert not CE.permite(p, CE.sede(l))
        for centro, *_ in sanatorios_datos.CENTROS.values():
            l = p.lugares[centro]
            assert CE.sede(l) == "sanatorio" and CE.permite(p, CE.sede(l))
        for lugar in ("patio", "sanatorio", "agua"):
            textos = {CE.relato(p, lugar, "Sara") for _ in range(3)}
            assert len(textos) == 3 and all("Sara" in t for t in textos)


@pytest.mark.parametrize("sede", ["pb_com_musulmana", sanatorios_datos.CENTROS["puerto_bravo"][0]])
def test_personal_elige_una_cita_en_el_lugar_y_revalida_el_ajuste(robot, sede):
    with _adultos(robot, atraccion="todos", mi_genero="x", horarios="nada",
                  citas_culto=True, vida_comunidades=True, vida_realista=False) as p:
        _cerrar_hasta(robot, p)
        p.reloj = 720.
        l = entrar(p, sede)
        elegir(robot, "Personas de este lugar")
        robot.tecla(pygame.K_RETURN)
        f = next(iter(p.j.ciclo_vida["personal_lugares"].values()))["ficha"]
        f.update(disponible=True, le_atraen="hm", confianza=90, interes=True)
        p.app.pila[-1].refrescar(False)
        antigua = fila(p, "Proponer un encuentro privado").accion
        p.cfg["citas_culto"] = False
        p.app.pila[-1].refrescar(False)
        if CE.sede(l) == "patio":
            assert "Proponer un encuentro privado" not in opciones(robot)
            antigua()
            assert "privado_dia" not in f
            p.cfg["citas_culto"] = True
            p.app.pila[-1].refrescar(False)
        antes = p.reloj, p.j.dinero, p.pos()
        elegir(robot, "Proponer un encuentro privado")
        assert f["privado_dia"] == p.dia
        assert p.j.turnos_escena["cita_entorno:" + CE.sede(l)] == 1
        assert (p.reloj, p.j.dinero, p.pos()) == antes


def test_j_en_iglesia_no_salta_la_opcion_ni_desde_banos(robot):
    with _adultos(robot, atraccion="todos", citas_culto=False, vida_iglesias=True) as p:
        _cerrar_hasta(robot, p)
        l = p.lugares["iglesia"]
        p.j.x, p.j.y = l.x, l.y
        q = persona(p)
        assert CE.actual(p) == "patio"
        robot.tecla(pygame.K_j)
        assert not any(x.startswith(("Proponer una cita", "Proponer pasar un rato", "Proponerle ir")) for x in opciones(robot))
        assert not encuentros_bano.opciones(p, lambda: True)
        assert not p.proponer_aventura(q, aqui=True)
        assert noches.activo(p)


def test_cita_en_el_agua_sin_saltar_horas_ni_cobrar_y_rechazo_tardio(robot):
    with _adultos(robot, atraccion="mujeres", mi_genero="h", citas_culto=False, vida_realista=False) as p:
        _cerrar_hasta(robot, p)
        p.cambiar_mapa("mar", 1200., 800.)
        p.nadando, p.buceando = True, False
        q = persona(p, True)
        robot.tecla(pygame.K_j)
        o = fila(p, "Proponer una cita en el agua")
        assert o.ayuda
        for clave, valor in (("edad", 17), ("calabazas", True), ("genero", "h")):
            previo = q.ficha[clave]
            q.ficha[clave] = valor
            o.accion()
            assert "privado_dia" not in q.ficha
            q.ficha[clave] = previo
        q.dormido = True
        o.accion()
        assert "privado_dia" not in q.ficha
        q.dormido = False
        antes = p.reloj, p.dia, p.j.dinero, p.aire, p.pos()
        elegir(robot, "Proponer una cita en el agua")
        assert q.ficha["privado_dia"] == p.dia
        assert p.j.turnos_escena["cita_entorno:agua"] == 1
        assert (p.reloj, p.dia, p.j.dinero, p.aire, p.pos()) == antes
        assert "Proponer una cita en el agua" not in opciones(robot)


def test_cita_en_cubierta(robot):
    with _adultos(robot, atraccion="todos") as p:
        v, q = preparar(robot, p, "lancha")
        robot.tecla(pygame.K_j)
        elegir(robot, "Hablar con Sara")
        elegir(robot, "Proponer un encuentro a bordo")
        elegir(robot, "Aceptar la invitación")
        assert p.j.turnos_escena["cita_entorno:barco"] == 1 and p.j.veh is v


def test_j_desde_lancha_selecciona_a_quien_nada_sin_hacerle_subir(robot):
    with _adultos(robot, atraccion="todos") as p:
        _cerrar_hasta(robot, p)
        p.cambiar_mapa("mar", 1200., 800.)
        v = p.crear_vehiculo("lancha", *p.pos(), 0, None)
        p._subir(v, False, callar=True)
        q = persona(p, True)
        seleccion_robo.anotar(p, q, "radar")
        robot.tecla(pygame.K_j)
        assert fila(p, "Saludar")
        assert "Proponer una cita en el agua" not in opciones(robot)
        assert not getattr(q, "veh", None) and p.j.veh is v


def test_cita_estable_respeta_el_ajuste_y_el_patio_real(robot):
    with _adultos(robot, vida_en_persona=True, horarios="apagado", citas_culto=False) as p:
        _lucia(robot, p)
        _cerrar_hasta(robot, p)
        pers = p.persona_social("lucia")
        assert sistemas.empezar_paseo(p, pers)
        l = p.lugares["iglesia"]
        p.j.x, p.j.y = l.x, l.y
        p.acompanante["x"], p.acompanante["y"] = p.pos()
        menus_adultos.vida_social(p, directo="lucia")
        assert "Pasar un rato juntos aquí" not in opciones(robot)
        _cerrar_hasta(robot, p)
        p.cfg["citas_culto"] = True
        menus_adultos.vida_social(p, directo="lucia")
        elegir(robot, "Pasar un rato juntos aquí")
        _elegir(robot, "noche romántica")
        assert p.j.turnos_escena["cita_entorno:patio"] == 1
