"""El primer agresor y el autor letal son hechos distintos, incluso con trucos."""
import copy

import pytest

from juego import defensa_propia as D, trucos_robo as R, trucos_mundo as TM
from juego import trucos_armas as A, necesidades_npc as NN, realismo_npc as RN
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner


def partida(robot):
    p = _partida(robot, defensa_propia=True, invulnerable=True, sin_policia=False,
                 mod_policia=False, bomberos_acuden=True, atropellos_realistas=True)
    p.mision = p.trabajo = None
    p.j.ciudadania = 0
    p.t = 100
    testigo = Persona("civil", p.j.x + 20, p.j.y, "Testigo")
    testigo.estado, testigo.hostil = "quieto", False
    p.personas.append(testigo)
    return p


def actor(p, tipo="enemigo", tag=None, salud=50):
    q = Persona(tipo, p.j.x + 1, p.j.y, "Atacante real")
    q.hostil, q.activo, q.estado, q.avisado = True, True, "ataca", True
    q.arma, q.salud, q.tag, q.t_disparo = "pistola", salud, tag, 0
    q.agresor = q.provocado = False
    p.personas.append(q)
    return q


@pytest.mark.parametrize("tipo,tag", [("enemigo", "mision"), ("civil", None), ("policia", None)])
def test_ataque_real_fallido_o_devuelto_no_depende_de_profesion(robot, monkeypatch, tipo, tag):
    p = partida(robot)
    if tipo == "policia":
        p.poner_busqueda(2)  # una búsqueda existente no desaparece al defenderse
        p.actualizar_policia(0)
    q = actor(p, tipo, tag, 1)
    antes = p.j.puntos_busqueda
    monkeypatch.setattr("juego.combate.random.random", lambda: 1.0)
    p.actualizar_personas(.01)  # ataque real fallido, sin trucos de robo ni reflexión
    assert q.agresor and not q.provocado and not q.muerto
    assert p.j.puntos_busqueda == antes
    _poner(p, "devolver_disparos")
    q.t_disparo = 0
    p.actualizar_personas(.01)
    assert q.muerto and R.tomado(q)
    assert p.j.puntos_busqueda == antes
    assert q._causa_baja_jugador is True


@pytest.mark.parametrize("arma", ["punos", "pistola", "granada"])
def test_ultimo_agresor_y_uso_del_arma_conservan_defensa(robot, monkeypatch, arma):
    p = partida(robot)
    q = actor(p, salud=1)
    R.al_atacar(p, q)
    if arma != "punos":
        p.dar_arma(arma, 50)
    p.j.arma, p.objetivo, p.j.t_ataque = arma, q, 0
    monkeypatch.setattr("juego.combate.random.random", lambda: 0.0)
    p.atacar()
    if arma == "granada":
        e = p.explosiones.pop()
        assert e["defensa_uso"] is True
        # El blanco puede haber caído antes del proyectil: el motivo ya está capturado.
        p.danar_persona(q, 100)
        p._estallar(e)
    assert q.muerto and p.j.puntos_busqueda == 0
    assert not p.en_defensa_propia()  # no depende de que siga vivo otro enemigo


def test_estar_bajo_ataque_no_justifica_herir_a_otra_persona(robot, monkeypatch):
    p = partida(robot)
    agresor = actor(p)
    R.al_atacar(p, agresor)
    inocente = actor(p, "civil", salud=100)
    inocente.hostil, inocente.estado = False, "quieto"
    p.dar_arma("pistola", 50)
    p.objetivo, p.j.t_ataque = inocente, 0
    monkeypatch.setattr("juego.combate.random.random", lambda: 0.0)
    p.atacar()
    assert inocente.salud < 100 and inocente.provocado
    assert p.j.puntos_busqueda > 0 and not inocente.agresor


def test_disparo_fallido_del_jugador_no_se_convierte_en_defensa(robot, monkeypatch):
    p = partida(robot)
    q = actor(p, tag="mision")
    p.dar_arma("pistola", 50)
    p.objetivo, p.j.t_ataque = q, 0
    monkeypatch.setattr("juego.combate.random.random", lambda: 1.0)
    p.atacar()
    assert q.provocado and not q.agresor and q.salud == 50
    p.actualizar_personas(.01)
    assert not q.agresor
    antes = p.j.puntos_busqueda
    p.danar_persona(q, 100)
    assert q.muerto and p.j.puntos_busqueda > antes


