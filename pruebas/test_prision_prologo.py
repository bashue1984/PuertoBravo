"""Prisión adulta: controles nativos, condena explícita y un único reloj vital."""
import copy
from types import SimpleNamespace, MethodType

import pygame
import pytest

from juego import ciclo_vida as C, prision_prologo as PP, justicia as J
from juego import estado_infancia as EI, necesidades_npc, justicia_npc, familia_cuidados
from juego.partida import Partida
from pruebas.test_infancia_integracion import nueva, elegir
from pruebas.test_infancia_estado import _base


def preparar(robot):
    p = nueva(robot)
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    p.j.infancia.datos["fase"] = "transicion"
    p.cfg["justicia_carcel"] = False
    p.cfg["vida_realista"] = False
    p.cfg["velocidad_edad"] = 1.
    p.app.pila[-1].refrescar(False)
    return p


def entrar(robot):
    p = preparar(robot)
    assert PP.ingresar(p.sis.infancia)
    robot.tecla(pygame.K_ESCAPE)
    p.sis.infancia.bloquear()
    assert isinstance(p.app.pila[-1], PP.Escena)
    return p, p.app.pila[-1]


@pytest.mark.parametrize("declaracion", ["Declararte inocente", "Explicar lo que ocurrió", "Guardar silencio"])
def test_juicio_amana_solo_el_prologo_y_no_salta_anos(robot, declaracion):
    p = preparar(robot)
    antes = p.dia, p.reloj, C.edad(p)
    assert p.sis.infancia.programar_condena()
    elegir(p.app, declaracion)
    assert "culpable" in p.app.pila[-1].titulo
    assert not p.jus_preso()
    elegir(p.app, "Entrar en prisión")
    assert p.jus_preso()["dias"] == 1095
    assert (p.dia, p.reloj, C.edad(p)) == antes
    assert EI.prision(p) and not EI.activa(p) and C.activo(p) and J.activo(p)


def test_flechas_mueven_y_el_guardado_conserva_recinto_y_condena(robot):
    p, escena = entrar(robot)
    antes = escena.xy
    robot.tecla(pygame.K_UP)
    robot.frames(5, mantener=(pygame.K_UP,))
    assert escena.xy != antes
    assert all(38 <= v <= 62 for v in escena.xy)
    guardado = copy.deepcopy(p.a_dict())
    xy, dia, edad = escena.xy, p.dia, C.edad(p)
    p.app.empezar_partida(guardado)
    q = p.app.partida
    s = q.app.pila[-1]
    assert isinstance(s, PP.Escena)
    assert s.xy == xy and q.dia == dia and C.edad(q) == edad
    assert q.jus_preso()["dias"] == 1095
    assert not q.j.infancia.datos["prision_rapida"]


def test_puntos_fisicos_usan_comedor_nativo_y_q_j_hablan_con_presos_reales(robot, monkeypatch):
    p, escena = entrar(robot)
    p.reloj = 13 * 60
    p.cfg["vida_realista"] = True
    p.j.hambre = p.j.sed = 80
    escena.xy = (40., 50.)
    monkeypatch.setattr(PP.MJ.random, "random", lambda: 1.)
    robot.tecla(pygame.K_RETURN)
    assert p.j.hambre < 80 and p.j.sed < 80
    assert p.jus_preso()["hoy"]["comedor:13"] == p.dia
    assert {q.prision_id for q in escena.gente if not q.prision_guardia} == {f["id"] for f in p.jus_presos_modulo()}
    assert sum(q.prision_guardia for q in escena.gente) == 2
    objetivo = escena.gente[0]
    escena.objetivo = objetivo
    robot.tecla(pygame.K_j)
    assert objetivo.nombre in p.app.pila[-1].titulo


