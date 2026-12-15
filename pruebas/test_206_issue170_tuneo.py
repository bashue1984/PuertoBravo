"""Issue 170: el vehículo tuneado con los trucos volvía de serie al cargar la partida o tras actualizar el juego.

- Lo que cambia el truco «Ajustar tu vehículo» (velocidad máxima, aceleración, frenada y resistencia) va con ese vehículo
  y se guarda con él: yendo dentro, aparcado, en el garaje y tras volver a cargar los datos del juego.
- Lo que se monta en el taller y con el truco de las mejoras al máximo se guarda igual, y el vehículo queda a tu nombre.
- El truco de las mejoras al máximo monta solo lo que el taller le monta a ese vehículo (a lo que vuela, lo de aeronaves;
  a tu barco, lo del astillero), deja el claxon que elegiste y recarga el nitro.
- El truco nuevo pone todas las mejoras al máximo en todos tus vehículos: en la calle, aparcados en otra localidad, en
  el garaje, en el hangar y amarrados.
"""
import json

from juego import menus_lugares, menus_trucos as MT, mundo, sistemas, trucos as T, tuneo
from juego.menus import Opcion
from pruebas.ayudas import partida


def _partida(robot):
    p = partida(robot, dinero=500000)
    p.cfg["permitir_trucos"] = True
    p.tru()["avisado"] = True
    return p


def _recargar(robot, p):
    """Guarda la partida como en disco (a JSON y de vuelta) y la carga en un juego nuevo."""
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    return robot.app.partida


def _coche(p, dx=6.0, modelo="sedan"):
    x, y = p.pos()
    return p.crear_vehiculo(modelo, *p.mundo.punto_libre(x + dx, y), 0, "aparcado")


def _cerrar(robot):
    while robot.app.pila[-1] is not robot.app.partida:
        robot.app.cerrar(robot.app.pila[-1])


def _ajustar(robot, p, cambios):
    """Abre el truco «Ajustar tu vehículo» y mueve cada valor con las flechas: {posición en el menú: pasos}."""
    MT.SUBMENUS["ajustar_vehiculo"](p, T.POR_ID["ajustar_vehiculo"])
    m = robot.app.pila[-1]
    for i, pasos in cambios.items():
        for _ in range(abs(pasos)):
            m.opciones[i].ajuste(1 if pasos > 0 else -1)
    _cerrar(robot)


def _casa_con_garaje(p):
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "casa" and int(l.get("garaje", 0)) > 0)
    if l.id not in p.j.propiedades:
        p.j.propiedades.append(l.id)
    l.d["garaje"] = 6
    return l


def _al_maximo(p, modelo, mejoras):
    """¿Lleva todas las del taller que le valen en su nivel más alto (salvo el claxon, que se elige)?"""
    return all(mejoras.get(k) == sistemas.niveles(k) for k in tuneo.ofrecidas(p, modelo) if sistemas.MEJORAS[k]["efecto"] != "claxon")


# ====================================================================== el truco Ajustar tu vehículo
def test_lo_ajustado_con_el_truco_se_guarda_yendo_dentro_y_tras_recargar_los_datos(robot):
    p = _partida(robot)
    v = _coche(p)
    p._subir(v, False, callar=True)
    serie = dict(p.modelos["sedan"])
    _ajustar(robot, p, {0: 4, 1: 2, 2: 3, 3: 2})
    assert v.modelo["vel_max"] == serie["vel_max"] + 20 and v.modelo["acel"] == serie["acel"] + 1 and v.modelo["freno"] == serie["freno"] + 3
    assert v.salud_max == serie["salud"] + 100 and p.modelos["sedan"]["vel_max"] == serie["vel_max"]      # solo este vehículo
    assert p.es_mio(v) and "queda a tu nombre" in robot.dicho()
    q = _recargar(robot, p)
    w = q.j.veh
    assert w is not None and w.modelo["id"] == "sedan" and q.es_mio(w)
    assert (w.modelo["vel_max"], w.modelo["acel"], w.modelo["freno"], w.salud_max) == (v.modelo["vel_max"], v.modelo["acel"], v.modelo["freno"], v.salud_max)
    assert q.modelos["sedan"]["vel_max"] == serie["vel_max"]
    mundo.cargar_datos()                                         # «una actualización del juego»: los datos se vuelven a leer
    assert w.modelo["vel_max"] == serie["vel_max"] + 20
    r = _recargar(robot, q)
    assert r.j.veh.modelo["vel_max"] == serie["vel_max"] + 20 and r.j.veh.salud_max == serie["salud"] + 100


