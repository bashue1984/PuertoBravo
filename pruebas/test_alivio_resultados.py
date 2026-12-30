"""Resultados nativos que alivian estrés, con cancelación, repetición y cuerpo real."""
import copy
import json
import random

import pygame
import pytest

from juego import alivio_actividades as A, agua_libre, ciclo_vida as C, estres_personas as EP
from juego import familia_cuidados as F, karaoke, mente as MN, ocio, ocio_mesa, oficios_jugados as OF
from juego import rituales, faenas, familia_vida as FV, menus_vida_prot as MP, vida_protagonista as VP, vida_mas as VM
from juego import menus_iglesia as MI, menus_lugares as ML, recoleccion_cuerpos as RC, charla
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_familia_cuidados import _persona_cuidados, _sitio
from pruebas.test_180_ocio import _caza
from pruebas.test_181_iglesias import _ig
from pruebas.test_187_deportes import _elegir_todo
from pruebas.test_movilidad_islas import _isla
from pruebas.test_181_trabajos_mundo import _campo, _faena
from pruebas.test_183_familia_peligro import _hijo, _pareja


def base(robot, monkeypatch):
    p = _partida(robot, trucos=False, estres="fuerte", voces_interiores="no",
                 vida_realista=False, suenos_noche=False, horarios="apagado",
                 atropellos_realistas=False)
    monkeypatch.setitem(MN.AJE.n, "baja_hora", 0)
    monkeypatch.setitem(MN.AJE.n, "crisis", 100)
    p.app.pila[:] = [p]
    p.mision = p.trabajo = None
    p.j.dinero = 10000
    p.mv()["estres"] = 90.
    p._mv_t_suc = {}
    return p


def quedan(p, sesiones=1):
    return max(0., 90. - MN.AJE("terapia_alivio") * sesiones)


def test_recibo_una_vez_y_nuevo_intento_real_puede_repetirse(robot, monkeypatch):
    p = base(robot, monkeypatch)
    r = A.preparar(p)
    assert A.terminar(p, r) == MN.AJE("terapia_alivio")
    assert A.terminar(p, r) == 0 and p.mv()["estres"] == quedan(p)
    assert A.terminar(p, A.preparar(p)) == MN.AJE("terapia_alivio")
    assert p.mv()["estres"] == quedan(p, 2)


def test_tiempo_nativo_completo_y_recibo_no_pasa_a_otra_vida(robot, monkeypatch):
    p = base(robot, monkeypatch)
    antes = len(p.eventos.oyentes("pasar_horas"))
    r = A.pasar(p, .25)
    assert len(p.eventos.oyentes("pasar_horas")) == antes
    assert A.terminar(p, r) == MN.AJE("terapia_alivio")
    r = A.preparar(p)
    assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
    assert A.terminar(p, r) == 0
    assert p.mv()["estres"] == quedan(p)


@pytest.mark.parametrize("resultado", ["pierde", "empate", "gana", "abandona"])
def test_minijuego_terminado_relaja_aunque_pierda_pero_no_abandonado(robot, monkeypatch, resultado):
    p = base(robot, monkeypatch)
    t = ocio.lanzar(p, {"juego": "dardos", "rival": {"tipo": "solo"}, "apuesta": 0})
    assert p.mv()["estres"] == 90
    t.acabar(resultado, 0)
    assert p.mv()["estres"] == (90 if resultado == "abandona" else quedan(p))
    p.mv()["estres"] = 90
    t.acabar(resultado, 0)
    assert p.mv()["estres"] == 90


def test_mesa_final_unico_y_no_premia_cancelar(robot, monkeypatch):
    p = base(robot, monkeypatch)
    ctx = {"juego": "ajedrez", "apuesta": 0, "rivales": []}
    ocio_mesa.terminar(p, ctx, "pierde")
    assert p.mv()["estres"] == quedan(p)
    p.mv()["estres"] = 90
    ocio_mesa.terminar(p, ctx, "pierde")
    assert p.mv()["estres"] == 90
    ocio_mesa.terminar(p, {"juego": "ajedrez"}, "abandona")
    assert p.mv()["estres"] == 90


