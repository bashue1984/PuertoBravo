"""El crimen tiene memoria (1.8.3): los testigos que corren a denunciar, los rivales que te recuerdan, las pruebas del
crimen, los rumores de la calle y la familia de la víctima, las conspiraciones de las bandas y la guerra de sucesión,
la semana de los receptadores, la vigilancia de fondo y los grupos de la ciudad. Cada mecánica con su opción."""
import random

from juego import config, crimen_memoria as CM, grupos_ciudad as GR, mercado_semana as MS, pruebas_crimen as PC, rivales as RV
from juego import rumores as RU, testigos as TM, vigilancia as VG, conspiraciones as CS
from juego import opciones_dep as dep
from juego.entidades import Persona
from ayudas.menus import cambiar_opciones

OPCIONES = {"testigos": ("momento", ["momento", "corren", "no"]), "rivales": ("normal", ["normal", "muchos", "pocos", "nunca"]),
            "pruebas_crimen": ("grandes", ["grandes", "todo", "no"]), "rumores_calle": ("normal", ["normal", "muchos", "pocos", "nunca"]),
            "conspiraciones": ("normal", ["normal", "muchas", "pocas", "nunca"]), "precios_receptador": ("semana", ["semana", "fijos"]),
            "vigilancia_fondo": ("normal", ["normal", "fuerte", "suave", "no"])}


def _partida(robot, genero="h", **opciones):
    p = robot.nueva_partida(genero=genero)
    base = dict(sucesos=True, patrullas_calle=False, ambulancias=False, charla_peatones="nada", testigos="corren")
    for k, v in dict(base, **opciones).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.personas = [q for q in p.personas if q.tipo == "perro"]
    p.vehiculos = [v for v in p.vehiculos if not p.es_patrulla(v)]
    p.t_poblar = 1e9
    return p


def _civil(p, dx=5.0, dy=0.0, tono=0.9):
    x, y = p.pos()
    q = Persona("civil", *p.mundo.punto_libre(x + dx, y + dy))
    q.tono = tono
    p.personas.append(q)
    return q


def _cerrar(robot):
    while robot.app.pila[-1] is not robot.p:
        robot.app.pila.pop()


# ====================================================================== las opciones
def test_las_opciones_nuevas(robot):
    for k, (serie, ops) in OPCIONES.items():
        assert config.POR_DEFECTO[k] == serie and config.OPCIONES[k] == ops and k in dep.FOTO, k
    assert config.POR_DEFECTO["grupos_ciudad"] is True and "grupos_ciudad" in dep.FOTO
    hechos = cambiar_opciones(robot, list(OPCIONES) + ["grupos_ciudad"])
    for k, (serie, ops) in OPCIONES.items():
        assert hechos[k].antes == serie and hechos[k].despues == ops[1], k


# ====================================================================== 1. los testigos que corren
def test_el_testigo_corre_y_te_denuncia(robot, monkeypatch):
    p = _partida(robot)
    q = _civil(p)
    monkeypatch.setattr(random, "random", lambda: 0.99)          # no se queda callado: corre
    p.delito(2, "atraco")
    monkeypatch.undo()
    t = p.tm_testigo()
    assert t is not None and t["p"] is q and p.j.puntos_busqueda == 0
    assert q.acecha and "Testigo" in q.nombre and "olicía" in robot.dicho().split(" | ")[-1]
    antes = (q.x, q.y)
    for _ in range(10):
        p.tm_actualizar(0.1)
    assert (q.x, q.y) != antes                                   # se aleja corriendo
    p.delito(1, "disparos")                                      # mientras corre, lo suma a lo que va a contar
    assert p.tm_testigo()["puntos"] == 3
    t["hasta"] = p.t - 1
    p.tm_actualizar(0.1)
    assert p.tm_testigo() is None and p.j.puntos_busqueda > 0 and not q.acecha


