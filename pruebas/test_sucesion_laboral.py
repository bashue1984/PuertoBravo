"""Sucesión de una sucursal y su jefe real, sin herencias por homónimos."""
import copy
import json

import pygame
import pytest

from juego import locales, menus_honrado, necesidades_npc, sucesion_laboral as S
from juego.entidades import Persona
from juego.menus import Menu, Opcion
from pruebas.test_182_trucos import _partida


def _empleado(robot, empleo="hosteleria", lugar="bar_puerto"):
    p = _partida(robot, trucos=False, vida_realista=False, sin_policia=True)
    # Los tests de sucesión parten de un contrato firmado; el caso de interfaz
    # de abajo conserva además la firma nativa de la carrera inicial.
    c = p.hon_empleo(empleo)
    assert c is not None
    p.j.contrato = {"empleo": empleo, "puesto": 0, "jefe": "Responsable de la sucursal", "caracter": "justo",
                    "desde": p.dia, "fin": p.dia + 7, "turnos": 0, "calidad": [], "avisos": 0,
                    "meritos": 0, "periodos": 0}
    l = p.lugares[lugar]
    if l.mapa != p.mundo.id:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    assert S.asignar(p, l, p.j.contrato)
    q = next(q for q, e in p._sucesion_actores.items() if e["lugar"] == l.id)
    return p, l, q


def _elegir(robot, texto):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu)
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith(texto))
    robot.tecla(pygame.K_RETURN)


def _dano(p, l, q, n, jugador=False, autor=None):
    from juego import combate_interiores as CI
    assert necesidades_npc.dentro(p, q) is l
    assert CI.abrir(p, l)
    escena = p.app.pila[-1]
    with escena.contexto():
        assert q in p.personas
        if jugador:
            p.danar_persona(q, n)
        else:
            p.herir_por_otro(q, n, autor)
    p.app.cerrar(escena)


def test_las_diez_carreras_tienen_centros_reales_y_un_mod_puede_indicarlos(robot):
    p = _partida(robot, trucos=False)
    esperados = {"hosteleria", "comercio", "industria", "transporte", "emergencias",
                 "mineria", "campo", "naviera", "museos", "talleres"}
    assert esperados <= {c["id"] for c in p.hon_empleos()}
    for ident in esperados:
        centros = S.candidatos(p, p.hon_empleo(ident))
        assert centros and all(p.lugares[l.id] is l for l in centros), ident
    mod = {"id": "laboratorio_mod", "lugares_sucesion": ["hospital", "no_existe"], "puestos": [{"sueldo": 700}]}
    assert S.candidatos(p, mod) == [p.lugares["hospital"]]
    assert S.estados(p) == {} and S.CLAVE not in p.j.honra


def test_elegir_centro_por_menu_no_compra_y_crea_un_solo_jefe(robot):
    p = _partida(robot, trucos=False, sin_policia=True)
    assert p.hon_firmar(p.hon_empleo("hosteleria"))
    saldo, propiedades, negocios = p.j.dinero, list(p.j.propiedades), copy.deepcopy(p.j.locales)
    menus_honrado.menu_contrato(p)
    _elegir(robot, "Elegir el centro donde trabaja tu jefe")
    _elegir(robot, p.lugares["bar_puerto"].nombre)
    e = S.estados(p)["bar_puerto"]
    assert p.j.contrato["sucesion_jefe"] == e["id"] and p.j.contrato["puesto"] == 0
    S.entrando_mapa(p)
    S.entrando_mapa(p)
    qs = [q for q in p.personas if getattr(q, "_sucesion_jefe", None) == e["id"]]
    assert len(qs) == 1 and qs[0].nombre == p.j.contrato["jefe"]
    assert (p.j.dinero, p.j.propiedades, p.j.locales) == (saldo, propiedades, negocios)


