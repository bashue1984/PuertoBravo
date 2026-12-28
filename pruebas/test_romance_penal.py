"""Los vínculos siguen al interno o al guardia, sin cambiar su expediente ni su condena."""
import copy

import pygame

from juego import ciclo_vida as C, combate_interiores as CI, identidad_prision as IP, justicia as J, romance_penal as R
from juego.menus import Menu
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_poblacion_prision import entrar_modulo, guardias
from pruebas.test_regreso_monteferro import hablar, visitar


def _inicio(robot):
    p, s = entrar_modulo(robot)
    p.cfg["pareja_familiar"] = p.cfg["adultos"] = True
    p.cfg["atraccion"] = "todos"
    p.cfg["mi_genero"] = "x"
    p.reloj = 12 * 60
    return p, s, next(q for q in s.gente if not q.prision_guardia)


def _menu(p, q):
    def vigente():
        return p.app.pila[-1] is m

    m = Menu(p.app, q.nombre, lambda: R.opciones(p, q.prision_id, vigente))
    p.app.abrir(m)
    return m


def _citas(robot, p, q, meta):
    ident = IP.clave(q.prision_id)
    for _ in range(10):
        _elegir(robot, "Invitar a dar un paseo")
        r = p.j.relaciones.get(ident, {})
        if r.get("afinidad", 0) >= meta:
            return r
        p.dia += 1
    raise AssertionError("El vínculo no progresa")


def test_amor_independiente_con_interno_y_guardia_sin_duplicados_ni_favores(robot):
    p, s, interno = _inicio(robot)
    guardia = guardias(s)[1]
    antes = copy.deepcopy((p.jus_preso(), p.jus()["trato"]))
    for q in (interno, guardia):
        m = _menu(p, q)
        assert m.opciones[0].ayuda
        r = _citas(robot, p, q, 45)
        _elegir(robot, "Proponer una relación")
        assert r["vinculo_penal"] == "amor" and "contacto" not in r
        assert p.persona_social(IP.clave(q.prision_id)) is None
        assert "social:" + IP.clave(q.prision_id) not in C.estado(p)["sociales"]
        assert "Terminar la relación" in _textos(robot)
        p.dia += 1
        _citas(robot, p, q, 100)
        assert "Terminar la relación" not in _textos(robot)
        robot.tecla(pygame.K_ESCAPE)
    assert (p.jus_preso(), p.jus()["trato"]) == antes
    for q in (interno, guardia):
        r = p.relacion(IP.clave(q.prision_id))
        assert r["vinculo_penal"] == "amor" and r["afinidad"] == 100


def test_horario_guardias_y_ruptura_confirmada(robot):
    p, s, _ = _inicio(robot)
    iris, raul = guardias(s)
    assert R.en_servicio(p, iris.prision_id) and not R.en_servicio(p, raul.prision_id)
    m = _menu(p, iris)
    assert "18:00" in m.opciones[0].ayuda
    _elegir(robot, "Invitar a dar un paseo")
    assert IP.clave(iris.prision_id) not in p.j.relaciones
    p.reloj = 18 * 60
    assert not R.en_servicio(p, iris.prision_id) and R.en_servicio(p, raul.prision_id)
    r = _citas(robot, p, iris, 45)
    _elegir(robot, "Proponer una relación")
    _elegir(robot, "Terminar la relación")
    robot.tecla(pygame.K_ESCAPE)
    assert r["vinculo_penal"] == "amor"
    _elegir(robot, "Terminar la relación")
    _elegir(robot, "Sí, terminar")
    assert r["vinculo_penal"] == "despecho"
    assert not iris.hostil and not p.j.estrellas


def test_sin_interes_no_hay_castigo_ni_premio_y_no_se_aceptan_callbacks_caducados(robot):
    p, s, q = _inicio(robot)
    q.ficha["disponible"] = False
    m = _menu(p, q)
    _elegir(robot, "Invitar a dar un paseo")
    assert IP.clave(q.prision_id) not in p.j.relaciones
    assert not q.hostil and not p.j.estrellas
    q.ficha.pop("disponible")
    for campo, valor in (("_familia_id", "madre"), ("hostil", True), ("inconsciente", True),
                         ("dormido", True), ("rehen", True), ("muerto", True)):
        anterior = getattr(q, campo, None)
        setattr(q, campo, valor)
        assert R.opciones(p, q.prision_id, lambda: True) == []
        setattr(q, campo, anterior)
    q.ciclo_vida["edad_dias"] = 17 * C.ANIO
    assert not R.opciones(p, q.prision_id, lambda: True)
    q.ciclo_vida["edad_dias"] = 30 * C.ANIO
    C.cuerpo(p)["edad_dias"] = 17 * C.ANIO
    assert not R.opciones(p, q.prision_id, lambda: True)
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    accion = m.opciones[0].accion
    robot.tecla(pygame.K_ESCAPE)
    accion()
    assert IP.clave(q.prision_id) not in p.j.relaciones