def test_alcanzar_al_testigo_y_pagarle(robot, monkeypatch):
    p = _partida(robot)
    q = _civil(p)
    monkeypatch.setattr(random, "random", lambda: 0.99)
    p.delito(2, "atraco")
    monkeypatch.undo()
    p.j.dinero = 1000
    p.teletransportar(q.x, q.y)
    p.tm_actualizar(0.1)
    assert p.tm_testigo()["alcanzado"]
    assert p.tm_intro()                                          # Intro a su lado: el menú
    m = robot.app.pila[-1]
    textos = [o.texto for o in m.opciones]
    assert any(t.startswith("Asustarl") for t in textos) and any(t.startswith("Pagarle") for t in textos) and any(t.startswith("Dejarl") for t in textos)
    precio = p.tm_precio()
    monkeypatch.setattr(random, "random", lambda: 0.0)
    next(o for o in m.opciones if o.texto.startswith("Pagarle")).accion()
    monkeypatch.undo()
    assert p.tm_testigo() is None and p.j.dinero == 1000 - precio and p.j.puntos_busqueda == 0
    _cerrar(robot)


def test_asustarle_mal_y_dejarle_ir(robot, monkeypatch):
    p = _partida(robot)
    q = _civil(p)
    monkeypatch.setattr(random, "random", lambda: 0.99)
    p.delito(2, "atraco")
    p.teletransportar(q.x, q.y)
    p.tm_actualizar(0.1)
    p.tm_asustar()                                               # con 0,99 sale mal: vuelve a correr con más que contar
    assert p.tm_testigo() is not None and p.tm_testigo()["puntos"] > 2 and not p.tm_testigo()["alcanzado"]
    p.tm_testigo()["alcanzado"] = True
    p.tm_dejar()                                                 # con 0,99 no se calla: denuncia
    monkeypatch.undo()
    assert p.tm_testigo() is None and p.j.puntos_busqueda > 0


def test_con_fama_no_corre_y_las_otras_opciones(robot, monkeypatch):
    p = _partida(robot)
    _civil(p)
    p.j.reputacion = 100
    assert p.tm_no_corre(*p.pos()) >= TM.AJ("no_corre_base") + TM.AJ("no_corre_fama") - 0.01
    monkeypatch.setattr(random, "random", lambda: 0.0)           # no corre: te tiene respeto
    p.delito(2, "atraco")
    monkeypatch.undo()
    assert p.tm_testigo() is None and p.j.puntos_busqueda == 0
    p.j.reputacion = 0
    p.cfg["testigos"] = "momento"                                # como antes: sube al momento
    p.delito(2, "atraco")
    assert p.tm_testigo() is None and p.j.puntos_busqueda > 0
    p.j.puntos_busqueda = 0
    p.cfg["testigos"] = "no"                                     # nadie de la calle denuncia
    p.delito(2, "atraco")
    assert p.j.puntos_busqueda == 0
    p.cfg["testigos"] = "corren"
    p.en_servidor = True
    assert TM.modo(p) == "momento"
    p.en_servidor = False


def test_con_un_agente_cerca_no_hay_carrera(robot):
    p = _partida(robot)
    _civil(p)
    x, y = p.pos()
    ag = Persona("policia", x + 10, y)
    p.personas.append(ag)
    p.delito(2, "atraco")
    assert p.tm_testigo() is None and p.j.puntos_busqueda > 0


# ====================================================================== 2. los rivales
def _enemigo(p, tono=0.9, tipo="banda"):
    x, y = p.pos()
    e = Persona(tipo, x + 8, y)
    e.hostil, e.tono, e.salud = True, tono, 100.0
    e.banda = "Los Calaveras"
    p.personas.append(e)
    return e


def test_el_que_escapa_vuelve_como_rival(robot, monkeypatch):
    p = _partida(robot, rivales="muchos")
    e = _enemigo(p)
    p.rv_herido(e, atropello=True)
    p.personas.remove(e)                                         # se ha ido vivo
    monkeypatch.setattr(random, "random", lambda: 0.0)
    p.rv_revisar()
    monkeypatch.undo()
    r = p.rv_lista()[0]
    assert r["como"] == "atropello" and r["apodo"] in RV.APODOS["atropello"]["apodos_h"] and r["banda"] == "Los Calaveras"
    assert "te la tiene jurad" in robot.dicho()
    p.dia = r["proximo"]
    e2 = _enemigo(p)
    monkeypatch.setattr(random, "random", lambda: 0.0)
    assert p.rv_en_grupo([e2], "Los Calaveras") is r
    monkeypatch.undo()
    assert e2.rv_id == r["id"] and r["apodo"] in e2.nombre and e2.frases and r["veces"] == 1
    assert r["donde"] in e2.frases[0]                            # su frase recuerda el sitio
    p.personas.remove(e2)                                        # se te vuelve a escapar: crece su fama
    p.rv_revisar()
    assert r["fama"] == 1 and r["estado"] == "activo"
    p.dia = r["proximo"]
    e3 = _enemigo(p)
    p.rv_vestir(e3, r)
    e3.muerto = True                                             # le vences: se acaba
    p.rv_revisar()
    assert r["estado"] == "vencido" and not p.rv_lista()
    assert "le venciste" in p.rv_txt(r)


