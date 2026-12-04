"""Movimiento, contacto y autores reales; un vehículo no es una persona detenida."""
import copy
import json

import pytest

from juego import vehiculos_delincuentes as V, realismo_npc as RN, realismo_vehiculos as RV
from juego import combustible as C
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_cheats_obstaculos import _calle


def _preparar(robot, puesto=True, **cfg):
    opciones = dict(invulnerable=True, atropellos_realistas=False, combustible=False,
                    averias=False, bomberos_acuden=False)
    opciones.update(cfg)
    p = _partida(robot, **opciones)
    x, y = _calle(p)
    p.j.x, p.j.y = x + 80, y + 80
    if puesto:
        _poner(p, V.OPCION)
    return p, x, y


def _persona(p, x, y, tipo="enemigo"):
    q = Persona(tipo, x, y, "Actor real de la prueba")
    q.salud, q.hostil, q.activo, q.estado = 1000., tipo != "civil", False, "quieto"
    p.personas.append(q)
    return q


def test_interruptor_apagado_y_tiempo_cero_no_arrancan_ni_crean_delitos(robot):
    p, x, y = _preparar(robot, puesto=False)
    v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    q = _persona(p, x, y + 8)
    antes = v.x, v.y, v.ia, v.vel, q.salud
    p.actualizar_vehiculos(.5)
    assert (v.x, v.y, v.ia, v.vel, q.salud) == antes
    assert not hasattr(v, "delitos_vehiculo")
    _poner(p, V.OPCION)
    p.actualizar_vehiculos(0)
    assert (v.x, v.y, v.ia, v.vel, q.salud) == antes
    assert not hasattr(v, "delitos_vehiculo")


def test_aparcado_arranca_y_atropella_en_fotogramas_reales_sin_culpar_jugador(robot):
    p, x, y = _preparar(robot)
    v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    q = _persona(p, x, y + 8)
    lejano = _persona(p, x + 40, y + 8, "civil")
    antes = p.j.puntos_busqueda, p.j.stats.get("enemigos", 0)
    robot.frames(60, dt=.05)
    assert (v.x, v.y) != (x, y) and q.salud < 1000
    assert lejano.salud == 1000
    d = v.delitos_vehiculo
    assert d["impactos"] >= 1 and d["conductor_id"] is None and d["sin_conductor"]
    assert (p.j.puntos_busqueda, p.j.stats.get("enemigos", 0)) == antes
    assert not getattr(q, "lesion_npc", None)  # la opción normal de lesiones sigue apagada
    assert len(p._vd_activos) <= V.MAX_ACTIVOS


def test_conductor_real_y_contacto_sin_truco_no_inventa_autor_ni_culpa(robot):
    p, x, y = _preparar(robot, puesto=False, atropellos_realistas=True)
    v = p.crear_vehiculo("sedan", x, y, 0, "trafico")
    conductor = _persona(p, x, y, "civil")
    p.personas.remove(conductor)
    v.pasajeros, v.ocupado, v.vel = [conductor], True, 5.
    victima = _persona(p, x, y, "civil")
    assert RN.impacto(p, victima, v)
    assert victima.salud < 1000
    assert V.conductor(p, v) is conductor
    assert v.delitos_vehiculo["conductor_id"] == conductor.equipo_especial["id_fuente"]
    assert not v.delitos_vehiculo["sin_conductor"]
    assert p.j.puntos_busqueda == 0 and not getattr(victima, "_causa_baja_jugador", False)
    assert conductor not in p.personas and conductor in v.pasajeros