def test_solo_adultos_y_cerca_con_acuerdo_para_encuentro_privado(robot):
    p, s, q = _inicio(robot)
    m = _menu(p, q)
    r = _citas(robot, p, q, 25)
    p.cfg["adultos"] = False
    m.refrescar(False)
    assert not any("encuentro privado" in texto for texto in _textos(robot))
    p.cfg["adultos"] = True
    m.refrescar(False)
    antes = r["afinidad"]
    s.posiciones[q] = (s.xy[0] + 9, s.xy[1])
    _elegir(robot, "Proponer un encuentro privado")
    assert r["afinidad"] == antes
    s.posiciones[q] = s.xy
    _elegir(robot, "Proponer un encuentro privado")
    assert r["afinidad"] > antes and r["vinculo_penal"] != "amor"
    antes = r["afinidad"]
    _elegir(robot, "Proponer un encuentro privado")
    assert r["afinidad"] == antes


def test_menu_real_fuga_y_reencuentro_con_la_misma_persona(robot):
    p, s, q = _inicio(robot)
    hablar(robot, q)
    r = _citas(robot, p, q, 45)
    _elegir(robot, "Proponer una relación")
    salir = next(o.accion for o in p.app.pila[-1].opciones if o.texto == "Terminar la relación")
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s
    p.jus_fuga_hecha()
    CI.antes_transicion(p)
    p.sis.infancia.bloquear()
    l = p.lugares[J.PRISION]
    p.teletransportar(l.x, l.y)
    s = visitar(robot, p, l)
    nuevo = next(v for v in s.gente if v.prision_id == q.prision_id)
    hablar(robot, nuevo)
    assert "Terminar la relación" in _textos(robot)
    assert any("Tenéis una relación" in texto for texto in _textos(robot))
    original = p.app.pila[-1]
    salir()
    assert p.app.pila[-1] is original and r["vinculo_penal"] == "amor"
    assert not p.jus_preso()


def test_higiene_puede_cancelar_o_aplazar_sin_gastar_la_cita(robot, monkeypatch):
    p, s, q = _inicio(robot)
    _menu(p, q)
    r = _citas(robot, p, q, 25)
    s.posiciones[q] = s.xy
    antes = copy.deepcopy((r, p.j.dinero, p.jus_preso()))
    opciones = []

    def ofrecer(juego, actor, nombre, valido, continuar):
        assert juego is p and actor is q and nombre == q.nombre
        opciones.append((valido, continuar))
        return True

    monkeypatch.setattr(R.higiene_citas, "ofrecer", ofrecer)
    _elegir(robot, "Proponer un encuentro privado")
    valido, continuar = opciones.pop()
    assert valido() and antes == (r, p.j.dinero, p.jus_preso())
    q.ficha["interes"] = False
    assert not valido()
    continuar()
    assert antes == (r, p.j.dinero, p.jus_preso())
    q.ficha.pop("interes")
    _elegir(robot, "Proponer un encuentro privado")
    valido, continuar = opciones.pop()
    assert valido()
    continuar()
    assert not valido() and r["afinidad"] == antes[0]["afinidad"] + 10
    continuar()
    assert r["afinidad"] == antes[0]["afinidad"] + 10


def test_higiene_real_desde_el_menu_del_interno(robot):
    p, s, q = _inicio(robot)
    p.cfg["vida_realista"] = True
    hablar(robot, q)
    r = _citas(robot, p, q, 25)
    s.posiciones[q] = s.xy
    q.suciedad = 99
    antes = copy.deepcopy((r, p.j.dinero, q.suciedad))
    _elegir(robot, "Proponer un encuentro privado")
    _elegir(robot, "Dejarlo para otro día")
    assert antes == (r, p.j.dinero, q.suciedad)
    _elegir(robot, "Proponer un encuentro privado")
    _elegir(robot, "Ducharos juntos")
    assert q.suciedad == 0 and r["afinidad"] == antes[0]["afinidad"] + 10