def test_muerte_por_otro_ofrece_herencia_sin_rango_y_cobra_solo_sistema_nativo(robot):
    p, l, q = _empleado(robot)
    _dano(p, l, q, q.salud + 10)
    e = S.estados(p)[l.id]
    assert q.muerto and e["causa_jugador"] is False and e["beneficiario"]
    assert S.opciones_lugar(p, l)[0].texto.startswith("Heredar")
    antes = copy.deepcopy(p.j.locales)
    m = Menu(p.app, "Centro", S.opciones_lugar(p, l))
    p.app.abrir(m)
    _elegir(robot, "Heredar")
    _elegir(robot, "No, decidir")
    assert p.j.locales == antes and not e["resuelto"]
    _elegir(robot, "Heredar")
    _elegir(robot, "Sí, dirigir")
    assert e["resuelto"] == "herencia" and p.j.contrato == {} and l.id not in p.j.propiedades
    assert p.j.locales[l.id]["modo"] == "propio"
    assert not any("tributo" in o.texto for o in p.app.pila[-1].opciones)
    assert not S.adquirir(p, l) and not S.adquirir(p, l, True)
    p.j.cobro_negocios = "banco"
    ingreso = locales.ingreso(p, l)
    banco = p.j.banco
    locales.dia(p)
    assert ingreso > 0 and p.j.banco == banco + ingreso
    assert p.j.stats["centros_heredados"] == 1


def test_matar_jefe_nunca_hereda_robar_aplica_consecuencias_una_vez(robot):
    p, l, q = _empleado(robot)
    _dano(p, l, q, q.salud + 10, jugador=True)
    e = S.estados(p)[l.id]
    assert q.muerto and e["causa_jugador"] is True
    assert not S.adquirir(p, l, False)
    assert S.opciones_lugar(p, l)[0].texto.startswith("Robar")
    prestigio = p.j.ciudadania
    assert S.adquirir(p, l, True)
    assert p.j.ciudadania < prestigio and p.j.locales[l.id]["como"] == "sucesion_robo"
    estado = copy.deepcopy((p.j.locales, p.j.honra, p.j.stats, p.j.ciudadania))
    assert not S.adquirir(p, l, True)
    assert (p.j.locales, p.j.honra, p.j.stats, p.j.ciudadania) == estado
    locales.cambiar_modo(p, l, "tributo")
    assert p.j.locales[l.id]["modo"] == "propio"


@pytest.mark.parametrize("empleo,lugar", [("emergencias", "hospital"), ("mineria", "mf_mina"),
                                           ("campo", "vs_cooperativa"), ("naviera", "ferry")])
def test_centro_generico_conserva_servicios_y_tiene_gestion_e_ingresos(robot, empleo, lugar):
    p, l, q = _empleado(robot, empleo, lugar)
    datos, tipo = copy.deepcopy(l.d), l.tipo
    _dano(p, l, q, q.salud + 1)
    assert S.adquirir(p, l)
    assert l.d == datos and l.tipo == tipo and locales.ingreso(p, l) > 0
    m = locales.menu_local(p, l)
    textos = [o.texto for o in m.opciones]
    assert any(t.startswith("Encargado") for t in textos)
    assert any(t.startswith("Precios") for t in textos) and any(t.startswith("Horario") for t in textos)
    base = locales.ingreso(p, l)
    p.j.dinero = 100000
    locales.empleado(p, l, 1)
    assert p.j.locales[l.id]["emp"] == 1 and locales.ingreso(p, l) != base


