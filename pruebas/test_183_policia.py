"""1.8.3, policía (foro): parar y multar al conductor temerario, y encontrar a quien buscas por una recompensa.

Las dos cosas se juegan aquí de principio a fin, como lo haría alguien con lector de pantalla: en el coche patrulla con
el piloto del GPS y la sirena, y desde la comisaría hasta el barrio con el GPS. Antes:
- el piloto se echaba encima del conductor temerario y, cuando paraba, lo embestía una y otra vez hasta reventarlo: el
  aviso acababa en «sospechoso abatido» y un apercibimiento, sin poder ponerle la multa;
- a pie, la H no le hacía nada al conductor, ni parado;
- el GPS del cazarrecompensas llevaba al centro del barrio y quien buscabas solo aparecía a setenta metros de su
  escondite: tres de cada cuatro veces no había nadie, y ninguna pista.
"""
import math

import pygame
import pytest

from juego import agente as AG, config, mundo as M, recompensas as RC, sintesis
from juego.catalogo_sonidos import FICHAS
from juego.entidades import Persona
from juego.menus import Menu

from pruebas.test_171_tanda5 import _agente, _aviso, _empezar, _solo_avisos, _todo, _texto, _elegir
from pruebas.cuentas import SONIDOS
from ayudas.menus import cambiar_opciones


@pytest.fixture
def datos_de_serie():
    yield
    M.cargar_datos()


def _turno_temerario(robot, obedece=100, piloto=True):
    p = _agente(robot)
    assert p.ingresar_policia() and p.empezar_turno(p.lugares["comisaria"])
    pat = p.trabajo["patrulla"]
    p._subir(pat, False, callar=True)
    _solo_avisos(p, "temerario")
    AG.AJ.n["temerario_obedece"] = obedece
    p.cfg["piloto_gps"] = piloto
    a = _aviso(robot, p)
    return p, pat, a, a["veh"]


def _hasta(robot, cond, segundos):
    for _ in range(int(segundos * 30)):
        if cond():
            return True
        robot.frames(1)
    return cond()


# ---------------------------------------------------------------------- el conductor temerario
def test_con_el_piloto_y_la_sirena_para_y_se_le_multa_sin_tocarle(robot, datos_de_serie):
    p, pat, a, v = _turno_temerario(robot)
    j = p.j
    assert v.no_embestir and "Cómo parar a un conductor temerario" in _todo(robot)
    robot.tecla(pygame.K_p)
    assert p.sirena_propia is not None
    salud = v.salud
    assert _hasta(robot, lambda: a["fase"] == "parado", 150), _todo(robot)[-1500:]
    assert any(f.split("{")[0][:9] in _todo(robot) for f in AG.AJ.lista("frases_detras"))
    assert any(f in _todo(robot) for f in AG.AJ.lista("frases_para"))
    # el piloto se queda detrás, sin embestirle, y lo dice cuando ya puedes pulsar Intro
    assert _hasta(robot, lambda: a.get("dicho_lado"), 30)
    robot.frames(20 * 30)
    assert v.salud == salud and not v.muerto and a["fase"] == "parado" and p.trabajo["aviso"] is a
    assert 6 < v.dist(*p.pos()) < 14 and any(f in _todo(robot) for f in AG.AJ.lista("frases_a_su_lado"))
    assert "Tráfico detenido delante" not in _todo(robot)
    robot.tecla(pygame.K_o)
    assert "estás a su lado: pulsa Intro" in robot.app.voz.registro[-1]
    robot.tecla(pygame.K_RETURN)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and _texto(m.opciones[0]).startswith("Ponerle una multa")
    _elegir(robot, "Ponerle una multa")
    assert p.trabajo["aviso"] is None and j.policia["multas"] == 1 and j.policia.get("apercibimientos", 0) == 0
    assert "abatido" not in _todo(robot)


def test_la_o_dice_en_todo_momento_como_vas(robot, datos_de_serie):
    p, pat, a, v = _turno_temerario(robot)
    robot.frames(2)
    robot.tecla(pygame.K_o)
    dicho = robot.app.voz.registro[-1]
    assert dicho.startswith("Conductor temerario:") and "enciende la sirena con la P" in dicho and "acércate a menos de 35 metros" in dicho
    p.salir_vehiculo(forzado=True)
    robot.frames(2)
    robot.tecla(pygame.K_o)
    assert "súbete al coche patrulla" in robot.app.voz.registro[-1]


