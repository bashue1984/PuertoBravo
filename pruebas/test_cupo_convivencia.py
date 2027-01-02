"""El límite solo afecta a las actividades compartidas y a invitar al núcleo."""
import pygame
import pytest

from juego import charla, convivencia, identidad_prision as IP, menus_charla, nucleo_estado as NE, trato_universal
from juego.menus import Menu, Opcion
from pruebas.test_171_calle import _persona
from pruebas.test_181_justicia_carcel import _condenar, _partida as _penal
from pruebas.test_182_trucos import _partida
from pruebas.test_bodas_nucleo import _alta
from pruebas.test_pactos_penal import escena
from pruebas.test_vinculos_encuentros import _social
from pruebas.test_visitas_locutorio import recibir


ACTIVIDADES = ("Comer con ", "Pasar tiempo con ", "Invitar al núcleo: ")


def _acciones(m):
    return [o.accion for prefijo in ACTIVIDADES for o in m.opciones if o.texto.startswith(prefijo)]


def _cerrar_cupo(p):
    p.j.comunidad.nucleo["cupo_mapa"] = 0


@pytest.mark.parametrize("miembro", [False, True])
def test_cupo_cero_en_conversacion_conserva_saludo_y_leales(robot, miembro):
    p = _partida(robot)
    q = _persona(p, dx=.3, estado="quieto")
    charla.ficha(q)["confianza"] = 100
    if miembro:
        assert p.sis.nucleo.agregar(q)
    _cerrar_cupo(p)
    menus_charla.conversar(p, q)
    m = p.app.pila[-1]
    assert any(o.texto == "Saludar" for o in m.opciones)
    assert len(_acciones(m)) == (2 if miembro else 0)
    assert not any(o.texto.startswith(ACTIVIDADES[2]) for o in m.opciones)


@pytest.mark.parametrize("personal", [False, True])
def test_cambio_con_el_menu_abierto_no_come_ni_recluta(robot, personal):
    p = _partida(robot, vida_realista=True)
    if personal:
        l = p.lugares["ayuntamiento"]
        q = trato_universal._persona(p, l, "personal", "Personal", None)
        q.ficha["confianza"] = 100
        trato_universal._hablar(p, q, "Personal", lambda: True, l)
    else:
        q = _persona(p, dx=.3, estado="quieto")
        charla.ficha(q)["confianza"] = 100
        menus_charla.conversar(p, q)
    m = p.app.pila[-1]
    antiguas = _acciones(m)
    assert len(antiguas) == 3
    p.j.hambre = q.hambre = 80.
    reloj = p.reloj
    _cerrar_cupo(p)
    for accion in antiguas:
        accion()
    assert p.j.hambre == q.hambre == 80. and p.reloj == reloj and not NE.miembro(p, q)
    m.refrescar(False)
    assert not _acciones(m)


@pytest.mark.parametrize("guardia", [False, True])
def test_conversacion_de_monteferro_comprueba_al_mismo_interno(robot, guardia):
    p, s, g, otro, i = escena(robot)
    q = g if guardia else i
    p.jus_sumar_confianza(q.prision_id, 100)
    s.objetivo = q
    robot.tecla(pygame.K_j)
    m = p.app.pila[-1]
    antiguas = _acciones(m)
    assert len(antiguas) == 3
    _cerrar_cupo(p)
    m.refrescar(False)
    assert len(_acciones(m)) == 3
    next(o for o in m.opciones if o.texto.startswith("Invitar al núcleo")).accion()
    assert IP.del_nucleo(p, q.prision_id) and NE.ficha(p, q)["plaza_historia"]
    assert not IP.del_nucleo(p, otro.prision_id)
    assert any(o.texto.startswith("Charlar") for o in m.opciones)


def test_visita_de_encarna_en_cupo_cero(robot, monkeypatch):
    p = _penal(robot)
    _condenar(robot, p, 15)
    _cerrar_cupo(p)
    recibir(robot, p, monkeypatch)
    m = p.app.pila[-1]
    assert "Encarna" in m.titulo
    acciones = _acciones(m)
    assert len(acciones) == 3
    antes = p.reloj
    acciones[0]()
    assert p.reloj == antes + 15


def test_comida_en_casa_de_un_contacto_generado_sin_bloquear_regalos(robot):
    p = _partida(robot)
    _social(p)
    _alta(p, "Nerea", "m", "hm", unirse=False)
    p.j.convive, p.j.convive_casa = "Nerea", "casa_abuela"
    casa = p.lugares[p.j.convive_casa]
    p.j.x, p.j.y = casa.x, casa.y
    p.reloj = 21 * 60
    def entrar():
        convivencia.opciones_casa(p, casa, Menu, Opcion)[0].accion()
        return p.app.pila[-1]
    m = entrar()
    comer = next(o for o in m.opciones if o.texto == "Comer juntos")
    _alta(p, "Celeste", "m", "hm", unirse=False)
    p.j.convive = "Celeste"
    comer.accion()
    assert p.reloj == 21 * 60 and not p.j.convive_hoy.get("comida")
    p.j.convive = "Nerea"
    _cerrar_cupo(p)
    comer.accion()
    assert p.reloj == 21 * 60 and not p.j.convive_hoy.get("comida")
    p.app.cerrar(m)
    m = entrar()
    assert not _acciones(m) and not any(o.texto == "Comer juntos" for o in m.opciones)
    assert any(o.texto.startswith("Darle dinero") for o in m.opciones)
