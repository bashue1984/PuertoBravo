"""Issue 114 (1.8.5): votar y ser miembro de mesa, los horarios de los sitios con horario propio, ir al baño, el ritmo
del hambre, la sed y el sueño, y la luz y el agua de las casas alquiladas. Y los fallos de las issues 112 (el taxi que
cobraba cientos de carreras en un mirador) y 113 (el laboratorio que se cobraba en cada pulsación), y los mensajes 978 y
982 del foro (qué misión abre un sitio cerrado; los motivos de la alcaldía por separado)."""
from juego import bano, config, encuentros, votar
from juego.menus import Opcion


def _partida(robot, **cfg):
    p = robot.nueva_partida()
    for k, v in dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada").items():
        p.cfg[k] = v
    for k, v in cfg.items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.personas = []
    p.t_poblar = 1e9
    return p


def _oir(robot):
    reg = robot.app.voz.registro
    out = " | ".join(reg)
    del reg[:]
    return out


def test_opciones_de_serie():
    assert config.POR_DEFECTO["elecciones_votar"] == "todo" and config.OPCIONES["elecciones_votar"] == ["todo", "votar", "no"]
    assert config.POR_DEFECTO["ir_al_bano"] == "sin_apuros" and config.POR_DEFECTO["ritmo_necesidades"] == "suave"


# ------------------------------------------------------------------ votar
def _campana(p, jornada=True):
    p.cfg["politica_municipal"] = "efectos"
    ca = p._po_campana()
    assert ca
    p.poc()["eleccion"] = p.dia + (1 if jornada else 3)
    return ca


def test_votar_suma_al_candidato_una_sola_vez(robot):
    p = _partida(robot)
    ca = _campana(p)
    c = ca["cands"][0]
    antes = ca["apoyo"][c]
    assert "Metes el sobre" in p.sis.votar.votar(c)
    assert ca["apoyo"][c] > antes and p.j.votar.votado == c
    assert p.sis.votar.votar(c) == "Ya has votado en estas elecciones."
    assert ca["apoyo"][c] == antes + votar.AJ("voto_puntos")


def test_en_el_ayuntamiento_se_vota_en_la_jornada(robot):
    p = _partida(robot)
    _campana(p)
    pb = p.alc_pb()
    l = p.alc_despacho(pb)
    p.reloj = 11 * 60
    textos = [o.texto for o in p.sis.votar.opciones_lugar(l)]
    assert any("Votar" in t for t in textos)
    p.reloj = 23 * 60
    assert not any("Votar en" in o.texto for o in p.sis.votar.opciones_lugar(l))


def test_por_correo_antes_de_la_jornada(robot):
    p = _partida(robot)
    _campana(p, jornada=False)
    textos = [o.texto for o in p.sis.votar.opciones_movil(Opcion, lambda f: f, None)]
    assert any("correo" in t for t in textos) and any("miembro de mesa" in t for t in textos)


def test_la_mesa_el_sorteo_la_formacion_y_la_dieta(robot):
    p = _partida(robot)
    _campana(p, jornada=False)
    s = p.sis.votar
    siempre = type("R", (), {"random": lambda self: 0.0, "choice": lambda self, x: x[0]})()
    assert "Te ha tocado" in s.mirar_sorteo(siempre)
    assert p.j.votar.mesa == "toca"
    s.formacion()
    assert p.j.votar.mesa == "formado"
    p.dia = p.poc()["eleccion"] - 1                           # llega la jornada electoral
    dinero = p.j.dinero
    t = s.mesa(None)
    assert "dieta" in t and p.j.dinero == dinero + votar.AJ.entero("mesa_dieta") and p.j.votar.mesa == "hecha"


def test_la_trampa_en_la_mesa_si_te_pillan_multa(robot):
    p = _partida(robot)
    ca = _campana(p)
    st = p.j.votar
    p.sis.votar._st()
    st.mesa = "toca"
    c = ca["cands"][0]
    p.j.dinero = 10000
    pillado = type("R", (), {"random": lambda self: 0.0})()
    t = p.sis.votar.mesa(c, pillado)
    assert "multa" in t and p.j.dinero == 10000 - votar.AJ.entero("fraude_multa")


def test_si_no_vas_a_la_mesa_multa(robot):
    p = _partida(robot)
    _campana(p)
    p.sis.votar._st()
    p.j.votar.mesa = "toca"
    p.j.dinero = 1000
    p.sis.votar._al_dia(p.j.votar.eleccion)
    assert p.j.votar.mesa == "faltado" and p.j.dinero == 1000 - votar.AJ.entero("falta_multa")


def test_con_no_no_hay_votos(robot):
    p = _partida(robot, elecciones_votar="no")
    _campana(p)
    assert p.sis.votar.opciones_movil(Opcion, lambda f: f, None) == []


