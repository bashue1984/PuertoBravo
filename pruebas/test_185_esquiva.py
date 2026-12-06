"""1.8.5, foro 999 a 1001: la persona que no se deja conquistar (juego/esquiva.py).

Mujer u hombre según lo que te atrae; sale pocos días, a uno de sus sitios y a unas horas; cada encuentro es una escena
que sube o baja su confianza; para su número, para ser pareja, la noche y prometeros pide mucho más que las demás
personas, también que seas alguien en la ciudad; te cita a horas exactas; y si rompéis, se va para siempre."""
import json
import os

from juego import esquiva
from juego.esquiva import AJ
from juego.menus import Menu

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _partida(robot, atraccion="mujeres"):
    p = robot.nueva_partida()
    p.cfg["atraccion"] = atraccion
    p.cfg["pareja_familiar"] = True
    p.cfg["persona_esquiva"] = "dificil"
    return p


def _alguien(p, nivel=3):
    """Le da al protagonista lo que pide el nivel, en difícil."""
    p.completadas = [f"m_prueba_{k}" for k in range(int(AJ(f"misiones_{nivel}")) + 1)]
    p.j.banco = int(AJ(f"dinero_{nivel}")) + 10
    p.j.reputacion = AJ(f"fama_{nivel}") + 1
    p.j.propiedades = [f"prop_{k}" for k in range(int(AJ(f"propiedades_{nivel}")))]


def _que_salga_en(p, lugar="mirador", desde=19, hasta=23):
    st = p.j.esquiva
    st.sitio, st.dia_sitio = f"{lugar}@{desde}-{hasta}", p.dia
    p.reloj = (desde + 1) * 60
    return p.lug(lugar)


def test_es_mujer_u_hombre_segun_lo_que_te_atrae(robot):
    p = _partida(robot, "mujeres")
    assert p.sis.esquiva.pid() == "esquiva_m" and p.sis.esquiva.perfil()["nombre"] == "Vera Lasko"
    p.cfg["atraccion"] = "hombres"                               # aún no habéis hablado: cambia con lo que te atrae
    assert p.sis.esquiva.pid() == "esquiva_h" and p.sis.esquiva.perfil()["genero"] == "h"
    assert p.sis.esquiva.quien() == "el hombre del anillo antiguo"
    p.j.esquiva.fase = 2                                         # ya habéis hablado: ya no cambia
    p.cfg["atraccion"] = "mujeres"
    assert p.sis.esquiva.pid() == "esquiva_h"


def test_sale_pocos_dias_nunca_dos_seguidos_y_solo_en_su_sitio_y_a_su_hora(robot):
    p = _partida(robot)
    st = p.j.esquiva
    salidas = []
    for dia in range(10, 210):
        p.dia = dia
        p.sis.esquiva._al_dia(dia)
        salidas.append(bool(st.sitio))
    assert 0.08 < sum(salidas) / len(salidas) < 0.32                 # difícil: uno de cada cinco días, más o menos
    assert not any(a and b for a, b in zip(salidas, salidas[1:]))    # nunca dos días seguidos
    l = _que_salga_en(p)
    assert p.sis.esquiva.aqui(l) and p.sis.esquiva.opciones_lugar(l)
    p.reloj = 12 * 60                                            # a otra hora, no
    assert not p.sis.esquiva.aqui(l) and not p.sis.esquiva.opciones_lugar(l)
    p.reloj = 20 * 60
    assert not p.sis.esquiva.aqui(p.lug("casino"))               # en otro sitio, no


def test_un_buen_gesto_acerca_y_uno_malo_aleja_y_se_deja_de_ver(robot):
    p = _partida(robot)
    st = p.j.esquiva
    l = _que_salga_en(p)
    app = robot.app
    p.sis.esquiva.encuentro(l, Menu, __import__("juego.menus", fromlist=["x"]).Opcion)
    m = app.pila[-1]
    assert isinstance(m, Menu) and st.fase == 1
    escena = next(e for e in p.datos["escenas_esquiva"] if p.sis.esquiva.huecos(e["texto"]) == m.titulo)
    mejor = max(range(len(escena["elecciones"])), key=lambda k: escena["elecciones"][k]["confianza"])
    m.opciones[mejor].accion()
    assert st.confianza == escena["elecciones"][mejor]["confianza"] > 0 and st.fase == 2 and st.hablado == p.dia
    assert not p.sis.esquiva.opciones_lugar(l)                   # una vez al día
    p.dia += 1
    l = _que_salga_en(p)
    p.sis.esquiva._elegir({"id": "x"}, {"texto": "Soltarle un piropo", "respuesta": "No.", "confianza": -10})
    assert st.fuera_hasta > p.dia and st.confianza < escena["elecciones"][mejor]["confianza"]
    p.dia += 1
    p.sis.esquiva._al_dia(p.dia)
    assert not st.sitio                                          # no se deja ver unos días


