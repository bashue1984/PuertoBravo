"""Obstáculos guardados, movimiento real y controles policiales sin daño al dueño."""
import copy
import json

import pygame
import pytest

from juego import mundo as M, trucos as T, trucos_mundo as TM, trucos_obstaculos as O
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner


def _calle(p):
    p.j.x, p.j.y = p.mundo.carril("V", 1, 0), M.B + 20
    p.j.rumbo = 0
    p.cfg["movimiento"], p.cfg["conduccion"] = "brujula", "libre"
    p.cfg["frenada_auto"], p.cfg["piloto_gps"] = False, False
    p.reloj, p.lento, p.resumen_pendiente = 600, False, False
    p.objetivo = p.gps = None
    return p.pos()


def _control(p, x, y):
    c = {"x": x, "y": y, "tipo": "V", "idx": 1, "pos": y,
         "calle": "Calle", "tramo": "Tramo", "roto": False, "agentes": True,
         "t_fin": p.t + 90, "t_choque": -99, "salida": None, "avisos": [], "canal": None}
    p.pol_control = c
    return c


def _marcas(p):
    return [o for o in p.objetos if getattr(o, "tr_obstaculo", None) is not None]


def test_obstaculos_registro_acciones_limite_y_radar_sin_botin(robot):
    p = _partida(robot)
    _calle(p)
    p.objetos = []                              # aislar marcadores: recoger_todo sí cobra los objetos normales del mapa
    assert not p.truco_guardado("obstaculos_jugador")
    for ident in ("colocar_pinchos", "colocar_barrera", "quitar_obstaculos"):
        assert T.POR_ID[ident]["tipo"] == T.A and ident in T.ACCIONES
    p.truco_hacer("colocar_pinchos")
    assert not _marcas(p)
    _poner(p, "obstaculos_jugador", "recoger_todo")
    for i in range(T.AJ.entero("obstaculos_max")):
        p.truco_hacer("colocar_pinchos" if i % 2 else "colocar_barrera")
    antes = copy.deepcopy(p.tru()["obstaculos"])
    p.truco_hacer("colocar_pinchos")
    assert p.tru()["obstaculos"] == antes
    marcas = _marcas(p)
    assert len(marcas) == T.AJ.entero("obstaculos_max")
    radar = p._radar_construir()
    assert all(any(r[3] is o and r[1:3] == (o.x, o.y) for r in radar) for o in marcas)
    dinero, armas = p.j.dinero, copy.deepcopy(p.j.armas)
    TM._recoger(p)
    p.recoger(marcas[0])
    assert _marcas(p) == marcas and p.j.dinero == dinero and p.j.armas == armas
    p.truco_hacer("quitar_obstaculos")
    assert not _marcas(p) and not O._lista(p)


@pytest.mark.parametrize("clase", ["pinchos", "barrera"])
def test_obstaculos_cruces_rapidos_en_bucle_real_de_vehiculos(robot, clase):
    p = _partida(robot)
    x, y = _calle(p)
    _poner(p, "obstaculos_jugador")
    O.desplegar(p, clase)
    v = p.crear_vehiculo("sedan", x, y - 10, 0, "huida")
    v.vel = v.vel_obj = 30
    salud = v.salud
    antes = (v.x, v.y, v.dir, v.rumbo)
    p.actualizar_vehiculos(1.)                      # acaba más allá del obstáculo si solo se mira el punto final
    assert v.salud == salud and not v.muerto
    if clase == "barrera":
        assert (v.x, v.y, v.dir, v.rumbo) == antes and v.vel == 0
    else:
        assert v.pinchada and v.pinchos and v.vel < 30
        p.actualizar_vehiculos(.1)
        assert v.vel <= 30 * .45 + .01


def test_barrera_y_pinchos_frenan_personas_no_a_tripulantes(robot):
    p = _partida(robot)
    x, y = _calle(p)
    _poner(p, "obstaculos_jugador")
    for clase in ("barrera", "pinchos"):
        O.quitar(p)
        O.desplegar(p, clase)
        for tipo in ("civil", "policia", "enemigo", "aliado", "perro"):
            q = Persona(tipo, x, y - 10, tipo)
            p.personas.append(q)
            salud = q.salud
            p._andar_hacia(q, x, y + 30, 30., 1.)
            assert q.salud == salud
            if tipo in ("aliado", "perro"):
                assert q.y > y + 4
            else:
                assert q.y == y - 10
            p.personas.remove(q)


