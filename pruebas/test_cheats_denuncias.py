"""Una denuncia no sustituye los hechos, la identidad ni las causas del combate."""
import copy
import json

import pygame
import pytest

from juego import denuncias_npc as D, justicia_npc as J, equipo_especial as E
from juego.entidades import Persona, Vehiculo
from juego.menus import Menu
from pruebas.test_cheats_justicia_npc import _base, _actor


@pytest.mark.parametrize("investiga_antes", [False, True])
def test_testigo_nativo_y_expediente_comparten_el_hecho_real_sin_duplicarlo(robot, monkeypatch, investiga_antes):
    import random
    p = _base(robot)
    p.cfg["testigos"] = "corren"
    monkeypatch.setattr(random, "random", lambda: .99)
    q = _actor(p, dx=8)
    q.arma = None
    p.danar_persona(q, 1)
    h = next(h for h in D._estado(p)["hechos"] if h["autor"] == "jugador")
    t = p.tm_testigo()
    assert t and t["p"] is q and t["hechos"] == [h["id"]]
    assert not h["aplicado"] and p.j.puntos_busqueda == 0 and q.salud == 99
    c = D.denunciar(p, h["id"], denunciante=q)
    agente = _agente(p, q.x+1, q.y)
    # El testimonio que recibe el investigador es el de ese mismo testigo.
    c["declaraciones"].append(E.fuente_id(q))
    if investiga_antes:
        assert D._resolver_caso(p, c, agente)
        puntos = p.j.puntos_busqueda
        assert puntos > 0 and h["aplicado"]
    p._tm_denunciar("frases_denuncia")
    if not investiga_antes:
        puntos = p.j.puntos_busqueda
        assert puntos > 0 and h["aplicado"]
        assert D._resolver_caso(p, c, agente)
    assert c["estado"] == "confirmada" and p.tm_testigo() is None
    p.delito(999, denuncia=True, hecho_denunciado=h["id"], testigo_denuncia=q)
    assert p.j.puntos_busqueda == puntos and len(D._estado(p)["hechos"]) == 1


@pytest.mark.parametrize("estado", ["dormido", "inconsciente", "gas", "equipo", "transportado", "custodia"])
def test_testigo_nativo_necesita_consciencia_y_cuerpo_fuera_del_vehiculo(robot, estado):
    p = _base(robot)
    p.cfg["testigos"] = "corren"
    q = _actor(p, dx=8)
    if estado in ("dormido", "inconsciente"):
        setattr(q, estado, True)
    elif estado == "gas":
        q.t_gas = 10
    elif estado == "equipo":
        E.estado(q)["aturdido"] = 10
    elif estado == "custodia":
        J._estado(q, crear=True)["custodia"] = {"fase": "escolta"}
        assert J.sometido(p, q)
    else:
        v = p.crear_vehiculo("sedan", q.x, q.y, 0, "aparcado")
        v.pasajeros = [q]
    p.delito(2, "agresión presenciada")
    assert p.tm_testigo() is None and p.j.puntos_busqueda == 0


def test_testigo_que_se_duerme_no_denuncia_hasta_despertarse(robot, monkeypatch):
    import random
    p = _base(robot)
    p.cfg["testigos"] = "corren"
    q = _actor(p, dx=8)
    monkeypatch.setattr(random, "random", lambda: .99)
    p.delito(2, "robo")
    t = p.tm_testigo()
    assert t and t["p"] is q
    q.inconsciente = True
    p.t = t["hasta"] + 1
    p.tm_actualizar(.1)
    assert p.tm_testigo() is t and p.j.puntos_busqueda == 0
    q.inconsciente = False
    p.tm_actualizar(.1)
    assert p.tm_testigo() is None and p.j.puntos_busqueda > 0