def test_para_darte_su_numero_tienes_que_ser_alguien(robot):
    p = _partida(robot)
    st = p.j.esquiva
    st.fase, st.confianza = 3, 100
    _que_salga_en(p)
    p.sis.esquiva._pedir_numero()                                # te tiene confianza, pero no eres nadie
    assert st.fase == 3 and "pregúntamelo otra vez" in robot.dicho()
    p.dia += 1
    _alguien(p, 2)
    p.sis.esquiva._pedir_numero()
    assert st.fase == 4 and p.j.stats.get("esquiva_numero") == 1
    assert any(x.get("id") == "esquiva_m" for x in p.dato_adulto("personas"))       # ya está en tu vida social
    assert p.relacion("esquiva_m")["afinidad"] == AJ.entero("afinidad_numero")


def test_pedirle_el_numero_antes_de_tiempo_la_aleja(robot):
    p = _partida(robot)
    st = p.j.esquiva
    st.fase, st.confianza = 2, 30
    _alguien(p, 3)
    p.sis.esquiva._pedir_numero()
    assert st.fase == 2 and st.confianza == 30 - AJ.entero("pedir_pronto") and st.fuera_hasta > p.dia


def test_con_ella_lo_que_acerca_acerca_menos_y_lo_que_aleja_aleja_mas(robot):
    p = _partida(robot)
    p.j.esquiva.fase = 4
    p.relacion("esquiva_m")["afinidad"] = 50
    p.relacion("lucia")["afinidad"] = 50
    p.sumar_afinidad("esquiva_m", 10)
    p.sumar_afinidad("lucia", 10)
    assert p.relacion("esquiva_m")["afinidad"] == 55 and p.relacion("lucia")["afinidad"] == 60
    p.sumar_afinidad("esquiva_m", -10)
    assert p.relacion("esquiva_m")["afinidad"] == 40


def test_pareja_noche_y_promesa_tienen_su_propio_liston(robot):
    p = _partida(robot)
    es = p.sis.esquiva
    p.j.esquiva.fase = 4
    r = p.relacion("esquiva_m")
    r["afinidad"] = 100
    assert "Todavía no" in es.veto("esquiva_m", "pareja")         # sin pruebas cumplidas
    p.j.esquiva.pruebas = 5
    assert es.veto("esquiva_m", "pareja") == es.frase("frases_nivel_3").replace("{n}", es.su_nombre()) or "atar" in es.veto("esquiva_m", "pareja")
    _alguien(p, 3)
    assert es.veto("esquiva_m", "pareja") == ""
    p.j.pareja = "lucia"
    assert "no comparto" in es.veto("esquiva_m", "pareja")
    p.j.pareja = "esquiva_m"
    r["estado"], r["pareja_dia"] = "pareja", p.dia
    assert "Despacio" in es.veto("esquiva_m", "noche")
    p.dia += int(AJ("noche_dificil"))
    assert es.veto("esquiva_m", "noche") == ""
    assert es.veto("esquiva_m", "promesa")
    p.dia += int(AJ("promesa_dificil"))
    assert es.veto("esquiva_m", "promesa") == ""
    assert es.veto("lucia", "pareja") == "" and es.afinidad("lucia", 10) == 10     # con los demás, nada cambia


def test_te_cita_a_una_hora_y_llegar_a_tiempo_cuenta(robot):
    p = _partida(robot)
    st = p.j.esquiva
    st.fase = 4
    p.relacion("esquiva_m")["contacto"] = p.sis.esquiva.perfil()
    AJ.n["prueba_pct"] = 100
    try:
        p.sis.esquiva._al_dia(p.dia)
    finally:
        AJ.n["prueba_pct"] = AJ._n["prueba_pct"]
    pr = dict(st.prueba)
    assert pr and pr["dia"] == p.dia + 1 and "Ni antes ni después" in robot.dicho()
    p.dia += 1
    l = p.lug(pr["lugar"])
    p.reloj = pr["hora"] * 60 - 120                              # dos horas antes: aún no
    assert not p.sis.esquiva.opciones_lugar(l)
    p.reloj = pr["hora"] * 60 + 10
    antes = p.relacion("esquiva_m")["afinidad"]
    p.sis.esquiva.opciones_lugar(l)[0].accion()
    assert st.pruebas == 1 and not st.prueba and p.relacion("esquiva_m")["afinidad"] > antes
    st.prueba = {"lugar": "mirador", "dia": p.dia, "hora": 20}
    antes = p.relacion("esquiva_m")["afinidad"]
    p.sis.esquiva._al_dia(p.dia + 1)                             # no fuiste
    assert st.fallos == 1 and p.relacion("esquiva_m")["afinidad"] < antes and "Te esperé" in robot.dicho()