def test_lo_ajustado_se_guarda_aparcado_y_en_el_garaje_y_suma_el_blindaje(robot):
    p = _partida(robot)
    v = _coche(p)
    p._subir(v, False, callar=True)
    _ajustar(robot, p, {0: 2, 3: 4})
    vel, base = v.modelo["vel_max"], v.modelo["salud"]
    m = dict(getattr(v, "mejoras", {}), blindaje=2)
    sistemas.poner(v, m)                                         # el blindaje del taller se suma a la resistencia ajustada
    assert v.salud_max == base * sistemas.factor_blindaje(v)
    p.salir_vehiculo(forzado=True)
    otro = _coche(p, dx=-8)
    p._subir(otro, False, callar=True)                           # te vas en otro: el ajustado se queda aparcado
    q = _recargar(robot, p)
    w = next(x for x in q.vehiculos if x.modelo["id"] == "sedan" and x is not q.j.veh and q.es_mio(x))
    assert w.modelo["vel_max"] == vel and w.modelo["salud"] == base and w.mejoras.get("blindaje") == 2
    casa = _casa_con_garaje(q)
    assert q.mandar_al_garaje(w, casa, cobrar=False)
    ficha = q.j.garajes[casa.id][-1]
    assert ficha["ajuste"]["vel_max"] == vel
    r = _recargar(robot, q)
    ficha = r.j.garajes[casa.id][-1]
    x = r.traer_mi_vehiculo(ficha, casa.id)
    assert x is not None and x.modelo["vel_max"] == vel and abs(x.salud_max - base * sistemas.factor_blindaje(x)) < 1e-6


# ====================================================================== el taller y el truco de las mejoras al máximo
def test_lo_del_taller_se_guarda_yendo_dentro_aparcado_y_en_el_garaje(robot):
    p = _partida(robot)
    v = _coche(p)
    p._subir(v, False, callar=True)
    for o in sistemas.opciones_taller(p, v, Opcion)[:3]:
        o.accion()
    mej = dict(v.mejoras)
    assert mej and p.es_mio(v)
    q = _recargar(robot, p)
    assert q.j.veh.mejoras == mej
    q.salir_vehiculo(forzado=True)
    q._subir(_coche(q, dx=-8), False, callar=True)
    r = _recargar(robot, q)
    w = next(x for x in r.vehiculos if x is not r.j.veh and r.es_mio(x))
    assert w.mejoras == mej
    casa = _casa_con_garaje(r)
    assert r.mandar_al_garaje(w, casa, cobrar=False)
    s = _recargar(robot, r)
    assert s.j.garajes[casa.id][-1]["mejoras"] == mej
    mundo.cargar_datos()
    assert s.traer_mi_vehiculo(s.j.garajes[casa.id][-1], casa.id).mejoras == mej


def test_las_mejoras_al_maximo_lo_hacen_tuyo_y_se_guardan_aunque_lo_dejes(robot):
    p = _partida(robot)
    v = _coche(p)
    p._subir(v, False, callar=True)
    v.mejoras = {"nitro_usado": 2}
    assert not p.es_mio(v)
    p.truco_hacer("mejoras_al_maximo")
    assert _al_maximo(p, v.modelo, v.mejoras) and p.es_mio(v) and "Queda a tu nombre" in robot.dicho()
    assert "nitro_usado" not in v.mejoras and tuneo.cargas(v) == tuneo.cargas_totales(v) > 0
    k_claxon = tuneo.ident_efecto("claxon")
    assert not v.mejoras.get(k_claxon)                           # el claxon sigue siendo el de serie: se elige de oído
    mej = dict(v.mejoras)
    p.truco_hacer("mejoras_al_maximo")                           # otra vez: ya está todo
    assert "ya lleva todas las mejoras" in robot.dicho()
    p.salir_vehiculo(forzado=True)
    p._subir(_coche(p, dx=-8), False, callar=True)
    q = _recargar(robot, p)
    w = next(x for x in q.vehiculos if x is not q.j.veh and q.es_mio(x))
    assert w.mejoras == mej and w.salud_max == float(w.modelo["salud"]) * sistemas.factor_blindaje(w)


def test_a_lo_que_vuela_solo_lo_de_aeronaves(robot):
    p = _partida(robot)
    heli = next(k for k, m in p.modelos.items() if m.get("vuela") and not m.get("barco"))
    v = _coche(p, modelo=heli)
    p._subir(v, False, callar=True)
    p.truco_hacer("mejoras_al_maximo")
    assert v.mejoras and set(v.mejoras) <= {k for k, m in sistemas.MEJORAS.items() if m.get("aeronaves")}
    assert _al_maximo(p, v.modelo, v.mejoras)


