"""El registro civil visita Monteferro sin trasladar a nadie ni crear un segundo cuerpo."""
import json

import pygame
import pytest

from juego import ciclo_vida as C, combate_interiores as CI, identidad_prision as IP, prision_prologo as PP, romance_penal as RP
from juego import seleccion_robo
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_guardias_nucleo import hablar, invitacion
from pruebas.test_poblacion_prision import guardias
from pruebas.test_prision_prologo import preparar
from pruebas.test_romance_penal import _inicio


PEDIR = "Pedir una boda en prisión"


def _iris(robot):
    p = preparar(robot)
    p.dia, p.reloj = 6571, 19 * 60
    p.cfg["adultos"] = p.cfg["pareja_familiar"] = True
    assert PP.ingresar(p.sis.infancia)
    robot.tecla(pygame.K_ESCAPE)
    p.sis.infancia.bloquear()
    s = p.app.pila[-1]
    q = next(g for g in guardias(s) if g.prision_id == "guardia_galeria")
    p.cfg["atraccion"], p.cfg["mi_genero"] = "mujeres", "h"
    p.j.estrellas = 5
    r = p.relacion(IP.clave(q.prision_id))
    r.update(estado="conocida", afinidad=100, ultimo=p.dia, vinculo_penal="amor",
             hoy={"penal_privado": p.dia, "penal_paseo": p.dia})
    assert not p.j.pareja and not RP._descansa(p, q)
    return p, s, q, r


@pytest.mark.parametrize("decision", ["se_queda", "sale"])
def test_iris_costa_boda_y_recarga_sin_cambiar_la_condena_ni_el_trabajo(robot, decision):
    p, s, q, r = _iris(robot)
    pid = IP.clave(q.prision_id)
    hablar(robot, s, q)
    _elegir(robot, invitacion(q))
    p.j.semilla = int(decision == "se_queda")
    _elegir(robot, "Pedirle que salga contigo de la prisión")
    assert IP.expediente(p, q.prision_id)["decision_guardia"] == decision
    antes = p.jus_salida_dia(), p.dia, p.reloj, p.j.estrellas, p.j.dinero
    _elegir(robot, PEDIR)
    confirmar = robot.app.pila[-1].opciones[1].accion
    _elegir(robot, "Sí, acepto")
    confirmar()
    assert (p.jus_salida_dia(), p.dia, p.reloj, p.j.estrellas, p.j.dinero) == antes
    assert not any(t.startswith(PEDIR) for t in _textos(robot))
    assert any("matrimonio registrado" in t for t in _textos(robot))
    assert p.j.pareja == pid and r["estado"] == "pareja" and r["vinculo_penal"] == "amor"
    assert r["compromiso"] == "casados" and r["boda_dia"] == p.dia and p.j.stats["bodas"] == 1
    robot.tecla(pygame.K_ESCAPE)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    nuevo = p.app.partida
    otra = next(g for g in guardias(nuevo.app.pila[-1]) if g.prision_id == q.prision_id)
    assert nuevo.j.pareja == pid and nuevo.hon_estado_pareja() == "casados"
    assert nuevo.persona_social(pid)["nombre"] == nuevo.nombre_social(pid) == "Iris Costa"
    assert nuevo.j.stats["bodas"] == 1 and IP.del_nucleo(nuevo, q.prision_id)
    registro = IP.expediente(nuevo, q.prision_id)
    assert registro["decision_guardia"] == decision and C.social(nuevo, pid) is registro
    assert registro["cuerpo"] is otra.ciclo_vida
    assert "social:" + pid not in C.estado(nuevo)["sociales"]
    lugar = nuevo.j.relaciones[pid]["lugar_salida_prision"]
    assert nuevo.persona_social(pid)["lugar"] == s.l.id != lugar
    nuevo.jus_fuga_hecha()
    CI.antes_transicion(nuevo)
    nuevo.sis.infancia.bloquear()
    escoltas = [a for a in nuevo.personas if getattr(a, "_vida_social_id", None) == pid]
    if decision == "sale":
        assert len(escoltas) == 1
        esposa = escoltas[0]
        assert esposa.ficha["contacto_id"] == pid
        assert C.cuerpo(nuevo, esposa) is C.social(nuevo, pid)["cuerpo"]
        assert nuevo.persona_social(pid)["lugar"] == lugar
    else:
        assert not escoltas
        assert nuevo.persona_social(pid)["lugar"] == s.l.id
    assert nuevo.j.pareja == pid and nuevo.hon_estado_pareja() == "casados"
    assert "social:" + pid not in C.estado(nuevo)["sociales"]


