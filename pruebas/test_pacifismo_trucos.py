"""El modo pacifista suspende los trucos ofensivos sin borrar las preferencias."""
import copy

import pygame

from juego import menus_trucos, minas_persistentes as minas, pacifismo, seleccion_robo
from juego import target_conversion, trucos_armas, trucos_mundo, trucos_robo, vehicle_conversion
from juego.i18n import tr
from pruebas.test_182_trucos import _partida, _poner, _enemigo, _elegir
from pruebas.test_riesgos_persistentes import _mine


def test_pacifismo_suspende_contacto_reflejos_y_robos_sin_borrar_los_ajustes(robot):
    p = _partida(robot)
    ofensivos = ("eliminar_al_contacto", "devolver_disparos", "robar_agresores", "robar_objetivo",
                 "detonar_vehiculo_al_tocar", "choque_explosivo", "atropellos_letales", "vehiculos_aliados")
    _poner(p, *ofensivos, "invencible", "recoger_todo")
    enemigo = _enemigo(p, *p.pos())
    antes = enemigo.salud, enemigo.arma, p.j.dinero
    p.cfg["pacifismo"] = True
    assert all(p.truco_guardado(i) and not p.truco(i) and not p.truco_fuente(i) for i in ofensivos)
    assert p.truco("invencible") and p.truco("recoger_todo")
    trucos_mundo._contacto(p)
    trucos_robo.al_atacar(p, enemigo)
    assert not p.truco_devolver(enemigo, p.armas_d["pistola"])
    seleccion_robo.anotar(p, enemigo, "Q")
    trucos_robo.objetivo(p)
    assert not trucos_robo.tomado(enemigo)
    assert (enemigo.salud, enemigo.arma, p.j.dinero) == antes
    p.cfg["pacifismo"] = False
    assert all(p.truco(i) for i in ofensivos)


def test_pacifismo_desactiva_mina_instalada_y_no_consume_otra(robot):
    p = _partida(robot)
    _poner(p, "minas", "obstaculos_jugador")
    estado = _mine(p)
    assert estado and len(estado["mines"]) == 1
    p.cfg["pacifismo"] = True
    antes = copy.deepcopy(p.j.armas)
    reloj = estado["clock"]
    _enemigo(p, *p.pos())
    minas.begin(p)
    minas.step(p, 10)
    assert estado["clock"] == reloj and not estado["detonations"]
    assert minas.attack(p, p.armas_d["mina_incendiaria"])
    assert p.j.armas == antes and len(estado["mines"]) == 1
    assert p.truco_hacer("colocar_pinchos") == tr(pacifismo.MOTIVO)
    assert p.truco_hacer("colocar_barrera") == tr(pacifismo.MOTIVO)
    p.cfg["pacifismo"] = False
    assert minas.enabled(p)


def test_pacifismo_arma_ya_lanzada_cae_sin_dano_y_puede_recuperarse(robot, monkeypatch):
    p = _partida(robot)
    _poner(p, "armas_arrojadizas")
    p.dar_arma("navaja", 1)
    p.j.arma, p.j.t_ataque = "navaja", 0
    antes = copy.deepcopy(p.j.armas["navaja"])
    x, y = p.pos()
    q = _enemigo(p, x + 4, y, 1000)
    p.objetivo = q
    monkeypatch.setattr(trucos_armas.random, "random", lambda: 0.)
    p.atacar()
    assert "navaja" not in p.j.armas
    p.cfg["pacifismo"] = True
    trucos_armas.paso(p, 5)
    objeto, = [o for o in p.objetos if getattr(o, "_tr_arrojada", None)]
    assert q.salud == 1000
    p.recoger(objeto)
    assert p.j.armas["navaja"] == antes


def test_pacifismo_impide_conversion_y_acceso_remoto_antes_de_bajarte(robot):
    p = _partida(robot)
    _poner(p, "convertir_vehiculo", "entrar_en_cualquiera")
    v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    x, y = p.pos()
    ajeno = p.crear_vehiculo("sedan", x + 60, y, 0, "aparcado")
    ajeno.cerrado = True
    p.objetivo = ajeno
    seleccion_robo.anotar(p, ajeno, "Q")
    dinero = p.j.dinero
    p.cfg["pacifismo"] = True
    assert p.truco_entrar()
    assert p.j.veh is v and p.pos() == (x, y) and ajeno.cerrado
    assert not target_conversion.convertir(p)[0]
    assert not vehicle_conversion.convert_occupied(p, action=True)[0]
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
    assert p.j.veh is v and v in p.vehiculos and ajeno in p.vehiculos and p.j.dinero == dinero


def test_pacifismo_revalida_el_menu_abierto_sin_impedir_calmar(robot):
    p = _partida(robot)
    q = _enemigo(p, *p.pos())
    menus_trucos._personas_cercanas(p, {})
    _elegir(robot, q.nombre)
    p.cfg["pacifismo"] = True
    _elegir(robot, tr("Derribarla"))
    _elegir(robot, tr("Que se vaya"))
    assert not q.muerto and q in p.personas and q.hostil
    _elegir(robot, tr("Que se calme"))
    assert not q.hostil


def test_pacifismo_impide_lanzallamas_pero_conserva_extintor(robot):
    p = _partida(robot, pacifismo=True)
    _poner(p, "armas_incendio")
    for ident in ("lanzallamas", "extintor"):
        p.dar_arma(ident, 10)
        p.j.arma, p.j.t_ataque = ident, 0
        p.j.armas[ident]["cargador"] = 2
        p.atacar()
    assert p.j.armas["lanzallamas"]["cargador"] == 2
    assert p.j.armas["extintor"]["cargador"] == 1


def test_pacifismo_suspende_comida_peligrosa_sin_impedir_tirarla(robot, monkeypatch):
    from pruebas.test_comida_peligrosa import base, persona, lote
    p = base(robot, monkeypatch)
    q = persona(p)
    sistema = p.sis.comida_peligrosa
    racion = lote(p, n=3, cad=19)
    assert sistema.lanzar(racion)
    p.cfg["pacifismo"] = True
    sistema.vuelos(5)
    sistema.tiempo(60)
    assert q.salud == 100
    p.j.t_ataque = 0
    dinero = p.j.dinero
    assert not sistema.alterar(racion) and not sistema.lanzar(racion)
    assert p.j.dinero == dinero and racion["n"] == 2
    assert sistema.tirar(racion) and racion["n"] == 1