def test_rival_mujer_y_sin_rivales(robot, monkeypatch):
    p = _partida(robot, rivales="muchos")
    e = _enemigo(p, tono=1.3)
    p.rv_herido(e)
    p.personas.remove(e)
    monkeypatch.setattr(random, "random", lambda: 0.0)
    p.rv_revisar()
    monkeypatch.undo()
    r = p.rv_lista()[0]
    assert r["genero"] == "m" and r["apodo"] in RV.APODOS[r["como"]]["apodos_m"]
    p.cfg["rivales"] = "nunca"
    e = _enemigo(p)
    p.rv_herido(e)
    p.personas.remove(e)
    monkeypatch.setattr(random, "random", lambda: 0.0)
    p.rv_revisar()
    monkeypatch.undo()
    assert len(p.rv_lista()) == 1


def test_el_rival_en_la_carcel_y_por_la_calle(robot, monkeypatch):
    p = _partida(robot, rivales="normal")
    r = p.rv_crear("banda", "h", "bala", "El Puerto", banda="Los Calaveras", hablar=False)
    r["proximo"] = p.dia
    salud = p.j.salud
    monkeypatch.setattr(random, "random", lambda: 0.0)
    assert p.rv_en_carcel()
    monkeypatch.undo()
    assert p.j.salud < salud and r["visto"] == p.dia
    r["visto"], r["proximo"] = -1, p.dia
    gente = p.rv_emboscada(r)
    assert gente and gente[0].rv_id == r["id"] and gente[0] in p.personas


# ====================================================================== 3. las pruebas del crimen
def _tienda(p):
    return next(l for l in p.mundo.lugares.values() if l.tipo == "tienda")


def test_las_pruebas_que_quedan_y_limpiarlas(robot, monkeypatch):
    p = _partida(robot, pruebas_crimen="todo", rumores_calle="nunca")
    l = _tienda(p)
    p.teletransportar(l.x, l.y)
    v = p.crear_vehiculo("sedan", l.x + 3, l.y, 0)
    p._pc_coche = (v, p.t)
    p.cm_disparo(l.x, l.y)
    p.cm_suceso("atraco_local", lugar=l)
    tipos = {x["tipo"] for x in p.pc_lista()}
    assert tipos == {"huellas", "casquillos", "camara", "coche"}, tipos
    assert "móvil" in robot.dicho().split(" | ")[-1]
    o = next(o for o in p.objetos if o.tipo == "casquillos")
    p.recoger(o)                                                 # Intro sobre ellos
    assert "casquillos" not in {x["tipo"] for x in p.pc_lista()} and o not in p.objetos
    pr = next(x for x in p.pc_lista() if x["tipo"] == "coche")
    p.teletransportar(v.x + 2, v.y)
    assert p.pc_quemar(pr) and v.ardiendo > 0 and v.salud == 0
    pr = next(x for x in p.pc_lista() if x["tipo"] == "camara")
    p.teletransportar(l.x, l.y)
    p.j.dinero = 2000
    monkeypatch.setattr(random, "random", lambda: 0.0)
    assert p.pc_sobornar(pr)
    monkeypatch.undo()
    assert {x["tipo"] for x in p.pc_lista()} == {"huellas"}
    pr = p.pc_lista()[0]
    pr["hallar"] = 0
    p.pc_revisar()
    assert pr["hallada"]


