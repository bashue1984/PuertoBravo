"""Atajo histórico, referencias reales de misión y filtros normales independientes."""
import copy

import pygame
import pytest

from juego import cifrado, objetivos_mision as Q, trucos as T
from juego.entidades import Objeto, Persona
from juego.menus import Menu
from pruebas.test_182_trucos import _partida, _poner, _enemigo
from pruebas.test_cheats_misiones_captura import _inicio


@pytest.mark.parametrize("reasignada", [False, True])
def test_shift_q_abre_menu_actual_guarda_categoria_y_q_no_abre_menu(robot, tmp_path, reasignada):
    p = _partida(robot)
    assert not p.truco_guardado("categorias_objetivo")
    _poner(p, "categorias_objetivo")
    if reasignada:
        p.cfg["teclas"] = {str(pygame.K_q): pygame.K_F6}
    tecla = pygame.K_F6 if reasignada else pygame.K_q
    robot.tecla(tecla, pygame.KMOD_SHIFT)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and m.titulo == "Qué recorre la Q"
    assert all(o.ayuda for o in m.opciones)
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith("vehículos"))
    robot.tecla(pygame.K_RETURN)
    assert robot.app.pila[-1] is p and p.tru()["cat_objetivo"] == "vehiculos"
    path = tmp_path / "categoria.pbs"
    cifrado.escribir_json(str(path), p.a_dict(), cifrado=True)
    robot.app.empezar_partida(cifrado.leer_json(str(path)))
    p = robot.p
    assert p.truco("categorias_objetivo") and p.tru()["cat_objetivo"] == "vehiculos"
    v = p.crear_vehiculo("sedan", *p.pos(), 0, "aparcado")
    p.objetivo = None
    robot.tecla(tecla)
    assert robot.app.pila[-1] is p and p.objetivo is v


@pytest.mark.parametrize("bloqueo", ["opcion", "maestro", "red"])
def test_shift_q_sin_opcion_local_conserva_fijar_cualquiera(robot, bloqueo):
    p = _partida(robot)
    if bloqueo != "opcion":
        _poner(p, "categorias_objetivo")
    p.tru()["cat_objetivo"] = "enemigos"
    if bloqueo == "maestro":
        p.cfg["permitir_trucos"] = False
    q = Persona("civil", p.j.x + 2, p.j.y, "Vecina")
    p.personas.append(q)
    if bloqueo == "red":
        p.app.enlace = object()
    try:
        robot.tecla(pygame.K_q, pygame.KMOD_SHIFT)
        assert robot.app.pila[-1] is p and p.objetivo is q
        assert p.tru()["cat_objetivo"] == "enemigos"
    finally:
        p.app.enlace = None


@pytest.mark.parametrize("categoria", [None, *T.CATEGORIAS_OBJETIVO, "maestro_apagado"])
def test_q_incluye_objetivo_real_lejano_en_cada_filtro_sin_dar_alcance_al_arma(robot, categoria):
    p, ms, v, tripulante = _inicio(robot)
    if categoria is not None:
        _poner(p, "categorias_objetivo")
        p.tru()["cat_objetivo"] = "objetos" if categoria == "maestro_apagado" else categoria
    if categoria == "maestro_apagado":
        p.cfg["permitir_trucos"] = False
    p.j.x, p.j.y = v.x + 600, v.y
    p.objetos.clear()
    p.objetivo = None
    robot.tecla(pygame.K_q)
    assert p.objetivo is v and v.dist(*p.pos()) > 500
    p.actualizar_combate(.02)
    assert p.objetivo is v  # ordinary 260-metre expiry must not undo Q
    p.dar_arma("pistola", 20)
    p.j.arma, p.j.t_ataque = "pistola", 0
    salud = v.salud
    assert p.dist_tiro(v, *p.pos()) > p.arma()["alcance"] and not p.truco("alcance_mapa")
    p.atacar()
    assert v.salud == salud and not v.muerto and ms["paso"] == 1


