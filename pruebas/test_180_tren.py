"""Trabajo 1.8.0, issue 54: conducir el tren y el tranvía y trabajar de maquinista. La cabina se maneja como lo haría
una persona: con las teclas del manipulador, las puertas, la bocina y la megafonía, y se comprueba lo que dice el juego,
lo que paga, las quejas, las señales, los pasos a nivel, los sucesos, el robo con la policía, el mando, los datos, los
sonidos y el editor."""
import copy
import json
import os
import random

import pygame
import pytest

from juego import ferrocarril as F, mundo as M, rutas, sintesis, catalogo_sonidos
from juego.ferrocarril import AJ, Cabina
from juego.menus import Menu

NUEVOS = ["motor_locomotora", "freno_tren", "puertas_abrir", "puertas_cerrar", "megafonia_tren", "silbato_anden", "aviso_senal", "paso_nivel"]


@pytest.fixture
def datos_de_serie():
    yield
    M.cargar_datos()


def _partida(robot, licencia=True):
    p = robot.nueva_partida()
    p.j.dinero = 1000
    if licencia:
        p.j.titulos["ferroviario"] = {"s": 5, "ok": 1}
    return p


def _al_juego(robot, p):
    for _ in range(12):
        if robot.app.pila[-1] is p:
            return
        robot.tecla(pygame.K_ESCAPE)
    while robot.app.pila[-1] is not p:
        robot.app.pila.pop()


def _ir_a(p, l):
    """Pone al jugador en un lugar, a pie, como si hubiera llegado andando."""
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.teletransportar(l.x, l.y)


def _cabina(robot):
    c = robot.app.pila[-1]
    assert isinstance(c, Cabina), robot.dicho()
    return c


def _desde(robot, n):
    return " | ".join(robot.app.voz.registro[n:])


def _poner(robot, c, objetivo):
    """Lleva el manipulador a un punto con las flechas, como haría el jugador."""
    for _ in range(12):
        if c.mando == objetivo or c.emergencia:
            return
        robot.tecla(pygame.K_UP if c.mando < objetivo else pygame.K_DOWN)


def conducir(robot, c, hasta_parar=True, tope=60 * 400, bocina=True, puntual=False):
    """Un maquinista prudente: da tracción hasta un poco por debajo del límite, frena a tiempo antes de la próxima parada,
    de una señal en rojo o de un animal, toca la bocina en los pasos a nivel y para en la marca. Devuelve los fotogramas."""
    for n in range(tope):
        if c.hecho or robot.app.pila[-1] is not c:
            return n
        if c.terminando is not None:
            robot.frames(1)
            continue
        st = c.proxima()
        destino = st["s"] if st is not None else None
        if c.en_anden and (st is None or c.s < c.anden["s"] - 0.5):
            destino = c.anden["s"]                        # se ha quedado corto: avanza hasta la marca
        # lo que obliga a parar antes: una señal en rojo o averiada sin permiso, o un animal que no se ha ido
        for sg in c.R["senales"]:
            if not sg["pasada"] and sg["s"] > c.s and (sg["estado"] == "rojo" or (sg["estado"] == "averiada" and not sg["permiso"])):
                if destino is None or sg["s"] - 8 < destino:
                    destino = sg["s"] - 8
                break
        for e in c.sucesos:
            if e["tipo"] == "animal" and e["estado"] == "en_via" and e["s_obs"] > c.s and (destino is None or e["s_obs"] - 20 < destino):
                destino = e["s_obs"] - 20
        if bocina:
            for pn in c.R["pasos"]:
                if not pn["bocina"] and AJ("bocina_cerca") + 20 < pn["s"] - c.s < AJ("bocina_lejos") - 20:
                    robot.tecla(pygame.K_h)
        if c.en_anden and c.v < 0.05 and (destino is None or destino - c.s < 1):
            if hasta_parar:
                return n
        lim = c.limite() / 3.6
        # el límite que viene: frenar con tiempo para entrar en él
        for z in c.R["zonas"]:
            if z[0] > c.s and z[2] / 3.6 < lim:
                margen = (c.v ** 2 - (z[2] / 3.6) ** 2) / (2 * c.mod["freno"] * 0.6)
                if z[0] - c.s < margen + 15:
                    lim = min(lim, z[2] / 3.6)
        if c.s < c.amarillo_hasta:
            lim = min(lim, AJ("limite_amarillo") / 3.6)
        objetivo_v = max(0.0, lim - 1.5)
        if destino is not None:
            d = destino - c.s
            frenada = c.mod["freno"] * 0.55
            objetivo_v = min(objetivo_v, max(0.0, (2 * frenada * max(0.0, d - 0.5)) ** 0.5))
            if d < 6:
                objetivo_v = min(objetivo_v, max(0.6, d * 0.35))
            if d <= 0.4:
                objetivo_v = 0.0
        if c.puertas and not c.mercancias:
            objetivo_v = 0.0
        if c.v < objetivo_v - 0.4:
            quiero = c.N if objetivo_v - c.v > 3 else 1
        elif c.v > objetivo_v + 0.3:
            quiero = -c.N if c.v - objetivo_v > 2.5 or objetivo_v == 0 and c.v < 2 else -2
        else:
            quiero = 0
        if c.emergencia and c.v < 0.05:
            robot.tecla(pygame.K_SPACE)
        _poner(robot, c, quiero)
        robot.frames(1)
    raise AssertionError("El tren no ha llegado: " + robot.dicho())


