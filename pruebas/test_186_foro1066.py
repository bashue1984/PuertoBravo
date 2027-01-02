"""1.8.6, foro, mensaje 1066 (y el registro de la 1073): el tope de la banda crece con las sedes, cada sede tiene un uso, la
compra de una sede igual pide confirmar, una avería arreglada no se cobra otra vez y un registro sin nada lo dice así."""
from juego import banda_propia as BP, sistemas
from juego.menus import Menu
from pruebas.test_185_sedes import _banda, _comprar


def test_el_tope_crece_con_cada_sede_de_mas_segun_la_opcion(robot):
    p = _banda(robot.nueva_partida())
    BP.MODO_TOPE["modo"] = "sedes"
    _comprar(p)
    base = BP.AJ.entero("tope")
    assert BP.tope(p.j) == base
    _comprar(p)
    _comprar(p)
    assert BP.tope(p.j) == base + 2 * BP.AJ.entero("tope_por_sede")
    BP.MODO_TOPE["modo"] = "fijo"
    assert BP.tope(p.j) == base
    BP.MODO_TOPE["modo"] = "sin"
    assert BP.tope(p.j) == BP.AJ.entero("tope_sin")
    BP.MODO_TOPE["modo"] = "sedes"
    p.cfg["banda_tope"] = "fijo"
    p.sis.sedes._al_tiempo(0.0, dt=0.0)
    assert BP.MODO_TOPE["modo"] == "fijo"
    BP.MODO_TOPE["modo"] = "sedes"
    assert "Cada sede más sube" in sistemas.sin_sitio_en_banda(p.j) or BP.cupo(p.j) < BP.tope(p.j)


def test_comprar_una_sede_igual_pide_confirmar(robot):
    p = _banda(robot.nueva_partida())
    _comprar(p)
    from juego import menus_banda
    from juego.menus import Opcion
    menus_banda.menu_sede(p, Menu, Opcion)
    m = robot.app.pila[-1]
    o = next(o for o in m.opciones if "tienes 1" in (o.texto() if callable(o.texto) else o.texto))
    antes = len(p.sis.sedes.lista())
    o.accion()
    c = robot.app.pila[-1]
    assert "¿Comprar otra?" in (c.titulo() if callable(c.titulo) else c.titulo) and len(p.sis.sedes.lista()) == antes
    c.opciones[1].accion()                                       # No
    assert len(p.sis.sedes.lista()) == antes


def test_cada_sede_tiene_su_uso(robot):
    p = _banda(robot.nueva_partida())
    _comprar(p)
    x = p.sis.sedes.lista()[0]
    x["uso"] = "entrenamiento"
    p.sis.sedes._entrenar(p.dia)
    assert sum(int(f.get("meritos", 0)) for f in p.banda_fichas()) == min(3, len(p.banda_fichas())) * sedes_aj("entreno_meritos")
    x["uso"] = "reclutamiento"
    assert p.sis.sedes.factor_candidatos() > 1.0
    x["uso"] = "escondite"
    p.j.estrellas = 2
    l = p.lugares.get(x.get("lugar")) or next(l for l in p.lugares.values() if p.sis.sedes.sede_de_lugar(l) is x)
    p.sis.sedes.menu_lugar(p, l)
    assert p.j.estrellas == 0


def sedes_aj(k):
    from juego import sedes_banda
    return sedes_banda.AJ.entero(k)


def test_un_registro_sin_nada_lo_dice_asi(robot, monkeypatch):
    p = _banda(robot.nueva_partida())
    _comprar(p)
    p.j.arsenal.armas.clear()
    from juego import sedes_banda
    monkeypatch.setattr(sedes_banda.random, "random", lambda: 0.0)          # hoy toca registro
    p.sis.sedes._registro_policia(p.dia)
    dicho = robot.dicho()
    assert "no ha encontrado nada irregular" in dicho and "0 armas" not in dicho


def test_una_averia_arreglada_no_se_cobra_otra_vez(robot):
    p = robot.nueva_partida()
    l = next(l for l in p.lugares.values() if l.tipo == "negocio")
    p.j.propiedades.append(l.id)
    p.j.desgaste.locales[l.id] = "una gotera"
    p.j.dinero = 5000
    arreglar = p.sis.desgaste.opciones_lugar(l)[0].accion
    arreglar()
    dinero = p.j.dinero
    arreglar()
    assert p.j.dinero == dinero and "Ya está arreglado" in robot.dicho()


def _textos_menu(robot):
    return [o.texto() if callable(o.texto) else str(o.texto) for o in robot.app.pila[-1].opciones]


def test_el_movil_dice_que_casas_y_negocios_necesitan_atencion(robot):
    """Una avería en una casa o un negocio se decía a medianoche y solo se veía entrando en el sitio: si te perdías el aviso,
    no había otro sitio donde verla. Ahora sale en el móvil mientras esté por arreglar."""
    from juego import menus_movil
    p = robot.nueva_partida()
    l = next(l for l in p.lugares.values() if l.tipo == "negocio")
    p.j.propiedades.append(l.id)
    menus_movil.movil(p)
    assert not any(t.startswith("Necesitan atención") for t in _textos_menu(robot))      # sin averías, no sale
    robot.app.cerrar(robot.app.pila[-1])
    p.j.desgaste.locales[l.id] = "la caldera rota"
    menus_movil.movil(p)
    m = robot.app.pila[-1]
    op = next(o for o in m.opciones if (o.texto() if callable(o.texto) else str(o.texto)) == "Necesitan atención: 1")
    op.accion()
    linea = next(o for o in robot.app.pila[-1].opciones if str(o.texto).startswith(p.nombre_lugar(l)))
    assert "la caldera rota" in str(linea.texto) and "Arreglarlo" in str(linea.texto)
    linea.accion()
    assert p.gps and p.gps["nombre"] == l.nombre                  # Intro lo marca en el GPS
    p.j.dinero = 5000
    p.sis.desgaste.opciones_lugar(l)[0].accion()                   # se arregla allí, como siempre
    assert not p.sis.desgaste.pendientes() and not p.sis.desgaste.opciones_movil(lambda *a, **k: a)
