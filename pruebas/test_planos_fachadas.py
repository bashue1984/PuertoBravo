"""Las puertas de los mapas, sus muebles y los recorridos de práctica."""
from types import SimpleNamespace

import pygame
import pytest

from juego import edificios, plano_interior
from pruebas.test_combate_interiores import abrir, preparar
from pruebas.test_paseo_recinto import elegir, recorrer


def _lugar(tipo, ident, **datos):
    return SimpleNamespace(tipo=tipo, id=ident, mapa="prueba", nombre="Nombre localizado", get=datos.get)


def test_clasificar_por_datos_sin_depender_del_idioma():
    for ident in ("ff_marli", "ff_embotelladora", "pr_caseta", "sl_cargas", "nc_ayuntamiento",
                  "sd_terminal_ferry", "oc_garaje", "rv_villa", "tm_cuadra"):
        assert edificios.es_edificio(_lugar("monumento", ident)), ident
    for ident in ("plaza_vieja", "ff_fuente", "datos_puerto_terminal", "it_palmeral", "mirador",
                  "tm_huertas", "nc_parque", "nc_muelle_vapor", "pb1929_casa_familiar", "oc_cauce"):
        assert not edificios.es_edificio(_lugar("monumento", ident)), ident
    for tipo in ("salida", "solar", "bosque", "tranvia", "taxi", "muelle", "embarcadero", "pesca"):
        assert not edificios.es_edificio(_lugar(tipo, "otro")), tipo
    assert edificios.es_edificio(_lugar("monumento", "templo_de_mod", edificio=True))
    assert not edificios.es_edificio(_lugar("casa", "casa_de_mod", edificio=False))
    assert not edificios.es_edificio(_lugar("carrera", "puente", interior=False))
    assert not edificios.es_pista(_lugar("apuestas", "hipodromo"))


def test_los_planos_tienen_pasos_y_muebles_distintos():
    for tipo in ("casa", "casa_pareja", "negocio", "taller", "aeropuerto", "tienda", "hospital",
                 "bar", "academia", "monumento"):
        l = _lugar(tipo, "iglesia" if tipo == "monumento" else "local")
        plano = plano_interior.fachada(l)
        assert plano.datos["fachada"] and not plano.datos["circuito"]
        assert plano.transitable(50, 44)
        assert len(plano.puntos) >= 4 and len(plano.obstaculos) >= 2
        for mueble in plano.obstaculos:
            assert not plano.transitable(mueble["x_min"], mueble["y_min"])
        for punto in plano.puntos + plano.datos["clientes"]:
            fin = punto["x"], punto["y"]
            ruta = plano.ruta(*plano.entrada, *fin)
            assert ruta[0] == plano.entrada and ruta[-1] == fin
            assert all(plano.transitable(*xy) for xy in ruta)
        assert edificios.es_vivienda(l) == (tipo in {"casa", "casa_pareja"})
    assert plano_interior.fachada(_lugar("fuente", "fuente")) is None


@pytest.mark.parametrize("ident", ["recta", "mf_curva", "sl_glorieta", "vs_era", "mar_boya", "nc_circuito"])
def test_la_pista_se_puede_recorrer_sin_atravesar_muros(ident):
    l = _lugar("carrera", ident)
    assert edificios.es_edificio(l) and edificios.es_pista(l)
    plano = plano_interior.fachada(l)
    circuito = plano.datos["circuito"]
    assert len(set(circuito)) == 4
    assert circuito == [(p["x"], p["y"]) for p in plano.puntos[1:5]]
    assert plano.puntos[1]["id"] == "meta"
    for (x, y), (u, v) in zip(circuito, circuito[1:] + circuito[:1]):
        assert all(plano.transitable(x + (u-x)*i/100, y + (v-y)*i/100) for i in range(101))
    assert not plano.transitable(50, 50)


def test_casa_con_puerta_puntos_y_retorno_a_la_calle(robot):
    p, _ = preparar(robot)
    l = p.lugares["casa_abuela"]
    p.j.x, p.j.y = l.x, l.y
    p.cfg["movimiento"] = "brujula"
    exterior = p.mundo, p.pos(), p.j.dinero
    s = abrir(p, l)
    assert s.mundo.plano is s.plano and s.plano.datos["fachada"]
    assert s._dependiente_fisico is None and s.xy == s.plano.entrada
    recorrer(robot, s, elegir(robot, s, "dormitorio"))
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is s and "Dormitorio" in robot.dicho()
    recorrer(robot, s, elegir(robot, s, "puerta"))
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and (p.mundo, p.pos(), p.j.dinero) == exterior


def test_tienda_con_plano_propio_y_plano_invalido_no_se_suplantan(robot):
    p, _ = preparar(robot)
    l = p.lugares["tienda_paco"]
    p.j.x, p.j.y = l.x, l.y
    p.cfg["horarios"] = "nada"
    assert not p.sis.interiores_fisicos.plano(l).datos.get("fachada")
    p.datos = dict(p.datos, interiores_fisicos=[{"mapa": l.mapa, "lugar": l.id}])
    s = abrir(p, l)
    assert s.plano is None and s.mundo.plano is None
