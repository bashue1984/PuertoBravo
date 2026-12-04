"""Issue 58 (1.8.0): más para los vehículos. Nitro, turbo, escape deportivo, claxon a elegir de oído, neumáticos a prueba
de balas, detector de radares y compartimento oculto; saltos con rampa; paracaídas; retos con medalla de las escuelas de
vuelo y de navegación; carreras aéreas; y buceo con propulsor por los pecios. Con los datos, el editor, el mando, la ayuda,
el servidor y las partidas anteriores."""
import math
import os

import pygame
import pytest

from juego import acrobacias, escuelas, mando, mundo as M, pecios, sistemas, tuneo, ayuda
from juego.entidades import Jugador, Persona
from juego.menus import Menu


@pytest.fixture
def datos_de_serie():
    yield
    M.cargar_datos()


def _partida(robot, **opciones):
    p = robot.nueva_partida()
    for k, v in dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada", **opciones).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    for v in [v for v in p.vehiculos if v is not p.j.veh]:
        p.quitar_vehiculo(v)
    p.personas = []
    p.t_poblar = 1e9
    return p


def _coche(robot, p, modelo="sedan", x=None, y=None, d=0, mejoras=None):
    if p.j.veh:
        p.salir_vehiculo(forzado=True)
    x = p.j.x + 3 if x is None else x
    y = p.j.y if y is None else y
    v = p.crear_vehiculo(modelo, x, y, d, None)
    v.cerrado = False
    if mejoras:
        sistemas.poner(v, mejoras)
    p.j.x, p.j.y = x, y
    p._subir(v, False, callar=True)
    robot.frames(2)
    return v


def _dijo(robot, aj, clave):
    """¿Ha dicho alguna de las frases de esa lista de los datos? Se mira el trozo de antes del primer hueco."""
    texto = robot.dicho()
    return any(f.split("{")[0].strip()[:30] in texto for f in aj.lista(clave))


def _al_juego(robot, p):
    for _ in range(12):
        if robot.app.pila[-1] is p:
            return
        robot.tecla(pygame.K_ESCAPE)
    while robot.app.pila[-1] is not p:
        robot.app.pila.pop()


# ====================================================================== datos y editor
def test_los_datos_traen_todo_y_el_editor_lo_edita():
    d = M.cargar_datos()
    efectos = {m["efecto"] for m in sistemas.MEJORAS.values()}
    assert {"nitro", "turbo", "deportivo", "claxon", "antibalas", "detector", "oculto"} <= efectos
    for clave in ("tuneo", "claxones", "saltos", "rampas", "paracaidas", "paracaidas_saltos", "dianas", "escuelas", "retos", "buceo", "pecios"):
        assert d[clave], clave
        assert clave in M.SECCIONES_VIDA
    assert len(tuneo.CLAXONES) >= 5 and len(acrobacias.RAMPAS) >= 10 and len(escuelas.RETOS) >= 6 and len(pecios.PECIOS) >= 4
    assert {r["escuela"] for r in escuelas.RETOS} == {"vuelo", "barco"}
    assert any(c.get("tipo") == "aire" for c in d["carreras"])
    from editor.esquema import ESQUEMAS, SECCIONES
    claves = {s[0] for s in SECCIONES}
    for clave in ("tuneo", "claxones", "saltos", "rampas", "paracaidas", "paracaidas_saltos", "dianas", "escuelas", "retos", "buceo", "pecios"):
        assert clave in claves
    assert {"nitro", "oculto"} <= {o[0] for o in next(cp for cp in ESQUEMAS["mejora"]["campos"] if cp["k"] == "efecto")["ops"]}
    assert {"tipo", "alturas", "inscripcion"} <= {cp["k"] for cp in ESQUEMAS["carrera"]["campos"]}


