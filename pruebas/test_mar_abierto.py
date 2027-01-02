"""Alta mar (alta_mar, mar_abierto): pasar y volver navegando, la mar que cambia, las olas, el gasóleo, la radiobaliza, el remolque y sus opciones."""
import math
import random
import time

import pygame
import pytest

from ayudas.menus import cambiar_opcion
from editor import esquema
from juego import combustible, config, enlinea, extras, mar_abierto as MA, menus_lugar, mundo as M, opciones_dep


def embarca(p, mapa="mar", x=1200, y=200, modelo="lancha", rumbo=180.0):
    """A bordo de un barco en ese punto, como al zarpar."""
    p.cambiar_mapa(mapa, x, y)
    v = p.crear_vehiculo(modelo, x, y, 0, None)
    v.propio, v.rumbo = True, rumbo
    p._subir(v, False, callar=True)
    p.t_evento = 1e9
    p.sis.piratas.t_peaje = 1e9
    return v


@pytest.fixture
def p(robot):
    p = robot.nueva_partida()
    # Aquí se fija el rumbo a mano y Arriba acelera, incluso rumbo sur.
    p.cfg["movimiento_agua"] = "giro"
    return p


@pytest.fixture
def mar(p):
    """En alta mar, al sur de la recalada, con la mar en calma y sin que cambie."""
    embarca(p, "alta_mar", 4000, 3300)
    calma(p, 0)
    return p.sis.mar_abierto


def calma(p, fuerza):
    st = p.j.mar_abierto
    st.fuerza, st.viene = fuerza, {"cuando": p.dia * 1440 + p.reloj + 600, "fuerza": fuerza}


def dicho_desde(robot, n):
    return " ".join(str(x) for x in robot.app.voz.registro[n:])


# ====================================================================== pasar y volver
def test_se_sale_y_se_vuelve_navegando_sin_parar(robot, p):
    v = embarca(p, y=40)
    v.vel = 12.0
    robot.frames(200, mantener=(pygame.K_UP,))
    assert p.mundo.id == "alta_mar" and p.j.veh is v and v.vel > 5 and "alta mar" in robot.dicho()
    assert abs(v.x - 4000) < 5 and v.y < 3500                     # el mismo punto, en el otro mapa
    v.rumbo = 0.0
    robot.frames(400, mantener=(pygame.K_UP,))
    assert p.mundo.id == "mar" and v.y > 0 and abs(v.x - 1200) < 5 and v.vel > 5
    assert p.j.mar_abierto.salidas == 1


@pytest.mark.parametrize("x, y, rumbo", [(20, 700, 270.0), (2380, 700, 90.0)])
def test_tambien_por_el_este_y_el_oeste(robot, p, x, y, rumbo):
    v = embarca(p, x=x, y=y, rumbo=rumbo)
    v.vel = 12.0
    robot.frames(120, mantener=(pygame.K_UP,))
    assert p.mundo.id == "alta_mar" and abs(v.y - 4200) < 5


def test_al_norte_estan_las_rocas_y_no_el_oceano(robot, p):
    v = embarca(p, x=1000, y=1490, rumbo=0.0)
    v.vel = 10.0
    robot.frames(60, mantener=(pygame.K_UP,))
    assert p.mundo.id == "mar" and "rocas de la costa" in robot.dicho() and "océano" not in robot.dicho()


def test_con_no_es_como_antes(robot, p):
    p.cfg["mar_abierto"] = "no"
    v = embarca(p, y=40)
    v.vel = 12.0
    robot.frames(150, mantener=(pygame.K_UP,))
    assert p.mundo.id == "mar" and "aquí empieza el océano abierto" in robot.dicho()
    assert not p.sis.mar_abierto.se_ve(p.mapas["alta_mar"])


def test_con_un_trabajo_no_se_sale_pero_se_dice(robot, p):
    v = embarca(p, y=40)
    p.trabajo = {"tipo": "camion"}
    antes = v.salud
    assert p.sis.mar_abierto.borde(v, 1200, -1, "fuera")
    assert p.mundo.id == "mar" and "Acaba antes el trabajo" in robot.dicho() and v.salud == antes
    p.trabajo = None


def test_en_linea_no_se_sale_y_el_mapa_no_cuenta_en_la_huella(robot, p, monkeypatch):
    monkeypatch.setattr(p.sis.mar_abierto, "en_red", lambda: True)
    assert "En línea" in p.sis.mar_abierto.no_se_cruza()
    d = M.cargar_datos(con_mods=False)
    antes = enlinea.huella_datos(d)
    d["mapas"] = [m for m in d["mapas"] if m["id"] not in ("alta_mar", "cala_ceniza")]
    assert enlinea.huella_datos(d) == antes


