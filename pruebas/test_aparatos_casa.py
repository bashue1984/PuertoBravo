"""Menús y efectos de las instalaciones domésticas, los suministros y la seguridad."""
import pygame
import pytest

from juego import aparatos_casa as A, compra, menus_cocina, menus_lugar, productos_limpieza, redes_urbanas as R, sistemas, vida_sigue
from juego.entidades import Jugador
from pruebas.ayudas import elegir


def _casa(robot):
    p = robot.nueva_partida()
    l = next(x for x in p.lugares.values() if x.tipo == "casa")
    if l.id not in p.j.propiedades:
        p.j.propiedades.append(l.id)
    p.j.dinero = 20000
    return p, l


def _seguridad(p, l, nombre="Seguridad completa"):
    p.sis.seguridad.menu(l)
    next(o for o in p.app.pila[-1].opciones if o.texto.startswith(nombre)).accion()


def test_seguridad_completa_y_cuota(robot):
    p, l = _casa(robot)
    s = p.sis.seguridad
    _seguridad(p, l)
    assert p.j.dinero == 20000 - 8600
    assert s.reduce_robo(l.id) == pytest.approx(0.965)
    assert s.riesgo_casa(l.id) == pytest.approx(0.035 * 0.25)
    armario = p.almacen(l.id)
    armario["dinero"] = 2000
    p._robo_casa(l.id)
    assert armario["dinero"] == 2000
    _seguridad(p, l)
    assert p.j.dinero == 20000 - 8600
    assert sorted(p.j.muebles[l.id]) == ["alarma", "caja_fuerte"]
    p.j.dinero, p.j.banco = 50, 120
    s._al_dia(p.dia + 1)
    assert (p.j.dinero, p.j.banco) == (0, 55)
    s._al_dia(p.dia + 2)
    assert s.de(l.id) is None and s.riesgo_casa(l.id) == 0.25
    assert sorted(p.j.muebles[l.id]) == ["alarma", "caja_fuerte"]


def test_seguridad_descuenta_lo_que_ya_tienes(robot):
    p, l = _casa(robot)
    _seguridad(p, l, "Un guardia de noche")
    p.j.muebles[l.id] = ["caja_fuerte"]
    p.j.dinero = 3399
    _seguridad(p, l)
    assert p.j.dinero == 3399 and p.j.muebles[l.id] == ["caja_fuerte"]
    assert p.sis.seguridad.de(l.id)["id"] == "guardia"
    p.j.dinero = 3400
    _seguridad(p, l)
    assert p.j.dinero == 0 and p.j.muebles[l.id] == ["caja_fuerte", "alarma"]
    assert p.sis.seguridad.de(l.id)["id"] == "integral"
    _seguridad(p, l, "Dar de baja")
    assert p.sis.seguridad.de(l.id) is None
    assert p.j.muebles[l.id] == ["caja_fuerte", "alarma"]


def test_las_cuotas_no_endeudan_a_quien_tiene_varias_casas(robot):
    p, l = _casa(robot)
    otra = next(x for x in p.lugares.values() if x.tipo == "casa" and x != l)
    p.j.propiedades.append(otra.id)
    p.j.seguridad.contratos = {l.id: "integral", otra.id: "guardia"}
    p.j.dinero, p.j.banco = 50, 100
    p.sis.seguridad._al_dia(p.dia + 1)
    assert p.j.seguridad.contratos == {l.id: "integral"} and p.j.banco == 35


def test_escurridor_estudio_montaje_y_cambio_de_epoca(robot, monkeypatch):
    p, l = _casa(robot)
    monkeypatch.setattr(p.mundo, "epoca", 1929)
    p.vs_ropa()["m"] = {"barro": 100}
    menus_lugar.lugar(p, l)
    elegir(robot, "Lavar a mano")
    assert not p.vs_ropa()["m"] and A.cuenta(p)["colada"] == "humeda"
    elegir(robot, "Tender la ropa")
    elegir(robot, "Calentar la plancha")
    assert A.cuenta(p)["colada"] == "planchada"
    elegir(robot, "Aparatos de la casa")
    elegir(robot, "Colada")
    elegir(robot, "Cabina ultrasónica")
    assert not A.cuenta(p).get("planos_casa")
    elegir(robot, "Lavadora automática")
    assert A.cuenta(p)["planos_casa"] == ["lavadora"]
    dinero = p.j.dinero
    elegir(robot, "Lavadora automática")
    assert A.equipo(p, l, "ropa")["id"] == "lavadora" and p.j.dinero == dinero - 600
    elegir(robot, "Barreño")
    elegir(robot, "Lavadora automática")
    assert p.j.dinero == dinero - 600
    otro = Jugador()
    otro.de_dict(p.j.a_dict())
    assert otro.redes.datos == p.j.redes.datos
    monkeypatch.setattr(p.mundo, "epoca", 2100)
    assert A.equipo(p, l, "ropa")["id"] == "lavadora"
    assert A.equipo(p, l, "cocina")["id"] == "molecular"
    A.al_dejar(p, l.id)
    assert A.equipo(p, l, "ropa")["id"] == "ultrasonidos"
    assert A.cuenta(p)["planos_casa"] == ["lavadora"]