# ------------------------------------------------------------------ el baño y el ritmo
def test_las_ganas_avisan_y_se_va_al_bano(robot):
    p = _partida(robot, vida_realista=True)
    _oir(robot)
    p.sis.bano.pasar(60 * bano.AJ("horas") * bano.AJ("aviso") / 100.0 + 5)
    assert "ganas de ir al baño" in _oir(robot)
    assert "Usar el váter" in [o.texto for o in p.sis.bano.opcion_casa(Opcion)]
    assert "baño" in p.sis.bano.ir(None) and p.j.bano.ganas == 0


def test_beber_da_ganas(robot):
    p = _partida(robot, vida_realista=True)
    p.j.sed = 80
    p.ha_bebido(70)
    assert p.j.bano.ganas > 0


def test_sin_apuros_nunca_se_escapa_y_realista_si(robot):
    p = _partida(robot, vida_realista=True)
    p.sis.bano.pasar(60 * bano.AJ("horas") * 3)
    assert p.j.bano.ganas == 100 and p.j.suciedad < 100
    p.cfg["ir_al_bano"] = "realista"
    p.j.bano.ganas = 99
    p.sis.bano.pasar(60)
    assert p.j.bano.ganas == 0 and p.j.suciedad == 100


def test_el_servicio_de_un_bar_cuesta_y_el_hotel_no(robot):
    p = _partida(robot, vida_realista=True)
    bar = next(l for l in p.mundo.lugares.values() if l.tipo == "bar")
    a, b = sorted((bano.AJ.entero("precio_min"), bano.AJ.entero("precio_max")))
    assert a <= p.sis.bano.precio(bar) <= b
    hotel = next(l for l in p.lugares.values() if l.tipo == "hotel")
    assert p.sis.bano.precio(hotel) == 0
    p.j.bano.ganas = 80
    assert any("Ir al baño" in o.texto for o in p.sis.bano.opciones_lugar(bar))


def test_el_ritmo_suave_y_el_dia_corto(robot):
    p = _partida(robot, vida_realista=True, ritmo_necesidades="realista")
    assert p.ritmo_cuerpo() == 1.0
    p.cfg["ritmo_necesidades"] = "suave"
    suave = p.ritmo_cuerpo()
    assert suave < 1.0
    p.cfg["duracion_dia"] = "corto"
    assert p.ritmo_cuerpo() < suave
    p.j.hambre = 0
    p.pasar_necesidades(60)
    assert 0 < p.j.hambre < 60 * 100.0 / (14 * 60)


# ------------------------------------------------------------------ horarios, casas alquiladas
def test_la_biblioteca_dice_su_horario(robot):
    from juego import biblioteca
    p = _partida(robot)
    lid = (biblioteca.AJ.lista("lugares") or [None])[0]
    l = p.lugares.get(lid)
    assert l is not None
    p.cfg["horarios"] = "apagado"
    p.reloj = 3 * 60
    t = encuentros.horario_consulta(p, l)
    assert t and "Ahora está cerrado" in t


def test_la_luz_y_el_agua_de_una_casa_alquilada_no_se_cobran(robot):
    p = _partida(robot, impuestos_facturas=True)
    casas = [l for l in p.mundo.lugares.values() if l.tipo == "casa"][:2]
    for l in casas:
        if l.id not in p.j.propiedades:
            p.j.propiedades.append(l.id)
    luz = lambda: next((e for c, e in p.hon_cobro_detalle() if "luz" in c), 0)
    antes = luz()
    p.j.alquiladas[casas[0].id] = {"desde": p.dia, "renta": 40, "inquilino": "X", "cobrado": 0}
    assert luz() < antes


# ------------------------------------------------------------------ issues 112 y 113, foro 978
def test_sin_sitios_lejos_no_hay_taxi(robot):
    p = _partida(robot)
    x, y = p.pos()
    assert p.hay_destinos()
    lejos = [l for l in p.mundo.lugares.values()]
    for l in lejos:
        l.x, l.y = x + 1, y + 1
    assert not p.hay_destinos()


def test_el_laboratorio_no_se_cobra_dos_veces(robot):
    from juego import laboratorio
    p = _partida(robot, adultos=True)
    casa = p.lugares.get(p.j.propiedades[0]) if p.j.propiedades else None
    assert casa is not None and laboratorio.puede_montar(p, casa)
    p.j.dinero = 100000
    ops = laboratorio.opciones_casa(p, casa, None, Opcion)
    ops[0].accion()
    dinero = p.j.dinero
    ops[0].accion()
    assert p.j.dinero == dinero and p.j.laboratorios.count(casa.id) == 1


def test_un_sitio_cerrado_dice_que_mision_lo_abre(robot):
    from juego.menus_lugar import cerrado_hasta
    p = _partida(robot)
    l = p.lugares.get("almacen_rusa")
    assert "«" in cerrado_hasta(p, l)
