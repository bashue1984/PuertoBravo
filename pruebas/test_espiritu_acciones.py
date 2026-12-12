"""Permisos reales de menús, recogida, viaje y poderes del espíritu."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, espiritu_estado as E, espiritu_acciones as A
from juego import espiritu_guardas as G, estres_personas as EP
from juego import combate_interiores as CI, menus_juego as MJ
from juego import menus_trucos as MT, trucos as T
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


def test_movil_observador_confirma_reencarnacion_y_rechaza_callback_viejo(robot):
    p = preparar(robot)
    cuerpo = C.cuerpo(p)["id"]
    MJ.movil(p)
    telefono = p.app.pila[-1]
    assert telefono.espiritu and "Móvil del espíritu" in telefono.titulo
    viejo = telefono.opciones[0].accion
    viejo()
    menu = p.app.pila[-1]
    next(o for o in menu.opciones if o.texto == "Reencarnar").accion()
    confirmacion = p.app.pila[-1]
    assert C.cuerpo(p)["id"] == cuerpo and E.observador(p)
    confirmacion.opciones[1].accion()
    assert C.cuerpo(p)["id"] == cuerpo and E.observador(p)
    next(o for o in menu.opciones if o.texto == "Reencarnar").accion()
    p.app.pila[-1].opciones[0].accion()
    assert C.cuerpo(p)["id"] != cuerpo and not E.en_espiritu(p)
    pila = tuple(p.app.pila)
    viejo()
    assert tuple(p.app.pila) == pila


def test_necesidades_previas_no_danan_ni_frenan_al_espiritu(robot):
    p = preparar(robot)
    p.cfg["hambre"] = p.cfg["sed"] = p.cfg["sueno"] = True
    p.j.hambre = p.j.sed = p.j.sueno = 100
    antes = p.j.salud, p.j.hambre, p.j.sed, p.j.sueno
    p.pasar_necesidades(1000)
    assert (p.j.salud, p.j.hambre, p.j.sed, p.j.sueno) == antes
    assert p.mod_necesidades() == p.mod_punteria_necesidades() == 1


def test_templo_nativo_da_esperanza_al_sacerdote_sin_cobrar(robot):
    p = preparar(robot, True)
    iglesia = A.iglesias.IGLESIAS[0]
    l = p.lug(iglesia["lugar"])
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    p.reloj = (iglesia["abre"] + 1) * 60
    antes = p.j.dinero
    for _ in range(25):
        p.sis.espiritu_acciones.actualizar(.05)
    assert iglesia["cura"] in robot.dicho() and "presencia bondadosa" in robot.dicho()
    assert p.j.dinero == antes


def test_truco_fisico_directo_requiere_poderes_en_espiritu(robot):
    p = preparar(robot)
    antes = p.j.dinero
    p.truco_hacer("dar_dinero")
    assert p.j.dinero == antes
    _poner(p, "espiritu_poderes")
    p.truco_hacer("dar_dinero")
    assert p.j.dinero > antes


def test_mundo_y_npc_siguen_avanzando_mientras_el_espiritu_observa(robot):
    p = preparar(robot)
    x, y = p.pos()
    civil = Persona("civil", x + 10, y, "Paseante")
    p.personas.append(civil)
    antes, reloj = civil.t_estado, p.reloj
    robot.frames(10)
    assert p.reloj > reloj and E.observador(p) and not civil.muerto
    assert p.t > 0


def test_observador_no_ataca_pero_los_npc_conservan_su_combate(robot):
    p = preparar(robot)
    enemigo = _enemigo(p, p.j.x + 1, p.j.y)
    p.objetivo = enemigo
    p.atacar()
    p.danar_persona(enemigo, 1000)
    assert enemigo.salud == 60 and not enemigo.muerto
    otro = Persona("enemigo", p.j.x + 2, p.j.y)
    p.personas.append(otro)
    p.herir_por_otro(enemigo, 1000, otro)
    assert enemigo.muerto


def test_tienda_y_proveedor_no_se_atracan_como_observador(robot):
    p = preparar(robot)
    local = next(l for l in p.mundo.lugares.values() if l.tipo == "tienda")
    dinero, atracadas = p.j.dinero, copy.deepcopy(p.atracadas)
    assert not p.atracar_local(local)
    assert not p.asaltar_proveedor(local)
    assert p.j.dinero == dinero and p.atracadas == atracadas


def test_menu_fisico_explicito_no_hereda_permiso_de_opciones(robot):
    p = preparar(robot)
    antes = p.j.dinero
    menu = G.permitir(p.app, Menu, p.app, "Acciones físicas",
                     [Opcion("Premio", lambda: p.dar_dinero(77))], espiritu=False)
    assert not menu.espiritu
    menu.opciones[0].accion()
    assert p.j.dinero == antes
    permitida = G.proteger(p.app, lambda: p.dar_dinero(77), lectura=True)
    denegada = G.proteger(p.app, permitida, lectura=False)
    denegada()
    assert p.j.dinero == antes


def test_dano_vehiculo_ignora_al_observador_pero_no_a_los_npc(robot):
    p = preparar(robot)
    modelo = next(v for v in p.datos["vehiculos"] if not v.get("vuela") and not v.get("barco"))
    v = Vehiculo(modelo, p.j.x + 10, p.j.y)
    p.vehiculos.append(v)
    antes = v.salud
    p.danar_vehiculo(v, 10, arma_jugador=True)
    p.danar_vehiculo(v, 10)
    assert v.salud == antes
    q = Persona("enemigo", p.j.x + 2, p.j.y)
    p.personas.append(q)
    p.danar_vehiculo(v, 10, responsable=False, autor=q)
    assert v.salud < antes


@pytest.mark.parametrize("ident", ["dar_arma", "estadisticas", "fondos_ayuntamiento"])
def test_submenu_fisico_de_trucos_no_hereda_lectura_de_opciones(robot, ident):
    p = preparar(robot)
    definicion = T.POR_ID[ident]
    opcion = MT.opcion_truco(p, definicion)
    menu = G.permitir(p.app, Menu, p.app, "Trucos", [opcion])
    p.app.abrir(menu)
    opcion.accion()
    assert p.app.pila[-1] is menu and "Como espíritu observador" in robot.dicho()
    _poner(p, "espiritu_poderes")
    opcion.accion()
    fisico = p.app.pila[-1]
    assert fisico is not menu and not fisico.espiritu
    p.truco_alternar("espiritu_poderes")
    antes = copy.deepcopy(p.j.a_dict())
    for fila in fisico.opciones[:-1]:
        if fila.accion:
            fila.accion()
        if fila.ajuste:
            fila.ajuste(1)
    assert p.j.a_dict() == antes


def test_interruptor_y_categorias_siguen_disponibles_desde_opciones(robot):
    p = preparar(robot)
    opcion = MT.opcion_truco(p, T.POR_ID["espiritu_poderes"])
    menu = G.permitir(p.app, Menu, p.app, "Trucos", [opcion])
    p.app.abrir(menu)
    opcion.accion()
    assert p.truco("espiritu_poderes")
    opcion.accion()
    assert E.observador(p)
    categoria = MT.opcion_truco(p, T.POR_ID["elegir_categoria_objetivo"])
    G.permitir(p.app, Menu, p.app, "Configuración", [categoria])
    categoria.accion()
    eleccion = p.app.pila[-1]
    assert eleccion.espiritu
    eleccion.opciones[0].accion()
    assert eleccion not in p.app.pila


def test_mision_nativa_no_empieza_ni_paga_mientras_solo_observas(robot):
    p = preparar(robot)
    mision = p.misiones_disponibles()[0]
    p.iniciar_mision(mision)
    assert p.mision is None
    assert p.sis.espiritu.reencarnar()
    p.iniciar_mision(mision)
    ms = p.mision
    assert ms is not None
    assert p.sis.espiritu.entrar()
    eventos = []
    p.eventos.escuchar("mision_completada", lambda ident: eventos.append(ident))
    antes = p.j.dinero, tuple(p.completadas), ms["paso"]
    p.actualizar_mision(60)
    p._completar_mision()
    assert p.mision is ms
    assert (p.j.dinero, tuple(p.completadas), ms["paso"]) == antes and eventos == []
    assert p.sis.espiritu.reencarnar()
    p._completar_mision()
    assert eventos == [mision["id"]]
    p.iniciar_mision(mision, repeticion=True)
    p._completar_mision()
    assert eventos == [mision["id"]]