def test_objetos_y_mision_comparten_ciclo_sin_poner_objeto_en_combate(robot):
    p, ms, v, q = _inicio(robot)
    _poner(p, "categorias_objetivo")
    p.tru()["cat_objetivo"] = "objetos"
    p.objetos.clear()
    p.j.x, p.j.y = v.x + 300, v.y
    o = Objeto("dinero", "Cartera de prueba", p.j.x + 2, p.j.y)
    p.objetos.append(o)
    antes = p.j.dinero
    p.objetivo = None
    robot.tecla(pygame.K_q)
    assert p.objetivo is None and p.gps["nombre"] == o.nombre and o in p.objetos
    robot.tecla(pygame.K_q)
    assert p.objetivo is v
    robot.tecla(pygame.K_q)
    assert p.objetivo is None and p.gps["nombre"] == o.nombre
    assert p.j.dinero == antes and not getattr(o, "recogido", False)


def test_objeto_real_de_paso_recoger_se_selecciona_con_filtro_enemigos_sin_recogerlo(robot):
    p, ms, v, q = _inicio(robot)
    p.explotar(v)
    p.actualizar_mision(.01)
    o = ms["objeto"]
    assert ms["def"]["pasos"][ms["paso"]]["tipo"] == "recoger" and o in p.objetos
    p.personas.clear()
    p.j.x, p.j.y = o.x + 400, o.y
    p.objetivo = None
    robot.tecla(pygame.K_q)
    assert p.objetivo is None and p.gps["nombre"] == o.nombre and o in p.objetos
    assert not ms["recogido"] and ms["paso"] == 2


def test_fuera_de_mision_conserva_filtros_amigo_rango_y_categoria(robot):
    p = _partida(robot)
    x, y = p.pos()
    enemigo = _enemigo(p, x + 4, y)
    lejano = _enemigo(p, x + 400, y)
    amiga = Persona("aliado", x + 3, y, "Compañera")
    amiga.hostil = True
    civil = Persona("civil", x + 2, y, "Vecina")
    p.personas.extend((amiga, civil))
    p.cfg["fuego_amigo"] = False
    assert Q.actuales(p) == []
    assert p.fijar(callar=True) is enemigo
    assert p.fijar(callar=True) is enemigo
    _poner(p, "categorias_objetivo")
    p.tru()["cat_objetivo"] = "vehiculos"
    assert p.fijar(callar=True) is None
    assert all(q.salud > 0 for q in (enemigo, lejano, amiga, civil))


@pytest.mark.parametrize("categoria", [None, "vehiculos", "objetos"])
def test_muneco_real_del_tutorial_es_seleccionable_sin_cambiar_filtro(robot, categoria):
    p = _partida(robot, trucos=categoria is not None)
    if categoria:
        _poner(p, "categorias_objetivo")
        p.tru()["cat_objetivo"] = categoria
    m = copy.deepcopy(next(m for m in p.datos["misiones"] if m["id"] == "tut02"))
    p.iniciar_mision(m)
    robot.saltar_dialogos()
    ms = p.mision
    assert ms["def"]["pasos"][ms["paso"]]["tipo"] == "eliminar"
    q = ms["enemigos"][0]
    assert q.inofensivo and q in p.personas
    p.cfg["fuego_amigo"] = False
    p.objetivo = None
    robot.tecla(pygame.K_q)
    assert p.objetivo is q and not q.muerto
    if categoria:
        assert p.tru()["cat_objetivo"] == categoria


@pytest.mark.parametrize("invalido", ["muerto", "retirado", "ocupado", "otra_mision", "oculto"])
def test_referencias_no_autorizan_muertos_otra_escena_ni_objetivos_antiguos(robot, invalido):
    p, ms, v, q = _inicio(robot)
    p.j.x, p.j.y = v.x + 400, v.y
    p.objetivo = None
    robot.tecla(pygame.K_q)
    assert p.objetivo is v
    if invalido == "muerto":
        v.muerto = True
    elif invalido == "retirado":
        p.vehiculos.remove(v)
    elif invalido == "ocupado":
        p.j.veh = v
    elif invalido == "otra_mision":
        p.mision = None
    else:
        # The reference may be real while its body belongs to an unopened room.
        ms["enemigos"].append(q)
        q.necesidades_lugar, q.necesidades_mapa = "bar_puerto", p.mundo.id
        assert q not in Q.actuales(p)
        p.vehiculos.remove(v)
    assert v not in Q.actuales(p)
    p.actualizar_combate(.02)
    assert p.objetivo is None