def test_explosion_defensiva_no_perdona_el_dano_colateral(robot, monkeypatch):
    p = partida(robot)
    q = actor(p, salud=1)
    R.al_atacar(p, q)
    inocente = actor(p, "civil", salud=100)
    inocente.hostil = False
    p.dar_arma("granada", 20)
    p.objetivo = q
    p.atacar()
    e = p.explosiones.pop()
    assert e["defensa_uso"]
    monkeypatch.setattr("juego.combate.random.random", lambda: 0)
    p._estallar(e)
    assert q.muerto and inocente.salud < 100 and inocente.provocado
    assert p.j.puntos_busqueda > 0


def test_fuego_mina_y_arma_arrojada_responden_al_agresor_real(robot, monkeypatch):
    p = partida(robot)
    _poner(p, "minas", "armas_arrojadizas", "alcance_mapa", "armas_incendio")
    monkeypatch.setattr("juego.trucos_armas.random.random", lambda: 0)
    q = actor(p, "civil", salud=1)
    R.al_atacar(p, q)
    p.objetivo = q
    p.dar_arma("navaja")
    assert A.lanzar(p, p.armas_d["navaja"])
    A.paso(p, 10)
    assert q.muerto and p.j.puntos_busqueda == 0
    q = actor(p, "civil", salud=1)
    R.al_atacar(p, q)
    p.objetivo = q
    p.dar_arma("mina_incendiaria", 10)
    TM.poner_mina(p, p.armas_d["mina_incendiaria"])
    from juego import minas_persistentes as MP
    state = MP._state(p)
    m = next(iter(state["mines"].values()))
    assert m["defensa_uso"] and p.j.puntos_busqueda == 0
    assert MP._detonate(p, state, m["id"])
    assert not MP._detonate(p, state, m["id"])
    assert q.muerto and p.j.puntos_busqueda == 0
    q = actor(p, "civil", salud=1)
    R.al_atacar(p, q)
    p.objetivo = q
    p.dar_arma("lanzallamas", 20)
    TM._llama(p, p.armas_d["lanzallamas"])
    assert q.muerto and p.j.puntos_busqueda == 0


def test_herida_y_fuego_persistentes_no_confunden_causa_con_legitimidad(robot):
    p = partida(robot)
    q = actor(p, "civil", salud=1)
    R.al_atacar(p, q)
    f = {"x": q.x, "y": q.y, "radio": 4, "rn_jugador": True}
    RN.fuego(p, f, .01)
    assert q.muerto and q._causa_baja_jugador is True and p.j.puntos_busqueda == 0
    q = actor(p, "civil", salud=1)
    R.al_atacar(p, q)
    RN.lesionar(p, q, "herida", responsable=True)
    RN.paso(p, 30)
    assert q.muerto and q._causa_baja_jugador is True and p.j.puntos_busqueda == 0


def test_causa_letal_no_es_quien_hirio_antes_y_robo_sigue_independiente(robot):
    p = partida(robot)
    _poner(p, "robar_agresores")
    q = actor(p, salud=100)
    R.al_atacar(p, q)
    p.danar_persona(q, 1)
    otro = actor(p)
    p.herir_por_otro(q, 999, otro)
    assert q.muerto and R.tomado(q) and q._causa_baja_jugador is False
    assert p.j.puntos_busqueda == 0
    civil = actor(p, "civil")
    civil.hostil, civil.estado = False, "quieto"
    antes = p.j.dinero
    p.herir_por_otro(civil, 999, None)
    assert civil.muerto and not R.tomado(civil)
    assert civil._causa_baja_jugador is False and p.j.dinero == antes


