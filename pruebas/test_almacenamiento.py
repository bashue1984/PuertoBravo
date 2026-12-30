"""Ordenadores, archivos virtuales, cuotas y refrigeración del centro de datos."""
import json

import pygame
import pytest

from juego import almacenamiento, discos as D, portatil, proveedores as P, redes_urbanas as R
from pruebas.ayudas import partida, elegir, al_juego
from pruebas.test_informatica_comunidad import _visitar
from pruebas.test_necesidades_npc import _persona


def test_comprar_crear_copiar_borrar_y_recuperar_en_otro_equipo(robot):
    p = partida(robot, dinero=50000)
    _visitar(p, p.mundo.lugares["pb_informatica"])
    elegir(robot, "Ordenador de sobremesa")
    elegir(robot, "Ordenador portátil, un Teclea 14")
    for nombre in ("Disquetera de 8", "Unidad externa SSD NVMe", "Cámara web", "Receptor de GPS"):
        elegir(robot, nombre)
    assert set(D.cuenta(p)["accesorios"]) == {"ocho", "nvme", "camara", "gps"}
    al_juego(robot)
    portatil.abrir(p)
    elegir(robot, "Archivos, accesorios y nube")
    elegir(robot, "Guardar posición GPS")
    elegir(robot, "Hacer una fotografía")
    elegir(robot, "Nueva nota")
    p.app.pila[-1].texto = "Punto de encuentro"
    robot.tecla(pygame.K_RETURN)
    elegir(robot, "Disco interno")
    elegir(robot, "Posición GPS")
    elegir(robot, "Copiar a Disquetera")
    assert D.ocupado(p, "ext:ocho") == 48
    elegir(robot, "Borrar esta copia")
    elegir(robot, "Confirmar borrado")
    assert "1" not in D.ficheros(p, "interno:portatil")
    elegir(robot, "Fotografía")
    elegir(robot, "Copiar a Disquetera")
    assert D.ocupado(p, "ext:ocho") == 48
    elegir(robot, "Copiar a Unidad externa SSD NVMe")
    assert D.ocupado(p, "ext:nvme") == 12000
    al_juego(robot)
    casa = next(l for l in p.mundo.lugares.values() if l.tipo == "casa" and not p.sis.casa_hijos.ocupada(l))
    _visitar(p, casa)
    elegir(robot, "Instalar el ordenador de sobremesa")
    elegir(robot, "Usar el ordenador de sobremesa")
    elegir(robot, "Archivos, accesorios y nube")
    elegir(robot, "Disquetera de 8")
    elegir(robot, "Posición GPS")
    elegir(robot, "Copiar a Disco interno")
    assert D.ocupado(p, "interno:sobremesa") == 48
    al_juego(robot)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    nuevo = p.app.partida
    assert D.ficheros(nuevo, "interno:sobremesa") == D.ficheros(nuevo, "ext:ocho")
    assert D.ficheros(nuevo, "interno:portatil")["3"]["texto"] == "Punto de encuentro"


