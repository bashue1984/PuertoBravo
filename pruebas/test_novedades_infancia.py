"""Plan ordinario. Las novedades dependen de la edad, los encargos de lo que se marcó."""
import copy

from juego import ciclo_vida as C, infancia_diario, infancia_rutina as R
from pruebas.test_plan_infancia import alternar, clase, elegir, terminar


PLAN = "Acciones automáticas de la infancia"
NUEVAS = "Nuevas actividades automáticas ("
MARCAR = "Marcar todas las actividades nuevas"
DESMARCAR = "Desmarcar todas las actividades nuevas"
REVISAR = "Revisar todas las actividades automáticas"
ARCADE = "Ir a los recreativos"
LASER = "Jugar al láser tag"
CANJE = "Cambiar vales por dinero de bolsillo"
TIENDAS = ("Comprar comida", "Comprar dulces", "Comprar pescado y patatas")


def antes_de_cumplir(p, edad, dia=1, dias=1):
    """Tramos breves a ambos lados de un cumpleaños o del cambio de año."""
    C.cuerpo(p)["edad_dias"] = edad * C.ANIO - dias
    p.dia, p.reloj = dia, 0
    p.sis.infancia._sincronizar()
    p.app.pila[-1].refrescar(False)


def visible(p, prefijo):
    return any(o.texto.startswith(prefijo) for o in p.app.pila[-1].opciones)


def cerrar(p):
    p.app.cerrar(p.app.pila[-1])


def abrir_nuevas(p):
    primera = p.app.pila[-1].opciones[0]
    assert primera.texto.startswith(NUEVAS) and primera.ayuda
    n = int(primera.texto.removeprefix(NUEVAS).removesuffix(")"))
    assert n > 0
    elegir(p.app, NUEVAS)
    return n


def test_al_cumplir_seis_solo_se_ofrece_lo_nuevo_y_se_puede_revisar_lo_anterior(robot):
    p = clase(robot, 5)
    s = p.sis.infancia
    antes_de_cumplir(p, 6)
    assert not visible(p, NUEVAS) and not R.activo(s)
    alternar(p)
    n = abrir_nuevas(p)
    assert not any(visible(p, texto) for texto in (ARCADE, LASER, *TIENDAS))
    elegir(p.app, "Jugar con tu familia")
    cerrar(p)
    # Consultar o cambiar una opción no descarta las demás antes de terminar el turno.
    assert p.app.pila[-1].opciones[0].texto == f"{NUEVAS}{n})"
    terminar(p)
    assert s.edad == 6 and s.datos["actividades_anuales"] == {"juego_familia": 1}

    elegir(p.app, PLAN)
    assert all(visible(p, texto) for texto in (ARCADE, *TIENDAS))
    assert not visible(p, "Jugar con tu familia") and not visible(p, LASER)
    elegir(p.app, MARCAR)
    assert {"juego_familia", "recreativos", "compra_lyons_alimentacion", "compra_confiteria_historica",
            "compra_freiduria_historica"} <= set(R.seleccion(s))
    elegir(p.app, DESMARCAR)
    assert R.seleccion(s) == ["juego_familia"]
    elegir(p.app, REVISAR)
    assert visible(p, "Jugar con tu familia: Sí")
    elegir(p.app, "Jugar con tu familia")
    assert not R.seleccion(s)
    elegir(p.app, "Volver")
    assert not visible(p, "Jugar con tu familia") and visible(p, ARCADE)
    assert not p.j.comercio_local.datos and not p.hon()["fiado"]


def test_recreativos_se_repite_al_desbloquear_el_laser_y_el_canje_es_anual(robot):
    p = clase(robot, 7)
    s = p.sis.infancia
    antes_de_cumplir(p, 8, dia=365)
    dinero = p.j.dinero
    alternar(p)
    abrir_nuevas(p)
    elegir(p.app, ARCADE)
    elegir(p.app, CANJE)
    assert not visible(p, LASER)
    cerrar(p)
    terminar(p)
    assert s.edad == 8 and p.dia == 366
    assert p.j.dinero == dinero + 3 and s.datos["vales"] == 0

    # Ocho años abre el gimnasio y el láser. Las tiendas sin marcar ya se ofrecieron.
    assert abrir_nuevas(p) == 2
    assert visible(p, "Practicar deporte en el gimnasio") and visible(p, LASER)
    assert not any(visible(p, texto) for texto in (ARCADE, CANJE, *TIENDAS))
    elegir(p.app, LASER)
    cerrar(p)
    antes_de_cumplir(p, 12, dia=730, dias=3)
    terminar(p)
    assert s.edad == 12 and s.datos["actividades_anuales"] == {"recreativos": 3, "laser_tag": 3}
    # Tres partidas de recreativos a tres vales y dos de láser a cuatro.
    assert s.datos["vales_canjeados"] == 17 and not s.datos["vales"]
    assert p.j.dinero == dinero + 17 and not p.hon()["fiado"] and not p.j.comercio_local.datos
    abrir_nuevas(p)
    assert visible(p, "Jugar a la memoria en el club juvenil")
    assert not visible(p, ARCADE) and not visible(p, LASER)


