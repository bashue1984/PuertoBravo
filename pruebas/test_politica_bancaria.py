"""Saldos grandes y ordenanzas del mandato desde los controles de la partida."""
from ayudas import elegir, al_juego
from juego import hacienda_local as HL, menus_gestion_locales as MG, menus_lugares, menus_partidas as MP
from juego import plazos_fijos as PF, ocio, credito_estudios as CE, gestion_locales as GL, menus_capo
from pruebas.test_184_alcalde import _alcalde, _partida, PB, PUEBLO
from pruebas.test_plazos_fijos import _escribir


BILLON = 1_000_000_000_000


def _saldos(p):
    return p.j.dinero, p.j.banco, p.j.almacenes.caja, p.alc_l(PB)["arcas"]


def _ordenar(robot, p, accion):
    HL.abrir(p, PB)
    elegir(robot, accion)
    al_juego(robot)


def test_billones_de_bolsillo_a_banco_caja_y_ayuntamiento_sin_perder_un_euro(robot):
    p = _partida(robot, permitir_trucos=True)
    _alcalde(p, PB)
    mano, banco, caja, arcas = _saldos(p)
    for _ in range(4):
        p.truco_hacer("dar_billon")
    p.dar_dinero(7)
    total = mano + 4 * BILLON + 7
    assert _saldos(p) == (total, banco, caja, arcas)
    menus_lugares.banco(p, p.lug("banco"))
    elegir(robot, "Ingresar otra cantidad")
    _escribir(robot, "2,000,000,000,000")
    al_juego(robot)
    assert _saldos(p) == (total - 2 * BILLON, banco + 2 * BILLON, caja, arcas)
    MG.fondo(p)
    elegir(robot, "Meter dinero desde el banco")
    _escribir(robot, str(BILLON))
    elegir(robot, "Sí, confirmar")
    al_juego(robot)
    assert _saldos(p) == (total - 2 * BILLON, banco + BILLON, caja + BILLON, arcas)
    HL.abrir(p, PB)
    elegir(robot, "Donar otra cantidad al ayuntamiento")
    _escribir(robot, str(BILLON))
    elegir(robot, "No, volver")
    assert _saldos(p) == (total - 2 * BILLON, banco + BILLON, caja + BILLON, arcas)
    elegir(robot, "Donar otra cantidad al ayuntamiento")
    _escribir(robot, str(BILLON))
    elegir(robot, "Sí, confirmar")
    al_juego(robot)
    assert _saldos(p) == (total - 3 * BILLON, banco + BILLON, caja + BILLON, arcas + BILLON)
    assert MP.escribir_ranura(p, "1") and MP.cargar(p.app, "1")
    assert _saldos(p.app.partida) == _saldos(p)


def test_multas_e_intereses_siguen_impuestos_con_excepciones_independientes(robot):
    p = _partida(robot, intereses_banco="generosos")
    _alcalde(p, PB)
    p.j.banco = 100000
    _ordenar(robot, p, "Abolir los impuestos")
    antes = _saldos(p)
    p.cobrar_banco()
    p.multar("rojo", 100, 1)
    assert ocio.cobrar_multa(p, 200) == 0
    assert HL.multa(p, 200, PUEBLO) == 200
    assert _saldos(p) == antes
    _ordenar(robot, p, "Cobrar multas municipales")
    p.multar("rojo", 100, 1)
    assert p.j.dinero < antes[0] and not HL.intereses(p)
    _ordenar(robot, p, "Permitir intereses bancarios")
    p.cobrar_banco()
    assert p.j.banco > antes[1] and HL.factor(p, None) == 1.
    _ordenar(robot, p, "Inflación por intereses")
    p.cobrar_banco()
    p.cobrar_banco()
    assert HL.factor(p, None) == 1.01
    _ordenar(robot, p, "Cobrar multas municipales")
    assert HL.multa(p, 100) == 0 and HL.intereses(p)
    assert MP.escribir_ranura(p, "1") and MP.cargar(p.app, "1")
    q = p.app.partida
    assert HL.multa(q, 100) == 0 and HL.intereses(q) and HL.factor(q, None) == 1.01
    q.dia += 1
    q.cobrar_banco()
    assert HL.factor(q, None) == 1.02
    q.cfg["intereses_banco"] = "no"
    q.dia += 1
    q.cobrar_banco()
    assert HL.factor(q, None) == 1.02


