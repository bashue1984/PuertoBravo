"""Accesibilidad y orientación de la 1.8.3 (investigación, parte 3): la baliza que se afina de frente, los cuatro lados
(Mayúsculas K), la exploración de los barrios, el protector de bordes, el carril, la cuenta atrás y la frenada en la
conducción libre, el copiloto, el golpe que viene y quién te apunta (y esquivar), apuntar a mano, el botín que suena y
varias balizas a la vez. Cada una con su opción, sus datos en accesibilidad.json y su esquema en el editor."""
import math

import pygame

from juego import config, mando, catalogo_sonidos, orientacion as OR, volante as VO, amenazas as AM
from juego import opciones_dep as dep
from juego import mundo as M
from juego.entidades import Objeto, Persona

NUEVOS = ("baliza_frente", "tono_cuatro_lados", "tono_tramo_nuevo", "explorado_barrio", "tono_borde_agua", "tono_borde_via", "loc_botin_dinero",
          "loc_botin_arma", "loc_botin_municion", "baliza_casa", "baliza_marcador", "baliza_companero", "tono_carril", "tono_cuenta_giro",
          "tono_frenada", "tono_golpe", "tono_te_apuntan", "esquiva", "tono_mira", "tono_mira_blanco")


def _partida(robot, genero="h", **opciones):
    p = robot.nueva_partida(genero=genero)
    for k, v in dict(dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada"), **opciones).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.personas = []
    p.objetos = []
    p.t_poblar = 1e9
    return p


def _oido(p, monkeypatch):
    """Lo que suena desde ahora: [(nombre, kw)]."""
    oidos = []
    real = p.son

    def son(nombre, xy=None, **kw):
        oidos.append((nombre, dict(kw, xy=xy)))
        return real(nombre, xy=xy, **kw)
    monkeypatch.setattr(p, "son", son)
    return oidos


def _nombres(oidos):
    return [n for n, _ in oidos]


def _dicho(robot, n=0):
    return " | ".join(robot.app.voz.registro[n:])


def _poner(p, x, y, rumbo=0.0):
    p.j.x, p.j.y, p.j.rumbo = float(x), float(y), float(rumbo)


# ====================================================================== las opciones, los datos, el editor y los sonidos
def test_las_opciones_nuevas():
    for k, v, ops in (("cuatro_lados", "uno_a_uno", ["uno_a_uno", "de_golpe"]), ("exploracion", "premio", ["premio", "premio_toque", "contar", "no"]),
                      ("protector_bordes", "impedir", ["impedir", "avisar", "no"]), ("botin_suena", "todo", ["todo", "dinero", "armas", "no"]),
                      ("volante_carril", "no", ["no", "motor", "tono"]), ("copiloto", "normal", ["normal", "poco", "mucho", "no"]),
                      ("avisos_amenaza", "todo", ["todo", "todo_voz", "golpes", "no"]), ("punteria", "completa", ["completa", "manual", "a_mano"])):
        assert config.POR_DEFECTO[k] == v and config.OPCIONES[k] == ops, k
    for k, v in (("baliza_frente", True), ("balizas_varias", False), ("baliza_casa", True), ("baliza_marcador", True), ("baliza_companero", True),
                 ("volante_cuenta", True), ("volante_frenada", True)):
        assert config.POR_DEFECTO[k] is v, k
    for k in ("exploracion", "protector_bordes", "avisos_amenaza"):
        assert k in dep.FOTO
    fuente = open("juego/menus_juego.py", encoding="utf-8").read()
    for k in ("cuatro_lados", "exploracion", "protector_bordes", "botin_suena", "volante_carril", "copiloto", "avisos_amenaza"):
        assert f'lista_p("{k}"' in fuente, k
    for k in ("baliza_frente", "balizas_varias", "baliza_casa", "baliza_marcador", "baliza_companero", "volante_cuenta", "volante_frenada"):
        assert f'si_no("{k}"' in fuente, k


def test_las_opciones_salen_en_el_menu_con_su_ayuda(robot):
    robot.nueva_partida()
    from juego import menus_juego
    secciones = menus_juego.opciones(robot.app, abrir=False, construir=True)
    claves = {}
    for s in secciones:
        for o in getattr(s, "hijas", []) or []:
            if getattr(o, "clave", None):
                claves[o.clave] = o
    for k in ("baliza_frente", "cuatro_lados", "exploracion", "protector_bordes", "botin_suena", "balizas_varias", "baliza_casa", "volante_carril",
              "volante_cuenta", "volante_frenada", "copiloto", "avisos_amenaza", "punteria"):
        assert k in claves, k
        assert len(claves[k].ayuda or "") > 80, k


def test_los_datos_y_el_editor(robot):
    import json
    robot.nueva_partida()
    d = json.load(open("data/datos/accesibilidad.json", encoding="utf-8"))
    from editor import esquema_accesibilidad as E
    for sec, aj in (("orientacion", OR.AJ), ("exploracion", OR.AJX), ("bordes", OR.AJB), ("volante", VO.AJ), ("copiloto", VO.AJC),
                    ("amenazas", AM.AJ), ("mira", AM.AJM)):
        assert sec in M.SECCIONES_ACCESIBILIDAD and sec in d, sec
        datos = d[sec][0]
        assert set(aj._n) | set(aj._l) <= set(datos), sec
        campos = {c["k"] for c in E.ESQUEMAS["ajuste_" + sec]["campos"]}
        assert set(aj._n) | set(aj._l) <= campos, sec
        assert any(x[0] == sec for x in E.SECCIONES), sec
        for c in E.ESQUEMAS["ajuste_" + sec]["campos"]:
            if c["k"] in aj._n:
                assert c["minimo"] <= aj._n[c["k"]] <= c["maximo"], (sec, c["k"])


def test_un_mod_cambia_los_numeros():
    datos = {"orientacion": [{"frente_grados": 33, "nombres_lados": ["A", "B", "C", "D"]}], "bordes": [{"insistir_veces": 5}]}
    OR.AJ.configurar(datos)
    OR.AJB.configurar(datos)
    try:
        assert OR.AJ("frente_grados") == 33 and OR.AJ.lista("nombres_lados") == ["A", "B", "C", "D"] and OR.AJB.entero("insistir_veces") == 5
    finally:
        OR.AJ.configurar({})
        OR.AJB.configurar({})


def test_los_sonidos_existen_y_estan_descritos(robot):
    robot.nueva_partida()
    for s in NUEVOS:
        assert s in robot.app.mez.sonidos, s
        assert catalogo_sonidos.describir(s) != "Sonido del juego.", s
    fuente = open("juego/sintesis.py", encoding="utf-8").read()
    for semilla in range(10700, 10720):
        assert f"default_rng({semilla})" in fuente, semilla


def test_mayusculas_k_esta_en_el_menu_de_acciones_y_en_la_ayuda():
    from juego import ayuda
    assert any(e[1] == pygame.K_k and e[2] == pygame.KMOD_SHIFT for e in mando.MENU_ACCIONES)
    assert any(t == "Mayúsculas K" for t, _ in ayuda.TECLAS["general"])


# ====================================================================== 1. la baliza que se afina de frente
def test_la_baliza_suena_mas_limpia_de_frente(robot, monkeypatch):
    p = _partida(robot)
    oidos = _oido(p, monkeypatch)
    x, y = p.pos()
    destino = p.mundo.punto_libre(x, y + 300)
    p.fijar_gps(destino[0], destino[1], "Prueba", callar=True)
    bx, by = p.gps["ruta"][0]
    p.j.rumbo = M.rumbo_a(bx - x, by - y)
    assert p.baliza_afinar(bx, by)
    robot.frames(10)
    assert "baliza_frente" in _nombres(oidos)
    oidos.clear()
    p.j.rumbo = (p.j.rumbo + 120) % 360                     # de espaldas: no
    assert not p.baliza_afinar(bx, by)
    p.cfg["baliza_frente"] = False
    p.j.rumbo = M.rumbo_a(bx - x, by - y)
    assert not p.baliza_afinar(bx, by)


def test_la_baliza_de_frente_suena_sola_con_el_gps(robot, monkeypatch):
    p = _partida(robot)
    oidos = _oido(p, monkeypatch)
    x, y = p.pos()
    destino = p.mundo.punto_libre(x + 200, y + 200)
    p.fijar_gps(destino[0], destino[1], "Prueba", callar=True)
    bx, by = p.gps["ruta"][0]
    for _ in range(40):
        p.j.rumbo = M.rumbo_a(bx - p.j.x, by - p.j.y)
        robot.frames(3)
        if "baliza_frente" in _nombres(oidos):
            break
    assert "baliza" in _nombres(oidos) or "baliza_destino" in _nombres(oidos)
    assert "baliza_frente" in _nombres(oidos)


# ====================================================================== 2. los cuatro lados
def test_los_cuatro_lados(robot, monkeypatch):
    p = _partida(robot)
    x, y = p.pos()
    p.j.rumbo = 0.0
    enemigo = Persona("enemigo", x, y + 20, "Matón")
    enemigo.hostil = True
    p.personas.append(enemigo)
    p.objetos.append(Objeto("dinero", "Dinero en el suelo", x + 15, y))
    datos = p.cuatro_lados_datos()
    assert [d[0] for d in datos] == ["Delante", "A la derecha", "Detrás", "A la izquierda"]
    assert datos[0][2] is not None and "Matón" in datos[0][2][1][1]
    assert datos[1][2] is not None
    p.j.rumbo = 180.0                                        # de espaldas, el enemigo queda detrás
    datos = p.cuatro_lados_datos()
    assert datos[2][2] is not None and "Matón" in datos[2][2][1][1]
    oidos = _oido(p, monkeypatch)
    n = len(robot.app.voz.registro)
    robot.tecla(pygame.K_k, pygame.KMOD_SHIFT)
    robot.frames(int(30 * 5))
    assert _nombres(oidos).count("tono_cuatro_lados") == 4
    dicho = _dicho(robot, n)
    assert "Detrás: Matón" in dicho and "Delante" in dicho and "A la izquierda" in dicho
    # de golpe: todo en una frase
    p.cfg["cuatro_lados"] = "de_golpe"
    textos = p.cuatro_lados()
    assert len(textos) == 4
    robot.frames(10)
    assert all(t in robot.app.voz.registro[-1] for t in textos[:2])


# ====================================================================== 3. la exploración
def test_la_exploracion_cuenta_los_tramos_y_premia_el_barrio(robot):
    p = _partida(robot)
    m = p.mundo
    tramos = OR.tramos(m)
    assert len(tramos) == m.NY * (m.NX - 1) + m.NX * (m.NY - 1)
    b = m.barrio(p.j.x, p.j.y)
    suyos = [k for k, t in tramos.items() if OR.barrio_de_tramo(m, t)["id"] == b["id"]]
    assert suyos
    # todos menos uno, a mano; el último, pisándolo
    p.expl_mapa()[:] = suyos[:-1]
    assert 0 < p.expl_pct(b) < 100
    t = tramos[suyos[-1]]
    _poner(p, t[3][0] + (10 if t[0] == "H" else 0), t[3][1] + (10 if t[0] == "V" else 0))
    dinero = p.j.dinero
    p._t_expl = 0
    robot.frames(3)
    assert suyos[-1] in p.expl_mapa() and p.expl_pct(b) == 100
    assert p.j.dinero > dinero and p.expl_completos() == 1
    assert "callejero" in p.j.logros
    # el tramo sin visitar más cercano, y el móvil
    assert "tramo sin visitar" in p.expl_sin_visitar_txt()
    OR.menu_exploracion(p)
    m_ = robot.app.pila[-1]
    textos = [o.texto for o in m_.opciones]
    assert any(b["nombre"] in t and "100 por ciento" in t for t in textos)
    m_.i = 1
    robot.tecla(pygame.K_RETURN)
    assert p.gps is not None


def test_la_exploracion_segun_la_opcion(robot):
    p = _partida(robot, exploracion="contar")
    m = p.mundo
    tramos = OR.tramos(m)
    b = m.barrio(p.j.x, p.j.y)
    suyos = [k for k, t in tramos.items() if OR.barrio_de_tramo(m, t)["id"] == b["id"]]
    p.expl_mapa()[:] = suyos[:-1]
    t = tramos[suyos[-1]]
    _poner(p, t[3][0] + (10 if t[0] == "H" else 0), t[3][1] + (10 if t[0] == "V" else 0))
    dinero = p.j.dinero
    p._t_expl = 0
    robot.frames(3)
    assert p.expl_pct(b) == 100 and p.j.dinero == dinero             # se cuenta, sin premio
    p.cfg["exploracion"] = "no"
    p.expl_mapa()[:] = []
    p._t_expl = 0
    robot.frames(3)
    assert p.expl_mapa() == []


def test_la_exploracion_en_un_servidor_no_da_dinero(robot):
    p = _partida(robot, genero="m")
    p.en_servidor = True
    try:
        m = p.mundo
        tramos = OR.tramos(m)
        b = m.barrio(p.j.x, p.j.y)
        suyos = [k for k, t in tramos.items() if OR.barrio_de_tramo(m, t)["id"] == b["id"]]
        p.expl_mapa()[:] = suyos
        dinero = p.j.dinero
        n = len(robot.app.voz.registro)
        p._expl_barrio_completo(b)
        assert p.j.dinero == dinero and "servidor" in _dicho(robot, n)
    finally:
        p.en_servidor = False


# ====================================================================== 4. el protector de bordes
def _al_borde_del_muelle(p):
    """En la acera de la calle del sur, junto a una manzana de muelle: un paso más al sur es el agua."""
    m = p.mundo
    i = next(i for i in range(m.NX - 1) if m.bloques.get((i, 0)) == "muelle")
    _poner(p, (i + 0.5) * M.B, -M.ACERA + 0.6, 180.0)
    assert m.superficie(p.j.x, p.j.y) == "acera"
    assert p._borde_agua(p.j.x, p.j.y - 1.5) == "muelle"


def test_el_borde_del_muelle_avisa_e_impide(robot, monkeypatch):
    p = _partida(robot)
    _al_borde_del_muelle(p)
    oidos = _oido(p, monkeypatch)
    n = len(robot.app.voz.registro)
    robot.frames(20, mantener=(pygame.K_DOWN,))
    assert p.mundo.id == "puerto_bravo" and "tono_borde_agua" in _nombres(oidos)
    assert "agua" in _dicho(robot, n)
    assert p.mundo.superficie(p.j.x, p.j.y) == "acera"
    # empujando varias veces seguidas, te tiras
    for _ in range(OR.AJB.entero("insistir_veces") + 1):
        robot.frames(1)
        robot.frames(3, mantener=(pygame.K_DOWN,))
        if p.mundo.tipo == "mar":
            break
    assert p.mundo.tipo == "mar" and p.j.stats["caidas_agua"] == 1
    robot.frames(2)
    assert p.nadando


def test_solo_avisar_deja_caer(robot):
    p = _partida(robot, protector_bordes="avisar")
    _al_borde_del_muelle(p)
    robot.frames(30, mantener=(pygame.K_DOWN,))
    assert p.mundo.tipo == "mar"


def test_sin_protector_no_avisa(robot, monkeypatch):
    p = _partida(robot, protector_bordes="no")
    _al_borde_del_muelle(p)
    oidos = _oido(p, monkeypatch)
    robot.frames(30, mantener=(pygame.K_DOWN,))
    assert "tono_borde_agua" not in _nombres(oidos) and p.mundo.tipo == "mar"


def test_la_via_del_tren_con_el_tren_encima(robot, monkeypatch):
    p = _partida(robot)
    m = p.mundo
    if getattr(m, "tren_eje", None) is None:
        return
    eje = m.tren_eje
    n = m.tren_n * M.B
    # en la acera junto a la vía, mirando hacia ella, lejos de un cruce
    if eje == "H":
        _poner(p, 1.5 * M.B, n + M.ACERA - 0.5, 180.0)
        tecla = pygame.K_DOWN
        p.tren = {"s": p.j.x - 80, "sentido": 1, "parado": False}
    else:
        _poner(p, n + M.ACERA - 0.5, 1.5 * M.B, 270.0)
        tecla = pygame.K_LEFT
        p.tren = {"s": p.j.y - 80, "sentido": 1, "parado": False}
    monkeypatch.setattr(p, "_tren_viene", lambda x, y: p.paseo_junto_a_via(x, y))
    oidos = _oido(p, monkeypatch)
    antes = (p.j.x, p.j.y)
    robot.frames(15, mantener=(tecla,))
    assert "tono_borde_via" in _nombres(oidos)
    assert not p.paseo_junto_a_via(p.j.x, p.j.y), (antes, (p.j.x, p.j.y))
    p.cfg["protector_bordes"] = "avisar"
    robot.frames(30, mantener=(tecla,))
    assert p.paseo_junto_a_via(p.j.x, p.j.y) or p.mundo.sobre_vias(p.j.x, p.j.y)


# ====================================================================== 5. al volante, en conducción libre
def _al_volante(p, x, y, rumbo, vel):
    v = p.crear_vehiculo("deportivo", x, y, M.dir_de_rumbo(rumbo), None, None, None)
    v.cerrado = False
    p._subir(v, False, callar=True)
    v.x, v.y, v.rumbo, v.vel = float(x), float(y), float(rumbo), float(vel)
    return v


def test_el_carril_de_oido(robot):
    p = _partida(robot, conduccion="libre", volante_carril="motor")
    # una calle de oeste a este, hacia el este: el carril derecho está al sur del eje
    j = 3
    v = _al_volante(p, 1.5 * M.B, j * M.B - M.CARRIL, 90.0, 6.0)
    assert abs(p.vol_carril_desvio(v)) < 0.05                    # en el centro del carril
    v.y = j * M.B - M.CALZADA + 0.5                              # pegado al bordillo
    assert p.vol_carril_desvio(v) > 0.6
    p.actualizar_volante(0.05)
    assert v.canal.pan > 0.4
    v.y = j * M.B + 1.0                                          # en el carril contrario
    assert p.vol_carril_desvio(v) < -1.0
    p.actualizar_volante(0.05)
    assert v.canal.pan < -0.8
    p.cfg["volante_carril"] = "no"
    p.actualizar_volante(0.05)
    assert v.canal.pan == 0.0


def test_el_tono_del_carril(robot, monkeypatch):
    p = _partida(robot, conduccion="libre", volante_carril="tono")
    v = _al_volante(p, 1.5 * M.B, 3 * M.B - M.CALZADA + 0.5, 90.0, 6.0)
    oidos = _oido(p, monkeypatch)
    p._t_carril = 0
    p.actualizar_volante(0.05)
    assert ("tono_carril" in _nombres(oidos)) and oidos[-1][1]["pan"] > 0.4
    assert v.canal.pan == 0.0


def test_la_cuenta_atras_de_los_giros(robot, monkeypatch):
    p = _partida(robot, conduccion="libre")
    j = 3
    v = _al_volante(p, 2 * M.B - 60, j * M.B - M.CARRIL, 90.0, 10.0)
    p.gps = {"ruta": [(2 * M.B, j * M.B), (2 * M.B, (j + 1) * M.B)], "dest": (2 * M.B, (j + 1) * M.B), "nombre": "Prueba", "clave": None,
             "radio": None, "auto": True, "sigue": None, "final": False, "recordado": None, "anterior": None}
    r = p.vol_giro_ruta(v)
    assert r is not None and r[1] < -45                          # hacia el norte, girando desde el este: a la izquierda
    oidos = _oido(p, monkeypatch)
    for d in (60, 25, 18, 11, 4):
        v.x = 2 * M.B - d
        p._vol_cuenta(v)
    pitidos = [kw for n, kw in oidos if n == "tono_cuenta_giro"]
    assert len(pitidos) == 3 and pitidos[-1]["tono"] > pitidos[0]["tono"] and all(k["pan"] < 0 for k in pitidos)
    p.cfg["volante_cuenta"] = False
    p._cuenta = None
    oidos.clear()
    p.actualizar_volante(0.05)
    assert "tono_cuenta_giro" not in _nombres(oidos)


def test_el_tono_de_frenada(robot, monkeypatch):
    p = _partida(robot, conduccion="libre")
    j = 3
    v = _al_volante(p, 2 * M.B - 25, j * M.B - M.CARRIL, 90.0, 30.0)
    p.gps = {"ruta": [(2 * M.B, j * M.B), (2 * M.B, (j + 1) * M.B)], "dest": (2 * M.B, (j + 1) * M.B), "nombre": "Prueba", "clave": None,
             "radio": None, "auto": True, "sigue": None, "final": False, "recordado": None, "anterior": None}
    assert p.vol_frenada(v) > VO.AJ("frenada_umbral") * 2
    oidos = _oido(p, monkeypatch)
    p._t_frenada = 0
    p._vol_frenada(v, 0.05)
    assert "tono_frenada" in _nombres(oidos)
    v.vel = 3.0
    assert p.vol_frenada(v) < VO.AJ("frenada_umbral")


# ====================================================================== 6. el copiloto
def _persecucion(p):
    x, y = p.pos()
    o = p.crear_vehiculo("utilitario", x + 30, y, 1, "huida", None, None)
    o.vel = 8.0
    return o


def test_el_copiloto_canta_las_curvas(robot):
    p = _partida(robot)
    j = 3
    v = _al_volante(p, 2 * M.B - 45, j * M.B - M.CARRIL, 90.0, 12.0)
    _persecucion(p)
    p.gps = {"ruta": [(2 * M.B, j * M.B), (2 * M.B, (j - 1) * M.B), (2 * M.B + 30, (j - 1) * M.B)], "dest": (2 * M.B + 30, (j - 1) * M.B), "nombre": "Prueba",
             "clave": None, "radio": None, "auto": True, "sigue": None, "final": False, "recordado": None, "anterior": None}
    assert p.copiloto_activo()
    n = len(robot.app.voz.registro)
    p._copiloto(v, 0.05)
    dicho = _dicho(robot, n)
    assert "Copiloto:" in dicho and "derecha" in dicho.lower()
    p.cfg["copiloto"] = "no"
    assert not p.copiloto_activo()


def test_el_copiloto_es_quien_va_contigo(robot):
    p = _partida(robot, genero="m")
    v = _al_volante(p, 2 * M.B - 45, 3 * M.B - M.CARRIL, 90.0, 12.0)
    _persecucion(p)
    a = Persona("aliado", v.x, v.y, "Rosa")
    p.personas.append(a)
    assert p.copiloto_nombre() == "Rosa"
    p.gps = {"ruta": [(2 * M.B, 3 * M.B), (2 * M.B, 2 * M.B), (2 * M.B + 30, 2 * M.B)], "dest": (2 * M.B + 30, 2 * M.B), "nombre": "Prueba",
             "clave": None, "radio": None, "auto": True, "sigue": None, "final": False, "recordado": None, "anterior": None}
    n = len(robot.app.voz.registro)
    p._copiloto(v, 0.05)
    assert "Rosa" in _dicho(robot, n)


def test_el_copiloto_avisa_de_un_coche_parado(robot):
    p = _partida(robot, copiloto="poco")
    v = _al_volante(p, 1.2 * M.B, 3 * M.B - M.CARRIL, 90.0, 12.0)
    _persecucion(p)
    parado = p.crear_vehiculo("utilitario", v.x + 40, v.y, 1, "trafico", None, None)
    parado.vel = 0.0
    assert not p._cop_peligros(v, "poco")                        # hablando poco, solo los de la policía
    peligros = p._cop_peligros(v, "normal")
    assert any(k[0] == "parado" for k, _ in peligros)


# ====================================================================== 7. el golpe que viene y quién te apunta
def _enemigo(p, arma, dx=1.2, dy=0.0):
    x, y = p.pos()
    e = Persona("enemigo", x + dx, y + dy, "Matón")
    e.hostil, e.estado, e.activo, e.arma = True, "ataca", True, arma
    e.agresor = True
    p.personas.append(e)
    return e


def test_el_aviso_del_golpe_y_esquivarlo(robot, monkeypatch):
    p = _partida(robot)
    e = _enemigo(p, "punos")
    oidos = _oido(p, monkeypatch)
    e.t_disparo = 0.5
    p.amen_paso(e, True)
    assert "tono_golpe" in _nombres(oidos)
    p.amen_agacharse()
    assert p.amen_esquivado(e)
    assert "esquiva" in _nombres(oidos)
    # sin agacharse, no se esquiva
    e.amen_golpe = False
    e.t_disparo = 0.6
    p.amen_paso(e, True)
    e.t_disparo = 0.5
    p.amen_paso(e, True)
    p._amen_esquiva_t = -99
    assert not p.amen_esquivado(e)


def test_esquivar_jugando(robot):
    p = _partida(robot)
    e = _enemigo(p, "punos")
    salud = p.j.salud
    e.t_disparo = 0.7
    robot.frames(8)                                              # suena el aviso
    assert getattr(e, "amen_golpe", False)
    robot.tecla(pygame.K_x)                                      # te agachas
    robot.frames(30)
    assert p.j.stats.get("esquivados", 0) >= 1 and p.j.salud == salud


def test_te_apuntan(robot, monkeypatch):
    p = _partida(robot, avisos_amenaza="todo_voz")
    e = _enemigo(p, "pistola", dx=12.0)
    oidos = _oido(p, monkeypatch)
    e.t_disparo = 0.8
    n = len(robot.app.voz.registro)
    p.amen_paso(e, False)
    assert "tono_te_apuntan" in _nombres(oidos) and oidos[-1][1]["xy"] == (e.x, e.y)
    assert "Te apuntan" in _dicho(robot, n)
    oidos.clear()
    p.amen_paso(e, False)                                        # el mismo tirador no repite enseguida
    assert not oidos
    p.cfg["avisos_amenaza"] = "golpes"
    e.amen_apunta_t = -99
    p.amen_paso(e, False)
    assert not oidos
    p.cfg["avisos_amenaza"] = "no"
    e.t_disparo = 0.5
    p.amen_paso(e, True)
    assert not oidos


# ====================================================================== 8. apuntar a mano
def test_apuntar_a_mano(robot, monkeypatch):
    p = _partida(robot, punteria="a_mano")
    p.dar_arma("pistola", 50)
    p.elegir_arma(None)
    p.j.arma = "pistola"
    p.j.armas["pistola"]["cargador"] = 12
    x, y = p.pos()
    e = _enemigo(p, None, dx=0.0, dy=12.0)                     # al norte
    e.salud = 1000.0
    p.j.rumbo = 90.0                                             # mirando al este
    assert p.mira_a_mano() and p.mira_blanco(30) is None
    oidos = _oido(p, monkeypatch)
    p.atacar()
    assert e.salud == 1000.0 and "bala_impacto" in _nombres(oidos)
    # la A gira la mira hacia el norte; el clic se acelera hasta el doble toque
    for _ in range(int(90 / OR.AJ("frente_grados")) * 6):
        if p.mira_blanco(30) is not None:
            break
        robot.tecla(pygame.K_a)
    assert p.mira_blanco(30) is e
    p._t_mira = 0
    p.actualizar_amenazas(0.05)
    assert "tono_mira_blanco" in _nombres(oidos)
    p.j.t_ataque = 0
    monkeypatch.setattr("random.random", lambda: 0.0)
    p.atacar()
    assert e.salud < 1000.0
    # con completa, la A vuelve a ser el escáner
    p.cfg["punteria"] = "completa"
    assert not p.mira_girar(1)


# ====================================================================== 9. el botín suena
def test_el_botin_suena_segun_el_filtro(robot):
    p = _partida(robot)
    din = Objeto("dinero", "Dinero", 0, 0)
    arma = Objeto("arma", "Pistola en el suelo", 0, 0)
    mun = Objeto("municion", "Munición", 0, 0)
    otro = Objeto("mision", "Paquete", 0, 0)
    assert (p.botin_sonido(din), p.botin_sonido(arma), p.botin_sonido(mun)) == ("loc_botin_dinero", "loc_botin_arma", "loc_botin_municion")
    p.cfg["botin_suena"] = "dinero"
    assert p.botin_sonido(din) and p.botin_sonido(arma) is None and p.botin_sonido(mun) is None
    p.cfg["botin_suena"] = "armas"
    assert p.botin_sonido(din) is None and p.botin_sonido(arma) and p.botin_sonido(mun)
    p.cfg["botin_suena"] = "no"
    assert p.botin_sonido(din) is None and p.botin_sonido(otro) == "loc_objeto"


def test_el_botin_suena_desde_el_suelo(robot):
    p = _partida(robot, recoger_al_pasar=False)
    x, y = p.pos()
    o = Objeto("dinero", "Dinero en el suelo", x + 6, y)
    p.objetos.append(o)
    robot.frames(30)
    assert o.canal is not None and o.canal.nombre == "loc_botin_dinero"
    p.cfg["botin_suena"] = "armas"
    robot.frames(30)
    assert o.canal is None


# ====================================================================== 10. varias balizas
def test_varias_balizas(robot, monkeypatch):
    p = _partida(robot)
    casa = next(l for l in p.mundo.lugares.values() if l.tipo == "casa")
    p.j.propiedades.append(casa.id)
    x, y = p.pos()
    p.marc_lista().append({"nombre": "Mi esquina", "mapa": p.mundo.id, "x": x + 100, "y": y, "nota": "", "baliza": True})
    p.acompanante = {"pid": "x", "nombre": "Lola", "x": x - 60, "y": y}
    assert p.balizas_puntos() == []                              # de serie, solo el GPS
    p.cfg["balizas_varias"] = True
    claves = [b[0] for b in p.balizas_puntos()]
    assert claves == ["casa", "marcador", "companero"]
    oidos = _oido(p, monkeypatch)
    for _ in range(4):
        p._balizas_paso(1.0)
    son = set(_nombres(oidos))
    assert {"baliza_marcador", "baliza_companero"} <= son
    p.cfg["baliza_companero"] = False
    assert "companero" not in [b[0] for b in p.balizas_puntos()]
    p.acompanante = None
