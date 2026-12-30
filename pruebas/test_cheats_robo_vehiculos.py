"""E sobre Q físico, botín finito guardado y orden real antes del daño de trucos."""
import copy

import pygame
import pytest

from juego import cifrado, menus_lugares, mochila, tactica, trucos_robo as R, trucos_mundo as TM
from juego import seleccion_robo as S
from juego.entidades import Persona, Vehiculo
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _partida, _poner, _enemigo
from pruebas.test_cheats import _calle_despejada
from pruebas.test_cheats_robo import _bolsillo


def _guantera_cierta(monkeypatch):
    # Solo fija el contenido/probabilidad del sorteo; la entrega y los mandos son reales.
    monkeypatch.setattr(R.random, "random", lambda: 0.0)
    monkeypatch.setattr(mochila, "de", lambda origen: mochila.CATALOGO["movil"])


def _objeto_visible(v):
    vista = next(o for o in tactica.A_LA_VISTA if o["objeto"] in mochila.CATALOGO)
    v.a_la_vista = vista["id"]
    return vista["objeto"]


@pytest.mark.parametrize("modelo", ["sedan", "lancha", "avioneta", "ferro_tranvia"])
def test_e_q_vehiculo_lejano_sin_arma_ocupantes_y_guantera_una_vez(robot, monkeypatch, modelo):
    p = _partida(robot, sin_policia=True)
    _poner(p, "robar_objetivo", "categorias_objetivo", "alcance_mapa", "capacidad_ilimitada")
    _guantera_cierta(monkeypatch)
    p.tru()["cat_objetivo"] = "vehiculos"
    x, y = p.pos()
    otro = p.crear_vehiculo("sedan", x + 1, y, 0, None)
    v = p.crear_vehiculo(modelo, x + 700, y, 0, None)
    _objeto_visible(v)
    if modelo == "avioneta":
        v.fase, v.alt = "vuelo", 240.0
    q = _bolsillo(Persona("civil", v.x, v.y, "Ocupante real"), dinero=19, objetos=("reloj",))
    v.pasajeros = [q]
    p.j.arma = "punos"
    robot.tecla(pygame.K_q)
    assert p.objetivo is otro
    robot.tecla(pygame.K_q)
    assert p.objetivo is v
    dinero, n = p.j.dinero, len(p.j.mochila)
    estado = (v.x, v.y, v.salud, getattr(v, "alt", 0), p.pos(), p.j.veh)
    robot.tecla(pygame.K_e)
    assert p.objetivo is v and p.j.arma == "punos"
    assert R.tomado(q) and q.dinero == 0 and q.arma is None and not q.muerto
    assert p.j.dinero == dinero + 19 and len(p.j.mochila) == n + 3
    assert v.a_la_vista is None
    assert v.tr_guantera_tomada and v.tr_vehiculo_registrado
    assert not getattr(otro, "tr_vehiculo_registrado", False)
    assert estado == (v.x, v.y, v.salud, getattr(v, "alt", 0), p.pos(), p.j.veh)
    inventario = copy.deepcopy((p.j.mochila, p.j.armas))
    robot.tecla(pygame.K_e)
    assert (p.j.mochila, p.j.armas) == inventario and p.j.dinero == dinero + 19


def test_e_vehiculo_no_inventa_conductor_carga_de_mision_ni_precio(robot, monkeypatch):
    p = _partida(robot, sin_policia=True)
    _poner(p, "robar_objetivo")
    monkeypatch.setattr(R.random, "random", lambda: 1.0)
    x, y = p.pos()
    v = p.crear_vehiculo("camion", x + 200, y, 0, None)
    v.ocupado, v.tag = True, "objetivo"             # no hay Persona, cartera ni botín físico
    p.objetivo = v
    S.anotar(p, v, "q")
    antes = copy.deepcopy((p.j.dinero, p.j.armas, p.j.mochila))
    robot.tecla(pygame.K_e)
    assert (p.j.dinero, p.j.armas, p.j.mochila) == antes
    assert v in p.vehiculos and v.tag == "objetivo" and not v.muerto
    assert "no queda contenido" in robot.dicho()


