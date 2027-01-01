"""Avisos a distancia, decisiones y registro compartido sin mezclar identidades ni depender de un móvil."""
import json

import pygame

from juego import menus_juego, telepatia_nucleo as T, defensa_propia, justicia_npc, nucleo_estado as NE
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_nucleo_leal import partida, miembro, persona
from pruebas.test_boda_penal import _iris
from pruebas.test_auxilio_nucleo import preparado
from pruebas.test_contactos_vivos import adulto
from pruebas.test_guardias_nucleo import hablar, invitacion


def test_escucha_en_ambas_direcciones_y_sin_cobertura(robot, monkeypatch):
    p = partida(robot)
    q = miembro(p, nombre="Iris Costa")
    tercero = persona(p, nombre="Testigo")
    rival = persona(p, tipo="enemigo", nombre="Tormenta")
    monkeypatch.setattr(p.sis.movil, "sin_bateria", lambda: True)
    monkeypatch.setattr(p.sis.movil, "cobertura", lambda: False)
    avisos = []
    monkeypatch.setattr(p, "decir", lambda t, *a, **k: avisos.append(t))
    p.son("alarma_robo", xy=(4, 27))
    p.son("alarma_robo", xy=(4, 27))
    assert len(avisos) == 1 and "Iris Costa" in avisos[0] and "4, 27" in avisos[0]
    defensa_propia.recibir(p, rival)
    defensa_propia.recibir(p, rival)
    justicia_npc.registrar(p, rival, tercero, tipo="ataque")
    justicia_npc.registrar(p, rival, q, tipo="ataque")
    for _ in range(2):
        p._t_audio += 3
        T.paso(p)
    assert sum("Tormenta va a por ti" in s for s in avisos) == 1
    assert sum("Tormenta me ataca" in s for s in avisos) == 1
    assert not any("Testigo" in s for s in avisos)
    assert p.j.estrellas == 0
    menus_juego.pausa(p)
    _elegir(robot, "Telepatía del núcleo")
    assert any(t.startswith("Iris Costa.") for t in _textos(robot)) and not any("Testigo" in t for t in _textos(robot))
    _elegir(robot, "Recuerdos compartidos")
    notas = " ".join(_textos(robot))
    assert "Tormenta me ataca" in notas and "Tormenta va a por ti" in notas
    robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Iris Costa")
    assert "Pedir ayuda a Iris Costa" in _textos(robot) and "Ayudar a Iris Costa" in _textos(robot)
    p.j.salud = q.salud = 1.
    _elegir(robot, "Pedir ayuda a Iris Costa")
    assert p.j.salud > 1
    _elegir(robot, "Ayudar a Iris Costa")
    assert q.salud > 1
    q.salud = 2.
    NE.ficha(p, q)["vida"]["muerto"] = True
    _elegir(robot, "Ayudar a Iris Costa")
    assert q.salud == 2.


def test_alarma_sin_nucleo_y_jugador_sin_posicion_falsa(robot):
    p = partida(robot)
    p.son("alarma")
    assert not T.opcion(p, lambda: p)
    assert not p.sis.nucleo.estado().get("telepatia")
    q = miembro(p, nombre="Iris")
    q.x, q.y = 25., 56.
    otro = persona(p, nombre="Iris")
    otro.x, otro.y = 18., 11.
    m = NE.ficha(p, q)
    assert "25, 56" in T.localizacion(p, m)
    q.x = 27
    assert "27, 56" in T.localizacion(p, m)
    q.salud = 10
    T.paso(p)
    assert "Necesito ayuda" in p.sis.nucleo.estado()["telepatia"][-1]
    p.en_servidor = True
    assert not T.opcion(p, lambda: p)


def test_buzon_limite_viaje_y_recarga(robot):
    p = partida(robot)
    q = miembro(p, nombre="Vera")
    p.hablar_con(q)
    _elegir(robot, "Saludar")
    assert any("Vera" in s for s in p.sis.nucleo.estado()["telepatia"])
    robot.tecla(pygame.K_ESCAPE)
    for i in range(47):
        T.recordar(p, "Historia " + str(i))
    T.recordar(p, "Historia 46")
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    assert p.sis.nucleo.estado()["telepatia"] == ["Historia " + str(i) for i in range(15, 47)]
    p.sis.nucleo.menu()
    _elegir(robot, "Telepatía del núcleo")
    _elegir(robot, "Recuerdos compartidos")
    assert p.app.pila[-1].opciones[0].texto == "Historia 46"


def test_iris_en_el_modulo(robot):
    p, s, q, r = _iris(robot)
    hablar(robot, s, q)
    _elegir(robot, invitacion(q))
    robot.tecla(pygame.K_ESCAPE)
    assert s.l.nombre in T.localizacion(p, NE.ficha(p, q))


def test_aviso_noqueado_y_acciones_de_la_partida(robot):
    p, f, q = preparado(robot)
    q.salud, q.noqueado = 0., 20.
    p.eventos.emitir("jugador", dt=0.01)
    notas = p.sis.nucleo.estado()["telepatia"]
    assert any("Necesito ayuda" in t and q.nombre in t for t in notas)
    sitio = next(iter(p.lugares.values()))
    p.eventos.emitir("evento", cual="entra_lugar", datos={"lugar": sitio.id, "tipo": sitio.tipo})
    assert sitio.nombre in notas[-1]
    assert not p.j.estrellas


