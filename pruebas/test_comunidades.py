"""La dirección, la mesa y cada acto usan el juego local y la identidad actuales."""
import copy
from urllib.parse import urlsplit

import pygame
import pytest

from juego import ciclo_vida as C, comunidades as CO, comunidades_datos as CD, menus_lugar, mundo
from juego.menus import Menu
from pruebas.test_184_epocas import _partida, _a_new_calder, _a_puerto_bravo


def partida(robot):
    p = _partida(robot, vida_comunidades=True, horarios="nada", vida_iglesias=True,
                 permitir_trucos=False, estres="fuerte", mundo_se_abre=False)
    p.reloj = 720.
    p.j.dinero = 200
    return p


def fila(p, prefijo):
    m = p.app.pila[-1]
    assert isinstance(m, Menu)
    opciones = [o for o in m.opciones if o.texto.startswith(prefijo)]
    assert len(opciones) == 1, [o.texto for o in m.opciones]
    return opciones[0]


def elegir(robot, prefijo):
    p = robot.p
    o = fila(p, prefijo)
    p.app.pila[-1].i = p.app.pila[-1].opciones.index(o)
    robot.tecla(pygame.K_RETURN)


def entrar(p, ident):
    l = p.lugares[ident]
    assert l.mapa == p.mundo.id
    p.j.x, p.j.y = l.x, l.y
    menus_lugar.lugar(p, l)
    return l


def test_sedes_en_ambas_epocas_y_sin_trasladar_las_ausentes():
    d = mundo.cargar_datos(traducir=False)
    fichas = list(CD.fichas(d))
    assert {r["id"] for r in fichas} == set(CO.LECTURAS)
    assert len(list(CO.LECTURAS)) == 7
    for clave, mapa in (("presente", "puerto_bravo"), ("pasado", "new_calder")):
        sitios = next(m["lugares"] for m in d["mapas"] if m["id"] == mapa)
        for r in fichas:
            assert sum(l["id"] == r[clave] for l in sitios) == 1
            if r["id"] != "cristiana":
                assert r[clave] in d["solo_sin_conexion"]["lugares"]
    sin_historia = {"comunidades": fichas, "mapas": [{"id": "puerto_bravo", "lugares": []}],
                    "sedes_comunitarias": d["sedes_comunitarias"]}
    CD.instalar(sin_historia)
    CD.instalar(sin_historia)
    sitios = sin_historia["mapas"][0]["lugares"]
    assert len(sitios) == 6 and all(l["id"].startswith("pb_com_") for l in sitios)


def test_directorio_gps_y_lectura_solo_con_confirmacion(robot, monkeypatch):
    p = partida(robot)
    direcciones = []
    monkeypatch.setattr(CO.webbrowser, "open_new_tab", lambda u: direcciones.append(u))
    assert CO.menu_comunidades(p)
    l = p.lugares["pb_com_musulmana"]
    inicio = p.pos()
    elegir(robot, l.nombre)
    elegir(robot, "Marcar ")
    assert p.pos() == inicio and p.gps["dest"] == (l.x, l.y)
    assert not any(o.texto.startswith("Colaborar") for o in p.app.pila[-1].opciones)
    elegir(robot, "Lectura en internet")
    vieja = fila(p, "Abrir la página externa").accion
    elegir(robot, "Cancelar")
    vieja()
    assert not direcciones
    elegir(robot, "Lectura en internet")
    assert "https://quran.com/" in p.app.pila[-1].titulo
    elegir(robot, "Abrir la página externa")
    assert direcciones == ["https://quran.com/"]
    assert "No se pudo abrir" in robot.dicho()


def test_direcciones_fijas_y_sin_datos_personales():
    assert {urlsplit(u).hostname for u in CO.LECTURAS.values()} == {
        "www.biblegateway.com", "www.sefaria.org", "quran.com", "heritage.iitk.ac.in",
        "suttacentral.net", "www.gutenberg.org", "humanists.international"}
    for u in CO.LECTURAS.values():
        partes = urlsplit(u)
        assert partes.scheme == "https" and not partes.query and not partes.username and not partes.fragment
    with pytest.raises(TypeError):
        CO.LECTURAS["cultural"] = "https://example.invalid/"