def test_objeto_real_del_asiento_con_mochila_llena_queda_una_vez_en_el_mundo(robot, monkeypatch):
    p = _partida(robot, sin_policia=True)
    _poner(p, "robar_objetivo")
    x, y = _calle_despejada(p)
    v = p.crear_vehiculo("sedan", x + 1, y, 0, None)
    v.tr_guantera_tomada = True
    ident = _objeto_visible(v)
    monkeypatch.setattr(p, "moc_libre", lambda: 0)
    p.objetivo = v
    S.anotar(p, v, "q")
    antes = list(p.objetos)
    robot.tecla(pygame.K_e)
    sueltos = [o for o in p.objetos if o not in antes]
    assert len(sueltos) == 1 and sueltos[0].item == ident and sueltos[0].robado
    assert v.a_la_vista is None
    robot.tecla(pygame.K_e)
    assert [o for o in p.objetos if o not in antes] == sueltos
    p.ventanilla_al_robar(v)
    assert [o for o in p.objetos if o not in antes] == sueltos


def test_sacas_y_guantera_no_se_duplican_al_guardar_cargar_y_explotar(robot, monkeypatch, tmp_path):
    p = _partida(robot, invulnerable=True, sin_policia=True)
    _poner(p, "robar_objetivo", "capacidad_ilimitada")
    _guantera_cierta(monkeypatch)
    x, y = _calle_despejada(p)
    v = p.crear_vehiculo("blindado", x + 1, y, 0, None)
    p.objetivo = v
    S.anotar(p, v, "q")
    antes = p.j.dinero
    robot.tecla(pygame.K_e)
    assert 3000 <= p.j.dinero - antes <= 6000
    p._subir(v, False, callar=True)
    archivo = tmp_path / "bolsillos.pbs"
    cifrado.escribir_json(str(archivo), p.a_dict(), cifrado=True)
    assert cifrado.esta_cifrado(str(archivo))
    robot.app.empezar_partida(cifrado.leer_json(str(archivo)))
    p, v = robot.p, robot.p.j.veh
    assert v.tr_sacas_tomadas and v.tr_guantera_tomada and v.tr_vehiculo_registrado
    p.salir_vehiculo(forzado=True)
    p.objetivo = v
    S.anotar(p, v, "q")
    saldo, mochila_antes = p.j.dinero, copy.deepcopy(p.j.mochila)
    robot.tecla(pygame.K_e)
    assert p.j.dinero == saldo and p.j.mochila == mochila_antes
    dinero_suelo = [o for o in p.objetos if o.tipo == "dinero"]
    p.explotar(v)
    assert [o for o in p.objetos if o.tipo == "dinero"] == dinero_suelo
    assert p.j.dinero == saldo


def test_barco_registrado_conserva_marca_al_amarrar_guardar_y_zarpar(robot, monkeypatch, tmp_path):
    p = _partida(robot, sin_policia=True)
    _poner(p, "robar_objetivo")
    _guantera_cierta(monkeypatch)
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "embarcadero" and p.lug(l.get("a_lugar")))
    p.j.barcos = [dict(modelo="lancha", nombre="Barco finito", salud=p.modelos["lancha"]["salud"], en=l.id)]
    menus_lugares.embarcadero(p, l)
    m = p.app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith("Zarpar con tu barco"))
    robot.tecla(pygame.K_RETURN)
    v = p.j.veh
    # El mismo barco tiene una guantera vaciada antes de amarrar; no se inventa otro casco.
    assert R.guantera(p, v) == 1
    muelle = p.lug(l.get("a_lugar"))
    v.x, v.y, v.vel = muelle.x, muelle.y, 0
    menus_lugares.muelle(p, muelle)
    m = p.app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith("Atracar y desembarcar"))
    robot.tecla(pygame.K_RETURN)
    elegir(robot, "No")  # Dejarlo amarrado en el muelle en lugar de guardarlo en el inventario.
    assert p.j.barcos[0]["tr_guantera_tomada"]
    archivo = tmp_path / "amarre.pbs"
    cifrado.escribir_json(str(archivo), p.a_dict(), cifrado=True)
    robot.app.empezar_partida(cifrado.leer_json(str(archivo)))
    p = robot.p
    l = p.lug(l.id)
    menus_lugares.embarcadero(p, l)
    m = p.app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith("Zarpar con tu barco"))
    robot.tecla(pygame.K_RETURN)
    assert p.j.veh.tr_guantera_tomada and R.guantera(p, p.j.veh) == 0


