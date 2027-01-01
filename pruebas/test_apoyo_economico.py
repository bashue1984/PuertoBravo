"""Dinero de personas reales, sin confundir el efectivo con un regalo ni duplicar una cartera."""
import pytest

from juego import afecto_cotidiano as AC, apoyo_economico as AE, credito_estudios
from juego import ciclo_vida as C, karma_vidas, necesidades_npc as N, nucleo_estado as NE
from pruebas.test_infancia_compras import familia, abrir, producto
from pruebas.test_necesidades_npc import _base, _restaurante
from pruebas.test_nucleo_leal import partida, miembro, persona


def test_gasto_propio_luego_solo_la_diferencia_y_sin_ingreso_ficticio(robot):
    p = partida(robot)
    q = miembro(p)
    otro = persona(p, nombre=q.nombre)
    p.j.dinero, p.j.banco = 15, 0
    antes = p.j.stats["dinero_ganado"]
    assert p.pagar(9) and p.j.dinero == 6 and q.dinero == 73
    assert p.pagar(12) and p.j.dinero == 0 and q.dinero == q.tr_bolsillo["dinero"] == 67
    assert otro.dinero == 73 and p.j.stats["dinero_ganado"] == antes
    assert q.ciclo_vida["moralidad"] == 1 and karma_vidas.balance(p, q) > 0
    assert not p.pagar(68) and q.dinero == 67 and p.j.dinero == 0


def test_peticion_explicita_no_repite_ni_reparte_a_otro(robot):
    p = partida(robot)
    q = miembro(p)
    m = NE.ficha(p, q)
    p.j.dinero, p.j.banco = 10, 0
    assert AE.disponible(p, m) == 73
    assert q.nombre in AE.ayuda_jugador(p, m, 24)
    assert p.j.dinero == 24 and q.dinero == q.tr_bolsillo["dinero"] == 59
    for precio in (24, 100, -1, True, 10.3, None):
        assert AE.ayuda_jugador(p, m, precio)
    assert p.j.dinero == 24 and q.dinero == 59
    for ayuda in (dict(m), {}, None):
        assert AE.disponible(p, ayuda) == 0
        assert AE.ayuda_jugador(p, ayuda, 30)
    assert p.j.dinero == 24 and q.dinero == 59
    p.sis.nucleo.estado()["compartir_fondos"] = False
    assert AE.ayuda_jugador(p, m, 30) and not p.pagar(30)
    assert p.j.dinero == 24 and q.dinero == 59


@pytest.mark.parametrize("motivo", ["banco", "cuerpo", "red", "muerto", "sin_bolsillo"])
def test_no_recurre_a_otros_ni_inventa_efectivo(robot, motivo):
    p = partida(robot)
    q = miembro(p)
    m = NE.ficha(p, q)
    p.j.dinero, p.j.banco = 2, 0
    if motivo == "banco":
        p.j.banco = 12
    elif motivo == "cuerpo":
        q.necesidades_id = "otro"
    elif motivo == "red":
        p.en_servidor = True
    elif motivo == "muerto":
        q.muerto = True
    else:
        del q.dinero, q.tr_bolsillo
    AE.ayuda_jugador(p, m, 5)
    assert not p.pagar(5)
    assert p.j.dinero == 2 and getattr(q, "dinero", None) == (None if motivo == "sin_bolsillo" else 73)
    assert not m["vida"].get("moralidad")


def test_miembro_compra_comida_y_solo_usa_lo_que_falta(robot):
    p = _base(robot)
    l = _restaurante(p)
    q = miembro(p)
    q.hambre = 90
    q.x, q.y = l.x, l.y
    q.dinero = q.tr_bolsillo["dinero"] = 1
    p.j.dinero = 100
    assert N._planear(p, q, destino=l.id)
    assert p.j.dinero == 100 and q.dinero == 1
    assert N.persona(p, q, .05)
    a = q.necesidades_npc
    assert a["fase"] == "cuidado" and a["pagado"] > 1
    assert q.tr_bolsillo["dinero"] == q.dinero == 0
    assert p.j.dinero == 101 - a["pagado"] and karma_vidas.balance(p) > 0
    antes = p.j.dinero
    assert N.persona(p, q, .05) and p.j.dinero == antes