def test_aceleracion_es_expresa_anuncia_edad_y_escape_pausa(robot):
    p, escena = entrar(robot)
    p.cfg["velocidad_edad"] = 5
    assert PP.edad_salida(p) == 33
    robot.tecla(pygame.K_ESCAPE)
    elegir(p.app, "Cumplir la condena más deprisa")
    assert "33" in p.app.pila[-1].titulo and "habitantes" in p.app.pila[-1].titulo
    elegir(p.app, "Seguir jugando")
    assert not PP.datos(p).get("prision_rapida")
    elegir(p.app, "Cumplir la condena más deprisa")
    elegir(p.app, "Cumplir la condena más deprisa")
    assert p.app.pila[-1] is escena and PP.datos(p)["prision_rapida"]
    robot.tecla(pygame.K_ESCAPE)
    assert not PP.datos(p)["prision_rapida"]


def test_marmota_conserva_fecha_entrada_y_bloquea_solo_avance_rapido(robot, monkeypatch):
    p, escena = entrar(robot)
    anterior = p.truco
    monkeypatch.setattr(p, "truco", lambda k: k == "dia_marmota" or anterior(k))
    assert not PP.pedir_rapido(p)
    assert p.app.pila[-1] is escena
    PP.datos(p)["prision_rapida"] = True
    antes = p.dia, p.reloj, C.edad(p)
    assert not PP.paso_rapido(p)
    assert (p.dia, p.reloj, C.edad(p)) == antes and not PP.datos(p)["prision_rapida"]


def test_salida_nativa_no_repite_tiempo_ni_peculio_y_vuelve_al_bar(robot):
    p, escena = entrar(robot)
    preso = p.jus_preso()
    p.dia = p.jus_salida_dia()
    p.reloj = J.AJ("salida_hora") * 60 - 1
    C.estado(p)["dia"] = p.dia
    preso["peculio"] = 123
    dinero = p.j.dinero
    PP.datos(p)["prision_rapida"] = True
    assert PP.paso_rapido(p)
    assert p.reloj == J.AJ("salida_hora") * 60
    assert not PP.datos(p)["prision_rapida"]
    robot.tecla(pygame.K_ESCAPE)
    p.sis.infancia.bloquear()
    assert not p.jus_preso() and PP.datos(p)["fase"] == "adulta"
    assert p.j.dinero == dinero + 123
    assert PP.datos(p)["historia_iniciada"]
    assert not PP.paso_rapido(p)
    assert p.j.dinero == dinero + 123


@pytest.mark.parametrize("realista,velocidad,inmortal,esperada", [
    (False, .1, False, 18.3), (False, 1., False, 21.), (True, 5., False, 33.),
    (False, 12., False, 54.), (False, 5., True, 18.)])
def test_tres_anos_completos_reloj_nativo_una_vez_sin_sobrepasar(monkeypatch, realista, velocidad, inmortal, esperada):
    p, s, activos, npc, liberaciones = reloj_aislado(monkeypatch, realista=realista, velocidad=velocidad, inmortal=inmortal)
    salida = p.jus_salida_dia()
    for _ in range(1097):
        if not PP.paso_rapido(p):
            break
    assert p.dia == salida and p.reloj == J.AJ("salida_hora") * 60
    assert C.edad(p) == pytest.approx(esperada)
    assert npc["edad_dias"] == pytest.approx((30 + 3 * velocidad) * C.ANIO)
    assert len(liberaciones) == 1
    antes = p.dia, p.reloj, C.edad(p), npc["edad_dias"]
    assert not PP.paso_rapido(p)
    assert (p.dia, p.reloj, C.edad(p), npc["edad_dias"]) == antes


def test_arresto_ordinario_conserva_menu_nativo(robot):
    robot.nueva_partida()
    p = robot.p
    p.cfg["justicia_carcel"] = True
    p.jus_ingresar(3)
    robot.tecla(pygame.K_ESCAPE)
    p.jus_actualizar(.05)
    assert not EI.prision(p)
    assert not isinstance(p.app.pila[-1], PP.Escena)
    assert p.jus_preso()["dias"] == 3


