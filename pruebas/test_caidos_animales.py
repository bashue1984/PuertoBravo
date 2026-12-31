"""En el mapa, las bajas del combate se distinguen por cuerpo, nunca por el nombre ni el atacante."""
import pygame
import pytest

from juego import recoleccion_cuerpos as R
from juego.entidades import Persona
from pruebas.test_182_trucos import _elegir, _poner
from pruebas.test_equipo_especial import preparar, enemigo


def _partida(robot):
    p = preparar(robot)
    _poner(p, "recoger_todo")
    p.cfg["ambulancias"] = False
    return p


@pytest.mark.parametrize("jugador", [True, False])
def test_perro_de_patrulla_lejano_sin_bienes_humanos(robot, jugador):
    p = _partida(robot)
    q = p.pol_soltar_perro()
    q.x, q.y = p.j.x + 155, p.j.y
    if jugador:
        p.danar_persona(q, 999)
    else:
        p.herir_por_otro(q, 999, enemigo(p, q.x + 2, q.y))
    assert q.muerto and q._causa_baja_jugador is jugador
    assert not getattr(q, "_botin_caida_soltado", False)
    p.t += 40
    p._poblar()
    assert q not in p.personas and list(R.actores(p)).count(q) == 1
    antes = p.j.estrellas, p.j.stats["enemigos"], p.j.dinero, p.truco_espiritu()
    robot.tecla(pygame.K_i)
    _elegir(robot, "Todos los caídos del mapa")
    _elegir(robot, q.nombre + ":")
    _elegir(robot, "Sí, recolectar una sola vez")
    assert R.tomado(p, q) and not R.recoger(p, q)
    assert p.j.objetos[R.CARNE] == 1 and not p.j.objetos.get(R.ORGANOS)
    assert (p.j.estrellas, p.j.stats["enemigos"], p.j.dinero, p.truco_espiritu()) == antes


def test_lote_con_pelea_ajena_animales_y_homonimos(robot):
    p = _partida(robot)
    autor = enemigo(p)
    bajas = p.j.stats["enemigos"]
    victimas = [enemigo(p) for _ in range(4)]
    for q, tipo in zip(victimas, ("civil", "banda", "animal", "bestia")):
        q.tipo = tipo
        p.herir_por_otro(q, 999, autor)
        assert q.muerto and not q._causa_baja_jugador
    p.t += 40
    p._poblar()
    assert not set(victimas).intersection(p.personas)
    R.menu(p)
    _elegir(robot, "Recolectar de todos (4)")
    _elegir(robot, "Sí, recolectar de todos")
    assert p.j.stats["enemigos"] == bajas and not autor.muerto
    assert p.j.objetos[R.CARNE] == 4 and p.j.objetos[R.ORGANOS] == 2
    assert all(R.tomado(p, q) and not R.recoger(p, q) for q in victimas)


def test_no_acepta_mascotas_animales_tranquilos_ni_recuperados(robot):
    p = _partida(robot)
    for tipo, datos in (("perro", {"hostil": True}), ("animal", {}), ("bestia", {"hostil": True, "mascota": True}),
                        ("perro_policia", {"hostil": True, "id_red": "remoto"})):
        q = Persona(tipo, *p.pos())
        q.__dict__.update(datos)
        q.muerto = True
        p.personas.append(q)
        assert not R.valido(p, q) and not R.recoger(p, q)
    perro = p.pol_soltar_perro()
    perro.t_gas = 5.
    assert R.valido(p, perro)
    R.confirmar(p, perro)
    perro.t_gas = 0.
    _elegir(robot, "Sí, recolectar una sola vez")
    assert not perro.muerto and not R.tomado(p, perro) and not p.j.objetos.get(R.CARNE)
