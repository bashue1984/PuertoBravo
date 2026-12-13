"""Ideas del foro para la 1.8.2: la música de tu discoteca frente a la moda de la semana (arreglo), ceder un negocio y
devolverlo a como estaba (issue 74), los guardias que reaccionan cuando coges lo que vigilaban, y la separación y el
divorcio cuando tu pareja descubre que la engañas."""
import pygame

from juego import ceder as C
from juego import divorcio as D
from juego import imperio as I
from juego import menus_juego
from juego.menus import Menu
from pruebas.cuentas import SONIDOS

NUEVOS = ("ceder_llaves", "alarma_robo", "separacion_maleta", "firma_divorcio")


def _dicho(robot, desde=0):
    return " | ".join(robot.app.voz.registro[desde:])


def _cerrar(robot):
    p = robot.p
    while robot.app.pila[-1] is not p:
        robot.app.pila.pop()


def _textos(menu):
    return [o.texto for o in menu.opciones]


def _partida(robot, **opciones):
    p = robot.nueva_partida()
    for k, v in dict(dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada"), **opciones).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.j.dinero = 300000
    return p


# ------------------------------------------------------------------ la discoteca: tu música y la moda de la semana
def _musica_distinta(moda):
    return next(o["id"] for o in I.opciones_disco("musica") if o["id"] != moda)


def test_la_moda_no_cambia_tu_musica_y_se_dice_claro(robot):
    p = _partida(robot)
    l = p.lugares["club_neon"]
    p.j.propiedades.append(l.id)
    moda = p.disco_moda()
    tuya = _musica_distinta(moda)
    texto = p.disco_poner(l, "musica", tuya)
    assert "así se queda" in texto and I.opcion_disco(moda)["nombre"] in texto and "la música que eliges tú" in texto
    # al cambiar de semana: «tu club sigue con lo tuyo; esta semana se lleva lo otro»
    p.imp()["moda"]["hasta"] = p.dia - 1
    n = len(robot.app.voz.registro)
    nueva = p.disco_moda()
    dicho = _dicho(robot, n)
    assert p.disco(l)["musica"] == tuya                           # la moda nunca toca tu música
    if nueva != tuya:
        assert "Club Neón sigue con " + I.opcion_disco(tuya)["nombre"] in dicho or "Tu club Club Neón sigue con" in dicho
        assert "se lleva " + I.opcion_disco(nueva)["nombre"] in dicho
    else:
        assert "justo lo que se lleva esta semana" in dicho
    # el menú de la discoteca dice las dos cosas por separado
    menus_juego.lugar(p, l)
    cab = next(t for t in _textos(robot.app.pila[-1]) if t.startswith("Discoteca. Fama"))
    assert ("Tu música sigue siendo" in cab) or ("justo lo que se lleva" in cab)
    _cerrar(robot)


def test_coincidir_con_la_moda_se_anuncia(robot):
    p = _partida(robot)
    l = p.lugares["club_neon"]
    p.j.propiedades.append(l.id)
    moda = p.disco_moda()
    texto = p.disco_poner(l, "musica", moda)
    assert "Justo lo que se lleva esta semana" in texto and "por ciento más de gente" in texto
    assert "ya pone" in p.disco_moda_txt(moda)


# ------------------------------------------------------------------ ceder un negocio (issue 74)
def _elegir(robot, empieza):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu), m
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto.startswith(empieza))
    robot.tecla(pygame.K_RETURN)


def _comprado(p, ident="lavanderia", dias=60, rep=80.0):
    l = p.lugares[ident]
    p.j.propiedades.append(l.id)
    p.hon_emp(l)["rep"] = rep
    p.ced()["adquirido"][l.id] = p.dia - dias
    return l


