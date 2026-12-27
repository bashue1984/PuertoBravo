"""Fallos contados en el foro y arreglados en la 1.8.10: los avisos de una misión fallida, las historias que se mezclaban con
las misiones, el vehículo de la puerta de tu negocio o de un servicio, los saludos a deshoras y los guardaespaldas."""
import random

from juego import criptas as CR, grupos_ciudad as GC, sistemas
from juego.menus import Menu
from pruebas.test_185_sedes import _banda


def _texto(robot, texto):
    m = robot.app.pila[-1]
    return next(o for o in m.opciones if str(o.texto() if callable(o.texto) else o.texto) == texto)


def test_al_reintentar_no_se_cuenta_la_detencion_de_antes(robot):
    p = robot.nueva_partida()
    v = p.sis.vigia
    vistos = []
    p.eventos.escuchar("detenido", lambda **k: vistos.append("detenido"))
    v._al_tiempo(0)
    p.j.stats["detenciones"] += 1
    p._sin_persecucion_al_volver()
    v._al_tiempo(0)
    v._al_tiempo(0)
    assert vistos == []
    p.j.stats["detenciones"] += 1                                 # sin reintentar nada, sí se cuenta
    v._al_tiempo(0)
    assert vistos == ["detenido"]


def test_una_historia_no_avanza_en_una_mision_y_suena_distinta(robot, monkeypatch):
    p = robot.nueva_partida()
    h = p.sis.historia_mas
    h.nueva_cadena(random.Random(1))
    c = h.st().cadena
    tipo = c["pasos"][0]["tipo"]
    sonidos = []
    monkeypatch.setattr(p, "son", lambda n, *a, **k: sonidos.append(n))
    p.mision = {"def": {"id": "x"}}
    h._al_evento("entra_lugar", {"tipo": tipo})
    assert c["i"] == 0 and not sonidos
    p.mision = None
    h._al_evento("entra_lugar", {"tipo": tipo})
    assert c["i"] == 1 and sonidos == ["historia_paso"] and "Avanza la historia de " + c["quien"] in robot.dicho()


def _ante(p, l):
    """Delante del edificio, con su vehículo en la puerta."""
    p.mundo = p.mapas[l.mapa]
    p.j.mapa = l.mapa
    x, y, _d = p.mundo.plaza_junto_a(l)
    p.j.x, p.j.y = x + 2.0, y
    p._poblar()
    v = p.plazas_activas["L:" + l.id]
    p.vehiculos[:] = [v]
    return v


def _con(p, modelo, tipo=None):
    return next(l for l in p.lugares.values() if l.get("vehiculo") == modelo and (tipo is None or l.tipo == tipo))


def test_el_vehiculo_de_tu_negocio_se_coge_con_su_llave(robot):
    p = robot.nueva_partida()
    p.cfg["confirmar_robo"] = "preguntar"
    l = _con(p, "of_moto")
    v = _ante(p, l)
    p.entrar_salir()                                              # de otro: pregunta antes de robar
    assert isinstance(robot.app.pila[-1], Menu) and p.j.veh is None
    robot.app.cerrar(robot.app.pila[-1])
    p.j.propiedades.append(l.id)
    robados = p.j.stats.get("vehiculos_robados", 0)
    p.entrar_salir()
    assert p.j.veh is v and p.j.estrellas == 0 and p.j.stats.get("vehiculos_robados", 0) == robados and "tienes la llave" in robot.dicho()
    from juego import desguace
    assert desguace.precio(p, v) == 0 and not p.puede_ser_mio(v) and not p.hacer_mio(v)


def test_en_un_servicio_se_ofrece_turno_y_luego_te_conocen(robot):
    p = robot.nueva_partida()
    l = _con(p, "ambulancia", "hospital")
    v = _ante(p, l)
    p.entrar_salir()
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and [o.texto for o in m.opciones] == ["Empezar un turno", "Robarlo", "No, dejarlo"] and "ambulancia" in m.titulo
    _texto(robot, "Empezar un turno").accion()
    assert p.j.veh is v and p.trabajo["tipo"] == "ambulancia" and not p.j.estrellas
    p.terminar_trabajo("")
    p.j.veh = None
    v.propio, v.cerrado, v.ia, v.plaza = False, True, "aparcado", "L:" + l.id
    p.j.stats["serv_ambulancia"] = 1
    p.entrar_salir()
    assert p.j.veh is v and "ya te conocen" in robot.dicho()


def test_robar_la_ambulancia_o_apagar_la_opcion(robot):
    p = robot.nueva_partida()
    l = _con(p, "ambulancia", "hospital")
    v = _ante(p, l)
    p.entrar_salir()
    _texto(robot, "Robarlo").accion()
    assert p.forzando and p.forzando["veh"] is v
    p.forzando["canal"].parar()
    p.forzando = None
    p.sis.vehiculo_puerta._robar = []
    p.cfg["llaves_puerta"] = "negocios"
    assert not p.sis.vehiculo_puerta.al_entrar(v)
    p.cfg["llaves_puerta"] = "no"
    p.j.propiedades.append(l.id)
    assert not p.sis.vehiculo_puerta.al_entrar(v) and v.cerrado


def test_la_patrulla_va_aparte(robot):
    p = robot.nueva_partida()
    l = _con(p, "patrulla")
    p.sis.vehiculo_puerta._robar = []
    v = _ante(p, l)
    assert not p.sis.vehiculo_puerta.al_entrar(v) and v.cerrado


def test_los_saludos_tienen_su_hora():
    fr = ["9-13|Buenos días.", "21-2|Buenas noches.", "Hola."]
    assert GC.saludos_de_la_hora(fr, 10) == ["Buenos días.", "Hola."]
    assert GC.saludos_de_la_hora(fr, 22) == ["Buenas noches.", "Hola."] == GC.saludos_de_la_hora(fr, 1)
    assert GC.saludos_de_la_hora(fr, 13) == ["Hola."]
    for g in GC.GRUPOS:                                           # los de serie no dejan las horas a la vista ni a nadie sin saludo
        for h in range(24):
            s = GC.saludos_de_la_hora(g["frases_saludo"], h)
            assert not any("|" in x for x in s) and not (h == 22 and any("misa" in x or "buenos días" in x for x in s))


def test_despedir_guardaespaldas_no_echa_a_los_de_tu_banda(robot):
    p = _banda(robot.nueva_partida())
    sistemas.llamar(p)
    p.crear_aliado()
    from juego import menus_lugar
    menus_lugar.lugar(p, next(l for l in p.lugares.values() if l.tipo == "taberna"))
    _texto(robot, "Despedir a los guardaespaldas").accion()
    assert len(sistemas.miembros_presentes(p)) == 3 and sum(1 for e in p.personas if e.tipo == "aliado") == 3


def test_el_gas_de_la_cripta_suena_antes_que_la_tos():
    assert CR.AJ.lista("sonidos_gas") == ["cripta_gas"] and CR.AJ.lista("sonidos_aire") == ["tos"]
