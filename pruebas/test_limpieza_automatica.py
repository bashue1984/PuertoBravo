"""Una oferta de recogida automática liquida una sola ronda sin ocupar el trabajo activo."""
import copy

import pytest

from juego import i18n, limpieza as L, menus_lugares
from juego.menus import Menu, Opcion
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _partida, _poner


def orilla(robot, lugar="cb_cofradia", activar=True):
    p = _partida(robot, vida_realista=False, horarios="apagado", limpieza_agua=True, mundo_se_abre=False)
    l = p.lugares[lugar]
    p.cambiar_mapa(l.mapa, l.x, l.y)
    robot.frames(2)
    if activar:
        _poner(p, "recoger_todo")
    return p, l


def fila(p, texto):
    return next(o for o in p.app.pila[-1].opciones if o.texto.startswith(texto))


def balance(p):
    return (p.j.dinero, p.j.ciudadania, p.servicios_de("limpieza"), p.j.stats.get("buenas_acciones", 0),
            copy.deepcopy(p.j.mochila), copy.deepcopy(p.limpieza_estado()))


def test_la_lonja_paga_la_bahia_completa_desde_tierra_una_sola_vez(robot, monkeypatch):
    p, l = orilla(robot)
    _poner(p, "misiones_continuas")
    z = p.limpieza_zona_lugar(l)
    assert z["id"] == "bahia_cala" and p.j.veh is None and not p.nadando
    antes, agua, factor = p.j.dinero, p.limpieza_valor(z), p.mult_trabajo("limpieza")
    posicion = p.mundo, p.pos(), p.reloj, p.dia
    piezas = []
    recoger = p._limpieza_recoger

    def observar(t, zona, pieza):
        assert zona["id"] == z["id"] and t["mapa"] == "mar" and p.trabajo is None
        assert L._agua_abierta(p.mapas["mar"], pieza["x"], pieza["y"])
        piezas.append(pieza)
        recoger(t, zona, pieza)

    monkeypatch.setattr(p, "_limpieza_recoger", observar)
    monkeypatch.setattr(L.AJ, "n", dict(L.AJ.n, tesoro_pct=100))
    menus_lugares.pescaderia(p, l)
    pagada = fila(p, "Limpiar el agua, pagado")
    voluntaria = fila(p, "Limpiar el agua de voluntario")
    assert "recogida automática" in pagada.ayuda and "misión" in pagada.ayuda
    elegir(robot, "Limpiar el agua, pagado")
    assert len(piezas) == L.AJ.entero("ronda_flotan") + L.AJ.entero("ronda_fondo")
    assert sum(q["fondo"] for q in piezas) == L.AJ.entero("ronda_fondo")
    euros = sum(max(1, int(round(q["kg"] * L.AJ("euros_kilo") * factor))) for q in piezas)
    assert p.j.dinero == antes + euros + int(round(L.AJ("prima_ronda") * factor))
    assert p.limpieza_estado()["rondas"] == p.servicios_de("limpieza") == 1
    assert p.limpieza_estado()["kilos"][z["id"]] == pytest.approx(sum(q["kg"] for q in piezas))
    assert p.limpieza_valor(z) > agua and p.j.mochila
    assert (p.mundo, p.pos(), p.reloj, p.dia) == posicion and not p.nadando and not p.buceando
    assert p.trabajo is None and not getattr(p, "_tr_siguiente_trabajo", None)
    assert not hasattr(p, "_recogida_automatica_capacidad") and not hasattr(p, "_limpieza_inmediata")
    assert "Ronda completa" in robot.dicho() and "Prima por la ronda completa" in robot.dicho()
    final = balance(p)
    pagada.accion()
    voluntaria.accion()
    assert not p.limpieza_recoger_todo() and balance(p) == final
    robot.frames(4)
    assert p.limpieza_estado()["rondas"] == 1 and p.trabajo is None


def test_mision_real_conserva_objetivo_cronometro_y_gps(robot):
    p, l = orilla(robot, "mirador_puerto", activar=False)
    m = copy.deepcopy(next(m for m in p.datos["misiones"] if m["id"] == "m10"))
    p.iniciar_mision(m)
    robot.saltar_dialogos()
    ms = p.mision
    assert ms and ms["def"]["pasos"][ms["paso"]]["tipo"] == "perseguir"
    _poner(p, "recoger_todo")
    ms["limite"] = 123.25
    objetivo, paso = ms["veh_objetivo"], ms["paso"]
    p.fijar_gps(objetivo.x, objetivo.y, "Destino de misión", auto=True, callar=True)
    gps_mision = p.gps
    p.fijar_gps(l.x + 60, l.y + 20, "Desvío", desvio=True, callar=True)
    gps = p.gps
    assert gps and gps["anterior"] is gps_mision
    pos = p.pos(), p.reloj, p.dia
    menus_lugares.punto_pesca(p, l)
    elegir(robot, "Limpiar el agua, pagado")
    assert p.servicios_de("limpieza") == 1 and p.trabajo is None
    assert p.mision is ms and ms["paso"] == paso and ms["veh_objetivo"] is objetivo
    assert ms["limite"] == 123.25 and (p.pos(), p.reloj, p.dia) == pos
    assert p.gps is gps and gps["anterior"] is gps_mision