def test_truco_instantaneo_y_equipos_sin_corriente(robot, monkeypatch):
    p, l = _casa(robot)
    p.cfg["permitir_trucos"] = True
    p.j.trucos["activos"] = ["construccion_instantanea"]
    monkeypatch.setattr(p.mundo, "epoca", 1929)
    assert R.construir_gratis(p)
    reloj = p.reloj
    p.j.dinero = 0
    A.opciones_casa(p, l)[0].accion()
    elegir(robot, "Colada")
    elegir(robot, "Cabina ultrasónica")
    assert p.j.dinero == 0 and p.reloj == pytest.approx(reloj, abs=1)
    assert A.equipo(p, l, "ropa")["id"] == "ultrasonidos"
    R.averias(p).append("linea")
    p.vs_ropa()["m"] = {"barro": 10}
    A.lavado(p, l, productos_limpieza).accion()
    assert p.vs_ropa()["m"]
    p.j.trucos["activos"].append("electricidad_infinita")
    A.lavado(p, l, productos_limpieza).accion()
    assert not p.vs_ropa()["m"] and A.cuenta(p)["colada"] == "seca"
    p.cfg["servicios_urbanos"] = False
    assert A.equipo(p, l, "ropa") is None and not A.opciones_casa(p, l)


def test_lavado_con_dosis_secado_y_plancha(robot):
    p, l = _casa(robot)
    A.cuenta(p)["productos"] = {"detergente": 2}
    ropa = p.vs_ropa()
    ropa["m"], ropa["sg"] = {"sangre": 100}, {"propia": 42}
    menus_lugar.lugar(p, l)
    elegir(robot, "Poner la lavadora")
    elegir(robot, productos_limpieza.disponibles(p, "lavar")[0]["nombre"])
    assert not ropa["m"] and not ropa["sg"] and ropa["g"] == pytest.approx(vida_sigue.AJR("desgaste_lavado") / 2)
    assert A.cuenta(p)["productos"]["detergente"] == 1
    elegir(robot, "Poner la secadora")
    elegir(robot, "Planchar al vapor")
    assert A.cuenta(p)["colada"] == "planchada"


def test_recetas_ingredientes_y_congelacion(robot):
    p, l = _casa(robot)
    supermercado = next(x for x in p.lugares.values() if (p.tipo_tienda(x) or {}).get("id") == "supermercado")
    surtido = {prod["id"] for pasillo, productos in p.surtido(supermercado) for prod in productos}
    recetas = p.datos["recetas_aparatos"]
    assert len(recetas) >= 9
    for r in recetas:
        assert set(r["ingredientes"]) <= surtido
        assert len(A.pasos_receta(p, l, r)) == len(r["aparatos"])
        p.despensa(l)[:] = [p._lote_de(p.producto(i), 1) for i in r["ingredientes"]]
        assert p.cocinar(l, r, mano=1)
        lote = p.despensa(l)[0]
        assert lote["plato"] == r["id"] and bool(lote.get("bebida")) == bool(r.get("bebida"))
    caduca = lote["cad"]
    congelar = A.congelar(p, l, lote, lambda: None)[0]
    congelar.accion()
    congelar.accion()
    assert lote["cad"] == caduca + 12 and not A.congelar(p, l, lote, lambda: None)


def test_cocinar_con_aparatos_y_corte_de_luz(robot):
    p, l = _casa(robot)
    receta = next(x for x in p.datos["recetas_aparatos"] if x["id"] == "lasana_casa")
    p.despensa(l)[:] = [p._lote_de(p.producto(i), 1) for i in receta["ingredientes"]]
    R.averias(p).append("linea")
    assert p.cocinar(l, receta) is None and not p.receta_falta(l, receta)
    R.averias(p).clear()
    assert compra.minutos(p, l, receta) == 82
    menus_cocina.menu_cocina(p, l)
    elegir(robot, "Bebidas y platos elaborados")
    elegir(robot, "Lasaña de carne")
    assert isinstance(p.app.pila[-1], menus_cocina.Cocinando)
    robot.tecla(pygame.K_RETURN)
    robot.frames(2)
    assert p.j.stats["platos_cocinados"] == 1 and p.receta_falta(l, receta)


def test_interiores_de_epoca(robot, monkeypatch):
    p, l = _casa(robot)
    monkeypatch.setattr(p.mundo, "epoca", 1929)
    interior = sistemas.Interior(p, l, {})
    texto = " ".join(t for _, t, _ in interior.habitaciones)
    assert "Gramófono" in texto and "tele" not in texto and "rodillos" in texto
    p.j.animo = 30
    assert A.sala(p, interior) and p.j.animo > 30
