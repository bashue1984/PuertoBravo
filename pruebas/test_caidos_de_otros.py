"""El registro del mapa conserva bajas físicas sin repetir daño, botín ni autoría."""
import pygame
import pytest

from juego import causas_combate, recoleccion_cuerpos as R, trucos_conflictos as C
from juego.entidades import Vehiculo
from pruebas.test_equipo_especial import preparar, enemigo
from pruebas.test_182_trucos import _elegir, _poner


def _inicio(robot):
    p = preparar(robot)
    _poner(p, "recoger_todo")
    p.cfg["mundo_se_abre"] = False
    p.cfg["ambulancias"] = False
    return p


def _victima(p):
    x, y = p.pos()
    q = enemigo(p, x + 155, y)
    q.nombre = "Rival lejano"
    return q


@pytest.mark.parametrize("jugador", [False, True])
def test_menu_tras_retirar_de_la_simulacion_acepta_cualquier_autor_una_vez(robot, monkeypatch, jugador):
    p = _inicio(robot)
    q = _victima(p)
    origen = p.pos()
    bajas = p.j.stats["enemigos"]
    if jugador:
        p.danar_persona(q, q.salud)
    else:
        autor = enemigo(p, q.x + 1, q.y)
        autor.nombre, autor.t_disparo, q.salud = "Otro tirador", 0., 1.
        with monkeypatch.context() as m:
            m.setattr(C.random, "random", lambda: 0.)
            C.combatir(p, autor, q, .1)
    assert q.muerto and q._causa_baja_jugador is jugador
    assert p.j.stats["enemigos"] == bajas + int(jugador)
    causas_combate.baja(p, q, not jugador)   # un segundo aviso no cambia la atribución
    p.t += 31
    p._poblar()
    assert q not in p.personas
    antes = p.j.stats["enemigos"], p.truco_espiritu(), p.j.dinero
    robot.tecla(pygame.K_i)
    _elegir(robot, "Todos los caídos del mapa")
    assert sum(o.texto.startswith("Rival lejano:") for o in p.app.pila[-1].opciones) == 1
    _elegir(robot, "Rival lejano:")
    _elegir(robot, "Sí, recolectar")
    assert p.j.objetos[R.CARNE] == p.j.objetos[R.ORGANOS] == 1
    assert not R.recoger(p, q) and q not in R.actores(p)
    assert q._causa_baja_jugador is jugador and p.pos() == origen
    assert (p.j.stats["enemigos"], p.truco_espiritu(), p.j.dinero) == antes


@pytest.mark.parametrize("campo", ["ko", "atrop_suelo", "t_gas"])
def test_herido_lejano_sigue_activo_solo_mientras_esta_caido(robot, campo):
    p = _inicio(robot)
    q = _victima(p)
    setattr(q, campo, 5.)
    p._poblar()
    assert q in p.personas and R.valido(p, q)
    setattr(q, campo, 0.)
    assert not R.recoger(p, q) and not q.muerto
    p._poblar()
    assert q not in p.personas and not R.valido(p, q)


def test_conductor_y_pasajero_una_vez_aunque_reviente_el_coche(robot):
    p = _inicio(robot)
    q = _victima(p)
    conductor = enemigo(p, q.x, q.y)
    p.personas.remove(conductor)
    p.personas.remove(q)
    conductor.ko = 5.
    v = Vehiculo(p.modelos["utilitario"], q.x, q.y)
    v.conductor, v.pasajeros = conductor, [q]
    p.vehiculos.append(v)
    assert R.valido(p, conductor)
    v.pasajeros.append(conductor)
    assert list(R.actores(p)).count(conductor) == 1
    v._rn_causa_jugador = False
    v._rn_autor = enemigo(p)
    p.explotar(v)
    assert v not in p.vehiculos
    for e in (conductor, q):
        assert e.muerto and not e._causa_baja_jugador
        assert R.recoger(p, e) and not R.recoger(p, e)
    assert p.j.objetos[R.CARNE] == p.j.objetos[R.ORGANOS] == 2


@pytest.mark.parametrize("fin", ["mapa", "quitar", "reanimado", "oculto", "ambulancia", "helicoptero", "retirar"])
def test_cambio_de_escena_tratamiento_o_retirada_invalidan_la_confirmacion(robot, fin):
    p = _inicio(robot)
    q = _victima(p)
    p.herir_por_otro(q, q.salud, enemigo(p))
    p._poblar()
    assert R.valido(p, q) and q not in p.personas
    R.confirmar(p, q)
    if fin == "mapa":
        p.cambiar_mapa("monteferro", 100, 100)
        p.cambiar_mapa("puerto_bravo", 100, 100)
    elif fin == "quitar":
        p.truco_alternar("recoger_todo")
        _poner(p, "recoger_todo")
    elif fin == "reanimado":
        q.muerto, q.salud = False, 100.
    elif fin == "oculto":
        q._visita_local = "dentro"
    elif fin == "ambulancia":
        v = Vehiculo(p.modelos["ambulancia"], q.x, q.y)
        p.ambulancia = dict(veh=v, estado="atiende", t=0., x=q.x, y=q.y)
        p._ambulancia(.1)
    elif fin == "helicoptero":
        from juego import air_services as A
        vuelo = A._spawn(p, A.MEDICAL, q.x, q.y)
        vuelo.update(phase="attend", attend=0., casualty=(q.x, q.y))
        A._medical(p, .1)
        assert vuelo["phase"] == "leave"
    else:
        from juego import trucos
        assert "1" in trucos._a_quitar_caidos(p, None)
    _elegir(robot, "Sí, recolectar")
    assert not R.valido(p, q) and not p.j.objetos.get(R.ORGANOS) and not R.tomado(p, q)


def test_vehiculo_no_desaparece_con_pasajero_caido_y_si_cuando_despierta(robot):
    p = _inicio(robot)
    q = _victima(p)
    p.personas.remove(q)
    v = Vehiculo(p.modelos["utilitario"], q.x + 60, q.y, 0, "aparcado")
    v.pasajeros = [q]
    p.vehiculos.append(v)
    q.ko = 4.
    p._poblar()
    assert v in p.vehiculos and R.valido(p, q)
    q.ko = 0.
    p._poblar()
    assert v not in p.vehiculos and not R.valido(p, q)


def test_sin_truco_no_conserva_bajas_ajenas_ni_entrega_objetos_retroactivos(robot):
    p = preparar(robot)
    q = _victima(p)
    p.herir_por_otro(q, q.salud, enemigo(p))
    p._poblar()
    assert q not in p.personas and not R.valido(p, q)
    _poner(p, "recoger_todo")
    assert not R.recoger(p, q) and not p.j.objetos.get(R.CARNE)
