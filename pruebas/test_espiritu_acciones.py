"""Permisos reales de menús, recogida, viaje y poderes del espíritu."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, espiritu_estado as E, espiritu_acciones as A
from juego import espiritu_guardas as G, estres_personas as EP
from juego import combate_interiores as CI, menus_juego as MJ
from juego.entidades import Objeto, Persona, Vehiculo
from juego.menus import Menu, Opcion, Dialogo, EntradaTexto
from pruebas.test_182_trucos import _partida, _poner, _enemigo


def preparar(robot, poderes=False):
    p = _partida(robot, vida_realista=False)
    p.mision = p.trabajo = None
    p.app.pila[:] = [p]
    C.cuerpo(p)["edad_dias"] = 25 * C.ANIO
    assert p.sis.espiritu.desbloquear_1929()
    assert p.sis.espiritu.entrar()
    if poderes:
        _poner(p, "espiritu_poderes")
    assert E.en_espiritu(p)
    return p


def pulsar(p, tecla, mod=0):
    p.tecla(pygame.event.Event(pygame.KEYDOWN, key=tecla, mod=mod, unicode=""))


@pytest.mark.parametrize("tipo", ["dinero", "placa_policia", "casete", "valor"])
def test_observador_no_recoge_objetos_ni_activa_los_premios(robot, tipo):
    p = preparar(robot)
    objeto = Objeto(tipo, "Prueba física", *p.pos())
    objeto.valor, objeto.tag = 500, "prueba_espiritu"
    p.objetos.append(objeto)
    antes = p.j.dinero, tuple(p.j.casetes)
    p.recoger(objeto)
    assert objeto in p.objetos and not getattr(objeto, "recogido", False)
    assert (p.j.dinero, tuple(p.j.casetes)) == antes
    assert not p.pagar(1)


def test_recogida_fisica_y_poderes_conservan_la_accion_nativa(robot):
    p = preparar(robot, True)
    objeto = Objeto("dinero", "Monedas", *p.pos())
    objeto.valor = 73
    p.objetos.append(objeto)
    antes = p.j.dinero
    p.recoger(objeto)
    assert p.j.dinero == antes + 73 and objeto.recogido and objeto not in p.objetos
    assert p.sis.espiritu.reencarnar()
    otro = Objeto("dinero", "Monedas", *p.pos())
    otro.valor = 17
    p.objetos.append(otro)
    antes = p.j.dinero
    p.recoger(otro)
    assert p.j.dinero == antes + 17


@pytest.mark.parametrize("superficie", ["menu", "dialogo", "entrada", "ajuste"])
def test_callbacks_fisicos_guardados_se_revalidan(robot, superficie):
    p = _partida(robot)
    p.mision = p.trabajo = None
    C.cuerpo(p)["edad_dias"] = 25 * C.ANIO
    antes = p.j.dinero
    if superficie == "menu":
        pantalla = Menu(p.app, "Compra", [Opcion("Premio", lambda: p.dar_dinero(100))])
        accion = pantalla.opciones[0].accion
    elif superficie == "ajuste":
        pantalla = Menu(p.app, "Compra", [Opcion("Premio", ajuste=lambda n: p.dar_dinero(n))])
        accion = lambda: pantalla.opciones[0].ajuste(100)
    elif superficie == "dialogo":
        pantalla = Dialogo(p.app, [("", "Fin")], al_terminar=lambda: p.dar_dinero(100))
        accion = pantalla.al_terminar
    else:
        pantalla = EntradaTexto(p.app, "Importe", lambda texto: p.dar_dinero(int(texto)))
        accion = lambda: pantalla.al_aceptar("100")
    p.sis.espiritu.desbloquear_1929()
    assert p.sis.espiritu.entrar()
    accion()
    assert p.j.dinero == antes
    _poner(p, "espiritu_poderes")
    accion()
    assert p.j.dinero == antes + 100


def test_lectura_explicita_y_cierre_funcionan_sin_permitir_compra(robot):
    p = preparar(robot)
    menu = Menu(p.app, "Informe", [Opcion("Estado", p.estado)], espiritu=True)
    p.app.abrir(menu)
    menu.opciones[0].accion()
    assert "Como espíritu observador" not in robot.dicho()
    menu.opciones[-1].accion()
    assert menu not in p.app.pila
    G.permitir(p.app, MJ.pausa, p)
    pausa = p.app.pila[-1]
    assert isinstance(pausa, Menu) and pausa.espiritu
    antes = p.j.dinero
    Menu(p.app, "Compra", [Opcion("Pagar", lambda: p.pagar(1))]).opciones[0].accion()
    assert p.j.dinero == antes


def test_callback_de_otro_cuerpo_no_actua_despues_de_reencarnar(robot):
    p = preparar(robot, True)
    menu = Menu(p.app, "Premio pendiente", [Opcion("Premio", lambda: p.dar_dinero(101))])
    accion = menu.opciones[0].accion
    assert p.sis.espiritu.reencarnar()
    antes = p.j.dinero
    accion()
    assert p.j.dinero == antes


def test_flechas_viajan_sin_pared_agua_necesidades_ni_premios(robot):
    p = preparar(robot)
    p.cfg["movimiento"] = "brujula"
    pared = next((x, y) for x in range(20, int(p.mundo.ancho) - 20, 5)
                 for y in range(20, int(p.mundo.alto) - 20, 5) if not p.mundo.transitable(x, y))
    p.j.x, p.j.y = pared
    antes = p.j.x, p.j.y
    p.app.teclas.add(pygame.K_RIGHT)
    for _ in range(20):
        assert p.sis.espiritu_acciones.mover(.05)
    assert p.j.x > antes[0] + 7 and p.j.y == antes[1]
    assert not p.j.veh and not p.caida
    pulsar(p, pygame.K_SPACE)
    pulsar(p, pygame.K_e)
    assert "Como espíritu observador" in robot.dicho()


def test_entrar_desde_aeronave_conserva_vehiculo_y_cancela_callback(robot):
    p = _partida(robot)
    p.mision = p.trabajo = None
    C.cuerpo(p)["edad_dias"] = 25 * C.ANIO
    modelo = next(v for v in p.datos["vehiculos"] if v.get("vuela"))
    v = Vehiculo(modelo, *p.pos())
    p.vehiculos.append(v)
    p._subir(v, False, callar=True)
    v.alt, v.fase, v.volando = 120, "vuelo", True
    antes = p.j.dinero
    p.app.abrir(Menu(p.app, "Pendiente", [], al_cerrar=lambda: p.dar_dinero(500)))
    p.sis.espiritu.desbloquear_1929()
    assert p.sis.espiritu.entrar()
    assert p.j.veh is None and v in p.vehiculos and not v.muerto
    assert v.alt == 120 and v.fase == "vuelo" and v.volando
    assert p.pos() == (v.x, v.y) and p.j.dinero == antes
    p._subir(v, False, callar=True)
    assert p.j.veh is None


def test_observar_interior_real_sin_abrir_comercio(robot):
    p = preparar(robot)
    l = next(l for l in p.mundo.lugares.values() if CI.es_edificio(l))
    p.j.x, p.j.y = l.x, l.y
    assert p.sis.espiritu_acciones.inspeccionar(l)
    menu = p.app.pila[-1]
    assert menu.espiritu
    assert p.sis.espiritu_acciones.entrar(l)
    escena = p.app.pila[-1]
    assert isinstance(escena, CI.Escena)
    escena.actualizar(.05)
    escena.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0))
    assert p._combate_interior is None and p.mundo.id == l.mapa


def test_viaje_nativo_no_compra_pasaje_ni_cambia_epoca(robot):
    p = preparar(robot)
    antes, origen = p.j.dinero, p.mundo
    p.sis.espiritu_acciones.menu_viaje()
    menu = p.app.pila[-1]
    assert len(menu.opciones) > 1
    menu.opciones[0].accion()
    assert p.mundo is not origen
    assert getattr(p.mundo, "epoca", None) == getattr(origen, "epoca", None)
    assert p.j.dinero == antes and E.en_espiritu(p)


def test_poderes_aterrorizan_policia_y_alientan_ayudantes_sin_repetir(robot):
    p = preparar(robot, True)
    x, y = p.pos()
    policia = Persona("policia", x + 1, y, "Agente")
    ayuda = Persona("civil", x + 2, y, "Voluntaria")
    ayuda.ficha = {"oficio": "voluntario"}
    p.personas.extend([policia, ayuda])
    EP.estado(p, ayuda)["estres"] = 60
    for _ in range(25):
        p.sis.espiritu_acciones.actualizar(.05)
    assert policia.estado == "huye" and policia.t_estado > 0 and not policia.muerto
    assert EP.estado(p, ayuda)["estres"] == 35
    for _ in range(25):
        p.sis.espiritu_acciones.actualizar(.05)
    assert EP.estado(p, ayuda)["estres"] == 35
    assert robot.dicho().count("recobra la esperanza") == 1


def test_terror_mata_solo_enemigos_adultos_con_el_permiso_actual(robot):
    p = preparar(robot, True)
    x, y = p.pos()
    enemigo = _enemigo(p, x + 1, y)
    menor = _enemigo(p, x + 2, y)
    C.cuerpo(p, menor)["edad_dias"] = 12 * C.ANIO
    aliado = Persona("aliado", x + 3, y)
    aliado.hostil = True
    p.personas.append(aliado)
    for _ in range(100):
        p.sis.espiritu_acciones.actualizar(.05)
    assert enemigo.muerto and not menor.muerto and not aliado.muerto
    bajas = copy.deepcopy(p.j.stats)
    for _ in range(30):
        p.sis.espiritu_acciones.actualizar(.05)
    assert p.j.stats == bajas
    nuevo = _enemigo(p, x + 1, y)
    p.cfg["permitir_trucos"] = False
    for _ in range(100):
        p.sis.espiritu_acciones.actualizar(.05)
    assert not nuevo.muerto
