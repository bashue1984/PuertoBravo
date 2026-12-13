"""Atracos antes del ataque y de la baja; E conserva a la persona de Q; Espíritu con armas reales."""
import copy

import pygame
import pytest

from juego import trucos_robo as R, trucos_mundo as TM
from juego import seleccion_robo as S
from juego.entidades import Jugador, Persona
from pruebas.test_182_trucos import _partida, _poner, _enemigo


def _bolsillo(q, dinero=37, arma="pistola", municion=3, objetos=()):
    q.arma, q.dinero = arma, dinero
    q.tr_bolsillo = {"dinero": dinero, "objetos": list(objetos), "municion": municion}
    return q


def _dinero(p):
    return p.j.dinero


def test_robo_previo_a_golpes_disparos_y_explosivos_fallidos(robot, monkeypatch):
    p = _partida(robot, defensa_propia=False)
    _poner(p, "robar_agresores", "invencible")
    x, y = p.pos()
    # Fuerza el fallo, no el ataque: se usa el mismo bucle real y el arma real del NPC.
    monkeypatch.setattr("juego.combate.random.random", lambda: 1.0)
    for arma in ("punos", "navaja", "pistola", "molotov"):
        q = _bolsillo(_enemigo(p, x + 1, y), arma=arma)
        q.agresor, q.tag, q.t_disparo = False, "mision", 0
        antes, salud = _dinero(p), p.j.salud
        p.actualizar_personas(0.01)
        assert R.tomado(q) and q.ha_resistido and q.tr_atacante
        assert _dinero(p) == antes + 37 and q.dinero == 0
        assert p.j.salud == salud and not q.muerto
        q.t_disparo = 0
        p.actualizar_personas(0.01)
        assert _dinero(p) == antes + 37
        p.personas.remove(q)


def test_robo_previo_al_disparo_devuelto_y_sin_botin_doble_al_apagar(robot):
    p = _partida(robot)
    _poner(p, "robar_agresores", "devolver_disparos")
    x, y = p.pos()
    q = _bolsillo(_enemigo(p, x + 8, y, salud=1))
    q.t_disparo = 0
    p.j.armas.pop("pistola", None)
    antes = _dinero(p)
    p.actualizar_personas(0.01)
    assert q.muerto and R.tomado(q) and q.arma is None
    assert _dinero(p) == antes + 37
    assert p.j.armas["pistola"] == {"cargador": 3, "reserva": 0}
    assert not [o for o in p.objetos if o.tipo in ("dinero", "arma", "municion")]
    p.truco_alternar("robar_agresores")
    assert p.soltar_botin(q) is None
    p.danar_persona(q, 100)
    assert _dinero(p) == antes + 37 and p.j.armas["pistola"]["reserva"] == 0


def test_robo_antes_del_contacto_y_de_la_baja_causada_por_otro(robot):
    p = _partida(robot)
    _poner(p, "robar_agresores", "eliminar_al_contacto")
    x, y = p.pos()
    q = _bolsillo(_enemigo(p, x + 0.5, y, salud=900))
    antes = _dinero(p)
    TM._contacto(p)
    assert q.muerto and q.dinero == 0 and R.tomado(q) and _dinero(p) == antes + 37
    p.truco_alternar("eliminar_al_contacto")
    q2 = _bolsillo(_enemigo(p, x + 4, y, salud=900))
    agente = Persona("policia", x + 5, y, "Agente")
    p.personas.append(agente)
    p.herir_por_otro(q2, 1000, agente)
    assert q2.muerto and R.tomado(q2) and _dinero(p) == antes + 74


def test_robo_incluye_bofetada_y_agente_desde_vehiculo(robot):
    p = _partida(robot, defensa_propia=False)
    _poner(p, "robar_agresores", "invencible")
    x, y = p.pos()
    civil = _bolsillo(Persona("civil", x + 1, y, "Vecino"), arma=None)
    p.personas.append(civil)
    p.pegarte(civil)
    assert R.tomado(civil) and civil.dinero == 0
    p.personas.remove(civil)
    v = p.crear_vehiculo("sedan", x, y, 0, None)
    p._subir(v, False, callar=True)
    q = _bolsillo(_enemigo(p, x + 8, y, tipo="policia"))
    q.agresor, q.t_disparo = False, 0
    p.j.estrellas = 3
    p.actualizar_personas(0.01)
    assert R.tomado(q) and q.tr_atacante and p.j.veh is v