def test_los_bordes_de_las_cartas_y_las_islas(robot, mar):
    p = mar.p
    v = p.j.veh
    v.x, v.y, v.vel = 4000, 3, 10.0
    assert mar.borde(v, 4000, -1, "fuera") and p.mundo.id == "alta_mar" and "Aquí acaban las cartas" in robot.dicho()
    m = p.mundo
    assert m.superficie(4000, 4000) == "fuera" and m.superficie(1300, 1400) == "arena" and m.transitable(4000, 3400)
    x, y = m.punto_libre(3900, 3600)
    assert m.transitable(x, y)


def test_el_sitio_de_paso_y_el_gps_entre_mares(robot, p):
    v = embarca(p, x=1200, y=40)
    menus_lugar.lugar(p, p.lug("mar_altura"))
    assert p.mundo.id == "alta_mar" and p.j.veh is v
    p.sis.mar_abierto.a_la_costa()
    assert p.gps and p.gps.get("final") in [l.id for l in p.mapas["mar"].lugares.values()]
    menus_lugar.lugar(p, p.lug("am_recalada"))
    assert p.mundo.id == "mar" and p.gps and p.gps.get("nombre")      # el GPS sigue hasta el muelle


# ====================================================================== la mar
def test_la_mar_cambia_y_se_avisa_antes(robot, mar):
    p, st = mar.p, mar.st()
    ahora = p.dia * 1440 + p.reloj
    st.fuerza, st.viene = 2, {"cuando": ahora + MA.AJ("aviso_minutos") - 1, "fuerza": 3}
    n = len(robot.app.voz.registro)
    mar._quiza_cambia()
    assert "mar gruesa" in dicho_desde(robot, n) and mar.fuerza() == 2
    st.viene["cuando"] = ahora - 1
    mar._quiza_cambia()
    assert mar.fuerza() == 3 and "Ahora hay mar gruesa" in robot.dicho()


def test_cada_partida_y_cada_rato_la_mar_es_distinta(mar):
    random.seed(4)
    vistas = set()
    for _ in range(60):
        mar.st().fuerza = mar._siguiente()
        vistas.add(mar.fuerza())
    assert vistas >= {0, 1, 2, 3}
    mar.p.cfg["mar_abierto"] = "tranquilo"
    for _ in range(60):
        mar.st().fuerza = mar._siguiente()
        assert mar.fuerza() <= 2


def test_las_olas_de_proa_y_despacio_no_danan(robot, mar):
    v = mar.p.j.veh
    v.rumbo, v.vel = 90.0, 4.0
    salud = v.salud
    assert mar.rompe(v, 100.0, 4) == 0 and v.salud == salud and v.rumbo == 90.0
    v.vel = 20.0
    regular = mar.rompe(v, 100.0, 4)
    v.vel, v.rumbo = 4.0, 90.0
    costado = mar.rompe(v, 180.0, 4)
    assert 0 < regular < costado and v.salud < salud and v.rumbo != 90.0
    v.rumbo = 90.0
    assert mar.rompe(v, 180.0, 3) < costado


def test_la_ola_avisa_antes_de_romper(robot, mar):
    p = mar.p
    calma(p, 4)
    p.j.veh.rumbo = 0.0
    p.j.mar_abierto.rumbo_ola = 90.0
    mar.t_ola = 0.0
    n = len(robot.app.voz.registro)
    robot.frames(2)
    assert mar.ola is not None and "Ola, por la derecha" in dicho_desde(robot, n)
    robot.frames(int(30 * MA.AJ("ola_aviso")) + 3)
    assert mar.ola is None and p.j.veh.salud < p.j.veh.salud_max


def test_al_abrigo_del_barco_faro_no_hay_olas(robot, mar):
    p = mar.p
    calma(p, 4)
    l = p.lug("am_faro_barco")
    p.j.veh.x, p.j.veh.y = l.x + 20, l.y
    mar.t_ola = 0.0
    robot.frames(3)
    assert mar.ola is None


# ====================================================================== el gasóleo y volver
def test_en_alta_mar_se_gasta_aunque_el_combustible_este_apagado(robot, p):
    assert p.cfg["combustible"] is False
    v = embarca(p, y=40)
    assert not p.gasta(v)
    v.vel = 12.0
    robot.frames(200, mantener=(pygame.K_UP,))
    assert p.mundo.id == "alta_mar" and p.gasta(v)
    antes = p.litros(v)
    robot.frames(60, mantener=(pygame.K_UP,))
    assert 0 < p.litros(v) < antes
    p.cfg["mar_abierto"] = "tranquilo"
    assert not p.gasta(v)


