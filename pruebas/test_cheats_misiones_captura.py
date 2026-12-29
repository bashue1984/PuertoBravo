"""Real pursuit, F/gas capture, exact handover and native later settlement."""
import copy

import pygame
import pytest

from juego import misiones_captura as C, equipo_especial as E, sistemas, cifrado
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_equipo_especial import estallar


def _inicio(robot, *, repeticion=False):
    p = _partida(robot, invulnerable=True, sin_policia=True, vida_realista=False)
    m = copy.deepcopy(next(m for m in p.datos["misiones"] if m["id"] == "m10"))
    p.iniciar_mision(m, repeticion=repeticion)
    robot.saltar_dialogos()
    ms = p.mision
    assert ms and ms["def"]["pasos"][ms["paso"]]["tipo"] == "perseguir"
    v = ms["veh_objetivo"]
    assert v in p.vehiculos and len(v.pasajeros) == 1
    return p, ms, v, v.pasajeros[0]


def _f(robot, p, v, remoto=False):
    if remoto:
        _poner(p, "entrar_en_cualquiera")
        p.objetivo = v
    else:
        p.teletransportar(v.x + 1, v.y)
    v.vel = 0.
    robot.tecla(pygame.K_f)
    assert p.j.veh is v


def _puerta(p, v):
    l = p.lugares[p.mision["def"]["lugar"]]
    if l.mapa != p.mundo.id:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    v.x, v.y, v.vel = l.x, l.y, 0.
    v.en_marcha = False
    return l


def _final(robot, p):
    # The real m10 document and return/dialogue steps remain mandatory.
    assert p.mision["def"]["pasos"][p.mision["paso"]]["tipo"] == "recoger"
    o = p.mision["objeto"]
    p.teletransportar(o.x, o.y)
    p.interactuar()
    p.actualizar_mision(.01)
    l = p.lugares["periodico"]
    p.teletransportar(l.x, l.y)
    p.actualizar_mision(.01)
    robot.saltar_dialogos()
    assert p.mision is None


@pytest.mark.parametrize("remoto", [False, True])
def test_f_reusa_conductor_y_entrega_no_paga_hasta_final_nativo(robot, remoto):
    p, ms, v, q = _inicio(robot)
    dinero = p.j.dinero
    personas = list(p.personas)
    _f(robot, p, v, remoto)
    assert C.estado(p)["fase"] == "devolver" and p.j.dinero == dinero
    assert q in p.personas and not v.pasajeros and q.estado == "huye"
    assert all(x in personas or x is q for x in p.personas)
    v.salud -= 1  # damaged but genuinely recoverable is accepted
    l = _puerta(p, v)
    robot.tecla(pygame.K_RETURN)
    assert p.j.veh is None and v in p.vehiculos and not v.muerto
    assert not v.propio and not p.es_mio(v) and v._captura_entregado == l.id
    assert p.j.dinero == dinero and ms.get("captura_prima") == .5
    _final(robot, p)
    assert p.j.dinero == dinero + 3750
    p.interactuar()
    assert p.j.dinero == dinero + 3750 and p.completadas.count("m10") == 1


@pytest.mark.parametrize("tipo", ["gas_doloroso", "gas_indoloro"])
def test_gas_mata_tripulacion_real_sin_destruir_ni_pagar_y_bonus_una_vez(robot, tipo):
    p, ms, v, q = _inicio(robot)
    dinero, salud = p.j.dinero, v.salud
    estallar(p, tipo, q)
    E.paso(p, 10.)
    assert q.muerto and q._causa_baja_jugador and v.salud == salud and not v.muerto
    p.actualizar_mision(.01)
    assert C.estado(p)["fase"] == "devolver" and p.j.dinero == dinero
    assert len(C.estado(p)["muertes"]) == 1
    _f(robot, p, v)
    _puerta(p, v)
    robot.tecla(pygame.K_RETURN)
    assert ms["captura_prima"] == pytest.approx(1.1) and p.j.dinero == dinero
    _final(robot, p)
    assert p.j.dinero == dinero + 5250