def test_voluntariado_en_el_rio_sin_cobrar_ni_interrumpir_otro_servicio(robot):
    p, l = orilla(robot, "ff_rio")
    trabajo = p.trabajo = {"tipo": "taxi", "limite": 34.5, "ganado": 22}
    p.fijar_gps(l.x + 45, l.y + 45, "Trabajo", auto=True, callar=True)
    gps = p.gps
    dinero, rep = p.j.dinero, p.j.ciudadania
    antes = p.j.stats.get("buenas_acciones", 0)
    menus_lugares.punto_pesca(p, l)
    elegir(robot, "Limpiar el agua de voluntario")
    assert p.limpieza_estado()["rondas"] == 1 and p.servicios_de("limpieza") == 0
    assert p.limpieza_estado()["kilos"]["poza_rio_frio"] > 0
    assert p.j.ciudadania > rep and p.j.dinero == dinero and p.j.stats["buenas_acciones"] == antes + 1
    assert p.trabajo is trabajo and trabajo == {"tipo": "taxi", "limite": 34.5, "ganado": 22}
    assert p.gps is gps


@pytest.mark.parametrize("cambio", ["cerrado", "cubierto", "actualizado", "sin_truco", "otra_mision", "sin_limpieza"])
def test_oferta_caducada_no_paga_ni_cierra_pantallas(robot, cambio):
    p, l = orilla(robot)
    menus_lugares.pescaderia(p, l)
    accion = fila(p, "Limpiar el agua, pagado").accion
    m = p.app.pila[-1]
    if cambio == "cerrado":
        p.app.cerrar(m)
    elif cambio == "cubierto":
        p.app.abrir(Menu(p.app, "Otro menú", [Opcion("Otra opción")]))
    elif cambio == "actualizado":
        m.refrescar(False)
    elif cambio == "sin_truco":
        p.truco_alternar("recoger_todo")
    elif cambio == "otra_mision":
        p.mision = {"paso": 3}
    else:
        p.cfg["limpieza_agua"] = False
    cima, antes = p.app.pila[-1], balance(p)
    accion()
    assert p.app.pila[-1] is cima and balance(p) == antes and p.trabajo is None


def test_sin_basura_o_con_busqueda_no_hay_prima_y_el_gps_no_cambia(robot, monkeypatch):
    p, l = orilla(robot)
    p.fijar_gps(l.x + 45, l.y + 45, "Ruta", auto=True, callar=True)
    gps, antes = p.gps, balance(p)
    p.j.estrellas = 1
    menus_lugares.pescaderia(p, l)
    elegir(robot, "Limpiar el agua, pagado")
    assert p.gps is gps and balance(p) == antes and p.trabajo is None
    p.j.estrellas = 0
    monkeypatch.setattr(L, "BASURAS", [])
    menus_lugares.pescaderia(p, l)
    elegir(robot, "Limpiar el agua, pagado")
    assert p.gps is gps and balance(p) == antes and p.trabajo is None


def test_sin_recoger_todo_se_conservan_los_requisitos_y_la_ronda_manual(robot):
    p, l = orilla(robot, activar=False)
    _poner(p, "recoger_hallazgos")
    m = p.mision = {"paso": 1}
    antes = balance(p)
    p.empezar_limpieza(p.limpieza_zona_lugar(l), True, l)
    assert p.mision is m and p.trabajo is None and balance(p) == antes
    p.mision = None
    menus_lugares.pescaderia(p, l)
    elegir(robot, "Limpiar el agua, pagado")
    assert p.trabajo["fase"] == "zarpar" and balance(p) == antes


def test_ayuda_y_resultado_en_ingles(robot, monkeypatch):
    p, l = orilla(robot)
    anterior = dict(i18n._estado)
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
    try:
        assert i18n.cargar() == "en"
        menus_lugares.pescaderia(p, l)
        ofertas = [o for o in p.app.pila[-1].opciones if str(o.ayuda).startswith("Automatic pickup")]
        assert len(ofertas) == 2
        assert all("mission" in o.ayuda and "GPS" in o.ayuda for o in ofertas)
        ofertas[0].accion()
        assert "Automatic pickup." in robot.dicho() and p.servicios_de("limpieza") == 1
    finally:
        i18n._estado.update(anterior)
