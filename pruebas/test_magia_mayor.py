"""Hechizos de área con la misma persona, los mismos controles y las bajas reales de la calle."""
import copy
import json

import pygame
import pytest

from juego import ciclo_vida as C, i18n, magia, objetivos_area as OA, reaccion_magia, recursos_infinitos as RI
from juego.entidades import Persona
from pruebas.test_182_trucos import _enemigo, _poner
from pruebas.test_comunidades import elegir, fila
from pruebas.test_historica import ir, partida, pasado
from pruebas.test_idiomas_familia_diario import _fragmento, _huecos
from pruebas.test_maestra_magia import clase
from pruebas.test_magia import escuela


def _calle(robot):
    p = partida(robot)
    pasado(p)
    p.personas.clear()
    p.j.x, p.j.y = 15., 0.
    _poner(p, "todos_hechizos")
    return p


def _lanzar(robot, k):
    p = robot.p
    p.j.t_ataque = 0
    p.elegir_arma(k)
    assert p.j.arma == k
    robot.tecla(pygame.K_SPACE)


def test_las_cuatro_lecciones_exigen_practicar_y_saber_sutura(robot):
    p = escuela(robot)
    elegir(robot, "Practicar como bruja")
    assert not any(o.texto.startswith("Estudiar") for o in p.app.pila[-1].opciones)
    elegir(robot, "Aprender Sutura")
    for k in magia.MAYORES:
        prefijo = "Estudiar " + magia.ficha(p, k)["nombre"]
        anterior = fila(p, prefijo)
        assert anterior.ayuda
        elegir(robot, prefijo)
        anterior.accion()
    assert C.cuerpo(p)["magia"]["hechizos"] == [magia.SUTURA, *magia.MAYORES]
    p.app.pila[:] = [p]
    robot.tecla(pygame.K_i)
    elegir(robot, "Armas")
    elegir(robot, "Hechizos")
    elegir(robot, "Cosecha de estrellas")
    assert p.j.arma == magia.COSECHA and not set(magia.MAYORES).intersection(p.j.armas)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    assert robot.p.j.arma == magia.COSECHA and magia.COSECHA in magia.aprendidos(robot.p)


@pytest.mark.parametrize("nombre,efecto", [("Cataclismo", "cristales"), ("Cosecha", "cestas"),
                                           ("Círculo", "rosales"), ("Guardia", "sombras")])
def test_demostraciones_no_crean_botin_ni_aliados(robot, nombre, efecto):
    p = clase(robot)
    objetos = p.j.objetos.copy()
    elegir(robot, "Aprender " + nombre)
    robot.tecla(pygame.K_SPACE)
    assert efecto in p.app.pila[-1].titulo and p.j.foco < 100
    assert p.j.objetos == objetos and not p.sis.sombras.guardias
    assert not C.cuerpo(p).get("magia")


def test_cataclismo_solo_un_golpe_por_enemigo_en_radio_y_una_denuncia(robot, monkeypatch):
    p = _calle(robot)
    p.truco_alternar("todos_hechizos")
    C.cuerpo(p)["magia"] = dict(v=1, oficio="mago", hechizos=[magia.CATACLISMO], dominio={magia.CATACLISMO: 50})
    monkeypatch.setattr(magia._AZAR, "random", lambda: .99)
    p.objetivo = centro = _enemigo(p, 17, 0, 300)
    otro = _enemigo(p, 19, 0, 300)
    p.personas.append(otro)
    fuera = _enemigo(p, 63, 0, 300)
    protegidos = [fuera]
    for campo, valor in (("tipo", "civil"), ("tipo", "aliado"), ("_familia_id", "hermano"),
                         ("edad", 17), ("tag", "mision"), ("rendido", True), ("hostil", False),
                         ("inofensivo", True), ("rehen", True), ("mapa", "otra"), ("id_red", 99)):
        q = _enemigo(p, 18, 0, 300)
        setattr(q, campo, valor)
        protegidos.append(q)
    assert OA.objetivos(p, 30, 10, 8) == (centro, otro)
    avisos = []
    monkeypatch.setattr(reaccion_magia, "avisar", lambda p: avisos.append(p.j.foco))
    a = magia.ficha(p, magia.CATACLISMO)
    _lanzar(robot, magia.CATACLISMO)
    assert centro.salud == otro.salud == 300 - 45
    assert all(q.salud == 300 for q in protegidos)
    assert avisos == [100 - a["coste"]] and p.j.t_ataque > 0
    p.objetivo = protegidos[1]
    _lanzar(robot, magia.CATACLISMO)
    assert p.j.foco == avisos[0] and len(avisos) == 1


def test_se_vuelve_a_comprobar_el_bando_entre_impactos(robot, monkeypatch):
    p = _calle(robot)
    p.objetivo = centro = _enemigo(p, 17, 0, 300)
    otro = _enemigo(p, 18, 0, 300)
    real = p.danar_persona

    def golpe(q, dano, **kw):
        real(q, dano, **kw)
        otro.hostil = False

    monkeypatch.setattr(p, "danar_persona", golpe)
    _lanzar(robot, magia.CATACLISMO)
    assert centro.muerto and otro.salud == 300


def test_cosecha_abastece_reservas_reales_incluso_con_trucos(robot):
    p = _calle(robot)
    _poner(p, "agua_infinita", "piezas_infinitas", "materiales_infinitos")
    claves = ("agua", "materiales", "piezas")
    antes = [RI.disponible(p, k) for k in claves]
    a = magia.ficha(p, magia.COSECHA)
    _lanzar(robot, magia.COSECHA)
    assert [RI.disponible(p, k) for k in claves] == [n + a["fuerza"] for n in antes]
    assert p.j.foco == 100 - a["coste"]
    p.j.foco = 0
    _lanzar(robot, magia.COSECHA)
    assert [RI.disponible(p, k) for k in claves] == [n + a["fuerza"] for n in antes]


