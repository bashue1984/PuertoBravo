"""El mercado local conecta el yacimiento, la fábrica, el comercio y el inventario."""
import json

import pygame

from pruebas.test_clientes_panaderias import barrio
from pruebas.test_interiores_fisicos import abrir, caminar

from juego import almacen_industrial as A, industrias as I, redes_urbanas as R, servicios_urbanos as S
from juego import menus_industrias as MI, vestuario, joyeria, produccion_alimentos as PA, redes_epocas
from juego.entidades import Jugador
from juego import recursos_mineros as M, reservas_locales as RL, menus_lugar
from pruebas.test_182_trucos import _partida, _poner
from pruebas.ayudas import partida, elegir


def test_diamante_de_la_mina_al_joyero_y_reventa(robot):
    p = partida(robot, dinero=50000, joyeria="normal")
    d = I.catalogo(p)["sortija"]
    assert I.comprar_planta(p, d)
    st = A.existencias(p)
    p.j.x, p.j.y = R.punto(p, "pozo_mina")
    assert M.trabajar(p, RL.catalogo(p)["oro"])
    assert "Faltan" in I.producir(p, d)
    assert st == {"oro": 1}
    assert M.trabajar(p, RL.catalogo(p)["diamante"])
    assert I.producir(p, d)
    assert st["sortija"] == 1
    antes = p.j.dinero
    assert I.distribuir(p, d)
    assert I.disponibles(p, d) == 2
    assert p.j.dinero == antes + I.precio(d)
    MI.tienda(p, "joyas")[0].accion()
    elegir(robot, "Sortija de oro")
    assert I.disponibles(p, d) == 1
    pieza = joyeria.estado(p)["piezas"][-1]
    assert pieza["piedra"]["tallada"] and pieza["cert"] and pieza["metal"] == "oro"
    assert st["oro"] == st["diamante"] == 0
    copia = Jugador()
    copia.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert copia.redes.datos == p.j.redes.datos


def test_contrato_encadenado_no_repite_y_sin_luz_no_cobra(robot):
    p = partida(robot, dinero=50000)
    cat = I.catalogo(p)
    st = A.existencias(p)
    st["fibra"] = 6
    for k in ("tela", "vaqueros"):
        assert I.comprar_planta(p, cat[k])
        I.contratar(p, cat[k], k == "vaqueros")
    dinero = p.j.dinero
    R.averias(p)[:] = ["linea"]
    S.dia(p)
    assert p.j.dinero == dinero and st["fibra"] == 6
    p.dia += 1
    S.dia(p)
    assert st["fibra"] == 4 and st["tela"] == 3
    assert I.disponibles(p, cat["vaqueros"]) == 6
    total = dinero + 3 * I.precio(cat["vaqueros"]) - 2 * I.SALARIO
    assert p.j.dinero == total
    S.dia(p)
    assert st["fibra"] == 4 and p.j.dinero == total
    MI.tienda(p, "todo")[0].accion()
    elegir(robot, "Vaqueros y camiseta")
    assert vestuario.es_tuyo(p, "prenda", cat["vaqueros"]["nombre"])
    assert I.disponibles(p, cat["vaqueros"]) == 5


def test_jugueteria_menus_y_almacen(robot):
    p = partida(robot, dinero=50000)
    p.j.x, p.j.y = R.punto(p, "jugueteria")
    A.existencias(p)["madera"] = 1
    S.abrir(p)
    for paso in ("Fábricas y tiendas locales", "Fábrica de juguetes", "Comprar el taller", "Peonza", "Producir", "Retirar una unidad"):
        elegir(robot, paso)
    assert R.cuenta(p)["compras"]["peonza"] == 1
    assert A.existencias(p)["peonza"] == 4
    assert I.usar(p, I.catalogo(p)["peonza"])


def test_modo_adulto_y_golosinas_sin_afectar_pintura_de_obra(robot):
    p = partida(robot, dinero=50000, adultos=False)
    assert "pintura_dulce" not in I.catalogo(p)
    assert not MI.tienda(p, "intimos")
    p.cfg["adultos"] = True
    d = I.catalogo(p)["pintura_dulce"]
    I.adquirir(p, d)
    assert R.cuenta(p)["compras"]["pintura_dulce"] == 1
    p.cfg["adultos"] = False
    assert not I.usar(p, d) and not I.adquirir(p, d)
    p.cfg["adultos"] = True
    assert I.usar(p, d) and not I.usar(p, d)
    I.adquirir(p, I.catalogo(p)["aceite"])
    assert p.j.intimos["aceite"] == 1
    p.j.x, p.j.y = R.punto(p, "burdel")
    MI.opcion(p).accion()
    elegir(robot, "Burdel")
    elegir(robot, "Entrar en el salón privado")
    assert any("compañía" in o.texto or "Tienda discreta" in o.texto for o in p.app.pila[-1].opciones)