def servicio_completo(robot, c, megafonia=True):
    """Conduce un servicio de viajeros entero: puertas, megafonía, silbato y cada parada."""
    for _ in range(40):
        if c.hecho:
            return
        if c.puertas:
            while c.t_embarque > 0:
                robot.frames(5)
            if c.anden is c.R["paradas"][-1]:
                robot.frames(80)
                continue
            robot.tecla(pygame.K_p)                     # cierra
            for _ in range(30 * 120):
                if c.t_silbato is None:
                    break
                robot.frames(1)
            if megafonia:
                robot.tecla(pygame.K_a)
        conducir(robot, c)
        if c.hecho:
            return
        if c.en_anden and not c.puertas and c.viajeros:
            robot.tecla(pygame.K_p)                     # abre
    raise AssertionError(robot.dicho())


# ============================================================ datos, sonidos y editor
def test_datos_del_tren_en_su_archivo(datos_de_serie):
    d = M.cargar_datos()
    crudo = json.load(open(os.path.join(rutas.DATOS, "ferrocarril.json"), encoding="utf-8"))
    for clave in M.SECCIONES_FERROCARRIL:
        assert crudo[clave] and d[clave], clave
    assert {"regional", "tranvia", "mercancias"} <= set(F.MODELOS)
    assert F.MODELOS["mercancias"]["freno"] < F.MODELOS["regional"]["freno"] and F.MODELOS["mercancias"]["largo"] > F.MODELOS["regional"]["largo"]
    tipos = {x["tipo"] for x in F.LINEAS}
    assert tipos == {"pasajeros", "mercancias", "tranvia"}
    assert {x["tipo"] for x in F.SUCESOS} == set(F.TIPOS_SUCESO)
    # cada número y cada frase de los ajustes está en los datos, y de ahí sale
    general = crudo["ferrocarril"][0]
    assert set(AJ._n) <= set(general) and set(AJ._l) <= set(general)
    assert len(AJ.lista("frases_megafonia")) > 1
    # la licencia, en los títulos de las academias
    assert any(t["id"] == F.TITULO for t in d["titulos"])
    # las líneas llevan a estaciones que existen; la de mercancías del puerto acaba en el embarcadero
    mapas = {c["id"]: c for c in d["mapas"]}
    for x in F.LINEAS:
        if x["tipo"] == "tranvia":
            assert x["mapa"] in mapas
        else:
            assert all(pp["mapa"] in mapas for pp in x["paradas"]), x["id"]
    assert any(pp.get("lugar") == "emb_puerto" for x in F.LINEAS for pp in x.get("paradas", []))


def test_un_mod_cambia_lineas_modelos_y_frases(datos_de_serie, monkeypatch, tmp_path):
    carpeta = tmp_path / "mods"
    carpeta.mkdir()
    (carpeta / "tren.json").write_text(json.dumps({
        "trenes": [{"id": "regional", "nombre": "Automotor viejo", "tipo": "tren", "vel_max": 80}],
        "lineas_tren": [{"id": "costa_mod", "nombre": "Línea del mod", "tipo": "pasajeros", "paradas": [{"mapa": "puerto_bravo"}, {"mapa": "cala_brava", "km": 3}], "salidas": ["9:00"]}],
        "ferrocarril": [{"id": "general", "frases_megafonia": ["Atención: {estacion}."]}]}), encoding="utf-8")
    monkeypatch.setattr(rutas, "MODS", str(carpeta))
    M.cargar_datos()
    assert F.MODELOS["regional"]["nombre"] == "Automotor viejo" and F.MODELOS["regional"]["vel_max"] == 80
    assert F.MODELOS["regional"]["freno"] == 1.0                     # lo que el mod no dice, de serie
    assert any(x["id"] == "costa_mod" for x in F.LINEAS) and any(x["id"] == "regional_costa" for x in F.LINEAS)
    assert AJ.lista("frases_megafonia") == ["Atención: {estacion}."]


def test_sonidos_nuevos_en_todos_los_packs():
    S = sintesis.generar()
    for n in NUEVOS:
        assert n in S, n
        assert os.path.exists(os.path.join(rutas.SONIDOS, n + ".flac")), n
        assert os.path.exists(os.path.join(rutas.base(), "componentes_extra", "sonidos_genny", "pack", n + ".flac")), n
        assert catalogo_sonidos.describir(n) != "Sonido del juego.", n
    assert sintesis.es_bucle("motor_locomotora") and sintesis.es_bucle("freno_tren") and sintesis.es_bucle("paso_nivel")
    assert not sintesis.es_bucle("puertas_cerrar")
    # cada uno con su semilla: los sonidos de antes no cambian
    viejo = sintesis.leer_audio(os.path.join(rutas.base(), "data", "sonidos", "por_defecto", "aterrizaje.flac"))
    assert abs(len(viejo) - len(S["aterrizaje"])) < 2
    # y los que usa la cabina existen
    for m in F.MODELOS.values():
        for k in ("motor", "rodar", "bocina"):
            assert m[k] in S, (m["id"], k)


