"""Viajes entre mapas, mar, pesca, comercios, guardado y trabajos."""
import math
import random

import pygame
import pytest

import ayudas
from juego import menus_juego, vidas_epocas as V
from juego.menus import Dialogo, Menu


@pytest.fixture(autouse=True)
def _llegar_al_momento(app):
    """Estas pruebas miden los viajes entre mapas, no el trayecto que se oye: se llega al momento, como con la opción
    de los viajes con trayecto apagada."""
    ayudas.camino_corto(app)


def _elegir(robot, texto):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu), robot.dicho()
    for k, o in enumerate(m.opciones):
        if texto.lower() in o.texto.lower():
            m.i = k
            robot.tecla(pygame.K_RETURN)
            return
    raise AssertionError(f"no hay opción «{texto}» en {[o.texto for o in m.opciones]}")


def _tecla_salida(p, cima):
    # En un local con plano, Escape alterna entre la sala y su lista de puntos.
    # La ruta entra sin caminar: solo pulsamos Intro si lo que hay junto al jugador es la puerta.
    if cima is getattr(p, "_combate_interior", None) and cima.plano is not None:
        plano = cima.plano
        punto = plano.cerca(*cima.xy, plano.datos["radio_interaccion"])
        if punto and punto["tipo"] == "salida":
            return pygame.K_RETURN
    return pygame.K_ESCAPE


def _cerrar_menus(robot, origen):
    """Salir por teclado, sin quitar pantallas de la pila ni confirmar decisiones obligatorias."""
    p = robot.p
    recorrido = []
    for _ in range(30):
        if not robot.app.pila or robot.p is not p or p is None:
            break
        cima = robot.app.pila[-1]
        if cima is p:
            return
        tecla = _tecla_salida(p, cima)
        nombre = type(cima).__name__
        if isinstance(cima, Menu):
            nombre += f"({cima.titulo!r}, escapable={cima.escapable})"
        recorrido.append(f"{nombre} [Intro]" if tecla == pygame.K_RETURN else f"{nombre} [Escape]")
        robot.tecla(tecla)
    if p is not None and robot.p is p and robot.app.pila and robot.app.pila[-1] is p:
        return
    pila = [type(s).__name__ for s in robot.app.pila]
    pytest.fail(f"No se pudo volver a la partida desde {origen} tras {len(recorrido)} pulsaciones. "
                f"Pila: {pila}. Últimos pasos: {recorrido[-6:]}. Voz: {robot.dicho()[-400:]}")


def test_cierre_por_puerta_fisica_y_limite_ante_decision(robot):
    p = ayudas.partida(robot, horarios="nada", vida_realista=False)
    p.reloj = 12 * 60
    l = p.lugares["tienda_paco"]
    if l.mapa != p.mundo.id:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    menus_juego.lugar(p, l)
    _elegir(robot, "Paseo libre dentro del edificio")
    sala = robot.app.pila[-1]
    assert sala is p._combate_interior and sala.xy == sala.plano.entrada
    robot.tecla(pygame.K_ESCAPE)
    assert isinstance(robot.app.pila[-1], Menu)
    _cerrar_menus(robot, l.id)
    assert robot.app.pila[-1] is p and p._combate_interior is None
    decision = Menu(robot.app, "Decisión pendiente", [], escapable=False)
    robot.app.abrir(decision)
    with pytest.raises(pytest.fail.Exception, match="Decisión pendiente"):
        _cerrar_menus(robot, "menú obligatorio")
    assert robot.app.pila[-1] is decision


