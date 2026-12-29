"""El vestuario de época comparte las prendas de la tienda y el maquillaje se queda en el cuerpo."""
import json

import pygame
import pytest

from juego import ciclo_vida, i18n, moda_historica as moda, vestuario
from juego.menus import Menu
from pruebas.test_182_trucos import _poner
from pruebas.test_comunidades import elegir, entrar, fila
from pruebas.test_historica import partida
from pruebas.test_idiomas_familia_diario import _fragmento, _huecos


def abrir(robot, anio=None):
    p = robot.p
    p.app.abrir(Menu(p.app, "Catálogo", moda.opciones(p, anio)))
    elegir(robot, "Vestuario de época")
    return p.app.pila[-1]


def test_ropa_de_cada_epoca_precio_unico_y_fusion(robot):
    p = partida(robot)
    _poner(p, "fusion_armadura")
    anterior = p.j.blindaje
    for anio, comienzo in ((-300000, "Manto de piel"), (-1200, "Capa de lana"), (410, "Túnica"), (1250, "Saya"),
                           (1521, "Jubón"), (1912, "Traje de viaje"), (1917, "Gabardina"),
                           (1929, "Vestido recto"), (1943, "Traje de lana"), (2026, "Chaqueta reflectante")):
        m = abrir(robot, anio)
        assert m.opciones[0].texto.startswith(comienzo)
        robot.tecla(pygame.K_F1)
        assert robot.dicho()
        saldo = p.j.dinero
        comprar = fila(p, comienzo).accion
        elegir(robot, comienzo)
        pr = vestuario.prenda(p, p.j.ropa)
        assert pr["nombre"].startswith(comienzo) and pr["estilo"] == vestuario.estilo(p)
        assert vestuario.es_tuyo(p, "prenda", pr["nombre"])
        assert p.j.dinero == saldo - pr["precio"]
        anterior += 1
        assert p.j.blindaje == anterior
        elegir(robot, comienzo)
        robot.tecla(pygame.K_ESCAPE)
        comprar()
        assert p.j.dinero == saldo - pr["precio"] and p.j.blindaje == anterior
        robot.tecla(pygame.K_ESCAPE)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    q = robot.p
    assert q.j.blindaje == anterior
    assert all(vestuario.es_tuyo(q, "prenda", pr["nombre"]) for pr in q.datos["prendas"] if pr["id"].startswith("moda_"))


def albayalde(robot):
    elegir(robot, "Albayalde histórico")
    elegir(robot, "Usar el albayalde")


def test_maquillaje_sintomas_retirada_y_consulta_sin_borrar_otros_problemas(robot):
    p = partida(robot, enfermedades="normales", invulnerable=False)
    s = p.sis.salud
    s.st().muletas = p.dia + 10
    paso, pulso = s.factor_velocidad(), s.mod_punteria()
    abrir(robot)
    elegir(robot, "Polvos modernos")
    assert "sin plomo" in s.aspecto_txt() and s.mod_punteria() == pulso
    elegir(robot, "Albayalde histórico")
    robot.tecla(pygame.K_ESCAPE)
    assert "sin plomo" in s.aspecto_txt()
    albayalde(robot)
    assert s.mod_punteria() < pulso and s.factor_velocidad() == paso
    assert "dolor de cabeza" in s.estado_txt()
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    q = robot.p
    q.app.pila[:] = [q]
    s = q.sis.salud
    assert s.mod_punteria() < pulso
    q.eventos.emitir("dia_nuevo", dia=q.dia + 1)
    assert s.factor_velocidad() < paso
    abrir(robot)
    elegir(robot, "Retirar el maquillaje")
    assert "albayalde" not in s.aspecto_txt() and s.mod_punteria() < pulso
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    hospital = next(l for l in q.lugares.values() if l.tipo == "hospital" and l.mapa == q.mundo.id)
    entrar(q, hospital.id)
    elegir(robot, "Revisar la exposición al plomo")
    assert s.mod_punteria() == pulso and s.factor_velocidad() == paso
    assert s.st().muletas > q.dia and "plomo" not in s.estado_txt()


def test_protecciones_y_cambio_de_cuerpo(robot):
    p = partida(robot, enfermedades="normales")
    _poner(p, "inmunidad_enfermedades")
    abrir(robot)
    albayalde(robot)
    s = p.sis.salud
    assert s.mod_punteria() == 0 and "plomo" not in s.estado_txt()
    obsoleta = fila(p, "Jubón").accion
    saldo = p.j.dinero
    p.j.ciclo_vida["jugador"] = ciclo_vida.nuevo_cuerpo(p, edad=15)
    obsoleta()
    assert p.j.dinero == saldo and not moda.opciones(p)
    assert "albayalde" not in s.aspecto_txt()
    p.j.ciclo_vida["jugador"] = ciclo_vida.nuevo_cuerpo(p)
    p.cfg["epoca_moda"] = False
    assert not moda.opciones(p)


def test_la_tienda_comparte_la_prenda_y_respeta_el_interruptor(robot):
    p = partida(robot, cesta_ropa="no")
    entrar(p, "ropa_pb")
    elegir(robot, "Ropa de trabajo")
    elegir(robot, "Jubón de cuero")
    saldo = p.j.dinero
    assert p.j.ropa == "jubón de cuero y calzas"
    p.app.pila[:] = [p]
    abrir(robot, 1500)
    elegir(robot, "Jubón")
    assert p.j.dinero == saldo
    p.app.pila[:] = [p]
    p.cfg["epoca_moda"] = False
    entrar(p, "ropa_pb")
    elegir(robot, "Ropa de trabajo")
    assert not any(o.texto.startswith("Jubón") for o in p.app.pila[-1].opciones)
    assert vestuario.es_tuyo(p, "prenda", "Jubón de cuero y calzas")


def test_dejar_de_usarlo_evita_cansancio_y_apagar_las_dolencias_suspende_el_efecto(robot):
    p = partida(robot, enfermedades="normales", invulnerable=False)
    s = p.sis.salud
    paso, pulso = s.factor_velocidad(), s.mod_punteria()
    abrir(robot)
    albayalde(robot)
    elegir(robot, "Polvos modernos")
    moda.al_dia(p, p.dia + 1)
    assert s.factor_velocidad() == paso and s.mod_punteria() < pulso
    p.cfg["enfermedades"] = "no"
    assert s.mod_punteria() == pulso and "plomo" not in s.estado_txt()
    p.cfg["enfermedades"] = "normales"
    _poner(p, "inmortal")
    assert s.mod_punteria() == pulso


@pytest.mark.parametrize("idioma", ("en", "de", "pl", "pt", "ru", "vi", "zh"))
def test_moda_traducida(monkeypatch, idioma):
    actual = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar(idioma) == idioma
        textos = _fragmento(idioma, "moda_historica")
        assert set(textos) == set(_fragmento("en", "moda_historica"))
        for origen, destino in textos.items():
            assert destino.strip() and i18n.tr(origen) == destino and _huecos(origen) == _huecos(destino)
    finally:
        i18n.cargar(actual)
