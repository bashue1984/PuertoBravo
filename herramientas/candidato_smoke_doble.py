"""Sondas compilables del doble mortal: relevos, guardados y premio único."""
import copy

COMPROBACIONES = (
    "mortal_double_native_handoff_save",
    "mortal_double_native_reward_once",
    "mortal_double_native_retirement_guards",
)


def _al_juego(app, pygame):
    for _ in range(40):
        if app.pila and app.pila[-1] is app.partida:
            return
        app.inyectar(pygame.K_ESCAPE)
    raise RuntimeError("No se cerró el diálogo del relevo")


def _iniciar(app, pygame, nativas):
    from juego import doble_jugador as D
    p = nativas["_adulto"](app, pygame)
    p.cfg["permitir_trucos"] = p.cfg["varios_protagonistas"] = True
    p.cfg["vida_realista"] = p.cfg["muerte_permanente"] = False
    p.truco_alternar(D.TRUCO)
    return p


def _cambiar(app, pygame, p, propio=False):
    from juego import vida
    personaje = vida.personaje_propio("Luz", "Futura", "m",
        {"conduccion": 2, "punteria": 3, "resistencia": 2, "pesca": 1}, "fortaleza", "sam") if propio else "alex"
    o, texto = p.vp_crear(personaje, None if propio else "m")
    if o is None:
        raise RuntimeError(texto)
    if not p.vp_cambiar_a(o)[0]:
        raise RuntimeError("El relevo nativo fue rechazado")
    _al_juego(app, pygame)
    return app.partida


def _cargar(app, pygame, datos):
    app.empezar_partida(datos)
    _al_juego(app, pygame)
    app.paso(0)
    return app.partida