def test_datos_coherentes(app):
    lugares = {l.id: l for m in app.mapas.values() for l in m.lugares_todos.values()}
    assert len(app.mapas) >= 9 and len(lugares) >= 245
    modelos = {v["id"] for v in app.datos["vehiculos"]}
    armas = {a["id"] for a in app.datos["armas"]}
    sonidos = app.mez.sonidos
    for m in app.mapas.values():
        for l in m.lugares_todos.values():
            assert l.sonido in sonidos, (l.id, l.sonido)
            if m.tipo != "mar":
                assert m.transitable(l.x, l.y), l.id
            if l.get("a_lugar"):
                assert l.get("a_lugar") in lugares, l.id
            if l.get("a_mapa"):
                assert l.get("a_mapa") in app.mapas, l.id
            if l.get("vehiculo"):
                assert l.get("vehiculo") in modelos, l.id
        for b in m.barrios:
            assert b["ambiente"] in sonidos, b["id"]
            for v in b["vehiculos"]:
                assert v in modelos, (b["id"], v)
        for x, y in m.casetes:
            assert m.superficie(x, y) not in ("pared", "fuera", "arena") or m.tipo != "mar", (m.id, x, y)
    for v in app.datos["vehiculos"]:
        assert v["motor"] in sonidos, v["id"]
        for k in ("claxon", "sirena"):
            assert v.get(k, "claxon") in sonidos, v["id"]
    for a in app.datos["armas"]:
        assert a["sonido"] in sonidos, a["id"]
    ids = set()
    for mi in app.datos["misiones"]:
        assert mi["id"] not in ids
        ids.add(mi["id"])
        assert mi["lugar"] in lugares, mi["id"]
        for paso in mi["pasos"]:
            if "lugar" in paso:
                assert paso["lugar"] in lugares, (mi["id"], paso["lugar"])
            if "modelo" in paso:
                assert paso["modelo"] in modelos, mi["id"]
            if "arma" in paso:
                assert paso["arma"] in armas, mi["id"]
            for g in paso.get("enemigos", []):
                if g.get("clase") and "arma" not in g:            # un grupo de un tipo de enemigo: lleva el arma de su tipo
                    from juego import gente
                    assert g["clase"] in gente.TIPOS and gente.enemigo(g)["arma"] in armas, (mi["id"], g["clase"])
                else:
                    assert g["arma"] in armas, mi["id"]
        r = mi.get("recompensa", {})
        assert r.get("arma", "punos") in armas
    for mi in app.datos["misiones"]:
        for r in mi.get("requiere", []):
            assert r in ids, (mi["id"], r)
    for c in app.datos["carreras"]:
        assert c["mapa"] in app.mapas