def test_corredor_dormido_no_recibe_otra_infraccion_que_solo_ve_un_tercero(robot, monkeypatch):
    import random
    p = _base(robot)
    p.cfg["testigos"] = "corren"
    q = _actor(p, dx=8)
    monkeypatch.setattr(random, "random", lambda: .99)
    p.delito(2, "primer hecho")
    t = p.tm_testigo()
    assert t and t["p"] is q
    q.inconsciente = True
    tercero = _actor(p, dx=12)
    p.delito(3, "segundo hecho")
    assert t["puntos"] == t["anonimos"] == 2
    assert p.j.puntos_busqueda > 0 and tercero is not t["p"]


def _agente(p, x, y):
    q = Persona("policia", x, y, "Agente que investiga")
    q.arma, q.activo, q.hostil = "pistola", False, False
    p.personas.append(q)
    return q


def test_hecho_real_denuncia_testimonio_y_busqueda_no_se_cuentan_dos_veces(robot):
    p = _base(robot)
    autor, victima = _actor(p, "enemigo", dx=3), _actor(p, dx=6)
    p.herir_por_otro(victima, 1, autor)
    h = D._estado(p)["hechos"][0]
    assert h["autor"] == E.fuente_id(autor) and "jugador" in h["testigos"]
    antes = copy.deepcopy(E.estado(autor)["justicia_npc"])
    c = D.denunciar(p, h["id"])
    assert c["estado"] == "investigando" and D.sospecha(p, autor) == 1
    assert D.denunciar(p, h["id"]) is c and len(D._estado(p)["casos"]) == 1
    agente = _agente(p, victima.x+1, victima.y)
    assert D.agente(p, agente, 3.)
    assert c["estado"] == "confirmada" and D.sospecha(p, autor) == 0
    assert E.estado(autor)["justicia_npc"]["puntos"] == antes["puntos"]
    assert p.j.puntos_busqueda == 0 and not D._resolver_caso(p, c, agente)


def test_no_se_puede_denunciar_un_hecho_no_presenciado_ni_un_id_inventado(robot):
    p = _base(robot)
    autor, victima = _actor(p, "enemigo"), _actor(p, dx=6)
    p.j.x += 200
    p.herir_por_otro(victima, 1, autor)
    h = D._estado(p)["hechos"][0]
    assert "jugador" not in h["testigos"]
    assert D.denunciar(p, h["id"]) is None and D.denunciar(p, "id-inventado") is None
    assert not D._estado(p)["casos"]


def test_coartada_real_exculpa_y_castiga_mentira_del_jugador_sin_crear_agresion(robot):
    p = _base(robot)
    acusado = _actor(p, dx=4)
    agente = _agente(p, acusado.x+1, acusado.y)
    antes = copy.deepcopy(getattr(acusado, "equipo_especial", {})), acusado.salud, getattr(acusado, "agresor", False)
    c = D.inventar(p, acusado)
    assert c["inventada"] and c["estado"] == "investigando" and J.nivel(p, acusado) == 0
    assert p.j.puntos_busqueda == 0 and not D._estado(p)["hechos"]
    assert D.agente(p, agente, 3.)
    assert c["estado"] == "falsa_demostrada" and p.j.puntos_busqueda > 0
    assert J.nivel(p, acusado) == 0 and acusado.salud == antes[1]
    assert getattr(acusado, "agresor", False) == antes[2]
    assert not J._estado(acusado).get("agresores")
    puntos = p.j.puntos_busqueda
    D._resolver_caso(p, c, agente)
    D.paso(p, .1)
    assert p.j.puntos_busqueda == puntos


def test_mentira_sin_coartada_sigue_sin_probar_y_no_condena_a_nadie(robot):
    p = _base(robot)
    acusador = _actor(p, dx=4)
    c = D.inventar(p, p.j, acusador)
    assert not c["coartadas"] and not D._estado(p)["hechos"]
    agente = _agente(p, acusador.x+1, acusador.y)
    assert not D._resolver_caso(p, c, agente)
    assert c["estado"] == "investigando" and p.j.puntos_busqueda == J.nivel(p, acusador) == 0
    p.pasar_horas(3.1)
    D.paso(p, .1)
    assert c["estado"] == "sin_pruebas" and p.j.puntos_busqueda == J.nivel(p, acusador) == 0


