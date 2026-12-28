"""Personas reales: reloj, compras, higiene, roles y guardado sin exenciones del jugador."""
import copy
import math
from types import SimpleNamespace

import pytest
import pygame

from juego import necesidades_npc as N, necesidades, realismo, trucos_robo
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner


def _base(robot):
    p = _partida(robot, vida_realista=True, ritmo_necesidades="realista", horarios="nada", patrullas_calle=False,
                 atropellos_realistas=False, sucesos=False)
    p.personas = []
    p.t_evento = p.t_poblar = p.t_policia = 1e9
    p.j.estrellas = p.j.puntos_busqueda = 0
    return p


def _persona(p, tipo="civil", lugar=None, dinero=100):
    x, y = (lugar.x, lugar.y) if lugar else p.pos()
    q = Persona(tipo, x, y, "Persona de la prueba")
    q.dinero = dinero
    q.tr_bolsillo = {"dinero": dinero, "objetos": []}
    p.personas.append(q)
    return q


def _restaurante(p):
    from juego.menus_juego import carta_de
    return next(l for l in p.mundo.lugares.values()
                if l.tipo in ("comida", "pizzeria") and N._abierto(p, l)
                and any(c.get("hambre", 0) for c in carta_de(p, l) or []))


def test_cuerpo_de_actor_gestionado_conserva_agresion_y_provocacion_sin_inventarlas_en_guardado_antiguo():
    q = Persona("civil", 1, 2, "Responsable")
    q.agresor = q.provocado = True
    cuerpo = N.guardar_persona(q)
    assert cuerpo["agresor"] is True and cuerpo["provocado"] is True
    restaurado = Persona("civil", 1, 2, "Responsable")
    N.cargar_persona(restaurado, cuerpo)
    assert restaurado.agresor is True and restaurado.provocado is True
    viejo = dict(cuerpo)
    viejo.pop("provocado")
    anterior = Persona("civil", 1, 2)
    N.cargar_persona(anterior, viejo)
    assert anterior.agresor is True and not getattr(anterior, "provocado", False)
    # Los peatones antiguos ya tenían provocado en su fila nativa _BASE.
    # Una carga del cuerpo sin el campo nuevo no borra esa prueba existente.
    anterior.provocado = True
    N.cargar_persona(anterior, viejo)
    assert anterior.provocado is True


def test_necesidades_npc_apagadas_red_y_partida_antigua_no_mutan(robot):
    p = _base(robot)
    q = _persona(p)
    q.hambre, q.sed, q.sueno, q.suciedad = 20, 30, 40, 50
    anterior = N.guardar_persona(q)
    p.cfg["vida_realista"] = False
    N.avanzar(p, 900, catchup=True)
    assert N.guardar_persona(q) == anterior and N.factor_paso(p, q) == 1
    p.cfg["vida_realista"] = True
    for modo in ("servidor", "pendiente", "amigos"):
        p.en_servidor = modo == "servidor"
        p.app.enlace = object() if modo == "pendiente" else None
        p.red = SimpleNamespace(conectado=True) if modo == "amigos" else None
        N.avanzar(p, 900, catchup=True)
        assert N.guardar_persona(q) == anterior and N.factor_punteria(p, q) == 1
    p.en_servidor, p.app.enlace, p.red = False, None, None
    viejo = p.a_dict()
    viejo.pop("necesidades_npc", None)
    p.cargar_dict(viejo)
    assert not getattr(p, "_necesidades_npc", None)
    assert all(getattr(q, k) == 0 for k in N.CAMPOS)
    p.app.empezar_partida(viejo)
    assert not getattr(p.app.partida, "_necesidades_npc", None)
    nuevo = Persona("civil", 0, 0)
    assert all(getattr(nuevo, k) == 0 for k in N.CAMPOS)