def test_carretera_autobus_y_mar(robot):
    p = robot.nueva_partida()
    # En la carretera se gira en los cruces y en el mar se mantiene el timón a babor.
    # Con brújula soltar izquierda no reanudaría la flecha arriba que ya estaba pulsada.
    p.cfg["conduccion"] = "asistida"
    p.cfg["movimiento_vehiculo"] = p.cfg["movimiento_agua"] = "giro"
    p.cfg["piloto_gps"] = False
    j = p.j
    j.dinero = 100000
    # en coche por la carretera a Villaseca
    s = p.lugares["salida_norte"]
    x, y, d = p.mundo.plaza_junto_a(s)
    v = p.crear_vehiculo("sedan", x, y, d, None)
    j.x, j.y = p.mundo.punto_libre(x + 2, y + 2)
    robot.tecla(pygame.K_f)
    assert j.veh is v
    robot.frames(10)
    robot.tecla(pygame.K_RETURN)
    _elegir(robot, "Tomar la carretera")
    assert p.mundo.id == "villaseca" and j.veh is v and p.modo_asistido()
    robot.frames(120, mantener=(pygame.K_UP,))
    assert v.vel > 3
    # autobús a San Lucero
    robot.frames(60, mantener=(pygame.K_DOWN,))
    v.vel = 0
    robot.tecla(pygame.K_f)
    e = p.lugares["vs_estacion"]
    j.x, j.y = e.x, e.y
    robot.frames(15)
    robot.tecla(pygame.K_RETURN)
    _elegir(robot, "San Lucero")
    assert p.mundo.id == "san_lucero" and j.veh is None
    # GPS a un lugar de otra localidad
    p.gps_a_lugar(p.lugares["cb_taberna"])
    assert p.gps and p.gps.get("final") == "cb_taberna"
    # al mar desde el puerto deportivo
    emb = p.lugares["sl_embarcadero"]
    j.x, j.y = emb.x, emb.y
    robot.frames(15)
    robot.tecla(pygame.K_RETURN)
    _elegir(robot, "Alquilar")
    assert p.mundo.id == "mar" and j.veh is not None and j.veh.modelo.get("barco")
    x0, y0, rumbo = j.veh.x, j.veh.y, j.veh.rumbo
    robot.frames(30, mantener=(pygame.K_UP, pygame.K_LEFT))
    assert j.veh.rumbo != rumbo and j.veh.vel > 0
    robot.frames(170, mantener=(pygame.K_UP,))
    assert math.hypot(j.veh.x - x0, j.veh.y - y0) > 30
    for k in (pygame.K_c, pygame.K_TAB, pygame.K_g, pygame.K_v, pygame.K_l):
        robot.tecla(k)
        robot.frames(2)
    _cerrar_menus(robot, "exploración en el mar")
    # pesca
    j.veh.vel = 0
    robot.tecla(pygame.K_p)
    assert p.pesca
    for _ in range(600):
        robot.frames(1)
        if p.pesca and p.pesca["fase"] == "pica":
            robot.tecla(pygame.K_SPACE)
            break
    assert not p.pesca
    # guardar en el mar y volver a cargar a bordo
    assert menus_juego.escribir_ranura(p, "1")
    robot.app.empezar_partida(menus_juego.leer_ranura("1"))
    p = robot.p
    j = p.j
    assert p.mundo.id == "mar" and j.veh is not None
    # atracar en Isla Tortuga
    mu = p.lugares["mar_isla"]
    j.veh.x, j.veh.y = mu.x, mu.y + 14
    j.veh.vel = 0
    robot.frames(15)
    robot.tecla(pygame.K_RETURN)
    _elegir(robot, "Atracar")
    assert p.mundo.id == "isla_tortuga" and j.veh is None
    robot.frames(120, mantener=(pygame.K_UP,))
    assert "Isla Tortuga" in " ".join(robot.app.voz.registro[-60:])


def test_guardia_del_hospital_permite_seguir_y_salir_por_teclado(robot):
    p = ayudas.partida(robot, horarios="nada", rescates_graves="normal", suenos_noche="no")
    p.reloj = 11 * 60
    l = p.lugares["hospital"]
    p.teletransportar(l.x, l.y)
    menus_juego.lugar(p, l)
    antes = p.j.emergencias.rescates
    ayudas.elegir(robot, "Hacer una guardia de emergencias")
    escena = p.app.pila[-1]
    assert escena is not p and not isinstance(escena, Menu)
    robot.tecla(pygame.K_ESCAPE)
    pausa = p.app.pila[-1]
    assert isinstance(pausa, Menu) and not pausa.escapable
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is pausa and p.j.emergencias.rescates == antes
    ayudas.elegir(robot, "Seguir en el rescate")
    assert p.app.pila[-1] is escena
    robot.tecla(pygame.K_ESCAPE)
    ayudas.elegir(robot, "Salir ya")
    assert escena.hecho and p.app.pila[-1] is p and p.j.emergencias.rescates == antes + 1


