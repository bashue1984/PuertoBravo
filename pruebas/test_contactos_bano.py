"""El acceso desde Baños respeta la agenda, la batería y la reclusión."""
import copy

import pygame
import pytest

from juego import contactos_bano as B, encuentros, inventario, seleccion_robo
from juego.menus import Menu
from pruebas.ayudas import elegir, partida
from pruebas.test_espera_prision import activar
from pruebas.test_romance_penal import _inicio
from pruebas.test_servicios_calle import _interes
from pruebas.test_contactos_vivos import adulto, numero


def abrir(robot, p):
    m = Menu(p.app, "Baños", lambda: B.opciones(p, lambda: p.app.pila[-1] is m))
    p.app.abrir(m)
    elegir(robot, "Contactos telefónicos")
    return p.app.pila[-1]


def etiquetas(menu):
    return [o.texto for o in menu.opciones if o.texto != "Volver"]


def amiga(p):
    k = dict(nombre="Conocida local", oficio="Estudiante", edad=22, mapa=p.mundo.id, dia=p.dia, ultimo=-1, vida_id="abc")
    p.j.conocidos.append(k)
    return k


def test_una_ficha_por_persona_y_llamada_con_telefono_vigente(robot, monkeypatch):
    p = partida(robot)
    k = amiga(p)
    p.j.conocidos.extend([dict(k, muerto=True, nombre="Ausente"), dict(k, pendiente=True, nombre="En espera")])
    p.j.conocidos.insert(0, copy.copy(k))
    m = abrir(robot, p)
    assert etiquetas(m) == [k["nombre"]]
    elegir(robot, k["nombre"])
    detalle = p.app.pila[-1]
    assert "Quedar en un sitio a una hora" in etiquetas(detalle)
    llamar = detalle.opciones[0].accion
    with monkeypatch.context() as mp:
        mp.setattr(p.sis.movil, "sin_bateria", lambda: True)
        llamar()
        assert k["ultimo"] == -1
    elegir(robot, "Llamarle")
    assert k["ultimo"] == p.dia
    k["ultimo"] = -1
    p.app.cerrar(detalle)
    llamar()
    assert k["ultimo"] == -1


def test_llamar_a_familia_no_es_una_cita_y_se_revalida_la_vida(robot):
    p, familia = adulto(robot)
    k = numero(p, familia["madre"])
    abrir(robot, p)
    elegir(robot, k["nombre"])
    detalle = p.app.pila[-1]
    assert etiquetas(detalle) == ["Llamarle por teléfono"]
    elegir(robot, "Llamarle")
    assert k["ultimo"] == p.dia
    k["ultimo"] = -1
    familia["madre"]["cuerpo"]["muerto"] = True
    detalle.opciones[0].accion()
    assert k["ultimo"] == -1


def test_vida_social_respeta_ocultos_y_habla_una_vez_al_dia(robot):
    p = partida(robot, adultos=True, vida_en_persona=True)
    a, b = [x for x in p.dato_adulto("personas") if encuentros.base(p, x) is not None][:2]
    r = p.relacion(a["id"])
    r["afinidad"] = 50
    p.relacion(b["id"])
    p.j.ocultos_social.append(b["id"])
    p.j.conocidos += [dict(social_id=x["id"], nombre=x["nombre"]) for x in (a, b)]
    m = abrir(robot, p)
    assert etiquetas(m).count(a["nombre"]) == 1 and b["nombre"] not in etiquetas(m)
    elegir(robot, a["nombre"])
    assert "Quedar en un sitio a una hora" in etiquetas(p.app.pila[-1])
    elegir(robot, "Llamarle")
    assert r["afinidad"] > 50
    logrado = r["afinidad"]
    elegir(robot, "Llamarle")
    assert r["afinidad"] == logrado
    elegir(robot, "Quedar en")
    assert len(p.app.pila) > p.app.pila.index(m) + 2
    plan = next(act for act in encuentros.planes(p) if encuentros.huecos_plan(p, a, act))
    elegir(robot, plan["nombre"])
    robot.tecla(pygame.K_RETURN)
    assert p.j.quedadas[0]["con"] == a["id"] and p.j.quedadas[0]["estado"] == "pendiente"