@pytest.mark.parametrize("tipo", ["civil", "banda", "policia", "aliado"])
def test_necesidades_todos_los_cuerpos_y_no_el_truco_del_jugador(robot, tipo):
    p = _base(robot)
    q = _persona(p, tipo)
    q.tag = "papel_de_mision"       # se cansa sin abandonar la misión
    q.hambre = q.sed = q.sueno = 100
    q.suciedad = 10
    _poner(p, "sin_necesidades")
    salud_j, dinero_j = p.j.salud, p.j.dinero
    p.pasar_horas(2)
    assert p.j.hambre == p.j.sed == p.j.sueno == 0 and p.j.salud == salud_j
    assert q.hambre == q.sed == q.sueno == 100
    assert q.salud == pytest.approx(50 - 120 * .13)
    assert q.suciedad == pytest.approx(10 + 120 * 100 / (realismo.aj("higiene_horas") * 60))
    assert N.factor_paso(p, q) < 1 and N.factor_punteria(p, q) < 1
    assert p.j.dinero == dinero_j and not q.necesidades_npc.get("fase")
    N.avanzar(p, 10000)
    assert q.salud == 10 and not q.muerto
    q.salud = 3
    N.avanzar(p, 60)
    assert q.salud == 3                  # el suelo fisiológico no cura heridas


@pytest.mark.parametrize("velocidad", [0, 25, 100, 500])
def test_necesidades_npc_fotogramas_siguen_reloj_no_tiempo_del_jugador(robot, velocidad):
    p = _base(robot)
    q = _persona(p)
    q.tag = "quieto_prueba"
    q.estado = "quieto"
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = velocidad
    antes = p.reloj
    robot.frames(12, dt=.05)
    minutos = .3 * velocidad / 100
    assert p.reloj - antes == pytest.approx(minutos)
    assert q.hambre == pytest.approx(minutos * necesidades.HAMBRE_POR_MINUTO)
    assert q.sed == pytest.approx(minutos * 100 / (realismo.aj("sed_horas") * 60))
    assert q.sueno == pytest.approx(minutos * necesidades.SUENO_POR_MINUTO)


def test_banda_compra_con_bolsillo_real_y_come_despues_sin_pagar_el_jugador(robot):
    p = _base(robot)
    l = _restaurante(p)
    q = _persona(p, "banda", l, 100)
    q.hambre = 90
    q.hostil = False
    jugador = copy.deepcopy((p.j.dinero, p.j.hambre, p.j.sed, p.j.salud))
    assert N.persona(p, q, .05)
    a = q.necesidades_npc
    assert a["fase"] == "cuidado" and a["oferta"]["accion"] == "comer"
    assert (q.x, q.y) == (l.x, l.y)  # ya estaba en la puerta: no sale a la calzada para regresar
    assert a["pagado"] > 0 and q.tr_bolsillo["dinero"] == q.dinero == 100 - a["pagado"]
    assert q.hambre == 90 and N.dentro(p, q) is l
    coste, hambre, efecto, demora = a["pagado"], q.hambre, a["oferta"]["hambre"], a["restante"]
    N.avanzar(p, demora / 2)
    assert q.hambre > hambre and q.tr_bolsillo["dinero"] == 100 - coste
    N.avanzar(p, demora / 2)
    assert q.hambre == pytest.approx(hambre + demora * necesidades.HAMBRE_POR_MINUTO - efecto)
    assert q.necesidades_compras == 1 and q.tr_bolsillo["dinero"] == 100 - coste
    assert (p.j.dinero, p.j.hambre, p.j.sed, p.j.salud) == jugador
    _poner(p, "robar_objetivo")
    p.j.x, p.j.y = q.x, q.y
    assert p.fijar(any_=True) is q
    antes = p.j.dinero
    assert trucos_robo.objetivo(p)
    assert p.j.dinero == antes + 100 - coste
    assert q.tr_bolsillo["dinero"] == 0


def test_sin_dinero_no_compra_y_fuente_real_no_rellena_cartera(robot):
    p = _base(robot)
    l = next(l for l in p.mundo.lugares.values() if l.get("fuente"))
    q = _persona(p, lugar=l, dinero=0)
    q.sed = 90
    assert N.persona(p, q, .05)
    assert q.necesidades_npc["fase"] == "cuidado" and q.necesidades_npc["oferta"]["accion"] == "fuente"
    assert (q.x, q.y) == (l.x, l.y)
    antes = q.sed
    N.avanzar(p, 1)
    assert 0 < q.sed < antes and q.tr_bolsillo["dinero"] == 0 and q.dinero == 0
    assert getattr(q, "necesidades_compras", 0) == 0