def test_el_editor_cubre_el_tren(datos_de_serie):
    from editor import modelo
    from editor.esquema import ESQUEMAS, SECCIONES
    claves = [s[0] for s in SECCIONES]
    for k in M.SECCIONES_FERROCARRIL:
        assert k in claves, k
    cat = modelo.Catalogo()
    for clave, _, esq in SECCIONES:
        if clave not in M.SECCIONES_FERROCARRIL:
            continue
        base = cat.elementos_base(clave)
        assert base, clave
        for x in base:
            x = copy.deepcopy(x)
            vuelta = modelo.empaquetar(esq, modelo.desempaquetar(esq, x))
            assert json.dumps(vuelta, sort_keys=True, ensure_ascii=False) == json.dumps(x, sort_keys=True, ensure_ascii=False), (clave, x.get("id"))
            conocidas = {cp["k"] for cp in ESQUEMAS[esq]["campos"]}
            assert set(x) <= conocidas, (clave, set(x) - conocidas)
            for cp in ESQUEMAS[esq]["campos"]:
                if cp["t"] == "lista":
                    for y in x.get(cp["k"], []):
                        assert set(y) <= {c2["k"] for c2 in ESQUEMAS[cp["sub"]]["campos"]}, y
    # un mod con una línea y un suceso propios se comprueba sin errores
    m = modelo.Mod()
    m.info = {"nombre": "Tren", "autor": "Yo"}
    m.secciones["lineas_tren"].append({"id": "mi_linea", "nombre": "Mi línea", "tipo": "pasajeros", "modelo": "regional", "paradas": [{"mapa": "puerto_bravo"}, {"mapa": "villaseca", "km": 3}]})
    m.secciones["sucesos_tren"].append({"id": "mi_suceso", "nombre": "Ovejas", "tipo": "animal", "animales": ["unas ovejas"], "en_tranvia": False})
    errores, _ = modelo.comprobar(m, cat)
    assert not [e for e in errores if "Mi línea" in e or "mi_linea" in e or "mi_suceso" in e], errores
    # una casilla en no se guarda: el suceso no sale en el tranvía
    assert modelo.empaquetar("suceso_tren", modelo.desempaquetar("suceso_tren", m.secciones["sucesos_tren"][0]))["en_tranvia"] is False


def test_formularios_del_tren_accesibles(wxapp):
    import wx
    from editor import modelo
    from editor.accesibilidad.revision_teclado import informe, revisar_teclado
    from editor.formulario import DialogoFormulario
    cat = modelo.Catalogo()
    m = modelo.Mod()
    marco = wx.Frame(None)
    casos = [("ajuste_ferro", {}), ("modelo_tren", {}), ("parada_tren", {}), ("linea_tren", {"tipo": "pasajeros"}), ("linea_tren", {"tipo": "tranvia"}),
             ("linea_tren", {"tipo": "mercancias"})] + [("suceso_tren", {"tipo": t}) for t in F.TIPOS_SUCESO]
    for esq, d in casos:
        dlg = DialogoFormulario(marco, esq, d, cat, m)
        problemas = [x for x in revisar_teclado(dlg) if not x.aviso]
        assert not problemas, (esq, d, informe(problemas))
        dlg.Destroy()
    marco.Destroy()


@pytest.fixture(scope="module")
def wxapp():
    wx = pytest.importorskip("wx")
    app = wx.App(False)
    wx.HelpProvider.Set(wx.SimpleHelpProvider())
    yield app


def _teclas_de(etiqueta):
    from test_171_mando import _teclas_de as de
    return [(pygame.K_HOME, 0)] if etiqueta == "Inicio" else de(etiqueta)


def test_teclas_de_la_cabina_documentadas_y_con_mando():
    from juego import ayuda, mando
    for etiqueta, que in ayuda.TECLAS_CABINA:
        teclas = _teclas_de(etiqueta)
        assert teclas is not None, etiqueta
        for k, mod in teclas:
            assert mod == 0 and k in F.BOTONES.values(), etiqueta
    # todo lo que atiende la cabina está en su ayuda de teclas
    hechas = {k for e, _ in ayuda.TECLAS_CABINA for k, _ in _teclas_de(e)}
    for k in (pygame.K_UP, pygame.K_DOWN, pygame.K_SPACE, pygame.K_h, pygame.K_p, pygame.K_a, pygame.K_RETURN, pygame.K_w, pygame.K_TAB, pygame.K_t, pygame.K_HOME, pygame.K_F1, pygame.K_ESCAPE):
        assert k in hechas, k
    assert any("cabina de un tren" in t for t in mando.PALANCAS_AYUDA["menu"])


# ============================================================ el recorrido
def test_recorrido_del_tren_entre_localidades(robot, datos_de_serie):
    p = _partida(robot)
    linea = next(x for x in F.LINEAS if x["id"] == "regional_costa")
    rutas_ = F.sentidos(p, linea, "puerto_bravo")
    assert len(rutas_) == 1 and [x["mapa"] for x in rutas_[0]] == ["puerto_bravo", "cala_brava", "san_lucero"]
    assert len(F.sentidos(p, linea, "cala_brava")) == 2                      # desde el medio, hacia las dos puntas
    R = F.recorrido_tren(p, linea, rutas_[0], "trabajo", random.Random(3))
    assert abs(R["largo"] - 9500) < 1 and len(R["paradas"]) == 3
    assert R["paradas"][1]["nombre"] == "Estación de tren de Cala Brava" and all(st["para"] for st in R["paradas"])
    assert R["senales"][0]["tipo"] == "salida" and R["senales"][0]["estado"] == "rojo"
    assert any(sg["tipo"] == "entrada" for sg in R["senales"]) and R["curvas"]
    # el límite del tramo es el de la parada a la que llega, y el de las curvas, más bajo
    assert any(z[2] == 110 and z[3] == "tramo" for z in R["zonas"]) and any(z[2] == 120 and z[3] == "tramo" for z in R["zonas"])
    assert all(cu["lim"] <= 110 for cu in R["curvas"])
    F.horario(R, R["modelo"])
    assert 0 < R["paradas"][1]["prevista"] < R["paradas"][2]["prevista"]
    # un mercancías no para en las de en medio
    lm = next(x for x in F.LINEAS if x["id"] == "mercancias_puerto")
    Rm = F.recorrido_tren(p, lm, F.sentidos(p, lm, "monteferro")[0], "trabajo", random.Random(1))
    assert [st["para"] for st in Rm["paradas"]] == [True, False, True]
    assert Rm["paradas"][-1]["lugar"].id == "emb_puerto"


