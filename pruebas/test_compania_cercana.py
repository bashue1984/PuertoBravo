"""Una comida o un rato juntos conservan la identidad y el contexto de la conversación."""
import pygame
import pytest

from juego import ciclo_vida, combate_interiores as CI, conocidos_mas, convivencia, familia_cuidados, familia_origen
from juego import foro_183c, golpes, menus_charla, menus_familia, seleccion_robo
from juego.entidades import Persona
from juego.menus import Menu, Opcion
from pruebas.ayudas import elegir
from pruebas.test_182_vida_protagonista import _partida as protagonistas
from pruebas.test_183_familia_peligro import _partida as familia, _pareja, _hijo
from pruebas.test_187_banda_viva import _p as banda
from pruebas.test_226_marli_curandera import _p as marli, _entrar
from pruebas.test_180_vehiculos import _coche
from pruebas.test_calle_cielo import _con_lucia
from pruebas.test_familia_afecto import padres
from pruebas.test_hablar_vehiculos import _calle, _otro, _subir
from pruebas.test_pactos_penal import escena as penal
from pruebas.test_rondas_cabildo import _armar
from pruebas.test_tiempo_juntos import detener
from test_infancia_integracion import nueva
from test_infancia_familia_adulta import terminar_familia


def acciones(p):
    m = p.app.pila[-1]
    assert m is not p
    filas = []
    for prefijo in ("Comer con ", "Pasar tiempo con "):
        opciones = [o for o in m.opciones if o.texto.startswith(prefijo)]
        assert len(opciones) == 1, [o.texto for o in m.opciones]
        assert opciones[0].ayuda
        filas.append(opciones[0])
    return filas


def persona(p):
    q = Persona("civil", *p.pos(), "Rosa")
    p.personas.append(q)
    return q


@pytest.mark.parametrize("via", ["calle", "conductor", "pasajero", "otro_coche", "ventanilla"])
def test_j_comparte_con_la_persona_elegida_sin_sacarla_del_vehiculo(robot, via):
    p = _calle(robot)
    detener(p)
    p.cfg["vida_realista"] = True
    mio = _coche(robot, p) if via in ("pasajero", "otro_coche", "ventanilla") else None
    if via == "conductor":
        v = _otro(p)
    elif via in ("calle", "ventanilla"):
        q = persona(p)
    else:
        v = mio if via == "pasajero" else _otro(p)
        q = _subir(v, "Rosa")
        seleccion_robo.anotar(p, q, "tab")
    if via in ("otro_coche", "ventanilla"):
        robot.tecla(pygame.K_p, pygame.KMOD_SHIFT)
    robot.tecla(pygame.K_j)
    if via == "conductor":
        q = v.conductor
    comer, rato = acciones(p)
    antes = p.dia, p.reloj, p.j.dinero, p.j.stats.get("charlas")
    q.hambre = p.j.hambre = 60.
    q.ficha["confianza"] = 80
    elegir(robot, comer.texto)
    assert q.ficha["confianza"] == 90 and p.j.hambre < 60 and q.hambre < 60
    elegir(robot, rato.texto)
    assert q.ficha["confianza"] == 100
    q.ficha["confianza"] = 110
    elegir(robot, rato.texto)
    assert q.ficha["confianza"] == 110
    assert antes == (p.dia, p.reloj, p.j.dinero, p.j.stats.get("charlas"))
    assert p.j.veh is mio and p.sis.nucleo.acepta(q)
    if via in ("otro_coche", "conductor", "pasajero"):
        assert q in v.pasajeros and q.veh is v


@pytest.mark.parametrize("cambio", ["lejos", "otra_persona", "herido", "hostil", "despedido", "ventanilla"])
def test_no_comparte_si_cambia_la_conversacion(robot, cambio):
    p = _calle(robot)
    if cambio == "ventanilla":
        v = _otro(p)
        q = _subir(v, "Rosa")
    else:
        q = persona(p)
    robot.tecla(pygame.K_j)
    comer, rato = acciones(p)
    antes = p.reloj, p.j.hambre, q.ficha["confianza"]
    if cambio == "lejos":
        p.j.x += 100
    elif cambio == "otra_persona":
        p.personas.remove(q)
        persona(p)
    elif cambio == "herido":
        q.salud = 0
    elif cambio == "hostil":
        q.hostil = True
    elif cambio == "despedido":
        robot.tecla(pygame.K_ESCAPE)
    else:
        v.pasajeros.remove(q)
    comer.accion()
    rato.accion()
    assert antes == (p.reloj, p.j.hambre, q.ficha["confianza"])