def test_comercios(robot, azar_fijo):
    p = robot.nueva_partida()
    p.cfg["armas_categorias"] = False                       # la armería, todo en una lista: la prueba compra lo que ve
    j = p.j
    j.dinero = 500000
    p.completadas.append("m05")
    # La ruta comprueba servicios, no horarios. Comprar por nombre antes del barrido:
    # el astillero y las familias de vehículos también tienen entradas en este menú.
    p.cfg["horarios"] = "nada"
    # Descansar puede programar un sueño para la siguiente visita. Probar los comercios
    # con sus clientes, sin que una escena aleatoria sustituya al menú del local.
    p.cfg["suenos_noche"] = "no"
    p.cfg["sucesos"] = False
    # La guardia hospitalaria abre su propia escena y exige decidir si se abandona.
    # Sus dos salidas se prueban arriba con la guardia activada.
    p.cfg["rescates_graves"] = "no"
    tienda = p.lugares["nautica_pb"]
    p.teletransportar(tienda.x, tienda.y)
    menus_juego.lugar(p, tienda)
    modelo = p.modelos["lancha"]
    efectivo, cantidad = j.dinero, len(j.barcos)
    ayudas.elegir(robot, modelo["nombre"] + ":")
    assert j.dinero == efectivo - modelo["precio"] and len(j.barcos) == cantidad + 1
    assert j.barcos[-1]["modelo"] == modelo["id"] and j.barcos[-1]["en"] == tienda.get("embarcadero")
    _cerrar_menus(robot, tienda.id)
    taberna = p.lugares["taberna_puerto"]
    p.teletransportar(taberna.x, taberna.y)
    menus_juego.lugar(p, taberna)
    ayudas.elegir(robot, "Contratar un guardaespaldas")
    assert any(e.tipo == "aliado" and not e.muerto for e in p.personas)
    _cerrar_menus(robot, taberna.id)
    # Reservar los servicios comprobados antes de que el resto de catálogos agote el efectivo.
    vistos = set()
    prioridad = {"gimnasio": 0, "taberna": 1, "armeria": 2, "nautica": 3}

    def verificar_amarre(lugar):
        # El cambio de protagonista no entrega el barco del presente al personaje de 1929.
        barcos = j.barcos
        if V.epoca(p) == V.PASADO:
            barcos = V.actual(p)["perfiles"][V.PRESENTE]["barcos"]
            assert not any(b.get("en") == tienda.get("embarcadero") for b in j.barcos)
        assert any(b.get("modelo") == modelo["id"] and b.get("en") == tienda.get("embarcadero")
                   for b in barcos), (lugar, p.mundo.id, robot.dicho()[-450:])

    for l in sorted(p.lugares.values(), key=lambda l: (V.epoca(p, l.mapa) == V.PASADO, prioridad.get(l.tipo, 4))):
        if l.tipo in vistos or l.tipo in ("salida", "muelle", "embarcadero", "estacion", "pesca", "carrera", "taller", "desguace"):
            continue
        vistos.add(l.tipo)
        if l.mapa != p.mundo.id:
            if p.mapas[l.mapa].tipo == "mar":
                continue
            p.cambiar_mapa(l.mapa, l.x, l.y)
        j.x, j.y = l.x, l.y
        robot.frames(12)
        robot.tecla(pygame.K_RETURN)
        cima = robot.app.pila[-1]
        if isinstance(cima, Menu):
            for k in range(len(cima.opciones)):
                if robot.app.pila[-1] is not cima or k >= len(cima.opciones):
                    break
                cima.i = k
                texto = cima.opciones[k].texto.lower()
                if any(q in texto for q in ("atracar", "guardar la partida", "despedir", "tablón", "boxeo", "galería", "encargo", "memoria", "caseta", "detector", "bucear", "dejar a")):
                    continue
                robot.tecla(pygame.K_RETURN)
                robot.frames(2)
                probados = set()
                for _ in range(12):
                    sub = robot.app.pila[-1]
                    if sub is cima or sub is p:
                        break
                    if isinstance(sub, Menu) and sub.opciones and sub.opciones[0].accion and id(sub) not in probados:
                        probados.add(id(sub))
                        sub.i = 0
                        robot.tecla(pygame.K_RETURN)
                    else:
                        robot.tecla(_tecla_salida(p, sub))
                verificar_amarre(l.id)
        _cerrar_menus(robot, f"{l.mapa}/{l.id} ({l.tipo})")
        robot.frames(5)
        verificar_amarre(l.id)
        if l.tipo == "taberna":
            # Los escoltas se comprueban al contratarlos. No cruzan al otro cuerpo.
            assert any(e.tipo == "aliado" for e in p.personas)
    if V.epoca(p) == V.PASADO:
        p.cambiar_mapa(tienda.mapa, tienda.x, tienda.y)
    assert V.epoca(p) == V.PRESENTE
    verificar_amarre(tienda.id)
    assert {"casa", "armeria", "banco", "gimnasio", "taberna", "casino", "concesionario", "nautica"} <= vistos
    assert j.salud_max > 100 and j.barcos and len(j.armas) > 3


