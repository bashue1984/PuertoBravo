"""Rutas nativas del alma, los cuerpos, el guardado y los valores ilimitados."""
import copy

from editor import modelo
import json

import pytest
import pygame

from juego import ciclo_vida as C, espiritu as E, espiritu_estado as EE
from juego import doble_jugador as D, doble_recompensa as R, progreso_protegido as PP
from juego import infancia_diario as ID, menus_infancia_diario as MD
from pruebas.test_182_trucos import _partida, _poner


def partida(robot, **opciones):
    p = _partida(robot, varios_protagonistas=True, muerte_permanente=False, **opciones)
    p.mision = p.trabajo = None
    p.app.pila[:] = [p]
    return p


def entrar(p):
    assert p.sis.espiritu.desbloquear_1929()
    assert p.sis.espiritu.entrar()
    assert E.en_espiritu(p)


def test_permisos_solos_no_dan_poderes_y_entrada_revalida(robot):
    p = partida(robot)
    assert not E.en_espiritu(p) and p.j.comunidad.alma == {}
    assert not p.sis.espiritu.entrar()
    assert p.sis.espiritu.entrar(truco=True)
    assert E.observador(p) and not E.puede_actuar(p)
    _poner(p, "espiritu_poderes")
    assert not E.observador(p) and E.puede_actuar(p)
    p.cfg["permitir_trucos"] = False
    assert E.observador(p) and not E.puede_actuar(p)
    assert p.sis.espiritu.reencarnar()
    assert not p.sis.espiritu.entrar(truco=True)


@pytest.mark.parametrize("causa", ["red", "enlace", "menor", "infancia", "inactivo"])
def test_entrada_no_traspasa_limites_nativos(robot, monkeypatch, causa):
    p = partida(robot)
    C.cuerpo(p)
    if causa == "red":
        p.en_servidor = True
    elif causa == "enlace":
        p.app.enlace = object()
    elif causa == "menor":
        C.cuerpo(p)["edad_dias"] = 17 * C.ANIO
    elif causa == "infancia":
        p.j.infancia.datos["fase"] = "infancia"
    else:
        monkeypatch.setattr(p.app, "partida", None)
    assert not p.sis.espiritu.entrar(truco=True)
    assert p.j.comunidad.alma == {}


def test_revelacion_una_vez_guardado_y_nueva_partida(robot):
    p = partida(robot, trucos=False)
    eventos = []
    p.eventos.escuchar("espiritu_entrando", lambda **k: eventos.append(("antes", E.en_espiritu(p))))
    p.eventos.escuchar("espiritu_cambia", lambda **k: eventos.append(("despues", E.en_espiritu(p))))
    entrar(p)
    a = copy.deepcopy(p.j.comunidad.alma)
    assert a["revelada"] and a["recuerdo"] == "vidas_paralelas"
    assert eventos == [("antes", False), ("despues", True)]
    datos = copy.deepcopy(p.a_dict())
    json.dumps(datos, allow_nan=False)
    p.app.empezar_partida(datos)
    q = robot.p
    assert q is not p and E.en_espiritu(q)
    assert q.j.comunidad.alma == a
    assert q.sis.espiritu.reencarnar()
    antes = robot.dicho().count("Ahora recuerdas tus vidas paralelas.")
    assert q.sis.espiritu.entrar()
    assert robot.dicho().count("Ahora recuerdas tus vidas paralelas.") == antes
    q.app.volver_al_menu()
    nuevo = robot.nueva_partida()
    assert nuevo.j.comunidad.alma == {} and not E.en_espiritu(nuevo)


def test_reencarnacion_conserva_mundo_y_duplica_experiencia_sin_multiplicadores(robot):
    p = partida(robot, trucos=False)
    c = C.cuerpo(p)
    viejo = c["id"]
    p.j.dinero = 43210
    p.j.hab["punteria"] = 1234
    p.j.salud_max = p.j.salud = 125
    p.j.objetos["linterna"] = 3
    p.completadas.append("prueba_alma")
    familiares = C.estado(p)["familia"]
    familiares["test"] = {"nombre": "Familiar", "cuerpo": C.nuevo_cuerpo(p, 40)}
    mundo = (p.dia, p.reloj, p.mundo.id, p.pos(), copy.deepcopy(familiares))
    entrar(p)
    assert p.sis.espiritu.reencarnar()
    assert robot.p is p and C.cuerpo(p)["id"] != viejo and C.edad(p) == E.edad_nueva()
    assert p.vs_edad() == E.edad_nueva()
    assert p.j.dinero == 43210 and p.j.objetos["linterna"] == 3
    assert "prueba_alma" in p.completadas
    assert (p.dia, p.reloj, p.mundo.id, p.pos(), C.estado(p)["familia"]) == mundo
    assert p.j.hab["punteria"] == 2468
    assert p.j.salud_max == p.j.salud == 250
    a = p.j.comunidad.alma
    assert a["reencarnaciones"] == 1 and viejo in a["vidas"]
    assert a["vidas"][viejo]["cuerpo"]["id"] == viejo
    assert not p.sis.espiritu.reencarnar() and a["reencarnaciones"] == 1


