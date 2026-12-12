"""Noquear con los puños, reducir a quien te ataca hasta que llegue la policía y el 112 que siempre contesta (foro):
el golpe que tumba deja KO en vez de matar (sin homicidio ni baja), a un vecino es una agresión, con la opción en no mata
como antes; quien está KO vuelve en sí y huye; Intro le reduce y llama a la policía, que se lo lleva sin dispararle; la
llamada al 112 manda una patrulla aunque acabe de avisar alguien, y dice claramente cuando aquí no hay policía."""
import random

import pygame
import pytest

import ayudas
from juego import config, noqueo as N, opciones_dep as dep
from juego.entidades import Persona


def _partida(robot, **cfg):
    return ayudas.partida(robot, **dict(dict(invulnerable=True, punteria="completa"), **cfg))


def _junto(p, tipo="enemigo", d=1.5, nombre="Pandillero", **attr):
    x, y = p.pos()
    q = Persona(tipo, *p.mundo.punto_libre(x + d, y), nombre)
    q.salud = 60.0
    for k, v in attr.items():
        setattr(q, k, v)
    p.personas.append(q)
    return q


def _agresor(p, **attr):
    return _junto(p, hostil=True, estado="ataca", arma="punos", agresor=True, t_disparo=99.0, **attr)


def _pegar(p, q, monkeypatch, arma="punos"):
    """Un golpe que acierta, con esa arma en la mano, a quien le queda muy poca vida."""
    if arma != "punos":
        p.dar_arma(arma)
    p.j.arma = arma
    q.salud = 1.0
    p.objetivo = q
    p.j.t_ataque = 0
    with monkeypatch.context() as m:
        m.setattr(random, "random", lambda: 0.0)
        p.atacar()


def _delitos(p, monkeypatch):
    """Apunta el motivo de cada delito que se te apunta."""
    motivos = []
    original = p.delito

    def delito(n, motivo, *a, **kw):
        motivos.append(motivo)
        return original(n, motivo, *a, **kw)
    monkeypatch.setattr(p, "delito", delito)
    return motivos


def _hasta(robot, condicion, segundos=60.0):
    for _ in range(int(segundos * 30)):
        if condicion():
            return True
        robot.frames(1)
    return bool(condicion())


def _todo(robot):
    return " | ".join(robot.app.voz.registro)


def test_las_opciones_sus_valores_y_las_armas_que_noquean(robot):
    assert config.POR_DEFECTO["noquear"] == "agresores" and config.OPCIONES["noquear"] == ["agresores", "todos", "no"]
    assert config.POR_DEFECTO["noqueo_duracion"] == "normal" and config.OPCIONES["noqueo_duracion"] == ["normal", "corto", "largo"]
    assert config.POR_DEFECTO["reducir_agresores"] is True
    assert {"noquear", "noqueo_duracion", "reducir_agresores"} <= set(dep.FOTO)
    p = _partida(robot)
    assert all(N.noquea(p.armas_d[a]) for a in ("punos", "bate", "puno_americano"))
    assert not any(N.noquea(p.armas_d[a]) for a in ("navaja", "machete", "pistola"))
    from juego.menus_opciones import opciones
    reg = opciones(robot.app, abrir=False).registro
    for k in ("noquear", "noqueo_duracion", "reducir_agresores"):
        assert len(reg.por_clave[k].ayuda) > 100, k


def test_dejar_ko_a_quien_te_ataca_no_le_mata_ni_es_delito(robot, monkeypatch):
    p = _partida(robot)
    motivos = _delitos(p, monkeypatch)
    q = _agresor(p)
    _pegar(p, q, monkeypatch)
    assert N.ko(q) and not q.muerto and q.salud > 0 and not q.hostil
    assert p.j.stats["enemigos"] == 0 and p.j.stats.get("noqueados") == 1
    assert motivos == [] and p.j.puntos_busqueda == 0
    assert "está KO, no muerto" in _todo(robot) or "inconsciente" in _todo(robot)
    salud = p.j.salud
    x, y = q.x, q.y
    robot.frames(60)                                                    # en el suelo: ni ataca ni se mueve
    assert (q.x, q.y) == (x, y) and p.j.salud == salud and N.ko(q)


