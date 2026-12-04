"""Aire, recipientes y recogida: caminos reales, guardado y límites locales."""
from types import SimpleNamespace

import pygame
import pytest

from juego import compra, limpieza, menus_extra, menus_juego, mochila, pecios
from juego import trucos_supervivencia as S
from juego.pantallas import BuscaTesoro


NUEVOS = ("aire_infinito", "capacidad_ilimitada", "recoger_hallazgos", "detector_tesoro")


def partida(robot, *ids):
    p = robot.nueva_partida()
    for k, v in dict(permitir_trucos=True, sucesos=False, patrullas_calle=False,
                     ambulancias=False, charla_peatones="nada", limpieza_agua=True).items():
        p.cfg[k] = v
    p.personas = []
    p.t_evento = p.t_poblar = 1e9
    for ident in ids:
        p.truco_alternar(ident)
        assert p.truco(ident), ident
    return p


def elegir(robot, inicio):
    menu = robot.app.pila[-1]
    menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto.startswith(inicio))
    robot.tecla(pygame.K_RETURN)


def test_supervivencia_opciones_separadas_apagadas_y_locales(robot):
    p = partida(robot)
    assert not any(p.truco(i) for i in NUEVOS)
    for ident in NUEVOS:
        p.truco_alternar(ident)
        assert S.activo(p, ident)
    for modo in ("pendiente", "servidor", "amigos", "maestro"):
        p.app.enlace = object() if modo == "pendiente" else None
        p.en_servidor = modo == "servidor"
        p.red = SimpleNamespace(conectado=True) if modo == "amigos" else None
        p.cfg["permitir_trucos"] = modo != "maestro"
        assert not any(S.activo(p, i) for i in NUEVOS), modo
        assert all(p.truco_guardado(i) for i in NUEVOS)
    p.app.enlace, p.red, p.en_servidor = None, None, False
    p.cfg["permitir_trucos"] = True
    assert all(S.activo(p, i) for i in NUEVOS)


def test_sin_necesidades_actualiza_al_poner_y_sin_esperar_minuto(robot):
    p = partida(robot)
    p.cfg["vida_realista"] = True
    p.j.hambre, p.j.sed, p.j.sueno, p.j.suciedad = 99, 98, 97, 12
    p.truco_alternar("sin_necesidades")
    assert p.j.hambre == p.j.sed == p.j.sueno == 0
    p.j.hambre = p.j.sed = p.j.sueno = 100
    assert p.mod_necesidades() == 1 and p.mod_punteria_necesidades() == 0
    assert "sin hambre, sin sed y sin sueño" in p.necesidades_txt()
    salud = p.j.salud
    p.pasar_necesidades(300)
    assert p.j.hambre == p.j.sed == p.j.sueno == 0 and p.j.salud == salud
    assert p.j.suciedad > 12
    p.truco_alternar("sin_necesidades")
    p.pasar_necesidades(60)
    assert p.j.hambre > 0 and p.j.sed > 0 and p.j.sueno > 0
    p.cfg["vida_realista"] = False
    p.truco_alternar("sin_necesidades")
    p.j.hambre, p.j.sed, p.j.sueno = 23, 34, 45
    S.necesidades(p)
    assert (p.j.hambre, p.j.sed, p.j.sueno) == (23, 34, 45)


@pytest.mark.parametrize("equipo", (False, True))
def test_aire_real_en_agua_con_y_sin_botellas_y_apagado(robot, equipo):
    p = partida(robot, "aire_infinito")
    p.cambiar_mapa("mar", 1200.0, 800.0)
    robot.frames(2)
    p.j.equipo_buceo = equipo
    p.aire = 1.0
    robot.tecla(pygame.K_x)
    assert p.buceando and p.aire == 100
    aguante = p.aguante
    robot.frames(60, mantener=(pygame.K_RIGHT,))
    assert p.aire == 100 and p.buceando and p.aguante < aguante
    if equipo:
        assert p._canal_propulsor is not None
    p.truco_alternar("aire_infinito")
    robot.frames(30)
    assert p.aire < 100


def test_aire_de_busqueda_no_es_bateria_del_detector(robot):
    p = partida(robot, "aire_infinito")
    buceo = BuscaTesoro(robot.app, p, True)
    robot.app.abrir(buceo)
    buceo.empezado = True
    buceo.actualizar(100)
    assert buceo.tiempo == 45 and not buceo.terminado
    buceo.tecla(SimpleNamespace(key=pygame.K_ESCAPE))
    detector = BuscaTesoro(robot.app, p, False)
    robot.app.abrir(detector)
    detector.empezado = True
    detector.actualizar(46)
    assert detector.terminado and p.j.stats.get("tesoros", 0) == 0