def test_educacion_sin_fiado_y_un_solo_cobro_por_cuerpo(familia):
    p = familia
    p.j.dinero, p.j.banco = 3, 0
    f = AC.familia_infancia(p)[0]
    f["confianza"] = 100
    assert p.sis.nucleo.agregar_familiar(f["id"])
    b = f["fisico"]
    antes, afecto = b["dinero"], f.get("afecto", 0)
    assert credito_estudios.financiar(p.sis.infancia, 10)
    assert p.j.dinero == 0 and b["dinero"] == b["tr_bolsillo"]["dinero"] == antes - 7
    assert not credito_estudios.saldo(p) and f["afecto"] == afecto + 1
    assert f["cuerpo"]["moralidad"] == 1 and karma_vidas.balance(p, f) > 0


def test_tienda_infantil_verifica_el_pedido_antes_de_cobrar(familia):
    p = familia
    p.j.dinero, p.j.banco = 0, 0
    f = AC.familia_infancia(p)[0]
    b = f["fisico"]
    antes = b["dinero"]
    menu = abrir(p)
    opcion = producto(p, menu, "pan")
    opcion.varios(100000)
    assert b["dinero"] == antes and not f.get("confianza")
    opcion.varios(1)
    assert 0 < b["dinero"] < antes and b["tr_bolsillo"]["dinero"] == b["dinero"]
    assert f["confianza"] >= 1 and f["afecto"] >= 1
    assert not p.j.dinero and not p.hon()["fiado"]


def test_la_familia_cubre_sus_necesidades_reales_de_infancia(familia):
    p = familia
    p.j.dinero = 100
    f = AC.familia_infancia(p)[0]
    b = f["fisico"]
    b["hambre"] = 99
    b["dinero"] = b["tr_bolsillo"]["dinero"] = 1
    assert AE.comida_familiar(p, f)
    assert b["hambre"] < 99 and 0 < p.j.dinero < 100 and b["dinero"] == b["tr_bolsillo"]["dinero"] == 0
    assert f["confianza"] == f["afecto"] == 1 and karma_vidas.balance(p) > 0
    assert not AE.comida_familiar(p, f)


def test_un_solo_donante_por_compra_sin_reunir_carteras(robot):
    p = partida(robot)
    p.j.dinero = p.j.banco = 0
    uno, dos = miembro(p), miembro(p)
    assert not p.pagar(99) and uno.dinero == dos.dinero == 73
    assert p.pagar(71) and uno.dinero == 2 and dos.dinero == 73
    assert p.pagar(10) and uno.dinero == 2 and dos.dinero == 63


def test_la_ayuda_familiar_no_se_prolonga_despues_de_los_dieciocho(familia):
    p = familia
    f = AC.familia_infancia(p)[0]
    p.j.dinero = p.j.banco = 0
    p.j.infancia.datos["fase"] = "adulta"
    antes = f["fisico"]["dinero"]
    assert not p.pagar(9) and f["fisico"]["dinero"] == antes

@pytest.mark.parametrize("edad", [0, 17.99, 18])
def test_tutor_y_familia_con_la_rutina_real_y_el_limite_de_edad(familia, edad):
    p = familia
    p.cfg["vida_realista"] = True
    p.cfg["ritmo_necesidades"] = "realista"
    p.j.banco, p.j.dinero = 0, 100
    s = p.sis.infancia
    C.cuerpo(p)["edad_dias"] = edad * C.ANIO
    tutor = p.j.ciclo_vida["familia"][s.datos["guardian_id"]]
    b = tutor["fisico"]
    b["dinero"] = b["tr_bolsillo"]["dinero"] = 1
    s.datos.pop("dia_ultimo", None)
    s._rutina(asistencia=False)
    precio = sum(p.producto(k)["precio"] for k in ("empanada", "agua_botella"))
    if edad < 18:
        assert b["dinero"] == 0 and p.j.dinero == 101 - precio
        assert tutor["confianza"] >= 1 and tutor["afecto"] >= 1
        assert karma_vidas.balance(p) > 0
    else:
        assert b["dinero"] == 1 and p.j.dinero == 100
    saldo = p.j.dinero
    s._rutina(asistencia=False)
    assert p.j.dinero == saldo


def test_con_ayuda_apagada_se_rechaza_la_compra_sin_vaciar_bolsillos(robot):
    p = _base(robot)
    q = miembro(p)
    q.dinero = q.tr_bolsillo["dinero"] = 1
    p.j.dinero = 20
    p.sis.nucleo.estado()["compartir_fondos"] = False
    assert not AE.cobrar_npc(p, q, q.tr_bolsillo, 10)
    assert p.j.dinero == 20 and q.dinero == 1 and karma_vidas.balance(p) == 0
