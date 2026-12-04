"""1.8.4, foro: «si me compro otra casa, ¿puedo vender la casa en la que estaba viviendo?». Sin conexión las casas no se
podían vender. Ahora sí, cualquiera tuya, también la que usas o en la que vives con tu pareja, si te queda otra donde
vivir: te mudas a la otra con tus cosas (armario, despensa y garaje), la hipoteca se descuenta y la casa vuelve a estar
en venta. Con su opción."""
from juego import config, opciones_dep as dep, venta_casa as VC
from juego.menus import Menu


def _partida(robot):
    p = robot.nueva_partida()
    for k, v in dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada", pareja_familiar=True).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.personas = []
    p.t_poblar = 1e9
    casas = sorted((l for l in p.lugares.values() if l.tipo == "casa" and int(l.get("precio", 0) or 0) > 0 and l.mapa == p.mundo.id
                    and int(l.get("garaje", 0) or 0) >= 2), key=lambda l: l.id)
    return p, casas[0], casas[1]


def test_la_unica_casa_no_se_vende(robot):
    p, a, b = _partida(robot)
    p.j.propiedades[:] = [a.id]
    assert VC.se_vende(p, a)
    assert "única casa" in VC.motivo(p, a)
    assert VC.vender(p, a) is None and a.id in p.j.propiedades


def test_con_otra_casa_se_vende_la_tuya_y_te_mudas(robot):
    p, a, b = _partida(robot)
    p.j.propiedades[:] = [a.id, b.id]
    p.almacen(a.id)["dinero"] = 50
    p.almacen(a.id)["objetos"].append({"id": "reloj"})
    p.j.despensa[a.id] = [{"id": "atun", "n": 2, "cad": 0}]
    p.j.garajes[a.id] = [{"modelo": "sedan", "nombre": "Sedán"}]
    p.j.muebles[a.id] = ["sofa"]
    dinero = p.j.dinero
    euros = VC.precio(p, a)
    assert euros == int(int(a.get("precio")) * 0.75) + int(600 * 0.4)
    t = VC.vender(p, a, b)
    assert t and str(euros) in t
    assert a.id not in p.j.propiedades and p.j.dinero == dinero + euros
    assert p.almacen(b.id)["dinero"] == 50 and p.almacen(b.id)["objetos"]
    assert p.j.despensa[b.id][0]["id"] == "atun" and p.j.garajes[b.id][0]["modelo"] == "sedan"
    assert a.id not in p.j.garajes and a.id not in p.j.muebles


def test_si_vives_alli_con_tu_pareja_os_mudais_juntos(robot):
    p, a, b = _partida(robot)
    p.j.propiedades[:] = [a.id, b.id]
    p.j.pareja = p.j.convive = "lucia"
    p.j.convive_casa = a.id
    p.relacion("lucia")["afinidad"] = 80
    assert VC.motivo(p, a) == ""
    t = VC.vender(p, a, b)
    assert t and "Lucía" in t
    assert p.j.convive_casa == b.id and a.id not in p.j.propiedades


def test_la_hipoteca_se_descuenta(robot):
    p, a, b = _partida(robot)
    p.j.propiedades[:] = [a.id, b.id]
    p.j.creditos.append({"tipo": "hipoteca", "lugar": a.id, "cuota": 100, "quedan": 10, "prox": p.dia + 7, "impagos": 0, "atraso": 0})
    dinero = p.j.dinero
    euros = VC.precio(p, a) - 950
    VC.vender(p, a, b)
    assert p.j.dinero == dinero + euros and not p.j.creditos


def test_garaje_lleno_en_la_otra_no_deja(robot):
    p, a, b = _partida(robot)
    p.j.propiedades[:] = [a.id, b.id]
    p.j.garajes[a.id] = [{"modelo": "sedan"}] * (int(b.get("garaje")) + 1)
    assert "garaje" in VC.motivo(p, a, b)
    assert VC.motivo(p, a, con_garaje=False) == ""


def test_alquilada_y_opcion_no(robot):
    p, a, b = _partida(robot)
    p.j.propiedades[:] = [a.id, b.id]
    p.cfg["venta_casas"] = "no"
    assert not VC.se_vende(p, a)
    p.cfg["venta_casas"] = "barata"
    assert VC.precio(p, a) == int(int(a.get("precio")) * 0.55)


def test_desde_el_menu_de_la_casa(robot):
    import pygame
    p, a, b = _partida(robot)
    p.j.propiedades[:] = [a.id, b.id]
    p.j.x, p.j.y = a.x, a.y
    ops = VC.opciones_casa(p, a, Menu, __import__("juego.menus", fromlist=["x"]).Opcion, lambda: None)
    assert ops and ops[0].ayuda
    dinero = p.j.dinero
    ops[0].accion()
    m = robot.app.pila[-1]
    assert isinstance(m, Menu)
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto.startswith("Sí"))
    robot.tecla(pygame.K_RETURN)
    assert a.id not in p.j.propiedades and p.j.dinero > dinero


def test_opcion_y_datos():
    from juego import mundo as M
    M.cargar_datos()
    assert config.POR_DEFECTO["venta_casas"] == "normal"
    assert config.OPCIONES["venta_casas"] == ["normal", "barata", "cara", "no"]
    assert "venta_casas" in dep.FOTO
    assert VC.AJ("precio_pct") == 75
    from editor import esquema
    assert "ajuste_venta_casa" in esquema.ESQUEMAS


def test_sale_en_el_menu_de_la_puerta(robot):
    from juego import menus_juego
    p, a, b = _partida(robot)
    p.j.propiedades[:] = [a.id, b.id]
    if p.mundo.id != a.mapa:
        p.cambiar_mapa(a.mapa, a.x, a.y)
    p.j.x, p.j.y = a.x, a.y
    menus_juego._casa(p, a)
    m = robot.app.pila[-1]
    assert any(o.texto.startswith("Vender la casa") for o in m.opciones), [o.texto for o in m.opciones]