def test_avisa_cuando_el_gasoleo_da_justo_para_volver(robot, mar):
    p, v = mar.p, mar.p.j.veh
    mar._poner_gasoleo(v)
    v.y = 2000.0
    mar._mirar_gasoleo(v)
    assert "gasoil" not in mar.dicho
    v.litros = combustible.capacidad(v) * 0.17
    mar._mirar_gasoleo(v)
    assert "justo para volver" in robot.dicho()


def test_el_remolque_y_el_naufragio_llevan_a_un_muelle_de_la_costa(robot, mar):
    p = mar.p
    p.j.dinero = 5000
    precio = mar.remolque_precio()
    assert p.asistencia_carretera()
    assert p.j.dinero == 5000 - precio and p.mundo.tipo != "mar" and p.j.veh is None and "remolca" in robot.dicho()
    embarca(p, "alta_mar", 1400, 1700)
    p.j.veh.salud = 0
    p.naufragar()
    assert p.mundo.id not in ("alta_mar", "mar", "cala_ceniza")          # la cala de los piratas no es un puerto para cualquiera


def test_el_barco_faro(robot, mar):
    p, v = mar.p, mar.p.j.veh
    mar._poner_gasoleo(v)
    l = p.lug("am_faro_barco")
    v.x, v.y, v.vel = l.x, l.y, 0.0
    v.litros, p.j.dinero = 10.0, 5000
    menus_lugar.lugar(p, l)
    m = robot.app.pila[-1]
    textos = [o.texto for o in m.opciones]
    assert textos[0].startswith("Ahora hay mar en calma") and any("Llenar" in t for t in textos)
    m.opciones[1].accion()
    assert p.litros(v) == pytest.approx(combustible.capacidad(v)) and p.j.dinero < 5000
    calma(p, 4)
    dia, reloj = p.dia, p.reloj
    mar.esperar()
    assert mar.fuerza() <= 2 and (p.dia, p.reloj) != (dia, reloj)


def test_la_radiobaliza_y_la_c(robot, mar):
    p = mar.p
    sonados = []
    original = p.son
    p.son = lambda nombre, *a, **k: (sonados.append((nombre, k.get("xy"))), original(nombre, *a, **k))[1]
    mar.t_guia = 0.0
    p.j.veh.x, p.j.veh.y = 4000, 2500
    robot.frames(2)
    xy = next(xy for n, xy in sonados if n == "radiobaliza_mar")
    assert xy[1] > 2500 and abs(xy[0] - 4000) < 1                      # suena al norte, hacia la costa
    sonados.clear()
    p.cfg["mar_abierto_guia"] = "no"
    mar.t_guia = 0.0
    robot.frames(2)
    assert not [n for n, _ in sonados if n == "radiobaliza_mar"]
    robot.tecla(pygame.K_c)
    assert "La costa, a 1" in robot.dicho() and "al norte" in robot.dicho()


def test_el_menu_del_movil(robot, mar):
    p = mar.p
    from juego.menus import Opcion
    assert mar.aplicacion_movil(Opcion)[0].texto.startswith("El mar")
    m = mar.menu()
    textos = " ".join(o.texto for o in m.opciones)
    for t in ("Volver a la costa", "barco faro", "Radiobaliza", "remolque"):
        assert t in textos
    robot.app.cerrar(m)
    p.cambiar_mapa("puerto_bravo", 300, 300)
    assert not mar.aplicacion_movil(Opcion)


# ====================================================================== la pesca, los sucesos y la policía
def test_los_peces_de_alta_mar_son_otros(p):
    peces = p.datos["peces"]
    fuera, dentro = ({x["nombre"] for x in extras.peces_de(peces, "mar", m) if x["valor"] > 0} for m in ("alta_mar", "mar"))
    assert {"un pez vela", "un marrajo"} <= fuera - dentro and {"una sardina", "un pulpo"} <= dentro - fuera and "un atún rojo" in fuera & dentro


def test_en_los_bancos_pican_los_grandes(mar):
    p = mar.p
    peces, pesos = [{"valor": 5}, {"valor": 200}], [1.0, 1.0]
    assert mar.pesos_peces(peces, pesos) == pesos
    l = p.lug("am_fosa")
    p.j.veh.x, p.j.veh.y = l.x, l.y
    assert mar.pesos_peces(peces, pesos)[1] > mar.pesos_peces(peces, pesos)[0]


