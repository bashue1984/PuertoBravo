"""Secuencias finitas de mundo real para los trucos integrados de diciembre."""
import copy
import math
from types import SimpleNamespace

import pygame

from juego import loteria, menus_juego, mochila, pecios, trucos_mundo as TM, universidad as U
from juego.entidades import Objeto
from juego.menus import Menu
from pruebas.test_182_trucos import _partida, _poner, _enemigo
from pruebas.test_181_estadio_universidad import _hasta_elegir
from pruebas.test_cheats import _calle_despejada


NUEVOS = ("robar_agresores", "robar_objetivo", "aire_infinito", "capacidad_ilimitada", "recoger_hallazgos",
          "detector_tesoro", "negocios_preferidos", "dia_marmota", "practicar_al_perder",
          "explorar_recintos_justicia", "detonar_vehiculo_al_tocar", "choque_explosivo",
          "helicopteros_ataque", "enemigos_priorizan_policia", "guerras_entre_bandas", "policias_rebeldes", "directos_portatiles",
          "ataques_manuales_libres", "pasos_manuales_libres", "armas_arrojadizas", "alcance_mapa", "nitro_infinito", "obstaculos_jugador", "misiones_continuas",
          "navegar_con_cualquiera", "sumergir_vehiculos", "vuelo_personal", "aterrizar_donde_sea")


def _finitos(p):
    assert all(math.isfinite(float(n)) for n in (*p.pos(), p.t, p.reloj, p.j.salud, p.j.dinero, p.aire))
    for v in p.vehiculos:
        assert all(math.isfinite(float(n)) for n in (v.x, v.y, v.vel, v.salud))
    assert len(p.vc_fuegos) <= 30
    assert len(p.vehiculos) < 100 and len(p.personas) < 100


def _recargar(robot, p):
    assert menus_juego.escribir_ranura(p, "7")
    datos = menus_juego.leer_ranura("7")
    assert datos is not None
    robot.app.empezar_partida(datos)
    return robot.p


def test_estres_opciones_guardado_repetido_red_y_maestro(robot):
    p = _partida(robot)
    assert not any(p.truco_guardado(k) for k in NUEVOS)
    _poner(p, *NUEVOS)
    for vuelta in range(4):
        p = _recargar(robot, p)
        assert all(p.truco_guardado(k) and p.truco(k) for k in NUEVOS)
        for estado in ("pendiente", "servidor", "amigos", "maestro"):
            p.app.enlace = object() if estado == "pendiente" else None
            p.en_servidor = estado == "servidor"
            p.red = SimpleNamespace(conectado=True) if estado == "amigos" else None
            p.cfg["permitir_trucos"] = estado != "maestro"
            assert not any(p.truco(k) for k in NUEVOS), estado
            assert all(p.truco_guardado(k) for k in NUEVOS)
        p.app.enlace, p.red, p.en_servidor = None, None, False
        p.cfg["permitir_trucos"] = True
        for k in NUEVOS:
            p.truco_alternar(k)
        robot.frames(12, mantener=(pygame.K_UP,), dt=.05)
        assert not any(p.truco(k) for k in NUEVOS)
        _poner(p, *NUEVOS)
        robot.frames(12, dt=.05)
        _finitos(p)