def test_los_sitios_de_los_datos_estan_donde_deben(robot):
    p = _partida(robot)
    for r in acrobacias.RAMPAS:                                  # cada rampa, en una calzada, con calzada donde cae
        m = p.mapas[r["mapa"]]
        dx, dy = M.DIRS[r["dir"]]
        for s in (0, r["largo"] * 1.5):
            assert m.superficie(r["x"] + dx * s, r["y"] + dy * s) == "calzada", (r["id"], s)
    for dn in acrobacias.DIANAS:
        assert p.mapas[dn["mapa"]].transitable(dn["x"], dn["y"]), dn["id"]
    for s in acrobacias.SALTOS_EDIFICIO.values():
        assert s["lugar"] in p.lugares and any(dn["id"] == s["diana"] for dn in acrobacias.DIANAS)
    for r in escuelas.RETOS:
        assert r["vehiculo"] in p.modelos and r["salida"] in p.lugares
        if r["escuela"] == "barco":
            assert all(p.mapas["mar"].superficie(q["x"], q["y"]) == "agua" for q in r["puntos"]), r["id"]
    for pe in pecios.PECIOS:
        assert p.mapas[pe["mapa"]].superficie(pe["x"], pe["y"]) == "agua"
        for c in pe["cosas"]:
            assert not c["objeto"] or c["objeto"] in __import__("juego.mochila", fromlist=["x"]).CATALOGO, c
    for nombre in [c["sonido"] for c in tuneo.CLAXONES] + ["nitro", "turbo", "motor_escape_deportivo", "petardeo", "detector_radar", "rampa_aviso", "salto", "salto_aterriza",
                                                           "viento_caida", "paracaidas_abrir", "paracaidas_planeo", "paracaidas_toma", "medalla", "puente_eco", "propulsor",
                                                           "pecio_sonar", "pecio_cruje", "compartimento"]:
        assert nombre in p.mez.sonidos, nombre


# ====================================================================== nitro, turbo, escape y claxon
def test_el_nitro_empuja_gasta_cargas_y_se_recarga(robot):
    p = _partida(robot)
    v = _coche(robot, p)
    robot.tecla(pygame.K_s)
    assert _dijo(robot, tuneo.AJ, "frases_nitro_sin")
    sistemas.poner(v, {"nitro": 1})
    assert tuneo.cargas(v) == 2
    robot.frames(60, mantener=(pygame.K_UP,))
    tope = p.velocidad_maxima(v)
    v.vel = tope
    robot.tecla(pygame.K_s)
    assert _dijo(robot, tuneo.AJ, "frases_nitro") and tuneo.cargas(v) == 1
    robot.frames(30, mantener=(pygame.K_UP,))
    assert v.vel > tope * 1.05                                   # pasa de su punta mientras dura
    robot.frames(120, mantener=(pygame.K_UP,))
    robot.tecla(pygame.K_s)
    robot.frames(130, mantener=(pygame.K_UP,))
    assert tuneo.cargas(v) == 0
    robot.tecla(pygame.K_s)
    assert _dijo(robot, tuneo.AJ, "frases_nitro_vacio")
    assert "1 de 3" not in sistemas.resumen(v) and "0 de 2 cargas" in sistemas.resumen(v)
    # las cargas gastadas van con el vehículo, también al guardarlo
    assert p.a_dict()["veh"]["mejoras"]["nitro_usado"] == 2
    # y en el taller se recargan
    from juego.menus import Opcion
    ops = sistemas.opciones_taller(p, v, Opcion)
    recargar = next(o for o in ops if o.texto.startswith("Recargar el nitro"))
    p.j.dinero = 1000
    recargar.accion()
    assert tuneo.cargas(v) == 2 and p.j.dinero == 1000 - 2 * tuneo.AJ.entero("nitro_recarga")


def test_turbo_y_escape_deportivo_se_notan_y_se_oyen(robot):
    p = _partida(robot)
    v = _coche(robot, p)
    a0, vel0 = sistemas.factor_aceleracion(v), sistemas.factor_velocidad(v)
    oido0, vol0 = sistemas.factor_oido_policia(v), sistemas.factor_motor_volumen(v)
    sistemas.poner(v, {"turbo": 2, "escape_deportivo": 1})
    assert sistemas.factor_aceleracion(v) > a0 and sistemas.factor_velocidad(v) > vel0
    assert sistemas.factor_oido_policia(v) > oido0 and sistemas.factor_motor_volumen(v) > vol0
    robot.frames(60, mantener=(pygame.K_UP,))
    assert p._escape_canal is not None                           # el rugido del escape suena con el motor
    p.salir_vehiculo(forzado=True)
    robot.frames(2)
    assert p._escape_canal is None