def test_trabajos_y_explosivos(robot):
    p = robot.nueva_partida()
    p.cfg["ambulancia_camilla"] = False                          # aquí, el trabajo de siempre: la camilla con la X y el bombero
    p.cfg["bomberos_manguera"] = False                           # que apaga su fuego tienen sus pruebas en test_183_foro_c.py
    j = p.j
    for modelo in ("taxi", "ambulancia", "autobus", "patrulla", "camion"):
        if j.veh:
            v = j.veh
            p.salir_vehiculo(forzado=True)
            p.quitar_vehiculo(v)
        p._fin_persecucion()
        if p.mundo.id != "puerto_bravo":
            l = p.lugares["hospital"]
            p.cambiar_mapa("puerto_bravo", l.x, l.y)
        x, y, d = p.mundo.plaza_junto_a(p.lugares["hospital"])
        v = p.crear_vehiculo(modelo, x, y, d, None)
        v.propio = True
        p._subir(v, False)
        robot.tecla(pygame.K_j)
        assert p.trabajo and p.trabajo["tipo"] == v.modelo["trabajo"], robot.dicho()
        for _ in range(6):
            t = p.trabajo
            if not t:
                break
            if t["tipo"] == "vigilante":
                robot.frames(5)
                p.danar_vehiculo(t["objetivo"], 9999)
                robot.frames(40)
            else:
                l = t["lugar"]
                if l.mapa != p.mundo.id:
                    m = p.mapas[l.mapa]
                    x, y, d = m.plaza_junto_a(l)
                    p.cambiar_mapa(l.mapa, x, y, d * 90.0)
                x, y, d = p.mundo.plaza_junto_a(l)
                v.x, v.y, v.vel = x, y, 0.0
                robot.frames(5)
        assert p.trabajo and p.trabajo["hechas"] >= 2, (modelo, robot.dicho())
        robot.tecla(pygame.K_j)
        assert p.trabajo is None
    # explosivos
    v = j.veh
    p.salir_vehiculo(forzado=True)
    p.dar_arma("granada", 3)
    from juego.entidades import Persona
    e = Persona("enemigo", j.x + 15, j.y, "Diana")
    e.hostil = True
    e.salud = 50
    p.personas.append(e)
    robot.tecla(pygame.K_q)
    robot.tecla(pygame.K_SPACE)
    robot.frames(60)
    assert e.muerto
    robot.tecla(pygame.K_i)
    assert isinstance(robot.app.pila[-1], Menu)


