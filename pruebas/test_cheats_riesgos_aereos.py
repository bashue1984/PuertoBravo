"""El estallido de un riesgo respeta la altura; el seguro entrega otro vehículo."""
import copy

import pytest

from juego import incendios_persistentes as F, minas_persistentes as M, riesgos_persistentes as R
from juego import trucos_armas as A
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner


@pytest.mark.parametrize("modelo", ["sedan", "helicoptero"])
@pytest.mark.parametrize("altura", [0., 50.])
def test_incendio_del_vehiculo_estalla_a_su_altura_real_una_vez(robot, monkeypatch, modelo, altura):
    p = _partida(robot, vuelo_real=True, invulnerable=False, bomberos_acuden=False)
    p.app.vuelo_en_pruebas = True
    _poner(p, "fuego_propagable")
    x, y = p.pos()
    v = p.crear_vehiculo(modelo, x, y, 0, "aparcado")
    v.alt, v.fase = altura, "vuelo" if altura else "tierra"
    suelo = Persona("civil", x, y, "Testigo en tierra")
    tripulante = Persona("enemigo", x, y, "Tripulante")
    v.pasajeros = [tripulante]
    p.personas.extend([suelo, tripulante])
    salud, salud_suelo = p.j.salud, suelo.salud
    llamadas = []
    sonar = p.son

    def registrar(nombre, *args, **kwargs):
        if nombre == "explosion":
            llamadas.append(v)  # el evento real, no la reentrada del guardia de atribución
        return sonar(nombre, *args, **kwargs)

    monkeypatch.setattr(p, "son", registrar)
    F.burn_vehicle(p, v, damage=v.salud_max * 8, owner="player", culpable=False)
    F.step(p, .25)
    assert v.salud == 0 and v.ardiendo > 0 and not v.muerto
    assert v._world_fire_owner["jugador"] is True and v._world_fire_blame is False
    for _ in range(100):
        p.actualizar_vehiculos(.05)
    assert v.muerto and llamadas == [v]
    assert tripulante.muerto and tripulante._causa_baja_jugador is True
    if altura:
        assert suelo.salud == salud_suelo and not suelo.muerto
        assert p.j.salud == salud
        assert not F._state(p) or not F._state(p)["flames"]
    else:
        assert suelo.muerto and p.j.salud < salud
        assert F._state(p)["flames"]
    assert p.j.puntos_busqueda == 0
    p.actualizar_vehiculos(.05)
    assert llamadas == [v]


def test_helicoptero_policial_cae_antes_de_prender_suelo_y_no_alcanza_otro_en_altura(robot):
    p = _partida(robot, vuelo_real=True, invulnerable=False, bomberos_acuden=False)
    p.app.vuelo_en_pruebas = True
    _poner(p, "minas", "fuego_propagable")
    p._heli_llega()
    v = p.heli["veh"]
    v.x, v.y = p.pos()  # el portador policial real, sobre un punto válido de este mapa
    x, y, z = A.posicion(p, v)
    p.j.x, p.j.y = x + 100, y + 100
    suelo = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    alto = p.crear_vehiculo("helicoptero", x, y, 0, "aparcado")
    alto.alt, alto.fase = z + 50, "vuelo"
    antes_suelo, antes_alto = suelo.salud, alto.salud
    v.salud = 1.0
    R.explosion_mina(p, (x, y, z), culpable=False)
    assert v.muerto and p.heli["estado"] == "cae"
    assert suelo.salud == antes_suelo and alto.salud == antes_alto
    assert not F._state(p) or not F._state(p)["flames"]
    p._helicoptero(1.)
    assert p.heli is not None and not F._state(p)
    p._helicoptero(1.3)
    assert p.heli is None and F._state(p)["flames"]
    assert suelo.salud < antes_suelo and alto.salud == antes_alto
    assert p.j.puntos_busqueda == 0