def test_el_claxon_se_elige_de_oido_y_suena_con_la_h(robot):
    p = _partida(robot)
    v = _coche(robot, p)
    assert p.claxon_de(v) == "claxon"
    from juego.menus import Opcion
    op = next(o for o in sistemas.opciones_taller(p, v, Opcion) if o.texto.startswith("Elegir el claxon"))
    op.accion()
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and m.titulo == "Claxones"
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto.startswith("Claxon de dos tonos"))
    robot.tecla(pygame.K_RIGHT)                                  # lo oyes antes de montarlo
    p.j.dinero = 1000
    robot.tecla(pygame.K_RETURN)
    assert p.claxon_de(v) == "claxon_doble" and "Claxon montado" in robot.dicho() and p.j.dinero == 850
    assert p.es_mio(v) and "claxon: claxon de dos tonos" in sistemas.resumen(v)
    _al_juego(robot, p)
    robot.tecla(pygame.K_h)


def test_ruedas_a_tiros_y_neumaticos_a_prueba_de_balas(robot, monkeypatch):
    p = _partida(robot)
    v = _coche(robot, p)
    monkeypatch.setitem(tuneo.AJ.n, "rueda_tiro_pct", 100)
    p.tiro_a_ruedas(v)
    assert v.pinchada and v.reventada and p.factor_averia_velocidad(v) < 1.0     # se nota aunque no juegues con averías
    p.j.dinero = 5000
    from juego import menus_juego as mj
    lugar = next(l for l in p.mundo.lugares.values() if l.tipo == "taller")
    mj._taller(p, lugar)
    robot.app.pila[-1].opciones[0].accion()                      # reparar también cambia la rueda reventada
    assert not v.pinchada and not v.reventada
    _al_juego(robot, p)
    sistemas.poner(v, {"antibalas": 1})
    p.tiro_a_ruedas(v)
    assert not v.pinchada and _dijo(robot, tuneo.AJ, "frases_antibalas")


def test_el_detector_avisa_de_la_policia_cerca(robot):
    p = _partida(robot)
    v = _coche(robot, p, mejoras={"detector": 1})
    agente = Persona("policia", v.x + 60, v.y, "Agente")
    p.personas.append(agente)
    p._t_detector = 0.0                                          # sin patrullas en la calle, la partida quita al agente enseguida
    robot.frames(1)
    assert _dijo(robot, tuneo.AJ, "frases_detector")


def test_el_aviso_del_detector_se_elige_en_opciones(robot, monkeypatch):
    """Foro, 1.8.4: «suena un constante beep... ¿hay forma de quitarlo?». Opción El detector de radares avisa."""
    from juego.config import OPCIONES, POR_DEFECTO
    assert POR_DEFECTO["detector_aviso"] == "todo" and OPCIONES["detector_aviso"] == ["todo", "pitido", "voz", "no"]
    p = _partida(robot)
    v = _coche(robot, p, mejoras={"detector": 1})
    sonados = []
    original = p.son
    monkeypatch.setattr(p, "son", lambda nombre, *a, **k: (sonados.append(nombre), original(nombre, *a, **k))[1])
    trozos = [f.split("{")[0].strip()[:30] for f in tuneo.AJ.lista("frases_detector")]
    for aviso, pita, habla in (("no", False, False), ("pitido", True, False), ("voz", False, True), ("todo", True, True)):
        p.cfg["detector_aviso"] = aviso
        sonados.clear()
        n = len(robot.app.voz.registro)
        p.personas.append(Persona("policia", v.x + 60, v.y, "Agente"))
        p._t_detector, p._t_detector_voz = 0.0, -1e9
        p.tuneo_paso(v, 0.016, set())
        dicho = " ".join(str(r) for r in robot.app.voz.registro[n:])
        assert ("detector_radar" in sonados) == pita, aviso
        assert any(t in dicho for t in trozos) == habla, aviso


