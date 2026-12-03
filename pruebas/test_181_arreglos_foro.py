"""1.8.1, lo que contaron en el foro: la voz del protagonista propio, el puente de un vehículo robado aparcado, el piloto
del GPS que chocaba en modo normal y el arma «levantada» al hablar con la gente."""
import math
import random
import traceback

import pygame
import pytest

from juego import conduccion, ia, menus_vida, voces, vozgen
from juego.entidades import Jugador
from juego.menus import Menu


def _partida(robot):
    p = robot.nueva_partida()
    p.cfg["sucesos"] = False
    p.cfg["conduccion"] = "asistida"
    return p, p.j


# ------------------------------------------------------------------ 1. la voz del protagonista propio
def test_la_voz_elegida_se_guarda_con_la_partida_y_suena_en_toda_la_historia(robot):
    p, j = _partida(robot)
    p.aplicar_personaje({"id": "propio", "nombre": "Lola", "genero": "m", "voz": "sam"})
    assert j.voz == "sam"
    d = Jugador()
    d.de_dict(dict(j.a_dict()))
    assert d.voz == "sam" and d.genero == "m"                        # se guarda y se carga con la partida
    # en la historia, las frases del protagonista que no dicen su nombre suenan grabadas con su voz, no con la de Dani
    hallada = False
    for m in p.datos.get("misiones", []):
        for k, paso in enumerate(m.get("pasos", [])):
            if paso.get("tipo") != "dialogo":
                continue
            lineas = paso.get("lineas", [])
            lista = voces.de_dialogo(m["id"], k, lineas, d)
            for n, linea in enumerate(lineas):
                quien, texto = (linea.get("quien"), linea.get("texto")) if isinstance(linea, dict) else (linea[0], linea[1])
                if lista and quien == voces.PROTA and not voces.depende(quien, texto)[0] and lista[n]:
                    assert "@sam_m" in lista[n].replace("\\", "/").rsplit("/", 1)[-1]
                    hallada = True
            if hallada:
                break
        if hallada:
            break
    assert hallada


def test_escuchar_tu_voz_hace_sonar_una_frase_grabada_como_en_la_partida(robot):
    p, j = _partida(robot)
    ruta, texto = menus_vida.frase_grabada(robot.app, "cris", "h")
    assert "@cris_h" in ruta and texto
    ruta_dani, _ = menus_vida.frase_grabada(robot.app, "dani", "h")
    assert "@" not in ruta_dani.replace("\\", "/").rsplit("/", 1)[-1]
    assert "phonon" in menus_vida.AYUDA_VOZ and "partida" in menus_vida.AYUDA_VOZ


def test_el_menu_de_crear_personaje_explica_donde_va_la_voz(robot):
    menus_vida.crear_personaje(robot.app)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu)
    op = next(o for o in m.opciones if "Tu voz" in (o.texto() if callable(o.texto) else o.texto))
    assert "Se guarda con la partida" in op.ayuda
    assert any((o.texto() if callable(o.texto) else o.texto) == "Escuchar tu voz" for o in m.opciones)
    robot.tecla(pygame.K_ESCAPE)


# ------------------------------------------------------------------ 2. el puente
def _aparcado(p, j, modelo="grua"):
    mod = modelo if modelo in p.modelos else "utilitario"
    v = p.crear_vehiculo(mod, j.x + 3, j.y, 0, "aparcado")
    return v