def test_si_se_aleja_se_dice_y_suena_su_rastro(robot, datos_de_serie):
    p, pat, a, v = _turno_temerario(robot, obedece=0)
    sonados = []
    original = p.son
    p.son = lambda nombre, xy=None, **kw: (sonados.append(nombre), original(nombre, xy=xy, **kw))[1]
    robot.tecla(pygame.K_p)
    AG.AJ.n["temerario_segundos"] = 30                           # que no le dé tiempo a decidir
    for _ in range(30):                                          # pegado detrás de él un segundo...
        pat.x, pat.y, pat.vel = v.x - 12 * math.sin(math.radians(v.rumbo)), v.y - 12 * math.cos(math.radians(v.rumbo)), 0.0
        robot.frames(1)
    assert a["t_detras"] > 0 and "rastro_objetivo" in sonados
    pat.x, pat.y = v.x - 80 * math.sin(math.radians(v.rumbo)), v.y - 80 * math.cos(math.radians(v.rumbo))
    robot.frames(2)
    assert any(f.split("{")[0] in _todo(robot) for f in AG.AJ.lista("frases_se_aleja"))


def test_si_no_para_es_una_persecucion_y_entonces_si_se_le_embiste(robot, datos_de_serie):
    p, pat, a, v = _turno_temerario(robot, obedece=0)
    robot.tecla(pygame.K_p)
    assert _hasta(robot, lambda: a.get("huyo"), 150)
    assert not v.no_embestir and v.hostil and any(f in _todo(robot) for f in AG.AJ.lista("frases_no_para"))
    p.danar_vehiculo(v, v.salud_max * 0.6)
    robot.frames(3)
    assert a["fase"] in ("parado", "actuar") and p.j.policia.get("apercibimientos", 0) == 0
    assert not any(f in _todo(robot) for f in AG.AJ.lista("frases_no_dispares"))


def test_dispararle_al_que_no_ha_huido_se_avisa_y_se_apunta(robot, datos_de_serie):
    """Lo que contaba el jugador: le disparó al coche y le apercibieron. Sigue siendo una falta, pero ahora la central
    lo dice a la primera, y cómo se hace bien."""
    p, pat, a, v = _turno_temerario(robot)
    pat.x, pat.y = v.x - 20 * math.sin(math.radians(v.rumbo)), v.y - 20 * math.cos(math.radians(v.rumbo))
    p.danar_vehiculo(v, 10)
    robot.frames(2)
    assert any(f in _todo(robot) for f in AG.AJ.lista("frases_no_dispares"))
    n = _todo(robot).count("Central: no dispare")
    p.danar_vehiculo(v, 5)
    robot.frames(2)
    assert _todo(robot).count("Central: no dispare") == n          # una vez por aviso
    p.danar_vehiculo(v, v.salud - v.salud_max * 0.4)
    robot.frames(3)
    assert a["fase"] in ("parado", "actuar") and a["excesos"] == 1       # pararle a golpes sin que huyera es un exceso: se apunta al cerrar el aviso


def test_a_pie_la_p_le_da_el_alto_si_va_despacio(robot, datos_de_serie):
    p, pat, a, v = _turno_temerario(robot)
    p.salir_vehiculo(forzado=True)
    j = p.j
    # va deprisa: no te oye, y se dice qué hacer
    v.vel = 14.0
    j.x, j.y = p.mundo.punto_libre(v.x + 6, v.y)
    robot.tecla(pygame.K_p)
    assert a["fase"] == "seguir" and any(f in robot.app.voz.registro[-1] for f in AG.AJ.lista("frases_demasiado_deprisa"))
    # parado en un semáforo: te ve y para
    v.vel, v.vel_obj = 0.0, 0.0
    j.x, j.y = p.mundo.punto_libre(v.x + 6, v.y)
    p.t_alto = -99.0
    robot.tecla(pygame.K_p)
    assert a["fase"] == "parado" and any(f in _todo(robot) for f in AG.AJ.lista("frases_alto_pie_para"))
    j.x, j.y = p.mundo.punto_libre(v.x + 3, v.y)
    robot.tecla(pygame.K_RETURN)
    assert isinstance(robot.app.pila[-1], Menu)
    _elegir(robot, "Dejarlo en un aviso")
    assert p.trabajo["aviso"] is None and j.policia.get("apercibimientos", 0) == 0