def test_recorrido_del_tranvia_por_la_ciudad(robot, datos_de_serie):
    p = _partida(robot)
    m = p.mundo
    linea = F.lineas(p, "tranvia", m.id)[0]
    parada = m.linea_tranvia()[0]
    R = F.recorrido_tranvia(p, linea, m.via_marca(parada), 6, "trabajo", random.Random(2))
    assert len(R["paradas"]) == 7 and R["paradas"][0]["lugar"] is parada
    assert all(R["paradas"][k]["s"] < R["paradas"][k + 1]["s"] for k in range(6))
    assert R["curvas"] and all(cu["lim"] == AJ("tranvia_curva") for cu in R["curvas"])
    assert any(sg["tipo"] == "semaforo" for sg in R["senales"]) and not R["pasos"]
    libre = F.recorrido_tranvia(p, linea, m.via_marca(parada), None, "deposito", random.Random(2))
    assert libre["circular"] and abs(libre["largo"] - AJ.entero("vueltas_libre") * m.via_largo) < 1


def test_un_mapa_de_mod_sin_lineas_tiene_las_suyas(robot, datos_de_serie):
    p = _partida(robot)
    guardadas = list(F.LINEAS)
    try:
        F.LINEAS[:] = [x for x in F.LINEAS if x["tipo"] != "pasajeros" and x.get("mapa") != "puerto_bravo"]
        auto = F.lineas(p, "pasajeros", "puerto_bravo")
        assert auto and all(x["id"].startswith("auto_") for x in auto)
        assert any(x["paradas"][-1]["mapa"] == "fuentefria" and len(x["paradas"]) == 4 for x in auto)
        assert F.lineas(p, "tranvia", "puerto_bravo")[0]["id"] == "auto_tranvia_puerto_bravo"
    finally:
        F.LINEAS[:] = guardadas


# ============================================================ los menús y los permisos
def test_sin_licencia_no_te_dejan_y_te_dicen_donde_sacarla(robot, datos_de_serie):
    p = _partida(robot, licencia=False)
    est = F.estacion(p, "puerto_bravo")
    _ir_a(p, est)
    o = F.ofertas(p, "pasajeros")[0]
    F.empezar_oferta(p, o, est)
    assert not isinstance(robot.app.pila[-1], Cabina)
    assert "licencia de conducción ferroviaria" in robot.dicho() and "autoescuela" in robot.dicho()


def test_en_un_servidor_no_se_conduce(robot, datos_de_serie):
    p = _partida(robot)
    p.en_servidor = True
    try:
        assert "servidor en línea" in F.motivo(p)
        est = F.estacion(p, "puerto_bravo")
        _ir_a(p, est)
        F.empezar_oferta(p, F.ofertas(p, "pasajeros")[0], est)
        assert not isinstance(robot.app.pila[-1], Cabina) and "servidor en línea" in robot.dicho()
    finally:
        p.en_servidor = False


def test_el_menu_de_la_estacion_ofrece_conducir(robot, datos_de_serie):
    from juego import menus_lugares
    p = _partida(robot)
    est = F.estacion(p, "puerto_bravo")
    _ir_a(p, est)
    menus_lugares.tren(p, est)
    m = robot.app.pila[-1]
    textos = [o.texto for o in m.opciones]
    assert any("maquinista" in t for t in textos) and any("mercancías" in t for t in textos) and any("depósito" in t for t in textos)
    assert any(t.startswith("Tren a ") for t in textos)                    # el viaje de pasajero sigue ahí
    m.i = next(k for k, t in enumerate(textos) if "maquinista" in t)
    robot.tecla(pygame.K_RETURN)
    salidas = robot.app.pila[-1]
    assert isinstance(salidas, Menu) and "Regional" in salidas.opciones[0].texto
    p.reloj = 8 * 60 + 30                                   # la primera salida de la lista, en diez minutos
    salidas.i = 0
    robot.tecla(pygame.K_RETURN)
    c = _cabina(robot)
    assert robot.app.pila[-2] is p                          # la cabina se abre sobre el juego, no sobre el menú de la estación
    robot.tecla(pygame.K_ESCAPE)
    mc = robot.app.pila[-1]
    mc.i = next(k for k, o in enumerate(mc.opciones) if o.texto.startswith("Dejar el servicio"))
    robot.tecla(pygame.K_RETURN)
    assert robot.app.pila[-1] is p and c.hecho and "no cobras" in robot.dicho()
    # la ayuda de teclas de todo el juego tiene también las de la cabina
    from juego import menus_juego
    menus_juego.ayuda_teclas(robot.app, "todo")
    assert any("En la cabina de un tren" in o.texto for o in robot.app.pila[-1].opciones)
    _al_juego(robot, p)
    parada = p.mundo.linea_tranvia()[0]
    _ir_a(p, parada)
    menus_lugares.tranvia(p, parada)
    textos = [o.texto for o in robot.app.pila[-1].opciones]
    assert any("tranvía" in t and "Trabajar" in t for t in textos) and any("cocheras" in t for t in textos)
    _al_juego(robot, p)


