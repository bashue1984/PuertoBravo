"""Los materiales de obra van en su vehículo, no en la partida: en otro coche no los llevas, se guardan con él, pesan, los
cuentan las básculas, y se descargan, se devuelven o se dejan."""
from juego import carretera as K, constructor as C, constructor_carga as CC, menus_constructor as MC
from juego.entidades import Vehiculo
from pruebas.ayudas import elegir, partida, texto


class Siempre:
    def random(self):
        return 0.0

    def choice(self, x):
        return x[0]


def _con(robot, modelo="furgoneta", carga=None, **opciones):
    p = partida(robot, dinero=5000, sin_policia=False, **opciones)
    x, y = p.pos()
    v = Vehiculo(p.modelos[modelo], x + 3, y)
    p.vehiculos.append(v)
    p.hacer_mio(v, callar=True)
    p._subir(v, False, callar=True)
    for m, n in (carga or {}).items():
        CC.poner(v, m, n)
    return p, v


def _otro(p, modelo="sedan"):
    """Te bajas y te subes a otro."""
    p.salir_vehiculo(forzado=True)
    w = Vehiculo(p.modelos[modelo], p.j.x + 2, p.j.y)
    p.vehiculos.append(w)
    p._subir(w, False, callar=True)
    return w


def test_en_otro_coche_no_llevas_los_ladrillos(robot):
    p, v = _con(robot, carga={"ladrillos": 10, "madera": 4})
    assert C.carga_total(p) == 14 and "con materiales de obra" in p.sis.vehiculos_mas.estado_txt(v)
    w = _otro(p)
    assert C.carga_total(p) == 0 and C.carga_txt(p) == "nada" and "materiales" not in p.sis.vehiculos_mas.estado_txt(w)
    assert CC.unidades(v) == 14                                    # sigue en la furgoneta
    assert any("lleva" in t and "ladrillos" in t for t in [f"{n} lleva {c}, {d}" for n, c, d in MC.cargados(p)])


def test_se_guarda_con_el_vehiculo_y_una_ficha_rota_no_rompe_nada(robot):
    p, v = _con(robot, carga={"ladrillos": 10})
    v.carga_robada = 3
    d = p.averias_a_dict(v, {})
    assert d["materiales"] == {"ladrillos": 10} and d["materiales_robados"] == 3
    w = Vehiculo(p.modelos["furgoneta"], 0, 0)
    p.averias_de_dict(w, d)
    assert CC.lleva(w) == {"ladrillos": 10} and w.carga_robada == 3
    for malo in ({"materiales": "x"}, {"materiales": {"ladrillos": "muchos", "arena": -4}}, {"materiales_robados": 9}, {}):
        p.averias_de_dict(w, malo)
        assert CC.lleva(w) == {} and w.carga_robada == 0
    guardada = p.a_dict()
    assert guardada["veh"]["materiales"] == {"ladrillos": 10}


def test_la_carga_de_una_partida_antigua_pasa_al_vehiculo_de_carga(robot):
    p, v = _con(robot, "sedan")
    st = C.estado(p)
    st["carga"], st["robado_carga"] = {"madera": 5, "ladrillos": "roto"}, 2
    assert C.carga_total(p) == 0 and st["carga"]                   # un sedán no es de carga: espera al suyo
    f = _otro(p, "furgoneta")
    assert C.carga_total(p) == 5 and CC.lleva(f) == {"madera": 5} and f.carga_robada == 2
    assert st["carga"] == {} and st["robado_carga"] == 0


def test_la_carga_pesa_al_acelerar_y_en_la_bascula(robot):
    p, v = _con(robot, peso_carga=True)
    vacio = p.sis.vehiculos_mas.factor_carga()
    car = p.sis.carretera
    assert "solo se pesan" in car.pesar() and not car.cargado(v)
    CC.poner(v, "ladrillos", 20)                                   # 1800 kilos de 2000
    assert p.sis.vehiculos_mas.factor_carga() < vacio - 0.1 and car.cargado(v)
    dicho = car.pesar()
    assert "4400 kilos, 1800 de ellos de carga, con un máximo de 4600" in dicho and "Todo en regla" in dicho
    CC.poner(v, "ladrillos", 10)
    dinero = p.j.dinero
    assert car.pesar() == "" and "sobrepeso" in robot.dicho() and p.j.dinero < dinero
    dinero = p.j.dinero
    car.bascula_saltada()
    assert "cargado de material" in robot.dicho() and car.control_al_llegar(azar=Siempre())
    assert p.j.dinero < dinero and v.basculas_saltadas == 0 and not car.control_al_llegar(azar=Siempre())


def test_avisa_del_sobrepeso_al_cargar(robot):
    p, v = _con(robot)
    assert C.comprar_material(p, None, {"ladrillos": 30}, "cargar")
    assert "700 kilos de más" in robot.dicho()


def test_se_devuelve_en_el_almacen_pero_lo_robado_no(robot):
    p, v = _con(robot, carga={"madera": 10})
    v.carga_robada = 1
    dinero = p.j.dinero
    assert not CC.devolver_material(p) and "Sin factura" in robot.dicho() and C.carga_total(p) == 10
    v.carga_robada = 0
    assert CC.devolver_material(p) and C.carga_total(p) == 0
    assert 0 < p.j.dinero - dinero < C.coste_materiales(p, {"madera": 10})


def test_se_dejan_desde_tu_vehiculo_ahora_y_antes_pregunta(robot):
    p, v = _con(robot, carga={"madera": 10})
    p.sis.vehiculos_mas.menu()
    elegir(robot, "Dejar los materiales")
    elegir(robot, "No, seguir")
    assert C.carga_total(p) == 10
    elegir(robot, "Dejar los materiales")
    elegir(robot, "Sí, dejarlos")
    assert C.carga_total(p) == 0 and "Dejas en la calle" in robot.dicho()
    assert not any("Dejar los materiales" in texto(o) for o in robot.app.pila[-1].opciones)


def test_si_explota_la_carga_no_vuelve_con_el_seguro(robot):
    d = {"materiales": {"madera": 1}, "materiales_robados": 1, "salud": 3}
    CC.vaciar_ficha(d)
    assert d == {"salud": 3}


def test_todos_los_materiales_de_serie_dicen_lo_que_pesan(robot):
    partida(robot)
    assert all(float(m["kg"]) > 0 for m in C.MATERIALES) and K.AJT("bascula_kg_min") == 500
