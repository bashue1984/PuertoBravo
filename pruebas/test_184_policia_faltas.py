"""1.8.4, foro: de agente, la placa no se pierde por defenderte, y se sabe por qué un aviso acaba en exceso.

Antes, estando de servicio:
- defenderte de un atracador o de un rival que no era del aviso contaba como falta, y cada ráfaga, aparte: en unos
  segundos se llegaba al tope de apercibimientos y te quitaban la placa;
- devolverle el golpe a alguien de la calle que te había pegado primero era una agresión, y te expulsaban sin más;
- un aviso acababa en «has usado más fuerza de la debida» sin decir qué;
- al ir a volver, «hasta el día 11» no decía cuántos días faltaban.
Ahora hay una opción, «De agente, el rigor de asuntos internos»: normal (lo de serie), estricto (como antes) y tolerante.
"""
from juego import agente as AG, config

from pruebas.test_171_tanda5 import _agente, _armar, _aviso, _persona, _solo_avisos, _todo
from pruebas.test_183_policia import datos_de_serie  # noqa: F401


def _turno(robot, rigor="normal"):
    p = _agente(robot)
    p.cfg["policia_rigor"] = rigor
    assert p.ingresar_policia() and p.empezar_turno(p.lugares["comisaria"])
    return p, p.j


def test_la_opcion():
    assert config.POR_DEFECTO["policia_rigor"] == "normal"
    assert config.OPCIONES["policia_rigor"] == ["normal", "estricto", "tolerante"]
    for k in ("expulsion_puntos", "falta_cada", "peligro_metros"):
        assert AG.AJ(k) > 0
    for k in ("rendido", "golpes", "detener", "destrozado", "perdonado"):
        assert AG.AJ.lista("frases_exceso_" + k)


def test_defenderte_de_un_atracador_que_no_es_del_aviso(robot, datos_de_serie):
    p, j = _turno(robot)
    _persona(p, "civil", 6, estado="quieto")                       # un testigo
    malo = _persona(p, "enemigo", 8, nombre="Atracador", hostil=True, estado="ataca")
    malo.tag = "evento"
    _armar(p)
    for _ in range(5):                                            # varias ráfagas
        p._t_disparo_delito = -999.0
        p._ruido_disparo(*p.pos())
    p.danar_persona(malo, 9999)
    assert malo.muerto
    assert j.policia.get("apercibimientos", 0) == 0 and j.puntos_busqueda == 0 and p.de_servicio()


def test_un_mismo_lance_cuenta_una_vez(robot, datos_de_serie):
    p, j = _turno(robot)
    _persona(p, "civil", 6, estado="quieto")
    _armar(p)
    for _ in range(4):
        p._t_disparo_delito = -999.0
        p._ruido_disparo(*p.pos())
    assert j.policia["apercibimientos"] == 1 and p.de_servicio()
    p.t += AG.AJ("falta_cada") + 1
    p._t_disparo_delito = -999.0
    p._ruido_disparo(*p.pos())
    assert j.policia["apercibimientos"] == 2


def test_una_agresion_es_un_apercibimiento_salvo_con_el_rigor_estricto(robot, datos_de_serie):
    p, j = _turno(robot)
    civil = _persona(p, "civil", 4, estado="quieto")
    _persona(p, "civil", 6, estado="quieto")
    p.danar_persona(civil, 5)
    assert p.es_agente() and j.policia["apercibimientos"] == 1
    p.cfg["policia_rigor"] = "estricto"
    p.t += AG.AJ("falta_cada") + 1
    p.danar_persona(_persona(p, "civil", 3, estado="quieto"), 5)
    assert not p.es_agente()


def test_matar_a_alguien_de_la_calle_te_quita_la_placa_salvo_con_el_tolerante(robot, datos_de_serie):
    p, j = _turno(robot)
    _persona(p, "civil", 6, estado="quieto")
    p.danar_persona(_persona(p, "civil", 4, estado="quieto"), 9999)
    assert not p.es_agente()
    assert "hoy es el día" in p.ingreso_motivo() and "faltan" in p.ingreso_motivo()
    p._fin_persecucion()
    p.dia += int(AG.AJ("expulsion_dias")) + 1
    j.ciudadania = 60.0
    p.cfg["policia_rigor"] = "tolerante"
    assert p.ingresar_policia() and p.empezar_turno(p.lugares["comisaria"])
    p.danar_persona(_persona(p, "civil", 4, estado="quieto"), 9999)
    assert p.es_agente() and j.policia["apercibimientos"] == 1


