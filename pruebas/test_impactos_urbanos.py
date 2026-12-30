"""Efectos reales del deterioro en los servicios, la actividad económica y la calle."""
from juego import conservacion_urbana as CU, encuentros, locales, menus_lugar, necesidades_npc
from juego import redes_urbanas as R, combate_interiores, impactos_urbanos as IU
from juego import almacen_industrial as A, industrias as I, produccion_alimentos as PA
from pruebas.test_produccion_alimentos import _ir, _abastecer
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_186_clientela import _tienda
from pruebas.test_conduccion_cardinal import _escenario


def test_averia_estructural_y_mantenimiento(robot):
    p = _partida(robot)
    p.teletransportar(*R.punto(p, "nudo"))
    assert CU.desgaste(p, "nudo", 100, "persona") == 100
    assert not R.red_publica(p, "luz")
    assert not R.movil(p)
    _poner(p, "electricidad_infinita")
    assert R.suministro(p, "luz")
    assert not R.red_publica(p, "luz")
    saldo = p.j.dinero
    R.mantener(p, "nudo")
    R.mantener(p, "nudo")
    assert p.j.dinero == saldo + 3 * R.regla(p, "paga", 35)
    assert CU.salud(p, "nudo") == 100
    assert R.red_publica(p, "luz") and R.movil(p)


def test_centralita_repetidor_satelite_y_respaldo(robot):
    p = _partida(robot)
    movil = p.sis.movil
    assert movil.cobertura() and R.red_publica(p, "internet")
    CU.desgaste(p, "repetidor", 100, "persona")
    assert not movil.cobertura()
    assert R.red_publica(p, "telefono")
    CU.desgaste(p, "cobre", 100, "persona")
    assert not R.red_publica(p, "telefono") and R.red_publica(p, "internet")
    CU.desgaste(p, "fibra", 100, "persona")
    assert not R.red_publica(p, "internet")
    CU.reparar(p, "repetidor")
    CU.reparar(p, "cobre")
    assert movil.cobertura() and R.red_publica(p, "internet")
    CU.desgaste(p, "centralita", 100, "persona")
    assert not R.red_publica(p, "telefono") and not movil.cobertura()
    R.red(p)["equipo"] = ["satelite"]
    assert not R.red_publica(p, "internet")
    assert R.suministro(p, "internet") and movil.cobertura()
    CU.desgaste(p, "linea", 100, "vehiculo")
    assert not movil.cobertura()
    R.red(p)["equipo"].append("panel")
    assert movil.cobertura()


def test_deterioro_cierra_negocio_incluso_con_horarios_apagados(robot):
    p, l, e = _tienda(robot, horarios="nada")
    p.teletransportar(l.x, l.y)
    inicial = locales.ingreso(p, l, e)
    assert inicial > 0 and encuentros.local_abierto(p, l)[0]
    CU.desgaste(p, l.id, 100, "persona")
    assert not encuentros.local_abierto(p, l)[0]
    assert not necesidades_npc._abierto(p, l)
    assert not p.sis.clientela.abierto(l, 12)
    assert locales.ingreso(p, l, e) == 0
    pila = list(p.app.pila)
    menus_lugar.lugar(p, l)
    assert p.app.pila == pila
    CU.reparar(p, l.id)
    assert encuentros.local_abierto(p, l)[0]
    assert locales.ingreso(p, l, e) == inicial


def test_rotura_local_de_calzada_y_malla_general(robot):
    p, v = _escenario(robot)
    calle = CU.via(p, v.x, v.y)
    normal = p.velocidad_maxima(v)
    CU.desgaste(p, calle, 100, "vehiculo")
    assert 0 < p.velocidad_maxima(v) < normal
    CU.reparar(p, calle)
    assert p.velocidad_maxima(v) == normal
    CU.desgaste(p, "calzada", 100, "vehiculo")
    assert 0 < p.velocidad_maxima(v) < normal
    p.cfg["conservacion_urbana"] = False
    assert p.velocidad_maxima(v) == normal


def test_explosion_callejera_del_jugador_y_de_terceros(robot):
    p = _partida(robot, sin_policia=True)
    x, y = R.punto(p, "linea")
    e = dict(x=x, y=y, arma="granada", radio=6, dano=35)
    p._estallar(dict(e, jugador=False))
    salud = CU.salud(p, "linea")
    assert 0 < salud < 100 and not p.j.estrellas
    p._estallar(dict(e, jugador=True))
    assert CU.salud(p, "linea") < salud
    p.cfg["danos_urbanos"] = False
    actual = CU.salud(p, "linea")
    p._estallar(dict(e, jugador=True))
    assert CU.salud(p, "linea") == actual