def test_el_compartimento_oculto_esconde_lo_que_llevas(robot, monkeypatch):
    p = _partida(robot)
    v = _coche(robot, p, mejoras={"compartimento": 3})
    p.j.mochila.append({"id": "reloj", "robado": True})
    monkeypatch.setattr(tuneo.random, "random", lambda: 0.0)
    assert p.oculto_cacheo(p.moc_comprometido()) == ""
    assert _dijo(robot, tuneo.AJ, "frases_oculto_salva")
    assert p.oculto_esconde()                                    # al detenerte vale lo mismo: no te lo quitan
    p._oculto = None
    monkeypatch.setattr(tuneo.random, "random", lambda: 0.99)
    assert p.oculto_cacheo(p.moc_comprometido()) and _dijo(robot, tuneo.AJ, "frases_oculto_falla")
    p._oculto = None
    sistemas.poner(v, {})
    assert p.oculto_cacheo("un reloj") == "un reloj" and not p.oculto_esconde()


# ====================================================================== saltos
def _ante_rampa(robot, p, ident, kmh, desv=0.0):
    r = next(x for x in acrobacias.RAMPAS if x["id"] == ident)
    if p.mundo.id != r["mapa"]:
        p.cambiar_mapa(r["mapa"], r["x"], r["y"])
    dx, dy = M.DIRS[r["dir"]]
    v = _coche(robot, p, x=r["x"] - dx * 50, y=r["y"] - dy * 50, d=r["dir"])
    v.rumbo = (r["rumbo"] + desv) % 360
    v.vel = kmh / 3.6
    return r, v


def test_un_salto_limpio_se_avisa_se_premia_y_queda_en_la_lista(robot):
    p = _partida(robot, conduccion="libre", frenada_auto=False)
    r, v = _ante_rampa(robot, p, "rampa_constitucion", 100)
    dinero = p.j.dinero
    for _ in range(150):
        robot.frames(1, mantener=(pygame.K_UP,))
        if r["id"] in p.j.saltos:
            break
    texto = robot.dicho()
    assert _dijo(robot, acrobacias.AJ, "frases_alineado") and "75 por hora" in texto, texto
    assert _dijo(robot, acrobacias.AJ, "frases_despegue") and _dijo(robot, acrobacias.AJ, "frases_limpio") and r["id"] in p.j.saltos
    assert p.j.dinero == dinero + r["premio"] and "Salto nuevo en tu lista" in texto
    assert p.saltos_txt().startswith("Saltos limpios: 1 de")


def test_sin_velocidad_no_hay_salto(robot):
    p = _partida(robot, conduccion="libre", frenada_auto=False)
    r, v = _ante_rampa(robot, p, "rampa_constitucion", 30)
    dx, dy = M.DIRS[r["dir"]]
    v.x, v.y = r["x"] - dx * 8, r["y"] - dy * 8
    robot.frames(60)
    assert _dijo(robot, acrobacias.AJ, "frases_corto") and r["id"] not in p.j.saltos


def test_en_un_servidor_el_salto_cuenta_sin_premio(robot):
    p = _partida(robot, conduccion="libre", frenada_auto=False)
    r, v = _ante_rampa(robot, p, "rampa_constitucion", 100)
    p.en_servidor = True
    dinero = p.j.dinero
    try:
        for _ in range(150):
            robot.frames(1, mantener=(pygame.K_UP,))
            if r["id"] in p.j.saltos:
                break
    finally:
        p.en_servidor = False
    assert r["id"] in p.j.saltos and p.j.dinero == dinero and "sin premio" in robot.dicho()


# ====================================================================== paracaídas
def test_saltar_desde_la_torre_abrir_y_tomar_tierra_en_la_diana(robot):
    p = _partida(robot)
    torre = p.lugares["torre"]
    p.j.x, p.j.y = p.mundo.punto_libre(torre.x, torre.y)
    from juego import menus_juego as mj
    mj.interactuar_lugar(p, torre) if hasattr(mj, "interactuar_lugar") else p.interactuar()
    m = robot.app.pila[-1]
    op = next(o for o in m.opciones if o.texto.startswith("Subir a lo alto"))
    op.accion()
    assert "No llevas paracaídas" in robot.dicho() and p.caida is None
    p.j.paracaidas = 1
    op.accion()
    assert p.caida is not None and p.j.paracaidas == 0 and "180 metros" in robot.dicho()
    robot.frames(30)
    robot.tecla(pygame.K_s)
    assert p.caida["abierto"] and "Paracaídas abierto" in robot.dicho()
    # se lleva hacia la diana: la ponemos justo debajo para probar los puntos
    d = p.caida["diana"]
    p.j.x, p.j.y = d["x"] + 2, d["y"]
    p.caida["viento"] = (0.0, 0.0)
    p.caida["alt"] = 2.0
    dinero = p.j.dinero
    robot.frames(30, mantener=(pygame.K_DOWN,))
    assert p.caida is None and _dijo(robot, acrobacias.AJP, "frases_toma")
    assert p.j.paracaidismo[d["id"]] == 100 and p.j.dinero == dinero + 100 * acrobacias.AJP.entero("euros_punto")