def test_los_sucesos_de_alta_mar(p, mar):
    se = p.sis.sucesos_entorno
    assert se.aqui() == "alta_mar"
    propios = [s for s in p.datos["sucesos"] if "alta_mar" in (s.get("entornos") or [])]
    assert len(propios) >= 9 and all(se.vale(s) for s in propios)
    assert se.destino("puerto")[0].id == "am_faro_barco"
    solo = [s for s in propios if s["entornos"] == ["alta_mar"]]
    p.cambiar_mapa("mar", 1200, 700)
    assert len(solo) >= 5 and not any(se.vale(s) for s in solo)


def test_las_lanchas_te_siguen_a_alta_mar(p):
    embarca(p)
    p.j.estrellas, p.j.puntos_busqueda = 5, 100.0
    p.pol_local = lambda: True
    assert p.pol_al_salir("alta_mar")["modo"] == "mar"
    p.j.estrellas = 1
    assert p.pol_al_salir("alta_mar") is None


# ====================================================================== rendimiento, datos, opciones y editor
def test_navegar_no_cuesta_mas_en_alta_mar(robot, p):
    """Un fotograma en alta mar no cuesta mucho más que en el mar de siempre."""
    def medir(mapa, x, y):
        embarca(p, mapa, x, y).vel = 12.0
        calma(p, 3)
        robot.frames(30, mantener=(pygame.K_UP,))
        t = time.perf_counter()
        for _ in range(150):
            p.actualizar(1 / 30)
        return time.perf_counter() - t
    costa = medir("mar", 1200, 1000)
    fuera = medir("alta_mar", 4000, 3000)
    assert fuera < costa * 2.5 + 0.15, (fuera, costa)


def test_una_partida_guardada_en_alta_mar_y_una_antigua(p):
    from juego import entidades
    p.j.mar_abierto.fuerza = 3
    d = p.j.a_dict()
    j = entidades.Jugador()
    j.de_dict({k: v for k, v in d.items() if not k.startswith(("am_", "pr_"))})
    assert j.mar_abierto.fuerza == 1 and j.piratas.nombre == ""


def test_los_datos_la_opcion_y_el_editor(robot, p):
    d = M.cargar_datos(con_mods=False, traducir=False)
    assert set(d["mar_abierto"][0]) == set(MA.AJ._n) | set(MA.AJ._l) | {"id"}
    assert "mar_abierto" in esquema.ESQUEMAS["ajuste_mar_abierto"]["titulo"] or esquema.ESQUEMAS["ajuste_mar_abierto"]["campos"]
    lugar = {c["k"] for c in esquema.ESQUEMAS["lugar"]["campos"]}
    mapa = {c["k"] for c in esquema.ESQUEMAS["mapa"]["campos"]}
    assert {"mar_abierto", "refugio", "piratas"} <= lugar and {"mar_costero", "mar_costero_xy", "mar_costero_medidas"} <= mapa
    for k, v in (("mar_abierto", "normal"), ("mar_abierto_guia", "normal")):
        assert config.POR_DEFECTO[k] == v and k in opciones_dep.FOTO
        r = cambiar_opcion(robot, k)
        assert r.seccion.startswith("El campo") and len(r.ayuda) > 200


def test_las_ideas_de_que_hacer(p):
    ids = lambda: {i["id"]: l.id for i, l, _ in p.ideas_ahora()}      # noqa: E731
    from juego import agenda
    solo = [i for i in agenda.IDEAS if i.get("con") in MA.IDEAS]
    assert len(solo) == 3
    agenda.IDEAS[:] = solo
    try:
        p.reloj = 10 * 60
        muelle = next(l for l in p.lugares.values() if l.mapa == "puerto_bravo" and l.get("a_mapa") == "mar")
        p.cambiar_mapa("puerto_bravo", muelle.x, muelle.y)
        assert ids() == {"alta_mar": muelle.id}
        p.cfg["mar_abierto"] = "no"
        assert not ids()
        p.cfg["mar_abierto"] = "normal"
        p.sis.piratas.entrar()
        p.j.piratas.encima = {"valor": 100, "golpe": "abordaje"}
        patio = p.lug("cz_patio")
        p.cambiar_mapa("cala_ceniza", patio.x, patio.y)
        assert ids() == {"botin": "cz_patio"}
    finally:
        agenda.configurar(p.datos)


def test_el_gasoleo_de_una_partida_guardada_fuera(mar):
    """Un barco que aparece ya en alta mar lleva gasóleo; si guardó con medio depósito, con ese medio."""
    p, v = mar.p, mar.p.j.veh
    assert p.gasta(v) and p.litros(v) == combustible.capacidad(v) > 0
    otro = p.crear_vehiculo("lancha", 4100, 3300, 0, None)
    otro.litros = 30.0
    assert p.gasta(otro) and p.litros(otro) == 30.0