def test_estres_combates_contacto_fuego_pausa_y_recogida_en_vehiculos(robot):
    p = _partida(robot, invulnerable=True, fuego_amigo=True)
    # La protección de cualquier fuego sigue al vehículo ocupado, con su opción independiente.
    _poner(p, "robar_agresores", "robar_objetivo", "choque_explosivo", "vehiculo_indestructible", "capacidad_ilimitada", "recoger_todo",
           "aire_infinito", "recoger_hallazgos", "sin_busqueda", "espiritu_letal", "fuego_propagable", "velocidad_mundo")
    p.tru()["espiritu"] = 100
    _calle_despejada(p)
    p.objetos.clear()                           # no confundir dinero del mapa con el bolsillo que se está comprobando
    p.j.arma = "punos"
    ident = next(k for k, v in mochila.CATALOGO.items() if v.get("peso", 0) > 0)
    for vuelta in range(8):
        x, y = p.pos()
        q = _enemigo(p, x + 1, y, salud=200)
        q.dinero, q.tr_bolsillo, q.t_disparo = 17, {"dinero": 17, "objetos": [], "municion": 1}, 0
        saldo = p.j.dinero
        p.tru()["velocidad"] = 0
        hallazgo = Objeto("dinero", "Hallazgo con el reloj parado", x + 60, y)
        hallazgo.valor = 3
        p.objetos.append(hallazgo)
        p.aire = 1
        origen, reloj = p.pos(), p.reloj
        robot.frames(8, mantener=(pygame.K_UP,), dt=.05)
        assert p.reloj == reloj and not getattr(q, "tr_robo_tomado", False)
        assert math.dist(origen, p.pos()) > .5
        assert hallazgo not in p.objetos or getattr(hallazgo, "recogido", False)
        assert p.j.dinero == saldo + 3 and p.aire == 100
        saldo += 3
        p.tru()["velocidad"] = 100
        robot.frames(3, dt=.05)
        assert q.tr_robo_tomado and q.dinero == 0 and p.j.dinero == saldo + 17
        p.objetivo = q
        for intento in range(20):
            if q.muerto:
                break
            robot.tecla(pygame.K_SPACE)
            robot.frames(5, dt=.05)
        assert q.muerto
        assert p.j.dinero == saldo + 17
        assert p.moc_meter(ident, callar=True)
        x, y = p.pos()
        v = p.crear_vehiculo("sedan", x, y, 0)
        p._subir(v, False, callar=True)
        blanco = p.crear_vehiculo("sedan", x, y + 2, 0)
        v.vel, v.rumbo, v.t_choque = 8, 0, 0
        salud = v.salud
        robot.frames(1, mantener=(pygame.K_UP,), dt=.05)
        assert blanco not in p.vehiculos and v.salud == salud and p.j.veh is v
        p.salir_vehiculo(forzado=True)
        p.quitar_vehiculo(v)
        objeto = Objeto("dinero", "Hallazgo de prueba", x + 60, y)
        objeto.valor = 3
        p.objetos.append(objeto)
        antes = p.j.dinero
        robot.frames(12, dt=.05)
        assert objeto not in p.objetos or getattr(objeto, "recogido", False)
        assert p.j.dinero == antes + 3
        if vuelta % 2 == 0:
            TM.prender(p, x + 25, y, "fuego de prueba")
        _finitos(p)
    h = p.crear_vehiculo("helicoptero", *p.pos(), 0)
    p._subir(h, False, callar=True)
    p.app.vuelo_en_pruebas = True
    p.cfg["vuelo_real"] = True
    h.fase, h.alt = "vuelo", 8.0
    robot.frames(16, mantener=(pygame.K_UP,), dt=.05)
    assert p.j.veh is h
    for _ in range(100):
        if abs(h.vel) <= 3:
            break
        robot.frames(1, mantener=(pygame.K_DOWN,), dt=.05)
    robot.p.cfg["menu_bajar_vehiculo"] = False  # salida directa, sin la pregunta del inventario
    robot.tecla(pygame.K_f)
    for _ in range(300):
        if p.j.veh is None:
            break
        robot.frames(1, dt=.05)
    assert p.j.veh is None and h.fase == "tierra" and h.alt == 0, (h.fase, h.alt, h.vel)
    p.quitar_vehiculo(h)
    p.cambiar_mapa("mar", 1200.0, 800.0)
    robot.frames(2)
    v = p.crear_vehiculo("lancha", *p.pos(), 0)
    p._subir(v, False, callar=True)
    robot.frames(16, mantener=(pygame.K_UP,), dt=.05)
    assert p.j.veh is v
    for _ in range(100):
        if abs(v.vel) <= 3:
            break
        robot.frames(1, mantener=(pygame.K_DOWN,), dt=.05)
    robot.tecla(pygame.K_f)
    assert p.j.veh is None and p.nadando and p.mundo.tipo == "mar"
    p.quitar_vehiculo(v)
    esperados = {pe["id"] + ":" + c["id"] for pe in pecios.PECIOS if pe["mapa"] == "mar" for c in pe["cosas"]}
    assert esperados <= set(p.j.pecios)
    p.aire = 1
    robot.tecla(pygame.K_x)
    assert p.buceando and p.aire == 100
    robot.frames(80, mantener=(pygame.K_RIGHT,), dt=.05)
    assert p.buceando and p.aire == 100
    # El guardado de serie rescata en una isla a quien carga nadando en el mar;
    # sus casetes nuevos pagan dinero legítimo. Guardamos a bordo para medir
    # solo que los mismos pecios no se vuelvan a cobrar al cargar el mismo mar.
    v = p.crear_vehiculo("lancha", *p.pos(), 0)
    p._subir(v, False, callar=True)
    bolsillo = copy.deepcopy(p.j.mochila)
    saldo = p.j.dinero
    p = _recargar(robot, p)
    robot.frames(12, dt=.05)
    assert p.j.mochila == bolsillo and p.j.dinero == saldo and esperados <= set(p.j.pecios)
    _finitos(p)