def test_guardado_del_agresor_y_provocacion_no_depende_del_reloj(robot):
    p = partida(robot)
    q = actor(p, "civil")
    R.al_atacar(p, q)
    d = copy.deepcopy(NN.guardar_persona(q))
    nuevo = actor(p, "civil")
    NN.cargar_persona(nuevo, d)
    p.t = 0
    assert D.legitima(p, nuevo) and not nuevo.provocado
    nuevo.agresor = False
    D.iniciar(p, nuevo)
    d = NN.guardar_persona(nuevo)
    NN.cargar_persona(q, d)
    R.al_atacar(p, q)
    assert q.provocado and not D.legitima(p, q)


def test_opcion_apagada_y_red_no_adquieren_nuevo_permiso(robot, monkeypatch):
    p = partida(robot)
    q = actor(p, "policia")
    p.cfg["defensa_propia"] = False
    R.al_atacar(p, q)
    assert not q.agresor and not D.legitima(p, q)
    p.cfg["defensa_propia"] = True
    for campo in ("en_servidor", "pendiente", "amigos"):
        with monkeypatch.context() as m:
            if campo == "en_servidor":
                m.setattr(p, "en_servidor", True)
            elif campo == "pendiente":
                m.setattr(p.app, "enlace", object())
            else:
                m.setattr(p, "online_activo", lambda: True)
            D.recibir(p, q)
            assert not q.agresor and not D.local(p)


@pytest.mark.parametrize("armado", [False, True])
def test_helicoptero_atacante_no_anade_represalia_y_observador_conserva_consecuencias(robot, armado):
    from juego import trucos_policia as P
    from pruebas.test_cheats_policia import _base, _heli
    p = _base(robot)
    p.cfg["defensa_propia"] = True
    if armado:
        _poner(p, P.HELICOPTEROS)
    h = _heli(p)
    v = h["veh"]
    puntos, cargos, ciudadania, represalia = p.j.puntos_busqueda, p.j.cargos_helicoptero, p.j.ciudadania, p.t_represalia
    if armado:
        P.helicoptero(p, h, .01)
        assert v.agresor
    else:
        assert not getattr(v, "agresor", False)
    p.danar_vehiculo(v, v.salud_max * 2, arma_jugador=True)
    assert p.heli["estado"] == "cae" and p.j.stats["helicopteros"] == 1
    if armado:
        assert p.j.puntos_busqueda == puntos and p.j.cargos_helicoptero == cargos
        assert p.j.ciudadania == ciudadania and p.t_represalia == represalia
    else:
        assert p.j.cargos_helicoptero == cargos + 1 and p.j.ciudadania < ciudadania
        assert p.t_represalia > p.t


def test_gas_pimienta_contra_agente_que_ataco_y_vecino_inocente(robot, monkeypatch):
    p = partida(robot)
    q = actor(p, "policia")
    R.al_atacar(p, q)
    p.dar_arma("gas_pimienta")
    monkeypatch.setattr("juego.defensa.random.random", lambda: .5)
    assert p.rociar_a(q)
    assert q.salud == 50 and p.j.puntos_busqueda == 0
    civil = actor(p, "civil")
    civil.hostil = False
    assert p.rociar_a(civil)
    assert civil.salud == 50 and p.j.puntos_busqueda > 0 and civil.provocado


def test_reflejar_no_lava_la_provocacion_del_jugador(robot):
    p = partida(robot)
    q = actor(p, "policia", salud=1)
    q.provocado = True
    _poner(p, "devolver_disparos")
    assert p.truco_devolver(q, p.armas_d["pistola"])
    assert q.muerto and R.tomado(q) and not q.agresor
    assert p.j.puntos_busqueda > 0 and q._causa_baja_jugador is True


def test_serializadores_rebelde_y_necesidades_conservan_ambos_lados(robot):
    from juego import trucos_policia as P
    p = partida(robot)
    q = actor(p, "policia")
    q.tr_atacante, q.provocado = True, True
    r = {}
    P._guardar_agente(p, q, r)
    nuevo = actor(p, "policia")
    P._aplicar(nuevo, copy.deepcopy(r))
    assert nuevo.provocado and not nuevo.agresor
    assert not D.legitima(p, nuevo)
    q.provocado, q.agresor = False, True
    P._guardar_agente(p, q, r)
    P._aplicar(nuevo, copy.deepcopy(r))
    assert nuevo.agresor and not nuevo.provocado and D.legitima(p, nuevo)