def test_las_salidas_siguen_el_horario(robot, datos_de_serie):
    p = _partida(robot)
    p.reloj = 10 * 60
    est = F.estacion(p, "puerto_bravo")
    _ir_a(p, est)
    os_ = F.ofertas(p, "pasajeros")
    assert os_ and all(o["hora"] >= p.reloj - 1 for o in os_)
    assert os_ == sorted(os_, key=lambda o: o["hora"])
    o = next(o for o in os_ if o["linea"]["id"] == "regional_costa")
    assert o["hora"] == 10 * 60 + 5 and "10:05" in F.oferta_txt(p, o)
    F.empezar_oferta(p, o, est)
    assert isinstance(robot.app.pila[-1], Cabina)
    assert p.reloj == pytest.approx(10 * 60 + 5, abs=0.6) and "Esperas en el andén hasta las 10:05" in robot.dicho()


# ============================================================ conducir de verdad
def test_servicio_de_tranvia_entero_cobra_con_extras(robot, datos_de_serie):
    p = _partida(robot)
    random.seed(4)
    m = p.mundo
    parada = m.linea_tranvia()[0]
    _ir_a(p, parada)
    o = next(o for o in F.ofertas(p, "tranvia"))
    o["n"], o["contrarreloj"] = 3, False
    antes = p.j.dinero
    F.empezar_oferta(p, o, parada)
    c = _cabina(robot)
    c.sucesos = []
    for sg in c.R["senales"]:
        if sg["estado"] == "rojo":
            sg["t_rojo"] = 1.0                          # que no se haga eterno
    assert c.puertas and "suben" in robot.dicho()
    servicio_completo(robot, c)
    assert c.hecho and robot.app.pila[-1] is p
    dicho = robot.dicho()
    assert "Cobras" in dicho or "paga" in dicho, dicho
    assert p.j.dinero > antes and p.j.stats.get("trenes_conducidos") == 1 and p.j.stats.get("serv_tranviario") == 1
    final = c.R["paradas"][-1]["lugar"]
    assert abs(p.j.x - final.x) < 15 and abs(p.j.y - final.y) < 15
    assert "Próxima parada" in dicho or "Próxima parada" in " ".join(robot.app.voz.registro)


def test_maquinista_de_puerto_bravo_a_cala_brava(robot, datos_de_serie):
    p = _partida(robot)
    est = F.estacion(p, "puerto_bravo")
    _ir_a(p, est)
    linea = next(x for x in F.LINEAS if x["id"] == "regional_costa")
    o = {"linea": linea, "ruta": F.sentidos(p, linea, "puerto_bravo")[0][:2], "hora": p.reloj, "contrarreloj": False, "semilla": 5}
    n0 = len(robot.app.voz.registro)
    F.empezar_oferta(p, o, est)
    c = _cabina(robot)
    c.sucesos = []
    for sg in c.R["senales"]:
        if sg["estado"] == "rojo" and sg["tipo"] != "salida":
            sg["t_rojo"] = 2.0
    # con las puertas abiertas no hay tracción
    robot.tecla(pygame.K_UP)
    assert "no hay tracción" in robot.dicho()
    robot.frames(30)
    assert c.v == 0
    robot.tecla(pygame.K_DOWN)
    antes = p.j.dinero
    servicio_completo(robot, c)
    todo = _desde(robot, n0)
    assert p.mundo.id == "cala_brava" and robot.app.pila[-1] is p
    assert "jefe de estación" in todo or "Silbato" in todo or "silbato" in todo
    assert "Cala Brava, a" in todo and "Llega el andén de Estación de tren de Cala Brava" in todo
    assert "Señal" in todo
    assert p.j.dinero > antes and p.j.stats.get("serv_maquinista") == 1
    assert c.quejas <= 1, todo                          # el maquinista de prueba puede quedarse a unos metros de la marca
    assert c.multas == 0, todo
    assert abs(c.s - c.R["paradas"][-1]["s"]) <= c.maxi


def test_mercancias_al_puerto_pesa_y_acaba_en_la_terminal(robot, datos_de_serie):
    p = _partida(robot)
    p.cambiar_mapa("cala_brava", 100, 100)
    est = F.estacion(p, "cala_brava")
    _ir_a(p, est)
    linea = next(x for x in F.LINEAS if x["id"] == "mercancias_costa")
    ruta = F.sentidos(p, linea, "cala_brava")
    ruta = next(r for r in ruta if r[-1]["mapa"] == "puerto_bravo")
    o = {"linea": linea, "ruta": ruta, "hora": p.reloj, "contrarreloj": False, "semilla": 9, "carga": "sal"}
    F.empezar_oferta(p, o, est)
    c = _cabina(robot)
    c.sucesos = []
    assert c.mercancias and "sal" in robot.dicho()
    robot.tecla(pygame.K_p)
    assert "no lleva puertas" in robot.dicho()
    # pesado: con todo el freno tarda mucho más en parar que un tren de viajeros
    assert F.MODELOS["mercancias"]["freno"] < F.MODELOS["regional"]["freno"] / 2
    antes = p.j.dinero
    for sg in c.R["senales"]:
        if sg["estado"] == "rojo" and sg["tipo"] != "salida":
            sg["t_rojo"] = 2.0
    for _ in range(30 * 30):
        if c.t_silbato is None:
            break
        robot.frames(1)
    conducir(robot, c, hasta_parar=False)
    for _ in range(200):
        if c.hecho:
            break
        robot.frames(1)
    assert c.hecho and p.mundo.id == "puerto_bravo"
    puerto = p.mundo.lugares["emb_puerto"]
    assert abs(p.j.x - puerto.x) < 15 and abs(p.j.y - puerto.y) < 15
    assert p.j.dinero > antes and p.j.stats.get("serv_mercancias") == 1