def test_final_de_minijuego_antiguo_no_relaja_al_espiritu(robot, monkeypatch):
    p = base(robot, monkeypatch)
    t = ocio.lanzar(p, {"juego": "dardos", "rival": {"tipo": "solo"}, "apuesta": 0})
    assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
    t.acabar("gana", 5)
    assert p.mv()["estres"] == 90


def test_deportes_y_piscina_solo_al_completar_y_respeta_limite_nativo(robot, monkeypatch):
    p = base(robot, monkeypatch)
    p.sis.deportes.partido(azar=random.Random(2))
    assert p.mv()["estres"] == 90
    _elegir_todo(robot)
    assert p.j.stats["partidos_futbol"] == 1 and p.mv()["estres"] == quedan(p)
    p.app.pila[:] = [p]
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "gimnasio")
    _sitio(p, l.id)
    p.mv()["estres"] = 90
    dinero, reloj = p.j.dinero, p.reloj
    assert p.sis.ocio_instalaciones.entrenar(l, "piscina")
    assert p.mv()["estres"] == quedan(p) and p.j.dinero < dinero and p.reloj > reloj
    p.mv()["estres"] = 90
    assert not p.sis.ocio_instalaciones.entrenar(l, "piscina")
    assert p.mv()["estres"] == 90


def test_gimnasio_y_cine_usan_acciones_pagadas_no_abrir_menu(robot, monkeypatch):
    p = base(robot, monkeypatch)
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "gimnasio")
    _sitio(p, l.id)
    ML.gimnasio(p, l)
    assert p.mv()["estres"] == 90
    m = p.app.pila[-1]
    accion = next(o.accion for o in m.opciones if o.texto.startswith("Entrenar dos horas"))
    accion()
    assert p.mv()["estres"] == quedan(p)
    p.mv()["estres"] = 90
    accion()
    assert p.mv()["estres"] == 90
    p.app.pila[:] = [p]
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "cine")
    _sitio(p, l.id)
    ML.cine(p, l)
    next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith("Ver la película de hoy"))()
    assert p.mv()["estres"] == quedan(p)


@pytest.mark.parametrize("salir", [False, True])
def test_karaoke_usa_final_real_y_no_se_repiten_clip_ni_recompensa(robot, monkeypatch, salir):
    p = base(robot, monkeypatch)
    c = dict(karaoke.canciones(p)[0], pulsos=4, patron="ICDD")
    t = karaoke.PantallaKaraoke(p, c, random.Random(1))
    p.app.abrir(t)
    assert p.mv()["estres"] == 90
    if salir:
        robot.tecla(pygame.K_ESCAPE)
    else:
        for _ in range(40):
            t.actualizar(.5)
            if t.acabado:
                break
        assert t.acabado
    assert p.mv()["estres"] == (90 if salir else quedan(p))
    p.mv()["estres"] = 90
    t.terminar()
    assert p.mv()["estres"] == 90


def test_karaoke_capturado_con_otro_cuerpo_no_alivia(robot, monkeypatch):
    p = base(robot, monkeypatch)
    t = karaoke.PantallaKaraoke(p, karaoke.canciones(p)[0])
    p.app.abrir(t)
    C.cuerpo(p)["id"] += ":otra-vida"
    t.terminar()
    assert p.mv()["estres"] == 90


@pytest.mark.parametrize("salir", [False, True])
def test_ensayo_del_coro_solo_relaja_al_final(robot, monkeypatch, salir):
    p = base(robot, monkeypatch)
    ig = _ig()
    l = _sitio(p, ig["lugar"])
    c = MI.ensayo(p, ig, l)
    c.actualizar(.6)  # El órgano inicial no es un ensayo terminado.
    assert p.mv()["estres"] == 90
    if salir:
        c.salir()
    else:
        c.acabar()
    assert p.mv()["estres"] == (90 if salir else quedan(p))
    p.mv()["estres"] = 90
    c.acabar()
    assert p.mv()["estres"] == 90