def test_vehiculo_ausente_ajeno_muerto_y_propio_no_sustituye_q(robot):
    p = _partida(robot)
    _poner(p, "robar_objetivo")
    x, y = p.pos()
    cerca = p.crear_vehiculo("sedan", x + 1, y, 0, None)
    v = p.crear_vehiculo("sedan", x + 4, y, 0, None)
    ausente = Vehiculo(p.modelos["sedan"], x, y)
    for estado in ("ausente", "muerto", "otro_mapa", "remoto", "ocupado"):
        q = ausente if estado == "ausente" else v
        v.muerto, v.mapa, v.id_red = estado == "muerto", "otra" if estado == "otro_mapa" else p.mundo.id, 42 if estado == "remoto" else None
        if estado == "ocupado":
            p._subir(v, False, callar=True)
        p.objetivo = q
        S.anotar(p, q, "q")
        antes = copy.deepcopy((p.j.dinero, p.j.armas, p.j.mochila))
        robot.tecla(pygame.K_e)
        assert p.objetivo is q and (p.j.dinero, p.j.armas, p.j.mochila) == antes
        assert not getattr(cerca, "tr_guantera_tomada", False) and not getattr(v, "tr_vehiculo_registrado", False)


def test_devolver_solo_roba_antes_del_impacto_real_y_contacto_solo_antes_de_morir(robot, monkeypatch):
    p = _partida(robot, sin_policia=True)
    _poner(p, "devolver_disparos")
    x, y = _calle_despejada(p)
    q = _bolsillo(_enemigo(p, x + 8, y, salud=1), dinero=31)
    q.t_disparo = 0
    orden = []
    original = p.danar_persona
    def danar(victima, dano, *a, **kw):
        if victima is q:
            assert R.tomado(q) and q.dinero == 0 and q.arma is None and not q.muerto
            orden.append("robo_antes_del_dano")
        return original(victima, dano, *a, **kw)
    monkeypatch.setattr(p, "danar_persona", danar)
    antes = p.j.dinero
    p.actualizar_personas(.01)
    assert orden == ["robo_antes_del_dano"] and q.muerto and p.j.dinero == antes + 31
    assert not p.truco("robar_agresores")
    _poner(p, "eliminar_al_contacto")
    q = _bolsillo(_enemigo(p, x + .4, y, salud=100), dinero=23)
    q.agresor, q.estado = False, "quieto"             # no ha atacado: lo roba el contacto, no el filtro de agresores
    p.actualizar_trucos(.01)
    assert q.muerto and R.tomado(q) and p.j.dinero == antes + 54
    assert len(orden) == 2


def test_devolver_conserva_tirador_valido_ya_vaciado_y_no_sustituye_un_tirador_ausente(robot):
    p = _partida(robot, sin_policia=True)
    _poner(p, "devolver_disparos")
    x, y = _calle_despejada(p)
    q = _bolsillo(_enemigo(p, x + 8, y, salud=1000), dinero=17)
    otro = _bolsillo(_enemigo(p, x + 9, y, salud=1000), dinero=29)
    a = p.armas_d[q.arma]
    saldo = p.j.dinero
    assert p.truco_devolver(q, a) and R.tomado(q) and p.j.dinero == saldo + 17
    salud = q.salud
    assert p.truco_devolver(q, a) and q.salud < salud and p.j.dinero == saldo + 17
    salud, salud_otro = q.salud, otro.salud
    p.personas.remove(q)
    assert not p.truco_devolver(q, a) and q.salud == salud
    p.personas.append(q)
    q.mapa = "mapa_ausente"
    assert not p.truco_devolver(q, a) and q.salud == salud
    q.mapa, q.muerto = p.mundo.id, True
    assert not p.truco_devolver(q, a) and q.salud == salud
    assert otro.salud == salud_otro and not R.tomado(otro) and p.j.dinero == saldo + 17


