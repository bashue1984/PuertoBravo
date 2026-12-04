"""1.8.4, foro: te pueden robar el vehículo aparcado en la calle. El riesgo depende del barrio, la hora, la seguridad del
coche, tu fama y tus enemigos; en el taller se montan alarma, inmovilizador y localizador; los aparcamientos vigilados lo
protegen; y cuando te lo roban, lo denuncias (la policía lo busca o el seguro paga) o lo buscas tú en una misión."""
import random

from juego import config, robo_vehiculos as RB, sistemas

from pruebas.test_171_tanda5 import _empezar
from pruebas.test_183_policia import datos_de_serie  # noqa: F401


class _Siempre(random.Random):
    """Un azar que siempre dice lo mismo: random() devuelve `x`."""

    def __init__(self, x):
        super().__init__(1)
        self.x = x

    def random(self):
        return self.x


def _coche(p, lugar="ayuntamiento", mejoras=None, lejos=True):
    l = p.lugares[lugar]
    if l.mapa != p.mundo.id:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    x, y, d = p.mundo.plaza_junto_a(l)
    v = p.crear_vehiculo("sedan", x, y, d, "aparcado")
    assert p.hacer_mio(v, callar=True)
    if mejoras:
        sistemas.poner(v, mejoras)
    if lejos:                                                    # el jugador, lejos del coche
        p.teletransportar(x + 300 if p.mundo.transitable(x + 300, y) else x, y + 300)
    return v


def _barrio(p, ident):
    return next(b for b in p.mundo.barrios if b["id"] == ident)


def _punto_en(p, bid):
    """Un punto de calle del barrio dado."""
    b = _barrio(p, bid)
    for l in p.mundo.lugares.values():
        if "xy" not in l.d and p.mundo.barrio(l.x, l.y) is b:
            x, y, _d = p.mundo.plaza_junto_a(l)
            if p.mundo.barrio(x, y) is b:
                return x, y
    raise AssertionError(bid)


def test_opciones_datos_y_taller():
    from juego import mundo as M
    M.cargar_datos()
    assert config.POR_DEFECTO["robo_vehiculos"] == "moderado"
    assert config.OPCIONES["robo_vehiculos"] == ["moderado", "bajo", "alto", "no"]
    assert config.POR_DEFECTO["robo_vehiculos_recuperar"] == "mixto"
    assert config.OPCIONES["robo_vehiculos_recuperar"] == ["mixto", "pacifico", "duro"]
    for ef in RB.SEGURIDAD:
        assert any(m["efecto"] == ef for m in sistemas.MEJORAS.values()), ef
    assert RB.BARRIOS["puerto"] > RB.BARRIOS["colina"]
    assert "hotel" in RB.VIGILADOS
    for k in ("frases_descubres", "frases_que_hacer", "frases_recuperado", "frases_perdido"):
        assert RB.AJ.lista(k)


def test_el_taller_ofrece_la_seguridad_solo_con_la_opcion(robot, datos_de_serie):
    from juego.menus import Opcion
    p = _empezar(robot)
    v = _coche(p, lejos=False)
    textos = " ".join(o.texto if isinstance(o.texto, str) else o.texto() for o in sistemas.opciones_taller(p, v, Opcion)).lower()
    assert "alarma" in textos and "inmovilizador" in textos and "localizador" in textos
    p.cfg["robo_vehiculos"] = "no"
    textos = " ".join(o.texto if isinstance(o.texto, str) else o.texto() for o in sistemas.opciones_taller(p, v, Opcion)).lower()
    assert "localizador" not in textos and "alarma" not in textos


