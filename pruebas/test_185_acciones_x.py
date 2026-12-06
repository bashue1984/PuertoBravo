"""Las acciones con la X en un vehículo (1.8.5, issue 100): «con una grúa, al pararme junto a un coche y pulsar X casi
siempre dice que no hay ningún coche que enganchar, aunque esté ahí». La causa: el coche tenía que estar justo en la
línea de la grúa (de lado, a menos de 3 metros, fijo en el código), solo valían los aparcados y, si no había ninguno, no
se decía dónde estaba el más cercano. Igual con la camilla de la ambulancia y la manguera de los bomberos.

Ahora, con la opción Margen de las acciones con la X en un vehículo (amplio de serie, normal o estricto, como antes), la
grúa engancha a unos metros en cualquier dirección, coches aparcados, abandonados y parados en el tráfico (quien va
dentro se baja y protesta), con una lista si hay varios; y con la guía, si lo que buscas queda lejos, se dice a cuántos
metros y hacia dónde."""
import math

import pygame

from juego import config, vehiculos_calle as VC
from juego.entidades import Persona
from ayudas.menus import cambiar_opciones


def _partida(robot, **opciones):
    p = robot.nueva_partida()
    for k, v in dict(dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada", movimiento="brujula", piloto_gps=False),
                     **opciones).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.t_poblar = 1e9
    p.personas[:] = []
    for v in list(p.vehiculos):
        p.quitar_vehiculo(v)
    return p


def _dicho(robot, n):
    return " | ".join(robot.app.voz.registro[n:])


def _oir(p):
    sonados = []
    original = p.son

    def son(nombre, *a, **kw):
        sonados.append(nombre)
        return original(nombre, *a, **kw)
    p.son = son
    return sonados


def _al_volante(p, modelo):
    x, y = p.pos()
    v = p.crear_vehiculo(modelo, x, y, 0, None)
    v.cerrado = False
    p._subir(v, False, callar=True)
    v.dir, v.rumbo, v.vel = 0, 0.0, 0.0                          # mirando al norte: delante es y creciente, la derecha x creciente
    assert p.j.veh is v
    return v


def _quieto(robot, v, segundos):
    """Pasa el tiempo con el vehículo quieto donde está (el aviso del fuego pone el GPS y el camión echaría a andar)."""
    x, y = v.x, v.y
    for _ in range(int(segundos * 30)):
        v.x, v.y, v.vel = x, y, 0.0
        robot.frames(1)


def _coche(p, x, y, ia="aparcado", modelo="utilitario"):
    o = p.crear_vehiculo(modelo, x, y, 0, ia)
    o.vel = 0.0
    return o


# ============================================================================ la grúa
def test_la_grua_engancha_un_coche_al_lado_con_el_margen_de_serie(robot):
    p = _partida(robot)
    assert p.cfg["margen_x"] == "amplio" and p.cfg["guia_x"] is True
    g = _al_volante(p, "grua")
    o = _coche(p, g.x + 5, g.y + 1)                              # al lado, a 5 metros: antes no se enganchaba
    robot.tecla(pygame.K_x)
    assert g.remolque is o and o.remolcado_por is g


def test_con_el_margen_estricto_como_antes_y_la_guia_dice_donde(robot):
    p = _partida(robot, margen_x="estricto")
    g = _al_volante(p, "grua")
    o = _coche(p, g.x + 5, g.y)
    sonados = _oir(p)
    n = len(robot.app.voz.registro)
    robot.tecla(pygame.K_x)
    dicho = _dicho(robot, n)
    assert getattr(g, "remolque", None) is None
    assert "No llegas a ningún coche" in dicho and "5 metros" in dicho and "a la derecha" in dicho, dicho
    assert "aviso_coche" in sonados                              # y un toque que suena hacia allí
    o.x, o.y = g.x, g.y - 6                                      # justo detrás, como antes
    robot.tecla(pygame.K_x)
    assert g.remolque is o


def test_la_guia_dice_cuantos_metros_y_hacia_donde(robot):
    p = _partida(robot)
    g = _al_volante(p, "grua")
    _coche(p, g.x, g.y - 30)                                     # 30 metros detrás: fuera del alcance amplio
    n = len(robot.app.voz.registro)
    robot.tecla(pygame.K_x)
    dicho = _dicho(robot, n)
    assert getattr(g, "remolque", None) is None
    assert "30 metros" in dicho and "detrás" in dicho, dicho
    assert p.x_donde(g.x - 10, g.y + 10).endswith("delante a la izquierda")


def test_sin_la_guia_solo_dice_que_no_hay_nada(robot):
    p = _partida(robot, guia_x=False)
    g = _al_volante(p, "grua")
    _coche(p, g.x, g.y - 30)
    n = len(robot.app.voz.registro)
    robot.tecla(pygame.K_x)
    dicho = _dicho(robot, n)
    assert "No hay ningún coche que enganchar" in dicho and "30 metros" not in dicho, dicho
    p.cfg["margen_x"] = "estricto"
    robot.tecla(pygame.K_x)
    assert "Párate justo delante o detrás" in _dicho(robot, n) or "arrímate" in _dicho(robot, n)