def test_falso_acusador_npc_recibe_infraccion_no_permiso_de_venganza_fisica(robot):
    p = _base(robot)
    acusador = _actor(p, dx=4)
    agente = _agente(p, acusador.x+1, acusador.y)
    c = D.inventar(p, p.j, acusador)
    salud = p.j.salud
    assert D.agente(p, agente, 3.)
    assert c["estado"] == "falsa_demostrada"
    assert J.nivel(p, acusador) == 1 and E.estado(acusador)["justicia_npc"]["puntos"] == 2
    assert p.j.puntos_busqueda == 0 and p.j.salud == salud
    assert not J._estado(acusador).get("agresores") and not getattr(acusador, "agresor", False)
    assert not getattr(acusador, "tr_atacante", False)


def test_rencor_real_cooldown_y_tiempo_cero_no_crean_denuncias_aleatorias(robot):
    p = _base(robot)
    q = _actor(p, dx=4)
    D.paso(p, 30.)
    assert not D._estado(p)
    q.provocado, q.hostil = True, True
    D.paso(p, 0)
    assert not D._estado(p)
    D.paso(p, 30.)
    d = D._estado(p)
    assert len(d["casos"]) == 1 and d["casos"][0]["acusado"] == "jugador"
    token = E.fuente_id(q)
    assert d["rencores"][token] > D._ahora(p)
    for _ in range(5):
        D.paso(p, 30.)
    assert len(d["casos"]) == 1 and p.j.puntos_busqueda == J.nivel(p, q) == 0


def test_menu_real_confirma_cancela_y_no_sustituye_persona_desaparecida(robot):
    p = _base(robot)
    q = _actor(p, dx=4)
    p.objetivo = q
    m = Menu(p.app, "Denuncias de prueba", D.opciones(p))
    p.app.abrir(m)
    m.i = 1
    robot.tecla(pygame.K_RETURN)
    confirmacion = p.app.pila[-1]
    confirmacion.i = 1
    robot.tecla(pygame.K_RETURN)
    assert not D._estado(p).get("casos")
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is not m
    p.personas.remove(q)
    sustituto = _actor(p, dx=4)
    p.objetivo = sustituto
    robot.tecla(pygame.K_RETURN)
    assert not D._estado(p).get("casos") and J.nivel(p, sustituto) == 0


def test_guardado_y_recarga_repetida_conservan_hecho_y_caso_sin_duplicados(robot):
    p = _base(robot)
    autor, victima = _actor(p, "enemigo"), _actor(p, dx=6)
    p.herir_por_otro(victima, 1, autor)
    h = D._estado(p)["hechos"][0]
    c = D.denunciar(p, h["id"])
    esperado = copy.deepcopy(D._estado(p))
    guardado = json.loads(json.dumps(p.a_dict()))
    for _ in range(2):
        p.app.empezar_partida(guardado)
        q = p.app.partida
        assert D._estado(q) == esperado
        assert len(D._estado(q)["hechos"]) == len(D._estado(q)["casos"]) == 1
        assert D.caso(q, c["id"])["hecho"] == h["id"]


@pytest.mark.parametrize("conexion", ["servidor", "pendiente", "anfitrion"])
def test_red_no_registra_ni_investiga_ni_sanciona_denuncias(robot, monkeypatch, conexion):
    p = _base(robot)
    q = _actor(p)
    agente = _agente(p, q.x+1, q.y)
    if conexion == "servidor": p.en_servidor = True
    elif conexion == "pendiente": p.app.enlace = object()
    else: monkeypatch.setattr(p, "es_anfitrion", lambda: True)
    honra = copy.deepcopy(p.j.honra)
    assert D.inventar(p, q) is None and D.opciones(p) == []
    assert not D.agente(p, agente, 3.)
    D.observar(p, q, p.j, 1, "agresion")
    D.paso(p, 60.)
    assert p.j.honra == honra and p.j.puntos_busqueda == 0
    p.en_servidor, p.app.enlace = False, None