def test_con_guantes_no_hay_huellas_y_las_opciones(robot):
    p = _partida(robot, pruebas_crimen="todo")
    p.j.objetos["guantes"] = 1
    PC.AJ.n["guantes_desgaste"] = 0
    try:
        p.cm_suceso("atraco_calle")
    finally:
        PC.AJ.n["guantes_desgaste"] = PC.AJ._n["guantes_desgaste"]
    assert "huellas" not in {x["tipo"] for x in p.pc_lista()}
    p.j.objetos.pop("guantes", None)
    p.cm()["pruebas"] = []
    p.cfg["pruebas_crimen"] = "grandes"
    p.cm_suceso("atraco_calle")                                  # no es un golpe grande
    assert not p.pc_lista()
    p.cm_suceso("homicidio")
    assert {x["tipo"] for x in p.pc_lista()} >= {"huellas"}
    p.cm()["pruebas"] = []
    p.cfg["pruebas_crimen"] = "no"
    p.dia += 1
    p.cm_suceso("homicidio")
    assert not p.pc_lista()


def test_las_pruebas_pesan_en_el_juicio(robot):
    p = _partida(robot, pruebas_crimen="grandes", justicia_carcel=True)
    p.cm_suceso("homicidio")
    for x in p.pc_lista():
        x["hallada"] = True
    _cargos, pruebas, _testigos = p.jus_armar_causa(3)
    n = len(p._jus_indicios)
    assert n >= 1 and all(t in pruebas for t in p._jus_indicios) and not p.pc_lista()
    base = {"testigos": [], "pruebas": [], "abogado": "", "juez": "", "cargos": [{"d": 10}]}
    con = dict(base, pruebas=list(p._jus_indicios), indicios=n)
    sin = dict(base, indicios=0)
    assert p.jus_absolucion(sin) > p.jus_absolucion(con)
    assert p.jus_pide(sin)[1] < p.jus_pide(con)[1]


# ====================================================================== 4. los rumores y la familia
def test_la_calle_habla_con_versiones(robot, monkeypatch):
    p = _partida(robot, rumores_calle="muchos", pruebas_crimen="no")
    monkeypatch.setattr(random, "random", lambda: 0.0)
    p.cm_suceso("homicidio")
    monkeypatch.undo()
    r = p.ru_lista()[0]
    versiones = {}
    for v in RU.VERSIONES:
        monkeypatch.setattr(p, "ru_version", lambda b, v=v: v)
        versiones[v] = p.ru_texto(r, "x")
    monkeypatch.undo()
    assert len(set(versiones.values())) == 3                     # cada barrio lo cuenta a su manera
    p.cm_suceso("homicidio")                                     # el mismo día no hay otro rumor del mismo suceso
    assert len(p.ru_lista()) == 1
    monkeypatch.setattr(random, "random", lambda: 0.0)
    oido = p.ru_de_paso()
    monkeypatch.undo()
    assert oido
    antes = r["fuerza"]
    p.dia_rumores()
    assert r["fuerza"] < antes
    p.j.ciudadania = 100
    monkeypatch.setattr(random, "random", lambda: 0.0)
    assert p.ru_desmentir(r)
    monkeypatch.undo()
    assert r["desmentido"] and r["fuerza"] < antes


def test_vender_un_chisme(robot, monkeypatch):
    p = _partida(robot, rumores_calle="normal")
    c = p.ru_chismes()[0]
    otra = next(b for b in __import__("juego.gente", fromlist=["x"]).nombres_bandas() if b != c["banda"])
    antes, dinero = p.rep_banda(otra), p.j.dinero
    monkeypatch.setattr(random, "random", lambda: 0.99)          # la del chisme no se entera
    assert p.ru_vender(c, otra)
    monkeypatch.undo()
    assert p.rep_banda(otra) > antes and p.j.dinero > dinero and c["vendido"]
    assert not p.ru_vender(c, otra)


