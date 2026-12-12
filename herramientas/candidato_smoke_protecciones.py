"""Sondas compilables de protección del progreso y daños mortales nativos."""
import copy
import math

COMPROBACIONES = ("protected_progress_native_lifecycle", "immortal_native_damage_and_vehicle")


def ejecutar(app, pygame, recibo, comprobar, elegir, nativas):
    from juego import ciclo_vida as C, menus_trucos as MT, progreso_protegido as PP, trucos as T

    p = nativas["_adulto"](app, pygame)
    p.cfg["permitir_trucos"] = True
    p.cfg["vida_realista"] = False
    # Formato de una partida adulta antigua que todavía no necesitó identidad vital.
    datos = copy.deepcopy(p.a_dict())
    datos["jugador"]["ciclo_vida"] = {}
    app.empezar_partida(datos)
    p = app.partida
    sin_cuerpo = not p.j.ciclo_vida
    p.truco_alternar(PP.TRUCO)
    identidad = sin_cuerpo and bool(p.j.ciclo_vida.get("jugador", {}).get("id")) and not p.cfg["vida_realista"]
    p.j.salud_max = p.j.salud = 150
    p.j.animo = 130
    p.j.hab["punteria"] = 7200
    MT._habilidades(p, T.POR_ID["habilidades"])
    menu = app.pila[-1]
    menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto.startswith("Puntería:"))
    app.inyectar(pygame.K_LEFT)
    mantiene = p.j.hab["punteria"] == 7200
    app.inyectar(pygame.K_RIGHT)
    sube = p.j.hab["punteria"] == 7800 and p.nivel("punteria") == 10
    app.cerrar(menu)
    p.danar_jugador(10000, p.pos())
    salud = p.j.salud == 150 and not p.transicion
    ident = C.cuerpo(p)["id"]
    app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = app.partida
    p.cfg["permitir_trucos"] = False
    p.j.animo = 150
    p.j.hab["punteria"] = 9000
    p.cfg["permitir_trucos"] = True
    p.j.animo = 20
    p.j.hab = {"punteria": 1}
    restaurado = p.j.animo == 150 and p.j.hab["punteria"] == 9000
    p.truco_alternar(PP.TRUCO)
    p.j.animo = 20
    apagado = p.j.animo == 20
    p.truco_alternar(PP.TRUCO)
    comprobar(recibo, "protected_progress_native_lifecycle",
              identidad and mantiene and sube and salud and restaurado and apagado
              and p.j.animo == 150 and C.cuerpo(p)["id"] == ident,
              legacy_identity_initialized=identidad, menu_floor=mantiene, extra_xp=sube, damage_floor=salud,
              first_write_after_permission=restaurado, immediate_disable=apagado)

    p = nativas["_adulto"](app, pygame)
    p.cfg["permitir_trucos"] = True
    p.cfg["invulnerable"] = False
    p.cfg["vida_realista"] = False
    p.j.blindaje, p.j.salud = 0, 3
    C.cuerpo(p)
    p.truco_alternar("inmortal")
    j, ident = p.j, C.cuerpo(p)["id"]
    antes = p.dia, p.reloj, p.j.stats["muertes"]
    p.danar_jugador(10000, p.pos())
    directo = p.app.partida is p and p.j is j and j.salud == 1 and not p.transicion
    v = p.crear_vehiculo("sedan", *p.pos(), 0, "aparcado")
    p._subir(v, False)
    p.explotar(v)
    comprobar(recibo, "immortal_native_damage_and_vehicle",
              directo and p.app.partida is p and p.j is j and C.cuerpo(p)["id"] == ident
              and math.isfinite(j.salud) and j.salud == 1 and not p.transicion
              and j.veh is None and v not in p.vehiculos
              and (p.dia, p.reloj, j.stats["muertes"]) == antes
              and not C.cuerpo(p).get("muerto") and not C.estado(p).get("muerte_pendiente")
              and not j.herencia_personaje and not p.truco("invencible") and not p.truco(PP.TRUCO),
              direct_fatal_damage_prevented=directo, destroyed_vehicle_exited=j.veh is None)