def test_testigo_vivo_confirma_hecho_con_victima_muerta_sin_resucitarla(robot):
    p = _base(robot)
    autor, victima = _actor(p, "enemigo"), _actor(p, dx=6)
    testigo = _actor(p, dx=8)
    victima.salud = 1
    p.herir_por_otro(victima, 10, autor)
    assert victima.muerto
    h = D._estado(p)["hechos"][0]
    c = D.denunciar(p, h["id"])
    agente = _agente(p, testigo.x+1, testigo.y)
    antes = E.estado(autor)["justicia_npc"]["puntos"]
    assert D.agente(p, agente, 3.)
    assert c["estado"] == "confirmada" and victima.muerto
    assert E.estado(autor)["justicia_npc"]["puntos"] == antes
    assert sum(q is victima for q in p.personas) == 1


def test_fuente_oculta_no_inventa_testigo_por_dano_real(robot):
    p = _base(robot)
    q, victima = _actor(p, "enemigo"), _actor(p, dx=6)
    p._riesgo_sin_testigo = True
    try:
        p.herir_por_otro(victima, 1, q)
    finally:
        p._riesgo_sin_testigo = False
    h = D._estado(p)["hechos"][0]
    assert h["testigos"] == [] and D.denunciar(p, h["id"]) is None
    assert J.nivel(p, q) == 0


def test_dano_jugador_incidente_repetido_y_hechos_separados_cobran_una_vez(robot):
    p = _base(robot)
    victima = _actor(p, dx=4)
    p.j.ciudadania = 0
    with J.con_evento(p, "fuego_real_unico"):
        p.danar_persona(victima, 1)
        puntos = p.j.puntos_busqueda
        p.danar_persona(victima, 1)
    assert victima.salud == 98 and puntos > 0 and p.j.puntos_busqueda == puntos
    assert len(D._estado(p)["hechos"]) == 1 and D._estado(p)["hechos"][0]["aplicado"]
    with J.con_evento(p, "otro_incidente_real"):
        p.danar_persona(victima, 1)
    assert p.j.puntos_busqueda > puntos and len(D._estado(p)["hechos"]) == 2
    puntos = p.j.puntos_busqueda
    p.danar_persona(victima, 1)
    p.danar_persona(victima, 1)
    assert victima.salud == 95 and p.j.puntos_busqueda > puntos
    assert len(D._estado(p)["hechos"]) == 4  # golpes distintos, aun dentro del mismo fotograma


def test_denuncia_posterior_de_hecho_real_jugador_cobra_tarifa_delictiva_una_vez(robot, monkeypatch):
    p = _base(robot)
    p.cfg["mod_policia"] = True
    p.j.ciudadania = 0
    testigo = _actor(p, "aliado", dx=3)
    victima = _actor(p, dx=50)
    p.danar_persona(victima, 1)
    h = D._estado(p)["hechos"][0]
    assert victima.salud == 99 and p.j.puntos_busqueda == 0
    assert E.fuente_id(testigo) in h["testigos"] and not h["aplicado"] and h["puntos"] == 2
    c = D.denunciar(p, h["id"], testigo)
    agente = _agente(p, testigo.x+1, testigo.y)
    ajustes = []
    original = p.hon_delito
    def ajustar(puntos, policia, forzado=False):
        resultado = original(puntos, policia, forzado)
        ajustes.append((puntos, policia, forzado, resultado))
        return resultado
    monkeypatch.setattr(p, "hon_delito", ajustar)
    assert D.agente(p, agente, 3.)
    assert c["estado"] == "confirmada" and h["aplicado"]
    assert len(ajustes) == 1 and ajustes[0][:3] == (3, True, True)
    assert p.j.puntos_busqueda == pytest.approx(ajustes[0][3]) and p.j.puntos_busqueda > 3  # reputación nativa
    antes = p.j.puntos_busqueda
    p.delito(999, "no sustituye al hecho", hecho_denunciado=h["id"])
    assert p.j.puntos_busqueda == antes and len(ajustes) == 1