def test_la_familia_de_la_victima(robot, monkeypatch):
    p = _partida(robot, rumores_calle="normal")
    q = _civil(p)
    q.muerto = True
    monkeypatch.setattr(random, "random", lambda: 0.0)           # viene a vengarse
    f = p.ru_familia(q, CM.SUCESOS["homicidio"], q.x, q.y)
    monkeypatch.undo()
    assert f and f["tipo"] == "venganza" and f["victima"]
    p.dia = f["dia"]
    monkeypatch.setattr(random, "random", lambda: 0.0)
    p.ru_revisar()
    monkeypatch.undo()
    assert f["estado"] == "vino" and any(getattr(e, "tag", "") == "familiar" for e in p.personas)
    monkeypatch.setattr(random, "random", lambda: 0.7)           # sí te busca (0,7 < 40 por ciento no), pero se niega a atenderte
    RU.AJ.n["familia_normal"] = 100
    try:
        f2 = p.ru_familia(q, CM.SUCESOS["homicidio"], q.x, q.y)
    finally:
        RU.AJ.n["familia_normal"] = RU.AJ._n["familia_normal"]
    monkeypatch.undo()
    assert f2 and f2["tipo"] == "rechazo" and f2["lugar"]
    f2["estado"] = "busca"
    assert p.hon_negativa(p.lugares[f2["lugar"]])


# ====================================================================== 5. las conspiraciones y la sucesión
def _barrio_mio(p):
    b = p.mundo.barrios[0]
    p.j.territorios = [b["id"]]
    return b


def test_una_banda_conspira_y_cae_en_la_trampa(robot, monkeypatch):
    p = _partida(robot, conspiraciones="muchas")
    b = _barrio_mio(p)
    monkeypatch.setattr(random, "random", lambda: 0.0)
    p.dia_conspiraciones()
    monkeypatch.undo()
    c = p.cs()
    assert c and c["obj"]["id"] == b["id"] and c["pistas"] >= 1 and "Lo que traman" in robot.dicho()
    p.j.dinero = 5000
    assert p.cs_trampa() and c["trampa"]
    p.dia = c["dia"]
    p.dia_conspiraciones()
    assert p.cs() is None and p.j.amenaza is None and "esperándoles" in robot.dicho()


def test_si_no_haces_nada_el_golpe_llega(robot, monkeypatch):
    p = _partida(robot, conspiraciones="normal")
    b = _barrio_mio(p)
    monkeypatch.setattr(random, "random", lambda: 0.0)
    p.dia_conspiraciones()
    monkeypatch.undo()
    p.dia = p.cs()["dia"]
    p.dia_conspiraciones()
    assert p.j.amenaza and p.j.amenaza["territorio"] == b["id"]


def test_la_guerra_de_sucesion(robot, monkeypatch):
    p = _partida(robot, conspiraciones="normal", rivales="normal", mercado_negro=True)
    s = p.cs_jefe_caido("Los Calaveras")
    assert s and s["barrios"] and len(s["lugartenientes"]) == 3
    bid = s["barrios"][0]
    assert p.cs_factor_precio(bid) < 1.0 and p.ms_factor("barrio:" + bid, bid) < p.ms_factor("barrio:" + bid, None) + 1e-9
    p.dia = s["hasta"]
    n = len(p.rv_lista())
    p.dia_conspiraciones()
    assert p.cm()["sucesion"] is None and len(p.rv_lista()) == n + 1 and p.rv_lista()[-1]["como"] == "sucesion"


# ====================================================================== 6. la semana del receptador y la vigilancia
def test_el_receptador_tiene_su_semana(robot):
    p = _partida(robot, mercado_negro=True, precios_receptador="semana")
    rid = "barrio:" + p.mundo.barrios[0]["id"]
    assert p.ms_patron(rid, 3) is p.ms_patron(rid, 3)            # lo mismo cada vez que se pregunta
    factores = set()
    for dia in range(1, 8):
        p.dia = dia
        factores.add(round(p.ms_factor(rid), 3))
    assert len(factores) > 1                                     # cambia con los días de la semana
    p.cfg["precios_receptador"] = "fijos"
    assert p.ms_factor(rid) == 1.0
    p.cfg["precios_receptador"] = "semana"
    p.tac()["receptadores"] = True
    t = ""
    for k in range(40):
        t = p.ms_pista_txt(random.Random(k))
        if t:
            break
    assert t and p.cm()["sabidos"]
    rid2 = next(iter(p.cm()["sabidos"]))
    assert p.ms_sabido_txt(rid2) or p.ms_bajo_alto(rid2) is None