def test_barrera_perimetro_no_acumula_avance_al_otro_lado(robot):
    p = _partida(robot)
    _poner(p, "obstaculos_jugador")
    q = Persona("civil", 0, 0, "Paseante")
    q.bloque, q.u = (1, 1), 12.
    p._pos_perimetro(q)
    p.personas.append(q)
    p.j.x, p.j.y, p.j.rumbo = q.x, q.y, 90
    O.desplegar(p, "barrera")
    antes = (q.x, q.y, q.u)
    for _ in range(20):
        q.u += 20
        p._pos_perimetro(q, antes)
        assert (q.x, q.y, q.u) == antes


def test_tus_obstaculos_no_paran_al_jugador_a_pie_ni_al_volante_con_mundo_cero(robot):
    p = _partida(robot)
    x, y = _calle(p)
    _poner(p, "obstaculos_jugador", "velocidad_mundo")
    p.tru()["velocidad"] = 0
    for clase in ("pinchos", "barrera"):
        O.desplegar(p, clase)
    reloj = p.reloj
    robot.frames(70, mantener=(pygame.K_UP,), dt=.05)
    assert p.j.y > y + 8 and p.reloj == reloj
    v = p.crear_vehiculo("sedan", x, y - 5, 0)
    p._subir(v, False, callar=True)
    v.rumbo, v.vel = 0, 12
    p.cfg["invulnerable"] = False
    salud = v.salud
    robot.frames(35, mantener=(pygame.K_UP,), dt=.05)
    assert v.y > y + 8 and v.salud == salud and not getattr(v, "pinchada", False) and p.reloj == reloj


def test_obstaculos_guardado_json_mapas_apagado_red_y_sin_duplicados(robot):
    p = _partida(robot)
    x, y = _calle(p)
    _poner(p, "obstaculos_jugador")
    O.desplegar(p, "barrera")
    mapa = p.mundo.id
    guardado = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(guardado)
    p = robot.p
    for _ in range(3):
        O.sincronizar(p)
    assert len(_marcas(p)) == 1 and O._lista(p) == guardado["jugador"]["trucos"]["obstaculos"]["mapas"][mapa]
    p.truco_alternar("obstaculos_jugador")
    assert not _marcas(p) and len(O._lista(p)) == 1
    _poner(p, "obstaculos_jugador")
    assert len(_marcas(p)) == 1
    otro = next(m for m in p.mapas.values() if m.id != mapa and m.tipo == "ciudad")
    destino = otro.punto_libre(M.B, M.B + 20)
    p.cambiar_mapa(otro.id, *destino)
    O.sincronizar(p)
    assert not _marcas(p)
    p.cambiar_mapa(mapa, x, y)
    O.sincronizar(p)
    assert len(_marcas(p)) == 1
    antes = copy.deepcopy(p.tru()["obstaculos"])
    p.app.enlace = object()
    try:
        O.sincronizar(p)
        O.desplegar(p, "pinchos")
        O.quitar(p)
        assert not _marcas(p) and p.tru()["obstaculos"] == antes
    finally:
        p.app.enlace = None
    O.sincronizar(p)
    assert len(_marcas(p)) == 1


def test_obstaculos_no_flotan_ni_estorban_aeronaves(robot):
    p = _partida(robot)
    x, y = _calle(p)
    _poner(p, "obstaculos_jugador")
    O.desplegar(p, "barrera")
    h = p.crear_vehiculo("helicoptero", x, y - 10, 0)
    h.fase, h.alt = "vuelo", 100.
    h.y = y + 20
    assert not O.vehiculo(p, h, (x, y - 10)) and h.y == y + 20
    p.app.vuelo_en_pruebas, p.cfg["vuelo_real"] = True, True
    p._subir(h, False, callar=True)
    h.fase, h.alt = "vuelo", 100.
    antes = copy.deepcopy(O._lista(p))
    O.desplegar(p, "pinchos")
    assert O._lista(p) == antes


def test_control_a_pie_solo_espacio_protege_jugador_y_no_repite(robot):
    p = _partida(robot, invulnerable=False, fuego_amigo=True)
    x, y = _calle(p)
    c = _control(p, x, y + 1)
    _poner(p, "eliminar_al_contacto")
    TM._contacto(p)
    assert not c["roto"]                             # el contacto de personas no amplía su alcance a controles
    _poner(p, "detonar_vehiculo_al_tocar")
    aliado = Persona("aliado", x, y + 1, "Acompañante")
    enemigo = Persona("enemigo", x, y + 2, "Enemigo")
    enemigo.hostil, enemigo.agresor, enemigo.salud = True, True, 500.
    p.personas += [aliado, enemigo]
    salud = p.j.salud, aliado.salud
    robot.tecla(pygame.K_SPACE)
    assert c["roto"] and (p.j.salud, aliado.salud) == salud and enemigo.salud < 500
    assert p.j.stats["controles_rotos"] == 1
    dano = enemigo.salud
    robot.tecla(pygame.K_SPACE)
    assert enemigo.salud == dano and p.j.stats["controles_rotos"] == 1


