"""Encuentros por teclado y por las mismas opciones que usan los gestos."""
import json

import pygame

from juego import alianza_alienigena as AA, arena_aurora as arena, ciclo_vida as C, hogar_aurora, i18n
from juego.entidades import Persona
from juego.menus import Menu
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_comunidades import elegir, fila


def _entrar(robot, p, permiso=lambda: True, ingles=False):
    AA.estado(p, True)
    puerta = Menu(p.app, "Aurora", lambda: arena.opciones(p, permiso))
    p.app.abrir(puerta)
    elegir(robot, "Aurora arena" if ingles else "Arena de Aurora")
    assert p.app.pila[-1] is not puerta
    return p.app.pila[-1]


def _pulsar(robot, secuencia):
    for clave in secuencia:
        elegir(robot, {"r": "Devolver el rayo", "b": "Lanzar un pulso", "c": "Esquivar la carga"}[clave])


def test_premio_una_vez_por_combate_y_otro_nivel_tras_cargar(robot):
    p = _partida(robot, trucos=False)
    q = Persona("civil", p.j.x, p.j.y)
    p.personas.append(q)
    antes = p.j.salud, q.salud, p.j.estrellas, p.pos(), p.j.arma, p.dia
    dinero, xp = p.j.dinero, p.j.hab["punteria"]
    sala = _entrar(robot, p)
    elegir(robot, "Flota Sable")
    s = p.app.pila[-1]
    assert "Rayo en camino" in robot.dicho()
    p.app.voz.registro.clear()
    robot.tecla(pygame.K_F1)
    assert "Rayo en camino" in robot.dicho() and "Devuelve" in robot.dicho()
    accion = fila(p, "Devolver el rayo").accion
    _pulsar(robot, "r")
    accion()
    assert s.turno == 1 and s.propio == 100 and "Carga" in s.resumen()
    _pulsar(robot, "c")
    golpe = fila(p, "Lanzar un pulso").accion
    _pulsar(robot, "b")
    assert s.fin.startswith("Victoria.") and "120 euros" in robot.dicho()
    golpe()
    assert AA.estado(p)["arena"] == {"sable": 1}
    assert p.j.dinero == dinero + 120 and p.j.hab["punteria"] > xp
    assert (p.j.salud, q.salud, p.j.estrellas, p.pos(), p.j.arma, p.dia) == antes
    assert q in p.personas and not q.hostil and not q.muerto
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is sala and "Nivel 2" in fila(p, "Flota Sable").texto
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    _entrar(robot, p)
    assert "240 euros" in fila(p, "Flota Sable").texto
    elegir(robot, "Flota Sable")
    assert "Carga" in robot.dicho()
    _pulsar(robot, "cbr")
    golpe()
    assert AA.estado(p)["arena"] == {"sable": 2}
    assert p.j.dinero == dinero + 360


def test_otros_rivales_salida_y_derrota_sin_perdidas(robot):
    p = _partida(robot, trucos=False)
    saldo = p.j.dinero, p.j.salud, dict(p.j.hab)
    _entrar(robot, p)
    elegir(robot, "Corsarios humanos")
    retirado = fila(p, "Lanzar un pulso").accion
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Bestias de la marea")
    retirado()
    s = p.app.pila[-1]
    assert s.turno == 0
    _pulsar(robot, "bbb")
    assert "agotó" in s.fin and "arena" not in AA.estado(p)
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Competición con premio")
    elegir(robot, "Corsarios humanos")
    _pulsar(robot, "brc")
    assert "Práctica superada" in robot.dicho()
    assert "arena" not in AA.estado(p) and saldo == (p.j.dinero, p.j.salud, p.j.hab)
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Práctica sin premio")
    elegir(robot, "Bestias de la marea")
    _pulsar(robot, "ccr")
    assert AA.estado(p)["arena"] == {"bestia": 1}
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Corsarios humanos")
    _pulsar(robot, "brc")
    assert AA.estado(p)["arena"] == {"bestia": 1, "humano": 1}


