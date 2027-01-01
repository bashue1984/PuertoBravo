"""Reliquias ficticias, cargas compartidas y encuentros de los mapas de época."""
import json

import pygame
import pytest

from editor import modelo
from juego import arsenal_epocas as AR, ciclo_vida as C, i18n, menus_lugar
from pruebas.test_182_trucos import _enemigo, _poner
from pruebas.test_cheats_inventario import _elegir
from pruebas.test_comunidades import elegir, fila
from pruebas.test_cronicas_mundo import tomo
from pruebas.test_diario_guerra import diario
from pruebas.test_historica import partida, pasado
from pruebas.test_idiomas_familia_diario import _fragmento, _huecos


def test_las_seis_reliquias_abren_paso_sin_completar_el_objetivo(robot):
    p = tomo(robot)
    antes = p.dia, p.reloj, p.pos()
    for nombre, anio in (("Antes de la talla", -4400000), ("Edad de Piedra", -300000), ("Edad del Bronce", -1200),
                         ("Roma, año", 410), ("Inglaterra", 1250), ("Tlatelolco", 1521)):
        elegir(robot, nombre)
        elegir(robot, "Reclamar reliquia de época")
        k = AR.ident(anio)
        m = p.j.armas[k]
        elegir(robot, "Explorar el mapa")
        mapa = p.app.pila[-1]
        robot.tecla(pygame.K_F1)
        assert "Pulsa V" in robot.dicho()
        robot.tecla(pygame.K_v)
        assert mapa.pos == mapa.puntos[1] and mapa.pagina.d["paso"] == 0
        assert m["cargador"] == 0
        reserva = m["reserva"]
        robot.tecla(pygame.K_v)
        assert m["reserva"] == reserva
        robot.tecla(pygame.K_RETURN)
        robot.tecla(pygame.K_RETURN)
        robot.tecla(pygame.K_v)
        assert mapa.pos == mapa.puntos[2] and mapa.pagina.d["paso"] == 1
        assert m["reserva"] == reserva - 1
        robot.tecla(pygame.K_ESCAPE)
        robot.tecla(pygame.K_ESCAPE)
    assert antes == (p.dia, p.reloj, p.pos())


def test_guerras_v_solo_en_segundo_puesto_y_una_vez_por_reliquia(robot):
    p = diario(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "teletransporte_u")
    for guerra, anio in (("Primera", 1918), ("Segunda", 1945)):
        elegir(robot, guerra)
        elegir(robot, str(anio))
        elegir(robot, "Reclamar reliquia de época")
        m = p.j.armas[AR.ident(anio)]
        elegir(robot, "Servicio combatiente")
        elegir(robot, "Reservar")
        elegir(robot, "Ir al puesto")
        plano = p.app.pila[-1]
        robot.tecla(pygame.K_v)
        assert m["cargador"] == 1
        robot.tecla(pygame.K_BACKQUOTE)
        robot.tecla(pygame.K_RETURN)
        robot.tecla(pygame.K_BACKQUOTE)
        assert plano.en_defensa()
        robot.tecla(pygame.K_F1)
        assert "Pulsa V" in robot.dicho()
        dinero = p.j.dinero
        robot.tecla(pygame.K_v)
        assert m["cargador"] == 0 and not plano.en_defensa() and plano.t["defendidos"] == 2
        reserva = m["reserva"]
        robot.tecla(pygame.K_v)
        assert m["reserva"] == reserva and p.j.dinero == dinero
        robot.tecla(pygame.K_RETURN)
        assert p.j.dinero > dinero and fila(p, "Servicio cumplido")
        robot.tecla(pygame.K_ESCAPE)
        robot.tecla(pygame.K_ESCAPE)


@pytest.mark.parametrize("anio", [None, 1929])
def test_vida_de_otras_epocas_y_uso_real_en_la_calle(robot, anio):
    p = partida(robot)
    if anio:
        pasado(p)
    robot.tecla(pygame.K_m)
    elegir(robot, "Vida de otras épocas")
    vieja = fila(p, "Reclamar reliquia de época").accion
    elegir(robot, "Reclamar reliquia de época")
    k = AR.ident(anio)
    a, m = p.armas_d[k], p.j.armas[k]
    assert m["cargador"] == 1
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_i)
    elegir(robot, "Armas")
    elegir(robot, "A distancia")
    _elegir(robot, a["nombre"])
    assert p.j.arma == k
    p.personas.clear()
    e1 = _enemigo(p, p.j.x, p.j.y + 1, salud=1000)
    e2 = _enemigo(p, p.j.x, p.j.y + 2, salud=1000)
    robot.tecla(pygame.K_q)
    assert p.objetivo in (e1, e2)
    protegidos = []
    for tipo in ("civil", "aliado", "perro", "enemigo", "enemigo", "enemigo"):
        protegidos.append(_enemigo(p, e1.x + .5, e1.y, salud=1000, tipo=tipo))
    protegidos[-1].tag = "historia"
    protegidos[-2].edad = 14
    protegidos[-3].protegido = True
    fuera = _enemigo(p, e1.x + a["radio"] + 3, e1.y, salud=1000)
    robot.tecla(pygame.K_SPACE)
    assert e1.salud < 1000 and e2.salud < 1000 and m["cargador"] == 0
    assert all(q.salud == 1000 for q in [fuera, *protegidos])
    robot.tecla(pygame.K_r)
    assert m["reserva"] == a["balas"] - 1
    vieja()
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    assert robot.p.j.armas[k] == m and robot.p.j.arma == k
    assert k in robot.p.j.comunidad.nucleo["reliquias_recogidas"]