def test_tiro_de_helicoptero_roba_portador_y_tripulante_antes_de_devolver(robot, monkeypatch):
    from juego import trucos_policia as P
    from pruebas.test_cheats_policia import _base, _heli
    p = _base(robot)
    _poner(p, P.HELICOPTEROS, "devolver_disparos", "espiritu_letal")
    p.tru()["espiritu"] = 100
    h = _heli(p)
    v = h["veh"]
    q = _bolsillo(Persona("policia", v.x, v.y, "Tripulante real"), dinero=13)
    v.pasajeros = [q]
    original = p.danar_vehiculo
    impactos = []
    def danar(blanco, dano, *a, **kw):
        if blanco is v:
            assert v.tr_vehiculo_registrado and R.tomado(q) and not v.muerto
            assert q.dinero == 0 and q.arma is None
            impactos.append(dano)
        return original(blanco, dano, *a, **kw)
    monkeypatch.setattr(p, "danar_vehiculo", danar)
    salud, saldo = p.j.salud, p.j.dinero
    P.helicoptero(p, h, .1)
    assert len(impactos) == 1 and p.j.salud == salud and p.j.dinero == saldo + 13
    assert p.heli["estado"] == "cae" and v not in p.vehiculos


def test_helicoptero_agresor_que_falla_roba_una_vez_sin_reflejo(robot, monkeypatch):
    from juego import trucos_policia as P
    from pruebas.test_cheats_policia import _base, _heli
    p = _base(robot)
    _poner(p, P.HELICOPTEROS, "robar_agresores")
    monkeypatch.setattr(P.random, "random", lambda: 1.0)
    h = _heli(p)
    v = h["veh"]
    q = _bolsillo(Persona("policia", v.x, v.y, "Tirador aéreo"), dinero=13)
    v.pasajeros = [q]
    salud, saldo = p.j.salud, p.j.dinero
    P.helicoptero(p, h, .1)
    assert R.tomado(q) and p.j.dinero == saldo + 13 and p.j.salud == salud
    assert not p.truco("devolver_disparos") and not v.muerto
    h["tr_disparo"] = 0
    P.helicoptero(p, h, .1)
    assert p.j.dinero == saldo + 13 and p.j.salud == salud


@pytest.mark.parametrize("modo", ["fallo", "reflejo", "embestida"])
def test_lancha_policial_roba_antes_de_disparar_o_embestir_sin_reflejar_la_colision(robot, monkeypatch, modo):
    p = _partida(robot, sin_policia=True)
    _poner(p, "devolver_disparos" if modo == "reflejo" else "robar_agresores")
    monkeypatch.setattr(R.random, "random", lambda: 1.0)
    x, y = p.mapas["mar"].punto_libre(800, 1200)
    p.cambiar_mapa("mar", x, y, 0)
    propio = p.crear_vehiculo("lancha", x, y, 0, None)
    p._subir(propio, False, callar=True)
    v = p.pol_lancha()
    assert v is not None and v.ia == "lancha_policia"
    v.x, v.y = x + (3 if modo == "embestida" else 20), y
    v.t_disparo, v.t_choque = (100 if modo == "embestida" else 0), -1
    q = _bolsillo(Persona("policia", v.x, v.y, "Tripulante de patrulla"), dinero=17)
    v.pasajeros = [q]
    salud, salud_v, saldo = propio.salud, v.salud, p.j.dinero
    original = p.danar_vehiculo
    impactos = []
    def danar(blanco, dano, *args, **kwargs):
        assert R.tomado(q) and q.dinero == 0
        impactos.append(blanco)
        return original(blanco, dano, *args, **kwargs)
    monkeypatch.setattr(p, "danar_vehiculo", danar)
    p._pol_lancha_paso(v, .01)
    assert R.tomado(q) and p.j.dinero == saldo + 17
    if modo == "reflejo":
        assert impactos == [v] and v.salud < salud_v and propio.salud == salud
    elif modo == "embestida":
        assert impactos == [propio] and propio.salud < salud and v.salud == salud_v
    else:
        assert impactos == [] and propio.salud == salud and v.salud == salud_v
    v.t_disparo, v.t_choque = 0, -1
    p._pol_lancha_paso(v, .01)
    assert p.j.dinero == saldo + 17