def test_devolver_el_golpe_a_quien_te_ha_pegado_primero(robot, datos_de_serie):
    p, j = _turno(robot)
    _persona(p, "civil", 6, estado="quieto")
    q = _persona(p, "civil", 3, estado="quieto", agresor=True)
    p.danar_persona(q, 5)
    assert j.policia.get("apercibimientos", 0) == 0 and p.es_agente()
    p.terminar_turno()
    p.danar_persona(q, 5)                                          # y fuera de servicio, igual
    assert j.puntos_busqueda == 0


def test_el_exceso_dice_por_que_y_el_tolerante_no_lo_apunta(robot, datos_de_serie):
    p, j = _turno(robot)
    _solo_avisos(p, "robo")
    a = _aviso(robot, p)
    p._exceso(a, "golpes")
    p._aviso_fin("")
    assert j.policia["apercibimientos"] == 1 and AG.AJ.lista("frases_exceso_golpes")[0] in _todo(robot)
    p.cfg["policia_rigor"] = "tolerante"
    a = _aviso(robot, p)
    p._exceso(a, "detener")
    p._aviso_fin("")
    assert j.policia["apercibimientos"] == 1 and AG.AJ.lista("frases_exceso_detener")[0] in _todo(robot)
    assert any(f in _todo(robot) for f in AG.AJ.lista("frases_exceso_perdonado"))
    a = _aviso(robot, p)
    p._exceso(a, "rendido")                                        # abatir a quien se había rendido cuenta siempre
    p._aviso_fin("")
    assert j.policia["apercibimientos"] == 2


def test_la_pelea_que_va_a_por_ti_no_es_un_exceso(robot, datos_de_serie):
    p, j = _turno(robot)
    _solo_avisos(p, "pelea")
    a = _aviso(robot, p)
    j.x, j.y = a["lugar"].x, a["lugar"].y
    robot.frames(3)
    assert a["fase"] == "pelea"
    s = a["sospechosos"][0]
    s.salud -= 1                                                   # te metes a golpes
    robot.frames(2)
    assert a["fase"] == "actuar" and all(x.ha_resistido for x in a["sospechosos"])


# ---------------------------------------------------------------------- 1.8.4, foro: el pienso, desde el inventario
def test_dar_el_pienso_desde_el_inventario(robot):
    from juego import menus_juego
    from juego.entidades import Persona
    from pruebas.test_171_tanda5 import _empezar
    p = _empezar(robot)
    j = p.j
    j.perro, j.perro_hambre = "Toby", 80.0
    j.objetos["pienso"] = 2
    menus_juego.movil(p)
    m = robot.app.pila[-1]
    next(o for o in m.opciones if o.texto == "Inventario").accion()
    inv = robot.app.pila[-1]
    next(o for o in inv.opciones if o.texto == "Herramientas y equipo").accion()
    inv = robot.app.pila[-1]
    o = next(o for o in inv.opciones if o.texto.startswith("Raciones de pienso para Toby"))
    assert "Intro" in o.ayuda
    o.accion()                                                     # no está a tu lado: se dice cómo traerlo
    assert j.objetos["pienso"] == 2 and "no está a tu lado" in robot.app.voz.registro[-1]
    perro = Persona("perro", *p.mundo.punto_libre(j.x + 2, j.y), "Toby")
    p.personas.append(perro)
    perro.x, perro.y = j.x + 30, j.y
    o.accion()
    assert j.objetos["pienso"] == 2 and "no está a tu lado" in robot.app.voz.registro[-1]
    perro.x, perro.y = j.x + 2, j.y
    o.accion()
    assert j.objetos["pienso"] == 1 and j.perro_hambre < 80 and o.texto.endswith(": 1")