def test_el_riesgo_depende_del_barrio_la_hora_la_seguridad_y_la_opcion(robot, datos_de_serie):
    p = _empezar(robot)
    v = _coche(p)
    m = p.mundo
    xp, yp = _punto_en(p, "puerto")
    xc, yc = _punto_en(p, "colina")
    assert p.rb_riesgo(v, m, xp, yp, hora=3) > p.rb_riesgo(v, m, xc, yc, hora=3)
    assert p.rb_riesgo(v, m, xp, yp, hora=3) > p.rb_riesgo(v, m, xp, yp, hora=12)          # de noche, más
    sin = p.rb_riesgo(v, m, xp, yp, hora=12)
    sistemas.poner(v, {"alarma": 1})
    assert p.rb_riesgo(v, m, xp, yp, hora=12) < sin                                        # la alarma disuade
    p.j.reputacion = 100
    assert p.rb_riesgo(v, m, xp, yp, hora=12) < sin * 0.75                                 # a quien temen no le tocan el coche
    p.j.reputacion = 0
    p.j.rep_bandas["Los Calaveras"] = -80
    assert p.rb_riesgo(v, m, xp, yp, hora=12) > p.rb_riesgo(v, m, xc, yc, hora=12)
    p.cfg["robo_vehiculos"] = "no"
    assert p.rb_riesgo(v, m, xp, yp, hora=3) == 0
    p.cfg["robo_vehiculos"] = "alto"
    alto = p.rb_riesgo(v, m, xp, yp, hora=3)
    p.cfg["robo_vehiculos"] = "bajo"
    assert p.rb_riesgo(v, m, xp, yp, hora=3) < alto


def test_aparcamiento_vigilado_protege_y_cobra(robot, datos_de_serie):
    p = _empezar(robot)
    hotel = next(l for l in p.mundo.lugares.values() if l.tipo == "hotel" and "xy" not in l.d)
    v = _coche(p, hotel.id)
    assert p.rb_vigilado(p.mundo, v.x, v.y) is hotel
    assert p.rb_riesgo(v, p.mundo, v.x, v.y, hora=3) == 0
    assert not any(c[0] is v for c in p.rb_candidatos() if p.rb_riesgo(*c) > 0)
    antes = p.j.dinero + p.j.banco
    p.dia_robos()
    assert p.j.dinero + p.j.banco == antes - RB.VIGILADOS["hotel"]
    assert p.j.stats.get("vigilado_pagado") == RB.VIGILADOS["hotel"]


def test_al_bajarte_en_un_aparcamiento_vigilado_se_dice(robot, datos_de_serie):
    p = _empezar(robot)
    hotel = next(l for l in p.mundo.lugares.values() if l.tipo == "hotel" and "xy" not in l.d)
    v = _coche(p, hotel.id, lejos=False)
    p._subir(v, False, callar=True)
    robot.frames(2)
    p.salir_vehiculo(forzado=True)
    robot.frames(2)
    assert "aparcamiento vigilado" in robot.dicho().lower()


def test_te_lo_roban_y_lo_descubres_al_volver(robot, datos_de_serie):
    p = _empezar(robot)
    v = _coche(p)
    x, y = v.x, v.y
    r = p.rb_intento(v, p.mundo, x, y, rng=_Siempre(0.99))
    assert r is not None and not r["sabido"]
    assert v not in p.vehiculos and v not in p.mis_vivos()
    assert r["ficha"]["modelo"] == "sedan" and p.lug(r["escondite"]) is not None
    p.teletransportar(x, y)
    robot.frames(2)
    assert r["sabido"]
    assert "te lo han robado" in robot.dicho().lower()
    from juego.menus import Opcion
    assert RB.opciones_movil(p, Opcion)                                    # arriba del móvil, mientras no lo denuncies