def test_trayecto_real_hasta_restaurante_no_compra_a_distancia(robot):
    p = _base(robot)
    l = _restaurante(p)
    q = _persona(p, "banda", l, 100)
    q.x, q.y = next((l.x + dx, l.y + dy) for dx, dy in ((8, 0), (-8, 0), (0, 8), (0, -8))
                    if p.mundo.transitable(l.x + dx, l.y + dy))
    q.hambre = 90
    origen = (q.x, q.y)
    robot.frames(1, dt=.05)
    assert q.necesidades_npc["fase"] == "camino" and q.tr_bolsillo["dinero"] == 100
    for _ in range(1200):
        robot.frames(1, dt=.05)
        if q.necesidades_npc.get("fase") == "cuidado":
            break
    assert q.necesidades_npc.get("fase") == "cuidado"
    assert math.dist(origen, (q.x, q.y)) > 3 and q.dist(l.x, l.y) <= 2.5
    assert N.dentro(p, q) is l and q.tr_bolsillo["dinero"] < 100


def test_mapa_y_doble_restauracion_conservan_una_identidad_y_bolsillo(robot):
    p = _base(robot)
    l = _restaurante(p)
    q = _persona(p, lugar=l)
    q.hambre, q.sed, q.suciedad = 77, 33, 89
    N.avanzar(p, .1)
    ident = q.necesidades_id
    origen, xy = p.mundo.id, (p.j.x, p.j.y)
    destino = next(m for m in p.mapas.values() if m.id != origen and m.tipo == "ciudad")
    p.cambiar_mapa(destino.id, *destino.punto_libre(30, 30))
    assert q not in p.personas
    p.cambiar_mapa(origen, *xy)
    vuelta = [o for o in p.personas if getattr(o, "necesidades_id", None) == ident]
    assert len(vuelta) == 1
    N.restaurar(p)
    assert sum(getattr(o, "necesidades_id", None) == ident for o in p.personas) == 1
    assert vuelta[0].tr_bolsillo == q.tr_bolsillo
    assert [getattr(vuelta[0], k) for k in N.CAMPOS] == [getattr(q, k) for k in N.CAMPOS]


@pytest.mark.parametrize("tipo,accion,total", [("gimnasio", "ducha", True), ("bar", "lavarse", False)])
def test_higiene_lavarse_no_equivale_a_ducha_completa(robot, tipo, accion, total):
    p = _base(robot)
    l = next(l for l in p.mundo.lugares.values() if l.tipo == tipo and N._abierto(p, l))
    q = _persona(p, lugar=l)
    q.suciedad = 99
    # El caso del lavabo usa una cartera vacía: no puede pagar la ducha preferida.
    if not total:
        q.dinero = q.tr_bolsillo["dinero"] = 0
    assert N.persona(p, q, .05)
    assert q.necesidades_npc["fase"] == "cuidado"
    assert (q.x, q.y) == (l.x, l.y)
    a = copy.deepcopy(q.necesidades_npc)
    assert a["oferta"]["accion"] == accion
    assert q.suciedad == 99
    N.avanzar(p, a["restante"])
    assert q.suciedad == 0 if total else necesidades.AJ("aseo_minimo") <= q.suciedad < 99
    assert q.tr_bolsillo["dinero"] == (100 - necesidades.AJ.entero("ducha_gimnasio_precio") if total else 0)


def test_hotel_descanso_real_consumido_por_salto_temporal_no_instantaneo(robot):
    p = _base(robot)
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "hotel" and N._abierto(p, l))
    q = _persona(p, lugar=l, dinero=1000)
    q.sueno, q.suciedad = 95, 70
    assert N.persona(p, q, .05)
    a = q.necesidades_npc
    assert a["fase"] == "cuidado" and a["oferta"]["accion"] == "dormir" and q.sueno == 95
    assert (q.x, q.y) == (l.x, l.y)
    coste = a["pagado"]
    p.pasar_horas(8)
    assert q.sueno < 1 and q.suciedad < 1 and q.tr_bolsillo["dinero"] == 1000 - coste
    assert q.necesidades_compras == 1