def test_ceder_un_negocio_comprado_desde_su_menu(robot):
    p = _partida(robot)
    j = p.j
    l = _comprado(p)
    p.hon_empleado(l, 1)
    j.cajas[l.id] = 300
    menus_juego.lugar(p, l)
    assert "Ceder el negocio y devolverlo a como estaba" in _textos(robot.app.pila[-1])
    _elegir(robot, "Ceder el negocio")
    conf = robot.app.pila[-1]
    assert "Dejas de cobrar" in conf.titulo and "impuestos" in conf.titulo and "te darían unos" in conf.titulo
    _elegir(robot, "No, me lo quedo")
    assert l.id in j.propiedades
    _elegir(robot, "Ceder el negocio")
    dinero, prestigio, fama = j.dinero, j.ciudadania, j.reputacion
    n = len(robot.app.voz.registro)
    _elegir(robot, "Sí, cederlo")
    dicho = _dicho(robot, n)
    assert robot.app.pila[-1] is p                                # vuelve al juego
    assert l.id not in j.propiedades and l.id not in j.empresa and l.id not in j.cajas
    assert j.dinero > dinero + 300 and j.ciudadania > prestigio and j.reputacion > fama
    assert "asociación de comerciantes" in dicho and "cooperativa" in dicho
    assert j.stats["negocios_cedidos"] == 1 and p.ced()["cedidos"][l.id]["tipo"] == "comprado"
    assert l not in p.negocios_tuyos()                            # ya no da ni paga impuestos
    # vuelves como cliente: te saludan una vez al día y se puede comprar como cualquiera
    n = len(robot.app.voz.registro)
    menus_juego.lugar(p, l)
    assert any(t.startswith("Comprar el negocio") for t in _textos(robot.app.pila[-1]))
    assert "gracias a ti" in _dicho(robot, n) or "uno de la casa" in _dicho(robot, n)
    _cerrar(robot)
    n = len(robot.app.voz.registro)
    menus_juego.lugar(p, l)
    assert "gracias a ti" not in _dicho(robot, n) and "uno de la casa" not in _dicho(robot, n)
    _cerrar(robot)


def test_la_marca_pide_tiempo_y_tiene_tope(robot):
    p = _partida(robot)
    l = _comprado(p, dias=2)
    c = p.ced_calculo(l)
    assert not c["basta"] and c["euros"] == 0 and "hacen falta" in p.ced_resumen(l)
    p.ced()["adquirido"][l.id] = p.dia - 5000
    p.hon_emp(l)["rep"] = 100
    c = p.ced_calculo(l)
    assert c["basta"] and 0 < c["euros"] <= int(l.get("precio")) * C.AJ("tope_pct") / 100.0
    # con la hipoteca sin pagar no se puede
    p.j.creditos.append({"tipo": "hipoteca", "lugar": l.id, "cuota": 100, "quedan": 5, "prox": p.dia + 3, "impagos": 0, "atraso": 0})
    assert "hipoteca" in p.ced_motivo(l)
    ok, texto = p.ced_ceder(l)
    assert not ok and l.id in p.j.propiedades


def test_ceder_la_discoteca_devuelve_el_sotano(robot):
    p = _partida(robot)
    l = _comprado(p, "club_neon")
    p.imp_comprar(p.lugares["almacen_contrabando"])
    p.disco(l)["cajas"] = 4
    p.disco(l)["fama"] = 90
    antes = p.con()["cajas"]
    assert "sótano" in p.ced_resumen(l)
    ok, _ = p.ced_ceder(l)
    assert ok and p.con()["cajas"] == antes + 4 and l.id not in p.imp()["disco"]


def test_ceder_un_local_tomado_vuelve_a_su_dueno(robot):
    from juego import locales
    p = _partida(robot)
    l = next(x for x in p.lugares.values() if locales.clase_de(p, x) is not None and x.id not in p.j.propiedades and x.mapa == p.mundo.id)
    e = locales.tomar(p, l, "amenaza", elegir=False)
    e["modo"], e["nivel"], e["encargado"] = "propio", 3, True
    e["dia"] = p.dia - 90
    menu = locales.menu_local(p, l)
    texto = next(t for t in _textos(menu) if t.startswith("Ceder el local"))
    assert e["dueno"] in texto and not any(t.startswith("Devolvérselo") for t in _textos(menu))
    prestigio = p.j.ciudadania
    _elegir(robot, "Ceder el local")
    assert e["dueno"] in robot.app.pila[-1].titulo
    _elegir(robot, "Sí, cederlo")
    assert not locales.es_tomado(p, l) and p.j.ciudadania > prestigio and robot.app.pila[-1] is p
    assert p.ced()["cedidos"][l.id]["a"] == e["dueno"]


