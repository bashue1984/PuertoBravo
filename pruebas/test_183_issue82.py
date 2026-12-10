"""Issue 82 (1.8.3): más perfiles en Brava Cita y los que pasaste vuelven con los días (con su opción); los sacerdotes,
«padre» y no «don»; las mascotas perdidas que se buscan por el oído (con su opción); y la confesión que no te deja sin
misa si está a punto de empezar (con su opción)."""
import random

import pygame

from juego import config, iglesias as IG, mascotas as MA, vida_protagonista as VP
from juego import opciones_dep as dep
from juego.menus import Menu
from ayudas.menus import cambiar_opciones


def _partida(robot, **opciones):
    p = robot.nueva_partida()
    for k, v in dict(dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada"), **opciones).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.personas = [q for q in p.personas if q.tipo == "perro"]
    p.t_poblar = 1e9
    return p


def _cerrar(robot):
    while robot.app.pila[-1] is not robot.p:
        robot.app.pila.pop()


# ====================================================================== las opciones
def test_las_opciones_nuevas(robot):
    for k, v, ops in (("citas_vuelven", "normal", ["normal", "pronto", "tarde", "nunca"]),
                      ("mascotas_perdidas", "normal", ["normal", "a_menudo", "poco", "nunca"]),
                      ("confesion_misa", "esperar", ["esperar", "libre"])):
        assert config.POR_DEFECTO[k] == v and config.OPCIONES[k] == ops and k in dep.FOTO, k
    hechos = cambiar_opciones(robot, ("citas_vuelven", "mascotas_perdidas", "confesion_misa"))
    assert [hechos[k].despues for k in ("citas_vuelven", "mascotas_perdidas", "confesion_misa")] == ["pronto", "a_menudo", "libre"]


# ====================================================================== Brava Cita
def test_hay_perfiles_para_cada_cual(robot):
    robot.nueva_partida()
    assert len(VP.PERFILES) >= 34
    for genero in ("h", "m"):
        for gusta in ("h", "m"):
            n = sum(1 for x in VP.PERFILES if x.get("genero") == genero and x.get("le_gustan") in (gusta, "todos") and not x.get("adultos"))
            assert n >= 6, (genero, gusta, n)


def test_los_que_pasaste_vuelven_con_los_dias(robot):
    p = _partida(robot, red_social_movil=True)
    hoy = p.vp_perfiles()
    assert hoy
    for pf in hoy:
        p.vp_pasar(pf)
    assert not p.vp_perfiles()
    p.dia += 1
    manana = {pf["id"] for pf in p.vp_perfiles()}
    assert not ({pf["id"] for pf in hoy} & manana)               # al día siguiente, aún no
    p.dia += VP.AJ.entero("perfil_vuelve_dias")
    assert {pf["id"] for pf in p.vp_perfiles(todos=True)} & {pf["id"] for pf in hoy}
    p.cfg["citas_vuelven"] = "nunca"
    assert not ({pf["id"] for pf in p.vp_perfiles(todos=True)} & {pf["id"] for pf in hoy})
    p.cfg["citas_vuelven"] = "pronto"
    p.dia += 0
    assert {pf["id"] for pf in p.vp_perfiles(todos=True)} & {pf["id"] for pf in hoy}


# ====================================================================== los sacerdotes
def test_los_sacerdotes_son_padre(robot):
    robot.nueva_partida()
    for ig in IG.IGLESIAS:
        assert not str(ig["cura"]).lower().startswith("don "), ig["cura"]
    assert IG.contraer("oyes la voz de el padre Anselmo y a el padre Julián") == "Oyes la voz del padre Anselmo y al padre Julián"
    assert IG.contraer("el padre Anselmo abre los brazos. el padre Anselmo sonríe.") == "El padre Anselmo abre los brazos. El padre Anselmo sonríe."
    assert IG.contraer("Lo dicen en El Muelle, de El Puerto") == "Lo dicen en El Muelle, de El Puerto"


# ====================================================================== la confesión y la misa
def _iglesia_con_misa(p):
    for ig in IG.IGLESIAS:
        l = p.lugares.get(ig["lugar"])
        if l is not None and ig["misas"]:
            return ig, l
    raise AssertionError("no hay iglesia con misa")


def test_confesarse_antes_de_misa_espera(robot):
    from juego import menus_iglesia as MI
    p = _partida(robot, vida_iglesias=True)
    ig, l = _iglesia_con_misa(p)
    misa = ig["misas"][0]
    p.reloj = misa - 10                                          # diez minutos antes
    MI.menu_lugar(p, l)
    m = robot.app.pila[-1]
    o = next(o for o in m.opciones if o.texto.startswith("Confesarte"))
    assert "va a empezar la misa" in o.texto
    o.accion()
    assert "misa" in robot.dicho()[-200:] and robot.app.pila[-1] is m
    assert any(x.texto.startswith("Oír misa") or x.texto.startswith("Oír la misa") for x in m.opciones)
    _cerrar(robot)
    p.cfg["confesion_misa"] = "libre"
    MI.menu_lugar(p, l)
    o = next(o for o in robot.app.pila[-1].opciones if o.texto.startswith("Confesarte"))
    assert "va a empezar" not in o.texto
    _cerrar(robot)
    p.cfg["confesion_misa"] = "esperar"
    p.reloj = misa + 120                                         # después de la misa, sin otra cerca
    if not any(abs(m2 - p.reloj) < 60 for m2 in ig["misas"]):
        MI.menu_lugar(p, l)
        o = next(o for o in robot.app.pila[-1].opciones if o.texto.startswith("Confesarte"))
        assert "va a empezar" not in o.texto
        _cerrar(robot)


# ====================================================================== las mascotas perdidas
def _con_aviso(p, monkeypatch):
    monkeypatch.setattr(random, "random", lambda: 0.0)
    p.dia_mascotas()
    monkeypatch.undo()
    a = p.masc()["aviso"]
    assert a is not None
    return a


def test_aviso_en_el_muelle_buscar_coger_y_devolver(robot, monkeypatch):
    p = _partida(robot, red_social_movil=True, mascotas_perdidas="normal")
    a = _con_aviso(p, monkeypatch)
    assert a["m"]["nombre"] in p.masc_aviso_txt() and str(a["euros"]) in p.masc_aviso_txt()
    from juego import menus_vida_prot as MV
    MV.menu_red(p)
    m = robot.app.pila[-1]
    o = next(o for o in m.opciones if (o.texto if isinstance(o.texto, str) else o.texto()).startswith("Se busca"))
    o.accion()
    robot.app.pila[-1].opciones[0].accion()                     # Buscarlo
    _cerrar(robot)
    d = p.masc()
    assert d["busca"] and d["pos"] is not None
    p.teletransportar(*d["pos"])
    p.actualizar_mascotas(0.1)
    obj = p._masc_objeto()
    assert obj is not None and obj.sonido in ("mascota_gato", "mascota_perro")
    monkeypatch.setattr(random, "random", lambda: 0.99)          # esta vez no se escapa
    dinero = p.j.dinero
    p.recoger(obj)
    monkeypatch.undo()
    assert d["cogida"] and p._masc_objeto() is None
    l = p.masc_lugar()
    p.teletransportar(l.x, l.y)
    p.actualizar_mascotas(0.1)
    assert p.j.dinero == dinero + a["euros"] and d["aviso"] is None and p.j.stats.get("mascotas") == 1


def test_se_escapa_y_caduca(robot, monkeypatch):
    p = _partida(robot, red_social_movil=True)
    _con_aviso(p, monkeypatch)
    p.masc_aceptar()
    d = p.masc()
    p.teletransportar(*d["pos"])
    p.actualizar_mascotas(0.1)
    obj = p._masc_objeto()
    antes = list(d["pos"])
    monkeypatch.setattr(random, "random", lambda: 0.0)           # se escapa
    p.recoger(obj)
    monkeypatch.undo()
    assert not d["cogida"] and d["escapes"] == 1 and d["pos"] != antes and p._masc_objeto() is obj
    p.dia += 3
    p.actualizar_mascotas(0.1)
    assert d["aviso"] is None and p._masc_objeto() is None and "por su cuenta" in robot.dicho()


def test_sin_la_opcion_ni_red_social_no_hay_mascotas(robot, monkeypatch):
    p = _partida(robot, red_social_movil=True, mascotas_perdidas="nunca")
    monkeypatch.setattr(random, "random", lambda: 0.0)
    p.dia_mascotas()
    assert p.masc()["aviso"] is None
    p.cfg["mascotas_perdidas"], p.cfg["red_social_movil"] = "normal", False
    p.dia_mascotas()
    monkeypatch.undo()
    assert p.masc()["aviso"] is None


def test_partida_antigua_sin_mascotas(robot):
    p = _partida(robot)
    d = p.a_dict()
    d["jugador"].pop("mascotas", None)
    robot.app.empezar_partida(d)
    q = robot.app.partida
    assert q.masc()["aviso"] is None


def test_datos_editor_y_sonidos(robot):
    robot.nueva_partida()
    assert len(MA.MASCOTAS) >= 6 and {m["especie"] for m in MA.MASCOTAS} == {"gato", "perro"}
    assert any(m.get("genero") == "m" for m in MA.MASCOTAS) and any(m.get("genero") == "h" for m in MA.MASCOTAS)
    from editor import esquema
    assert "mascota_perdida" in esquema.ESQUEMAS and "ajuste_mascotas" in esquema.ESQUEMAS
    from juego import catalogo_sonidos
    for s in ("mascota_gato", "mascota_perro", "mascota_huye", "mascota_coger", "mascota_entregar"):
        assert s in catalogo_sonidos.FICHAS, s
