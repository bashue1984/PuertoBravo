"""Issue 141 (1.8.6): oficios que se juegan, y metas de vida con su resumen."""
from juego import config, metas as MT, oficios_jugados as OF


def _contestar(robot, nota="bien", tope=20):
    """Contesta los casos de la jornada eligiendo siempre la respuesta con esa nota."""
    from juego.menus import Menu
    for _ in range(tope):
        m = robot.app.pila[-1]
        if not isinstance(m, Menu) or m.escapable:
            return
        caso = next(c for o in OF.oficios() for c in o["casos"] if c["texto"] == m.titulo)
        buena = next(x["t"] for x in caso["opciones"] if x["nota"] == nota)
        next(o for o in m.opciones if o.texto == buena).accion()


def test_los_trece_oficios_estan_en_los_datos(robot):
    robot.nueva_partida()
    ids = {o["id"] for o in OF.oficios() if not o.get("turbio") and not o.get("adultos")}
    assert ids == {"enfermero", "medico", "abogado", "periodista", "fotografo", "profesor", "socorrista", "cocinero", "dj", "cartero", "guia", "guardacostas", "soldado",
                   "carretera_mantenimiento", "carretera_cocina", "carretera_reparto", "carretera_tienda"}
    for o in OF.oficios():
        assert len(o["casos"]) >= (2 if o["id"] in {"carretera_mantenimiento", "carretera_cocina", "carretera_reparto", "carretera_tienda"} else 4) and all(sorted(x["nota"] for x in c["opciones"]) == ["bien", "mal", "regular"] for c in o["casos"])
    assert config.POR_DEFECTO["oficios_jugados"] is True


def test_una_jornada_de_periodista_se_cobra_y_sube_de_nivel(robot):
    p = robot.nueva_partida()
    of = p.sis.oficios
    l = p.lugares["periodico"]
    assert any("periodista" in o.texto for o in of.opciones_lugar(l))
    o = OF.oficio("periodista")
    dinero = p.j.dinero + p.j.banco
    of.jornada(o)
    _contestar(robot)
    assert p.j.dinero + p.j.banco > dinero and "Acaba tu jornada" in robot.dicho()
    assert "Hoy ya has trabajado" in (of.jornada(o) or robot.dicho())
    reg = of.registro(o)
    reg["bien"] = OF.AJ.entero("categoria_jornadas") * 2
    reg["ultima"] = -1
    of.jornada(o)
    _contestar(robot)
    assert reg["categoria"] >= 2


def test_los_requisitos(robot):
    p = robot.nueva_partida()
    of = p.sis.oficios
    assert "grado" in of.motivo(OF.oficio("abogado")).lower() or "estudios" in of.motivo(OF.oficio("abogado"))
    assert of.motivo(OF.oficio("medico"))                         # antes, diez jornadas de enfermería
    assert of.motivo(OF.oficio("socorrista"))                     # hace falta estar en forma


def test_las_metas_se_eligen_y_se_cumplen(robot):
    p = robot.nueva_partida()
    mt = p.sis.metas
    p.j.metas.activas.append("ahorro")
    p.j.banco = 200000
    animo = p.j.animo
    mt._al_dia(p.dia + 1)
    assert "ahorro" in p.j.metas.cumplidas and p.j.animo > animo and "Meta cumplida" in robot.dicho()


def test_el_resumen_de_la_semana(robot):
    p = robot.nueva_partida()
    mt = p.sis.metas
    mt._al_dia(p.dia)
    p.j.banco += 5000
    p.j.stats["misiones"] = p.j.stats.get("misiones", 0) + 2
    mt._al_dia(p.dia + 7)
    assert p.j.metas.resumenes and "has ganado" in p.j.metas.resumenes[-1] and "2 misiones" in p.j.metas.resumenes[-1]
    assert config.OPCIONES["metas_vida"] == ["semana", "estacion", "no"] and MT.metas()
