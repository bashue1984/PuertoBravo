"""La ocupación de una base desguarnecida es voluntaria y se hace en la puerta."""
import pygame
import pytest

from juego import menus_lugar, puesto_fijo, reconquista, sedes_banda
from pruebas.ayudas.menus import elegir
from pruebas.test_182_trucos import _poner
from pruebas.test_sedes_recuperadas import _ciudad, _recargar, _tiene, _visitar


OCUPAR = "Ocupar esta base sin combatir"


def _desguarnecida(robot, solo=False):
    p, base = _ciudad(robot)
    if solo:
        p.j.banda, p.j.banda_nombre, p.j.banda_gente, p.j.territorios = 0, "", [], []
        p.sis.sedes.colocar(forzar=True)
        base = p.lugares[base.id]
    banda = base.d["banda"]
    p.rec_banda(banda)["fuerza"] = 0
    assert "está tan deshecha" in p.golpe_motivo(banda)
    p.j.x, p.j.y = base.x, base.y
    return p, base


def _intentar(robot, p, base, movil=False):
    if movil:
        reconquista.menu_reconquista(p)
        elegir(robot, base.d["banda"] + ":")
    else:
        menus_lugar.lugar(p, base)
    anterior = p.app.pila[-1]
    elegir(robot, "Dar un golpe a su escondite" if movil else "Dar un golpe a la base")
    return anterior


def _sigue_rival(p, base):
    assert p.lugares[base.id] is base and base.tipo == "base_rival"
    assert not p.mision and not p.sis.sedes.lista() and not p.bp().get("bases_por_tomar")


@pytest.mark.parametrize("movil", [False, True])
def test_ocupar_a_solas_sin_barrios_ni_premio_y_designar_base_militar(robot, monkeypatch, movil):
    p, base = _desguarnecida(robot, solo=True)
    sitio = base.x, base.y
    rival = p.rec_banda(base.d["banda"]).copy()
    dinero, reputacion = p.j.dinero, p.j.reputacion
    monkeypatch.setattr(p, "_empezar_repetible", lambda m: pytest.fail("Se ha iniciado una misión"))
    _intentar(robot, p, base, movil)
    _sigue_rival(p, base)
    opcion = elegir(robot, OCUPAR)
    opcion.accion()  # Repetir la confirmación antigua no puede crear otra sede.
    sede, = p.sis.sedes.lista()
    assert sede["base_rival"] == base.id and sede["mapa"] == base.mapa
    assert base.id not in p.lugares and not p.bp().get("bases_por_tomar")
    assert not p.mision and not p.j.stats.get("golpes_preventivos")
    assert not p.j.territorios and not p.j.banda and not p.j.banda_gente
    assert (p.j.dinero, p.j.reputacion) == (dinero, reputacion)
    assert p.rec_banda(base.d["banda"]) == rival
    elegir(robot, "Designar esta sede")
    robot.tecla(pygame.K_ESCAPE)
    p = _recargar(robot, p)
    sede, = p.sis.sedes.lista()
    nueva = p.lugares[sedes_banda.PREFIJO + str(sede["uid"])]
    assert sede["tipo"] == "piso_franco"
    assert p.bp_mantenimiento() == p.sis.sedes.def_tipo("piso_franco")["mantenimiento"]
    assert sede["militar"] and nueva.nombre.startswith("Base militar.")
    assert (nueva.x, nueva.y) == sitio and base.id not in p.lugares and not p.j.territorios
    assert _tiene(_visitar(p, nueva), "Abrir Frente Sonoro")
    assert puesto_fijo._ubicacion(p) == (sede, nueva)
    p.j.dinero, p.bp()["caja"] = 1000, 0
    p.dia_banda_propia()
    assert p.j.dinero == 1000 - p.bp_mantenimiento()


@pytest.mark.parametrize("movil", [False, True])
def test_volver_o_escape_conserva_la_base_rival(robot, movil):
    p, base = _desguarnecida(robot)
    anterior = _intentar(robot, p, base, movil)
    assert _tiene(p.app.pila[-1], OCUPAR)
    if movil:
        robot.tecla(pygame.K_ESCAPE)
    else:
        elegir(robot, "Volver")
    assert p.app.pila[-1] is anterior
    _sigue_rival(p, base)


@pytest.mark.parametrize("cambio", ["alejarse", "recuperarse"])
def test_comprobar_de_nuevo_al_confirmar(robot, cambio):
    p, base = _desguarnecida(robot)
    _intentar(robot, p, base, movil=cambio == "alejarse")
    if cambio == "alejarse":
        p.j.x += 100
    else:
        p.rec_banda(base.d["banda"])["fuerza"] = 90
    elegir(robot, OCUPAR)
    _sigue_rival(p, base)


@pytest.mark.parametrize("lejos", [False, True])
def test_no_se_ofrece_a_distancia_ni_durante_la_espera_entre_golpes(robot, lejos):
    p, base = _desguarnecida(robot)
    if lejos:
        p.j.x += 100
    else:
        p.rec_banda(base.d["banda"])["golpe"] = p.dia
        assert "se ha escondido bien" in p.golpe_motivo(base.d["banda"])
    _intentar(robot, p, base, movil=lejos)
    assert not _tiene(p.app.pila[-1], OCUPAR)
    if lejos:
        elegir(robot, "Marcar la entrada de la base en el GPS")
        assert p.gps["final_marca"] == p.sis.sedes.marca_base(base)
    else:
        assert not _tiene(p.app.pila[-1], "Marcar la entrada")
    _sigue_rival(p, base)


def test_con_policia_exige_omitir_despiste_y_conserva_la_busqueda(robot):
    p, base = _desguarnecida(robot)
    p.cfg["sin_policia"] = False
    p.poner_busqueda(3)
    p.actualizar_policia(0)
    puntos = p.j.puntos_busqueda
    assert "policía" in p.golpe_motivo(base.d["banda"])
    _intentar(robot, p, base)
    assert not _tiene(p.app.pila[-1], OCUPAR)
    _sigue_rival(p, base)
    robot.tecla(pygame.K_ESCAPE)
    _poner(p, "omitir_despiste")
    _intentar(robot, p, base)
    elegir(robot, OCUPAR)
    assert len(p.sis.sedes.lista()) == 1 and not p.mision
    assert p.j.estrellas == 3 and p.j.puntos_busqueda == puntos