def test_pacifismo_concurso_de_luces_y_entrada_obsoleta(robot):
    p = _partida(robot, pacifismo=True)
    activo = [True]
    xp = p.j.hab["resistencia"]
    sala = _entrar(robot, p, lambda: activo[0])
    assert "luces" in sala.titulo
    elegir(robot, "Flota Sable")
    assert "Luz roja" in robot.dicho()
    assert not any("rayo" in o.texto for o in p.app.pila[-1].opciones)
    elegir(robot, "Rojo")
    elegir(robot, "Celeste")
    activo[0] = False
    elegir(robot, "Blanco")
    assert "arena" not in AA.estado(p)
    activo[0] = True
    elegir(robot, "Blanco")
    assert AA.estado(p)["arena"] == {"sable": 1} and p.j.hab["resistencia"] > xp


def test_espiritu_cien_devolucion_invencibilidad_y_revancha(robot):
    p = _partida(robot)
    _poner(p, "invencible", "devolver_disparos", "espiritu_letal")
    p.tru()["espiritu"] = 99
    _entrar(robot, p)
    elegir(robot, "Flota Sable")
    s = p.app.pila[-1]
    _pulsar(robot, "bb")
    assert s.propio == 100 and 0 < s.rival < 85 and "arena" not in AA.estado(p)
    p.tru()["espiritu"] = 100
    _pulsar(robot, "b")
    for i in range(1, 5):
        robot.tecla(pygame.K_ESCAPE)
        assert ("Nivel " + str(min(3, i + 1))) in fila(p, "Flota Sable").texto
        elegir(robot, "Flota Sable")
        _pulsar(robot, "rcbrbc"[i])
        assert p.app.pila[-1].fin.startswith("Victoria.")
    assert AA.estado(p)["arena"] == {"sable": 5}


def test_cortes_de_acceso_y_catalogo_invalido(robot, monkeypatch):
    p = _partida(robot)
    AA.estado(p, True)

    def obtener():
        return arena.opciones(p, lambda: True)

    assert obtener()
    p.cfg["arena_aurora"] = False
    assert not obtener()
    p.cfg["arena_aurora"] = True
    p.en_servidor = True
    assert not obtener()
    p.en_servidor = False
    c = C.cuerpo(p)
    edad = c["edad_dias"]
    c["edad_dias"] = 16 * C.ANIO
    assert not obtener()
    c["edad_dias"] = edad
    assert obtener()
    f = p.datos["arena_aurora"][0]
    for k, valor in (("secuencia", "x"), ("golpe", False), ("premio", -1), ("escudo", 0)):
        monkeypatch.setitem(p.datos, "arena_aurora", [None, dict(f, **{k: valor})])
        assert not obtener()


def test_plaza_sin_acceso_hasta_la_vuelta_y_habilidades_activas(robot):
    p = _partida(robot, trucos=False, hogar_aurora=True, arena_aurora=True)
    p.j.hab["resistencia"] = p.j.hab["punteria"] = 6000
    a = AA.estado(p, True)
    a["aurora"] = {"aterrizaje": True}
    hogar_aurora._abrir(p, a)
    plaza = p.app.pila[-1]
    assert plaza.titulo == "Aurora, mundo natal" and not any(o.texto == "Arena de Aurora" for o in plaza.opciones)
    a["aurora"].update(repatriacion=True, distritos=list(hogar_aurora.DISTRITOS))
    plaza.refrescar(False)
    elegir(robot, "Arena de Aurora")
    elegir(robot, "Corsarios humanos")
    s = p.app.pila[-1]
    assert s.propio == 130
    s.terminar()
    assert not s.fin and "arena" not in a
    _pulsar(robot, "b")
    assert s.rival == 43
    a["aurora"]["repatriacion"] = False
    _pulsar(robot, "r")
    assert not s.fin and s.rival == 43 and "arena" not in a
    a["aurora"]["repatriacion"] = True
    _pulsar(robot, "r")
    assert s.fin and a["arena"] == {"humano": 1}
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is plaza


def test_ayuda_y_premio_en_ingles(robot, monkeypatch):
    p = _partida(robot, trucos=False)
    anterior = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        _entrar(robot, p, ingles=True)
        elegir(robot, "Sable Fleet")
        p.app.voz.registro.clear()
        robot.tecla(pygame.K_F1)
        assert "Incoming beam" in robot.dicho() and "Reflect" in robot.dicho()
        for titulo in ("Reflect the beam", "Dodge the charge", "Fire a pulse"):
            elegir(robot, titulo)
        assert "Victory." in robot.dicho() and "120" in robot.dicho()
    finally:
        i18n.cargar(anterior)