def test_mono_ampliado(robot):
    p = robot.nueva_partida()
    rng = random.Random(11)
    p.j.dinero = 50000
    p.completadas.append("m05")
    teclas = [pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_f, pygame.K_RETURN, pygame.K_SPACE,
              pygame.K_q, pygame.K_TAB, pygame.K_b, pygame.K_c, pygame.K_m, pygame.K_l, pygame.K_ESCAPE, pygame.K_r,
              pygame.K_u, pygame.K_h, pygame.K_j, pygame.K_1, pygame.K_4, pygame.K_z, pygame.K_x, pygame.K_g, pygame.K_p,
              pygame.K_e, pygame.K_i, pygame.K_F2, pygame.K_a, pygame.K_d, pygame.K_w, pygame.K_s, pygame.K_y, pygame.K_o,
              pygame.K_n, pygame.K_COMMA, pygame.K_LCTRL, pygame.K_v, pygame.K_UP, pygame.K_UP, pygame.K_RETURN]
    lugares = [l for l in p.lugares.values()]
    for n in range(5000):
        p = robot.p
        if p is None or not robot.app.activo:
            break
        if n % 250 == 0 and robot.app.pila[-1] is p:
            l = rng.choice(lugares)
            m = p.mapas[l.mapa]
            if p.j.veh:
                v = p.j.veh
                p.salir_vehiculo(forzado=True)
                p.quitar_vehiculo(v)
            p.cambiar_mapa(l.mapa, l.x, l.y)
            if m.tipo == "mar":
                v = p.crear_vehiculo("lancha", *m.punto_libre(l.x, l.y - 15), 0, None)
                p._subir(v, False, callar=True)
            elif rng.random() < 0.5:
                x, y, d = m.plaza_junto_a(l)
                v = p.crear_vehiculo(rng.choice(["sedan", "taxi", "camion", "moto"]), x, y, d, None)
                p.j.x, p.j.y = m.punto_libre(x + 2, y + 2)
                p._subir(v, False, callar=True)
            p.dar_arma(rng.choice(["pistola", "fusil", "granada", "machete"]), 30)
        k = rng.choice(teclas)
        if rng.random() < 0.5:
            robot.tecla(k, mod=pygame.KMOD_SHIFT if rng.random() < 0.1 else 0)
            robot.frames(2)
        else:
            robot.frames(rng.randint(5, 40), mantener=(k, rng.choice(teclas)))
        if n % 700 == 0 and robot.p:
            robot.p.poner_busqueda(rng.randint(1, 5))
    assert robot.app.activo


def test_helicoptero_y_helipuertos(robot):
    p = robot.nueva_partida()
    ayudas.camino_corto(robot.app)              # sin vuelo real ni trayecto (de serie, se prueban en test_171_vuelo y test_transporte)
    p.cfg["movimiento_vehiculo"] = p.cfg["movimiento_aire"] = "giro"
    p.cfg["vuelo_descenso"] = "seguro"
    p.cfg["piloto_gps"] = False
    j = p.j
    h = p.lugares["helipuerto_pb"]
    x, y, d = p.mundo.plaza_junto_a(h)
    v = p.crear_vehiculo("helicoptero", x, y, d, None)
    j.x, j.y = p.mundo.punto_libre(x + 2, y + 2)
    robot.tecla(pygame.K_f)
    assert j.veh is v and not p.modo_asistido()
    assert v.fase == "tierra" and not p.en_el_aire()
    robot.tecla(pygame.K_d)
    assert v.fase == "despegue" and v.alt == 0
    robot.frames(1)
    assert v.fase == "vuelo" and v.alt > 0 and p.en_el_aire()
    v.rumbo = 0.0
    y0 = v.y
    debajo = set()
    for _ in range(150):
        robot.frames(1, mantener=(pygame.K_UP,))
        debajo.add(p.mundo.superficie(v.x, v.y))
    assert v.y > y0 + 80 and v.salud == v.salud_max          # vuela por encima de los edificios sin chocar
    assert "pared" in debajo
    # sobre un edificio no se puede bajar
    v.x, v.y, v.vel = 45.0, 45.0 + 90 * 3, 0.0
    assert p.mundo.superficie(v.x, v.y) == "pared"
    robot.tecla(pygame.K_f)
    assert j.veh is v and v.fase == "vuelo" and p.en_el_aire()
    # volar a otra localidad desde el helipuerto
    v.x, v.y = h.x, h.y
    robot.frames(15)
    robot.tecla(pygame.K_RETURN)
    _elegir(robot, "Monteferro")
    assert p.mundo.id == "monteferro" and j.veh is v
    v.vel = 0
    altura, salud = v.alt, v.salud
    assert altura > 0 and p.en_el_aire()
    robot.tecla(pygame.K_f)
    assert j.veh is v and v.fase == "aterrizando" and v.alt == altura
    robot.frames(1)
    assert j.veh is v and 0 < v.alt < altura
    # El descenso seguro se completa físicamente antes de la salida nativa.
    # No se pulsa F de nuevo: al tocar tierra ya se baja del aparato.
    for _ in range(30 * 10):
        if v.alt <= 0:
            break
        assert j.veh is v
        robot.frames(1)
    assert v.alt == 0 and v.fase == "tierra" and v.salud == salud
    assert v in p.vehiculos and not v.muerto
    assert j.veh is None and p.mundo.transitable(j.x, j.y)
    # a pie, vuelo de pago
    j.dinero = 1000
    hm = p.lugares["mf_helipuerto"]
    j.x, j.y = hm.x, hm.y
    robot.frames(15)
    robot.tecla(pygame.K_RETURN)
    _elegir(robot, "Isla Tortuga")
    assert p.mundo.id == "isla_tortuga" and j.dinero < 1000