def test_el_deposito_no_paga_ni_tiene_viajeros(robot, datos_de_serie):
    p = _partida(robot)
    parada = p.mundo.linea_tranvia()[0]
    _ir_a(p, parada)
    F.empezar_deposito(p, F.lineas(p, "tranvia", p.mundo.id)[0], None, parada)
    c = _cabina(robot)
    assert c.modo == "deposito" and not c.viajeros and not c.puertas and c.R["circular"]
    robot.tecla(pygame.K_a)
    assert "No llevas viajeros" in robot.dicho()
    for sg in c.R["senales"]:
        sg["estado"], sg["t_rojo"] = "verde", None
    c.sucesos = []
    _poner(robot, c, c.N)
    robot.frames(30 * 8)
    assert c.v > 3
    conducir(robot, c)
    antes = p.j.dinero
    robot.tecla(pygame.K_ESCAPE)
    m = robot.app.pila[-1]
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto == "Bajarte aquí")
    robot.tecla(pygame.K_RETURN)
    assert robot.app.pila[-1] is p and p.j.dinero == antes and "Te bajas del tranvía" in robot.dicho()


# ============================================================ quejas y faltas
def _tren_en_marcha(robot, p, modo="trabajo"):
    est = F.estacion(p, "puerto_bravo")
    _ir_a(p, est)
    linea = next(x for x in F.LINEAS if x["id"] == "regional_costa")
    rng = random.Random(7)
    R = F.recorrido_tren(p, linea, F.sentidos(p, linea, "puerto_bravo")[0][:2], modo, rng)
    F.horario(R, R["modelo"])
    p.app.abrir(Cabina(p, {"modo": modo, "linea": linea, "R": R, "rng": rng, "sucesos": []}))
    c = _cabina(robot)
    for sg in c.R["senales"]:
        sg["estado"], sg["t_rojo"] = "verde", None
    c.puertas, c.t_embarque, c.t_silbato = False, 0.0, None
    return c


def test_pasarse_de_la_marca_hace_quejarse_a_los_viajeros(robot, datos_de_serie):
    p = _partida(robot)
    c = _tren_en_marcha(robot, p)
    st = c.R["paradas"][1]
    c.s, c.v = st["s"] - 120, 12.0
    c.mando = 0
    robot.frames(1)
    c.mando = -2
    while c.v > 0:
        robot.frames(1)
    err = c.s - st["s"]
    assert err > c.tol and c.en_anden, (err, robot.dicho())
    assert "Te has pasado" in robot.dicho() or "Pasado" in robot.dicho()
    robot.tecla(pygame.K_p)
    assert c.quejas >= 1


def test_corto_avanzas_y_paras_en_la_marca(robot, datos_de_serie):
    p = _partida(robot)
    c = _tren_en_marcha(robot, p)
    st = c.R["paradas"][1]
    c.s, c.v = st["s"] - 20, 0.0
    c.anunciada = True
    robot.frames(2)
    assert c.en_anden and ("corto" in robot.dicho().lower())
    conducir(robot, c)
    assert abs(c.s - st["s"]) <= c.tol and "marca" in robot.dicho()
    robot.tecla(pygame.K_p)
    assert c.quejas == 0 and c.puertas


def test_rebasar_una_senal_en_rojo(robot, datos_de_serie):
    p = _partida(robot)
    c = _tren_en_marcha(robot, p)
    sg = next(sg for sg in c.R["senales"] if sg["tipo"] == "bloqueo" or sg["tipo"] == "entrada")
    sg["estado"], sg["t_rojo"] = "rojo", None
    c.s, c.v = sg["s"] - 150, 15.0
    c.amarillo_hasta = 0
    for _ in range(30 * 20):
        robot.frames(1)
        if sg["pasada"]:
            break
    assert sg["pasada"] and c.seguridad and c.emergencia and c.multas == AJ("multa_rojo")
    assert "rojo" in robot.dicho()
    for _ in range(30 * 30):
        if c.v == 0:
            break
        robot.frames(1)
    robot.frames(2)
    robot.tecla(pygame.K_SPACE)
    assert not c.emergencia and "Quitas el freno de emergencia" in robot.dicho()


def test_paso_a_nivel_con_y_sin_bocina(robot, datos_de_serie):
    p = _partida(robot)
    c = _tren_en_marcha(robot, p)
    a = c.R["paradas"][0]["s"] + 1500
    c.R["pasos"] = [{"s": a, "nombre": "el molino", "bocina": False, "avisos": set(), "pasado": False},
                    {"s": a + 700, "nombre": "la ermita", "bocina": False, "avisos": set(), "pasado": False}]
    c.R["zonas"] = [z for z in c.R["zonas"] if z[3] != "curva"]
    c.R["curvas"] = []
    c.s, c.v = a - 450, 20.0
    robot.frames(2)
    assert "Paso a nivel de el molino" in robot.dicho()
    robot.tecla(pygame.K_h)
    assert c.R["pasos"][0]["bocina"]
    _poner(robot, c, 1)
    for _ in range(30 * 120):
        robot.frames(1)
        if c.R["pasos"][1]["pasado"]:
            break
    assert c.R["pasos"][1]["pasado"] and c.multas == AJ("multa_paso") and "la ermita" in robot.dicho() and "bocina" in robot.dicho()
    assert c.paso_c is not None