def test_capacidad_mochila_objeto_grande_y_mercancia_sin_tope(robot, monkeypatch):
    p = partida(robot, "capacidad_ilimitada")
    monkeypatch.setitem(mochila.CATALOGO, "prueba_grande", dict(id="prueba_grande", nombre="un bulto grande", peso=2500, valor=1, donde=[]))
    modelo = next(k for k, m in p.modelos.items() if not m.get("barco") and not m.get("vuela"))
    v = p.crear_vehiculo(modelo, p.j.x, p.j.y, 0, None)
    p._subir(v, False, callar=True)
    assert p.moc_meter("prueba_grande")
    p.j.sustancias["prueba"] = 800
    assert p.hueco_mercancia(2000) >= 2000 and p.moc_libre() >= 2500
    assert "sin límite" in p.moc_txt() and p.j.veh is v
    p.truco_alternar("capacidad_ilimitada")
    assert not p.moc_meter("prueba_grande", callar=True)
    assert len(p.j.mochila) == 1 and p.j.sustancias["prueba"] == 800
    assert p.hueco_mercancia(2000) == 0


def test_capacidad_compra_cesta_despensa_nevera_y_guardado(robot):
    p = partida(robot, "capacidad_ilimitada")
    casa = p.lugares["casa_abuela"]
    tienda = next(l for l in p.lugares.values() if l.tipo == "tienda")
    p.j.dinero = 100000
    # La cantidad cabe de una vez; no existe un nuevo tope fijo oculto.
    assert p.comprar_productos(tienda, {"arroz": 1001, "leche": 1001})
    assert p._total(p.encima()) == 2002
    assert p.guardar_compra(casa) == (2002, 0)
    assert p._total(p.de_sitio(casa, "nevera")) == 1001
    assert p._total(p.de_sitio(casa, "despensa")) == 1001
    ajena = SimpleNamespace(id="no_es_tuya", tipo="casa")
    assert p.sitio_capacidad(ajena, "despensa", 9999) == compra.AJ.entero("capacidad_despensa")
    interior = compra.Tienda(p, tienda)
    prod = next(pr for _, productos in interior.surtido for pr in productos if not p.agotado(tienda, pr))
    for _ in range(31):
        assert interior.coger(prod)
    assert interior.n_cesta() == 31
    assert menus_juego.escribir_ranura(p, "8")
    robot.app.empezar_partida(menus_juego.leer_ranura("8"))
    q = robot.app.partida
    assert q.truco("capacidad_ilimitada")
    assert q._total(q.despensa(q.lugares[casa.id])) == 2002
    q.truco_alternar("capacidad_ilimitada")
    assert q.sitio_cabe(q.lugares[casa.id], "nevera") == 0
    assert q._total(q.despensa(q.lugares[casa.id])) == 2002


def test_capacidad_bolsa_basura_sigue_depositando_una_vez(robot):
    p = partida(robot, "capacidad_ilimitada")
    pez = next(x for x in p.datos["peces"] if x.get("basura"))
    ps = dict(mapa=p.mundo.id, agua="mar", x=p.j.x, y=p.j.y)
    for _ in range(limpieza.AJ.entero("bolsa_max") + 20):
        assert p.limpieza_pescada(pez, ps)
    n = len(p.limpieza_estado()["bolsa"])
    assert n > limpieza.AJ.entero("bolsa_max")
    p.truco_alternar("capacidad_ilimitada")
    p.limpieza_pescada(pez, ps)
    assert len(p.limpieza_estado()["bolsa"]) == n
    antes = p.j.dinero
    esperado = p.limpieza_euros_bolsa()
    p.limpieza_vaciar_bolsa(True)
    assert p.j.dinero == antes + esperado and not p.limpieza_estado()["bolsa"]
    p.limpieza_vaciar_bolsa(True)
    assert p.j.dinero == antes + esperado


def test_pecios_desde_cualquier_vehiculo_un_solo_premio_y_mapa(robot):
    p = partida(robot, "recoger_hallazgos", "capacidad_ilimitada")
    S.recoger_pecios(p)
    assert not p.j.pecios  # Ningún pecio del mar se recoge desde la ciudad.
    p.cambiar_mapa("mar", 1200.0, 800.0)
    v = p.crear_vehiculo("lancha", p.j.x, p.j.y, 0, None)
    p._subir(v, False, callar=True)
    recibos = {pe["id"] + ":" + c["id"] for pe in pecios.PECIOS if pe["mapa"] == p.mundo.id for c in pe["cosas"]}
    dinero = sum(c["euros"] for pe in pecios.PECIOS if pe["mapa"] == p.mundo.id for c in pe["cosas"])
    antes = p.j.dinero
    robot.frames(20)
    assert set(p.j.pecios) == recibos and p.j.dinero == antes + dinero
    assert p.j.veh is v and not p.j.equipo_buceo
    objetos = list(p.j.mochila)
    robot.frames(30)
    assert p.j.dinero == antes + dinero and p.j.mochila == objetos
    assert menus_juego.escribir_ranura(p, "8")
    robot.app.empezar_partida(menus_juego.leer_ranura("8"))
    q = robot.app.partida
    antes = q.j.dinero
    S.recoger_pecios(q)
    assert set(q.j.pecios) == recibos and q.j.dinero == antes