def test_explorador_marcadores_y_tiro(robot):
    from juego.pantallas import ExploradorMapa, TiroAlBlanco
    from juego import menus_extra
    p = robot.nueva_partida()
    robot.tecla(pygame.K_F9)
    e = robot.app.pila[-1]
    assert isinstance(e, ExploradorMapa)
    for k in (pygame.K_UP, pygame.K_UP, pygame.K_RIGHT, pygame.K_TAB, pygame.K_TAB, pygame.K_n, pygame.K_d, pygame.K_HOME, pygame.K_LEFT, pygame.K_LEFT, pygame.K_LEFT, pygame.K_LEFT, pygame.K_F1):
        robot.tecla(k)
    assert "Cruce de" in robot.dicho()
    robot.tecla(pygame.K_RIGHT)
    robot.tecla(pygame.K_RETURN)
    assert robot.app.pila[-1] is p and p.gps is not None
    # marcadores
    menus_extra.marcadores(p)
    _elegir(robot, "Guardar un marcador")
    for texto in ("Marcador 1", ""):                         # el nombre y la nota (1.8.3)
        robot.app.pila[-1].texto = texto
        robot.tecla(pygame.K_RETURN)
    assert len(p.j.marcadores) == 1
    _elegir(robot, "Marcador 1")
    _elegir(robot, "Ir con el GPS")
    assert robot.app.pila[-1] is p and p.gps is not None
    # galería de tiro
    p.j.dinero = 100
    t = TiroAlBlanco(robot.app, p)
    robot.app.abrir(t)
    for _ in range(4000):
        if robot.app.pila[-1] is not t:
            break
        robot.frames(1)
        if t.estado == "diana":
            robot.tecla({-1: pygame.K_LEFT, 0: pygame.K_UP, 1: pygame.K_RIGHT}[t.dir])
    assert robot.app.pila[-1] is p and "10 dianas de 10" in robot.dicho() and p.j.dinero == 300
    assert p.nivel("punteria") >= 1
    # explorador en el mar
    a = p.lugares["mar_cala"]
    p.cambiar_mapa("mar", a.x, a.y - 20)
    v = p.crear_vehiculo("lancha", a.x, a.y - 20, 2, None)
    p._subir(v, False, callar=True)
    robot.tecla(pygame.K_F9)
    for k in (pygame.K_DOWN, pygame.K_DOWN, pygame.K_TAB, pygame.K_RETURN):
        robot.tecla(k)
    assert robot.app.pila[-1] is p and p.gps is not None


