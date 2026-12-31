"""Los servicios de un local y sus opciones cambiantes al abrir y volver."""
from types import SimpleNamespace

import pygame

from juego import bolsa, menus_constructor, menus_imperio, menus_juego, menus_mejoras
from juego.menus import Menu, Opcion, ampliar_menu
from pruebas.test_182_vida_protagonista import _ir, _partida


def textos(menu):
    return [o.texto for o in menu.opciones]


def test_dos_fuentes_intermedias_y_servicios_que_caducan():
    estado = {"precio": 3, "firma": True, "venta": True}
    menu = Menu(SimpleNamespace(), "Local", lambda: [Opcion(str(estado["precio"])), Opcion("Salir")])
    ampliar_menu(menu, "venta", lambda: [Opcion("Vender")] if estado["venta"] else [])
    menus_mejoras._insertar(menu, [], lambda: [Opcion("Firmar")] if estado["firma"] else [])
    menus_mejoras._insertar(menu, [Opcion("Consultar")])
    ampliar_menu(menu, "servicios", lambda: [Opcion("Hablar")])
    ampliar_menu(menu, "venta", lambda: [Opcion("Duplicado")])
    assert textos(menu) == ["3", "Vender", "Firmar", "Consultar", "Hablar", "Salir"]
    estado.update(precio=7, firma=False, venta=False)
    menu.refrescar(False)
    assert textos(menu) == ["7", "Consultar", "Hablar", "Salir"]
    estado["firma"] = True
    menu.refrescar(False)
    assert textos(menu) == ["7", "Firmar", "Consultar", "Hablar", "Salir"]


def test_una_mejora_compartida_no_oculta_las_demas_ni_las_firmas():
    elegidas = []
    propia = Opcion("Ficha", lambda: elegidas.append(1))
    otra = Opcion("Ficha", lambda: elegidas.append(2))
    cambiantes = [propia, Opcion("Firmar")]
    menu = Menu(SimpleNamespace(), "Juzgado", lambda: [propia, Opcion("Salir")])
    menus_mejoras._insertar(menu, [propia, otra], lambda: cambiantes)
    assert textos(menu) == ["Ficha", "Ficha", "Firmar", "Salir"]
    menu.opciones[0].accion()
    menu.opciones[1].accion()
    assert elegidas == [1, 2]
    cambiantes.clear()
    menu.refrescar(False)
    assert textos(menu) == ["Ficha", "Ficha", "Salir"]
    cambiantes.extend([otra, Opcion("Consultar")])
    menu.refrescar(False)
    assert textos(menu) == ["Ficha", "Ficha", "Consultar", "Salir"]


def test_un_sabotaje_compartido_no_oculta_el_otro_camion_ni_el_local(monkeypatch):
    elegidas = []
    p = SimpleNamespace(imp_motivo=lambda: "", de_servicio=lambda: False,
                        sabotear_camion=lambda l, ident: elegidas.append(ident))
    lugar = SimpleNamespace(id="tienda", tipo="tienda")
    empresas = [{"id": "a", "nombre": "A"}, {"id": "b", "nombre": "B"}]
    monkeypatch.setattr(menus_imperio.venta_lugares, "es_tuyo", lambda p, l: False)
    monkeypatch.setattr(bolsa, "con_camiones_en", lambda ident: empresas)
    monkeypatch.setattr(bolsa, "duenas_de", lambda ident: empresas[:1])
    primera = "Sabotear un camión de A"
    filas = [Opcion(primera, lambda: elegidas.append("original")), Opcion("Salir")]
    menu = Menu(SimpleNamespace(), "Tienda", filas)
    menus_imperio.opciones_lugar(p, lugar, menu)
    esperadas = [primera, "Sabotear un camión de B", "Destrozar el local, que es de A", "Salir"]
    assert textos(menu) == esperadas
    menu.opciones[0].accion()
    menu.opciones[1].accion()
    filas.pop(0)
    menu.refrescar(False)
    assert textos(menu) == esperadas
    menu.opciones[0].accion()
    assert elegidas == ["original", "b", "a"]