def test_seguro_no_traslada_mina_ni_incendio_al_vehiculo_de_reemplazo(robot):
    p = _partida(robot, bomberos_acuden=False)
    _poner(p, "minas", "minas_vehiculos", "fuego_propagable")
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x + 8, y, 0, "aparcado")
    assert p.hacer_mio(v, callar=True)
    p.objetivo = v
    p.dar_arma("mina_incendiaria", 2)
    p.j.arma, p.j.t_ataque = "mina_incendiaria", 0
    p.atacar()
    token = v._player_mine_carrier
    p.j.seguro_desde = p.dia
    assert p.seguro_cubre()
    F.burn_vehicle(p, v, damage=v.salud_max * 8, owner="player", culpable=False)
    F.step(p, .25)
    original = copy.deepcopy(p._ficha_garaje(v))
    assert {"world_burn", "world_fire", "player_mine_carrier"} <= original.keys()
    assert original["player_mine_carrier"] == token
    p.j.x, p.j.y = x + 100, y + 100
    p.explotar(v)
    assert v.muerto and len(p.j.seguro_pend) == 1
    pendiente = p.j.seguro_pend[0]
    assert not {"world_burn", "world_fire", "player_mine_carrier"} & pendiente["ficha"].keys()
    M.begin(p); M.step(p, .1)
    assert all(m.get("carrier") != token for s in p._player_mines.values() for m in s["mines"].values())
    p.j.dinero, p.j.banco = 20000, 0
    p.dia += 1
    p.dia_seguro()
    assert not p.j.seguro_pend and p.j.dinero == 20000 - pendiente["franquicia"]
    nuevos = [o for o in p.vehiculos if not o.muerto and o.modelo["id"] == "sedan"]
    if nuevos:
        nuevo = nuevos[0]
    else:
        ficha = next(d for g in p.j.garajes.values() for d in g if d["modelo"] == "sedan")
        nuevo = p._veh_de_dict(ficha, x + 100, y + 100)
    R.sincronizar(p)
    assert nuevo.salud == nuevo.salud_max and nuevo.ardiendo < 0
    assert not getattr(nuevo, "_world_fire_attached", None)
    assert not getattr(nuevo, "_player_mine_carrier", None)
    saldo = p.j.dinero
    assert not p.j.seguro_pend
    p.actualizar_vehiculos(.1)
    assert p.j.dinero == saldo and not nuevo.muerto


def _adherir(p, v):
    p.objetivo = v
    p.dar_arma("mina_incendiaria", 2)
    p.j.arma, p.j.t_ataque = "mina_incendiaria", 0
    municion = p.j.armas["mina_incendiaria"]
    antes = municion["cargador"] + municion["reserva"]
    ids = set(M._state(p)["mines"]) if M._state(p) else set()
    p.atacar()                                  # consumo y colocación reales
    assert municion["cargador"] + municion["reserva"] == antes - 1
    state = M._state(p)
    row = next(row for ident, row in state["mines"].items() if ident not in ids)
    assert row["carrier"] == v._player_mine_carrier
    assert row["fuse_at"] - state["clock"] == 5.
    return state, row


def _paso_mina(p, dt):
    M.begin(p)
    M.step(p, dt)


@pytest.mark.parametrize("modelo", ["sedan", "lancha", "helicoptero", "ferro_regional"])
def test_mina_adherida_destruye_portador_inmovil_vacio_a_los_cinco_segundos(robot, monkeypatch, modelo):
    p = _partida(robot, invulnerable=False, vuelo_real=True, bomberos_acuden=False)
    p.app.vuelo_en_pruebas = True
    if modelo == "lancha":
        p.cambiar_mapa("mar", 1200., 800.)
        p.personas = []
        for otro in list(p.vehiculos):
            p.quitar_vehiculo(otro)
    _poner(p, "minas", "minas_vehiculos")
    x, y = p.pos()
    v = p.crear_vehiculo(modelo, x + 6, y, 0, "aparcado")
    anuncios = []
    decir = p.decir
    def anunciar(texto, *args, **kwargs):
        anuncios.append(texto)
        return decir(texto, *args, **kwargs)
    monkeypatch.setattr(p, "decir", anunciar)
    state, row = _adherir(p, v)
    assert any("cinco segundos de simulación" in texto for texto in anuncios)
    salud = v.salud
    if modelo == "helicoptero":
        v.alt, v.fase = 60., "vuelo"
    p.j.x, p.j.y = x + 200, y + 200          # cinco segundos permiten alejarse realmente
    salud_jugador = p.j.salud
    _paso_mina(p, 0.)
    _paso_mina(p, 4.75)
    _paso_mina(p, .249)
    assert not v.muerto and v.salud == salud and state["detonations"] == 0
    assert not M._detonate(p, state, row["id"])  # tampoco una cola antigua puede adelantarse
    _paso_mina(p, .001)
    assert v.muerto and v not in p.vehiculos and not state["mines"]
    assert state["detonations"] == 1 and p.j.salud == salud_jugador
    assert v._world_fire_owner["jugador"] and v._world_fire_owner["alcance"] is False
    assert p.j.puntos_busqueda == 0
    _paso_mina(p, 10.)
    assert state["detonations"] == 1


