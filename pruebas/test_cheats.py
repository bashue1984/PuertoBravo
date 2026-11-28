"""Integration checks for independently switchable local-game cheats.

These use the upstream app fixture under pytest. The frozen build also runs
them headlessly with --cheats-self-test, without touching player save slots.
"""
import copy
import math

import pygame

from juego import menus_juego
from juego.cheats import OPTIONS, menu_option
from juego.config import Config, POR_DEFECTO
from juego.entidades import Jugador, Objeto, Persona, Vehiculo
from juego.mochila import CATALOGO


def fresh(app):
    app.vuelo_en_pruebas = False
    app.teclas = set()
    app.cfg.v = copy.deepcopy(POR_DEFECTO)
    app.cfg["tutorial_visto"] = True
    app.empezar_partida(None)
    p = app.partida
    app.pila = [p]
    p.personas = []
    p.objetos = []
    p.vehiculos = []
    p.mision = p.trabajo = p.evento = None
    p.transicion = False
    p.j.dinero = 1000000
    p.cfg["ambulancias"] = False
    p.cfg["sucesos"] = False
    p.cfg["sin_policia"] = True
    p.cfg["impuestos_facturas"] = False
    return p


def enemy(p, tipo="enemigo", distance=1):
    q = Persona(tipo, p.j.x + distance, p.j.y)
    q.hostil = True
    p.personas.append(q)
    return q


def car(p):
    model = next(v for v in p.datos["vehiculos"] if not v.get("vuela") and not v.get("barco") and v.get("motor") != "motor_bici")
    v = Vehiculo(model, p.j.x, p.j.y)
    p.vehiculos.append(v)
    return v


def test_options_default_off_and_independent(app):
    p = fresh(app)
    assert all(p.cfg[row[0]] is False for row in OPTIONS)
    p.cfg["cheat_recoger"] = True
    assert all(p.cfg[row[0]] is False for row in OPTIONS if row[0] != "cheat_recoger")


def test_options_save_and_reload(app):
    from juego import rutas
    import os
    filename = os.path.join(rutas.DATA, "cheat_test_options.json")
    c = Config(filename)
    for row in OPTIONS:
        c[row[0]] = True
    c.guardar()
    again = Config(filename)
    assert all(again[row[0]] is True for row in OPTIONS)


def test_menu_exposes_all_toggles_and_help(app):
    fresh(app)
    menu_option(app).accion()
    m = app.pila[-1]
    for i, row in enumerate(OPTIONS):
        assert m.opciones[i].ayuda
        assert not app.cfg[row[0]]
        m.opciones[i].ajuste(1)
        assert app.cfg[row[0]]
        m.opciones[i].ajuste(-1)
        assert not app.cfg[row[0]]


def test_remote_briefcase_without_kill_and_no_double_reward(app):
    p = fresh(app)
    o = Objeto("dinero", "briefcase", p.j.x + 500, p.j.y + 500)
    o.valor = 600
    p.objetos.append(o)
    before = p.j.dinero
    p.cheat_collect()
    assert o in p.objetos
    p.cfg["cheat_recoger"] = True
    p.cheat_collect()
    assert o not in p.objetos and p.j.dinero == before + 600
    p.recoger(o)
    p.cheat_collect()
    assert p.j.dinero == before + 600 and p.j.stats["enemigos"] == 0


def test_briefcase_wins_before_timeout(app):
    p = fresh(app)
    p.cfg["cheat_recoger"] = True
    o = Objeto("dinero", "briefcase", p.j.x + 60, p.j.y)
    o.valor = 300
    p.objetos.append(o)
    p.evento = {"tipo": "maletin", "objeto": o, "t": 0}
    before = p.j.dinero
    p.cheat_collect()
    p._eventos(0.05)
    assert p.evento is None and p.j.dinero == before + 300


def test_collect_in_vehicle_and_full_backpack(app):
    p = fresh(app)
    p.cfg["cheat_recoger"] = True
    p.cfg["cheat_mochila"] = True
    p.j.veh = car(p)
    ident = next(iter(CATALOGO))
    p.j.mochila = [{"id": ident, "robado": False} for _ in range(100)]
    o = Objeto("valor", "valuable", p.j.x + 100, p.j.y)
    o.item = ident
    o.robado = True
    p.objetos.append(o)
    p.cheat_collect()
    assert o not in p.objetos and len(p.j.mochila) == 101


def test_remote_mission_pickup_uses_normal_progress(app):
    p = fresh(app)
    p.cfg["cheat_recoger"] = True
    o = Objeto("mision", "case", p.j.x + 100, p.j.y)
    p.objetos.append(o)
    p.mision = {"objeto": o, "recogido": False}
    p.cheat_collect()
    assert p.mision["recogido"] and p.mision["objeto"] is None


def test_collects_dropped_weapon_and_ammunition(app):
    p = fresh(app)
    p.cfg["cheat_recoger"] = True
    ident = next(a["id"] for a in p.datos["armas"] if a["tipo"] == "fuego")
    for tipo, amount in (("arma", 10), ("municion", 20)):
        o = Objeto(tipo, tipo, p.j.x + 100, p.j.y)
        o.arma = ident
        o.valor = amount
        p.objetos.append(o)
        p.cheat_collect()
    ammo = p.j.armas[ident]
    assert ammo["cargador"] + ammo["reserva"] == 30


def test_mission_timed_container_is_collected_without_opening_wait(app):
    p = fresh(app)
    p.cfg["cheat_recoger"] = True
    o = Objeto("mision", "safe", p.j.x + 100, p.j.y)
    p.objetos.append(o)
    p.mision = {"objeto": o, "recogido": False, "paso": 0,
                "def": {"pasos": [{"tipo": "recoger", "objeto": "safe", "tarda": 30}]}}
    p.cheat_collect()
    assert p.mision["recogido"] and not p.mision.get("abriendo")


def test_contact_spares_civilians_friends_and_sports(app):
    p = fresh(app)
    hostile = enemy(p)
    people = [enemy(p, t) for t in ("civil", "aliado", "perro")]
    sport = enemy(p)
    sport.deportivo = True
    dummy = enemy(p)
    dummy.inofensivo = True
    p.cheat_step()
    assert not hostile.muerto
    p.cfg["cheat_contacto"] = True
    p.cheat_step()
    assert hostile.muerto
    assert all(not q.muerto for q in people + [sport, dummy])


def test_contact_does_not_trigger_inside_vehicle(app):
    p = fresh(app)
    p.cfg["cheat_contacto"] = True
    p.j.veh = car(p)
    q = enemy(p)
    p.cheat_step()
    assert not q.muerto


def test_growth_changes_base_health_damage_and_skills(app):
    p = fresh(app)
    p.cfg["cheat_crecer"] = True
    before = p.j.salud_max
    q = enemy(p)
    p.danar_persona(q, 100)
    assert p.j.cheat_bajas == 1 and p.j.salud_max == before + 1
    assert p.nivel("resistencia") >= 1
    q2 = enemy(p)
    p.danar_persona(q2, 1)
    assert q2.salud == 47  # base hit 1 + earned damage 2


def test_growth_toggle_suspends_and_restores_without_stacking(app):
    p = fresh(app)
    p.j.cheat_bajas = 7
    p.cfg["cheat_crecer"] = True
    before = p.j.salud_max
    p.cheat_sync_growth()
    p.cheat_sync_growth()
    assert p.j.salud_max == before + 7
    p.cfg["cheat_crecer"] = False
    p.cheat_sync_growth()
    assert p.j.salud_max == before and p.cheat_growth() == 0
    p.cfg["cheat_crecer"] = True
    p.cheat_sync_growth()
    assert p.j.salud_max == before + 7 and p.j.cheat_bajas == 7


def test_growth_saved_and_restored(app):
    p = fresh(app)
    p.cfg["cheat_crecer"] = True
    p.j.cheat_bajas = 40
    p.cheat_sync_growth()
    d = copy.deepcopy(p.a_dict())
    app.empezar_partida(d)
    loaded = app.partida
    loaded.cheat_sync_growth()
    assert loaded.j.cheat_bajas == 40 and loaded.j.salud_max == p.j.salud_max
    loaded.cfg["cheat_crecer"] = False
    loaded.cheat_sync_growth()
    assert loaded.j.salud_max == p.j.salud_max - 40


def test_growth_eventually_produces_one_hit_kills(app):
    p = fresh(app)
    p.cfg["cheat_crecer"] = True
    p.j.cheat_bajas = 500
    q = enemy(p)
    q.salud = 1000
    p.danar_persona(q, 1)
    assert q.muerto


def test_training_targets_and_sports_do_not_award_growth(app):
    p = fresh(app)
    p.cfg["cheat_crecer"] = True
    for flag in ("inofensivo", "deportivo"):
        q = enemy(p)
        setattr(q, flag, True)
        p.danar_persona(q, 100)
    assert p.j.cheat_bajas == 0


def test_destroyed_vehicle_passenger_counts_for_growth(app):
    for player_caused in (True, False):
        p = fresh(app)
        p.cfg["cheat_crecer"] = True
        v = car(p)
        q = Persona("enemigo", v.x + 100, v.y)
        v.pasajeros = [q]
        if player_caused:
            p.danar_vehiculo(v, v.salud, responsable=True)
        p.explotar(v)
        assert q.muerto and p.j.cheat_bajas == (1 if player_caused else 0)


def test_vehicle_repaired_on_entry_and_protected_until_exit(app):
    p = fresh(app)
    p.cfg["invulnerable"] = True
    v = car(p)
    v.salud = 1
    v.pinchada = v.revision_debida = True
    p._subir(v, False, callar=True)
    assert v.salud == v.salud_max and not v.pinchada and not v.revision_debida
    p.danar_vehiculo(v, 100000)
    p.pinchar(v)
    p.explotar(v)
    assert p.j.veh is v and not v.muerto and v.ardiendo < 0 and v.salud == v.salud_max and not v.pinchada
    p.salir_vehiculo(forzado=True)
    p.danar_vehiculo(v, 1)
    assert v.salud < v.salud_max


def test_other_vehicles_take_damage_normally(app):
    p = fresh(app)
    p.cfg["invulnerable"] = True
    p.j.veh = car(p)
    other = car(p)
    before = other.salud
    p.danar_vehiculo(other, 10)
    assert other.salud == before - 10


def test_arrest_retains_all_inventory_even_high_wanted(app):
    p = fresh(app)
    p.cfg["cheat_conservar"] = True
    p.cfg["sin_policia"] = False
    p.j.armas.update({a["id"]: {"cargador": 2, "reserva": 20} for a in p.datos["armas"]})
    p.j.arma = next(a["id"] for a in p.datos["armas"] if a["tipo"] == "fuego")
    p.j.blindaje = 99
    p.j.sustancias = {"alcohol": 3, "cannabis": 4}
    p.j.mochila = [{"id": next(iter(CATALOGO)), "robado": True}]
    before = copy.deepcopy({k: getattr(p.j, k) for k in ("armas", "arma", "blindaje", "objetos", "sustancias", "mochila")})
    p.j.estrellas = 5
    p.detener(sin_trato=True, rendicion=True)
    assert all(getattr(p.j, k) == v for k, v in before.items())
    assert p.j.stats["detenciones"] == 1 and p.j.antecedentes


def test_arrest_confiscates_with_toggle_off(app):
    p = fresh(app)
    ident = next(a["id"] for a in p.datos["armas"] if a["tipo"] == "fuego")
    p.j.armas[ident] = {"cargador": 2, "reserva": 20}
    p.j.arma = ident
    p.detener(sin_trato=True)
    assert ident not in p.j.armas


def test_skill_study_can_repeat_same_day(app):
    p = fresh(app)
    p.j.curso_dia = p.dia
    before = p.j.hab["resistencia"]
    p.curso("resistencia")
    assert p.j.hab["resistencia"] == before
    p.cfg["cheat_estudiar"] = True
    p.curso("resistencia")
    first = p.j.hab["resistencia"]
    p.curso("resistencia")
    assert first > before and p.j.hab["resistencia"] > first


def test_qualification_sessions_repeat_immediately(app):
    p = fresh(app)
    p.cfg["cheat_estudiar"] = p.cfg["cheat_admision"] = True
    t = {"id": "test", "nombre": "Test", "sesiones": 4, "horas": 1, "precio": 10, "prestigio": 100}
    for i in range(4):
        p.hon_estudiar(t)
    assert p.j.titulos["test"]["ok"] and p.j.titulos["test"]["s"] == 4
    p.hon_estudiar(t)
    assert p.j.titulos["test"]["s"] == 4


def test_academy_ignores_standing_but_preserves_prerequisites(app):
    p = fresh(app)
    p.j.ciudadania = 0
    p.j.estrellas = 5
    t = {"id": "test", "nombre": "Test", "prestigio": 100}
    assert p.hon_titulo_motivo(t)
    p.cfg["cheat_admision"] = True
    assert not p.hon_titulo_motivo(t)
    t["requiere"] = "basic"
    assert p.hon_titulo_motivo(t)


def test_academy_entry_bypasses_closed_and_banned(app):
    p = fresh(app)
    academy = next(l for l in p.lugares.values() if l.tipo == "academia")
    p.cfg["cheat_admision"] = True
    p.lugar_abierto = lambda l: False
    p.entrada_vetada = lambda l: True
    p.hon_negativa = lambda l: True
    menus_juego.lugar(p, academy)
    assert app.pila[-1] is not p


def test_u_teleports_to_q_target(app):
    p = fresh(app)
    p.cfg["cheat_teleport"] = True
    q = enemy(p, distance=30)
    p.fijar(callar=True)
    assert p.objetivo is q
    p.tecla(type("Event", (), {"key": pygame.K_u, "mod": 0})())
    assert q.dist(*p.pos()) < 10


def test_u_teleports_to_gps(app):
    p = fresh(app)
    p.cfg["cheat_teleport"] = True
    l = next(l for l in p.mundo.lugares.values() if math.hypot(l.x - p.j.x, l.y - p.j.y) > 30)
    p.fijar_gps(l.x, l.y, l.nombre, callar=True)
    p.cheat_travel()
    assert math.hypot(p.j.x - l.x, p.j.y - l.y) < 10


def test_u_without_cheat_keeps_walking(app):
    p = fresh(app)
    l = next(iter(p.mundo.lugares.values()))
    p.fijar_gps(l.x, l.y, l.nombre, callar=True)
    before = p.pos()
    p.tecla(type("Event", (), {"key": pygame.K_u, "mod": 0})())
    assert p.pos() == before and p.paseo_auto


def test_lethal_runover_of_enemy_and_police(app):
    p = fresh(app)
    p.cfg["cheat_atropellar"] = True
    for tipo in ("enemigo", "policia"):
        q = enemy(p, tipo)
        q.salud = 10000
        p.danar_persona(q, 24, atropello=True)
        assert q.muerto


def test_runover_off_keeps_normal_damage(app):
    p = fresh(app)
    q = enemy(p)
    p.danar_persona(q, 24, atropello=True)
    assert not q.muerto and q.salud == 26


def test_actual_vehicle_collision_defeats_enemies_and_spares_allies(app):
    p = fresh(app)
    p.cfg["cheat_atropellar"] = True
    p.cfg["invulnerable"] = True
    v = car(p)
    p.j.veh = v
    v.vel = 4
    q = enemy(p)
    q.salud = 10000
    ally = enemy(p, "aliado")
    p._choques_jugador(v)
    assert q.muerto and not ally.muerto and v.salud == v.salud_max


def test_player_no_damage_still_works(app):
    p = fresh(app)
    p.cfg["invulnerable"] = True
    p.danar_jugador(10000, None)
    assert p.j.salud == p.j.salud_max and not p.transicion


def test_expunge_is_voluntary_and_retains_lifetime_stats(app):
    p = fresh(app)
    p.j.antecedentes = [{"d": 1, "g": 3, "t": "test", "c": 100}]
    p.j.stats["detenciones"] = 10
    p.cheat_expunge()
    assert p.j.antecedentes
    p.cfg["cheat_borrar"] = True
    assert p.j.antecedentes  # enabling is not the action
    police = next(l for l in p.lugares.values() if l.tipo == "comisaria")
    menus_juego._comisaria(p, police)
    m = app.pila[-1]
    action = next(o for o in m.opciones if o.texto in ("Borrar antecedentes penales", "Expunge criminal record"))
    action.accion()
    assert not p.j.antecedentes and p.j.stats["detenciones"] == 10


def test_ngplus_keeps_growth_qualifications_and_business_upgrades(app):
    p = fresh(app)
    p.cfg["cheat_ngplus"] = p.cfg["cheat_crecer"] = True
    p.j.cheat_bajas = 23
    p.cheat_sync_growth()
    p.j.titulos = {"test": {"s": 4, "ok": 3}, "partial": {"s": 2, "ok": 0}}
    p.j.empresa = {"bar_puerto": {"nivel": 3, "emp": 2, "rep": 85, "precios": "altos", "visto": 99}}
    p.j.propiedades.append("bar_puerto")
    old = copy.deepcopy(p.a_dict())
    read = menus_juego.leer_ranura
    try:
        menus_juego.leer_ranura = lambda r, *args: copy.deepcopy(old)
        menus_juego.partida_mas(app)
        app.pila[-1].opciones[0].accion()
    finally:
        menus_juego.leer_ranura = read
    new = app.partida
    assert new.j.cheat_bajas == 23 and new.j.salud_max == p.j.salud_max
    assert new.j.titulos == p.j.titulos
    assert new.j.empresa["bar_puerto"]["nivel"] == 3
    assert new.j.empresa["bar_puerto"]["emp"] == 2 and new.j.empresa["bar_puerto"]["visto"] == new.dia


def test_all_cheats_disabled_in_online_session(app):
    p = fresh(app)
    for row in OPTIONS:
        p.cfg[row[0]] = True
    p.cfg["invulnerable"] = True
    p.en_servidor = True
    assert not any(p.cheat_on(row[0]) for row in OPTIONS)
    assert not p.cheat_on("invulnerable")


def test_old_character_save_gets_safe_defaults(app):
    old = Jugador().a_dict()
    old.pop("cheat_bajas")
    old.pop("cheat_salud_aplicada")
    j = Jugador()
    j.de_dict(old)
    assert j.cheat_bajas == 0 and j.cheat_salud_aplicada == 0


def sea(p):
    from juego.mundo import Mar
    p.mundo = Mar({"id": "test_sea", "nombre": "Test sea", "ancho": 800, "alto": 600,
                   "lugares": [], "islas": [{"x": 400, "y": 300, "r": 60}]})
    p.j.x, p.j.y = 200, 300
    return p.mundo


def test_water_route_goes_around_island(app):
    p = fresh(app)
    world = sea(p)
    from juego.cheat_vehicles import segment_distance, water_route
    route = water_route(world, (200, 300), (600, 300))
    assert len(route) > 1
    last = (200, 300)
    for point in route:
        assert segment_distance((400, 300), last, point) >= 63
        last = point
    assert route[-1] == (600, 300)


def test_water_autopilot_navigates_and_stops_without_grounding(app):
    p = fresh(app)
    sea(p)
    model = next(m for m in p.datos["vehiculos"] if m.get("barco"))
    v = Vehiculo(model, 200, 300)
    p.j.veh = v
    p.cfg["cheat_piloto_agua"] = p.cfg["piloto_gps"] = True
    p.gps = {"dest": (600, 300), "nombre": "Port", "radio": 6}
    for _ in range(2400):
        p.conducir(0.05)
        assert p.mundo.superficie(v.x, v.y) == "agua"
        if math.hypot(v.x - 600, v.y - 300) <= 6 and v.vel == 0:
            break
    assert math.hypot(v.x - 600, v.y - 300) <= 6 and v.vel == 0


def test_water_autopilot_is_independently_switchable_and_manual_override(app):
    p = fresh(app)
    sea(p)
    v = Vehiculo(next(m for m in p.datos["vehiculos"] if m.get("barco")), 200, 300)
    p.j.veh = v
    p.cfg["piloto_gps"] = True
    p.gps = {"dest": (300, 300), "nombre": "Port", "radio": 6}
    assert not p.cheat_drive(v, 0.05, set())
    p.cfg["cheat_piloto_agua"] = True
    assert not p.cheat_drive(v, 0.05, {pygame.K_LEFT})
    assert p.cheat_drive(v, 0.05, set())
    p.cfg["cheat_piloto_agua"] = False
    assert not p.cheat_drive(v, 0.05, set()) and v.vel == 0


def test_invulnerability_protects_water_vehicle(app):
    p = fresh(app)
    sea(p)
    v = Vehiculo(next(m for m in p.datos["vehiculos"] if m.get("barco")), 200, 300)
    p.cfg["invulnerable"] = True
    v.salud = 1
    p._subir(v, False, callar=True)
    p.danar_vehiculo(v, 100000)
    p.explotar(v)
    assert p.j.veh is v and v.salud == v.salud_max
    p.salir_vehiculo(forzado=True)
    p.danar_vehiculo(v, 10)
    assert v.salud < v.salud_max


def test_flying_car_uses_copied_model_and_restores_on_exit(app):
    p = fresh(app)
    p.cfg["cheat_volar"] = True
    v = car(p)
    original = v.modelo
    p._subir(v, False, callar=True)
    assert v.modelo.get("vuela") and not original.get("vuela") and v.modelo is not original
    p.salir_vehiculo(forzado=True)
    assert v.modelo is original and not v.modelo.get("vuela")


def test_flying_boat_uses_flight_controls_and_can_land_on_water(app):
    p = fresh(app)
    app.vuelo_en_pruebas = True
    sea(p)
    p.cfg["cheat_volar"] = True
    v = Vehiculo(next(m for m in p.datos["vehiculos"] if m.get("barco")), 200, 300)
    p._subir(v, False, callar=True)
    v.fase, v.alt, v.vel = "vuelo", 30, 0
    assert p.vuelo_aterrizar(v) and v.fase == "aterrizando"
    assert v.modelo.get("vuela")


def test_disabling_flying_car_descends_and_restores_ground_model(app):
    p = fresh(app)
    app.vuelo_en_pruebas = True
    p.cfg["cheat_volar"] = True
    v = car(p)
    original = v.modelo
    p._subir(v, False, callar=True)
    v.fase, v.alt = "vuelo", 40
    p.cfg["cheat_volar"] = False
    for _ in range(300):
        p.conducir(0.05)
        if v.modelo is original:
            break
    assert p.j.veh is v and v.modelo is original and v.alt == 0


def test_flying_car_takes_off_with_normal_aircraft_keys(app):
    p = fresh(app)
    app.vuelo_en_pruebas = True
    p.cfg["cheat_volar"] = True
    v = car(p)
    p._subir(v, False, callar=True)
    app.teclas = {pygame.K_UP}
    for _ in range(400):
        p.conducir(0.05)
        if v.fase == "vuelo":
            break
    app.teclas = set()
    assert v.fase == "vuelo" and v.alt > 0


def test_air_gps_autopilot_takes_off_flies_and_lands(app):
    p = fresh(app)
    app.vuelo_en_pruebas = True
    model = next(m for m in p.datos["vehiculos"] if m.get("vuela") and not __import__("juego.vuelo", fromlist=["aeronave"]).aeronave(m)["pista"])
    v = Vehiculo(model, p.j.x, p.j.y)
    p._subir(v, False, callar=True)
    goal = p.mundo.punto_libre(v.x + 100, v.y + 100)
    p.gps = {"dest": goal, "nombre": "Landing", "radio": 8}
    p.cfg["piloto_gps"] = p.cfg["cheat_piloto_aire"] = True
    airborne = False
    for _ in range(1600):
        p.conducir(0.05)
        airborne |= v.alt > 0
        if airborne and math.dist((v.x, v.y), goal) <= 8 and v.fase == "tierra":
            break
    assert airborne and math.dist((v.x, v.y), goal) <= 8
    assert p.j.veh is v and v.vel == 0 and v.fase == "tierra"


def test_invulnerability_protects_local_aircraft_crash_and_forced_landing(app):
    p = fresh(app)
    app.vuelo_en_pruebas = True
    p.cfg["invulnerable"] = True
    v = Vehiculo(next(m for m in p.datos["vehiculos"] if m.get("vuela")), p.j.x, p.j.y)
    p._subir(v, False, callar=True)
    v.fase, v.alt, v.forzoso = "aterrizando", 0, True
    p._vuelo_toca_tierra(v)
    assert v.salud == v.salud_max
    p._vuelo_caida(v)
    assert v.salud == v.salud_max and p.j.salud == p.j.salud_max


def test_intercity_flight_autopilot_and_damage_protection(app):
    p = fresh(app)
    app.vuelo_en_pruebas = True
    p.cfg["invulnerable"] = True
    v = Vehiculo(next(m for m in p.datos["vehiculos"] if m.get("vuela")), p.j.x, p.j.y)
    p._subir(v, False, callar=True)
    destination = next(d for d in p.vuelo_destinos(v) if d["mapa"].id != p.mundo.id)
    from juego.vuelo_pantalla import Crucero
    cruise = Crucero(p, v, destination)
    assert cruise.auto
    cruise._dano(99, "collision")
    assert v.salud == v.salud_max
    original = list(cruise.pos)
    for _ in range(10):
        cruise.actualizar(0.05)
    assert cruise.auto and cruise.pos != original and v.salud == v.salud_max
    cruise._forzoso()
    assert v.salud == v.salud_max and p.j.salud == p.j.salud_max


def test_empty_vehicle_pursues_and_rams_hostile_enemy(app):
    p = fresh(app)
    p.cfg["cheat_vehiculos_aliados"] = True
    v = car(p)
    v.ia = "aparcado"
    q = enemy(p, distance=20)
    for _ in range(600):
        p.actualizar_vehiculos(0.05)
        if q.muerto:
            break
    assert q.muerto and p.j.veh is None


def test_empty_vehicle_toggle_stops_it_and_spares_player_and_allies(app):
    p = fresh(app)
    p.cfg["cheat_vehiculos_aliados"] = True
    v = car(p)
    q = enemy(p, distance=40)
    friend = enemy(p, "aliado", distance=2)
    p.actualizar_vehiculos(0.05)
    assert getattr(v, "_cheat_autonomous", False)
    p.cfg["cheat_vehiculos_aliados"] = False
    pos = (v.x, v.y)
    p.actualizar_vehiculos(0.05)
    assert v.vel == 0 and (v.x, v.y) == pos and not q.muerto and not friend.muerto
    assert p.j.salud == p.j.salud_max


def test_empty_vehicle_does_not_recruit_occupied_or_mission_vehicle(app):
    p = fresh(app)
    p.cfg["cheat_vehiculos_aliados"] = True
    enemy(p)
    occupied, mission = car(p), car(p)
    occupied.ocupado = True
    mission.tag = "objetivo"
    assert not p.cheat_empty_vehicle(occupied, 0.05)
    assert not p.cheat_empty_vehicle(mission, 0.05)


def test_abandoned_police_vehicle_targets_enemies_and_restores_on_toggle_off(app):
    p = fresh(app)
    p.cfg["cheat_vehiculos_aliados"] = True
    v = car(p)
    v.ia, v.desplegado, v.hostil = "policia", True, True
    q = enemy(p, distance=50)
    assert p.cheat_empty_vehicle(v, 0.05) and not v.hostil
    p.cfg["cheat_vehiculos_aliados"] = False
    assert not p.cheat_empty_vehicle(v, 0.05)
    assert v.vel == 0 and v.hostil and not q.muerto


def test_airplane_autopilot_can_take_off_with_runway_model(app):
    p = fresh(app)
    app.vuelo_en_pruebas = True
    from juego.vuelo import aeronave
    model = next(m for m in p.datos["vehiculos"] if m.get("vuela") and aeronave(m)["pista"])
    v = Vehiculo(model, p.j.x, p.j.y)
    p._subir(v, False, callar=True)
    p.gps = {"dest": p.mundo.punto_libre(v.x + 300, v.y + 100), "nombre": "Airport", "radio": 8}
    p.cfg["piloto_gps"] = p.cfg["cheat_piloto_aire"] = True
    for _ in range(1000):
        p.conducir(0.05)
        if v.fase == "vuelo":
            break
    assert v.fase == "vuelo" and v.alt > 0


def test_disabling_flight_over_sea_waits_for_land_for_a_car(app):
    p = fresh(app)
    app.vuelo_en_pruebas = True
    sea(p)
    p.cfg["cheat_volar"] = True
    v = car(p)
    p._subir(v, False, callar=True)
    v.fase, v.alt = "vuelo", 40
    p.cfg["cheat_volar"] = False
    p.cheat_sync_flight()
    assert v.modelo.get("vuela") and v.fase == "vuelo" and v.alt == 40


def owned_ammo(p, kind, clip=0, reserve=0):
    a = next(a for a in p.datos["armas"] if a["tipo"] == kind)
    p.j.armas[a["id"]] = {"cargador": clip, "reserva": reserve}
    p.j.arma = a["id"]
    p.j.t_ataque = 0
    return a, p.j.armas[a["id"]]


def ammo_drop(p, ident, amount, kind="municion"):
    o = Objeto(kind, kind, p.j.x + 100, p.j.y)
    o.arma, o.valor = ident, amount
    p.objetos.append(o)
    return o


def test_new_ammo_and_backpack_options_registered_and_default_off(app):
    p = fresh(app)
    keys = {"cheat_municion", "cheat_explosivos", "cheat_mochila"}
    assert keys <= {row[0] for row in OPTIONS}
    for enabled in keys:
        assert all(p.cfg[key] is False for key in keys)
        p.cfg[enabled] = True
        assert all(p.cfg[key] is False for key in keys - {enabled})
        p.cfg[enabled] = False


def test_infinite_firearm_shoots_at_zero_without_creating_or_spending_ammo(app):
    p = fresh(app)
    p.cfg["cheat_municion"] = True
    a, m = owned_ammo(p, "fuego")
    sounds = []
    p.son = lambda name, *args, **kwargs: sounds.append(name)
    for clip, reserve in ((0, 0), (2, 3)):
        m.update(cargador=clip, reserva=reserve)
        before = copy.deepcopy(m)
        for _ in range(3):
            p.j.t_ataque = 0
            p.atacar()
            assert m == before and p.j.t_ataque == a["cadencia"]
    assert sounds.count(a["sonido"]) == 6 and "sin_balas" not in sounds


def test_infinite_firearm_empty_magazine_still_damages_target(app):
    from juego import combate
    p = fresh(app)
    p.cfg["cheat_municion"] = True
    a, m = owned_ammo(p, "fuego")
    q = enemy(p)
    q.salud = 10000
    p.objetivo = q
    before = q.salud
    random_roll = combate.random.random
    try:
        combate.random.random = lambda: 0.0
        p.atacar()
    finally:
        combate.random.random = random_roll
    assert q.salud < before and m == {"cargador": 0, "reserva": 0}


def test_infinite_builtin_throwables_and_rockets_launch_with_zero_ammo(app):
    p = fresh(app)
    p.cfg["cheat_explosivos"] = True
    # Original/mod projectiles launch immediately; optional proximity mines have their own placement tests.
    explosives = [a for a in app.datos["armas"] if a["tipo"] == "explosivo"]
    assert explosives
    for a in explosives:
        p.j.arma = a["id"]
        for clip, reserve in ((0, 0), (1, 2)):
            m = p.j.armas[a["id"]] = {"cargador": clip, "reserva": reserve}
            before = copy.deepcopy(m)
            for _ in range(2):
                n = len(p.explosiones)
                p.j.t_ataque = 0
                p.atacar()
                assert len(p.explosiones) == n + 1
                assert p.explosiones[-1]["arma"] == a["id"] and m == before


def test_mod_explosive_infinity_uses_weapon_type(app):
    p = fresh(app)
    model = copy.deepcopy(next(a for a in p.datos["armas"] if a["tipo"] == "explosivo"))
    model.update(id="test_mod_throwable", nombre="Test mod throwable", cargador=2, balas=7)
    p.armas_d[model["id"]] = model
    p.orden_armas.append(model["id"])
    p.j.arma = model["id"]
    m = p.j.armas[model["id"]] = {"cargador": 0, "reserva": 0}
    p.cfg["cheat_municion"] = True
    assert not p.cheat_infinite_ammo()
    p.cfg["cheat_explosivos"] = True
    assert p.cheat_infinite_ammo() and p.cheat_ammo_capacity(model["id"]) == 10_000_000
    p.atacar()
    assert len(p.explosiones) == 1 and p.explosiones[0]["arma"] == model["id"]
    assert m == {"cargador": 0, "reserva": 0}


def test_ammo_toggles_are_independent_and_switching_off_restores_consumption(app):
    p = fresh(app)
    for kind, option, other in (("fuego", "cheat_municion", "cheat_explosivos"),
                                ("explosivo", "cheat_explosivos", "cheat_municion")):
        a, m = owned_ammo(p, kind, 1, 2)
        p.cfg[option], p.cfg[other] = False, True
        assert not p.cheat_infinite_ammo(a["id"])
        p.atacar()
        assert m["cargador"] + m["reserva"] == 2
        p.cfg[option] = True
        before = copy.deepcopy(m)
        p.j.t_ataque = 0
        p.atacar()
        assert m == before
        p.cfg[option] = False
        p.j.t_ataque = 0
        if kind == "fuego":
            p.recargar()
            p.j.t_ataque = 0
        p.atacar()
        assert m["cargador"] + m["reserva"] == 1


def test_infinite_reload_explains_no_reload_and_keeps_real_counts(app):
    p = fresh(app)
    said = []
    p.decir = lambda message, *args, **kwargs: said.append(message)
    for kind, option in (("fuego", "cheat_municion"), ("explosivo", "cheat_explosivos")):
        a, m = owned_ammo(p, kind, 0, 2)
        p.cfg[option] = True
        p.recargar()
        assert m == {"cargador": 0, "reserva": 2} and p.j.t_ataque == 0
        assert said and ("recargar" in said[-1].lower() or "reload" in said[-1].lower())
        p.cfg[option] = False
        p.recargar()
        assert m["cargador"] > 0 and m["cargador"] + m["reserva"] == 2


def test_online_attacks_consume_ammo_and_restore_normal_pickup_and_bag_limits(app):
    p = fresh(app)
    for key in ("cheat_municion", "cheat_explosivos", "cheat_mochila"):
        p.cfg[key] = True
    normal_bag = p.moc_capacidad()
    p.en_servidor = True
    # Exercise normal combat without connecting to a network or spawning peers.
    p.sv_ruido = lambda *args: None
    p.sv_objetivos = lambda *args: []
    for kind in ("fuego", "explosivo"):
        a, m = owned_ammo(p, kind, 1, 1)
        assert not p.cheat_infinite_ammo() and p.cheat_ammo_room(a["id"]) is None
        p.atacar()
        assert m["cargador"] + m["reserva"] == 1
        amount = p.cheat_ammo_capacity(a["id"]) + 5
        assert p.sumar_municion(a["id"], amount) == amount
        m.update(cargador=0, reserva=0)
        n = len(p.explosiones)
        p.j.t_ataque = 0
        p.atacar()
        assert m == {"cargador": 0, "reserva": 0} and len(p.explosiones) == n
    p.cfg["cheat_mochila"] = False
    expected_bag = p.moc_capacidad()
    p.cfg["cheat_mochila"] = True
    assert p.moc_capacidad() == expected_bag <= normal_bag
    ident = next(iter(CATALOGO))
    p.j.mochila = [{"id": ident, "robado": False} for _ in range(expected_bag + 1)]
    before = copy.deepcopy(p.j.mochila)
    assert not p.moc_meter(ident, callar=True) and p.j.mochila == before


def test_ammo_cheats_never_grant_an_unowned_weapon(app):
    p = fresh(app)
    p.cfg["cheat_municion"] = p.cfg["cheat_explosivos"] = True
    before = copy.deepcopy(p.j.armas)
    for a in p.datos["armas"]:
        if a["tipo"] not in ("fuego", "explosivo"):
            continue
        p.j.arma, p.j.t_ataque = a["id"], 0
        assert not p.cheat_infinite_ammo() and p.cheat_ammo_room(a["id"]) is None
        assert p.sumar_municion(a["id"], 100) == 0
        p.atacar()
        assert p.j.armas == before and not p.explosiones


def test_ammo_pickup_capacity_is_ten_million_including_expanded_magazine(app):
    p = fresh(app)
    for kind, option in (("fuego", "cheat_municion"), ("explosivo", "cheat_explosivos")):
        a, m = owned_ammo(p, kind)
        ident = a["id"]
        expected = 10_000_000
        assert p.cheat_ammo_capacity(ident) == expected
        assert p.cheat_ammo_room(ident) is None
        p.cfg[option] = True
        assert p.cheat_ammo_room(ident) == expected
        m["ampliado"] = True
        assert p.cheat_ammo_capacity(ident) == expected
        m.update(cargador=1, reserva=1)
        assert p.cheat_ammo_room(ident) == expected - 2


def test_real_ammo_additions_stop_at_ceiling_and_resume_uncapped_when_off(app):
    p = fresh(app)
    for kind, option in (("fuego", "cheat_municion"), ("explosivo", "cheat_explosivos")):
        a, m = owned_ammo(p, kind)
        ident = a["id"]
        p.cfg[option] = True
        cap = p.cheat_ammo_capacity(ident)
        m.update(cargador=1, reserva=max(0, cap - 3))
        before = copy.deepcopy(m)
        assert p.sumar_municion(ident, 100) == 2
        assert m["cargador"] == before["cargador"]
        assert m["cargador"] + m["reserva"] == cap
        assert p.cheat_ammo_room(ident) == 0
        at_cap = copy.deepcopy(m)
        assert p.sumar_municion(ident, 5) == 0 and m == at_cap
        p.cfg[option] = False
        assert p.cheat_ammo_room(ident) is None
        assert p.sumar_municion(ident, 5) == 5
        assert m["cargador"] + m["reserva"] == cap + 5


def test_enabling_infinity_preserves_preexisting_over_capacity_ammo(app):
    p = fresh(app)
    for kind, option in (("fuego", "cheat_municion"), ("explosivo", "cheat_explosivos")):
        a, m = owned_ammo(p, kind, 1, 10_000_123)
        before = copy.deepcopy(m)
        p.cfg[option] = True
        assert p.cheat_ammo_room(a["id"]) == 0
        assert p.sumar_municion(a["id"], 50) == 0 and m == before
        o = ammo_drop(p, a["id"], 50)
        p.recoger(o)
        assert o.recogido and o not in p.objetos and m == before
        p.atacar()
        assert m == before
        p.cfg[option] = False
        assert m == before


def test_full_ammo_pickups_are_consumed_once_without_overflow(app):
    p = fresh(app)
    p.cfg["cheat_recoger"] = True
    for kind, option in (("fuego", "cheat_municion"), ("explosivo", "cheat_explosivos")):
        a, m = owned_ammo(p, kind)
        ident = a["id"]
        p.cfg[option] = True
        cap = p.cheat_ammo_capacity(ident)
        m.update(cargador=1, reserva=cap - 2)
        pickups = [ammo_drop(p, ident, 100), ammo_drop(p, ident, 100, "arma")]
        p.cheat_collect()
        assert m["cargador"] + m["reserva"] == cap
        assert all(o.recogido and o not in p.objetos for o in pickups)
        at_cap = copy.deepcopy(m)
        for o in pickups:
            p.recoger(o)
        p.cheat_collect()
        assert m == at_cap
        extra = ammo_drop(p, ident, 5)
        p.cheat_collect()
        assert extra.recogido and extra not in p.objetos and m == at_cap
        p.cfg[option] = False
        uncapped = ammo_drop(p, ident, 5)
        p.cheat_collect()
        assert uncapped.recogido and m["cargador"] + m["reserva"] == cap + 5


def test_new_weapon_pickups_acquire_only_real_capped_ammo(app):
    p = fresh(app)
    p.cfg["cheat_recoger"] = True
    for kind, option in (("fuego", "cheat_municion"), ("explosivo", "cheat_explosivos")):
        a = next(a for a in p.datos["armas"] if a["tipo"] == kind)
        ident = a["id"]
        p.cfg[option] = True
        assert ident not in p.j.armas and not p.cheat_infinite_ammo(ident)
        o = ammo_drop(p, ident, 10_001_000, "arma")
        p.cheat_collect()
        assert o.recogido and ident in p.j.armas and p.cheat_infinite_ammo(ident)
        m = p.j.armas[ident]
        assert m["cargador"] + m["reserva"] == p.cheat_ammo_capacity(ident)
        assert set(m) == {"cargador", "reserva"}


def test_ammo_only_drop_does_not_acquire_a_missing_weapon(app):
    p = fresh(app)
    p.cfg["cheat_recoger"] = p.cfg["cheat_municion"] = p.cfg["cheat_explosivos"] = True
    before = copy.deepcopy(p.j.armas)
    for kind in ("fuego", "explosivo"):
        ident = next(a["id"] for a in p.datos["armas"] if a["tipo"] == kind)
        o = ammo_drop(p, ident, 100)
        p.cheat_collect()
        assert o.recogido and o not in p.objetos and p.j.armas == before


def test_unlimited_backpack_grows_with_actual_items_and_integer_headroom(app):
    p = fresh(app)
    base = p.moc_capacidad()
    p.cfg["cheat_mochila"] = True
    ident = max(CATALOGO, key=lambda ident: CATALOGO[ident]["peso"])
    weight = CATALOGO[ident]["peso"]
    limit = base // weight + 6
    assert not p.j.mochila
    for n in range(limit):
        assert p.moc_meter(ident, robado=bool(n % 2), callar=True)
        capacity = p.moc_capacidad()
        assert type(capacity) is int and capacity >= p.moc_usado() + weight
        assert capacity <= max(base, p.moc_usado() + max(o["peso"] for o in CATALOGO.values()))
        assert len(p.j.mochila) == n + 1
        assert p.j.mochila[-1] == {"id": ident, "robado": bool(n % 2)}
    assert p.moc_usado() > base and all(set(o) == {"id", "robado"} for o in p.j.mochila)


def test_unlimited_backpack_off_retains_items_and_restores_admission_limits(app):
    p = fresh(app)
    base = p.moc_capacidad()
    ident = next(iter(CATALOGO))
    p.cfg["cheat_mochila"] = True
    while p.moc_usado() <= base:
        assert p.moc_meter(ident, robado=True, callar=True)
    before = copy.deepcopy(p.j.mochila)
    p.cfg["cheat_mochila"] = False
    assert p.moc_capacidad() == base and p.j.mochila == before
    assert not p.moc_meter(ident, callar=True) and p.j.mochila == before
    p.cfg["cheat_mochila"] = True
    assert p.moc_meter(ident, callar=True) and len(p.j.mochila) == len(before) + 1


def test_auto_collect_needs_separate_backpack_toggle_when_full(app):
    p = fresh(app)
    p.cfg["cheat_recoger"] = True
    ident = next(iter(CATALOGO))
    p.j.mochila = [{"id": ident, "robado": False} for _ in range(p.moc_capacidad() + 1)]
    o = Objeto("valor", "valuable", p.j.x + 100, p.j.y)
    o.item, o.robado = ident, True
    p.objetos.append(o)
    before = copy.deepcopy(p.j.mochila)
    for _ in range(3):
        p.cheat_collect()
    assert o in p.objetos and not getattr(o, "recogido", False) and p.j.mochila == before
    p.cfg["cheat_mochila"] = True
    p.cheat_collect()
    assert o.recogido and o not in p.objetos
    assert p.j.mochila == before + [{"id": ident, "robado": True}]
    p.cheat_collect()
    assert len(p.j.mochila) == len(before) + 1


def test_ammo_and_overfull_backpack_save_without_changing_item_schema(app):
    p = fresh(app)
    base = p.moc_capacidad()
    for key in ("cheat_municion", "cheat_explosivos", "cheat_mochila"):
        p.cfg[key] = True
    a, m = owned_ammo(p, "fuego", 0, 10_000_123)
    m.update(ampliado=True, silenciador=True)
    owned_ammo(p, "explosivo", 0, 0)
    ident = next(iter(CATALOGO))
    p.j.mochila = [{"id": ident, "robado": bool(n % 2)} for n in range(base + 5)]
    arms, items = copy.deepcopy(p.j.armas), copy.deepcopy(p.j.mochila)
    app.empezar_partida(copy.deepcopy(p.a_dict()))
    loaded = app.partida
    assert loaded.j.armas == arms and loaded.j.mochila == items
    assert all(set(o) == {"id", "robado"} for o in loaded.j.mochila)
    assert loaded.cheat_ammo_room(a["id"]) == 0
    for key in ("cheat_municion", "cheat_explosivos", "cheat_mochila"):
        assert loaded.cfg[key] is True
        loaded.cfg[key] = False
    assert loaded.j.armas == arms and loaded.j.mochila == items
    assert loaded.moc_capacidad() == base


def test_new_game_plus_keeps_ammo_options_and_overfull_inventory(app):
    p = fresh(app)
    for key in ("cheat_ngplus", "cheat_municion", "cheat_explosivos", "cheat_mochila"):
        p.cfg[key] = True
    a, m = owned_ammo(p, "fuego", 0, 10_000_123)
    m["ampliado"] = True
    owned_ammo(p, "explosivo", 0, 0)
    ident = next(iter(CATALOGO))
    p.j.mochila = [{"id": ident, "robado": True} for _ in range(100)]
    arms, items = copy.deepcopy(p.j.armas), copy.deepcopy(p.j.mochila)
    old = copy.deepcopy(p.a_dict())
    read = menus_juego.leer_ranura
    try:
        menus_juego.leer_ranura = lambda r, *args: copy.deepcopy(old)
        menus_juego.partida_mas(app)
        app.pila[-1].opciones[0].accion()
    finally:
        menus_juego.leer_ranura = read
    new = app.partida
    assert new.j.armas == arms and new.j.mochila == items
    assert all(new.cfg[key] is True for key in ("cheat_municion", "cheat_explosivos", "cheat_mochila"))
    assert new.cheat_ammo_room(a["id"]) == 0 and new.moc_libre() > 0


def test_duplicate_weapon_withdrawal_keeps_excess_ammo_in_home_storage(app):
    from juego.i18n import tr
    from juego.mochila import menu_armario
    p = fresh(app)
    a, m = owned_ammo(p, "fuego")
    ident = a["id"]
    p.cfg["cheat_municion"] = True
    cap = p.cheat_ammo_capacity(ident)
    m.update(cargador=1, reserva=cap - 3)
    home = next(l for l in p.lugares.values() if l.tipo == "casa")
    storage = p.almacen(home.id)["armas"]
    storage[ident] = {"cargador": 5, "reserva": 45, "ampliado": True}
    menu_armario(p, home)
    menu = app.pila[-1]

    def withdraw():
        label = tr('Sacar {nombre}').format(nombre=a["nombre"])
        next(o for o in menu.opciones if o.texto == label).accion()

    withdraw()
    assert m["cargador"] + m["reserva"] == cap
    assert storage[ident]["cargador"] + storage[ident]["reserva"] == 48
    assert storage[ident]["ampliado"] is True
    before = copy.deepcopy(storage[ident])
    withdraw()
    assert storage[ident] == before and m["cargador"] + m["reserva"] == cap
    p.cfg["cheat_municion"] = False
    withdraw()
    assert ident not in storage and m["cargador"] + m["reserva"] == cap + 48


def test_storage_withdraw_and_store_cycle_preserves_all_rounds_and_upgrades(app):
    from juego.i18n import tr
    from juego.mochila import menu_armario
    p = fresh(app)
    a, m = owned_ammo(p, "fuego")
    ident = a["id"]
    p.cfg["cheat_municion"] = True
    cap = p.cheat_ammo_capacity(ident)
    m.update(cargador=1, reserva=cap - 3, silenciador=True)
    home = next(l for l in p.lugares.values() if l.tipo == "casa")
    storage = p.almacen(home.id)["armas"]
    storage[ident] = {"cargador": 5, "reserva": 45, "ampliado": True}
    total = cap - 2 + 50
    menu_armario(p, home)
    menu = app.pila[-1]

    def action(template):
        label = tr(template).format(nombre=a["nombre"])
        next(o for o in menu.opciones if o.texto == label).accion()

    action('Sacar {nombre}')
    action('Guardar {nombre}')
    assert ident not in p.j.armas
    assert storage[ident]["cargador"] + storage[ident]["reserva"] == total
    assert storage[ident]["ampliado"] is True and storage[ident]["silenciador"] is True
    action('Sacar {nombre}')
    restored = p.j.armas[ident]
    assert ident not in storage and restored["cargador"] + restored["reserva"] == total
    assert restored["ampliado"] is True and restored["silenciador"] is True


def test_unlimited_inventory_merchandise_headroom_is_finite_and_over_one_hundred(app):
    p = fresh(app)
    ident = next(iter(CATALOGO))
    p.j.mochila = [{"id": ident, "robado": False} for _ in range(p.moc_capacidad() + 1)]
    p.j.sustancias = {"test_merchandise": 250}
    p.cfg["cheat_mochila"] = True
    before = copy.deepcopy(p.j.sustancias)
    room = p.hueco_mercancia(1000)
    assert type(room) is int and 1000 <= room < 10000
    assert p.j.sustancias == before
    p.j.sustancias["test_merchandise"] += 1000
    assert p.carga() == 1250 and p.hueco_mercancia(1) >= 1
    assert type(p.moc_capacidad()) is int and p.moc_capacidad() > p.moc_usado()
    before = copy.deepcopy(p.j.sustancias)
    p.cfg["cheat_mochila"] = False
    assert p.hueco_mercancia(1000) == 0 and p.j.sustancias == before
    p.cfg["cheat_mochila"] = True
    p.en_servidor = True
    assert p.hueco_mercancia(1000) == 0 and p.j.sustancias == before


def test_ammo_shop_caps_partial_purchase_and_does_not_charge_at_full_capacity(app):
    p = fresh(app)
    a, m = owned_ammo(p, "fuego")
    p.cfg["cheat_municion"] = True
    cap = p.cheat_ammo_capacity(a["id"])
    m.update(cargador=0, reserva=cap - 1)
    store = next(l for l in p.lugares.values() if l.tipo == "armeria")
    menus_juego._armeria(p, store)
    menu = app.pila[-1]

    def buy():
        next(o for o in menu.opciones if a["nombre"] in o.texto and o.texto.startswith(("Munici\u00f3n para ", "Ammunition for "))).accion()

    money = p.j.dinero
    buy()
    assert m["cargador"] + m["reserva"] == cap and p.j.dinero < money
    money, before = p.j.dinero, copy.deepcopy(m)
    buy()
    buy()
    assert p.j.dinero == money and m == before
    p.cfg["cheat_municion"] = False
    buy()
    assert p.j.dinero < money and m["cargador"] + m["reserva"] == cap + a["balas"]


def test_unlimited_inventory_withdraws_large_merchandise_batches_with_full_bag(app):
    from juego.i18n import tr
    from juego.mochila import menu_armario
    p = fresh(app)
    p.cfg["cheat_mochila"] = True
    ident = next(iter(CATALOGO))
    p.j.mochila = [{"id": ident, "robado": False} for _ in range(100)]
    p.j.sustancias = {"pastillas": 250}
    home = next(l for l in p.lugares.values() if l.tipo == "casa")
    storage = p.almacen(home.id)
    storage["sust"] = {"pastillas": 1000, "polvo": 25}
    menu_armario(p, home)
    menu = app.pila[-1]
    label = tr('Sacar mercanc\u00eda: hay {sum} unidades').format(sum=1025)
    next(o for o in menu.opciones if o.texto == label).accion()
    assert p.j.sustancias == {"pastillas": 1250, "polvo": 25}
    assert storage["sust"] == {} and len(p.j.mochila) == 100
    p.cfg["cheat_mochila"] = False
    storage["sust"] = {"pastillas": 10}
    menu.refrescar(False)
    label = tr('Sacar mercanc\u00eda: hay {sum} unidades').format(sum=10)
    next(o for o in menu.opciones if o.texto == label).accion()
    assert p.j.sustancias == {"pastillas": 1250, "polvo": 25}
    assert storage["sust"] == {"pastillas": 10}


def test_unlimited_inventory_supplier_purchase_above_normal_merchandise_cap(app):
    from juego import menus_adultos
    from juego.i18n import tr
    p = fresh(app)
    p.cfg["adultos"] = True
    app.aplicar_adultos()
    try:
        p.cfg["cheat_mochila"] = True
        ident = next(iter(CATALOGO))
        p.j.mochila = [{"id": ident, "robado": False} for _ in range(100)]
        substance = next(s for s in p.dato_adulto("sustancias") if not s.get("legal"))
        p.j.sustancias = {substance["id"]: 150}
        store = next(l for l in p.lugares.values() if l.tipo == "proveedor")
        menus_adultos.proveedor(p, store)
        next(o for o in app.pila[-1].opciones if o.texto.startswith(substance["nombre"] + ":")).accion()
        buy = next(o for o in app.pila[-1].opciones if o.texto == tr("Comprar 10"))
        money = p.j.dinero
        buy.accion()
        assert p.j.sustancias[substance["id"]] == 160 and p.j.dinero < money
        p.cfg["cheat_mochila"] = False
        money = p.j.dinero
        buy.accion()
        assert p.j.sustancias[substance["id"]] == 160 and p.j.dinero == money
    finally:
        p.cfg["adultos"] = False
        app.aplicar_adultos()


def test_unlimited_inventory_lab_production_above_normal_merchandise_cap(app):
    from juego import laboratorio
    from juego.i18n import tr
    from juego.menus import Menu, Opcion
    p = fresh(app)
    p.cfg["adultos"] = p.cfg["cheat_mochila"] = True
    p.cfg["minijuego_laboratorio"] = False
    home = next(l for l in p.lugares.values() if l.tipo == "casa")
    p.j.propiedades.append(home.id)
    p.j.laboratorios.append(home.id)
    p.j.material = 2
    p.j.sustancias = {"cristal": 150}
    ident = next(iter(CATALOGO))
    p.j.mochila = [{"id": ident, "robado": False} for _ in range(100)]
    p.delito = lambda *args, **kwargs: None
    laboratorio.opciones_casa(p, home, Menu, Opcion)[0].accion()
    substance = p.sustancia("cristal")
    label = tr('Fabricar {lower}').format(lower=substance["nombre"].lower())
    produce = next(o for o in app.pila[-1].opciones if o.texto == label)
    produce.accion()
    expected = int(round(4 + 12 * laboratorio.CALIDAD_SIN_MINIJUEGO))
    assert p.j.sustancias["cristal"] == 150 + expected and p.j.material == 1
    assert p.almacen(home.id)["sust"] == {}
    p.cfg["cheat_mochila"] = False
    produce.accion()
    assert p.j.sustancias["cristal"] == 150 + expected and p.j.material == 1
    p.cfg["cheat_mochila"] = True
    p.en_servidor = True
    produce.accion()
    assert p.j.sustancias["cristal"] == 150 + expected and p.j.material == 1



def test_all_business_upgrades_ignore_prestige_and_keep_cost(app):
    p = fresh(app)
    businesses = [l for l in p.lugares.values() if l.tipo == "negocio"]
    assert businesses
    p.j.ciudadania = 0
    p.j.titulos = {"direccion": {"s": 1, "ok": 1}}
    upgrade = p.hon_mejora(4)
    assert upgrade and upgrade.get("prestigio", 0) > 0
    for l in businesses:
        p.j.propiedades.append(l.id)
        e = p.hon_emp(l)
        e["nivel"] = 3
        p.cfg["cheat_negocios"] = False
        assert p.hon_mejora_motivo(l)
        p.cfg["cheat_negocios"] = True
        assert not p.hon_mejora_motivo(l)
        before = p.j.dinero
        p.hon_mejorar(l)
        assert e["nivel"] == 4
        assert p.j.dinero == before - p.hon_mejora_coste(l, upgrade)
        assert p.hon_mejora_motivo(l)  # Still respects the highest upgrade.


def test_business_upgrade_still_requires_qualification(app):
    p = fresh(app)
    l = next(l for l in p.lugares.values() if l.tipo == "negocio")
    p.j.propiedades.append(l.id)
    p.hon_emp(l)["nivel"] = 3
    p.j.ciudadania = 0
    p.j.titulos = {}
    p.cfg["cheat_negocios"] = True
    before = p.j.dinero
    assert p.hon_mejora_motivo(l)
    p.hon_mejorar(l)
    assert p.hon_emp(l)["nivel"] == 3 and p.j.dinero == before


def test_business_upgrade_prestige_cheat_disabled_online(app):
    p = fresh(app)
    l = next(l for l in p.lugares.values() if l.tipo == "negocio")
    p.hon_emp(l)["nivel"] = 3
    p.j.ciudadania = 0
    p.j.titulos = {"direccion": {"s": 1, "ok": 1}}
    p.cfg["cheat_negocios"] = True
    assert not p.hon_mejora_motivo(l)
    p.en_servidor = True
    assert p.hon_mejora_motivo(l)


def test_f_enters_q_police_helicopter_and_detaches_pursuit(app):
    p = fresh(app)
    app.vuelo_en_pruebas = True
    p.cfg["cheat_entrar"] = True
    p._heli_llega()
    v = p.heli["veh"]
    v.x, v.y = p.j.x + 100, p.j.y
    p.fijar(any_=True, callar=True)
    assert p.objetivo is v
    assert v.volando and v.ocupado
    p.entrar_salir()
    assert p.j.veh is v and v in p.vehiculos
    assert p.heli is None and v.ia is None and v.tag is None
    assert not v.volando and not v.ocupado and not v.hostil
    assert v.fase == "vuelo" and v.alt > 0 and v.queroseno > 0
    assert p.objetivo is None
    xy = p.pos()
    p._helicoptero(0.05)
    p.actualizar_vehiculos(0.05)
    assert p.j.veh is v and v in p.vehiculos and p.pos() == xy
    p.cfg["cheat_entrar"] = False
    assert p.j.veh is v
    p.salir_vehiculo(forzado=True)
    assert p.j.veh is None and v in p.vehiculos and v.fase == "tierra"


def test_f_selected_vehicle_retains_stock_rules_off_and_online(app):
    p = fresh(app)
    p._heli_llega()
    v = p.heli["veh"]
    p.objetivo = v
    p.entrar_salir()
    assert p.j.veh is None and p.heli["veh"] is v
    p.cfg["cheat_entrar"] = True
    p.en_servidor = True
    assert p.cheat_enter_target() is False
    assert p.j.veh is None and p.heli["veh"] is v


def test_f_ignores_removed_destroyed_and_coordinate_only_targets(app):
    p = fresh(app)
    p.cfg["cheat_entrar"] = True
    v = car(p)
    v.x += 100
    p.objetivo = v
    v.muerto = True
    assert p.cheat_enter_target() is False
    v.muerto = False
    p.vehiculos.remove(v)
    assert p.cheat_enter_target() is False
    p.objetivo = None
    p.vehiculos.append(v)
    p.fijar_gps(v.x, v.y, v.nombre, callar=True)
    assert p.cheat_enter_target() is False
    assert p.j.veh is None


def test_f_q_target_takes_priority_over_gps_vehicle(app):
    p = fresh(app)
    p.cfg["cheat_entrar"] = True
    q = car(p)
    q.x += 60
    g = car(p)
    g.x += 40
    p.fijar_gps(g.x, g.y, g.nombre, sigue=g, cosa=g, callar=True)
    p.objetivo = q
    p.entrar_salir()
    assert p.j.veh is q and g in p.vehiculos

def test_f_enters_gps_u_vehicle_across_models_and_occupants(app):
    models = []
    p = fresh(app)
    for predicate in (lambda m: not m.get("vuela") and not m.get("barco"),
                      lambda m: m.get("barco"), lambda m: m.get("vuela")):
        models.append(next(m for m in p.datos["vehiculos"] if predicate(m)))
    for model in models:
        for ia in ("policia", "enemigos", "ambulancia", "trafico", "barco"):
            p = fresh(app)
            p.cfg["cheat_entrar"] = True
            p.cfg["invulnerable"] = True
            v = Vehiculo(model, p.j.x + 100, p.j.y + 70, ia=ia)
            v.cerrado = v.ocupado = v.hostil = True
            v.vel, v.ardiendo, v.salud = 35.0, 4.0, 1.0
            p.vehiculos.append(v)
            p.fijar_gps(v.x, v.y, v.nombre, sigue=v, cosa=v, callar=True)
            p.tecla_pie(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_u, mod=0), False)
            assert p.paseo_auto
            p.entrar_salir()
            assert p.j.veh is v and p.pos() == (v.x, v.y)
            assert not v.cerrado and not v.ocupado and not v.hostil
            assert not p.paseo_auto and v.vel == 0
            assert v.salud == v.salud_max and v.ardiendo < 0


def test_f_preserves_enemy_passengers_when_taking_their_vehicle(app):
    p = fresh(app)
    p.cfg["cheat_entrar"] = True
    v = car(p)
    v.x += 80
    v.ia, v.ocupado, v.hostil, v.tag = "enemigos", True, True, "enemigos"
    q = Persona("enemigo", v.x, v.y)
    q.hostil = True
    v.pasajeros = [q]
    p.objetivo = v
    p.entrar_salir()
    assert p.j.veh is v and q in p.personas and not q.muerto
    assert not v.pasajeros and v.tag is None
    assert p.j.stats["enemigos"] == 0

def test_f_enters_air_vehicle_after_u_teleport(app):
    p = fresh(app)
    p.cfg["cheat_entrar"] = p.cfg["cheat_teleport"] = True
    p._heli_llega()
    v = p.heli["veh"]
    p.fijar_gps(v.x, v.y, v.nombre, sigue=v, cosa=v, callar=True)
    p.tecla_pie(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_u, mod=0), False)
    assert p.j.veh is None and p.gps["cosa"] is v
    p.entrar_salir()
    assert p.j.veh is v and p.heli is None and v in p.vehiculos


def test_f_targeted_entry_stays_off_during_transition(app):
    p = fresh(app)
    p.cfg["cheat_entrar"] = True
    v = car(p)
    v.x += 60
    p.objetivo = v
    p.transicion = True
    assert p.cheat_enter_target() is False
    assert p.j.veh is None

def test_f_transfers_from_moving_and_airborne_vehicle(app):
    for flight in (False, True):
        p = fresh(app)
        p.cfg["cheat_entrar"] = p.cfg["invulnerable"] = True
        p.cfg["cheat_volar"] = flight
        app.vuelo_en_pruebas = flight
        old = car(p)
        original = old.modelo
        p._subir(old, False)
        old.vel = 25.0
        if flight:
            old.fase, old.alt = "vuelo", 80.0
            assert old.modelo.get("vuela")
        new = car(p)
        new.x += 100
        new.cerrado, new.ocupado = True, True
        p.objetivo = new
        p.entrar_salir()
        assert p.j.veh is new and p.pos() == (new.x, new.y)
        assert old in p.vehiculos and old.modelo is original and old.vel == 0
        assert not hasattr(old, "_cheat_ground_model")
        if flight:
            assert old.fase == "tierra" and old.alt == 0
        old.salud -= 10
        assert not p.cheat_repair(old)
        assert old.salud < old.salud_max
        assert p.cheat_repair(new)


def test_f_no_other_target_keeps_exit_and_landing_controls(app):
    p = fresh(app)
    p.cfg["cheat_entrar"] = True
    v = car(p)
    p._subir(v, False)
    v.vel = 20.0
    p.entrar_salir()
    assert p.j.veh is v
    v.vel = 0.0
    p.fijar_gps(v.x, v.y, v.nombre, sigue=v, cosa=v, callar=True)
    p.entrar_salir()
    assert p.j.veh is None
    p = fresh(app)
    app.vuelo_en_pruebas = True
    p.cfg["cheat_entrar"] = True
    model = next(m for m in p.datos["vehiculos"] if m.get("vuela"))
    v = Vehiculo(model, p.j.x, p.j.y)
    p.vehiculos.append(v)
    p._subir(v, False)
    v.fase, v.alt = "vuelo", 60.0
    p.objetivo = v
    p.entrar_salir()
    assert p.j.veh is v and v.fase == "aterrizando"


def test_f_transfers_from_friendly_passenger_seat(app):
    p = fresh(app)
    p.cfg["cheat_entrar"] = True
    p.pasajero = "friend"
    v = car(p)
    v.x += 70
    p.objetivo = v
    p.entrar_salir()
    assert p.pasajero is None and p.j.veh is v


# Append to test_cheats.py: uses its fresh/enemy helpers and imported entities.

def _reflection_shooter(p, weapon="pistola", tipo="enemigo", distance=10):
    q = enemy(p, tipo=tipo, distance=distance)
    q.arma = weapon
    q.estado = "quieto"
    q.t_disparo = 0
    q.punteria = 0
    q.salud = 100000
    return q


def test_reflected_firearm_hits_original_shooter_without_target_lock(app):
    p = fresh(app)
    p.cfg["cheat_reflejar"] = True
    q = _reflection_shooter(p)
    bystander = Persona("civil", p.j.x + 40, p.j.y)
    bystander.estado = "quieto"
    p.personas.append(bystander)
    p.objetivo = bystander
    health, other, shooter = p.j.salud, bystander.salud, q.salud
    p.actualizar_personas(0.01)
    assert p.j.salud == health and bystander.salud == other
    assert q.salud == shooter - p.armas_d[q.arma]["dano"] * 0.4
    assert q.t_disparo > 0


def test_reflection_protects_occupied_land_water_and_air_vehicles(app):
    for category in ("land", "water", "air"):
        for invulnerable in (False, True):
            p = fresh(app)
            p.cfg["cheat_reflejar"] = True
            p.cfg["invulnerable"] = invulnerable
            model = next(m for m in p.datos["vehiculos"] if
                         (bool(m.get("vuela")) if category == "air" else
                          bool(m.get("barco")) and not m.get("vuela") if category == "water" else
                          not m.get("vuela") and not m.get("barco")))
            v = Vehiculo(model, p.j.x, p.j.y)
            p.vehiculos.append(v)
            p.j.veh = v
            q = _reflection_shooter(p)
            health, vehicle, shooter = p.j.salud, v.salud, q.salud
            p.actualizar_personas(0.01)
            assert p.j.salud == health and v.salud == vehicle
            assert q.salud < shooter


def test_police_and_explosive_typed_shots_return_as_well(app):
    p = fresh(app)
    explosive_ids = [a["id"] for a in p.datos["armas"] if a["tipo"] == "explosivo"]
    for weapon in ["pistola"] + explosive_ids + ["reflection_mod_rocket"]:
        p = fresh(app)
        p.cfg["cheat_reflejar"] = True
        p.j.estrellas = 3
        if weapon == "reflection_mod_rocket":
            a = dict(next(a for a in p.datos["armas"] if a["tipo"] == "explosivo"))
            a["id"] = weapon
            p.armas_d[weapon] = a
        q = _reflection_shooter(p, weapon=weapon, tipo="policia")
        health, shooter = p.j.salud, q.salud
        p.actualizar_personas(0.01)
        assert p.j.salud == health
        assert q.salud == shooter - p.armas_d[weapon]["dano"] * 0.4
        assert not p.explosiones


def test_reflection_off_restores_incoming_shot_damage(app):
    from juego import combate
    p = fresh(app)
    q = _reflection_shooter(p)
    q.punteria = 1
    health, shooter = p.j.salud, q.salud
    saved = combate.random.random
    combate.random.random = lambda: 0
    try:
        p.actualizar_personas(0.01)
    finally:
        combate.random.random = saved
    assert p.j.salud < health and q.salud == shooter


def test_reflection_does_not_return_melee_or_player_explosions(app):
    from juego import combate
    p = fresh(app)
    p.cfg["cheat_reflejar"] = True
    q = _reflection_shooter(p, weapon="punos", distance=1)
    health, shooter = p.j.salud, q.salud
    saved = combate.random.random
    combate.random.random = lambda: 0
    try:
        p.actualizar_personas(0.01)
    finally:
        combate.random.random = saved
    assert p.j.salud < health and q.salud == shooter
    p.personas = []
    health = p.j.salud
    p._estallar({"x": p.j.x, "y": p.j.y, "radio": 8, "dano": 10, "arma": "granada"})
    assert p.j.salud < health


def test_reflection_never_targets_missing_dead_or_online_sources(app):
    p = fresh(app)
    p.cfg["cheat_reflejar"] = True
    q = _reflection_shooter(p)
    a = p.armas_d[q.arma]
    health = q.salud
    p.en_servidor = True
    assert not p.reflejar_disparo(q, a) and q.salud == health
    p.en_servidor = False
    p.personas.remove(q)
    assert not p.reflejar_disparo(q, a) and q.salud == health
    p.personas.append(q)
    q.muerto = True
    assert not p.reflejar_disparo(q, a) and q.salud == health
    assert not p.reflejar_disparo(None, a)


def test_reflected_kill_uses_normal_growth_once(app):
    p = fresh(app)
    p.cfg["cheat_reflejar"] = p.cfg["cheat_crecer"] = True
    q = _reflection_shooter(p)
    q.salud = 1
    p.actualizar_personas(0.01)
    assert q.muerto and p.j.cheat_bajas == 1
    p.actualizar_personas(0.01)
    assert p.j.cheat_bajas == 1


def test_reflection_is_disabled_for_actual_online_npc_shots(app):
    from juego import combate
    p = fresh(app)
    p.cfg["cheat_reflejar"] = True
    p.cfg["defensa_propia"] = False
    p.en_servidor = True
    q = _reflection_shooter(p)
    q.punteria = 1
    health, shooter = p.j.salud, q.salud
    saved = combate.random.random
    combate.random.random = lambda: 0
    try:
        p.actualizar_personas(0.01)
    finally:
        combate.random.random = saved
    assert p.j.salud < health and q.salud == shooter


# Append to test_cheats.py; uses its fresh helper and existing imports.

def test_infinite_focus_backspace_starts_at_zero_and_does_not_drain(app):
    p = fresh(app)
    p.cfg["cheat_foco"] = True
    p.j.foco = 0.0
    ev = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_BACKSPACE, mod=0, unicode="")
    p.tecla(ev)
    assert p.lento and p.foco_infinito()
    for _ in range(1000):
        assert p._paso_lento(0.05) == 0.05 * 0.4
    assert p.lento and p.j.foco == 100.0
    p.tecla(ev)
    assert not p.lento and p.j.foco == 100.0


def test_infinite_focus_off_resumes_normal_drain_from_full_meter(app):
    p = fresh(app)
    p.cfg["cheat_foco"] = True
    p.j.foco = 0.5
    p.alternar_lento()
    assert p._paso_lento(1) == 0.4 and p.j.foco == 100.0
    p.cfg["cheat_foco"] = False
    assert p._paso_lento(0.05) == 0.05 * 0.4
    assert p.lento and p.j.foco == 99.0
    assert p._paso_lento(5) == 5
    assert not p.lento and p.j.foco == 0.0
    p._paso_lento(1)
    assert p.j.foco == 3.0


def test_focus_normal_threshold_drain_and_bounded_recharge_remain(app):
    p = fresh(app)
    p.j.foco = 14.0
    p.alternar_lento()
    assert not p.lento
    p.j.foco = 20.0
    p.alternar_lento()
    assert p.lento
    assert p._paso_lento(0.25) == 0.1 and p.j.foco == 15.0
    assert p._paso_lento(1) == 1 and not p.lento and p.j.foco == 0.0
    p._paso_lento(100)
    assert p.j.foco == 100.0
    p.cfg["cheat_foco"] = True
    p.j.foco = 97.0
    p._paso_lento(0.01)
    assert p.j.foco == 100.0


def test_infinite_focus_is_disabled_in_server_and_connected_friend_sessions(app):
    from types import SimpleNamespace
    for mode in ("server", "friends"):
        p = fresh(app)
        p.cfg["cheat_foco"] = True
        p.j.foco = 0.0
        if mode == "server":
            p.en_servidor = True
        else:
            p.red = SimpleNamespace(conectado=True)
        try:
            assert not p.foco_infinito()
            p.alternar_lento()
            assert not p.lento
            p.j.foco = 50.0
            p.lento = True
            assert p._paso_lento(1) == 0.4
            assert p.j.foco == 30.0
        finally:
            p.red = None
            p.en_servidor = False


def test_infinite_focus_feedback_and_character_save_keep_real_meter(app):
    from juego.cheats import text
    p = fresh(app)
    p.j.foco = 7.5
    menu_option(app).accion()
    focus_index = next(i for i, row in enumerate(OPTIONS) if row[0] == "cheat_foco")
    app.pila[-1].opciones[focus_index].ajuste(1)
    assert p.cfg["cheat_foco"] and p.j.foco == 100.0
    app.cerrar(app.pila[-1])
    said = []
    p.decir = lambda message, *args, **kwargs: said.append(message)
    p.alternar_lento()
    assert text("Concentración infinita", "Infinite focus") in said[-1] and "100" in said[-1]
    p.estado()
    assert text("Concentración infinita", "Infinite focus") in said[-1] and "100" in said[-1]
    p._paso_lento(10)
    data = copy.deepcopy(p.j.a_dict())
    assert data["foco"] == 100.0 and math.isfinite(data["foco"])
    j = Jugador()
    j.de_dict(data)
    assert j.foco == 100.0
    saved = copy.deepcopy(p.a_dict())
    saved["jugador"]["foco"] = 7.5
    app.empezar_partida(saved)
    assert app.partida.j.foco == 100.0



def _slow_world_ready(p):
    p.cfg["cheat_foco"] = True  # These cases isolate world physics from focus exhaustion.
    p.t_poblar = 999
    p.cfg["sin_policia"] = True
    p.cfg["peatones"] = False
    p.cfg["trafico"] = False


def _slow_world_clear_heading(p):
    for heading in (0, 90, 180, 270):
        r = math.radians(heading)
        if all(p.mundo.transitable(p.j.x + math.sin(r) * n / 4, p.j.y + math.cos(r) * n / 4) for n in range(1, 13)):
            return heading
    raise AssertionError("No clear player movement direction")


def test_slow_world_keeps_walking_running_and_gps_walk_normal(app):
    for mode in ("walk", "run", "gps"):
        distances = []
        for enabled in (False, True):
            p = fresh(app)
            _slow_world_ready(p)
            p.cfg["cheat_tiempo"] = enabled
            heading = _slow_world_clear_heading(p)
            p.cfg["movimiento"] = "giro"
            p.j.rumbo = heading
            app.teclas = {pygame.K_UP}
            if mode == "run":
                app.teclas.add(pygame.K_LSHIFT)
            if mode == "gps":
                app.teclas = set()
                r = math.radians(heading)
                p.fijar_gps(p.j.x + math.sin(r) * 8, p.j.y + math.cos(r) * 8, "Walk target", callar=True)
                p.paseo_auto = True
            start = p.pos()
            p.actualizar(0.04)
            distances.append(math.dist(start, p.pos()))
        assert distances[0] > 0
        assert math.isclose(distances[0], distances[1], abs_tol=1e-8)


def test_slow_world_keeps_land_water_air_driving_and_swimming_normal(app):
    for kind in ("land", "boat", "air", "swim", "boat_auto", "air_auto"):
        distances = []
        for enabled in (False, True):
            p = fresh(app)
            _slow_world_ready(p)
            p.cfg["cheat_tiempo"] = enabled
            p.cfg["conduccion"] = "libre"
            p.cfg["vuelo_combustible"] = False
            if kind in ("boat", "swim", "boat_auto"):
                sea(p)
                heading = 90
            else:
                heading = _slow_world_clear_heading(p)
            app.teclas = {pygame.K_RIGHT} if kind == "swim" else {pygame.K_UP}
            if kind != "swim":
                predicate = (lambda m: m.get("barco")) if kind.startswith("boat") else (lambda m: m.get("vuela")) if kind.startswith("air") else (lambda m: not m.get("barco") and not m.get("vuela"))
                model = next(m for m in p.datos["vehiculos"] if predicate(m))
                v = Vehiculo(model, p.j.x, p.j.y)
                p.vehiculos.append(v)
                p._subir(v, False, callar=True)
                v.rumbo, v.dir, v.vel = heading, int(heading // 90), 8.0
                if kind.startswith("air"):
                    app.vuelo_en_pruebas = True
                    v.fase, v.alt, v.queroseno = "vuelo", 80.0, 100.0
                if kind.endswith("auto"):
                    app.teclas = set()
                    p.cfg["piloto_gps"] = True
                    p.cfg["cheat_piloto_agua" if kind.startswith("boat") else "cheat_piloto_aire"] = True
                    r = math.radians(heading)
                    p.fijar_gps(v.x + math.sin(r) * 150, v.y + math.cos(r) * 150, "Pilot target", callar=True)
            start = p.pos()
            p.actualizar(0.04)
            distances.append(math.dist(start, p.pos()))
        assert distances[0] > 0, kind
        assert math.isclose(distances[0], distances[1], abs_tol=1e-8), (kind, distances)


def test_slow_world_quarters_traffic_calendar_and_deadline_clock(app):
    samples = []
    for enabled in (False, True):
        p = fresh(app)
        _slow_world_ready(p)
        sea(p)
        p.cfg["cheat_tiempo"] = enabled
        model = next(m for m in p.datos["vehiculos"] if m.get("barco"))
        v = Vehiculo(model, 200, 360, d=1, ia="barco")
        v.destino, v.vel, v.vel_obj = (600, 360), 10.0, 10.0
        p.vehiculos.append(v)
        x, clock, timeline = v.x, p.reloj, p.t
        p.actualizar(0.04)
        samples.append((v.x - x, p.reloj - clock, p.t - timeline))
    assert all(x > 0 for x in samples[0])
    assert all(math.isclose(slow, normal * 0.25, abs_tol=1e-8) for normal, slow in zip(samples[0], samples[1]))


def test_slow_world_quarters_hostile_attack_timer_and_keeps_player_cadence(app):
    samples = []
    for enabled in (False, True):
        p = fresh(app)
        _slow_world_ready(p)
        p.cfg["cheat_tiempo"] = enabled
        q = enemy(p, distance=1)
        q.t_disparo = 10.0
        p.j.t_ataque = 0.9
        p.explosiones.append({"t": 2.0})
        p.actualizar(0.04)
        samples.append((10.0 - q.t_disparo, p.j.t_ataque, p.explosiones[0]["t"]))
    assert math.isclose(samples[0][0], 0.04, abs_tol=1e-8)
    assert math.isclose(samples[1][0], 0.01, abs_tol=1e-8)
    assert all(math.isclose(s[1], 0.86, abs_tol=1e-8) and math.isclose(s[2], 1.96, abs_tol=1e-8) for s in samples)


def test_slow_world_does_not_stack_focus_multiplier(app):
    p = fresh(app)
    _slow_world_ready(p)
    p.cfg["cheat_tiempo"] = p.cfg["cheat_foco"] = True
    p.lento = True
    p.j.foco = 71.0
    p.j.t_ataque = 0.9
    before = p.t
    p.actualizar(0.04)
    assert math.isclose(p.t - before, 0.01, abs_tol=1e-8)
    assert math.isclose(p.j.t_ataque, 0.86, abs_tol=1e-8)
    assert p.j.foco == 100.0 and p.lento
    p.cfg["cheat_tiempo"] = False
    p.actualizar(0.04)
    assert math.isclose(p.j.t_ataque, 0.844, abs_tol=1e-8)


def test_slow_world_is_disabled_for_server_and_peer_connections(app):
    for kind in ("server", "peer"):
        p = fresh(app)
        p.cfg["cheat_tiempo"] = True
        if kind == "server":
            p.en_servidor = True
        else:
            p.online_activo = lambda: True
        calls = {}
        methods = ("_tiempo", "caminar", "actualizar_capo", "actualizar_vehiculos", "actualizar_chofer", "actualizar_personas", "actualizar_policia", "actualizar_combate", "actualizar_mision", "actualizar_trabajo", "actualizar_extras", "actualizar_adultos", "actualizar_calle", "actualizar_reconquista", "actualizar_guerra", "actualizar_domicilio", "actualizar_atracos", "actualizar_golpe", "actualizar_vuelo", "actualizar_reacciones", "actualizar_convivencia", "actualizar_agente", "actualizar_honrado", "_avisos", "_gps", "_ambiente")
        for name in methods:
            setattr(p, name, lambda dt, key=name: calls.setdefault(key, dt))
        p.t_poblar = 999
        before = p.t
        p.actualizar(0.04)
        assert math.isclose(p.t - before, 0.04, abs_tol=1e-8)
        assert calls and all(math.isclose(dt, 0.04, abs_tol=1e-8) for dt in calls.values())


"""Append these tests to pruebas/test_cheats.py, using its shared helpers."""


def test_ammo_overflow_option_is_independent_default_off_and_caps_each_weapon(app):
    p = fresh(app)
    assert not p.cfg["cheat_municion_dinero"]
    p.cfg["cheat_municion_dinero"] = True
    assert not p.cfg["cheat_municion"] and not p.cfg["cheat_explosivos"]
    for kind in ("fuego", "explosivo"):
        a, m = owned_ammo(p, kind, 1, 9_999_998)
        assert not p.cheat_infinite_ammo(a["id"])
        assert p.cheat_ammo_room(a["id"]) == 1
        assert p.sumar_municion(a["id"], 9) == 1
        assert m["cargador"] + m["reserva"] == 10_000_000
    a, m = owned_ammo(p, "fuego", 1, 10_000_123)
    before = copy.deepcopy(m)
    assert p.cheat_ammo_room(a["id"]) == 0
    assert p.sumar_municion(a["id"], 9) == 0 and m == before


def test_ammo_overflow_pickup_fills_remaining_room_then_pays_surplus_once(app):
    p = fresh(app)
    p.cfg["cheat_municion_dinero"] = p.cfg["cheat_recoger"] = True
    for kind in ("fuego", "explosivo"):
        a, m = owned_ammo(p, kind, 1, 9_999_997)
        listed_price = max(1, int(a.get("precio_balas", 0)))
        before = p.j.dinero
        o = ammo_drop(p, a["id"], 12)
        p.cheat_collect()
        assert o.recogido and o not in p.objetos
        assert m["cargador"] + m["reserva"] == 10_000_000
        assert p.j.dinero == before + 10 * listed_price
        p.recoger(o)
        p.cheat_collect()
        assert p.j.dinero == before + 10 * listed_price


def test_full_ammo_pickup_speaks_conversion_without_zero_round_announcement(app):
    p = fresh(app)
    p.cfg["cheat_municion_dinero"] = True
    a, m = owned_ammo(p, "fuego", 0, 10_000_000)
    said = []
    p.decir = lambda message, *args, **kwargs: said.append(str(message))
    before = p.j.dinero
    o = ammo_drop(p, a["id"], 3)
    p.recoger(o)
    assert m["reserva"] == 10_000_000 and p.j.dinero > before
    assert any("convert" in message.lower() for message in said)
    assert not any("Recoges 0 " in message or "You collect 0 " in message for message in said)


def test_oversized_new_weapon_and_duplicate_weapon_loot_pay_only_overflow(app):
    p = fresh(app)
    p.cfg["cheat_municion_dinero"] = True
    a = next(a for a in p.datos["armas"] if a["tipo"] == "fuego")
    ident = a["id"]
    assert ident not in p.j.armas
    before = p.j.dinero
    listed_price = max(1, int(a.get("precio_balas", 0)))
    first = ammo_drop(p, ident, 10_000_007, "arma")
    p.recoger(first)
    assert sum(p.j.armas[ident][key] for key in ("cargador", "reserva")) == 10_000_000
    assert p.j.dinero == before + 7 * listed_price
    duplicate = ammo_drop(p, ident, 5, "arma")
    p.recoger(duplicate)
    assert p.j.dinero == before + 12 * listed_price


def test_overflow_never_grants_or_pays_for_an_unowned_ammunition_only_drop(app):
    p = fresh(app)
    p.cfg["cheat_municion_dinero"] = True
    before, arms = p.j.dinero, copy.deepcopy(p.j.armas)
    for kind in ("fuego", "explosivo"):
        a = next(a for a in p.datos["armas"] if a["tipo"] == kind)
        o = ammo_drop(p, a["id"], 10_000_010)
        p.recoger(o)
        assert o.recogido and p.j.dinero == before and p.j.armas == arms


def test_overflow_payout_multiplies_rounds_by_listed_ammunition_price(app):
    p = fresh(app)
    p.cfg["cheat_municion_dinero"] = True
    model = copy.deepcopy(next(a for a in p.datos["armas"] if a["tipo"] == "fuego"))
    model.update(id="cheat_test_overflow", balas=24, precio_balas=20)
    p.armas_d[model["id"]] = model
    p.orden_armas.append(model["id"])
    p.j.armas[model["id"]] = {"cargador": 0, "reserva": 10_000_000}
    assert p.cheat_ammo_overflow_value(model["id"], 100) == 2000
    before = p.j.dinero
    p.recoger(ammo_drop(p, model["id"], 100))
    assert p.j.dinero == before + 2000
    model.update(balas=100, precio_balas=1)
    assert p.cheat_ammo_overflow_value(model["id"], 6) == 6
    model.pop("precio_balas")
    model.pop("balas")
    assert p.cheat_ammo_overflow_value(model["id"], 6) == 6
    assert p.cheat_ammo_overflow_value(model["id"], 0) == 0
    assert p.cheat_ammo_overflow_value(model["id"], -1) == 0


def test_overflow_toggle_off_and_online_never_convert_pickups(app):
    p = fresh(app)
    a, m = owned_ammo(p, "fuego", 0, 10_000_000)
    before = p.j.dinero
    p.recoger(ammo_drop(p, a["id"], 5))
    assert m["reserva"] == 10_000_005 and p.j.dinero == before
    p.cfg["cheat_municion"] = True
    p.recoger(ammo_drop(p, a["id"], 5))
    assert m["reserva"] == 10_000_005 and p.j.dinero == before
    p.cfg["cheat_municion_dinero"] = True
    p.en_servidor = True
    assert p.cheat_ammo_room(a["id"]) is None
    p.recoger(ammo_drop(p, a["id"], 5))
    assert m["reserva"] == 10_000_010 and p.j.dinero == before


def test_direct_ammunition_grants_never_generate_overflow_money(app):
    p = fresh(app)
    p.cfg["cheat_municion_dinero"] = True
    for kind in ("fuego", "explosivo"):
        a, m = owned_ammo(p, kind, 0, 10_000_000)
        before = p.j.dinero
        assert p.sumar_municion(a["id"], 500) == 0
        p.dar_arma(a["id"], 500)
        assert m["reserva"] == 10_000_000 and p.j.dinero == before


def test_overflow_toggle_only_does_not_make_shots_free(app):
    p = fresh(app)
    p.cfg["cheat_municion_dinero"] = True
    for kind in ("fuego", "explosivo"):
        a, m = owned_ammo(p, kind, 1, 2)
        p.atacar()
        assert m["cargador"] + m["reserva"] == 2


def test_ammo_overflow_option_saves_without_fractional_money_or_new_ammo_schema(app):
    p = fresh(app)
    p.cfg["cheat_municion_dinero"] = True
    a, m = owned_ammo(p, "fuego", 0, 10_000_000)
    p.recoger(ammo_drop(p, a["id"], 3))
    money, arms = p.j.dinero, copy.deepcopy(p.j.armas)
    app.empezar_partida(copy.deepcopy(p.a_dict()))
    loaded = app.partida
    assert loaded.cfg["cheat_municion_dinero"] is True
    assert loaded.j.dinero == money and type(loaded.j.dinero) is int
    assert loaded.j.armas == arms
    assert set(loaded.j.armas[a["id"]]) == {"cargador", "reserva"}


def test_world_speed_zero_freezes_ready_events_but_player_acts(app):
    p = fresh(app)
    _slow_world_ready(p)
    p.cfg["cheat_tiempo"] = p.cfg["cheat_recoger"] = True
    p.cfg["cheat_velocidad_mundo"] = 0.0
    q = enemy(p, distance=1)
    q.t_disparo = -1.0
    health, position, clock, timeline = p.j.salud, (q.x, q.y), p.reloj, p.t
    p.t_poblar = 0
    p.j.t_ataque = 0.9
    p.explosiones.append({"t": 2.0})
    o = Objeto("dinero", "Frozen briefcase", p.j.x + 100, p.j.y)
    o.valor = 123
    p.objetos.append(o)
    money = p.j.dinero
    blocked = ("_tiempo", "actualizar_capo", "actualizar_vehiculos", "actualizar_chofer", "actualizar_personas", "actualizar_policia", "actualizar_mision", "actualizar_trabajo", "actualizar_extras", "actualizar_adultos", "actualizar_calle", "actualizar_reconquista", "actualizar_guerra", "actualizar_domicilio", "actualizar_atracos", "actualizar_golpe", "actualizar_vuelo", "actualizar_reacciones", "actualizar_convivencia", "actualizar_agente", "actualizar_honrado", "_ambiente", "_poblar")
    def forbidden(*args):
        raise AssertionError("A world system ran while time was stopped")
    for name in blocked:
        setattr(p, name, forbidden)
    p.actualizar(0.04)
    assert p.j.salud == health and q.t_disparo == -1.0 and (q.x, q.y) == position
    assert p.t == timeline and p.reloj == clock and p.t_poblar == 0
    assert o not in p.objetos and p.j.dinero == money + 123
    assert math.isclose(p.j.t_ataque, 0.86, abs_tol=1e-8)
    assert math.isclose(p.explosiones[0]["t"], 1.96, abs_tol=1e-8)


def test_world_speed_500_percent_uses_bounded_steps_and_player_once(app):
    p = fresh(app)
    _slow_world_ready(p)
    p.cfg["cheat_tiempo"] = True
    p.cfg["cheat_velocidad_mundo"] = 5.0
    q = enemy(p, distance=1)
    q.t_disparo = 10.0
    p.j.t_ataque = 0.9
    p.explosiones.append({"t": 2.0})
    focus, clock, timeline = p.j.foco, p.reloj, p.t
    world_steps, player_steps, focus_steps = [], [], []
    actors, combat, concentration = p.actualizar_personas, p.actualizar_combate, p._paso_lento
    def world_step(dt):
        world_steps.append(dt)
        actors(dt)
    def player_step(dt):
        player_steps.append(dt)
        combat(dt)
    def focus_step(dt):
        focus_steps.append(dt)
        return concentration(dt)
    p.actualizar_personas, p.actualizar_combate, p._paso_lento = world_step, player_step, focus_step
    p.actualizar(0.04)
    assert len(world_steps) >= 4 and all(0 < dt <= 0.05 for dt in world_steps)
    assert math.isclose(sum(world_steps), 0.2, abs_tol=1e-8)
    assert player_steps == [0.04] and focus_steps == [0.04]
    assert math.isclose(q.t_disparo, 9.8, abs_tol=1e-8)
    assert math.isclose(p.t - timeline, 0.2, abs_tol=1e-8)
    assert math.isclose(p.reloj - clock, 0.1, abs_tol=1e-8)
    assert math.isclose(p.j.t_ataque, 0.86, abs_tol=1e-8)
    assert math.isclose(p.explosiones[0]["t"], 1.96, abs_tol=1e-8)
    assert p.j.foco == 100.0


def test_world_speed_fast_world_does_not_add_held_fire_bursts(app):
    counts = []
    for rate in (0.0, 0.25, 1.0, 5.0):
        p = fresh(app)
        _slow_world_ready(p)
        p.cfg["cheat_tiempo"] = True
        p.cfg["cheat_velocidad_mundo"] = rate
        a = next(a for a in p.armas_d.values() if a.get("tipo") == "fuego" and a.get("automatica"))
        p.j.arma = a["id"]
        p.j.armas[a["id"]] = {"cargador": 10, "reserva": 0}
        p.j.t_ataque = 0.0
        app.teclas = {pygame.K_SPACE}
        shots = []
        p.atacar = lambda: shots.append(True)
        p.actualizar(0.04)
        counts.append(len(shots))
    assert counts == [1, 1, 1, 1]


def test_world_speed_all_rates_keep_walking_normal(app):
    distances = []
    for rate in (0.0, 0.25, 1.0, 5.0):
        p = fresh(app)
        _slow_world_ready(p)
        p.cfg["cheat_tiempo"] = True
        p.cfg["cheat_velocidad_mundo"] = rate
        p.cfg["movimiento"] = "giro"
        p.j.rumbo = _slow_world_clear_heading(p)
        app.teclas = {pygame.K_UP}
        start = p.pos()
        p.actualizar(0.04)
        distances.append(math.dist(start, p.pos()))
    assert distances[0] > 0 and all(math.isclose(d, distances[0], abs_tol=1e-8) for d in distances)


def test_world_speed_zero_and_five_keep_all_vehicle_types_normal(app):
    for kind in ("land", "boat", "air", "swim", "boat_auto", "air_auto"):
        distances = []
        for rate in (0.0, 1.0, 5.0):
            p = fresh(app)
            _slow_world_ready(p)
            p.cfg["cheat_tiempo"] = True
            p.cfg["cheat_velocidad_mundo"] = rate
            p.cfg["conduccion"] = "libre"
            p.cfg["vuelo_combustible"] = False
            if kind in ("boat", "swim", "boat_auto"):
                sea(p)
                heading = 90
            else:
                heading = _slow_world_clear_heading(p)
            app.teclas = {pygame.K_RIGHT} if kind == "swim" else {pygame.K_UP}
            if kind != "swim":
                predicate = (lambda m: m.get("barco")) if kind.startswith("boat") else (lambda m: m.get("vuela")) if kind.startswith("air") else (lambda m: not m.get("barco") and not m.get("vuela"))
                model = next(m for m in p.datos["vehiculos"] if predicate(m))
                v = Vehiculo(model, p.j.x, p.j.y)
                p.vehiculos.append(v)
                p._subir(v, False, callar=True)
                v.rumbo, v.dir, v.vel = heading, int(heading // 90), 8.0
                if kind.startswith("air"):
                    app.vuelo_en_pruebas = True
                    v.fase, v.alt, v.queroseno = "vuelo", 80.0, 100.0
                if kind.endswith("auto"):
                    app.teclas = set()
                    p.cfg["piloto_gps"] = True
                    p.cfg["cheat_piloto_agua" if kind.startswith("boat") else "cheat_piloto_aire"] = True
                    r = math.radians(heading)
                    p.fijar_gps(v.x + math.sin(r) * 150, v.y + math.cos(r) * 150, "Pilot target", callar=True)
            start = p.pos()
            p.actualizar(0.04)
            distances.append(math.dist(start, p.pos()))
        assert distances[0] > 0, kind
        assert all(math.isclose(d, distances[0], abs_tol=1e-8) for d in distances), (kind, distances)


def test_world_speed_zero_player_can_ram_again_after_collision(app):
    p = fresh(app)
    _slow_world_ready(p)
    p.cfg["cheat_tiempo"] = p.cfg["invulnerable"] = p.cfg["cheat_atropellar"] = True
    p.cfg["cheat_velocidad_mundo"] = 0.0
    p.cfg["conduccion"] = "libre"
    app.teclas = set()
    v = car(p)
    p._subir(v, False, callar=True)
    v.rumbo = _slow_world_clear_heading(p)
    obstacle = car(p)
    obstacle.x, obstacle.y = v.x + 0.2, v.y + 0.2
    v.vel = 8.0
    timeline, clock = p.t, p.reloj
    p.actualizar(0.05)
    assert v._cheat_collision_wait == 0.6 and obstacle.salud < obstacle.salud_max
    p.vehiculos.remove(obstacle)
    for _ in range(14):
        v.vel = 0.0
        p.actualizar(0.05)
    first = enemy(p, distance=0)
    first.x, first.y = v.x, v.y
    v.vel = 8.0
    p.actualizar(0.05)
    assert first.muerto
    for _ in range(14):
        v.vel = 0.0
        p.actualizar(0.05)
    second = enemy(p, distance=0)
    second.x, second.y = v.x, v.y
    v.vel = 8.0
    p.actualizar(0.05)
    assert second.muerto and p.j.stats["enemigos"] == 2
    assert p.t == timeline and p.reloj == clock


def test_world_speed_zero_wall_feedback_repeats_at_player_speed(app):
    p = fresh(app)
    _slow_world_ready(p)
    p.cfg["cheat_tiempo"] = True
    p.cfg["cheat_velocidad_mundo"] = 0.0
    app.teclas = {pygame.K_UP}
    p._avisos = lambda dt: None
    sounds, voices = [], []
    son = p.son
    def sound(name, *args, **kw):
        if name == "choque_pared":
            sounds.append(name)
        return son(name, *args, **kw)
    p.son = sound
    p.decir = lambda text, *args, **kw: voices.append(text)
    transitable = p.mundo.transitable
    p.mundo.transitable = lambda *args: False
    timeline = p.t
    try:
        for _ in range(76):
            p.actualizar(0.05)
    finally:
        p.mundo.transitable = transitable
    assert len(sounds) >= 5 and len(voices) >= 2
    assert p.t == timeline


# Append to test_cheats.py; uses its existing helpers and imports.

def _time_slider_key(key):
    return pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="")


def test_world_rate_default_validation_clamp_and_local_guards(app):
    from juego.cheat_time import DEFAULT_RATE, SETTING, configured_rate, world_rate
    p = fresh(app)
    assert p.cfg[SETTING] == DEFAULT_RATE == 0.25
    assert not p.cfg["cheat_tiempo"] and world_rate(p) is None
    p.cfg["cheat_tiempo"] = True
    for raw, expected in ((None, .25), (True, .25), ("bad", .25),
                          (float("nan"), .25), (float("inf"), .25), (float("-inf"), .25),
                          (-3.0, 0.0), (9.0, 5.0), (0, 0.0), (.25, .25), (1.0, 1.0), (5, 5.0)):
        p.cfg[SETTING] = raw
        assert configured_rate(p.cfg) == world_rate(p) == expected
        assert p.cfg.v[SETTING] is raw  # Validation never mutates options in the update loop.
    p.en_servidor = True
    assert world_rate(p) is None
    p.en_servidor = False
    p.online_activo = lambda: True
    assert world_rate(p) is None


def test_time_slider_mapping_announces_actual_world_percentage(app):
    from juego.cheat_time import SETTING, open_speed_menu
    p = fresh(app)
    said = []
    original = app.decir_menu
    app.decir_menu = lambda message: said.append(message)
    try:
        m = open_speed_menu(app)
        for position, rate, percent in ((0, 0.0, 0), (5, .25, 25), (20, 1.0, 100), (100, 5.0, 500)):
            m.set_position(position)
            m.leer()
            assert p.cfg[SETTING] == rate
            assert str(percent) in m.opciones[0].texto and str(percent) in said[-1]
        p.cfg[SETTING] = .333
        assert "33.3" in m.opciones[0].texto
        m.tecla(_time_slider_key(pygame.K_HOME))
        assert p.cfg[SETTING] == 0.0
        m.tecla(_time_slider_key(pygame.K_LEFT))
        assert p.cfg[SETTING] == 0.0
        m.tecla(_time_slider_key(pygame.K_END))
        assert p.cfg[SETTING] == 5.0
        m.tecla(_time_slider_key(pygame.K_RIGHT))
        assert p.cfg[SETTING] == 5.0
    finally:
        app.decir_menu = original


def test_backspace_opens_world_slider_without_spending_focus(app):
    from juego.cheat_time import WorldSpeedMenu
    p = fresh(app)
    p.cfg["cheat_tiempo"] = True
    p.j.foco = 0.0
    p.tecla(_time_slider_key(pygame.K_BACKSPACE))
    assert isinstance(app.pila[-1], WorldSpeedMenu)
    assert p.lento and p.j.foco == 0.0
    app.pila[-1].tecla(_time_slider_key(pygame.K_RETURN))
    assert app.pila[-1] is p and p.j.foco == 0.0
    p.cfg["cheat_foco"] = True
    p.tecla(_time_slider_key(pygame.K_BACKSPACE))
    assert isinstance(app.pila[-1], WorldSpeedMenu) and p.j.foco == 100.0


def test_backspace_keeps_stock_focus_logic_with_time_cheat_off_or_online(app):
    from juego.cheat_time import WorldSpeedMenu
    for mode in ("off", "server", "peer"):
        p = fresh(app)
        p.cfg["cheat_tiempo"] = mode != "off"
        if mode == "server":
            p.en_servidor = True
        elif mode == "peer":
            p.online_activo = lambda: True
        p.j.foco = 0.0
        p.tecla(_time_slider_key(pygame.K_BACKSPACE))
        assert not isinstance(app.pila[-1], WorldSpeedMenu) and not p.lento
    p = fresh(app)
    p.cfg["cheat_foco"] = True
    p.j.foco = 0.0
    p.tecla(_time_slider_key(pygame.K_BACKSPACE))
    assert p.lento and app.pila[-1] is p


def test_time_slider_arrows_enter_escape_and_saved_value_roundtrip(app):
    import os
    from juego import rutas
    from juego.cheat_time import SETTING, open_speed_menu
    p = fresh(app)
    original_file = p.cfg.archivo
    original_save = p.cfg.guardar
    p.cfg.guardar = Config.guardar.__get__(p.cfg, Config)
    filename = os.path.join(rutas.DATA, "cheat_world_speed_options.json")
    p.cfg.archivo = filename
    try:
        m = open_speed_menu(app)
        m.tecla(_time_slider_key(pygame.K_RIGHT))
        assert p.cfg[SETTING] == .30 and Config(filename)[SETTING] == .30
        m.tecla(_time_slider_key(pygame.K_RETURN))
        assert app.pila[-1] is p and p.cfg[SETTING] == .30
        m = open_speed_menu(app)
        m.tecla(_time_slider_key(pygame.K_LEFT))
        m.tecla(_time_slider_key(pygame.K_ESCAPE))
        assert app.pila[-1] is p and Config(filename)[SETTING] == .25
        assert not p.cfg["cheat_tiempo"]
    finally:
        p.cfg.archivo = original_file
        p.cfg.guardar = original_save


def test_time_slider_presets_close_and_do_not_enable_cheat(app):
    from juego.cheat_time import SETTING, open_speed_menu, world_rate
    p = fresh(app)
    for index, rate in ((1, .25), (2, 1.0), (3, 0.0)):
        m = open_speed_menu(app)
        m.i = index
        m.tecla(_time_slider_key(pygame.K_RETURN))
        assert p.cfg[SETTING] == rate and app.pila[-1] is p
        assert world_rate(p) is None and not p.cfg["cheat_tiempo"]


def test_cheats_menu_exposes_world_speed_control_without_changing_toggles(app):
    from juego.cheat_time import WorldSpeedMenu
    p = fresh(app)
    menu_option(app).accion()
    cheats_menu = app.pila[-1]
    control = cheats_menu.opciones[len(OPTIONS)]
    assert control.ayuda and "25" in control.texto
    control.accion()
    assert isinstance(app.pila[-1], WorldSpeedMenu)
    assert all(not p.cfg[row[0]] for row in OPTIONS)
    app.pila[-1].tecla(_time_slider_key(pygame.K_ESCAPE))
    assert app.pila[-1] is cheats_menu


def test_world_speed_does_not_rescale_actual_story_dialog_dispatch(app):
    from juego.menus import Dialogo
    from juego.cheat_time import SETTING
    for rate in (0.0, 5.0):
        p = fresh(app)
        p.cfg["cheat_tiempo"] = True
        p.cfg[SETTING] = rate
        p.cfg["voz_velocidad"] = 2
        spoken, frames = [], []
        original_say = app.decir
        app.decir = lambda message, *args, **kwargs: spoken.append(message)
        try:
            story = Dialogo(app, [("Narrador", "First story line"), ("Narrador", "Second story line")])
            actual_update = story.actualizar
            def record_frame(dt):
                frames.append(dt)
                actual_update(dt)
            story.actualizar = record_frame
            app.abrir(story)
            before = p.t
            assert "First story line" in spoken[-1]
            app.paso(0.04)
            assert frames == [0.04] and story.i == 0 and p.t == before
            story.tecla(_time_slider_key(pygame.K_RETURN))
            assert story.i == 1 and "Second story line" in spoken[-1]
            app.paso(0.04)
            assert frames == [0.04, 0.04] and story.i == 1 and p.t == before
            assert p.cfg["voz_velocidad"] == 2 and app.mez.mundo_pausado
            app.cerrar(story)
        finally:
            app.decir = original_say


"""November 27 event compatibility and instant-pickup regression checks."""
import copy
import os

from juego import mundo
from juego.entidades import Objeto
from juego.extras2 import SUCESOS_SERIE


def _event_player(app):
    p = fresh(app)
    p.datos = dict(p.datos)
    p.datos['sucesos'] = [dict(s) for s in SUCESOS_SERIE if s['id'] == 'maletin']
    p.cfg['sucesos'] = True
    p.cfg['sucesos_apagados'] = []
    p.evento = None
    p.t_evento = 0
    p.t_logros = p.t_poblar = 999
    p._punto_cercano = lambda *a, **kw: (p.j.x + 60, p.j.y)
    app.voz.registro.clear()
    return p


def _spawn_case(p):
    p._eventos(0.04)
    assert p.evento is not None and p.evento['clase'] == 'objeto'
    return p.evento['objeto']


def test_legacy_event_data_gets_original_catalogue(app):
    original = mundo._leer_json
    try:
        def old_data(path):
            data = original(path)
            if os.path.basename(path) == 'vida.json':
                data = dict(data)
                data.pop('sucesos', None)
            return data
        mundo._leer_json = old_data
        data = mundo.cargar_datos(con_mods=False, traducir=False)
        assert {s['id'] for s in data['sucesos']} == {'maletin', 'atraco', 'banda'}
        assert next(s for s in data['sucesos'] if s['id'] == 'maletin')['peso'] == 2
        p = _event_player(app)
        p.datos.pop('sucesos')
        assert {s['id'] for s in p.sucesos_posibles()} == {'maletin', 'atraco', 'banda'}
    finally:
        mundo._leer_json = original


def test_explicit_empty_catalogue_and_custom_events_are_preserved(app):
    original = mundo._leer_json
    try:
        def empty_data(path):
            data = original(path)
            return dict(data, sucesos=[]) if os.path.basename(path) == 'vida.json' else data
        mundo._leer_json = empty_data
        assert mundo.cargar_datos(con_mods=False, traducir=False)['sucesos'] == []
        p = _event_player(app)
        p.datos['sucesos'] = []
        p._eventos(100)
        assert p.evento is None and p.sucesos_posibles() == []
        custom = dict(SUCESOS_SERIE[0], id='custom_case', nombre='Custom case', objeto='Custom case')
        p.datos['sucesos'] = [custom]
        p.t_evento = 0
        assert p.sucesos_posibles() == [custom]
        case = _spawn_case(p)
        p.cfg['cheat_recoger'] = True
        p.cheat_collect()
        assert p.evento is None and case.recogido
        assert any('Custom case' in text and 'completado' in text for text in app.voz.registro)
    finally:
        mundo._leer_json = original


def test_real_briefcase_spawn_notice_reward_and_completion_once(app):
    p = _event_player(app)
    p.cfg['cheat_recoger'] = True
    before = p.j.dinero
    count = p.j.stats.get('eventos', 0)
    case = _spawn_case(p)
    assert case in p.objetos and case.dist(*p.pos()) == 60
    assert any('alguien ha perdido un malet' in text.lower() for text in app.voz.registro)
    p.cheat_collect()
    assert case.recogido and case not in p.objetos and p.evento is None
    assert p.j.dinero == before + case.valor
    assert p.j.stats.get('eventos') == count + 1 and p.j.stats['enemigos'] == 0
    assert sum('Suceso completado' in text for text in app.voz.registro) == 1
    assert any(case.nombre in text and str(case.valor) in text and 'autom' in text for text in app.voz.registro)
    for _ in range(5):
        p.cheat_collect()
        p._eventos(0)
        p.recoger(case)
    assert p.j.dinero == before + case.valor and p.j.stats.get('eventos') == count + 1
    assert sum('Suceso completado' in text for text in app.voz.registro) == 1


def test_collectible_event_finishes_with_frozen_world_and_does_not_spawn(app):
    p = _event_player(app)
    case = _spawn_case(p)
    p.cfg['cheat_recoger'] = p.cfg['cheat_tiempo'] = True
    p.cfg['cheat_velocidad_mundo'] = 0.0
    before = p.j.dinero
    world_time, clock = p.t, p.reloj
    p.actualizar(0.04)
    assert p.t == world_time and p.reloj == clock
    assert p.evento is None and case.recogido and p.j.dinero == before + case.valor
    p.t_evento = 0
    p.actualizar(0.04)
    assert p.evento is None and p.t_evento == 0
    assert p.j.dinero == before + case.valor


def test_auto_pickup_off_preserves_remote_case_manual_result_finishes(app):
    p = _event_player(app)
    case = _spawn_case(p)
    before = p.j.dinero
    p.cheat_collect()
    assert case in p.objetos and p.evento is not None and p.j.dinero == before
    p.recoger(case)
    p.cheat_collect()
    assert p.evento is None and p.j.dinero == before + case.valor
    assert any(case.nombre in text and 'completado' in text for text in app.voz.registro)


def test_missing_case_is_not_a_success_and_disabled_events_remain_off(app):
    p = _event_player(app)
    case = _spawn_case(p)
    before = p.j.dinero
    count = p.j.stats.get('eventos', 0)
    p.objetos.remove(case)
    p._eventos(0.04)
    assert p.evento is None and p.j.stats.get('eventos', 0) == count
    assert p.j.dinero == before
    assert any('antes que' in text for text in app.voz.registro)
    p = _event_player(app)
    p.cfg['sucesos'] = False
    p._eventos(1000)
    assert p.evento is None and p.t_evento == 0
    p.cfg['sucesos'] = True
    p.cfg['sucesos_apagados'] = ['maletin']
    p._eventos(1000)
    assert p.evento is None and not p.sucesos_posibles()
    p.cfg['sucesos_apagados'] = []
    p.mundo = copy.copy(p.mundo)
    p.mundo.sucesos = []
    assert not p.sucesos_posibles()
    p.mundo.sucesos = None
    p.datos['sucesos'][0]['mapas'] = ['some_other_town']
    assert not p.sucesos_posibles()


def test_auto_pickup_closes_in_progress_timed_container_audio(app):
    class Channel:
        stops = 0
        def parar(self):
            self.stops += 1
    p = _event_player(app)
    p.cfg['cheat_recoger'] = True
    case = Objeto('mision', 'Timed safe', p.j.x + 70, p.j.y)
    channel = Channel()
    p.objetos.append(case)
    p.mision = {'objeto': case, 'recogido': False,
                'abriendo': {'canal': channel, 't': 2, 'total': 30}}
    p.cheat_collect()
    assert case.recogido and p.mision['recogido']
    assert p.mision['abriendo'] is None and p.mision['abierto'] is True
    assert channel.stops == 1
    p.cheat_collect()
    assert channel.stops == 1


"""Finance integration cases to merge into the main cheat checks."""
import copy

from juego import menus_juego, menus_honrado
from juego.business_finance import KEY


def finance_business(p, index=0):
    return sorted((l for l in p.lugares.values() if l.tipo == "negocio" and int(l.get("precio", 0)) > 0), key=lambda l: l.id)[index]


def test_finance_zero_cash_multiple_contracts_and_no_duplicate(app):
    p = fresh(app)
    p.j.dinero = p.j.banco = 0
    a, b = finance_business(p), finance_business(p, 1)
    assert not p.business_finance_buy(a)
    assert not menus_honrado.opcion_financiacion(p, a, lambda: None)
    p.cfg["cheat_financiar"] = True
    assert menus_honrado.opcion_financiacion(p, a, lambda: None)
    assert p.business_finance_buy(a) and p.business_finance_buy(b)
    assert p.business_finance_balance() == int(a.get("precio")) + int(b.get("precio"))
    assert not p.business_finance_buy(a)
    assert p.j.propiedades.count(a.id) == 1
    assert len(p.business_finance_state()["debts"]) == 2
    assert p.j.dinero == p.j.banco == 0


def test_finance_pledges_real_cash_bank_and_tills_without_forging_income(app):
    p = fresh(app)
    l = finance_business(p)
    p.j.dinero, p.j.banco = 70, 80
    p.j.cajas[l.id] = 90
    earned = p.j.stats["dinero_ganado"]
    p.cfg["cheat_financiar"] = True
    assert p.business_finance_buy(l)
    assert p.business_finance_balance(l) == int(l.get("precio")) - 240
    assert p.j.dinero == p.j.banco == p.j.cajas[l.id] == 0
    assert p.j.stats["dinero_ganado"] == earned


def test_finance_actual_income_repays_even_after_availability_off_and_releases_surplus(app):
    p = fresh(app)
    l = finance_business(p)
    p.j.dinero = p.j.banco = 0
    p.cfg["cheat_financiar"] = True
    assert p.business_finance_buy(l)
    price = int(l.get("precio"))
    p.cfg["cheat_financiar"] = False
    before = p.j.stats["dinero_ganado"]
    p.dar_dinero(price - 1, "Earned income")
    p.business_finance_step()
    assert p.business_finance_balance(l) == 1 and p.j.dinero == 0
    p.dar_dinero(38)
    p.business_finance_step()
    assert p.business_finance_balance(l) == 0 and p.j.dinero == 37
    assert p.j.stats["dinero_ganado"] == before + price + 37


def test_finance_automatic_staff_normal_wages_and_atomic_upgrade_escrow(app):
    p = fresh(app)
    l = finance_business(p)
    p.j.propiedades.append(l.id)
    e = p.hon_emp(l)
    p.j.dinero = p.j.banco = 0
    p.cfg["cheat_personal_auto"] = p.cfg["cheat_mejoras_auto"] = True
    p.cfg["cheat_negocios"] = True
    p.j.titulos = {m["titulo"]: {"ok": 1, "s": 1} for m in p.hon_mejoras() if m.get("titulo")}
    p.business_finance_step()
    assert e["emp"] == p.hon_max_empleados(e) and e["encargado"]
    _, wages = p.ingreso_negocio(l, detalle=True)
    assert wages > 0 and p.j.dinero == 0
    m = p.hon_mejora(2)
    cost = p.hon_mejora_coste(l, m)
    assert cost > 1
    p.dar_dinero(cost - 1)
    p.business_finance_step()
    assert e["nivel"] == 1 and p.business_finance_state()["funds"] == cost - 1
    p.dar_dinero(1)
    p.business_finance_step()
    assert e["nivel"] == 2 and p.business_finance_state()["funds"] == 0
    future = sum(p.hon_mejora_coste(l, m) for m in p.hon_mejoras() if int(m["nivel"]) > 2)
    p.dar_dinero(future + 42)
    p.business_finance_step()
    assert e["nivel"] == max(int(m["nivel"]) for m in p.hon_mejoras())
    assert e["emp"] == p.hon_max_empleados(e) and e["encargado"]
    assert p.business_finance_state()["funds"] == 0 and p.j.dinero == 42


def test_finance_automatic_upgrade_prerequisites_and_toggle_off_refund(app):
    p = fresh(app)
    l = finance_business(p)
    p.j.propiedades.append(l.id)
    e = p.hon_emp(l)
    e["nivel"] = 3
    p.j.titulos = {}
    p.j.ciudadania = 0
    p.j.dinero = 100000
    p.j.banco = 0
    p.cfg["cheat_mejoras_auto"] = True
    p.business_finance_step()
    assert e["nivel"] == 3 and p.j.dinero == 100000
    p.j.titulos = {"direccion": {"ok": 1, "s": 1}}
    p.business_finance_step()
    assert e["nivel"] == 3 and p.j.dinero == 100000
    p.cfg["cheat_negocios"] = True
    cost = p.hon_mejora_coste(l, p.hon_mejora(4))
    p.j.dinero = cost - 1
    p.business_finance_step()
    assert e["nivel"] == 3 and p.j.dinero == 0
    assert p.business_finance_state()["funds"] == cost - 1
    p.cfg["cheat_mejoras_auto"] = False
    p.business_finance_step()
    assert e["nivel"] == 3 and p.j.dinero == cost - 1
    assert p.business_finance_state()["funds"] == 0


def test_finance_debt_priority_before_automatic_staff_and_upgrades(app):
    p = fresh(app)
    l = finance_business(p)
    p.j.dinero = p.j.banco = 0
    p.cfg["cheat_financiar"] = p.cfg["cheat_personal_auto"] = p.cfg["cheat_mejoras_auto"] = True
    assert p.business_finance_buy(l)
    e = p.hon_emp(l)
    assert e["emp"] == 0 and not e.get("encargado")
    p.dar_dinero(int(l.get("precio")) - 1)
    p.business_finance_step()
    assert p.business_finance_balance(l) == 1
    assert e["emp"] == 0 and e["nivel"] == 1
    p.dar_dinero(1)
    p.business_finance_step()
    assert p.business_finance_balance(l) == 0 and e["emp"] == p.hon_max_empleados(e)


def test_finance_save_reload_keeps_debt_and_upgrade_escrow(app):
    p = fresh(app)
    l = finance_business(p)
    p.j.dinero = p.j.banco = 0
    p.cfg["cheat_financiar"] = True
    assert p.business_finance_buy(l)
    p.dar_dinero(7)
    p.business_finance_step()
    saved = copy.deepcopy(p.a_dict())
    before = copy.deepcopy(p.business_finance_state())
    app.empezar_partida(saved)
    q = app.partida
    assert q.business_finance_state() == before
    assert l.id in q.j.propiedades
    assert q.business_finance_balance(l) == int(l.get("precio")) - 7


def test_finance_ngplus_keeps_contract_even_when_other_carryover_off(app):
    p = fresh(app)
    l = finance_business(p)
    p.j.dinero = p.j.banco = 0
    p.cfg["cheat_financiar"] = True
    p.cfg["cheat_ngplus"] = False
    assert p.business_finance_buy(l)
    p.hon_emp(l)["nivel"] = 2
    p.dar_dinero(5)
    p.business_finance_step()
    saved = copy.deepcopy(p.a_dict())
    read = menus_juego.leer_ranura
    try:
        menus_juego.leer_ranura = lambda r, *args: copy.deepcopy(saved)
        menus_juego.partida_mas(app)
        app.pila[-1].opciones[0].accion()
    finally:
        menus_juego.leer_ranura = read
    q = app.partida
    assert l.id in q.j.propiedades
    assert q.business_finance_balance(l) == int(l.get("precio")) - 5
    assert q.hon_emp(l)["nivel"] == 2
    assert q.j.honra[KEY] is not p.j.honra[KEY]


def test_finance_disabled_in_server_and_connected_friend_sessions(app):
    p = fresh(app)
    l = finance_business(p)
    p.cfg["cheat_financiar"] = p.cfg["cheat_personal_auto"] = p.cfg["cheat_mejoras_auto"] = True
    p.en_servidor = True
    assert not p.business_finance_buy(l)
    p.j.propiedades.append(l.id)
    p.business_finance_step()
    assert p.hon_emp(l)["emp"] == 0
    p.en_servidor = False
    p.online_activo = lambda: True
    p.business_finance_step()
    assert not p.hon_emp(l).get("encargado")


def business_actor(p, ident, wallet):
    from juego.vehicle_market import market_state
    actor = {"id": ident, "name": ident, "wallet": wallet, "vehicles": [], "map": p.mundo.id, "x": p.j.x, "y": p.j.y}
    market_state(p)["actors"][ident] = actor
    return actor


def test_npc_business_acquisition_and_daily_income_are_once_only(app):
    p = fresh(app)
    p.cfg["cheat_negocios_npc"] = True
    l = finance_business(p)
    price = int(l.get("precio"))
    actor = business_actor(p, "business_owner", price)
    earned, cash = p.j.stats["dinero_ganado"], p.j.dinero
    assert p.business_npc_buy(actor["id"], l)
    assert actor["wallet"] == 0 and p.business_npc_owner(l) is actor
    assert l.id not in p.j.propiedades and not p.business_npc_buy(actor["id"], l)
    p.dia += 1
    expected = p._business_npc_income(l, p._business_npc_state(actor, l))
    p.business_npc_daily()
    assert actor["wallet"] == expected
    p.business_npc_daily()
    assert actor["wallet"] == expected
    assert p.j.dinero == cash and p.j.stats["dinero_ganado"] == earned


def test_npc_business_sales_transfer_finite_wallets_and_require_offer(app):
    p = fresh(app)
    p.cfg["cheat_negocios_npc"] = True
    l = finance_business(p)
    price = int(l.get("precio"))
    a = business_actor(p, "seller", price)
    b = business_actor(p, "buyer", price - 1)
    assert p.business_npc_buy(a["id"], l)
    assert not p.business_npc_sell(a["id"], b["id"], l)
    assert p.business_npc_offer(a["id"], l)
    assert not p.business_npc_sell(a["id"], b["id"], l)
    b["wallet"] += 1
    before = a["wallet"] + b["wallet"]
    assert p.business_npc_sell(a["id"], b["id"], l)
    assert a["wallet"] + b["wallet"] == before
    assert a["wallet"] == price and b["wallet"] == 0
    assert p.business_npc_owner(l) is b
    assert l.id not in a["businesses"] and b["businesses"].count(l.id) == 1


def test_player_financed_npc_business_pays_seller_only_actual_repayments(app):
    p = fresh(app)
    p.cfg["cheat_negocios_npc"] = p.cfg["cheat_financiar"] = True
    l = finance_business(p)
    price = int(l.get("precio"))
    actor = business_actor(p, "contract_seller", price)
    assert p.business_npc_buy(actor["id"], l)
    assert p.business_npc_offer(actor["id"], l)
    p.j.dinero = p.j.banco = 0
    assert p.business_finance_buy(l)
    assert actor["wallet"] == 0 and p.business_npc_owner(l) is None
    assert l.id in p.j.propiedades and p.business_finance_balance(l) == price
    p.dar_dinero(7)
    p.business_finance_step()
    assert actor["wallet"] == 7 and p.j.dinero == 0
    assert p.business_finance_balance(l) == price - 7
    p.business_finance_step()
    assert actor["wallet"] == 7


def test_player_cash_npc_business_purchase_transfers_asset_and_full_price(app):
    p = fresh(app)
    p.cfg["cheat_negocios_npc"] = True
    l = finance_business(p)
    price = int(l.get("precio"))
    actor = business_actor(p, "cash_seller", price)
    assert p.business_npc_buy(actor["id"], l)
    p._business_npc_state(actor, l)["nivel"] = 2
    assert p.business_npc_offer(actor["id"], l)
    p.j.dinero, p.j.banco = price, 0
    assert p.business_player_buy_npc(l)
    assert actor["wallet"] == price and p.j.dinero == 0
    assert l.id in p.j.propiedades and l.id not in actor["businesses"]
    assert p.hon_emp(l)["nivel"] == 2 and p.business_npc_owner(l) is None


def test_npc_business_upgrades_use_own_qualifications_standing_and_money(app):
    p = fresh(app)
    p.cfg["cheat_negocios_npc"] = p.cfg["cheat_mejoras_auto"] = True
    l = finance_business(p)
    price = int(l.get("precio"))
    actor = business_actor(p, "student_owner", price * 3)
    assert p.business_npc_buy(actor["id"], l)
    e = p._business_npc_state(actor, l)
    e["nivel"] = 3
    p.j.titulos = {"direccion": {"ok": 1}}
    p.j.ciudadania = 100
    before = actor["wallet"]
    p._business_npc_manage(actor, l, e)
    assert e["nivel"] == 3 and actor["wallet"] == before
    actor["titulos"] = {"direccion": {"ok": 1}}
    actor["ciudadania"] = 0
    p._business_npc_manage(actor, l, e)
    assert e["nivel"] == 3 and actor["wallet"] == before
    actor["ciudadania"] = 100
    cost = p.hon_mejora_coste(l, p.hon_mejora(4))
    p._business_npc_manage(actor, l, e)
    assert e["nivel"] == 4 and actor["wallet"] == before - cost
    assert l.id not in p.j.empresa


def test_npc_can_buy_only_listed_paid_player_business_with_real_wallet(app):
    p = fresh(app)
    p.cfg["cheat_negocios_npc"] = True
    l = finance_business(p)
    price = int(l.get("precio"))
    p.j.propiedades.append(l.id)
    p.hon_emp(l)["nivel"] = 2
    p.j.dinero = p.j.banco = 0
    p.j.cajas[l.id] = 17
    actor = business_actor(p, "player_business_buyer", price - 1)
    assert not p.business_npc_buy(actor["id"], l)
    assert p.business_player_offer(l)
    assert not p.business_npc_buy(actor["id"], l)
    actor["wallet"] += 1
    assert p.business_npc_buy(actor["id"], l)
    assert actor["wallet"] == 0 and p.j.dinero == price + 17
    assert l.id not in p.j.cajas
    assert l.id not in p.j.propiedades and p.business_npc_owner(l) is actor
    assert p._business_npc_state(actor, l)["nivel"] == 2


def test_npc_business_autonomous_tick_respects_activity_gate_and_real_price(app):
    p = fresh(app)
    current = [l for l in p.lugares.values() if l.tipo == "negocio" and l.mapa == p.mundo.id]
    assert current
    actor = business_actor(p, "active_business_buyer", 1000000)
    before = actor["wallet"]
    p.npc_business_step(10)
    assert not actor.get("businesses")
    p.cfg["cheat_negocios_npc"] = True
    actor["busy_until"] = p.dia * 1440 + p.reloj + 5
    p.npc_business_step(10)
    assert not actor.get("businesses")
    actor["busy_until"] = 0
    p.npc_business_step(10)
    assert len(actor["businesses"]) == 1
    l = p.lugares[actor["businesses"][0]]
    assert p.business_npc_owner(l) is actor
    assert actor["wallet"] == before - int(l.get("precio"))
    assert p.business_sale_price(l) == int(l.get("precio"))
    assert l.id not in p.j.propiedades


def test_npc_business_net_income_matches_normal_player_costs(app):
    p = fresh(app)
    l = finance_business(p)
    e = copy.deepcopy(p.hon_emp(l))
    e.update({"nivel": 3, "emp": 4, "rep": 75, "precios": "altos", "horario": "ampliado", "encargado": True, "dano": 1})
    p.j.empresa[l.id] = copy.deepcopy(e)
    assert p._business_npc_income(l, e) == p.ingreso_negocio(l)


def test_npc_business_all_sale_paths_settle_old_owner_accrued_income(app):
    for route in ("cash", "financed", "npc"):
        p = fresh(app)
        p.cfg["cheat_negocios_npc"] = True
        l = finance_business(p)
        price = int(l.get("precio"))
        seller = business_actor(p, "accrual_seller", price)
        assert p.business_npc_buy(seller["id"], l)
        assert p.business_npc_offer(seller["id"], l)
        daily = p._business_npc_income(l, p._business_npc_state(seller, l))
        p.dia += 3
        if route == "cash":
            p.j.dinero, p.j.banco = price, 0
            assert p.business_player_buy_npc(l)
            expected = price + 3 * daily
        elif route == "financed":
            p.j.dinero = p.j.banco = 0
            p.cfg["cheat_financiar"] = True
            assert p.business_finance_buy(l)
            expected = 3 * daily
            assert p.business_finance_balance(l) == price
        else:
            buyer = business_actor(p, "accrual_buyer", price)
            assert p.business_npc_sell(seller["id"], buyer["id"], l)
            expected = price + 3 * daily
            assert buyer["wallet"] == 0
        assert seller["wallet"] == expected
        p.business_npc_daily()
        assert seller["wallet"] == expected


def test_npc_business_ngplus_rebases_calendar_after_final_market_copy(app):
    p = fresh(app)
    p.cfg["cheat_negocios_npc"] = True
    p.cfg["cheat_ngplus"] = False
    l = finance_business(p)
    actor = business_actor(p, "old_calendar_owner", int(l.get("precio")))
    assert p.business_npc_buy(actor["id"], l)
    p.dia = 100
    p._business_npc_state(actor, l)["paid_day"] = 100
    p.business_finance_state(create=True)
    saved = copy.deepcopy(p.a_dict())
    read = menus_juego.leer_ranura
    try:
        menus_juego.leer_ranura = lambda r, *args: copy.deepcopy(saved)
        menus_juego.partida_mas(app)
        app.pila[-1].opciones[0].accion()
    finally:
        menus_juego.leer_ranura = read
    q = app.partida
    new_actor = q._business_market()["actors"]["old_calendar_owner"]
    e = q._business_npc_state(new_actor, l)
    assert e["paid_day"] == q.dia
    before = new_actor["wallet"]
    q.dia += 1
    daily = q._business_npc_income(l, e)
    q.business_npc_daily()
    assert new_actor["wallet"] == before + daily
    q.business_npc_daily()
    assert new_actor["wallet"] == before + daily


def test_dead_npc_business_estates_do_not_trade_work_or_generate_income(app):
    p = fresh(app)
    p.cfg["cheat_negocios_npc"] = True
    l = finance_business(p)
    actor = business_actor(p, "dormant_estate", int(l.get("precio")))
    other = business_actor(p, "living_estate_buyer", int(l.get("precio")))
    assert p.business_npc_buy(actor["id"], l)
    assert p.business_npc_offer(actor["id"], l)
    actor["dead"] = True
    e = copy.deepcopy(p._business_npc_state(actor, l))
    p.cfg["cheat_personal_auto"] = p.cfg["cheat_mejoras_auto"] = True
    p.dia += 5
    p.business_npc_daily()
    assert actor["wallet"] == 0 and actor["business_state"][l.id] == e
    assert not p.business_npc_offer(actor["id"], l)
    assert not p.business_npc_sell(actor["id"], other["id"], l)
    assert not p.business_player_buy_npc(l)
    p.cfg["cheat_financiar"] = True
    assert not p.business_finance_buy(l)
    assert not p.business_npc_buy(actor["id"], finance_business(p, 1))


def test_dead_npc_financed_seller_estate_still_receives_actual_repayments(app):
    p = fresh(app)
    p.cfg["cheat_negocios_npc"] = p.cfg["cheat_financiar"] = True
    l = finance_business(p)
    actor = business_actor(p, "estate_creditor", int(l.get("precio")))
    assert p.business_npc_buy(actor["id"], l)
    assert p.business_npc_offer(actor["id"], l)
    p.j.dinero = p.j.banco = 0
    assert p.business_finance_buy(l)
    actor["dead"] = True
    p.dar_dinero(7)
    p.business_finance_step()
    assert actor["wallet"] == 7 and p.business_finance_balance(l) == int(l.get("precio")) - 7


def test_shared_vehicle_wallet_keeps_legitimate_business_income_above_initial_cap(app):
    from juego import vehicle_market
    p = fresh(app)
    p.cfg["cheat_negocios_npc"] = True
    l = finance_business(p)
    actor = business_actor(p, "large_earned_wallet", int(l.get("precio")))
    assert p.business_npc_buy(actor["id"], l)
    actor["wallet"] = vehicle_market.MAX_WALLET
    p.dia += 1
    p.business_npc_daily()
    assert actor["wallet"] > vehicle_market.MAX_WALLET
    p.j.dinero = 0
    before = actor["wallet"] + p.j.dinero
    assert vehicle_market._move_money(p, "npc:large_earned_wallet", "player", 1)
    assert actor["wallet"] + p.j.dinero == before
    assert vehicle_market._move_money(p, "player", "npc:large_earned_wallet", 1)
    assert actor["wallet"] + p.j.dinero == before
    actor["wallet"] = (1 << 60) + 1001
    before = actor["wallet"]
    assert vehicle_market._move_money(p, "npc:large_earned_wallet", "player", 3)
    assert actor["wallet"] == before - 3


"""Target classification and spoken category selection regression cases."""
import copy
import os

import pygame

from juego import targeting
from juego.config import Config, POR_DEFECTO
from juego.entidades import Objeto, Persona


def test_target_default_enemy_list_excludes_harmless_friends_and_fleeing_npcs(app):
    p = fresh(app)
    real = enemy(p, distance=12)
    harmless = enemy(p, distance=1)
    harmless.inofensivo = True
    surrendered = enemy(p, distance=2)
    surrendered.rendido = True
    fleeing = enemy(p, distance=3)
    fleeing.estado = "huye"
    peaceful = Persona("civil", p.j.x + 4, p.j.y)
    p.personas.append(peaceful)
    for kind in ("aliado", "perro"):
        enemy(p, kind, distance=4)
    assert p._objetivos() == [real]
    assert p.fijar(callar=True) is real


def test_target_gang_respect_and_recorded_safe_pass_are_not_enemies(app):
    p = fresh(app)
    gang = enemy(p, "banda", distance=5)
    gang.banda = "Test gang"
    p.rep_banda = lambda name: 30
    before = copy.deepcopy(gang.__dict__)
    assert not targeting.npc_threat(p, gang) and gang.__dict__ == before
    assert not p._objetivos()
    gang.provocado = True
    assert targeting.npc_threat(p, gang) and p._objetivos() == [gang]
    gang.provocado = False
    p.rep_banda = lambda name: 0
    gang.deja_pasar = True
    assert not targeting.npc_threat(p, gang)
    gang.provocado = True
    assert targeting.npc_threat(p, gang)


def test_target_dormant_real_ambushers_remain_enemies(app):
    p = fresh(app)
    ambusher = enemy(p, distance=70)
    ambusher.activo = False
    ambusher.tag, ambusher.estado = "mision", "ataca"
    assert targeting.npc_threat(p, ambusher) and ambusher in p._objetivos()
    assert ambusher.activo is False


def test_target_sports_opponents_and_practice_dummies_belong_to_mission_category(app):
    p = fresh(app)
    opponent = enemy(p, distance=2)
    opponent.deportivo, opponent.estado = True, "ataca"
    dummy = enemy(p, distance=1)
    dummy.deportivo = dummy.inofensivo = True
    assert not p._objetivos()
    assert set(targeting.targets(p, "mision")) == {opponent, dummy}


def test_target_current_hostile_civilian_attacker_is_an_enemy(app):
    p = fresh(app)
    attacker = Persona("civil", p.j.x + 5, p.j.y)
    attacker.hostil, attacker.estado = True, "ataca"
    p.personas.append(attacker)
    assert targeting.npc_threat(p, attacker) and p._objetivos() == [attacker]


def test_target_former_civilian_aggressor_is_not_an_enemy_after_fight_ends(app):
    p = fresh(app)
    former = Persona("civil", p.j.x + 5, p.j.y)
    former.ataco_primero, former.agresor = True, True
    former.hostil, former.estado = False, "quieto"
    p.personas.append(former)
    assert not targeting.npc_threat(p, former) and not p._objetivos()
    former.hostil, former.estado = True, "huye"
    assert not targeting.npc_threat(p, former) and not p._objetivos()


def test_target_police_arrest_only_surrender_and_active_attack_intent(app):
    p = fresh(app)
    cop = enemy(p, "policia", distance=10)
    for stars in (0, 1):
        p.j.estrellas = stars
        assert not targeting.npc_threat(p, cop) and cop not in p._objetivos()
    p.j.estrellas = 2
    cop.hostil = False  # the next AI step will make this officer pursue and attack
    assert targeting.npc_threat(p, cop)
    p.rendido = {"x": p.j.x, "y": p.j.y}
    assert not targeting.npc_threat(p, cop)
    p.rendido = None
    cop.rendido = True
    assert not targeting.npc_threat(p, cop)


def test_target_police_assisting_against_closer_aggressor_are_not_enemies(app):
    p = fresh(app)
    p.j.estrellas = 2
    p.cfg["defensa_propia"] = True
    cop = enemy(p, "policia", distance=20)
    aggressor = enemy(p, distance=21)
    aggressor.agresor = True
    assert not targeting.npc_threat(p, cop)
    p.personas.remove(aggressor)
    assert targeting.npc_threat(p, cop)


def test_target_vehicle_enemies_exclude_fleeing_and_observation_vehicles(app):
    p = fresh(app)
    passenger = enemy(p)
    transport = car(p)
    transport.ia, transport.hostil, transport.ocupado = "enemigos", True, True
    transport.pasajeros = [passenger]
    assert targeting.vehicle_threat(p, transport)
    passenger.inofensivo = True
    assert not targeting.vehicle_threat(p, transport)
    for ia in ("huida", "heli_policia"):
        v = car(p)
        v.ia, v.hostil, v.ocupado, v.tag = ia, True, True, "objetivo"
        assert not targeting.vehicle_threat(p, v) and v not in p._objetivos()
    abandoned = car(p)
    abandoned.hostil = True
    assert not targeting.vehicle_threat(p, abandoned)


def test_target_police_cars_only_when_they_actually_pursue_attacking(app):
    p = fresh(app)
    patrol = car(p)
    patrol.ia, patrol.hostil, patrol.ocupado = "policia", True, True
    p.j.estrellas = 1
    assert not targeting.vehicle_threat(p, patrol)
    p.j.estrellas = 2
    assert targeting.vehicle_threat(p, patrol)
    patrol.desplegado = True
    assert not targeting.vehicle_threat(p, patrol)


def test_target_mission_category_preserves_harmless_and_friendly_targets(app):
    p = fresh(app)
    p.cfg["fuego_amigo"] = False
    dummy = enemy(p, distance=10)
    dummy.inofensivo = True
    friend = Persona("aliado", p.j.x + 15, p.j.y)
    p.personas.append(friend)
    vehicle = car(p)
    vehicle.ia, vehicle.hostil, vehicle.ocupado = "huida", True, True
    item = Objeto("mision", "Mission briefcase", p.j.x + 20, p.j.y)
    p.objetos.append(item)
    p.mision = {"enemigos": [dummy, friend], "veh_objetivo": vehicle, "objeto": item}
    assert set(targeting.targets(p, "mision")) == {dummy, friend, vehicle, item}
    assert not p._objetivos()


def test_target_people_vehicles_and_items_categories_include_passive_entities(app):
    p = fresh(app)
    person = Persona("civil", p.j.x + 1, p.j.y)
    dead = Persona("civil", p.j.x + 2, p.j.y)
    dead.muerto = True
    p.personas = [person, dead]
    parked = car(p)
    parked.ia = "aparcado"
    own = car(p)
    p.j.veh = own
    item = Objeto("dinero", "Loose briefcase", p.j.x + 3, p.j.y)
    removed = Objeto("dinero", "Collected briefcase", p.j.x + 4, p.j.y)
    removed.recogido = True
    p.objetos = [item, removed]
    assert targeting.targets(p, "personas") == [person]
    assert targeting.targets(p, "vehiculos") == [parked]
    assert targeting.targets(p, "objetos") == [item]
    assert set(targeting.targets(p, "todo")) == {person, parked, item}


def test_target_q_cycles_saved_category_without_confusing_enemies(app):
    p = fresh(app)
    p.cfg["cheat_categorias"] = True
    p.cfg["objetivos_categoria"] = "personas"
    first = Persona("civil", p.j.x + 1, p.j.y)
    second = Persona("civil", p.j.x + 2, p.j.y)
    p.personas = [first, second]
    assert p.fijar(callar=True) is first
    assert p.fijar(callar=True) is second
    assert p.fijar(callar=True) is first
    p.cfg["cheat_categorias"] = False
    assert p.fijar(callar=True) is None and p.objetivo is None
    assert p.cfg["objetivos_categoria"] == "personas"


def test_target_object_selection_uses_gps_and_never_enters_combat_target(app):
    p = fresh(app)
    p.cfg["cheat_categorias"] = True
    p.cfg["objetivos_categoria"] = "objetos"
    first = Objeto("dinero", "First briefcase", p.j.x + 10, p.j.y)
    second = Objeto("mision", "Second briefcase", p.j.x + 20, p.j.y)
    p.objetos = [first, second]
    before = p.j.dinero
    assert p.fijar(callar=True) is first and p.objetivo is None
    assert p.gps["cosa"] is first and p.gps["dest"] == (first.x, first.y)
    assert p.fijar(callar=True) is second and p.objetivo is None
    assert p.gps["cosa"] is second
    p.actualizar_combate(0.01)
    p.atacar()
    assert p.j.dinero == before and p.objetos == [first, second]
    assert not getattr(first, "recogido", False) and not getattr(second, "recogido", False)


def test_target_removed_object_drops_out_of_cycle_without_duplicate_pickup(app):
    p = fresh(app)
    p.cfg["cheat_categorias"] = True
    p.cfg["objetivos_categoria"] = "objetos"
    first = Objeto("dinero", "First briefcase", p.j.x + 10, p.j.y)
    second = Objeto("dinero", "Second briefcase", p.j.x + 20, p.j.y)
    p.objetos = [first, second]
    assert p.fijar(callar=True) is first
    p.objetos.remove(first)
    first.recogido = True
    assert p.fijar(callar=True) is second


def test_target_shift_q_opens_spoken_category_menu_and_saves_selection(app):
    from juego import rutas
    p = fresh(app)
    p.cfg["cheat_categorias"] = True
    assert targeting.category(p) == "enemigos"
    # App(pruebas=True) deliberately replaces guardar with a no-op.
    saved_path, saved_writer = p.cfg.archivo, p.cfg.guardar
    try:
        p.cfg.archivo = os.path.join(rutas.DATA, "nov27_target_menu_config.json")
        p.cfg.guardar = lambda: Config.guardar(p.cfg)
        p.tecla(type("Event", (), {"key": pygame.K_q, "mod": pygame.KMOD_SHIFT})())
        screen = app.pila[-1]
        assert screen is not p and "objetivos" in screen.titulo.lower()
        assert all(o.ayuda for o in screen.opciones[:len(targeting.CATEGORIES)])
        screen.opciones[targeting.CATEGORIES.index("vehiculos")].accion()
        assert app.pila[-1] is p and targeting.category(p) == "vehiculos"
        assert Config(p.cfg.archivo)["objetivos_categoria"] == "vehiculos"
        v = car(p)
        p.tecla(type("Event", (), {"key": pygame.K_q, "mod": 0})())
        assert p.objetivo is v
    finally:
        p.cfg.archivo, p.cfg.guardar = saved_path, saved_writer


def test_target_shift_q_off_keeps_stock_anyone_selection(app):
    p = fresh(app)
    civil = Persona("civil", p.j.x + 1, p.j.y)
    p.personas.append(civil)
    p.cfg["objetivos_categoria"] = "vehiculos"
    p.tecla(type("Event", (), {"key": pygame.K_q, "mod": pygame.KMOD_SHIFT})())
    assert app.pila[-1] is p and p.objetivo is civil
    assert p.cfg["objetivos_categoria"] == "vehiculos"


def test_target_online_ignores_category_toggle_and_preserves_stock_controls(app):
    p = fresh(app)
    p.cfg["cheat_categorias"] = True
    p.cfg["objetivos_categoria"] = "vehiculos"
    p.en_servidor = True
    p.sv_objetivos = lambda *args: []
    civil = Persona("civil", p.j.x + 1, p.j.y)
    p.personas.append(civil)
    assert targeting.menu(p) is None
    p.tecla(type("Event", (), {"key": pygame.K_q, "mod": pygame.KMOD_SHIFT})())
    assert app.pila[-1] is p and p.objetivo is civil
    p.tecla(type("Event", (), {"key": pygame.K_q, "mod": 0})())
    assert p.objetivo is None


def test_target_category_config_roundtrip_and_invalid_value_use_safe_default(app):
    from juego import rutas
    p = fresh(app)
    assert POR_DEFECTO["objetivos_categoria"] == "enemigos"
    assert POR_DEFECTO["cheat_categorias"] is False
    c = Config(os.path.join(rutas.DATA, "nov27_target_config.json"))
    c.v = copy.deepcopy(POR_DEFECTO)
    c["objetivos_categoria"] = "mision"
    c.guardar()
    assert Config(c.archivo)["objetivos_categoria"] == "mision"
    c["objetivos_categoria"] = "unknown-category"
    c.guardar()
    assert Config(c.archivo)["objetivos_categoria"] == "enemigos"
    p.cfg["objetivos_categoria"] = "unknown-category"
    assert targeting.category(p) == "enemigos"


def test_target_category_menu_help_and_selection_are_bilingual(app):
    from juego import i18n
    p = fresh(app)
    p.cfg["cheat_categorias"] = True
    original = i18n.actual()
    environment = os.environ.get("PUERTOBRAVO_IDIOMA")
    try:
        for language, title, people, hint in (("es", "Categor\u00eda", "Personas", "Guarda"),
                                               ("en", "Target", "People", "Save")):
            os.environ["PUERTOBRAVO_IDIOMA"] = language
            i18n.cargar(language)
            screen = targeting.menu(p)
            assert screen.titulo.startswith(title)
            people_option = screen.opciones[targeting.CATEGORIES.index("personas")]
            assert people_option.texto.startswith(people) and people_option.ayuda.startswith(hint)
            app.cerrar(screen)
    finally:
        if environment is None:
            os.environ.pop("PUERTOBRAVO_IDIOMA", None)
        else:
            os.environ["PUERTOBRAVO_IDIOMA"] = environment
        i18n.cargar(original)


def test_target_category_menu_cancel_does_not_change_saved_category(app):
    p = fresh(app)
    p.cfg["cheat_categorias"] = True
    p.cfg["objetivos_categoria"] = "personas"
    screen = targeting.menu(p)
    assert screen.i == targeting.CATEGORIES.index("personas")
    app.cerrar(screen)
    assert targeting.category(p) == "personas"


def test_target_mission_object_selection_supports_u_teleport(app):
    p = fresh(app)
    p.cfg["cheat_categorias"] = p.cfg["cheat_teleport"] = True
    p.cfg["objetivos_categoria"] = "mision"
    x, y = p.mundo.punto_libre(p.j.x + 40, p.j.y + 10)
    item = Objeto("mision", "Mission briefcase", x, y)
    p.objetos.append(item)
    p.mision = {"objeto": item}
    assert p.fijar(callar=True) is item and p.objetivo is None
    p.tecla(type("Event", (), {"key": pygame.K_u, "mod": 0})())
    assert item.dist(*p.pos()) < 10 and item in p.objetos


def test_target_inactive_police_helicopter_uses_vehicle_category(app):
    p = fresh(app)
    p._heli_llega()
    helicopter = p.heli["veh"]
    helicopter.x, helicopter.y = p.j.x + 100, p.j.y
    assert p.fijar(callar=True) is None
    p.cfg["cheat_categorias"] = True
    p.cfg["objetivos_categoria"] = "vehiculos"
    assert p.fijar(callar=True) is helicopter


def armed_helicopter(app):
    p = fresh(app)
    p.cfg["sin_policia"] = False
    p.cfg["helicoptero_policia"] = True
    p.j.estrellas = 5
    p._heli_llega()
    h = p.heli
    h.update(estado="vigila", t_disparo=0.0)
    h["veh"].x, h["veh"].y = p.j.x + 25, p.j.y
    p.oculto_del_cielo = lambda: False
    return p, h


def test_armed_police_helicopter_is_a_real_enemy_during_pursuit(app):
    from juego import targeting
    p, h = armed_helicopter(app)
    for state in ("llega", "vigila", "busca"):
        h["estado"] = state
        assert targeting.vehicle_threat(p, h["veh"])
        assert p.fijar(callar=True) is h["veh"]
    p.rendido = {"x": p.j.x, "y": p.j.y}
    assert not targeting.vehicle_threat(p, h["veh"])
    p.rendido = None
    p.j.estrellas = 0
    assert not targeting.vehicle_threat(p, h["veh"])
    p.j.estrellas = 5
    p.cfg["helicoptero_policia"] = False
    assert not targeting.vehicle_threat(p, h["veh"])


def test_police_helicopter_really_shoots_player_and_occupied_vehicle(app):
    from juego import calle
    p, h = armed_helicopter(app)
    old_random = calle.random.random
    calle.random.random = lambda: 0.0
    try:
        health = p.j.salud
        p._heli_dispara(h, .1)
        assert p.j.salud < health and h["veh"].ataco_primero
        v = car(p)
        p._subir(v, False, callar=True)
        health = v.salud
        h["t_disparo"] = 0.0
        p._heli_dispara(h, .1)
        assert v.salud < health
        p.cfg["invulnerable"] = True
        p.cheat_repair(v)
        health = v.salud
        h["t_disparo"] = 0.0
        p._heli_dispara(h, .1)
        assert v.salud == health
    finally:
        calle.random.random = old_random


def test_police_helicopter_respects_cover_surrender_search_and_frozen_time(app):
    from juego import calle
    p, h = armed_helicopter(app)
    old_random = calle.random.random
    calle.random.random = lambda: 0.0
    try:
        health = p.j.salud
        for case in ("cover", "surrender", "search", "frozen", "transition", "online", "inside"):
            p.oculto_del_cielo = lambda: case == "cover"
            p.rendido = {"x": p.j.x, "y": p.j.y} if case == "surrender" else None
            h["estado"] = "busca" if case == "search" else "vigila"
            p.transicion = case == "transition"
            p.en_servidor = case == "online"
            p.interior = {"id": "shelter"} if case == "inside" else None
            h["t_disparo"] = 0.0
            p._heli_dispara(h, 0 if case == "frozen" else .1)
            assert p.j.salud == health, case
    finally:
        calle.random.random = old_random


def test_police_helicopter_returned_fire_hits_original_aircraft(app):
    p, h = armed_helicopter(app)
    p.cfg["cheat_reflejar"] = True
    health, aircraft_health = p.j.salud, h["veh"].salud
    p._heli_dispara(h, .1)
    assert p.j.salud == health and h["veh"].salud < aircraft_health
    assert h["veh"].ataco_primero


def test_police_helicopter_stops_attack_after_player_takes_it(app):
    from juego import targeting
    p, h = armed_helicopter(app)
    app.vuelo_en_pruebas = True
    p.cfg["cheat_entrar"] = True
    v = h["veh"]
    p.objetivo = v
    assert p.cheat_enter_target()
    assert p.j.veh is v and p.heli is None and not targeting.vehicle_threat(p, v)
    health = p.j.salud
    p._heli_dispara(h, 10)
    assert p.j.salud == health and v in p.vehiculos


def test_target_radar_hostility_labels_use_actual_intent(app):
    from juego.i18n import tr
    p = fresh(app)
    p.cfg["radar_filtro"] = "personas"
    attacker = enemy(p, distance=5)
    gang = enemy(p, "banda", distance=6)
    dummy = enemy(p, distance=7)
    dummy.inofensivo = True
    p.rep_banda = lambda name: 30
    rows = {row[3]: row[0] for row in p._radar_construir()}
    assert rows[attacker].endswith(tr(" hostil"))
    assert not rows[gang].endswith(tr(" hostil"))
    assert not rows[dummy].endswith(tr(" hostil"))


def test_target_vehicle_shooting_reminder_ignores_nonattacking_npcs(app):
    p = fresh(app)
    p.j.veh = car(p)
    firearm = next(a for a in p.datos["armas"] if a["tipo"] == "fuego")
    p.j.armas[firearm["id"]] = {"cargador": 1, "reserva": 0}
    p.rep_banda = lambda name: 30
    enemy(p, "banda", distance=5)
    dummy = enemy(p, distance=6)
    dummy.inofensivo = True
    p.recordar_disparo_veh()
    assert "disparo_veh" not in p.j.recordado
    enemy(p, distance=7)
    p.recordar_disparo_veh()
    assert "disparo_veh" in p.j.recordado


# Uses fresh/enemy/car and the entities imported by test_cheats.py.


def _retaliation_partida(app):
    p = fresh(app)
    p.cfg["sin_policia"] = False
    p.cfg["consecuencias"] = "apagado"
    p.cfg["patrullas_calle"] = False
    p.cfg["defensa_propia"] = True
    p.j.ciudadania = 0
    p.j.puntos_busqueda = 0
    p.j.estrellas = 0
    p.t = p.t_auxilio = 10
    witness = Persona("civil", p.j.x + 12, p.j.y, "Witness")
    witness.estado = "quieto"
    p.personas.append(witness)
    return p


def _retaliation_attacker(p, kind="enemigo", distance=10, weapon="pistola"):
    q = enemy(p, tipo=kind, distance=distance)
    q.arma, q.estado, q.t_disparo, q.punteria = weapon, "ataca", 0, 0
    q.salud = 2000
    return q


def test_actual_missed_npc_shot_records_first_attack_before_return_damage(app):
    p = _retaliation_partida(app)
    q = _retaliation_attacker(p)
    health = p.j.salud
    p.actualizar_personas(0.01)
    assert p.j.salud == health and p.fue_agresor(q) and p.es_agresor(q)
    p.danar_persona(q, 10)
    assert not getattr(q, "provocado", False) and q.salud == 1990
    before = p.j.puntos_busqueda
    p.danar_persona(q, 5000)
    assert q.muerto and p.j.puntos_busqueda == before == 0


def test_invulnerability_does_not_hide_the_actual_npc_initiating_attack(app):
    p = _retaliation_partida(app)
    p.cfg["invulnerable"] = True
    q = _retaliation_attacker(p)
    health = p.j.salud
    p.actualizar_personas(0.01)
    p.danar_persona(q, 10)
    assert p.j.salud == health and p.fue_agresor(q)
    assert not getattr(q, "provocado", False)


def test_reflected_first_mission_shot_does_not_report_unprovoked_player_kill(app):
    p = _retaliation_partida(app)
    p.cfg["cheat_reflejar"] = True
    q = _retaliation_attacker(p)
    q.tag, q.salud = "mision", 1
    said = []
    p.decir = lambda message, *args, **kwargs: said.append(str(message))
    p.actualizar_personas(0.01)
    assert q.muerto and p.fue_agresor(q)
    assert not getattr(q, "provocado", False) and p.j.puntos_busqueda == 0
    assert not any("no te atacaba" in message for message in said)


def test_defence_option_off_keeps_actual_initiator_without_false_provocation(app):
    p = _retaliation_partida(app)
    p.cfg["defensa_propia"] = False
    q = _retaliation_attacker(p)
    p.actualizar_personas(0.01)
    assert p.fue_agresor(q) and not p.es_agresor(q)
    assert not getattr(q, "agresor", False)
    p.danar_persona(q, 10)
    assert not getattr(q, "provocado", False)
    said = []
    p.decir = lambda message, *args, **kwargs: said.append(str(message))
    p.danar_persona(q, 5000)
    assert q.muerto and p.j.puntos_busqueda > 0
    assert not any("no te atacaba" in message for message in said)


def test_player_first_hit_is_not_laundered_by_later_npc_attack_or_reflection(app):
    p = _retaliation_partida(app)
    p.cfg["cheat_reflejar"] = True
    q = _retaliation_attacker(p)
    q.t_disparo = 999
    p.danar_persona(q, 5)
    assert q.provocado and not p.fue_agresor(q)
    q.t_disparo = 0
    p.actualizar_personas(0.01)
    assert q.provocado and not p.fue_agresor(q)
    p.danar_persona(q, 5000)
    assert q.muerto and p.j.puntos_busqueda > 0


def test_peaceful_civilian_assault_and_homicide_keep_normal_consequences(app):
    p = _retaliation_partida(app)
    q = Persona("civil", p.j.x + 1, p.j.y, "Peaceful pedestrian")
    q.estado = "quieto"
    p.personas.append(q)
    p.danar_persona(q, 5)
    assert q.provocado and p.j.puntos_busqueda > 0 and not p.fue_agresor(q)
    before = p.j.puntos_busqueda
    p.danar_persona(q, 5000)
    assert q.muerto and p.j.puntos_busqueda > before


def test_hostile_intent_before_first_attack_does_not_create_fake_self_defence(app):
    p = _retaliation_partida(app)
    q = _retaliation_attacker(p)
    q.estado = "quieto"
    q.t_disparo = 999
    p.actualizar_personas(0.01)
    assert not p.fue_agresor(q)
    p.danar_persona(q, 5000)
    assert q.muerto and p.j.puntos_busqueda > 0


def test_respected_gang_member_does_not_become_an_aggressor_from_proximity(app):
    p = _retaliation_partida(app)
    q = _retaliation_attacker(p, kind="banda", distance=1)
    q.banda = "Los Calaveras"
    p.j.rep_bandas[q.banda] = 50
    health = p.j.salud
    p.actualizar_personas(0.01)
    assert p.j.salud == health and not p.fue_agresor(q)
    assert q.salud == 2000 and not getattr(q, "provocado", False)


def test_contact_retaliation_uses_the_recorded_actual_attack(app):
    p = _retaliation_partida(app)
    p.cfg["cheat_contacto"] = True
    p.cfg["invulnerable"] = True
    q = _retaliation_attacker(p, distance=1, weapon="punos")
    p.actualizar_personas(0.01)
    assert p.fue_agresor(q)
    p.cheat_step()
    assert q.muerto and p.j.puntos_busqueda == 0
    assert not getattr(q, "provocado", False)


def test_runover_retaliation_uses_the_recorded_actual_attack(app):
    p = _retaliation_partida(app)
    p.cfg["cheat_atropellar"] = True
    q = _retaliation_attacker(p, distance=1)
    p.actualizar_personas(0.01)
    q.salud = 20
    v = car(p)
    p.j.veh, v.vel = v, 8
    p._choques_jugador(v)
    assert q.muerto and p.j.puntos_busqueda == 0
    assert not getattr(q, "provocado", False)


def test_hostile_vehicle_ram_records_crew_aggression_before_they_disembark(app):
    p = _retaliation_partida(app)
    player = car(p)
    p.j.veh, player.vel = player, 8
    attacker = car(p)
    attacker.x += 2
    attacker.ia, attacker.hostil, attacker.ocupado = "enemigos", True, True
    attacker.vel, attacker.t_choque = 10, 0
    q = _retaliation_attacker(p)
    q.tag = "mision"
    p.personas.remove(q)
    attacker.pasajeros = [q]
    health = player.salud
    p._ia_enemigos(attacker, 2, 0.01)
    assert player.salud < health and p.fue_agresor(attacker) and p.fue_agresor(q)
    p.bajar_enemigos(attacker)
    assert q in p.personas and p.fue_agresor(q)
    p.danar_persona(q, 5000)
    assert q.muerto and p.j.puntos_busqueda == 0


def test_player_first_vehicle_shot_cannot_become_npc_self_defence_after_a_ram(app):
    from juego import combate
    p = _retaliation_partida(app)
    player = car(p)
    p.j.veh, player.vel = player, 8
    target = car(p)
    target.x += 2
    target.ia, target.hostil, target.ocupado = "enemigos", True, True
    target.vel, target.t_choque = 10, 0
    q = _retaliation_attacker(p)
    p.personas.remove(q)
    target.pasajeros = [q]
    p.dar_arma("pistola", 1)
    p.objetivo = target
    before = target.salud
    saved = combate.random.random
    combate.random.random = lambda: 0
    try:
        p.atacar()
    finally:
        combate.random.random = saved
    assert target.salud < before and target.provocado and q.provocado
    p._ia_enemigos(target, 2, 0.01)
    assert not p.fue_agresor(target) and not p.fue_agresor(q)


def test_reflected_police_first_attack_remains_subject_to_police_consequences(app):
    p = _retaliation_partida(app)
    p.cfg["cheat_reflejar"] = True
    p.j.estrellas = 3
    q = _retaliation_attacker(p, kind="policia")
    q.salud = 1
    p.actualizar_personas(0.01)
    assert q.muerto and p.fue_agresor(q)
    assert not getattr(q, "provocado", False) and p.j.puntos_busqueda > 0


def test_actual_civilian_slap_is_recorded_before_the_player_returns_damage(app):
    p = _retaliation_partida(app)
    p.cfg["invulnerable"] = True
    q = Persona("civil", p.j.x + 1, p.j.y, "Attacking pedestrian")
    q.estado = "quieto"
    p.personas.append(q)
    p.pegarte(q)
    assert p.fue_agresor(q)
    p.danar_persona(q, 5)
    assert not getattr(q, "provocado", False) and p.j.puntos_busqueda == 0
    p.danar_persona(q, 5000)
    assert q.muerto and p.j.puntos_busqueda == 0


def test_recorded_first_attack_does_not_bypass_normal_mission_surrender(app):
    p = _retaliation_partida(app)
    q = _retaliation_attacker(p)
    q.tag, q.salud, q.salud_entera, q.sospechoso = "mision", 100, 100, True
    p.actualizar_personas(0.01)
    p.danar_persona(q, 90)
    assert q.rendido and not q.muerto and q.salud > 0
    assert not q.hostil and not getattr(q, "provocado", False)


def test_actual_gang_first_attack_uses_defence_reputation_instead_of_unprovoked_penalty(app):
    from juego import honrado
    p = _retaliation_partida(app)
    q = _retaliation_attacker(p, kind="banda")
    q.banda, q.avisado, q.deja_pasar = "Los Calaveras", True, False
    before = p.rep_banda(q.banda)
    p.actualizar_personas(0.01)
    assert p.fue_agresor(q)
    p.danar_persona(q, 5000)
    assert p.rep_banda(q.banda) == before - honrado.AJ.entero("banda_defensa_rep")
    assert p.j.puntos_busqueda == 0
    other = _retaliation_attacker(p, kind="banda")
    other.banda, other.t_disparo = q.banda, 999
    before = p.rep_banda(q.banda)
    p.danar_persona(other, 5000)
    assert p.rep_banda(q.banda) == before - 4
    assert p.j.puntos_busqueda > 0


def test_collision_before_ai_update_keeps_the_actual_vehicle_initiator(app):
    for player_speed, npc_speed in ((0, 2), (0, 10), (8, 0)):
        p = _retaliation_partida(app)
        player = car(p)
        p.j.veh, player.vel = player, player_speed
        target = car(p)
        target.y += 2
        target.ia, target.hostil, target.ocupado = "enemigos", True, True
        target.vel, target.rumbo = npc_speed, 180
        q = _retaliation_attacker(p)
        p.personas.remove(q)
        target.pasajeros = [q]
        health = player.salud
        p._choques_jugador(player)
        assert player.salud < health
        if player_speed == 0:
            assert p.fue_agresor(target) and p.fue_agresor(q)
            assert not getattr(q, "provocado", False)
        else:
            assert target.provocado and q.provocado and not p.fue_agresor(q)


# Integrate into pruebas/test_cheats.py; uses its existing helpers/imports.

def _nov27_meal(n=1):
    return {"plato": True, "nombre": "Cooked meal", "n": n, "cad": 0,
            "hambre": 45, "sed": 0, "salud": 0, "animo": 0}


def test_nov27_real_melee_firearm_and_explosive_attacks_eventually_one_hit(app):
    from juego import combate
    weapons = [a["id"] for a in app.datos["armas"] if a["tipo"] in ("cuerpo", "fuego", "explosivo")]
    saved_random = combate.random.random
    combate.random.random = lambda: 0.0
    try:
        for ident in weapons:
            p = fresh(app)
            p.cfg["cheat_crecer"] = True
            p.j.cheat_bajas = 200
            p.cheat_sync_growth()
            a = p.armas_d[ident]
            raw_damage = a["dano"]
            p.dar_arma(ident, 10)
            p.j.arma = ident
            q = enemy(p, distance=min(1, a["alcance"] * .5))
            q.salud = 300
            p.objetivo = q
            p.atacar()
            if a["tipo"] == "explosivo":
                assert len(p.explosiones) == 1
                p._estallar(p.explosiones.pop())
            assert q.muerto, ident
            assert p.j.cheat_bajas == 201 and a["dano"] == raw_damage
    finally:
        combate.random.random = saved_random


def test_nov27_kill_damage_growth_is_real_for_vehicle_hits_and_blasts(app):
    from juego import combate
    saved_random = combate.random.random
    combate.random.random = lambda: 0.0
    try:
        for kind in ("fuego", "explosivo"):
            p = fresh(app)
            p.cfg["cheat_crecer"] = True
            p.j.cheat_bajas = 100
            p.cheat_sync_growth()
            a = next(a for a in p.datos["armas"] if a["tipo"] == kind)
            p.dar_arma(a["id"], 10)
            p.j.arma = a["id"]
            v = car(p)
            v.x += min(10, a["alcance"] * .5)
            v.salud = v.salud_max = 100000
            p.objetivo = v
            p.atacar()
            if kind == "explosivo":
                p._estallar(p.explosiones.pop())
            factor = .55 if kind == "fuego" else 1.3
            assert math.isclose(v.salud, 100000 - (a["dano"] + 200) * factor)
    finally:
        combate.random.random = saved_random


def test_nov27_explosive_growth_applies_once_before_blast_falloff(app):
    p = fresh(app)
    p.cfg["cheat_crecer"] = True
    p.j.cheat_bajas = 10
    q = enemy(p, distance=10)
    q.salud = 1000
    p._estallar({"x": q.x - 4, "y": q.y, "radio": 8, "dano": 100, "arma": "granada"})
    assert math.isclose(q.salud, 1000 - 120 * .7)


def test_nov27_menus_and_status_report_effective_damage_and_skills(app):
    from juego import menus_extra
    p = fresh(app)
    p.cfg["cheat_crecer"] = True
    p.j.cheat_bajas = 25
    p.cheat_sync_growth()
    raw = copy.deepcopy(p.armas_d["punos"])
    menus_juego.menu_armas(p)
    row = app.pila[-1].opciones[0]
    expected = str(raw["dano"] + 50).removesuffix(".0")
    assert expected in row.texto and expected in row.ayuda
    assert p.armas_d["punos"] == raw
    app.cerrar(app.pila[-1])
    said = []
    p.decir = lambda message, *args, **kwargs: said.append(message)
    p.estado()
    assert "+50" in said[-1] and expected in said[-1]
    menus_extra.progreso(p)
    app.pila[-1].opciones[0].accion()
    assert any("+50" in o.texto for o in app.pila[-1].opciones)
    assert any("150" in o.texto for o in app.pila[-1].opciones)


def test_nov27_full_meal_consumes_stock_and_earns_damage_health_and_practice(app):
    p = fresh(app)
    p.cfg["vida_realista"] = True
    p.j.hab = dict.fromkeys(p.j.hab, 0)
    meal = _nov27_meal(2)
    lotes = [meal]
    assert p.comer_lote(lotes, meal) is None and meal["n"] == 2
    p.cfg["cheat_comer"] = True
    base = p.j.salud_max
    assert p.comer_lote(lotes, meal) and meal["n"] == 1
    assert p.j.stats["cheat_comidas"] == 1 and p.j.salud_max == base + 1
    assert p.cheat_damage(10) == 11
    assert p.comer_lote(lotes, meal) and not lotes
    assert p.j.stats["cheat_comidas"] == 2 and p.nivel("punteria") == 1
    assert p.comer_lote(lotes, meal) is None and p.j.stats["cheat_comidas"] == 2


def test_nov27_hungry_meal_only_sates_and_next_full_meal_earns_growth(app):
    p = fresh(app)
    p.cfg["vida_realista"] = p.cfg["cheat_comer"] = True
    p.j.hambre = 20
    meal = _nov27_meal(2)
    lotes = [meal]
    assert p.comer_lote(lotes, meal) and p.j.hambre == 0
    assert p.j.stats.get("cheat_comidas", 0) == 0
    assert p.comer_lote(lotes, meal)
    assert p.j.stats["cheat_comidas"] == 1


def test_nov27_failed_expired_missing_or_nonfood_consumption_never_earns_growth(app):
    from juego.compra import productos, comestible
    p = fresh(app)
    p.cfg["cheat_comer"] = p.cfg["vida_realista"] = True
    p.dia = 5
    expired = _nov27_meal()
    expired["cad"] = 4
    assert p.comer_lote([expired], expired) is None and expired["n"] == 1
    missing = _nov27_meal()
    assert p.comer_lote([], missing) is None
    ingredient = next(a for a in productos(p) if not comestible(a))
    raw = p._lote_de(ingredient)
    assert p.comer_lote([raw], raw) is None
    p.ha_bebido(10)
    p.tomar(0, 10)
    p.cheat_nutrition(float("nan"))
    assert p.j.stats.get("cheat_comidas", 0) == 0


def test_nov27_restaurant_full_meals_require_payment_before_growth(app):
    p = fresh(app)
    p.cfg["vida_realista"] = p.cfg["cheat_comer"] = True
    meal = {"nombre": "Meal", "precio": 20, "hambre": 45, "sed": 0, "salud": 0}
    buy = menus_juego._comprar_comida(p, meal)
    p.j.dinero = 0
    buy()
    assert p.j.stats.get("cheat_comidas", 0) == 0
    p.j.dinero = 100
    buy()
    assert p.j.dinero == 80 and p.j.stats["cheat_comidas"] == 1


def test_nov27_food_growth_saved_and_independent_from_kill_growth(app):
    p = fresh(app)
    p.cfg["cheat_crecer"] = p.cfg["cheat_comer"] = True
    p.j.cheat_bajas = 4
    p.j.stats["cheat_comidas"] = 3
    p.cheat_sync_growth()
    assert p.j.salud_max == 107 and p.cheat_damage(10) == 21
    data = copy.deepcopy(p.a_dict())
    app.empezar_partida(data)
    p = app.partida
    assert p.j.stats["cheat_comidas"] == 3 and p.j.salud_max == 107
    p.cheat_sync_growth()
    assert p.j.salud_max == 107
    p.cfg["cheat_comer"] = False
    p.cheat_sync_growth()
    assert p.j.salud_max == 104 and p.cheat_damage(10) == 18
    p.cfg["cheat_crecer"] = False
    p.cheat_sync_growth()
    assert p.j.salud_max == 100 and p.cheat_damage(10) == 10
    assert p.j.stats["cheat_comidas"] == 3 and p.j.cheat_bajas == 4


def test_nov27_online_food_keeps_normal_fullness_and_growth_disabled(app):
    p = fresh(app)
    p.cfg["vida_realista"] = p.cfg["cheat_comer"] = True
    p.en_servidor = True
    meal = _nov27_meal(2)
    lotes = [meal]
    assert p.comer_lote(lotes, meal) is None and meal["n"] == 2
    p.j.hambre = 30
    assert p.comer_lote(lotes, meal) and p.j.stats.get("cheat_comidas", 0) == 0
    assert p.cheat_food_growth() == 0


def test_nov27_non_normal_world_rates_activate_and_consume_real_focus(app):
    from juego.cheat_time import SETTING, world_rate
    for rate in (0.0, .25, 5.0):
        p = fresh(app)
        p.cfg["cheat_tiempo"] = True
        p.cfg[SETTING] = rate
        p.j.foco = 50
        assert p._paso_lento(.5) == .2
        assert p.lento and p.j.foco == 40 and world_rate(p) == rate
        p.cfg["cheat_foco"] = True
        p.j.foco = 2
        p._paso_lento(.5)
        assert p.j.foco == 100 and p.lento
        p.cfg[SETTING] = 1.0
        p._paso_lento(.5)
        assert p.j.foco == 100 and not p.lento


def test_nov27_focus_exhaustion_restores_saved_normal_speed_in_same_frame(app):
    from juego.cheat_time import SETTING, world_rate
    for rate in (0.0, .25, 5.0):
        p = fresh(app)
        _slow_world_ready(p)
        p.cfg["cheat_foco"] = False
        p.cfg["cheat_tiempo"] = True
        p.cfg[SETTING] = rate
        p.j.foco = .2
        before = p.t
        p.actualizar(.04)
        assert p.j.foco == 0 and not p.lento
        assert p.cfg[SETTING] == world_rate(p) == 1.0
        assert math.isclose(p.t - before, .04)


def test_nov27_backspace_space_restores_normal_world_and_stops_focus(app):
    from juego.cheat_time import SETTING, WorldSpeedMenu
    p = fresh(app)
    p.cfg["cheat_tiempo"] = p.cfg["cheat_foco"] = True
    p.cfg[SETTING] = 0.0
    ev = lambda key: pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="")
    p.tecla(ev(pygame.K_BACKSPACE))
    assert isinstance(app.pila[-1], WorldSpeedMenu) and p.lento
    app.pila[-1].tecla(ev(pygame.K_SPACE))
    assert app.pila[-1] is p and p.cfg[SETTING] == 1.0 and not p.lento
    assert p.cfg["cheat_foco"] and p.j.foco == 100

# Regression group: nov27_vehicle_market_tests.py
def _market_setup(app):
    from juego import vehicle_market as market
    p = fresh(app)
    p.cfg['cheat_mercado_vehiculos'] = True
    yard = next((l for l in p.lugares.values() if l.tipo == 'desguace' and l.mapa == p.mundo.id))
    dealer = next((l for l in p.lugares.values() if l.tipo == 'concesionario' and l.mapa == p.mundo.id))
    return (p, yard, dealer, market)

def _market_owned_car(p):
    from juego import sistemas
    v = car(p)
    v.propio, v.robado = (True, False)
    sistemas.poner(v, {'motor': 1})
    p.hacer_mio(v, callar=True)
    v.salud *= 0.6
    return v

def test_vehicle_market_off_and_online_preserve_normal_state(app):
    from juego import vehicle_market as market
    p = fresh(app)
    v = car(p)
    before = copy.deepcopy(p.j.desguace)
    assert market.menu_options(p, next((l for l in p.lugares.values() if l.tipo == 'desguace'))) == []
    p._subir(v, True, callar=True)
    assert p.j.desguace == before
    p.cfg['cheat_mercado_vehiculos'] = True
    p.en_servidor = True
    assert not market.enabled(p)
    assert market.step(p, 30) is None and p.j.desguace == before

def test_vehicle_market_player_sale_buy_and_stale_actions_conserve_assets(app):
    p, yard, dealer, market = _market_setup(app)
    v = _market_owned_car(p)
    health, improvements = (v.salud, copy.deepcopy(v.mejoras))
    money = p.j.dinero
    assert market.sell_vehicle(p, yard, v)[0]
    s = market.market_state(p)
    e = s['cars'][0]
    uid = e['uid']
    bid, ask = (market.quote(p, e, False), market.quote(p, e))
    assert p.j.dinero == money + bid and s['venues'][yard.id]['wallet'] == 100000 - bid
    assert v.muerto and v not in p.vehiculos
    physical = market._physical(p, uid)
    assert physical and physical.tag == 'market_lot' and physical.cerrado
    assert physical.salud == health and physical.mejoras == improvements
    assert not market.sell_vehicle(p, yard, v)[0]
    assert market.buy_vehicle(p, uid, yard)[0]
    assert p.j.dinero == money + bid - ask
    assert s['venues'][yard.id]['wallet'] + p.j.dinero == 100000 + money
    assert not s['cars'] and p.es_mio(physical) and (not physical.robado)
    assert physical.mejoras == improvements and physical.salud == health
    count, money = (len(p.vehiculos), p.j.dinero)
    assert not market.buy_vehicle(p, uid, yard)[0]
    assert len(p.vehiculos) == count and p.j.dinero == money
    assert market.sell_vehicle(p, yard, physical)[0]
    assert len(s['cars']) == 1 and s['cars'][0]['uid'] == uid

def test_vehicle_market_yard_to_dealer_transfer_keeps_one_car_and_money(app):
    p, yard, dealer, market = _market_setup(app)
    v = _market_owned_car(p)
    assert market.sell_vehicle(p, yard, v)[0]
    s = market.market_state(p)
    e = s['cars'][0]
    uid = e['uid']
    if dealer.get('modelos') and e['vehicle']['modelo'] not in dealer.get('modelos'):
        dealer = next((l for l in p.lugares.values() if l.tipo == 'concesionario' and (not l.get('modelos') or e['vehicle']['modelo'] in l.get('modelos'))))
    market._venue(p, dealer)
    total = p.j.dinero + sum((x['wallet'] for x in s['venues'].values()))
    assert market.buy_vehicle(p, uid, yard, 'venue:' + dealer.id)[0]
    assert e['owner'] == 'venue:' + dealer.id and e['venue'] == dealer.id
    assert len(s['cars']) == 1 and e['uid'] == uid
    assert p.j.dinero + sum((x['wallet'] for x in s['venues'].values())) == total
    assert len([v for v in p.vehiculos if not v.muerto and getattr(v, '_market_uid', None) == uid]) <= 1

def test_vehicle_market_rejects_stolen_rented_official_and_destroyed(app):
    p, yard, dealer, market = _market_setup(app)
    for attr, value in (('robado', True), ('alquilado', True), ('baja_definitiva', True), ('muerto', True)):
        v = _market_owned_car(p)
        setattr(v, attr, value)
        money = p.j.dinero
        assert not market.sell_vehicle(p, yard, v)[0]
        assert p.j.dinero == money and v in p.vehiculos
    v = _market_owned_car(p)
    v.salud = 0
    assert not market.sell_vehicle(p, yard, v)[0]
    official = next((m for m in p.datos['vehiculos'] if m['id'] == 'patrulla'))
    v = Vehiculo(official, p.j.x, p.j.y)
    p.vehiculos.append(v)
    v.propio = True
    assert not market.sell_vehicle(p, yard, v)[0]
    assert not market.market_state(p)['cars']

def test_vehicle_market_npc_buy_sell_uses_player_prices_and_finite_money(app):
    p, yard, dealer, market = _market_setup(app)
    v = car(p)
    v.ia, v.ocupado = ('trafico', True)
    a = market.register_actor(p, vehicle=v)
    s = market.market_state(p)
    uid = a['vehicles'][0]
    e = s['cars'][0]
    bid, ask = (market.quote(p, e, False), market.quote(p, e))
    wallet, player_money = (a['wallet'], p.j.dinero)
    market._venue(p, yard)
    assert market.buy_vehicle(p, uid, yard, 'venue:' + yard.id)[0]
    assert a['wallet'] == wallet + bid and (not a['vehicles'])
    assert market.buy_vehicle(p, uid, yard, 'npc:' + a['id'])[0]
    assert a['wallet'] == wallet + bid - ask and a['vehicles'] == [uid]
    assert e['owner'] == 'npc:' + a['id'] and len(s['cars']) == 1
    assert a['wallet'] + s['venues'][yard.id]['wallet'] == wallet + 100000
    assert p.j.dinero == player_money
    a['wallet'] = 0
    assert market.buy_vehicle(p, uid, yard, 'venue:' + yard.id)[0]
    assert a['wallet'] == bid
    a['wallet'] = 0
    before = copy.deepcopy(e)
    assert not market.buy_vehicle(p, uid, yard, 'npc:' + a['id'])[0]
    assert e == before and a['wallet'] == 0

def test_vehicle_market_actor_pool_persists_budget_and_activity_fields(app):
    p, yard, dealer, market = _market_setup(app)
    q = Persona('civil', p.j.x, p.j.y)
    a = market.register_actor(p, person=q)
    a.update(wallet=321, titulos={'basic': 4}, businesses=['example'], activity={'kind': 'study'})
    assert market.register_actor(p, person=q) is a and a['wallet'] == 321
    market.market_state(p)['business_offers'] = {'example': 900}
    saved = p.j.a_dict()
    j = Jugador()
    j.de_dict(copy.deepcopy(saved))
    p.j = j
    again = market.market_state(p)
    assert again['actors'][a['id']]['wallet'] == 321
    assert again['actors'][a['id']]['activity'] == {'kind': 'study'}
    assert again['business_offers'] == {'example': 900}
    for _ in range(30):
        market.register_actor(p, person=Persona('civil', p.j.x, p.j.y))
    assert len(market.market_state(p)['actors']) == market.MAX_ACTORS

def test_vehicle_market_npc_theft_has_stolen_title_and_no_player_blame(app):
    p, yard, dealer, market = _market_setup(app)
    assert market.sell_vehicle(p, yard, _market_owned_car(p))[0]
    s = market.market_state(p)
    e = s['cars'][0]
    v = market._physical(p, e['uid'])
    a = market.register_actor(p, person=Persona('banda', p.j.x, p.j.y))
    a.update(map=p.mundo.id, x=v.x, y=v.y)
    crimes = []
    p.delito = lambda *args, **kw: crimes.append(args)
    money = p.j.dinero
    assert market.claim_theft(p, v, a['id'])
    assert not market.claim_theft(p, v, a['id'])
    assert not crimes and p.j.dinero == money
    assert e['title'] == 'stolen' and e['owner'] == 'npc:' + a['id']
    assert a['vehicles'] == [e['uid']] and a['wanted'] == 1
    assert not market.buy_vehicle(p, e['uid'], yard)[0]
    assert len(s['cars']) == 1

def test_vehicle_market_normal_and_cheat_f_theft_transfer_stock_once(app):
    for cheat in (False, True):
        p, yard, dealer, market = _market_setup(app)
        assert market.sell_vehicle(p, yard, _market_owned_car(p))[0]
        s = market.market_state(p)
        e = s['cars'][0]
        v = market._physical(p, e['uid'])
        p.j.x, p.j.y = (v.x, v.y)
        p.objetivo = v
        p.cfg['cheat_entrar'] = cheat
        crimes = []
        p.delito = lambda *args, **kw: crimes.append(args)
        p.entrar_salir()
        if not cheat:
            assert p.forzando and p.j.veh is None
            p._forzar(10)
        assert p.j.veh is v and v.robado and (v.tag is None)
        assert not s['cars'] and crimes
        count = len(crimes)
        assert not market.claim_theft(p, v)
        assert len(crimes) == count

def test_vehicle_market_terminal_destruction_never_returns_to_stock(app):
    from juego import desguace
    p, yard, dealer, market = _market_setup(app)
    v = _market_owned_car(p)
    desguace.apuntar_venta(p, yard, v)
    s = market.market_state(p)
    assert s['retired'][-1]['title'] == 'destroyed' and (not s['cars'])
    assert not market.sell_vehicle(p, yard, v)[0]
    v = _market_owned_car(p)
    assert market.sell_vehicle(p, yard, v)[0]
    e = s['cars'][0]
    physical = market._physical(p, e['uid'])
    uid = e['uid']
    physical.salud = 0
    market.vehicle_removed(p, physical)
    p.quitar_vehiculo(physical)
    market._sync_physical(p)
    assert not s['cars'] and market._physical(p, uid) is None
    assert s['retired'][-1]['uid'] == uid and s['retired'][-1]['title'] == 'destroyed'

def test_vehicle_market_autonomous_npc_supplies_yard_stock_and_freezes(app):
    p, yard, dealer, market = _market_setup(app)
    v = car(p)
    v.ia, v.ocupado = ('trafico', True)
    market.step(p, 0.05)
    s = market.market_state(p)
    assert s['cars'] and s['cars'][0]['owner'].startswith('venue:')
    assert market._physical(p, s['cars'][0]['uid']) is not None
    before = copy.deepcopy(s)
    market.step(p, 0)
    assert s == before
    actor = next(iter(s['actors'].values()))
    actor['activity'] = {'kind': 'study', 'remaining': 20}
    s['trade_wait'] = 0
    before_wallet, before_cars = (actor['wallet'], copy.deepcopy(s['cars']))
    market.step(p, 0.05)
    assert actor['wallet'] == before_wallet and s['cars'] == before_cars

def test_vehicle_market_gameplay_menus_and_ngplus_copy_market_only(app):
    from juego import menus_lugares
    p, yard, dealer, market = _market_setup(app)
    menus_juego._desguace(p, yard)
    assert any(('usados' in o.texto or 'used' in o.texto for o in app.pila[-1].opciones))
    app.pila = [p]
    menus_lugares.concesionario(p, dealer)
    assert any(('usados' in o.texto or 'used' in o.texto for o in app.pila[-1].opciones))
    market.sell_vehicle(p, yard, _market_owned_car(p))
    old = copy.deepcopy(p.j.desguace)
    old['hoy'] = {yard.id: [99, 3]}
    p.j.desguace = {}
    market.carry_over(p, old)
    assert p.j.desguace['market']['cars'] == old['market']['cars']
    assert 'hoy' not in p.j.desguace

def test_vehicle_market_dead_and_active_hostile_npcs_do_not_trade(app):
    p, yard, dealer, market = _market_setup(app)
    for kind in ('civil', 'banda', 'policia'):
        q = Persona(kind, p.j.x, p.j.y)
        q.hostil = True
        p.j.estrellas = 3 if kind == 'policia' else 0
        assert market.register_actor(p, person=q) is None
        q.hostil = False
        p.j.estrellas = 0
        a = market.register_actor(p, person=q)
        assert a is not None
        a['dead'] = True
        assert market.register_actor(p, person=q) is None
    assert market.sell_vehicle(p, yard, _market_owned_car(p))[0]
    s = market.market_state(p)
    actor = next(iter(s['actors'].values()))
    actor['market_action'] = {'uid': s['cars'][0]['uid'], 'remaining': 0}
    before = copy.deepcopy(s['cars'])
    market.step(p, 0.05)
    assert s['cars'] == before and 'market_action' not in actor

def test_vehicle_market_large_earned_wallet_is_never_clamped(app):
    p, yard, dealer, market = _market_setup(app)
    assert market.sell_vehicle(p, yard, _market_owned_car(p))[0]
    s = market.market_state(p)
    e = s['cars'][0]
    a = market.register_actor(p, person=Persona('civil', p.j.x, p.j.y))
    wealth = 2 ** 60 + 123
    a['wallet'] = wealth
    price = market.quote(p, e)
    assert market.buy_vehicle(p, e['uid'], yard, 'npc:' + a['id'])[0]
    assert a['wallet'] == wealth - price
    assert market.money(str(wealth)) == wealth and market.money(wealth) == wealth
    assert market.money(True) == 0 and market.money(float('nan')) == 0

def test_vehicle_market_stale_npc_theft_cancels_on_sale_or_distance(app):
    p, yard, dealer, market = _market_setup(app)
    assert market.sell_vehicle(p, yard, _market_owned_car(p))[0]
    s = market.market_state(p)
    e = s['cars'][0]
    v = market._physical(p, e['uid'])
    a = market.register_actor(p, person=Persona('banda', v.x, v.y))
    a.update(map=p.mundo.id, x=v.x, y=v.y)
    a['market_action'] = {'uid': e['uid'], 'remaining': 0, 'owner': e['owner'], 'venue': e['venue'], 'map': p.mundo.id, 'x': v.x, 'y': v.y}
    other = market.register_actor(p, person=Persona('civil', v.x, v.y))
    assert market.buy_vehicle(p, e['uid'], yard, 'npc:' + other['id'])[0]
    v.vel = 20
    s['trade_wait'] = 999
    market.step(p, 0.05)
    assert e['owner'] == 'npc:' + other['id'] and e['title'] == 'clean'
    assert not a['vehicles'] and 'market_action' not in a
    assert not market.claim_theft(p, v, a['id'])
    assert market.buy_vehicle(p, e['uid'], yard, 'venue:' + yard.id)[0]
    a['map'] = 'another-map'
    assert not market.claim_theft(p, v, a['id'])
    a.update(map=p.mundo.id, x=v.x + 100, y=v.y)
    assert not market.claim_theft(p, v, a['id'])

def test_vehicle_market_failed_registration_preserves_stock_and_balances(app):
    p, yard, dealer, market = _market_setup(app)
    assert market.sell_vehicle(p, yard, _market_owned_car(p))[0]
    s = market.market_state(p)
    e = s['cars'][0]
    v = market._physical(p, e['uid'])
    before, money = (copy.deepcopy(s), p.j.dinero)
    p.hacer_mio = lambda *args, **kw: False
    assert not market.buy_vehicle(p, e['uid'], yard)[0]
    assert s == before and p.j.dinero == money
    assert v.tag == 'market_lot' and v.cerrado and (not v.propio) and (not p.es_mio(v))

def test_vehicle_market_buy_cannot_spend_business_principal_in_menu(app):
    p, yard, dealer, market = _market_setup(app)
    assert market.sell_vehicle(p, yard, _market_owned_car(p))[0]
    s = market.market_state(p)
    e = s['cars'][0]
    cost = market.quote(p, e)
    business = next((l for l in p.lugares.values() if l.tipo == 'negocio'))
    state = p.business_finance_state(create=True)
    state['debts'][business.id] = {'principal': cost + 100, 'remaining': cost + 100}
    p.j.dinero, p.j.banco, p.j.cajas = (cost, 0, {})
    before = copy.deepcopy(e)
    assert not market.buy_vehicle(p, e['uid'], yard)[0]
    assert e == before and p.j.dinero == 0
    assert state['debts'][business.id]['remaining'] == 100
    assert market._physical(p, e['uid']).tag == 'market_lot'

def test_vehicle_market_sale_repays_business_principal_without_world_tick(app):
    p, yard, dealer, market = _market_setup(app)
    v = _market_owned_car(p)
    business = next((l for l in p.lugares.values() if l.tipo == 'negocio'))
    state = p.business_finance_state(create=True)
    state['debts'][business.id] = {'principal': 100000, 'remaining': 100000}
    p.j.dinero, p.j.banco, p.j.cajas = (0, 0, {})
    timeline = p.t
    bid = market.quote(p, {'title': 'clean', 'vehicle': market._snapshot(p, v)}, False)
    assert market.sell_vehicle(p, yard, v)[0]
    assert p.j.dinero == 0 and state['debts'][business.id]['remaining'] == 100000 - bid
    assert p.j.stats['negocios_deuda_pagada'] == bid and p.t == timeline

def test_vehicle_market_scripted_healthy_explosion_never_respawns_stock(app):
    p, yard, dealer, market = _market_setup(app)
    assert market.sell_vehicle(p, yard, _market_owned_car(p))[0]
    s = market.market_state(p)
    e = s['cars'][0]
    uid = e['uid']
    v = market._physical(p, uid)
    assert v.salud > 0 and (not v.muerto)
    p.explotar(v)
    assert v.muerto and v not in p.vehiculos and (not s['cars'])
    market._sync_physical(p)
    market.step(p, 0.05)
    assert market._physical(p, uid) is None
    assert any((row['uid'] == uid and row['title'] == 'destroyed' for row in s['retired']))


# Regression group: nov27_npc_activity_tests.py
import json
from juego import npc_activities as npc
from juego.entidades import Persona, Jugador
from juego.vehicle_market import market_state, register_actor
from juego.necesidades import HAMBRE_POR_MINUTO

def _resident(app, role='civil'):
    p = fresh(app)
    p.cfg['cheat_vida_npc'] = True
    p.cfg['consecuencias'] = 'apagado'
    p.cfg['horarios'] = 'apagado'
    p.datos = dict(p.datos)
    p.datos['titulos'] = []
    person = Persona(role, p.j.x + 3, p.j.y, 'Resident')
    person.estado = 'quieto'
    p.personas = [person]
    actor = register_actor(p, person=person)
    npc.profile(actor, person)
    actor['wallet'] = 10000
    academy = next((l for l in p.mundo.lugares.values() if l.tipo == 'academia' and (not l.get('cursos') or 'punteria' in l.get('cursos'))))
    gym = next((l for l in p.mundo.lugares.values() if l.tipo == 'gimnasio'))
    food = next((l for l in p.mundo.lugares.values() if l.tipo in ('comida', 'pizzeria') and npc.food_choices(p, actor, l)))
    return (p, person, actor, academy, gym, food)

def _player(p):
    return copy.deepcopy((p.j.dinero, p.j.hab, p.j.titulos, p.j.ciudadania, p.j.salud, p.j.salud_max, p.j.hambre, p.j.stats, p.dia, p.reloj))

def test_npc_course_pays_once_finishes_after_four_hours_and_learns(app):
    p, person, actor, academy, _, _ = _resident(app)
    before = _player(p)
    price = int(p.precio('curso', 250))
    assert npc.start_action(p, actor, 'course', academy, 'punteria')
    assert actor['wallet'] == 10000 - price and actor['hab']['punteria'] == 0
    assert not npc.finish_action(p, actor)
    npc.step(p, 479.9)
    assert actor['hab']['punteria'] == 0
    npc.step(p, 0.2)
    assert actor['hab']['punteria'] == 320 and npc.level(actor, 'punteria') == 2
    assert abs(person.punteria - (actor['base_aim'] + 0.024)) < 1e-09
    assert not actor.get('activity') and (not npc.start_action(p, actor, 'course', academy, 'punteria'))
    assert market_state(p)['activity_takings'][academy.id] == price
    assert _player(p) == before

def test_npc_titles_require_own_standing_prerequisites_sessions_and_money(app):
    p, _, actor, academy, _, _ = _resident(app)
    before = _player(p)
    p.datos['titulos'] = [{'id': 'basic', 'nombre': 'Basic', 'precio': 100, 'horas': 2, 'sesiones': 2}, {'id': 'advanced', 'nombre': 'Advanced', 'precio': 200, 'horas': 1, 'sesiones': 1, 'requiere': 'basic', 'prestigio': 60}]
    assert not npc.start_action(p, actor, 'title', academy, 'advanced')
    assert npc.start_action(p, actor, 'title', academy, 'basic')
    npc.step(p, 240)
    assert actor['titulos']['basic'] == {'s': 1, 'ok': 0}
    assert not npc.start_action(p, actor, 'title', academy, 'basic')
    p.dia += 1
    assert npc.start_action(p, actor, 'title', academy, 'basic')
    npc.step(p, 240)
    assert actor['titulos']['basic']['ok'] == p.dia
    assert not npc.start_action(p, actor, 'title', academy, 'advanced')
    actor['ciudadania'] = 60
    p.dia += 1
    assert npc.start_action(p, actor, 'title', academy, 'advanced')
    npc.step(p, 120)
    assert actor['titulos']['advanced']['ok'] == p.dia and actor['wallet'] == 9600
    after = _player(p)
    assert after[:-2] == before[:-2] and p.reloj == before[-1]

def test_npc_food_uses_venue_menu_own_money_and_hunger_clock(app):
    p, person, actor, _, _, venue = _resident(app)
    origin = (person.x, person.y)
    before = _player(p)
    actor['hambre'] = 80
    food = npc.food_choices(p, actor, venue)[0]
    assert npc.start_action(p, actor, 'food', venue, food['id'])
    assert actor['wallet'] == 10000 - food['price'] and actor['hambre'] == 80
    npc.step(p, 29)
    assert actor.get('activity') and actor['hambre'] > 80
    assert person.estado == 'quieto' and person.dist(*p.mundo.punto_libre(venue.x, venue.y)) < 0.01
    npc.step(p, 1)
    assert not actor.get('activity')
    assert abs(actor['hambre'] - max(0, 80 + 15 * HAMBRE_POR_MINUTO - food['hunger'])) < 1e-08
    assert (person.x, person.y) == origin
    assert market_state(p)['activity_takings'][venue.id] == food['price']
    assert _player(p) == before

def test_npc_gym_and_skill_caps_are_normal_actual_stats(app):
    p, person, actor, academy, gym, _ = _resident(app)
    maximum = actor['salud_max']
    assert npc.start_action(p, actor, 'gym', gym)
    npc.step(p, 239)
    assert actor['salud_max'] == maximum
    npc.step(p, 1)
    assert actor['salud_max'] == maximum + 5 and person.salud_max == maximum + 5
    assert person.salud == person.salud_max
    assert not npc.start_action(p, actor, 'gym', gym)
    actor['salud_max'] = 150
    p.dia += 1
    assert not npc.start_action(p, actor, 'gym', gym)
    actor['hab']['resistencia'] = 6000
    assert npc.level(actor, 'resistencia') == 10
    assert not npc.start_action(p, actor, 'course', academy, 'resistencia')
    assert abs(npc.damage_factor(p, person) - 0.8) < 1e-09
    actor['hab']['punteria'] = 6000
    actor['activity_wait'] = 999
    npc.step(p, 0.05)
    assert person.punteria <= 1 and npc.level(actor, 'punteria') == 10

def test_npc_poor_idle_no_debt_no_player_funding_and_large_wallet_preserved(app):
    p, _, actor, academy, gym, venue = _resident(app)
    before = _player(p)
    actor['wallet'] = 0
    actor['hambre'] = 80
    assert not npc.start_action(p, actor, 'course', academy, 'punteria')
    assert not npc.start_action(p, actor, 'gym', gym)
    assert not npc.start_action(p, actor, 'food', venue)
    npc.step(p, 0.05)
    assert actor['wallet'] == 0 and (not actor.get('activity'))
    assert _player(p) == before
    huge = 10 ** 1000 + 123
    actor['wallet'] = huge
    npc.profile(actor)
    assert actor['wallet'] == huge
    assert npc.start_action(p, actor, 'course', academy, 'punteria')
    assert actor['wallet'] == huge - int(p.precio('curso', 250))

def test_npc_off_freeze_server_and_peer_connection_do_not_progress(app):
    p, _, actor, academy, _, _ = _resident(app)
    assert npc.start_action(p, actor, 'course', academy, 'punteria')
    original = copy.deepcopy(p.j.desguace)
    npc.step(p, 0)
    assert p.j.desguace == original
    p.cfg['cheat_vida_npc'] = False
    npc.step(p, 1000)
    assert actor['wallet'] == original['market']['actors'][actor['id']]['wallet']
    assert actor['activity_paused']['remaining'] == original['market']['actors'][actor['id']]['activity']['remaining']
    assert not actor.get('activity') and actor['busy_until'] == 0
    original = copy.deepcopy(p.j.desguace)
    p.cfg['cheat_vida_npc'] = True
    p.en_servidor = True
    npc.step(p, 1000)
    assert p.j.desguace == original
    p.en_servidor = False
    p.online_activo = lambda: True
    npc.step(p, 1000)
    assert p.j.desguace == original

def test_npc_trouble_interrupts_without_overriding_hostility_or_refunding(app):
    p, person, actor, academy, _, _ = _resident(app)
    assert npc.start_action(p, actor, 'course', academy, 'punteria')
    wallet = actor['wallet']
    person.hostil, person.estado = (True, 'ataca')
    npc.step(p, 0.05)
    assert not actor.get('activity') and actor['busy_until'] == 0
    assert actor['wallet'] == wallet and actor['hab']['punteria'] == 0
    assert person.hostil and person.estado == 'ataca'
    assert actor['activity_log'][-1]['result'] == 'interrupted'

def test_npc_save_resumes_same_identity_progress_budget_and_death_is_final(app):
    p, person, actor, academy, _, _ = _resident(app)
    assert npc.start_action(p, actor, 'course', academy, 'punteria')
    npc.step(p, 120)
    ident, wallet, remaining = (actor['id'], actor['wallet'], actor['activity']['remaining'])
    saved = json.loads(json.dumps(p.j.a_dict()))
    loaded = Jugador()
    loaded.de_dict(saved)
    p.j = loaded
    p.personas = []
    npc.step(p, 0.05)
    same = market_state(p)['actors'][ident]
    assert len(market_state(p)['actors']) == 1 and same['wallet'] == wallet
    assert same['activity']['remaining'] < remaining
    resident = next((q for q in p.personas if q._market_actor == ident))
    resident.muerto = True
    npc.person_died(p, resident)
    assert same['dead'] and (not same.get('activity'))
    p.personas = []
    npc.step(p, 1000)
    assert not p.personas and len(market_state(p)['actors']) == 1

def test_npc_planner_enrols_peaceful_roles_but_never_scripted_characters(app):
    for role in ('civil', 'banda', 'policia'):
        p, person, actor, _, _, _ = _resident(app, role)
        before = _player(p)
        npc.step(p, 0.05)
        assert actor.get('activity') and actor['busy_until'] > p.dia * 1440 + p.reloj
        assert _player(p) == before and person.estado == 'quieto'
    p = fresh(app)
    p.cfg['cheat_vida_npc'] = True
    for role, tag, hostile in [('enemigo', None, True), ('civil', 'mission', False), ('aliado', None, False)]:
        q = Persona(role, p.j.x, p.j.y)
        q.tag, q.hostil = (tag, hostile)
        p.personas.append(q)
    npc.step(p, 0.05)
    assert not market_state(p)['actors']

def test_npc_ledger_is_read_only_and_lists_real_progress_assets(app):
    p = fresh(app)
    before = copy.deepcopy(p.j.desguace)
    npc.menu(p)
    assert p.j.desguace == before
    p, _, actor, academy, _, _ = _resident(app)
    actor['businesses'] = ['test_business']
    actor['vehicles'] = ['vehicle-77']
    assert npc.start_action(p, actor, 'course', academy, 'punteria')
    state = copy.deepcopy(p.j.desguace)
    npc.menu(p)
    menu = app.pila[-1]
    menu.opciones[0].accion()
    texts = ' '.join((row.texto for row in app.pila[-1].opciones))
    assert 'test_business' in texts and 'vehicle-77' in texts and ('punteria' in texts)
    assert p.j.desguace == state

def test_npc_toggle_pauses_paid_work_restores_street_ai_and_resumes_once(app):
    p, person, actor, academy, _, _ = _resident(app)
    person.estado, person.bloque, person.u = ('pasea', (1, 1), 4.0)
    origin = (person.x, person.y, person.estado, person.bloque)
    actor['hab']['punteria'] = actor['hab']['resistencia'] = 600
    assert npc.start_action(p, actor, 'course', academy, 'punteria')
    npc.step(p, 10)
    wallet, remaining = (actor['wallet'], actor['activity']['remaining'])
    assert person.estado == 'quieto' and person.bloque is None
    assert person.punteria > actor['base_aim']
    p.cfg['cheat_vida_npc'] = False
    npc.option_changed(p)
    assert (person.x, person.y, person.estado, person.bloque) == origin
    assert person.punteria == actor['base_aim'] and npc.damage_factor(p, person) == 1
    npc.step(p, 1000)
    assert actor['wallet'] == wallet and actor['activity_paused']['remaining'] == remaining
    p.cfg['cheat_vida_npc'] = True
    npc.option_changed(p)
    npc.step(p, 1)
    assert actor['wallet'] == wallet and actor['activity']['remaining'] == remaining - 0.5
    assert person.estado == 'quieto' and person.bloque is None
    assert person.punteria > actor['base_aim'] and npc.damage_factor(p, person) < 1

def test_npc_new_game_rebases_paid_progress_and_course_daily_limit(app):
    p, _, actor, academy, _, _ = _resident(app)
    p.dia = 99
    assert npc.start_action(p, actor, 'course', academy, 'punteria')
    npc.step(p, 100)
    remaining, wallet = (actor['activity']['remaining'], actor['wallet'])
    p.dia, p.reloj = (1, 600)
    npc.carry_over(p)
    assert actor['busy_until'] == p.dia * 1440 + p.reloj + remaining
    assert actor['curso_dia'] == p.dia and actor['wallet'] == wallet
    npc.step(p, remaining * 2)
    assert actor['hab']['punteria'] == 320 and actor['wallet'] == wallet
    assert not npc.start_action(p, actor, 'course', academy, 'punteria')
    p.dia += 1
    assert npc.start_action(p, actor, 'course', academy, 'punteria')

def test_npc_respected_gang_can_study_but_trouble_and_market_work_take_priority(app):
    p, person, actor, _, _, _ = _resident(app, 'banda')
    person.hostil, person.estado = (True, 'ataca')
    p.rep_banda = lambda name: 50
    npc.step(p, 0.05)
    assert actor.get('activity')
    p.rep_banda = lambda name: 0
    npc.step(p, 0.05)
    assert not actor.get('activity') and person.hostil
    p, person, actor, academy, _, _ = _resident(app)
    actor['market_action'] = {'remaining': 3.5}
    wallet = actor['wallet']
    assert not npc.start_action(p, actor, 'course', academy, 'punteria')
    npc.step(p, 10)
    assert not actor.get('activity') and actor['wallet'] == wallet

def test_npc_paid_activity_follows_explicit_game_hours_but_not_disabled_hours(app):
    p, _, actor, academy, _, _ = _resident(app)
    assert npc.start_action(p, actor, 'course', academy, 'punteria')
    wallet = actor['wallet']
    npc.step(p, 0.05)
    p.pasar_horas(4)
    npc.step(p, 0.05)
    assert actor['hab']['punteria'] == 320 and (not actor.get('activity'))
    assert actor['wallet'] == wallet
    p, _, actor, academy, _, _ = _resident(app)
    assert npc.start_action(p, actor, 'course', academy, 'punteria')
    remaining = actor['activity']['remaining']
    p.cfg['cheat_vida_npc'] = False
    npc.option_changed(p)
    p.pasar_horas(4)
    p.cfg['cheat_vida_npc'] = True
    npc.option_changed(p)
    npc.step(p, 0.05)
    assert abs(actor['activity']['remaining'] - (remaining - 0.025)) < 1e-09

def test_npc_normal_frames_count_clock_and_dt_only_once(app):
    p, _, actor, academy, _, _ = _resident(app)
    assert npc.start_action(p, actor, 'course', academy, 'punteria')
    p.cfg['cheat_tiempo'] = True
    p.cfg['cheat_velocidad_mundo'] = 1.0
    for _ in range(10):
        p.actualizar(0.04)
    assert abs(actor['activity']['remaining'] - 239.8) < 1e-07

def test_npc_wanted_record_blocks_own_qualification_even_with_player_cheat(app):
    p, _, actor, academy, _, _ = _resident(app)
    p.datos['titulos'] = [{'id': 'basic', 'nombre': 'Basic', 'precio': 100, 'horas': 2, 'sesiones': 1}]
    p.cfg['cheat_admision'] = True
    actor['wanted'] = 1
    wallet = actor['wallet']
    assert not npc.start_action(p, actor, 'title', academy, 'basic')
    assert actor['wallet'] == wallet and actor['titulos'] == {}
    actor['wanted'] = 0
    assert npc.start_action(p, actor, 'title', academy, 'basic')
    actor['wanted'] = 1
    npc.step(p, 240)
    assert not actor['titulos'] and actor['activity']['remaining'] == 0
    assert actor['wallet'] == wallet - 100
    actor['wanted'] = 0
    npc.step(p, 0.05)
    assert actor['titulos']['basic']['ok'] and actor['wallet'] == wallet - 100

def test_npc_paused_paid_study_does_not_block_independent_vehicle_purchase(app):
    from juego import vehicle_market as market
    p, _, actor, academy, _, _ = _resident(app)
    p.cfg['cheat_mercado_vehiculos'] = True
    actor['wallet'] = 100000
    assert npc.start_action(p, actor, 'course', academy, 'punteria')
    remaining = actor['activity']['remaining']
    p.cfg['cheat_vida_npc'] = False
    npc.option_changed(p)
    assert not actor.get('activity') and actor['busy_until'] == 0
    yard = next((l for l in p.lugares.values() if l.tipo == 'desguace' and l.mapa == p.mundo.id))
    vehicle = car(p)
    vehicle.propio, vehicle.robado = (True, False)
    p.hacer_mio(vehicle, callar=True)
    assert market.sell_vehicle(p, yard, vehicle)[0]
    stock = market.market_state(p)['cars'][0]
    assert market.buy_vehicle(p, stock['uid'], yard, 'npc:' + actor['id'])[0]
    assert stock['uid'] in actor['vehicles']
    assert actor['activity_paused']['remaining'] == remaining
    wallet = actor['wallet']
    p.cfg['cheat_vida_npc'] = True
    npc.option_changed(p)
    assert actor['activity']['remaining'] == remaining and actor['wallet'] == wallet

def test_new_respected_hostile_flagged_gang_can_join_actor_pool(app):
    p = fresh(app)
    p.cfg['cheat_vida_npc'] = True
    p.cfg['horarios'] = 'apagado'
    p.rep_banda = lambda name: 50
    person = Persona('banda', p.j.x + 3, p.j.y, 'Respected resident')
    person.hostil, person.estado = (True, 'ataca')
    p.personas = [person]
    npc.step(p, 0.05)
    assert getattr(person, '_market_actor', None) in market_state(p)['actors']
    assert market_state(p)['actors'][person._market_actor].get('activity')


# Regression group: nov27_clear_save_tests.py
from contextlib import contextmanager
from pathlib import Path
import subprocess
import tempfile
from juego import menus_juego, rutas, saved_games
from juego.i18n import tr

@contextmanager
def fake_save_folder(app):
    old_data, old_folder, old_previous = (rutas.DATA, menus_juego.CARPETA, menus_juego.ANTERIORES)
    old_game, old_stack = (app.partida, app.pila)
    with tempfile.TemporaryDirectory(prefix='PuertoBravo-clear-saves-test-') as temporary:
        base = Path(temporary)
        rutas.DATA = str(base / 'data')
        menus_juego.CARPETA, menus_juego.ANTERIORES = ('partidas', 'anteriores')
        app.partida, app.pila = (None, [])
        folder = Path(rutas.DATA) / 'partidas'
        folder.mkdir(parents=True)
        try:
            yield (base, folder)
        finally:
            rutas.DATA = old_data
            menus_juego.CARPETA, menus_juego.ANTERIORES = (old_folder, old_previous)
            app.partida, app.pila = (old_game, old_stack)

def fake_save_file(folder, name):
    p = folder / name
    p.parent.mkdir(parents=True, exist_ok=True)
    payload = {'jugador': {}, 'fecha': '01/01/2026', 'resumen': 'Temporary test save'}
    if p.name.startswith('partida_') and p.suffix in ('.json', '.pbs'):
        from juego import cifrado
        cifrado.escribir_json(str(p), payload, cifrado=True)
    else:
        p.write_text(json.dumps(payload), encoding='utf-8')
    return p

def fake_directory_link(link, target):
    try:
        os.symlink(target, link, target_is_directory=True)
    except OSError:
        if os.name != 'nt':
            raise
        quote = lambda p: str(p).replace("'", "''")
        command = "New-Item -ItemType Junction -Path '" + quote(link) + "' -Target '" + quote(target) + "' | Out-Null"
        subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', command], check=True, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)

def remove_fake_directory_link(link):
    if link.is_symlink():
        link.unlink()
    elif getattr(link, 'is_junction', lambda: False)():
        link.rmdir()

def test_clear_saved_games_default_no_never_deletes_files(app):
    with fake_save_folder(app) as (_, folder):
        p = fake_save_file(folder, 'partida_1.json')
        menus_juego.principal(app)
        main = app.pila[-1]
        label = saved_games.menu_option(app).texto
        clear_index = next((i for i, o in enumerate(main.opciones) if o.texto == label))
        load_index = next((i for i, o in enumerate(main.opciones) if o.texto == tr('Cargar partida')))
        assert clear_index == load_index + 1
        assert main.opciones[clear_index].ayuda
        main.opciones[clear_index].accion()
        confirmation = app.pila[-1]
        assert confirmation.i == 0 and p.exists()
        confirmation.opciones[0].accion()
        assert app.pila[-1] is main and p.exists()
        saved_games.confirm(app)
        app.pila[-1]._volver()
        assert p.exists()

def test_clear_saved_games_confirmed_removes_only_known_slots_and_backups(app):
    with fake_save_folder(app) as (base, folder):
        known = [fake_save_file(folder, n) for n in ('partida_1.json', 'partida_1.pbs', 'partida_auto.json', 'partida_rapido.pbs', 'anteriores/partida_1.json', 'anteriores/partida_2.pbs', 'anteriores/partida_auto.json')]
        unrelated = [fake_save_file(folder, n) for n in ('notes.json', 'partida_999.json', 'partida_1.pbd')]
        settings = fake_save_file(Path(rutas.DATA) / 'config', 'opciones.json')
        assets = fake_save_file(Path(rutas.DATA) / 'datos', 'mapa.pbd')
        server = fake_save_file(Path(rutas.DATA) / 'server', 'personajes.json')
        other_build = fake_save_file(base / 'other-build', 'partida_1.json')
        before = saved_games.inventory()
        assert before['current'] == 4 and before['slots'] == 3 and (before['backups'] == 3)
        menus_juego.principal(app)
        main = app.pila[-1]
        assert any((o.texto == tr('Continuar') for o in main.opciones))
        saved_games.confirm(app)
        app.pila[-1].opciones[1].accion()
        assert all((not p.exists() for p in known))
        assert all((p.exists() for p in unrelated + [settings, assets, server, other_build]))
        assert app.pila[-1] is main
        assert not any((o.texto == tr('Continuar') for o in main.opciones))
        assert not saved_games.inventory()['files']

def test_clear_saved_games_partial_failure_reports_and_keeps_failed_file(app):
    with fake_save_folder(app) as (_, folder):
        a = fake_save_file(folder, 'partida_1.json')
        b = fake_save_file(folder, 'partida_2.json')
        original, say = (Path.unlink, app.decir)
        spoken = []

        def blocked(path, *args, **kwargs):
            if path == b:
                raise PermissionError('Test-only locked save')
            return original(path, *args, **kwargs)
        try:
            Path.unlink = blocked
            app.decir = lambda message, *args, **kwargs: spoken.append(message)
            menus_juego.principal(app)
            saved_games.confirm(app)
            app.pila[-1].opciones[1].accion()
        finally:
            Path.unlink, app.decir = (original, say)
        assert not a.exists() and b.exists()
        assert any(('partida_2.json: PermissionError' in message for message in spoken))
        assert any((o.texto == tr('Continuar') for o in app.pila[-1].opciones))

def test_clear_saved_games_rejects_directory_traversal(app):
    with fake_save_folder(app) as (base, _):
        outside = fake_save_file(base / 'outside', 'partida_1.json')
        menus_juego.CARPETA = '../outside'
        report = saved_games.delete_known_saves()
        assert report['deleted'] == 0 and report['failed'] and outside.exists()
        menus_juego.CARPETA, menus_juego.ANTERIORES = ('partidas', '../outside')
        report = saved_games.delete_known_saves()
        assert report['deleted'] == 0 and report['failed'] and outside.exists()

def test_clear_saved_games_rejects_redirected_backup_directory(app):
    with fake_save_folder(app) as (base, folder):
        outside = fake_save_file(base / 'outside', 'partida_1.json')
        current = fake_save_file(folder, 'partida_1.json')
        link = folder / 'anteriores'
        fake_directory_link(link, outside.parent)
        try:
            report = saved_games.delete_known_saves()
            assert report['deleted'] == 1 and report['rejected']
            assert not current.exists() and outside.exists()
        finally:
            remove_fake_directory_link(link)

def test_clear_saved_games_rejects_redirected_save_root(app):
    with fake_save_folder(app) as (base, folder):
        outside = fake_save_file(base / 'outside', 'partida_1.json')
        folder.rmdir()
        fake_directory_link(folder, outside.parent)
        try:
            report = saved_games.delete_known_saves()
            assert report['deleted'] == 0 and report['failed'] and outside.exists()
        finally:
            remove_fake_directory_link(folder)

def test_clear_saved_games_active_session_must_return_to_main_menu(app):
    with fake_save_folder(app) as (_, folder):
        p = fake_save_file(folder, 'partida_1.json')
        menus_juego.principal(app)
        main = app.pila[-1]
        app.partida = object()
        saved_games.menu_option(app).accion()
        assert app.pila[-1] is main and p.exists()

def test_clear_saved_games_inventory_does_not_create_save_directories(app):
    with fake_save_folder(app) as (_, folder):
        folder.rmdir()
        assert not folder.exists()
        inventory = saved_games.inventory()
        assert not inventory['files'] and (not folder.exists())

# Regression group: nov27_source_update_tests.py
import hashlib
import io
import stat
from types import SimpleNamespace
import zipfile
from juego import actualizador, menus_actualizar, source_updates as SU
SOURCE_SHA = 'a' * 40

class SourceResponse(io.BytesIO):

    def __init__(self, data, url):
        super().__init__(data)
        self.url = url
        self.headers = {'Content-Length': str(len(data))}

    def geturl(self):
        return self.url

def source_archive(extra=(), version='1.7.7'):
    content = io.BytesIO()
    root = 'PuertoBravo-' + SOURCE_SHA + '/'
    with zipfile.ZipFile(content, 'w', zipfile.ZIP_DEFLATED) as bundle:
        bundle.writestr(root, b'')
        bundle.writestr(root + 'LICENSE', 'Original MIT attribution')
        bundle.writestr(root + 'juego/__init__.py', 'VERSION = "' + version + '"\nraise RuntimeError("Downloaded source must never execute")\n')
        bundle.writestr(root + 'README.md', 'Downloaded source')
        for name, value in extra:
            bundle.writestr(name, value)
    return content.getvalue()

class SourceNetwork:

    def __init__(self, archive=None):
        self.archive = archive if archive is not None else source_archive()
        self.calls = []

    def __call__(self, url):
        self.calls.append(url)
        if 'codeload.github.com' in url:
            data = self.archive
        elif '/commits/' in url:
            data = json.dumps({'sha': SOURCE_SHA}).encode()
        else:
            data = json.dumps({'default_branch': 'main'}).encode()
        return SourceResponse(data, url)

@contextmanager
def fake_source_install(app):
    old_root, old_stack, old_game = (SU.installation_root, app.pila, app.partida)
    old_open = getattr(app, 'act_abrir', None)
    had_open = hasattr(app, 'act_abrir')
    with tempfile.TemporaryDirectory(prefix='PuertoBravo-source-update-test-') as directory:
        root = Path(directory)
        SU.installation_root = lambda: root
        app.pila, app.partida = ([], None)
        try:
            yield root
        finally:
            SU.installation_root, app.pila, app.partida = (old_root, old_stack, old_game)
            if had_open:
                app.act_abrir = old_open
            elif hasattr(app, 'act_abrir'):
                del app.act_abrir

def source_old_tree(root, kind='official'):
    target = root.joinpath(*SU.SOURCES[kind]['path'])
    target.mkdir(parents=True)
    (target / 'local-edits.py').write_text('Preserve these previous edits', encoding='utf-8')
    return target

def test_source_update_official_pins_default_branch_and_preserves_previous_folder(app):
    with fake_source_install(app) as root:
        target = source_old_tree(root)
        collaborative = source_old_tree(root, 'collaborative')
        settings = root / 'data/config/options.json'
        settings.parent.mkdir()
        settings.write_text('Keep settings', encoding='utf-8')
        net = SourceNetwork()
        result = SU.update_source('official', opener=net)
        assert net.calls[0] == 'https://api.github.com/repos/hxebolax/PuertoBravo'
        assert net.calls[1].endswith('/commits/main')
        assert net.calls[2] == 'https://codeload.github.com/hxebolax/PuertoBravo/zip/' + SOURCE_SHA
        assert result['commit'] == SOURCE_SHA and result['source_version'] == '1.7.7'
        assert result['sha256'] == hashlib.sha256(net.archive).hexdigest()
        assert (Path(result['backup']) / 'local-edits.py').exists()
        assert not (target / 'local-edits.py').exists()
        assert (target / SU.RECEIPT).exists() and (target / 'LICENSE').read_text() == 'Original MIT attribution'
        assert settings.read_text() == 'Keep settings' and (collaborative / 'local-edits.py').exists()

def test_source_update_collaborative_uses_fixed_branch_and_separate_destination(app):
    with fake_source_install(app) as root:
        original = source_old_tree(root)
        net = SourceNetwork()
        result = SU.update_source('collaborative', opener=net)
        assert net.calls[0] == 'https://api.github.com/repos/bashue1984/PuertoBravo/commits/optional-local-cheats'
        assert result['destination'] == str(root / 'cheats_runtime/data/source')
        assert result['backup'] is None and (original / 'local-edits.py').exists()
        assert result['ref'] == 'optional-local-cheats'

def test_source_update_cancel_before_download_keeps_existing_source(app):
    with fake_source_install(app) as root:
        target = source_old_tree(root)
        net = SourceNetwork()
        try:
            SU.update_source('official', opener=net, cancelled=lambda: True)
            raise AssertionError('Expected cancellation')
        except actualizador.Cancelado:
            pass
        assert not net.calls and (target / 'local-edits.py').exists()
        assert not list(target.parent.glob('.source-update-*'))

def test_source_update_cancel_during_extraction_keeps_existing_source(app):
    with fake_source_install(app) as root:
        target = source_old_tree(root)
        stop = [False]

        def progress(phase, done, total):
            if phase == 'extract':
                stop[0] = True
        try:
            SU.update_source('official', opener=SourceNetwork(), cancelled=lambda: stop[0], progress=progress)
            raise AssertionError('Expected cancellation')
        except actualizador.Cancelado:
            pass
        assert (target / 'local-edits.py').exists() and (not (target / SU.RECEIPT).exists())

def test_source_update_cancel_after_backup_or_install_rolls_back(app):
    for moment in ('backup', 'install'):
        with fake_source_install(app) as root:
            target = source_old_tree(root)
            stop = [False]
            replace = SU.os.replace

            def changing(source, destination):
                result = replace(source, destination)
                if moment == 'backup' and Path(source) == target or (moment == 'install' and Path(source).name == 'tree'):
                    stop[0] = True
                return result
            try:
                SU.os.replace = changing
                try:
                    SU.update_source('official', opener=SourceNetwork(), cancelled=lambda: stop[0])
                    raise AssertionError('Expected cancellation')
                except actualizador.Cancelado:
                    pass
            finally:
                SU.os.replace = replace
            assert (target / 'local-edits.py').exists() and (not (target / SU.RECEIPT).exists())

def test_source_update_install_failure_restores_previous_source(app):
    with fake_source_install(app) as root:
        target = source_old_tree(root)
        replace = SU.os.replace

        def blocked(source, destination):
            if Path(source).name == 'tree':
                raise PermissionError('Test-only locked destination')
            return replace(source, destination)
        try:
            SU.os.replace = blocked
            try:
                SU.update_source('official', opener=SourceNetwork())
                raise AssertionError('Expected failure')
            except SU.SourceUpdateError:
                pass
        finally:
            SU.os.replace = replace
        assert (target / 'local-edits.py').exists() and (not (target / SU.RECEIPT).exists())

def test_source_update_rejects_unsafe_zip_paths_links_and_duplicates(app):
    prefix = 'PuertoBravo-' + SOURCE_SHA + '/'
    symlink = zipfile.ZipInfo(prefix + 'unsafe-link')
    symlink.create_system = 3
    symlink.external_attr = (stat.S_IFLNK | 511) << 16
    bad = [(prefix + '../outside.py', 'bad'), ('/absolute.py', 'bad'), (prefix + 'juego\\outside.py', 'bad'), (prefix + 'C:/outside.py', 'bad'), (prefix + 'con.txt', 'bad'), (prefix + 'file. ', 'bad'), (symlink, '../../outside'), (prefix + 'license', 'Case collision')]
    for entry in bad:
        with fake_source_install(app) as root:
            target = source_old_tree(root)
            try:
                archive = source_archive([entry])
                if isinstance(entry[0], str) and '\\' in entry[0]:
                    archive = archive.replace(entry[0].replace('\\', '/').encode(), entry[0].encode())
                SU.update_source('official', opener=SourceNetwork(archive))
                raise AssertionError('Expected unsafe archive rejection: ' + repr(entry[0]))
            except SU.SourceUpdateError:
                pass
            assert (target / 'local-edits.py').exists() and (not (root / 'outside.py').exists())

def test_source_update_enforces_download_expansion_and_member_limits(app):
    for name in ('MAX_ARCHIVE', 'MAX_EXPANDED', 'MAX_MEMBERS'):
        with fake_source_install(app) as root:
            target = source_old_tree(root)
            limit = getattr(SU, name)
            try:
                setattr(SU, name, 1)
                try:
                    SU.update_source('official', opener=SourceNetwork())
                    raise AssertionError('Expected size rejection')
                except SU.SourceUpdateError:
                    pass
            finally:
                setattr(SU, name, limit)
            assert (target / 'local-edits.py').exists()

def test_source_update_target_lock_rejects_concurrent_update(app):
    with fake_source_install(app) as root:
        target = source_old_tree(root)
        nested = []
        net = SourceNetwork()

        def opener(url):
            if not nested:
                nested.append('attempted')
                try:
                    SU.update_source('official', opener=SourceNetwork())
                    raise AssertionError('Expected busy target')
                except SU.SourceUpdateError:
                    nested.append('blocked')
            return net(url)
        result = SU.update_source('official', opener=opener)
        assert nested == ['attempted', 'blocked'] and Path(result['destination']) == target
        assert (target / SU.RECEIPT).exists()

def test_source_update_cleanup_failure_after_commit_returns_success_warning(app):
    with fake_source_install(app) as root:
        target = source_old_tree(root)
        cleanup = SU._cleanup
        try:
            SU._cleanup = lambda *args: (_ for _ in ()).throw(PermissionError('Test-only cleanup lock'))
            result = SU.update_source('official', opener=SourceNetwork())
        finally:
            SU._cleanup = cleanup
        assert result['cleanup_warning'] and (target / SU.RECEIPT).exists()
        assert (Path(result['backup']) / 'local-edits.py').exists()

def test_source_update_cleanup_error_does_not_mask_cancellation(app):
    with fake_source_install(app) as root:
        target = source_old_tree(root)
        cleanup = SU._cleanup
        try:
            SU._cleanup = lambda *args: (_ for _ in ()).throw(PermissionError('Test-only cleanup lock'))
            try:
                SU.update_source('official', opener=SourceNetwork(), cancelled=lambda: True)
                raise AssertionError('Expected cancellation')
            except actualizador.Cancelado:
                pass
        finally:
            SU._cleanup = cleanup
        assert (target / 'local-edits.py').exists()

def test_source_update_ui_ignores_late_escape_during_committed_cleanup(app):
    import pygame
    with fake_source_install(app) as root:
        source_old_tree(root)
        app.act_abrir = SourceNetwork()
        SU.menu_options(app)[0].accion()
        task = app.pila[-1]
        cleanup = SU._cleanup
        late = []

        def finishing(work, parent):
            assert task.commit_started
            task.tecla(SimpleNamespace(key=pygame.K_ESCAPE))
            late.append(task.cancelada)
            cleanup(work, parent)
        try:
            SU._cleanup = finishing
            task.actualizar(0)
        finally:
            SU._cleanup = cleanup
        assert late == [False] and task.hecho and (task.error is None)
        assert (root / 'data/source' / SU.RECEIPT).exists()

def test_source_update_actions_appear_in_existing_updates_menu(app):
    with fake_source_install(app):
        menus_actualizar.opciones(app)
        options = app.pila[-1].opciones
        for row in SU.menu_options(app):
            assert any((o.texto == row.texto and o.ayuda for o in options))

def test_source_update_destinations_match_normal_and_cheat_build_roots(app):
    with tempfile.TemporaryDirectory(prefix='PuertoBravo-source-root-test-') as directory:
        root = Path(directory)
        base = SU.rutas.base
        try:
            SU.rutas.base = lambda: str(root)
            assert SU.installation_root() == root
            assert SU._paths('official')[1] == root / 'data/source'
            assert SU._paths('collaborative')[1] == root / 'cheats_runtime/data/source'
            SU.rutas.base = lambda: str(root / 'cheats_runtime')
            assert SU.installation_root() == root
            assert SU._paths('official')[1] == root / 'data/source'
            assert SU._paths('collaborative')[1] == root / 'cheats_runtime/data/source'
        finally:
            SU.rutas.base = base

def test_source_update_rejects_redirected_destination_before_network(app):
    import os
    import subprocess
    with fake_source_install(app) as root, tempfile.TemporaryDirectory(prefix='PuertoBravo-other-source-test-') as other:
        target = root / 'data/source'
        target.parent.mkdir()
        outside = Path(other)
        (outside / 'keep.py').write_text('Keep other source', encoding='utf-8')
        try:
            os.symlink(outside, target, target_is_directory=True)
        except OSError:
            if os.name != 'nt':
                raise
            quote = lambda p: str(p).replace("'", "''")
            command = "New-Item -ItemType Junction -Path '" + quote(target) + "' -Target '" + quote(outside) + "' | Out-Null"
            subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', command], check=True, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        net = SourceNetwork()
        try:
            try:
                SU.update_source('official', opener=net)
                raise AssertionError('Expected redirected target rejection')
            except SU.SourceUpdateError:
                pass
            assert not net.calls and (outside / 'keep.py').read_text() == 'Keep other source'
        finally:
            if target.is_symlink():
                target.unlink()
            elif getattr(target, 'is_junction', lambda: False)():
                target.rmdir()


# Additional integration checks: nov27_police_fight_tests.py
"""Police-arrest refusal checks; isolated game fixture, no save writes."""
import copy
from juego.cheats import text
from juego.entidades import Persona
from juego.i18n import tr


def arrest_prompt(app, robbery=False):
    p = fresh(app)
    p.cfg["sin_policia"] = False
    p.cfg["multas"] = True
    p.cfg["cheat_robar_categorias"] = robbery
    p.j.estrellas, p.j.puntos_busqueda = 1, 1.0
    p.t_policia = 999
    officer = Persona("policia", p.j.x + 1, p.j.y)
    officer.hostil, officer.estado = True, "ataca"
    officer.arma = next(a["id"] for a in p.datos["armas"] if a["tipo"] == "fuego")
    officer.t_arresto = 2
    p.personas.append(officer)
    p.detener()
    menu = app.pila[-1]
    assert menu is not p
    return p, officer, menu


def test_police_fight_back_is_below_cuff_choice_and_keeps_default(app):
    p, officer, menu = arrest_prompt(app)
    cuff = next(i for i, o in enumerate(menu.opciones) if o.texto == tr("Dejar que te detengan"))
    fight = next(i for i, o in enumerate(menu.opciones) if o.texto == text("Luchar", "Fight back"))
    assert fight == cuff + 1 and menu.opciones[fight].ayuda
    assert menu.i == 0 and menu.opciones[0].texto.startswith(tr("Pagar la multa en el acto:"))
    assert not menu.escapable and not p.transicion


def test_police_fight_back_returns_control_and_keeps_wanted_pursuit(app):
    p, officer, menu = arrest_prompt(app)
    money = p.j.dinero
    weapons = copy.deepcopy(p.j.armas)
    arrests = p.j.stats["detenciones"]
    next(o for o in menu.opciones if o.texto == text("Luchar", "Fight back")).accion()
    assert app.pila[-1] is p and not p.transicion and p.rendido is None
    assert p.j.estrellas >= 2 and p.j.puntos_busqueda >= 4
    assert p.objetivo is officer and officer.hostil and officer.estado == "ataca"
    assert officer.t_arresto == 0
    assert p.j.dinero == money and p.j.armas == weapons and p.j.stats["detenciones"] == arrests
    assert not getattr(officer, "ataco_primero", False) and not getattr(officer, "provocado", False)


def test_police_fight_back_records_first_attack_only_when_officer_attacks(app):
    p, officer, menu = arrest_prompt(app)
    next(o for o in menu.opciones if o.texto == text("Luchar", "Fight back")).accion()
    assert not p.fue_agresor(officer)
    officer.t_disparo = 0
    p.cfg["invulnerable"] = True
    p.actualizar_personas(0.1)
    assert getattr(officer, "ataco_primero", False)
    assert not getattr(officer, "provocado", False)
    assert app.pila[-1] is p


def test_police_cuff_choice_still_takes_the_existing_arrest_path(app):
    p, officer, menu = arrest_prompt(app)
    calls = []
    p.detener = lambda **kwargs: calls.append(kwargs)
    next(o for o in menu.opciones if o.texto == tr("Dejar que te detengan")).accion()
    assert calls == [{"sin_trato": True}] and app.pila[-1] is p


def test_police_fight_back_remains_available_with_stolen_inventory(app):
    p = fresh(app)
    p.cfg["sin_policia"] = False
    p.j.estrellas, p.j.puntos_busqueda = 1, 1
    p.j.mochila.append({"id": "movil", "robado": True})
    p._trato_policia()
    menu = app.pila[-1]
    cuff = next(i for i, o in enumerate(menu.opciones) if o.texto == tr("Dejar que te detengan"))
    assert menu.opciones[cuff + 1].texto == text("Luchar", "Fight back")
    assert menu.i == 0 and menu.opciones[0].texto != menu.opciones[cuff + 1].texto


def officer_robbery_wallet(p, officer, money=47, valuables=True):
    from juego.vehicle_market import market_state
    actor = {"id": "arresting_officer", "name": officer.nombre, "wallet": money, "vehicles": [],
             "map": p.mundo.id, "x": officer.x, "y": officer.y,
             "robbery_cash": money, "robbery_inventory": [{"id": "reloj"}] if valuables else []}
    market_state(p)["actors"][actor["id"]] = actor
    officer._market_actor = actor["id"]
    return actor


def test_police_robbery_row_is_opt_in_between_cuffs_and_fight(app):
    p, officer, menu = arrest_prompt(app)
    label = text("Robar a los agentes", "Rob the officers")
    assert all(o.texto != label for o in menu.opciones)
    app.cerrar(menu)
    p.cfg["cheat_robar_categorias"] = True
    p._trato_policia()
    menu = app.pila[-1]
    cuff = next(i for i, o in enumerate(menu.opciones) if o.texto == tr("Dejar que te detengan"))
    assert menu.opciones[cuff + 1].texto == label
    assert menu.opciones[cuff + 2].texto == text("Luchar", "Fight back")
    assert menu.i == 0 and menu.opciones[cuff + 1].ayuda
    assert not getattr(officer, "_robbery_taken", False)


def test_police_robbery_row_excludes_connected_friend_sessions(app):
    p, officer, menu = arrest_prompt(app, robbery=True)
    app.cerrar(menu)
    p.online_activo = lambda: True
    p._trato_policia()
    assert all(o.texto != text("Robar a los agentes", "Rob the officers") for o in app.pila[-1].opciones)


def test_police_robbery_targets_the_live_arresting_officer_then_resumes_combat(app):
    from juego import robbery_categories
    p, officer, menu = arrest_prompt(app, robbery=True)
    other = Persona("policia", p.j.x + 0.5, p.j.y)
    other.t_arresto = 0
    p.personas.append(other)
    calls = []
    original = robbery_categories.rob_specific
    try:
        robbery_categories.rob_specific = lambda game, target: calls.append((game, target))
        next(o for o in menu.opciones if o.texto == text("Robar a los agentes", "Rob the officers")).accion()
    finally:
        robbery_categories.rob_specific = original
    assert calls == [(p, officer)]
    assert app.pila[-1] is p and p.j.estrellas >= 2 and not p.transicion


def test_police_officer_robbery_consumes_actual_loot_once_and_death_does_not_refill(app):
    from juego import combate
    p, officer, menu = arrest_prompt(app, robbery=True)
    gun = next(a["id"] for a in p.datos["armas"] if a["tipo"] == "fuego")
    p.dar_arma(gun)
    p.j.arma = gun
    actor = officer_robbery_wallet(p, officer)
    p.cfg["robo_categoria"] = "peatones"  # Explicit police action bypasses the E filter.
    before = p.j.dinero
    next(o for o in menu.opciones if o.texto == text("Robar a los agentes", "Rob the officers")).accion()
    assert p.j.dinero == before + 47
    assert actor["wallet"] == 0 and actor["robbery_taken"]
    assert any(o["id"] == "reloj" for o in p.j.mochila)
    after = (p.j.dinero, copy.deepcopy(p.j.armas), copy.deepcopy(p.j.mochila))
    p._trato_policia()
    next(o for o in app.pila[-1].opciones if o.texto == text("Robar a los agentes", "Rob the officers")).accion()
    assert (p.j.dinero, p.j.armas, p.j.mochila) == after
    p.cfg["cheat_robar_categorias"] = False
    random = combate.random.random
    try:
        combate.random.random = lambda: 0.0
        p.danar_persona(officer, 100000)
    finally:
        combate.random.random = random
    assert not any(o.tipo == "dinero" for o in p.objetos)


def test_police_robbery_empty_officer_does_not_grant_money_or_weapons(app):
    p, officer, menu = arrest_prompt(app, robbery=True)
    gun = next(a["id"] for a in p.datos["armas"] if a["tipo"] == "fuego")
    p.dar_arma(gun)
    p.j.arma = gun
    officer.arma = None
    officer_robbery_wallet(p, officer, money=0, valuables=False)
    before = (p.j.dinero, copy.deepcopy(p.j.armas), copy.deepcopy(p.j.mochila))
    next(o for o in menu.opciones if o.texto == text("Robar a los agentes", "Rob the officers")).accion()
    assert (p.j.dinero, p.j.armas, p.j.mochila) == before
    assert app.pila[-1] is p and p.j.estrellas >= 2


# Additional integration checks: nov27_death_cause_tests.py
"""Fatal-cause checks for persistent gang wars; never infer a nearby attacker."""
import json

from juego import combate, gang_persistence
from juego.entidades import Persona


def fatal_gang(p, distance=100):
    q = Persona("enemigo", p.j.x + distance, p.j.y)
    q.tag = "guerra"
    q.banda = "Los Calaveras"
    q.hostil, q.estado, q.activo = True, "ataca", True
    q.avisado = True
    p.personas.append(q)
    return q


def test_fatal_damage_uses_current_cause_not_previous_nonfatal_gang_hit(app):
    for final in ("hazard", "police"):
        p = fresh(app)
        gang = fatal_gang(p)
        police = Persona("policia", p.j.x + 100, p.j.y)
        calls = []
        p.morir = lambda atacante=None: calls.append(atacante)
        p.j.salud, p.j.blindaje = 100, 0
        p.danar_jugador(1, (gang.x, gang.y), atacante=gang)
        assert not calls
        source = police if final == "police" else None
        p.danar_jugador(100000, None, atacante=source)
        assert calls == [source]
        assert not gang_persistence.gang_member(p, calls[0])


def test_actual_npc_melee_firearm_and_vehicle_shots_pass_the_fatal_attacker(app):
    random = combate.random.random
    try:
        combate.random.random = lambda: 0.0
        for attack in ("melee", "firearm", "vehicle_shot"):
            p = fresh(app)
            gang = fatal_gang(p, 1)
            gang.arma = "punos" if attack == "melee" else next(a["id"] for a in p.datos["armas"] if a["tipo"] == "fuego")
            gang.t_disparo = 0
            calls = []
            p.morir = lambda atacante=None: calls.append(atacante)
            p.j.salud, p.j.blindaje = 1, 0
            if attack == "vehicle_shot":
                p.j.veh = car(p)
            p.actualizar_personas(0.1)
            assert calls == [gang], attack
            assert gang.ataco_primero
    finally:
        combate.random.random = random


def test_invulnerability_prevents_death_cause_and_vehicle_burning(app):
    p = fresh(app)
    gang = fatal_gang(p)
    p.cfg["invulnerable"] = True
    calls = []
    p.morir = lambda atacante=None: calls.append(atacante)
    before = p.j.salud
    p.danar_jugador(100000, (gang.x, gang.y), atacante=gang)
    assert p.j.salud == before and not calls
    v = car(p)
    p.j.veh = v
    p.danar_vehiculo(v, 100000, atacante=gang)
    p.explotar(v, atacante=gang)
    assert not calls and v.salud == v.salud_max and v.ardiendo < 0


def test_vehicle_fire_cause_is_only_the_actual_health_zero_crossing(app):
    for final in ("gang", "crash"):
        p = fresh(app)
        gang = fatal_gang(p)
        v = car(p)
        p.j.veh = v
        v.salud = 100
        p.danar_vehiculo(v, 1, atacante=gang)
        assert not getattr(v, "_burn_cause", None)
        p.danar_vehiculo(v, 100000, atacante=gang if final == "gang" else None)
        cause = v._burn_cause
        json.dumps(cause)  # Delayed causes are finite save-safe data, not NPC refs.
        assert gang_persistence.gang_member(p, cause) == (final == "gang")
        calls = []
        p.morir = lambda atacante=None: calls.append(atacante)
        p.j.salud, p.j.blindaje = 1, 0
        gang.muerto = True  # The actual cause survives its source disappearing.
        p.explotar(v)
        assert len(calls) == 1
        assert gang_persistence.gang_member(p, calls[0]) == (final == "gang")


def test_vehicle_explosion_chain_preserves_the_actual_gang_burn_cause(app):
    p = fresh(app)
    gang = fatal_gang(p)
    first, occupied = car(p), car(p)
    p.j.veh = occupied
    first.salud = occupied.salud = 1
    p.danar_vehiculo(first, 100000, atacante=gang)
    p.explotar(first)
    assert occupied.salud == 0 and gang_persistence.gang_member(p, occupied._burn_cause)
    calls = []
    p.morir = lambda atacante=None: calls.append(atacante)
    p.j.salud, p.j.blindaje = 1, 0
    p.explotar(occupied)
    assert len(calls) == 1 and gang_persistence.gang_member(p, calls[0])


def test_player_death_reports_actual_cause_before_stock_war_retreat(app):
    p = fresh(app)
    gang = fatal_gang(p)
    calls = []
    original = gang_persistence.player_died
    try:
        gang_persistence.player_died = lambda game, attacker=None: calls.append(("cause", attacker))
        p.guerra_retirada = lambda *args, **kwargs: calls.append(("retreat", None))
        p.morir(atacante=gang)
    finally:
        gang_persistence.player_died = original
    assert calls[:2] == [("cause", gang), ("retreat", None)]


def test_real_fatal_damage_loses_persistent_war_and_territory_only_for_gang_cause(app):
    for final in ("gang", "police", "hazard"):
        p = fresh(app)
        p.cfg[gang_persistence.WAR_OPTION] = True
        p.cfg[gang_persistence.TERRITORY_OPTION] = True
        gang = fatal_gang(p)
        barrio = p.mundo.barrio(*p.pos())
        bid = barrio["id"]
        p.j.territorios = [bid]
        p.guerra = {"tipo": "defensa", "barrio": bid, "nombre": barrio["nombre"], "banda": gang.banda,
                    "vivos": [gang], "veh": [], "rec": False, "t": 60.0, "oleada": 1,
                    "total": 1, "fuera": 0.0, "quedan": 1, "limpia": 0.0, "avisado": False}
        p.j.salud, p.j.blindaje = 100, 0
        p.danar_jugador(1, (gang.x, gang.y), atacante=gang)
        police = Persona("policia", p.j.x + 100, p.j.y)
        source = gang if final == "gang" else police if final == "police" else None
        p.danar_jugador(100000, None, atacante=source)
        assert p.j.stats["muertes"] == 1
        assert (p.guerra is None) == (final == "gang")
        assert (bid not in p.j.territorios) == (final == "gang")


# Additional integration checks: nov27_defence_regression_tests.py
# Uses the retaliation helpers and test_cheats.py's fresh/enemy/Persona helpers.


def test_active_armed_robber_allows_defence_before_the_first_stab(app):
    p = _retaliation_partida(app)
    q = _retaliation_attacker(p, distance=9, weapon="navaja")
    q.t_disparo = 999
    police = Persona("policia", p.j.x + 14, p.j.y + 3, "Witnessing officer")
    police.estado, police.hostil = "quieto", False
    p.personas.append(police)
    health = p.j.salud
    p.actualizar_personas(0.01)
    assert p.j.salud == health and p.es_agresor(q)
    assert not getattr(q, "ataco_primero", False)
    p.danar_persona(q, 5)
    assert not getattr(q, "provocado", False)
    p.danar_persona(q, 5000)
    assert q.muerto and p.j.puntos_busqueda == 0 and not police.hostil


def test_armed_threats_are_legal_before_an_earlier_ally_takes_its_turn(app):
    p = _retaliation_partida(app)
    ally = Persona("aliado", p.j.x + 1, p.j.y, "Player's companion")
    p.personas.insert(0, ally)
    q = _retaliation_attacker(p, distance=10, weapon="navaja")
    q.t_disparo = 999
    observed = []
    def companion_turn(person, dt):
        observed.append(p.es_agresor(q))
        p.danar_persona(q, 5000)
    p.actualizar_aliado = companion_turn
    p.actualizar_personas(0.01)
    assert observed == [True] and q.muerto
    assert not getattr(q, "ataco_primero", False) and p.j.puntos_busqueda == 0


def test_idle_hostility_does_not_grant_armed_robbery_defence(app):
    p = _retaliation_partida(app)
    q = _retaliation_attacker(p)
    q.estado, q.t_disparo = "quieto", 999
    p.marcar_amenazas_cercanas()
    assert not p.es_agresor(q) and not getattr(q, "ataco_primero", False)
    p.danar_persona(q, 5)
    assert q.provocado
    q.estado, q.t_disparo = "ataca", 0
    p.actualizar_personas(0.01)
    assert not p.fue_agresor(q)
    p.danar_persona(q, 5000)
    assert q.muerto and p.j.puntos_busqueda > 0


def test_distant_unarmed_hostility_does_not_grant_armed_robbery_defence(app):
    p = _retaliation_partida(app)
    q = _retaliation_attacker(p, distance=10, weapon="punos")
    q.t_disparo = 999
    p.marcar_amenazas_cercanas()
    assert not p.es_agresor(q) and not getattr(q, "ataco_primero", False)
    p.danar_persona(q, 5000)
    assert q.muerto and p.j.puntos_busqueda > 0


def test_legal_imminent_threat_respects_defence_option_and_safe_pass(app):
    p = _retaliation_partida(app)
    q = _retaliation_attacker(p, distance=10, weapon="navaja")
    q.t_disparo = 999
    p.cfg["defensa_propia"] = False
    p.marcar_amenazas_cercanas()
    assert not p.fue_agresor(q)
    p.cfg["defensa_propia"] = True
    q.tipo, q.banda, q.avisado, q.deja_pasar = "banda", "Los Calaveras", True, True
    p.marcar_amenazas_cercanas()
    assert not p.fue_agresor(q) and not getattr(q, "ataco_primero", False)


def test_surrendered_or_sporting_npc_has_no_imminent_threat_exemption(app):
    for attribute in ("rendido", "deportivo", "inofensivo"):
        p = _retaliation_partida(app)
        q = _retaliation_attacker(p, distance=10, weapon="navaja")
        q.t_disparo = 999
        setattr(q, attribute, True)
        p.marcar_amenazas_cercanas()
        assert not p.es_agresor(q) and not getattr(q, "ataco_primero", False)


def test_legal_preemptive_damage_does_not_rewrite_the_physical_first_attacker(app):
    p = _retaliation_partida(app)
    q = _retaliation_attacker(p)
    q.t_disparo = 999
    p.marcar_amenazas_cercanas()
    assert p.es_agresor(q) and not getattr(q, "ataco_primero", False)
    p.danar_persona(q, 5)
    assert q.recibio_ataque_jugador and not getattr(q, "provocado", False)
    q.t_disparo = 0
    p.actualizar_personas(0.01)
    assert p.es_agresor(q) and not getattr(q, "ataco_primero", False)
    p.danar_persona(q, 5000)
    assert q.muerto and p.j.puntos_busqueda == 0


def test_a_player_first_missed_shot_at_a_peaceful_target_remains_player_first(app):
    from juego import combate
    p = _retaliation_partida(app)
    q = _retaliation_attacker(p)
    q.estado, q.hostil, q.t_disparo = "quieto", False, 999
    p.dar_arma("pistola", 10)
    p.j.arma, p.objetivo = "pistola", q
    saved = combate.random.random
    combate.random.random = lambda: 1.0
    try:
        p.atacar()
    finally:
        combate.random.random = saved
    assert q.salud == 2000 and q.recibio_ataque_jugador and q.provocado
    q.estado, q.hostil, q.t_disparo = "ataca", True, 0
    p.actualizar_personas(0.01)
    assert not p.fue_agresor(q) and not getattr(q, "ataco_primero", False)
    p.danar_persona(q, 5000)
    assert q.muerto and p.j.puntos_busqueda > 0


def test_actual_unprovoked_slap_keeps_the_stock_legal_marker(app):
    p = _retaliation_partida(app)
    q = Persona("civil", p.j.x + 1, p.j.y, "Slapping pedestrian")
    q.estado = "quieto"
    p.personas.append(q)
    p.pegarte(q)
    assert q.agresor and q.ataco_primero and p.es_agresor(q)
    other = Persona("civil", p.j.x + 2, p.j.y, "Previously attacked pedestrian")
    other.estado, other.provocado = "quieto", True
    p.personas.append(other)
    p.pegarte(other)
    assert not p.fue_agresor(other) and not getattr(other, "agresor", False)


# Additional integration checks: nov27_gang_target_tests.py
"""Gang retreat intent and direct vehicle damage attribution checks."""

from juego import targeting
from juego.entidades import Persona


def _retreating_gang(p, tipo="banda", distance=12):
    q = Persona(tipo, p.j.x + distance, p.j.y, "Retreating gang member")
    q.hostil, q.estado = True, "huye"
    q.banda = "Retreat test gang"
    if tipo != "banda":
        q.tag = "guerra"
    p.personas.append(q)
    return q


def test_hostile_gang_retreaters_remain_selectable_without_territory(app):
    p = fresh(app)
    q = _retreating_gang(p)
    p.j.territorios = []
    p.j.barrios_banda = {}
    before = copy.deepcopy(q.__dict__)
    assert targeting.npc_threat(p, q)
    assert p._objetivos() == [q]
    assert targeting.cycle(p, quiet=True) is q and p.objetivo is q
    assert q.__dict__ == before


def test_hostile_war_retreaters_remain_selectable_after_war_ends(app):
    p = fresh(app)
    q = _retreating_gang(p, "enemigo")
    p.guerra = None
    assert targeting.npc_threat(p, q) and q in targeting.targets(p)


def test_explicit_gang_affiliation_keeps_nonwar_hostile_retreater_selectable(app):
    p = fresh(app)
    q = _retreating_gang(p, "enemigo")
    q.tag = None
    assert targeting.npc_threat(p, q) and targeting.targets(p) == [q]


def test_gang_true_surrender_or_disengagement_stops_enemy_targeting(app):
    p = fresh(app)
    q = _retreating_gang(p, "enemigo")
    q.rendido = True
    assert not targeting.npc_threat(p, q) and not targeting.targets(p)
    q.rendido, q.hostil = False, False
    assert not targeting.npc_threat(p, q)
    q.hostil, q.estado = True, "sigue"
    assert not targeting.npc_threat(p, q)


def test_gang_reconciliation_and_recorded_safe_pass_stop_retreat_pursuit(app):
    p = fresh(app)
    q = _retreating_gang(p)
    p.rep_banda = lambda name: 50
    assert not targeting.npc_threat(p, q)
    q.provocado = True
    assert targeting.npc_threat(p, q)
    q.provocado = False
    p.rep_banda = lambda name: 0
    q.deja_pasar = True
    assert not targeting.npc_threat(p, q)
    q.provocado = True
    assert targeting.npc_threat(p, q)
    war = _retreating_gang(p, "enemigo")
    war.deja_pasar = True
    assert not targeting.npc_threat(p, war)


def test_fearful_civilians_and_generic_fleeing_objectives_stay_harmless(app):
    p = fresh(app)
    for tipo in ("civil", "enemigo"):
        q = Persona(tipo, p.j.x + 4, p.j.y)
        q.hostil, q.estado = True, "huye"
        p.personas.append(q)
        assert not targeting.npc_threat(p, q)
    # A stale affiliation cannot turn a frightened civilian into an enemy.
    p.personas[0].banda = "Retreat test gang"
    p.personas[0].tag = "guerra"
    assert not targeting.npc_threat(p, p.personas[0])
    assert not targeting.targets(p)


def test_empty_vehicle_follows_hostile_retreat_and_stops_for_surrender(app):
    p = fresh(app)
    p.cfg["cheat_vehiculos_aliados"] = True
    q = _retreating_gang(p, distance=35)
    v = car(p)
    v.modelo = dict(v.modelo, vuela=True)
    old = (v.x, v.y)
    assert p.cheat_empty_vehicle(v, 0.1)
    assert v._cheat_enemy_key[0] == q.id
    assert q.dist(v.x, v.y) < q.dist(*old)
    q.rendido = True
    assert not p.cheat_empty_vehicle(v, 0.1)
    assert not v._cheat_autonomous and v.vel == 0


def test_enemy_transport_follows_actual_retreating_crew_intent(app):
    p = fresh(app)
    q = _retreating_gang(p, "enemigo")
    v = car(p)
    v.ia, v.hostil, v.ocupado = "enemigos", True, True
    v.pasajeros = [q]
    assert targeting.vehicle_threat(p, v)
    q.rendido = True
    assert not targeting.vehicle_threat(p, v)


def _collision_calls(p):
    calls = []
    p.danar_vehiculo = lambda obj, amount, **kw: calls.append(("vehicle", obj, kw.get("atacante")))
    p.danar_jugador = lambda amount, where, **kw: calls.append(("player", None, kw.get("atacante")))
    return calls


def test_stationary_player_collision_attributes_only_incoming_hostile_car(app):
    p = fresh(app)
    v, incoming = car(p), car(p)
    p.j.veh, p.t = v, 100
    incoming.x += 1
    incoming.ia, incoming.hostil, incoming.vel = "enemigos", True, 25
    v.vel = 0
    calls = _collision_calls(p)
    p._choques_jugador(v)
    assert ("vehicle", v, incoming) in calls
    assert ("player", None, incoming) in calls
    assert ("vehicle", incoming, None) in calls


def test_player_caused_vehicle_collision_does_not_blame_previous_gang_hit(app):
    p = fresh(app)
    v, other = car(p), car(p)
    p.j.veh, p.t = v, 100
    other.x += 1
    other.ia, other.hostil, other.vel = "enemigos", True, 0
    v.vel = 25
    calls = _collision_calls(p)
    p._choques_jugador(v)
    assert ("vehicle", v, None) in calls
    assert ("player", None, None) in calls
    assert all(attacker is None for _, _, attacker in calls)


def test_police_and_enemy_ai_ram_damage_names_the_actual_vehicle(app):
    for ai in ("policia", "enemigos"):
        p = fresh(app)
        owned, npc = car(p), car(p)
        p.j.veh, p.t, p.j.estrellas = owned, 100, 2
        owned.vel = 5
        npc.x += 3
        npc.ia, npc.hostil, npc.ocupado, npc.vel = ai, True, True, 12
        calls = _collision_calls(p)
        if ai == "policia":
            p._ia_patrulla(npc, 3, 0.01)
        else:
            p._ia_enemigos(npc, 3, 0.01)
        assert calls == [("vehicle", owned, npc)]


def test_npc_runover_names_the_vehicle_without_player_vehicle(app):
    p = fresh(app)
    v = car(p)
    p.t = 100
    v.ia, v.hostil, v.ocupado, v.vel = "enemigos", True, True, 12
    v.x += 1
    calls = _collision_calls(p)
    p._mover_via = lambda *args: None
    p.actualizar_vehiculos(0.01)
    assert calls == [("player", None, v)]


# Additional integration checks: nov27_robbery_tests.py
"""Finite robbery loot, exact category filters and accessible E controls."""
from juego import robbery_categories as robbery
from juego.config import Config


def _robbery_setup(app):
    p = fresh(app)
    p.cfg["cheat_robar_categorias"] = True
    p.dar_arma("pistola")
    p.j.arma = "pistola"
    return p


def _robbery_person(p, kind="civil", distance=2, cash=31):
    q = Persona(kind, p.j.x + distance, p.j.y, "Robbery test person")
    q._robbery_wallet = cash
    q._robbery_inventory = []
    p.personas.append(q)
    return q


def _robbery_key(p, shift=False):
    p.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e, mod=pygame.KMOD_SHIFT if shift else 0))


def test_robbery_all_covers_human_npc_types_without_animals(app):
    p = _robbery_setup(app)
    for kind in ("civil", "enemigo", "policia", "banda", "aliado", "comerciante"):
        q = _robbery_person(p, kind)
        assert robbery.can_rob(p, q, "todo")
    dog = _robbery_person(p, "perro")
    assert not robbery.can_rob(p, dog, "todo")
    before = copy.deepcopy(p.j.desguace)
    assert all(not hasattr(q, "atracado") for q in p.personas)
    assert p.j.desguace == before


def test_robbery_each_category_matches_only_its_people(app):
    p = _robbery_setup(app)
    civil, cop, band, ally, other = [_robbery_person(p, kind) for kind in ("civil", "policia", "banda", "aliado", "comerciante")]
    mission = _robbery_person(p, "enemigo")
    p.mision = {"personas": [mission]}
    for category, expected in (("peatones", civil), ("policias", cop), ("bandas", band),
                               ("aliados", ally), ("otros", other), ("mision", mission)):
        assert [q for q in p.personas if robbery.can_rob(p, q, category)] == [expected]


def test_robbery_enemy_category_uses_actual_attack_intent(app):
    p = _robbery_setup(app)
    hostile = _robbery_person(p, "enemigo")
    hostile.hostil, hostile.estado = True, "ataca"
    civil = _robbery_person(p, "civil")
    cop = _robbery_person(p, "policia")
    surrender = _robbery_person(p, "enemigo")
    surrender.hostil, surrender.rendido = True, True
    respected = _robbery_person(p, "banda")
    respected.hostil = True
    p.rep_banda = lambda name: 50
    assert [q for q in p.personas if robbery.can_rob(p, q, "enemigos")] == [hostile]
    assert all(not hasattr(q, "atracado") for q in (civil, cop, surrender, respected))


def test_robbery_E_category_never_falls_back_to_nearer_wrong_type(app):
    p = _robbery_setup(app)
    civil = _robbery_person(p, "civil", distance=1)
    hostile = _robbery_person(p, "enemigo", distance=3, cash=17)
    hostile.hostil, hostile.estado = True, "ataca"
    p.cfg["robo_categoria"] = "enemigos"
    p.objetivo = civil
    before = p.j.dinero
    _robbery_key(p)
    assert not getattr(civil, "atracado", False)
    assert hostile.atracado and p.j.dinero == before + 17
    p.personas.remove(hostile)
    assert not robbery.attempt(p) and not getattr(civil, "atracado", False)


def test_robbery_registered_actor_uses_same_exact_wallet_and_pockets_once(app):
    from juego.vehicle_market import market_state
    p = _robbery_setup(app)
    q = _robbery_person(p, "enemigo")
    q.hostil, q.estado, q.arma = True, "ataca", "navaja"
    q._market_actor = "robbery-resident"
    actor = {"id": q._market_actor, "wallet": 2 ** 60 + 47, "robbery_cash": 47,
             "robbery_inventory": [{"id": "reloj"}], "vehicles": [], "map": p.mundo.id}
    market_state(p)["actors"][q._market_actor] = actor
    before = p.j.dinero
    assert robbery.rob_specific(p, q)
    assert actor["wallet"] == 2 ** 60 and actor["robbery_cash"] == 0
    assert p.j.dinero == before + 47 and actor["robbery_taken"]
    assert actor["robbery_inventory"] == [] and q.arma is None
    assert p.j.mochila[-1] == {"id": "reloj", "robado": True}
    after = copy.deepcopy((p.j.dinero, p.j.armas, p.j.mochila, actor))
    assert not robbery.rob_specific(p, q)
    assert (p.j.dinero, p.j.armas, p.j.mochila, actor) == after


def test_robbery_unregistered_npc_never_creates_an_economy_actor(app):
    from juego.vehicle_market import register_actor
    p = _robbery_setup(app)
    q = _robbery_person(p, "banda")
    before = copy.deepcopy(p.j.desguace)
    assert robbery.rob_specific(p, q)
    assert p.j.desguace == before and not hasattr(q, "_market_actor")
    # Later daily-life registration is still the same robbed person, rather
    # than another chance to allocate physical pockets after their next load.
    actor = register_actor(p, person=q)
    assert actor and actor["robbery_taken"] and actor["robbery_cash"] == 0
    assert actor["robbery_inventory"] == []
    reattached = _robbery_person(p, "banda")
    reattached._market_actor = actor["id"]
    p.personas = [reattached]
    before = copy.deepcopy((p.j.dinero, actor))
    assert not robbery.rob_specific(p, reattached)
    assert (p.j.dinero, actor) == before


def test_robbery_live_current_map_person_overrides_old_economy_position(app):
    from juego.vehicle_market import market_state
    p = _robbery_setup(app)
    q = _robbery_person(p, "enemigo")
    q._market_actor = "travelling-resident"
    actor = {"id": q._market_actor, "wallet": 21, "robbery_cash": 21,
             "robbery_inventory": [], "map": "previous-map"}
    market_state(p)["actors"][q._market_actor] = actor
    # A persistent war can carry the actual person to a new map before the
    # peaceful-life scheduler next updates its saved economic coordinates.
    assert robbery.can_rob(p, q, "todo") and robbery.rob_specific(p, q)
    assert actor["wallet"] == 0


def test_robbery_full_bag_leaves_actual_item_on_ground_once(app):
    p = _robbery_setup(app)
    q = _robbery_person(p, "policia", cash=0)
    q._robbery_inventory = [{"id": "reloj"}]
    p.moc_libre = lambda: 0
    assert robbery.rob_specific(p, q)
    assert not p.j.mochila and q._robbery_inventory == []
    items = [o for o in p.objetos if o.tipo == "valor" and o.item == "reloj"]
    assert len(items) == 1 and items[0].robado
    assert not robbery.rob_specific(p, q)
    assert len(p.objetos) == 1


def test_robbery_weapon_transfer_is_finite_and_disarms_the_real_npc(app):
    p = _robbery_setup(app)
    q = _robbery_person(p, "enemigo", cash=0)
    q.arma, q._robbery_ammo = "escopeta", 7
    assert "escopeta" not in p.j.armas
    assert robbery.rob_specific(p, q)
    assert q.arma is None and q._robbery_ammo == 0
    assert sum(p.j.armas["escopeta"][k] for k in ("cargador", "reserva")) == 7
    before = copy.deepcopy(p.j.armas)
    assert not robbery.rob_specific(p, q) and p.j.armas == before


def test_robbery_stale_dead_foreign_distant_and_unarmed_attempts_do_nothing(app):
    p = _robbery_setup(app)
    for invalid in ("missing", "dead", "map", "distant"):
        q = _robbery_person(p)
        if invalid == "missing":
            p.personas.remove(q)
        elif invalid == "dead":
            q.muerto = True
        elif invalid == "map":
            q.mapa = "another-map"
        else:
            q.x += 10
        before = p.j.dinero
        assert not robbery.rob_specific(p, q)
        assert not getattr(q, "atracado", False) and p.j.dinero == before
    live = _robbery_person(p)
    p.j.arma = "punos"
    assert not robbery.rob_specific(p, live) and not getattr(live, "atracado", False)


def test_robbery_empty_pockets_attempt_still_has_normal_crime_consequences(app):
    p = _robbery_setup(app)
    q = _robbery_person(p, "policia", cash=0)
    crimes = []
    p.delito = lambda *args, **kw: crimes.append((args, kw))
    before = p.j.dinero
    assert robbery.rob_specific(p, q)
    assert q.provocado and q.atracado and p.j.dinero == before
    assert len(crimes) == 1 and crimes[0][0] == (2, "atraco")


def test_robbery_death_cannot_mint_cash_or_weapon_after_robbing_even_toggle_off(app):
    from juego import combate
    p = _robbery_setup(app)
    q = _robbery_person(p, "enemigo", cash=43)
    q.hostil, q.estado, q.arma = True, "ataca", "escopeta"
    assert robbery.rob_specific(p, q)
    p.cfg["cheat_robar_categorias"] = False
    p.cfg["soltar_armas"] = p.cfg["soltar_municion"] = True
    p.guerra_baja = lambda npc: None
    old = combate.random.random
    combate.random.random = lambda: 0.0
    try:
        p.danar_persona(q, q.salud + 1, letal=True)
    finally:
        combate.random.random = old
    assert q.muerto and q.arma is None
    assert not [o for o in p.objetos if o.tipo in ("dinero", "arma", "municion", "valor")]
    assert robbery.death_cash(p, q, 120) == 0


def test_robbery_registered_death_cash_debits_wallet_without_bank_windfall(app):
    from juego.vehicle_market import market_state
    p = _robbery_setup(app)
    q = _robbery_person(p, "enemigo")
    # Unregistered, unrobbed people retain the ordinary one-time death roll.
    assert robbery.death_cash(p, q, 120) == 120
    assert q._robbery_wallet == 31
    q._market_actor = "death-resident"
    actor = {"id": q._market_actor, "wallet": 100000, "robbery_cash": 23, "robbery_inventory": []}
    market_state(p)["actors"][q._market_actor] = actor
    assert robbery.death_cash(p, q, 120) == 23 and actor["wallet"] == 99977
    assert robbery.death_cash(p, q, 120) == 0 and actor["wallet"] == 99977


def test_robbery_corpse_cannot_generate_another_valuable_after_finite_item_taken(app):
    from juego import combate
    from juego.vehicle_market import market_state
    p = _robbery_setup(app)
    q = _robbery_person(p, "enemigo", cash=0)
    q._market_actor = "valuable-resident"
    actor = {"id": q._market_actor, "wallet": 0, "robbery_cash": 0,
             "robbery_inventory": [{"id": "reloj"}]}
    market_state(p)["actors"][q._market_actor] = actor
    assert robbery.rob_specific(p, q)
    assert p.j.mochila == [{"id": "reloj", "robado": True}]
    assert actor["robbery_inventory"] == []
    # Check the durable resident marker too, rather than depending only on the
    # current Persona's transient attribute after a save/load reattachment.
    q._robbery_taken = False
    p.cfg["cheat_robar_categorias"] = False
    p.guerra_baja = lambda npc: None
    old = combate.random.random
    combate.random.random = lambda: 0.0
    try:
        p.danar_persona(q, q.salud + 1, letal=True)
    finally:
        combate.random.random = old
    assert q.muerto and p.j.mochila == [{"id": "reloj", "robado": True}]
    assert not [o for o in p.objetos if o.tipo == "valor"]


def test_robbery_ShiftE_menu_bilingual_saves_filter_without_committing_crime(app):
    from juego import i18n
    p = _robbery_setup(app)
    q = _robbery_person(p, "policia")
    old_language = i18n._estado["idioma"]
    before = copy.deepcopy((p.j.dinero, q.__dict__, p.j.desguace))
    for language, title in (("es", "Categoría de atraco"), ("en", "Robbery category")):
        i18n._estado["idioma"] = language
        try:
            _robbery_key(p, shift=True)
            menu = p.app.pila[-1]
            assert menu.titulo == title and all(o.ayuda for o in menu.opciones)
            menu.opciones[robbery.CATEGORIES.index("policias")].accion()
            assert p.cfg["robo_categoria"] == "policias"
            assert (p.j.dinero, q.__dict__, p.j.desguace) == before
        finally:
            i18n._estado["idioma"] = old_language


def test_robbery_saved_filter_roundtrip_and_invalid_value_default(app):
    from juego import rutas
    import os
    path = os.path.join(rutas.DATA, "robbery-category-check.json")
    cfg = Config(path)
    cfg["cheat_robar_categorias"], cfg["robo_categoria"] = True, "bandas"
    cfg.guardar()
    p = fresh(app)
    p.cfg = Config(path)
    assert robbery.enabled(p) and robbery.category(p) == "bandas"
    p.cfg["robo_categoria"] = "missing"
    assert robbery.category(p) == "peatones"
    p.cfg.guardar()
    assert Config(path)["robo_categoria"] == "peatones"


def test_robbery_disabled_and_online_preserve_stock_E_and_do_not_create_loot(app):
    for blocked in ("off", "server", "friends"):
        p = _robbery_setup(app)
        q = _robbery_person(p, "enemigo")
        if blocked == "off":
            p.cfg["cheat_robar_categorias"] = False
        elif blocked == "server":
            p.en_servidor = True
        else:
            p.online_activo = lambda: True
        before = copy.deepcopy((q.__dict__, p.j.desguace, p.j.dinero))
        assert not robbery.can_rob(p, q, "todo")
        assert not robbery.attempt(p) and not robbery.rob_specific(p, q)
        assert robbery.menu(p) is None
        assert (q.__dict__, p.j.desguace, p.j.dinero) == before
        if blocked != "server":
            calls = []
            p.atracar_peaton = lambda: calls.append("stock")
            p.tecla_pie(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e, mod=0), False)
            assert calls == ["stock"]


def test_robbery_war_serialization_preserves_empty_pockets_and_one_time_marker(app):
    from juego import gang_persistence as gangs
    p = _robbery_setup(app)
    p.cfg["cheat_guerras_persistentes"] = True
    q = _robbery_person(p, "enemigo", cash=39)
    q.tag, q.banda, q.hostil, q.estado, q.arma = "guerra", "Pocket test gang", True, "ataca", "escopeta"
    b = p.mundo.barrios[0]
    p.guerra = {"tipo": "conquista", "barrio": b["id"], "nombre": b["nombre"], "banda": q.banda,
                "mapa": p.mundo.id, "oleada": 1, "total": 1, "vivos": [q], "veh": [], "t": 1,
                "fuera": 0, "quedan": 1, "limpia": False, "avisado": False, "rec": False, "base": 1, "bandas": [q.banda]}
    assert robbery.rob_specific(p, q)
    payload = gangs.dump(p)
    p.personas, p.guerra = [], None
    assert gangs.restore(p, payload)
    restored = p.guerra["vivos"][0]
    assert restored._robbery_taken and restored.atracado
    assert restored._robbery_wallet == 0 and restored._robbery_inventory == [] and restored.arma is None
    p.personas = [restored]
    restored.x, restored.y = p.j.x + 1, p.j.y
    before = copy.deepcopy((p.j.dinero, p.j.armas, p.j.mochila))
    assert not robbery.rob_specific(p, restored)
    assert robbery.death_cash(p, restored, 120) == 0
    assert (p.j.dinero, p.j.armas, p.j.mochila) == before


# Additional integration checks: nov27_finance_regression_tests.py
"""Financial sweeps preserve stock balances and never round up real money."""
import copy

from juego.business_finance import KEY


def test_business_finance_disabled_leaves_fractional_balances_untouched(app):
    p = fresh(app)
    p.j.dinero, p.j.banco = 17.75, 23.125
    p.j.cajas = {"bar_puerto": 2.5}
    before = (p.j.dinero, p.j.banco, copy.deepcopy(p.j.cajas), p.j.stats["dinero_ganado"])
    for _ in range(10):
        p.business_finance_step()
    assert (p.j.dinero, p.j.banco, p.j.cajas, p.j.stats["dinero_ganado"]) == before
    assert KEY not in p.j.honra
    state = p.business_finance_state(create=True)
    state["debts"]["bar_puerto"] = {"principal": 100, "remaining": 0}
    for _ in range(10):
        p.business_finance_step()
    assert (p.j.dinero, p.j.banco, p.j.cajas, p.j.stats["dinero_ganado"]) == before


def test_business_finance_debt_collection_preserves_fractional_remainders(app):
    p = fresh(app)
    p.j.dinero = p.j.banco = 0
    p.cfg["cheat_financiar"] = True
    l = p.lugares["bar_puerto"]
    assert p.business_finance_buy(l)
    debt = p.business_finance_balance(l)
    p.j.dinero, p.j.banco, p.j.cajas[l.id] = 2.75, 3.125, 1.5
    total = p.j.dinero + p.j.banco + p.j.cajas[l.id]
    p.business_finance_step()
    paid = debt - p.business_finance_balance(l)
    assert paid == 6
    assert p.j.dinero == 0.75 and p.j.banco == 0.125 and p.j.cajas[l.id] == 0.5
    assert p.j.dinero + p.j.banco + p.j.cajas[l.id] + paid == total


# Additional integration checks: nov27_npc_causal_tests.py
"""Resident saves preserve physical attack order separately from legal defence."""
import copy
import json

from juego import npc_activities as npc
from juego.entidades import Jugador, Persona
from juego.targeting import npc_threat
from juego.vehicle_market import market_state, register_actor


def _causal_resident(app):
    p = fresh(app)
    p.cfg['cheat_vida_npc'] = True
    p.cfg['defensa_propia'] = True
    p.cfg['invulnerable'] = True
    p.rep_banda = lambda name: 50
    p.hon_banda_deja_pasar = lambda person: False
    person = Persona('banda', p.j.x + 3, p.j.y, 'Known resident')
    person.estado = 'quieto'
    person.hostil = False
    person.banda = 'Los Calaveras'
    person.arma = 'pistola'
    person.salud = 100
    p.personas = [person]
    actor = register_actor(p, person=person)
    assert actor is not None
    npc.profile(actor, person)
    return p, person, actor


def _causal_roundtrip(p, actor):
    saved = json.loads(json.dumps(p.a_dict()))
    loaded = Jugador()
    loaded.de_dict(saved['jugador'])
    p.j = loaded
    p.personas = []
    state = market_state(p)
    people = npc._people(p, state)
    restored = people[actor['id']]
    assert len(people) == 1 and len(state['actors']) == 1
    assert restored.arma == 'pistola' and restored.hostil
    return restored, state['actors'][actor['id']]


def _causal_return_shot(p, person):
    p.rep_banda = lambda name: 0
    person.avisado = True
    person.activo = True
    person.t_disparo = 0
    person.x, person.y = p.j.x + 3, p.j.y
    p.actualizar_personas(.05)
    assert person.t_disparo > .05 and person.ha_resistido
    assert not person.ataco_primero


def test_resident_immediate_frozen_save_preserves_player_first_hit(app):
    p, person, actor = _causal_resident(app)
    p.cfg['cheat_tiempo'] = True
    p.cfg['cheat_velocidad_mundo'] = 0
    p.danar_persona(person, 1)
    assert person.provocado and person.recibio_ataque_jugador
    assert not getattr(person, 'ataco_primero', False)
    assert not actor['person_hostile']  # No NPC step/profile has run since the hit.
    clock = (p.t, p.dia, p.reloj)
    wallet = actor['wallet']
    restored, saved_actor = _causal_roundtrip(p, actor)
    assert restored.provocado and restored.recibio_ataque_jugador
    assert not restored.agresor and not restored.ataco_primero
    assert npc_threat(p, restored)  # Respect does not erase the player's provocation.
    assert saved_actor['wallet'] == wallet and (p.t, p.dia, p.reloj) == clock
    _causal_return_shot(p, restored)
    assert not p.es_agresor(restored)


def test_resident_immediate_option_off_save_keeps_preemptive_defence_separate(app):
    p, person, actor = _causal_resident(app)
    person.hostil = True
    p.marcar_defensa(person, amenaza=True)
    assert person.agresor and not getattr(person, 'ataco_primero', False)
    p.danar_persona(person, 1)
    assert person.recibio_ataque_jugador and not getattr(person, 'provocado', False)
    p.cfg['cheat_vida_npc'] = False
    before = copy.deepcopy((actor['wallet'], actor['hab'], actor['titulos'], actor['hambre']))
    restored, saved_actor = _causal_roundtrip(p, actor)
    assert restored.agresor and restored.recibio_ataque_jugador
    assert not restored.provocado and not restored.ataco_primero
    assert p.es_agresor(restored)
    assert (saved_actor['wallet'], saved_actor['hab'], saved_actor['titulos'], saved_actor['hambre']) == before
    _causal_return_shot(p, restored)
    assert restored.agresor and p.es_agresor(restored)


# Additional integration checks: nov27_gang_war_tests.py
"""Integration cases for durable gang wars and factual fatal territory loss."""
import copy
import json

from juego import gang_persistence as GP, menus_extra, menus_juego, sistemas
from juego.config import POR_DEFECTO
from juego.entidades import Persona
from juego.i18n import tr


class GangWarMeanLuck:
    def uniform(self, a, b):
        return (a + b) / 2

    def random(self):
        return 0.99


def gang_war_scene(app, persistent=True, protected=False):
    p = fresh(app)
    p.cfg[GP.WAR_OPTION] = persistent
    p.cfg[GP.TERRITORY_OPTION] = protected
    p.cfg["guerra_calle"] = True
    p.cfg["patrullas_calle"] = False
    p.t_poblar = 1e9
    p.j.banda = 0
    b = p.mundo.barrio(*p.pos())
    assert p.empezar_guerra(b)
    p.guerra["t"] = 0
    p.actualizar_guerra(0)
    assert p.guerra["oleada"] == 1 and p.guerra["vivos"]
    return p, b


def gang_other_map(p):
    return next(m for m in p.mapas.values() if m.tipo == "ciudad" and m.id != p.mundo.id)


def gang_assault(p, bid, force=1000):
    world, b = p.rec_buscar(bid)
    a = {"barrio": bid, "nombre": b["nombre"], "mapa": world.id, "ciudad": world.nombre,
         "bandas": ["Los Calaveras"], "fuerza": float(force), "dia": p.dia, "hora": 12,
         "motivo": "antiguo", "estado": "en_curso", "sabido": 3, "quedan": 1.0,
         "plazo": 720.0, "gracia": False, "avisos": []}
    p.rec()["asalto"] = a
    return a


def gang_owned(p, bid=None):
    bid = bid or p.mundo.barrio(*p.pos())["id"]
    other = next(b["id"] for b in p.mundo.barrios if b["id"] != bid)
    p.j.territorios = [bid, other]
    return bid, other


def gang_attacker(p, kind="banda"):
    q = Persona(kind, p.j.x + 3, p.j.y, "Gang war attacker")
    q.banda, q.hostil, q.estado = "Los Calaveras", True, "ataca"
    p.personas.append(q)
    return q


def gang_reload(app, p):
    data = json.loads(json.dumps(p.a_dict()))
    app.empezar_partida(data)
    app.pila = [app.partida]
    return app.partida, data


def gang_defense_scene(app, reconquest, persistent=True, protected=False):
    p = fresh(app)
    p.cfg[GP.WAR_OPTION], p.cfg[GP.TERRITORY_OPTION] = persistent, protected
    p.cfg["guerra_calle"], p.cfg["reconquista"] = True, "normal"
    p.j.banda = 0
    b = p.mundo.barrio(*p.pos())
    gang_owned(p, b["id"])
    if reconquest:
        gang_assault(p, b["id"], force=50)
        assert p.rec_defender_en_persona()
    else:
        p.j.amenaza = {"territorio": b["id"], "banda": "Los Calaveras", "dia": p.dia - 1}
        assert p.empezar_guerra(b, defensa=True, banda="Los Calaveras")
    p.guerra["t"] = 0
    p.actualizar_guerra(0)
    return p, b


def gang_win_remaining_waves(p):
    for _ in range(30):
        if p.guerra is None:
            return
        g = p.guerra
        for v in list(g["veh"]):
            if getattr(v, "pasajeros", None):
                p.bajar_enemigos(v)
        for q in list(g["vivos"]):
            if not q.muerto:
                p.danar_persona(q, 1e6)
        g["t"] = 0
        p.actualizar_guerra(0)
    raise AssertionError("The configured gang waves did not finish")


def gang_assert_reclaim_once(p, bid):
    from juego.guerra import aj
    before = p.j.dinero
    gang_win_remaining_waves(p)
    assert bid in p.j.territorios and p.guerra is None
    assert p.j.stats.get("conquistas", 0) == 1 and p.j.stats.get("defensas", 0) == 0
    assert p.j.stats.get("asaltos_rechazados", 0) == 0
    assert p.j.dinero == before + int(aj("premio_conquista"))
    owned, money = list(p.j.territorios), p.j.dinero
    p.actualizar_guerra(100)
    assert p.j.territorios == owned and p.j.dinero == money and p.j.stats["conquistas"] == 1


def test_gang_war_options_default_off_independent_and_local(app):
    p = fresh(app)
    assert POR_DEFECTO[GP.WAR_OPTION] is False and POR_DEFECTO[GP.TERRITORY_OPTION] is False
    for war, territory in ((False, False), (True, False), (False, True), (True, True)):
        p.cfg[GP.WAR_OPTION], p.cfg[GP.TERRITORY_OPTION] = war, territory
        assert GP.persistent(p) is war and GP.protected(p) is territory
    p.en_servidor = True
    assert not GP.persistent(p) and not GP.protected(p)
    p.en_servidor = False
    p.online_activo = lambda: True
    assert not GP.persistent(p) and not GP.protected(p)


def test_gang_war_toggle_off_keeps_normal_retreat_and_no_war_save(app):
    p, b = gang_war_scene(app, persistent=False)
    assert GP.dump(p) is None
    members = list(p.guerra["vivos"])
    p.guerra_retirada()
    assert p.guerra is None and b["id"] not in p.j.territorios
    assert not any(q in p.personas for q in members)


def test_gang_war_exit_timeout_and_switching_off_restore_normal_rules(app):
    p, b = gang_war_scene(app)
    g = p.guerra
    members = list(g["vivos"])
    health = [q.salud for q in members]
    other = next(l for l in p.mundo.lugares.values() if p.mundo.barrio(l.x, l.y)["id"] != b["id"])
    p.teletransportar(other.x, other.y)
    p.actualizar_guerra(1000)
    p.guerra_retirada()
    assert p.guerra is g and g["oleada"] == 1
    assert [q.salud for q in members] == health and b["id"] not in p.j.territorios
    p.cfg[GP.WAR_OPTION] = False
    p.guerra_retirada()
    assert p.guerra is None


def test_gang_war_map_change_regroups_survivors_without_resurrecting_dead(app):
    p, b = gang_war_scene(app)
    g, origin = p.guerra, p.mundo.id
    dead, survivor = g["vivos"][:2]
    p.danar_persona(dead, 1e6)
    survivor.salud = 17
    destination = gang_other_map(p)
    p.cambiar_mapa(destination.id, 100, 100)
    GP.step(p, 0)
    assert p.guerra is g and g["mapa"] == origin and g["barrio"] == b["id"]
    assert survivor in p.personas and survivor.salud == 17
    assert dead.muerto and dead not in p.personas
    assert len([q for q in g["vivos"] if not q.muerto]) == len(g["vivos"]) - 1


def test_gang_war_population_refresh_keeps_same_survivor_health(app):
    p, _ = gang_war_scene(app)
    g = p.guerra
    survivor = g["vivos"][0]
    survivor.salud = 23
    p.personas.remove(survivor)
    GP.step(p, 2)
    assert survivor in p.personas and survivor.salud == 23
    assert p.personas.count(survivor) == 1
    GP.step(p, 2)
    assert p.personas.count(survivor) == 1


def test_gang_war_convoy_regroup_detaches_crew_without_duplicate_disembarkation(app):
    p, _ = gang_war_scene(app)
    g = p.guerra
    crew = list(g["vivos"][:2])
    transport = car(p)
    transport.ia, transport.hostil, transport.ocupado = "enemigos", True, True
    transport.x, transport.y = p.mundo.punto_libre(p.j.x + 180, p.j.y + 30)
    transport.pasajeros = list(crew)
    g["veh"].append(transport)
    for q in crew:
        p.personas.remove(q)
        q.x, q.y = transport.x, transport.y
        assert q.dist(*p.pos()) > 110
    GP.step(p, 2)
    assert all(p.personas.count(q) == 1 and q not in transport.pasajeros for q in crew)
    assert not transport.pasajeros and transport.ia == "aparcado"
    p.bajar_enemigos(transport)
    assert all(p.personas.count(q) == 1 for q in crew)
    destination = gang_other_map(p)
    p.cambiar_mapa(destination.id, 100, 100)
    GP.step(p, 0)
    assert transport.muerto and transport not in p.vehiculos
    assert all(p.personas.count(q) == 1 for q in crew)
    GP.step(p, 2)
    assert transport.muerto and transport not in p.vehiculos


def test_gang_war_actual_save_load_preserves_partial_wave_and_does_not_respawn_dead(app):
    p, b = gang_war_scene(app)
    g = p.guerra
    p.danar_persona(g["vivos"][0], 1e6)
    g["vivos"][1].salud = 13
    remaining = sorted(q.salud for q in g["vivos"] if not q.muerto)
    loaded, data = gang_reload(app, p)
    assert data["gang_war"]["version"] == 1
    assert loaded.guerra["barrio"] == b["id"] and loaded.guerra["oleada"] == 1
    assert sorted(q.salud for q in loaded.guerra["vivos"]) == remaining
    assert all(not q.muerto and q in loaded.personas for q in loaded.guerra["vivos"])


def test_gang_war_save_preserves_finite_robbery_pockets_and_attack_provenance(app):
    p, _ = gang_war_scene(app)
    q = p.guerra["vivos"][0]
    q.nombre = "Finite pocket guard"
    values = {"atracado": True, "_robbery_taken": True, "_robbery_wallet": 0,
              "_robbery_inventory": [], "_robbery_ammo": {"pistola": 0},
              "_market_actor": "test_actor", "recibio_ataque_jugador": True}
    for key, value in values.items():
        setattr(q, key, copy.deepcopy(value))
    loaded, _ = gang_reload(app, p)
    restored = next(q for q in loaded.guerra["vivos"] if q.nombre == "Finite pocket guard")
    assert all(getattr(restored, key) == value for key, value in values.items())


def test_gang_war_save_keeps_legal_defense_without_inventing_a_factual_first_attack(app):
    p, _ = gang_war_scene(app)
    p.cfg["defensa_propia"] = True
    q = p.guerra["vivos"][0]
    q.nombre = "Lawful defense snapshot"
    q.agresor, q.recibio_ataque_jugador, q.ataco_primero = True, True, False
    q.provocado = False
    loaded, data = gang_reload(app, p)
    record = next(x for x in data["gang_war"]["members"] if x["nombre"] == q.nombre)
    assert record["agresor"] is True and record["recibio_ataque_jugador"] is True
    assert record["ataco_primero"] is False
    restored = next(x for x in loaded.guerra["vivos"] if x.nombre == q.nombre)
    assert loaded.es_agresor(restored)
    loaded.marcar_agresor(restored)
    assert restored.ataco_primero is False and restored.recibio_ataque_jugador is True
    assert loaded.es_agresor(restored)


def test_gang_war_actual_new_game_plus_keeps_pending_war_territories_and_relative_dates(app):
    p, b = gang_war_scene(app, protected=True)
    _, other = gang_owned(p, b["id"])
    p.dia = 40
    rec = p.rec()
    rec["calma"], rec["descanso"] = 48, 43
    p.rec_banda("Los Calaveras")["tregua"] = 46
    assault = gang_assault(p, b["id"])
    assault["dia"] = 42
    p.j.amenaza = {"territorio": other, "banda": "Los Calaveras", "dia": 43}
    p.rec_barrio(b["id"]).update(pisado=39, visita=38, inversion=37)
    before_health = sorted(q.salud for q in p.guerra["vivos"] if not q.muerto)
    old = json.loads(json.dumps(p.a_dict()))
    read = menus_juego.leer_ranura
    try:
        menus_juego.leer_ranura = lambda *args: copy.deepcopy(old)
        menus_juego.partida_mas(app)
        app.pila[-1].opciones[0].accion()
    finally:
        menus_juego.leer_ranura = read
    new = app.partida
    assert new.j.territorios == old["jugador"]["territorios"]
    assert new.guerra["barrio"] == b["id"] and new.guerra["oleada"] == 1
    assert sorted(q.salud for q in new.guerra["vivos"]) == before_health
    delta = new.dia - old["dia"]
    assert new.j.reconquista["calma"] == 48 + delta and new.j.reconquista["descanso"] == 43 + delta
    assert new.j.reconquista["bandas"]["Los Calaveras"]["tregua"] == 46 + delta
    assert new.j.reconquista["asalto"]["dia"] == 42 + delta
    assert new.j.reconquista["asalto"]["quedan"] == assault["quedan"]
    assert new.j.amenaza["dia"] == 43 + delta
    territory = new.j.reconquista["barrios"][b["id"]]
    assert territory["pisado"] == 39 + delta and territory["visita"] == 38 + delta
    assert territory["inversion"] == 37 + delta


def test_gang_war_new_game_plus_rebases_same_day_territory_actions_and_future_assault(app):
    p, b = gang_war_scene(app, protected=True)
    gang_owned(p, b["id"])
    p.dia = 75
    p.rec_barrio(b["id"]).update(pisado=75, visita=75, inversion=75)
    assault = gang_assault(p, b["id"])
    assault["dia"] = 77
    old = json.loads(json.dumps(p.a_dict()))
    read = menus_juego.leer_ranura
    try:
        menus_juego.leer_ranura = lambda *args: copy.deepcopy(old)
        menus_juego.partida_mas(app)
        app.pila[-1].opciones[0].accion()
    finally:
        menus_juego.leer_ranura = read
    new = app.partida
    territory = new.rec_barrio(b["id"])
    assert territory["pisado"] == territory["visita"] == territory["inversion"] == new.dia
    assert new.j.reconquista["asalto"]["dia"] == new.dia + 2
    before = new.j.dinero
    new.rec_invertir(b["id"])
    assert new.j.dinero == before and territory["inversion"] == new.dia
    new.dia += 1
    new.rec_invertir(b["id"])
    assert new.j.dinero < before and territory["inversion"] == new.dia


def test_gang_war_arrest_keeps_active_owned_stake_without_territory_toggle(app):
    p, b = gang_war_scene(app)
    gang_owned(p, b["id"])
    g = p.guerra
    p.detener(sin_trato=True)
    assert p.guerra is g and b["id"] in p.j.territorios
    assert p.j.stats["detenciones"] == 1


def test_gang_war_police_and_environmental_fatal_damage_do_not_forfeit(app):
    for cause in ("policia", "environment"):
        p, b = gang_war_scene(app, protected=True)
        owned = list(gang_owned(p, b["id"]))
        g = p.guerra
        attacker = gang_attacker(p, "policia") if cause == "policia" else None
        p.danar_jugador(1e6, None, atacante=attacker)
        assert p.guerra is g and p.j.territorios == owned
        assert p.j.stats["muertes"] == 1


def test_gang_war_nonfatal_gang_hit_cannot_claim_later_environmental_death(app):
    p, b = gang_war_scene(app, protected=True)
    owned = list(gang_owned(p, b["id"]))
    attacker = gang_attacker(p)
    p.danar_jugador(1, None, atacante=attacker)
    assert p.j.salud > 0
    p.danar_jugador(1e6, None)
    assert p.guerra is not None and p.j.territorios == owned


def test_gang_war_actual_fatal_gang_damage_forfeits_only_one_contested_territory(app):
    p, b = gang_war_scene(app, protected=True)
    contested, other = gang_owned(p, b["id"])
    attacker = gang_attacker(p)
    p.danar_jugador(1e6, None, atacante=attacker)
    assert p.guerra is None and p.j.territorios == [other]
    assert p.j.barrios_banda[contested] == attacker.banda
    assert p.j.stats["barrios_perdidos"] == 1


def test_gang_war_protection_alone_only_forfeits_current_owned_territory_on_gang_death(app):
    p = fresh(app)
    p.cfg[GP.TERRITORY_OPTION] = True
    current, other = gang_owned(p)
    assert GP.player_died(p, gang_attacker(p))
    assert p.j.territorios == [other] and current in p.j.barrios_banda


def test_gang_war_legacy_midnight_deadline_keeps_protected_land_without_fake_win(app):
    p = fresh(app)
    current, _ = gang_owned(p)
    p.cfg[GP.TERRITORY_OPTION] = True
    p.j.amenaza = {"territorio": current, "banda": "Los Calaveras", "dia": p.dia - 1}
    before = p.j.stats.get("defensas", 0)
    sistemas.sucesos_territorio(p, GangWarMeanLuck())
    assert current in p.j.territorios and p.j.stats.get("defensas", 0) == before
    p.cfg[GP.TERRITORY_OPTION] = False
    p.j.amenaza = {"territorio": current, "banda": "Los Calaveras", "dia": p.dia - 1}
    sistemas.sucesos_territorio(p, GangWarMeanLuck())
    assert current not in p.j.territorios


def test_gang_war_reconquest_timeout_and_failed_remote_defense_cannot_take_protected_land(app):
    p = fresh(app)
    current, other = gang_owned(p)
    p.cfg[GP.TERRITORY_OPTION] = True
    p.cfg["reconquista"] = "normal"
    a = gang_assault(p, current)
    p._rec_vence()
    assert current in p.j.territorios and p.rec()["asalto"] is a
    p.j.banda = 1
    success, _ = p.rec_enviar_gente(GangWarMeanLuck())
    assert success and current in p.j.territorios and other in p.j.territorios
    p.cfg[GP.TERRITORY_OPTION] = False
    p._rec_vence()
    assert current not in p.j.territorios and other in p.j.territorios


def test_gang_war_persistence_only_allows_reconquest_loss_then_reclaims_stake_once(app):
    p, b = gang_defense_scene(app, reconquest=True)
    g = p.guerra
    assert g["rec"] and g["tipo"] == "defensa" and not GP.protect_loss(p, b["id"])
    p._rec_vence()
    assert b["id"] not in p.j.territorios and p.guerra is g
    assert p.rec()["asalto"] is None
    gang_assert_reclaim_once(p, b["id"])


def test_gang_war_persistence_only_allows_legacy_deadline_loss_then_reclaims_once(app):
    p, b = gang_defense_scene(app, reconquest=False)
    g = p.guerra
    sistemas.sucesos_territorio(p, GangWarMeanLuck())
    assert b["id"] not in p.j.territorios and p.guerra is g
    assert p.j.amenaza is None and not GP.protect_loss(p, b["id"])
    gang_assert_reclaim_once(p, b["id"])


def test_gang_war_territory_protection_only_keeps_land_when_normal_war_retreats(app):
    p, b = gang_defense_scene(app, reconquest=False, persistent=False, protected=True)
    owned = list(p.j.territorios)
    assert not GP.persistent(p) and GP.protect_loss(p, b["id"])
    p.guerra_retirada()
    assert p.guerra is None and p.j.territorios == owned
    sistemas.sucesos_territorio(p, GangWarMeanLuck())
    assert p.j.territorios == owned and p.j.stats.get("conquistas", 0) == 0


def test_gang_war_winning_after_map_change_claims_original_stake_once(app):
    p, b = gang_war_scene(app)
    origin = p.mundo.id
    destination = gang_other_map(p)
    p.cambiar_mapa(destination.id, 100, 100)
    GP.step(p, 0)
    for _ in range(20):
        if p.guerra is None:
            break
        g = p.guerra
        for v in list(g["veh"]):
            if getattr(v, "pasajeros", None):
                p.bajar_enemigos(v)
        for q in list(g["vivos"]):
            if not q.muerto:
                p.danar_persona(q, 1e6)
        g["t"] = 0
        p.actualizar_guerra(0)
    assert p.guerra is None and b["id"] in p.j.territorios and p.mundo.id != origin
    assert p.j.stats["conquistas"] == 1
    owned, money = list(p.j.territorios), p.j.dinero
    p.actualizar_guerra(100)
    assert p.j.territorios == owned and p.j.dinero == money and p.j.stats["conquistas"] == 1


def test_gang_war_phone_conquest_routes_persistent_waves_and_blocks_new_mission(app):
    for persistent in (False, True):
        p = fresh(app)
        p.cfg[GP.WAR_OPTION] = persistent
        p.cfg["guerra_calle"] = False
        b = p.mundo.barrio(*p.pos())
        menus_extra.territorios(p)
        label = tr('Conquistar {nombre}').format(nombre=b["nombre"])
        next(o for o in app.pila[-1].opciones if o.texto == label).accion()
        if not persistent:
            assert p.mision and p.mision["def"]["id"] == "conquista" and p.guerra is None
        else:
            assert p.guerra and p.guerra["barrio"] == b["id"] and p.mision is None
            g = p.guerra
            assert not p.empezar_guerra(b)
            mission = next(m for m in p.datos["misiones"] if m.get("id"))
            p.iniciar_mision(mission)
            assert p.guerra is g and p.mision is None


# Additional integration checks: nov27_gang_patrol_tests.py
"""Reachable ambient-gang and wave/convoy save-load movement paths."""
from contextlib import contextmanager
import json
import random

from juego import gang_persistence as GP, gente as G, guerra as GU


@contextmanager
def gang_patrol_stock_population():
    before_random = random.getstate()
    before_probability = GU.AJUSTES["miembros_prob"]
    try:
        random.seed(5)
        GU.AJUSTES["miembros_prob"] = 100
        yield
    finally:
        GU.AJUSTES["miembros_prob"] = before_probability
        random.setstate(before_random)


def gang_patrol_scene(app):
    p = fresh(app)
    p.cfg[GP.WAR_OPTION] = True
    p.cfg["guerra_calle"] = True
    p.cfg["invulnerable"] = True
    p.cfg["patrullas_calle"] = False
    p.j.ciudadania = 0
    p.j.banda = 0
    return p


def gang_patrol_spawn_same_neighborhood(p):
    needed = int(GU.aj("bajas_para_empezar"))
    for _ in range(500):
        p._poblar()
        groups = {}
        for q in p.personas:
            if q.tipo != "banda" or q.muerto:
                continue
            b = p.mundo.barrio(q.x, q.y)
            if q.banda == p.banda_de_barrio(b):
                groups.setdefault((b["id"], q.banda), []).append(q)
        ready = next((members for members in groups.values() if len(members) >= needed), None)
        if ready:
            return ready[:needed]
    raise AssertionError("Stock ambient population did not produce the configured gang-war trigger group")


def gang_patrol_load_and_move(app, p):
    payload = GP.dump(p)
    assert payload and all(q["tipo"] == "enemigo" for q in payload["members"])
    expected_health = sorted(q["salud"] for q in payload["members"])
    data = json.loads(json.dumps(p.a_dict()))
    app.empezar_partida(data)
    p = app.partida
    app.pila = [p]
    assert p.guerra and sorted(q.salud for q in p.guerra["vivos"]) == expected_health
    assert all(q.tipo == "enemigo" and q.bloque is None for q in p.guerra["vivos"])
    p.teletransportar(*p.mundo.punto_libre(p.j.x + 180, p.j.y + 20))
    assert any(q.dist(*p.pos()) > 26 for q in p.guerra["vivos"])
    positions = [(q.x, q.y) for q in p.guerra["vivos"]]
    p.actualizar_personas(0.2)
    assert any((q.x, q.y) != old for q, old in zip(p.guerra["vivos"], positions))
    assert all(q.tipo == "enemigo" and q.bloque is None for q in p.guerra["vivos"])
    return p


def test_gang_patrol_actual_ambient_members_have_blocks_and_patrol_safely(app):
    p = gang_patrol_scene(app)
    with gang_patrol_stock_population():
        members = gang_patrol_spawn_same_neighborhood(p)
        assert all(isinstance(q.bloque, tuple) and len(q.bloque) == 2 for q in members)
        assert all(q.tag is None and not q.avisado and q.dist(*p.pos()) > 26 for q in members)
        before = [q.u for q in members]
        p.actualizar_personas(0.2)
        assert any(q.u != old for q, old in zip(members, before))
        assert p.guerra is None and GP.dump(p) is None


def test_gang_patrol_real_ambient_bajas_create_enemy_waves_not_ambient_members(app):
    p = gang_patrol_scene(app)
    with gang_patrol_stock_population():
        ambient = gang_patrol_spawn_same_neighborhood(p)
        b = p.mundo.barrio(ambient[0].x, ambient[0].y)
        p.teletransportar(ambient[0].x, ambient[0].y)
        for q in ambient:
            p.danar_persona(q, 1e6)
        assert p.guerra and p.guerra["barrio"] == b["id"]
        p.guerra["t"] = 0
        p.actualizar_guerra(0)
        assert all(q.tipo == "enemigo" and q not in ambient for q in p.guerra["vivos"])
        assert all(q.bloque is None for q in p.guerra["vivos"])
        p = gang_patrol_load_and_move(app, p)
        assert all(q.tipo == "enemigo" for q in p.guerra["vivos"])


def test_gang_patrol_all_real_waves_and_convoy_members_load_then_chase_without_blocks(app):
    p = gang_patrol_scene(app)
    with gang_patrol_stock_population():
        gang = next(name for name in G.nombres_bandas()
                    if G.tipos_de_banda(name)[1]
                    and (G.tipo_enemigo(G.tipos_de_banda(name)[1]) or {}).get("vehiculo") in p.modelos)
        b = p.mundo.barrio(*p.pos())
        assert p.empezar_guerra(b, banda=gang)
        total = p.guerra["total"]
        seen, convoys = [], 0
        for _ in range(total):
            p.guerra["t"] = 0
            p.actualizar_guerra(0)
            g = p.guerra
            seen.append(g["oleada"])
            assert all(q.tipo == "enemigo" and q.bloque is None for q in g["vivos"])
            live_convoys = [v for v in g["veh"] if not v.muerto and getattr(v, "pasajeros", None)]
            convoys += len(live_convoys)
            assert all(q.tipo == "enemigo" for v in live_convoys for q in v.pasajeros)
            p = gang_patrol_load_and_move(app, p)
            for q in list(p.guerra["vivos"]):
                p.danar_persona(q, 1e6)
            p.actualizar_guerra(0)
        assert seen == list(range(1, total + 1)) and convoys >= 1
        assert p.guerra is None and b["id"] in p.j.territorios


# Additional integration checks: nov27_npc_restore_crash_tests.py
"""Real street-spawned gang residents retain valid stock patrol state."""
import json
import random

from juego import npc_activities as npc
from juego.entidades import Jugador
from juego.vehicle_market import market_state, register_actor


def _street_gang_resident(app):
    p = fresh(app)
    p.cfg['cheat_vida_npc'] = True
    p.cfg['guerra_calle'] = True
    p.cfg['invulnerable'] = True
    p.cfg['consecuencias'] = 'apagado'
    p.hon_banda_deja_pasar = lambda person: False
    previous = random.getstate()
    random.seed(91387)
    try:
        for _ in range(200):
            p._poblar()
            person = next((q for q in p.personas if q.tipo == 'banda'), None)
            if person is not None:
                break
            p.personas = []
        else:
            raise AssertionError('Stock _poblar did not create a street gang member')
    finally:
        random.setstate(previous)
    assert isinstance(person.bloque, tuple) and len(person.bloque) == 2
    assert person.hostil and not person.avisado and person.dist(*p.pos()) > 28
    p.personas = [person]
    p.j.rep_bandas[person.banda] = 50
    actor = register_actor(p, person=person)
    assert actor is not None
    npc.profile(actor, person)
    return p, person, actor


def _reload_resident(p, actor, legacy=False):
    saved = json.loads(json.dumps(p.a_dict()))
    if legacy:
        saved['jugador']['desguace']['market']['actors'][actor['id']].pop('person_patrol', None)
    loaded = Jugador()
    loaded.de_dict(saved['jugador'])
    p.j, p.personas = loaded, []
    restored = npc._people(p, market_state(p))[actor['id']]
    p.t_poblar = 999
    return restored


def test_saved_real_gang_resident_keeps_valid_patrol_after_respect_drops(app):
    p, original, actor = _street_gang_resident(app)
    patrol = (original.bloque, original.u, original.sentido, original.vel, original.avisado)
    restored = _reload_resident(p, actor)
    p.j.rep_bandas[restored.banda] = 0
    assert restored.dist(*p.pos()) > 26
    for _ in range(8):
        p.actualizar(.05)
    assert restored in p.personas and not restored.muerto
    assert restored.bloque == patrol[0] and restored.sentido == patrol[2]
    assert restored.vel == patrol[3] and restored.avisado == patrol[4]
    assert restored.u != patrol[1]


def test_legacy_real_gang_resident_gets_a_current_map_sidewalk_route(app):
    p, original, actor = _street_gang_resident(app)
    restored = _reload_resident(p, actor, legacy=True)
    assert restored.bloque == p.mundo.bloque(restored.x, restored.y)
    assert restored.hostil and not restored.avisado
    p.j.rep_bandas[restored.banda] = 0
    for _ in range(8):
        p.actualizar(.05)
    assert restored in p.personas and not restored.muerto
    assert restored.bloque is not None


def test_real_gang_resident_course_cancellation_keeps_valid_patrol(app):
    p, person, actor = _street_gang_resident(app)
    academy = next(l for l in p.mundo.lugares.values() if l.tipo == 'academia'
                   and (not l.get('cursos') or 'punteria' in l.get('cursos')))
    assert npc.start_action(p, actor, 'course', academy, 'punteria')
    wallet = actor['wallet']
    npc.step(p, .05)
    assert actor.get('activity') and person.bloque is not None
    # Losing respect makes the course unsafe on the next ordinary frame.
    # Patrol metadata must already be valid before Combat runs that frame.
    p.j.rep_bandas[person.banda] = 0
    p.j.x, p.j.y = p.mundo.punto_libre(person.x + 50, person.y + 35)
    assert person.dist(*p.pos()) > 26
    for _ in range(8):
        p.actualizar(.05)
    assert not actor.get('activity') and person.bloque is not None
    assert actor['wallet'] == wallet and person.hostil and not person.muerto


# Additional integration checks: nov27_tutorial_target_tests.py
"""Tutorial Q is deliberate practice selection, never hostile classification."""
from juego import targeting
from juego.menus import Dialogo


def _tutorial_target_setup(app):
    p = fresh(app)
    p.cfg["punteria"] = "manual"
    tutorial = next(task for task in p.datos["misiones"] if task["id"] == "tut02")
    p.iniciar_mision(tutorial)
    for _ in range(30):
        if isinstance(app.pila[-1], Dialogo):
            app.inyectar(pygame.K_ESCAPE)
        app.paso(1 / 30)
        if p.mision and p.mision["enemigos"]:
            return p, p.mision["enemigos"][0]
    raise AssertionError("The real combat tutorial did not reach its practice group")


def test_tutorial_Q_selects_real_practice_with_category_off_or_any_saved_filter(app):
    for enabled in (False, True):
        for saved in targeting.CATEGORIES:
            p, dummy = _tutorial_target_setup(app)
            p.cfg["cheat_categorias"], p.cfg["objetivos_categoria"] = enabled, saved
            p.objetivo = None
            calls, original = [], app.vibrar
            app.vibrar = lambda *args: calls.append(args)
            try:
                app.inyectar(pygame.K_q)
            finally:
                app.vibrar = original
            assert p.objetivo is dummy and p.t_objetivo == 0
            assert app.voz.registro[-1].startswith("Fijado: ")
            assert calls == [(0.0, 0.5, 60)]
            assert p.cfg["objetivos_categoria"] == saved
            assert not targeting.npc_threat(p, dummy)


def test_tutorial_dummy_never_becomes_an_automatic_attack_target(app):
    p, dummy = _tutorial_target_setup(app)
    p.cfg["cheat_contacto"] = p.cfg["cheat_vehiculos_aliados"] = True
    p.j.x, p.j.y = dummy.x, dummy.y
    before = dummy.salud
    assert targeting.targets(p, "enemigos") == [] and not p._objetivos()
    assert not targeting.npc_threat(p, dummy)
    p.cheat_step()
    v = car(p)
    assert not p.cheat_empty_vehicle(v, .1)
    assert dummy.salud == before and not dummy.muerto


def test_tutorial_practice_selection_stops_outside_the_active_Q_step(app):
    p, dummy = _tutorial_target_setup(app)
    p.cfg["cheat_categorias"], p.cfg["objetivos_categoria"] = True, "enemigos"
    task = p.mision
    task["def"] = copy.deepcopy(task["def"])
    assert targeting.tutorial_practice_targets(p) == [dummy]
    task["def"]["tutorial"] = False
    assert not targeting.tutorial_practice_targets(p) and p.fijar(callar=True) is None
    task["def"]["tutorial"] = True
    step = task["paso"]
    task["paso"] = next(i for i, item in enumerate(task["def"]["pasos"]) if item["tipo"] == "dialogo")
    assert not targeting.tutorial_practice_targets(p) and p.fijar(callar=True) is None
    task["paso"] = step
    p.personas.remove(dummy)
    assert not targeting.tutorial_practice_targets(p)
    p.personas.append(dummy)
    dummy.muerto = True
    assert not targeting.tutorial_practice_targets(p)
    dummy.muerto, p.mision = False, None
    assert not targeting.tutorial_practice_targets(p) and p.fijar(callar=True) is None
    assert not targeting.npc_threat(p, dummy)


# Regression group: nov27_air_services_tests.py
"""Civil helicopter roles, exclusive medical dispatch and ambulance career reuse.

The integration assembler supplies fresh(app), Persona and Vehiculo from the
main cheat test module. These tests deliberately use live game objects.
"""
from juego import air_services


def air_at_hospital(app):
    p = fresh(app)
    hospital = next(l for l in p.mundo.lugares.values() if l.tipo == "hospital")
    p.j.x, p.j.y = p.mundo.punto_libre(hospital.x, hospital.y)
    return p, hospital


def air_tick(p, dt):
    p.t += dt
    air_services.step(p, dt)


def test_air_services_options_independent_off_and_local_only(app):
    p, _ = air_at_hospital(app)
    p.j.estrellas = 5
    air_tick(p, 1)
    assert not air_services._state(p)["flights"]
    p.cfg["cheat_helicopteros_noticias"] = True
    air_tick(p, 1)
    assert set(air_services._state(p)["flights"]) == {air_services.NEWS}
    p.en_servidor = True
    air_tick(p, 1)
    assert not air_services._state(p)["flights"]
    p.en_servidor = False
    p.online_activo = lambda: True
    p.cfg["cheat_helicopteros_medicos"] = True
    assert not air_services.alert_medical(p, p.j.x, p.j.y)
    air_tick(p, 1)
    assert not air_services._state(p)["flights"]


def test_news_observes_without_spotting_attack_or_police_state(app):
    from juego import targeting
    p, _ = air_at_hospital(app)
    p.cfg["cheat_helicopteros_noticias"] = True
    p.j.estrellas = 5
    health = p.j.salud
    air_tick(p, 1)
    news = air_services._state(p)["flights"][air_services.NEWS]["veh"]
    for _ in range(20):
        air_tick(p, .1)
    assert p.heli is None and not p.heli_te_tiene() and p.j.salud == health
    assert not news.hostil and not targeting.vehicle_threat(p, news)
    news.hostil = True  # civil role still wins over stale generic flags
    assert not targeting.vehicle_threat(p, news)
    p.j.estrellas = 0
    air_tick(p, .1)
    assert news.muerto and news not in p.vehiculos


def test_medical_claims_casualty_once_independent_of_ground_toggle(app):
    p, _ = air_at_hospital(app)
    p.cfg["ambulancias"] = False
    p.cfg["cheat_helicopteros_medicos"] = True
    assert air_services.alert_medical(p, p.j.x, p.j.y)
    request = air_services._state(p)["medical_request"]
    assert air_services.alert_medical(p, p.j.x, p.j.y)
    assert air_services._state(p)["medical_request"] is request
    assert p.ambulancia is None
    p.j.estrellas = 3
    air_tick(p, 13)
    assert air_services._state(p)["medical_request"] is request
    assert request["wait"] == 12.0
    p.j.estrellas = 0
    air_tick(p, 13)
    assert air_services._state(p)["medical_request"] is None
    flight = air_services._state(p)["flights"][air_services.MEDICAL]
    assert flight["veh"].modelo["trabajo"] == "ambulancia" and not flight["veh"].hostil


def test_medical_does_not_take_over_existing_ground_response(app):
    p, _ = air_at_hospital(app)
    p.cfg["cheat_helicopteros_medicos"] = True
    ground = {"estado": "espera", "x": p.j.x, "y": p.j.y, "veh": None}
    p.ambulancia = ground
    assert not air_services.alert_medical(p, p.j.x, p.j.y)
    assert p.ambulancia is ground and air_services._state(p)["medical_request"] is None


def test_medical_attendance_preserves_story_patients_and_living_npcs(app):
    p, _ = air_at_hospital(app)
    p.cfg["cheat_helicopteros_medicos"] = True
    dead = Persona("civil", p.j.x, p.j.y)
    dead.muerto = True
    story = Persona("civil", p.j.x, p.j.y)
    story.muerto, story.tag = True, "mission-patient"
    alive = Persona("civil", p.j.x, p.j.y)
    p.personas.extend((dead, story, alive))
    assert air_services.alert_medical(p, p.j.x, p.j.y)
    air_tick(p, 13)
    flight = air_services._state(p)["flights"][air_services.MEDICAL]
    v = flight["veh"]
    v.x, v.y = flight["destination"]
    air_tick(p, .1)
    air_tick(p, 5)
    assert flight["phase"] == "attend" and v.alt == 0 and not v.volando
    air_tick(p, 15)
    assert dead not in p.personas and story in p.personas and alive in p.personas
    assert flight["phase"] == "leave" and not v.hostil
    air_tick(p, 13)
    assert v not in p.vehiculos and v.muerto
    assert p.ambulancia is None and story in p.personas


def test_medical_is_parked_at_hospital_and_uses_real_ambulance_career(app):
    p, hospital = air_at_hospital(app)
    p.cfg["cheat_helicopteros_medicos"] = True
    air_tick(p, .1)
    v = air_services._state(p)["flights"][air_services.MEDICAL]["veh"]
    assert v.alt == 0 and not v.ocupado and not v.cerrado
    p.j.x, p.j.y = v.x, v.y
    p._subir(v, False)
    assert p.j.veh is v and v.tag is None and v.ia is None
    assert air_services.MEDICAL not in air_services._state(p)["flights"]
    p.j.ciudadania = 100
    assert p.hon_firmar(p.hon_empleo("emergencias"))
    p.alternar_trabajo()
    assert p.trabajo["tipo"] == "ambulancia" and p.trabajo["veh"] is v
    v.x, v.y = hospital.x, hospital.y
    v.vel, v.alt, v.fase = 0.0, 30.0, "vuelo"
    assert not p._parado_en(hospital)
    v.alt, v.fase = 0.0, "tierra"
    assert p._parado_en(hospital)
    old_services = p.j.stats.get("serv_ambulancia", 0)
    p._cobrar(60, "Medical test service")
    assert p.j.stats["serv_ambulancia"] == old_services + 1
    assert p.j.contrato["servicios"] == 1
    saved = p.a_dict()
    assert saved["veh"]["modelo"] == "helicoptero_medico"
    app.empezar_partida(saved)
    q = app.partida
    assert q is not p and q.j.veh is not None
    assert q.j.veh.modelo["id"] == "helicoptero_medico"
    assert q.j.veh.modelo["trabajo"] == "ambulancia" and q.j.veh.modelo["vuela"]
    assert q.j.contrato["empleo"] == "emergencias" and q.j.contrato["servicios"] == 1


def test_medical_landing_keeps_patient_service_active_until_manual_exit(app):
    p, _ = air_at_hospital(app)
    p.cfg["cheat_helicopteros_medicos"] = True
    air_tick(p, .1)
    v = air_services._state(p)["flights"][air_services.MEDICAL]["veh"]
    p._subir(v, False)
    p.alternar_trabajo()
    service = p.trabajo
    assert service and service["tipo"] == "ambulancia"
    target = service["lugar"]
    v.x, v.y = p.mundo.punto_libre(target.x, target.y)
    v.alt, v.fase, v.vel = 10.0, "vuelo", 0.0
    assert p.vuelo_aterrizar(v) and v.fase == "aterrizando"
    p._vuelo_toca_tierra(v)
    assert p.j.veh is v and p.trabajo is service and v.fase == "tierra"
    p.actualizar_trabajo(.05)
    assert p.trabajo is service and service["fase"] == "llevar"
    p.salir_vehiculo()
    assert p.j.veh is None and p.trabajo is None


def test_air_service_takeover_and_toggle_off_preserve_player_aircraft(app):
    p, _ = air_at_hospital(app)
    p.cfg["cheat_helicopteros_noticias"] = True
    p.j.estrellas = 5
    air_tick(p, .1)
    v = air_services._state(p)["flights"][air_services.NEWS]["veh"]
    assert air_services.detach(p, v)
    p.j.veh, v.propio = v, True
    before = (v.x, v.y, v.alt)
    assert v.fase == "vuelo" and v.alt > 0 and not v.volando
    p.cfg["cheat_helicopteros_noticias"] = False
    air_tick(p, 10)
    air_services.reset(p)
    assert v in p.vehiculos and not v.muerto and p.j.veh is v
    assert (v.x, v.y, v.alt) == before and v.ia is None and v.tag is None


def test_civil_helicopter_damage_never_retaliates_or_revives(app):
    from juego import targeting
    p, _ = air_at_hospital(app)
    p.cfg["cheat_helicopteros_medicos"] = True
    air_tick(p, .1)
    v = air_services._state(p)["flights"][air_services.MEDICAL]["veh"]
    before = p.j.cargos_helicoptero
    assert air_services.damage(p, v, 10)
    assert v.salud == v.salud_max - 10 and not targeting.vehicle_threat(p, v)
    assert air_services.damage(p, v, v.salud_max)
    assert v.muerto and v not in p.vehiculos and p.j.cargos_helicoptero == before
    air_tick(p, .1)
    assert air_services.MEDICAL not in air_services._state(p)["flights"]
    assert v.muerto and v not in p.vehiculos


def test_air_services_zero_world_time_and_map_reset_cleanup(app):
    p, _ = air_at_hospital(app)
    p.cfg["cheat_helicopteros_medicos"] = True
    assert air_services.alert_medical(p, p.j.x, p.j.y)
    request = air_services._state(p)["medical_request"]
    air_services.step(p, 0)
    assert request["wait"] == 12.0 and request["remaining"] == 150.0
    air_tick(p, 13)
    v = air_services._state(p)["flights"][air_services.MEDICAL]["veh"]
    air_services.reset(p)
    assert v.muerto and v not in p.vehiculos
    assert air_services._state(p)["medical_request"] is None
    assert not air_services._state(p)["flights"]


def test_air_reset_preserves_externally_claimed_aircraft_and_clears_service_tag(app):
    p, _ = air_at_hospital(app)
    p.cfg["cheat_helicopteros_medicos"] = True
    air_tick(p, .1)
    v = air_services._state(p)["flights"][air_services.MEDICAL]["veh"]
    v.ia, v.propio = None, True
    p.j.veh = v
    air_services.reset(p)
    assert v in p.vehiculos and not v.muerto and p.j.veh is v
    assert v.tag is None and v.ia is None


def test_air_model_registration_respects_pending_server_and_creator_ids(app):
    from juego.partida import Partida
    p = fresh(app)
    official = {m["id"] for m in app.datos["vehiculos"]}
    app.enlace = object()  # present during the real server Partida constructor
    try:
        pending = Partida(app)
        assert set(pending.modelos) == official
        assert not air_services.ensure_models(pending)
        assert air_services._spawn(pending, air_services.MEDICAL, 0, 0) is None
        pending.silenciar()
    finally:
        app.enlace = None
    custom = dict(p.modelos["helicoptero"], id=air_services.MODELS[air_services.NEWS], nombre="Creator news model")
    p.modelos[custom["id"]] = custom
    p.en_servidor = True
    assert not air_services.ensure_models(p)
    assert p.modelos[custom["id"]] is custom
    assert air_services.MODELS[air_services.MEDICAL] not in p.modelos


def test_owned_medical_friends_connection_preserves_save_and_blocks_air_career(app):
    from queue import Queue
    from types import SimpleNamespace
    from juego import red
    p, _ = air_at_hospital(app)
    p.cfg["cheat_helicopteros_medicos"] = True
    air_tick(p, .1)
    v = air_services._state(p)["flights"][air_services.MEDICAL]["veh"]
    p._subir(v, False)
    p.alternar_trabajo()
    assert p.trabajo and p.trabajo["tipo"] == "ambulancia"
    sent = []
    cli = SimpleNamespace(conectado=True, nombre="Test friend", entrantes=Queue(), enviar=sent.append,
                          conectar=lambda *args: (True, {"jugadores": []}), cerrar=lambda: None)
    original_client = red.Cliente
    try:
        red.Cliente = lambda: cli
        ok, _ = p.unirse_a_amigo(red.direccion("127.0.0.1", 12345))
    finally:
        red.Cliente = original_client
    assert ok and p.online_activo() and p.j.veh is v and not v.muerto
    assert p.modelos[v.modelo["id"]] is v.modelo
    assert not air_services.ensure_models(p)  # no new dispatch/model registration online
    assert p.trabajo is None and not air_services._state(p)["flights"]
    p.alternar_trabajo()
    assert p.trabajo is None
    p.red_paso(.11)
    assert next(m for m in sent if m["t"] == "estado")["e"]["v"] == "helicoptero"
    saved = p.a_dict()
    assert saved["veh"]["modelo"] == air_services.MODELS[air_services.MEDICAL]
    p.desconectar_online()
    assert p.j.veh is v and p.modelos[v.modelo["id"]] is v.modelo
    p.cfg["cheat_helicopteros_medicos"] = False
    app.empezar_partida(saved)
    loaded = app.partida
    assert loaded.j.veh and air_services.role(loaded.j.veh) == air_services.MEDICAL
    loaded.alternar_trabajo()
    assert loaded.trabajo and loaded.trabajo["tipo"] == "ambulancia"


def test_owned_medical_hangar_retrieval_keeps_aircraft_model_with_friends(app):
    from juego.misvehiculos import lista_mis_vehiculos
    p, _ = air_at_hospital(app)
    p.cfg["cheat_helicopteros_medicos"] = True
    air_tick(p, .1)
    v = air_services._state(p)["flights"][air_services.MEDICAL]["veh"]
    p._subir(v, False)
    field = next(l for l in p.mundo.lugares.values() if l.tipo in ("helipuerto", "aeropuerto"))
    p.hangar(field, crear=True)
    assert p.hangar_guardar(field, v)
    stored = p.hangar(field)["naves"][0]
    p.online_activo = lambda: True
    air_services.reset(p)
    assert stored["modelo"] in p.modelos and p.modelos[stored["modelo"]]["vuela"]
    assert any(d is stored for _, _, d in p.hangares_naves())
    assert any(row.get("datos") is stored and row["tipo"] == "hangar" for row in lista_mis_vehiculos(p))
    assert not p._seguro_cubre_modelo(stored["modelo"])
    restored = p.hangar_sacar(field, stored)
    assert restored and restored.modelo["id"] == air_services.MODELS[air_services.MEDICAL]
    assert restored.modelo["vuela"] and restored.modelo["trabajo"] == "ambulancia"
    assert p.es_mio(restored) and stored not in p.hangar(field)["naves"]
    p._subir(restored, False)
    assert air_services.network_model_id(p, restored) == "helicoptero"
    saved = p.a_dict()
    assert saved["veh"]["modelo"] == air_services.MODELS[air_services.MEDICAL]
    p.online_activo = lambda: False
    air_services.ensure_models(p)
    assert p.modelos[restored.modelo["id"]] is restored.modelo


# Regression group: nov27_world_news_tests.py
# Append to pruebas/test_cheats.py; uses its existing fresh/car helpers.

def test_world_news_default_off_online_guard_and_no_side_effects(app):
    from juego import world_news as news
    p = fresh(app)
    assert not p.cfg[news.OPTION]
    before = copy.deepcopy(p.j.honra)
    news.observe(p)
    assert news.record(p, 'test', 'Hecho', 'Fact') is None
    assert not news.shop_options(p) and not news.buy(p)
    assert p.j.honra == before
    p.cfg[news.OPTION] = True
    p.en_servidor = True
    assert not news.enabled(p) and not news.shop_options(p)
    assert news.record(p, 'test', 'Hecho', 'Fact') is None


def test_world_news_reports_only_changes_after_baseline_and_deduplicates(app):
    from juego import world_news as news
    p = fresh(app)
    p.cfg[news.OPTION] = True
    p.j.stats['vehiculos_robados'] = 20
    news.observe(p)
    assert not news.state(p)['stories']
    p.j.stats['vehiculos_robados'] += 1
    p.j.estrellas = 3
    news.observe(p)
    stories = copy.deepcopy(news.state(p)['stories'])
    assert {r['kind'] for r in stories} == {'vehiculos_robados', 'police'}
    assert '1 vehicle thefts' in next(r['en'] for r in stories if r['kind'] == 'vehiculos_robados')
    news.observe(p)
    assert news.state(p)['stories'] == stories
    p.j.estrellas = 0
    news.observe(p)
    assert news.state(p)['stories'][-1]['en'] == 'The police pursuit ended.'


def test_world_news_disabled_interval_does_not_invent_dated_events(app):
    from juego import world_news as news
    p = fresh(app)
    p.cfg[news.OPTION] = True
    news.observe(p)
    p.cfg[news.OPTION] = False
    news.observe(p)
    p.j.stats['vehiculos_robados'] += 4
    p.cfg[news.OPTION] = True
    news.observe(p)
    assert not news.state(p)['stories']


def test_world_news_mission_weather_stock_and_npc_business_events(app):
    from juego import world_news as news
    from juego.vehicle_market import market_state
    p = fresh(app)
    p.cfg[news.OPTION] = True
    news.observe(p)
    mission = next(m for m in p.datos['misiones'] if not m.get('tutorial') and not m.get('explicacion') and not m.get('adultos'))
    p.completadas.append(mission['id'])
    p.lluvia = not p.lluvia
    p.j.bolsa_noticias = [{'dia': p.dia, 'id': 'actual-company', 'texto': 'Recorded share-price change'}]
    business = next(l for l in p.lugares.values() if l.tipo == 'negocio')
    market_state(p)['business_owners'] = {business.id: 'actual-npc-owner'}
    news.observe(p)
    kinds = {r['kind'] for r in news.state(p)['stories']}
    assert {'mission', 'weather', 'stocks', 'business'} <= kinds
    assert any(mission['titulo'] in r['en'] for r in news.state(p)['stories'])
    before = copy.deepcopy(news.state(p)['stories'])
    news.observe(p)
    assert news.state(p)['stories'] == before


def test_world_news_market_callback_follows_actual_completed_trade(app):
    from juego import world_news as news
    from juego.vehicle_market import _journal
    p = fresh(app)
    p.cfg[news.OPTION] = True
    model = next(iter(p.modelos))
    entry = {'uid': 'receipt-1', 'vehicle': {'modelo': model, 'nombre': 'Test used car'}}
    _journal(p, entry, 'npc:buyer', 'venue:yard', 75)
    row = news.state(p)['stories'][-1]
    assert row['kind'] == 'market' and 'Test used car' in row['en'] and '75 euros' in row['en']
    _journal(p, entry, 'venue:yard', 'npc:thief', 0, 'theft')
    assert 'stolen' in news.state(p)['stories'][-1]['en']


def test_world_news_purchase_cost_is_once_per_edition_and_copy_is_frozen(app):
    from juego import world_news as news
    p = fresh(app)
    p.cfg[news.OPTION] = True
    news.observe(p)
    news.record(p, 'test', 'Suceso comprobado', 'Observed event')
    money = p.j.dinero
    assert news.buy(p)
    cost = max(1, int(p.precio('periodico', 2)))
    assert p.j.dinero == money - cost
    edition = copy.deepcopy(news.state(p)['editions'][0])
    assert news.buy(p) and p.j.dinero == money - cost
    assert len(news.state(p)['editions']) == 1
    news.record(p, 'test', 'Otro suceso', 'Another event')
    assert news.state(p)['editions'][0] == edition
    assert news.buy(p) and p.j.dinero == money - 2 * cost
    assert len(news.state(p)['editions']) == 2
    assert news.state(p)['editions'][0] == edition


def test_world_news_failed_purchase_keeps_money_and_no_copy(app):
    from juego import world_news as news
    p = fresh(app)
    p.cfg[news.OPTION] = True
    calls = []
    p.pagar = lambda amount: calls.append(amount) or False
    money = p.j.dinero
    assert not news.buy(p)
    assert calls and p.j.dinero == money and not news.state(p)['editions']


def test_world_news_purchased_editions_and_dedup_survive_character_save(app):
    from juego import world_news as news
    p = fresh(app)
    p.cfg[news.OPTION] = True
    news.record(p, 'medical', 'Servicio terminado', 'Service completed', key='incident-1')
    assert news.buy(p)
    before = copy.deepcopy(news.state(p))
    saved = copy.deepcopy(p.j.a_dict())
    restored = Jugador()
    restored.de_dict(saved)
    p.j = restored
    assert news.state(p) == before
    assert news.record(p, 'medical', 'Duplicado', 'Duplicate', key='incident-1') is None
    assert news.state(p) == before


def test_world_news_newspaper_and_radio_share_stories_without_duplicate_reads(app):
    from juego import world_news as news
    p = fresh(app)
    p.cfg[news.OPTION] = True
    news.observe(p)
    news.record(p, 'test', 'Suceso uno', 'Event one')
    assert news.buy(p)
    first = news.bulletin(p)
    assert ('Suceso uno' in first or 'Event one' in first)
    second = news.bulletin(p)
    assert ('Suceso uno' not in second and 'Event one' not in second)
    assert len(news.state(p)['stories']) == 1
    assert news.state(p)['editions'][0]['stories'][0]['en'] == 'Event one'


def test_world_news_radio_works_in_vehicle_and_headphones_and_stops_when_not_listening(app):
    from juego import world_news as news
    p = fresh(app)
    p.cfg[news.OPTION] = True
    radio = app.radio
    previous = radio.actual
    previous_on = radio.encendida
    try:
        news_station = next(i for i, e in enumerate(radio.emisoras) if e['id'] == 'noticias')
        radio.sintonizar(news_station)
        radio.nivel = 1.0
        p.cfg['vol_musica'] = 0.8
        voices = []
        p.decir = lambda speech, *a, **kw: voices.append(speech)
        news.radio_step(p, 2.0)
        assert not voices
        p.j.objetos['walkman'] = 1
        p.j.walkman = True
        news.radio_step(p, 2.0)
        assert len(voices) == 1 and voices[-1].startswith(('El Faro Noticias.', 'El Faro News.'))
        p.j.walkman = False
        news.radio_step(p, 100.0)
        assert len(voices) == 1
        p.j.veh = car(p)
        news.radio_step(p, 2.0)
        assert len(voices) == 2
        assert radio.sonando_ahora() and radio.canal is None
        radio.apagar()
        assert radio.id_actual() == 'noticias' and not radio.sonando_ahora()
        news.radio_step(p, 100.0)
        assert len(voices) == 2  # explicit off leaves the tuned station selected
        radio.sintonizar(news_station)
        assert radio.sonando_ahora()
        news.radio_step(p, 2.0)
        assert len(voices) == 3
        p.cfg['vol_musica'] = 0
        news.radio_step(p, 100.0)
        assert len(voices) == 3
        p.cfg['vol_musica'] = 0.8
        radio.sintonizar(next(i for i, e in enumerate(radio.emisoras) if e['id'] == 'apagada'))
        news.radio_step(p, 100.0)
        assert len(voices) == 3 and not radio.sonando_ahora()
    finally:
        radio.apagar()
        radio.actual = previous
        radio.encendida = previous_on


def test_world_news_newspaper_menu_shop_and_mobile_access(app):
    from juego import world_news as news
    p = fresh(app)
    p.cfg[news.OPTION] = True
    newsroom = next(l for l in p.lugares.values() if l.tipo == 'periodico')
    menus_juego._periodico(p, newsroom)
    assert any('El Faro' in o.texto for o in app.pila[-1].opciones)
    shop = next(l for l in p.lugares.values() if l.tipo == 'tienda')
    menus_juego._tienda(p, shop)
    assert any('El Faro' in o.texto for o in app.pila[-1].opciones)
    menus_juego.movil(p)
    assert any(o.texto in ('Mis periódicos', 'My newspapers') for o in app.pila[-1].opciones)


def test_world_news_journal_and_edition_storage_are_bounded(app):
    from juego import world_news as news
    p = fresh(app)
    p.cfg[news.OPTION] = True
    for n in range(110):
        news.record(p, 'test', 'Suceso ' + str(n), 'Event ' + str(n), key='event-' + str(n))
    s = news.state(p)
    assert len(s['stories']) == news.MAX_STORIES and len(s['seen']) == 96
    for n in range(news.MAX_EDITIONS + 2):
        p.dia += 1
        assert news.buy(p)
    assert len(news.state(p)['editions']) == news.MAX_EDITIONS


def test_world_news_disabled_save_then_enable_before_first_frame_does_not_misdate_events(app):
    from juego import world_news as news
    p = fresh(app)
    p.cfg[news.OPTION] = True
    news.observe(p)
    assert 'observed' in news.state(p)
    p.cfg[news.OPTION] = False
    p.j.stats['vehiculos_robados'] += 5
    # Saving happens from a menu, before any disabled world update can run.
    saved = copy.deepcopy(p.a_dict())
    assert 'observed' not in saved['jugador']['honra']['world_news']
    app.empezar_partida(saved)
    resumed = app.partida
    resumed.cfg[news.OPTION] = True
    news.observe(resumed)
    assert not news.state(resumed)['stories']
    resumed.j.stats['vehiculos_robados'] += 1
    news.observe(resumed)
    assert len(news.state(resumed)['stories']) == 1
    assert '1 vehicle thefts' in news.state(resumed)['stories'][0]['en']


def test_world_news_ngplus_keeps_only_paid_historical_copies_and_new_issues_cost_money(app):
    from juego import world_news as news
    p = fresh(app)
    p.cfg[news.OPTION] = p.cfg['cheat_ngplus'] = True
    assert news.buy(p)
    copy_id = news.state(p)['editions'][0]['id']
    news.record(p, 'test', 'Noticia del mundo anterior', 'News from the previous world')
    old = copy.deepcopy(p.a_dict())
    read = menus_juego.leer_ranura
    try:
        menus_juego.leer_ranura = lambda r, *args: copy.deepcopy(old)
        menus_juego.partida_mas(app)
        app.pila[-1].opciones[0].accion()
    finally:
        menus_juego.leer_ranura = read
    new = app.partida
    s = news.state(new)
    assert new.j.ciclo == p.j.ciclo + 1
    assert not s['stories'] and not s['seen'] and s['sequence'] == 0
    assert 'observed' not in s and len(s['editions']) == 1
    assert s['editions'][0]['id'] == copy_id and s['editions'][0]['historical']
    assert not old['jugador']['honra']['world_news']['editions'][0].get('historical')
    cash = new.j.dinero
    assert news.buy(new)
    assert new.j.dinero == cash - max(1, int(new.precio('periodico', 2)))
    assert len(s['editions']) == 2 and s['editions'][1]['id'] != copy_id
    assert not s['stories']  # past completed events never become a new live bulletin


def test_world_news_ngplus_archive_requires_inventory_carry_option(app):
    from juego import world_news as news
    p = fresh(app)
    p.cfg[news.OPTION] = True
    assert news.buy(p)
    old = copy.deepcopy(p.j.a_dict())
    new = fresh(app)
    news.carry_over(new, old)
    assert 'world_news' not in new.j.honra


def test_world_news_malformed_observation_rebaselines_without_losing_bought_copies(app):
    from juego import world_news as news
    p = fresh(app)
    p.cfg[news.OPTION] = True
    assert news.buy(p)
    s = news.state(p)
    editions = copy.deepcopy(s['editions'])
    baseline = copy.deepcopy(s['observed'])
    malformed = [None, [], {'counts': []}, dict(baseline, counts=[]), dict(baseline, missions=None),
                 dict(baseline, business_owners=None), dict(baseline, counts={'vehiculos_robados': 'broken'})]
    for bad in malformed:
        s['observed'] = bad
        p.j.stats['vehiculos_robados'] += 1
        news.observe(p)
        assert s['editions'] == editions and not s['stories']
        assert s['observed']['counts']['vehiculos_robados'] == p.j.stats['vehiculos_robados']


def test_world_news_legacy_radio_respects_real_off_and_retuning_with_option_disabled(app):
    from juego import world_news as news
    p = fresh(app)
    assert not p.cfg[news.OPTION]
    p.j.veh = car(p)
    radio = app.radio
    previous, previous_on = radio.actual, radio.encendida
    voices = []
    p.decir = lambda speech, *args, **kwargs: voices.append(speech)
    try:
        station = next(i for i, e in enumerate(radio.emisoras) if e['id'] == 'noticias')
        radio.sintonizar(station)
        p.t_noticia = 0
        p._noticias(1)
        assert len(voices) == 1 and radio.sonando_ahora()
        radio.apagar()
        assert radio.id_actual() == 'noticias' and not radio.sonando_ahora()
        p._noticias(100)
        assert len(voices) == 1
        radio.sintonizar(station)
        p._noticias(100)
        assert len(voices) == 2 and radio.sonando_ahora()
        assert 'world_news' not in p.j.honra
    finally:
        radio.apagar()
        radio.actual, radio.encendida = previous, previous_on


def test_world_news_home_tv_enter_reads_latest_without_spending_or_consuming_radio(app):
    from juego import sistemas, world_news as news
    p = fresh(app)
    p.cfg[news.OPTION] = True
    p.reloj, p.j.animo = 600, 50
    home = p.lugares['casa_abuela']
    p.j.muebles[home.id] = ['sofa']
    interior = sistemas.Interior(p, home, {})
    interior.i = next(i for i, h in enumerate(interior.habitaciones) if h[2] == 'salon')
    app.abrir(interior)
    news.record(p, 'test', 'Primera noticia comprobada.', 'First verified report.')
    news.record(p, 'test', 'Última noticia comprobada.', 'Latest verified report.')
    cash, cursor = p.j.dinero, news.state(p)['radio_sequence']
    interior.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    screen = app.pila[-1]
    assert screen is not interior and 'El Faro' in screen.titulo
    assert any(t in screen.opciones[0].texto for t in ('Última noticia comprobada.', 'Latest verified report.'))
    assert p.reloj == 660 and p.j.animo == 58
    assert p.j.dinero == cash and not news.state(p)['editions']
    assert news.state(p)['radio_sequence'] == cursor and len(news.state(p)['stories']) == 2
    screen.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert app.pila[-1] is interior
    assert any(t in news.bulletin(p) for t in ('Primera noticia comprobada.', 'First verified report.'))


def test_world_news_home_tv_off_or_online_preserves_original_use_without_journal(app):
    from juego import sistemas, world_news as news
    for online in (False, True):
        p = fresh(app)
        p.cfg[news.OPTION] = online  # off locally; enabled but unavailable on a server
        p.en_servidor = online
        p.reloj, p.j.animo = 600, 50
        home = p.lugares['casa_abuela']
        interior = sistemas.Interior(p, home, {})
        interior.i = next(i for i, h in enumerate(interior.habitaciones) if h[2] == 'salon')
        app.abrir(interior)
        interior.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
        assert app.pila[-1] is interior
        assert p.reloj == (600 if online else 660) and p.j.animo == 54
        assert 'world_news' not in p.j.honra and news.television(p) is None


# Regression group: nov28_vehicle_conversion_tests.py
"""Direct occupied-vehicle conversion: actual controls, lifecycle and fixed values."""
from juego import vehicle_conversion as conversion
from juego.vehicle_values import REFERENCE_EUROS, FALLBACK_EUROS


def conversion_vehicle(p, ident="utilitario"):
    v = Vehiculo(p.modelos[ident], p.j.x, p.j.y)
    p.vehiculos.append(v)
    p._subir(v, False, callar=True)
    return v


def test_conversion_default_off_and_each_network_boundary_preserve_vehicle_and_money(app):
    p = fresh(app)
    v = conversion_vehicle(p)
    before = p.j.dinero
    assert not p.cfg[conversion.OPTION] and not conversion.convert_occupied(p)[0]
    p.cfg[conversion.OPTION] = True
    for boundary in ("server", "friend", "pending"):
        online = p.online_activo
        enlace = getattr(app, "enlace", None)
        try:
            p.en_servidor = boundary == "server"
            p.online_activo = lambda: boundary == "friend"
            app.enlace = object() if boundary == "pending" else None
            assert not conversion.convert_occupied(p)[0]
            assert p.j.veh is v and v in p.vehiculos and not v.muerto and p.j.dinero == before
        finally:
            p.en_servidor = False
            p.online_activo = online
            app.enlace = enlace


def test_conversion_reference_values_cover_every_stock_model_and_ignore_damage(app):
    from pathlib import Path
    from juego import rutas, mundo
    p = fresh(app)
    stock = mundo._leer_json(str(Path(rutas.DATOS) / "vehiculos.json"))["vehiculos"]
    stock_ids = {model["id"] for model in stock}
    assert stock_ids <= set(REFERENCE_EUROS) and stock_ids <= set(p.modelos)
    for model in p.datos["vehiculos"]:
        v = Vehiculo(model, p.j.x, p.j.y)
        amount = conversion.quote(p, v)
        assert type(amount) is int and amount > 0
        if model["id"] in REFERENCE_EUROS:
            assert amount == REFERENCE_EUROS[model["id"]]
        elif "valor_real_euros" not in model:
            kind = "air" if model.get("vuela") else "water" if model.get("barco") else "land"
            assert amount == FALLBACK_EUROS[kind]
        v.salud, v.ardiendo = .01, 10
        assert conversion.quote(p, v) == amount
    assert REFERENCE_EUROS["helicoptero_medico"] > REFERENCE_EUROS["helicoptero"]
    for kind in ("land", "water", "air"):
        model = dict(p.modelos["utilitario"], id="new_mod_" + kind,
                     barco=kind == "water", vuela=kind == "air", precio=1, valor=1)
        v = Vehiculo(model, p.j.x, p.j.y)
        assert conversion.quote(p, v) == FALLBACK_EUROS[kind]
        for invalid in (False, None, -1, "bad", float("nan"), float("inf")):
            model["valor_real_euros"] = invalid
            assert conversion.quote(p, v) == FALLBACK_EUROS[kind]
        model["valor_real_euros"] = 123456
        assert conversion.quote(p, v) == 123456


def test_conversion_actual_space_converts_every_stock_and_service_model_anywhere(app):
    p = fresh(app)
    ids = [model["id"] for model in p.datos["vehiculos"]]
    ids += ["helicoptero_noticias", "helicoptero_medico"]
    for ident in ids:
        p = fresh(app)
        p.cfg[conversion.OPTION] = True
        v = conversion_vehicle(p, ident)
        # No yard, dealership, clean title, speed or condition requirement.
        v.robado, v.alquilado, v.tag = True, True, "borrowed_test_vehicle"
        v.vel, v.salud = 12.0, 1.0
        before = p.j.dinero
        expected = conversion.quote(p, v)
        app.inyectar(pygame.K_SPACE)
        assert p.j.veh is None and v.muerto and v not in p.vehiculos, ident
        assert p.j.dinero == before + expected, ident
        assert str(expected) in app.voz.registro[-1]
        assert p.mundo.transitable(p.j.x, p.j.y)


def test_conversion_control_still_fires_and_space_off_keeps_vehicle(app):
    p = fresh(app)
    v = conversion_vehicle(p)
    gun = next(a for a in p.armas_d.values() if a.get("tipo") == "fuego" and not a.get("automatica"))
    p.j.arma = gun["id"]
    p.j.armas[gun["id"]] = {"cargador": 5, "reserva": 0}
    p.j.t_ataque = 0
    before = p.j.dinero
    app.inyectar(pygame.K_SPACE)
    assert p.j.veh is v and p.j.dinero == before and p.j.armas[gun["id"]]["cargador"] == 5
    p.cfg[conversion.OPTION] = True
    app.inyectar(pygame.K_LCTRL)
    assert p.j.veh is v and p.j.armas[gun["id"]]["cargador"] == 4
    assert p.j.dinero == before


def test_conversion_held_space_has_one_payment_no_foot_shot_and_survives_save(app):
    p = fresh(app)
    p.cfg[conversion.OPTION] = True
    v = conversion_vehicle(p)
    p.hacer_mio(v, callar=True)
    gun = next(a for a in p.armas_d.values() if a.get("tipo") == "fuego" and a.get("automatica"))
    p.j.arma = gun["id"]
    p.j.armas[gun["id"]] = {"cargador": 7, "reserva": 0}
    p.j.dinero = 10**35 + 17
    before = p.j.dinero
    app.teclas = {pygame.K_SPACE}
    app.inyectar(pygame.K_SPACE)
    assert pygame.K_SPACE not in app.teclas
    assert p.j.dinero == before + REFERENCE_EUROS["utilitario"]
    p.actualizar(.01)
    assert p.j.armas[gun["id"]]["cargador"] == 7
    assert not conversion.convert_occupied(p)[0]
    saved = copy.deepcopy(p.a_dict())
    assert "veh" not in saved and "veh_fuera" not in saved
    app.empezar_partida(saved)
    loaded = app.partida
    assert loaded.j.veh is None and loaded.j.dinero == before + REFERENCE_EUROS["utilitario"]
    assert loaded.j.stats["vehiculos_convertidos"] == 1


def test_conversion_world_speed_slider_space_retains_vehicle(app):
    p = fresh(app)
    p.cfg[conversion.OPTION] = p.cfg["cheat_tiempo"] = True
    v = conversion_vehicle(p)
    before = p.j.dinero
    app.inyectar(pygame.K_BACKSPACE)
    assert app.pila[-1] is not p
    app.inyectar(pygame.K_SPACE)
    assert p.j.veh is v and p.j.dinero == before and p.cfg["cheat_velocidad_mundo"] == 1.0


def test_conversion_retired_market_identity_never_returns_when_market_reenabled(app):
    p, yard, dealer, market = _market_setup(app)
    v = car(p)
    v.ia, v.ocupado = "trafico", True
    actor = market.register_actor(p, vehicle=v)
    uid = v._market_uid
    state = market.market_state(p)
    p._subir(v, False, callar=True)
    # An older stored ownership mapping must be retired too, even off.
    state["player_ids"][str(getattr(v, "mio_n", 0))] = uid
    actor["market_action"] = {"uid": uid, "remaining": 3}
    p.cfg["cheat_mercado_vehiculos"] = False
    p.cfg[conversion.OPTION] = True
    wallet = actor["wallet"]
    assert conversion.convert_occupied(p)[0]
    assert not any(e.get("uid") == uid for e in state["cars"])
    assert uid not in actor["vehicles"] and "market_action" not in actor
    assert uid not in state["player_ids"].values() and actor["wallet"] == wallet
    p.cfg["cheat_mercado_vehiculos"] = True
    market.step(p, 40)
    assert market._physical(p, uid) is None


def test_conversion_owned_vehicle_does_not_claim_insurance_or_remove_other_stored_copies(app):
    p = fresh(app)
    p.cfg[conversion.OPTION] = True
    v = conversion_vehicle(p)
    assert p.hacer_mio(v, callar=True)
    p.j.seguro_desde = p.dia
    other = p._ficha_garaje(v)
    p.j.garajes["other_garage"] = [copy.deepcopy(other)]
    pending = {"ficha": copy.deepcopy(other), "dia": p.dia + 1, "franquicia": 150}
    p.j.seguro_pend = [pending]
    previous = copy.deepcopy((p.j.garajes, p.j.seguro_pend))
    assert conversion.convert_occupied(p)[0]
    assert (p.j.garajes, p.j.seguro_pend) == previous
    assert not p.mis_vivos() and p.ultimo_veh is None and p.tu_vehiculo() is None
    assert not p.mis_lejos


def test_conversion_medical_hangar_aircraft_cancels_real_ambulance_job_without_reward(app):
    p, hospital = air_at_hospital(app)
    p.cfg[conversion.OPTION] = True
    v = conversion_vehicle(p, "helicoptero_medico")
    field = next(l for l in p.mundo.lugares.values() if l.tipo in ("helipuerto", "aeropuerto"))
    p.hangar(field, crear=True)
    assert p.hangar_guardar(field, v)
    stored = p.hangar(field)["naves"][0]
    v = p.hangar_sacar(field, stored)
    p._subir(v, False, callar=True)
    p.alternar_trabajo()
    assert p.trabajo and p.trabajo["veh"] is v
    services = p.j.stats.get("serv_ambulancia", 0)
    before = p.j.dinero
    app.inyectar(pygame.K_SPACE)
    assert p.trabajo is None and p.j.veh is None and not p.hangar(field)["naves"]
    assert p.j.dinero == before + REFERENCE_EUROS["helicoptero_medico"]
    assert p.j.stats.get("serv_ambulancia", 0) == services
    saved = p.a_dict()
    app.empezar_partida(saved)
    assert app.partida.j.veh is None
    assert not any(h.get("naves") for h in app.partida.j.hangares.values())


def test_conversion_airborne_virtual_car_keeps_original_value_and_safe_exit(app):
    p = fresh(app)
    app.vuelo_en_pruebas = True
    p.cfg[conversion.OPTION] = p.cfg["cheat_volar"] = True
    v = conversion_vehicle(p)
    v.alt, v.fase = 500.0, "vuelo"
    assert v.modelo["vuela"] and conversion.quote(p, v) == REFERENCE_EUROS["utilitario"]
    health, before = p.j.salud, p.j.dinero
    app.inyectar(pygame.K_SPACE)
    assert p.j.veh is None and not v.modelo.get("vuela") and p.j.salud == health
    assert p.j.dinero == before + REFERENCE_EUROS["utilitario"] and p.mundo.transitable(p.j.x, p.j.y)


def test_conversion_boat_at_sea_is_not_towed_back_or_saved_after_rescue(app):
    p = fresh(app)
    p.cfg[conversion.OPTION] = True
    sea = next(m for m in p.mapas.values() if m.tipo == "mar")
    p.mundo = sea
    p.j.x, p.j.y = sea.punto_libre(200, 200)
    v = conversion_vehicle(p, "yate")
    p.j.barco_actual = {"modelo": "yate", "nombre": v.nombre, "salud": v.salud}
    existing = copy.deepcopy(p.j.barcos)
    health, before = p.j.salud, p.j.dinero
    app.inyectar(pygame.K_SPACE)
    assert p.j.veh is None and p.mundo.tipo != "mar" and p.j.salud == health
    assert p.j.barco_actual is None and p.j.barcos == existing
    assert p.j.dinero == before + REFERENCE_EUROS["yate"] and v not in p.vehiculos
    saved = p.a_dict()
    app.empezar_partida(saved)
    assert app.partida.j.veh is None and app.partida.j.barcos == existing


def test_conversion_mission_vehicle_abandons_without_reward_or_retry_rewind(app):
    p = fresh(app)
    p.cfg[conversion.OPTION] = True
    v = conversion_vehicle(p)
    v.tag = "mission_vehicle"
    p.mision = {"def": {"id": "conversion_test", "titulo": "Mission", "paga": 999999},
                "veh": v, "enemigos": [], "objeto": None}
    completed, before = list(p.completadas), p.j.dinero
    app.inyectar(pygame.K_SPACE)
    assert p.mision is None and p.completadas == completed and app.pila[-1] is p
    assert p.j.dinero == before + REFERENCE_EUROS["utilitario"] and p.j.veh is None


def test_conversion_failed_safe_cleanup_never_pays_or_marks_consumed(app):
    p = fresh(app)
    p.cfg[conversion.OPTION] = True
    v = conversion_vehicle(p)
    before = p.j.dinero
    p.transicion = True
    assert not conversion.convert_occupied(p)[0]
    assert p.j.veh is v and not v.muerto and not getattr(v, "_cheat_converted", False)
    assert p.j.dinero == before
    p.transicion = False
    assert conversion.convert_occupied(p)[0]


def test_conversion_records_only_one_factual_conversion_not_a_market_sale(app):
    from juego import world_news as news
    p = fresh(app)
    p.cfg[conversion.OPTION] = p.cfg[news.OPTION] = True
    news.observe(p)
    conversion_vehicle(p)
    assert conversion.convert_occupied(p)[0]
    assert not conversion.convert_occupied(p)[0]
    rows = news.state(p)["stories"]
    assert len(rows) == 1 and rows[0]["kind"] == "vehicle_conversion"
    assert str(REFERENCE_EUROS["utilitario"]) in rows[0]["en"]
    assert p.j.stats.get("mercado_ventas", 0) == 0 and p.j.stats["vehiculos_convertidos"] == 1


def test_conversion_existing_business_principal_receives_income_immediately(app):
    p = fresh(app)
    p.cfg[conversion.OPTION] = True
    conversion_vehicle(p)
    business = next(l for l in p.lugares.values() if l.tipo == "negocio")
    state = p.business_finance_state(create=True)
    state["debts"][business.id] = {"principal": 100000, "remaining": 100000}
    p.j.dinero, p.j.banco, p.j.cajas = 0, 0, {}
    assert conversion.convert_occupied(p)[0]
    assert p.j.dinero == 0 and state["debts"][business.id]["remaining"] == 100000 - REFERENCE_EUROS["utilitario"]


def test_conversion_police_helicopter_keeps_role_price_through_boarding_and_save(app):
    p = fresh(app)
    p.cfg[conversion.OPTION] = True
    v = Vehiculo(p.modelos["helicoptero"], p.j.x, p.j.y, 0, "heli_policia")
    p.vehiculos.append(v)
    p._subir(v, False, callar=True)
    assert conversion.quote(p, v) == REFERENCE_EUROS["helicoptero_policia"]
    saved = copy.deepcopy(p.a_dict())
    app.empezar_partida(saved)
    p = app.partida
    assert conversion.quote(p, p.j.veh) == REFERENCE_EUROS["helicoptero_policia"]
    before = p.j.dinero
    assert conversion.convert_occupied(p)[0]
    assert p.j.dinero == before + REFERENCE_EUROS["helicoptero_policia"]


def test_conversion_actual_cruise_screen_closes_without_aircraft_recreation(app):
    from juego.vuelo_pantalla import Crucero
    p = fresh(app)
    app.vuelo_en_pruebas = True
    p.cfg[conversion.OPTION] = True
    v = conversion_vehicle(p, "helicoptero")
    destination = next(d for d in p.vuelo_destinos(v) if d["mapa"].id != p.mundo.id)
    cruise = Crucero(p, v, destination)
    app.abrir(cruise)
    before = p.j.dinero
    app.teclas = {pygame.K_SPACE}
    app.inyectar(pygame.K_SPACE)
    assert cruise.hecho and cruise not in app.pila and app.pila[-1] is p
    assert p.j.veh is None and v not in p.vehiculos and pygame.K_SPACE not in app.teclas
    assert p.j.dinero == before + REFERENCE_EUROS["helicoptero"] and p.mundo.tipo != "mar"
    saved = p.a_dict()
    app.empezar_partida(saved)
    assert app.partida.j.veh is None


def test_conversion_preserves_passengers_and_releases_driver_and_vehicle_gps(app):
    p = fresh(app)
    p.cfg[conversion.OPTION] = True
    v = conversion_vehicle(p, "furgoneta")
    passenger = Persona("civil", v.x, v.y)
    passenger.salud = 37
    v.pasajeros = [passenger]
    v.con_chofer = True
    p.chofer = {"veh": v, "propio": False, "estado": "marcha", "nombre": "Test driver"}
    p.gps = {"nombre": v.nombre, "cosa": v, "x": v.x, "y": v.y}
    p.cfg["piloto_gps"] = True
    before = p.j.dinero
    app.inyectar(pygame.K_SPACE)
    assert p.j.veh is None and p.chofer is None and p.gps is None and not p.piloto_completo()
    assert passenger in p.personas and not passenger.muerto and passenger.salud == 37
    assert p.mundo.transitable(passenger.x, passenger.y) and not v.pasajeros
    assert p.personas.count(passenger) == 1 and p.j.dinero == before + REFERENCE_EUROS["furgoneta"]

# Regression group: nov28_conversion_transit_tests.py
def test_vehicle_conversion_space_covers_every_public_trip_mode_once(app):
    from juego.pantallas import Viaje
    from juego.vehicle_values import REFERENCE_EUROS
    modes = [
        ({}, "taxi"), ({"autobus": True}, "autobus"),
        ({"medio": "tren"}, "tren"), ({"medio": "tranvia"}, "tranvia"),
        ({"medio": "avion"}, "avion_pasajeros"), ({"medio": "avioneta"}, "avioneta"),
        ({"vuelo": True}, "helicoptero"),
    ]
    for arguments, model in modes:
        p = fresh(app)
        p.cfg["cheat_convertir_vehiculo"] = True
        arrived = []
        ride = Viaje(app, 40, lambda: arrived.append("safe arrival"), destino="Test", **arguments)
        app.abrir(ride)
        before = p.j.dinero
        app.evento_tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0))
        assert ride.hecho and ride not in app.pila and app.pila[-1] is p
        assert arrived == ["safe arrival"]
        assert p.j.dinero == before + REFERENCE_EUROS[model]
        assert p.j.stats["vehiculos_convertidos"] == 1
        assert pygame.K_SPACE not in app.teclas
        ride.actualizar(100)
        ride.cerrado()
        ride.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0))
        assert arrived == ["safe arrival"] and p.j.dinero == before + REFERENCE_EUROS[model]


def test_vehicle_conversion_public_trip_off_online_and_pending_keep_original_controls(app):
    from juego.pantallas import Viaje
    for state in ("off", "online", "pending"):
        p = fresh(app)
        p.cfg["cheat_convertir_vehiculo"] = state != "off"
        original_online = p.online_activo
        original_link = app.enlace
        arrived = []
        try:
            if state == "online":
                p.online_activo = lambda: True
            elif state == "pending":
                app.enlace = object()
            ride = Viaje(app, 40, lambda: arrived.append(1), medio="tren")
            app.abrir(ride)
            before = p.j.dinero
            app.evento_tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0))
            assert not ride.hecho and app.pila[-1] is ride
            assert p.j.dinero == before and not arrived
            app.evento_tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0))
            assert ride.hecho and arrived == [1] and p.j.dinero == before
        finally:
            p.online_activo = original_online
            app.enlace = original_link


def test_vehicle_conversion_cannot_sell_finished_or_background_passenger_trip(app):
    from juego.pantallas import Viaje
    p = fresh(app)
    p.cfg["cheat_convertir_vehiculo"] = True
    first_arrivals, second_arrivals = [], []
    first = Viaje(app, 40, lambda: first_arrivals.append(1), medio="avion")
    second = Viaje(app, 40, lambda: second_arrivals.append(1))
    app.abrir(first)
    app.abrir(second)
    before = p.j.dinero
    key = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0)
    first.tecla(key)
    assert p.j.dinero == before and not first.hecho and not first_arrivals
    second._fin()
    first._fin()
    first.tecla(key)
    assert p.j.dinero == before and first_arrivals == [1] and second_arrivals == [1]


def test_vehicle_conversion_public_tram_removes_only_boarded_vehicle_and_uses_next_stop(app):
    from juego import menus_lugares
    from juego.pantallas import LineaTranvia
    from juego.vehicle_values import REFERENCE_EUROS
    p = fresh(app)
    p.cfg["cheat_convertir_vehiculo"] = True
    p.cfg["viajes_trayecto"] = True
    previous = getattr(app, "viajes_en_pruebas", False)
    app.viajes_en_pruebas = True
    try:
        stops = p.mundo.linea_tranvia()
        assert len(stops) >= 2
        menus_lugares.tranvia(p, stops[0])
        menu = app.pila[-1]
        menu.opciones[0].accion()
        ride = app.pila[-1]
        assert isinstance(ride, LineaTranvia)
        destination = ride.paradas[ride.i]
        boarded = [tram for tram in p.tranvias if tram["a_bordo"]]
        others = [tram for tram in p.tranvias if not tram["a_bordo"]]
        assert len(boarded) == 1
        before = p.j.dinero
        app.evento_tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0))
        assert ride.hecho and ride not in app.pila and app.pila[-1] is p
        assert p.j.dinero == before + REFERENCE_EUROS["tranvia"]
        assert (p.j.x, p.j.y) == (destination.x, destination.y)
        assert all(any(tram is remaining for remaining in p.tranvias) for tram in others)
        assert all(not any(tram is remaining for remaining in p.tranvias) for tram in boarded)
        assert p.j.stats["tranvias"] == 1 and p.j.stats["vehiculos_convertidos"] == 1
        assert pygame.K_SPACE not in app.teclas
        ride.actualizar(100)
        ride.cerrado()
        assert p.j.dinero == before + REFERENCE_EUROS["tranvia"]
    finally:
        app.viajes_en_pruebas = previous

# Regression group: nov28_vehicle_building_tests.py
from juego import vehicle_buildings as building_access


def building_setup(app, kind="casa", model="helicoptero", enabled=True):
    p = fresh(app)
    app.vuelo_en_pruebas = True
    p.cfg["vuelo_real"] = True
    p.cfg["horarios_locales"] = False
    p.cfg[building_access.OPTION] = enabled
    place = next(l for l in p.mundo.lugares.values()
                 if l.tipo == kind and not p.misiones_en_lugar(l.id))
    if kind == "casa":
        p.j.propiedades.append(place.id)
    p.j.x, p.j.y = place.x, place.y
    v = Vehiculo(p.modelos[model], place.x, place.y)
    p.vehiculos.append(v)
    p._subir(v, False, callar=True)
    v.vel = 27.0
    if v.modelo.get("vuela"):
        v.fase, v.alt, v.queroseno = "vuelo", 180.0, 63.0
    p.gps = None
    assert p.lugar_al_alcance() is place
    return p, place, v


def building_choose(app, prefix):
    menu = app.pila[-1]
    menu.i = next(i for i, option in enumerate(menu.opciones) if option.texto.startswith(prefix))
    app.inyectar(pygame.K_RETURN)


def test_vehicle_building_default_off_and_online_keep_original_entry_guards(app):
    for boundary in ("off", "server", "friend", "pending"):
        p, place, v = building_setup(app, enabled=boundary != "off")
        online, link = p.online_activo, app.enlace
        try:
            p.en_servidor = boundary == "server"
            if boundary == "friend":
                p.online_activo = lambda: True
            if boundary == "pending":
                app.enlace = object()
            assert not building_access.allowed(p, place)
            # Use the same menu dispatch without starting any network session.
            menus_juego.lugar(p, place)
            assert app.pila[-1] is p and p.j.veh is v
            assert (v.fase, v.alt, v.vel) == ("vuelo", 180.0, 27.0)
        finally:
            p.en_servidor, p.online_activo, app.enlace = False, online, link


def test_vehicle_building_actual_enter_rooms_escape_preserve_aircraft_and_passengers(app):
    from juego.sistemas import Interior
    p, place, v = building_setup(app)
    passenger = Persona("civil", v.x, v.y)
    v.pasajeros = [passenger]
    original = (v.x, v.y, v.vel, v.fase, v.alt, v.queroseno, p.t)
    app.inyectar(pygame.K_RETURN)
    assert app.pila[-1] is not p and p.j.veh is v
    building_choose(app, "Recorrer la casa por dentro")
    assert isinstance(app.pila[-1], Interior)
    app.inyectar(pygame.K_RIGHT)
    for _ in range(12):
        app.paso(.1)
    assert original == (v.x, v.y, v.vel, v.fase, v.alt, v.queroseno, p.t)
    assert v.pasajeros == [passenger] and p.j.veh is v
    app.inyectar(pygame.K_ESCAPE)
    app.inyectar(pygame.K_ESCAPE)
    assert app.pila[-1] is p and p.j.veh is v
    assert v.pasajeros[0] is passenger and v in p.vehiculos
    assert (v.fase, v.alt, v.vel) == ("vuelo", 180.0, 27.0)


def test_vehicle_building_home_rest_works_without_landing_or_dismount(app):
    p, place, v = building_setup(app)
    p.j.salud = 30
    before = p.dia * 1440 + p.reloj
    app.inyectar(pygame.K_RETURN)
    building_choose(app, "Descansar ocho horas")
    assert p.j.salud == p.j.salud_max and p.dia * 1440 + p.reloj > before
    assert p.j.veh is v and (v.fase, v.alt, v.vel) == ("vuelo", 180.0, 27.0)


def test_vehicle_building_moving_land_water_and_air_can_use_shops(app):
    p = fresh(app)
    boat = next(m["id"] for m in p.datos["vehiculos"] if m.get("barco"))
    for model in ("utilitario", boat, "helicoptero"):
        p, place, v = building_setup(app, kind="tienda", model=model)
        app.inyectar(pygame.K_RETURN)
        assert app.pila[-1] is not p and p.j.veh is v
        assert getattr(p, "_local", None) is place
        app.inyectar(pygame.K_ESCAPE)
        assert app.pila[-1] is p and p.j.veh is v and v.vel == 27


def test_vehicle_building_airborne_airfield_refuel_and_hangar_menu(app):
    p, place, v = building_setup(app, kind="helipuerto")
    p.cfg["vuelo_combustible"] = True
    app.inyectar(pygame.K_RETURN)
    assert any(o.texto.startswith("Hangar:") for o in app.pila[-1].opciones)
    before = p.j.dinero
    building_choose(app, "Repostar:")
    assert v.queroseno == 100 and p.j.dinero < before
    assert p.j.veh is v and (v.fase, v.alt) == ("vuelo", 180.0)
    building_choose(app, "Hangar:")
    assert app.pila[-1] is not p and p.j.veh is v


def test_vehicle_building_explicit_hangar_storage_does_not_restore_vehicle(app):
    p, place, v = building_setup(app, kind="helipuerto")
    assert p.hangar_contratar(place, False)
    app.inyectar(pygame.K_RETURN)
    assert p.hangar_guardar(place, v)
    assert p.j.veh is None and v not in p.vehiculos
    while app.pila[-1] is not p:
        app.inyectar(pygame.K_ESCAPE)
    assert p.j.veh is None and len(p.hangar(place)["naves"]) == 1
    assert p.mundo.transitable(p.j.x, p.j.y)


def test_vehicle_building_save_reload_retains_eligible_airborne_vehicle_state(app):
    p, place, v = building_setup(app)
    p.hacer_mio(v, callar=True)
    app.inyectar(pygame.K_RETURN)
    saved = copy.deepcopy(p.a_dict())
    assert saved["veh"]["building_motion"] == {"vel": 27.0, "fase": "vuelo", "alt": 180.0, "queroseno": 63.0}
    app.empezar_partida(saved)
    loaded = app.partida
    vv = loaded.j.veh
    assert vv is not None and vv.modelo["id"] == v.modelo["id"]
    assert (vv.fase, vv.alt, vv.vel, vv.queroseno) == ("vuelo", 180.0, 27.0, 63.0)
    assert sum(item is vv for item in loaded.vehiculos) == 1 and loaded.es_mio(vv)


def test_vehicle_building_original_save_eligibility_and_invalid_data_stay_safe(app):
    p, place, v = building_setup(app)
    assert "building_motion" not in p.a_dict()["veh"]
    app.inyectar(pygame.K_RETURN)
    v.tag = "mission_borrowed"
    assert "veh" not in p.a_dict()
    v.tag = None
    bad = {"building_motion": {"fase": "vuelo", "alt": float("nan"), "queroseno": 40, "vel": 20}}
    before = (v.fase, v.alt, v.vel, v.queroseno)
    building_access.restore_occupied(p, v, bad)
    assert before == (v.fase, v.alt, v.vel, v.queroseno)


def test_vehicle_building_conversion_after_exit_never_resurrects_occupied_vehicle(app):
    p, place, v = building_setup(app)
    p.cfg["cheat_convertir_vehiculo"] = True
    app.inyectar(pygame.K_RETURN)
    app.inyectar(pygame.K_ESCAPE)
    app.inyectar(pygame.K_SPACE)
    assert v.muerto and v not in p.vehiculos and p.j.veh is None
    menus_juego.lugar(p, place)
    app.inyectar(pygame.K_ESCAPE)
    assert p.j.veh is None and v not in p.vehiculos and "veh" not in p.a_dict()


def test_vehicle_building_ownership_and_outdoor_transport_rules_are_preserved(app):
    p, place, v = building_setup(app)
    p.j.propiedades.remove(place.id)
    app.inyectar(pygame.K_RETURN)
    assert not any(o.texto.startswith("Recorrer la casa") for o in app.pila[-1].opciones)
    assert any(o.texto.startswith("Comprar por") for o in app.pila[-1].opciones)
    for place in p.lugares.values():
        if place.tipo in ("salida", "carrera", "estacion", "embarcadero", "tranvia", "tren"):
            assert not building_access.allowed(p, place)


def test_vehicle_building_saved_motion_survives_option_off_but_never_online(app):
    p, place, v = building_setup(app)
    app.inyectar(pygame.K_RETURN)
    saved = copy.deepcopy(p.a_dict())
    p.cfg[building_access.OPTION] = False
    app.empezar_partida(saved)
    p = app.partida
    assert not p.cfg[building_access.OPTION]
    again = copy.deepcopy(p.a_dict())
    assert again["veh"]["building_motion"] == saved["veh"]["building_motion"]
    app.empezar_partida(again)
    p, v = app.partida, app.partida.j.veh
    assert (v.fase, v.alt, v.queroseno, v.vel) == ("vuelo", 180.0, 63.0, 27.0)
    assert not building_access.allowed(p, place)
    data = {"building_motion": {"fase": "vuelo", "alt": 85.0, "queroseno": 41.0, "vel": 19.0}}
    p.cfg[building_access.OPTION] = False
    building_access.restore_occupied(p, v, data)
    assert (v.fase, v.alt, v.queroseno, v.vel) == ("vuelo", 85.0, 41.0, 19.0)
    assert not building_access.allowed(p, place)
    online, link = p.online_activo, app.enlace
    try:
        for boundary in ("server", "friend", "pending"):
            v.fase, v.alt, v.queroseno, v.vel = "tierra", 0.0, 100.0, 0.0
            p.en_servidor = boundary == "server"
            p.online_activo = lambda: boundary == "friend"
            app.enlace = object() if boundary == "pending" else None
            building_access.restore_occupied(p, v, data)
            assert (v.fase, v.alt, v.queroseno, v.vel) == ("tierra", 0.0, 100.0, 0.0)
            blocked_save = {"veh": {"modelo": v.modelo["id"]}}
            building_access.save_occupied(p, blocked_save)
            assert "building_motion" not in blocked_save["veh"]
    finally:
        p.en_servidor, p.online_activo, app.enlace = False, online, link

# Regression group: nov28_pickup_height_water_tests.py
def pickup_remote_frame(app, p):
    """Observed real app tick, with distant money and ammo as bounded fixtures."""
    p.objetos = []
    p.t_poblar = 1e9
    p.cfg["cheat_recoger"] = True
    p.cfg["invulnerable"] = True
    gun = next(a["id"] for a in p.datos["armas"] if a["tipo"] == "fuego")
    p.dar_arma(gun)
    money = Objeto("dinero", "remote matrix money", 5, 5)
    money.valor = 127
    ammo = Objeto("municion", "remote matrix ammunition", 5, 5)
    ammo.arma, ammo.valor = gun, 23
    p.objetos.extend((money, ammo))
    assert money.dist(*p.pos()) > 100
    before_cash = p.j.dinero
    before_ammo = sum(p.j.armas.get(gun, {}).get(key, 0) for key in ("cargador", "reserva"))
    app.paso(.04)
    assert money.recogido and ammo.recogido and money not in p.objetos and ammo not in p.objetos
    assert p.j.dinero == before_cash + 127
    assert sum(p.j.armas[gun][key] for key in ("cargador", "reserva")) == before_ammo + 23
    app.paso(.04)
    assert p.j.dinero == before_cash + 127
    assert sum(p.j.armas[gun][key] for key in ("cargador", "reserva")) == before_ammo + 23


def test_auto_pickup_actual_frames_preserve_high_aircraft_and_virtual_car(app):
    for model in ("helicoptero", "avioneta", "helicoptero_noticias", "helicoptero_medico", "utilitario"):
        p = fresh(app)
        app.vuelo_en_pruebas = True
        p.cfg["vuelo_real"] = True
        p.j.x, p.j.y = p.mundo.punto_libre(p.mundo.ancho / 2, p.mundo.alto / 2)
        v = p.crear_vehiculo(model, *p.pos(), 0, "aparcado")
        p._subir(v, False, callar=True)
        if model == "utilitario":
            p.cfg["cheat_volar"] = True
            p.cheat_sync_flight()
        v.alt, v.fase, v.vel = 800.0, "vuelo", 5.0
        assert p.vuelo_real() and v.modelo.get("vuela")
        pickup_remote_frame(app, p)
        assert p.j.veh is v and v in p.vehiculos and not v.muerto
        assert v.alt > 750 and v.fase == "vuelo"
        if model == "utilitario":
            assert v._cheat_ground_model["id"] == "utilitario"


def test_auto_pickup_actual_sea_frames_keep_occupied_boat(app):
    p = fresh(app)
    sea = next(m for m in p.mapas.values() if m.tipo == "mar")
    p.cambiar_mapa(sea.id, *sea.punto_libre(sea.ancho / 2, sea.alto / 2))
    v = p.crear_vehiculo("yate", *p.pos(), 0, "aparcado")
    p._subir(v, False, callar=True)
    v.vel = 4.0
    pickup_remote_frame(app, p)
    assert p.mundo is sea and p.j.veh is v and not p.nadando
    assert v in p.vehiculos and not v.muerto


def test_auto_pickup_actual_underwater_frames_keep_real_diving_state(app):
    p = fresh(app)
    sea = next(m for m in p.mapas.values() if m.tipo == "mar")
    p.cambiar_mapa(sea.id, *sea.punto_libre(sea.ancho / 2, sea.alto / 2))
    p.empezar_a_nadar()
    app.inyectar(pygame.K_x)
    assert p.nadando and p.buceando and p.j.veh is None
    air = p.aire
    pickup_remote_frame(app, p)
    assert p.nadando and p.buceando and p.j.veh is None and p.mundo is sea
    assert p.aire < air and p.agua_canal is not None


def test_every_cheat_is_suspended_online_without_changing_saved_preferences(app):
    from types import SimpleNamespace
    from juego.cheats import Cheats
    p = fresh(app)
    for key, *_ in OPTIONS:
        p.cfg[key] = True
    p.cfg["invulnerable"] = True
    keys = [row[0] for row in OPTIONS] + ["invulnerable"]
    assert all(p.cheat_on(key) for key in keys)
    link, red = app.enlace, p.red
    try:
        for boundary in ("server", "friend", "pending"):
            p.en_servidor = boundary == "server"
            p.red = SimpleNamespace(conectado=True) if boundary == "friend" else None
            app.enlace = object() if boundary == "pending" else None
            assert not any(p.cheat_on(key) for key in keys)
            assert all(p.cfg[key] is True for key in keys)
        p.en_servidor, p.red, app.enlace = False, red, link
        assert all(p.cheat_on(key) for key in keys)
        # Same guard is used before Online.online_iniciar has assigned red.
        partial = p.__class__.__new__(p.__class__)
        partial.app, partial.cfg = app, p.cfg
        assert Cheats.cheat_on(partial, keys[0])
        app.enlace = object()
        assert not Cheats.cheat_on(partial, keys[0])
    finally:
        p.en_servidor, p.red, app.enlace = False, red, link


def test_auto_pickup_friends_and_pending_preserve_remote_items_until_local(app):
    from types import SimpleNamespace
    for boundary in ("friend", "pending"):
        p = fresh(app)
        p.cfg["cheat_recoger"] = True
        item = Objeto("dinero", "local-only pickup", p.j.x + 1000, p.j.y + 1000)
        item.valor = 321
        p.objetos.append(item)
        before = p.j.dinero
        red, link = p.red, app.enlace
        try:
            p.red = SimpleNamespace(conectado=True) if boundary == "friend" else None
            app.enlace = object() if boundary == "pending" else None
            p.cheat_collect()
            assert item in p.objetos and not getattr(item, "recogido", False) and p.j.dinero == before
            assert p.cfg["cheat_recoger"] is True
        finally:
            p.red, app.enlace = red, link
        p.cheat_collect()
        assert item not in p.objetos and item.recogido and p.j.dinero == before + 321
        p.cheat_collect()
        assert p.j.dinero == before + 321

# Regression group: nov28_mounted_weapon_tests.py
def mounted_setup(app, model="utilitario", enabled=True):
    p = fresh(app)
    p.cfg["cheat_armas_vehiculo"] = enabled
    p.cfg["invulnerable"] = True
    p.t_poblar = 1e9
    if p.modelos[model].get("barco"):
        sea = next(m for m in p.mapas.values() if m.tipo == "mar")
        p.cambiar_mapa(sea.id, *sea.punto_libre(sea.ancho / 2, sea.alto / 2))
    v = p.crear_vehiculo(model, *p.pos(), 0, "aparcado")
    p._subir(v, False, callar=True)
    if v.modelo.get("vuela"):
        app.vuelo_en_pruebas = True
        p.cfg["vuelo_real"] = True
        p.vuelo_prep(v)
        v.fase, v.alt = "vuelo", 200.0
    p.objetos = []
    return p, v


def test_mounted_weapons_default_off_preserves_melee_restriction_and_acquisition(app):
    from juego import combate
    p, v = mounted_setup(app, enabled=False)
    melee = next(a for a in p.armas_d.values() if a["tipo"] == "cuerpo" and a["id"] != "punos")
    p.dar_arma(melee["id"])
    target = enemy(p, distance=0)
    p.objetivo = target
    before = target.salud
    app.inyectar(pygame.K_LCTRL)
    assert target.salud == before and p.j.veh is v
    p.cfg["cheat_armas_vehiculo"] = True
    p.j.t_ataque = 0
    original = combate.random.random
    try:
        combate.random.random = lambda: 0.0  # isolate hit probability, not combat callbacks
        app.inyectar(pygame.K_LCTRL)
        assert target.salud < before and p.j.veh is v
        target.salud, target.muerto = before, False
        del p.j.armas[melee["id"]]
        p.j.t_ataque = 0
        app.inyectar(pygame.K_LCTRL)
        assert target.salud == before and melee["id"] not in p.j.armas
    finally:
        combate.random.random = original


def test_all_acquired_stock_weapons_use_real_control_path_from_land_water_and_air(app):
    from juego import combate
    original = combate.random.random
    try:
        combate.random.random = lambda: 0.0
        for model in ("utilitario", "moto", "yate", "helicoptero", "helicoptero_noticias", "helicoptero_medico"):
            p, v = mounted_setup(app, model)
            target = enemy(p, distance=0)
            target.x, target.y = p.pos()
            target.salud = 1000000.0
            p.objetivo = target
            exercised = set()
            for weapon in list(p.armas_d.values()):
                if (weapon.get("_cheat_fire_tool") or weapon.get("_cheat_player_mine")
                        or weapon["tipo"] not in ("cuerpo", "fuego", "explosivo")):
                    continue
                ident = weapon["id"]
                p.dar_arma(ident, 10)
                p.j.arma, p.j.t_ataque = ident, 0
                before_health = target.salud
                before_ammo = sum(p.j.armas[ident][k] for k in ("cargador", "reserva"))
                before_explosions = len(p.explosiones)
                app.inyectar(pygame.K_RCTRL)
                assert p.j.veh is v and v in p.vehiculos and not v.muerto
                if weapon["tipo"] == "explosivo":
                    assert len(p.explosiones) == before_explosions + 1
                    assert p.explosiones[-1]["arma"] == ident
                else:
                    assert target.salud < before_health, (model, ident)
                if weapon["tipo"] in ("fuego", "explosivo"):
                    assert sum(p.j.armas[ident][k] for k in ("cargador", "reserva")) == before_ammo - 1
                exercised.add(weapon["tipo"])
            assert exercised == {"cuerpo", "fuego", "explosivo"}
    finally:
        combate.random.random = original


def test_mounted_automatic_control_holds_fire_and_space_conversion_stays_separate(app):
    from juego.vehicle_conversion import quote
    for model in ("utilitario", "yate", "helicoptero"):
        p, v = mounted_setup(app, model, enabled=False)
        weapon = next(a for a in p.armas_d.values() if a["tipo"] == "fuego" and a.get("automatica") and not a.get("_cheat_fire_tool"))
        ident = weapon["id"]
        p.dar_arma(ident, 100)
        p.j.armas[ident]["cargador"] = max(20, int(weapon.get("cargador", 20)))
        before = p.j.armas[ident]["cargador"]
        app.inyectar(pygame.K_LCTRL, soltar=False)
        for _ in range(12):
            app.paso(.05)
        assert p.j.armas[ident]["cargador"] < before - 1  # original held-Control path remains
        p.cfg["cheat_armas_vehiculo"] = True
        calls = []
        attack = p.atacar
        def observed_attack():
            calls.append(p.j.t_ataque)
            return attack()
        p.atacar = observed_attack
        before_on = p.j.armas[ident]["cargador"]
        for _ in range(12):
            app.paso(.05)
        assert p.j.armas[ident]["cargador"] < before_on
        assert len(calls) == 12  # exactly one repeating owner, never two per frame
        p.atacar = attack
        assert p.j.veh is v
        p.cfg["cheat_convertir_vehiculo"] = True
        expected, money = quote(p, v), p.j.dinero
        ammunition = sum(p.j.armas[ident][k] for k in ("cargador", "reserva"))
        app.inyectar(pygame.K_SPACE, soltar=False)
        assert p.j.veh is None and v.muerto and p.j.dinero == money + expected
        assert pygame.K_SPACE not in app.teclas
        for _ in range(12):
            app.paso(.05)
        assert sum(p.j.armas[ident][k] for k in ("cargador", "reserva")) == ammunition
        assert p.j.dinero == money + expected

# Regression group: nov28_fire_tool_tests.py
# Append-only contribution fragment: helpers use central test_cheats imports.
from contextlib import contextmanager


@contextmanager
def _fire_tool_effects():
    from juego import world_fire
    names = ("ignite", "burn_vehicle", "extinguish", "extinguish_vehicle")
    originals = {name: getattr(world_fire, name) for name in names}
    calls = []
    try:
        for name in names:
            setattr(world_fire, name, lambda *args, _name=name, **kw: calls.append((_name, args, kw)))
        yield calls
    finally:
        for name, value in originals.items():
            setattr(world_fire, name, value)


def test_fire_tools_registry_preserves_shared_assets_mod_ids_and_saved_inventory(app):
    from types import SimpleNamespace
    from juego.fire_weapons import ensure_definitions, is_tool
    from juego.combate import ficha_arma
    from juego.partida import Partida
    original = copy.deepcopy(app.datos["armas"])
    p = fresh(app)
    assert app.datos["armas"] == original
    assert p.datos is not app.datos and p.datos["armas"] is not app.datos["armas"]
    assert all(is_tool(p.armas_d[key]) and key not in p.j.armas for key in ("lanzallamas", "extintor"))
    for key in ("lanzallamas", "extintor"):
        info = ficha_arma(p.armas_d[key])
        assert "Daño" in info and "Cadencia" in info
    p.dar_arma("lanzallamas", 17)
    p.dar_arma("extintor", 23)
    expected = copy.deepcopy(p.j.armas)
    saved = copy.deepcopy(p.a_dict())
    p.cfg["cheat_armas_incendio"] = False
    restored = Partida(app, saved)
    assert restored.j.armas == expected and restored.j.arma == "extintor"
    shared_weapons = app.datos["armas"]
    original_link = app.enlace
    try:
        app.enlace = object()  # The real constructor sees a pending server before en_servidor is initialized.
        pending = Partida(app)
        assert set(pending.armas_d) == {a["id"] for a in original}
        assert pending.datos["armas"] is shared_weapons and app.datos["armas"] == original
        assert not ensure_definitions(pending)
        app.enlace = None
        pending.en_servidor = True
        assert not ensure_definitions(pending) and pending.datos["armas"] is shared_weapons
    finally:
        app.enlace = original_link
    # A later ordinary local load keeps the acquired tools and exact ammunition even with the option off.
    restored = Partida(app, saved)
    assert restored.j.armas == expected and restored.j.arma == "extintor"
    assert all(is_tool(restored.armas_d[key]) for key in ("lanzallamas", "extintor"))
    assert app.datos["armas"] is shared_weapons and app.datos["armas"] == original
    custom = {"id": "lanzallamas", "nombre": "Existing mod weapon", "tipo": "cuerpo"}
    holder = SimpleNamespace(app=app, datos={"armas": [custom]})
    ensure_definitions(holder)
    assert holder.datos["armas"][0] is custom
    assert sum(a["id"] == "lanzallamas" for a in holder.datos["armas"]) == 1
    assert not is_tool(custom) and app.datos["armas"] == original


def test_fire_tools_gun_shop_purchase_refill_and_stale_option_guard(app):
    from juego import menus_juego
    p = fresh(app)
    shop = next(l for l in p.mundo.lugares.values() if l.tipo == "armeria")
    menus_juego._armeria(p, shop)
    menu = app.pila[-1]
    assert not any("Lanzallamas" in o.texto or "Extintor" in o.texto for o in menu.opciones)
    app.cerrar(menu)
    p.cfg["cheat_armas_incendio"] = True
    menus_juego._armeria(p, shop)
    menu = app.pila[-1]
    purchase = next(o for o in menu.opciones if o.texto.startswith("Lanzallamas:"))
    before = p.j.dinero
    p.cfg["cheat_armas_incendio"] = False
    purchase.accion()
    assert p.j.dinero == before and "lanzallamas" not in p.j.armas
    p.cfg["cheat_armas_incendio"] = True
    purchase.accion()
    assert p.j.dinero < before and p.j.armas["lanzallamas"] == {"cargador": 100, "reserva": 100}
    refill = next(o for o in menu.opciones if "Munición para Lanzallamas" in o.texto)
    before = p.j.dinero
    refill.accion()
    assert p.j.dinero < before and p.j.armas["lanzallamas"]["reserva"] == 200
    assert not any("Silenciador para Lanzallamas" in o.texto or "Cargador ampliado para Lanzallamas" in o.texto for o in menu.opciones)
    # A callback captured locally may not charge after a connection starts.
    app.enlace = object()
    try:
        before = (p.j.dinero, copy.deepcopy(p.j.armas))
        refill.accion()
        assert (p.j.dinero, p.j.armas) == before
    finally:
        app.enlace = None


def test_fire_tools_on_foot_ammo_reload_infinity_and_held_space(app):
    p = fresh(app)
    p.cfg["cheat_armas_incendio"] = True
    p.dar_arma("lanzallamas")
    ammo = p.j.armas["lanzallamas"]
    ammo.update(cargador=1, reserva=2)
    with _fire_tool_effects() as calls:
        p.atacar()
        assert ammo == {"cargador": 0, "reserva": 2} and len(calls) == 4
        p.j.t_ataque = 0
        p.atacar()
        assert ammo == {"cargador": 2, "reserva": 0} and len(calls) == 4
        p.j.t_ataque = 0
        p.atacar()
        assert ammo["cargador"] == 1 and len(calls) == 8
        ammo.update(cargador=0, reserva=0)
        p.cfg["cheat_municion"] = True
        p.j.t_ataque = 0
        p.atacar()
        assert ammo == {"cargador": 0, "reserva": 0} and len(calls) == 12
        p.cfg["cheat_municion"] = False
        ammo.update(cargador=20, reserva=0)
        p.j.t_ataque = 0
        app.teclas.add(pygame.K_SPACE)
        try:
            for _ in range(10):
                app.paso(0.05)
                app.mez.render(128)
        finally:
            app.teclas.discard(pygame.K_SPACE)
        assert ammo["cargador"] <= 18
        saved = ammo["cargador"]
        app.paso(0.3)
        assert ammo["cargador"] == saved


def test_fire_tools_blocked_modes_never_consume_ammo_or_fall_through_to_bullets(app):
    from types import SimpleNamespace
    for ident in ("lanzallamas", "extintor"):
        for mode in ("off", "server", "friends", "pending", "mounted_off", "fists_only"):
            p = fresh(app)
            p.cfg["cheat_armas_incendio"] = True
            p.dar_arma(ident)
            victim = enemy(p, distance=5)
            p.objetivo = victim
            if mode == "off":
                p.cfg["cheat_armas_incendio"] = False
            elif mode == "server":
                p.en_servidor = True
            elif mode == "friends":
                p.red = SimpleNamespace(conectado=True)
            elif mode == "pending":
                app.enlace = object()
            elif mode == "mounted_off":
                p.j.veh = car(p)
            else:
                p.mision = {"def": {"solo_punos": True}}
            before = (copy.deepcopy(p.j.armas), victim.salud, p.j.dinero)
            try:
                with _fire_tool_effects() as calls:
                    p.atacar()
                    assert not calls and (p.j.armas, victim.salud, p.j.dinero) == before
            finally:
                app.enlace = None
                p.red = None
                p.en_servidor = False


def test_fire_tools_air_streams_obey_true_height_and_exact_aircraft_target(app):
    p = fresh(app)
    app.vuelo_en_pruebas = True
    p.cfg["vuelo_real"] = True
    p.cfg["cheat_armas_incendio"] = p.cfg["cheat_armas_vehiculo"] = True
    model = p.modelos["helicoptero"]
    own = Vehiculo(model, p.j.x, p.j.y)
    other = Vehiculo(model, p.j.x + 5, p.j.y)
    p.vehiculos.extend((own, other))
    for v in (own, other):
        p.vuelo_prep(v)
        v.fase, v.alt = "vuelo", 100
    p.j.veh = own
    p.dar_arma("lanzallamas")
    with _fire_tool_effects() as calls:
        p.atacar()
        assert calls == []  # ground is outside a12m stream's reach
        p.objetivo = other
        p.j.t_ataque = 0
        p.atacar()
        assert len(calls) == 1 and calls[0][0] == "burn_vehicle" and calls[0][1][1] is other
        other.alt = 120
        p.j.t_ataque = 0
        p.atacar()
        assert len(calls) == 1
        p.dar_arma("extintor")
        other.alt = 100
        p.j.t_ataque = 0
        p.atacar()
        assert [c[0] for c in calls[1:]] == ["extinguish_vehicle", "extinguish_vehicle"]
        assert calls[1][1][1] is own and calls[2][1][1] is other
        # Simplified flight uses the game's35m source altitude even without a
        # phase/alt marker; a nearby police helicopter at40m remains reachable.
        p.cfg["vuelo_real"] = False
        own.fase, own.alt = "tierra", 0
        p.j.arma = "lanzallamas"
        p.objetivo = None
        p.j.t_ataque = 0
        p.atacar()
        assert len(calls) == 3
        other.alt = 40
        p.objetivo = other
        p.j.t_ataque = 0
        p.atacar()
        assert len(calls) == 4 and calls[-1][0] == "burn_vehicle" and calls[-1][1][1] is other


def test_fire_tools_suppression_has_no_damage_and_network_state_retains_inventory(app):
    p = fresh(app)
    p.cfg["cheat_armas_incendio"] = True
    p.dar_arma("extintor", 10)
    victim = enemy(p, distance=5)
    p.objetivo = victim
    before = (victim.salud, p.j.estrellas, p.j.dinero)
    with _fire_tool_effects() as calls:
        p.atacar()
        assert calls and all(c[0] == "extinguish" for c in calls)
        assert (victim.salud, p.j.estrellas, p.j.dinero) == before
    owned = copy.deepcopy(p.j.armas)
    assert p.sv_estado()["ar"] == "punos"
    assert p.j.arma == "extintor" and p.j.armas == owned

# Regression group: nov28_world_fire_tests.py
from juego import world_fire


def fire_setup(app, spread=True):
    p = fresh(app)
    p.cfg[world_fire.OPTION] = spread
    p.cfg[world_fire.WEAPONS] = not spread
    p.cfg["invulnerable"] = True
    return p


def test_world_fire_default_off_and_all_network_boundaries_are_inert(app):
    p = fresh(app)
    assert not world_fire.ignite(p, 100, 100)
    assert not world_fire.dump(p)
    p.cfg[world_fire.OPTION] = p.cfg[world_fire.WEAPONS] = True
    online, link = p.online_activo, app.enlace
    try:
        for boundary in ("server", "friend", "pending"):
            p.en_servidor = boundary == "server"
            p.online_activo = lambda: boundary == "friend"
            app.enlace = object() if boundary == "pending" else None
            assert not world_fire.ignite(p, 100, 100)
            assert world_fire.extinguish(p, 100, 100) == 0
            world_fire.step(p, 1)
            assert not world_fire.dump(p)
    finally:
        p.en_servidor, p.online_activo, app.enlace = False, online, link


def test_world_fire_finite_flames_use_exact_geometry_and_expire_without_spreading(app):
    p = fire_setup(app, spread=False)
    inside, outside = enemy(p), enemy(p)
    inside.x, inside.y, inside.salud = 101, 100, 1000
    outside.x, outside.y, outside.salud = 104, 100, 1000
    assert world_fire.ignite(p, 100, 100, radius=2.5, damage=18, duration=8)
    world_fire.step(p, .5)
    assert inside.salud == 991 and outside.salud == 1000
    state = world_fire._state(p)
    assert not state["cells"] and len(state["flames"]) == 1
    for _ in range(10):
        world_fire.step(p, 1)
    health = inside.salud
    world_fire.step(p, 1)
    assert inside.salud == health and outside.salud == 1000
    assert not state["cells"] and not state["flames"]


def test_world_fire_reaches_far_map_edge_progressively_without_player_proximity(app):
    p = fire_setup(app)
    p.personas = []
    assert world_fire.ignite(p, 12, 12, radius=1, damage=1, duration=1)
    state = world_fire._state(p)
    far = world_fire._index(state, p.mundo.ancho - 1, p.mundo.alto - 1)
    assert str(far) not in state["cells"]
    initial = len(state["cells"])
    world_fire.step(p, 1)
    assert len(state["cells"]) == initial
    for _ in range(2 * (state["cols"] + state["rows"]) + 20):
        world_fire.step(p, 1)
    assert str(far) in state["cells"]
    assert len(state["cells"]) == state["cols"] * state["rows"]
    assert len(state["cells"]) <= 256 * 256
    assert not state["_queue"]


def test_world_fire_save_reload_map_revisit_and_disabled_option_preserve_state(app):
    p = fire_setup(app)
    world_fire.ignite(p, 100, 100, radius=2, damage=4)
    world_fire.step(p, 3)
    old_map = p.mundo.id
    saved_fire = copy.deepcopy(world_fire.dump(p))
    saved = copy.deepcopy(p.a_dict())
    assert saved["world_fires"] == saved_fire
    app.empezar_partida(saved)
    p = app.partida
    assert world_fire.dump(p) == saved_fire
    other = next(m for m in p.mapas.values() if m.id != old_map and m.tipo != "mar")
    p.cambiar_mapa(other.id, 30, 30)
    world_fire.step(p, 1)
    assert world_fire.dump(p)[old_map] == saved_fire[old_map]
    p.cambiar_mapa(old_map, 30, 30)
    p.cfg[world_fire.OPTION] = False
    before = copy.deepcopy(world_fire.dump(p))
    world_fire.step(p, 1)
    assert world_fire.dump(p) == before
    p.cfg[world_fire.OPTION] = True
    world_fire.step(p, 1)
    assert world_fire.dump(p)[old_map]["clock"] > before[old_map]["clock"]


def test_world_fire_suppression_contains_spread_and_explicit_new_ignition_can_restart(app):
    p = fire_setup(app)
    world_fire.ignite(p, 100, 100, radius=6, damage=12)
    world_fire.step(p, 2)
    assert world_fire.extinguish(p, 100, 100, radius=20, power=100) > 0
    state = world_fire._state(p)
    assert not state["cells"] and not state["flames"] and state["_quenched"]
    for _ in range(5):
        world_fire.step(p, 1)
    assert not state["cells"]
    assert world_fire.ignite(p, 100, 100, radius=2, damage=12)
    assert state["cells"]


def test_world_fire_molotov_keeps_original_blast_and_vehicle_explosion_adds_fuel(app):
    p = fire_setup(app)
    q = enemy(p)
    q.x, q.y, q.salud = 100, 100, 1000
    p._estallar({"x": 100, "y": 100, "radio": 6, "dano": 70, "arma": "molotov"})
    assert q.salud == 930
    state = world_fire._state(p)
    assert state["cells"] and max(row[0] for row in state["cells"].values()) == 12
    v = car(p)
    v.x, v.y = 400, 400
    before = len(state["cells"])
    p.explotar(v, atacante={"kind": "gang", "gang": "Fire test gang"})
    assert v.muerto and v not in p.vehiculos and len(state["cells"]) > before
    index = world_fire._index(state, 400, 400)
    assert state["cells"][str(index)][0] == 18
    assert state["cells"][str(index)][3] == {"kind": "gang", "gang": "Fire test gang"}


def test_world_fire_environmental_deaths_do_not_create_player_credit_or_blame(app):
    p = fire_setup(app, spread=False)
    p.cfg["sin_policia"] = False
    p.cfg["cheat_crecer"] = True
    p.j.cheat_bajas = 7
    q = enemy(p, tipo="civil")
    q.x, q.y, q.salud = 100, 100, 10
    stats = p.j.stats["enemigos"]
    points = p.j.puntos_busqueda
    world_fire.ignite(p, 100, 100, radius=2, damage=20, owner=None)
    world_fire.step(p, 1)
    assert q.muerto and p.j.cheat_bajas == 7 and p.j.stats["enemigos"] == stats
    assert p.j.puntos_busqueda == points
    assert not getattr(q, "recibio_ataque_jugador", False) and not getattr(q, "provocado", False)


def test_world_fire_ground_spray_and_damage_do_not_reach_simplified_flight(app):
    p = fire_setup(app, spread=False)
    v = Vehiculo(p.modelos["helicoptero"], 100, 100)
    p.vehiculos.append(v)
    p._subir(v, False, callar=True)
    app.vuelo_en_pruebas = False
    assert p.vuelo_alt() == 35
    before = v.salud
    world_fire.ignite(p, 100, 100, radius=4, damage=100)
    world_fire.step(p, 1)
    assert v.salud == before
    v.ardiendo = 4
    world_fire.extinguish(p, 100, 100, radius=5)
    assert v.ardiendo == 4
    assert world_fire.extinguish_vehicle(p, v) == 1
    assert v.ardiendo == -1 and v.salud == before


def test_world_fire_actual_firefighter_hose_suppresses_without_changing_job_reward(app):
    p = fire_setup(app)
    model = next(m for m in p.datos["vehiculos"] if m.get("trabajo") == "bomberos")
    v = Vehiculo(model, p.j.x, p.j.y)
    p.vehiculos.append(v)
    p._subir(v, False, callar=True)
    app.inyectar(pygame.K_j)
    assert p.trabajo["tipo"] == "bomberos"
    place = p.trabajo["lugar"]
    v.x, v.y, v.vel = place.x, place.y, 0
    world_fire.ignite(p, place.x, place.y, radius=6, damage=12, owner=None)
    before = p.j.stats.get("servicios", 0)
    for _ in range(20):
        p.actualizar_trabajo(.25)
    assert p.j.stats["servicios"] == before + 1 and p.trabajo["hechas"] == 1
    state = world_fire._state(p)
    assert not state["cells"] and not state["flames"]


def test_world_fire_news_records_actual_start_and_full_suppression_once(app):
    from juego import world_news
    p = fire_setup(app)
    p.cfg[world_news.OPTION] = True
    for _ in range(4):
        world_fire.ignite(p, 100, 100, radius=2, damage=12)
    stories = world_news.state(p)["stories"]
    assert sum(story["kind"] == "fire_started" for story in stories) == 1
    assert not any(story["kind"] == "fire_extinguished" for story in stories)
    assert world_fire.extinguish(p, 100, 100, radius=15) > 0
    world_fire.extinguish(p, 100, 100, radius=15)
    stories = world_news.state(p)["stories"]
    assert sum(story["kind"] == "fire_extinguished" for story in stories) == 1


def test_world_fire_police_aircraft_heat_uses_real_fall_then_one_ground_fuel_patch(app):
    p = fire_setup(app)
    p._heli_llega()
    v = p.heli["veh"]
    v.x, v.y, v.salud = 100, 100, 10
    before = (p.j.stats.get("helicopteros", 0), p.j.cargos_helicoptero)
    assert world_fire.burn_vehicle(p, v, damage=18, owner=None)
    world_fire.step(p, 1)
    assert p.heli["estado"] == "cae" and v.muerto
    assert world_fire._state(p) is None
    assert (p.j.stats.get("helicopteros", 0), p.j.cargos_helicoptero) == before
    p._helicoptero(3)
    state = world_fire._state(p)
    assert state and state["cells"] and p.heli is None
    count = len(state["cells"])
    assert not world_fire.vehicle_explosion(p, v, owner=None)
    assert len(state["cells"]) == count


def test_world_fire_service_aircraft_explosion_adds_fuel_without_police_identity(app):
    from juego import air_services
    p = fire_setup(app)
    v = Vehiculo(p.modelos[air_services.MODELS[air_services.NEWS]], 100, 100, ia=air_services.NEWS)
    p.vehiculos.append(v)
    v.salud = 1
    before = p.j.cargos_helicoptero
    p.danar_vehiculo(v, 2, responsable=True, calor=True)
    assert v.muerto and not v.hostil and p.j.cargos_helicoptero == before
    state = world_fire._state(p)
    assert state["cells"] and all(row[3] == "player" for row in state["cells"].values())


def test_world_fire_spreading_option_also_covers_sea_maps_and_boats(app):
    p = fire_setup(app)
    sea = next(m for m in p.mapas.values() if m.tipo == "mar")
    v = Vehiculo(p.modelos["lancha"], 100, 100)
    p.vehiculos.append(v)
    p._subir(v, False, callar=True)
    p.cambiar_mapa(sea.id, 100, 100)
    assert p.mundo is sea
    world_fire.ignite(p, 100, 100, radius=2, damage=1)
    state = world_fire._state(p)
    initial = len(state["cells"])
    for _ in range(5):
        world_fire.step(p, 1)
    assert len(state["cells"]) > initial
    assert all(row[1] is None for row in state["cells"].values())


def test_world_fire_large_mod_map_keeps_initial_flame_radius_exact_before_spread(app):
    p = fire_setup(app)
    original = p.mundo.ancho, p.mundo.alto
    try:
        p.mundo.ancho = p.mundo.alto = 1000000
        outside = enemy(p)
        outside.x, outside.y, outside.salud = 104, 100, 1000
        world_fire.ignite(p, 100, 100, radius=2.5, damage=18)
        assert world_fire._state(p)["size"] > 100
        world_fire.step(p, .5)
        assert outside.salud == 1000
    finally:
        p.mundo.ancho, p.mundo.alto = original


def test_world_fire_attached_flames_are_finite_off_but_continue_to_destruction_on(app):
    for spread in (False, True):
        p = fire_setup(app, spread=spread)
        v = Vehiculo(p.modelos["helicoptero"], p.j.x + 40, p.j.y)
        v.salud = v.salud_max = 500
        v.alt, v.fase = 100, "vuelo"
        p.vehiculos.append(v)
        assert world_fire.burn_vehicle(p, v, damage=18, owner=None, duration=8)
        for _ in range(40):
            world_fire.step(p, 1)
            p.actualizar_vehiculos(1)
        if spread:
            assert v.muerto and v not in p.vehiculos
            assert world_fire._state(p)["cells"]
        else:
            assert not v.muerto and v.salud == 356
            assert not getattr(v, "_world_fire_attached", None)


def test_world_fire_owned_aircraft_attachment_and_motion_survive_save_reload_and_toggle(app):
    p = fire_setup(app)
    # This test must observe damage to the occupied aircraft; no-damage also
    # repairs/protects that exact vehicle through the normal combat handler.
    p.cfg["invulnerable"] = False
    app.vuelo_en_pruebas = True
    p.cfg["vuelo_real"] = True
    v = Vehiculo(p.modelos["helicoptero"], p.j.x, p.j.y)
    p.vehiculos.append(v)
    p._subir(v, False, callar=True)
    p.hacer_mio(v, callar=True)
    v.fase, v.alt, v.vel, v.queroseno = "vuelo", 120, 16, 68
    world_fire.burn_vehicle(p, v, damage=18, owner=None)
    saved = copy.deepcopy(p.a_dict())
    assert saved["veh"]["world_fire"]["persistent"]
    app.empezar_partida(saved)
    p, v = app.partida, app.partida.j.veh
    assert (v.fase, v.alt, v.vel, v.queroseno) == ("vuelo", 120, 16, 68)
    assert v._world_fire_attached["persistent"]
    p.cfg[world_fire.OPTION] = False
    p.cfg[world_fire.WEAPONS] = True
    before = v.salud
    world_fire.step(p, 1)
    assert v.salud == before and v._world_fire_attached["persistent"]
    again = copy.deepcopy(p.a_dict())
    app.empezar_partida(again)
    p, v = app.partida, app.partida.j.veh
    p.cfg[world_fire.OPTION] = True
    world_fire.step(p, 1)
    assert v.salud < before and v._world_fire_attached["persistent"]
    assert world_fire.extinguish_vehicle(p, v) > 0
    assert not getattr(v, "_world_fire_attached", None)


def test_world_fire_storage_keeps_attachment_without_overwriting_paid_hangar_fuel(app):
    p = fire_setup(app)
    place = next(l for l in p.mundo.lugares.values() if l.tipo == "helipuerto")
    assert p.hangar_contratar(place, False)
    v = Vehiculo(p.modelos["helicoptero"], place.x, place.y)
    p.vehiculos.append(v)
    p._subir(v, False, callar=True)
    p.hacer_mio(v, callar=True)
    p.vuelo_prep(v)
    v.queroseno = 68
    world_fire.burn_vehicle(p, v, owner=None)
    assert p.hangar_guardar(place, v)
    stored = p.hangar(place)["naves"][0]
    assert stored["world_fire"]["persistent"] and "motion" not in stored["world_fire"]
    assert p.hangar_repostar(stored)
    restored = p.hangar_sacar(place, stored)
    assert restored.queroseno == 100 and restored.fase == "tierra" and restored.alt == 0
    assert restored._world_fire_attached["persistent"]


def test_world_fire_far_owned_vehicle_storage_transfers_preserve_attachment(app):
    from juego.misvehiculos import tope
    p = fire_setup(app)
    place = next(l for l in p.mundo.lugares.values() if l.tipo == "helipuerto")
    assert p.hangar_contratar(place, False)
    v = Vehiculo(p.modelos["helicoptero"], 100, 100)
    p.vehiculos.append(v)
    p.vuelo_prep(v)
    v.queroseno = 68
    world_fire.burn_vehicle(p, v, owner=None)
    far = p._veh_fuera_dict(v)
    p.quitar_vehiculo(v)
    p.mis_lejos.append(far)
    assert p.mandar_al_hangar(far, place)
    stored = p.hangar(place)["naves"][0]
    assert stored["world_fire"]["persistent"] and "motion" not in stored["world_fire"]
    assert stored["queroseno"] == 68
    p = fire_setup(app)
    house = next(l for l in p.mundo.lugares.values() if l.tipo == "casa" and int(l.get("garaje", 0)) > 0)
    p.j.propiedades = [house.id]
    p.j.garajes[house.id] = []
    v = car(p)
    world_fire.burn_vehicle(p, v, owner=None)
    far = p._veh_fuera_dict(v)
    p.quitar_vehiculo(v)
    far["n"] = 0
    p.mis_lejos = [far] + [dict(far, nombre="Other parked %s" % i, n=i) for i in range(1, tope() + 1)]
    for other in p.mis_lejos[1:]:
        other.pop("world_fire", None)
    p._tope_mis_vehiculos(None, callar=True)
    assert far not in p.mis_lejos
    assert p.j.garajes[house.id][0]["world_fire"]["persistent"]


def test_world_fire_weaker_player_overlap_cannot_claim_stronger_ambient_damage(app):
    from juego.combat_cheats import set_spirit, spirit
    p = fire_setup(app)
    p.cfg["cheat_vampiro_espiritu"] = True
    p.cfg["cheat_crecer"] = True
    p.j.cheat_bajas, p.j.animo = 7, 63
    set_spirit(p, 0)
    q = enemy(p)
    q.x, q.y, q.salud = 100, 100, 1000
    world_fire.ignite(p, 100, 100, radius=2, damage=100, owner=None)
    world_fire.ignite(p, 100, 100, radius=2, damage=1, owner="player")
    v = car(p)
    v.x, v.y, v.salud, v.salud_max = 200, 200, 1000, 1000
    world_fire.burn_vehicle(p, v, damage=100, owner=None)
    world_fire.burn_vehicle(p, v, damage=1, owner="player")
    world_fire.step(p, 1)
    assert q.salud == 900 and v.salud == 900 and spirit(p) == 0
    assert p.j.animo == 63
    assert not getattr(q, "recibio_ataque_jugador", False)
    assert v._world_fire_attached["owner"] == {"kind": "other"}
    state = world_fire._state(p)
    assert all(row[0] == 100 and row[3] == {"kind": "other"} for row in state["cells"].values())


def test_world_fire_real_player_ram_retains_growth_but_direct_impact_has_no_spirit(app):
    from juego.combat_cheats import set_spirit, spirit
    for player_collision in (False, True):
        for level in (10, 100):
            p = fire_setup(app)
            p.cfg["cheat_crecer"] = True
            p.cfg["cheat_vampiro_espiritu"] = p.cfg["cheat_espiritu_letal"] = True
            set_spirit(p, level)
            p.j.animo = 100 - level
            mood_before = p.j.animo
            driven, target = car(p), car(p)
            p._subir(driven, False, callar=True)
            driven.salud = driven.salud_max = 1000
            target.salud = target.salud_max = 1000
            target.ia, target.hostil = "enemigos", True
            passenger = Persona("enemigo", 100, 202)
            passenger.hostil = True
            target.pasajeros = [passenger]
            from juego.targeting import vehicle_threat
            assert vehicle_threat(p, target)
            driven.x, driven.y, target.x, target.y = 100, 100, 100, 102
            driven.rumbo = target.rumbo = 0
            driven.vel, target.vel = (20, 0) if player_collision else (0, 20)
            p.t = 10
            p._choques_jugador(driven)
            assert 0 < target.salud < 1000 and spirit(p) == level
            assert p.j.animo == mood_before
            # Use the same real collision path to start a fatal engine fire.
            p.t += 1
            driven.x, driven.y, target.x, target.y = 100, 100, 100, 102
            driven.vel, target.vel = (20, 0) if player_collision else (0, 20)
            target.salud = 1
            p._choques_jugador(driven)
            assert target.ardiendo >= 0 and target.salud == 0
            assert (getattr(target, "_world_fire_owner", None) == "player") == player_collision
            assert spirit(p) == level and p.j.animo == mood_before
            nearby = enemy(p)
            nearby.x, nearby.y, nearby.salud = target.x, target.y + 1, 40
            p.explotar(target)
            assert passenger.muerto and nearby.muerto and p.j.cheat_bajas == 2 * int(player_collision)
            assert spirit(p) == (min(100, level + 40) if player_collision else level)
            assert p.j.animo == mood_before
            state = world_fire._state(p)
            assert state and state["cells"]
            assert all((row[3] == "player") == player_collision for row in state["cells"].values())

# Regression group: nov28_spirit_combat_tests.py
from juego.combat_cheats import SPIRIT_STAT, set_spirit, spirit


def spirit_setup(app):
    p = fresh(app)
    p.cfg["cheat_vampiro_espiritu"] = True
    set_spirit(p, 0.0)
    p.t_poblar = 1e9
    return p


def test_spirit_actual_enemy_hp_no_overkill_corpse_healing_or_ambient_credit(app):
    p = spirit_setup(app)
    target = enemy(p)
    target.salud = 12.5
    p.j.salud = 37.0
    p.j.animo = 34.0
    health = p.j.salud
    p.danar_persona(target, .125, crecimiento=False)
    assert spirit(p) == .125 and p.j.animo == 34.0
    p.danar_persona(target, 2.125, crecimiento=False)
    assert spirit(p) == 2.25 and target.salud == 10.25 and p.j.salud == health and p.j.animo == 34.0
    p.danar_persona(target, 1000, crecimiento=False)
    assert target.muerto and spirit(p) == 12.5
    p.danar_persona(target, 1000)
    assert spirit(p) == 12.5
    ambient = enemy(p)
    p.danar_persona(ambient, 5, crecimiento=False, responsable=False)
    p.danar_persona(ambient, 5, crecimiento=False, atropello=True)
    assert spirit(p) == 12.5 and p.j.salud == health
    set_spirit(p, 99)
    p.danar_persona(ambient, 5, crecimiento=False)
    assert spirit(p) == 100 and p.j.salud == health and p.j.animo == 34.0


def test_spirit_protects_innocents_friends_and_unrelated_sports_targets(app):
    p = spirit_setup(app)
    p.cfg["cheat_espiritu_letal"] = True
    for kind in ("civil", "aliado", "perro", "deportivo", "inofensivo"):
        q = enemy(p, tipo=kind if kind in ("civil", "aliado", "perro") else "enemigo")
        if kind in ("deportivo", "inofensivo"):
            setattr(q, kind, True)
        set_spirit(p, 100)
        before = q.salud
        p.danar_persona(q, 1, crecimiento=False)
        assert not q.muerto and q.salud >= before - 1 and spirit(p) == 100
        set_spirit(p, 0)
        p.danar_persona(q, 1, crecimiento=False)
        assert spirit(p) == 0
    # A friendly gang's first hit is evaluated before provocado changes threat.
    from juego import combate
    q = enemy(p, "banda", 0)
    q.banda = "Los Calaveras"
    p.cambiar_rep_banda(q.banda, 100)
    q.provocado = False
    set_spirit(p, 100)
    p.j.arma = "punos"
    p.objetivo = q
    p.j.t_ataque = 0
    original = combate.random.random
    try:
        combate.random.random = lambda: 0
        p.atacar()
    finally:
        combate.random.random = original
    assert not q.muerto


def test_spirit_lethal_uses_prehit_meter_and_weak_positive_damage_only(app):
    p = spirit_setup(app)
    p.cfg["cheat_espiritu_letal"] = True
    q = enemy(p)
    q.salud = 500
    set_spirit(p, 99)
    p.danar_persona(q, 1, crecimiento=False)
    assert q.salud == 499 and not q.muerto and spirit(p) == 100
    p.danar_persona(q, 0, crecimiento=False)
    assert q.salud == 499 and not q.muerto
    p.danar_persona(q, .001, crecimiento=False)
    assert q.muerto and q.salud == 0 and spirit(p) == 100
    other = enemy(p)
    before = other.salud
    p.cfg["cheat_espiritu_letal"] = False
    p.danar_persona(other, 1, crecimiento=False)
    assert other.salud == before - 1 and not other.muerto
    p.cfg["cheat_espiritu_letal"] = True
    p.danar_persona(other, 1, crecimiento=False, responsable=False)
    assert other.salud == before - 2 and not other.muerto


def test_spirit_actual_miss_range_and_all_offensive_weapon_types(app):
    from juego import combate
    original = combate.random.random
    try:
        p = spirit_setup(app)
        p.cfg["cheat_espiritu_letal"] = True
        set_spirit(p, 100)
        p.dar_arma("pistola", 30)
        q = enemy(p, distance=0)
        p.objetivo = q
        combate.random.random = lambda: 1.0
        p.atacar()
        assert not q.muerto
        q.x += 1000
        p.j.t_ataque = 0
        combate.random.random = lambda: 0.0
        p.atacar()
        assert not q.muerto
        for kind in ("cuerpo", "fuego", "explosivo"):
            p = spirit_setup(app)
            p.cfg["cheat_espiritu_letal"] = True
            set_spirit(p, 100)
            a = next(a for a in p.armas_d.values() if a["tipo"] == kind and not a.get("_cheat_fire_tool"))
            p.armas_d[a["id"]] = dict(a, dano=1)
            p.dar_arma(a["id"], 30)
            q = enemy(p, distance=0)
            q.salud = 1000
            p.objetivo = q
            app.inyectar(pygame.K_SPACE)
            if kind == "explosivo":
                for _ in range(15):
                    app.paso(.05)
            assert q.muerto, kind
    finally:
        combate.random.random = original


def test_gym_weapon_option_retains_real_boxing_victory_reward_and_sports_rules(app):
    from juego import combate
    p = spirit_setup(app)
    p.cfg["invulnerable"] = True
    gym = next(l for l in p.mundo.lugares.values() if l.tipo == "gimnasio")
    p.teletransportar(gym.x, gym.y)
    p.dar_arma("navaja")
    p.empezar_boxeo(gym)
    for _ in range(5):
        app.paso(.05)
    q = next(q for q in p.mision["enemigos"] if not q.muerto)
    p.elegir_arma("navaja")
    assert p.j.arma == "punos"
    p.cfg["cheat_armas_gimnasio"] = True
    p.elegir_arma("navaja")
    assert p.j.arma == "navaja"
    # A stale selected weapon cannot fire after the option is switched off.
    p.objetivo = q
    q.x, q.y = p.pos()
    before = q.salud
    p.cfg["cheat_armas_gimnasio"] = False
    p.atacar()
    assert q.salud == before
    p.cfg["cheat_armas_gimnasio"] = True
    set_spirit(p, 0)
    p.danar_persona(q, 1, crecimiento=False)
    assert spirit(p) == 1 and q.salud == before - 1 and not q.muerto
    p.cfg["cheat_espiritu_letal"] = True
    set_spirit(p, 100)
    expected = p.mision["def"]["recompensa"]["dinero"]
    money, citizen, kills = p.j.dinero, p.j.ciudadania, p.j.stats.get("enemigos", 0)
    original = combate.random.random
    try:
        combate.random.random = lambda: 0
        app.inyectar(pygame.K_SPACE)
    finally:
        combate.random.random = original
    assert q.muerto and q.deportivo and p.j.stats.get("enemigos", 0) == kills
    for _ in range(10):
        app.paso(.05)
    assert p.j.stats.get("boxeo") == 1 and p.j.dinero == money + expected
    assert p.j.estrellas == 0 and p.j.ciudadania == citizen
    assert not any(o.tipo == "dinero" for o in p.objetos)


def test_spirit_hostile_vehicles_require_player_provenance_and_keep_destruction_flow(app):
    p = spirit_setup(app)
    v = car(p)
    v.hostil, v.ocupado, v.salud = True, True, 20
    p.danar_vehiculo(v, 3)  # collisions and nonplayer damage are not weapon credit
    assert v.salud == 17 and spirit(p) == 0
    p.danar_vehiculo(v, 2.5, responsable=True)
    assert v.salud == 14.5 and spirit(p) == 2.5
    p.cfg["cheat_espiritu_letal"] = True
    set_spirit(p, 100)
    p.danar_vehiculo(v, .001, responsable=True)
    assert v.salud == 0 and v.ardiendo >= 0 and v._world_fire_owner == "player"
    set_spirit(p, 0)
    p.danar_vehiculo(v, 5000, responsable=True)
    assert spirit(p) == 0
    for model in ("helicoptero_noticias", "helicoptero_medico"):
        service = p.crear_vehiculo(model, *p.pos(), 0, "aparcado")
        service.hostil, service.ocupado = True, True
        set_spirit(p, 100)
        before = service.salud
        p.danar_vehiculo(service, 1, responsable=True)
        assert service.salud == before - 1 and not service.muerto


def test_spirit_police_helicopter_weak_hit_at_full_meter_enters_actual_crash(app):
    p = spirit_setup(app)
    p.cfg["helicoptero_policia"] = True
    p.cfg["sin_policia"] = False
    p.j.estrellas = 5
    p._heli_llega()
    v = p.heli["veh"]
    p.cfg["cheat_espiritu_letal"] = True
    set_spirit(p, 100)
    p.danar_vehiculo(v, .001, responsable=True)
    assert v.salud == 0 and p.heli["estado"] == "cae" and v.muerto


def test_spirit_and_gym_local_guards_preserve_saved_meter(app):
    from types import SimpleNamespace
    from juego.combat_cheats import fists_required, prepare
    for mode in ("server", "friends", "pending"):
        p = spirit_setup(app)
        p.cfg["cheat_espiritu_letal"] = p.cfg["cheat_armas_gimnasio"] = True
        set_spirit(p, 100)
        q = enemy(p)
        before = q.salud
        p.mision = {"def": {"solo_punos": True}, "enemigos": [q]}
        if mode == "server":
            p.en_servidor = True
        elif mode == "friends":
            p.red = SimpleNamespace(conectado=True)
        else:
            app.enlace = object()
        try:
            assert fists_required(p)
            assert prepare(p, q, 1) == (0.0, False, False)
            assert q.salud == before and spirit(p) == 100
            set_spirit(p, 0)
            assert prepare(p, q, 1) == (0.0, False, False) and spirit(p) == 0
        finally:
            p.en_servidor = False
            p.red = None
            app.enlace = None
    p = spirit_setup(app)
    set_spirit(p, 73.25)
    app.empezar_partida(p.a_dict())
    assert spirit(app.partida) == 73.25


def test_spirit_stays_full_after_mood_focus_rest_damage_switches_save_and_ngplus(app):
    from juego import menus_juego
    p = spirit_setup(app)
    set_spirit(p, 99.5)
    p.j.animo = 12
    q = enemy(p)
    p.danar_persona(q, .5, crecimiento=False)
    assert spirit(p) == 100 and p.j.animo == 12
    p.cfg['cheat_vampiro_espiritu'] = p.cfg['cheat_espiritu_letal'] = False
    p.cambiar_animo(-100)
    p.j.foco = 0
    health = p.j.salud
    p.danar_jugador(1, 'golpe')
    assert p.j.salud < health and spirit(p) == 100 and p.j.animo == 0
    p.pasar_horas(8, dormir=True)
    assert spirit(p) == 100
    q = enemy(p)
    q.salud = 500
    p.danar_persona(q, 1, crecimiento=False)
    assert q.salud == 499 and not q.muerto and spirit(p) == 100
    assert menus_juego.escribir_ranura(p, '9')
    assert menus_juego.cargar(app, '9')
    p = app.partida
    assert spirit(p) == 100 and not p.cheat_on('cheat_vampiro_espiritu') and not p.cheat_on('cheat_espiritu_letal')
    p.j.animo = 0
    p.j.foco = 0
    p.cfg['cheat_espiritu_letal'] = True
    q = enemy(p)
    q.salud = 500
    p.danar_persona(q, .001, crecimiento=False)
    assert q.muerto and spirit(p) == 100 and p.j.animo == 0
    # Existing New Game Plus keeps earned stats, even with both effects disabled.
    p.cfg['cheat_espiritu_letal'] = False
    slots = [r for r in menus_juego.RANURAS if menus_juego.leer_ranura(r) is not None]
    menus_juego.partida_mas(app)
    app.pila[-1].opciones[slots.index('9')].accion()
    assert spirit(app.partida) == 100 and app.partida.j.stats[SPIRIT_STAT] == 100
    assert menus_juego.leer_ranura('9')['jugador']['stats'][SPIRIT_STAT] == 100
    app.empezar_partida(None)
    assert spirit(app.partida) == 0


def test_spirit_defaults_do_not_import_mood_and_malformed_levels_are_bounded(app):
    p = fresh(app)
    assert spirit(p) == 0
    p.j.animo = 100
    p.cfg['cheat_espiritu_letal'] = True
    q = enemy(p)
    q.salud = 500
    p.danar_persona(q, 1, crecimiento=False)
    assert spirit(p) == 0 and q.salud == 499 and not q.muerto
    for value, expected in ((None, 0), (True, 0), ('100', 0), ({}, 0), ([], 0),
                            (float('nan'), 0), (float('inf'), 0), (float('-inf'), 0),
                            (10 ** 1000, 0), (-4, 0), (7.125, 7.125), (150, 100)):
        p.j.stats[SPIRIT_STAT] = value
        assert spirit(p) == expected
        assert set_spirit(p, value) == expected and p.j.stats[SPIRIT_STAT] == expected

# Regression group: nov28_fire_real_effect_tests.py
def fire_real_frames(app, count=6):
    for _ in range(count):
        app.paso(.05)


def test_fire_tool_real_ground_damage_friendly_range_and_extinguisher_suppression(app):
    p = fresh(app)
    p.cfg["cheat_armas_incendio"] = True
    p.cfg["invulnerable"] = True
    p.cfg["fuego_amigo"] = False
    p.t_poblar = 1e9
    victim = enemy(p, distance=6)
    ally = enemy(p, "aliado", 6)
    far = enemy(p, distance=40)
    for q in (victim, ally, far):
        q.activo = False
    before = (victim.salud, ally.salud, far.salud)
    p.dar_arma("lanzallamas")
    p.objetivo = victim
    app.inyectar(pygame.K_SPACE)
    fire_real_frames(app)
    assert victim.salud < before[0] and ally.salud == before[1] and far.salud == before[2]
    p.dar_arma("extintor")
    p.objetivo, p.j.t_ataque = victim, 0
    app.inyectar(pygame.K_SPACE)
    after = victim.salud
    fire_real_frames(app, 12)
    assert victim.salud == after and ally.salud == before[1] and far.salud == before[2]


def test_fire_tool_real_air_attachment_own_suppression_and_no_ground_leak(app):
    p, own = mounted_setup(app, "helicoptero")
    p.cfg["cheat_armas_incendio"] = True
    target = p.crear_vehiculo("helicoptero", own.x + 5, own.y, 0, "aparcado")
    p.vuelo_prep(target)
    target.fase, target.alt = "vuelo", own.alt
    ground = enemy(p, distance=0)
    ground.x, ground.y = target.x, target.y
    ground.activo = False
    before = (target.salud, ground.salud)
    p.dar_arma("lanzallamas")
    p.objetivo = target
    app.inyectar(pygame.K_LCTRL)
    fire_real_frames(app)
    assert target.salud < before[0] and ground.salud == before[1]
    from juego import world_fire
    assert world_fire.burn_vehicle(p, own, damage=18, owner=None, duration=8)
    p.dar_arma("extintor")
    p.objetivo, p.j.t_ataque = target, 0
    app.inyectar(pygame.K_LCTRL)
    health = (own.salud, target.salud)
    fire_real_frames(app, 12)
    assert (own.salud, target.salud) == health and ground.salud == before[1]
    assert not getattr(own, "_world_fire_attached", None) and not getattr(target, "_world_fire_attached", None)


def test_player_flame_ticks_gain_actual_spirit_then_full_meter_kills_next_tick_only(app):
    from juego import world_fire
    p = spirit_setup(app)
    p.cfg["cheat_armas_incendio"] = p.cfg["cheat_espiritu_letal"] = True
    p.cfg["invulnerable"] = True
    victim = enemy(p, distance=6)
    victim.salud = 500
    victim.activo = False
    set_spirit(p, 99)
    p.j.animo = 17
    p.dar_arma("lanzallamas")
    p.objetivo = victim
    app.inyectar(pygame.K_SPACE)
    fire_real_frames(app, 5)
    assert not victim.muerto and 495 <= victim.salud < 500 and spirit(p) == 100 and p.j.animo == 17
    fire_real_frames(app, 6)
    assert victim.muerto and spirit(p) == 100 and p.j.animo == 17
    # Nonplayer fire is still actual damage at full meter, never a lethal cheat.
    ambient = enemy(p, distance=40)
    ambient.activo = False
    health = ambient.salud
    world_fire.ignite(p, ambient.x, ambient.y, radius=2.5, damage=1, owner=None, duration=3)
    fire_real_frames(app, 6)
    assert health - 2 < ambient.salud < health and not ambient.muerto


def test_harmless_extinguisher_preserves_surrender_while_spending_real_charge(app):
    p = fresh(app)
    p.cfg["cheat_armas_incendio"] = True
    p.dar_arma("extintor")
    surrendered = {"t": 0}
    p.rendido = surrendered
    p.j.estrellas = 2
    charges = p.j.armas["extintor"]["cargador"]
    p.atacar()
    assert p.rendido is surrendered and p.j.estrellas == 2
    assert p.j.armas["extintor"]["cargador"] == charges - 1

# Regression group: nov28_portable_home_tests.py
from juego import portable_home as tent_home


def tent_setup(app):
    p = fresh(app)
    p.cfg[tent_home.OPTION] = True
    assert tent_home.ensure(p)
    house = next(l for l in p.mundo.lugares.values() if l.tipo == "casa")
    p.j.propiedades = [house.id]
    p.j.garajes.clear()
    return p, house


def tent_choose(app, prefix):
    menu = app.pila[-1]
    menu.i = next(i for i, option in enumerate(menu.opciones) if option.texto.startswith(prefix))
    app.inyectar(pygame.K_RETURN)


def test_portable_tent_default_off_and_network_never_grant_or_bypass_rental(app):
    for mode in ("off", "server", "friends", "pending"):
        p = fresh(app)
        house = next(l for l in p.mundo.lugares.values() if l.tipo == "casa")
        p.j.propiedades = [house.id]
        p.cfg[tent_home.OPTION] = mode != "off"
        original = p.online_activo
        try:
            p.en_servidor = mode == "server"
            if mode == "friends":
                p.online_activo = lambda: True
            if mode == "pending":
                app.enlace = object()
            assert not tent_home.ensure(p) and not tent_home.inventory_options(p)
            assert p.alquiler_motivo(house)
            p.alquilar_casa(house)
            assert not p.j.alquiladas and not tent_home.owned(p)
            assert tent_home.STORAGE not in p.j.almacen
        finally:
            p.online_activo, p.en_servidor, app.enlace = original, False, None


def test_portable_tent_actual_inventory_is_unique_nontransferable_nonrentable_equipment(app):
    p, house = tent_setup(app)
    original = (list(p.j.propiedades), copy.deepcopy(p.j.objetos), copy.deepcopy(p.j.mochila))
    for _ in range(4):
        assert tent_home.ensure(p)
        assert len(tent_home.inventory_options(p)) == 1
    app.inyectar(pygame.K_m)
    tent_choose(app, "Inventario")
    matches = [o for o in app.pila[-1].opciones if o.texto.startswith("Tienda de campaña:")]
    assert len(matches) == 1 and matches[0].ayuda
    tent_choose(app, "Tienda de campaña:")
    assert app.pila[-1].titulo == "Tu hogar portátil"
    assert all(o.ayuda for o in app.pila[-1].opciones)
    assert not any(any(word in o.texto.lower() for word in ("alquilar", "vender", "regalar", "soltar"))
                   for o in app.pila[-1].opciones)
    assert (p.j.propiedades, p.j.objetos, p.j.mochila) == original
    assert tent_home.STORAGE not in CATALOGO and p.lug(tent_home.STORAGE) is None
    assert "no se alquila" in p.alquiler_motivo(tent_home.place(p))


def test_portable_tent_last_rental_preserves_partner_garage_and_contract_rules(app):
    p, house = tent_setup(app)
    p.j.convive, p.j.convive_casa = "partner", house.id
    assert "pareja" in p.alquiler_motivo(house)
    p.j.convive, p.j.convive_casa = None, None
    p.j.garajes[house.id] = [{"modelo": "utilitario"}]
    assert "garaje" in p.alquiler_motivo(house)
    p.j.garajes[house.id] = []
    assert p.alquiler_motivo(house) == ""
    p.cfg[tent_home.OPTION] = False
    assert p.alquiler_motivo(house)
    p.cfg[tent_home.OPTION] = True
    p.alquilar_casa(house)
    assert p.alquilada(house.id) and p.j.propiedades == [house.id]
    contract = copy.deepcopy(p.j.alquiladas)
    p.alquilar_casa(house)
    assert p.j.alquiladas == contract and tent_home.owned(p)
    assert contract[house.id]["renta"] == p.renta_de(house)


def test_portable_tent_rest_uses_normal_eight_hours_and_wanted_refusal(app):
    p, house = tent_setup(app)
    p.j.salud = 20
    p.j.estrellas = 1
    before = (p.dia * 1440 + p.reloj, p.j.salud, p.pos())
    assert tent_home.open_home(p)
    tent_choose(app, "Descansar ocho horas")
    assert (p.dia * 1440 + p.reloj, p.j.salud, p.pos()) == before
    p.j.estrellas = 0
    tent_choose(app, "Descansar ocho horas")
    assert p.dia * 1440 + p.reloj == before[0] + 480
    assert p.j.salud == p.j.salud_max and p.pos() == before[2]
    assert not p.j.garajes and not p.j.convive


def test_portable_tent_all_fixed_homes_rented_off_load_keeps_home_and_storage(app):
    p, house = tent_setup(app)
    p.alquilar_casa(house)
    assert all(p.alquilada(cid) for cid in p.j.propiedades)
    assert tent_home.open_home(p)
    tent_choose(app, "Almacén privado:")
    before = p.j.dinero
    tent_choose(app, "Guardar 500 euros")
    assert p.almacen(tent_home.STORAGE)["dinero"] == 500 and p.j.dinero == before - 500
    p.cfg[tent_home.OPTION] = False
    saved = copy.deepcopy(p.a_dict())
    app.empezar_partida(saved)
    p = app.partida
    p.limpiar_almacenes()
    assert tent_home.owned(p) and p.almacen(tent_home.STORAGE)["dinero"] == 500
    assert p.alquilada(house.id) and tent_home.open_home(p)
    tent_choose(app, "Almacén privado:")
    tent_choose(app, "Sacar el dinero del armario:")
    assert p.j.dinero == before and p.almacen(tent_home.STORAGE)["dinero"] == 0
    p.recuperar_casa(p.lug(house.id))
    assert not p.alquilada(house.id)
    assert "única casa" in p.alquiler_motivo(p.lug(house.id))
    assert len(tent_home.inventory_options(p)) == 1


def test_portable_tent_real_storage_preserves_weapon_ammo_and_valuable_once(app):
    from juego import mochila
    p, house = tent_setup(app)
    p.dar_arma("pistola", 23)
    weapon = copy.deepcopy(p.j.armas["pistola"])
    item = next(iter(CATALOGO))
    assert p.moc_meter(item, True)
    tent_home.open_home(p)
    tent_choose(app, "Almacén privado:")
    tent_choose(app, "Guardar Pistola")
    assert "pistola" not in p.j.armas
    assert p.almacen(tent_home.STORAGE)["armas"]["pistola"] == weapon
    tent_choose(app, "Sacar Pistola")
    assert p.j.armas["pistola"] == weapon and not p.almacen(tent_home.STORAGE)["armas"]
    tent_choose(app, "Guardar objetos de la mochila")
    option = next(o for o in app.pila[-1].opciones if "Intro lo guarda en el armario" in o.texto)
    option.accion()
    assert not p.j.mochila and p.almacen(tent_home.STORAGE)["objetos"] == [{"id": item, "robado": True}]
    app.inyectar(pygame.K_ESCAPE)
    option = next(o for o in app.pila[-1].opciones if o.texto.startswith("Sacar ") and "robado" in o.texto)
    option.accion()
    assert p.j.mochila == [{"id": item, "robado": True}]
    assert not p.almacen(tent_home.STORAGE)["objetos"]


def test_portable_tent_stale_storage_and_save_actions_recheck_network_and_mission(app):
    p, house = tent_setup(app)
    tent_home.open_home(p)
    tent_choose(app, "Almacén privado:")
    deposit = next(o.accion for o in app.pila[-1].opciones if o.texto.startswith("Guardar 500 euros"))
    before = (p.j.dinero, copy.deepcopy(p.j.almacen))
    app.enlace = object()
    try:
        deposit()
        assert (p.j.dinero, p.j.almacen) == before
        app.inyectar(pygame.K_ESCAPE)  # Back/Escape remain available even after a connection starts.
    finally:
        app.enlace = None
    tent_choose(app, "Guardar la partida")
    slot = app.pila[-1].opciones[0].accion
    p.mision = {"def": {"id": "test_mission"}}
    slot()
    assert app.pila[-1].titulo.startswith("Guardar partida")
    p.mision = None
    slot()
    stored = menus_juego.leer_ranura(menus_juego.NUMERADAS[0])
    assert stored["jugador"]["stats"][tent_home.OWNED] is True
    assert tent_home.STORAGE in stored["jugador"]["almacen"]


def test_portable_tent_aircraft_requires_building_option_and_never_lands_or_exits(app):
    p, house = tent_setup(app)
    app.vuelo_en_pruebas = True
    p.cfg["vuelo_real"] = True
    v = p.crear_vehiculo("helicoptero", *p.pos(), 0, "aparcado")
    p._subir(v, False, callar=True)
    v.fase, v.alt, v.vel, v.queroseno = "vuelo", 160.0, 24.0, 75.0
    before = (v.x, v.y, v.fase, v.alt, v.vel, v.queroseno)
    assert not tent_home.open_home(p) and p.j.veh is v
    p.cfg["cheat_edificios_vehiculo"] = True
    assert tent_home.open_home(p)
    tent_choose(app, "Descansar ocho horas")
    assert p.j.veh is v and before == (v.x, v.y, v.fase, v.alt, v.vel, v.queroseno)
    saved = copy.deepcopy(p.a_dict())
    assert saved["veh"]["building_motion"]["alt"] == 160
    app.empezar_partida(saved)
    vv = app.partida.j.veh
    assert vv is not None and (vv.fase, vv.alt, vv.vel) == ("vuelo", 160, 24)


def test_portable_tent_inventory_carry_new_game_keeps_deep_copied_private_storage(app):
    p, house = tent_setup(app)
    p.almacen(tent_home.STORAGE)["dinero"] = 321
    p.cfg[tent_home.OPTION] = False
    saved = copy.deepcopy(p.a_dict())
    read = menus_juego.leer_ranura
    try:
        menus_juego.leer_ranura = lambda *args: copy.deepcopy(saved)
        menus_juego.partida_mas(app)
        app.pila[-1].opciones[0].accion()
    finally:
        menus_juego.leer_ranura = read
    new = app.partida
    assert tent_home.owned(new) and new.almacen(tent_home.STORAGE)["dinero"] == 321
    new.almacen(tent_home.STORAGE)["dinero"] = 111
    assert saved["jugador"]["almacen"][tent_home.STORAGE]["dinero"] == 321
    clean = fresh(app)
    assert not tent_home.owned(clean) and tent_home.STORAGE not in clean.j.almacen


def test_portable_tent_dealer_never_uses_private_goods_but_normal_house_stock_still_sells(app):
    from juego import capo
    p, house = tent_setup(app)
    p.almacen(tent_home.STORAGE)["sust"] = {"hierba": 50}
    private = copy.deepcopy(p.almacen(tent_home.STORAGE))
    dealer = {"n": "Test dealer", "exp": 0, "lealtad": 100, "tarea": "vender"}
    assert p._mercancia_guardada() == [] and p._vender_camello(dealer) == (0, "")
    p.almacen(house.id)["sust"] = {"hierba": 100}
    random_value = capo.random.random
    try:
        capo.random.random = lambda: 1.0  # actual successful sale, no arrest branch
        amount, words = p._vender_camello(dealer)
    finally:
        capo.random.random = random_value
    assert words and p.almacen(house.id)["sust"]["hierba"] < 100
    assert p.almacen(tent_home.STORAGE) == private
    assert all(cid == house.id for cid, _, _ in p._mercancia_guardada())


def test_portable_tent_underwater_transition_and_old_character_cannot_use_cached_actions(app):
    p, house = tent_setup(app)
    tent_home.open_home(p)
    rest = app.pila[-1].opciones[0].accion
    before = p.dia * 1440 + p.reloj
    p.nadando = p.buceando = True
    rest()
    assert p.dia * 1440 + p.reloj == before and p.nadando and p.buceando
    p.nadando = p.buceando = False
    p.transicion = True
    rest()
    assert p.dia * 1440 + p.reloj == before
    p.transicion = False
    new = fresh(app)
    rest()
    assert p.dia * 1440 + p.reloj == before and app.partida is new
    assert not tent_home.owned(new)

# Regression group: nov28_spirit_ui_tests.py
def test_spirit_actual_status_and_statistics_read_independent_saved_fractional_level(app):
    from juego.combat_cheats import spirit, set_spirit
    p = fresh(app)
    app.voz.registro.clear()
    app.inyectar(pygame.K_v)
    assert "Espíritu" not in " ".join(app.voz.registro) and spirit(p) == 0
    p.cfg["cheat_vampiro_espiritu"] = True
    app.voz.registro.clear()
    app.inyectar(pygame.K_v)
    assert "Espíritu 0 de 100" in " ".join(app.voz.registro)
    set_spirit(p, 12.5)
    p.cambiar_animo(-20)
    mood = p.j.animo
    p.cfg["cheat_vampiro_espiritu"] = p.cfg["cheat_espiritu_letal"] = False
    app.voz.registro.clear()
    app.inyectar(pygame.K_v)
    speech = " ".join(app.voz.registro)
    assert "Espíritu 12,5 de 100" in speech and "Ánimo" in speech
    assert spirit(p) == 12.5 and p.j.animo == mood
    app.inyectar(pygame.K_m)
    menu = app.pila[-1]
    menu.i = next(i for i, row in enumerate(menu.opciones) if row.texto == "Estadísticas")
    app.inyectar(pygame.K_RETURN)
    menu = app.pila[-1]
    rows = [(i, row) for i, row in enumerate(menu.opciones) if row.texto.startswith("Espíritu ")]
    assert len(rows) == 1 and rows[0][1].texto == "Espíritu 12,5 de 100."
    menu.i = rows[0][0]
    app.voz.registro.clear()
    app.inyectar(pygame.K_F1)
    help_text = " ".join(app.voz.registro)
    assert "independiente del ánimo" in help_text and "No se gasta ni baja" in help_text
    assert spirit(p) == 12.5 and p.j.animo == mood


def test_spirit_status_keeps_earned_full_level_off_but_hides_network_sessions(app):
    from juego.combat_cheats import spirit, set_spirit, prepare
    p = fresh(app)
    p.cfg["cheat_espiritu_letal"] = True
    set_spirit(p, 99.99999)
    target = enemy(p)
    assert "Espíritu 99,99999 de 100" in p.cheat_spirit_text()
    assert not prepare(p, target, 1)[2]
    set_spirit(p, 100)
    assert prepare(p, target, 1)[2]
    p.cfg["cheat_espiritu_letal"] = False
    assert "Espíritu 100 de 100" in p.cheat_spirit_text()
    original_online, original_link = p.online_activo, app.enlace
    try:
        for boundary in ("server", "friend", "pending"):
            p.en_servidor = boundary == "server"
            p.online_activo = lambda: boundary == "friend"
            app.enlace = object() if boundary == "pending" else None
            assert p.cheat_spirit_text() == "" and spirit(p) == 100
    finally:
        p.en_servidor, p.online_activo, app.enlace = False, original_online, original_link
    assert "Espíritu 100 de 100" in p.cheat_spirit_text() and spirit(p) == 100

# Regression group: nov28_mine_acquisition_tests.py
# Integration fragment assembled into pruebas/test_cheats.py by the test owner.


def test_mine_registry_local_save_pending_server_and_mod_identity(app):
    from types import SimpleNamespace
    from juego import mines
    from juego.combate import ficha_arma
    from juego.fire_weapons import is_local_weapon
    from juego.partida import Partida
    original = copy.deepcopy(app.datos["armas"])
    shared = app.datos["armas"]
    p = fresh(app)
    ident = "mina_incendiaria"
    assert ident not in p.j.armas and mines.is_mine(p.armas_d[ident])
    assert is_local_weapon(p.armas_d[ident])
    info = ficha_arma(p.armas_d[ident])
    assert "Daño" in info and "Cadencia" in info
    assert not any(c.isdigit() and info[k + 1:k + 2] == "." and info[k + 2:k + 3].isdigit()
                   for k, c in enumerate(info))
    assert app.datos["armas"] is shared and shared == original
    p.dar_arma(ident, 7)
    ammo = copy.deepcopy(p.j.armas[ident])
    saved = copy.deepcopy(p.a_dict())
    restored = Partida(app, saved)
    assert restored.j.armas[ident] == ammo and restored.j.arma == ident
    assert not restored.cheat_on("cheat_minas")
    previous = app.enlace
    try:
        app.enlace = object()
        pending = Partida(app)
        assert set(pending.armas_d) == {a["id"] for a in original}
        assert pending.datos["armas"] is shared
        assert not mines.ensure_definitions(pending)
    finally:
        app.enlace = previous
    restored = Partida(app, saved)
    assert restored.j.armas[ident] == ammo and mines.is_mine(restored.armas_d[ident])
    custom = {"id": ident, "nombre": "Existing mod mine", "tipo": "explosivo"}
    holder = SimpleNamespace(app=app, datos={"armas": [custom]})
    mines.ensure_definitions(holder)
    assert holder.datos["armas"][0] is custom and len(holder.datos["armas"]) == 1
    assert not mines.is_mine(custom) and shared == original


def test_mine_shop_refill_captured_guards_and_network_gift_filter(app):
    from types import SimpleNamespace
    from juego import menus_juego, menus_enlinea
    from juego.online import Remoto
    p = fresh(app)
    ident = "mina_incendiaria"
    name = p.armas_d[ident]["nombre"]
    shop = next(l for l in p.mundo.lugares.values() if l.tipo == "armeria")
    menus_juego._armeria(p, shop)
    menu = app.pila[-1]
    assert not any(name in o.texto for o in menu.opciones)
    app.cerrar(menu)
    p.cfg["cheat_minas"] = True
    menus_juego._armeria(p, shop)
    menu = app.pila[-1]
    purchase = next(o for o in menu.opciones if o.texto.startswith(name + ":"))
    before = p.j.dinero
    p.cfg["cheat_minas"] = False
    purchase.accion()
    assert p.j.dinero == before and ident not in p.j.armas
    p.cfg["cheat_minas"] = True
    purchase.accion()
    assert p.j.dinero < before and p.j.armas[ident] == {"cargador": 1, "reserva": 4}
    refill = next(o for o in menu.opciones if o.texto.startswith("Munición para " + name))
    before = p.j.dinero
    refill.accion()
    assert p.j.dinero < before and p.j.armas[ident] == {"cargador": 1, "reserva": 8}
    assert not any(("Silenciador" in o.texto or "Cargador ampliado" in o.texto) and name in o.texto
                   for o in menu.opciones)
    for mode in ("off", "pending", "server", "friends"):
        before = (p.j.dinero, copy.deepcopy(p.j.armas))
        p.cfg["cheat_minas"] = mode != "off"
        try:
            if mode == "pending":
                app.enlace = object()
            elif mode == "server":
                p.en_servidor = True
            elif mode == "friends":
                p.red = SimpleNamespace(conectado=True)
            refill.accion()
            assert (p.j.dinero, p.j.armas) == before
        finally:
            app.enlace, p.en_servidor, p.red = None, False, None
    app.cerrar(menu)
    owned = copy.deepcopy(p.j.armas)
    assert p.sv_estado()["ar"] == "punos"
    assert p.j.arma == ident and p.j.armas == owned
    sent = []
    p.red = SimpleNamespace(id=1, conectado=True, enviar=sent.append)
    p.sv = {"info": {}, "grupo": None, "banda": None, "miembros": [], "funciones": []}
    friend = Remoto(2, "Friend")
    friend.mapa, friend.x, friend.y = p.mundo.id, p.j.x, p.j.y
    try:
        menus_enlinea.jugador(p, friend)
        player_menu = app.pila[-1]
        next(o for o in player_menu.opciones if o.texto == "Darle un arma, balas o un objeto").accion()
        gift_menu = app.pila[-1]
        assert not any(name in o.texto for o in gift_menu.opciones)
        assert not sent and p.j.armas == owned
        app.cerrar(gift_menu)
        app.cerrar(player_menu)
    finally:
        p.red = None

# Regression group: nov28_mine_witness_tests.py
def test_mine_placement_witness_requires_real_sight_and_true_height(app):
    from juego.mine_witness import mine_observed
    from juego import mundo as M
    p = fresh(app)
    i, j = next((i, j) for i in range(p.mundo.NX - 1) for j in range(p.mundo.NY - 1)
                if p.mundo.superficie(i * M.B + M.ACERA + 1,
                                      j * M.B + M.ACERA + 1) == 'pared')
    p.j.x, p.j.y = i * M.B + M.ACERA + 4, j * M.B + M.ACERA - 2
    q = enemy(p, 'civil', 0)
    q.x, q.y = i * M.B + M.ACERA - 2, j * M.B + M.ACERA + 4
    assert q.dist(*p.pos()) < 10
    assert not mine_observed(p, *p.pos(), alt=0)  # A building corner blocks this nearby witness.
    q.x, q.y = p.j.x + 2, p.j.y
    assert mine_observed(p, *p.pos(), alt=0)
    q.muerto = True
    assert not mine_observed(p, *p.pos(), alt=0)
    q.muerto = False
    app.vuelo_en_pruebas = True
    v = p.crear_vehiculo('helicoptero', *p.pos(), 0, 'aparcado')
    p._subir(v, True)
    v.fase, v.alt = 'vuelo', 100
    assert p.vuelo_alt() == 100
    assert not mine_observed(p, v.x, v.y, alt=100)
    # A live observer aboard a nearby aircraft is at its carrier's actual height.
    carrier = p.crear_vehiculo('helicoptero', v.x + 2, v.y, 0, 'aparcado')
    carrier.fase, carrier.alt, carrier.pasajeros = 'vuelo', 100, [q]
    assert mine_observed(p, v.x, v.y, alt=100)


def test_unseen_mine_blast_keeps_spirit_growth_and_deaths_without_player_blame(app):
    from juego.combat_cheats import spirit
    from juego.mine_witness import mine_observed
    for seen in (False, True):
        p = fresh(app)
        p.cfg['sin_policia'] = False
        p.cfg['invulnerable'] = p.cfg['cheat_crecer'] = p.cfg['cheat_vampiro_espiritu'] = True
        targets = [enemy(p, kind, 3) for kind in ('enemigo', 'civil', 'policia')]
        for q in targets:
            q.salud = 20
        before_citizen, before_growth = p.j.ciudadania, p.j.cheat_bajas
        if seen:
            assert mine_observed(p, targets[0].x, targets[0].y, alt=0)
        p._estallar({'x': targets[0].x, 'y': targets[0].y, 'radio': 6, 'dano': 100,
                     'arma': 'mina_incendiaria', '_cheat_player_mine': True, '_cheat_mine_blame': seen})
        assert all(q.muerto for q in targets) and p.j.stats['enemigos'] == 1
        assert p.j.cheat_bajas == before_growth + 3 and spirit(p) == 20
        if seen:
            assert p.j.puntos_busqueda > 0 and p.j.ciudadania < before_citizen
        else:
            assert p.j.puntos_busqueda == 0 and p.j.ciudadania == before_citizen
            assert not any(getattr(q, 'recibio_ataque_jugador', False) or getattr(q, 'provocado', False) for q in targets)


def test_unseen_mine_vehicle_chain_and_police_aircraft_keep_causal_credit_not_charges(app):
    from juego.combat_cheats import spirit
    p = fresh(app)
    p.cfg['sin_policia'] = False
    p.cfg['invulnerable'] = p.cfg['cheat_vampiro_espiritu'] = True
    v = car(p)
    v.x += 3
    v.salud = 1
    p.danar_vehiculo(v, 2, responsable=True, culpable=False)
    assert v._world_fire_owner == 'player' and v._world_fire_blame is False
    q = enemy(p, distance=3)
    q.salud = 20
    observer = enemy(p, 'civil', 20)
    assert 8 < observer.dist(v.x, v.y) < 35  # Outside the real blast, inside ordinary witness range.
    citizen = p.j.ciudadania
    p.explotar(v)
    assert q.muerto and spirit(p) == 20 and p.j.stats['enemigos'] == 1
    assert not observer.muerto and p.j.puntos_busqueda == 0 and p.j.ciudadania == citizen
    p = fresh(app)
    p.cfg['helicoptero_policia'] = True
    p.cfg['sin_policia'] = False
    p.cfg['cheat_vampiro_espiritu'] = True
    p.j.estrellas = 5
    p._heli_llega()
    v = p.heli['veh']
    citizen, charges = p.j.ciudadania, getattr(p.j, 'cargos_helicoptero', 0)
    retaliation = p.t_represalia
    p.danar_vehiculo(v, 100000, responsable=True, culpable=False)
    assert v.muerto and p.heli['estado'] == 'cae' and p.heli['fire_blame'] is False
    assert spirit(p) == 100 and p.j.stats['helicopteros'] == 1
    assert p.j.ciudadania == citizen and getattr(p.j, 'cargos_helicoptero', 0) == charges and p.t_represalia == retaliation


def test_unseen_mine_fire_retains_no_blame_after_save_and_friendly_damage_does_not_fabricate_grievances(app):
    from juego import world_fire
    from juego.combat_cheats import spirit
    p = fresh(app)
    p.cfg['sin_policia'] = False
    p.cfg['invulnerable'] = p.cfg['cheat_fuego_propagable'] = p.cfg['cheat_vampiro_espiritu'] = True
    x, y = p.j.x + 18, p.j.y
    assert world_fire.ignite(p, x, y, radius=3, damage=18, owner='player', culpable=False)
    app.empezar_partida(p.a_dict())
    p = app.partida
    p.personas, p.vehiculos = [], []
    targets = [enemy(p, kind, 18) for kind in ('enemigo', 'civil', 'policia')]
    for q in targets:
        q.x, q.y, q.salud = x, y, 20
    citizen = p.j.ciudadania
    for _ in range(10):
        world_fire.step(p, .25)
    assert all(q.muerto for q in targets) and spirit(p) == 20
    assert p.j.puntos_busqueda == 0 and p.j.ciudadania == citizen
    assert not any(getattr(q, 'provocado', False) for q in targets)
    p.cfg['fuego_amigo'] = p.cfg['cheat_crecer'] = True
    ally = enemy(p, 'aliado', 40)
    ally.salud = 1
    growth = p.j.cheat_bajas
    p.danar_persona(ally, 2, culpable=False)
    assert ally.muerto and not getattr(ally, 'agravios', 0)
    assert p.j.cheat_bajas == growth and spirit(p) == 20 and p.j.puntos_busqueda == 0


def test_ground_mine_blast_uses_actual_aircraft_and_seated_crew_height(app):
    p = fresh(app)
    p.cfg['invulnerable'] = True
    app.vuelo_en_pruebas = True
    x, y = p.pos()
    own = p.crear_vehiculo('helicoptero', x, y, 0, 'aparcado')
    p._subir(own, True)
    own.fase, own.alt, own.salud = 'vuelo', 100, 1000
    assert p.vuelo_alt() == 100 and not getattr(own, 'volando', False)
    high = p.crear_vehiculo('helicoptero', x + 1, y, 0, 'aparcado')
    low = p.crear_vehiculo('helicoptero', x + 2, y, 0, 'aparcado')
    high.fase, high.alt, high.salud = 'vuelo', 100, 1000
    low.fase, low.alt, low.salud = 'vuelo', 2, 1000
    high_crew, low_crew, ground = [enemy(p, distance=0) for _ in range(3)]
    for q in (high_crew, low_crew, ground):
        q.salud = 40
    high.pasajeros, low.pasajeros = [high_crew], [low_crew]
    p._estallar({'x': x, 'y': y, 'radio': 6, 'dano': 100, 'arma': 'mina_incendiaria',
                 '_cheat_player_mine': True, '_cheat_mine_blame': False})
    assert own.salud == high.salud == 1000 and high_crew.salud == 40 and not high_crew.muerto
    assert low.salud < 1000 and low_crew.muerto and ground.muerto

# Regression group: nov28_mines_tests.py
from juego import mines


def mine_setup(app, attached=False, teleport=False):
    p = fresh(app)
    p.cfg[mines.OPTION] = True
    p.cfg[mines.ATTACH], p.cfg[mines.TELEPORT] = attached, teleport
    p.cfg["invulnerable"] = True
    p.j.x = p.j.y = 100
    p.dar_arma(mines.IDENT, 100)
    p.elegir_arma(mines.IDENT)
    return p


def mine_place(p):
    p.j.t_ataque = 0
    before = sum(p.j.armas[mines.IDENT].values())
    p.atacar()
    assert sum(p.j.armas[mines.IDENT].values()) == before - 1
    return next(reversed(mines._state(p)["mines"].values()))


def test_mines_real_space_off_on_consumes_one_and_arms_before_any_civilian(app):
    p = mine_setup(app)
    ammo = copy.deepcopy(p.j.armas[mines.IDENT])
    p.cfg[mines.OPTION] = False
    app.inyectar(pygame.K_SPACE)
    assert not mines._state(p) and p.j.armas[mines.IDENT] == ammo
    p.cfg[mines.OPTION], p.j.t_ataque = True, 0
    app.inyectar(pygame.K_SPACE)
    state = mines._state(p)
    assert len(state["mines"]) == 1 and sum(p.j.armas[mines.IDENT].values()) == sum(ammo.values()) - 1
    civilian = enemy(p, "civil")
    civilian.hostil, civilian.salud = False, 1000
    civilian.x, civilian.y = 101, 100
    mines.step(p, .9)
    assert len(state["mines"]) == 1 and civilian.salud == 1000
    mines.step(p, .2)
    assert not state["mines"] and state["detonations"] == 1 and civilian.salud < 1000
    after = civilian.salud
    mines.step(p, 10)
    assert state["detonations"] == 1 and civilian.salud == after


def test_mines_player_and_occupied_vehicle_crew_exempt_but_unattended_car_triggers(app):
    p = mine_setup(app)
    mine_place(p)
    mines.step(p, 2)
    state = mines._state(p)
    assert len(state["mines"]) == 1
    v = car(p)
    v.x = v.y = 100
    p._subir(v, False, callar=True)
    ally = enemy(p, "aliado")
    ally.hostil = False
    ally.x = ally.y = 100
    v.pasajeros = [ally]
    mines.step(p, .1)
    assert len(state["mines"]) == 1 and state["detonations"] == 0
    p.salir_vehiculo(forzado=True)
    mines.step(p, .1)
    assert not state["mines"] and state["detonations"] == 1


def test_mines_on_foot_allies_and_dogs_trigger_without_enemy_filter(app):
    for kind in ("aliado", "perro", "policia", "civil", "enemigo"):
        p = mine_setup(app)
        mine_place(p)
        q = enemy(p, kind)
        q.hostil = False
        q.x, q.y = 101, 100
        mines.step(p, 1.1)
        assert mines._state(p)["detonations"] == 1, kind


def test_mines_fast_far_vehicle_crossing_is_retained_between_frames(app):
    p = mine_setup(app)
    mine_place(p)
    mines.step(p, 1.1)
    p.j.x, p.j.y = p.mundo.ancho - 20, p.mundo.alto - 20
    v = car(p)
    v.x, v.y = 80, 100
    mines.begin(p)
    v.x = 120
    mines.step(p, .05)
    assert mines._state(p)["detonations"] == 1
    assert v.salud == v.salud_max  # The endpoints are outside the blast; crossing still tripped it.


def test_mines_delayed_contact_save_retains_old_crossing_but_not_future_placements(app):
    p = mine_setup(app)
    mine_place(p)
    mine_place(p)
    mines.step(p, 1.1)
    q = enemy(p, "civil")
    q.hostil, q.salud, q.x, q.y = False, 10000, 80, 100
    previous = mines.CONTACT_WORK
    try:
        mines.CONTACT_WORK = 1
        mines.begin(p)
        q.x = 120
        mines.step(p, .05)
        state = mines._state(p)
        assert state["_last_work"] <= 1 and state["detonations"] == 1
        newest = mine_place(p)["id"]
        saved = copy.deepcopy(p.a_dict())
        assert saved["player_mines"][p.mundo.id]["pending"]
        app.empezar_partida(saved)
        p = app.partida
        p.personas, p.vehiculos = [], []
        state = mines._state(p)
        for _ in range(100):
            mines.step(p, .05)
            if not state["_pending"]:
                break
        assert state["detonations"] == 2 and set(state["mines"]) == {newest}
    finally:
        mines.CONTACT_WORK = previous


def test_mines_map_off_and_network_pause_survive_save_without_detonation(app):
    p = mine_setup(app)
    mine_place(p)
    mid = p.mundo.id
    original = copy.deepcopy(mines.dump(p))
    p.cfg[mines.OPTION] = False
    mines.step(p, 100)
    assert mines.dump(p) == original
    saved = copy.deepcopy(p.a_dict())
    app.empezar_partida(saved)
    p = app.partida
    assert mines.dump(p) == original
    p.cfg[mines.OPTION] = True
    other = next(m for m in p.mapas.values() if m.id != mid and m.tipo != "mar")
    p.cambiar_mapa(other.id, 30, 30)
    mines.step(p, 100)
    assert mines.dump(p)[mid] == original[mid]
    p.cambiar_mapa(mid, 30, 30)
    online = p.online_activo
    try:
        for boundary in ("server", "friend", "pending"):
            p.en_servidor = boundary == "server"
            p.online_activo = lambda: boundary == "friend"
            app.enlace = object() if boundary == "pending" else None
            before = copy.deepcopy(p._player_mines[mid]["mines"])
            mines.step(p, 100)
            assert p._player_mines[mid]["mines"] == before and not mines.dump(p)
    finally:
        p.en_servidor, p.online_activo, app.enlace = False, online, None
    assert mines.dump(p)[mid] == original[mid]


def test_mines_air_drop_falls_arms_at_surface_and_does_not_trigger_aircraft(app):
    p = mine_setup(app)
    app.vuelo_en_pruebas = True
    p.cfg["vuelo_real"] = p.cfg["cheat_armas_vehiculo"] = True
    v = p.crear_vehiculo("helicoptero", 100, 100, 0, "aparcado")
    p._subir(v, False, callar=True)
    p.vuelo_prep(v)
    v.fase, v.alt, v.vel = "vuelo", 100, 0
    p.j.t_ataque = 0
    app.inyectar(pygame.K_LCTRL)
    row = next(iter(mines._state(p)["mines"].values()))
    assert abs(row["arm_at"] - (math.sqrt(200 / 9.81) + 1)) < 1e-8
    observer = p.crear_vehiculo("helicoptero", 100, 100, 0, "aparcado")
    p.vuelo_prep(observer)
    observer.fase, observer.alt = "vuelo", 30
    mines.step(p, 6)
    assert len(mines._state(p)["mines"]) == 1
    ground = enemy(p, "civil")
    ground.x = ground.y = 100
    mines.step(p, .1)
    assert mines._state(p)["detonations"] == 1


def test_mines_actual_damage_earns_separate_spirit_and_fire_mode_is_independent(app):
    from juego.combat_cheats import spirit
    from juego import world_fire
    for spreading in (False, True):
        p = mine_setup(app)
        p.cfg[world_fire.OPTION] = spreading
        p.cfg["cheat_vampiro_espiritu"] = True
        p.j.animo = 23
        mine_place(p)
        q = enemy(p)
        q.x, q.y, q.salud = 101, 100, 1000
        mines.step(p, 1.1)
        assert 0 < spirit(p) == 1000 - q.salud < 100 and p.j.animo == 23
        fire = world_fire._state(p)
        assert fire and fire["flames"] and bool(fire["cells"]) == spreading
        for _ in range(12):
            world_fire.step(p, 1)
        assert bool(fire["cells"]) == spreading
        if not spreading:
            assert not fire["flames"]


def test_mines_infinite_acquired_ammunition_keeps_chamber_and_reserve(app):
    for clip, reserve in ((0, 0), (1, 2)):
        p = mine_setup(app)
        p.cfg["cheat_explosivos"] = True
        p.j.armas[mines.IDENT] = {"cargador": clip, "reserva": reserve}
        ammo = copy.deepcopy(p.j.armas[mines.IDENT])
        for _ in range(3):
            p.j.t_ataque = 0
            p.atacar()
        assert len(mines._state(p)["mines"]) == 3 and p.j.armas[mines.IDENT] == ammo


def test_mines_attachment_supports_every_loaded_physical_model_without_free_ammo(app):
    p = mine_setup(app, attached=True)
    p.dar_arma(mines.IDENT, len(p.modelos))
    for ident in p.modelos:
        v = p.crear_vehiculo(ident, 105, 100, 0, "aparcado")
        p.objetivo = v
        row = mine_place(p)
        assert row["carrier"] == v._player_mine_carrier, ident
    assert len(mines._state(p)["mines"]) == len(p.modelos)


def test_mines_attachment_true_height_and_missing_target_never_consume_ammo(app):
    p = mine_setup(app, attached=True)
    ammo = copy.deepcopy(p.j.armas[mines.IDENT])
    p.atacar()
    assert p.j.armas[mines.IDENT] == ammo and not mines._state(p)
    v = p.crear_vehiculo("helicoptero", 105, 100, 0, "aparcado")
    v.fase, v.alt = "vuelo", 100
    p.objetivo, p.j.t_ataque = v, 0
    p.atacar()
    assert p.j.armas[mines.IDENT] == ammo and not mines._state(p)


def test_mines_attached_occupied_save_reload_follows_carrier_and_external_npc_triggers(app):
    p = mine_setup(app, attached=True)
    p.cfg["cheat_armas_vehiculo"] = True
    v = car(p)
    v.x = v.y = 100
    p._subir(v, False, callar=True)
    row = mine_place(p)
    token = row["carrier"]
    v.x = 140
    mines.begin(p)
    mines.step(p, 1.1)
    assert row["x"] == 140 and mines._state(p)["detonations"] == 0
    saved = copy.deepcopy(p.a_dict())
    assert saved["veh"]["player_mine_carrier"] == token
    app.empezar_partida(saved)
    p = app.partida
    p.personas = []
    v = p.j.veh
    assert v and v._player_mine_carrier == token
    assert p._player_mine_carriers[token] is v
    row = next(iter(mines._state(p)["mines"].values()))
    q = enemy(p, "civil")
    q.hostil = False
    q.x, q.y = v.x + 1, v.y
    mines.step(p, .1)
    assert mines._state(p)["detonations"] == 1 and not mines._state(p)["mines"]


def test_mines_attached_unoccupied_carrier_is_not_its_own_trigger_but_npc_driver_is(app):
    p = mine_setup(app, attached=True)
    v = car(p)
    v.x, v.y, v.ocupado = 105, 100, False
    p.objetivo = v
    mine_place(p)
    mines.step(p, 1.1)
    assert len(mines._state(p)["mines"]) == 1
    v.ocupado = True
    mines.step(p, .1)
    assert mines._state(p)["detonations"] == 1 and v.salud < v.salud_max


def test_mines_attached_carrier_cross_map_retains_one_mine_and_arming_delay(app):
    p = mine_setup(app, attached=True)
    p.cfg["cheat_armas_vehiculo"] = True
    v = car(p)
    v.x = v.y = 100
    p._subir(v, False, callar=True)
    row = mine_place(p)
    token, old_mid = row["carrier"], p.mundo.id
    other = next(m for m in p.mapas.values() if m.id != old_mid and m.tipo != "mar")
    p.cambiar_mapa(other.id, 30, 30)
    assert p.j.veh is v
    mines.begin(p)
    mines.step(p, .25)
    state = mines._state(p)
    assert len(state["mines"]) == 1 and not p._player_mines[old_mid]["mines"]
    row = next(iter(state["mines"].values()))
    assert row["carrier"] == token and row["arm_at"] - state["clock"] == .75


def test_mines_teleport_only_after_arming_to_far_hostile_without_touching_allies(app):
    p = mine_setup(app, teleport=True)
    mine_place(p)
    ally = enemy(p, "aliado", distance=10)
    ally.hostil = False
    enemy_npc = enemy(p)
    enemy_npc.x, enemy_npc.y, enemy_npc.salud = p.mundo.ancho - 20, p.mundo.alto - 20, 1000
    before = ally.salud
    mines.step(p, .9)
    assert enemy_npc.salud == 1000 and len(mines._state(p)["mines"]) == 1
    mines.step(p, .2)
    for _ in range(5):
        mines.step(p, .05)
    assert enemy_npc.salud < 1000 and ally.salud == before
    assert mines._state(p)["detonations"] == 1


def test_mines_teleport_aircraft_uses_actual_height_and_never_burns_ground_below(app):
    from juego import air_services, world_fire
    p = mine_setup(app, teleport=True)
    mine_place(p)
    target = p.crear_vehiculo("helicoptero", 150, 150, 0, "enemigos")
    target.fase, target.alt = "vuelo", 50
    target.salud = target.salud_max = 1000
    target.hostil = target.ocupado = True
    crew = Persona("enemigo", 150, 150)
    crew.hostil = True
    target.pasajeros = [crew]
    ground = enemy(p, "civil")
    ground.hostil, ground.x, ground.y, ground.salud = False, 150, 150, 1000
    mines.step(p, 1.1)
    assert mines._state(p)["detonations"] == 1 and target.salud < 1000
    assert ground.salud == 1000 and not world_fire._state(p)
    assert target._world_fire_attached


def test_mines_teleport_real_dispatched_police_helicopter_keeps_ground_safe(app):
    from juego import world_fire
    from juego.targeting import vehicle_threat
    p = mine_setup(app, teleport=True)
    mine_place(p)
    p.cfg["sin_policia"], p.cfg["helicoptero_policia"] = False, True
    p.j.estrellas = 5
    p._heli_llega()
    target = p.heli["veh"]
    target.x = target.y = 150
    target.salud = target.salud_max = 1000
    assert target.volando and target.ia == "heli_policia" and vehicle_threat(p, target)
    ground = enemy(p, "civil")
    ground.hostil, ground.x, ground.y, ground.salud = False, 150, 150, 1000
    mines.step(p, 1.1)
    assert mines._state(p)["detonations"] == 1 and target.salud < 1000
    assert ground.salud == 1000 and not world_fire._state(p)
    assert target._world_fire_attached and p.j.cargos_helicoptero == 0


def test_mines_real_hangar_pause_reload_reserves_carrier_ids_and_restores_exact_vehicle(app):
    p = mine_setup(app, attached=True)
    p.cfg["cheat_armas_vehiculo"] = True
    place = next(l for l in p.mundo.lugares.values() if l.tipo == "helipuerto")
    assert p.hangar_contratar(place, False)
    v = p.crear_vehiculo("helicoptero", place.x, place.y, 0, "aparcado")
    p._subir(v, False, callar=True)
    p.hacer_mio(v, callar=True)
    row = mine_place(p)
    old_token = row["carrier"]
    assert p.hangar_guardar(place, v)
    assert v.muerto and v not in p.vehiculos
    p.cfg[mines.TELEPORT] = True
    far_enemy = enemy(p)
    far_enemy.x, far_enemy.y = p.mundo.ancho - 20, p.mundo.alto - 20
    p.t_poblar = p.t_evento = p.t_policia = 1e9
    for _ in range(40):
        p.actualizar(.05)
    state = mines._state(p)
    assert len(state["mines"]) == 1 and state["detonations"] == 0
    assert abs(row["arm_at"] - state["clock"] - 1) < 1e-8
    saved = copy.deepcopy(p.a_dict())
    assert saved["player_mines"]["_carrier_next"] >= 1
    app.empezar_partida(saved)
    p = app.partida
    p.cfg[mines.TELEPORT] = False
    p.personas = []
    new_car = car(p)
    new_car.x, new_car.y = p.j.x + 1, p.j.y
    p.objetivo = new_car
    new_row = mine_place(p)
    assert new_row["carrier"] != old_token
    stored = p.hangar(p.lug(place.id))["naves"][0]
    restored = p.hangar_sacar(p.lug(place.id), stored)
    assert restored._player_mine_carrier == old_token
    assert p._player_mine_carriers[old_token] is restored
    assert p._player_mine_carriers[new_row["carrier"]] is new_car
    mines.begin(p)
    mines.step(p, .25)
    assert len(mines._state(p)["mines"]) == 2

# Regression group: nov28_fire_provenance_tests.py
def test_fire_source_winner_keeps_blame_paired_and_legacy_saves_remain_compatible(app):
    from juego import world_fire
    p = fire_setup(app)
    world_fire.ignite(p, 100, 100, radius=2, damage=12, owner='player', culpable=False)
    state = world_fire._state(p)
    cell = str(world_fire._index(state, 100, 100))
    assert state['cells'][cell][3] == 'player' and state['cells'][cell][5] is False
    world_fire.ignite(p, 100, 100, radius=2, damage=12, owner='player', culpable=True)
    assert state['cells'][cell][5] is False  # A tie cannot steal source attribution.
    world_fire.ignite(p, 100, 100, radius=2, damage=13, owner='player', culpable=True)
    assert state['cells'][cell][0] == 13 and state['cells'][cell][5] is True
    world_fire.ignite(p, 100, 100, radius=2, damage=14, owner='player', culpable=False)
    world_fire.step(p, 1)
    world_fire.step(p, 1)
    assert all(row[5] is False for row in state['cells'].values())
    saved = copy.deepcopy(world_fire.dump(p))
    world_fire.load(p, saved)
    assert world_fire.dump(p) == saved
    legacy = copy.deepcopy(saved)
    for m in legacy.values():
        m['cells'] = {key: row[:5] for key, row in m['cells'].items()}
        m['flames'] = {key: row[:6] for key, row in m['flames'].items()}
    world_fire.load(p, legacy)
    state = world_fire._state(p)
    assert all(row[5] is True for row in state['cells'].values())
    assert all(row[6] is True for row in state['flames'].values())
    v = car(p)
    assert world_fire.burn_vehicle(p, v, damage=15, owner='player', culpable=False)
    assert world_fire.burn_vehicle(p, v, damage=15, owner='player', culpable=True)
    assert v._world_fire_attached['culpable'] is False
    assert world_fire.burn_vehicle(p, v, damage=16, owner='player', culpable=True)
    assert v._world_fire_attached['culpable'] is True


def test_unseen_pending_vehicle_burn_keeps_timer_and_causal_credit_through_actual_save(app):
    from juego import world_fire
    from juego.combat_cheats import spirit
    p = fire_setup(app)
    p.cfg['sin_policia'] = False
    p.cfg['cheat_vampiro_espiritu'] = True
    v = car(p)
    v.x, v.y = p.j.x + 25, p.j.y
    assert p.hacer_mio(v, callar=True)
    v.salud = 1
    p.danar_vehiculo(v, 2, responsable=True, culpable=False)
    v.ardiendo = 2.75
    assert not getattr(v, '_world_fire_attached', None)
    saved = copy.deepcopy(p.a_dict())
    record = next(d for d in saved['mis_vehiculos'] if d['n'] == v.mio_n)
    assert record['world_burn']['remaining'] == 2.75
    assert record['world_burn']['owner'] == 'player' and record['world_burn']['culpable'] is False
    app.empezar_partida(saved)
    p = app.partida
    p.personas = []
    v = next(q for q in p.mis_vivos() if q.mio_n == record['n'])
    assert v.salud == 0 and v.ardiendo == 2.75 and v._world_fire_blame is False
    assert v._world_fire_owner == 'player' and v.fuego is not None
    target = enemy(p)
    target.x, target.y, target.salud = v.x + 1, v.y, 20
    observer = enemy(p, 'civil')
    observer.x, observer.y = v.x + 20, v.y
    citizen, points = p.j.ciudadania, p.j.puntos_busqueda
    p.explotar(v)
    assert target.muerto and spirit(p) == 20 and not observer.muerto
    assert p.j.ciudadania == citizen and p.j.puntos_busqueda == points
    state = world_fire._state(p)
    assert state and all(row[5] is False for row in state['cells'].values())
    assert all(row[6] is False for row in state['flames'].values())


def test_vehicle_mine_identity_and_pending_fire_survive_storage_without_attached_flames(app):
    from juego import world_fire, mines
    p = fresh(app)
    v = car(p)
    token = mines._carrier_token(p, v)
    v.salud, v.ardiendo = 0, 3.25
    v._world_fire_owner, v._world_fire_blame = 'player', False
    data = world_fire.dump_vehicle(p, v, {'modelo': v.modelo['id'], 'salud': 0})
    assert data['player_mine_carrier'] == token and 'world_fire' not in data
    stored = world_fire.copy_stored_fire(p, data, {'modelo': v.modelo['id'], 'salud': 0})
    assert stored['world_burn'] == data['world_burn'] and stored['player_mine_carrier'] == token
    p.quitar_vehiculo(v)
    restored = p._veh_de_dict(stored)
    assert restored._player_mine_carrier == token and mines._carrier_token(p, restored) == token
    assert restored.ardiendo == 3.25 and restored._world_fire_blame is False
    p.cfg['cheat_minas'] = True
    world_fire.extinguish_vehicle(p, restored)
    assert restored.ardiendo == -1 and restored._world_fire_blame is True
    assert 'world_burn' not in world_fire.dump_vehicle(p, restored, {})
    p.en_servidor = True
    assert world_fire.copy_stored_fire(p, data, {}) == {}
    assert world_fire.dump_vehicle(p, restored, {}) == {}
    p.en_servidor = False
    for bad in (True, -1, float('nan'), 'invalid'):
        corrupt = {'world_burn': {'remaining': bad, 'owner': 'player', 'culpable': False}}
        assert world_fire.copy_stored_fire(p, corrupt, {}) == {}
    p._subir(restored, False, callar=True)
    p.cfg['invulnerable'] = True
    restored.ardiendo, restored._world_fire_owner, restored._world_fire_blame = 1, 'player', False
    assert p.cheat_repair(restored)
    assert restored.ardiendo == -1 and restored._world_fire_owner is None and restored._world_fire_blame is True


def test_mine_ground_fire_respects_actual_carrier_height_and_crew_position(app):
    from juego import world_fire
    p = fire_setup(app, spread=False)
    p.cfg['cheat_minas'] = True
    x, y = p.j.x + 30, p.j.y
    high = p.crear_vehiculo('helicoptero', x, y, 0, 'enemigos')
    high.fase, high.alt = 'vuelo', 100
    low = p.crear_vehiculo('helicoptero', x + 1, y, 0, 'enemigos')
    low.fase, low.alt = 'vuelo', 2
    high_crew, low_crew = enemy(p), enemy(p)
    high.pasajeros, low.pasajeros = [high_crew], [low_crew]
    high_crew.x, high_crew.y = x, y
    low_crew.x, low_crew.y = x + 100, y + 100  # Use the carrier, not stale seated-person coordinates.
    before = high.salud, high_crew.salud, low.salud, low_crew.salud
    world_fire.ignite(p, x, y, radius=3, damage=12, owner='player', culpable=False)
    world_fire.step(p, .5)
    assert (high.salud, high_crew.salud) == before[:2]
    assert low.salud < before[2] and low_crew.salud < before[3]

# Regression group: nov28_insurance_hazard_tests.py
def test_insurance_replacement_retires_wreck_fire_and_mines_but_storage_preserves_them(app):
    from juego import world_fire, mines
    p = fresh(app)
    p.cfg['invulnerable'] = p.cfg['cheat_minas'] = p.cfg['cheat_minas_vehiculos'] = True
    p.j.propiedades[:] = []  # Exercise the actual paid replacement-to-street path.
    p.j.seguro_desde = p.dia
    v = car(p)
    v.x += 3
    assert p.hacer_mio(v, callar=True)
    p.dar_arma(mines.IDENT, 4)
    p.j.arma, p.objetivo = mines.IDENT, v
    p.atacar()
    token = v._player_mine_carrier
    assert any(row['carrier'] == token for row in mines._state(p)['mines'].values())
    assert world_fire.burn_vehicle(p, v, damage=18, owner='player', culpable=False)
    v.salud = 1
    p.danar_vehiculo(v, 2, responsable=True, culpable=False)
    hazards = {'world_burn', 'world_fire', 'player_mine_carrier'}
    stored = p._ficha_garaje(v)
    assert hazards <= set(stored) and stored['world_burn']['culpable'] is False
    p.explotar(v)
    assert v not in p.vehiculos and len(p.j.seguro_pend) == 1
    claim = p.j.seguro_pend[0]
    assert not hazards.intersection(claim['ficha'])
    assert claim['ficha']['salud'] == v.salud_max
    funds, fee = p.j.dinero, claim['franquicia']
    p.dia += 1
    p.dia_seguro()
    assert not p.j.seguro_pend and p.j.dinero == funds - fee
    replacement = next(q for q in p.mis_vivos() if q.modelo['id'] == v.modelo['id'])
    assert replacement is not v and replacement.salud == replacement.salud_max
    assert replacement.ardiendo < 0 and not getattr(replacement, '_world_fire_attached', None)
    assert not getattr(replacement, '_player_mine_carrier', None)

# Regression group: nov28_extinguisher_audio_tests.py
def test_extinguisher_actual_recording_one_quiet_channel_and_release(app):
    import hashlib
    import io
    import wave
    from importlib import resources
    import numpy as np
    from juego import extinguisher_audio as spray
    p = fresh(app)
    p.cfg['cheat_armas_incendio'] = True
    p.dar_arma('extintor', 20)
    app.inyectar(pygame.K_SPACE, soltar=False)
    channel = p._extinguisher_audio['channel']
    assert channel.activo and channel.bucle and channel.vol == spray.VOLUME <= .2
    raw = resources.files('juego').joinpath('media', 'extinguisher.wav').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == 'f0cf4198c1a1dc8e6f2c97f4114c640617150c98756584bd2b5df9af7d7e4371'
    with wave.open(io.BytesIO(raw)) as source:
        expected = np.frombuffer(source.readframes(source.getnframes()), dtype='<i2').reshape(-1, 2).astype(np.float32) / 32768
    assert expected.shape == (124864, 2) and np.any(expected != 0)
    assert np.array_equal(p.mez.sonidos[spray.NAME], expected)
    for _ in range(16):
        app.paso(.05)
    assert p._extinguisher_audio['channel'] is channel and channel.activo
    assert sum(c.activo and c.nombre == spray.NAME for c in p.mez.canales) == 1
    app.teclas.discard(pygame.K_SPACE)
    app.paso(.05)
    assert p._extinguisher_audio is None and not channel.activo


def test_extinguisher_mounted_air_spray_stops_for_menu_switch_network_map_and_exit(app):
    from juego import extinguisher_audio as spray
    for boundary in ('release', 'menu', 'option', 'weapon', 'pending', 'map', 'exit'):
        p, vehicle = mounted_setup(app, 'helicoptero')
        p.cfg['cheat_armas_incendio'] = True
        p.dar_arma('extintor', 20)
        app.inyectar(pygame.K_LCTRL, soltar=False)
        channel = p._extinguisher_audio['channel']
        assert channel.activo and channel.nombre == spray.NAME
        try:
            if boundary == 'release':
                app.teclas.discard(pygame.K_LCTRL)
            elif boundary == 'menu':
                app.inyectar(pygame.K_m)
                assert not channel.activo  # Stops on opening, even before the next world frame.
            elif boundary == 'option':
                p.cfg['cheat_armas_incendio'] = False
            elif boundary == 'weapon':
                p.j.arma = 'punos'
            elif boundary == 'pending':
                app.enlace = object()
                spray.step(p, .05)  # A pending-connection sentinel has no real networking methods.
            elif boundary == 'map':
                dest = next(m for m in p.mapas.values() if m.id != p.mundo.id and m.tipo != 'mar')
                p.cambiar_mapa(dest.id, *dest.punto_libre(dest.ancho / 2, dest.alto / 2))
                assert not channel.activo
            else:
                p.silenciar()
                assert not channel.activo
            if boundary not in ('pending', 'exit'):
                app.paso(.05)
            assert p._extinguisher_audio is None and not channel.activo
        finally:
            app.enlace = None
            app.teclas.clear()


def test_fire_engine_active_hose_uses_same_recording_and_stops_at_service_end(app):
    from juego import extinguisher_audio as spray
    p = fresh(app)
    p.cfg['invulnerable'] = True
    model = next(m for m in p.datos['vehiculos'] if m.get('trabajo') == 'bomberos')
    vehicle = Vehiculo(model, p.j.x, p.j.y)
    p.vehiculos.append(vehicle)
    p._subir(vehicle, False, callar=True)
    app.inyectar(pygame.K_j)
    assert p.trabajo['tipo'] == 'bomberos'
    place = p.trabajo['lugar']
    vehicle.x, vehicle.y, vehicle.vel = place.x, place.y, 0
    before = p.j.stats.get('servicios', 0)
    p.actualizar_trabajo(.25)
    channel = p._extinguisher_audio['channel']
    assert channel.activo and channel.nombre == spray.NAME and channel.vol == spray.VOLUME
    for _ in range(18):
        p.actualizar_trabajo(.25)
        assert p._extinguisher_audio['channel'] is channel
    p.actualizar_trabajo(.25)
    assert not channel.activo and p._extinguisher_audio is None
    assert p.j.stats['servicios'] == before + 1 and p.trabajo['hechas'] == 1
    place = p.trabajo['lugar']
    vehicle.x, vehicle.y = place.x, place.y
    p.actualizar_trabajo(.25)
    channel = p._extinguisher_audio['channel']
    vehicle.x += 40
    p.actualizar_trabajo(.25)
    assert not channel.activo and p._extinguisher_audio is None
    vehicle.x = place.x
    p.actualizar_trabajo(.25)
    channel = p._extinguisher_audio['channel']
    app.inyectar(pygame.K_j)
    assert p.trabajo is None and not channel.activo and p._extinguisher_audio is None

# Regression group: nov28_boat_hazard_tests.py
def boat_hazard_depart(p, dock):
    from juego import menus_lugares
    menus_lugares.embarcadero(p, dock)
    menu = p.app.pila[-1]
    menu.i = next(i for i, option in enumerate(menu.opciones) if 'Mine persistence boat' in option.texto)
    p.app.inyectar(pygame.K_RETURN)
    assert p.mundo.tipo == 'mar' and p.j.veh is not None
    return p.j.veh


def boat_hazard_setup(app):
    from juego import mines, world_fire
    p = fresh(app)
    p.cfg['invulnerable'] = p.cfg[mines.OPTION] = p.cfg[mines.ATTACH] = p.cfg['cheat_armas_vehiculo'] = True
    dock = next(l for m in p.mapas.values() if m.tipo != 'mar' for l in m.lugares.values()
                if l.tipo == 'embarcadero' and p.lug(l.get('a_lugar'))
                and p.mapas[p.lug(l.get('a_lugar')).mapa].tipo == 'mar')
    p.cambiar_mapa(dock.mapa, dock.x, dock.y)
    p.j.barcos = [{'modelo': 'lancha', 'nombre': 'Mine persistence boat', 'salud': 100, 'en': dock.id}]
    v = boat_hazard_depart(p, dock)
    p.personas, p.vehiculos = [], [v]
    p.t_poblar = p.t_evento = p.t_policia = 1e9
    p.dar_arma(mines.IDENT, 4)
    p.j.arma, p.j.t_ataque = mines.IDENT, 0
    app.inyectar(pygame.K_LCTRL)
    assert len(mines._state(p)['mines']) == 1
    assert world_fire.burn_vehicle(p, v, damage=4, owner='player', duration=8, culpable=False)
    return p, dock, v


def test_mine_and_fire_survive_actual_boat_docking_frames_encrypted_reload_and_departure(app):
    from juego import mines, menus_lugares, world_fire
    p, dock, v = boat_hazard_setup(app)
    token, sea = v._player_mine_carrier, p.mundo.id
    pier = p.lug(dock.get('a_lugar'))
    v.x, v.y, v.vel = pier.x, pier.y, 0
    menus_lugares.muelle(p, pier)
    app.inyectar(pygame.K_RETURN)
    assert p.mundo.id == dock.mapa and p.j.veh is None and v.muerto
    record = p.j.barcos[0]
    assert record['player_mine_carrier'] == token and record['en'] == dock.id
    assert record['world_fire']['remaining'] == 8 and record['world_fire']['culpable'] is False
    for _ in range(40):
        app.paso(.05)
    assert len(p._player_mines[sea]['mines']) == 1 and record['world_fire']['remaining'] == 8
    assert menus_juego.escribir_ranura(p, '8') and menus_juego.cargar(app, '8')
    p = app.partida
    dock = p.lug(dock.id)
    restored = boat_hazard_depart(p, dock)
    assert restored is not v and restored._player_mine_carrier == token
    assert p._player_mine_carriers[token] is restored
    assert restored._world_fire_attached['remaining'] == 8 and restored._world_fire_attached['culpable'] is False
    p.personas, p.vehiculos = [], [restored]
    mines.begin(p)
    mines.step(p, .05)
    assert len(mines._state(p)['mines']) == 1 and mines._state(p)['detonations'] == 0
    assert next(iter(mines._state(p)['mines'].values()))['carrier'] == token


def test_owned_boat_tow_and_scripted_transfer_preserve_exact_hazards_and_return_cleanly(app):
    from juego import mines
    for path in ('tow', 'transfer'):
        p, dock, v = boat_hazard_setup(app)
        token = v._player_mine_carrier
        if path == 'tow':
            p.salir_vehiculo(forzado=True)
            assert p.remolcar_barco(dock.mapa)
        else:
            assert p.preparar_traslado(dock.mapa) == {'veh': None}
        assert v.muerto and p.j.barco_actual is None
        record = p.j.barcos[0]
        assert record['player_mine_carrier'] == token and record['world_fire']['culpable'] is False
        p.cambiar_mapa(dock.mapa, dock.x, dock.y)
        for _ in range(10):
            app.paso(.05)
        restored = boat_hazard_depart(p, dock)
        assert restored._player_mine_carrier == token and p._player_mine_carriers[token] is restored
        assert restored._world_fire_attached['owner'] == 'player'
        assert restored._world_fire_attached['culpable'] is False
        assert len(mines._state(p)['mines']) == 1