def test_si_rompeis_se_va_para_siempre_y_casarse_da_el_logro(robot):
    p = _partida(robot)
    st = p.j.esquiva
    st.fase = 4
    r = p.relacion("esquiva_m")
    r["contacto"] = p.sis.esquiva.perfil()
    r["compromiso"] = "casados"
    p.sis.esquiva._al_dia(p.dia)
    assert p.j.stats.get("esquiva_boda") == 1
    p.marcar_ruptura(r)
    p.sis.esquiva._al_dia(p.dia + 1)
    assert st.perdida and "se ha ido de la ciudad" in robot.dicho()
    assert not any(x.get("id") == "esquiva_m" for x in p.dato_adulto("personas"))
    _que_salga_en(p)
    assert not p.sis.esquiva.opciones_lugar(p.lug("mirador"))


def test_con_la_opcion_en_no_o_sin_vida_sentimental_no_existe(robot):
    p = _partida(robot)
    l = _que_salga_en(p)
    p.cfg["persona_esquiva"] = "no"
    assert not p.sis.esquiva.opciones_lugar(l) and not esquiva.activo(p)
    p.cfg["persona_esquiva"] = "dificil"
    p.cfg["adultos"] = p.cfg["pareja_familiar"] = False
    assert not esquiva.activo(p)


def test_los_datos_estan_completos():
    d = json.load(open(os.path.join(RAIZ, "data", "datos", "vida_cotidiana.json"), encoding="utf-8"))
    assert {x["id"] for x in d["perfiles_esquiva"]} == {"esquiva_m", "esquiva_h"}
    assert all(x["edad"] >= 18 for x in d["perfiles_esquiva"])
    escenas = d["escenas_esquiva"]
    assert len(escenas) >= 12 and len({e["id"] for e in escenas}) == len(escenas)
    for fase in range(1, 4):                                     # en cada fase hay escenas
        assert any(e["fase_min"] <= fase <= e["fase_max"] for e in escenas), fase
    for e in escenas:                                            # en cada una, algo que acerca y algo que aleja
        assert any(x["confianza"] > 0 for x in e["elecciones"]) and any(x["confianza"] < 0 for x in e["elecciones"]) or e["id"] in ("lluvia_toldo",)
    rel = {x["id"] for x in json.load(open(os.path.join(RAIZ, "data", "datos", "relatos_privados.json"), encoding="utf-8"))["relatos_privados"]}
    assert {"esquiva_m", "esquiva_h"} <= rel


def test_lo_que_dice_va_con_su_voz_y_lo_demas_con_el_lector(robot, monkeypatch):
    from juego.menus import Dialogo
    assert esquiva.trozos("Se ríe. «Gracias por no fingir.» Se va.") == [(False, "Se ríe."), (True, "Gracias por no fingir."), (False, "Se va.")]
    assert esquiva.trozos('He laughs. "Thanks for not pretending."')[1] == (True, "Thanks for not pretending.")
    p = _partida(robot)
    pedidas = []
    monkeypatch.setattr(esquiva.voces, "buscar", lambda m, paso, q, forma="": pedidas.append((m, paso, q, forma)) or None)
    p.sis.esquiva.contar([("Te mira. «A la hora.» Se queda.", "esq_prueba_ok", 1)])
    assert pedidas == [("esq_prueba_ok", 0, 0, "@m")] and robot.app.pila[-1] is p and "A la hora" in robot.dicho()   # sin grabación: el lector
    monkeypatch.setattr(esquiva.voces, "buscar", lambda m, paso, q, forma="": "x:/voz.ogg")
    p.cfg["voces_grabadas"] = True
    p.sis.esquiva.contar([("Te mira. «A la hora.» Se queda.", "esq_prueba_ok", 1)])
    d = robot.app.pila[-1]
    assert isinstance(d, Dialogo) and [q for q, _t in d.lineas] == ["Narrador", "La mujer del anillo antiguo", "Narrador"] and d.voces[1] == "x:/voz.ogg"


def test_sus_voces_de_serie_estan_donde_las_busca_el_juego():
    """Cada cita de cada reacción y de sus frases tiene su grabación, en español y en inglés, para Vera y para Adrián."""
    from juego import voces
    voces.refrescar()
    d = json.load(open(os.path.join(RAIZ, "data", "datos", "vida_cotidiana.json"), encoding="utf-8"))
    carpeta = os.path.join(RAIZ, "data", "voces", "persona_esquiva_es")
    archivos = {os.path.splitext(f)[0].lower() for f in os.listdir(carpeta)}
    for e in d["escenas_esquiva"]:
        for k, el in enumerate(e["elecciones"]):
            citas = [t for suyo, t in esquiva.trozos(el["respuesta"]) if suyo]
            for q in range(len(citas)):
                for g in ("m", "h"):
                    assert (voces.nombre(esquiva.clave_voz(e["id"]), k, q) + "@" + g).lower() in archivos, (e["id"], k, q, g)
    assert len(os.listdir(os.path.join(RAIZ, "data", "voces", "persona_esquiva_en"))) == len(archivos)