def test_decima_reencarnacion_activa_minimos_finitos_reales(robot):
    p = partida(robot, trucos=False)
    p.j.hab["punteria"] = 10
    p.j.foco = 50
    for n in range(10):
        entrar(p)
        assert p.sis.espiritu.reencarnar()
        assert p.j.comunidad.alma["reencarnaciones"] == n + 1
        assert EE.forma(p).get("ilimitados") is (n == 9)
    minimo = p.j.foco
    xp = p.j.hab["punteria"]
    p.j.foco = 0
    p.j.hab.clear()
    p.j.hab = {}
    p.j.salud = 0
    assert p.j.foco == minimo and p.j.hab["punteria"] == xp
    assert p.j.salud > 0 and PP.sufijo(p, "foco") == " [ilimitado]"
    assert all(EE.finito(x) for grupo in R.capturar(p).values() if isinstance(grupo, dict) for x in grupo.values())
    json.dumps(p.a_dict(), allow_nan=False)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = robot.p
    q.j.foco = -100
    assert q.j.foco == minimo
    entrar(q)
    antes = q.j.foco
    assert q.sis.espiritu.reencarnar() and q.j.foco == antes


def test_hospital_solo_renueva_cuerpo_sin_bono_o_mover_reloj(robot):
    p = partida(robot)
    entrar(p)
    assert p.sis.espiritu.reencarnar()
    a = copy.deepcopy(p.j.comunidad.alma)
    cuerpo = C.cuerpo(p)
    viejo = cuerpo["id"]
    cuerpo.update(muerto=True, desaparecido=True, muerte_pendiente=True, agonia=1, enfermedad={"x": 3})
    p._herencia_iniciada = p._herencia_consumida = True
    p.j.salud = 0
    p.j.hab["punteria"] = 123
    p.j.dinero = 9876
    antes = p.dia, p.reloj, p.pos(), p.j.dinero, p.j.hab["punteria"]
    assert p.sis.espiritu.renacer_hospital()
    assert (p.dia, p.reloj, p.pos(), p.j.dinero, p.j.hab["punteria"]) == antes
    assert C.edad(p) == 18 and C.cuerpo(p)["id"] != viejo
    assert not C.cuerpo(p)["muerto"] and C.cuerpo(p)["enfermedad"] == {}
    assert p.j.salud == p.j.salud_max and not p._herencia_iniciada and not p._herencia_consumida
    assert p.j.comunidad.alma["revelada"] and p.j.comunidad.alma["reencarnaciones"] == a["reencarnaciones"]


def test_reencarnacion_crea_un_solo_doble_mortal(robot):
    p = partida(robot)
    _poner(p, D.TRUCO)
    entrar(p)
    assert p.sis.espiritu.reencarnar()
    actor = p.sis.doble_jugador.actor
    assert actor in p.personas and C.cuerpo(p, actor)["id"] != C.cuerpo(p)["id"]
    assert not p.sis.espiritu.reencarnar() and p.sis.doble_jugador.actor is actor
    assert len([q for q in p.personas if getattr(q, "tag", None) == D.TAG]) == 1


def test_protagonista_recibe_alma_actual_no_copia_inactiva(robot):
    p = partida(robot)
    otro, texto = p.vp_crear("alex", "m")
    assert otro, texto
    entrar(p)
    assert p.sis.espiritu.reencarnar()
    alma = copy.deepcopy(p.j.comunidad.alma)
    assert p.vp_cambiar_a(otro)[0]
    q = robot.p
    assert q.j.comunidad.alma["id"] == alma["id"]
    assert q.j.comunidad.alma["revelada"] and q.j.comunidad.alma["fin_1929"]
    assert q.j.comunidad.alma["reencarnaciones"] == 1
    assert q.j.comunidad.alma["cuerpo"] == C.cuerpo(q)["id"]
    assert not E.en_espiritu(q)


def test_inmortalidad_precede_entrada_por_edad_no_voluntaria(robot):
    p = partida(robot)
    _poner(p, "envejecimiento_espiritual", "inmortal")
    assert not E.envejecimiento(p)
    assert not p.sis.espiritu.entrar(motivo="muerte")
    assert p.sis.espiritu.entrar(truco=True)