def test_ceder_un_negocio_del_crimen_a_la_banda(robot):
    p = _partida(robot)
    p.cfg["consecuencias"] = "normal"
    nave = p.lugares["nave_exportacion"]
    assert p.imp_comprar(nave)[0]
    p.ced()["adquirido"][nave.id] = p.dia - 60
    p.exp()["calor"] = 3.0
    menus_juego.lugar(p, nave)
    assert any(t.startswith("Ceder el negocio a Los Tiburones") for t in _textos(robot.app.pila[-1]))
    _cerrar(robot)
    negro = p.negro()
    ok, _ = p.ced_ceder(nave)
    assert ok and not p.imp_tuyo(nave) and p.exp()["calor"] == 0.0
    assert p.blanqueo_activo() and p.negro() > negro                                  # la banda paga sin factura
    # precintado no se puede
    taller = p.lugares["taller_armas"]
    p.imp_comprar(taller)
    p.imp_precintar(taller, 3)
    assert "precintado" in p.ced_motivo(taller)


def test_ceder_con_la_opcion_apagada(robot):
    from juego import locales
    p = _partida(robot, ceder_negocios=False)
    l = _comprado(p)
    menus_juego.lugar(p, l)
    assert not any(t.startswith("Ceder") for t in _textos(robot.app.pila[-1]))
    _cerrar(robot)
    otro = next(x for x in p.lugares.values() if locales.clase_de(p, x) is not None and x.id not in p.j.propiedades and x.mapa == p.mundo.id)
    locales.tomar(p, otro, "sin_dueno", elegir=False)
    assert any(t.startswith("Devolvérselo") for t in _textos(locales.menu_local(p, otro)))
    _cerrar(robot)
    assert "desactivado" in p.ced_motivo(l)


def test_ceder_en_un_servidor_con_lo_que_dice_el_servidor(robot):
    p = _partida(robot)
    l = p.lugares["lavanderia"]
    p.j.propiedades.append(l.id)
    prestigio = p.j.ciudadania
    p._svm_cedido({"lugar": l.id, "horas": 500, "pagada": True})
    assert l.id not in p.j.propiedades and p.j.ciudadania > prestigio and p.j.stats["negocios_cedidos"] == 1
    p.j.propiedades.append(l.id)
    prestigio = p.j.ciudadania
    p._svm_cedido({"lugar": l.id, "horas": 500, "pagada": False})      # lo que no se pagó allí no deja marca
    assert p.j.ciudadania == prestigio and "no deja marca" in robot.dicho()


def test_partida_antigua_sin_cesiones(robot):
    p = _partida(robot)
    del p.j.cesiones
    p.j.__dict__.pop("cesiones", None)
    from juego.entidades import Jugador
    j = Jugador()
    d = p.j.a_dict()
    d.pop("cesiones", None)
    j.de_dict(d)
    assert j.cesiones == {}
    p.j = j
    l = _comprado(p)
    assert p.ced_calculo(l)["dias"] == 60


# ------------------------------------------------------------------ los guardias que reaccionan al robo
def _sigilo(robot, p):
    m = next(x for x in p.datos["misiones"] if x["id"] == "eo3")
    paso = next(x for x in m["pasos"] if x["tipo"] == "sigilo")
    l = p.lugares[paso["lugar"]]
    p.cambiar_mapa(l.mapa, l.x, l.y)
    p.iniciar_mision(m)
    robot.saltar_dialogos()
    ms = p.mision
    if ms.get("pendiente"):
        p.teletransportar(*p.mundo.punto_libre(l.x + 10, l.y))
        robot.frames(3)
    assert ms["def"]["pasos"][ms["paso"]]["tipo"] == "sigilo"
    p.j.agachado = True
    for k, g in enumerate(ms["guardias"]):                       # cerca, pero sin que te oigan agachado
        g["x0"], g["y0"], g["x"], g["y"], g["a"] = l.x + 9 + 2 * k, l.y, l.x + 9 + 2 * k, l.y, 0.0
    return ms, l


def test_los_guardias_no_reaccionan_con_la_opcion_apagada(robot):
    p = _partida(robot)
    assert not p.cfg["guardias_robo"]                             # de serie, como siempre
    ms, l = _sigilo(robot, p)
    p.j.x, p.j.y = l.x, l.y
    robot.frames(3)
    assert not ms.get("robo") and (p.mision is None or ms["def"]["pasos"][ms["paso"]]["tipo"] != "sigilo")