def test_solo_explosion_real_completa_destruccion_no_desaparicion(robot, monkeypatch):
    p, ms, v, q = _inicio(robot)
    p.danar_vehiculo(v, 99999, responsable=True)
    assert not C.estado(p)["explotado"]
    p.actualizar_mision(.01)
    assert p.mision is ms and ms["paso"] == 1
    p.explotar(v)
    assert C.estado(p)["explotado"] and v.muerto
    p.actualizar_mision(.01)
    assert ms["paso"] == 2 and not ms.get("captura_prima")
    _final(robot, p)
    assert p.completadas.count("m10") == 1
    # A distinct live native pursuit removed by cleanup cannot fake an explosion.
    p.iniciar_mision(copy.deepcopy(ms["def"]), repeticion=True)
    robot.saltar_dialogos()
    v2 = p.mision["veh_objetivo"]
    llamadas = []
    monkeypatch.setattr(p, "fallar_mision", lambda motivo: llamadas.append(motivo))
    p.quitar_vehiculo(v2)
    p.actualizar_mision(.01)
    assert llamadas and not C.estado(p)["explotado"]


@pytest.mark.parametrize("obstaculo", ["otro", "lejos", "velocidad", "altura", "fuego", "muerto"])
def test_entrega_rechaza_sustitucion_y_condicion_fisica_invalida(robot, obstaculo):
    p, ms, v, q = _inicio(robot)
    _f(robot, p, v)
    l = _puerta(p, v)
    dinero = p.j.dinero
    if obstaculo == "otro":
        p.salir_vehiculo(forzado=True)
        otro = p.crear_vehiculo(v.modelo["id"], l.x, l.y, 0, "aparcado")
        p._subir(otro, False)
        p.ultimo_veh = otro
    elif obstaculo == "lejos":
        v.x += 100
    elif obstaculo == "velocidad":
        v.vel = 5
    elif obstaculo == "altura":
        from juego import trucos_mundo, trucos_armas
        p.cfg["vuelo_real"] = True
        p.app.vuelo_en_pruebas = True
        _poner(p, "volar_con_cualquiera")
        trucos_mundo.volar_sincronizar(p)
        v.alt, v.fase = 40., "vuelo"
        assert v.modelo.get("vuela") and trucos_armas.posicion(p, v)[2] == 40.
    elif obstaculo == "fuego":
        p.danar_vehiculo(v, 99999, responsable=False)
    else:
        p.quitar_vehiculo(v)
    C.interactuar(p)
    assert p.mision is ms and ms["paso"] == 1 and p.j.dinero == dinero
    assert not ms.get("captura_prima")


@pytest.mark.parametrize("sano,mejorado,prima", [(False, False, .5), (True, False, 1.), (False, True, 1.), (True, True, 1.5)])
def test_recompensa_consulta_condicion_y_mejoras_reales(robot, sano, mejorado, prima):
    p, ms, v, q = _inicio(robot)
    _f(robot, p, v)
    if mejorado:
        sistemas.poner(v, {k: sistemas.niveles(k) for k in sistemas.MEJORAS})
    v.salud = v.salud_max - (0 if sano else 1)
    _puerta(p, v)
    antes = p.j.dinero
    p.interactuar()
    assert ms["captura_prima"] == prima and p.j.dinero == antes
    _final(robot, p)
    assert p.j.dinero == antes + 2500 + round(2500 * prima)


def test_bonus_no_se_inventa_con_otros_enemigos_y_repeticion_no_paga(robot, monkeypatch):
    p, ms, v, q = _inicio(robot, repeticion=True)
    _f(robot, p, v)
    otro = Persona("enemigo", v.x + 10, v.y)
    otro.hostil = True
    p.personas.append(otro)
    p.danar_persona(otro, 99999)
    p.herir_por_otro(q, 99999, None)
    assert not C.estado(p)["muertes"]
    with monkeypatch.context() as m:
        m.setattr(sistemas, "MEJORAS", {})
        assert not C.completo(v) and C.prima(v, 0) == 1.
    antes = p.j.dinero
    _puerta(p, v)
    p.interactuar()
    _final(robot, p)
    assert p.j.dinero == antes and "m10" not in p.completadas