def test_guitarra_y_fiesta_necesitan_tiempo_y_pago_y_conservan_multa(robot, monkeypatch):
    p = base(robot, monkeypatch)
    p.j.objetos["guitarra"] = 1
    p.sis.vida_mas.practicar("guitarra")
    assert p.j.vida_mas.aficiones["guitarra"] == 1 and p.mv()["estres"] == quedan(p)
    p.mv()["estres"] = 90
    p.reloj = 20 * 60
    p.j.banco = 1000
    banco = p.j.banco
    monkeypatch.setitem(VM.AJ.n, "vecinos_pct", 100)
    p.sis.vida_mas.fiesta(azar=random.Random(1))
    assert p.mv()["estres"] == quedan(p) and p.j.banco < banco
    p.mv()["estres"] = 90
    p.j.dinero = p.j.banco = 0
    assert not p.sis.vida_mas.fiesta()
    assert p.mv()["estres"] == 90


def test_charla_aceptada_repetida_alivia_y_rechazo_no(robot, monkeypatch):
    p = base(robot, monkeypatch)
    q = Persona("civil", p.j.x + 1, p.j.y, "Vecino")
    p.personas.append(q)
    charla.ficha(q)["caracter"] = "amable"
    p.responder(q, "cumplido")
    assert p.mv()["estres"] == quedan(p)
    p.responder(q, "cumplido")
    assert p.mv()["estres"] == quedan(p, 2)
    p.mv()["estres"] = 90
    q.ficha["confianza"] = 0
    p.responder(q, "amistad")
    assert p.mv()["estres"] == 90
    p.j.dinero = 0
    p.responder(q, "invitar")
    assert p.mv()["estres"] == 90


def test_ayudar_y_alimentar_compromete_resultado_real_jugador_y_npc(robot, monkeypatch):
    p = base(robot, monkeypatch)
    q = _persona_cuidados(p, 35)
    assert F.actividad(p, q, "aprender")
    assert p.mv()["estres"] == quedan(p)
    p.mv()["estres"] = 90
    assert not F.actividad(p, q, "aprender") and p.mv()["estres"] == 90
    q.hambre, q.sed = 80., 0.
    EP.estado(p, q)["estres"] = 90
    lote = p._lote_de(p.producto("pan"), 1)
    p.j.encima = [lote]
    assert F.alimentar(p, q, lote)
    assert not p.j.encima and q.hambre == 65
    assert p.mv()["estres"] == quedan(p) and EP.estado(p, q)["estres"] == quedan(p)
    p.mv()["estres"] = 90
    assert not F.alimentar(p, q, lote) and p.mv()["estres"] == 90


def test_donativo_y_voluntariado_no_relajan_si_no_ocurren(robot, monkeypatch):
    p = base(robot, monkeypatch)
    p.donar(0)
    assert p.mv()["estres"] == 90
    p.donar(20)
    assert p.mv()["estres"] == quedan(p) and p.j.stats["donado"] == 20
    p.mv()["estres"] = 90
    p.voluntariado()
    assert p.mv()["estres"] == quedan(p) and p.j.stats["voluntariado"] == 1
    p.mv()["estres"] = 90
    p.voluntariado()
    assert p.mv()["estres"] == 90


@pytest.mark.parametrize("buena", [False, True])
def test_oficio_real_solo_jornada_bien_hecha_y_no_repite_final(robot, monkeypatch, buena):
    p = base(robot, monkeypatch)
    o = OF.oficio("periodista")
    cuenta = dict(bien=3 if buena else 0, regular=0, mal=0 if buena else 3)
    p.sis.oficios._fin(o, cuenta)
    assert p.sis.oficios.registro(o)["jornadas"] == 1
    assert p.mv()["estres"] == (quedan(p) if buena else 90)
    p.mv()["estres"] = 90
    p.sis.oficios._fin(o, cuenta)
    assert p.mv()["estres"] == 90


