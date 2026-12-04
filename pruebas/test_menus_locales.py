"""Los servicios originales sobreviven a las ampliaciones y a volver al local."""
import pygame
import pytest

from juego import menus_juego, combate_interiores as CI
from juego.menus import Menu, Opcion, ampliar_menu
from pruebas.test_182_vida_protagonista import _partida, _ir


@pytest.mark.parametrize("lugar,prefijo", [
    ("ropa_pb", "La peluquería de Modas Carmela: cortarte el pelo"),
    ("tienda_playa", "Tinta de Mar, en el Bazar Las Olas: hacerte un tatuaje"),
])
def test_servicios_nativos_siguen_tras_refrescar_y_volver(robot, lugar, prefijo):
    p = _partida(robot)
    l = _ir(robot, p, lugar)
    menus_juego.lugar(p, l)
    m = p.app.pila[-1]
    assert isinstance(m, Menu)
    for _ in range(3):
        m.refrescar(False)
        CI.con_menu(p, l, m)
        assert sum(o.texto.startswith(prefijo) for o in m.opciones) == 1
        assert sum(o.texto == "Combatir dentro del edificio" for o in m.opciones) == 1
    m.i = next(n for n, o in enumerate(m.opciones) if o.texto.startswith(prefijo))
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is not m
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is m
    assert sum(o.texto.startswith(prefijo) for o in m.opciones) == 1


def test_fuente_dinamica_conserva_su_estado_y_servicios_añadidos(robot):
    p = _partida(robot)
    estado = {"n": 1}
    elegidas = []
    m = Menu(p.app, "Proveedor", lambda: [Opcion(str(estado["n"]), lambda: elegidas.append(estado["n"]))])
    p.app.abrir(m)
    servicio = Opcion("Servicio original", lambda: elegidas.append("original"))
    m.opciones.insert(0, servicio)
    ampliar_menu(m, "extra", lambda: [Opcion("Otra actividad", lambda: elegidas.append("extra"))])
    estado["n"] = 2
    m.refrescar(False)
    ampliar_menu(m, "extra", lambda: [Opcion("No debe duplicar")])
    assert [o.texto for o in m.opciones].count("Servicio original") == 1
    assert [o.texto for o in m.opciones].count("Otra actividad") == 1
    assert "2" in [o.texto for o in m.opciones] and "1" not in [o.texto for o in m.opciones]
    next(o for o in m.opciones if o.texto == "2").accion()
    next(o for o in m.opciones if o.texto == "Servicio original").accion()
    assert elegidas == [2, "original"]


@pytest.mark.parametrize("adultos", [False, True])
def test_persona_social_conserva_posicion_y_accion_con_varias_ampliaciones(robot, adultos):
    p = robot.nueva_partida()
    p.cfg["adultos"], p.cfg["pareja_familiar"] = adultos, True
    l = p.lugares["chiringuito"]
    p.teletransportar(l.x, l.y)
    menus_juego.lugar(p, l)
    m = p.app.pila[-1]
    ampliar_menu(m, "actividades_adicionales", lambda: [Opcion("Actividad " + str(n)) for n in range(5)])
    for _ in range(3):
        m.refrescar(False)
        textos = [o.texto for o in m.opciones]
        assert sum(t.startswith("Lucía está aquí") for t in textos) == 1
        if adultos:
            assert textos[0].startswith("Lucía está aquí")
        else:
            assert not textos[0].startswith("Lucía")
            assert any(t.startswith("Lucía está aquí") for t in textos[-4:])
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith("Lucía está aquí"))
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1].titulo == "Lucía"


@pytest.mark.parametrize("idioma", ["es", "en"])
@pytest.mark.parametrize("ident,clave,tarifa,precio_base,texto_es,texto_en", [
    ("pizzeria", "invitado", "invitar_acompanante", 12,
     "Invitar a {nombre} a tomar algo: {precio} euros", "Buy {nombre} a drink: {precio} euros"),
    ("loteria_pb", "decimo", "regalo_decimo", 20,
     "Regalarle un décimo a {nombre}: {precio} euros", "Give {nombre} a lottery ticket: {precio} euros"),
])
def test_detalle_del_acompanante_es_unico_en_el_menu_real(robot, monkeypatch, idioma, ident, clave, tarifa, precio_base, texto_es, texto_en):
    from juego import i18n, sistemas
    from pruebas.test_174_foro2 import _con_adultos

    p = _con_adultos(robot)
    p.reloj = 12 * 60
    pers = p.persona_social("lucia")
    assert sistemas.empezar_paseo(p, pers)
    a = p.acompanante
    p.j.dinero = 100
    l = _ir(robot, p, ident)
    anterior = dict(i18n._estado)
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", idioma)
    try:
        # Estas opciones se traducen al crearse; restaura el catálogo al acabar.
        assert i18n.cargar() == idioma
        precio = p.precio(tarifa, precio_base)
        texto = (texto_es if idioma == "es" else texto_en).format(nombre=a["nombre"], precio=precio)
        assert i18n.tr(texto_es).format(nombre=a["nombre"], precio=precio) == texto
        menus_juego.lugar(p, l)
        m = p.app.pila[-1]
        assert isinstance(m, Menu) and p.acompanante is a and p.j.veh is None
        nativa = i18n.tr("Trabajar repartiendo pizzas") if ident == "pizzeria" else i18n.tr(
            "Comprar un boleto al azar: {precio} euros").format(precio=p.precio("boleto_loteria", 10))

        def unica():
            filas = [o for o in m.opciones if o.texto == texto]
            assert len(filas) == 1, [o.texto for o in m.opciones]
            o = filas[0]
            assert callable(o.accion) and o.ayuda
            assert sum(q.accion is o.accion for q in m.opciones) == 1
            assert sum(q.texto == nativa for q in m.opciones) == 1
            return o

        unica()
        for _ in range(3):
            m.refrescar(False)
            CI.con_menu(p, l, m)
            unica()
        puntos = a["puntos"]
        m.i = m.opciones.index(unica())
        robot.tecla(pygame.K_RETURN)
        assert p.app.pila[-1] is m
        assert p.j.dinero == 100 - precio and a["puntos"] == puntos + 2
        assert a["detalles"].count(clave) == 1
        m.refrescar(False)
        unica()
        robot.tecla(pygame.K_ESCAPE)
        assert p.app.pila[-1] is p
        menus_juego.lugar(p, l)
        m = p.app.pila[-1]
        assert isinstance(m, Menu) and p.acompanante is a
        dinero, puntos = p.j.dinero, a["puntos"]
        m.i = m.opciones.index(unica())
        robot.tecla(pygame.K_RETURN)
        assert p.j.dinero == dinero and a["puntos"] == puntos
        assert a["detalles"].count(clave) == 1
        assert i18n.tr("Ya has tenido ese detalle en este paseo.") in robot.dicho()
    finally:
        i18n._estado.clear()
        i18n._estado.update(anterior)