def test_la_vigilancia_de_fondo(robot, monkeypatch):
    p = _partida(robot, vigilancia_fondo="normal")
    assert p.vg_estado_txt() == ""
    p.vg_subir(80)
    assert p.vg_tramo() == 3 and p.vg_estado_txt()
    p._vg_t_cam = 0.0
    monkeypatch.setattr(random, "random", lambda: 0.0)
    for _ in range(30):                                          # el sitio se busca al azar: puede no salir una calzada a la primera
        p._vg_t_cam = 0.0
        p.vg_revisar()
        if p.vg_camuflado() is not None:
            break
    monkeypatch.undo()
    cam = p.vg_camuflado()
    assert cam is not None and cam.tag == "camuflado" and cam in p.vehiculos and "ralentí" in cam.nombre
    p.teletransportar(cam.x + 5, cam.y)
    _civil(p)
    p.delito(2, "atraco")                                        # delante del coche camuflado no hay carrera
    assert p.tm_testigo() is None and p.j.puntos_busqueda > 0
    antes = p.vg_valor()
    p.dia_vigilancia()
    assert p.vg_valor() < antes
    p.j.dinero = 5000
    monkeypatch.setattr(random, "random", lambda: 0.0)
    p.vg_sobornar()
    monkeypatch.undo()
    assert p.vg_valor() < antes - 20
    p.cfg["vigilancia_fondo"] = "no"
    assert p.vg_estado_txt() == "" and p.vg_valor() == 0


def test_un_delito_sin_testigos_sube_la_vigilancia(robot):
    p = _partida(robot, vigilancia_fondo="fuerte")
    p.delito(3, "atraco")
    assert p.j.puntos_busqueda == 0 and p.vg_valor() > 0


# ====================================================================== 7. los grupos de la ciudad
def test_los_grupos_de_la_ciudad(robot):
    p = _partida(robot, grupos_ciudad=True)
    g = GR.grupo_def("pescadores")
    rival = GR.grupo_def(g["rival"])
    b = next(b for m in p.mapas.values() for b in getattr(m, "barrios", []) or [] if b["id"] in g["barrios"])
    p.gr_suceso("homicidio", b)
    assert p.gr_opinion("pescadores") < 0
    p.cm()["grupos"]["pescadores"] = 50
    assert p.gr_tramo(p.gr_opinion("pescadores")) == "respeto" and "respeto" in p.gr_frase(g)
    antes_rival = p.gr_opinion(rival["id"])
    p.gr_favor(g)
    assert p.gr_opinion("pescadores") > 50 and p.gr_opinion(rival["id"]) < antes_rival
    p.dia_grupos()
    assert p.gr_opinion("pescadores") < 62
    p.cfg["grupos_ciudad"] = False
    assert p.gr_de_barrio(b) == [] and p.gr_trato() == 1.0


def test_al_entrar_en_su_barrio_y_sus_precios(robot):
    p = _partida(robot, grupos_ciudad=True)
    b = p.cm_barrio()
    gs = p.gr_de_barrio(b)
    if not gs:                                                   # un barrio sin grupo: se le pone uno para la prueba
        GR.GRUPOS[0]["barrios"].append(b["id"])
        gs = p.gr_de_barrio(b)
    try:
        g = gs[0]
        p.cm()["grupos"][g["id"]] = 60
        p._gr_barrio = None
        p.gr_revisar()
        assert "respeto" in robot.dicho()
        assert p.gr_trato() < 1.0 and p.gr_fiado() > 0
        p.cm()["grupos"][g["id"]] = -60
        assert p.gr_trato() > 1.0 and p.gr_factor_barrio(b) < 0
    finally:
        if b["id"] in GR.GRUPOS[0]["barrios"] and b["id"] not in GR.GRUPOS_SERIE[0]["barrios"]:
            from juego import mundo
            CM.configurar(mundo.cargar_datos())


