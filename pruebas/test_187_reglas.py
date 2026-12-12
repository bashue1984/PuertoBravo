"""Issues 146 a 148 (1.8.6): el vigía con los eventos públicos y las reglas del mundo en los datos."""
import os
import random
import sys

from juego import config, reglas as RG, vigia as VG


def test_el_vigia_avisa_de_lo_que_cambia(robot):
    p = robot.nueva_partida()
    vistos = []
    p.eventos.escuchar("evento", lambda cual, datos: vistos.append(cual))
    p.sis.vigia._al_tiempo(0, dt=1.0)                            # la foto de antes
    p.j.estrellas = 2
    p.lluvia = True
    p.reloj = (int(p.reloj // 60) + 1) * 60 % 1440
    p.sis.vigia._al_tiempo(0, dt=1.0)
    assert {"sube_busqueda", "llueve", "hora"} <= set(vistos)
    assert all(n in VG.EVENTOS for n in vistos)


def test_las_reglas_de_serie_estan_y_la_opcion_existe(robot):
    robot.nueva_partida()
    assert config.POR_DEFECTO["reglas_mundo"] is True
    ids = {r["id"] for r in RG.reglas()}
    assert {"lluvia_moto_noche", "detenido_con_hijos", "busqueda_y_pareja"} <= ids
    propios = {e.get("texto") for r in RG.reglas() for e in r.get("hacer", []) if e.get("que") == "evento"}      # los del dominó (1.8.6)
    assert all(r["cuando"] in VG.EVENTOS or r["cuando"] in propios for r in RG.reglas())
    assert any(r["id"].startswith("domino_") for r in RG.reglas())


def test_una_regla_se_cumple_con_su_espera_y_sus_condiciones(robot):
    p = robot.nueva_partida()
    viejas = list(RG._DATOS["reglas"])
    RG._DATOS["reglas"] = [{"id": "prueba", "cuando": "hora", "si": [{"que": "dinero", "op": ">=", "valor": 100}],
                            "hacer": [{"que": "animo", "valor": 5}, {"que": "marca", "texto": "visto", "valor": "si"}, {"que": "evento", "texto": "mi_evento"}],
                            "espera_dias": 1},
                           {"id": "encadenada", "cuando": "mi_evento", "hacer": [{"que": "stat", "dato": "cadena", "valor": 1}]}]
    try:
        p.j.dinero, p.j.animo = 50, 50
        p.sis.reglas._al_evento("hora", {})
        assert p.j.animo == 50                                   # no llega al dinero
        p.j.dinero = 500
        p.sis.reglas._al_evento("hora", {})
        assert p.j.animo > 50 and p.j.reglas_mundo.marcas.get("visto") == "si" and p.j.stats.get("cadena") == 1
        animo = p.j.animo
        p.sis.reglas._al_evento("hora", {})
        assert p.j.animo == animo                                # espera un día
    finally:
        RG._DATOS["reglas"] = viejas


def test_el_retraso_y_la_probabilidad(robot):
    p = robot.nueva_partida()
    viejas = list(RG._DATOS["reglas"])
    RG._DATOS["reglas"] = [{"id": "luego", "cuando": "hora", "retraso_minutos": 30, "hacer": [{"que": "banco", "valor": 100}]},
                           {"id": "nunca", "cuando": "hora", "probabilidad": 0, "hacer": [{"que": "banco", "valor": 1000}]}]
    try:
        banco = p.j.banco
        p.sis.reglas._al_evento("hora", {}, azar=random.Random(1))
        assert p.j.banco == banco and p.j.reglas_mundo.cola
        p.reloj += 40
        p.sis.reglas._al_tiempo(40)
        assert p.j.banco == banco + 100 and not p.j.reglas_mundo.cola
    finally:
        RG._DATOS["reglas"] = viejas


def test_el_editor_avisa_de_una_regla_que_no_se_cumple_nunca():
    from editor import modelo
    cat = modelo.Catalogo() if hasattr(modelo, "Catalogo") else None
    if cat is None:
        return
    mod = modelo.Mod() if hasattr(modelo, "Mod") else None
    if mod is None:
        return
    mod.secciones["reglas"] = [{"id": "mala", "cuando": "no_existe", "hacer": [{"que": "decir", "texto": "hola"}]}]
    errores, avisos = modelo.comprobar(mod, cat)
    assert any("no_existe" in e for e in errores)


def test_el_comparador_de_mods():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "herramientas"))
    import comparar_mods as CM
    a = {"info": {"nombre": "A"}, "armas": [{"id": "x", "dano": 1}, {"id": "y"}]}
    b = {"info": {"nombre": "B"}, "armas": [{"id": "x", "dano": 2}, {"id": "z"}]}
    t = "\n".join(CM.comparar(a, b))
    assert "Solo en el primero: y" in t and "Solo en el segundo: z" in t and "x (dano)" in t and "nombre" in t


def test_un_mod_con_un_formato_mas_nuevo_no_se_carga():
    from juego import mundo_abierto as MA
    assert MA.problema_mod({"info": {"formato": MA.FORMATO_MODS + 1}}, "nuevo.json", ["nuevo.json"], "1.8.6")
    assert not MA.problema_mod({"info": {"formato": MA.FORMATO_MODS}}, "bien.json", ["bien.json"], "1.8.6")
