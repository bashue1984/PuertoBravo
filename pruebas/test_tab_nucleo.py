"""Tabulador anuncia la pertenencia antes del nombre o del oficio, sin cambiar la baliza."""
import pygame

from juego import seleccion_robo
from pruebas.test_nucleo_leal import partida, miembro, persona
from pruebas.test_pactos_penal import escena
from pruebas.test_radar_recinto import _tab


PREFIJO = "Miembro del núcleo leal, "


def test_tabulador_distingue_homonimos_en_ambos_sentidos(robot):
    p = partida(robot, radar_filtro="personas")
    q = miembro(p, nombre="Julián")
    otro = persona(p, nombre=q.nombre)
    otro.x += 2
    for mod, esperado in ((0, q), (0, otro), (pygame.KMOD_SHIFT, q)):
        robot.tecla(pygame.K_TAB, mod)
        assert seleccion_robo.obtener_seleccion(p) is esperado
        anuncio = p.app.voz.registro[-1]
        assert anuncio.startswith((PREFIJO if esperado is q else "") + q.nombre)
        assert anuncio.count(PREFIJO) == int(esperado is q)
        assert p.radar_lista[p.radar_idx][0] == q.nombre


def test_tabulador_del_penal_anuncia_primero_el_nucleo_y_conserva_el_puesto(robot):
    p, s, guardia, _, _ = escena(robot)
    p.jus_sumar_confianza(guardia.prision_id, 100)
    with s.contexto():
        assert p.sis.nucleo.agregar(guardia)
    s.filtro_recinto = "personas"
    for _ in s.gente:
        if _tab(robot, s) is guardia:
            break
    assert p.app.voz.registro[-1].startswith(PREFIJO + "Guardia del módulo, " + guardia.nombre)
