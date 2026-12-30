"""Turnos municipales: recorrido real, controles de menús, contabilidad y limpieza del hogar."""
import math

import pygame
import pytest

from ayudas import partida, elegir, al_juego
from juego import menus_lugar, menus_vida, productos_limpieza as PL, saneamiento as S
from juego.estado_redes import punto, zona
from juego.saneamiento_red import BOCAS, CAMARAS, Galeria, coordenadas


def _trabajo(robot, clave):
    p = partida(robot, servicios_urbanos=True, dinero=800)
    p.dar_arma(clave)
    return p


def _ir(p, sitio):
    x, y = punto(p, sitio)
    if p.j.veh:
        p.j.veh.x, p.j.veh.y, p.j.veh.vel = x, y, 0
    else:
        p.teletransportar(x, y)
    assert S._cerca(p, sitio)


def _vehiculo(p, modelo):
    v = p.crear_vehiculo(modelo, *p.pos(), 0, "aparcado")
    v.propio, v.cerrado = True, False
    p._subir(v, False, callar=True)
    assert p.j.veh is v
    return v


def test_escaleras_y_varilla(robot):
    p = _trabajo(robot, "urb_varilla")
    _ir(p, "alcantarilla")
    S.abrir(p)
    elegir(robot, "Mantenimiento de alcantarillas")
    assert p.trabajo["tipo"] == "saneamiento"
    assert p.gps["dest"] == punto(p, "alcantarilla")
    assert S.usar(p, "urb_varilla") and p.trabajo["hecho"] == 0
    S.abrir(p)
    elegir(robot, "Bajar por")
    galeria = p.app.pila[-1]
    assert isinstance(galeria, Galeria)
    robot.tecla(pygame.K_F1)
    assert "pasarela" in robot.dicho()
    for sala in CAMARAS:
        elegir(robot, S.NOMBRES[sala], contiene=True)
        assert galeria.nodo == sala
        for _ in range(2):
            elegir(robot, "Desatascar")
        if sala == "rejilla":
            assert p.j.dinero == 800
            elegir(robot, "Colector central", contiene=True)
            assert galeria.nodo == "colector"
    assert not p.trabajo and not p.gps and p.servicios_de("alcantarilla") == 1
    assert p.j.dinero > 800 and not sum(S._estado(p)["alcantarilla"].values())
    elegir(robot, "Pozo de registro", contiene=True)
    elegir(robot, "Subir a la superficie")
    assert p.app.pila[-1] is p and S._cerca(p, "registro")
    assert not S.empezar(p, "alcantarilla")


def test_galerias_en_cada_mapa_y_regreso_en_barco(robot):
    p = partida(robot, servicios_urbanos=True)
    origen = p.mundo
    mapas = list(p.mapas.values())
    for m in mapas:
        p.mundo = m
        coords = coordenadas(p)
        assert all(m.transitable(*coords[k]) for k in BOCAS), m.id
        assert all(math.isfinite(valor) for xy in coords.values() for valor in xy)
    p.mundo = origen
    mar = p.mapas["mar"]
    p.cambiar_mapa(mar.id, *mar.punto_libre(mar.ancho / 2, mar.alto / 2))
    v = _vehiculo(p, "fl_estela")
    _ir(p, "depuradora")
    antes = p.pos()
    assert S.bajar(p, "depuradora")
    elegir(robot, "Colector central", contiene=True)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p and p.pos() == antes and p.j.veh is v


@pytest.mark.parametrize("modelo,tarea", [
    ("fl_cisterna", "cisterna"), ("fl_basura", "basura"), ("fl_barredora", "barrer"),
])
def test_camiones_hasta_la_descarga(robot, modelo, tarea):
    p = partida(robot, servicios_urbanos=True, dinero=200)
    v = _vehiculo(p, modelo)
    robot.tecla(pygame.K_j)
    elegir(robot, S.TAREAS[tarea])
    t = p.trabajo
    assert t["veh"] is v and t["tarea"] == tarea
    _ir(p, S._destino(t))
    v.vel = 8
    assert S.usar(p, modelo) and not t["hecho"]
    robot.tecla(pygame.K_g, pygame.KMOD_SHIFT)
    assert not p.gps
    robot.tecla(pygame.K_g)
    assert p.gps["dest"] == punto(p, S._destino(t))
    for _ in range(10):
        if not t["ruta"]:
            break
        _ir(p, S._destino(t))
        S.usar(p, modelo)
    assert not t["ruta"], robot.dicho()
    if tarea in S.DESCARGA:
        assert p.j.dinero == 200 and p.gps["dest"] == punto(p, S.DESCARGA[tarea])
        _ir(p, S.DESCARGA[tarea])
        S.usar(p, modelo)
    assert not p.trabajo and p.j.dinero > 200
    paga = p.j.dinero
    S.usar(p, modelo)
    assert p.j.dinero == paga and not p.trabajo


