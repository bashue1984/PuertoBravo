"""La conversión con Q conserva el vehículo ocupado y valida la identidad elegida."""
import pygame
import pytest

from juego import target_conversion as T, vehicle_conversion as V, teclado
from juego.entidades import Objeto, Persona
from juego.vuelo_pantalla import Crucero
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_cheats_conversion import _subir
from pruebas.test_cheats_misiones_captura import _inicio


def _elegir_otro(robot, p, propio):
    _poner(p, "convertir_vehiculo", "categorias_objetivo")
    otro = p.crear_vehiculo("furgoneta", propio.x + 2, propio.y, 0, "aparcado")
    p.vehiculos[:] = [propio, otro]
    p.tru()["cat_objetivo"] = "vehiculos"
    robot.tecla(pygame.K_q)
    assert p.objetivo is otro
    return otro


def _vender(robot, tecla=pygame.K_BACKQUOTE):
    robot.tecla(tecla, pygame.KMOD_SHIFT, unicode="¬")


@pytest.mark.parametrize("reasignada", [False, True])
def test_q_vende_otro_vehiculo_sin_bajar_ni_vender_el_ocupado(robot, reasignada):
    p = _partida(robot, sin_policia=True)
    propio = _subir(p)
    otro = _elegir_otro(robot, p, propio)
    precio, saldo, posicion = V.quote(p, otro), p.j.dinero, p.pos()
    tecla = pygame.K_BACKQUOTE
    if reasignada:
        teclado.cambiar(p.cfg, pygame.K_BACKQUOTE, pygame.K_F8)
        tecla = pygame.K_F8
    _vender(robot, tecla)
    assert otro.muerto and otro not in p.vehiculos
    assert p.j.veh is propio and propio in p.vehiculos and not propio.muerto
    assert p.pos() == posicion and p.j.dinero == saldo + precio
    assert p.j.stats["vehiculos_convertidos"] == 1
    # La misma identidad retirada nunca da otro pago ni vende el propio.
    p.objetivo = otro
    _vender(robot, tecla)
    assert p.j.veh is propio and p.j.dinero == saldo + precio


@pytest.mark.parametrize("estado", ["muerto", "retirado", "remoto", "ocupado_en_conversion", "convertido"])
def test_objetivo_invalido_no_sustituye_vehiculo_por_el_ocupado(robot, estado):
    p = _partida(robot, sin_policia=True)
    propio = _subir(p)
    otro = _elegir_otro(robot, p, propio)
    saldo = p.j.dinero
    if estado == "muerto":
        otro.muerto = True
    elif estado == "retirado":
        p.vehiculos.remove(otro)
    elif estado == "remoto":
        otro.id_red = 0
    elif estado == "ocupado_en_conversion":
        otro._convirtiendo = True
    else:
        otro._convertido = True
    _vender(robot)
    assert p.j.veh is propio and not propio.muerto and p.j.dinero == saldo
    assert not p.j.stats.get("vehiculos_convertidos", 0)


@pytest.mark.parametrize("gps", [False, True])
def test_sin_objetivo_o_con_destino_de_coordenadas_vende_el_ocupado(robot, gps):
    p = _partida(robot, sin_policia=True)
    propio = _subir(p)
    _poner(p, "convertir_vehiculo")
    p.objetivo = None
    p.gps = None
    if gps:
        p.fijar_gps(propio.x + 20, propio.y, "Destino de coordenadas", callar=True)
    saldo = p.j.dinero
    _vender(robot)
    assert p.j.veh is None and propio.muerto and propio not in p.vehiculos
    assert p.j.dinero == saldo + V.quote(p, propio)


def test_objeto_q_en_gps_se_convierte_sin_vender_vehiculo_ni_recogerlo(robot):
    p = _partida(robot, sin_policia=True)
    propio = _subir(p)
    _poner(p, "convertir_vehiculo", "categorias_objetivo")
    o = Objeto("dinero", "Paquete", propio.x + 2, propio.y)
    o.valor = 17
    p.objetos[:] = [o]
    p.tru()["cat_objetivo"] = "objetos"
    robot.tecla(pygame.K_q)
    assert p.objetivo is None and p.gps["cosa"] is o
    saldo = p.j.dinero
    _vender(robot)
    assert p.j.veh is propio and not propio.muerto
    assert o not in p.objetos and o.desaparecido and not getattr(o, "recogido", False)
    assert p.j.dinero == saldo + 17


def test_persona_q_desde_vehiculo_conserva_desaparicion_sin_muerte(robot):
    p = _partida(robot, sin_policia=True, vida_realista=False)
    propio = _subir(p)
    _poner(p, "convertir_vehiculo", "categorias_objetivo")
    q = Persona("civil", propio.x + 2, propio.y, "Persona elegida")
    p.personas[:] = [q]
    p.tru()["cat_objetivo"] = "personas"
    robot.tecla(pygame.K_q)
    assert p.objetivo is q
    saldo, salud = p.j.dinero, q.salud
    _vender(robot)
    assert p.j.veh is propio and not propio.muerto
    assert q not in p.personas and q.desaparecido and not q.muerto and q.salud == salud
    assert p.j.dinero == saldo + T.valor(p, q)


@pytest.mark.parametrize("caducado", [False, True])
def test_objetivo_externo_no_cierra_crucero_ni_paga_travesia(robot, caducado):
    p = _partida(robot, vuelo_real=True, sin_policia=True)
    p.app.vuelo_en_pruebas = True
    propio = _subir(p, "helicoptero")
    otro = _elegir_otro(robot, p, propio)
    destino = next(d for d in p.vuelo_destinos(propio) if d["mapa"].id != p.mundo.id)
    pantalla = Crucero(p, propio, destino)
    p.app.abrir(pantalla)
    if caducado:
        p.vehiculos.remove(otro)
    saldo, travesias = p.j.dinero, p.j.stats.get("travesias", 0)
    _vender(robot)
    assert not pantalla.hecho and p.app.pila[-1] is pantalla
    assert p.j.veh is propio and propio in p.vehiculos and not propio.muerto
    assert p.j.stats.get("travesias", 0) == travesias
    assert p.j.dinero == saldo + (0 if caducado else V.quote(p, otro))
    assert otro.muerto is (not caducado)


def test_conversion_objetivo_mision_desde_otro_vehiculo_conserva_avance_nativo(robot):
    p, ms, objetivo, pasajero = _inicio(robot)
    propio = _subir(p)
    _poner(p, "convertir_vehiculo", "categorias_objetivo")
    p.tru()["cat_objetivo"] = "mision"
    robot.tecla(pygame.K_q)
    assert p.objetivo is objetivo
    saldo = p.j.dinero
    _vender(robot)
    assert p.j.veh is propio and not propio.muerto
    assert objetivo.muerto and objetivo not in p.vehiculos
    assert p.j.dinero == saldo + V.quote(p, objetivo)
    assert p.mision is ms and not p.explosiones
    p.actualizar_mision(.01)
    assert ms["def"]["pasos"][ms["paso"]]["tipo"] == "recoger"
    assert "m10" not in p.completadas and not pasajero.muerto