@pytest.mark.parametrize("conduciendo", [False, True])
def test_detonacion_contacto_roba_tripulacion_antes_de_baja_sin_autoatraco(robot, monkeypatch, conduciendo):
    p = _partida(robot, invulnerable=True, sin_policia=True)
    _poner(p, "choque_explosivo" if conduciendo else "detonar_vehiculo_al_tocar")
    _poner(p, "capacidad_ilimitada")
    _guantera_cierta(monkeypatch)
    x, y = _calle_despejada(p)
    propio = p.crear_vehiculo("sedan", x, y, 0, None) if conduciendo else None
    if propio:
        p._subir(propio, False, callar=True)
        propio.rumbo, propio.vel = 90, 6
    v = p.crear_vehiculo("blindado", x + 1.5, y, 0, None)
    _objeto_visible(v)
    q = _bolsillo(Persona("civil", v.x, v.y, "Pasajero"), dinero=17, arma=None)
    v.pasajeros = [q]
    antes = p.j.dinero
    mochila_antes = len(p.j.mochila)
    dinero_suelo = [o for o in p.objetos if o.tipo == "dinero"]
    baja = []
    from juego import trucos_policia
    original = trucos_policia.baja
    def al_caer(partida, victima, *a, **kw):
        if victima is q:
            assert R.tomado(q) and q.dinero == 0
            assert v.tr_guantera_tomada and v.tr_sacas_tomadas and v.a_la_vista is None
            assert len(p.j.mochila) >= mochila_antes + 2
            baja.append(q)
        return original(partida, victima, *a, **kw)
    monkeypatch.setattr(trucos_policia, "baja", al_caer)
    if conduciendo:
        salud = propio.salud
        p._choques_jugador(propio)
        assert p.j.veh is propio and propio.salud == salud
    else:
        robot.tecla(pygame.K_SPACE)
    assert q.muerto and baja == [q] and 3017 <= p.j.dinero - antes <= 6017
    assert [o for o in p.objetos if o.tipo == "dinero"] == dinero_suelo
    assert v not in p.vehiculos and not p.truco("robar_agresores")


@pytest.mark.parametrize("modo", ["servidor", "amigos", "anfitrion", "enlace"])
def test_nuevo_robo_vehiculo_y_previo_no_tocan_red(robot, monkeypatch, modo):
    p = _partida(robot)
    _poner(p, "robar_objetivo", "devolver_disparos", "robar_agresores")
    x, y = p.pos()
    v = p.crear_vehiculo("blindado", x + 30, y, 0, None)
    q = _bolsillo(_enemigo(p, v.x, v.y), dinero=17)
    v.pasajeros = [q]
    p.objetivo = v
    S.anotar(p, v, "q")
    if modo == "servidor":
        p.en_servidor = True
    elif modo == "enlace":
        p.app.enlace = object()
    else:
        monkeypatch.setattr(p, "online_activo" if modo == "amigos" else "es_anfitrion", lambda: True)
    assert not R.objetivo(p) and not R.antes_de_devolver(p, q)
    assert not R.vehiculo(p, v) and not R.tomado(q)
    assert q.dinero == 17 and not getattr(v, "tr_vehiculo_registrado", False)