def test_control_colision_native_protege_coche_y_pasajeros_y_no_toca_altura(robot):
    p = _partida(robot, invulnerable=False, fuego_amigo=True)
    x, y = _calle(p)
    v = p.crear_vehiculo("sedan", x, y, 0)
    p._subir(v, False, callar=True)
    v.rumbo, v.vel, v.t_choque = 0, 15., 0
    c = _control(p, x, y + 4)
    q = Persona("civil", x, y, "Pasajero")
    v.pasajeros = [q]
    p.personas.append(q)
    h = p.crear_vehiculo("helicoptero", x, y + 4, 0)
    h.fase, h.alt = "vuelo", 100.
    antes = v.salud, p.j.salud, q.salud, h.salud, v.vel
    _poner(p, "choque_explosivo")
    p._pol_control_paso(c)
    assert c["roto"] and (v.salud, p.j.salud, q.salud, h.salud, v.vel) == antes
    assert p.j.veh is v and not q.muerto and p._tr_contacto_explosion is None
    p.danar_vehiculo(v, 10)
    assert v.salud < antes[0]                         # no invulnerabilidad persistente después de la explosión


def test_control_colision_requiere_velocidad_aproximacion_altura_y_local(robot):
    p = _partida(robot)
    x, y = _calle(p)
    v = p.crear_vehiculo("helicoptero", x, y, 0)
    p.app.vuelo_en_pruebas, p.cfg["vuelo_real"] = True, True
    p._subir(v, False, callar=True)
    v.rumbo, v.t_choque = 0, 0
    c = _control(p, x, y + 4)
    _poner(p, "choque_explosivo")
    for alt, velocidad in ((100., 10.), (0., 0.), (0., -10.)):
        v.fase, v.alt, v.vel = ("vuelo" if alt else "tierra"), alt, velocidad
        assert not O.choque(p, v) and not c["roto"]
    v.vel = 10.
    p.en_servidor = True
    assert not O.choque(p, v) and not c["roto"]
    p.en_servidor = False
    assert O.choque(p, v) and c["roto"]


def test_control_cascada_tardia_y_restos_solo_protegen_su_propia_causa(robot):
    from juego import incendios_persistentes as F
    p = _partida(robot, invulnerable=False, fuego_amigo=True, bomberos_acuden=True)
    x, y = _calle(p)
    _poner(p, "detonar_vehiculo_al_tocar", "fuego_propagable")
    c = _control(p, x, y + 1)
    v = p.crear_vehiculo("sedan", x, y + 2, 0)
    v.salud = 1.
    q = Persona("aliado", x, y, "Acompañante")
    p.personas.append(q)
    antes = p.j.salud, q.salud
    assert O.espacio(p) and c["roto"] and v.ardiendo > 0
    assert getattr(v, "_tr_obstaculo_proteccion", None)
    p.actualizar_vehiculos(5.)                        # vence el fusible real, incluso con el contador negativo
    assert v.muerto and (p.j.salud, q.salud) == antes
    assert not getattr(v, "_tr_obstaculo_proteccion", None)
    assert p.vc_fuegos and all(f.get("tr_contacto_proteccion") for f in p.vc_fuegos)
    F.step(p, 1.)                                    # las proxies persistentes no duplican el daño nativo
    assert p.j.salud == antes[0]
    for f in list(p.vc_fuegos):
        p.vc_apagar(f)
    p.vc_incendio(x, y, "Otro incendio")
    F.step(p, 1.)
    assert p.j.salud < antes[0]                      # el fuego nuevo no hereda una inmunidad global


def test_control_causa_se_borra_al_apagar_y_reencender_un_vehiculo(robot):
    p = _partida(robot, invulnerable=False, bomberos_acuden=False)
    x, y = _calle(p)
    _poner(p, "detonar_vehiculo_al_tocar")
    _control(p, x, y + 1)
    v = p.crear_vehiculo("sedan", x, y + 2, 0)
    v.salud = 1.
    assert O.espacio(p) and getattr(v, "_tr_obstaculo_proteccion", None)
    T.reparar(v)
    assert v.ardiendo < 0 and not getattr(v, "_tr_obstaculo_proteccion", None)
    p.danar_vehiculo(v, v.salud + 1)
    assert v.ardiendo > 0 and not getattr(v, "_tr_obstaculo_proteccion", None)
    salud = p.j.salud
    p.actualizar_vehiculos(5.)
    assert v.muerto and p.j.salud < salud