@pytest.mark.parametrize("a_bordo", [False, True])
def test_guardado_cifrado_preserva_mision_vehiculo_tripulacion_y_no_clona(robot, tmp_path, a_bordo):
    p, ms, v, q = _inicio(robot)
    _f(robot, p, v)
    # Native mission vehicles cannot enter the player's ownership registry.
    assert not p.hacer_mio(v, callar=True)
    propiedad = (v.propio, p.es_mio(v))
    assert propiedad == (True, False)
    token = v._rv_id
    cuerpo = E.fuente_id(q)
    if not a_bordo:
        p.salir_vehiculo(forzado=True)
    path = tmp_path / "captura.pbs"
    cifrado.escribir_json(str(path), p.a_dict(), cifrado=True)
    robot.app.empezar_partida(cifrado.leer_json(str(path)))
    p = robot.p
    vo = p.mision["veh_objetivo"]
    assert vo is not v and vo._rv_id == token and vo.tag == "objetivo"
    assert sum(getattr(x, "_rv_id", None) == token for x in p.vehiculos) == 1
    c = C.estado(p)
    assert c["fase"] == "devolver" and len(c["tripulacion"]) == 1
    assert E.fuente_id(c["tripulacion"][0]) == cuerpo
    assert (p.j.veh is vo) == a_bordo and (vo.propio, p.es_mio(vo)) == propiedad
    # Direct reused-object load also removes the former mission's actual actors.
    guardado = p.a_dict()
    p.cargar_dict(copy.deepcopy(guardado))
    p.actualizar(.01)
    assert sum(getattr(x, "_rv_id", None) == token for x in p.vehiculos) == 1
    vo = p.mision["veh_objetivo"]
    if p.j.veh is not vo:
        p._subir(vo, False)
    _puerta(p, vo)
    p.interactuar()
    _final(robot, p)
    antes = p.j.dinero
    guardado = p.a_dict()
    robot.app.empezar_partida(guardado)
    p = robot.p
    entregado = next(x for x in p.vehiculos if getattr(x, "_rv_id", None) == token)
    assert not entregado.propio and not p.es_mio(entregado) and p.mision is None
    assert p.j.dinero == antes and p.completadas.count("m10") == 1
    assert sum(getattr(x, "_rv_id", None) == token for x in p.vehiculos) == 1


def test_captura_cambia_mapa_solo_con_mismo_vehiculo_y_conserva_giver(robot):
    p, ms, v, q = _inicio(robot)
    _f(robot, p, v)
    destino = next(m for m in p.mapas.values() if m.id != p.mundo.id and m.tipo == "ciudad")
    p.cambiar_mapa(destino.id, 200, 200)
    assert p.mision is ms and p.j.veh is v and C.estado(p)["lugar"] == "periodico"
    assert q not in p.personas
    _puerta(p, v)
    assert q in p.personas
    p.interactuar()
    assert ms["paso"] == 2 and v in p.vehiculos


def test_extension_no_materializa_personas_en_partida_con_conexion(robot, monkeypatch):
    p = _partida(robot)
    monkeypatch.setattr(p.app, "enlace", object())
    m = copy.deepcopy(next(m for m in p.datos["misiones"] if m["id"] == "m10"))
    p.iniciar_mision(m)
    robot.saltar_dialogos()
    assert not p.mision.get("captura")
    assert not getattr(p.mision["veh_objetivo"], "pasajeros", [])


def test_conversion_pagada_cuenta_sin_primas_ni_destruccion_fingida(robot):
    from juego import vehicle_conversion as V
    p, ms, v, q = _inicio(robot)
    _f(robot, p, v)
    _poner(p, "convertir_vehiculo")
    sistemas.poner(v, {k: sistemas.niveles(k) for k in sistemas.MEJORAS})
    v.salud = v.salud_max
    p.danar_persona(q, 99999)
    antes, valor = p.j.dinero, V.quote(p, v)
    assert V.convert_occupied(p)[0]
    assert p.j.dinero == antes + valor and C.estado(p)["convertido"]
    assert not C.estado(p)["explotado"] and not ms.get("captura_prima")
    assert not V.convert_occupied(p)[0]
    p.actualizar_mision(.01)
    _final(robot, p)
    assert p.j.dinero == antes + valor + 2500


def test_conversion_fallida_no_resuelve_objetivo(robot, monkeypatch):
    from juego import vehicle_conversion as V
    p, ms, v, q = _inicio(robot)
    _f(robot, p, v)
    _poner(p, "convertir_vehiculo")
    antes = p.j.dinero
    monkeypatch.setattr(V, "_limpiar", lambda p, v: False)
    assert not V.convert_occupied(p)[0]
    assert p.j.dinero == antes and not C.estado(p).get("convertido")
    p.actualizar_mision(.01)
    assert p.mision is ms and ms["paso"] == 1


