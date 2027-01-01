"""La llamada sigue a la persona, aunque permanezca en el módulo o viva en otra época."""
import json

import pygame

from juego import menus_charla, menus_movil, nucleo_estado as NE, identidad_prision as IP, necesidades_npc as N
from juego import listin_papel as LP, menus_justicia
from pruebas.test_181_justicia_carcel import _condenar, _elegir, _partida, _textos
from pruebas.test_boda_penal import _iris, PEDIR
from pruebas.test_guardias_nucleo import hablar, invitacion
from pruebas.test_listin_papel import amistad
from pruebas.test_contactos_bano import abrir as abrir_contactos
from pruebas.test_184_epocas import _a_new_calder, _a_puerto_bravo
from pruebas.test_mensajes_pareja import _alerta
from pruebas.test_nucleo_leal import partida, miembro


def test_iris_en_el_turno_contesta_sin_crear_otra_persona(robot):
    p, s, q, r = _iris(robot)
    pid = IP.clave(q.prision_id)
    hablar(robot, s, q)
    _elegir(robot, invitacion(q))
    _elegir(robot, PEDIR)
    _elegir(robot, "Sí, acepto")
    robot.tecla(pygame.K_ESCAPE)
    _alerta(p)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    assert p.j.pareja == pid
    assert not any(k.get("social_id") == pid for k in p.j.conocidos)
    antes = p.jus_salida_dia(), p.dia, p.reloj, p.j.estrellas
    p.cfg["movil_categorias"] = "lista"
    menus_movil.movil(p)
    _elegir(robot, "Tus conocidos")
    assert len([t for t in _textos(robot) if t.startswith("Llamar a Iris Costa")]) == 1
    _elegir(robot, "Llamar a Iris Costa, tu esposa")
    assert "Iris Costa" in p.app.pila[-1].titulo and "Colgar" in _textos(robot)
    assert "a salvo" in robot.dicho()
    assert "aviso_noticias" not in p.j.relaciones[pid]
    _elegir(robot, "Colgar")
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    p.sis.nucleo.menu()
    assert any(t.startswith("Iris Costa, tu esposa") and "Llamarle por teléfono" in t for t in _textos(robot))
    _elegir(robot, "Iris Costa, tu esposa")
    assert "Iris Costa" in p.app.pila[-1].titulo
    assert "social:" + pid not in p.j.ciclo_vida["sociales"]
    _elegir(robot, "Colgar")
    robot.tecla(pygame.K_ESCAPE)
    abrir_contactos(robot, p)
    assert sum(t.startswith("Iris Costa") for t in _textos(robot)) == 1
    _elegir(robot, "Iris Costa, tu esposa")
    if "Llamarle por teléfono" in _textos(robot):
        _elegir(robot, "Llamarle por teléfono")
    assert "Iris Costa" in p.app.pila[-1].titulo and "Colgar" in _textos(robot)
    assert (p.jus_salida_dia(), p.dia, p.reloj, p.j.estrellas) == antes


def test_mismo_nombre_cuerpos_distintos_y_accion_caducada(robot):
    p = partida(robot)
    a = miembro(p, nombre="Nora")
    b = miembro(p, nombre="Nora")
    p.personas.remove(a)
    menus_charla.conocidos(p)
    llamadas = [o for o in p.app.pila[-1].opciones if o.texto.startswith("Llamar a Nora")]
    assert len(llamadas) == 2
    agenda = p.app.pila[-1]
    NE.ficha(p, a)["vida"]["muerto"] = True
    llamadas[0].accion()
    assert p.app.pila[-1] is agenda
    llamadas[1].accion()
    assert "Nora" in p.app.pila[-1].titulo
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    llamadas[1].accion()
    assert p.app.pila[-1] is p
    assert not b.muerto