def test_j_social_suma_a_la_ficha_de_la_misma_persona(robot, datos_de_serie):
    p, q, r, gc = _con_lucia(robot)
    detener(p)
    robot.tecla(pygame.K_j)
    comer, rato = acciones(p)
    elegir(robot, rato.texto)
    assert r["afinidad"] == 40
    elegir(robot, "Abrir su ficha de Vida social")
    comer, rato = acciones(p)
    elegir(robot, comer.texto)
    assert r["afinidad"] == 50


def test_j_conocido_no_gasta_el_saludo_y_consume_tiempo_normal(robot):
    p = _calle(robot)
    q = persona(p)
    k = {"nombre": "Paco", "genero": "h", "edad": 50, "oficio": "fontanero", "caracter": "seco",
         "mapa": p.mundo.id, "dia": 1, "ultimo": 0}
    p.j.conocidos.append(k)
    p.sis.gente_conocida.poner(q, "c:Paco", "conocido", k)
    robot.tecla(pygame.K_j)
    comer, rato = acciones(p)
    reloj = p.reloj
    elegir(robot, rato.texto)
    assert k["amistad"] == 10 and p.reloj == reloj + 15 and not q.conocido["saludado"]


def test_j_familia_en_recinto_no_suma_a_otro_pariente_ni_fuera_de_escena(robot):
    p = nueva(robot)
    terminar_familia(p)
    detener(p)
    madre, padre = padres(p)
    q = next(q for q, f in p._familia_actores.items() if f is madre)
    assert CI.abrir(p, p.lugares[madre["lugar"]])
    escena = p.app.pila[-1]
    escena.posiciones[q] = escena.xy
    madre["afecto"], padre["afecto"] = 30, 20
    with escena.contexto():
        familia_cuidados.menu_persona(p, q)
    comer, rato = acciones(p)
    elegir(robot, rato.texto)
    assert madre["afecto"] == 40 and padre["afecto"] == 20
    assert not hasattr(q, "_interior_pos_original")
    escena.gente.remove(q)
    comer.accion()
    assert madre["afecto"] == 40 and padre["afecto"] == 20


def test_visita_familiar_con_residente_de_esa_casa(robot):
    p = nueva(robot)
    terminar_familia(p)
    detener(p)
    madre, padre = padres(p)
    casa = p.lugares[madre["lugar"]]
    p.j.x, p.j.y = casa.x, casa.y
    ops = familia_origen.opciones_hogar(p, casa, familia_cuidados.menu_persona)
    p.app.abrir(Menu(p.app, casa.nombre, ops))
    madre["afecto"] = 30
    elegir(robot, familia_origen.estado(p, {"familia_id": madre["id"]}))
    comer, rato = acciones(p)
    elegir(robot, comer.texto)
    assert madre["afecto"] == 40
    p.j.x += 80
    rato.accion()
    assert madre["afecto"] == 40


def test_guardia_desde_lista_sin_modo_adulto(robot):
    p, s, g, otro, i = penal(robot)
    p.cfg["adultos"] = p.cfg["pareja_familiar"] = False
    detener(p)
    s.lista_modulo()
    elegir(robot, next(o.texto for o in p.app.pila[-1].opciones if g.nombre in o.texto))
    comer, rato = acciones(p)
    elegir(robot, comer.texto)
    assert p.jus_confianza(g.prision_id) == 10


def test_cabana_de_marli_solo_durante_visita(robot):
    p = marli(robot, voces_grabadas=False)
    detener(p)
    _entrar(robot, p)
    st = p.j.marli
    antes = st.amistad
    comer, rato = acciones(p)
    elegir(robot, rato.texto)
    assert st.amistad == antes + 10
    p.j.x += 200
    comer.accion()
    assert st.amistad == antes + 10


@pytest.mark.parametrize("ficha", [False, True])
def test_contacto_en_persona_sin_invitar_a_distancia(robot, ficha):
    p = _calle(robot)
    detener(p)
    q = persona(p)
    k = {"nombre": "Paco", "genero": "h", "edad": 50, "oficio": "fontanero", "caracter": "seco",
         "mapa": p.mundo.id, "dia": 1, "ultimo": 0}
    p.j.conocidos.append(k)
    p.sis.gente_conocida.poner(q, "c:Paco", "conocido", k)
    if ficha:
        conocidos_mas.menu(p, k)
    else:
        menus_charla.conocidos(p)
    comer, rato = acciones(p)
    elegir(robot, comer.texto)
    assert k["amistad"] == 10
    p.j.x += 30
    rato.accion()
    p.app.pila[-1].refrescar(False)
    assert k["amistad"] == 10 and not any(o.texto == rato.texto for o in p.app.pila[-1].opciones)