@pytest.mark.parametrize("averia", ["pinchada", "pinchos", "reventada", "revision_debida", "rv_averiado"])
def test_salud_llena_con_averia_no_es_entrega_sin_danos(robot, averia):
    p, ms, v, q = _inicio(robot)
    _f(robot, p, v)
    v.salud = v.salud_max
    setattr(v, averia, True)
    _puerta(p, v)
    p.interactuar()
    assert ms["captura_prima"] == .5


def test_guardar_tras_entrega_no_mueve_documento_y_cargar_otra_partida_limpia_mision(robot, tmp_path):
    p, ms, v, q = _inicio(robot)
    _f(robot, p, v)
    _puerta(p, v)
    p.interactuar()
    o = ms["objeto"]
    origen = (o.x, o.y)
    p.teletransportar(o.x + 100, o.y + 100)
    path = tmp_path / "entregado.pbs"
    cifrado.escribir_json(str(path), p.a_dict(), cifrado=True)
    robot.app.empezar_partida(cifrado.leer_json(str(path)))
    p = robot.p
    assert p.mision["captura_prima"] == 1.
    assert (p.mision["objeto"].x, p.mision["objeto"].y) == origen
    anterior = p.mision["objeto"]
    sin_mision = p.a_dict()
    sin_mision.pop("mision_captura")
    p.cargar_dict(sin_mision)
    p.actualizar(.01)
    assert p.mision is None and anterior not in p.objetos


def _persecucion_catalogo(robot, ident):
    p = _partida(robot, invulnerable=True, sin_policia=True, vida_realista=False)
    m = copy.deepcopy(next(m for m in p.datos["misiones"] if m["id"] == ident))
    k = next(i for i, paso in enumerate(m["pasos"]) if paso["tipo"] == "perseguir")
    l = p.lugares[m["pasos"][k]["lugar"]]
    if l.mapa != p.mundo.id:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.iniciar_mision(m)
    # Isolate each actual catalog pursuit without pretending to play its
    # earlier story. Creation, F, delivery and subsequent step stay native.
    p._cerrar_escena(p.mision)
    p.mision["paso"] = k - 1
    p._siguiente_paso()
    return p, p.mision, p.mision["veh_objetivo"], k


@pytest.mark.parametrize("ident", ["m10", "m18", "m20", "e03", "v04", "s06", "t05", "f02"])
def test_cada_persecucion_nativa_conserva_giver_y_pasos_posteriores(robot, ident):
    p, ms, v, k = _persecucion_catalogo(robot, ident)
    _f(robot, p, v)
    l = _puerta(p, v)
    antes = p.j.dinero
    p.interactuar()
    assert v._captura_entregado == ms["def"]["lugar"] == l.id
    assert v in p.vehiculos and not v.muerto and not v.propio
    assert p.mision is ms and ms["paso"] == k + 1 and p.j.dinero == antes