def test_pasajero_atacante_se_roba_antes_de_explotar_su_vehiculo(robot):
    p = _partida(robot)
    _poner(p, "robar_agresores")
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x + 20, y, 0, "enemigos")
    q = _bolsillo(_enemigo(p, x + 20, y))
    p.personas.remove(q)
    v.pasajeros = [q]
    antes = _dinero(p)
    p.explotar(v)
    assert q.muerto and R.tomado(q) and _dinero(p) == antes + 37


def test_e_usa_q_exacto_sin_arma_y_desde_tierra_mar_y_aire(robot):
    p = _partida(robot)
    _poner(p, "robar_objetivo", "categorias_objetivo")
    p.tru()["cat_objetivo"] = "personas"
    x, y = p.pos()
    cerca = _bolsillo(Persona("civil", x + 1, y, "Cerca"), arma=None)
    lejos = _bolsillo(Persona("civil", x + 60, y, "Lejos"), arma=None)
    p.personas += [cerca, lejos]
    p.j.arma = "punos"
    robot.tecla(pygame.K_q)
    assert p.objetivo is cerca
    robot.tecla(pygame.K_q)
    assert p.objetivo is lejos
    antes = _dinero(p)
    robot.tecla(pygame.K_e)
    assert R.tomado(lejos) and not R.tomado(cerca) and _dinero(p) == antes + 37
    for modelo in ("sedan", "lancha", "helicoptero"):
        q = _bolsillo(Persona("civil", x + 700, y, modelo), arma=None)
        p.personas.append(q)
        v = p.crear_vehiculo(modelo, x, y, 0, None)
        p._subir(v, False, callar=True)
        if modelo == "helicoptero":
            v.fase, v.alt = "vuelo", 250.0
        p.objetivo = q
        S.anotar(p, q, "q")
        posicion = (v.x, v.y, getattr(v, "alt", 0))
        robot.tecla(pygame.K_e)
        assert R.tomado(q) and p.j.veh is v and not R.tomado(cerca)
        assert posicion == (v.x, v.y, getattr(v, "alt", 0))
        p.salir_vehiculo(forzado=True)


def test_e_no_cambia_a_otro_si_objetivo_ausente_muerto_o_fuera_del_mapa(robot):
    p = _partida(robot)
    _poner(p, "robar_objetivo")
    x, y = p.pos()
    cerca = _bolsillo(Persona("civil", x + 1, y, "Cerca"), arma=None)
    p.personas.append(cerca)
    ausente = _bolsillo(Persona("civil", x + 1, y, "Ausente"))
    muerto = _bolsillo(Persona("civil", x + 1, y, "Muerto")); muerto.muerto = True
    ajeno = _bolsillo(Persona("civil", x + 1, y, "Otro mapa")); ajeno.mapa = "otro_mapa"
    p.personas += [muerto, ajeno]
    antes = _dinero(p)
    for q in (None, ausente, muerto, ajeno):
        p.objetivo = q
        S.anotar(p, q, "q")
        robot.tecla(pygame.K_e)
        assert not R.tomado(cerca) and _dinero(p) == antes


def test_e_normal_y_mayus_e_motor_se_conservan(robot):
    p = _partida(robot)
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x, y, 27, None)
    p._subir(v, False, callar=True)
    p.cfg["conduccion"] = "libre"
    v.rumbo = 27                                      # subir al coche lo alinea antes con la calzada real
    robot.tecla(pygame.K_e)
    assert v.rumbo == 0
    _poner(p, "robar_objetivo")
    q = _bolsillo(Persona("civil", x + 12, y, "Persona"), arma=None)
    p.personas.append(q)
    p.objetivo = q
    S.anotar(p, q, "q")
    estado = bool(getattr(v, "motor_apagado", False))
    robot.tecla(pygame.K_e, pygame.KMOD_SHIFT)
    assert bool(v.motor_apagado) is not estado and not R.tomado(q)


