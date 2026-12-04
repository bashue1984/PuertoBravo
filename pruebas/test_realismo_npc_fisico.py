"""Reglas físicas normales para NPC reales; ningún permiso personal se hereda."""
from types import SimpleNamespace

import pytest

from juego.entidades import Persona
from juego import realismo_npc as RN, vehiculos_calle as VC, trucos_mundo as TM


def preparar(robot):
    p = robot.nueva_partida()
    for k, valor in dict(atropellos_realistas=True, bomberos_acuden=True, permitir_trucos=True,
                         sucesos=False, patrullas_calle=False, ambulancias=False,
                         invulnerable=True, sin_policia=False, mod_policia=False).items():
        p.cfg[k] = valor
    p.personas = []
    p.vehiculos = []
    p.mision = p.trabajo = None
    p.t_poblar = p.t_evento = 1e9
    return p


def persona(p, tipo="civil", dx=30):
    x, y = p.pos()
    q = Persona(tipo, x + dx, y, "Habitante de prueba")
    q.salud = 100
    p.personas.append(q)
    return q


def test_atropello_npc_usa_masa_real_no_invulnerabilidad_del_jugador(robot, monkeypatch):
    p = preparar(robot)
    q = persona(p)
    v = p.crear_vehiculo("bici", q.x, q.y, 0, "trafico")
    v.vel = 6
    monkeypatch.setattr(RN.random, "random", lambda: .999)
    salud_jugador = p.j.salud
    assert RN.impacto(p, q, v)
    assert q.salud == pytest.approx(100 - 6 * VC.clase_de(v.modelo)["dano_ms"])
    assert p.j.salud == salud_jugador and not p.j.estrellas
    assert not q.muerto


def test_atropello_barrido_npc_no_tunel_ni_tripulantes_ni_salto(robot, monkeypatch):
    p = preparar(robot)
    q = persona(p)
    v = p.crear_vehiculo("bici", q.x - 5, q.y, 90, "trafico")
    v.vel = 10
    tripulante = persona(p, dx=30)
    v.pasajeros = [tripulante]
    monkeypatch.setattr(RN.random, "random", lambda: .999)
    x0, y0 = v.x, v.y
    v.x += 10
    RN.trayecto(p, v, x0, y0, 1)
    assert q.salud < 100 and tripulante.salud == 100
    salud = q.salud
    RN.trayecto(p, v, v.x, v.y, 1)
    assert q.salud == salud
    q.x = v.x + 50
    x0 = v.x
    v.x += 100
    RN.trayecto(p, v, x0, y0, .02)
    assert q.salud == salud


def test_lesion_npc_mismo_dato_factor_caducidad_y_sangrado(robot):
    p = preparar(robot)
    q = persona(p)
    RN.lesionar(p, q, "brazo")
    assert RN.factor_paso(p, q) == VC.lesion("brazo")["velocidad"]
    assert RN.factor_punteria(p, q) == 1 + VC.lesion("brazo")["punteria"]
    assert q.vel == 1.3
    p.reloj += VC.lesion("brazo")["horas"] * 60
    RN.paso(p, 1)
    assert q.lesion_npc == {} and RN.factor_paso(p, q) == 1
    RN.lesionar(p, q, "herida")
    salud = q.salud
    RN.paso(p, 60)
    assert q.salud == pytest.approx(salud - VC.lesion("herida")["sangra"])
    assert not p.j.estrellas


def test_lesion_npc_guardada_sin_perder_causa_ni_tiempo(robot):
    from juego import necesidades_npc as N
    p = preparar(robot)
    q = persona(p)
    RN.lesionar(p, q, "herida", responsable=True)
    ficha = N.guardar_persona(q)
    copia = persona(p)
    N.cargar_persona(copia, ficha)
    assert copia.lesion_npc == q.lesion_npc and copia.lesion_npc is not q.lesion_npc
    assert copia.lesion_npc["responsable"] is True
    RN.paso(p, 60)
    assert copia.salud < 100


@pytest.mark.parametrize("modo", ["apagado", "servidor", "amigos", "pendiente", "remoto"])
def test_fisica_npc_apagada_y_red_no_modifican_salud_ni_lesion(robot, modo):
    p = preparar(robot)
    q = persona(p)
    RN.lesionar(p, q, "herida")
    v = p.crear_vehiculo("bici", q.x, q.y, 0, "trafico")
    v.vel = 12
    if modo == "apagado":
        p.cfg["atropellos_realistas"] = p.cfg["bomberos_acuden"] = False
    elif modo == "servidor":
        p.en_servidor = True
    elif modo == "amigos":
        p.red = SimpleNamespace(conectado=True)
    elif modo == "pendiente":
        p.app.enlace = object()
    else:
        q.po_id = "otro"
    RN.impacto(p, q, v)
    RN.paso(p, 60)
    RN.fuego(p, {"x": q.x, "y": q.y}, 1)
    assert q.salud == 100 and RN.factor_paso(p, q) == RN.factor_punteria(p, q) == 1
    p.en_servidor, p.red, p.app.enlace = False, None, None