def reloj_aislado(monkeypatch, *, realista=False, velocidad=1., inmortal=False):
    # Se aíslan los sucesos de negocios/tráfico, nunca la cola, pasar_horas ni el ciclo vital.
    p, s, activos, npc, _ = _base(monkeypatch, inmortal=inmortal, velocidad=velocidad)
    s.iniciar()
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    C.cuerpo(p)["limite_dias"] = 200 * C.ANIO
    p.cfg["vida_realista"] = realista
    p.cfg["brotes_ficticios"] = p.cfg["brotes_delictivos"] = False
    p.sis = SimpleNamespace(infancia=s)
    s.datos.update(fase="prision", prision_rapida=True)
    p.reloj = J.AJ("salida_hora") * 60
    dia_inicial = p.dia
    salida = p.dia + 1095
    p.jus_preso = lambda: {"desde": dia_inicial, "dias": 1095}
    p.jus = MethodType(Partida.jus, p)
    p.jus_salida_dia = lambda: salida
    liberaciones = []
    p.jus_revisar = lambda: liberaciones.append((p.dia, p.reloj))
    p.ha_comido = p.ha_bebido = lambda *a, **kw: None
    p.pasar_necesidades = p.pasar_perro = p.pasar_efectos = p.rec_pasar_horas = lambda *a, **kw: None
    p.segundos_por_minuto = lambda: 1.
    p.eventos = SimpleNamespace(emitir=lambda *a, **kw: None)
    def medianoche():
        p.dia += 1
        C.dia(p)
    p._avanzar_dia = medianoche
    p.pasar_horas = MethodType(Partida.pasar_horas, p)
    monkeypatch.setattr(necesidades_npc, "avanzar", lambda *a, **kw: None)
    monkeypatch.setattr(justicia_npc, "avanzar", lambda *a, **kw: None)
    monkeypatch.setattr(familia_cuidados, "avanzar", lambda *a, **kw: None)
    return p, s, activos, npc, liberaciones



def test_guardar_durante_avance_pausa_sin_repetir_medianoche(robot):
    p, escena = entrar(robot)
    PP.datos(p)["prision_rapida"] = True
    antes = p.dia, C.edad(p)
    assert PP.paso_rapido(p)
    assert p.dia == antes[0] + 1
    assert C.edad(p) == pytest.approx(antes[1] + 1 / C.ANIO)
    guardado = copy.deepcopy(p.a_dict())
    dia, reloj, edad, salida = p.dia, p.reloj, C.edad(p), p.jus_salida_dia()
    p.app.empezar_partida(guardado)
    q = p.app.partida
    assert isinstance(q.app.pila[-1], PP.Escena)
    assert (q.dia, q.reloj, C.edad(q), q.jus_salida_dia()) == (dia, reloj, edad, salida)
    assert not PP.datos(q)["prision_rapida"] and not PP.paso_rapido(q)


def test_presos_guardan_identidad_posicion_y_no_resucitan_cuerpo_muerto(robot):
    p, escena = entrar(robot)
    q = escena.gente[0]
    ident = q.prision_id
    escena.posiciones[q] = (46., 48.)
    q.salud = 17.
    escena.restaurar()
    guardado = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(guardado)
    nuevo = p.app.partida
    sala = nuevo.app.pila[-1]
    mismo = next(q for q in sala.gente if q.prision_id == ident)
    assert mismo.salud == 17 and sala.posiciones[mismo] == (46., 48.)
    r = PP.registro(nuevo, mismo.ficha)
    r["cuerpo"]["muerto"] = True
    sala.restaurar()
    assert mismo.muerto and mismo.salud == 0
    assert ident not in {f["id"] for f in nuevo.jus_presos_modulo()}
    assert ident not in {f["id"] for f in PP.MJ.presentes(nuevo)}


def test_marmota_permite_juicio_y_entrada_sin_saltar_fecha(robot, monkeypatch):
    p = preparar(robot)
    anterior = p.truco
    monkeypatch.setattr(p, "truco", lambda k: k == "dia_marmota" or anterior(k))
    antes = p.dia, p.reloj, C.edad(p)
    assert p.sis.infancia.terminar()
    elegir(p.app, "Declararte inocente")
    elegir(p.app, "Entrar en prisión")
    assert p.jus_preso() and (p.dia, p.reloj, C.edad(p)) == antes
