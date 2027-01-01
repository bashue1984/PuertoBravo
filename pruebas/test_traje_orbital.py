"""La liberación abre el traje físico. El equipo de la órbita conserva su propio estado."""
import copy
import json

import pygame
import pytest

from juego import alianza_alienigena as AA, ciclo_vida as C, combate_sin_armas, defensas_psionicas as DP
from juego import espiritu, hogar_aurora as H, recursos_infinitos as RI, traje_orbital as T
from pruebas.test_182_trucos import _enemigo, _partida, _poner
from pruebas.test_cheats import _calle_despejada
from pruebas.test_comunidades import elegir, fila
from pruebas.test_hogar_aurora import tripulacion
from pruebas.test_idiomas_familia_diario import _fragmento, _huecos
from pruebas.test_orbita import visitar


TITULO = "Biónica y traje de potencia"


def _libre(robot):
    p = _partida(robot, epoca_orbita=True, hogar_aurora=True, pacifismo=False, invulnerable=False)
    p.app.pila[:] = [p]
    p.j.blindaje = 0
    d = AA.estado(p, crear=True)["aurora"] = dict(aterrizaje=True, repatriacion=True, distritos=list(H.DISTRITOS),
                                                salud=100, energia=85)
    return p, d


def _hechizos(robot):
    robot.tecla(pygame.K_i)
    elegir(robot, "Armas")
    elegir(robot, "Hechizos")
    return robot.p.app.pila[-1]


def _abrir(robot):
    _hechizos(robot)
    elegir(robot, TITULO)


def test_tras_liberar_los_cuatro_distritos_y_no_al_aterrizar(robot):
    p = tripulacion(robot)
    assert not T.opcion(p)
    elegir(robot, "Viajar a Aurora")
    s = p.app.pila[-1]
    for sector in H.DISTRITOS:
        assert s.clave == sector and not T.opcion(p)
        robot.tecla(pygame.K_t)
        visitar(robot, s, 1)
        visitar(robot, s, 4)
    assert H.liberada(AA.estado(p))
    robot.tecla(pygame.K_ESCAPE)
    _abrir(robot)
    elegir(robot, "Ponerte el traje")
    assert T.absorber(p, 10) == 7
    elegir(robot, "Quitarte el traje")
    assert T.absorber(p, 10) == 10


def test_sin_repatriacion_no_hay_menu_ni_bonificaciones(robot):
    p, d = _libre(robot)
    d["repatriacion"] = False
    assert all(o.texto != TITULO for o in _hechizos(robot).opciones)
    assert "traje_orbital" not in C.cuerpo(p)
    C.cuerpo(p)["traje_orbital"] = dict(v=1, puesto=True, instalados=list(T.IMPLANTES))
    for marca in (False, 1, "sí", None):
        d["repatriacion"] = marca
        assert not T.opcion(p) and T.absorber(p, 10) == 10 and T.paso(p) == 1
        assert p.arma()["dano"] == p.armas_d["punos"]["dano"]


def test_reutiliza_los_implantes_de_ambos_viajes_sin_cambiar_turnos_ni_especialidad(robot):
    p, d = _libre(robot)
    d["poderes"] = dict(v=1, via="psionica", aprendidos=["tobillos", "pantalla"], turnos={"pantalla": 2})
    m = espiritu.estado(p)["meridiano"] = dict(v=1, energia=42, poderes=dict(v=1, via="bionica",
                                                    aprendidos=["coraza", "brazo"], turnos={}))
    anterior = copy.deepcopy((d, m))
    andar, correr = p._velocidad_pie(False), p._velocidad_pie(True)
    _abrir(robot)
    assert not any(o.texto.startswith("Instalar") for o in p.app.pila[-1].opciones)
    elegir(robot, "Ponerte el traje")
    assert p._velocidad_pie(False) == pytest.approx(andar * 1.2)
    assert p._velocidad_pie(True) == pytest.approx(correr * 1.2)
    assert T.absorber(p, 10) == 3 and p.arma()["dano"] == p.armas_d["punos"]["dano"] + 5
    elegir(robot, "Desactivar implante, Tobillos")
    assert p._velocidad_pie(False) == andar
    elegir(robot, "Activar implante, Tobillos")
    elegir(robot, "Quitarte el traje")
    assert p._velocidad_pie(True) == correr and T.absorber(p, 10) == 10
    assert anterior == (d, m)