@pytest.mark.parametrize("propagable_primero", (False, True))
def test_incendio_normal_y_propagable_queman_una_sola_vez(robot, propagable_primero):
    p = preparar(robot)
    q = persona(p, "enemigo")
    q.hostil = True
    p.truco_alternar("fuego_propagable")
    f = p.vc_incendio(q.x, q.y, "Prueba normal")
    assert f and f["rn_jugador"] is False
    assert f["persistente"]
    pasos = (lambda dt: TM._fuego(p, dt), p._vc_fuegos_paso)
    if not propagable_primero:
        pasos = pasos[::-1]
    for paso in pasos:
        paso(1)
    assert q.salud == pytest.approx(100 - 12)
    p.t += .25
    for paso in pasos:
        paso(.25)
    assert q.salud == pytest.approx(100 - 15)
    p.t += .75
    for paso in pasos:
        paso(.75)
    assert q.salud == pytest.approx(100 - 24)


def test_fuego_propagable_solo_conserva_golpe_letal_y_reloj_compartido(robot):
    p = preparar(robot)
    p.truco_alternar("fuego_propagable")
    p.truco_alternar("espiritu_letal")
    p.tru()["espiritu"] = 100
    q = persona(p, "enemigo")
    q.hostil, q.estado, q.agresor = True, "ataca", True
    q.salud = 10000
    f = TM.prender(p, q.x, q.y, "Fuego propio")
    assert f["persistente"]
    TM._fuego(p, .15)
    assert not q.muerto and q.salud == 10000
    TM._fuego(p, .10)
    assert q.muerto
    otro = persona(p, "enemigo")
    otro.hostil, otro.estado, otro.agresor = True, "ataca", True
    otro.salud = 10000
    p._vc_fuegos_paso(.01)
    assert not otro.muerto and otro.salud == 10000
    p.t += .25
    TM._fuego(p, .25)
    assert otro.muerto


def test_fotogramas_reales_comparten_cadencia_de_fuego_y_pausan_a_cero(robot):
    p = preparar(robot)
    # Esta prueba conserva la cadencia nativa; el fuego persistente tiene su propio reloj guardado.
    assert not p.truco("fuego_propagable")
    p.truco_alternar("velocidad_mundo")
    p.tru()["velocidad"] = 100
    q = persona(p, "enemigo")
    q.activo = q.hostil = False
    q.estado, q.vel = "quieto", 0
    f = p.vc_incendio(q.x, q.y, "Fuego de fotogramas")
    f["t_propaga"] = 100
    robot.frames(10, dt=.05)
    assert q.salud == pytest.approx(100 - VC.AJ("restos_dano"))
    robot.frames(9, dt=.05)
    assert q.salud == pytest.approx(100 - VC.AJ("restos_dano"))
    robot.frames(3, dt=.05)
    assert q.salud == pytest.approx(100 - 2 * VC.AJ("restos_dano"))
    p.tru()["velocidad"] = 0
    antes = q.salud, f["rn_quema"], f["t"], p.t
    robot.frames(30, dt=.05)
    assert (q.salud, f["rn_quema"], f["t"], p.t) == antes


def test_fuego_ambiental_mata_sin_robar_ni_espiritu_y_deja_actor_real(robot):
    from juego import trucos_conflictos as C
    from juego import trucos_robo as R
    p = preparar(robot)
    p.truco_alternar("robar_agresores")
    p.truco_alternar("espiritu_vampiro")
    q = persona(p, "enemigo")
    agente = persona(p, "policia", dx=60)
    q.hostil, q.estado = True, "ataca"
    q._tr_conflictos_objetivo = agente  # pelea ajena, no un ataque al jugador
    assert not R.atacante(p, q)
    q._tr_conflicto = "prueba"
    q.salud = 1
    dinero, bajas, espiritu = p.j.dinero, p.j.stats.get("enemigos", 0), p.tru().get("espiritu", 0)
    f = p.vc_incendio(q.x, q.y, "Prueba ambiental")
    RN.fuego(p, f, 1)
    assert q.muerto and not getattr(q, "tr_robo_tomado", False)
    assert (p.j.dinero, p.j.stats.get("enemigos", 0), p.tru().get("espiritu", 0)) == (dinero, bajas, espiritu)
    assert not p.j.estrellas
    assert C.eventos(p)[-1]["autor"] == ""
    q2 = persona(p, "enemigo")
    q2.salud = 1
    q2._tr_conflicto = "prueba"
    p.herir_por_otro(q2, 1, agente)
    assert C.eventos(p)[-1]["autor"] == agente.nombre
    assert p.j.dinero == dinero