def test_guardado_json_preserva_jefe_cuerpo_bolsillo_y_no_duplica_con_necesidades(robot):
    p, l, q = _empleado(robot)
    q.salud, q.hambre, q.suciedad, q.tr_bolsillo, q.tr_robo_tomado = 43, 31, 86, {"dinero": 0}, True
    ident = q._sucesion_jefe
    assert necesidades_npc._libre(p, q)
    d = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(d)
    nuevo = robot.p
    S.entrando_mapa(nuevo)
    qs = [x for x in nuevo.personas if getattr(x, "_sucesion_jefe", None) == ident]
    assert len(qs) == 1
    r = qs[0]
    assert (r.salud, r.hambre, r.suciedad, r.tr_bolsillo, r.tr_robo_tomado) == (43, 31, 86, {"dinero": 0}, True)
    assert r is not q
    _dano(nuevo, nuevo.lugares[l.id], r, 1000)
    muerte = json.loads(json.dumps(nuevo.a_dict()))
    robot.app.empezar_partida(muerte)
    assert not any(getattr(x, "_sucesion_jefe", None) == ident for x in robot.p.personas)
    assert S.adquirir(robot.p, robot.p.lugares[l.id])


def test_homonimo_copiado_actor_vivo_y_contrato_distinto_no_fabrican_herencia(robot):
    p, l, q = _empleado(robot)
    falso = Persona("civil", q.x, q.y, q.nombre)
    falso._sucesion_jefe = q._sucesion_jefe
    falso.muerto = True
    p.personas.append(falso)
    assert not S.baja(p, falso, False) and not S.baja(p, q, False)
    ct = p.j.contrato
    p.j.contrato = {}
    _dano(p, l, q, 1000)
    p.j.contrato = ct
    assert not S.adquirir(p, l) and not S.estados(p)[l.id]["beneficiario"]


@pytest.mark.parametrize("conexion", ["servidor", "pendiente", "amigos"])
def test_sucesion_no_modifica_partidas_conectadas_ni_callbacks_guardados(robot, monkeypatch, conexion):
    p, l, q = _empleado(robot)
    _dano(p, l, q, 1000)
    antes = copy.deepcopy((p.j.honra, p.j.contrato, p.j.locales))
    if conexion == "servidor":
        p.en_servidor = True
    elif conexion == "pendiente":
        monkeypatch.setattr(p.app, "enlace", object())
    else:
        monkeypatch.setattr(p, "online_activo", lambda: True)
    assert not S.adquirir(p, l) and not S.candidatos(p) and not S.opciones_lugar(p, l)
    S.guardar(p)
    assert (p.j.honra, p.j.contrato, p.j.locales) == antes


def test_reutilizar_carga_y_abandonar_no_resucita_jefes_ni_reclama_dos_veces(robot):
    p, l, q = _empleado(robot)
    _dano(p, l, q, 1000)
    assert S.adquirir(p, l)
    S.renunciar(p, l)
    assert l.id not in p.j.locales and not S.adquirir(p, l)
    d = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(d)
    assert not robot.p._sucesion_actores and not S.adquirir(robot.p, robot.p.lugares[l.id])
    antiguo = copy.deepcopy(d)
    antiguo["jugador"]["honra"].pop(S.CLAVE, None)
    robot.app.empezar_partida(antiguo)
    assert S.estados(robot.p) == {} and not robot.p._sucesion_actores


def test_turno_bueno_final_mejora_empleados_reales_y_contabilidad_sin_pagar_al_jugador(robot):
    p, l, q = _empleado(robot)
    e, ct = S.estados(p)[l.id], p.j.contrato
    trabajadores = [x for x, f in p._sucesion_empleados.items() if f in e["empleados"]]
    assert len(trabajadores) == 2 and all(x in p.personas and S.jefe_propio(p, x) for x in trabajadores)
    dinero, saldo = (p.j.dinero, p.j.banco), e["saldo"]
    p.hon_turno("jornada:camarero")
    ct["calidad"][-1] = 100.       # la nota final de una jornada jugada, tras hon_turno
    S.cerrar_turnos(p, ct)
    assert e["reputacion"] > 55 and all(f["calidad"] > 55 for f in e["empleados"])
    assert e["turnos_buenos"] == 1
    S.turno(p, p.hon_empleo(), ct)   # callback repetido no vuelve a contar el turno
    S.cerrar_turnos(p, ct)
    assert e["turnos_buenos"] == 1
    p.dia += 1
    S.dia(p)
    assert e["ventas"] > e["costes"] > 0 and e["saldo"] > saldo
    assert (p.j.dinero, p.j.banco) == dinero
    contabilidad = copy.deepcopy((e["saldo"], e["ventas"], e["costes"]))
    S.dia(p)
    p.dia -= 1
    S.dia(p)
    assert (e["saldo"], e["ventas"], e["costes"]) == contabilidad


