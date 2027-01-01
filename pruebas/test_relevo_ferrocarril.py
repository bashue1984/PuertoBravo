"""F en la estación. Un préstamo o un regalo no se convierten en un robo."""
import pygame
import pytest

from juego import charla, ferrocarril as F, nucleo_estado as NE, transporte, trucos_ferrocarril as TF
from juego import vehicle_conversion as VC, vehiculos_inventario as VI
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_182_trucos import _partida, _poner


def _subir(robot, tipo, *, regalo=False):
    p = _partida(robot, interiores_transporte=True)
    _poner(p, "convertir_vehiculo", "volar_con_cualquiera")
    transporte.preparar(p)
    m = p.mundo
    if tipo == "tren":
        t = transporte.lanzar_tren(p, 1)
        t.update(s=m.tren_parada, parado=True, espera=9., ha_parado=True)
        x, y = m.tren_punto(t["s"] - 10)
        p.j.x, p.j.y = x, y + 2.
        modelo = "ferro_regional"
    else:
        t = p.tranvias[0]
        t.update(s=m.via_marca(m.linea_tranvia()[2]), espera=5.)
        x, y = m.via_punto(t["s"])
        p.j.x, p.j.y = x + 2., y
        modelo = "ferro_tranvia"

    robot.tecla(pygame.K_f)
    _elegir(robot, "Subir como pasajero")
    s = p.app.pila[-1]
    q = s.conductor
    with s.contexto():
        charla.ficha(q)["confianza"] = 100
        assert p.sis.nucleo.agregar(q)
        NE.ficha(p, q)["conservar_vehiculos"] = {p.modelos[modelo]["nombre"]: not regalo}
    robot.tecla(pygame.K_f)
    assert p.app.pila[-1] is p and F._guia(p, tipo, t) is q
    robot.tecla(pygame.K_f)
    _elegir(robot, "Conducir")
    return p, t, modelo


@pytest.mark.parametrize("tipo", ["tren", "tranvia"])
@pytest.mark.parametrize("regalo", [False, True])
def test_relevo_de_la_tripulacion_sin_robo_ni_duplicados(robot, tipo, regalo):
    p, t, modelo = _subir(robot, tipo, regalo=regalo)
    conductor = F._guia(p, tipo, t)
    dinero, busqueda = p.j.dinero, p.j.puntos_busqueda
    aceptar = p.app.pila[-1].opciones[0].accion
    _elegir(robot, "Sí, aceptar el regalo" if regalo else "Sí, solo quiero conducirlo")
    c = p.app.pila[-1]
    assert isinstance(c, F.Cabina) and c.modo == "deposito"
    aceptar()
    assert p.app.pila[-1] is c
    assert not VC._viaje(p, c)[0] and not c.hecho
    assert (modelo in VI.registros(p)) is regalo
    assert VI.activo(p, modelo) is regalo
    if not regalo:
        assert not TF.permitido(c) and not TF.sacar(c)
    robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Bajarte aquí")
    assert p.app.pila[-1] is p and not p.j.veh and not VI.activo(p, modelo)
    assert (p.tren is t if tipo == "tren" else any(a is t for a in p.tranvias)) is not regalo
    assert F._guia(p, tipo, t) is (None if regalo else conductor)
    assert not p.j.stats.get("trenes_robados") and p.j.puntos_busqueda == busqueda
    assert p.j.dinero == dinero and not p.j.estrellas


@pytest.mark.parametrize("tipo", ["tren", "tranvia"])
def test_si_se_mueve_o_cambia_no_se_toma_otro_vehiculo(robot, tipo):
    p, t, modelo = _subir(robot, tipo, regalo=True)
    if tipo == "tren":
        t["parado"] = False
    else:
        p.tranvias[p.tranvias.index(t)] = dict(t)
    _elegir(robot, "Sí, aceptar el regalo")
    assert p.app.pila[-1] is p and modelo not in VI.registros(p)
    assert not p.j.estrellas


def test_regalo_unico_tambien_en_vuelo_y_sin_cobrar_por_otro_modelo_igual(robot):
    p, t, modelo = _subir(robot, "tranvia", regalo=True)
    _elegir(robot, "Sí, aceptar el regalo")
    c = p.app.pila[-1]
    assert TF.sacar(c)
    assert p.j.veh.propio and not p.j.veh.robado and p.j.veh.vehiculo_inventario == modelo
    assert not VC.convert_occupied(p)[0] and all(a is not t for a in p.tranvias)
    assert len([v for v in p.vehiculos if v.modelo["id"] == modelo]) == 1


def test_no_convierte_el_regalo_duplicado_en_efectivo(robot):
    p, t, modelo = _subir(robot, "tranvia", regalo=True)
    dinero = p.j.dinero
    anterior = VI.registros(p)[modelo] = {"modelo": modelo, "nombre": "Mi tranvía"}
    _elegir(robot, "Sí, aceptar el regalo")
    c = p.app.pila[-1]
    assert c.sv.get("prestamo_nucleo") and not TF.permitido(c)
    assert p.j.dinero == dinero and VI.registros(p)[modelo] is anterior
    c._terminar("bajar")
    assert t in p.tranvias and not t.get("a_bordo")


@pytest.mark.parametrize("tipo", ["tren", "tranvia"])
def test_rechazar_la_oferta_conserva_el_servicio_y_el_conductor(robot, tipo):
    p, t, modelo = _subir(robot, tipo, regalo=True)
    q = F._guia(p, tipo, t)
    _elegir(robot, "No, dejarle el volante")
    assert p.app.pila[-1] is p and not p.j.veh and not p.j.estrellas
    assert F._guia(p, tipo, t) is q and not t.get("a_bordo")
    assert modelo not in VI.registros(p)
    robot.tecla(pygame.K_f)
    _elegir(robot, "Conducir")
    q.muerto = True
    _elegir(robot, "Sí, aceptar el regalo")
    assert p.app.pila[-1] is p and not p.j.veh and not p.j.estrellas
    assert modelo not in VI.registros(p)


def test_alternar_dos_tranvias_recuerda_ambos_conductores_sin_heredar_el_del_anterior(robot):
    p, t, _ = _subir(robot, "tranvia")
    q = F._guia(p, "tranvia", t)
    _elegir(robot, "No, dejarle el volante")
    otro = next((v for v in p.tranvias if v is not t), None)
    if otro is None:
        otro = dict(t)
        p.tranvias.append(otro)
    otro.update(s=p.mundo.via_marca(p.mundo.linea_tranvia()[0]), espera=5.)
    x, y = p.mundo.via_punto(otro["s"])
    p.j.x, p.j.y = x + 2., y
    assert F._cercano(p, None)[2] is otro
    robot.tecla(pygame.K_f)
    _elegir(robot, "Subir como pasajero")
    segundo = p.app.pila[-1].conductor
    assert segundo and segundo is not q
    robot.tecla(pygame.K_f)
    assert F._guia(p, "tranvia", t) is q
    assert F._guia(p, "tranvia", otro) is segundo
    cambio = dict(otro)
    p.tranvias[:] = [cambio, t]
    assert F._guia(p, "tranvia", cambio) is None
    assert F._guia(p, "tranvia", otro) is None
    assert F._guia(p, "tranvia", t) is q
    assert len(p._cabinas_ferro) == 1