def test_investigacion_real_esposa_y_otro_agente_revisa_al_autor_exacto(robot, monkeypatch):
    from juego import justicia_npc_custodia as C, justicia_npc_disciplina as S
    p = _base(robot)
    acusado, testigo = _actor(p, dx=6), _actor(p, dx=20)
    arma = acusado.arma
    c = D.inventar(p, acusado)
    agente = _agente(p, acusado.x+1, acusado.y)
    agente.ficha = dict(caracter="chulo")
    monkeypatch.setattr(C.random, "random", lambda: 0.)
    for _ in range(4):
        assert D.agente(p, agente, .25)
    assert not c.get("detencion")
    assert D.agente(p, agente, .25)  # 1,25 segundos: ya se completa el esposado
    assert c["estado"] == "investigando" and J.sometido(p, acusado)
    assert acusado.arma is None and J.nivel(p, acusado) == 0
    detencion = copy.deepcopy(c["detencion"])
    assert detencion["agente"] == E.fuente_id(agente)
    assert not D.agente(p, agente, 3.)  # no resuelve su propia actuación
    revisor = _agente(p, testigo.x+1, testigo.y)
    assert not D.registrar_detencion(p, c["id"], revisor, acusado)
    assert c["detencion"] == detencion
    assert D.agente(p, revisor, 3.)
    assert c["estado"] == "falsa_demostrada" and not J.sometido(p, acusado)
    assert acusado.arma == arma and J.nivel(p, acusado) == 0
    sancion = copy.deepcopy(S._estado(p))
    assert sancion[E.fuente_id(agente)]["faltas"] == 1
    assert E.fuente_id(revisor) not in sancion and p.j.puntos_busqueda > 0
    C.revisar_detencion(p, c["id"], injusta=True)
    assert S._estado(p) == sancion and c["detencion"] == detencion


@pytest.mark.parametrize("cambio", ["dormido", "inconsciente", "gas", "destituido", "buscado", "a_bordo"])
def test_declaracion_capturada_revalida_autoridad_real_del_agente(robot, cambio):
    p = _base(robot)
    acusado = _actor(p, dx=8)
    c = D.inventar(p, acusado)
    agente = _agente(p, p.j.x+1, p.j.y)
    assert D.agente(p, agente, .1)
    pantalla = p.app.pila[-1]
    assert isinstance(pantalla, Menu) and pantalla is not p
    if cambio == "dormido": agente.dormido = True
    elif cambio == "inconsciente": agente.inconsciente = True
    elif cambio == "gas": agente.t_gas = 5
    elif cambio == "destituido": agente.tipo = "civil"
    elif cambio == "a_bordo":
        v = Vehiculo(p.modelos["sedan"], agente.x, agente.y, ia="aparcado")
        v.pasajeros = [agente]
        p.vehiculos.append(v)
    else: assert J.infraccion(p, agente, 1, "hecho_probado", "otra_infraccion")
    robot.tecla(pygame.K_RETURN)
    assert c["estado"] == "investigando" and not c["declaraciones"]
    assert not D.agente(p, agente, 4.) and p.j.puntos_busqueda == 0
    sustituto = _agente(p, p.j.x+2, p.j.y)
    assert D.agente(p, sustituto, .1)  # un agente incapacitado no reserva el caso
    assert c["agente"] == E.fuente_id(sustituto)


def test_dos_dias_de_revision_empiezan_en_detencion_real_no_en_denuncia(robot):
    from juego import justicia_entrega as Entrega
    from pruebas.test_182_trucos import _cerrar
    p = _base(robot)
    acusador = _actor(p, dx=2)
    c = D.inventar(p, p.j, acusador)
    denuncia = c["hora"]
    p.pasar_horas(2)
    oficial = _agente(p, p.j.x+1, p.j.y)
    assert Entrega.retener_por_denuncia(p, oficial, c["id"])
    detencion = c["detencion"]["hora"]
    assert detencion-denuncia == pytest.approx(120)
    assert c["detencion"]["horas_cumplidas"] == 8
    _cerrar(robot)
    restante = 2880-(D._ahora(p)-detencion)
    p.pasar_horas((restante-1)/60)
    D.paso(p, .01)
    assert c["estado"] == "investigando" and D._ahora(p)-denuncia > 2880
    p.pasar_horas(2/60)
    D.paso(p, .01)
    assert c["estado"] == "sin_pruebas" and p.j.puntos_busqueda == J.nivel(p, acusador) == 0