def test_comida_pagada_guardar_cargar_opcion_apagada_y_muerte_no_duplica(robot):
    p = _base(robot)
    l = _restaurante(p)
    q = _persona(p, lugar=l)
    q.hambre = 90
    N.persona(p, q, .05)
    assert q.necesidades_npc["fase"] == "cuidado" and q.necesidades_npc["pagado"] > 0
    assert (q.x, q.y) == (l.x, l.y)
    N.avanzar(p, 2)
    ident, dinero = q.necesidades_id, q.tr_bolsillo["dinero"]
    restante = q.necesidades_npc["restante"]
    guardado = p.a_dict()
    p.cfg["vida_realista"] = False
    p.app.empezar_partida(guardado)
    p = p.app.partida
    q = next(q for q in p.personas if getattr(q, "necesidades_id", None) == ident)
    assert q.tr_bolsillo["dinero"] == dinero and q.necesidades_npc["restante"] == restante
    antes = N.guardar_persona(q)
    N.avanzar(p, 500)
    assert N.guardar_persona(q) == antes
    p.cfg["vida_realista"] = True
    N.avanzar(p, restante)
    assert q.necesidades_compras == 1 and q.tr_bolsillo["dinero"] == dinero
    q.muerto, q.salud = True, 0
    guardado = p.a_dict()
    p.app.empezar_partida(guardado)
    assert not any(getattr(q, "necesidades_id", None) == ident for q in p.app.partida.personas)


def test_tripulantes_reales_una_vez_y_los_no_existentes_no_se_inventan(robot):
    p = _base(robot)
    q = _persona(p, "policia")
    v = p.crear_vehiculo("sedan", *p.pos(), 0, "aparcado")
    v.pasajeros, v.ocupado = [q], True
    otro = p.crear_vehiculo("sedan", p.j.x + 10, p.j.y, 0, "aparcado")
    otro.ocupado = True
    N.avanzar(p, 60, catchup=True)
    assert q.hambre == pytest.approx(60 * necesidades.HAMBRE_POR_MINUTO)
    assert list(N.actores(p)) == [q]
    assert not q.necesidades_npc.get("fase") and not hasattr(otro, "pasajeros")


def test_movimiento_real_usa_modificador_sin_cambiar_estadistica_base(robot):
    p = _base(robot)
    x, y = next((x, y) for x in range(10, 100, 5) for y in range(10, 100, 5)
                if all(p.mundo.transitable(x + d, y) for d in (0, 1, 2, 3, 4)))
    q = _persona(p)
    q.x, q.y, q.hambre, q.sed, q.sueno = x, y, 90, 90, 90
    vel = q.vel
    p._andar_hacia(q, x + 4, y, 2, .5)
    assert q.x - x == pytest.approx(.88 * .88 * .85) and q.vel == vel
    p.cfg["vida_realista"] = False
    q.x, q.y = x, y
    p._andar_hacia(q, x + 4, y, 2, .5)
    assert q.x - x == pytest.approx(1) and q.vel == vel


def test_sueno_cambia_acierto_de_ataque_real_y_apagado_restaura_probabilidad(robot, monkeypatch):
    from juego import combate
    p = _base(robot)
    q = _persona(p, "enemigo")
    q.x, q.y = p.j.x + 1, p.j.y
    q.hostil, q.estado, q.avisado, q.arma = True, "ataca", True, "punos"
    q.sueno, q.t_disparo = 90, 0
    monkeypatch.setattr(combate.random, "random", lambda: .65)
    salud = p.j.salud
    p.actualizar_personas(.05)
    assert p.j.salud == salud                    # .65 supera .7 * .88
    p.cfg["vida_realista"] = False
    q.t_disparo = 0
    p.actualizar_personas(.05)
    assert p.j.salud < salud                    # el mismo golpe sí acierta con .7


