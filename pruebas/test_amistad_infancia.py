"""El reencuentro usa la persona y los hechos reales del prólogo."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, prision_prologo as PP, justicia as J
from juego import encuentros, necesidades_npc as N, combate_interiores as CI
from juego import menus_adultos, nucleo_espiritu as NS, nucleo_estado as NE, sistemas
from juego.entidades import Persona
from pruebas.test_infancia_integracion import nueva, elegir
from pruebas.test_prision_prologo import preparar


def fila(p):
    return p.sis.amistad_infancia.registro_actual()


def adulto_en_prision(robot, amistad=0):
    p = preparar(robot)
    p.j.infancia.datos["amistad"] = amistad
    assert PP.ingresar(p.sis.infancia)
    robot.tecla(pygame.K_ESCAPE)
    p.sis.infancia.bloquear()
    assert isinstance(p.app.pila[-1], PP.Escena)
    return p


def salir(robot, p):
    # Usa el cierre nativo de condena y el reloj vital; no llama a liberar().
    p.dia = p.jus_salida_dia()
    p.reloj = J.AJ("salida_hora") * 60
    C.dia(p)
    p.jus_revisar()
    robot.tecla(pygame.K_ESCAPE)
    p.sis.infancia.bloquear()
    assert not p.jus_preso() and p.j.infancia.datos["fase"] == "adulta"
    robot.tecla(pygame.K_ESCAPE)
    return p.sis.amistad_infancia.actor


def al_bar(p):
    l = p.lugares["bar_gaviota"]
    p.j.x, p.j.y = l.x, l.y
    p.app.pila[:] = [p]
    return l


@pytest.mark.parametrize("afinidad", [0, 37])
def test_salida_real_espera_en_el_bar_sin_inventar_afinidad_ni_repetirse(robot, afinidad):
    p = adulto_en_prision(robot, afinidad)
    r = fila(p)
    identidad, cuerpo = r["id"], r["cuerpo"]
    assert cuerpo["edad_dias"] == 18 * C.ANIO
    diario = copy.deepcopy(p.j.infancia.datos.get("diario_elecciones"))
    q = salir(robot, p)
    pid = p.j.infancia.datos["amistad_persona"]["id"]
    l = al_bar(p)
    assert q in p.personas and q.ciclo_vida is cuerpo
    assert (q.necesidades_lugar, q.necesidades_mapa) == (l.id, l.mapa)
    assert C.edad(p, q) == pytest.approx(21.)
    assert p.j.relaciones[pid]["afinidad"] == afinidad
    assert q.ficha["confianza"] == afinidad and not getattr(q, "_familia_id", None)
    assert p.j.infancia.datos.get("diario_elecciones") == diario
    assert encuentros.presente(p, p.persona_social(pid))
    menus_adultos.vida_social(p, directo=pid)
    assert p.app.pila[-1].titulo == q.nombre
    antes = copy.deepcopy(p.j.relaciones[pid])
    assert not PP.finalizar(p.sis.infancia)
    assert not p.sis.amistad_infancia.liberar()
    p.sis.amistad_infancia.restaurar()
    assert fila(p)["id"] == identidad
    assert [a for a in N.actores(p) if C.cuerpo(p, a)["id"] == cuerpo["id"]] == [q]
    assert p.j.relaciones[pid] == antes


def test_actividad_confirmada_crea_un_solo_companero_con_historia_y_edad_reales(robot):
    p = nueva(robot)
    C.cuerpo(p)["edad_dias"] = 17 * C.ANIO
    p.reloj = 12 * 60
    assert p.sis.infancia.realizar("amistad")["ok"]
    r = fila(p)
    assert r is not None and C.edad(p, r) == pytest.approx(C.edad(p))
    pid = p.j.infancia.datos["amistad_persona"]["id"]
    assert pid not in p.j.relaciones
    assert p.sis.infancia.realizar("abrazo")["ok"]
    assert fila(p) is r
    diario = copy.deepcopy(p.j.infancia.datos["diario_elecciones"])
    p.dia += 365
    C.dia(p)
    p.sis.infancia._actualizar_etapa()
    assert PP.ingresar(p.sis.infancia)
    robot.tecla(pygame.K_ESCAPE)
    p.sis.infancia.bloquear()
    q = salir(robot, p)
    assert q.ciclo_vida is r["cuerpo"] and C.edad(p, q) == pytest.approx(21.)
    assert p.j.relaciones[pid]["afinidad"] == p.j.infancia.datos["amistad"]
    assert p.j.infancia.datos["diario_elecciones"] == diario


def test_guardado_en_prision_y_en_bar_conserva_cuerpo_bolsillo_y_un_actor(robot):
    p = adulto_en_prision(robot, 24)
    identidad = fila(p)["cuerpo"]["id"]
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = p.app.partida
    assert fila(p)["cuerpo"]["id"] == identidad
    q = salir(robot, p)
    q.dinero = 43
    q.tr_bolsillo = {"dinero": 43, "objetos": [{"tipo": "recuerdo", "nombre": "Postal", "personal": True}], "municion": 0}
    q.salud = 33
    registro = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(registro)
    p = p.app.partida
    q = p.sis.amistad_infancia.actor
    assert q is not None and q.ciclo_vida is fila(p)["cuerpo"]
    assert q.ciclo_vida["id"] == identidad and q.salud == 33 and q.dinero == 43
    assert q.tr_bolsillo["objetos"] == [{"tipo": "recuerdo", "nombre": "Postal", "personal": True}]
    for _ in range(3):
        p.al_entrar()
    assert [a for a in N.actores(p) if getattr(a, "_vida_social_id", None) == q._vida_social_id] == [q]


@pytest.mark.parametrize("cuando", ["prision", "bar"])
def test_amistad_fallecida_no_resucita_en_salida_mapa_o_guardado(robot, cuando):
    p = adulto_en_prision(robot, 18)
    if cuando == "prision":
        r = fila(p)
        C.cerrar_cuerpo(p, r["cuerpo"], False, "enfermedad")
        assert salir(robot, p) is None
    else:
        q = salir(robot, p)
        l = al_bar(p)
        salud = q.salud
        assert N.oculto(p, q)
        p.danar_persona(q, 1000)
        assert not q.muerto and q.salud == salud  # La puerta exterior no es su cuerpo.
        assert CI.abrir(p, l)
        escena = p.app.pila[-1]
        assert q in escena.gente
        C.cuerpo(p, q)["ultima_decision"] = "rechaza"  # Este caso prueba el desenlace mortal.
        escena.ejecutar(lambda: p.herir_por_otro(q, 1000, None))
        assert q.muerto
    ident = fila(p)["cuerpo"]["id"]
    assert fila(p)["cuerpo"]["muerto"]
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = p.app.partida
    assert fila(p)["cuerpo"]["muerto"]
    assert p.sis.amistad_infancia.restaurar() is None
    assert not any(C.cuerpo(p, q)["id"] == ident for q in N.actores(p))


def test_otro_arresto_no_devuelve_amistad_al_bar_ni_reinicia_bienes(robot):
    p = adulto_en_prision(robot, 19)
    q = salir(robot, p)
    r = fila(p)
    l = al_bar(p)
    q.x += 12
    q.dinero = 7
    p.sis.amistad_infancia.guardar()
    recibo = copy.deepcopy(p.j.infancia.datos["amistad_liberada"])
    p.cfg["justicia_carcel"] = True
    p.jus_ingresar(2)
    assert not PP.finalizar(p.sis.infancia)
    assert not p.sis.amistad_infancia.liberar()
    assert p.j.infancia.datos["amistad_liberada"] == recibo
    assert r["fisico"]["dinero"] == 7 and r["x"] == l.x + 12


def test_interior_y_cambio_de_mapa_no_clonan_la_amistad(robot):
    p = adulto_en_prision(robot, 30)
    q = salir(robot, p)
    l = al_bar(p)
    assert CI.abrir(p, l)
    s = p.app.pila[-1]
    assert q in s.gente
    s.ejecutar(lambda: setattr(q, "dinero", 29))
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = p.app.partida
    q = p.sis.amistad_infancia.actor
    assert q is not None and q.dinero == 29
    p.app.pila[:] = [p]
    CI.antes_transicion(p)
    otro = next(m for m in p.mapas.values() if m.id != l.mapa and m.tipo not in ("recinto", "mar")
                and p.mapa_jugable(m.id) and not p.sis.mundo_abierto.cerrada(m.id))
    p.cambiar_mapa(otro.id, *otro.punto_libre(0, 0))
    assert p.sis.amistad_infancia.actor is None
    p.cambiar_mapa(l.mapa, l.x, l.y)
    q = p.sis.amistad_infancia.actor
    assert q is not None and q.dinero == 29
    assert len([a for a in N.actores(p) if C.cuerpo(p, a)["id"] == q.ciclo_vida["id"]]) == 1


def test_no_adopta_otro_con_el_mismo_nombre_ni_repara_cuerpo_desconocido(robot):
    p = adulto_en_prision(robot)
    q = salir(robot, p)
    otro = Persona("civil", q.x, q.y, q.nombre)
    p.personas.append(otro)
    C.cuerpo(p, otro)
    assert p.sis.amistad_infancia.restaurar() is q
    assert otro.ciclo_vida is not q.ciclo_vida
    p.personas.remove(q)
    assert p.sis.amistad_infancia.restaurar() is None
    assert not encuentros.presente(p, p.persona_social(q._vida_social_id))
    assert p.personas.count(otro) == 1
    r = fila(p)
    del C.estado(p)["sociales"][r["id"]]
    assert p.sis.amistad_infancia.preparar() is None


def test_subsistema_antiguo_no_modifica_la_partida_nueva(robot):
    p = adulto_en_prision(robot, 8)
    antiguo = p.sis.amistad_infancia
    p.app.volver_al_menu()
    assert p.app.partida is None
    robot.nueva_partida()
    nuevo = robot.p
    assert nuevo is not p and nuevo.j is not p.j
    antes = copy.deepcopy(nuevo.j.infancia.datos)
    assert antiguo.preparar() is None and antiguo.restaurar() is None
    assert not antiguo.liberar()
    assert nuevo.j.infancia.datos == antes


def test_edad_de_amistad_sigue_el_reloj_normal_aunque_jugador_sea_inmortal(robot, monkeypatch):
    p = adulto_en_prision(robot)
    r = fila(p)
    anterior = p.truco
    monkeypatch.setattr(p, "truco", lambda k: k == "inmortal" or anterior(k))
    antes = C.edad(p), C.edad(p, r)
    p.pasar_horas(24)
    assert C.edad(p) == antes[0]
    assert C.edad(p, r) == pytest.approx(antes[1] + 1 / C.ANIO)


def test_amistad_del_nucleo_reencarna_sin_copia_fisica_ni_perder_patrimonio(robot):
    p = adulto_en_prision(robot, 100)
    q = salir(robot, p)
    q.dinero = 73
    q.tr_bolsillo = {"dinero": 73, "objetos": [], "municion": 0}
    assert p.sis.nucleo.agregar(q)
    r, miembro = fila(p), NE.ficha(p, q)
    assert NS.entrar(p, q) and NS.reencarnar(p, q)
    identidad = q.ciclo_vida["id"]
    assert r["cuerpo"] is miembro["vida"] is q.ciclo_vida
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = p.app.partida
    actuales = [a for a in N.actores(p) if C.cuerpo(p, a)["id"] == identidad]
    assert len(actuales) == 1
    assert actuales[0].dinero == 73
    assert NE.miembro(p, actuales[0])


def empezar_paseo(p):
    al_bar(p)
    q = p.sis.amistad_infancia.actor
    pid = q._vida_social_id
    assert sistemas.empezar_paseo(p, p.persona_social(pid))
    assert p.acompanante["pid"] == pid and p.acompanante.get("amistad_recibo")
    return q, p.acompanante


def test_paseo_nativo_mueve_el_mismo_cuerpo_y_termina_una_vez(robot):
    p = adulto_en_prision(robot, 40)
    q = salir(robot, p)
    q, a = empezar_paseo(p)
    cuerpo, identidad = q.ciclo_vida, q.necesidades_id
    p.j.x += 25
    sistemas.paso_acompanante(p, .5)
    assert (q.x, q.y) == (a["x"], a["y"]) and q.ciclo_vida is cuerpo
    assert q.necesidades_id == identidad and not encuentros.presente(p, p.persona_social(a["pid"]))
    a["puntos"] = 4
    afinidad = p.relacion(a["pid"])["afinidad"]
    sistemas.terminar_paseo(p)
    assert p.acompanante is None and "paseo" not in fila(p)
    assert p.relacion(a["pid"])["afinidad"] == afinidad + 4
    posicion = q.x, q.y
    sistemas.terminar_paseo(p)
    assert (q.x, q.y) == posicion and p.relacion(a["pid"])["afinidad"] == afinidad + 4
    assert q in p.personas and q.ciclo_vida is cuerpo


def test_paseo_guarda_carga_y_cruza_mapa_con_el_mismo_dueno_finito(robot):
    p = adulto_en_prision(robot, 40)
    salir(robot, p)
    q, a = empezar_paseo(p)
    q.dinero = 17
    ident, needs = q.ciclo_vida["id"], q.necesidades_id
    p.j.x += 18
    sistemas.paso_acompanante(p, .5)
    posicion = q.x, q.y
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = p.app.partida
    q, a = p.sis.amistad_infancia.actor, p.acompanante
    assert q is not None and a is not None
    assert (q.x, q.y) == posicion and q.ciclo_vida["id"] == ident and q.necesidades_id == needs
    assert q.dinero == 17
    otro = next(m for m in p.mapas.values() if m.id != p.mundo.id and m.tipo not in ("recinto", "mar")
                and p.mapa_jugable(m.id) and not p.sis.mundo_abierto.cerrada(m.id))
    p.cambiar_mapa(otro.id, *otro.punto_libre(0, 0))
    assert p.sis.amistad_infancia.actor is q and q in p.personas
    assert (q.x, q.y) == p.pos() and q.dinero == 17
    assert len([x for x in N.actores(p) if C.cuerpo(p, x)["id"] == ident]) == 1


def test_paseo_en_vehiculo_conserva_pasajero_real_y_sale_sin_duplicarlo(robot):
    p = adulto_en_prision(robot, 40)
    salir(robot, p)
    q, a = empezar_paseo(p)
    v = p.crear_vehiculo("sedan", *p.pos(), 0)
    p._subir(v, False, callar=True)
    sistemas.paso_acompanante(p, .1)
    assert q in v.pasajeros and q not in p.personas and q.veh is v
    assert list(N.actores(p)).count(q) == 1
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = p.app.partida
    q, v = p.sis.amistad_infancia.actor, p.j.veh
    assert q in v.pasajeros and q not in p.personas and q.veh is v
    assert list(N.actores(p)).count(q) == 1
    sistemas.terminar_paseo(p)
    assert q not in v.pasajeros and q in p.personas and getattr(q, "veh", None) is None
    assert p.acompanante is None


@pytest.mark.parametrize("cambio", ["ausente", "cuerpo", "muerto"])
def test_paseo_caducado_no_mueve_ni_premia_otro_cuerpo(robot, cambio):
    p = adulto_en_prision(robot, 40)
    salir(robot, p)
    q, a = empezar_paseo(p)
    a["puntos"] = 8
    antes = p.relacion(a["pid"])["afinidad"]
    posicion = q.x, q.y
    if cambio == "ausente":
        p.personas.remove(q)
    elif cambio == "cuerpo":
        C.cuerpo(p)["id"] += ":otro"
    else:
        C.cuerpo(p, q)["ultima_decision"] = "rechaza"  # Este caso prueba el desenlace mortal.
        p.danar_persona(q, 1000)
        assert q.muerto
    sistemas.paso_acompanante(p, 1.)
    assert p.acompanante is None and p.relacion(a["pid"])["afinidad"] == antes
    assert (q.x, q.y) == posicion
    assert not p.sis.amistad_infancia.paseo.paso(a)
    assert p.relacion(a["pid"])["afinidad"] == antes


def test_ausencia_impide_empezar_paseo_sin_consumir_su_turno(robot):
    p = adulto_en_prision(robot, 40)
    q = salir(robot, p)
    al_bar(p)
    pid = q._vida_social_id
    p.personas.remove(q)
    antes = copy.deepcopy(p.relacion(pid))
    assert not sistemas.empezar_paseo(p, p.persona_social(pid))
    assert p.acompanante is None and p.relacion(pid) == antes


def test_editor_valida_reencuentro_y_rechaza_lugar_inexistente(robot):
    from editor import modelo
    from editor.esquema import ESQUEMAS
    p = nueva(robot)
    campo = next(c for c in ESQUEMAS["amistad_infancia"]["campos"] if c["k"] == "lugar")
    assert campo["t"] == "ref" and campo["ref"] == "lugar"
    crudo = {"infancia_amistad": copy.deepcopy(p.datos["infancia_amistad"])}
    catalogo = modelo.Catalogo()
    errores, _ = modelo.comprobar(modelo.Mod.desde_crudo(crudo), catalogo)
    assert not errores
    crudo["infancia_amistad"][0]["lugar"] = "no_existe_amistad"
    errores, _ = modelo.comprobar(modelo.Mod.desde_crudo(crudo), catalogo)
    assert any("no_existe_amistad" in e for e in errores)


def test_cancelar_paseo_embarcado_libera_solo_su_asiento(robot):
    p = adulto_en_prision(robot, 40)
    salir(robot, p)
    q, a = empezar_paseo(p)
    v = p.crear_vehiculo("sedan", *p.pos(), 0)
    p._subir(v, False, callar=True)
    sistemas.paso_acompanante(p, .1)
    otro = Persona("civil", v.x, v.y, "Otro pasajero")
    v.pasajeros.append(otro)
    C.cuerpo(p)["id"] += ":nuevo"
    sistemas.paso_acompanante(p, .1)
    assert p.acompanante is None
    assert v.pasajeros == [otro]
    assert q in p.personas and getattr(q, "veh", None) is None
    assert p.sis.amistad_infancia.paseo.vehiculo is None
    assert not p.sis.amistad_infancia.paseo.paso(a)
    assert v.pasajeros == [otro]


def test_asiento_ya_cedido_a_otro_controlador_no_se_desmonta(robot):
    p = adulto_en_prision(robot, 40)
    salir(robot, p)
    q, a = empezar_paseo(p)
    v = p.crear_vehiculo("sedan", *p.pos(), 0)
    p._subir(v, False, callar=True)
    sistemas.paso_acompanante(p, .1)
    v.conductor = q
    p.sis.amistad_infancia.paseo.cancelar(a)
    assert q in v.pasajeros and q.veh is v and q not in p.personas
    assert p.acompanante is None


def test_contacto_ajeno_o_recibo_vacio_no_se_apropian_de_la_amistad(robot):
    p = adulto_en_prision(robot, 40)
    salir(robot, p)
    q, a = empezar_paseo(p)
    antes = q.x, q.y, copy.deepcopy(p.relacion(a["pid"]))
    a["pid"] = "otra_persona"
    assert not p.sis.amistad_infancia.paseo.paso(a)
    assert (q.x, q.y) == antes[:2] and "otra_persona" not in p.j.relaciones
    assert not p.sis.amistad_infancia.paseo.iniciar(a)
    assert not p.sis.amistad_infancia.paseo.disponible({"id": "otra_persona", "origen": "amistad_infancia"})
    p.sis.amistad_infancia.guardar()
    assert (fila(p)["x"], fila(p)["y"]) == (q.x, q.y)
    estado = {"v": 1, "recibo": None, "jugador": C.cuerpo(p)["id"],
              "cuerpo": q.ciclo_vida["id"], "necesidades_id": q.necesidades_id, "datos": copy.deepcopy(a)}
    estado["datos"].update(pid=q._vida_social_id, amistad_recibo=None)
    fila(p)["paseo"] = estado
    p.acompanante = None
    mapa_anterior = fila(p)["mapa"], fila(p)["x"], fila(p)["y"]
    cuerpo_anterior = q.ciclo_vida, q.necesidades_id, q.x, q.y
    p.sis.amistad_infancia.paseo.preparar_mapa()
    assert p.acompanante is None and (fila(p)["mapa"], fila(p)["x"], fila(p)["y"]) == mapa_anterior
    assert (q.ciclo_vida, q.necesidades_id, q.x, q.y) == cuerpo_anterior