def test_pescar_captura_real_y_no_basura_ni_tiron_temprano(robot, monkeypatch):
    p = base(robot, monkeypatch)
    p.datos = dict(p.datos, peces=[dict(nombre="sardina", valor=5, peso=10)])
    p.pesca = dict(fase="espera", muelle=True, agua="mar", mapa=p.mundo.id, x=p.j.x, y=p.j.y)
    p.tirar_pesca()
    assert p.mv()["estres"] == 90 and not p.j.pescado
    p.pesca = dict(fase="espera", t=.01, muelle=True, agua="mar", mapa=p.mundo.id, x=p.j.x, y=p.j.y)
    p.actualizar_pesca(.02)
    assert p.pesca["fase"] == "pica" and p.mv()["estres"] == 90
    p.tirar_pesca()
    assert len(p.j.pescado) == 1 and p.mv()["estres"] == quedan(p)
    p.mv()["estres"] = 90
    p.tirar_pesca()
    assert p.mv()["estres"] == 90
    p.datos = dict(p.datos, peces=[dict(nombre="nada", valor=0, peso=10)])
    p.pesca = dict(fase="pica", muelle=True, agua="mar", mapa=p.mundo.id, x=p.j.x, y=p.j.y)
    p.tirar_pesca()
    assert p.mv()["estres"] == 90


def test_cazar_pieza_y_no_cobrar_otra_sesion_al_volver(robot, monkeypatch):
    p = base(robot, monkeypatch)
    p.cambiar_mapa("villaseca", *p.pos())
    assert ocio.sacar_licencia(p, ocio.de(p, "licencias_ocio", "caza"))
    p.mv()["estres"] = 90
    t = _caza(robot, p, monkeypatch, "conejo")
    assert len(ocio.estado(p)["capturas"]) == 1 and p.mv()["estres"] <= quedan(p)
    p.mv()["estres"] = 90
    t.abandonar()
    assert p.mv()["estres"] == 90


def test_recoleccion_real_una_sola_vez_y_delito_se_conserva(robot, monkeypatch):
    p = base(robot, monkeypatch)
    p.mv()["actitud_delito"] = "disfruta"
    q = Persona("enemigo", p.j.x + 1, p.j.y, "Enemigo caído")
    p.personas.append(q)
    p.herir_por_otro(q, q.salud, None)
    p.mv()["estres"] = 90
    assert RC.recoger(p, q)
    assert p.j.objetos[RC.CARNE] == 1 and p.mv()["estres"] == quedan(p)
    p.mv()["estres"] = 90
    assert not RC.recoger(p, q) and p.mv()["estres"] == 90


@pytest.mark.parametrize("parado", [False, True])
def test_nado_real_proporcional_ni_inmovil_ni_bloqueado_y_guardado(robot, monkeypatch, parado):
    monkeypatch.setitem(MN.AJE.n, "baja_hora", 0)
    p, isla, _ = _isla(robot, estres="fuerte", vida_realista=False, suenos_noche=False)
    monkeypatch.setitem(MN.AJE.n, "baja_hora", 0)
    monkeypatch.setitem(MN.AJE.n, "crisis", 100)
    cx, cy, r = float(isla["x"]), float(isla["y"]), float(isla["r"])
    # Con aceleración, el primer tramo es de 2,125 mm. A 1 mm ya queda
    # bloqueado. A 1 cm todavía es posible nadar dos fotogramas reales.
    p.j.x, p.j.y = cx + r + .001, cy
    assert agua_libre.caer_al_agua(p, *p.pos())
    p.mv()["estres"] = 90
    p.aire = p.aguante = 100
    if parado:
        _poner(p, "velocidad_mundo")
        p.tru()["velocidad"] = 0
    robot.frames(2, dt=.05)
    assert p.mv()["estres"] == 90
    robot.tecla(pygame.K_x)
    xy = p.pos()
    robot.frames(3, mantener=(pygame.K_LEFT,), dt=.05)
    assert p.pos() == xy and p.mv()["estres"] == 90
    assert not getattr(p, "_marcha_fluida", None)
    robot.frames(4, mantener=(pygame.K_RIGHT,), dt=.05)
    assert p.j.x > xy[0] and p.mv()["estres"] < 90
    progreso = copy.deepcopy(C.cuerpo(p)["alivio_actividad"]["nadar"])
    assert progreso["minutos"] == pytest.approx(.2 * p.ritmo_reloj())
    assert progreso["alivio"] == pytest.approx(MN.AJE("terapia_alivio") * progreso["minutos"] / (60 * MN.AJE("terapia_horas")))
    anterior = p.mv()["estres"]
    p.nadar(0)
    assert p.mv()["estres"] == anterior
    d = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(d)
    assert C.cuerpo(robot.p)["alivio_actividad"]["nadar"] == progreso