def test_a_pie_si_no_obedece_huye(robot, datos_de_serie):
    p, pat, a, v = _turno_temerario(robot, obedece=0)
    p.salir_vehiculo(forzado=True)
    v.vel, v.vel_obj = 2.0, 0.0
    p.j.x, p.j.y = p.mundo.punto_libre(v.x + 6, v.y)
    robot.tecla(pygame.K_p)
    assert a.get("huyo") and not v.no_embestir


def test_con_la_guia_apagada_no_habla_pero_para_igual(robot, datos_de_serie):
    p, pat, a, v = _turno_temerario(robot)
    p.cfg["policia_guia"] = False
    robot.tecla(pygame.K_p)
    assert _hasta(robot, lambda: a["fase"] == "parado", 150)
    robot.frames(10 * 30)
    assert not any(f.split("{")[0][:9] in _todo(robot) for f in AG.AJ.lista("frases_detras"))
    assert not a.get("dicho_lado") and v.salud > 0 and p.trabajo["aviso"] is a


def test_el_piloto_y_la_frenada_si_embisten_al_que_huye(robot, datos_de_serie):
    """La frenada automática sigue sin frenar por quien huye en una persecución: a ese hay que embestirle."""
    p = _agente(robot)
    assert p.ingresar_policia() and p.empezar_turno(p.lugares["comisaria"])
    p._subir(p.trabajo["patrulla"], False, callar=True)
    _solo_avisos(p, "persecucion")
    a = _aviso(robot, p)
    assert not getattr(a["veh"], "no_embestir", False)


# ---------------------------------------------------------------------- el cazarrecompensas
def _caza(robot, p, mapa=None, barrio=None, k=0):
    p.j.caza = None
    p.caza_obj = None
    lista = p.caza_tablon(mapa)
    b = dict(lista[k % len(lista)])
    if barrio is not None:
        m = p.mapas[b["mapa"]]
        bb = next(x for x in m.barrios if x["id"] == barrio)
        b.update(barrio=bb["id"], barrio_nombre=bb.get("nombre", ""))
    assert p.caza_aceptar(b)
    return p.j.caza


def _comisarias(p):
    return [(mid, m) for mid, m in p.mapas.items() if hasattr(m, "NX") and any(l.tipo == "comisaria" for l in m.lugares.values())]


def test_antes_al_llegar_al_barrio_no_habia_nadie(robot):
    """El fallo, medido: el centro del barrio quedaba a más de setenta metros del escondite casi siempre. Ahora el GPS
    marca una zona que contiene el escondite."""
    import random
    p = _empezar(robot)
    lejos = total = 0
    for mid, m in _comisarias(p):
        for b in m.barrios:
            for s in range(10):
                x, y = p._caza_escondite(m, b, random.Random(s))
                cx, cy = p._caza_centro(m, b)
                total += 1
                lejos += math.hypot(x - cx, y - cy) > RC.AJ("radio_aparece")
                c = {"x": x, "y": y}
                p._caza_zona(c, m, RC.AJ("zona_inicial"), random.Random(s))
                assert math.hypot(c["zx"] - x, c["zy"] - y) <= c["zr"] and m.transitable(c["zx"], c["zy"])
    assert lejos > total / 2


def test_se_le_encuentra_en_todas_las_localidades_y_barrios(robot):
    """En cada comisaría de serie y de los mods (también Rocaviva y Bahía del Ocaso) y en cada barrio: siguiendo el GPS
    a la zona, con las pistas, aparece en poco tiempo."""
    p = _empezar(robot)
    p.cfg["invulnerable"] = True
    vistos = []
    for mid, m in _comisarias(p):
        if p.mundo.id != mid:
            com = next(l for l in m.lugares.values() if l.tipo == "comisaria")
            p.cambiar_mapa(mid, com.x, com.y)
        for k, b in enumerate(m.barrios):
            c = _caza(robot, p, mid, b["id"], k)
            assert p.gps and p.gps["nombre"].startswith("Zona de búsqueda")
            t = 0
            while p.caza_obj is None and t < 90:
                g = p.gps
                if g is not None:                                # vas adonde dice el GPS
                    p.j.x, p.j.y = p.mundo.punto_libre(*g["dest"])
                robot.frames(30)
                t += 1
            assert p.caza_obj is not None, (mid, b["id"], c["zr"], _todo(robot)[-600:])
            vistos.append((mid, b["id"], t))
            p._caza_quitar()
            p.j.caza = None
    assert {"rocaviva", "puerto_bravo", "bahia_ocaso"} <= {v[0] for v in vistos}
    assert max(t for *_, t in vistos) <= 60