def test_robo_no_roba_pacificos_automaticamente_y_vacia_objetos_sin_inventarlos(robot):
    p = _partida(robot)
    _poner(p, "robar_agresores", "robar_objetivo")
    x, y = p.pos()
    q = _bolsillo(Persona("civil", x + 1, y, "Civil"), objetos=("reloj",))
    p.personas.append(q)
    antes = _dinero(p)
    assert not R.antes_de_dano(p, q, 1) and not R.tomado(q)
    p.objetivo = q
    S.anotar(p, q, "q")
    assert R.objetivo(p) and q.dinero == 0 and q.arma is None
    assert q.tr_bolsillo == {"dinero": 0, "objetos": [], "municion": 0}
    assert _dinero(p) == antes + 37
    mochila = copy.deepcopy(p.j.mochila)
    armas = copy.deepcopy(p.j.armas)
    assert R.objetivo(p)
    assert p.j.mochila == mochila and p.j.armas == armas and _dinero(p) == antes + 37


def test_robo_respeta_apagado_y_no_envia_nada_en_red(robot, monkeypatch):
    p = _partida(robot)
    x, y = p.pos()
    q = _bolsillo(_enemigo(p, x + 1, y))
    p.objetivo = q
    S.anotar(p, q, "q")
    assert not R.objetivo(p) and not R.al_atacar(p, q)
    _poner(p, "robar_objetivo", "robar_agresores")
    for atributo in ("en_servidor", "online_activo", "es_anfitrion", "enlace"):
        with monkeypatch.context() as m:
            if atributo == "enlace":
                m.setattr(p.app, "enlace", object())
            elif atributo == "en_servidor":
                m.setattr(p, atributo, True)
            else:
                m.setattr(p, atributo, lambda: True)
            assert not R.objetivo(p) and not R.al_atacar(p, q) and not R.antes_de_dano(p, q, 999)
            assert not R.tomado(q) and q.dinero == 37
    p.cfg["permitir_trucos"] = False
    assert not R.objetivo(p) and not R.al_atacar(p, q)
    copia = Jugador()
    copia.de_dict(copy.deepcopy(p.j.a_dict()))
    assert copia.trucos == p.j.trucos


def test_espiritu_letal_se_aplica_a_cada_arma_y_no_a_fallos(robot, monkeypatch):
    p = _partida(robot)
    _poner(p, "espiritu_letal", "armas_incendio", "armas_desde_vehiculo", "invencible", "vehiculo_indestructible")
    p.tru()["espiritu"] = 100
    x, y = p.pos()
    # Una prueba de impactos, no de la probabilidad de acierto: los fallos se comprueban aparte.
    monkeypatch.setattr("juego.combate.random.random", lambda: 0.0)
    for montado in (False, True):
        if montado:
            p._subir(p.crear_vehiculo("sedan", x, y, 0, None), False, callar=True)
            p.sis.ventanillas.alternar(p.j.veh)       # el impacto se prueba con la ventanilla abierta de verdad
        for a in p.app.datos["armas"]:
            if a["tipo"] not in ("cuerpo", "fuego", "explosivo"):
                continue
            q = _enemigo(p, x + 1, y, salud=10000)
            p.dar_arma(a["id"], 20)
            p.j.arma, p.j.t_ataque, p.objetivo = a["id"], 0, q
            if a["tipo"] == "fuego" and not p.j.armas[a["id"]]["cargador"]:
                p.recargar()                           # la ballesta ya gastó su único virote en la pasada a pie
                p.actualizar_combate(0.91)
                assert p.j.armas[a["id"]]["cargador"] > 0
            p.atacar()
            for e in p.explosiones[:]:
                p._estallar(e)
            p.explosiones.clear()
            assert q.muerto and q.salud <= 0, (montado, a["id"], q.salud)
            p.personas.remove(q)
    q = _enemigo(p, x + 1, y, salud=10000)
    p.j.arma, p.j.t_ataque, p.objetivo = "pistola", 0, q
    monkeypatch.setattr("juego.combate.random.random", lambda: 1.0)
    p.atacar()
    assert not q.muerto and q.salud == 10000