def test_carga_cuerpo_malformado_finito_y_lesion_persistente_sin_referencias(robot):
    p = _base(robot)
    q = _persona(p)
    q.lesion_npc = {"id": "contusion", "hasta": 3000.0, "responsable": False}
    N.cargar_persona(q, {"hambre": float("nan"), "sed": float("inf"), "sueno": -3, "suciedad": 999,
                        "necesidades_npc": {"fase": "camino", "ruta": [None]}})
    assert all(math.isfinite(getattr(q, k)) and 0 <= getattr(q, k) <= 100 for k in N.CAMPOS)
    assert q.necesidades_npc == {}
    d = N.guardar_persona(q)
    copia = Persona("civil", q.x, q.y)
    N.cargar_persona(copia, d)
    assert copia.lesion_npc == q.lesion_npc and copia.lesion_npc is not q.lesion_npc


def test_q_describe_cuerpo_y_mugre_sin_avisos_cada_fotograma(robot, monkeypatch):
    p = _base(robot)
    q = _persona(p, "enemigo")
    q.hostil, q.estado = True, "ataca"
    q.hambre, q.sed, q.sueno, q.suciedad = 85, 86, 87, 95
    dichos = []
    monkeypatch.setattr(p, "decir", lambda texto, *a, **kw: dichos.append(texto))
    robot.tecla(pygame.K_q)
    assert p.objetivo is q
    assert "Hambre 85" in dichos[-1] and "sed 86" in dichos[-1] and "sueño 87" in dichos[-1]
    assert "suciedad 95" in dichos[-1] and "mugre" in dichos[-1]
    n = len(dichos)
    N.avanzar(p, .1)
    assert len(dichos) == n
    q.suciedad = 75
    robot.tecla(pygame.K_q)
    assert "Necesita lavarse" in dichos[-1] and "mugre" not in dichos[-1]
    p.cfg["vida_realista"] = False
    robot.tecla(pygame.K_q)
    assert "suciedad" not in dichos[-1]


def test_revalida_precio_real_al_llegar_antes_de_cobrar(robot, monkeypatch):
    p = _base(robot)
    l = _restaurante(p)
    q = _persona(p, lugar=l)
    q.hambre = 90
    N._preparar(p, q)
    assert N._planear(p, q)
    a = q.necesidades_npc
    coste = a["oferta"]["precio"]
    assert coste > 0 and a["lugar"] == l.id
    q.dinero = q.tr_bolsillo["dinero"] = coste
    mercado = p.mercado
    monkeypatch.setattr(p, "mercado", lambda *args: mercado(*args) * 2)
    assert not N._entrar(p, q)
    assert q.tr_bolsillo["dinero"] == coste and q.dinero == coste
    assert q.hambre == 90 and not q.necesidades_lugar


def test_fisiologia_exterior_no_mueve_ni_duplica_actor_ni_cobra(robot):
    p = _base(robot)
    q = _persona(p)
    q.hambre = 80
    x, y, dinero = q.x, q.y, q.tr_bolsillo["dinero"]
    N.avanzar_fisiologia(p, 60, [q, q])
    assert q.hambre == pytest.approx(80 + 60 * necesidades.HAMBRE_POR_MINUTO)
    assert (q.x, q.y) == (x, y) and q.tr_bolsillo["dinero"] == dinero
    assert not q.necesidades_npc.get("fase")


