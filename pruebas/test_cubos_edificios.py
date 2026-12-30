"""La recogida domiciliaria es local e independiente del turno de recogida de la calle."""
import json

import pygame

from juego import cubos_edificios as CE, estado_redes as ER, reciclaje_local, saneamiento, servicios_urbanos
from pruebas.test_comunidades import entrar, elegir, fila
from pruebas.test_cocina_pasos_y_casa import _mia
from pruebas.test_historica import partida, pasado


def test_la_casa_tiene_tres_cubos_y_no_duplica_la_bolsa_en_la_calle(robot):
    p = partida(robot, limpiar_casa="realista", horarios="nada", limpieza_agua=True)
    casa = _mia(p)
    p.sis.casa_limpia._casa(casa.id)["basura"] = 90.
    p.limpieza_estado()["bolsa"].append(dict(n="Bota", kg=1))
    p.j.encima.append(dict(plato=True, nombre="Guiso", hambre=18, n=2, cad=-1))
    calle = dict(saneamiento._estado(p)["basura"])
    antes = CE.contenido(p, casa)
    entrar(p, casa.id)
    elegir(robot, "Cubos de basura del edificio")
    for k in ("orgánicos", "reciclables", "resto"):
        assert fila(p, "Cubo de " + k)
    vieja = fila(p, "Tirar una ración").accion
    elegir(robot, "Tirar una ración")
    vieja()
    assert p.j.encima[-1]["n"] == 1
    elegir(robot, "Donar para reciclaje")
    elegir(robot, "Sacar la basura de casa")
    assert not p.sis.casa_limpia.bolsa_pendiente(casa)
    assert not p.limpieza_estado()["bolsa"]
    assert CE.contenido(p, casa) == {k: v + 1 for k, v in antes.items()}
    assert saneamiento._estado(p)["basura"] == calle
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    assert CE.contenido(p, p.lugares[casa.id]) == {k: v + 1 for k, v in antes.items()}


def test_el_camion_pasa_una_vez_por_direccion_incluso_sin_visita(robot, monkeypatch):
    p = partida(robot, horarios="nada", limpieza_agua=True)
    p.limpieza_estado()["bolsa"].append(dict(n="Lata", kg=.5))
    bar = entrar(p, "bar_gaviota")
    elegir(robot, "Cubos de basura del edificio")
    elegir(robot, "Donar para reciclaje")
    assert list(CE._estado(p)["depositos"]) == [bar.id]
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    direcciones = {CE._sede(p, l).id: l for l in CE.conservacion_urbana.inmuebles(p)}
    assert len(direcciones) > 5
    normal = saneamiento.AJ.entero("acumulacion") * len(direcciones)
    esperado = {k: sum(CE.contenido(p, l)[k] for l in direcciones.values()) for k in CE.CLASES}
    assert sum(esperado.values()) == normal + 1
    viajes = []
    monkeypatch.setattr(reciclaje_local, "entregar", lambda p, **carga: viajes.append(carga) or "Recibido.")
    p.dia += 1
    CE.dia(p)
    CE.dia(p)
    assert viajes == [esperado] and not CE._estado(p)["depositos"]
    assert "Entrega en la planta" in CE.resumen(p)
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    CE.dia(p)
    assert viajes == [esperado]
    # Al cargar pueden aparecer las direcciones de la constructora. La siguiente ruta ya las cubre.
    actuales = {CE._sede(p, l).id for l in CE.conservacion_urbana.inmuebles(p)}
    p.dia += 1
    CE.dia(p)
    assert len(viajes) == 2 and sum(viajes[-1].values()) == len(actuales) * saneamiento.AJ.entero("acumulacion")


def test_recogida_apagada_y_camion_pendiente_no_pierde_ni_duplica(robot, monkeypatch):
    p = partida(robot, horarios="nada")
    viajes = []
    monkeypatch.setattr(reciclaje_local, "entregar", lambda p, **carga: viajes.append(carga) or "")
    p.cfg["recogida_selectiva"] = False
    CE.dia(p)
    assert not viajes and not CE.resumen(p) and "cubos_edificios" not in ER.zona(p, crear=False)
    p.cfg["recogida_selectiva"] = True
    CE.dia(p)
    CE.dia(p)
    assert len(viajes) == 1 and "Carga pendiente" in CE.resumen(p)
    p.dia += 1
    monkeypatch.setattr(reciclaje_local, "entregar", lambda p, **carga: viajes.append(carga) or "Recibido.")
    CE.dia(p)
    assert len(viajes) == 2 and sum(viajes[-1].values()) == 2 * sum(viajes[0].values())
    assert "pendiente" not in CE._estado(p)


def test_mando_antiguo_no_dona_una_bolsa_nueva(robot):
    p = partida(robot, horarios="nada", limpieza_agua=True)
    p.limpieza_estado()["bolsa"].append(dict(n="Lata", kg=.5))
    entrar(p, "bar_gaviota")
    elegir(robot, "Cubos de basura del edificio")
    antigua = fila(p, "Donar para reciclaje").accion
    p.limpieza_estado()["bolsa"] = [dict(n="Otra", kg=2)]
    antigua()
    assert p.limpieza_estado()["bolsa"] == [dict(n="Otra", kg=2)]
    assert not CE._estado(p).get("depositos")


def test_planta_local_recibe_las_tres_fracciones_por_epoca_y_no_en_red(robot):
    p = partida(robot, horarios="nada")
    p.en_servidor = True
    CE.dia(p)
    assert not CE._estado(p)
    p.en_servidor = False
    servicios_urbanos.dia(p)
    carga = CE._estado(p)["entrega"]
    recibidos = reciclaje_local.estado(p)
    assert recibidos["vertedero"] == carga["resto"] > 0
    for k in ("organicos", "reciclables"):
        assert sum(lote.get(k, 0) for lote in recibidos["lotes"].values()) == carga[k] > 0
    pasado(p)
    assert not CE._estado(p)
    servicios_urbanos.dia(p)
    assert CE._estado(p)["entrega"] is not carga
    assert reciclaje_local.estado(p) is not recibidos