def test_en_prision_solo_se_llama_y_se_conserva_la_condena(robot):
    p, escena, _ = _inicio(robot)
    activar(p)
    preso = p.jus_preso()
    k = amiga(p)
    robot.tecla(pygame.K_i)
    elegir(robot, "Baños")
    elegir(robot, "Contactos telefónicos")
    elegir(robot, k["nombre"])
    assert etiquetas(p.app.pila[-1]) == ["Llamarle por teléfono"]
    elegir(robot, "Llamarle")
    assert k["ultimo"] == p.dia and p.jus_preso() is preso and escena in p.app.pila
    assert not p.j.quedadas


def test_desde_el_coche_se_invita_sin_mover_al_jugador_ni_al_contacto(robot):
    p = partida(robot)
    activar(p)
    k = amiga(p)
    v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    mapa, pos = p.mundo, p.pos()
    robot.tecla(pygame.K_i)
    elegir(robot, "Baños")
    elegir(robot, "Contactos telefónicos")
    elegir(robot, k["nombre"])
    elegir(robot, "Quedar en")
    robot.tecla(pygame.K_RETURN)
    assert p.j.quedadas[0]["con"] == "c:" + k["nombre"]
    assert p.j.quedadas[0]["estado"] == "pendiente" and p.j.veh is v
    assert p.mundo is mapa and p.pos() == pos


def test_una_persona_retenida_o_con_miedo_no_recibe_llamadas(robot, monkeypatch):
    p = partida(robot, adultos=True, vida_en_persona=True)
    a, b = p.dato_adulto("personas")[:2]
    for pers in (a, b):
        p.relacion(pers["id"])
        p.j.conocidos.append(dict(social_id=pers["id"], nombre=pers["nombre"]))
    p.j.agresion_social.miedo[a["id"]] = p.dia
    monkeypatch.setattr(p, "fp_retenido", lambda tipo, pid: {} if pid == b["id"] else None)
    m = abrir(robot, p)
    assert etiquetas(m) == ["No hay contactos disponibles."]
    elegir(robot, "No hay contactos")
    assert p.app.pila[-1].titulo == "Baños"


@pytest.mark.parametrize("limite", ["miedo", "amistad", "secuestro"])
def test_limites_sociales_en_ambas_invitaciones_y_al_confirmar(robot, limite):
    p, q = _interes(robot)
    assert p.intercambiar_numero(q)
    pid, nombre = q.ficha["contacto_id"], q.ficha["nombre"]
    p.j.relaciones[pid]["afinidad"] = 95
    seleccion_robo.anotar(p, q, "q")
    inventario.abrir(p)
    elegir(robot, "Baños")
    bano = p.app.pila[-1]
    assert any(nombre in t and "Proponer una cita" in t for t in etiquetas(bano))
    elegir(robot, "Proponer un encuentro privado")
    personas = p.app.pila[-1]
    assert nombre in etiquetas(personas)
    if limite == "amistad":
        p.j.relaciones[pid]["solo_amigos"] = True
        q._vida_social_id = None
    elif limite == "miedo":
        p.j.agresion_social.miedo[pid] = p.dia
        q.ficha.pop("contacto_id")
    else:
        p.fp()["secuestro"] = {"obj": {"tipo": "pareja", "id": pid}}
    elegir(robot, nombre)
    assert p.app.pila[-1] is personas
    personas.refrescar(False)
    assert nombre not in etiquetas(personas)
    robot.tecla(pygame.K_ESCAPE)
    bano.refrescar(False)
    assert not any(nombre in t and "Proponer una cita" in t for t in etiquetas(bano))