def test_guardado_real_no_reutiliza_objetivo_anterior_ni_categoria_ajena(robot, tmp_path):
    p, ms, v, q = _inicio(robot)
    _poner(p, "categorias_objetivo")
    p.tru()["cat_objetivo"] = "personas"
    p.j.x, p.j.y = v.x + 400, v.y
    robot.tecla(pygame.K_q)
    assert p.objetivo is v
    path = tmp_path / "mision_q.pbs"
    cifrado.escribir_json(str(path), p.a_dict(), cifrado=True)
    robot.app.empezar_partida(cifrado.leer_json(str(path)))
    p = robot.p
    nuevo = p.mision["veh_objetivo"]
    assert nuevo is not v and p.tru()["cat_objetivo"] == "personas"
    p.j.x, p.j.y = nuevo.x + 400, nuevo.y
    robot.tecla(pygame.K_q)
    assert p.objetivo is nuevo and v not in Q.actuales(p)


def test_q_del_seguimiento_real_lejano_sigue_adapter_y_planta_sin_ampliar_armas(robot):
    from pruebas.test_cheats_misiones_seguimiento import _inicio as seguimiento
    from juego import misiones_seguimiento as S
    p, ms, o = seguimiento(robot)
    p.objetivo = None
    robot.tecla(pygame.K_q)
    assert p.objetivo is o and o.dist(*p.pos()) > 10000 and not hasattr(o, "salud")
    p.actualizar_combate(.01)
    assert p.objetivo is o
    robot.tecla(pygame.K_SPACE)
    assert S.estado(p) and not p.explosiones and p.mision is ms
    assert not p.cfg["permitir_trucos"] and not p.truco("alcance_mapa")


def _mando_accion(md, p, tecla, modificador=0):
    """Elige la tecla lógica mediante botones reales del menú, sin ejecutar su callback a mano."""
    from juego import mando
    mascara = pygame.KMOD_SHIFT | pygame.KMOD_CTRL | pygame.KMOD_ALT
    filas = [f for f in mando.acciones_de(p)
             if f[1] == tecla and (f[2] & mascara) == modificador]
    assert len(filas) == 1, [(f[0], f[4]) for f in filas]
    md.combinar("rt")
    menu = md.app.pila[-1]
    assert isinstance(menu, Menu) and menu.titulo == "Acciones"
    titulo = filas[0][0]
    assert sum(o.texto == titulo for o in menu.opciones) == 1
    for _ in range(len(menu.opciones)):
        if menu.opciones[menu.i].texto == titulo:
            md.pulsar("a")
            return filas[0]
        md.pulsar("abajo")
    raise AssertionError(titulo)


def _mando_subir(p, md, modelo="sedan"):
    x, y = p.pos()
    v = p.crear_vehiculo(modelo, x + 2, y, 0, "aparcado")
    v.cerrado = False
    p.hacer_mio(v, callar=True)
    if v.modelo.get("vuela"):
        p.app.vuelo_en_pruebas = True  # Opt-in nativo: sin él, el modo antiguo supone 35 m.
        assert p.vuelo_real()
    md.pulsar("y")
    assert p.j.veh is v
    if v.modelo.get("vuela"):
        assert v.fase == "tierra" and v.alt == 0 and p.vuelo_alt() == 0
    if not v.motor_apagado:
        _mando_accion(md, p, pygame.K_e, pygame.KMOD_SHIFT)
    assert v.motor_apagado and md.app.pila[-1] is p
    return v


@pytest.mark.parametrize("tipo", ["xbox", "ps"])
@pytest.mark.parametrize("modelo", [None, "sedan", "helicoptero"])
def test_mando_acento_grave_y_alias_teletransportan_sin_arrancar_ni_convertir(robot, tipo, modelo):
    from juego import teclado
    from pruebas.test_171_mando import Md
    p = _partida(robot, vuelo_real=True, sin_policia=True)
    _poner(p, "teletransporte_u", "convertir_vehiculo")
    md = Md(robot, tipo)
    v = _mando_subir(p, md, modelo) if modelo else None
    pose = (getattr(v, "fase", None), getattr(v, "alt", None))
    saldo = p.j.dinero
    teclado.cambiar(p.cfg, pygame.K_BACKQUOTE, pygame.K_F8)
    try:
        # El mando entrega funciones lógicas: no hereda la tecla física reasignada.
        for tecla, mod in ((pygame.K_BACKQUOTE, 0), (pygame.K_u, pygame.KMOD_SHIFT)):
            x, y = p.pos()
            destino = p.mundo.punto_libre(x + 35, y + 20)
            assert destino != (x, y)
            p.fijar_gps(*destino, "Destino del mando", callar=True)
            _mando_accion(md, p, tecla, mod)
            assert robot.app.pila[-1] is p and p.pos() == destino
            assert p.j.veh is v and p.j.dinero == saldo
            if v:
                assert v in p.vehiculos and not v.muerto and v.motor_apagado
                assert (getattr(v, "fase", None), getattr(v, "alt", None)) == pose
    finally:
        teclado.restablecer(p.cfg)


