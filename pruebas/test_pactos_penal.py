"""Las decisiones se resuelven antes del gasto y antes de sacar a nadie del módulo."""
import pygame
import pytest

from juego import identidad_prision as IP, menus_justicia as MJ, justicia as J
from pruebas.test_fuga_colectiva import internos, forzar
from pruebas.test_poblacion_prision import entrar_modulo, guardias
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_vinculos_encuentros import _social
from pruebas.test_182_trucos import _poner


def escena(robot):
    p, s = entrar_modulo(robot)
    _social(p)
    p.cfg["sin_policia"] = False
    s.ronda = False
    return p, s, guardias(s)[0], guardias(s)[1], internos(s)[0]


def amor(p, q, n, estado="amor"):
    r = p.relacion(IP.clave(q.prision_id))
    r.update(afinidad=n, vinculo_penal=estado)
    return r


def test_antes_de_forzar_se_puede_desistir_sin_castigo(robot):
    p, s, a, g, i = escena(robot)
    amor(p, g, 80)
    antes = p.j.objetos["ganzua"] = 4
    forzar(robot, s, "principal")
    assert not s.ingreso.get("puerta_forzada") and not g.hostil
    assert p.j.objetos["ganzua"] == antes and p.jus_preso() is s.ingreso and not p.j.estrellas
    assert p.app.pila[-1] is s


def test_ayuda_sin_delatar_ni_traicionar_a_la_guardia(robot):
    p, s, g, a, i = escena(robot)
    amor(p, g, 100)
    z = s.mundo.plano.por_id["principal"]
    s.posiciones[g] = z["x"], z["y"]
    s.posiciones[a] = (48., 54.)
    forzar(robot, s, "principal")
    assert s.ingreso.get("puerta_forzada")
    with s.contexto():
        from juego import target_conversion, trucos_robo
        salud = g.salud
        assert not target_conversion.valido(p, g)
        assert not trucos_robo._tomar(p, g, manual=True)
        p.danar_persona(g, 20.)
        assert g.salud == salud and not a.hostil
        s.alertar_guardias(a)
        assert a.hostil and not g.hostil


def test_acuerdo_de_los_tres_para_un_rescate_sin_truco(robot):
    p, s, g, a, i = escena(robot)
    amor(p, g, 100)
    vinculo = amor(p, i, 97)
    s.ingreso["puerta_forzada"] = True
    s.objetivo = i
    robot.tecla(pygame.K_j)
    m = p.app.pila[-1]
    _elegir(robot, "Ayudar a este preso")
    assert i in s.gente and not IP.expediente(p, i.prision_id).get("fuga_ayudada")
    assert p.app.pila[-1] is m and not g.hostil
    vinculo["afinidad"] = 100
    _elegir(robot, "Ayudar a este preso")
    assert i not in s.gente and IP.expediente(p, i.prision_id)["fuga_ayudada"]
    assert not g.hostil and p.jus_preso() is s.ingreso


def test_se_cierra_la_salida_del_grupo_antes_de_quitar_al_primero(robot):
    p, s, g, a, i = escena(robot)
    amor(p, g, 100)
    amor(p, i, 85)
    s.ingreso["puerta_forzada"] = True
    todos = internos(s)
    forzar(robot, s, "oeste")
    assert p.jus_preso() is s.ingreso and internos(s) == todos
    assert not any(IP.expediente(p, q.prision_id).get("fuga_ayudada") for q in todos)


@pytest.mark.parametrize("ruta", ["principal", "plan", "rescate"])
def test_alarma_de_ruptura_solo_al_intentar_no_al_consultar(robot, monkeypatch, ruta):
    from juego import refuerzos_penal as R
    p, s, g, a, i = escena(robot)
    amor(p, g, 78, "despecho")
    peticiones = []
    monkeypatch.setattr(R, "movilizar", lambda mundo, ident: peticiones.append(ident) or "Aviso")
    p.j.objetos["ganzua"] = 3
    if ruta == "principal":
        z = s.mundo.plano.por_id["principal"]
        s.xy = z["x"], z["y"]
        robot.tecla(pygame.K_RETURN)
        assert not peticiones
        _elegir(robot, "Forzar la cerradura")
    elif ruta == "plan":
        MJ.fuga(p, J.PLANES[0], i.ficha)
    else:
        amor(p, i, 99)
        s.ingreso["puerta_forzada"] = True
        s.objetivo = i
        robot.tecla(pygame.K_j)
        assert not peticiones
        _elegir(robot, "Ayudar a este preso")
    assert peticiones == [g.prision_id] and g.hostil and a.hostil
    assert i in s.gente and p.jus_preso() is s.ingreso and p.j.objetos["ganzua"] == 3
    assert p.app.pila[-1] is s


def test_sin_busqueda_evade_la_alarma_y_un_guardia_caido_no_opina(robot):
    p, s, g, a, i = escena(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "sin_busqueda")
    amor(p, g, 78, "despecho")
    amor(p, a, 80)
    a.ko = 120
    forzar(robot, s, "principal")
    assert s.ingreso.get("puerta_forzada") and not p.j.estrellas and not g.hostil


def test_j_con_guardia_sin_romance_ni_cambio_de_condena(robot):
    p, s, g, a, i = escena(robot)
    p.cfg["pareja_familiar"] = p.cfg["adultos"] = False
    s.objetivo = g
    robot.tecla(pygame.K_j)
    m = p.app.pila[-1]
    assert m.titulo == g.nombre
    registro = IP.expediente(p, g.prision_id)
    assert all("paseo" not in o.texto for o in m.opciones)
    _elegir(robot, "Charlar con")
    assert registro["charla_guardia"] == p.dia and p.jus_preso() is s.ingreso
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s
    assert IP.clave(g.prision_id) not in p.j.relaciones


def test_j_con_guardia_y_paseo_de_descanso(robot):
    p, s, g, a, i = escena(robot)
    p.reloj = 20 * 60
    s.objetivo = g
    robot.tecla(pygame.K_j)
    m = p.app.pila[-1]
    assert m.titulo == g.nombre
    assert any("18:00" in o.ayuda for o in m.opciones if o.texto.startswith("Invitar a dar"))
    for _ in range(2):
        _elegir(robot, "Invitar a dar un paseo")
        if p.j.relaciones.get(IP.clave(g.prision_id), {}).get("afinidad"):
            break
        p.dia += 1
    assert p.j.relaciones[IP.clave(g.prision_id)]["afinidad"] > 0
    assert not g.hostil and not p.j.estrellas
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s
