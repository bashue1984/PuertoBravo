"""Issue 96 (1.8.4): el horario de clase claro, varias lecciones por clase sin repetir, el boxeo del gimnasio es deporte
(prestigio y forma, no fama en la calle), la voz de la conciencia cuando solo huyes, las salidas con los hijos y la vida
de los hijos adultos (saber de ellos, aconsejarles, ayudarles), con sus opciones, el editor y las partidas antiguas."""
import json
import os

import pygame

from juego import config, familia as F, familia_vida as FV, mente, opciones_dep, universidad as U
from juego.menus import Menu
from ayudas.menus import cambiar_opciones


def _partida(robot, genero="h", **opciones):
    p = robot.nueva_partida()
    for k, v in dict(dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada", tener_hijos=True), **opciones).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.j.dinero = 300000
    p.j.genero = genero
    return p


def _pareja(p, genero="m"):
    j = p.j
    pers = next(x for x in p.dato_adulto("personas") if x.get("genero") == genero)
    pid = pers["id"]
    r = p.relacion(pid)
    r.update(estado="pareja", afinidad=90, citas=10, compromiso="prometidos", compromiso_dia=p.dia - 30)
    j.pareja = pid
    p.hon_boda_celebrar(pers)
    r["afinidad"] = 60
    j.convive, j.convive_casa, j.convive_desde = pid, "casa_abuela", p.dia
    return pers, pid, r


def _hijo(p, etapa, nombre="Lucas", sexo="h"):
    """Un hijo que vive contigo, ya en la etapa que se pida."""
    h = p.fam_nacer(nombre, sexo=sexo, via="parto", pareja=p.j.pareja)
    dias = 0.0
    for e in F.ETAPAS:
        if e["id"] == etapa:
            dias += min(p._fam_duracion(e) / 2.0, 400.0) if e is not F.ETAPAS[-1] else 1.0      # a mitad de la etapa: cambiar el día no le hace crecer de más
            break
        dias += p._fam_duracion(e)
    h["edad"], h["edad_dia"] = dias, p.dia
    h["cumple"] = p.fam_anios(h)
    h["etapa"] = p.fam_etapa(h)["id"]
    assert h["etapa"] == etapa
    return h


def _escena(robot, elegir=None, tope=400):
    from juego.menus_iglesia import Ceremonia
    for _ in range(tope):
        cima = robot.app.pila[-1]
        if isinstance(cima, Ceremonia):
            cima.t = 0.0
            robot.frames(1)
        elif isinstance(cima, Menu) and cima is not robot.p and any(isinstance(x, Ceremonia) for x in robot.app.pila):
            ops = cima.opciones
            o = next((o for o in ops if elegir and o.texto.startswith(elegir)), ops[0])
            o.accion()
        else:
            return
    raise AssertionError("la escena no acaba")


def _cerrar(robot):
    while robot.app.pila[-1] is not robot.p:
        robot.app.pila.pop()


# ------------------------------------------------------------------ 1 y 3: la universidad
def test_el_horario_de_clase_dice_hasta_cuando_se_entra(robot):
    p = _partida(robot)
    c = U.carrera("grado_derecho")
    p.uni_matricular(c)
    p.dia, p.reloj = 2, 23 * 60.0
    t = p.uni_horario_txt()
    desde, ultima = int(U.AJ("clase_desde")), int(U.AJ("clase_hasta"))
    acaba = int(U.AJ("clase_hasta") + U.AJ("clase_horas"))
    assert f"de {desde} a {ultima}" in t and f"acaba a las {acaba}" in t and "de 9 a 21" not in t
    datos = json.load(open(os.path.join("data", "datos", "estadio_universidad.json"), encoding="utf-8"))
    assert datos["vida_universidad"][0]["frases_fuera_horario"]


def test_lecciones_por_asignatura_sin_repetir_y_su_opcion(robot):
    p = _partida(robot)
    for c in U.CARRERAS:
        assert len(c["temas"]) >= 4 and all(len(t["lecciones"]) >= 8 for t in c["temas"])
    c = U.carrera("grado_derecho")
    p.uni_matricular(c)
    todas = U.lecciones_de(c, 0)
    assert todas and todas != U.lecciones_de(c, 1)
    assert U.lecciones_por_clase(p) == 3 == config.POR_DEFECTO["lecciones_clase"]
    oidas = []
    for _ in range(len(todas) // 4):
        hoy = p.uni_lecciones(c, 4)
        assert len(hoy) == 4 and len(set(hoy)) == 4
        oidas += hoy
    assert sorted(oidas) == sorted(todas)                        # todas antes de repetir
    assert len(set(p.uni_lecciones(c, 3))) == 3                 # y vuelve a empezar
    p.cfg["lecciones_clase"] = 2
    assert U.lecciones_por_clase(p) == 2
    p.cfg["lecciones_clase"] = "nada"                            # un valor raro: lo de serie
    assert U.lecciones_por_clase(p) == 3


# ------------------------------------------------------------------ 2: el boxeo es deporte
def test_ganar_en_el_gimnasio_da_prestigio_y_forma_no_fama(robot):
    p = _partida(robot)
    l = next(x for x in p.mundo.lugares.values() if x.tipo == "gimnasio")
    p.empezar_combate(l, p.combate_def("boxeo"))
    m = p.mision["def"]
    assert m["club"]["prestigio"] >= 1 and m["club"]["fama"] == 0 and m["club"]["frases"]
    p.abandonar_mision()
    fama, prestigio = p.j.reputacion, p.j.ciudadania
    p.combate_club_ganado(m)
    assert p.j.reputacion == fama and p.j.ciudadania > prestigio and p.j.stats["victorias_club"] == 1
    # con la opción en «fama en la calle», como antes: sin marca de club
    p.cfg["combates_gimnasio"] = "calle"
    p.empezar_combate(l, p.combate_def("boxeo"))
    assert "club" not in p.mision["def"]
    p.abandonar_mision()
    # una pelea ilegal de un mod (deportivo: no) nunca es de club
    p.cfg["combates_gimnasio"] = "deporte"
    p.empezar_combate(l, {"id": "clandestina", "nombre": "Pelea clandestina", "rivales": ["el Sordo"], "deportivo": False})
    assert "club" not in p.mision["def"]
    p.abandonar_mision()


# ------------------------------------------------------------------ 4: la conciencia cuando solo huyes
def test_la_conciencia_no_reprocha_si_solo_huyes(robot):
    p = _partida(robot)
    assert p.mv_tiroteo(None) == "pelea"                         # disparas tú
    p._t_ultimo_ataque = None
    assert p.mv_tiroteo((10, 10)) == "huida"                     # te disparan y no has hecho nada
    p._t_ultimo_ataque = p.t
    assert p.mv_tiroteo((10, 10)) == "pelea"                     # acabas de atacar: es tu pelea
    p._t_ultimo_ataque = p.t - mente.AJ("pelea_propia_seg") - 5
    assert p.mv_tiroteo((10, 10)) == "huida"
    momentos = []
    p.mv_momento = lambda mo, quien=None: momentos.append(mo)
    p._t_ultimo_ataque = None
    p.mv_al_sonar("disparo_pistola", (10, 10))
    assert momentos[-1] == "huida"
    conciencia = next(v for v in mente.VOCES if v["id"] == "conciencia")
    assert len(conciencia["frases_huida"]) >= 3 and not any("recuerden" in f for f in conciencia["frases_huida"])
    assert any("Ya habrá tiempo de pensar" in f for f in conciencia["frases_huida"])
    assert sum(1 for v in mente.VOCES if v.get("frases_huida")) >= 3


# ------------------------------------------------------------------ 5: salir con los hijos
def test_planes_por_edad_y_motivos(robot):
    p = _partida(robot)
    bebe, nino, ado = _hijo(p, "bebe", "Ana", "m"), _hijo(p, "nino", "Leo"), _hijo(p, "adolescente", "Sara", "m")
    ids = lambda hs: {x["id"] for x in FV.planes_para(p, hs)}
    assert "parque" in ids([nino]) and "copas" not in ids([nino]) and "copas" not in ids([ado])
    assert ids([bebe, nino, ado]) <= ids([nino])
    p.dia, p.reloj = 2, 10 * 60.0                                 # martes por la mañana: el niño tiene clase
    assert "clase" in FV.motivo_salida(p, nino)
    p.reloj = 18 * 60.0
    assert FV.motivo_salida(p, nino) == ""
    p.reloj = 23.5 * 60
    assert "hora" in FV.motivo_salida(p, nino)
    p.reloj = 18 * 60.0
    p.j.estrellas = 2
    assert "policía" in FV.motivo_salida(p, nino)
    p.j.estrellas = 0
    assert FV.precio(p, FV._por_id(FV.PLANES, "parque"), [nino]) == 0
    cine = FV._por_id(FV.PLANES, "cine")
    assert FV.precio(p, cine, [nino], con_pareja=True) > FV.precio(p, cine, [nino]) > 0


def test_una_salida_entera_con_la_pareja(robot, monkeypatch):
    p = _partida(robot, salidas_hijos="tranquilas")
    pers, pid, r = _pareja(p)
    h = _hijo(p, "nino", "Leo")
    p.dia, p.reloj = 6, 11 * 60.0                                 # sábado
    cine = FV._por_id(FV.PLANES, "cine")
    dinero, carino, afinidad = p.j.dinero, h.get("carino", 50), r["afinidad"]
    coste = FV.precio(p, cine, [h], con_pareja=True)
    FV.salir(p, cine, [h], con_pareja=True)
    _escena(robot)
    _cerrar(robot)
    assert p.j.dinero == dinero - coste and h["carino"] > carino and r["afinidad"] > afinidad
    assert h["hoy"]["salida"] == p.dia and "ya habéis salido" in FV.motivo_salida(p, h)
    assert p.j.stats["salidas_familia"] == 1
    hoy = p.sis.pareja_dia.dia()                                  # y tu pareja lo recuerda como tiempo contigo (pareja_dia.py)
    assert hoy["hechos"]["hijos"]["dato"] == "Leo" and hoy["min"] >= 60


def test_lo_que_pasa_por_el_camino(robot, monkeypatch):
    p = _partida(robot)
    h = _hijo(p, "nino", "Leo")
    p.dia, p.reloj = 6, 11 * 60.0
    suc = next(s for s in FV.SUCESOS if "nino" in s["etapas"] and any(o.get("coste") for o in s["opciones"]))
    monkeypatch.setattr(FV, "_suceso", lambda p_, hs: suc)
    dinero = p.j.dinero
    plan = FV._por_id(FV.PLANES, "paseo")
    FV.salir(p, plan, [h])
    op = next(o for o in suc["opciones"] if o.get("coste"))
    _escena(robot, elegir=op["texto"])
    _cerrar(robot)
    assert p.j.dinero < dinero and h["hoy"]["salida"] == p.dia
    p.cfg["salidas_hijos"] = "tranquilas"
    monkeypatch.undo()
    assert all(FV._suceso(p, [h]) is None for _ in range(30))


def test_escape_no_paga_ni_cuenta(robot):
    p = _partida(robot, salidas_hijos="tranquilas")
    h = _hijo(p, "nino", "Leo")
    p.dia, p.reloj = 6, 11 * 60.0
    dinero = p.j.dinero
    FV.salir(p, FV._por_id(FV.PLANES, "cine"), [h])
    _cerrar(robot)
    assert p.j.dinero == dinero and (h.get("hoy") or {}).get("salida") != p.dia


def test_opciones_en_el_menu_y_la_opcion_apagada(robot):
    p = _partida(robot)
    _pareja(p)
    p.dia, p.reloj = 6, 11 * 60.0                                 # el día antes de que nazcan: cambiarlo después les hace crecer
    h, h2 = _hijo(p, "nino", "Leo"), _hijo(p, "adolescente", "Sara", "m")
    assert any(o.texto.startswith("Salir con Leo") for o in FV.opciones_hijo(p, h))
    assert any(o.texto.startswith("Salir en familia") for o in FV.opciones_familia(p))
    p.cfg["salidas_hijos"] = "no"
    assert not FV.opciones_hijo(p, h) and not FV.opciones_familia(p)


# ------------------------------------------------------------------ 6: los hijos adultos
def test_vida_del_hijo_adulto_con_la_crianza(robot):
    p = _partida(robot)
    h = _hijo(p, "adulto", "Marta", "m")
    v = FV.vida(p, h)
    assert v["ocupacion"] and FV.ocupacion(v["ocupacion"]) and v["pareja"]
    assert FV.vida_txt(p, h) and FV.resumen_corto(p, h)
    textos = [o.texto for o in FV.opciones_hijo(p, h)]
    assert any(t.startswith("Su vida") for t in textos) and any(t.startswith("Aconsejar a Marta") for t in textos)
    assert any(t.startswith("Ayudar a Marta") for t in textos) and any(t.startswith("Pasar un rato con Marta") for t in textos)
    # la vida avanza con los días
    antes = dict(v)
    for _ in range(60):
        p.dia += 1
        FV.avanzar(p, h, avisar=False)
    assert (v["ocupacion"], v["pareja"], v["problema"]) != (antes["ocupacion"], antes["pareja"], antes["problema"]) or v.get("noticias")
    p.cfg["hijos_adultos"] = "no"
    assert not any(o.texto.startswith(("Su vida", "Aconsejar", "Ayudar", "Pasar un rato")) for o in FV.opciones_hijo(p, h))


def test_criar_bien_se_nota_de_mayor(robot):
    p = _partida(robot)
    h = _hijo(p, "nino", "Leo")
    c0 = dict(FV.crianza(h))
    FV.sumar(h, {"estudios": 30, "valores": 30})
    c = FV.crianza(h)
    assert c["estudios"] > c0["estudios"] and c["valores"] > c0["valores"] and all(0 <= c[k] <= 100 for k in FV.RASGOS)


def test_aconsejar_ayudar_con_dinero_y_un_puesto(robot):
    p = _partida(robot)
    h = _hijo(p, "adulto", "Marta", "m")
    v = FV.vida(p, h)
    # un consejo que le vale, y te hace caso
    v["ocupacion"] = "busca_trabajo"
    ks = FV.consejos_para(p, h)
    assert ks
    carino = h.get("carino", 50)
    t = FV.aconsejar(p, h, ks[0], azar=lambda: 0.0)
    assert t and h["carino"] > carino and h["hoy"]["consejo"] == p.dia
    # y uno que no
    carino = h["carino"]
    FV.aconsejar(p, h, ks[0], azar=lambda: 0.999)
    assert h["carino"] < carino
    # un apuro de dinero se arregla con dinero
    deudas = FV.problema("deudas")
    v["problema"] = "deudas"
    dinero = p.j.dinero
    assert FV.dar_dinero(p, h, int(deudas["dinero"]))
    assert v["problema"] == "" and p.j.dinero == dinero - int(deudas["dinero"])
    # si apuesta, darle dinero lo empeora
    v["problema"] = "apuestas"
    FV.dar_dinero(p, h, 100)
    assert v["problema"] == (FV.problema("apuestas").get("peor") or "apuestas")
    # un puesto en tu negocio
    l = next(iter(p.mundo.lugares.values()))
    assert FV.dar_puesto(p, h, l)
    assert FV.ocupacion(v["ocupacion"]).get("tuyo") and v.get("negocio") == l.id
    assert FV.quitar_puesto(p, h) and not FV.ocupacion(v["ocupacion"]).get("tuyo")


def test_saber_de_su_vida_es_una_escena(robot):
    p = _partida(robot)
    h = _hijo(p, "adulto", "Marta", "m")
    carino = h.get("carino", 50)
    FV.saber(p, h)
    _escena(robot)
    _cerrar(robot)
    assert h["hoy"]["saber"] == p.dia and h["carino"] > carino


def test_partida_antigua_sin_vida_ni_crianza(robot):
    p = _partida(robot)
    h = _hijo(p, "adulto", "Marta", "m")
    for k in ("vida", "crianza"):
        h.pop(k, None)
    FV.al_dia(p)
    assert FV.vida(p, h)["ocupacion"] and FV.crianza(h)
    h2 = _hijo(p, "nino", "Leo")
    h2.pop("crianza", None)
    p.dia_familia()
    assert FV.crianza(h2)


# ------------------------------------------------------------------ opciones, editor
def test_las_opciones_nuevas_con_su_ayuda(robot):
    for k, v in (("salidas_hijos", "normal"), ("hijos_adultos", "normal"), ("lecciones_clase", 3), ("combates_gimnasio", "deporte")):
        assert config.POR_DEFECTO[k] == v and v in config.OPCIONES[k] and k in opciones_dep.FOTO
    for r in cambiar_opciones(robot, ("salidas_hijos", "hijos_adultos", "lecciones_clase", "combates_gimnasio"), con={"tener_hijos": True}).values():
        assert r.ayuda, r


def test_el_editor_cubre_lo_nuevo():
    from editor import esquema
    for s in ("ajuste_familia_vida", "plan_hijos", "suceso_salida", "ocupacion_hijo", "pareja_hijo", "problema_hijo", "consejo_hijo",
              "contacto_hijo", "tema_asignatura"):
        assert s in esquema.ESQUEMAS, s
    campos = {c["k"] for c in esquema.ESQUEMAS["combate"]["campos"]}
    assert {"prestigio", "forma", "fama", "frases_victoria"} <= campos