def test_un_aparcado_robado_no_arranca_sin_el_puente_aunque_se_arranque_al_subir(robot):
    p, j = _partida(robot)
    assert p.cfg["motor_al_subir"]
    v = _aparcado(p, j)
    v.cerrado = True
    v.puente = True                                                   # lo que deja forzar la cerradura
    p._subir(v, True)
    assert v.motor_apagado and v.arranque_hasta is not None and "puente" in robot.dicho()
    robot.frames(20, mantener=(pygame.K_UP,))
    assert abs(v.vel) < 0.01                                          # mientras se hace el puente, no anda
    robot.tecla(pygame.K_e, pygame.KMOD_SHIFT)
    assert "Ya lo estás arrancando" in robot.dicho() and v.motor_apagado
    robot.frames(int(conduccion._ajustes_motor(p.datos)["puente"] * 30) + 10)
    assert not v.motor_apagado and "Motor en marcha" in robot.dicho()
    # Mayúsculas E con el motor recién arrancado: ya está en marcha; no lo apaga a la primera
    robot.tecla(pygame.K_e, pygame.KMOD_SHIFT)
    assert not v.motor_apagado and "ya está en marcha" in robot.dicho()
    robot.tecla(pygame.K_e, pygame.KMOD_SHIFT)
    assert v.motor_apagado                                            # a la segunda, sí


def test_sin_arrancar_al_subir_el_aparcado_sin_cerrar_tambien_pide_el_puente(robot):
    p, j = _partida(robot)
    p.cfg["motor_al_subir"] = False
    v = _aparcado(p, j)
    v.cerrado = False
    j.x, j.y = v.x - 2, v.y
    p._entrar_salir()
    assert j.veh is v and v.motor_apagado and "sin llave" in robot.dicho()
    robot.tecla(pygame.K_e, pygame.KMOD_SHIFT)
    assert v.arranque_hasta is not None and "puente" in robot.dicho()


def test_el_tuyo_y_el_quitado_a_su_conductor_no_piden_puente(robot):
    p, j = _partida(robot)
    v = p.crear_vehiculo("utilitario", j.x + 3, j.y, 0, None)
    p._subir(v, False, callar=True)
    assert not v.motor_apagado and v.arranque_hasta is None
    robot.tecla(pygame.K_e, pygame.KMOD_SHIFT)
    assert v.motor_apagado                                            # el tuyo se apaga a la primera, como siempre
    p.salir_vehiculo(forzado=True)
    w = _aparcado(p, j, "utilitario")
    w.en_marcha = True
    p._subir(w, True, callar=True)
    assert not w.motor_apagado and w.arranque_hasta is None


# ------------------------------------------------------------------ 3. el piloto del GPS en modo normal
@pytest.mark.parametrize("semilla", range(8900, 8906))
def test_el_piloto_normal_hace_rutas_largas_sin_chocar(robot, semilla):
    random.seed(semilla)
    p = robot.nueva_partida()
    p.cfg["conduccion"] = "asistida"
    p.cfg["piloto_gps"] = True
    p.cfg["piloto_estilo"] = "normal"
    p.cfg["sucesos"] = False                  # una pelea de bandas que dispara al coche no es cosa del piloto
    j = p.j
    v = p.crear_vehiculo("utilitario", j.x, j.y, 0, None)
    p._subir(v, False, callar=True)
    golpes = []
    original = p.danar_vehiculo

    def anota(veh, n, *a, **k):
        quien = traceback.extract_stack(limit=2)[0].name             # los tiros de una pelea de la calle no son del piloto
        otro = min((o for o in p.vehiculos if o is not v and not o.muerto), key=lambda o: o.dist(v.x, v.y), default=None)
        por_detras = otro is not None and otro.dir == v.dir and ((otro.x - v.x) * math.sin(math.radians(v.rumbo)) + (otro.y - v.y) * math.cos(math.radians(v.rumbo))) < -0.3
        persecucion = j.estrellas > 0 or quien == "_ia_patrulla"     # si te buscan, la patrulla te embiste a propósito
        if veh is v and n > 0 and quien != "actualizar_personas" and not por_detras and not persecucion:
            cerca = min(((round(o.dist(v.x, v.y), 1), o.ia, o.dir, round(o.vel, 1), round(o.x, 1), round(o.y, 1)) for o in p.vehiculos if o is not v), default=None)
            golpes.append((round(p.t, 1), round(v.x, 1), round(v.y, 1), v.dir, round(v.vel, 1), round(n, 1), quien, cerca))
        return original(veh, n, *a, **k)
    p.danar_vehiculo = anota
    delitos = []
    original_delito = p.delito

    def apunta(puntos, texto=None, *a, **k):
        delitos.append(texto)
        return original_delito(puntos, texto, *a, **k)
    p.delito = apunta
    lugares = list(p.mundo.lugares.values())
    llegadas = 0
    for _ in range(3):
        dest = random.choice([l for l in lugares if math.hypot(l.x - v.x, l.y - v.y) > 300])
        p.gps_a_lugar(dest, callar=True)
        p.piloto_en_pausa = False
        for _ in range(500):
            robot.frames(15)
            if not p.gps or j.veh is not v:
                break
            if robot.app.pila[-1] is not p:
                robot.saltar_dialogos()
        llegadas += not p.gps
    # Antes, en estas mismas rutas, el piloto se llevaba de dos a veinte golpes y a menudo acababa detenido o con el coche
    # destrozado. Queda, como mucho, el roce de una patrulla que entra lanzada en el cruce: se admite uno, leve.
    assert len(golpes) <= 1 and all(g[5] <= 8 for g in golpes), f"golpes: {golpes}. {robot.dicho()[-400:]}"
    assert v.salud > v.salud_max * 0.9
    assert not [d for d in delitos if d and "atropello" in d], delitos                    # a nadie a pie
    assert len([d for d in delitos if d and "chocar" in d]) <= 1, delitos
    assert llegadas >= 2