def test_banda_con_id_no_ocupa_guardado_del_guardaespaldas(robot):
    from juego import sistemas
    p = _base(robot)
    p.j.banda = 1
    f = p.banda_fichas()[0]
    assert sistemas.llamar(p)[0] == 1
    miembro = next(q for q in p.personas if getattr(q, "de_banda", False))
    guarda = p.crear_aliado()
    miembro.hambre, miembro.sed, miembro.salud = 91, 81, 23
    guarda.hambre, guarda.sed, guarda.salud = 14, 24, 31
    N.avanzar(p, .1)
    guardado = p.a_dict()
    assert guardado["jugador"]["guardaespaldas"] == 1
    identidad_miembro = miembro.necesidades_id
    identidad_guarda = guarda.necesidades_id
    miembros = guardado["necesidades_npc"]["miembros"]
    assert miembros[str(f["id"])]["cuerpo"]["necesidades_id"] == identidad_miembro
    # Guardar no rebobina su siguiente daño o hambre al fotograma anterior.
    miembro.salud -= 2
    N.avanzar(p, .1)
    assert miembro.salud == 21
    p.app.empezar_partida(guardado)
    p = p.app.partida
    guardas = [q for q in p.personas if q.tipo == "aliado" and not getattr(q, "de_banda", False)]
    assert len(guardas) == 1 and guardas[0].necesidades_id == identidad_guarda
    assert guardas[0].salud == 31 and guardas[0].sed == pytest.approx(24 + .1 * 100 / (realismo.aj("sed_horas") * 60))
    # La carga nativa repone a quien ya nos acompañaba. Llamar no debe duplicarlo.
    nuevo, = sistemas.miembros_presentes(p)
    assert nuevo.bid == f["id"] and nuevo is not guardas[0]
    assert sistemas.llamar(p)[0] == 0
    assert sistemas.miembros_presentes(p) == [nuevo]
    N.enlazar(p, nuevo)
    assert nuevo.necesidades_id == identidad_miembro and nuevo.salud == 23
    assert nuevo.hambre > 91 and nuevo.sed > 81
    # Si le mandamos a casa, la siguiente llamada sí debe recuperar su propia ficha.
    sistemas.despedir(p)
    assert not sistemas.miembros_presentes(p) and guardas[0] in p.personas
    assert sistemas.llamar(p)[0] == 1
    vuelve, = sistemas.miembros_presentes(p)
    N.enlazar(p, vuelve)
    assert vuelve.bid == f["id"] and vuelve.necesidades_id == identidad_miembro
    assert (vuelve.hambre, vuelve.sed, vuelve.salud) == (nuevo.hambre, nuevo.sed, 23)
    assert guardas[0].necesidades_id == identidad_guarda and guardas[0].salud == 31


@pytest.mark.parametrize("entrar", [False, True])
def test_banda_come_con_jugador_fuera_pero_combate_dentro_interrumpe_sin_reembolso(robot, entrar):
    from juego import combate_interiores as CI
    p = _base(robot)
    p.cfg["invulnerable"] = True
    p.j.ciudadania = 0
    l = _restaurante(p)
    q = _persona(p, "banda", l)
    q.hostil, q.avisado, q.hambre = True, False, 90
    lejos = p.mundo.punto_libre(l.x + 80, l.y + 80)
    p.teletransportar(*lejos)
    assert q.dist(*p.pos()) >= 35
    assert N.persona(p, q, .05)
    a = q.necesidades_npc
    assert a["fase"] == "cuidado" and a["pagado"] > 0
    demora, efecto, bolsillo = a["restante"], a["oferta"]["hambre"], q.tr_bolsillo["dinero"]
    p.teletransportar(l.x, l.y)
    assert N.oculto(p, q) and q.dist(*p.pos()) < 1
    robot.frames(4, dt=.05)
    assert a["restante"] == pytest.approx(demora - .1)
    assert not q.avisado and q.hambre > 90 and q.tr_bolsillo["dinero"] == bolsillo
    if entrar:
        assert CI.abrir(p, l)
        escena = p.app.pila[-1]
        assert escena.gente == [q]
        robot.frames(1, dt=.05)
        assert q.avisado and q.hostil and not q.necesidades_npc.get("fase")
        assert q.necesidades_lugar == l.id and q.hambre > 90
        robot.tecla(pygame.K_ESCAPE)
    else:
        p.pasar_horas(a["restante"] / 60)
        assert q.hambre == pytest.approx(90 + demora * necesidades.HAMBRE_POR_MINUTO - efecto)
        assert not q.necesidades_lugar and not q.avisado
    assert q.necesidades_compras == 1 and q.tr_bolsillo["dinero"] == bolsillo