def test_perdidas_reales_ofertan_precio_guardado_por_movil_y_local_sin_cobro_doble(robot):
    p, l, q = _empleado(robot)
    e = S.estados(p)[l.id]
    assert not e.get("oferta") and not S._puede_comprar(p, l)
    for _ in range(12):
        p.hon_turno("jornada:camarero")
        p.j.contrato["calidad"][-1] = 0.
        S.cerrar_turnos(p, p.j.contrato)
    p.dia += 20
    S.dia(p)
    assert e["saldo"] < 0 and e["costes"] > e["ventas"] and not q.muerto
    oferta = copy.deepcopy(e["oferta"])
    assert oferta["precio"] > 0
    assert any(o.texto.startswith("Comprar este centro") for o in S.opciones_contrato(p))
    assert any(o.texto.startswith("Comprar este centro") for o in S.opciones_lugar(p, l))
    guardado = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(guardado)
    p, l = robot.p, robot.p.lugares[l.id]
    assert S.estados(p)[l.id]["oferta"] == oferta
    p.j.dinero, p.j.banco = 0, 0
    assert not S.comprar(p, l, oferta["id"]) and l.id not in p.j.locales
    p.j.dinero = oferta["precio"] + 100
    assert S.comprar(p, l, oferta["id"])
    assert p.j.dinero == 100 and p.j.locales[l.id]["como"] == "compraventa"
    assert not S.comprar(p, l, oferta["id"]) and p.j.dinero == 100
    assert p.j.stats["centros_comprados"] == 1 and not p.j.contrato


def test_jefe_come_pagando_cuida_cuerpo_y_recarga_mismo_actor_sin_repetir_compra(robot):
    from pruebas.test_necesidades_npc import _restaurante
    p, l, q = _empleado(robot)
    p.cfg["vida_realista"], p.cfg["horarios"] = True, "nada"
    restaurante = _restaurante(p)
    q.x, q.y = restaurante.x, restaurante.y
    q.hambre, q.dinero, q.tr_bolsillo = 90., 100, {"dinero": 100, "objetos": []}
    ident, dinero_j = q._sucesion_jefe, p.j.dinero
    assert necesidades_npc.persona(p, q, .05)
    a = q.necesidades_npc
    assert a["fase"] == "cuidado" and a["pagado"] > 0
    coste, restante = a["pagado"], a["restante"]
    guardado = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(guardado)
    p = robot.p
    qs = [x for x in p.personas if getattr(x, "_sucesion_jefe", None) == ident]
    assert len(qs) == 1
    q = qs[0]
    assert q.necesidades_npc["restante"] == restante and q.tr_bolsillo["dinero"] == 100 - coste
    necesidades_npc.avanzar(p, restante)
    assert q.necesidades_compras == 1 and q.tr_bolsillo["dinero"] == 100 - coste
    assert q.hambre < 90 and p.j.dinero == dinero_j


def test_cambiar_mapa_no_duplica_jefe_ni_plantilla_y_guarda_herida(robot):
    p, l, q = _empleado(robot)
    q.salud = 37.
    ident = q._sucesion_jefe
    otro = next(m for m in p.mapas.values() if m.id != l.mapa and m.tipo == "ciudad")
    p.cambiar_mapa(otro.id, 50, 50)
    assert not p._sucesion_actores and not p._sucesion_empleados
    p.cambiar_mapa(l.mapa, l.x, l.y)
    qs = [x for x in p.personas if getattr(x, "_sucesion_jefe", None) == ident]
    assert len(qs) == 1 and qs[0].salud == 37 and qs[0] is not q
    assert len(p._sucesion_empleados) == 2