def test_dejar_ko_a_un_vecino_es_una_agresion_y_no_un_homicidio(robot, monkeypatch):
    p = _partida(robot, noquear="todos")
    motivos = _delitos(p, monkeypatch)
    q = _junto(p, "civil", nombre="Vecino", estado="quieto")
    _pegar(p, q, monkeypatch)
    assert N.ko(q) and not q.muerto
    assert "agresión" in motivos and "homicidio" not in motivos and p.j.puntos_busqueda > 0


def test_de_serie_al_vecino_le_mata_y_con_no_al_que_te_ataca_tambien(robot, monkeypatch):
    p = _partida(robot)
    motivos = _delitos(p, monkeypatch)
    q = _junto(p, "civil", nombre="Vecino", estado="quieto")
    _pegar(p, q, monkeypatch)                                           # «sí, a quien te ataca»: al vecino, como antes
    assert q.muerto and "homicidio" in motivos
    p.cfg["noquear"] = "no"
    e = _agresor(p)
    _pegar(p, e, monkeypatch)
    assert e.muerto and not N.ko(e) and p.j.stats["enemigos"] == 1


def test_con_un_arma_con_filo_no_noquea(robot, monkeypatch):
    p = _partida(robot)
    q = _agresor(p)
    _pegar(p, q, monkeypatch, arma="navaja")
    assert q.muerto and not N.ko(q)


def test_a_los_enemigos_de_una_mision_y_a_los_agentes_no(robot, monkeypatch):
    p = _partida(robot, noquear="todos")
    q = _agresor(p, tag="mision")
    _pegar(p, q, monkeypatch)
    assert q.muerto
    assert not p.sis.noqueo.puede(_junto(p, "policia", nombre="Policía"))


def test_al_volver_en_si_se_levanta_y_huye(robot, monkeypatch):
    p = _partida(robot)
    q = _agresor(p)
    _pegar(p, q, monkeypatch)
    q.ko = 0.05
    robot.frames(10)
    assert not N.ko(q) and q.estado == "huye" and not q.hostil and q.dist(*p.pos()) > 1.5
    assert "se va corriendo" in _todo(robot) or "huye" in _todo(robot)


def test_la_duracion_sale_de_la_opcion(robot, monkeypatch):
    p = _partida(robot, noqueo_duracion="largo")
    q = _agresor(p)
    _pegar(p, q, monkeypatch)
    assert q.ko > N.AJ("ko_min") * 1.5


def test_intro_reduce_llama_a_la_policia_y_la_patrulla_se_lo_lleva_sin_dispararle(robot, monkeypatch):
    p = _partida(robot)
    assert p.mundo.policia
    q = _agresor(p)
    _pegar(p, q, monkeypatch)
    q.ko = 1e6
    vecinos = p.j.ciudadania
    robot.tecla(pygame.K_RETURN)
    assert N.reducido(q) and p.sis.noqueo.reducido is q and p.j.stats.get("reducidos") == 1
    assert "inmovilizas" in _todo(robot) or "sujetas contra el suelo" in _todo(robot)
    assert "Una patrulla va para allá" in _todo(robot)
    v = next(v for v in p.vehiculos if v.ia == "policia" and getattr(v, "auxilio", None))
    assert _hasta(robot, lambda: q not in p.personas, 150), (v.dist(*p.pos()), v.desplegado)
    assert not q.muerto and p.j.stats.get("entregados") == 1 and p.j.stats["enemigos"] == 0
    assert "esposa" in _todo(robot) and p.j.ciudadania > vecinos and p.j.estrellas == 0


def test_a_quien_esta_reducido_no_se_le_va_si_no_te_alejas(robot, monkeypatch):
    p = _partida(robot, sin_policia=True)
    q = _agresor(p)
    _pegar(p, q, monkeypatch)
    robot.tecla(pygame.K_RETURN)
    assert N.reducido(q) and "aquí no hay policía" in _todo(robot)
    q.ko = 0.05
    robot.frames(10)
    assert N.reducido(q) and "lo tienes bien sujeto" in _todo(robot)
    p.j.x += N.AJ("suelta_metros") + 3
    robot.frames(3)
    assert not N.reducido(q) and q.estado == "huye" and p.sis.noqueo.reducido is None