def test_el_piloto_rodea_las_rampas_y_tu_sigues_saltando(robot):
    from juego import acrobacias
    p, j = _partida(robot)
    p.cfg["piloto_gps"] = True
    rampas = acrobacias.rampas_de(p.mundo.id)
    if not rampas:
        pytest.skip("esta localidad no tiene rampas")
    r = rampas[0]
    from juego import mundo as M
    dx, dy = M.DIRS[r["dir"]]
    v = p.crear_vehiculo("utilitario", r["x"] - dx * 3, r["y"] - dy * 3, r["dir"], None)
    p._subir(v, False, callar=True)
    v.rumbo, v.vel = r["rumbo"], 5.0
    p.gps = {"dest": (r["x"] + dx * 200, r["y"] + dy * 200), "nombre": "lejos", "ruta": []}
    p._pilotando = True
    salud = v.salud
    p.saltos_paso(v, v.x, v.y, 0.03)
    v.x, v.y = r["x"] + dx * 0.5, r["y"] + dy * 0.5
    p.saltos_paso(v, r["x"] - dx * 0.5, r["y"] - dy * 0.5, 0.03)
    assert v.salud == salud and p._salto is None                     # con el piloto, ni salto ni golpe
    p._pilotando = False
    p.saltos_paso(v, r["x"] - dx * 0.5, r["y"] - dy * 0.5, 0.03)
    assert v.salud < salud or p._salto is not None                   # conduciendo tú, la rampa es la de siempre


def test_el_trafico_no_se_mete_en_el_cruce_mientras_lo_cruzas(robot):
    from juego import mundo as M
    p, j = _partida(robot)
    m = p.mundo
    for o in list(p.vehiculos):
        p.quitar_vehiculo(o)
    i, jj = m.NX // 2, m.NY // 2
    cx, cy = i * M.B, jj * M.B
    v = p.crear_vehiculo("utilitario", m.carril("V", i, 0), cy, 0, None)
    j.x, j.y = v.x, v.y
    p._subir(v, False, callar=True)
    o = p.crear_vehiculo("utilitario", cx - 12, m.carril("H", jj, 1), 1, "trafico")
    v.dir, v.rumbo, v.vel = 0, 0.0, 8.0                                # cruzando hacia el norte
    assert p._obstaculo(o)                                             # tú estás dentro del cruce: espera aunque tenga verde
    v.y = cy + 40
    assert not p._obstaculo(o)