def test_golpe_previo_no_convierte_otra_muerte_en_asesinato_y_causa_no_se_reescribe(robot):
    p, l, q = _empleado(robot)
    _dano(p, l, q, 1, jugador=True)
    assert not q.muerto
    autor = Persona("enemigo", q.x + 1, q.y, "Atacante independiente")
    autor.necesidades_lugar, autor.necesidades_mapa = l.id, l.mapa
    p.personas.append(autor)
    _dano(p, l, q, 1000, autor=autor)
    e = S.estados(p)[l.id]
    assert e["causa_jugador"] is False and e["autor"] == autor.nombre
    assert not S.baja(p, q, True) and S.adquirir(p, l)


def test_guardar_jefe_y_empleado_en_recinto_conserva_puerta_no_coordenada_temporal(robot):
    from juego import combate_interiores as CI
    p, l, q = _empleado(robot)
    trabajador = next(iter(p._sucesion_empleados))
    for x in (q, trabajador):
        x.x, x.y = l.x, l.y
        x.necesidades_lugar, x.necesidades_mapa = l.id, l.mapa
    assert CI.abrir(p, l)
    escena = p.app.pila[-1]
    with escena.contexto():
        assert q in p.personas and trabajador in p.personas
        q.x, q.y, trabajador.x, trabajador.y = 44., 45., 55., 56.
        S.guardar(p)
        e = S.estados(p)[l.id]
        assert (e["x"], e["y"]) == (l.x, l.y)
        f = p._sucesion_empleados[trabajador]
        assert (f["x"], f["y"]) == (l.x, l.y)
    assert (q.x, q.y) == (l.x, l.y)


def test_adquirir_liquida_nota_final_pendiente_y_no_concede_pension(robot):
    p, l, q = _empleado(robot)
    p.hon_turno("jornada:camarero")
    p.j.contrato["calidad"][-1] = 100.
    p.j.honra["pensiones"] = {"contrato:otro": {"sueldo": 300, "periodo": 7}}
    pensiones = copy.deepcopy(p.j.honra["pensiones"])
    _dano(p, l, q, 1000)
    assert S.adquirir(p, l)
    e = S.estados(p)[l.id]
    assert e["turnos_buenos"] == 1 and e["reputacion"] == pytest.approx(66.25)
    assert not e["pendientes"] and p.j.honra["pensiones"] == pensiones


def test_bien_generico_heredado_funciona_sin_contrato_ni_historial_personal_del_anterior(robot):
    from juego.entidades import Jugador
    p, l, q = _empleado(robot, "emergencias", "hospital")
    _dano(p, l, q, 1000)
    assert S.adquirir(p, l)
    ingreso = locales.ingreso(p, l)
    bienes = copy.deepcopy(p.j.locales)
    p.j = Jugador()
    p.j.locales = bienes
    S.cargar(p)
    assert not p.j.contrato and not p.j.honra and not p._sucesion_actores
    assert locales.ingreso(p, l) == ingreso > 0 and locales.clase_de(p, l)["id"] == "centro_laboral"
    assert locales.menu_local(p, l).opciones