def test_pecio_lleno_no_pierde_hallazgo_y_red_no_lo_recoge(robot):
    p = partida(robot, "recoger_hallazgos")
    p.cambiar_mapa("mar", 1200.0, 800.0)
    ident = next(iter(mochila.CATALOGO))
    while p.moc_meter(ident, callar=True):
        pass
    pe = next(pe for pe in pecios.PECIOS if pe["mapa"] == "mar")
    cosas = [c for c in pe["cosas"] if c["objeto"]]
    S.recoger_pecios(p)
    assert all(pe["id"] + ":" + c["id"] not in p.j.pecios for c in cosas)
    p.j.mochila.clear()
    p.app.enlace = object()
    antes = list(p.j.pecios)
    S.recoger_pecios(p)
    assert p.j.pecios == antes
    p.app.enlace = None
    p.truco_alternar("capacidad_ilimitada")
    S.recoger_pecios(p)
    assert all(pe["id"] + ":" + c["id"] in p.j.pecios for c in cosas)


@pytest.mark.parametrize("pagado", (False, True))
def test_recoger_basura_lejana_fondo_y_superficie_con_recompensa_real(robot, pagado):
    p = partida(robot)
    p.cambiar_mapa("mar", 1300.0, 1400.0)
    robot.frames(2)
    v = p.crear_vehiculo("lancha", p.j.x, p.j.y, 0, None)
    p._subir(v, False, callar=True)
    z = next(z for z in limpieza.ZONAS if z["id"] == "bahia_cala")
    p.empezar_limpieza(z, pagado)
    t = p.trabajo
    total = len(t["piezas"])
    assert any(q["fondo"] for q in t["piezas"])
    for q in t["piezas"]:
        q["x"], q["y"] = v.x + 200, v.y + 200
    robot.frames(1)
    assert len(t["piezas"]) == total
    dinero, civismo = p.j.dinero, p.j.ciudadania
    p.truco_alternar("recoger_hallazgos")
    # Los pecios no afectan a la comparación de la paga de este trabajo.
    p.j.pecios = [pe["id"] + ":" + c["id"] for pe in pecios.PECIOS for c in pe["cosas"]]
    robot.frames(1)
    assert p.trabajo is None and t["n"] == total and not t["piezas"]
    assert p.j.veh is v and p.limpieza_estado()["rondas"] == 1
    if pagado:
        assert p.j.dinero == dinero + t["ganado"] and p.j.stats["serv_limpieza"] == 1
    else:
        assert p.j.dinero == dinero and p.j.ciudadania > civismo
    antes = p.j.dinero
    robot.frames(3)
    assert p.j.dinero == antes and p.limpieza_estado()["rondas"] == 1


def test_detector_automatico_paga_limite_diario_y_no_duplica(robot):
    p = partida(robot, "detector_tesoro")
    lugar = next(l for l in p.lugares.values() if l.tipo == "tesoro" and p.mapas[l.mapa].tipo != "mar")
    p.cambiar_mapa(lugar.mapa, lugar.x, lugar.y)
    p.j.dinero = 10000
    for n in range(3):
        menus_extra.tesoro(p, lugar)
        antes = p.j.dinero
        elegir(robot, "Alquilar")
        bt = robot.app.pila[-1]
        assert isinstance(bt, BuscaTesoro)
        assert p.j.dinero == antes - p.precio("tesoro_alquiler", 25)
        robot.frames(1)
        assert bt.terminado and p.j.stats["tesoros"] == n + 1
        premio = p.j.dinero
        bt.actualizar(1)
        bt._fin(True, "")
        bt.tecla(SimpleNamespace(key=pygame.K_RETURN))
        assert p.j.dinero == premio and p.j.stats["tesoros"] == n + 1
    menus_extra.tesoro(p, lugar)
    antes = p.j.dinero
    elegir(robot, "Alquilar")
    assert not isinstance(robot.app.pila[-1], BuscaTesoro)
    assert p.j.dinero == antes and p.j.stats["tesoros"] == 3


def test_detector_apagado_y_pendiente_no_regala_premio(robot):
    p = partida(robot)
    bt = BuscaTesoro(robot.app, p, False)
    robot.app.abrir(bt)
    bt.actualizar(1)
    assert not bt.terminado
    p.truco_alternar("detector_tesoro")
    p.app.enlace = object()
    bt.actualizar(1)
    assert not bt.terminado and p.j.stats.get("tesoros", 0) == 0
    p.app.enlace = None
    bt.actualizar(1)
    assert bt.terminado and p.j.stats["tesoros"] == 1
