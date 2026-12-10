"""1.8.5, del estudio de otros juegos accesibles: talentos y ritmo de experiencia (habilidades_mas.py), el perro que espera
y vigila el coche, su salud y el gato (mascotas_mas.py), armas que se ensucian, el motor y las averías de tus locales
(desgaste.py), el mercado que nota lo que vendes (mercado_vivo.py) y tus negocios con plantilla, especialidad y barrio
(negocios_vida.py)."""
from juego import desgaste, mercado_vivo, negocios_vida


def test_al_nivel_5_se_elige_un_talento_y_hace_lo_suyo(robot):
    p = robot.nueva_partida()
    p.j.hab["pesca"] = 60 * 25 + 1                                  # nivel 5
    assert p.sis.habilidades.pendientes("pesca") == 1
    from juego.habilidades_mas import talentos
    p.sis.habilidades.elegir(next(x for x in talentos("pesca") if x["id"] == "buen_ojo"))
    assert p.sis.habilidades.extra("valor_pez") > 0 and not p.sis.habilidades.pendientes("pesca")
    assert p.sis.habilidades.nombre_nivel(5) == "oficial"
    p.cfg["ritmo_experiencia"] = "rapido"
    antes = p.j.hab.get("conduccion", 0.0)
    p.ganar_xp("conduccion", 10)
    assert p.j.hab["conduccion"] - antes > 10


def test_el_perro_espera_vigila_y_enferma(robot):
    p = robot.nueva_partida()
    st = p.j.mascotas_mas
    st.espera, st.vigila = [10.0, 10.0], True

    class V:
        x, y = 12.0, 10.0
    assert p.sis.mascotas.vigila(V())
    st.enfermo = True
    p.j.perro = "Rufo"
    p.perro_busca()
    assert "enfermo" in robot.dicho()


def test_las_armas_se_ensucian_avisan_al_acabar_y_se_limpian(robot):
    p = robot.nueva_partida()
    p.j.armas["pistola"] = {"cargador": 12, "reserva": 0}
    p.cfg["desgaste_armas"] = "realista"
    resta = 0
    for _ in range(400):
        resta = p.sis.desgaste.disparo("pistola")
    assert resta < 0 and p.sis.desgaste.estado_arma("pistola") == 0
    p.sis.desgaste.aviso_pendiente()
    assert "limpieza" in robot.dicho()
    assert "Como nuevas" in p.sis.desgaste.limpiar()
    assert p.sis.desgaste.estado_arma("pistola") == 100


def test_vender_mucho_de_lo_mismo_baja_el_precio_y_se_olvida(robot):
    p = robot.nueva_partida()
    assert p.sis.mercado.factor("robado") == 1.0
    p.sis.mercado.vendido("robado", 5)
    bajo = p.sis.mercado.factor("robado")
    assert bajo < 1.0
    for d in range(10):
        p.sis.mercado._al_dia(p.dia + d)
    assert p.sis.mercado.factor("robado") > bajo


def test_negocios_con_plantilla_especialidad_y_barrio(robot):
    p = robot.nueva_partida()
    l = next(x for x in p.lugares.values() if x.tipo == "negocio")
    p.j.propiedades.append(l.id)
    p.hon_emp(l).update(emp=2, nivel=3)
    assert len(p.sis.negocios.plantilla(l)) == 2
    p.j.negocios_vida.especialidad[l.id] = "noche"
    assert p.sis.negocios.factor(l) > 1.0 or p.sis.negocios.nivel_barrio(p.sis.apagones._barrio_de(l))[1] < 1.0
    assert p.sis.negocios.como_te_ven()[0].startswith("Prestigio")
    assert p.sis.negocios.opciones_lugar(l)


def test_una_averia_en_un_negocio_baja_lo_que_da(robot):
    p = robot.nueva_partida()
    l = next(x for x in p.lugares.values() if x.tipo == "negocio")
    p.j.propiedades.append(l.id)
    p.j.desgaste.locales[l.id] = "una gotera"
    assert p.sis.desgaste.factor_negocio(l) == desgaste.AJ("averia_local_ingreso") / 100
    assert p.sis.desgaste.opciones_lugar(l)