def test_si_no_lo_abres_se_abre_solo_con_toma_dura(robot):
    p = _partida(robot)
    p.j.paracaidas = 1
    p.empezar_caida(120, "edificio")
    salud = p.j.salud
    for _ in range(30 * 60):
        robot.frames(1)
        if p.caida is None:
            break
    texto = robot.dicho()
    assert p.caida is None and "abridor automático" in texto and p.j.salud < salud


def test_saltar_de_un_helicoptero_en_apuros(robot):
    robot.app.vuelo_en_pruebas = True
    p = _partida(robot)
    p.cfg["vuelo_real"] = True
    v = _coche(robot, p, modelo="helicoptero")
    p.vuelo_prep(v)
    v.fase, v.alt = "vuelo", 300.0
    robot.tecla(pygame.K_s, pygame.KMOD_SHIFT)
    assert "No llevas paracaídas" in robot.dicho()
    p.j.paracaidas = 2
    robot.tecla(pygame.K_s, pygame.KMOD_SHIFT)
    assert "Pulsa otra vez" in robot.dicho() and p.j.veh is v
    robot.tecla(pygame.K_s, pygame.KMOD_SHIFT)
    assert p.j.veh is None and p.caida is not None and p.caida["alt"] == 300.0 and p.j.paracaidas == 1
    robot.frames(30 * 6)
    assert v.muerto and _dijo(robot, acrobacias.AJP, "frases_aparato")
    robot.tecla(pygame.K_RETURN)                                 # Intro también lo abre (el botón de interactuar del mando)
    assert p.caida is None or p.caida["abierto"]


# ====================================================================== retos de las escuelas
def test_reto_de_vuelo_bajo_el_puente_con_medalla(robot):
    robot.app.vuelo_en_pruebas = True
    p = _partida(robot)
    p.cfg["vuelo_real"] = True
    r = next(x for x in escuelas.RETOS if x["id"] == "reto_puente")
    campo = p.lugares[r["salida"]]
    p.j.x, p.j.y = p.mundo.punto_libre(campo.x, campo.y)
    escuelas.menu_retos(p, campo, "vuelo")
    m = robot.app.pila[-1]
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto.startswith(r["nombre"]))
    robot.tecla(pygame.K_RETURN)
    v = p.j.veh
    assert v is not None and v.modelo["id"] == "helicoptero" and p.reto is not None
    robot.frames(30 * 4)
    assert "¡Ya!" in robot.dicho()
    v.fase = "vuelo"
    puente, faro = r["puntos"]
    v.x, v.y, v.alt = puente["x"], puente["y"], 80.0                       # por encima no vale
    robot.frames(3)
    assert "Por encima no vale" in robot.dicho() and p.reto["i"] == 0
    v.x, v.y = puente["x"] + 200, puente["y"] + 200
    robot.frames(2)
    v.x, v.y, v.alt = puente["x"], puente["y"], 35.0
    robot.frames(3)
    assert _dijo(robot, escuelas.AJ, "frases_bajo_puente")
    v.x, v.y = faro["x"], faro["y"]
    robot.frames(3)
    v.x, v.y, v.vel = r["final_x"], r["final_y"], 0.0
    p.j.dinero = 0
    p._vuelo_toca_tierra(v)
    assert p.reto is None and p.j.retos[r["id"]]["m"] == 3 and p.j.dinero == sum(r["premios"])
    assert "Medalla de oro" in robot.dicho()