def test_los_guardias_te_persiguen_y_les_das_esquinazo(robot):
    p = _partida(robot, guardias_robo=True)
    ms, l = _sigilo(robot, p)
    n = len(robot.app.voz.registro)
    p.j.x, p.j.y = l.x, l.y
    robot.frames(3)
    assert ms.get("robo") and "vienen a por ti" in _dicho(robot, n)
    perseg = p.robo_perseguidores(ms)
    assert len(perseg) == 3 and all(e.hostil and e in p.personas for e in perseg)
    assert "Te persiguen 3" in p.objetivo_txt()
    robot.frames(3)
    assert ms["def"]["pasos"][ms["paso"]]["tipo"] == "sigilo"     # el paso sigue mientras te persiguen
    lejos = p.mundo.punto_libre(l.x + 150, l.y + 150)
    p.j.agachado = False
    p.teletransportar(*lejos)
    for e in perseg:
        e.x, e.y = l.x, l.y
    robot.frames(3)
    assert not ms.get("robo") and "esquinazo" in _dicho(robot, n)
    assert not any(e in p.personas for e in perseg)


def test_los_guardias_caen_y_el_paso_queda_hecho(robot):
    p = _partida(robot, guardias_robo=True)
    ms, l = _sigilo(robot, p)
    p.j.x, p.j.y = l.x, l.y
    robot.frames(3)
    for e in p.robo_perseguidores(ms):
        e.muerto = True
    robot.frames(2)
    assert not ms.get("robo") and "ningún vigilante" in robot.dicho()


def test_un_paso_que_no_reacciona(robot):
    p = _partida(robot, guardias_robo=True)
    ms, l = _sigilo(robot, p)
    ms["def"] = dict(ms["def"], pasos=[dict(x, reaccion=False) if x["tipo"] == "sigilo" else x for x in ms["def"]["pasos"]])
    p.j.x, p.j.y = l.x, l.y
    robot.frames(3)
    assert not ms.get("robo")


# ------------------------------------------------------------------ separación y divorcio
def _casados(robot, **opciones):
    p = _partida(robot, adultos=True, **opciones)
    j = p.j
    pers = p.dato_adulto("personas")[0]
    pid = pers["id"]
    r = p.relacion(pid)
    r.update(estado="pareja", afinidad=60, citas=8, compromiso="prometidos", compromiso_dia=p.dia - 30)
    j.pareja = pid
    p.hon_boda_celebrar(pers)
    return p, pers, pid, r


def test_la_infidelidad_separa_y_seguis_casados(robot, monkeypatch):
    import random as R
    p, pers, pid, r = _casados(robot)
    assert r["compromiso"] == "casados" and "ganado_boda" in r and r["regimen"] == D.regimen_serie()
    r["afinidad"] = 20
    monkeypatch.setattr(R, "random", lambda: 0.0)
    otra = p.dato_adulto("personas")[1]["id"]
    assert p.celos(otra)
    assert r["compromiso"] == "casados" and r["sep"]["fase"] == "separados" and r["sep"]["motivo"] == "infidelidad"
    assert p.j.pareja == "" and "Seguís casados" in robot.dicho()
    # no te puedes casar con otra persona hasta el divorcio
    otra_pers = p.dato_adulto("personas")[1]
    ro = p.relacion(otra)
    ro.update(estado="pareja", compromiso="prometidos", compromiso_dia=p.dia - 30)
    p.j.pareja = otra
    assert "hasta que firméis el divorcio" in p.hon_boda_motivo(otra_pers)


def test_reconciliarse(robot, monkeypatch):
    import random as R
    p, pers, pid, r = _casados(robot)
    assert p.sep_separar(pid, "tu")
    ok, texto = p.sep_reconciliar(pid)
    assert not ok and "pronto" in texto
    p.dia += D.AJ.entero("reconciliar_dias")
    r["afinidad"] = 80
    monkeypatch.setattr(R, "random", lambda: 0.0)
    ok, texto = p.sep_reconciliar(pid)
    assert ok and p.j.pareja == pid and r["estado"] == "pareja" and "sep" not in r and r["compromiso"] == "casados"