@pytest.mark.parametrize("tipo", ["xbox", "ps"])
@pytest.mark.parametrize("abordo", [False, True])
def test_mando_conversion_usa_objetivo_a_pie_o_carrier_exacto_apagado(robot, tipo, abordo):
    from juego import target_conversion as TC, vehicle_conversion as VC, seleccion_robo as S, teclado
    from pruebas.test_171_mando import Md
    p = _partida(robot, sin_policia=True)
    _poner(p, "convertir_vehiculo")
    md = Md(robot, tipo)
    v = _mando_subir(p, md) if abordo else None
    x, y = p.pos()
    q = Persona("civil", x + 3, y, "Objetivo del mando")
    p.personas.append(q)
    _mando_accion(md, p, pygame.K_q, pygame.KMOD_SHIFT)
    assert p.objetivo is q and robot.app.pila[-1] is p
    otro = p.crear_vehiculo("sedan", x + 8, y, 0, "aparcado")
    saldo = p.j.dinero
    precio = TC.valor(p, q)
    salud = q.salud
    teclado.cambiar(p.cfg, pygame.K_BACKQUOTE, pygame.K_F8)
    try:
        _mando_accion(md, p, pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
        assert robot.app.pila[-1] is p and p.j.veh is v
        assert p.j.dinero == saldo + precio
        assert otro in p.vehiculos and not otro.muerto
        assert q not in p.personas and q.desaparecido and not q.muerto and q.salud == salud
        recibos = p.tru()["conversiones_objetivo"]["recibos"]
        assert len(recibos) == 1 and next(iter(recibos.values()))["euros"] == precio
        # Una elección caducada sigue protegiendo al vehículo ocupado.
        # El objetivo automático y el GPS no sustituyen una elección expresa.
        assert S.estado(p) == (True, None)
        _mando_accion(md, p, pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
        assert p.j.veh is v and p.j.dinero == saldo + precio and len(recibos) == 1
        assert otro in p.vehiculos and not otro.muerto
        # Q sin enemigos borra la selección mediante el propio mando.
        md.pulsar("lb" if abordo else "lt")
        assert S.estado(p) == (False, None) and robot.app.pila[-1] is p
        if abordo:
            assert v in p.vehiculos and not v.muerto and v.motor_apagado
            precio += VC.quote(p, v)
            _mando_accion(md, p, pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
            assert p.j.veh is None and v.muerto and v not in p.vehiculos and v.motor_apagado
            assert p.j.stats["vehiculos_convertidos"] == 1 and p.j.dinero == saldo + precio
        # La misma acción sin selección no vende el coche cercano ni repite el pago.
        _mando_accion(md, p, pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
        assert p.j.dinero == saldo + precio and otro in p.vehiculos and not otro.muerto
    finally:
        teclado.restablecer(p.cfg)


@pytest.mark.parametrize("tipo", ["xbox", "ps"])
@pytest.mark.parametrize("abordo", [False, True])
def test_mando_shift_q_categoria_guardada_y_q_normal_tras_cargar(robot, tmp_path, tipo, abordo):
    from juego import teclado
    from pruebas.test_171_mando import Md
    p = _partida(robot)
    _poner(p, "categorias_objetivo")
    md = Md(robot, tipo)
    if abordo:
        _mando_subir(p, md)
    teclado.cambiar(p.cfg, pygame.K_q, pygame.K_F6)
    try:
        fila = _mando_accion(md, p, pygame.K_q, pygame.KMOD_SHIFT)
        assert fila[0] == "Categoría de la Q"
        menu = robot.app.pila[-1]
        assert isinstance(menu, Menu) and menu.titulo == "Qué recorre la Q"
        md.elegir("vehículos", empieza=True)
        assert robot.app.pila[-1] is p and p.tru()["cat_objetivo"] == "vehiculos"
        ruta = tmp_path / "categoria_mando.pbs"
        cifrado.escribir_json(str(ruta), p.a_dict(), cifrado=True)
        robot.app.empezar_partida(cifrado.leer_json(str(ruta)))
        p = robot.p
        md = Md(robot, tipo)
        assert bool(p.j.veh) == abordo and p.truco("categorias_objetivo")
        assert p.tru()["cat_objetivo"] == "vehiculos"
        for v in list(p.vehiculos):
            if v is not p.j.veh:
                p.quitar_vehiculo(v)
        p.personas.clear()
        x, y = p.pos()
        v = p.crear_vehiculo("sedan", x + 4, y, 0, "aparcado")
        p.objetivo = None
        md.pulsar("lb" if abordo else "lt")
        assert robot.app.pila[-1] is p and p.objetivo is v
        fila = _mando_accion(md, p, pygame.K_q, pygame.KMOD_SHIFT)
        assert fila[0] == "Categoría de la Q" and robot.app.pila[-1].titulo == "Qué recorre la Q"
        md.pulsar("b")
        assert robot.app.pila[-1] is p and p.tru()["cat_objetivo"] == "vehiculos"
    finally:
        teclado.restablecer(p.cfg)


@pytest.mark.parametrize("tipo", ["xbox", "ps"])
@pytest.mark.parametrize("abordo", [False, True])
@pytest.mark.parametrize("bloqueo", ["opciones", "maestro", "enlace"])
def test_mando_sin_trucos_locales_oculta_conversion_teletransporte_y_conserva_shift_q(robot, tipo, abordo, bloqueo):
    from juego import mando
    from pruebas.test_171_mando import Md
    p = _partida(robot)
    md = Md(robot, tipo)
    v = _mando_subir(p, md) if abordo else None
    if bloqueo != "opciones":
        _poner(p, "teletransporte_u", "convertir_vehiculo", "categorias_objetivo")
    p.tru()["cat_objetivo"] = "enemigos"
    if bloqueo == "maestro":
        p.cfg["permitir_trucos"] = False
    if bloqueo == "enlace":
        p.app.enlace = object()
    try:
        x, y = p.pos()
        q = Persona("civil", x + 3, y, "Vecina del mando")
        p.personas.append(q)
        saldo = p.j.dinero
        md.combinar("rt")
        menu = robot.app.pila[-1]
        assert isinstance(menu, Menu) and menu.titulo == "Acciones"
        textos = {o.texto for o in menu.opciones}
        prohibidas = {f[0] for f in mando.MENU_ACCIONES
                      if f[1] == pygame.K_BACKQUOTE or (f[1] == pygame.K_u and f[2] & pygame.KMOD_SHIFT)
                      or f[0] == "Categoría de la Q"}
        assert not textos & prohibidas
        md.pulsar("b")
        fila = _mando_accion(md, p, pygame.K_q, pygame.KMOD_SHIFT)
        assert fila[0] == "Fijar a cualquiera, no solo a los enemigos"
        assert robot.app.pila[-1] is p and p.objetivo is q
        assert p.tru()["cat_objetivo"] == "enemigos"
        assert p.pos() == (x, y) and p.j.veh is v and p.j.dinero == saldo
        assert q in p.personas and not q.muerto and not getattr(q, "desaparecido", False)
        if v:
            assert v in p.vehiculos and not v.muerto and v.motor_apagado
    finally:
        p.app.enlace = None


@pytest.mark.parametrize("tipo", ["xbox", "ps"])
def test_mando_q_alcanza_referencia_real_de_mision_aunque_la_categoria_sea_objetos(robot, tipo):
    from pruebas.test_171_mando import Md
    p, ms, v, tripulante = _inicio(robot)
    _poner(p, "categorias_objetivo")
    md = Md(robot, tipo)
    _mando_accion(md, p, pygame.K_q, pygame.KMOD_SHIFT)
    md.elegir("objetos", empieza=True)
    assert robot.app.pila[-1] is p and p.tru()["cat_objetivo"] == "objetos"
    p.objetos.clear()
    p.j.x, p.j.y = v.x + 600, v.y
    p.objetivo = None
    md.pulsar("lt")
    assert p.objetivo is v and v.dist(*p.pos()) > 500
    p.actualizar_combate(.02)
    assert p.objetivo is v and p.mision is ms and ms["paso"] == 1
    assert p.tru()["cat_objetivo"] == "objetos" and not p.truco("alcance_mapa")