def test_frenazo_brusco_y_exceso_de_velocidad(robot, datos_de_serie):
    p = _partida(robot)
    c = _tren_en_marcha(robot, p)
    c.s = 2000
    c.R["zonas"] = [(0.0, 10000.0, 60.0, "tramo")]
    c.R["curvas"] = []
    lim = c.limite()
    assert lim == 60
    c.v = (lim + AJ("margen_exceso") + 3) / 3.6
    robot.frames(2)
    assert c.exceso and "límite es {}".format(int(lim)) in robot.dicho() or "límite {}".format(int(lim)) in robot.dicho()
    c.v = (lim + AJ("margen_freno") + 5) / 3.6
    robot.frames(2)
    assert c.seguridad and "sistema de seguridad" in robot.dicho()
    for _ in range(30 * 20):
        robot.frames(1)
        if not c.seguridad:
            break
    assert not c.seguridad and c.v_kmh() <= lim
    suave = c.suavidad
    c.v = 20.0
    robot.tecla(pygame.K_SPACE)
    assert c.suavidad < suave and c.quejas >= 1


def test_animal_en_la_via_y_bocina(robot, datos_de_serie):
    p = _partida(robot)
    c = _tren_en_marcha(robot, p)
    x = next(s for s in F.SUCESOS if s["tipo"] == "animal" and s.get("en_tren", True))
    e = {"def": x, "tipo": "animal", "s": 1500, "s_obs": 1500 + AJ("animal_aviso"), "estado": "espera", "animal": "una vaca"}
    c.sucesos = [e]
    c.s, c.v = 1500.5, 10.0
    robot.frames(2)
    assert e["estado"] == "en_via" and "una vaca" in robot.dicho().lower()
    c.rng = random.Random(0)
    import juego.ferrocarril as FF
    viejo = FF.AJ.n["animal_espanta"]
    FF.AJ.n["animal_espanta"] = 100
    try:
        c.s = e["s_obs"] - 300
        robot.tecla(pygame.K_h)
        assert e["estado"] == "ido" and "vaca" in robot.dicho()
    finally:
        FF.AJ.n["animal_espanta"] = viejo
    # otro que no se va, y que arrollas si no frenas
    e2 = {"def": x, "tipo": "animal", "s": c.s, "s_obs": c.s + 60, "estado": "en_via", "animal": "un jabalí"}
    c.sucesos = [e2]
    c.v = 15.0
    quejas = c.quejas
    for _ in range(30 * 10):
        robot.frames(1)
        if e2["estado"] == "ido":
            break
    assert "Arrollas" in robot.dicho() or "por delante" in robot.dicho() and c.quejas > quejas


def test_viajero_mareado_y_puesto_de_mando(robot, datos_de_serie):
    p = _partida(robot)
    c = _tren_en_marcha(robot, p)
    x = next(s for s in F.SUCESOS if s["tipo"] == "mareo")
    e = {"def": x, "tipo": "mareo", "s": 500, "estado": "espera"}
    c.sucesos = [e]
    c.s, c.v = 500.5, 5.0
    robot.frames(2)
    assert e["estado"] == "activo" and "puesto de mando" in robot.dicho()
    robot.tecla(pygame.K_HOME)
    assert e["avisado"] and "Estación de tren de Cala Brava" in robot.dicho()
    st = c.R["paradas"][1]
    c.s, c.v = st["s"] - 1, 0.0
    robot.frames(2)
    robot.tecla(pygame.K_p)
    assert "sanitarios" in robot.dicho() or "ambulancia" in robot.dicho().lower()


def test_senal_averiada_pedir_paso(robot, datos_de_serie):
    p = _partida(robot)
    c = _tren_en_marcha(robot, p)
    sg = next(sg for sg in c.R["senales"] if sg["tipo"] in ("bloqueo", "entrada"))
    sg["estado"] = "averiada"
    c.s, c.v = sg["s"] - 100, 0.0
    robot.frames(2)
    robot.tecla(pygame.K_HOME)
    assert sg["permiso"] and "puesto de mando" in robot.dicho().lower()
    c.v = 5.0
    for _ in range(30 * 40):
        robot.frames(1)
        if sg["pasada"]:
            break
    assert sg["pasada"] and not c.seguridad and c.limite() <= AJ("averiada_limite") and c.multas == 0


def test_contrarreloj_paga_extra_si_llegas(robot, datos_de_serie):
    p = _partida(robot)
    c = _tren_en_marcha(robot, p)
    c.sv["contrarreloj"] = True
    c.llegadas, c.puntuales, c.quejas, c.multas, c.suavidad = 1, 1, 0, 0, 100
    con = c._cobrar()
    assert "contra el reloj" in con


# ============================================================ robar un tranvía o un tren
def test_robar_un_tranvia_parado_con_la_f(robot, datos_de_serie):
    p = _partida(robot, licencia=False)
    from juego import transporte
    transporte.preparar(p)
    m = p.mundo
    t = p.tranvias[0]
    parada = m.linea_tranvia()[2]
    t["s"], t["espera"] = m.via_marca(parada), 5.0
    x, y = m.via_punto(t["s"])
    p.j.x, p.j.y = x + 2.0, y
    for v in list(p.vehiculos):
        if v.dist(p.j.x, p.j.y) < 10:
            p.quitar_vehiculo(v)
    robot.tecla(pygame.K_f)
    c = _cabina(robot)
    assert c.modo == "robo" and t["a_bordo"] and p.j.estrellas >= 1 or p.j.puntos_busqueda > 0
    assert "tranvía es tuyo" in robot.dicho() or "conductor" in robot.dicho()
    _poner(robot, c, c.N)
    robot.frames(30 * 3)
    assert c.v > 1
    _poner(robot, c, -c.N)
    for _ in range(30 * 20):
        if c.v == 0:
            break
        robot.frames(1)
    robot.tecla(pygame.K_ESCAPE)
    m2 = robot.app.pila[-1]
    m2.i = next(k for k, o in enumerate(m2.opciones) if o.texto == "Bajarte aquí")
    robot.tecla(pygame.K_RETURN)
    assert robot.app.pila[-1] is p and not t["a_bordo"] and p.j.stats.get("trenes_robados") == 1


