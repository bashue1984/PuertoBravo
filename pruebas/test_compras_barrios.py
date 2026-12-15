"""De la puerta de cada barrio a su caja. Cada cliente conserva su propio coche."""
from collections import Counter

import pygame
import pytest

from juego import i18n, mundo
from pruebas.test_clientes_panaderias import barrio, _ida_y_vuelta
from pruebas.test_interiores_fisicos import abrir, caminar, elegir


COMPRAS = (
    ("cliente_veinticuatro_1", "tienda_centro", "sedan"),
    ("cliente_central_1", "mercado_pb", "utilitario"),
    ("cliente_campus_1", "sl_super", "utilitario"),
    ("cliente_abastos_1", "sl_mercado", "sedan"),
    ("cliente_economato_1", "mf_economato", "utilitario"),
    ("cliente_la_red_1", "cb_tienda", "utilitario"),
    ("cliente_montana_1", "ff_tienda", "sedan"),
    ("cliente_anselma_1", "vs_tienda", "utilitario"),
    ("cliente_pemberton_1", "nc_almacenes", "nc_berlina"),
)


@pytest.mark.parametrize("local", [lugar for _, lugar, _ in COMPRAS])
def test_cada_pasillo_tiene_un_solo_estante_y_se_puede_comprar_y_salir(robot, local):
    p, l = barrio(robot, local)
    exterior, dinero = p.pos(), p.j.dinero
    assert p.mundo.lugares[local] is l and p.sis.comercio_local.negocio(l) is None
    s = abrir(robot, p, l)
    assert s.plano.datos["lugar"] == local and s.plano.datos["mapa"] == p.mundo.id
    assert s._dependiente_fisico in s.gente and s.xy == s.plano.entrada
    estantes = [o for o in s.plano.puntos if o["tipo"] == "estante"]
    surtido = {a["id"]: productos for a, productos in p.surtido(l)}
    assert "panaderia" in surtido
    asignados = Counter(k for o in estantes for k in o["pasillos"] if k in surtido)
    assert asignados == Counter(surtido.keys())
    for o in estantes:
        assert any(k in surtido for k in o["pasillos"])
        caminar(robot, s, (o["x"], o["y"]))
        robot.tecla(pygame.K_RETURN)
        if "panaderia" in o["pasillos"]:
            pan = surtido["panaderia"][0]
            elegir(robot, pan["nombre"] + ":")
        robot.tecla(pygame.K_ESCAPE)
        assert p.app.pila[-1] is s and p.j.dinero == dinero and not p.j.encima
    caminar(robot, s, (s.plano.mostrador["x"], s.plano.mostrador["y"]))
    precio = p.precio_producto(l, pan)
    robot.tecla(pygame.K_RETURN)
    repetir = elegir(robot, "Pagar el pedido")
    repetir()
    assert p.j.dinero == dinero - precio and p.j.encima == [p._lote_de(pan)]
    caminar(robot, s, s.plano.entrada)
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and p.pos() == exterior


@pytest.mark.parametrize("caso", COMPRAS, ids=[lugar for _, lugar, _ in COMPRAS])
def test_cliente_conduce_hasta_el_comercio_paga_y_recupera_su_propio_coche(robot, caso):
    _ida_y_vuelta(robot, caso)


def test_limite_por_mapa_pero_identidad_unica_en_todas_las_epocas(robot):
    p, _ = barrio(robot, "tienda_centro")
    s = p.sis.rutinas_vehiculos
    filas = s.definiciones()
    assert {ident for ident, _, _ in COMPRAS} <= {d["id"] for d in filas}
    ciudad = next(d for d in filas if d["lugar"] == "tienda_centro")
    pasado = next(d for d in filas if d["lugar"] == "nc_almacenes")
    extras = [dict(ciudad, id="local_" + str(i)) for i in range(5)]
    p.datos["rutinas_vehiculos"] = [dict(ciudad, mapa=[]), *extras, pasado]
    assert s.definiciones() == extras[:4] + [pasado]
    assert s.definiciones("new_calder") == [pasado]
    # Un mod que repite un ID de otro mapa no puede apropiarse de su coche.
    p.datos["rutinas_vehiculos"].append(dict(ciudad, id=pasado["id"]))
    assert s.definiciones() == extras[:4]
    assert not s.definiciones("new_calder")


def test_nombres_del_interior_clientela_y_muebles_tienen_ingles():
    datos = mundo.cargar_datos(con_mods=True, traducir=False)
    catalogo = dict(i18n.catalogo("en"))
    catalogo.update(i18n._textos_de_mods("en", catalogo))
    for ident, local, _ in COMPRAS:
        d, = [o for o in datos["interiores_fisicos"] if o["lugar"] == local]
        r, = [o for o in datos["rutinas_vehiculos"] if o["id"] == ident]
        assert r["lugar"] == local and d["mapa"] == r["mapa"]
        nombres = [d["personal"], d["nombre"], r["nombre"]]
        nombres.extend(o["nombre"] for o in d["obstaculos"] + d["puntos"])
        for original in nombres:
            assert catalogo[original] and catalogo[original] != original