def test_mina_adherida_ignora_contacto_tripulacion_y_teletransporte_antes_del_fusible(robot):
    from pruebas.test_182_trucos import _enemigo
    p = _partida(robot, invulnerable=True, bomberos_acuden=False)
    _poner(p, "minas", "minas_vehiculos", "minas_teletransporte")
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x + 6, y, 0, "aparcado")
    state, row = _adherir(p, v)
    tripulante = Persona("enemigo", v.x, v.y, "Pasajero real")
    tripulante.salud = 250.
    v.pasajeros, v.ocupado = [tripulante], True
    p.personas.append(tripulante)
    contacto = Persona("civil", x - 30, y, "Peatón")
    p.personas.append(contacto)
    lejos = _enemigo(p, x + 150, y, salud=300)
    salud = v.salud
    _paso_mina(p, 1.25)
    M.begin(p)
    contacto.x = x + 30                       # cruce de todo el portador en un fotograma
    M.step(p, .25)
    _paso_mina(p, 3.25)
    assert state["detonations"] == 0 and v.salud == salud
    assert tripulante.salud == 250 and lejos.salud == 300
    assert row["carrier"] == v._player_mine_carrier
    _paso_mina(p, .25)
    assert v.muerto and tripulante.muerto and tripulante._causa_baja_jugador
    assert lejos.salud == 300 and state["detonations"] == 1


@pytest.mark.parametrize("salida", ["seguir", "salir", "cambiar", "apagar"])
def test_fusible_adherido_consulta_ocupacion_y_opcion_solo_al_estallar(robot, salida):
    p = _partida(robot, invulnerable=True, bomberos_acuden=False)
    _poner(p, "minas", "minas_vehiculos", "armas_desde_vehiculo", "vehiculo_indestructible")
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    p._subir(v, False, callar=True)
    state, _ = _adherir(p, v)
    _paso_mina(p, 4.75)
    assert not v.muerto and v.salud == v.salud_max
    if salida in ("salir", "cambiar"):
        p.salir_vehiculo(forzado=True)
        p.j.x, p.j.y = x + 100, y + 100
    otro = None
    if salida == "cambiar":
        otro = p.crear_vehiculo("sedan", x + 100, y + 100, 0, "aparcado")
        p._subir(otro, False, callar=True)
    if salida == "apagar":
        p.truco_alternar("vehiculo_indestructible")
    _paso_mina(p, .25)
    assert state["detonations"] == 1 and not state["mines"]
    assert v.muerto is (salida != "seguir")
    if salida == "seguir":
        assert p.j.veh is v and v.salud == v.salud_max and v.ardiendo < 0
    if otro:
        assert p.j.veh is otro and not otro.muerto and otro.salud == otro.salud_max


def test_fusible_adherido_guardado_cifrado_mapa_y_pausa_conservan_tiempo_restante(robot, tmp_path):
    from juego import cifrado
    p = _partida(robot, invulnerable=True, bomberos_acuden=False)
    _poner(p, "minas", "minas_vehiculos", "armas_desde_vehiculo")
    v = p.crear_vehiculo("sedan", *p.pos(), 0, "aparcado")
    p._subir(v, False, callar=True)
    state, row = _adherir(p, v)
    _paso_mina(p, 2.)
    token, origen = row["carrier"], p.mundo.id
    ruta = tmp_path / "fusible.pbs"
    cifrado.escribir_json(str(ruta), p.a_dict(), cifrado=True)
    robot.app.empezar_partida(cifrado.leer_json(str(ruta)))
    p, anterior = robot.p, v
    v = p.j.veh
    assert v is not anterior and v._player_mine_carrier == token
    state = M._state(p)
    row = next(iter(state["mines"].values()))
    assert row["fuse_at"] - state["clock"] == 3.
    p.truco_alternar("minas")
    guardado = copy.deepcopy(M.dump(p))
    _paso_mina(p, 120.)
    assert M.dump(p) == guardado and not v.muerto
    p.truco_alternar("minas")
    p.cambiar_mapa("mar", 1200., 800.)
    M.begin(p)
    state = M._state(p)
    assert not p._player_mines[origen]["mines"]
    row = next(iter(state["mines"].values()))
    assert row["carrier"] == token and row["fuse_at"] - state["clock"] == 3.
    _paso_mina(p, 2.75)
    assert not v.muerto
    p.salir_vehiculo(forzado=True)
    p.j.x, p.j.y = v.x + 150, v.y + 150
    _paso_mina(p, .25)
    assert v.muerto and state["detonations"] == 1