def test_ubicacion_familiar_por_identidad_y_eventos_sin_coordenadas(robot):
    p, familia = adulto(robot)
    f = familia["madre"]
    f["confianza"] = 100
    assert p.sis.nucleo.agregar_familiar(f["id"])
    m = NE.ficha(p, f["cuerpo"])
    presentes = [q for q in p.personas if NE.identidad(p, q) == m["cuerpo"]]
    if presentes:
        q, = presentes
        assert f"{round(q.x)}, {round(q.y)}" in T.localizacion(p, m)
        p.personas.remove(q)
    assert p.lugares[f["lugar"]].nombre in T.localizacion(p, m)
    T.evento(p, "accion_lugar", {"lugar": []})
    assert p.sis.nucleo.estado()["telepatia"]


def test_aviso_de_un_companero_continua_y_se_puede_enviar_carino(robot, monkeypatch):
    p = partida(robot)
    q = miembro(p, nombre="Vera")
    rival = persona(p, tipo="enemigo", nombre="Tormenta")
    avisos = []
    monkeypatch.setattr(p, "decir", lambda t, *a, **k: avisos.append(t))
    T.alarma(p, "uno", (5, 2))
    T.ataque(p, rival, p.j)
    T.ataque(p, rival, q)
    menus_juego.pausa(p)
    _elegir(robot, "Telepatía del núcleo")
    _elegir(robot, "Recibir ayuda telepática. Sí")
    _elegir(robot, "Vera.")
    assert "Ayudar a Vera" in _textos(robot) and "Pedir ayuda a Vera" not in _textos(robot)
    avisos.clear()
    p._t_audio += 4
    T.paso(p)
    T.alarma(p, "dos", (1, 2))
    p._t_audio += 4
    T.paso(p)
    assert any("Tormenta me ataca" in s for s in avisos)
    assert not any("alarma" in s or "va a por ti" in s for s in avisos)
    p.j.animo = 10
    _elegir(robot, "Enviar cariño")
    assert p.j.animo > 10
    assert "Vera" in p.sis.nucleo.estado()["telepatia"][-1]


def test_espiritu_social_reaparece_y_reencarna_sin_duplicar(robot):
    from juego import ciclo_vida as C, nucleo_espiritu as NS
    p = partida(robot)
    r = C.social(p, "pa_bruno")
    assert r is not None
    c = r["cuerpo"]
    assert p.sis.nucleo._registrar(c, "Bruno Rubio", social="pa_bruno", genero="h")
    m = NE.ficha(p, c)
    anterior = c["id"]
    assert NS.entrar(p, c)
    assert "En espíritu" in T.localizacion(p, m)
    menus_juego.pausa(p)
    _elegir(robot, "Telepatía del núcleo")
    _elegir(robot, "Bruno Rubio.")
    _elegir(robot, "Invitar a Bruno")
    assert len(NS._actores(p, m["cuerpo"])) == 1
    assert not any(t.startswith("Invitar a Bruno") for t in _textos(robot))
    q = NS._actores(p, m["cuerpo"])[0]
    assert NE.espiritual(p, q)
    _elegir(robot, "Pedir al miembro que se reencarne")
    assert not NE.espiritual(p, q) and q.ciclo_vida is m["vida"] is r["cuerpo"]
    assert NS._actores(p, m["cuerpo"]) == [q] and m["cuerpo"] != anterior
    assert not any("reencarne" in t for t in _textos(robot))
    _elegir(robot, "Enviar cariño")
    assert "abrazo" in p.sis.nucleo.estado()["telepatia"][-1]


def test_importe_total_por_teclado_y_dos_ajustes_independientes(robot):
    p = partida(robot)
    q = miembro(p, nombre="Vera")
    p.j.dinero, p.j.banco = 10, 0
    menus_juego.pausa(p)
    _elegir(robot, "Telepatía del núcleo")
    _elegir(robot, "Recibir ayuda telepática. Sí")
    _elegir(robot, "Vera.")
    _elegir(robot, "Pedir dinero para cubrir un gasto")
    robot.tecla(pygame.K_2, 0, "2")
    robot.tecla(pygame.K_4, 0, "4")
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == 24 and q.dinero == q.tr_bolsillo["dinero"] == 59
    robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Compartir dinero con el núcleo")
    assert not T._recibir(p)
    _elegir(robot, "Vera.")
    assert not any(t.startswith("Pedir ") for t in _textos(robot))
    assert "Ayudar a Vera" in _textos(robot)
    assert not p.pagar(42)


def test_compartir_sin_tener_nucleo_en_la_infancia(robot):
    from pruebas.test_infancia_integracion import nueva
    p = nueva(robot)
    assert not NE.miembros(p)
    _elegir(robot, "Tu familia y sus edades")
    _elegir(robot, "Compartir dinero con el núcleo y la familia. Sí")
    assert p.sis.nucleo.estado()["compartir_fondos"] is False
    assert "Compartir dinero con el núcleo y la familia. No" in _textos(robot)