def test_hijo_en_casa_sin_gastar_los_momentos(robot):
    p = familia(robot)
    detener(p)
    _pareja(p)
    h = _hijo(p)
    l = p.fam_casa(h)
    p.j.x, p.j.y = l.x, l.y
    h["carino"] = 25
    menus_familia.menu_hijo(p, h, l)
    comer, rato = acciones(p)
    elegir(robot, rato.texto)
    assert h["carino"] == 35
    p.j.x += 30
    comer.accion()
    assert h["carino"] == 35


@pytest.mark.parametrize("ruta", ["casa", "viaje"])
def test_pareja_cerca_por_otra_via(robot, ruta):
    p = familia(robot, adultos=True, horarios="apagado")
    detener(p)
    pers, pid, r = _pareja(p)
    p.reloj = 21 * 60
    if ruta == "casa":
        l = p.lugares[p.j.convive_casa]
        p.j.x, p.j.y = l.x, l.y
        convivencia.opciones_casa(p, l, Menu, Opcion)[0].accion()
    else:
        p.acompanante = {"pid": pid, "nombre": pers["nombre"]}
        foro_183c.menu_viaje(p)
    comer, rato = acciones(p)
    elegir(robot, rato.texto)
    assert r["afinidad"] == 100


def test_j_patrulla_no_resuelve_el_caso(robot):
    p, d, r = _armar(robot)
    detener(p)
    q = r.agente(d, "inquisicion")
    p.j.x, p.j.y = q.x, q.y
    robot.tecla(pygame.K_j)
    comer, rato = acciones(p)
    elegir(robot, rato.texto)
    assert q.ficha["confianza"] >= 10 and not d["rondas"]["inquisicion"]["vista"]


def test_j_otro_protagonista(robot):
    p = protagonistas(robot)
    detener(p)
    o, _ = p.vp_crear("alex", "m")
    l, x, y, mapa = p.vp_donde_esta(o)
    if mapa != p.mundo.id:
        p.cambiar_mapa(mapa, x, y)
    p.j.x, p.j.y = x + 3, y
    p._vp_t = 0
    p.actualizar_vida_prot(.1)
    q = p._vp_npcs[o["id"]]
    p.j.x, p.j.y = q.x + 1, q.y
    robot.tecla(pygame.K_j)
    comer, rato = acciones(p)
    elegir(robot, rato.texto)
    assert o["confianza"] == 10


@pytest.mark.parametrize("ficha", [False, True])
def test_miembro_de_la_banda_a_tu_lado(robot, ficha):
    p = banda(robot)
    detener(p)
    f = p.banda_fichas()[0]
    q = Persona("aliado", *p.pos(), f["n"])
    q.de_banda, q.bid = True, f["id"]
    p.personas = [q]
    f["lealtad"] = 50
    if ficha:
        golpes.menu_miembro(p, f)
    else:
        robot.tecla(pygame.K_j)
    comer, rato = acciones(p)
    elegir(robot, rato.texto)
    assert f["lealtad"] == 60


def test_aliado_que_viaja_en_el_coche_sin_bajar_la_ventanilla(robot):
    p = banda(robot)
    detener(p)
    v = _coche(robot, p)
    f = p.banda_fichas()[0]
    q = Persona("aliado", *p.pos(), f["n"])
    q.de_banda, q.bid = True, f["id"]
    p.personas = [q]
    f["lealtad"] = 50
    assert q in foro_183c.aliados_contigo(p)
    p.sis.arsenal.menu_uno(q)
    comer, rato = acciones(p)
    elegir(robot, rato.texto)
    assert f["lealtad"] == 60 and p.j.veh is v
    q.espera = q.x, q.y
    comer.accion()
    assert f["lealtad"] == 60


def test_contacto_recien_anotado_conserva_el_mismo_cuerpo(robot):
    p = _calle(robot)
    detener(p)
    q = persona(p)
    c = ciclo_vida.cuerpo(p, q)
    robot.tecla(pygame.K_j)
    q.ficha["confianza"] = 50
    elegir(robot, "Pedirle el número y ser amigos")
    k = p.j.conocidos[-1]
    assert k["vida_id"] == c["id"]
    robot.tecla(pygame.K_ESCAPE)
    menus_charla.conocidos(p)
    comer, rato = acciones(p)
    elegir(robot, rato.texto)
    assert k["amistad"] == 10
    p.personas.remove(q)
    q2 = persona(p)
    q2.ficha = q.ficha.copy()
    comer.accion()
    assert k["amistad"] == 10