def test_turno_cancelacion_y_cambios_antes_de_dar_el_si(robot):
    p, s, q, r = _iris(robot)
    p.reloj = 12 * 60
    hablar(robot, s, q)
    menu = p.app.pila[-1]
    _elegir(robot, PEDIR)
    assert p.app.pila[-1] is menu
    p.reloj = 20 * 60
    _elegir(robot, PEDIR)
    _elegir(robot, "No, volver")
    assert p.app.pila[-1] is menu and not p.j.pareja
    for datos, clave, cambio in ((q.ficha, "interes", False), (q.ficha, "le_atraen", "m"),
                                 (r, "solo_amigos", True), (q.ciclo_vida, "edad_dias", 17 * C.ANIO),
                                 (C.cuerpo(p), "edad_dias", 17 * C.ANIO)):
        menu.refrescar(False)
        _elegir(robot, PEDIR)
        anterior = datos.get(clave)
        datos[clave] = cambio
        _elegir(robot, "Sí, acepto")
        assert not p.j.pareja and "contacto" not in r and not p.j.stats.get("bodas")
        if anterior is None:
            datos.pop(clave)
        else:
            datos[clave] = anterior
    for pareja in ("otra", ""):
        p.j.pareja = pareja
        if not pareja:
            p.relacion("otra").update(compromiso="casados", sep={"dia": p.dia})
        menu.refrescar(False)
        assert not any(t.startswith(PEDIR) for t in _textos(robot))


def test_interno_con_relacion_previa_y_sin_contenido_adulto(robot):
    p, s, q = _inicio(robot)
    p.cfg["adultos"] = False
    if RP._descansa(p, q):
        p.dia += 1
    pid = IP.clave(q.prision_id)
    r = p.relacion(pid)
    r.update(afinidad=85, vinculo_penal="amor")
    s.objetivo = q
    robot.tecla(pygame.K_j)
    _elegir(robot, PEDIR)
    _elegir(robot, "Sí, acepto")
    assert p.j.pareja == pid and p.hon_estado_pareja() == "casados"
    assert p.persona_social(pid)["nombre"] == q.nombre
    assert r["afinidad"] == 100 and C.social(p, pid)["cuerpo"] is q.ciclo_vida


def test_salir_sin_casarse_y_celebrar_la_boda_civil_con_j_en_persona(robot):
    p, s, q, r = _iris(robot)
    p.j.semilla = 0
    pid = IP.clave(q.prision_id)
    hablar(robot, s, q)
    _elegir(robot, invitacion(q))
    _elegir(robot, "Pedirle que salga contigo de la prisión")
    robot.tecla(pygame.K_ESCAPE)
    p.jus_fuga_hecha()
    CI.antes_transicion(p)
    p.sis.infancia.bloquear()
    assert not p.j.pareja and r["afinidad"] == 100
    assert p.persona_social(pid)["nombre"] == q.nombre
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    esposa = next(a for a in p.personas if getattr(a, "_vida_social_id", None) == pid)
    esposa.x, esposa.y = p.pos()
    p.reloj = 12 * 60  # En libertad ya no tiene turnos.
    p.objetivo = esposa
    seleccion_robo.anotar(p, esposa, "tab")
    robot.tecla(pygame.K_j)
    _elegir(robot, "Pedir una boda civil")
    esposa.x += 74
    _elegir(robot, "Sí, acepto")
    assert not p.j.pareja
    esposa.x, esposa.y = p.pos()
    _elegir(robot, "Pedir una boda civil")
    _elegir(robot, "Sí, acepto")
    assert p.j.pareja == pid and p.hon_estado_pareja() == "casados"
    assert p.j.stats["bodas"] == 1 and C.social(p, pid)["cuerpo"] is esposa.ciclo_vida
    assert "social:" + pid not in C.estado(p)["sociales"]
