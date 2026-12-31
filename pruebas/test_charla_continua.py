"""La conversación de la calle conserva a su interlocutora durante los saltos de reloj."""
import pygame
import pytest

from juego import nucleo_estado
from juego.entidades import Persona
from pruebas.ayudas import elegir, partida
from pruebas.test_180_noches import _adultos
from pruebas.test_181_justicia_carcel import _textos
from pruebas.test_181_vehiculos_calle import _sitio_libre


def _calle(p):
    p.reloj = 600
    x, y = p.j.x, p.j.y = _sitio_libre(p, 65)
    q = Persona("civil", x, y + 1, "Lucía")
    q.ficha = {"edad": 29, "genero": "m", "confianza": 70}
    otro = Persona("civil", x, y + 8, "Tomás")
    p.personas[:] = [q, otro]
    for persona in p.personas:
        persona.necesidades_npc = {"fase": "camino", "mapa": p.mundo.id, "ruta": [[x, y + 15], [x, y + 64]]}
    return q, otro


def test_j_comer_y_pasar_tiempo_hasta_entrar_en_el_nucleo(robot):
    p = partida(robot, vida_realista=True, ritmo_necesidades="realista", adultos=False)
    q, otro = _calle(p)
    inicio, salida = (q.x, q.y), (otro.x, otro.y)
    ruta = q.necesidades_npc["ruta"].copy()
    robot.tecla(pygame.K_j)
    menu = p.app.pila[-1]
    comer, rato, invitar = "Comer con Lucía", "Pasar tiempo con Lucía", "Invitar al núcleo: Lucía"
    for i, accion in enumerate((comer, comer, rato), 1):
        elegir(robot, accion)
        assert p.app.pila[-1] is menu
        assert p.reloj == 600 + 15 * i and q.ficha["confianza"] == 70 + 10 * i
        assert (q.x, q.y) == inicio and q.necesidades_npc["ruta"] == ruta
        assert "_cuidados_compartidos" not in vars(q)
        assert q.sueno > 0 and otro.dist(*salida) > 5
        assert {comer, rato, invitar, "Cuidados"} <= set(_textos(robot))
    elegir(robot, invitar)
    assert nucleo_estado.miembro(p, q) and not nucleo_estado.miembro(p, otro)
    assert invitar not in _textos(robot)


def test_j_una_amiga_toca_antes_y_despues_de_comer_y_luego_sigue_su_camino(robot):
    with _adultos(robot, atraccion="todos", vida_realista=True, sucesos=False) as p:
        q, _ = _calle(p)
        q.ficha["contacto_id"] = "lucia"
        p.relacion("lucia").update(solo_amigos=True, afinidad=40)
        robot.tecla(pygame.K_j)
        for minuto in (600, 615):
            if minuto == 615:
                elegir(robot, "Comer con Lucía")
            assert "Coquetear" not in _textos(robot)
            robot.app.voz.registro.clear()
            elegir(robot, "Pedirle que toque algo")
            assert "Lucía actúa." in robot.dicho() and p.reloj == minuto
        robot.tecla(pygame.K_ESCAPE)
        p.pasar_horas(.25)
        assert q.dist(*p.pos()) > 5


@pytest.mark.parametrize("cambio", ["lejos", "ausente"])
def test_j_pedir_musica_avisa_si_se_ha_ido(robot, cambio):
    p = partida(robot)
    q, _ = _calle(p)
    robot.tecla(pygame.K_j)
    if cambio == "lejos":
        q.y += 10
    else:
        p.personas.remove(q)
    robot.app.voz.registro.clear()
    elegir(robot, "Pedirle que toque algo")
    assert "Esa persona ya no está disponible para hablar." in robot.dicho()
    assert "actúa." not in robot.dicho()