def test_plazo_fijo_sin_atrasos_ni_perdida_del_capital(robot):
    p = _partida(robot, plazos_fijos="realistas")
    _alcalde(p, PB)
    p.j.banco = 50000
    s = p.sis.plazos_fijos
    assert s.contratar(50000, 2, "anual")[0]
    pf = s.lista()[0]
    _ordenar(robot, p, "Abolir los impuestos")
    assert "suspendidos" in s.por_que_no(1000)
    p.dia += PF.dias_ano()
    s._al_dia(p.dia)
    assert p.j.banco == 0 and not pf["cobrado"]
    _ordenar(robot, p, "Permitir intereses bancarios")
    p.dia += PF.dias_ano()
    s._al_dia(p.dia)
    assert p.j.banco == PF.neto_hasta(pf, 2) - PF.neto_hasta(pf, 1) > 0
    assert pf["vencido"] and pf["capital"] == 50000
    _ordenar(robot, p, "Permitir intereses bancarios")
    assert "suspendidos" in s.renovar(pf) and pf["vencido"]
    _ordenar(robot, p, "Permitir intereses bancarios")
    _ordenar(robot, p, "Restablecer los impuestos")
    assert s.renovar(pf) and not pf.get("suspendido")
    p.dia += 2 * PF.dias_ano()
    antes = p.j.banco
    s._al_dia(p.dia)
    assert s.cobrar(pf) and p.j.banco == antes + 50000 + PF.neto_hasta(pf, 2)


def test_multas_presupuesto_denuncia_y_aviso_en_vez_de_cobro(robot):
    p = _partida(robot)
    _alcalde(p, PB)
    assert p.alc_cambiar_partida(PB, "multas", 1) == 1
    _ordenar(robot, p, "Abolir los impuestos")
    assert p.alc_nivel_partida(PB, "multas") == 0
    assert p.alc_cambiar_partida(PB, "multas", 1) is None
    antes = _saldos(p)
    assert p.imp_multa(300, PB) == 0 and _saldos(p) == antes
    assert p.imp_multa(300, PUEBLO) == 300 and p.j.dinero == antes[0] - 300
    assert p.bib_multa_de({"hasta": p.dia - 4}) == (0, 4)
    p.j.estrellas = 1
    assert p.coste_multa() == 0 and p.coste_multa(para_soborno=True) > 0
    p._trato_policia()
    elegir(robot, "Aceptar un aviso sin multa")
    assert p.j.estrellas == 0 and p.j.dinero == antes[0] - 300
    _ordenar(robot, p, "Restablecer los impuestos")
    assert p.alc_nivel_partida(PB, "multas") == 1
    assert p.imp_multa(300) == 300 and p.j.dinero == antes[0] - 600


def test_movimientos_del_cajero_negocio_y_credito_de_estudios(robot):
    p = _partida(robot, tope_ingresos="sin_tope")
    p.j.dinero, p.j.banco = BILLON + 1000, 0
    p.sis.dinero.vigilar()
    p.sis.dinero._abiertos.clear()
    movimientos = p.j.movimientos.lista
    movimientos.clear()
    menus_capo._ingresar(p, BILLON)
    menus_capo._sacar(p, 317)
    assert [(m["mano"], m["banco"]) for m in movimientos] == [(-BILLON, BILLON), (317, -317)]
    assert p.sis.dinero.resumen(p.dia) == (0, 0)
    assert GL.aportar(p, "banco", 601)
    p.t += 5
    assert GL.retirar(p, "dinero", 601)
    assert [(m["mano"], m["banco"]) for m in movimientos[-2:]] == [(0, -601), (601, 0)]
    assert all(m.get("c") == "negocios" for m in movimientos[-2:])
    p.uni()[CE.CLAVE] = 450
    p.dar_dinero(200, "Premio")
    assert CE.saldo(p) == 250 and [m["mano"] for m in movimientos[-2:]] == [200, -200]
    assert CE.amortizar(p, 400, banco=True) == 250
    assert CE.saldo(p) == 0 and movimientos[-1]["banco"] == -250
    assert all(m.get("c") == "academico" for m in movimientos[-2:])
    assert p.j.dinero + p.j.banco == BILLON + 750
    assert sum(m["mano"] + m["banco"] for m in movimientos) == -250


def test_etiquetas_de_las_nuevas_actividades(robot):
    p = _partida(robot)
    _alcalde(p, PB)
    p.j.dinero = 1000
    p.sis.dinero.vigilar()
    p.j.movimientos.lista.clear()
    assert HL.aportar(p, PB, 100, donativo=True)
    assert p.j.movimientos.lista[-1].get("c") == "municipio"
    assert p.sis.dinero.motivo(p.j.movimientos.lista[-1]) == "Obras y donativos municipales"