def ejecutar(app, pygame, recibo, comprobar, elegir, nativas):
    from juego import causas_combate as CC, ciclo_vida as C, doble_jugador as D
    from juego import doble_recompensa as R, menus_juego as MJ, realismo_npc as RN
    from juego import encuentros as E, menus_charla as MC

    casos = []
    for propio in (False, True):
        p = _iniciar(app, pygame, nativas)
        sin_relevo = p.sis.doble_jugador.actor is None and not p.j.comunidad.doble
        p = _cargar(app, pygame, copy.deepcopy(p.a_dict()))
        sin_relevo = sin_relevo and p.sis.doble_jugador.actor is None and not p.j.comunidad.doble
        p = _cambiar(app, pygame, p, propio)
        doble = p.sis.doble_jugador.actor
        if doble is None:
            comprobar(recibo, COMPROBACIONES[0], False, missing_native_actor=True)
        r = p.j.comunidad.doble["actual"]
        ident = r["id"]
        nativo = (
            sin_relevo and p.truco(D.TRUCO) and doble in p.personas
            and D.A.posicion(p, doble) == D.A.posicion(p)
            and doble.nombre == (p.j.nombre + " " + p.j.apellido).strip()
            and (doble.personaje, doble.genero, doble.voz) == (p.j.personaje, p.j.genero, p.j.voz)
            and r["dueno"] == C.cuerpo(p)["id"] != C.cuerpo(p, doble)["id"] == ident
            and C.cuerpo(p, doble) is not C.cuerpo(p)
            and not hasattr(doble, "trucos") and not hasattr(doble, "inventario"))
        p.j.arma = "punos"
        p.objetivo = doble
        app.inyectar(pygame.K_j)
        menu = app.pila[-1]
        conversacion = getattr(menu, "titulo", None) == "Hablas con " + p.j.nombre
        if not conversacion:
            comprobar(recibo, COMPROBACIONES[0], False, native_conversation_missing=True)
        elegir(app, pygame, "Saludar")
        memoria = copy.deepcopy(doble.ficha)
        conversacion = conversacion and memoria["frases"] > 0
        _al_juego(app, pygame)
        RN.herir(p, doble, 7, responsable=False)
        salud = doble.salud
        if not MJ.escribir_ranura(p, "8"):
            raise RuntimeError("No se guardó la ranura nativa del doble")
        p = _cargar(app, pygame, MJ.leer_ranura("8"))
        restaurado = p.sis.doble_jugador.actor
        casos.append(nativo and conversacion and restaurado is not None and restaurado is not doble
                     and restaurado._doble_id == ident and restaurado.salud == salud
                     and restaurado.ficha == memoria
                     and sum(getattr(q, "_doble_id", None) == ident for q in p.personas) == 1
                     and "recibo" not in p.j.comunidad.doble["actual"])
    comprobar(recibo, COMPROBACIONES[0], all(casos), builtin_and_custom=casos)

    p = _cambiar(app, pygame, _iniciar(app, pygame, nativas))
    doble = p.sis.doble_jugador.actor
    if doble is None:
        comprobar(recibo, COMPROBACIONES[1], False, missing_native_actor=True)
    r = p.j.comunidad.doble["actual"]
    snapshot = copy.deepcopy(r["premio"])
    p.j.arma = "punos"
    p.objetivo = doble
    app.inyectar(pygame.K_j)
    for _ in range(40):
        if doble.ficha["confianza"] >= 30:
            break
        elegir(app, pygame, "Preguntar por el barrio")
    elegir(app, pygame, "Pedirle el número y ser amigos")
    contacto = next(c for c in p.j.conocidos if c.get("doble_id") == doble._doble_id)
    _al_juego(app, pygame)
    MC.conocidos(p)
    llamada_antigua = next(o.accion for o in app.pila[-1].opciones
                          if o.texto.startswith(contacto["nombre"] + ", "))
    _al_juego(app, pygame)
    E.menu_quedar_conocido(p, contacto)
    cita_antigua = app.pila[-1].opciones[0].accion
    for truco in ("inmortal", "invencible", "progreso_protegido"):
        p.truco_alternar(truco)
    p.j.salud_max = p.j.salud = 400
    p.j.hab["punteria"] = 7000
    antes = p.j.salud, p.j.salud_max, p.j.hab["punteria"]
    recursos = p.j.dinero, p.j.banco
    RN.herir(p, doble, doble.salud + 1000, responsable=False)
    esperado = (antes[0] + snapshot["atributos"]["salud"],
                antes[1] + snapshot["atributos"]["salud_max"],
                antes[2] + snapshot["hab"]["punteria"])
    recibido = copy.deepcopy(r.get("recibo"))
    social_antes = copy.deepcopy((p.dia, p.reloj, p.j.dinero, p.j.animo, p.mv(),
                                 contacto["ultimo"], E.quedadas(p)))
    llamada_antigua()
    cita_antigua()
    contacto_inactivo = (
        "no responde" in p.llamar_conocido(contacto)
        and (p.dia, p.reloj, p.j.dinero, p.j.animo, p.mv(),
             contacto["ultimo"], E.quedadas(p)) == social_antes)
    _al_juego(app, pygame)
    premio = (
        doble.muerto and C.cuerpo(p, doble)["muerto"] and not C.cuerpo(p)["muerto"]
        and (p.j.salud, p.j.salud_max, p.j.hab["punteria"]) == esperado
        and r["estado"] == "cobrado" and recibido is not None
        and recibido["dueno"] == C.cuerpo(p)["id"] and recibido["doble"] == r["id"]
        and recibido["ganado"]["hab"]["punteria"] == snapshot["hab"]["punteria"]
        and r["premio"] == snapshot and (p.j.dinero, p.j.banco) == recursos and p.nivel("punteria") == 10)
    CC.baja(p, doble, False)
    p.sis.doble_jugador.baja(doble)
    una_vez = (p.j.salud, p.j.salud_max, p.j.hab["punteria"]) == esperado and r.get("recibo") == recibido
    if not MJ.escribir_ranura(p, "8"):
        raise RuntimeError("No se guardó el recibo del doble")
    p = _cargar(app, pygame, MJ.leer_ranura("8"))
    comprobar(recibo, COMPROBACIONES[1],
              premio and una_vez and contacto_inactivo and p.sis.doble_jugador.actor is None
              and "no responde" in p.llamar_conocido(next(c for c in p.j.conocidos
                                                       if c.get("doble_id") == contacto["doble_id"]))
              and p.j.comunidad.doble["actual"].get("recibo") == recibido
              and (p.j.salud, p.j.salud_max, p.j.hab["punteria"]) == esperado,
              snapshot_reward=premio, repeated_event_ignored=una_vez,
              dead_contact_callbacks_blocked=contacto_inactivo)

    p = _cambiar(app, pygame, _iniciar(app, pygame, nativas))
    primero = p.sis.doble_jugador.actor
    ident = primero._doble_id
    if not p.vp_cambiar_a(p.vp_otros[0])[0]:
        raise RuntimeError("No se pudo volver al protagonista anterior")
    _al_juego(app, pygame)
    p = app.partida
    segundo = p.sis.doble_jugador.actor
    if segundo is None:
        comprobar(recibo, COMPROBACIONES[2], False, missing_replacement=True)
    antes = R.capturar(p)
    sin_muerte = not primero.muerto and primero not in p.personas and segundo._doble_id != ident
    primero.muerto = True
    p.sis.doble_jugador.baja(primero)
    ajeno = R.capturar(p) == antes and "recibo" not in p.j.comunidad.doble["actual"]
    p.cfg["permitir_trucos"] = False
    RN.herir(p, segundo, segundo.salud + 1000, responsable=False)
    p.cfg["permitir_trucos"] = True
    CC.baja(p, segundo, False)
    p.sis.doble_jugador.baja(segundo)
    denegado = R.capturar(p) == antes and "recibo" not in p.j.comunidad.doble["actual"]
    if not p.vp_cambiar_a(p.vp_otros[0])[0]:
        raise RuntimeError("No se pudo repetir el relevo nativo")
    _al_juego(app, pygame)
    p = app.partida
    tercero = p.sis.doble_jugador.actor
    antes = R.capturar(p)
    p.truco_alternar(D.TRUCO)
    retirado = not tercero.muerto and tercero not in p.personas and p.sis.doble_jugador.actor is None
    p.truco_alternar(D.TRUCO)
    tercero.muerto = True
    CC.baja(p, tercero, False)
    comprobar(recibo, COMPROBACIONES[2],
              sin_muerte and ajeno and denegado and retirado and R.capturar(p) == antes
              and p.sis.doble_jugador.actor is None and "recibo" not in p.j.comunidad.doble["actual"],
              silent_replacement=sin_muerte, stale_owner_ignored=ajeno,
              denied_death_consumed=denegado, disabled_without_reward=retirado)
