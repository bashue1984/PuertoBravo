"""Locales de informática, compra y uso de un único ordenador de sobremesa por protagonista."""
import json

from juego import informatica_comunidad as IC, menus_juego, portatil as P
from pruebas.test_182_trucos import _elegir
from pruebas.test_184_portatil import _cerrar, _ids, _partida


def _visitar(p, lugar):
    p.teletransportar(lugar.x, lugar.y)
    if lugar.tipo == "casa":
        if lugar.id not in p.j.propiedades:
            p.j.propiedades.append(lugar.id)
        menus_juego._casa(p, lugar)
    else:
        menus_juego._tienda(p, lugar)


def test_lugares_agrupa_las_tiendas_del_mapa_y_guia_hasta_ellas(robot, monkeypatch):
    p = _partida(robot, cuenta_lugares=True)
    IC.instalar(p.datos)  # cargar por segunda vez no duplica ni los locales ni los catálogos
    for mapa, (ident, nombre) in IC.TIENDAS.items():
        local = p.mapas[mapa].lugares[ident]
        assert local.nombre == nombre and local.desc and local.tipo == "tienda"
        assert ident in p.datos["solo_sin_conexion"]["lugares"]
        assert sum(t["id"] == ident for t in P.tiendas(p)) == 1
        assert len(P.opciones_tienda(p, local)) == len(P.modelos(p)) + 1
    guiado = []
    monkeypatch.setattr(p, "gps_a_lugar", lambda l, elegido: guiado.append((l, elegido)))
    menus_juego.lista_lugares(p)
    _elegir(robot, "Tiendas de informática, 4")
    menu = robot.app.pila[-1]
    tienda = p.mundo.lugares["pb_informatica"]
    opcion = next(o for o in menu.opciones if tienda.nombre in o.texto)
    assert opcion.ayuda and any(p.lugares["bazar"].nombre in o.texto for o in menu.opciones)
    _elegir(robot, opcion.texto)
    assert guiado == [(tienda, True)]


def test_comprar_sobremesa_y_portatil_en_el_mismo_comercio(robot):
    p = _partida(robot)
    p.j.dinero, p.j.banco = 0, 0
    local = p.mundo.lugares["pb_informatica"]
    _visitar(p, local)
    opciones = robot.app.pila[-1].opciones
    assert any(o.texto.startswith("Batería externa") for o in opciones)
    pc = next(o for o in opciones if o.texto.startswith("Ordenador de sobremesa"))
    precio = P.precio(p, IC.SOBREMESA, local)
    assert pc.ayuda and f"{precio} euros" in pc.texto
    pc.accion()
    assert IC.equipo(p) is None
    p.j.dinero = 5000
    _elegir(robot, "Ordenador de sobremesa")
    _elegir(robot, "Ordenador de sobremesa")
    assert p.j.dinero == 5000 - precio and not P.tiene(p)
    assert IC.equipo(p)["casa"] == ""
    _elegir(robot, "Ordenador portátil, un Teclea 14")
    assert P.estado(p)["modelo"] == "teclea_14" and IC.equipo(p)
    assert p.j.dinero == 5000 - precio - P.precio(p, P.modelo_def(p, "teclea_14"), local)


def test_instalacion_uso_sin_bateria_y_traslado_al_vender_la_casa(robot):
    p = _partida(robot)
    p.j.dinero = 5000
    _visitar(p, p.lugares["bazar"])
    _elegir(robot, "Ordenador de sobremesa")
    _cerrar(robot)
    casas = [l for l in p.mundo.lugares.values() if l.tipo == "casa" and not p.sis.casa_hijos.ocupada(l)]
    casa, otra = casas[:2]
    _visitar(p, casa)
    _elegir(robot, "Instalar el ordenador de sobremesa")
    assert IC.equipo(p)["casa"] == casa.id and not P.tiene(p)
    _elegir(robot, "Usar el ordenador de sobremesa")
    menu = robot.app.pila[-1]
    assert menu.titulo.startswith("Ordenador de sobremesa.")
    assert "estadisticas" in _ids(menu) and "llamar_al_112_emergencias" not in _ids(menu)
    assert not any(o.texto.startswith("Portátil:") for o in menu.opciones)
    _cerrar(robot)
    P.estado(p).update(modelo="teclea_14", bateria=0.0, externa=2)
    _visitar(p, casa)
    accion = next(o.accion for o in robot.app.pila[-1].opciones if o.texto.startswith("Usar el ordenador de sobremesa"))
    p.j.alquiladas[casa.id] = {}
    accion()
    assert not robot.app.pila[-1].titulo.startswith("Ordenador de sobremesa.")
    p.j.alquiladas.pop(casa.id)
    p.j.propiedades.remove(casa.id)
    accion()
    assert not robot.app.pila[-1].titulo.startswith("Ordenador de sobremesa.")
    _cerrar(robot)
    _visitar(p, otra)
    _elegir(robot, "Traer el ordenador de sobremesa")
    _elegir(robot, "Usar el ordenador de sobremesa")
    assert robot.app.pila[-1].titulo.startswith("Ordenador de sobremesa.")
    _cerrar(robot)
    assert P.estado(p)["bateria"] == 0 and P.estado(p)["externa"] == 2
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    assert IC.equipo(p.app.partida)["casa"] == otra.id
    assert P.estado(p.app.partida)["modelo"] == "teclea_14"


def test_sin_compras_de_sobremesa_en_servidor_ni_en_otra_partida(robot):
    p = _partida(robot)
    p.j.dinero = 5000
    l = p.mundo.lugares["bazar"]
    comprar = IC.opciones_tienda(p, l)[0].accion
    p.en_servidor = True
    try:
        assert not IC.opciones_tienda(p, l)
        comprar()
        assert not IC.equipo(p) and p.j.dinero == 5000
    finally:
        p.en_servidor = False
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    comprar()
    assert not IC.equipo(p) and p.j.dinero == 5000 and not IC.equipo(p.app.partida)
