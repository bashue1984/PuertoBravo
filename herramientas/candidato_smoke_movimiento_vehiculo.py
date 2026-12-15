"""Sondas del App real para D explícita y conducción cardinal opcional."""
COMPROBACIONES = ("vehicle_explicit_takeoff", "vehicle_cardinal_native_controls")


def _pasos(app, teclas=(), n=1):
    try:
        # La pulsación vincula cada flecha al vehículo actual, incluso tras otra partida.
        for tecla in teclas:
            app.inyectar(tecla, soltar=False)
        for _ in range(n):
            app.paso(.05)
            app.mez.render(256)
    finally:
        app.teclas.difference_update(teclas)


def _preparar(app, pygame, nativas, vuelo=False):
    p = nativas["_adulto"](app, pygame)
    p.cfg["conduccion"] = "libre"
    p.cfg["movimiento_vehiculo"] = "giro"
    p.cfg["vuelo_real"] = True
    app.vuelo_en_pruebas = True
    p.teletransportar(310., p.mundo.carril("H", 3, 1))
    p.vehiculos[:] = []
    v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    v.motor_apagado, v.arranque_hasta = False, None
    if vuelo:
        p.cfg["permitir_trucos"] = True
        p.truco_alternar("volar_con_cualquiera")
        _pasos(app)
    return p, v


def ejecutar(app, pygame, recibo, comprobar, elegir, nativas):
    p, v = _preparar(app, pygame, nativas, vuelo=True)
    xy = v.x, v.y
    _pasos(app, (pygame.K_UP,), 10)
    tierra = v.fase == "tierra" and v.alt == 0 and not p.en_el_aire() and (v.x, v.y) != xy
    app.inyectar(pygame.K_d)
    solicitado = v.fase == "despegue" and v.alt == 0
    _pasos(app)
    comprobar(recibo, "vehicle_explicit_takeoff",
              tierra and solicitado and v.alt > 0 and p.j.veh is v and not v.muerto,
              ground_after_up=tierra, d_requested_takeoff=solicitado, altitude=v.alt)

    p, v = _preparar(app, pygame, nativas)
    xy, rumbo = (v.x, v.y), v.rumbo
    _pasos(app, (pygame.K_LEFT,), 5)
    normal = p.cfg["movimiento_vehiculo"] == "giro" and (v.x, v.y) == xy and v.rumbo == rumbo
    p.cfg["movimiento_vehiculo"] = "brujula"
    _pasos(app, (pygame.K_LEFT,), 10)
    comprobar(recibo, "vehicle_cardinal_native_controls",
              normal and v.x < xy[0] and abs(v.y - xy[1]) < .001 and v.rumbo == 270.
              and v.vel > 0 and p.j.veh is v and not p.en_el_aire(),
              default_turning_preserved=normal, x_before=xy[0], x_after=v.x)