def test_espray_conserva_denuncia_previa_y_la_pausa_hasta_recuperarse(robot, monkeypatch):
    import random
    p = _base(robot)
    p.cfg["testigos"], p.cfg["vigilancia_fondo"] = "corren", "no"
    p.cfg["sin_policia"], p.cfg["mod_policia"] = False, False
    p.mision = p.trabajo = None
    p.j.ciudadania = p.j.reputacion = 0
    q = _actor(p, dx=3)
    q.arma, q.estado, q.ebrio = None, "quieto", False
    q.hostil = q.agresor = q.provocado = False
    monkeypatch.setattr(random, "random", lambda: .99)
    p.dar_arma("gas_pimienta")
    a = dict(p.armas_d["gas_pimienta"], precision=1.0)
    cargas = p.j.armas["gas_pimienta"]["cargador"]
    assert not p.gas_legitimo(q) and p.tm_ve(q, *p.pos(), 35)
    assert p.rociar_a(q, a)
    t = p.tm_testigo()
    assert t is not None and t["p"] is q and t["puntos"] > 0
    assert q.t_gas > 0 and q.provocado and q.salud == 100
    assert p.j.puntos_busqueda == 0
    plazo, posicion = t["hasta"], (q.x, q.y)
    transcurrido = q.t_gas + .1
    p.t += transcurrido
    p.tm_actualizar(transcurrido)
    assert p.tm_testigo() is t and t["hasta"] == pytest.approx(plazo + transcurrido)
    assert (q.x, q.y) == posicion and p.j.puntos_busqueda == 0
    p.actualizar_defensa(transcurrido)  # recuperación real del espray, no se borra el estado a mano
    assert q.t_gas == 0 and p.tm_disponible(q) and p.tm_testigo() is t
    p.t = t["hasta"] + .1
    p.tm_actualizar(.1)
    assert p.tm_testigo() is None and p.j.puntos_busqueda > 0
    puntos = p.j.puntos_busqueda
    p.tm_actualizar(1)
    assert p.j.puntos_busqueda == puntos and q.salud == 100
    assert p.j.armas["gas_pimienta"]["cargador"] == cargas - 1


def test_otro_espray_no_crea_testigo_si_la_unica_victima_ya_estaba_gaseada(robot, monkeypatch):
    import random
    p = _base(robot)
    p.cfg["testigos"], p.cfg["vigilancia_fondo"] = "corren", "no"
    p.cfg["sin_policia"], p.cfg["mod_policia"] = False, False
    p.mision = p.trabajo = None
    p.j.ciudadania = p.j.reputacion = 0
    q = _actor(p, dx=3)
    q.arma, q.estado, q.ebrio, q.t_gas = None, "quieto", False, 5.0
    q.hostil = q.agresor = q.provocado = False
    monkeypatch.setattr(random, "random", lambda: .99)
    p.dar_arma("gas_pimienta")
    a = dict(p.armas_d["gas_pimienta"], precision=1.0)
    cargas = p.j.armas["gas_pimienta"]["cargador"]
    assert p.personas == [q] and not p.tm_ve(q, *p.pos(), 35)
    assert p.rociar_a(q, a)
    assert q.t_gas >= 5 and q.provocado and q.salud == 100
    assert p.tm_testigo() is None and p.j.puntos_busqueda == 0
    p.actualizar_defensa(q.t_gas + .1)
    assert q.t_gas == 0 and p.tm_disponible(q)
    p.t += 100
    p.tm_actualizar(100)
    assert p.tm_testigo() is None and p.j.puntos_busqueda == 0
    assert p.j.armas["gas_pimienta"]["cargador"] == cargas - 1
