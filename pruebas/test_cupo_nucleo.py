"""Los límites se comprueban al aceptar la invitación. Ningún cambio de mapa duplica una plaza."""
import json

import pygame

from juego import ciclo_vida as C, cupo_vecinos as CV, nucleo_estado as NE
from pruebas.test_nucleo_leal import partida, persona, miembro
from pruebas.test_cubiertas import preparar as embarcar
from pruebas.test_comunidades import elegir


def test_limite_normal_por_mapa_y_reencarnacion(robot):
    p = partida(robot, mundo_se_abre=False)
    miembros = [miembro(p, nombre="Amigo " + str(i)) for i in range(16)]
    inicial = p.mundo.id
    siguiente = persona(p)
    assert not p.sis.nucleo.agregar(siguiente)
    assert not CV.puede_socializar(p, siguiente)
    assert CV.puede_socializar(p, miembros[0])
    primero = NE.ficha(p, miembros[0])
    assert primero["mapa_alta"] == inicial
    assert p.sis.nucleo.religar(primero["id"], primero["cuerpo"], C.nuevo_cuerpo(p), "otra_vida")
    assert not p.sis.nucleo.agregar(siguiente)
    p.cambiar_mapa("monteferro", 100, 90)
    assert NE.ficha(p, miembro(p))["mapa_alta"] == "monteferro"
    assert len(NE.miembros(p)) == 17
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.app.partida
    p.app.pila[:] = [p]
    p.cambiar_mapa(inicial, 100, 90)
    assert not p.sis.nucleo.agregar(persona(p))
    assert len(NE.miembros(p)) == 17


def test_poblacion_completa_en_todo_el_mundo_y_captura_por_el_menu(robot):
    p = partida(robot)
    p.j.comunidad.nucleo["cupo_mapa"] = 200
    for i in range(199):
        m = miembro(p, nombre="Miembro " + str(i))
        NE.ficha(p, m)["mapa_alta"] = "monteferro"
        p.personas.remove(m)
    elegido = persona(p, nombre="Marly")
    p.objetivo = elegido
    p.sis.nucleo.menu()
    menu = p.app.pila[-1]
    accion = next(o for o in menu.opciones if o.texto.startswith("Invitar al núcleo a la persona")).accion
    miembro(p)
    accion()
    assert not NE.miembro(p, elegido) and not p.sis.nucleo.agregar(elegido)
    assert not p.sis.nucleo._registrar(C.nuevo_cuerpo(p), "Encarna")
    assert not CV.puede_socializar(p, elegido)
    menu.refrescar(False)
    assert not any(o.texto.startswith("Invitar al núcleo a la persona") for o in menu.opciones)
    assert not CV.disponibles(p, "agentes")
    p.app.pila[:] = [p]
    p.cambiar_mapa("monteferro", 100, 90)
    assert not p.sis.nucleo.agregar(persona(p))
    p.j.marli.conocida = True
    p.j.marli.amistad = 100
    assert p.sis.nucleo.agregar_anfitrion("visita:marli", "Marly", None)
    assert NE.miembros(p)["visita:marli"]["plaza_historia"]
    assert len(NE.miembros(p)) == 201


def test_reserva_infantil_unica_hasta_los_dieciocho_y_sin_gastar_por_la_trama(robot):
    p = partida(robot)
    p.j.comunidad.nucleo["cupo_mapa"] = 0
    p.j.infancia.datos.update(fase="infancia")
    C.cuerpo(p)["edad_dias"] = 17 * C.ANIO
    amigo = miembro(p)
    assert NE.ficha(p, amigo)["plaza_infancia"]
    assert p.sis.nucleo._registrar(C.nuevo_cuerpo(p, 44, "locutorio:encarna"), "Encarna")
    assert not NE.miembros(p)["locutorio:encarna"].get("plaza_infancia")
    for i in range(31):
        m = miembro(p)
        if i < 16:
            NE.ficha(p, m)["mapa_alta"] = "monteferro"
    assert not p.sis.nucleo.agregar(persona(p))
    assert sum(1 for f in NE.miembros(p).values() if f.get("plaza_infancia")) == 32
    assert p.sis.nucleo._registrar(C.nuevo_cuerpo(p, 18, "social:amistad_infancia:123"), "Ana")
    p.j.infancia.datos.clear()
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.app.partida
    assert sum(1 for f in NE.miembros(p).values() if f.get("plaza_infancia")) == 32
    assert not p.sis.nucleo.agregar(persona(p))


def test_sin_reserva_al_cumplir_dieciocho_y_una_historia_no_se_inventa(robot):
    p = partida(robot)
    p.j.comunidad.nucleo.update(cupo_mapa=0, cupo_peatones=0)
    p.j.infancia.datos["fase"] = "transicion"
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    ordinario = persona(p, nombre="Marly")
    ordinario.tag = "historia"
    ordinario._vida_social_id = "contacto_4711"
    assert not CV.puede_socializar(p, ordinario)
    assert not p.sis.nucleo.agregar(ordinario)
    assert not CV.registrar(p, ordinario, "peatones")
    assert CV.puede_socializar(p, social="contacto_marli")
    assert CV.puede_socializar(p, social="lucia")
    assert not CV.puede_socializar(p, social="contacto_4711")
    assert not CV.puede_socializar(p, preso="guardia_patio")
    assert not CV.puede_socializar(p, cuerpo={"id":"hogar:hijo:123"})


def test_limite_ajustable_no_expulsa_y_no_sube_por_mudanza(robot):
    p = partida(robot)
    q = miembro(p)
    p.sis.nucleo.menu()
    menu = p.app.pila[-1]
    next(o for o in menu.opciones if o.texto == "Población pacífica").accion()
    limites = p.app.pila[-1]
    assert "1 de 16" in limites.opciones[2].texto and "1 de 200" in limites.opciones[3].texto
    assert "0 de 32" in limites.opciones[4].texto
    limites.opciones[2].accion()
    lista = p.app.pila[-1]
    assert lista.opciones[lista.i].texto == "16"
    next(o for o in lista.opciones if o.texto == "0").accion()
    assert p.app.pila[-1] is limites and "1 de 0" in limites.opciones[2].texto
    assert NE.miembro(p, q) and CV.puede_socializar(p, q)
    assert not CV.puede_socializar(p, persona(p))


def test_migracion_de_partida_anterior_no_cambia_nombres_o_miembros(robot):
    p = partida(robot)
    p.j.comunidad.nucleo["cupo_mapa"] = 1
    q = miembro(p)
    registro = NE.ficha(p, q)
    ident = registro["id"]
    registro.pop("mapa_alta")
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.app.partida
    assert NE.miembros(p)[ident]["mapa_alta"] == p.mundo.id
    assert not CV.puede_socializar(p, persona(p))


def test_tripulacion_de_historia_y_viajeros_en_la_misma_cubierta(robot):
    robot.app.cfg["interiores_transporte"] = True
    p, _ = embarcar(robot, "fl_titanic")
    p.j.comunidad.nucleo["cupo_mapa"] = 0
    robot.tecla(pygame.K_f)
    elegir(robot, "Subir como pasajero")
    s = p.app.pila[-1]
    equipo = s.estado["equipo"]
    for puesto in ("musico", "tecnica", "oficial"):
        assert CV.puede_socializar(p, equipo[puesto])
    for puesto in ("pasaje", "viajero", "tienda"):
        assert not CV.puede_socializar(p, equipo[puesto])