def test_con_varios_coches_cerca_se_elige_de_una_lista(robot):
    p = _partida(robot)
    g = _al_volante(p, "grua")
    cerca = _coche(p, g.x, g.y + 6)
    lejos = _coche(p, g.x - 9, g.y, modelo="sedan")
    robot.tecla(pygame.K_x)
    m = robot.app.pila[-1]
    textos = [o.texto if isinstance(o.texto, str) else o.texto() for o in m.opciones]
    assert len(textos) == 3 and "delante" in textos[0] and "a la izquierda" in textos[1] and "metros" in textos[1], textos
    assert getattr(g, "remolque", None) is None
    m.i = 1
    robot.tecla(pygame.K_RETURN)
    assert g.remolque is lejos and getattr(cerca, "remolcado_por", None) is None and robot.app.pila[-1] is p


def test_con_el_margen_estricto_no_hay_lista_engancha_el_mas_cercano(robot):
    p = _partida(robot, margen_x="estricto")
    g = _al_volante(p, "grua")
    cerca = _coche(p, g.x, g.y + 5)
    _coche(p, g.x, g.y - 8)
    robot.tecla(pygame.K_x)
    assert g.remolque is cerca and robot.app.pila[-1] is p


def test_engancha_parados_en_el_trafico_y_abandonados_y_quien_va_dentro_protesta(robot):
    p = _partida(robot)
    g = _al_volante(p, "grua")
    o = _coche(p, g.x + 2, g.y + 6, ia="trafico")
    o.ocupado = True
    antes = len(p.personas)
    n = len(robot.app.voz.registro)
    robot.tecla(pygame.K_x)
    dicho = _dicho(robot, n)
    assert g.remolque is o and not o.ocupado and o.ia == "aparcado"
    assert len(p.personas) == antes + 1 and ("se baja" in dicho or "protestando" in dicho), dicho
    assert "Enganchas" in dicho or "enganchado" in dicho, dicho
    robot.tecla(pygame.K_x)                                      # lo suelta
    assert getattr(g, "remolque", None) is None
    tirado = _coche(p, g.x - 6, g.y, ia=None)                    # uno abandonado en la calle
    p.quitar_vehiculo(o)
    robot.tecla(pygame.K_x)
    assert g.remolque is tirado


def test_no_engancha_un_coche_en_marcha_ni_uno_de_la_policia(robot):
    p = _partida(robot)
    g = _al_volante(p, "grua")
    o = _coche(p, g.x, g.y + 6, ia="trafico")
    o.vel = 8.0
    pol = _coche(p, g.x + 4, g.y, ia="policia")
    robot.tecla(pygame.K_x)
    assert getattr(g, "remolque", None) is None and getattr(o, "remolcado_por", None) is None and getattr(pol, "remolcado_por", None) is None


def test_de_servicio_con_la_grua_dice_donde_esta_el_coche(robot):
    p = _partida(robot)
    g = _al_volante(p, "grua")
    p.alternar_trabajo()
    t = p.trabajo
    assert t and t["tipo"] == "grua"
    l = t["lugar"]
    g.x, g.y = l.x, l.y - 80                                     # lejos del coche que hay que recoger (o del averiado)
    n = len(robot.app.voz.registro)
    robot.tecla(pygame.K_x)
    dicho = _dicho(robot, n)
    assert "De servicio" in dicho and "metros" in dicho, dicho


# ============================================================================ la camilla de la ambulancia
def _en_ambulancia(p):
    v = _al_volante(p, "ambulancia")
    p.alternar_trabajo()
    assert p.trabajo["tipo"] == "ambulancia"
    return v


def test_la_camilla_lejos_del_herido_dice_donde_esta(robot):
    p = _partida(robot)
    v = _en_ambulancia(p)
    l = p.trabajo["lugar"]
    v.x, v.y = l.x, l.y - 60                                     # 60 metros al sur del herido: lo tiene delante
    n = len(robot.app.voz.registro)
    p.vc_tecla_x()
    dicho = _dicho(robot, n)
    assert "Aquí no hay ningún herido" in dicho and "60 metros" in dicho and "delante" in dicho, dicho
    assert p.trabajo.get("camilla") is None


def test_la_camilla_sale_con_margen_y_con_estricto_como_antes(robot):
    p = _partida(robot, margen_x="estricto")
    v = _en_ambulancia(p)
    t = p.trabajo
    l = t["lugar"]
    v.x, v.y = l.x + 24, l.y                                     # a 24 metros: antes no
    p.vc_tecla_x()
    assert t.get("camilla") is None
    p.cfg["margen_x"] = "amplio"
    v.vel = 1.5                                                  # sin estar del todo parada
    p.vc_tecla_x()
    assert t.get("camilla") == "fuera"