def test_accion_nativa_marca_uso_solo_despues_del_exito(robot):
    p = partida(robot)
    assert not p.trucos_marcada()
    p.truco_hacer("volver_espiritu")
    assert E.en_espiritu(p) and p.trucos_marcada()
    assert p.sis.espiritu.reencarnar()
    p.cfg["permitir_trucos"] = False
    p.truco_hacer("volver_espiritu")
    assert not E.en_espiritu(p)


def test_expediente_nativo_sigue_legible_sin_atribuirlo_al_nuevo_cuerpo(robot):
    p = partida(robot, trucos=False)
    c = C.cuerpo(p)
    ident = c["id"]
    c["edad_dias"] = 8 * C.ANIO
    ficha = next(x for x in p.datos["infancia_actividades"] if x["tipo"] == "escuela")
    datos = p.j.infancia.datos
    datos.update(asistencias=1, tareas=0, faltas=0, avisos=0)
    entrada = ID.preparar(c, p.dia, p.reloj, ficha["id"], p.datos["infancia_actividades"],
        {"ok": True, "minutos": 5}, datos)
    assert entrada and ID.registrar(datos, entrada, c, p.dia, p.reloj)
    filas = ID.entradas(datos, ident)
    assert filas and filas[0]["persona"] == ident
    c["edad_dias"] = 30 * C.ANIO
    entrar(p)
    assert p.sis.espiritu.reencarnar()
    assert ID.entradas(datos, C.cuerpo(p)["id"]) == []
    anterior = p.sis.espiritu.expedientes()[0]
    assert anterior["expediente"]["filas"] == filas
    MD._abrir(p, p.j, C.cuerpo(p))
    menu = p.app.pila[-1]
    menu.i = next(i for i, op in enumerate(menu.opciones) if op.texto.startswith("Expediente anterior:"))
    robot.tecla(pygame.K_RETURN)
    menu = p.app.pila[-1]
    menu.i = next(i for i, op in enumerate(menu.opciones) if op.texto == "Escolaridad y resultados")
    robot.tecla(pygame.K_RETURN)
    assert any("actividad completada" in op.texto for op in p.app.pila[-1].opciones)
    assert ID.entradas(datos, ident) == filas
    p.app.pila[:] = [p]
    entrar(p)
    assert p.sis.espiritu.reencarnar()
    assert len(p.sis.espiritu.expedientes()) == 1


def test_datos_espirituales_pasan_editor_sin_excepciones_conocidas(robot):
    p = partida(robot)
    claves = ("espiritu", "espiritu_acciones")
    assert all(p.datos.get(k) for k in claves)
    mod = modelo.Mod.desde_crudo({k: p.datos[k] for k in claves})
    errores, avisos = modelo.comprobar(mod, modelo.Catalogo())
    assert not errores, (errores, avisos)


def test_cuerpo_nuevo_recupera_aire_fuerzas_y_cura_dano_fisico(robot):
    p = partida(robot)
    entrar(p)
    p.aire = p.aliento = 0
    p.al_agotado = p.al_avisado = True
    p.j.lesion = {"id": "pierna", "hasta": 100000}
    p.j.efectos = ["test"]
    p.j.its = p.dia
    p.j.hambre = p.j.sed = p.j.sueno = p.j.suciedad = 100
    p.j.adiccion = {"test": 3}
    p.j.ultima_dosis = {"test": p.dia}
    assert p.sis.espiritu.reencarnar()
    assert p.aire == p.aliento == 100 and not p.al_agotado and not p.al_avisado
    assert not p.j.lesion and not p.j.efectos and not p.j.its
    assert p.j.hambre == p.j.sed == p.j.sueno == p.j.suciedad == 0
    assert not p.j.adiccion and not p.j.ultima_dosis


def test_renovar_retira_persona_anterior_y_desvincula_mapas_de_habilidades(robot):
    p = partida(robot)
    c = C.cuerpo(p)
    viejo = c["id"]
    familiar = {"id": viejo, "cuerpo": c, "jugador": True, "muerto": False}
    C.estado(p)["familia"][viejo] = familiar
    p.j.hab["punteria"] = 123
    anterior = p.j.hab
    entrar(p)
    assert p.sis.espiritu.reencarnar()
    assert familiar["muerto"] and not familiar["jugador"] and c["muerto"]
    assert p.j.comunidad.alma["vidas"][viejo]["cuerpo"]["muerto"]
    assert not C.cuerpo(p)["muerto"] and C.cuerpo(p)["id"] != viejo
    anterior["punteria"] = 1
    assert p.j.hab["punteria"] == 246