def test_circulo_con_pacifismo_no_resucita_ni_cura_enemigos(robot):
    p = _calle(robot)
    p.cfg["pacifismo"] = True
    p.j.salud = p.j.salud_max - 1
    q, otro, caido, lejos = [Persona("aliado", x, 0) for x in (16, 17, 18, 140)]
    p.personas += [q, q, otro, caido, lejos]
    q.salud, otro.salud, otro.salud_max = 10, 39, 40
    caido.muerto, caido.salud = True, 0
    enemigo = _enemigo(p, 17, 0, 10)
    _lanzar(robot, magia.CIRCULO)
    assert p.j.salud == p.j.salud_max and q.salud == p.salud_max_aliado(q)
    assert otro.salud == 40 and enemigo.salud == 10 and lejos.salud == 50 and caido.salud == 0
    assert not set(magia.VIOLENTOS).intersection(magia.aprendidos(p))


def test_guardia_respeta_el_cuerpo_y_no_repite_la_baja(robot, monkeypatch):
    p = _calle(robot)
    p.truco_alternar("todos_hechizos")
    C.cuerpo(p)["magia"] = dict(v=1, oficio="mago", hechizos=[magia.GUARDIA], dominio={magia.GUARDIA: 50})
    monkeypatch.setattr(magia._AZAR, "random", lambda: .99)
    _poner(p, "concentracion_infinita")
    q = _enemigo(p, 17, 0, 10)
    p.danar_persona(q, 300)
    assert q.muerto
    cuerpo = copy.deepcopy(q.ciclo_vida)
    puntos = p.j.stats["enemigos"]
    botin = list(p.objetos)
    blanco = _enemigo(p, 18, 0, 300)
    civil = _enemigo(p, 16, 0, 100, "civil")
    _lanzar(robot, magia.GUARDIA)
    a = magia.ficha(p, magia.GUARDIA)
    assert len(p.sis.sombras.guardias) == 1
    p.eventos.emitir("tiempo", minutos=1, dt=a["intervalo"])
    assert blanco.salud == 294 and civil.salud == 100
    assert q.muerto and q.ciclo_vida == cuerpo and puntos == p.j.stats["enemigos"] and p.objetos == botin
    p.eventos.emitir("tiempo", minutos=10, dt=a["duracion"])
    assert not p.sis.sombras.guardias
    _lanzar(robot, magia.GUARDIA)
    assert p.j.t_ataque == 0 and not p.sis.sombras.guardias


def test_guardia_no_toma_inocentes_objetivos_de_historia_ni_restos_recolectados(robot):
    p = _calle(robot)
    for campo, valor in (("tipo", "civil"), ("tipo", "aliado"), ("edad", 16),
                         ("cuerpo_recolectado", True), ("tag", "mision"), ("_familia_id", "prima")):
        q = _enemigo(p, 16, 0, 0)
        q.muerto = True
        setattr(q, campo, valor)
    _lanzar(robot, magia.GUARDIA)
    assert not p.sis.sombras.guardias and p.j.foco == 100
    q = _enemigo(p, 17, 0, 0)
    q.muerto = True
    _lanzar(robot, magia.GUARDIA)
    assert len(p.sis.sombras.guardias) == 1
    blanco = _enemigo(p, 18, 0, 300)
    p.cfg["pacifismo"] = True
    p.eventos.emitir("tiempo", minutos=1, dt=5)
    assert not p.sis.sombras.guardias and blanco.salud == 300


def test_una_misma_vida_no_invoca_otra_sombra_al_recargar(robot):
    p = _calle(robot)
    q = _enemigo(p, 17, 0, 10)
    p.danar_persona(q, 300)
    assert q.muerto
    _lanzar(robot, magia.GUARDIA)
    assert len(p.sis.sombras.guardias) == 1
    vida = copy.deepcopy(q.ciclo_vida)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    p = robot.p
    p.app.pila[:] = [p]
    p.personas.clear()
    q2 = _enemigo(p, 17, 0, 0)
    q2.ciclo_vida, q2.muerto = vida, True
    p.j.foco = 100
    _lanzar(robot, magia.GUARDIA)
    assert not p.sis.sombras.guardias and p.j.foco == 100


def test_solo_viaja_el_aprendizaje_no_las_sombras(robot):
    p = escuela(robot)
    elegir(robot, "Practicar como mago")
    elegir(robot, "Aprender Sutura")
    elegir(robot, "Estudiar Guardia")
    elegir(robot, "Estudiar Cosecha")
    p.app.pila[:] = [p]
    p.j.x, p.j.y = 15., 0.
    q = _enemigo(p, 17, 0, 0)
    q.muerto = True
    _lanzar(robot, magia.GUARDIA)
    assert p.sis.sombras.guardias
    _poner(p, "legado_epocas")
    ir(p, "casa_abuela")
    assert not p.sis.sombras.guardias and magia.GUARDIA in magia.aprendidos(p)
    antes = RI.disponible(p, "piezas")
    _lanzar(robot, magia.COSECHA)
    assert RI.disponible(p, "piezas") > antes


@pytest.mark.parametrize("idioma", ("de", "en", "pl", "pt", "ru", "vi", "zh"))
def test_lecciones_y_efectos_se_traducen(idioma, monkeypatch):
    tabla = _fragmento(idioma, "magia_mayor")
    assert tabla.keys() == _fragmento("en", "magia_mayor").keys()
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar(idioma) == idioma
        for frase, traduccion in tabla.items():
            assert _huecos(frase) == _huecos(traduccion) and i18n.tr(frase) == traduccion
    finally:
        i18n.cargar(anterior)