# ============================================================================ la manguera de los bomberos
def test_la_manguera_dice_donde_esta_el_fuego_y_llega_mas_lejos(robot):
    p = _partida(robot)
    camion = _al_volante(p, "bomberos")
    x, y = p.pos()
    f = p.vc_incendio(x - 60, y, "unos restos", 300)
    p.vc_bomberos = None
    n = len(robot.app.voz.registro)
    robot.tecla(pygame.K_x)
    dicho = _dicho(robot, n)
    assert p.vc_manguera and "fuego más cercano" in dicho and "60 metros" in dicho and "a la izquierda" in dicho, dicho
    robot.tecla(pygame.K_x)
    alcance = VC.AJ("manguera_alcance")
    f["x"] = x - (alcance + 6)                                   # algo más allá de lo de antes: con el margen amplio, llega
    robot.tecla(pygame.K_x)
    _quieto(robot, camion, 6)
    assert f not in p.vc_fuegos
    assert camion.agua < VC.AJ("manguera_agua")


def test_la_manguera_con_estricto_no_llega_como_antes(robot):
    p = _partida(robot, margen_x="estricto")
    camion = _al_volante(p, "bomberos")
    x, y = p.pos()
    f = p.vc_incendio(x - (VC.AJ("manguera_alcance") + 6), y, "unos restos", 300)
    p.vc_bomberos = None
    robot.tecla(pygame.K_x)
    _quieto(robot, camion, 6)
    assert f in p.vc_fuegos


# ============================================================================ la opción, el editor y los datos
def test_la_opcion_con_sus_grados_y_su_ayuda(robot):
    from juego import menus_juego
    assert config.POR_DEFECTO["margen_x"] == "amplio" and config.OPCIONES["margen_x"] == ["amplio", "normal", "estricto"]
    assert config.POR_DEFECTO["guia_x"] is True
    assert VC.margen_x({"margen_x": "estricto"}) == (1.0, 1.0)
    am, an = VC.margen_x({"margen_x": "amplio"}), VC.margen_x({"margen_x": "normal"})
    assert am[0] > an[0] > 1.0 and am[1] > an[1] > 1.0
    hechos = cambiar_opciones(robot, ("margen_x", "guia_x"))
    assert hechos["margen_x"].despues == "normal" and hechos["guia_x"].despues is False


def test_las_opciones_estan_en_el_menu_con_su_ayuda(robot):
    from juego import menus_juego
    menus_juego.opciones(robot.app)
    raiz = robot.app.pila[-1]
    textos = {}
    for titulo, ops in raiz.registro.secciones:
        for o in ops:
            if getattr(o, "clave", None) in ("margen_x", "guia_x"):
                textos[o.clave] = (o.texto() if callable(o.texto) else o.texto, o.ayuda)
    assert set(textos) == {"margen_x", "guia_x"}
    assert textos["margen_x"][0].startswith("Margen de las acciones con la X en un vehículo: amplio")
    assert len(textos["margen_x"][1]) > 200 and "metros" in textos["margen_x"][1] and "[o|a]" not in textos["margen_x"][1]


def test_los_numeros_y_las_frases_estan_en_los_datos_y_en_el_editor():
    import json
    import os
    from editor import esquema_vehiculos_calle as E
    from juego import rutas
    d = json.load(open(os.path.join(rutas.DATOS, "vehiculos_calle.json"), encoding="utf-8"))["vehiculos_calle"][0]
    for k in ("grua_lateral", "grua_lista", "camilla_radio", "x_parado_vel", "x_margen_amplio", "x_margen_normal", "x_vel_amplio", "x_vel_normal",
              "x_guia_metros", "x_baliza_metros", "frases_grua_ninguno", "frases_grua_cerca", "frases_grua_lista", "frases_grua_protesta",
              "frases_guia_recoger", "frases_guia_destino", "frases_guia_herido", "frases_guia_urgencias", "frases_guia_fuego"):
        assert k in d, k
        assert k in E._NUMEROS or k in E._FRASES, k
    claves = {c["k"] for c in E.ESQUEMAS["ajuste_vehiculos_calle"]["campos"]}
    assert "grua_lateral" in claves and "frases_guia_fuego" in claves


def test_el_servidor_sigue_sin_enganchar(robot):
    p = _partida(robot)
    g = _al_volante(p, "grua")
    _coche(p, g.x, g.y + 5)
    p.en_servidor = True
    try:
        n = len(robot.app.voz.registro)
        robot.tecla(pygame.K_x)
        assert "En un servidor la grúa no engancha" in _dicho(robot, n) and getattr(g, "remolque", None) is None
    finally:
        p.en_servidor = False