def test_el_inmovilizador_y_la_alarma_lo_impiden(robot, datos_de_serie):
    p = _empezar(robot)
    v = _coche(p, mejoras={"inmovilizador": 1, "alarma": 2})
    assert p.rb_intento(v, p.mundo, v.x, v.y, rng=_Siempre(0.0)) is None   # el inmovilizador no le deja arrancarlo
    assert v in p.vehiculos
    assert "inmovilizador" in robot.dicho().lower()                       # la alarma del segundo nivel te avisa al móvil
    v2 = _coche(p, "comisaria", mejoras={"alarma": 1})
    p.teletransportar(v2.x + 5, v2.y)
    assert p.rb_intento(v2, p.mundo, v2.x, v2.y, rng=_Siempre(0.0)) is None      # la alarma: sale corriendo
    assert "alarma" in robot.dicho().lower()


def test_con_localizador_lo_sabes_y_vas_derecho(robot, datos_de_serie):
    p = _empezar(robot)
    p.cfg["robo_vehiculos_recuperar"] = "duro"
    v = _coche(p, mejoras={"localizador": 1})
    r = p.rb_intento(v, p.mundo, v.x, v.y, rng=_Siempre(0.99))
    assert r["sabido"] and r["localizador"]
    assert "localizador" in robot.dicho().lower()
    assert p.rb_buscar(r["id"])
    pasos = p.mision["def"]["pasos"]
    assert len(pasos) == 1 and pasos[0]["tipo"] == "eliminar" and pasos[0]["lugar"] == r["escondite"]


def test_sin_localizador_primero_preguntas_y_lo_recuperas(robot, datos_de_serie):
    p = _empezar(robot)
    p.cfg["robo_vehiculos_recuperar"] = "pacifico"
    v = _coche(p)
    r = p.rb_intento(v, p.mundo, v.x, v.y, rng=_Siempre(0.99))
    rid = r["id"]
    assert p.rb_buscar(rid)
    pasos = p.mision["def"]["pasos"]
    assert [x["tipo"] for x in pasos] == ["ir", "ir"] and pasos[0]["lugar"] == r["pista"]
    esc = p.lug(r["escondite"])
    p.teletransportar(esc.x, esc.y)
    p.mision["def"]["al_completar"]()
    assert p.rb_robo(rid) is None
    nuevo = [x for x in p.mis_vivos() if x.modelo["id"] == "sedan"]
    assert nuevo and nuevo[0].dist(esc.x, esc.y) < 40
    assert p.j.stats.get("vehiculos_recuperados") == 1


def test_denunciarlo_y_la_policia_lo_encuentra(robot, datos_de_serie):
    p = _empezar(robot)
    v = _coche(p)
    r = p.rb_intento(v, p.mundo, v.x, v.y, rng=_Siempre(0.99))
    texto = p.rb_denunciar(r["id"])
    assert "denuncia" in texto.lower() and r["denuncia"]
    RB.AJ.n["policia_base"] = 100
    try:
        p.dia = r["denuncia"]["dia"]
        p.dia_robos()
    finally:
        RB.AJ.configurar(p.datos)
    assert p.rb_robo(r["id"]) is None
    assert any(x.modelo["id"] == "sedan" for x in p.mis_vivos()) or p.mis_lejos or any(p.j.garajes.values())
    assert "policía" in robot.dicho().lower()


def test_si_no_haces_nada_se_pierde_y_el_seguro_paga(robot, datos_de_serie):
    p = _empezar(robot)
    p.j.seguro_desde = p.dia
    v = _coche(p)
    r = p.rb_intento(v, p.mundo, v.x, v.y, rng=_Siempre(0.99))
    assert r["asegurado"]
    banco = p.j.banco
    p.dia = r["plazo"] + 1
    p.dia_robos()
    assert p.rb_robo(r["id"]) is None
    assert p.j.banco > banco
    assert "aseguradora" in robot.dicho().lower()


def test_con_la_opcion_apagada_no_pasa(robot, datos_de_serie):
    p = _empezar(robot)
    p.cfg["robo_vehiculos"] = "no"
    v = _coche(p)
    p.dia = 5
    d = p.rb()
    d["comprobado"] = p.rb_ahora() - 48 * 60
    p.actualizar_robos(0.1)
    assert v in p.vehiculos and not d["lista"]
