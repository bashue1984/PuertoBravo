"""1.8.4, foro: el café, el té, las bebidas energéticas y las pastillas de cafeína contra el sueño. Quitan un poco de sueño
y retrasan que vuelva, sin sustituir a dormir; tomar mucho pone nervioso (pulso), hace dormir peor y, si te pasas, el
corazón; con el abuso, tolerancia. Se toman en la barra y desde lo que llevas encima. Con su opción."""
import pytest

from juego import cafeina as CF, config, opciones_dep as dep


@pytest.fixture
def ajustes():
    antes = dict(CF.AJ.n)
    yield CF.AJ.n
    CF.AJ.n.clear()
    CF.AJ.n.update(antes)


def _partida(robot, grado="normal"):
    p = robot.nueva_partida()
    for k, v in dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada", vida_realista=True, cafeina=grado).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.personas = []
    p.t_poblar = 1e9
    return p


CAFE = {"nombre": "Café solo", "tipo": "bebida", "cafeina": 1}


def test_un_cafe_quita_algo_de_sueno_y_retrasa_que_vuelva(robot):
    p = _partida(robot)
    p.j.sueno = 70.0
    t = CF.tomar(p, CAFE)
    assert t and p.j.sueno == pytest.approx(60.0)
    assert CF.factor_sueno(p) < 1.0
    antes = p.j.sueno
    p.pasar_necesidades(60)
    con = p.j.sueno - antes
    p.j.cafeina["freno"] = 0
    antes = p.j.sueno
    p.pasar_necesidades(60)
    assert con < p.j.sueno - antes                              # con el café, el sueño sube más despacio


def test_no_sustituye_a_dormir(robot):
    p = _partida(robot)
    p.j.sueno = 20.0
    CF.tomar(p, CAFE)
    assert p.j.sueno == 20.0
    p.j.sueno = 30.0
    for _ in range(5):
        CF.tomar(p, {"cafeina": 2})
    assert p.j.sueno >= CF.AJ("suelo")


def test_apagado_y_sin_vida_realista_no_hace_nada(robot):
    p = _partida(robot, "apagado")
    p.j.sueno = 70.0
    assert CF.tomar(p, CAFE) == "" and p.j.sueno == 70.0
    p.cfg["cafeina"] = "normal"
    p.cfg["vida_realista"] = False
    assert CF.tomar(p, CAFE) == ""


def test_suave_y_fuerte(robot):
    p = _partida(robot, "suave")
    p.j.sueno = 70.0
    CF.tomar(p, CAFE)
    suave = 70.0 - p.j.sueno
    p.j.cafeina.clear()
    p.cfg["cafeina"] = "fuerte"
    p.j.sueno = 70.0
    CF.tomar(p, CAFE)
    assert 70.0 - p.j.sueno > suave * 2


def test_mucho_cafe_nervios_temblor_y_corazon(robot):
    p = _partida(robot)
    p.j.sueno = 90.0
    salud = p.j.salud
    for _ in range(3):
        t = CF.tomar(p, CAFE)
    assert "tiembl" in t.lower() or "nervios" in t.lower()
    assert CF.temblor(p) < 0 and p.mod_punteria_necesidades() < 0
    for _ in range(3):
        t = CF.tomar(p, CAFE)
    assert p.j.salud < salud
    assert "vida realista" not in t
    assert "pasad" in p.necesidades_txt()


def test_con_cafeina_en_el_cuerpo_se_duerme_peor_y_se_va_con_las_horas(robot):
    p = _partida(robot)
    p.j.sueno = 90.0
    p.pasar_necesidades(420, durmiendo=True)
    bien = 90.0 - p.j.sueno
    p.j.sueno = 90.0
    CF.tomar(p, {"cafeina": 3})
    s = p.j.sueno
    p.pasar_necesidades(420, durmiendo=True)
    assert s - p.j.sueno < bien
    p.pasar_necesidades(24 * 60)
    assert p.j.cafeina["cuerpo"] < 0.2


def test_tolerancia(robot):
    p = _partida(robot)
    for _ in range(10):
        p.j.sueno = 80.0
        CF.tomar(p, CAFE)
        p.j.cafeina["cuerpo"] = 0.0
    p.j.sueno = 80.0
    CF.tomar(p, CAFE)
    assert 80.0 - p.j.sueno < 10.0 * 0.6
    for _ in range(10):
        CF.dia(p)
    assert p.j.cafeina["tolerancia"] == 0


def test_en_la_barra_y_desde_lo_que_llevas(robot):
    from juego import menus_juego
    p = _partida(robot)
    p.j.dinero = 100
    p.j.sueno = 70.0
    p.j.sed = 0.0
    p.j.salud = p.j.salud_max
    cafe = next(x for c in p.datos["cartas"] if c["id"] == "cafeteria" for x in c["platos"] if x["id"] == "cafe_solo")
    assert cafe["cafeina"] > 0
    menus_juego._comprar_comida(p, cafe)()                       # sin sed y con la salud entera: un café se toma igual
    assert p.j.sueno < 70.0 and p.j.dinero < 100
    prod = p.producto("pastillas_cafeina")
    assert prod is not None
    lote = {"id": "pastillas_cafeina", "n": 2}
    p.j.encima.append(lote)
    p.j.sueno = 70.0
    t = p.comer_lote(p.j.encima, lote)
    assert t and "Te tomas" in t and p.j.sueno < 70.0
    from juego import compra
    assert compra.verbo_txt(prod) == "tomar" and "despeja" in compra.efecto_txt(prod)
    for pid in ("bebida_energetica", "te_frio", "cafe_lata"):
        assert p.producto(pid).get("cafeina")


def test_opcion_y_datos():
    from juego import mundo as M
    M.cargar_datos()
    assert config.POR_DEFECTO["cafeina"] == "normal"
    assert config.OPCIONES["cafeina"] == ["normal", "suave", "fuerte", "apagado"]
    assert "cafeina" in dep.FOTO
    assert CF.AJ("quita_sueno") == 10 and CF.AJ.lista("frases_corazon")
    from editor import esquema
    assert "ajuste_cafeina" in esquema.ESQUEMAS
    assert any(x["k"] == "cafeina" for x in esquema.ESQUEMAS["producto"]["campos"])
    assert any(x["k"] == "cafeina" for x in esquema.ESQUEMAS["plato_carta"]["campos"])