def test_se_reduce_tambien_a_quien_esta_cegado_por_el_gas_pero_no_a_quien_no_te_ataco(robot):
    p = _partida(robot, sin_policia=True)
    q = _agresor(p, t_gas=8.0)
    otro = _junto(p, d=1.0, nombre="Otro", t_gas=8.0)
    assert p.sis.noqueo.a_reducir() is q
    p.cfg["reducir_agresores"] = False
    robot.tecla(pygame.K_RETURN)
    assert not N.reducido(q) and not N.reducido(otro)


def test_los_agentes_detienen_al_que_esta_ko_en_vez_de_dispararle(robot, monkeypatch):
    p = _partida(robot)
    q = _agresor(p)
    _pegar(p, q, monkeypatch)
    q.ko = 1e6
    a = _junto(p, "policia", d=-4.0, nombre="Policía", arma="pistola", hostil=False, estado="quieto", t_disparo=0.0)
    disparos = []
    monkeypatch.setattr(p, "herir_por_otro", lambda *x: disparos.append(x))
    for _ in range(300):
        if q not in p.personas:
            break
        assert p.agente_auxilia(a, 1 / 30)
    assert q not in p.personas and not q.muerto and not disparos


def test_el_112_manda_patrulla_aunque_acaben_de_avisar(robot):
    p = _partida(robot)
    _agresor(p, d=8.0)
    p.t_auxilio = p.t                                                   # alguien acaba de avisar: lo de siempre no manda a nadie
    assert p.pedir_auxilio() is None and not [v for v in p.vehiculos if v.ia == "policia"]
    p.llamar_112()
    v = [v for v in p.vehiculos if v.ia == "policia" and getattr(v, "auxilio", None)]
    assert len(v) == 1 and "Una patrulla va para allá: llegará en" in robot.dicho()
    p.llamar_112()                                                      # otra vez: la misma, que ya viene
    assert "ya va de camino" in robot.dicho() and len([v for v in p.vehiculos if v.ia == "policia"]) == 1


def test_el_112_llama_a_la_patrulla_mas_cercana_aunque_este_lejos(robot):
    p = _partida(robot)
    _agresor(p, d=8.0)
    v = p._crear_patrulla(*p.pos(), ronda=True)
    assert v is not None
    x, y = p.pos()
    v.x, v.y = x + 400.0, y                                             # lejos: el aviso de la calle no llega
    p.llamar_112()
    assert v.auxilio and len([o for o in p.vehiculos if o.ia == "policia"]) == 1


@pytest.mark.parametrize("como", ["sin_policia", "mapa"])
def test_sin_policia_se_dice_claramente(robot, como):
    p = _partida(robot, sin_policia=(como == "sin_policia"))
    if como == "mapa":
        p.mundo.policia = False
    try:
        _agresor(p, d=8.0)
        p.llamar_112()
        assert "aquí no hay policía" in robot.dicho() and not [v for v in p.vehiculos if v.ia == "policia"]
    finally:
        p.mundo.policia = True


def test_con_una_estrella_por_defenderte_te_creen_y_viene(robot):
    p = _partida(robot)
    _agresor(p, d=8.0)
    p.j.estrellas = 1
    p.llamar_112()
    assert p.j.estrellas == 0 and "te creen" in robot.dicho() and "Una patrulla va para allá" in robot.dicho()
    p.j.estrellas = 3
    for v in list(p.vehiculos):
        v.auxilio = None
    p.llamar_112()
    assert "te está buscando a ti" in robot.dicho() and p.j.estrellas == 3


def test_los_de_una_guerra_que_no_empezaste_tu_son_agresores(robot):
    p = _partida(robot)
    e = _junto(p, "banda", d=8.0, tag="guerra", hostil=True)
    p.guerra = None
    p.marcar_agresor(e)
    assert e.agresor
    f = _junto(p, "banda", d=9.0, tag="guerra", hostil=True)
    p.guerra = {"tipo": "conquista"}
    try:
        p.marcar_agresor(f)
        assert not getattr(f, "agresor", False)
    finally:
        p.guerra = None