def test_cargas_pacifismo_y_sin_objetivo_no_hay_disparo(robot, monkeypatch):
    p = partida(robot)
    p.truco_hacer("todas_las_armas")
    assert set(AR.IDS) <= p.j.armas.keys()
    k = AR.ident(None)
    p.elegir_arma(k)
    m = p.j.armas[k]
    p.objetivo = None
    p.atacar()
    assert m["cargador"] == 1
    q = _enemigo(p, p.j.x + 1, p.j.y, salud=1000)
    p.objetivo = q
    for obj, clave, valor in ((p, "en_servidor", True), (p, "es_anfitrion", lambda: True),
                              (p, "online_activo", lambda: True), (p.app, "enlace", object())):
        with monkeypatch.context() as mp:
            mp.setattr(obj, clave, valor, raising=False)
            p.atacar()
            assert q.salud == 1000 and m["cargador"] == 1
    p.cfg["pacifismo"] = True
    p.atacar()
    assert q.salud == 1000 and m["cargador"] == 1
    p.cfg["pacifismo"] = False
    m.update(cargador=0, reserva=0)
    p.atacar()
    assert q.salud == 1000
    _poner(p, "municion_infinita")
    p.j.t_ataque = 0
    p.atacar()
    assert q.salud < 1000 and m["reserva"] == 0


def test_una_orden_caducada_no_cambia_de_cuerpo(robot):
    p = tomo(robot)
    elegir(robot, "Roma, año")
    accion = fila(p, "Reclamar reliquia de época").accion
    C.estado(p)["jugador"] = C.nuevo_cuerpo(p, 24)
    accion()
    assert AR.ident(410) not in p.j.armas


def test_perder_la_reliquia_no_da_otro_lote_y_el_pacifismo_se_revalida(robot):
    p = tomo(robot)
    elegir(robot, "Edad de Piedra")
    opcion = fila(p, "Reclamar reliquia de época")
    k = AR.ident(-300000)
    p.cfg["pacifismo"] = True
    opcion.accion()
    assert k not in p.j.armas
    p.cfg["pacifismo"] = False
    elegir(robot, "Reclamar reliquia de época")
    elegir(robot, "Explorar el mapa")
    mapa = p.app.pila[-1]
    inicial = mapa.pos
    m = p.j.armas[k]
    p.cfg["pacifismo"] = True
    robot.tecla(pygame.K_v)
    assert mapa.pos == inicial and m["cargador"] == 1
    p.cfg["pacifismo"] = False
    m.update(cargador=0, reserva=0)
    robot.tecla(pygame.K_v)
    assert mapa.pos == inicial and "Sin munición" in robot.dicho()
    p.j.arma = "punos"
    del p.j.armas[k]
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Edad de Piedra")
    assert all(not o.texto.startswith("Reclamar reliquia") for o in p.app.pila[-1].opciones)


def test_el_efecto_no_alcanza_mas_de_su_tope_ni_continua_si_cambia_el_cuerpo(robot, monkeypatch):
    p = partida(robot)
    p.truco_hacer("todas_las_armas")
    k = AR.ident(410)
    p.elegir_arma(k)
    a = p.armas_d[k]
    grupo = [_enemigo(p, p.j.x, p.j.y + 1 + n / 10, salud=1000) for n in range(a["maximo"] + 1)]
    p.objetivo = grupo[0]
    p.atacar()
    assert all(q.salud < 1000 for q in grupo[:-1]) and grupo[-1].salud == 1000
    p.recargar()
    p.j.t_ataque = 0
    registro = []
    original = p.danar_persona

    def reemplazar(q, cantidad):
        registro.append(q)
        original(q, cantidad)
        C.estado(p)["jugador"] = C.nuevo_cuerpo(p, 25)

    monkeypatch.setattr(p, "danar_persona", reemplazar)
    p.objetivo = grupo[0]
    p.atacar()
    assert registro == [grupo[0]]


def test_armeria_equipo_completo_y_datos_invalidos(robot, monkeypatch):
    p = partida(robot)
    fichas = p.datos["arsenal_epocas"]
    errores, avisos = modelo.comprobar(modelo.Mod.desde_crudo({"arsenal_epocas": fichas}), modelo.Catalogo())
    assert not errores, (errores, avisos)
    assert len(fichas) == len(AR.IDS) == 10
    l = p.lugares["armeria_centro"]
    p.j.x, p.j.y = l.x, l.y
    menus_lugar.lugar(p, l)
    elegir(robot, "Armas históricas")
    saldo = p.j.dinero
    elegir(robot, "Eco del origen")
    k = AR.ident(-4400000)
    assert p.j.dinero < saldo and p.j.armas[k]["cargador"] == 1
    r = p.j.armas[k]["reserva"]
    elegir(robot, "Munición para Eco del origen")
    assert p.j.armas[k]["reserva"] == r + p.armas_d[k]["balas"]
    monkeypatch.setitem(p.datos, "arsenal_epocas", [dict(fichas[0], dano=False), dict(fichas[1], radio=999999)])
    assert not list(AR.fichas(p))


@pytest.mark.parametrize("idioma", ["en", "de", "pl", "pt", "ru", "vi", "zh"])
def test_textos_de_reliquias(monkeypatch, idioma):
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar(idioma) == idioma
        textos = _fragmento(idioma, "arsenal_epocas")
        assert textos.keys() == _fragmento("en", "arsenal_epocas").keys()
        for clave, valor in textos.items():
            assert i18n.tr(clave) == valor and _huecos(clave) == _huecos(valor)
    finally:
        i18n.cargar(anterior)