def test_pausa_y_recarga_no_reofrecen_ni_duplican_premios_o_gastos(robot):
    p = clase(robot, 10)
    antes_de_cumplir(p, 12, dia=365, dias=3)
    dinero = p.j.dinero
    alternar(p)
    abrir_nuevas(p)
    elegir(p.app, ARCADE)
    elegir(p.app, LASER)
    cerrar(p)
    elegir(p.app, "Terminar turno")
    elegir(p.app, "Pausar el avance")
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    s = p.sis.infancia
    assert R.activo(s) and set(R.seleccion(s)) == {"recreativos", "laser_tag"}
    assert s.avanzando and s.datos["avance"]["pausado"] and not s.paso_avance()
    assert p.dia == 365 and not visible(p, NUEVAS)
    elegir(p.app, "Reanudar el avance")
    assert s._completar_avance(False)
    p.app.pila[-1].refrescar(False)
    assert p.dia == 368 and s.edad == 12
    assert s.datos["vales"] == 14 and not s.datos.get("vales_canjeados")
    assert p.j.dinero == dinero and not p.j.comercio_local.datos and not p.hon()["fiado"]
    filas = infancia_diario.entradas(s.datos, C.cuerpo(p)["id"])
    for ident in ("recreativos", "laser_tag"):
        assert [f["primera"]["dia"] for f in filas if f["actividad"] == ident] == [365, 366]
    abrir_nuevas(p)
    assert not any(visible(p, texto) for texto in (ARCADE, LASER, *TIENDAS))
    elegir(p.app, REVISAR)
    assert visible(p, ARCADE) and visible(p, LASER)


def test_solo_se_compra_en_la_tienda_marcada(robot):
    p = clase(robot, 7)
    antes_de_cumplir(p, 8)
    p.j.dinero = 5000
    alternar(p)
    abrir_nuevas(p)
    elegir(p.app, "Comprar dulces")
    cerrar(p)
    assert not p.j.comercio_local.datos and p.j.dinero == 5000
    terminar(p)
    c = p.sis.comercio_local
    l = p.lug("confiteria_historica")
    assert set(c.datos["cajas"]) == {l.id}
    assert len(c.datos["recibos"]) == 1
    recibo = next(iter(c.datos["recibos"].values()))["resultado"]
    assert recibo["cantidad"] == 120 and c.caja(l)["saldo"] == recibo["precio"] == 5000 - p.j.dinero
    assert not p.hon()["fiado"] and not p.j.encima
    assert p.sis.infancia.datos["actividades_anuales"] == {"compra_confiteria_historica": 1}
    assert any(x["id"] == "hist_bonbons" for x in p.j.despensa["casa_abuela"])


def test_pausa_para_saltar_cursos_no_vuelve_a_ofrecer_la_misma_lista(robot):
    p = clase(robot, 6)
    s = p.sis.infancia
    alternar(p)
    abrir_nuevas(p)
    elegir(p.app, "Asistir al centro desde preescolar")
    elegir(p.app, "Estudiar en casa durante primaria")
    cerrar(p)
    terminar(p)
    assert R.acelerable(s) and visible(p, "Saltar cursos") and not visible(p, NUEVAS)
    elegir(p.app, PLAN)
    assert not any(visible(p, t) for t in (MARCAR, DESMARCAR, ARCADE, *TIENDAS))
    elegir(p.app, REVISAR)
    assert visible(p, ARCADE) and visible(p, "Estudiar en casa durante primaria")
    assert set(R.seleccion(s)) == {"casa", "centro"}


def test_compra_manual_no_autoriza_mas_compras_el_anio_siguiente(robot):
    p = clase(robot, 7)
    antes_de_cumplir(p, 8, dia=365, dias=2)
    p.j.dinero = 5000
    alternar(p)
    elegir(p.app, "Comprar dulces")
    elegir(p.app, "Comprar " + p.producto("hist_bonbons")["nombre"])
    saldo = p.j.dinero
    assert saldo < 5000 and not R.seleccion(p.sis.infancia)
    terminar(p)
    assert p.dia == 367 and p.j.dinero == saldo and not p.hon()["fiado"]
    assert len(p.sis.comercio_local.datos["recibos"]) == 1
    assert p.sis.infancia.datos["actividades_anuales"] == {"compra_confiteria_historica": 1}