def test_choque_de_trafico_real_solo_una_vez_por_colision(robot):
    p, v = _escenario(robot, sin_policia=True)
    v.x, v.y = R.punto(p, "cobre")
    v.rumbo, v.vel, v.t_choque = 0., 12., 0.
    p.crear_vehiculo("sedan", v.x, v.y + 2, 0, "aparcado")
    p._choques_jugador(v)
    p._choques_jugador(v)
    assert CU.salud(p, "cobre") == 100 - CU.regla(p, "dano_choque", 15)
    assert CU.datos(p)["causas"]["cobre"] == "vehiculo"


def test_vivienda_no_cobra_sin_servicio_y_sigue_disponible_el_auxilio(robot):
    p = _partida(robot, horarios="nada")
    casa = next(l for l in p.mundo.lugares.values() if l.tipo == "casa" and p.lugar_abierto(l))
    if casa.id not in p.j.propiedades:
        p.j.propiedades.append(casa.id)
    p.j.alquiladas[casa.id] = {"inquilino": "Inquilino", "renta": 100, "cobrado": 0}
    CU.desgaste(p, casa.id, 100, "vehiculo")
    assert not encuentros.local_abierto(p, casa)[0]
    p.dia_alquiler()
    assert p.j.alquiladas[casa.id]["cobrado"] == 0
    hospital = next(l for l in p.mundo.lugares.values() if l.tipo == "hospital")
    CU.desgaste(p, hospital.id, 100, "vehiculo")
    assert encuentros.local_abierto(p, hospital)[0]
    CU.reparar(p, casa.id)
    assert encuentros.local_abierto(p, casa)[0]


def test_reserva_renovable_con_poca_luz_y_sin_viento(robot, monkeypatch):
    p = _partida(robot)
    p.dia = 3
    p.reloj = 0
    for clave in R.CENTRALES:
        if clave not in ("solar", "eolica"):
            CU.desgaste(p, clave, 100, "persona")
    assert R.potencia(p) == 0
    monkeypatch.setattr(CU, "renovable", lambda partida: partida is p)
    assert R.potencia(p) >= R.regla(p, "demanda", 45) and R.red_publica(p, "luz")
    CU.desgaste(p, "linea", 100, "vehiculo")
    assert not R.red_publica(p, "luz")


def test_averia_industrial_no_consume_salario_materiales_ni_mercancia(robot):
    p = _partida(robot)
    p.j.dinero = 50000
    d = I.catalogo(p)["peonza"]
    k = d["planta"]
    p.teletransportar(*R.punto(p, k))
    I.comprar_planta(p, d)
    A.existencias(p).update(madera=2, peonza=5)
    I.contratar(p, d, True)
    saldo, stock = p.j.dinero, dict(A.existencias(p))
    CU.desgaste(p, k, 100, "persona")
    I.jornada(p)
    assert I.fabricas(p)[k]["tandas"] == 0
    I.producir(p, d)
    I.distribuir(p, d)
    I.adquirir(p, d, propio=True)
    assert p.j.dinero == saldo and A.existencias(p) == stock
    CU.reparar(p, k)
    CU.desgaste(p, "bazar", 100, "persona")
    I.jornada(p)
    I.distribuir(p, d)
    I.adquirir(p, d)
    assert p.j.dinero == saldo and A.existencias(p) == stock
    CU.reparar(p, "bazar")
    I.jornada(p)
    assert I.fabricas(p)[k]["tandas"] == 1


def test_planta_alimentos_preserva_lotes_sin_vender_ni_cobrar(robot):
    p = _partida(robot)
    p.j.dinero = 50000
    d = _ir(p, "f_chocolate")
    PA.comprar(p, d)
    _abastecer(p, d)
    PA.producir(p, d)
    f = PA._propias(p)[d["id"]]
    lote = f["lotes"][0]
    f["empleo"] = "proveedor"
    _abastecer(p, d)
    saldo, ingredientes = p.j.dinero, p._total(p.encima())
    CU.desgaste(p, d["id"], 100, "persona")
    PA.jornada(p)
    PA.retirar(p, d, lote, True)
    PA.producir(p, d)
    assert f["lotes"] == [lote] and f["tandas"] == 1
    assert p.j.dinero == saldo and p._total(p.encima()) == ingredientes
    CU.reparar(p, d["id"])
    PA.retirar(p, d, lote, True)
    assert not f["lotes"] and p.j.dinero > saldo


def test_explosion_en_el_recinto_dana_solo_su_edificio(robot):
    p = _partida(robot)
    l = p.lug("tienda_paco")
    anterior = p.mundo
    p.mundo = combate_interiores.Recinto(anterior, l)
    try:
        IU.explosion(p, 50, 44)
    finally:
        p.mundo = anterior
    assert CU.datos(p)["estado"] == {l.id: 100 - CU.regla(p, "dano_explosion", 35)}