def test_jugado_desde_la_comisaria_hasta_el_puerto_con_el_piloto(robot):
    """Lo que contaba el jugador: fue al barrio del puerto y no lo encontró. Desde la comisaría, en coche con el piloto
    del GPS y sin tocar nada más, se llega, los vecinos dan pistas y aparece."""
    p = _empezar(robot)
    p.cfg["invulnerable"] = True
    p.cfg["piloto_gps"] = True
    com = p.lugares["comisaria"]
    x, y, d = p.mundo.plaza_junto_a(com)
    v = p.crear_vehiculo("sedan", x, y, d, "aparcado", "Mi coche", None)
    p._subir(v, False, callar=True)
    c = _caza(robot, p, None, "puerto")
    assert "El GPS marca la zona" in _todo(robot)
    sonados = []
    original = p.son
    p.son = lambda nombre, xy=None, **kw: (sonados.append(nombre), original(nombre, xy=xy, **kw))[1]
    assert _hasta(robot, lambda: p.caza_obj is not None, 180), _todo(robot)[-1500:]
    assert any(f.split("{")[0][:30] in _todo(robot) for f in RC.AJ.lista("frases_cerca"))
    assert "rastro_objetivo" in sonados
    assert p.gps is not None and p.gps.get("cosa") is p.caza_obj          # el GPS pasa a él
    robot.tecla(pygame.K_o)
    assert c["alias"] in robot.app.voz.registro[-1]


def test_las_pistas_estrechan_la_zona(robot):
    p = _empezar(robot)
    c = _caza(robot, p, None, "puerto")
    zr = c["zr"]
    sonados = []
    original = p.son
    p.son = lambda nombre, xy=None, **kw: (sonados.append(nombre), original(nombre, xy=xy, **kw))[1]
    p.j.x, p.j.y = p.mundo.punto_libre(c["zx"], c["zy"])
    if math.hypot(c["x"] - p.j.x, c["y"] - p.j.y) < RC.AJ("radio_aparece"):
        p.j.x, p.j.y = p.mundo.punto_libre(c["zx"] + (c["zx"] - c["x"]) * 0.5, c["zy"] + (c["zy"] - c["y"]) * 0.5)
    c["t_pista"] = 0.05
    desde = len(robot.app.voz.registro)
    robot.frames(5)
    if p.caza_obj is None:
        dicho = " | ".join(robot.app.voz.registro[desde:])
        assert c["zr"] < zr and "caza_pista" in sonados and "la zona" in dicho.casefold()
        assert f"{c['zr']} metros" in dicho
        assert math.hypot(c["zx"] - c["x"], c["zy"] - c["y"]) <= c["zr"]
        assert p.gps["dest"] == (c["zx"], c["zy"])


def test_preguntar_a_la_gente(robot):
    from juego import menus_charla
    p = _empezar(robot)
    c = _caza(robot, p, None, "puerto")
    p.j.x, p.j.y = p.mundo.punto_libre(c["zx"], c["zy"])
    q = Persona("civil", p.j.x + 1.5, p.j.y, "Vecina")
    p.personas.append(q)
    menus_charla.conversar(p, q)
    m = robot.app.pila[-1]
    zr = c["zr"]
    _elegir(robot, "Preguntar por " + c["alias"])
    if p.caza_obj is None:
        assert c["zr"] < zr and any(f.split("{")[0][:12] in _todo(robot) for f in RC.AJ.lista("frases_pregunta_si"))
    p.caza_preguntar(q)
    assert any(f in robot.app.voz.registro[-1] for f in RC.AJ.lista("frases_pregunta_ya"))
    # lejos de su barrio solo sabe el barrio
    p._caza_quitar()
    q2 = Persona("civil", 0, 0, "Otro")
    lejos = next(b for b in p.mundo.barrios if b["id"] == "colina")
    p.j.x, p.j.y = p.mundo.punto_libre(lejos["i"][1] * M.B, lejos["j"][1] * M.B)
    p.caza_obj = None
    p.caza_preguntar(q2)
    assert c["barrio_nombre"] in robot.app.voz.registro[-1]
    assert isinstance(m, Menu)