def test_sucursal_del_muelle_tiene_cuerpos_exteriores_y_guarda_identidad_sin_ocultarlos(robot):
    from juego import combate_interiores as CI, ciclo_vida as CV
    p, l, q = _empleado(robot, "naviera", "it_muelle")
    assert not CI.es_edificio(l) and not CI.abrir(p, l)
    gente = [q] + list(p._sucesion_empleados)
    assert len(gente) == 3 and all(not necesidades_npc.oculto(p, x) for x in gente)
    ident = q._sucesion_jefe
    cuerpo = CV.cuerpo(p, q)
    q.salud, q.arma, q.tr_bolsillo = 37., "pistola", {"dinero": 23, "objetos": []}
    guardado = json.loads(json.dumps(p.a_dict()))
    e = guardado["jugador"]["honra"][S.CLAVE][l.id]
    assert e["cuerpo"]["necesidades_lugar"] is None
    # Una fila de la primera implementación ocultaba incluso el pantalán.
    # Se corrige solo ese centro, sin borrar un cuidado en otro establecimiento.
    for fila in [e] + e["empleados"]:
        fila["cuerpo"]["necesidades_lugar"] = l.id
        fila["cuerpo"]["necesidades_mapa"] = l.mapa
    robot.app.empezar_partida(guardado)
    p, l = robot.p, robot.p.lugares[l.id]
    S.entrando_mapa(p)
    qs = [x for x in p.personas if getattr(x, "_sucesion_jefe", None) == ident]
    assert len(qs) == 1 and len(p._sucesion_empleados) == 2
    q = qs[0]
    assert all(not necesidades_npc.oculto(p, x) for x in [q] + list(p._sucesion_empleados))
    assert (q.salud, q.arma, q.tr_bolsillo) == (37., "pistola", {"dinero": 23, "objetos": []})
    assert CV.cuerpo(p, q)["id"] == cuerpo["id"]
    assert q.ciclo_vida is S.estados(p)[l.id]["cuerpo"]["ciclo_vida"]
    p.herir_por_otro(q, 1000, None)  # daño real al cuerpo exterior, sin recinto inventado
    assert q.muerto and S.estados(p)[l.id]["causa_jugador"] is False
    assert S.adquirir(p, l) and not S.adquirir(p, l)
    assert locales.ingreso(p, l) > 0


@pytest.mark.parametrize("lugar,interior", [("ferry", True), ("it_muelle", False)])
def test_cuidado_pagado_y_retorno_respeta_terminal_o_muelle_tras_recargar(robot, lugar, interior):
    from juego import combate_interiores as CI
    p, l, q = _empleado(robot, "naviera", lugar)
    p.cfg["vida_realista"], p.cfg["horarios"] = True, "nada"
    assert CI.es_edificio(l) is interior and necesidades_npc.oculto(p, q) is interior
    ident = q._sucesion_jefe
    q.hambre, q.sed, q.sueno, q.suciedad = 90., 0., 0., 0.
    q.dinero, q.tr_bolsillo = 100, {"dinero": 100, "objetos": []}
    assert necesidades_npc._planear(p, q)
    a = q.necesidades_npc
    assert a["retorno"]["centro_laboral"] == l.id and not necesidades_npc.oculto(p, q)
    restaurante = p.lugares[a["lugar"]]
    # Esta prueba aísla las llegadas y la restauración: sitúa al actor en el
    # último punto real de cada trayecto, sin simular que recorrió la ruta.
    q.x, q.y = restaurante.x, restaurante.y
    a["ruta"] = [[q.x, q.y]]
    assert necesidades_npc.persona(p, q, .05)
    assert a["fase"] == "cuidado" and a["pagado"] > 0
    coste, restante = a["pagado"], a["restante"]
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p, l = robot.p, robot.p.lugares[lugar]
    q = next(x for x in p.personas if getattr(x, "_sucesion_jefe", None) == ident)
    assert necesidades_npc.dentro(p, q).id == restaurante.id
    assert q.tr_bolsillo["dinero"] == 100 - coste
    necesidades_npc.avanzar(p, restante)
    assert q.necesidades_npc["fase"] == "volver" and q.necesidades_compras == 1
    q.x, q.y = l.x, l.y
    q.necesidades_npc["ruta"] = [[l.x, l.y]]
    assert necesidades_npc.persona(p, q, .05)
    assert necesidades_npc.oculto(p, q) is interior
    assert not q.necesidades_npc.get("fase") and q.tr_bolsillo["dinero"] == 100 - coste
    assert len([x for x in p.personas if getattr(x, "_sucesion_jefe", None) == ident]) == 1