def test_cuotas_descarga_tras_impago_y_velocidad_real(robot, monkeypatch):
    p = partida(robot, dinero=100000)
    portatil.estado(p)["modelo"] = "teclea_14"
    portatil.abrir(p)
    elegir(robot, "Archivos, accesorios y nube")
    elegir(robot, "Suscripciones de almacenamiento")
    elegir(robot, "Bahía, bolsillo")
    elegir(robot, "Bahía, bolsillo")
    assert p.j.dinero == 99997
    elegir(robot, "Faro, sin límites")
    assert D.unidades(p, "portatil")["nube:faro"][1] is None
    elegir(robot, "Cancelar renovación. Faro")
    al_juego(robot)
    D.guardar(p, "portatil", dict(kb=12000, nombre="foto", texto="el puerto"))
    args = p, "portatil", "interno:portatil", "1", "nube:bahia"
    monkeypatch.setattr(P, "kbps", lambda p, *args, **kw: 20)
    antes = p.reloj
    assert "4800 segundos" in D.copiar(*args, lambda: True)
    assert p.reloj == pytest.approx(antes + 80)
    assert D.ocupado(p, "nube:bahia") == 12000
    monkeypatch.setattr(P, "kbps", lambda p, *args, **kw: 0)
    assert D.acceso(p, "nube:bahia") and D.ocupado(p, "nube:bahia") == 12000
    p.dia += D.PERIODO
    D.dia(p)
    D.dia(p)
    assert p.j.dinero == 100000 - 6 - 9600
    p.j.dinero = 0
    p.dia += D.PERIODO
    D.dia(p)
    monkeypatch.setattr(P, "kbps", lambda p, *args, **kw: None)
    assert D.acceso(p, "nube:bahia", True) and not D.acceso(p, "nube:bahia")
    assert "un segundo" in D.copiar(p, "sobremesa", "nube:bahia", "1", "interno:sobremesa", lambda: True)
    assert D.ocupado(p, "interno:sobremesa") == 12000


def test_centro_costero_calor_facturacion_y_cortes(robot, monkeypatch):
    p = partida(robot, dinero=100000)
    p.teletransportar(*R.punto(p, "costa"))
    almacenamiento.opcion_centro(p).accion()
    elegir(robot, "Construir Toma")
    elegir(robot, "Construir Intercambiador")
    elegir(robot, "Construir Bastidor")
    assert not D.fallo(p)
    elegir(robot, "Alquilar")
    al_juego(robot)
    c = D.centro(p)
    assert c.get("alquilar") and D.capacidad(p) == 32000000000
    c["bastidor"] = 3
    p.lluvia = True
    assert "térmica" in D.fallo(p)
    c["intercambiador"] = 2
    monkeypatch.setattr(P, "kbps", lambda p, *args, **kw: 1000)
    q = _persona(p, dinero=55)
    q.necesidades_id = "1011"  # dos planes asequibles, elige el local
    rico = _persona(p, dinero=200000)
    rico.necesidades_id = "1012"
    pobre = _persona(p, dinero=45)
    pobre.necesidades_id = "1013"
    p.dia += 1
    saldo = p.j.dinero
    D.dia(p)
    ventas = c["ingresos"]
    assert q.dinero == 50 and q.tr_bolsillo["dinero"] == 50 and pobre.dinero == 45
    assert rico.dinero in (192800, 190400, 187500)
    plan = D.cuenta(p)["clientes"][rico.necesidades_id]
    assert plan["kb"] is None and plan["usado"] == 450000
    assert ventas == p.j.dinero - saldo and ventas > 5
    assert D.ocupado(p, "centro") == ventas // 5 * 250000000
    c.pop("revision")
    p.dia += 1
    D.dia(p)
    assert c["ingresos"] == ventas and q.dinero == 50
    monkeypatch.setattr(R, "suministro", lambda p, k: False)
    assert "electricidad" in D.fallo(p)
    p.dia += D.PERIODO
    D.dia(p)
    assert c["ingresos"] == ventas and not D.activos(p)
    monkeypatch.setattr(R, "suministro", lambda p, k: True)
    monkeypatch.setattr(P, "kbps", lambda p, *args, **kw: 0)
    assert "Internet" in D.fallo(p)


def test_los_menus_caducan_y_la_red_no_cobra(robot):
    p = partida(robot, dinero=10000)
    portatil.estado(p)["modelo"] = "teclea_14"
    portatil.abrir(p)
    elegir(robot, "Archivos, accesorios y nube")
    elegir(robot, "Suscripciones de almacenamiento")
    contratar = next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith("Marea, familiar"))
    al_juego(robot)
    contratar()
    assert p.j.dinero == 10000
    p.en_servidor = True
    try:
        assert "no disponible" in D.contratar(p, "marea")
        assert p.j.dinero == 10000
    finally:
        p.en_servidor = False