def test_parado_ante_un_verde_que_se_acaba_el_piloto_espera(robot):
    from juego import mundo as M
    p, j = _partida(robot)
    m = p.mundo
    i, jj = m.NX // 2, m.NY // 2
    v = p.crear_vehiculo("utilitario", m.carril("V", i, 0), jj * M.B - 10, 0, None)
    v.vel = 0.0
    p._subir(v, False, callar=True)
    v.vel = 0.0
    desfase = getattr(m, "desfase_luces", 0.0)
    # verde para el norte-sur en ese cruce, con medio segundo de verde por delante
    for base in range(0, 28 * 20):
        t = base * 0.5
        if m.verde_vertical(i, jj, t) and 14.0 - ((t + desfase) % 14.0) < 0.6:
            break
    p.t = t
    assert p._piloto_semaforo(v, v.modelo["freno"]) is not None       # no le da para cruzar entero: espera
    p.t = t - 12.0                                                    # el mismo verde, recién puesto: arranca
    assert m.verde_vertical(i, jj, p.t)
    assert p._piloto_semaforo(v, v.modelo["freno"]) is None


# ------------------------------------------------------------------ 4. el arma al hablar
def _con_pistola(p, j):
    p.dar_arma("pistola", 12)
    p.elegir_arma("pistola")
    assert j.arma == "pistola"


def test_el_0_guarda_el_arma_y_la_vuelve_a_sacar(robot):
    p, j = _partida(robot)
    _con_pistola(p, j)
    robot.tecla(pygame.K_0)
    assert j.arma == "punos" and j.arma_guardada == "pistola" and "pistola" in j.armas
    assert "Guardas" in robot.dicho() and "puños" in robot.dicho()
    robot.tecla(pygame.K_0)
    assert j.arma == "pistola"
    j.arma, j.arma_guardada = "punos", ""
    robot.tecla(pygame.K_0)
    assert j.arma == "punos" and "ningún arma guardada" in robot.dicho()
    d = Jugador()
    d.de_dict({k: v for k, v in j.a_dict().items() if k != "arma_guardada"})      # una partida de antes
    assert d.arma_guardada == ""


def test_al_hablar_el_personaje_sabe_si_el_arma_esta_bajada_o_si_la_acabas_de_usar(robot):
    p, j = _partida(robot)
    assert ia.arma_a_la_vista(p) is False
    _con_pistola(p, j)
    bajada = ia.arma_a_la_vista(p)
    assert bajada and "bajada" in bajada
    p._t_ultimo_ataque = p.t
    assert "acaba de usar" in ia.arma_a_la_vista(p)
    j.arma = "punos"
    assert ia.arma_a_la_vista(p) is False


def test_al_hablar_con_un_arma_en_la_mano_se_dice_una_vez_como_guardarla(robot):
    from juego import menus_charla
    from juego.entidades import Persona
    p, j = _partida(robot)
    _con_pistola(p, j)
    q = Persona("civil", j.x + 1, j.y)
    p.personas.append(q)
    menus_charla.conversar(p, q)
    assert "guárdala con el 0" in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    antes = len(robot.app.voz.registro)
    menus_charla.conversar(p, q)
    assert not any("guárdala" in t for t in robot.app.voz.registro[antes:])      # solo la primera vez
    robot.tecla(pygame.K_ESCAPE)


def test_el_0_esta_en_la_ayuda_y_en_el_menu_del_mando():
    from juego import ayuda, mando, teclado
    assert any(e[0] == "0" for lista in ayuda.TECLAS.values() for e in lista)
    assert any(e[1] == pygame.K_0 for e in mando.MENU_ACCIONES)
    assert any(k == pygame.K_0 for k, _, _ in teclado.funciones())