# ====================================================================== igualdad, el móvil, la partida antigua, los datos y los sonidos
def test_igual_para_ellas(robot, monkeypatch):
    p = _partida(robot)
    p.j.genero = "m"
    p.j.reputacion = 0
    assert p.ru_tu() in RU.AJ.lista("tu_m")
    p.j.genero = "h"
    assert p.ru_tu() in RU.AJ.lista("tu_h")
    p.j.reputacion = 100
    assert p.ru_tu() == p.j.nombre
    for t in VG.AJ.lista("niveles"):
        assert "[o|a]" not in __import__("juego.ajustes", fromlist=["x"]).quien_es(t)


def test_el_movil(robot):
    from juego import menus_crimen as MC
    p = _partida(robot)
    assert MC.opciones_movil(p, __import__("juego.menus", fromlist=["x"]).Opcion)
    MC.menu(p)
    m = robot.app.pila[-1]
    assert m.titulo.startswith("La calle y la policía")
    textos = [o.texto for o in m.opciones]
    assert any(t.startswith("Vigilancia de fondo") for t in textos) and any(t.startswith("Pruebas que has dejado") for t in textos)
    assert any(t.startswith("Quién te la tiene jurada") for t in textos) and any(t.startswith("Grupos de la ciudad") for t in textos)
    for f in (MC.menu_vigilancia, MC.menu_pruebas, MC.menu_rivales, MC.menu_rumores, MC.menu_conspiracion, MC.menu_grupos):
        f(p)
        assert robot.app.pila[-1].opciones
    _cerrar(robot)
    p.en_servidor = True                                     # en un servidor que no lo tiene: una entrada que dice por qué
    fuera = MC.opciones_movil(p, __import__("juego.menus", fromlist=["x"]).Opcion)
    assert len(fuera) == 1 and "no se juega en este servidor" in fuera[0].texto and "versión anterior" in fuera[0].ayuda
    p.en_servidor = False


def test_partida_antigua_sin_crimen(robot):
    p = _partida(robot)
    d = p.a_dict()
    d["jugador"].pop("crimen", None)
    robot.app.empezar_partida(d)
    q = robot.app.partida
    assert q.cm()["rivales"] == [] and q.vg_valor() == 0


def test_datos_editor_y_sonidos(robot):
    p = robot.nueva_partida()
    from juego import mundo
    for k in mundo.SECCIONES_CRIMEN_MEMORIA:
        assert k in p.datos and p.datos[k], k
    assert len(CM.SUCESOS) >= 10 and len(RV.APODOS) >= 6 and len(GR.GRUPOS) >= 6 and len(MS.PATRONES) == 4
    assert "guantes" in p.lugares["ferreteria"].d.get("vende", [])
    from editor import esquema
    for k in ("ajuste_testigos", "ajuste_rivales", "apodo_rival", "clase_rival", "ajuste_pruebas_crimen", "suceso_crimen", "ajuste_rumores",
              "ajuste_conspiraciones", "ajuste_receptador_semana", "patron_receptador", "ajuste_vigilancia", "ajuste_grupos_ciudad", "grupo_ciudad"):
        assert k in esquema.ESQUEMAS, k
    assert any(x["k"] == "camara" for x in esquema.ESQUEMAS["lugar"]["campos"])
    from juego import catalogo_sonidos, sintesis
    S = {}
    sintesis._sonidos_crimen_memoria(S)
    nuevos = ("testigo_alcanzado", "testigo_denuncia", "rival_sintonia", "casquillos", "coche_quemar", "conspiracion_pista", "motor_ralenti", "tiros_lejanos")
    assert set(S) == set(nuevos)
    for s in nuevos + ("sirena_lejana",):
        assert s in catalogo_sonidos.FICHAS and s in p.mez.sonidos, s


def test_en_marcha_con_los_fotogramas(robot, monkeypatch):
    """El juego corriendo de verdad: el testigo huye fotograma a fotograma, y lo demás se revisa sin fallar."""
    p = _partida(robot, vigilancia_fondo="fuerte", grupos_ciudad=True, rumores_calle="muchos")
    _civil(p)
    monkeypatch.setattr(random, "random", lambda: 0.99)
    p.delito(2, "atraco")
    monkeypatch.undo()
    assert p.tm_testigo() is not None
    p.vg_subir(90)
    robot.frames(90)
    t = p.tm_testigo()
    assert t is None or t["p"] in p.personas
    p.dia_crimen_memoria()
    robot.frames(10)