def test_robar_el_tren_parado_en_la_estacion(robot, datos_de_serie):
    p = _partida(robot)
    from juego import transporte
    m = p.mundo
    transporte.preparar(p)
    t = transporte.lanzar_tren(p, 1)
    t["s"], t["parado"], t["espera"], t["ha_parado"] = m.tren_parada, True, 9.0, True
    x, y = m.tren_punto(t["s"] - 10)
    p.j.x, p.j.y = x, y + 2.0
    for v in list(p.vehiculos):
        if v.dist(p.j.x, p.j.y) < 10:
            p.quitar_vehiculo(v)
    robot.tecla(pygame.K_f)
    c = _cabina(robot)
    assert c.modo == "robo" and p.tren is None and not c.viajeros
    assert len(c.R["paradas"]) == 2
    # el puesto de mando no ayuda a quien roba
    robot.tecla(pygame.K_HOME)
    assert "pares el tren" in robot.dicho() or "Detenga" in robot.dicho()
    # parado ante una señal en rojo de la policía, llega la policía y hay que huir
    sg = next(sg for sg in c.R["senales"] if sg["tipo"] != "salida")
    sg.update(estado="rojo", policia=True, t_rojo=None)
    c.s, c.v = sg["s"] - 100, 0.0
    estrellas = p.j.estrellas
    n0 = len(robot.app.voz.registro)
    robot.frames(int(30 * (AJ("robo_espera") + 2)))
    dicho = _desde(robot, n0)
    assert robot.app.pila[-1] is p and ("policía" in dicho or "patrulla" in dicho), dicho
    assert p.j.puntos_busqueda > 0 and p.j.estrellas >= estrellas


def test_un_tranvia_en_marcha_no_se_roba(robot, datos_de_serie):
    p = _partida(robot)
    from juego import transporte
    transporte.preparar(p)
    m = p.mundo
    t = p.tranvias[0]
    t["espera"] = 0.0
    x, y = m.via_punto(t["s"])
    p.j.x, p.j.y = x + 2.0, y
    for v in list(p.vehiculos):
        if v.dist(p.j.x, p.j.y) < 10:
            p.quitar_vehiculo(v)
    assert F.robar_cercano(p)
    assert not isinstance(robot.app.pila[-1], Cabina) and "en marcha" in robot.dicho()


# ============================================================ la cabina: lo que dice y el mando
def test_lo_que_dice_la_cabina(robot, datos_de_serie):
    p = _partida(robot)
    c = _tren_en_marcha(robot, p)
    robot.tecla(pygame.K_RETURN)
    assert "kilómetros por hora" in robot.dicho() and "Manipulador en neutro" in robot.dicho()
    robot.tecla(pygame.K_UP)
    robot.tecla(pygame.K_UP)
    assert c.mando == 2 and "Tracción 2 de 4" in robot.dicho()
    for _ in range(4):
        robot.tecla(pygame.K_DOWN)
    assert c.mando == -2 and "Freno 2 de 4" in robot.dicho()
    robot.tecla(pygame.K_TAB)
    assert "A " in robot.dicho()
    robot.tecla(pygame.K_t)
    assert "Son las" in robot.dicho() and "Llegada prevista" in robot.dicho()
    robot.tecla(pygame.K_w)
    assert "límite" in robot.dicho()
    robot.tecla(pygame.K_F1)
    assert "manipulador" in robot.dicho() and "puesto de mando" in robot.dicho()
    robot.tecla(pygame.K_LEFT)
    assert "no hay volante" in robot.dicho()


def test_el_mando_maneja_la_cabina(robot, datos_de_serie):
    from test_171_mando import Md
    p = _partida(robot)
    c = _tren_en_marcha(robot, p)
    md = Md(robot)
    md.pulsar("rt")
    assert c.mando == 1
    md.pulsar("lt")
    md.pulsar("lt")
    assert c.mando == -1
    md.pulsar("y")
    assert "puertas" in robot.dicho().lower()
    md.pulsar("x")
    md.pulsar("a")
    assert "kilómetros por hora" in robot.dicho()
    robot.app.cfg["mando_textos"] = True
    robot.app.mando.simulado = True
    assert robot.app.mando.boton_pantalla(pygame.K_h, "la H", F.BOTONES) in ("el botón X", "el botón Cuadrado") or "X" in robot.app.mando.boton_pantalla(pygame.K_h, "la H", F.BOTONES)


def test_partida_vieja_carga_y_guarda_con_lo_nuevo(robot, datos_de_serie):
    from juego.partida import Partida
    p = _partida(robot)
    p.j.stats["trenes_conducidos"] = 3
    d = json.loads(json.dumps(p.a_dict()))
    d["jugador"]["stats"].pop("trenes_conducidos", None)
    p2 = Partida(robot.app, d)
    assert p2.j.stats.get("trenes_conducidos", 0) == 0