def test_espiritu_llega_a_cien_y_el_siguiente_impacto_es_letal(robot, monkeypatch):
    p = _partida(robot)
    _poner(p, "espiritu_vampiro", "espiritu_letal")
    x, y = p.pos()
    q = _enemigo(p, x + 1, y, salud=10000)
    p.dar_arma("pistola", 20)
    p.j.arma, p.objetivo = "pistola", q
    monkeypatch.setattr("juego.combate.random.random", lambda: 0.0)
    for valor in (0, 99):
        p.tru()["espiritu"], q.salud, p.j.t_ataque = valor, 10000, 0
        p.atacar()
        assert 0 < q.salud < 10000 and not q.muerto
    assert p.truco_espiritu() == 100
    p.j.t_ataque = 0
    p.atacar()
    assert q.muerto


def test_espiritu_fuego_mina_extintor_y_dano_cero(robot):
    p = _partida(robot)
    _poner(p, "espiritu_letal", "armas_incendio", "minas", "fuego_propagable")
    p.tru()["espiritu"] = 100
    x, y = p.pos()
    q = _enemigo(p, x + 3, y, salud=10000)
    p.danar_persona(q, 0)
    assert q.salud == 10000 and not q.muerto
    p.dar_arma("extintor", 0)
    p.j.arma, p.objetivo = "extintor", q
    p.atacar()
    assert q.salud == 10000 and not q.muerto
    p.dar_arma("lanzallamas", 20)
    p.j.arma, p.j.t_ataque = "lanzallamas", 0
    p.atacar()
    assert q.muerto
    q2 = _enemigo(p, x + 3, y, salud=10000)
    p._estallar({"x": q2.x, "y": q2.y, "radio": 6, "dano": 1, "arma": "mina_incendiaria"})
    assert q2.muerto
    q3 = _enemigo(p, x + 20, y, salud=10000)
    f = TM.prender(p, q3.x, q3.y, "fuego de prueba")
    assert f["persistente"]
    TM._fuego(p, .15)
    assert not q3.muerto and q3.salud == 10000
    TM._fuego(p, .10)
    assert q3.muerto


def test_espiritu_vehiculo_solo_impacto_propio_hostil_y_helicoptero_real(robot, monkeypatch):
    p = _partida(robot)
    _poner(p, "espiritu_letal")
    p.tru()["espiritu"] = 100
    monkeypatch.setattr("juego.combate.random.random", lambda: 0.0)
    p.dar_arma("pistola", 20)
    p.j.arma = "pistola"
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x + 20, y, 0, "enemigos")
    v.hostil, v.salud = True, 10000
    p.danar_vehiculo(v, 1)
    assert v.salud == 9999 and v.ardiendo < 0
    p.danar_vehiculo(v, 0, arma_jugador=True)
    assert v.salud == 9999
    p.objetivo, p.j.t_ataque = v, 0
    p.atacar()
    assert v.salud == 0 and v.ardiendo >= 0
    civil = p.crear_vehiculo("sedan", x + 30, y, 0, "aparcado")
    antes = civil.salud
    p.danar_vehiculo(civil, 1, arma_jugador=True)
    assert civil.salud == antes - 1 and civil.ardiendo < 0
    p.j.estrellas = 4
    p._heli_llega()
    h = p.heli["veh"]
    h.x, h.y = x + 8, y
    p.objetivo, p.j.t_ataque = h, 0
    assert p.dist_tiro(h, x, y) > p.armas_d["pistola"]["alcance"]
    p.atacar()                                       # el Espíritu no amplía el alcance: el helicóptero está alto
    assert not h.muerto
    _poner(p, "alcance_mapa")
    p.j.t_ataque = 0
    p.atacar()                                       # la pistola que normalmente rebota también es letal a cien
    assert h.muerto and p.heli["estado"] == "cae"


def test_espiritu_no_cambia_proteccion_civil_aliado_o_rendicion(robot):
    p = _partida(robot)
    _poner(p, "espiritu_letal")
    p.tru()["espiritu"] = 100
    x, y = p.pos()
    for tipo in ("civil", "aliado"):
        q = Persona(tipo, x + 2, y, tipo)
        q.salud = 10000
        p.personas.append(q)
        p.danar_persona(q, 1)
        assert not q.muerto and q.salud > 0
    q = _enemigo(p, x + 4, y, salud=10000)
    q.sospechoso, q.salud_entera = True, 10000
    p.danar_persona(q, 1)
    assert q.rendido and not q.muerto and q.salud > 0
