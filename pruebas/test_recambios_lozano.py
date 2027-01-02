"""Un comercio a pie de calle y un solo Iván, aunque otro personaje use el mismo apodo."""
import json

import pygame

from ayudas import elegir
from juego import combate_interiores as CI, cupo_nucleo as CN, menus_lugar as ML
from juego import nucleo_estado as NE, oferta_propietario as OP, recambios_lozano as RL, rehabilitacion as RH
from pruebas.test_combate_interiores import preparar


def tienda(robot):
    p, _ = preparar(robot)
    p.cfg["horarios"] = "apagado"
    l = p.mundo.lugares[RL.LUGAR]
    p.j.x, p.j.y = l.x, l.y
    p.reloj = 720
    p.j.dinero = 50000
    return p, l


def test_se_puede_entrar_andar_comprar_y_salir(robot):
    p, l = tienda(robot)
    assert CI.es_edificio(l) and l.tipo == "tienda"
    assert p.pos() != (p.lug("desguace").x, p.lug("desguace").y)
    assert not p.j.ciclo_vida.get("titulares")
    assert OP.cotizar(p, l)[0][2:] == (RL.VIDA, "Iván Lozano")
    assert not p.j.ciclo_vida.get("titulares")
    n = p.j.objetos.get(RH.COMPONENTES, 0)
    ML.lugar(p, l)
    menu = p.app.pila[-1]
    elegir(robot, "Componente de vehículo")
    assert p.j.objetos[RH.COMPONENTES] == n + 1 and p.j.dinero == 49975
    elegir(robot, "Tus componentes y reparaciones")
    assert p.app.pila[-1] is not menu
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is menu
    entrar, = [o for o in menu.opciones if o.texto.startswith(("Paseo libre dentro", "Combatir dentro"))]
    entrar.accion()
    s = p.app.pila[-1]
    assert s.l is l and s is p._combate_interior
    robot.tecla(pygame.K_ESCAPE, pygame.KMOD_SHIFT)
    assert p.app.pila[-1] is menu
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p


def test_titular_es_ivan_no_kevin_y_sigue_siendo_el_mismo_tras_la_venta(robot):
    p, l = tienda(robot)
    p.j.comunidad.nucleo["cupo_mapa"] = 0
    p.truco_hacer("mesa_nucleo")
    titular = RL.registro(p)
    assert CN.historia(p, cuerpo=titular["cuerpo"])
    m = NE.ficha(p, titular)
    assert m["nombre"] == "Iván Lozano" and m["plaza_mesa"]
    assert m is not NE.ficha(p, "prision:chispas")
    assert "titular:" + l.id not in NE.miembros(p)
    assert OP.PE.comprar(p, l)
    assert titular["dinero"] == l.get("precio") and p.j.dinero == 50000 - l.get("precio")
    assert p.j.empresa[l.id]["decision_titular"]["miembro"] == m["id"]
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = p.app.partida
    assert NE.ficha(q, RL.registro(q))["id"] == m["id"]
    assert OP.PE.propio(q, l.id) and not OP.cotizar(q, q.lug(l.id))


def test_la_mesa_no_recluta_un_objetivo_activo(robot):
    p, l = tienda(robot)
    p.j.caza = {"id": RL.BUSCADO}
    p.truco_hacer("mesa_nucleo")
    assert NE.ficha(p, "prision:chispas") and not NE.ficha(p, RL.VIDA)
    assert p.j.caza["id"] == RL.BUSCADO


def test_un_local_vacante_no_resucita_al_antiguo_propietario(robot):
    p, l = tienda(robot)
    r = RL.registro(p)
    r["cuerpo"]["muerto"] = True
    assert not OP.cotizar(p, l)
    p.truco_hacer("mesa_nucleo")
    assert not NE.miembro(p, RL.VIDA) and "titular:" + l.id not in NE.miembros(p)
    assert OP.PE.comprar(p, l) and OP.PE.propio(p, l.id)
    assert "antiguo_propietario" not in p.j.empresa.get(l.id, {})
    assert not r.get("dinero") and r["cuerpo"]["muerto"]