def test_encargos_repetibles_sucesos_y_logros(robot):
    import test_misiones
    p = robot.nueva_partida()
    j = p.j
    j.dinero = 5000
    p.dar_arma("pistola", 100)
    for nombre, lugar, contador in (("contrato", "taberna_puerto", "contratos"), ("banco", "banco", "atracos"),
                                    ("encargo", "desguace", "encargos"), ("boxeo", "gimnasio_pb", "boxeo")):
        l = p.lugares[lugar]
        j.x, j.y = l.x, l.y
        j.arma = "pistola"
        antes = len(p.completadas)
        {"contrato": p.empezar_contrato, "banco": p.empezar_atraco_banco, "encargo": p.empezar_encargo_coche, "boxeo": p.empezar_boxeo}[nombre](l)
        m = p.mision["def"]
        assert m.get("repetible")
        # se juega con el mismo robot que las misiones de la historia
        orig_ir, orig_disp, orig_ini = test_misiones._ir_a, p.mision_en_lugar, p.iniciar_mision
        p.mision_en_lugar = lambda _id: m
        p.iniciar_mision = lambda mm, reintento=False: None
        try:
            test_misiones._jugar_mision.__globals__["_noop"] = None
            for vuelta in range(60):
                robot.saltar_dialogos()
                if p.mision is None:
                    break
                ms = p.mision
                paso = ms["def"]["pasos"][ms["paso"]]
                lp = p.lugares.get(paso.get("lugar", ""))
                j.salud = j.salud_max
                if paso["tipo"] == "ir":
                    test_misiones._ir_a(robot, lp)
                elif paso["tipo"] == "eliminar":
                    if not ms["generado"]:
                        test_misiones._ir_a(robot, lp)
                        robot.frames(4)
                    for e in list(ms["enemigos"]):
                        p.danar_persona(e, 9999)
                elif paso["tipo"] == "recoger":
                    o = ms["objeto"]
                    j.x, j.y = o.x, o.y
                    robot.tecla(pygame.K_RETURN)
                elif paso["tipo"] == "policia":
                    robot.frames(3)
                    p.limpiar_busqueda()
                elif paso["tipo"] == "robar":
                    v = ms["veh"]
                    v.cerrado = False
                    j.x, j.y = p.mundo.punto_libre(v.x + 2, v.y)
                    robot.tecla(pygame.K_f)
                elif paso["tipo"] == "entregar":
                    test_misiones._ir_a(robot, lp)
                robot.frames(6)
        finally:
            p.mision_en_lugar, p.iniciar_mision = orig_disp, orig_ini
        assert p.mision is None, (nombre, robot.dicho())
        assert j.stats.get(contador, 0) == 1 and len(p.completadas) == antes, nombre
        if j.veh:
            v = j.veh
            p.salir_vehiculo(forzado=True)
            p.quitar_vehiculo(v)
        p._fin_persecucion()
    # sucesos callejeros: los de la calle de siempre, uno detrás de otro, con los demás quitados en Opciones
    p.cfg["asaltos_locales"] = "nunca"                         # desde la 1.8.10 salen también asaltos: aquí se cuentan los tres de siempre
    todos = [s["id"] for s in p.datos["sucesos"]]
    for suceso in ("atraco", "banda", "maletin"):
        p.cfg["sucesos_apagados"] = [s for s in todos if s != suceso]
        ganados = j.stats.get("eventos", 0)
        for _ in range(40):                                      # si no hay hueco cerca, el juego lo deja para más tarde
            p.t_evento = 0.0
            robot.frames(3)
            if p.evento:
                break
        assert p.evento and p.evento["tipo"] == suceso, (suceso, robot.dicho())
        ev = p.evento
        if suceso == "maletin":
            j.x, j.y = ev["objeto"].x, ev["objeto"].y
        else:
            for e in ev["personas"]:
                if e.tipo == "enemigo":
                    p.danar_persona(e, 9999)
        robot.frames(25)
        assert p.evento is None and j.stats.get("eventos", 0) == ganados + 1, suceso
    # logros y noticias
    j.dinero = 300000
    p.t_logros = 0
    robot.frames(2)
    assert "rico" in j.logros and "millonario" in j.logros and "butron" in j.logros
    assert isinstance(p.noticia(), str) and len(p.noticia()) > 10


def test_mensajeria_del_mar(robot):
    p = robot.nueva_partida()
    a = p.lugares["mar_cala"]
    p.cambiar_mapa("mar", a.x, a.y - 20)
    v = p.crear_vehiculo("lancha_rapida", a.x, a.y - 20, 2, None)
    p._subir(v, False, callar=True)
    robot.tecla(pygame.K_j)
    assert p.trabajo and p.trabajo["tipo"] == "mensajeria"
    for _ in range(3):
        l = p.trabajo["lugar"]
        v.x, v.y, v.vel = l.x, l.y - 15, 0.0
        robot.frames(5)
    assert p.trabajo["hechas"] == 3 and p.j.dinero > 150