def test_fusible_pausa_en_garaje_y_fuera_de_mapa_sin_aplicarse_a_otro_modelo(robot):
    p = _partida(robot, bomberos_acuden=False)
    _poner(p, "minas", "minas_vehiculos")
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x + 6, y, 0, "aparcado")
    state, row = _adherir(p, v)
    _paso_mina(p, 2.)
    ficha = p._ficha_garaje(v)
    garaje = p.j.garajes.setdefault("garaje_prueba", [])
    garaje.append(ficha)
    p.quitar_vehiculo(v)
    ajeno = p.crear_vehiculo("sedan", x + 6, y, 0, "aparcado")
    _paso_mina(p, 30.)
    assert row["fuse_at"] - state["clock"] == 3. and not ajeno.muerto
    mundo = p.mundo
    p.mundo = p.mapas["mar"]                    # el reloj de otra localidad no simula este garaje
    _paso_mina(p, 100.)
    p.mundo = mundo
    assert row["fuse_at"] - state["clock"] == 3.
    p.quitar_vehiculo(ajeno)
    nuevo = p._veh_de_dict(garaje.pop(), x + 6, y)
    R.sincronizar(p)
    assert nuevo._player_mine_carrier == row["carrier"] and nuevo is not v
    p.j.x, p.j.y = x + 150, y + 150
    _paso_mina(p, 2.75)
    assert not nuevo.muerto
    _paso_mina(p, .25)
    assert nuevo.muerto and state["detonations"] == 1


def test_mina_adherida_antigua_migra_sin_reactivar_contacto_pendiente(robot):
    p = _partida(robot, invulnerable=True, bomberos_acuden=False)
    _poner(p, "minas", "minas_vehiculos", "minas_teletransporte")
    v = p.crear_vehiculo("sedan", p.j.x + 6, p.j.y, 0, "aparcado")
    state, row = _adherir(p, v)
    _paso_mina(p, 2.)
    guardado = M.dump(p)
    del guardado[p.mundo.id]["mines"][0]["fuse_at"]
    guardado[p.mundo.id]["pending"] = [{
        "segment": [v.x, v.y, 0., v.x, v.y, 0., 1., 2., "v:" + row["carrier"]],
        "cutoff": row["id"],
        "attached": [[row["id"], "v:" + row["carrier"], v.x, v.y, 0., v.x, v.y, 0., True]],
    }]
    M.load(p, guardado)
    state = M._state(p)
    row = next(iter(state["mines"].values()))
    assert row["fuse_at"] - state["clock"] == 5.
    assert all(not t["attached"] for t in state["_pending"])
    _paso_mina(p, 4.75)
    assert not v.muerto and state["detonations"] == 0
    _paso_mina(p, .25)
    assert v.muerto and state["detonations"] == 1


def test_mina_adherida_helicoptero_policial_completo_conserva_caida_nativa(robot):
    p = _partida(robot, invulnerable=True, vuelo_real=True, bomberos_acuden=False)
    p.app.vuelo_en_pruebas = True
    _poner(p, "minas", "minas_vehiculos", "armas_desde_vehiculo")
    p._heli_llega()
    v = p.heli["veh"]
    v.x, v.y = p.pos()
    propio = p.crear_vehiculo("helicoptero", v.x + 6, v.y, 0, "aparcado")
    p._subir(propio, False, callar=True)
    propio.fase, propio.alt = "vuelo", R.altitude(p, v)
    assert A.distancia(p, v) <= 12.              # ambos aparatos reales a la misma altura
    state, _ = _adherir(p, v)
    salud = v.salud
    propio.x, propio.y = v.x + 150, v.y + 150
    derribos = p.j.stats.get("helicopteros", 0)
    _paso_mina(p, 4.75)
    assert not v.muerto and v.salud == salud
    _paso_mina(p, .25)
    assert v.muerto and p.heli["veh"] is v and p.heli["estado"] == "cae"
    assert p.j.stats["helicopteros"] == derribos + 1 and state["detonations"] == 1
    p._helicoptero(2.3)
    assert p.heli is None and p.j.stats["helicopteros"] == derribos + 1


def test_fusible_adherido_produce_un_siniestro_real_sin_mina_en_el_reemplazo(robot):
    p = _partida(robot, bomberos_acuden=False)
    _poner(p, "minas", "minas_vehiculos")
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x + 6, y, 0, "aparcado")
    assert p.hacer_mio(v, callar=True)
    p.j.seguro_desde = p.dia
    assert p.seguro_cubre()
    state, _ = _adherir(p, v)
    p.j.x, p.j.y = x + 150, y + 150
    _paso_mina(p, 5.)
    assert v.muerto and state["detonations"] == 1 and len(p.j.seguro_pend) == 1
    pendiente = copy.deepcopy(p.j.seguro_pend)
    assert not {"player_mine_carrier", "world_burn", "world_fire"} & pendiente[0]["ficha"].keys()
    _paso_mina(p, 20.)
    assert p.j.seguro_pend == pendiente and state["detonations"] == 1