def test_piezas_una_sola_vez_y_estado_del_traje_tras_recargar(robot):
    p, d = _libre(robot)
    p.j.objetos[RI.COMPONENTES] = 2
    _abrir(robot)
    elegir(robot, "Instalar Coraza")
    assert RI.disponible(p, "piezas") == 2 and "traje_orbital" not in C.cuerpo(p)
    vieja = fila(p, "Instalar Tobillos").accion
    elegir(robot, "Instalar Tobillos")
    vieja()
    assert RI.disponible(p, "piezas") == 1 and T.paso(p) == 1
    _poner(p, "piezas_infinitas")
    elegir(robot, "Instalar Brazo")
    assert fila(p, "Instalar Brazo")
    p.app.pila[-1].refrescar(False)
    elegir(robot, "Instalar Brazo")
    elegir(robot, "Instalar Coraza")
    elegir(robot, "Ponerte el traje")
    elegir(robot, "Desactivar implante, Coraza")
    assert RI.disponible(p, "piezas") == 1 and "poderes" not in d
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    assert T.absorber(p, 10) == 7 and T.paso(p) == 1.2
    _abrir(robot)
    elegir(robot, "Activar implante, Coraza")
    assert T.absorber(p, 10) == 3
    assert RI.disponible(p, "piezas") == 1


def test_traje_y_coraza_bloquean_el_golpe_antes_de_gastar_psionica(robot):
    p, _ = _libre(robot)
    p.j.objetos[RI.COMPONENTES] = 3
    _abrir(robot)
    elegir(robot, "Ponerte el traje")
    antes = p.j.salud
    p.danar_jugador(2, None)
    assert p.j.salud == antes
    elegir(robot, "Instalar Coraza")
    assert DP.aplicar(p, p.j, "senda", 1, 1)
    p.danar_jugador(5, None)
    assert DP.restantes(p, p.j, "senda") == 1 and p.j.salud == antes
    p.danar_jugador(20, None)
    assert DP.restantes(p, p.j, "senda") == 0 and p.j.salud == antes
    p.danar_jugador(20, None)
    assert p.j.salud < antes


def test_el_brazo_refuerza_solo_los_punos_en_el_combate_real(robot, monkeypatch):
    p, _ = _libre(robot)
    x, y = _calle_despejada(p)
    p.j.objetos[RI.COMPONENTES] = 2
    base = p.armas_d["punos"]["dano"]
    _abrir(robot)
    elegir(robot, "Instalar Brazo")
    elegir(robot, "Ponerte el traje")
    while p.app.pila[-1] is not p:
        robot.tecla(pygame.K_ESCAPE)
    p.objetivo = q = _enemigo(p, x + 1, y, salud=1000)
    monkeypatch.setattr("juego.combate.random.random", lambda: 0.)
    combate_sin_armas.seleccionar(p, "punos")
    p.j.t_ataque = 0
    robot.tecla(pygame.K_SPACE)
    assert q.salud == pytest.approx(1000 - (base + 5) * p.vp_fuerza())
    assert p.armas_d["punos"]["dano"] == base
    p.cfg["pacifismo"] = True
    assert p.arma()["dano"] == base
    p.cfg["pacifismo"] = False
    combate_sin_armas.seleccionar(p, "patadas")
    assert p.arma()["dano"] == pytest.approx(1.5 * base)


def test_orden_antigua_otro_cuerpo_red_y_opciones_apagadas(robot):
    p, d = _libre(robot)
    p.j.objetos[RI.COMPONENTES] = 6
    _abrir(robot)
    elegir(robot, "Ponerte el traje")
    instalar = fila(p, "Instalar Tobillos").accion
    for k in ("hogar_aurora", "epoca_orbita"):
        p.cfg[k] = False
        instalar()
        assert not T.opcion(p) and T.absorber(p, 10) == 10
        p.cfg[k] = True
    p.en_servidor = True
    instalar()
    assert not T.opcion(p) and T.absorber(p, 10) == 10
    p.en_servidor = False
    C.estado(p)["jugador"] = C.nuevo_cuerpo(p)
    instalar()
    assert T.absorber(p, 10) == 10 and "traje_orbital" not in C.cuerpo(p)
    assert RI.disponible(p, "piezas") == 6 and "poderes" not in d


def test_textos_del_traje_en_los_siete_idiomas():
    base = _fragmento("en", "traje_orbital")
    for idioma in ("de", "en", "pl", "pt", "ru", "vi", "zh"):
        textos = _fragmento(idioma, "traje_orbital")
        assert TITULO in textos and textos.keys() == base.keys()
        assert all(t.strip() and _huecos(k) == _huecos(t) for k, t in textos.items())