def test_la_fuente_de_san_lucero_se_ofrece_una_sola_vez_en_el_ayuntamiento(robot):
    p = _partida(robot, vida_realista=True, politica_municipal="efectos", alcaldia="todo")
    lugar = _ir(robot, p, "sl_fuente")
    assert p.alc_es_despacho(lugar) and p.tiene_fuente(lugar)
    menus_juego.lugar(p, lugar)
    menu = p.app.pila[-1]
    assert isinstance(menu, Menu) and any("El ayuntamiento de" in t for t in textos(menu))
    fila = "Beber agua de la fuente"
    assert textos(menu).count(fila) == 1
    menu.refrescar(False)
    assert textos(menu).count(fila) == 1
    p.j.sed = 60
    menu.i = textos(menu).index(fila)
    robot.tecla(pygame.K_RETURN)
    assert p.j.sed < 60 and p.app.pila[-1] is menu


def test_servicios_insertados_antes_de_ampliar_y_retirados():
    elegidas = []
    menu = Menu(SimpleNamespace(), "Local", lambda: [Opcion("A"), Opcion("B")])
    uno = Opcion("Ficha", lambda: elegidas.append(1))
    dos = Opcion("Ficha", lambda: elegidas.append(2))
    menu.opciones.insert(0, uno)
    menu.opciones.insert(2, dos)
    menus_mejoras._insertar(menu, [Opcion("Consultar")])
    ampliar_menu(menu, "extra", lambda: [Opcion("Otra actividad")])
    for _ in range(3):
        menu.refrescar(False)
        assert textos(menu) == ["Ficha", "A", "Ficha", "B", "Consultar", "Otra actividad", "Volver"]
    menu.opciones[0].accion()
    menu.opciones[2].accion()
    assert elegidas == [1, 2]
    menu.opciones.remove(uno)
    menu.opciones[0] = Opcion("Sustitución temporal")
    menu.refrescar(False)
    assert textos(menu) == ["A", "Ficha", "B", "Consultar", "Otra actividad", "Volver"]
    assert menu.opciones[1] is dos


def test_cuando_la_fuente_incorpora_un_servicio_no_se_duplica_ni_reaparece():
    filas = [Opcion("Mostrador")]
    menu = Menu(SimpleNamespace(), "Local", filas)
    servicio = Opcion("Encargo", lambda: None)
    menu.opciones.insert(-1, servicio)
    ampliar_menu(menu, "otra", lambda: [Opcion("Consulta")])
    filas.append(servicio)
    menu.refrescar(False)
    assert textos(menu) == ["Mostrador", "Encargo", "Consulta", "Volver"]
    filas.remove(servicio)
    menu.refrescar(False)
    assert textos(menu) == ["Mostrador", "Consulta", "Volver"]


def test_obra_conserva_inserciones_sin_rescatar_servicios_caducados(monkeypatch):
    lugar = SimpleNamespace(id="obra", d={"constructor": "parcela"})
    p = SimpleNamespace(j=SimpleNamespace(propiedades={lugar.id}))
    monkeypatch.setattr(menus_constructor.C, "es_edificio", lambda l: True)
    monkeypatch.setattr(menus_constructor.C, "proyecto", lambda p, pid: {})
    monkeypatch.setattr(menus_constructor.C, "puede_esconderse", lambda p, l: False)
    filas = [Opcion("Servicio temporal"), Opcion("Salir")]
    menu = Menu(SimpleNamespace(), "Obra", filas)
    menu.opciones[-1:-1] = [Opcion("Fuente"), Opcion("Peluquería")]
    filas.pop(0)
    menus_constructor.opciones_lugar(p, lugar, menu)
    ampliar_menu(menu, "compras", lambda: [Opcion("Comprar")])
    for _ in range(2):
        menu.refrescar(False)
        assert textos(menu) == ["Tu obra: estado, averías, seguro, reformas y nombre", "Comprar",
                                "Fuente", "Peluquería", "Salir"]


def test_casino_conserva_los_servicios_al_volver_de_las_fichas(robot):
    p = _partida(robot, consecuencias="normal", impuestos_facturas=True)
    p.reloj = 20 * 60
    lugar = _ir(robot, p, "casino")
    menus_juego.lugar(p, lugar)
    menu = p.app.pila[-1]
    assert isinstance(menu, Menu)
    for fila, titulo in (("Blanquear dinero en fichas", "Blanquear en fichas"),
                         ("Hablar con el gestor discreto", "El gestor")):
        assert textos(menu).count(fila) == 1
        menu.i = textos(menu).index(fila)
        robot.tecla(pygame.K_RETURN)
        assert p.app.pila[-1].titulo.startswith(titulo)
        robot.tecla(pygame.K_ESCAPE)
        assert p.app.pila[-1] is menu
        assert textos(menu).count(fila) == 1