@pytest.mark.parametrize("salir", [False, True])
def test_pelicula_casa_necesita_final_no_abrir_o_salir(robot, monkeypatch, salir):
    p = base(robot, monkeypatch)
    c = MP.pelicula(p, {"nombre": "Canal de prueba"}, VP.PROGRAMAS[0], None, False)
    assert p.mv()["estres"] == 90
    if salir:
        c.salir()
    else:
        c.acabar()
    assert p.mv()["estres"] == (90 if salir else quedan(p))
    p.mv()["estres"] = 90
    c.acabar()
    assert p.mv()["estres"] == 90


@pytest.mark.parametrize("salir", [False, True])
def test_ritual_perdido_terminado_relaja_pero_escape_no(robot, monkeypatch, salir):
    p = base(robot, monkeypatch)
    resultados = []
    t = rituales.PantallaOido(p, "Ritmo", "ritmo", lambda g, n: resultados.append((g, n)),
                              objetivo=2, aliviar=True)
    p.app.abrir(t)
    if salir:
        robot.tecla(pygame.K_ESCAPE)
    else:
        t.fase, t.t = "juego", .01
        t.actualizar(.1)
    assert resultados == [(False, 0)]
    assert p.mv()["estres"] == (90 if salir else quedan(p))
    p.mv()["estres"] = 90
    t.terminar(False)
    assert p.mv()["estres"] == 90


@pytest.mark.parametrize("completo", [False, True])
def test_faena_pagada_solo_relaja_jornal_completo_y_no_pago_parcial(robot, monkeypatch, completo):
    p = base(robot, monkeypatch)
    t = faenas.FaenaSacos(p, _campo(), _faena("sacos"))
    p.app.abrir(t)
    t.hechos = t.total if completo else 1
    dinero = p.j.dinero
    t.terminar("fin" if completo else "dejar")
    assert p.j.dinero > dinero
    assert p.mv()["estres"] == (quedan(p) if completo else 90)
    p.mv()["estres"] = 90
    t.terminar("fin")
    assert p.mv()["estres"] == 90


def test_buena_accion_entregada_no_resultado_adverso(robot, monkeypatch):
    p = base(robot, monkeypatch)
    p.hon_buena_resolver({}, {"prestigio": 2, "dinero": 0, "riesgo": 0, "dice": "Gracias"})
    assert p.mv()["estres"] == quedan(p) and p.j.stats["buenas_acciones"] == 1
    p.mv()["estres"] = 90
    p.hon_buena_resolver({}, {"prestigio": 2, "riesgo": 100, "mal": {"salud": -3}})
    assert p.mv()["estres"] == 90 and p.j.stats["buenas_acciones"] == 1


def test_salto_interrumpido_no_cuenta_como_sesion_completa(robot, monkeypatch):
    p = base(robot, monkeypatch)
    p.cfg["vida_realista"] = True
    C.estado(p)["muerte_pendiente"] = {"causa": "prueba de límite"}
    reloj = p.reloj
    r = A.pasar(p, 2)
    assert p.reloj == reloj and r is None
    assert A.terminar(p, r) == 0 and p.mv()["estres"] == 90