@pytest.mark.parametrize("tarea,ident", [
    ("barrer", "urb_escoba"), ("segar", "urb_segar_manual"), ("soplar", "urb_fuelle"),
    ("aspirar", "urb_aspirador_mano"), ("pulir", "urb_pulidora_mano"), ("basura", "urb_pinza"),
])
def test_a_pie_desde_la_oficina(robot, tarea, ident):
    p = _trabajo(robot, ident)
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "empleo")
    menus_vida.empleo(p, l)
    elegir(robot, "Saneamiento y limpieza municipal")
    elegir(robot, S.TAREAS[tarea])
    assert p.trabajo and p.app.pila[-1] is p
    for _ in range(15):
        if not p.trabajo:
            break
        _ir(p, S._destino(p.trabajo))
        S.abrir(p)
        elegir(robot, "Usar " if p.trabajo["ruta"] else "Descargar")
        al_juego(robot)
    assert not p.trabajo and p.j.dinero > 800, robot.dicho()
    assert sum(S._estado(p)[tarea].values()) == 0
    p.dia += 1
    assert sum(S._estado(p)[tarea].values()) > 0


def test_cubos_y_saneamiento_de_casa(robot):
    p = partida(robot, dinero=80, servicios_urbanos=True, limpiar_casa="realista", limpieza_agua=True)
    _ir(p, "contenedor")
    d = S._estado(p)
    n = d["basura"]["contenedor"]
    p.limpieza_estado()["bolsa"].append(dict(n="Bota", kg=1))
    S.abrir(p)
    elegir(robot, "Dejar la bolsa")
    assert not p.limpieza_estado()["bolsa"] and d["basura"]["contenedor"] == n + 1
    assert p.j.dinero == 80
    al_juego(robot)
    _ir(p, "alcantarilla")
    n = d["cisterna"]["alcantarilla"]
    p.j.bano.ganas = 90
    p.sis.bano.ir()
    assert d["cisterna"]["alcantarilla"] == n + 1
    guardado = p.a_dict()
    robot.app.empezar_partida(guardado)
    robot.saltar_dialogos()
    assert zona(robot.p)["saneamiento"] == d


def test_las_tiendas_y_los_usos_compartidos(robot):
    p = partida(robot, dinero=70, servicios_urbanos=True, limpiar_casa="realista")
    tiendas = [l for l in p.mundo.lugares.values() if l.tipo == "tienda" and p.tipo_tienda(l)]
    tipos = set()
    for l in tiendas:
        if p.tipo_tienda(l)["id"] == "panaderia" or l.get("informatica_comunidad"):
            continue
        tipos.add(p.tipo_tienda(l)["id"])
        menus_lugar._tienda(p, l)
        elegir(robot, "Droguería y productos de limpieza")
        al_juego(robot)
    assert {"ultramarinos", "supermercado"} <= tipos and len(tipos) >= 3
    l = next(l for l in tiendas if p.tipo_tienda(l)["id"] == "supermercado")
    menus_lugar._tienda(p, l)
    elegir(robot, "Droguería y productos de limpieza")
    elegir(robot, "Lejía,")
    elegir(robot, "Detergente en polvo,")
    assert p.j.dinero == 62 and PL.disponibles(p, "lavar")[0]["usos"] == 6
    assert PL.gastar(p, "polvo", "arma") and PL.disponibles(p, "lavar")[0]["usos"] == 5
    p.j.arma = "envase_polvo"
    for _ in range(5):
        assert PL.gastar(p, "polvo", "lavar")
    assert p.j.arma == "punos" and not PL.disponibles(p, "lavar")
    assert not PL.gastar(p, "lejia", "lavar")
    al_juego(robot)
    casa = p.sis.casa_limpia
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "casa")
    if l.id not in p.j.propiedades:
        p.j.propiedades.append(l.id)
    casa._casa(l.id).update(bano=80, basura=55)
    casa.menu(l)
    elegir(robot, "con Lejía", contiene=True)
    assert not casa._casa(l.id)["bano"] and PL.disponibles(p, "bano")[0]["usos"] == 3
    antes = sum(S._estado(p)["basura"].values())
    elegir(robot, "Sacar la basura")
    assert sum(S._estado(p)["basura"].values()) == antes + 1
    p.dar_arma("urb_aspirador_mano")
    casa._casa(l.id).update(barrer=60, polvo=50)
    p.app.pila[-1].refrescar(False)
    elegir(robot, "Usar ")
    assert not any(casa._casa(l.id)[k] for k in ("barrer", "polvo"))
    p.cfg["servicios_urbanos"] = False
    assert not PL.disponibles(p) and not PL.gastar(p, "polvo", "arma")
    assert not S.opciones_empleo(p)


def test_un_turno_se_interrumpe_sin_duplicar_cobros(robot):
    p = _trabajo(robot, "urb_escoba")
    assert S.empezar(p, "barrer")
    t = p.trabajo
    _ir(p, S._destino(t))
    assert S.usar(p, "urb_escoba") and t["hecho"]
    p.cfg["servicios_urbanos"] = False
    p.actualizar_trabajo(.02)
    assert not p.trabajo and not p.gps and p.j.dinero == 800
    assert not S.usar(p, "urb_escoba") and not S.empezar(p, "barrer")
    p.cfg["servicios_urbanos"] = True
    p.en_servidor = True
    assert not S.empezar(p, "barrer")