def test_fabrica_de_comida_con_personal_y_turno_diario(robot):
    p = partida(robot, dinero=50000)
    p.j.x, p.j.y = R.punto(p, "f_chocolate")
    PA.opcion(p).accion()
    elegir(robot, "Fábrica de chocolate")
    elegir(robot, "Comprar por")
    elegir(robot, "Contratar para abastecer")
    antes = p.j.dinero
    p.dia_nuevo(p.dia + 1)
    f = PA._propias(p)["f_chocolate"]
    assert f["tandas"] == 1 and p.j.dinero > antes
    PA.jornada(p)
    assert f["tandas"] == 1


def test_talleres_de_epoca_sin_mover_el_mapa(robot):
    p = partida(robot, dinero=50000)
    assert "robot" not in I.catalogo(p, 1912) and "robot" in I.catalogo(p, 2100)
    assert "tela" not in I.catalogo(p, -12000)
    antes = p.dia, p.reloj, p.pos()
    A.existencias(p, 1912)["madera"] = 2
    opciones = redes_epocas.opciones(p, 1912, lambda: True)
    next(o for o in opciones if "Talleres y mercado" in o.texto).accion()
    for paso in ("Fábrica de juguetes", "Comprar el taller", "Peonza", "Producir"):
        elegir(robot, paso)
    assert "peonza" not in A.existencias(p)
    assert A.existencias(p, 1912)["peonza"] == 5
    assert antes == (p.dia, p.reloj, p.pos())


def test_minas_combustible_infinito_y_sin_venta_involuntaria(robot):
    p = _partida(robot)
    _poner(p, "combustible_infinito")
    p.j.dinero = 10000
    d = I.catalogo(p)["acero"]
    assert I.comprar_planta(p, d)
    st = A.existencias(p)
    st.update(hierro=2, acero=3)
    I.contratar(p, d, True)
    I.jornada(p)
    assert st["acero"] == 3 and st["hierro"] == 0 and not st.get("carbon")
    assert I.disponibles(p, d) == 8


def test_pedidos_y_costes_de_confiteria_en_turno(robot):
    p = partida(robot, dinero=50000, adultos=True)
    d = I.catalogo(p)["chocolate_intimo"]
    assert I.comprar_planta(p, d)
    I.contratar(p, d, False)
    p.j.dinero = 31
    I.jornada(p)
    assert p.j.dinero == 31 and not A.existencias(p)
    p.dia += 1
    p.j.dinero += 1
    I.jornada(p)
    assert not p.j.dinero and A.existencias(p)["chocolate_intimo"] == 3
    assert "cacao_dulce" not in A.existencias(p)


def test_tienda_fisica_y_acceso_al_supermercado(robot):
    p = partida(robot, dinero=50000)
    p.j.x, p.j.y = R.punto(p, "bazar")
    MI.opcion(p).accion()
    for paso in ("Galería comercial", "Juguetería y librería", "Tren de madera"):
        elegir(robot, paso)
    d = I.catalogo(p)["tren"]
    assert I.disponibles(p, d) == 2
    l = next(x for x in p.lugares.values() if x.tipo == "tienda" and p.tipo_tienda(x))
    menus_lugar._tienda(p, l)
    elegir(robot, "Todos los departamentos locales")
    elegir(robot, "Tren de madera")
    assert I.disponibles(p, d) == 1 and R.cuenta(p)["compras"]["tren"] == 2


def test_mostrador_fisico_cobra_aparte_y_no_acepta_un_menu_cerrado(robot):
    p, l = barrio(robot, "sl_super")
    d = I.catalogo(p)["tren"]
    p.j.dinero = 125
    s = abrir(robot, p, l)
    caminar(robot, s, (s.plano.mostrador["x"], s.plano.mostrador["y"]))
    robot.tecla(pygame.K_RETURN)
    elegir(robot, "Todos los departamentos")
    fila = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Tren de madera"))
    fila.accion()
    assert p.j.dinero == 125 - d["precio"] and I.disponibles(p, d) == 2
    robot.tecla(pygame.K_ESCAPE)
    fila.accion()
    assert I.disponibles(p, d) == 2
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s