def test_fuego_normal_cabina_aire_y_local_cerrado_no_reciben_fuego_de_calle(robot):
    p = preparar(robot)
    q = persona(p)
    v = p.crear_vehiculo("helicoptero", q.x, q.y, 0, None)
    v.alt = 100
    v.fase = "vuelo"
    v.pasajeros = [q]
    interior = persona(p)
    local = next(l for l in p.mundo.lugares.values() if l.tipo in ("bar", "comida", "tienda"))
    interior.necesidades_lugar, interior.necesidades_mapa = local.id, local.mapa
    libre = persona(p)
    f = p.vc_incendio(q.x, q.y, "Prueba")
    RN.fuego(p, f, 1)
    assert q.salud == interior.salud == 100
    assert libre.salud < 100


def test_explosion_ambiental_y_sus_restos_no_roban_ni_cuentan_como_jugador(robot):
    from juego import trucos_robo as R
    p = preparar(robot)
    p.truco_alternar("robar_agresores")
    q = persona(p, "enemigo")
    q.hostil, q.estado = True, "quieto"
    v = p.crear_vehiculo("bici", q.x, q.y, 0, "trafico")
    tripulante = persona(p, "enemigo", dx=60)
    tripulante.hostil, tripulante.estado = True, "quieto"
    v.pasajeros = [tripulante]
    assert not R.atacante(p, q) and not R.atacante(p, tripulante)
    dinero, bajas = p.j.dinero, p.j.stats.get("enemigos", 0)
    p.danar_vehiculo(v, v.salud + 1, responsable=False)
    assert v._rn_causa_jugador is False
    p.explotar(v)
    assert q.muerto and tripulante.muerto
    assert not getattr(q, "tr_robo_tomado", False) and not getattr(tripulante, "tr_robo_tomado", False)
    assert p.j.dinero == dinero and p.j.stats.get("enemigos", 0) == bajas
    assert p.vc_fuegos[-1]["rn_jugador"] is False


@pytest.mark.parametrize("otro_npc", (False, True))
def test_agresor_real_se_roba_antes_del_dano_ajeno_sin_credito_de_baja(robot, otro_npc):
    from juego import trucos_robo as R
    p = preparar(robot)
    p.truco_alternar("robar_agresores")
    p.truco_alternar("espiritu_vampiro")
    p.tru()["espiritu"] = 7
    q = persona(p, "enemigo")
    q.hostil, q.estado, q.agresor = True, "ataca", True
    q.salud, q.dinero = 2, 37
    q.tr_bolsillo = {"dinero": 37, "objetos": [], "municion": 0}
    autor = persona(p, "policia", dx=60) if otro_npc else None
    dinero, bajas, ciudadania = p.j.dinero, p.j.stats.get("enemigos", 0), p.j.ciudadania
    assert R.atacante(p, q)
    p.herir_por_otro(q, 0, autor)
    assert not R.tomado(q) and p.j.dinero == dinero
    p.herir_por_otro(q, 1, autor)
    assert not q.muerto and R.tomado(q) and q.dinero == 0
    assert p.j.dinero == dinero + 37
    p.herir_por_otro(q, 1, autor)
    p.herir_por_otro(q, 100, autor)
    assert q.muerto and p.j.dinero == dinero + 37
    assert p.j.stats.get("enemigos", 0) == bajas and p.truco_espiritu() == 7
    assert p.j.ciudadania == ciudadania and p.j.puntos_busqueda == 0


def test_atropello_y_fuego_del_jugador_conservan_delito_y_bajas(robot, monkeypatch):
    p = preparar(robot)
    q = persona(p, "policia")
    q.salud = 1
    v = p.crear_vehiculo("bici", q.x, q.y, 0, "trafico")
    v.vel = 6
    monkeypatch.setattr(RN.random, "random", lambda: .999)
    RN.impacto(p, q, v, responsable=True)
    # El delito registra puntos; el paso policial nativo convierte esos puntos
    # en estrellas. No sustituir ninguna de las dos rutas por una asignación.
    assert q.muerto and p.j.puntos_busqueda > 0
    p.actualizar_policia(0)
    assert q.muerto and p.j.estrellas > 0
    enemigo = persona(p, "enemigo", dx=60)
    enemigo.salud = 1
    bajas = p.j.stats.get("enemigos", 0)
    f = TM.prender(p, enemigo.x, enemigo.y, "Fuego propio")
    RN.fuego(p, f, 1)
    assert enemigo.muerto and p.j.stats["enemigos"] == bajas + 1