def test_reto_de_vuelo_contra_el_puente(robot):
    robot.app.vuelo_en_pruebas = True
    p = _partida(robot)
    p.cfg["vuelo_real"] = True
    r = next(x for x in escuelas.RETOS if x["id"] == "reto_puente")
    campo = p.lugares[r["salida"]]
    p.empezar_reto(r, campo)
    v = p.j.veh
    robot.frames(30 * 4)
    v.fase = "vuelo"
    q = r["puntos"][0]
    v.x, v.y, v.alt = q["x"], q["y"], q["alt_max"] + 5
    robot.frames(3)
    assert p.reto is None and _dijo(robot, escuelas.AJ, "frases_puente_choque")


def test_reto_de_atraque_en_el_mar(robot):
    p = _partida(robot)
    r = next(x for x in escuelas.RETOS if x["id"] == "reto_atraque")
    emb = p.lugares[r["salida"]]
    p.j.x, p.j.y = p.mundo.punto_libre(emb.x, emb.y)
    p.empezar_reto(r, emb)
    v = p.j.veh
    assert p.mundo.id == "mar" and v.modelo["id"] == "lancha"
    robot.frames(30 * 4)
    q = r["puntos"][0]
    v.x, v.y = q["x"], q["y"]
    robot.frames(3)
    assert "atracar" in robot.dicho()
    v.x, v.y, v.vel = r["final_x"] + 3, r["final_y"], 0.0
    robot.frames(40)
    assert p.reto is None and r["id"] in p.j.retos and "Nota" in robot.dicho()
    assert "Medallas de las escuelas: " in p.medallas_txt()


def test_los_retos_salen_en_los_campos_y_embarcaderos(robot):
    p = _partida(robot)
    from juego import vuelo_pantalla, menus_lugares
    textos = [o.texto for o in vuelo_pantalla.opciones_campo(p, p.lugares["helipuerto_pb"])]
    assert any(t.startswith("Escuela de vuelo") for t in textos) and any(t.startswith("Comprar un paracaídas") for t in textos)
    assert any(t == "Carreras aéreas" for t in textos)
    menus_lugares.embarcadero(p, p.lugares["emb_puerto"])
    assert any(o.texto.startswith("Escuela de navegación") for o in robot.app.pila[-1].opciones)
    _al_juego(robot, p)
    menus_lugares.nautica(p, p.lugares["nautica_pb"])
    assert any(o.texto.startswith("Equipo de buceo con propulsor") for o in robot.app.pila[-1].opciones)


# ====================================================================== carreras aéreas
def test_carrera_aerea_pide_la_altura_de_cada_punto(robot):
    robot.app.vuelo_en_pruebas = True
    p = _partida(robot)
    p.cfg["vuelo_real"] = True
    campo = p.lugares["helipuerto_pb"]
    c = escuelas.carreras_aire(p, campo.mapa)[0]
    p.j.x, p.j.y = p.mundo.punto_libre(campo.x, campo.y)
    p.j.dinero = 1000
    escuelas.menu_carreras_aire(p, campo)
    m = robot.app.pila[-1]
    m.i = 0
    robot.tecla(pygame.K_RETURN)
    v = p.j.veh
    assert v is not None and v.modelo["vuela"] and p.trabajo and p.trabajo["tipo"] == "carrera" and p.j.dinero == 1000 - c["inscripcion"]
    assert "entre" in p.trabajo["texto"] or "por encima" in p.trabajo["texto"]
    v.fase = "vuelo"
    x, y = c["puntos"][1]
    v.x, v.y, v.alt = x, y, 50.0
    robot.frames(2)
    assert p.trabajo["idx"] == 1 and "Altura equivocada" in robot.dicho()
    v.alt = max(float(c["alturas"][0][0]) + 20, 50.0)
    robot.frames(2)
    assert p.trabajo["idx"] == 2
    # en el sitio de carreras de tierra no salen las aéreas
    assert all(cc.get("tipo") != "aire" for cc in p.datos["carreras"] if cc["id"] in ("c1", "c2"))