def test_el_nucleo_aprende_en_una_leccion_y_puede_viajar(robot, monkeypatch):
    p, q, k = amistad(robot)
    q.ficha["confianza"] = 100
    assert p.sis.nucleo.agregar(q)
    p.app.pila[-1].refrescar(False)
    _elegir(robot, "Enseñar")
    assert LP.nivel(k) == 3
    robot.tecla(pygame.K_ESCAPE)
    vida = NE.ficha(p, q)["vida"]
    anterior = "new_calder"
    N.guardar(p, [q], anterior)
    p.personas.remove(q)
    p.mundo.epoca = 2026
    monkeypatch.setattr(p.sis.movil, "cobertura", lambda: True)
    assert not LP.impedimento(p, k, "movil")
    menus_charla.conocidos(p)
    assert len([t for t in _textos(robot) if t.startswith("Llamar a Eva")]) == 1
    _elegir(robot, "Llamar a Eva")
    _elegir(robot, "Invitar")
    presentes = [a for a in p.personas if NE.identidad(p, a) == vida["id"]]
    assert len(presentes) == 1 and presentes[0].ciclo_vida is vida
    assert not N._estado(p)["mapas"][anterior]
    assert not any(t.startswith("Invitar") for t in _textos(robot))
    assert k["epoca_listin"] == 1929


def test_invitar_desde_new_calder_conserva_las_pertenencias(robot):
    p = partida(robot)
    _a_new_calder(p)
    q = miembro(p, nombre="Tom")
    ident = NE.identidad(p, q)
    q.dinero = 314
    q.salud = 57.
    _a_puerto_bravo(p)
    assert not any(NE.identidad(p, a) == ident for a in p.personas)
    menus_charla.conocidos(p)
    _elegir(robot, "Llamar a Tom")
    _elegir(robot, "Invitar a Tom")
    llegado, = [a for a in p.personas if NE.identidad(p, a) == ident]
    assert (llegado.salud, llegado.dinero, llegado.arma) == (57., 314, "pistola")
    assert NE.ficha(p, llegado)["domina_equipo"]
    assert not any(f["cuerpo"].get("ciclo_vida", {}).get("id") == ident
                   for f in N._estado(p)["mapas"]["new_calder"])
    _elegir(robot, "Colgar")
    robot.tecla(pygame.K_ESCAPE)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    llegado, = [a for a in p.personas if NE.identidad(p, a) == ident]
    assert (llegado.salud, llegado.dinero, llegado.arma) == (57., 314, "pistola")


def test_ya_sois_contactos_al_entrar_en_el_nucleo(robot):
    p = partida(robot)
    q = miembro(p, nombre="Nora")
    p.hablar_con(q)
    assert "Pedirle el número y ser amigos" not in _textos(robot)
    assert "Llamar a Nora" in _textos(robot)
    _elegir(robot, "Llamar a Nora")
    assert "Nora" in p.app.pila[-1].titulo
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    p.sis.nucleo.menu()
    _elegir(robot, "Nora")
    assert "Saludar" in _textos(robot) and "Pedirle el número y ser amigos" not in _textos(robot)
    assert not p.j.conocidos


def test_no_hace_falta_buscar_al_companero_al_salir(robot):
    p = _partida(robot)
    _condenar(robot, p, 40)
    x = next(x for x in p.jus_presos_modulo() if x["oficio"] == "encargos")
    p.jus_sumar_confianza(x["id"], 100)
    menus_justicia.hablar_preso(p, x)
    anterior = next(o for o in p.app.pila[-1].opciones if o.texto == "Quedar en buscaros cuando salgas")
    _elegir(robot, "Invitar al núcleo: ")
    assert IP.del_nucleo(p, x["id"])
    assert "Quedar en buscaros cuando salgas" not in _textos(robot)
    anterior.accion()
    assert x["id"] not in p.jus()["contactos"]
    p.jus()["contactos"].append(x["id"])
    p.app.pila[-1].refrescar(False)
    assert "Ya tenéis el contacto para cuando salgas" not in _textos(robot)