def test_estres_marmota_24_vueltas_clase_examen_real_y_loteria(robot):
    p = _partida(robot)
    _poner(p, "dia_marmota", "estudiar_sin_espera", "practicar_al_perder")
    p.j.dinero, p.j.ciudadania = 100000, 100
    p.reloj = 20 * 60
    fecha, azar = p.dia, copy.deepcopy(p.dia_azar)
    numero = loteria.premiado(p, fecha)
    lugar = next(l for l in p.lugares.values() if l.tipo == "loteria")
    assert loteria.comprar(p, numero, lugar)
    p.pasar_horas(8)
    premio, _ = loteria.comprobar(p, lugar, hablar=False)
    assert premio > 0
    bote = copy.deepcopy(p.j.lot_botes)
    for vuelta in range(24):
        p.pasar_horas(24, dormir=vuelta % 3 == 0)
        robot.frames(2, dt=.05)
        assert p.dia == fecha and p.dia_azar == azar
        assert loteria.premiado(p, fecha) == numero and p.j.lot_botes == bote
        assert loteria.comprobar(p, lugar, hablar=False) == (0, 0)
    titulo = next(t for t in p.datos["titulos"] if not t.get("requiere"))
    p.hon_estudiar(titulo)
    assert p.j.titulos[titulo["id"]]["s"] == 1 and p.dia == fecha
    c = U.carrera("grado_turismo")
    p.uni_matricular(c)
    p.uni_pagar(c)
    pr = p.uni_prog(c["id"])
    pr.update(clases=c["clases"], prep=100, beca=True)
    l = p.lugares["sl_universidad"]
    for ganar in (False, True):
        U.examen(p, l, c)
        for _ in range(20):
            cima = _hasta_elegir(robot)
            if not isinstance(cima, Menu) or not cima.titulo.startswith("Pregunta"):
                break
            q = next(x for x in c["preguntas"] if x["pregunta"] in cima.titulo)
            cima.i = (next(k for k, o in enumerate(cima.opciones) if o.texto == q["opciones"][q["correcta"]])
                      if ganar else len(cima.opciones) - 1)
            robot.tecla(pygame.K_RETURN)
            robot.frames(1)
        assert p.dia == fecha
        if not ganar:
            assert pr["asig"] == 0 and pr["prep"] == 100 and pr["beca"] and pr["suspenso"] < 0
        else:
            assert pr["asig"] == 1 and pr["notas"] == [10.0]
    assert p.tru()["resultados_juegos"]["examen_" + c["id"]] == {"practicas": 1, "victorias": 1}
    p = _recargar(robot, p)
    p.pasar_horas(24)
    assert p.dia == fecha and p.j.lot_botes == bote
    _finitos(p)