@pytest.mark.parametrize("exclusion", ["propio", "ocupado", "aliado", "remoto_cero", "aeronave", "ferrocarril", "ambulancia", "red"])
def test_exclusiones_no_arrancan_ni_cambian_propiedad(robot, monkeypatch, exclusion):
    p, x, y = _preparar(robot)
    modelo = {"aeronave": "helicoptero", "ferrocarril": "ferro_tranvia", "ambulancia": "ambulancia"}.get(exclusion, "sedan")
    v = p.crear_vehiculo(modelo, x, y, 0, "aparcado")
    _persona(p, x, y + 8)
    if exclusion == "propio":
        assert p.hacer_mio(v, callar=True)
    elif exclusion == "ocupado":
        p._subir(v, False)
    elif exclusion == "aliado":
        v.pasajeros = [_persona(p, x, y, "aliado")]
    elif exclusion == "remoto_cero":
        v.id_red = 0
    elif exclusion == "red":
        monkeypatch.setattr(p.app, "enlace", object())
    antes = v.x, v.y, v.ia, v.vel, getattr(v, "mio", False)
    V.preparar(p, .1)
    assert not V.conducir(p, v, .1)
    assert (v.x, v.y, v.ia, v.vel, getattr(v, "mio", False)) == antes
    assert not hasattr(v, "delitos_vehiculo")


def test_no_inventa_conductor_para_vehiculo_ocupado_anonimo(robot):
    p, x, y = _preparar(robot)
    v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    v.ocupado = True
    _persona(p, x, y + 8)
    V.preparar(p, .1)
    assert V.conductor(p, v) is None and v.ia == "aparcado"
    assert not hasattr(v, "delitos_vehiculo")


def test_altura_real_no_es_atropello_aunque_alcance_mapa_este_puesto(robot):
    p, x, y = _preparar(robot)
    _poner(p, "alcance_mapa")
    v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    q = _persona(p, x, y + 8)
    q.alt = 40.
    V.preparar(p, .1)
    assert v.ia == "aparcado" and not hasattr(v, "delitos_vehiculo")
    v.vel = 20.
    RN.impacto(p, q, v)
    assert q.salud == 1000 and not hasattr(v, "delitos_vehiculo")


def test_apagar_restaura_ia_y_neutralizar_no_reactiva_el_vehiculo(robot):
    p, x, y = _preparar(robot)
    v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    _persona(p, x, y + 8)
    V.preparar(p, .1)
    assert v.ia == "delincuente" and v.delitos_vehiculo["activo"]
    token = v.delitos_vehiculo["id"]
    p.truco_alternar(V.OPCION)
    V.preparar(p, .1)
    assert v.ia == "aparcado" and v.vel == 0 and not v.delitos_vehiculo["activo"]
    _poner(p, V.OPCION)
    V.preparar(p, .1)
    assert v.delitos_vehiculo["activo"] and v.delitos_vehiculo["id"] == token
    V.detener(p, v)
    V.preparar(p, .1)
    assert v.delitos_vehiculo["neutralizado"] and not v.delitos_vehiculo["activo"]
    assert v.ia == "aparcado" and v.vel == 0


def test_limite_de_controladores_y_consumo_normal_sin_regalar_combustible(robot):
    p, x, y = _preparar(robot, combustible=True, averias=True)
    autos = [p.crear_vehiculo("sedan", x, y-i*.2, 0, "aparcado") for i in range(20)]
    q = _persona(p, x, y + 20)
    for v in autos:
        v.litros = C.capacidad(v)
    RV.antes(p, .1)
    p.actualizar_vehiculos(.1)
    RV.despues(p, .1)
    activos = [v for v in autos if getattr(v, "delitos_vehiculo", {}).get("activo")]
    assert 0 < len(activos) <= V.MAX_ACTIVOS
    assert any(v.litros < C.capacidad(v) and getattr(v, "km", 0) > 0 for v in activos)
    seco = activos[0]
    seco.litros = 0.
    antes = seco.x, seco.y
    assert V.conducir(p, seco, .1)
    assert (seco.x, seco.y) == antes and seco.vel == 0 and seco.litros == 0
    assert q.salud == 1000