def test_amistad_aceptada_no_duplica_el_sonido_y_contacto_existente_no_premia(robot, monkeypatch):
    p = base(robot, monkeypatch)
    q = Persona("civil", p.j.x + 1, p.j.y, "Amigo")
    p.personas.append(q)
    f = charla.ficha(q)
    f["confianza"] = 50
    p.responder(q, "amistad")
    assert any(k["nombre"] == f["nombre"] for k in p.j.conocidos)
    assert p.mv()["estres"] == quedan(p)
    p.mv()["estres"] = 90
    p.responder(q, "amistad")
    assert p.mv()["estres"] == 90


@pytest.mark.parametrize("final", ["completa", "cancelada", "otro_cuerpo"])
def test_salida_familiar_captura_el_cuerpo_y_no_premia_cancelar_o_repetir(robot, monkeypatch, final):
    p = base(robot, monkeypatch)
    p.cfg["tener_hijos"] = True
    p.cfg["salidas_hijos"] = "tranquilas"
    _pareja(p)
    h = _hijo(p)
    plan = dict(id="paseo", nombre="Paseo", plan="paseo", horas=.5, carino=1, cuidado=1, desarrollo={})
    c = FV.salir(p, plan, [h])
    fin = c.pasos[-1][2]
    assert p.mv()["estres"] == 90
    if final == "cancelada":
        c.salir()
    elif final == "otro_cuerpo":
        C.cuerpo(p)["id"] += ":otra-vida"
    fin()
    assert p.mv()["estres"] == (quedan(p) if final == "completa" else 90)
    p.mv()["estres"] = 90
    fin()
    assert p.mv()["estres"] == 90


def test_familia_original_llamadas_visitas_y_favor_real_con_limites_nativos(robot, monkeypatch):
    p = base(robot, monkeypatch)
    fp = p.sis.familia_prota
    x = fp.miembros()[0]
    fp.llamar(x)
    assert p.mv()["estres"] == quedan(p)
    p.mv()["estres"] = 90
    fp.llamar(x)
    assert p.mv()["estres"] == 90
    fp.visitar(x)
    assert p.mv()["estres"] == quedan(p)
    p.mv()["estres"] = 90
    fp.visitar(x)
    assert p.mv()["estres"] == 90
    fp.st().favor = {"id": x["id"], "euros": 20}
    fp.menu()
    m = p.app.pila[-1]
    accion = next(o.accion for o in m.opciones if o.texto.startswith("Ayudar a "))
    dinero = p.j.dinero
    accion()
    assert p.j.dinero == dinero - 20 and p.mv()["estres"] == quedan(p)
    p.mv()["estres"] = 90
    accion()
    assert p.mv()["estres"] == 90


@pytest.mark.parametrize("parado", [False, True])
def test_bucear_ante_la_orilla_cuenta_solo_los_tramos_recorridos(robot, monkeypatch, parado):
    p, isla, _ = _isla(robot, estres="fuerte", vida_realista=False, suenos_noche=False,
                       movimiento_agua="brujula")
    monkeypatch.setitem(MN.AJE.n, "baja_hora", 0)
    monkeypatch.setitem(MN.AJE.n, "crisis", 100)
    p.j.x, p.j.y = float(isla["x"]) + float(isla["r"]) + .01, float(isla["y"])
    assert agua_libre.caer_al_agua(p, *p.pos())
    p.mv()["estres"] = 90
    p.aire = p.aguante = 100
    if parado:
        _poner(p, "velocidad_mundo")
        p.tru()["velocidad"] = 0
    robot.frames(2, dt=.05)
    robot.tecla(pygame.K_x)
    x = p.j.x
    robot.frames(2, mantener=(pygame.K_LEFT,), dt=.05)
    assert x - .01 < p.j.x < x
    assert p.mv()["estres"] < 90
    antes = p.pos(), p.mv()["estres"]
    robot.frames(3, mantener=(pygame.K_LEFT,), dt=.05)
    assert (p.pos(), p.mv()["estres"]) == antes
    assert not getattr(p, "_marcha_fluida", None)
    robot.frames(1, mantener=(pygame.K_RIGHT,), dt=.05)
    assert p.j.x > antes[0][0]
    assert p.mv()["estres"] < antes[1]
