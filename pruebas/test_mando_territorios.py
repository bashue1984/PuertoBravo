"""El mando pertenece a la partida. La plantilla ordinaria y los vínculos no se convierten entre sí."""
import copy
import json

import pygame

from juego import estres_personas as EP, menus_extra, modo_banda as MB, nucleo_estado as NE, sistemas
from juego import telepatia_nucleo as T, justicia_npc
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_182_trucos import _poner
from pruebas.test_183_foro856_banda import _banda
from pruebas.test_nucleo_leal import partida, miembro, persona
from pruebas.test_nucleo_banda_cuerpo import preparado


def test_mando_por_territorios_revierte_y_guarda_sin_borrar_plantilla(robot):
    p = partida(robot)
    ordinarios = _banda(p, 2)
    ids = [f["id"] for f in ordinarios]
    amigo = miembro(p, nombre="Vera")
    assert not MB.nucleo(p)
    menus_extra.territorios(p)
    _elegir(robot, "Tu banda")
    _elegir(robot, "Quién dirige los barrios")
    acciones = p.app.pila[-1].opciones
    _elegir(robot, "Núcleo leal")
    assert MB.nucleo(p)
    assert "Núcleo leal" in _textos(robot) and "sin límite" in p.app.pila[-1].titulo
    assert not any("Reclutar a alguien" in t for t in _textos(robot))
    _elegir(robot, "Núcleo leal")
    assert any(t.startswith("Vera") for t in _textos(robot))
    assert not any(t.startswith("Quién dirige") for t in _textos(robot))
    robot.tecla(pygame.K_ESCAPE)
    assert any(t.startswith("Quién dirige") for t in _textos(robot))
    acciones[0].accion()
    assert MB.nucleo(p)
    assert not MB.esencial(p, ordinarios[0]) and NE.miembro(p, amigo)
    assert [f["id"] for f in p.j.banda_gente] == ids
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    assert MB.nucleo(p)
    p.sis.nucleo.menu()
    _elegir(robot, "Quién dirige los barrios")
    _elegir(robot, "Banda normal")
    assert not MB.nucleo(p) and any(s.startswith("Vera") for s in _textos(robot))
    robot.tecla(pygame.K_ESCAPE)
    menus_extra.territorios(p)
    _elegir(robot, "Tu banda")
    assert any("Reclutar a alguien" in t for t in _textos(robot))
    assert [f["id"] for f in p.j.banda_gente] == ids


def test_sin_limite_de_plazas_y_sin_reclutas_por_dinero(robot):
    p = partida(robot)
    p.j.territorios = []
    assert not MB.elegir(p, "xx") and MB.elegir(p, "nucleo")
    assert sistemas.cupo(p.j) == 0
    for i in range(105):
        miembro(p, nombre=f"Leal {i}")
    assert len(NE.miembros(p)) == 105 and not p.j.banda
    p.sis.nucleo.menu()
    assert any(t.startswith("Leal 104") for t in _textos(robot))
    robot.tecla(pygame.K_ESCAPE)
    _banda(p, n=1)
    p.j.dinero = 100000
    amigo = persona(p, nombre="Vecino")
    original = copy.deepcopy(p.j.banda_gente)
    assert not sistemas.reclutar(p)[0]
    assert not p.reclutar_persona(amigo)[0]
    assert not p.jus_contacto_banda("otro")[0]
    assert not p.bp_aceptar_candidato({"n": "Otro"})[0]
    sistemas.paga(p)
    assert p.j.dinero == 100000 and p.j.banda_gente == original
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    assert len(NE.miembros(p.app.partida)) == 105


def test_invencible_no_se_queda_en_el_suelo_ni_pide_auxilio(robot):
    p, f, q = preparado(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "invencible")
    assert MB.elegir(p, "nucleo")
    rival = persona(p, tipo="enemigo", nombre="Rival")
    salud = q.salud
    p.sis.heridos.herir(q, 500, autor=rival)
    assert q.salud == salud and not p.sis.heridos.noqueado(q)
    q.salud, q.noqueado = 0., 25.
    T.paso(p)
    assert q.salud > 0 and not p.sis.heridos.noqueado(q)
    justicia_npc.registrar(p, rival, q, tipo="ataque")
    notas = p.sis.nucleo.estado()["telepatia"]
    assert any("Estoy a salvo" in t for t in notas)
    assert not any("Necesito ayuda" in t for t in notas)


def test_estres_solo_se_protege_con_el_truco_elegido(robot):
    p = partida(robot, estres="normal")
    q = miembro(p)
    otro = persona(p, nombre=q.nombre)
    _poner(p, "sin_estres_policia", "sin_estres_relaciones")
    for a in (q, otro):
        EP.estado(p, a)["estres"] = 0
        EP.sumar_npc(p, a, 10, fuente="policia")
        EP.sumar_npc(p, a, 10, fuente="relaciones")
    assert EP.estado(p, q)["estres"] == 0 < EP.estado(p, otro)["estres"]
    EP.sumar_npc(p, q, 10, fuente="salud")
    assert EP.estado(p, q)["estres"] > 0


def test_revisar_pareja_no_despide_a_otra_esposa_del_nucleo(robot):
    p, f, q = preparado(robot)
    pareja = p.sis.pareja_banda
    pid = "banda_" + str(f["id"])
    pareja.st.banda[pid] = f["id"]
    p.j.pareja = "otra"
    pareja._revisar()
    assert pareja.ficha(pid) is f
    p.j.pareja = pid
    assert pareja.factor_infiel(pid) == 1.0
    pers = {"id": pid, "nombre": q.nombre}
    assert not pareja.dejar(pid, pers)
    assert pareja.ficha(pid) is f
    assert not any("tu banda" in o.texto for o in pareja.opciones_ficha(pid, pers, True, lambda: None))


def test_revisar_pareja_no_despide_al_personal_en_pausa(robot):
    p = partida(robot)
    f, = _banda(p, 1)
    pareja = p.sis.pareja_banda
    pareja.st.banda["ex"] = f["id"]
    assert MB.elegir(p, "nucleo")
    pareja._revisar()
    assert pareja.ficha("ex") is f
    assert MB.elegir(p, "regular")
    pareja._revisar()
    assert pareja.ficha("ex") is None