def test_seguir_devuelve_mando_sin_mover_ni_cobrar_dos_veces(robot):
    p, x, y = _preparar(robot)
    v = p.crear_vehiculo("patrulla", x, y, 0, "policia")
    q = _persona(p, x, y + 40)
    antes = v.x, v.y, v.vel, v.salud
    velocidad, decidir = V.seguir(p, v, q, .1)
    assert velocidad > 0 and callable(decidir)
    assert (v.x, v.y, v.vel, v.salud) == antes
    assert V.seguir(p, v, q, 0) is None
    q.alt = 40
    assert V.seguir(p, v, q, .1) is None


def test_lancha_aparcada_embiste_sobre_agua_sin_piloto_de_carretera(robot):
    p, _, _ = _preparar(robot)
    p.cambiar_mapa("mar", 1000, 1000)
    for viejo in list(p.vehiculos):
        p.quitar_vehiculo(viejo)
    p.personas = []
    v = p.crear_vehiculo("lancha", 1000, 1000, 0, "aparcado")
    objetivo = p.crear_vehiculo("lancha", 1000, 1010, 0, "aparcado")
    objetivo.hostil = True
    # El objetivo tiene actividad propia y no se incorpora al grupo de aparcados.
    objetivo.tag = "objetivo"
    objetivo.salud = objetivo.salud_max = 1000.
    p.j.x, p.j.y = 1100, 1100
    for _ in range(80):
        p.t += .05
        p.actualizar_vehiculos(.05)
    assert v.y > 1000 and p.mundo.transitable(v.x, v.y)
    assert objetivo.salud < 1000 and v.delitos_vehiculo["impactos"] >= 1
    assert p.j.puntos_busqueda == 0
    assert not v.ocupado and V.conductor(p, v) is None


def test_ficha_y_guardado_reales_preservan_identidad_sin_controlador_duplicado(robot):
    p, x, y = _preparar(robot)
    v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    q = _persona(p, x, y)
    v.vel = 5.
    RN.impacto(p, q, v)
    assert v.delitos_vehiculo["impactos"] == 1 and q.salud < 1000
    q.y, v.vel = y + 8, 0.
    V.preparar(p, .1)
    token = v.delitos_vehiculo["id"]
    ficha = json.loads(json.dumps(p._ficha_garaje(v)))
    assert ficha["delitos_vehiculo"]["id"] == token
    restaurado = p._veh_de_dict(ficha, x + 100, y)
    assert restaurado.delitos_vehiculo["id"] == token
    assert restaurado.delitos_vehiculo["impactos"] == 1
    assert not restaurado.delitos_vehiculo["activo"] and restaurado.ia == "aparcado"
    assert not hasattr(restaurado, "_vd_objetivo")
    p.quitar_vehiculo(restaurado)  # probar la otra vía sin introducir dos fichas del mismo coche
    guardado = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(guardado)
    nuevo = p.app.partida
    encontrados = [a for a in nuevo.vehiculos if getattr(a, "delitos_vehiculo", {}).get("id") == token]
    assert len(encontrados) == 1 and encontrados[0].delitos_vehiculo["impactos"] == 1
    assert encontrados[0].ia == "aparcado" and not encontrados[0].delitos_vehiculo["activo"]
    p.app.empezar_partida(guardado)
    assert len([a for a in p.app.partida.vehiculos if getattr(a, "delitos_vehiculo", {}).get("id") == token]) == 1


def test_neutralizar_trafico_npc_y_ficha_antigua_no_conservan_estado_ajeno(robot):
    p, x, y = _preparar(robot)
    v = p.crear_vehiculo("sedan", x, y, 0, "trafico")
    d = V.identidad(p, v)
    d["impactos"] = 1
    v.vel, v.vel_obj = 10., 15.
    V.detener(p, v)
    assert v.ia == "aparcado" and v.vel == v.vel_obj == 0 and d["neutralizado"]
    p.actualizar_vehiculos(.5)
    assert (v.x, v.y, v.vel) == (x, y, 0)
    from juego import vehiculos_delincuentes_policia as P
    ficha = P.guardar_vehiculo(v, {})
    anterior = copy.deepcopy(ficha)
    P.cargar_vehiculo(v, {})
    assert not hasattr(v, "delitos_vehiculo")
    P.cargar_vehiculo(v, ficha)
    assert v.delitos_vehiculo["id"] == anterior["delitos_vehiculo"]["id"]
    assert v.delitos_vehiculo["neutralizado"] and v.ia == "aparcado" and v.vel == 0