def test_con_las_pistas_apagadas_no_hay_pistas_solas(robot):
    p = _empezar(robot)
    p.cfg["caza_pistas"] = False
    c = _caza(robot, p, None, "puerto")
    zr = c["zr"]
    dx, dy = c["zx"] - c["x"], c["zy"] - c["y"]
    n = math.hypot(dx, dy) or 1.0
    p.j.x, p.j.y = p.mundo.punto_libre(c["x"] + dx / n * 100, c["y"] + dy / n * 100)
    robot.frames(60 * 30)
    assert c["zr"] == zr and not any(f.split("{")[0][:12] in _todo(robot) for f in RC.AJ.lista("frases_pista"))
    assert "El GPS marca la zona" in _todo(robot) and "pregunta a la gente con la J" in _todo(robot)


def test_la_g_y_la_o_y_una_partida_antigua(robot):
    from juego.entidades import Jugador
    p = _empezar(robot)
    c = _caza(robot, p, None, "puerto")
    # una partida de antes, sin zona
    for k in ("zx", "zy", "zr", "t_pista", "preguntados"):
        c.pop(k, None)
    j = Jugador()
    j.de_dict(p.j.a_dict())
    assert j.caza["id"] == c["id"]
    robot.frames(3)
    assert "zr" in c
    p.cancelar_gps()
    p.gps_cancelado = None
    robot.tecla(pygame.K_g)
    assert p.gps is not None and p.gps["nombre"].startswith("Zona de búsqueda")
    robot.tecla(pygame.K_o)
    assert robot.app.voz.registro[-1].startswith("Zona de búsqueda")


def test_en_un_servidor_tambien_vale(robot):
    p = _empezar(robot)
    p.en_servidor = True
    try:
        c = _caza(robot, p, None, "puerto")
        assert p.gps is not None and c["zr"] > 0
        assert not p.policia_activa()                            # el oficio de policía sigue siendo solo en solitario
    finally:
        p.en_servidor = False


# ---------------------------------------------------------------------- datos, editor, opciones y sonidos
def test_opciones_datos_editor_y_sonidos(robot):
    assert config.POR_DEFECTO["policia_guia"] is True and config.POR_DEFECTO["caza_pistas"] is True
    from juego import menus_juego
    for r in cambiar_opciones(robot, ("policia_guia", "caza_pistas"), con={"oficio_policia": True}).values():
        assert r.antes is True and r.despues is False, r
    from juego import rutas
    d = M._leer_json(rutas.data("datos", "vida.json"))
    pol = d["policia_oficio"][0]
    caz = d["cazarrecompensas"][0]
    for k in ("temerario_metros", "alto_pie_metros", "alto_pie_vel", "guia_segundos", "frases_detras", "frases_no_dispares", "frases_a_su_lado"):
        assert k in pol, k
    for k in ("zona_inicial", "zona_minima", "zona_reduce", "pista_segundos", "radio_cerca", "frases_pista", "frases_pregunta_si", "frases_cerca"):
        assert k in caz, k
    from editor import esquema
    campos = {c["k"] for c in esquema.ESQUEMAS["ajuste_policia"]["campos"]}
    assert {"temerario_metros", "alto_pie_metros", "alto_pie_vel", "guia_segundos", "frases_detras", "frases_a_su_lado"} <= campos
    campos = {c["k"] for c in esquema.ESQUEMAS["ajuste_cazarrecompensas"]["campos"]}
    assert {"zona_inicial", "pista_segundos", "frases_pista", "frases_cerca"} <= campos
    S = sintesis.generar()
    assert {"rastro_objetivo", "caza_pista"} <= set(S) and sintesis.VERSION_CACHE >= 46 and len(S) == SONIDOS
    assert {"rastro_objetivo", "caza_pista"} <= set(FICHAS)
    import os
    for pack in ("por_defecto", "alternativo", "envolvente", "realista", "retro"):
        carpeta = rutas.data("sonidos", pack)
        archivos = set(sintesis.archivos_de(carpeta))
        assert {"rastro_objetivo", "caza_pista"} <= archivos and len(archivos) == SONIDOS, pack
    genny = os.path.join(rutas.base(), "componentes_extra", "sonidos_genny", "pack")
    assert len(sintesis.archivos_de(genny)) == SONIDOS