def test_el_divorcio_de_principio_a_fin(robot):
    p, pers, pid, r = _casados(robot, juicio_divorcio=False)          # sin el juicio de la 1.8.6 (lo prueba test_187_contrato_boda)
    j = p.j
    j.stats["dinero_ganado"] = r["ganado_boda"] + 10000
    j.dinero, j.banco = 20000, 0
    assert p.sep_separar(pid, "tu")
    menus_juego.lugar(p, p.sep_juzgado()[1])                      # aun sin el juicio y la cárcel, los juzgados abren
    assert any(t.startswith("Pedir aquí el divorcio") for t in _textos(robot.app.pila[-1]))
    _cerrar(robot)
    ab = D.ABOGADOS[0]
    coste = p.sep_coste("contencioso", ab)
    ok, texto = p.sep_pedir_divorcio(pid, "contencioso", ab["id"])
    assert ok and j.dinero == 20000 - coste and r["sep"]["fase"] == "tramite"
    p.dia = r["sep"]["listo"]
    p.dia_divorcio()
    assert r["sep"]["fase"] == "firma" and "Ve a" in robot.dicho()
    menus_juego.lugar(p, p.sep_juzgado()[1])
    _elegir(robot, "Firmar el divorcio")
    for _ in range(12):
        robot.tecla(pygame.K_RETURN)
        robot.frames(2)
    while robot.app.pila[-1] is not p:
        robot.app.pila.pop()
    assert "compromiso" not in r and "sep" not in r and r.get("divorcio_dia") == p.dia
    assert j.stats["divorcios"] == 1 and j.dinero < 20000 - coste      # el reparto de gananciales
    assert r.get("pension")                                       # contencioso y gananciales: pensión
    pe = r["pension"]
    dinero = j.dinero
    p.dia = pe["prox"]
    p.dia_divorcio()
    assert j.dinero == dinero - pe["cuota"] and "pensión" in robot.dicho()


def test_si_no_vas_a_firmar_y_la_pareja_lo_pide(robot):
    p, pers, pid, r = _casados(robot)
    assert p.sep_separar(pid, "desgaste")
    p.dia += D.AJ.entero("pareja_inicia_dias")
    p.dia_divorcio()
    assert r["sep"]["fase"] == "tramite" and r["sep"]["inicia"] == "pareja"
    p.dia = r["sep"]["listo"]
    p.dia_divorcio()
    p.dia = r["sep"]["plazo"] + 1
    p.dia_divorcio()
    assert "compromiso" not in r and "sin ti" in robot.dicho()


def test_separacion_con_la_opcion_apagada_y_regimen(robot):
    p, pers, pid, r = _casados(robot, separacion_divorcio=False)
    assert not p.sep_separar(pid, "tu")                           # como antes
    p.cfg["separacion_divorcio"] = True
    p.j.dinero = 5000
    ok, texto = p.sep_cambiar_regimen(pid, "separacion_bienes")
    assert ok and r["regimen"] == "separacion_bienes"
    p.sep_separar(pid, "tu")
    r["sep"]["abogado"] = D.ABOGADOS[0]["id"]
    assert p.sep_reparto(r)[:3] == (0, 0, 0)                      # separación de bienes: nada que repartir
    # una boda de antes de esta versión: sin lo ganado apuntado, se calcula con lo que tienes
    del r["ganado_boda"]
    r["regimen"] = "gananciales"
    assert p.sep_reparto(r)[0] > 0


def test_la_ficha_de_quien_estas_separado(robot):
    from juego import menus_adultos
    p, pers, pid, r = _casados(robot)
    p.sep_separar(pid, "tu")
    assert "seguís casados" in p.sep_estado_txt(r)
    menus_adultos.vida_social(p, directo=pid)
    ops = _textos(robot.app.pila[-1])
    assert "Intentar la reconciliación" in ops and "Pedir el divorcio" in ops and not any(t.startswith("Pedirle que sea tu pareja") for t in ops)
    assert any("seguís casados" in t for t in ops)
    _elegir(robot, "Pedir el divorcio")
    assert any(t.startswith("Contencioso, con") for t in _textos(robot.app.pila[-1]))
    _cerrar(robot)
    # casados y juntos: el régimen, en la ficha
    p2, pers2, pid2, r2 = p, pers, pid, r
    r2.pop("sep")
    r2["estado"] = "pareja"
    p2.j.pareja = pid2
    menus_adultos.vida_social(p2, directo=pid2)
    assert any(t.startswith("Régimen económico: bienes gananciales") for t in _textos(robot.app.pila[-1]))
    _cerrar(robot)