def test_conductor_npc_de_coche_propio_no_adquiere_inmunidad_legal(robot):
    p, x, y = _preparar(robot, puesto=False, atropellos_realistas=True)
    v = p.crear_vehiculo("sedan", x, y, 0, "trafico")
    assert p.hacer_mio(v, callar=True)
    q = _persona(p, x, y, "civil")
    conductor = _persona(p, x, y, "familiar")
    p.personas.remove(conductor)
    v.pasajeros, v.ocupado, v.vel = [conductor], True, 5.
    RN.impacto(p, q, v)
    assert q.salud < 1000 and v.delitos_vehiculo["impactos"] == 1
    assert v.delitos_vehiculo["conductor_id"] == conductor.equipo_especial["id_fuente"]
    assert p.j.puntos_busqueda == 0 and V.conductor(p, v) is conductor
    conductor.muerto = True
    pasajero = _persona(p, x, y, "civil")
    v.pasajeros.append(pasajero)
    assert V.conductor(p, v) is None  # no convertir al siguiente pasajero en autor del mismo coche


@pytest.mark.parametrize("consciente", [False, True])
def test_testigo_del_atropello_fatal_se_captura_antes_de_la_muerte(robot, consciente):
    from juego import justicia_npc as J
    p, x, y = _preparar(robot, puesto=False, atropellos_realistas=True)
    p.j.x, p.j.y = x + 200, y + 200
    v = p.crear_vehiculo("sedan", x, y, 0, "trafico")
    autor = _persona(p, x, y, "civil")
    p.personas.remove(autor)
    v.pasajeros, v.ocupado, v.vel = [autor], True, 5.
    victima = _persona(p, x, y, "civil")
    victima.salud, victima.dormido = 1., not consciente
    assert RN.impacto(p, victima, v) and victima.muerto
    assert v.delitos_vehiculo["impactos"] == v.delitos_vehiculo["muertes"] == 1
    assert v.delitos_vehiculo["denunciado"] is consciente
    assert autor.equipo_especial.get("justicia_npc", {}).get("puntos", 0) == (3 if consciente else 0)
    assert J.evento_actual(p) is None and J.testigo_actual(p) is None
    assert p.j.puntos_busqueda == 0


@pytest.mark.parametrize("realista", [False, True])
def test_atropello_fatal_real_del_jugador_se_registra_antes_del_hospital(robot, monkeypatch, realista):
    from juego import justicia_npc as J, vehiculos_calle as VC
    p, x, y = _preparar(robot, puesto=False, invulnerable=False, atropellos_realistas=realista)
    p.j.x, p.j.y, p.j.salud, p.j.blindaje = x, y, 1., 0.
    v = p.crear_vehiculo("sedan", x, y - .2, 0, "trafico")
    q = _persona(p, x, y, "civil")
    p.personas.remove(q)
    v.pasajeros, v.ocupado, v.vel, v.vel_obj = [q], True, 60., 60.
    muertes = p.j.stats.get("muertes", 0)
    monkeypatch.setattr(VC.random, "random", lambda: 0.)
    robot.frames(1, dt=.05)
    assert p.j.stats["muertes"] == muertes + 1 and p.j.salud == p.j.salud_max
    assert v.delitos_vehiculo["impactos"] == v.delitos_vehiculo["muertes"] == 1
    assert v.delitos_vehiculo["denunciado"] and q.equipo_especial["justicia_npc"]["puntos"] == 3
    assert p.j.puntos_busqueda == 0 and not hasattr(p, "_vd_golpe_jugador")
    assert J.evento_actual(p) is None and J.testigo_actual(p) is None