def test_tu_barco_recibe_las_del_astillero_y_las_conserva_al_guardar(robot):
    p = _partida(robot)
    l = p.lugares["nautica_pb"]
    emb = p.lug(l.get("embarcadero"))
    mo = p.modelos["lancha"]
    b = {"modelo": "lancha", "nombre": mo["nombre"], "salud": mo["salud"], "astillero": {"casco": 1}}
    menus_lugares._zarpar(p, emb, "lancha", mo["salud"], mo["nombre"], propio=b)
    v = p.j.veh
    assert v is not None and v.modelo.get("barco") and p.ast_mio(v)
    p.truco_hacer("mejoras_al_maximo")
    from juego import astillero
    assert b["astillero"] == {m["id"]: m["niveles"] for m in astillero.MEJORAS} and v.mejoras_barco == b["astillero"]
    assert not getattr(v, "mejoras", None)                       # nada del taller en un barco
    q = _recargar(robot, p)
    w = q.j.veh
    assert w is not None and w.modelo.get("barco") and w.mejoras_barco == b["astillero"] and q.j.barco_actual["astillero"] == b["astillero"]
    assert abs(w.salud_max - mo["salud"] * sistemas.factor_blindaje(w)) < 1e-6


# ====================================================================== todos tus vehículos de una vez
def test_todas_las_mejoras_en_todos_tus_vehiculos(robot):
    p = _partida(robot)
    v = _coche(p)
    p._subir(v, False, callar=True)
    assert p.hacer_mio(v, callar=True)
    p.salir_vehiculo(forzado=True)
    ajeno = _coche(p, dx=-8)                                     # uno de la calle que no es tuyo: no se toca
    casa = _casa_con_garaje(p)
    p.j.garajes.setdefault(casa.id, []).append({"modelo": "sedan", "nombre": "Del garaje", "salud": 10.0, "mejoras": {"motor": 1}})
    p.mis_lejos.append({"modelo": "sedan", "nombre": "En otra ciudad", "salud": 50.0, "mapa": "otra", "x": 1, "y": 1, "n": 99, "mejoras": {}})
    heli = next(k for k, m in p.modelos.items() if m.get("vuela") and not m.get("barco"))
    p.j.hangares = {"campo": {"propia": True, "naves": [{"modelo": heli, "nombre": "Pájaro", "salud": 40.0, "mejoras": {}}], "pagado": p.dia, "debe": 0}}
    p.j.barcos.append({"modelo": "lancha", "nombre": "Gaviota", "salud": 30.0, "en": "x"})
    p.truco_hacer("mejoras_al_maximo_todos")
    assert "5 vehículos tuyos" in robot.dicho()
    assert _al_maximo(p, v.modelo, v.mejoras) and not getattr(ajeno, "mejoras", None)
    g = p.j.garajes[casa.id][-1]
    assert _al_maximo(p, p.modelos["sedan"], g["mejoras"]) and g["salud"] > 10.0
    assert _al_maximo(p, p.modelos["sedan"], p.mis_lejos[-1]["mejoras"])
    nave = p.j.hangares["campo"]["naves"][0]
    assert _al_maximo(p, p.modelos[heli], nave["mejoras"]) and set(nave["mejoras"]) <= {k for k, m in sistemas.MEJORAS.items() if m.get("aeronaves")}
    assert p.j.barcos[-1]["astillero"]
    p.truco_hacer("mejoras_al_maximo_todos")
    assert "ya todas las mejoras al máximo" in robot.dicho()
    q = _recargar(robot, p)
    assert _al_maximo(q, p.modelos["sedan"], q.j.garajes[casa.id][-1]["mejoras"]) and q.j.barcos[-1]["astillero"] == p.j.barcos[-1]["astillero"]
    assert _al_maximo(q, p.modelos[heli], q.j.hangares["campo"]["naves"][0]["mejoras"])
    w = next(x for x in q.vehiculos if q.es_mio(x) and x.modelo["id"] == "sedan")
    assert _al_maximo(q, w.modelo, w.mejoras)


def test_sin_vehiculos_lo_dice_y_los_trucos_tienen_ayuda(robot):
    p = _partida(robot)
    for v in [v for v in p.vehiculos if p.es_mio(v)]:
        p.quitar_vehiculo(v)
    p.truco_hacer("mejoras_al_maximo_todos")
    assert "No tienes ningún vehículo" in robot.dicho()
    for i in ("mejoras_al_maximo", "mejoras_al_maximo_todos", "ajustar_vehiculo"):
        t = T.POR_ID[i]
        assert t["ayuda"] and t["categoria"] == "vehiculos" and t["donde"] == "amigos"


def test_en_un_servidor_no_valen(robot):
    p = _partida(robot)
    p.en_servidor = True
    p.sv = {"info": {"trucos_nivel": "si"}}
    try:
        assert not p.truco_vale_aqui("mejoras_al_maximo_todos") and not p.truco_vale_aqui("mejoras_al_maximo")
        assert "servidor" in p.truco_hacer("mejoras_al_maximo_todos")
    finally:
        p.en_servidor = False