# ------------------------------------------------------------------ datos, editor, sonidos y opciones
def test_datos_editor_y_sonidos():
    import json
    import os
    from juego import catalogo_sonidos, mundo as M, rutas, sintesis
    from editor import esquema
    d = M.cargar_datos()
    for k in M.SECCIONES_MEJORAS:
        assert d[k], k
    assert {x["id"] for x in d["regimenes_matrimonio"]} >= {"gananciales", "separacion_bienes"} and len(d["abogados_divorcio"]) >= 2
    claves = {s[0] for s in esquema.SECCIONES}
    assert set(M.SECCIONES_MEJORAS) <= claves
    for seccion, esq in (("ceder_negocio", "ajuste_ceder"), ("robo_guardias", "ajuste_robo"), ("separacion", "ajuste_separacion")):
        campos = {c["k"] for c in esquema.ESQUEMAS[esq]["campos"]}
        assert set(d[seccion][0]) <= campos, seccion
    assert any(x["id"] == "negocio_cedido" for x in d["sucesos_vida"])
    S = sintesis.generar()
    for n in NUEVOS:
        assert n in S and n in catalogo_sonidos.FICHAS, n
    assert sintesis.VERSION_CACHE >= 42 and len(S) == SONIDOS
    for pack in ("por_defecto", "alternativo", "envolvente", "realista", "retro"):
        carpeta = os.path.join(rutas.DATA, "sonidos", pack)
        assert all(os.path.exists(os.path.join(carpeta, n + ".flac")) for n in NUEVOS), pack
    genny = os.path.join(rutas.base(), "componentes_extra", "sonidos_genny")
    assert all(os.path.exists(os.path.join(genny, "pack", n + ".flac")) for n in NUEVOS)
    assert str(len(S)) in open(os.path.join(genny, "componente.json"), encoding="utf-8").read()     # la descripción dice cuántos sonidos trae
    del json


def test_opciones_con_su_ayuda(robot):
    from juego import config
    assert config.POR_DEFECTO["ceder_negocios"] is True and config.POR_DEFECTO["separacion_divorcio"] is True and config.POR_DEFECTO["guardias_robo"] is False
    robot.nueva_partida()
    menus_juego.opciones(robot.app)
    vistas = {}
    for seccion in ("Combate y dificultad", "Vida, reputación y consecuencias"):
        _elegir(robot, seccion)
        for o in robot.app.pila[-1].opciones:
            vistas[o.texto] = o.ayuda
        robot.app.pila.pop()
    for nombre in ("Los guardias reaccionan al robo: no", "Poder ceder tus negocios y devolverlos a como estaban: sí", "Separación y divorcio realistas: sí"):
        assert nombre in vistas and len(vistas[nombre]) > 80, nombre


# ------------------------------------------------------------------ en el servidor: ceder un negocio
def test_el_servidor_cede_el_negocio_sin_dinero_y_dice_cuanto_fue_tuyo(tmp_path):
    from test_servidor import Banco, mundo
    from test_servidor_diez import Sim, avisos, cerrar_todos, sacar, sinc
    banco = Banco(tmp_path, economia="no")
    g = []
    try:
        g = [Sim(banco, "Ana")]
        ana = g[0]
        lugares = mundo()["mapas"]["puerto_bravo"]["lugares"]
        negocio = next(l for l in lugares if l["tipo"] == "negocio" and int(l.get("precio", 0) or 0) > 0)
        casa = next(l for l in lugares if l["tipo"] == "casa" and int(l.get("precio", 0) or 0) > 0)
        ana.est()
        for l in (negocio, casa):
            ana.enviar({"t": "prop_comprar", "lugar": l["id"]})
        sinc(ana)
        # una casa no se cede
        ana.enviar({"t": "prop_ceder", "lugar": casa["id"]})
        sinc(ana)
        assert avisos(ana, "Solo se cede un negocio") and banco.hacer(lambda: banco.srv.alm.propiedad(casa["id"])) is not None
        # el negocio: hace dos días que es suyo
        banco.hacer(lambda: (banco.srv.alm.db.execute("UPDATE propiedades SET desde=desde-172800 WHERE lugar=?", (negocio["id"],)), banco.srv.alm.db.commit()))
        ana.enviar({"t": "prop_ceder", "lugar": negocio["id"]})
        m = ana.leer("cedido")
        assert m["lugar"] == negocio["id"] and m["pagada"] and 47 <= m["horas"] <= 49
        assert banco.hacer(lambda: banco.srv.alm.propiedad(negocio["id"])) is None and not sacar(ana, "dinero")
        # lo que ya no es suyo no se cede
        ana.enviar({"t": "prop_ceder", "lugar": negocio["id"]})
        sinc(ana)
        assert avisos(ana, "no es tuyo")
    finally:
        cerrar_todos(g)
        banco.parar()