# ====================================================================== buceo y pecios
def test_bucear_con_propulsor_encuentra_lo_de_los_pecios(robot):
    p = _partida(robot)
    pe = next(x for x in pecios.PECIOS if x["id"] == "pecio_gaviota")
    p.cambiar_mapa("mar", pe["x"] + 100, pe["y"])
    p.j.equipo_buceo = True
    robot.frames(3)
    assert p.nadando
    robot.tecla(pygame.K_x)
    assert p.buceando and "propulsor" in robot.dicho()
    robot.frames(30 * 4)
    p.j.x, p.j.y = pe["x"], pe["y"]
    p.aire = p.aguante = 100.0
    for _ in range(30 * 20):
        robot.frames(1)
        p.aire = p.aguante = 100.0
        if len(p.j.pecios) >= len(pe["cosas"]):
            break
    assert len([x for x in p.j.pecios if x.startswith(pe["id"])]) == len(pe["cosas"]), robot.dicho()
    assert "La Gaviota Negra" in robot.dicho()
    assert any(x["id"] == "aparejos" for x in p.j.mochila)
    assert "Ya no queda nada" in robot.dicho()


def test_el_propulsor_corre_mas_y_el_aire_dura_mas(robot):
    p = _partida(robot)
    p.cambiar_mapa("mar", 1200.0, 800.0)
    robot.frames(2)
    robot.tecla(pygame.K_x)
    x0 = p.j.x
    robot.frames(30, mantener=(pygame.K_RIGHT,))
    sin = p.j.x - x0
    aire_sin = p.aire
    robot.tecla(pygame.K_x)
    p.aire = 100.0
    p.j.equipo_buceo = True
    robot.tecla(pygame.K_x)
    x0 = p.j.x
    robot.frames(30, mantener=(pygame.K_RIGHT,))
    assert p.j.x - x0 > 2 * sin and p.aire > aire_sin and p._canal_propulsor is not None
    robot.tecla(pygame.K_x)
    robot.frames(2)
    assert p._canal_propulsor is None


# ====================================================================== teclas, mando, ayuda y partidas anteriores
def test_teclas_nuevas_en_la_ayuda_y_en_el_mando():
    coche = dict(ayuda.TECLAS["coche"])
    assert "S" in coche and "Mayúsculas S" in coche and "Rampas" in coche and "Mayúsculas E" in coche
    assert "En caída libre" in dict(ayuda.TECLAS["pie"])
    assert mando.ACCIONES["nitro"][1] == pygame.K_s and mando.ACCIONES["paracaidas"][2] == pygame.KMOD_SHIFT
    assert pygame.K_s in mando.PALANCAS["coche"]
    assert any(e[1] == pygame.K_s and e[2] == pygame.KMOD_SHIFT for e in mando.MENU_ACCIONES)
    # la tecla del motor sigue siendo Mayúsculas E
    assert mando.ACCIONES["motor"][1] == pygame.K_e and mando.ACCIONES["motor"][2] == pygame.KMOD_SHIFT


def test_la_palanca_izquierda_arriba_da_el_nitro(robot):
    p = _partida(robot)
    v = _coche(robot, p, mejoras={"nitro": 1})
    v.vel = 10.0
    md = robot.app.mando
    md.simulado = True
    md.ejes["ly"] = -1.0                                         # arriba (el eje va al revés)
    md.actualizar(1 / 30)
    md.ejes["ly"] = 0.0
    md.actualizar(1 / 30)
    assert tuneo.cargas(v) == 1


def test_una_partida_anterior_carga_con_todo_a_cero(robot):
    viejo = Jugador().a_dict()
    for k in ("saltos", "paracaidas", "paracaidismo", "retos", "pecios", "equipo_buceo"):
        viejo.pop(k)
    j = Jugador()
    j.de_dict(viejo)
    assert j.saltos == [] and j.paracaidas == 0 and j.paracaidismo == {} and j.retos == {} and j.pecios == [] and j.equipo_buceo is False
    p = _partida(robot)
    from juego import menus_juego as mj
    mj.menu_acrobacias(p)
    m = robot.app.pila[-1]
    assert m.titulo == "Acrobacias, medallas y buceo" and m.opciones[0].texto.startswith("Saltos limpios: 0 de")
    m.opciones[0].accion()
    assert any("Pista:" in o.texto for o in robot.app.pila[-1].opciones)