@pytest.mark.parametrize("modo", ["intro", "saltar", "abandonar", "recargar", "reiniciar"])
def test_dialogo_mejorado_con_truco_respeta_escena_nativa_y_nitro_gastado(robot, modo):
    from juego.menus import Dialogo
    from juego import vozgen
    p, ms, v, k = _persecucion_catalogo(robot, "m20")
    _f(robot, p, v)
    p.truco_hacer("mejoras_al_maximo")
    v.mejoras["nitro_usado"] = 999
    assert C.completo(v)
    clave, lineas = C.dialogo(p, ms, C.estado(p))
    assert lineas[0][0] == "Chispas" and lineas[1][0] == vozgen.PROTA
    _puerta(p, v)
    antes = p.j.dinero
    p.interactuar()
    humor = p.app.pila[-1]
    assert isinstance(humor, Dialogo) and humor is ms["pantalla"]
    assert ms["paso"] == k and p.mision_en_escena() and p.j.dinero == antes
    assert [d for d in p.app.pila if isinstance(d, Dialogo)] == [humor]
    usos, prima = p.j.trucos["usos"], ms["captura_prima"]
    assert not C.interactuar(p) and prima > 0
    p.actualizar_mision(.1)
    assert p.mision is ms and ms["paso"] == k and ms["captura_prima"] == prima
    terminar = humor.al_terminar
    if modo == "abandonar":
        p.abandonar_mision()
        terminar()
        assert p.mision is None and humor not in p.app.pila and ms["paso"] == k
        return
    if modo in ("recargar", "reiniciar"):
        datos = copy.deepcopy(p.a_dict())
        if modo == "reiniciar":
            p.app.empezar_partida(datos)
            p = robot.p
        else:
            p.cargar_dict(datos)
        p.actualizar(.01)
        terminar()
        ms = p.mision
        humor = ms["pantalla"]
        assert p.app.pila[-1] is humor and ms["paso"] == k and ms["captura_prima"] == prima
        assert sum(1 for x in p.vehiculos if getattr(x, "_captura_entregado", None) == ms["def"]["lugar"]) == 1
        terminar = humor.al_terminar
    if modo == "saltar":
        robot.tecla(pygame.K_ESCAPE)
    else:
        p.cfg["voces_seguidas"] = False
        for i, (_, frase) in enumerate(lineas):
            assert humor.i == i and frase in humor.lineas[i][1]
            humor.actualizar(120.)
            assert humor.i == i and p.app.pila[-1] is humor and ms["paso"] == k
            robot.tecla(pygame.K_RETURN)
    assert humor not in p.app.pila and p.app.pila[-1] is ms["pantalla"]
    assert isinstance(ms["pantalla"], Dialogo) and ms["paso"] == k + 1
    escena = ms["pantalla"]
    terminar()
    assert p.app.pila[-1] is escena and ms["paso"] == k + 1 and ms["captura_prima"] == prima
    assert p.j.trucos["usos"] == usos and p.j.dinero == antes


def test_entrega_espera_el_final_de_cada_grabacion_antes_de_la_escena(robot, monkeypatch):
    from juego import voces
    from pruebas.test_184_escenas import _Canal
    p, ms, v, k = _persecucion_catalogo(robot, "m20")
    _f(robot, p, v)
    p.truco_hacer("mejoras_al_maximo")
    _puerta(p, v)
    p.cfg["voces_grabadas"] = p.cfg["voces_seguidas"] = True
    canales = []

    def sonar(app, ruta):
        assert all(not c.activo for c in canales)
        canales.append(_Canal())
        return canales[-1]

    monkeypatch.setattr(voces, "sonar", sonar)
    monkeypatch.setattr(C.voces_dialogo, "preparar", lambda p, clave, lineas: ["data/voces/broma.ogg"] * len(lineas))
    p.interactuar()
    humor = ms["pantalla"]
    for i in range(3):
        humor.actualizar(60.)
        assert humor.i == i and len(canales) == i + 1 and canales[-1].activo
        assert ms["paso"] == k and p.app.pila[-1] is humor
        canales[-1].activo = False
        humor.actualizar(.1)
        humor.actualizar(.5)
    assert ms["paso"] == k + 1 and p.app.pila[-1] is ms["pantalla"] and ms["pantalla"] is not humor


def test_entrega_a_pie_tras_bajar_del_vehiculo_de_mision(robot):
    p, ms, v, q = _inicio(robot)
    _f(robot, p, v)
    l = _puerta(p, v)
    robot.p.cfg["menu_bajar_vehiculo"] = False  # salida directa, sin la pregunta del inventario
    robot.tecla(pygame.K_f)
    assert p.j.veh is None and getattr(p, "ultimo_veh", None) is not v
    p.teletransportar(l.x, l.y)
    antes = p.j.dinero
    p.interactuar()
    assert ms["paso"] == 2 and v._captura_entregado == l.id
    assert p.j.dinero == antes


def test_conversion_de_vuelo_no_reduce_mejoras_necesarias_para_prima(robot):
    from juego import trucos_mundo
    p, ms, v, q = _inicio(robot)
    _f(robot, p, v)
    sistemas.poner(v, {k: sistemas.niveles(k) for k, m in sistemas.MEJORAS.items() if m.get("aeronaves")})
    v.salud = v.salud_max
    _poner(p, "volar_con_cualquiera")
    trucos_mundo.volar_sincronizar(p)
    assert v.modelo.get("vuela") and not v._truco_modelo.get("vuela")
    assert not C.completo(v) and C.prima(v, 0) == 1.