def test_visita_real_y_fiesta_independientes_se_guardan(robot):
    p = partida(robot)
    p.dia = 1
    p.mv()["estres"] = 85.
    entrar(p, "pb_com_musulmana")
    fila(p, "Apoyo emocional gratuito")
    elegir(robot, "Actividades y celebraciones")
    hacer = fila(p, "Colaborar en el comedor").accion
    hora, saldo = p.reloj, p.j.dinero
    hacer()
    hacer()
    assert p.reloj == pytest.approx(hora + 45) and p.mv()["estres"] < 85.
    elegir(robot, "Encuentro de Eid")
    assert p.reloj == pytest.approx(hora + 135) and p.j.dinero == saldo
    visitas = C.cuerpo(p)["visitas_comunitarias"]["presente"]["musulmana"]
    assert visitas == {"visita": 1, "fiesta": 1}
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    assert C.cuerpo(robot.p)["visitas_comunitarias"]["presente"]["musulmana"] == visitas


def test_pasado_deja_un_programa_en_el_archivo_sin_gastar_la_visita_actual(robot):
    p = partida(robot)
    _a_new_calder(p)
    p.dia, p.reloj = 5, 720.
    entrar(p, "nc_com_judia")
    elegir(robot, "Actividades y celebraciones")
    elegir(robot, "Encuentro de Janucá")
    assert p.j.comunidad.bienestar["fiestas_1929"]["judia"] == 5
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    _a_puerto_bravo(p)
    p.dia, p.reloj = 5, 720.
    entrar(p, "pb_com_judia")
    elegir(robot, "Actividades y celebraciones")
    assert "1929" in fila(p, "El archivo del barrio").texto
    assert fila(p, "Encuentro de Janucá").accion is not None


def test_sin_participacion_si_se_interrumpe_o_no_estamos_ahi(robot, monkeypatch):
    p = partida(robot)
    p.dia = 1
    entrar(p, "pb_com_humanista")
    elegir(robot, "Actividades y celebraciones")
    hacer = fila(p, "Ayudar en la red").accion
    p.mv()["estres"] = 85.
    with monkeypatch.context() as m:
        m.setattr(p, "pasar_horas", lambda h: p.eventos.emitir("tiempo", minutos=5., dt=0.))
        hacer()
    p.j.x += 80
    hacer()
    assert p.mv()["estres"] == 85. and p.reloj == 720.
    assert not C.cuerpo(p)["visitas_comunitarias"]["presente"]["humanista"]
    assert not any(o.texto.startswith("Feria de ciencia y solidaridad,") for o in p.app.pila[-1].opciones)


def test_restaurante_real_pedido_rechazado_y_consumo_sin_doble_cobro(robot):
    p = partida(robot)
    p.cfg["vida_realista"] = True
    p.j.hambre = 80.
    p.j.dinero = 0
    l = entrar(p, "bar_gaviota")
    elegir(robot, "Mesa comunitaria")
    for prefijo in ("Guiso halal", "Sopa kosher", "Pimientos vegetarianos", "Arroz vegano", "Pescado al horno"):
        assert fila(p, prefijo).ayuda
    elegir(robot, "Arroz vegano")
    assert p.j.hambre == 80. and not p.j.dinero
    p.j.dinero = 200
    elegir(robot, "Mesa comunitaria")
    comprar = fila(p, "Arroz vegano").accion
    coste = int(5 * p.mercado("comida", l.id))
    comprar()
    comprar()
    assert p.j.hambre < 80. and p.j.dinero == 200 - coste


def test_interruptor_y_pedido_caducado(robot):
    p = partida(robot)
    entrar(p, "pb_com_cultural")
    elegir(robot, "Mesa comunitaria")
    comprar = fila(p, "Sopa kosher").accion
    saldo = p.j.dinero
    p.cfg["vida_comunidades"] = False
    comprar()
    assert p.j.dinero == saldo and not CO.menu_comunidades(p)
    robot.tecla(pygame.K_ESCAPE)
    assert not any(o.texto == "Mesa comunitaria" for o in p.app.pila[-1].opciones)
