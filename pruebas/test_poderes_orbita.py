"""Las mejoras orbitales solo afectan a quien las eligió y duran turnos reales."""
import json

import pygame
import pytest

from juego import ciclo_vida as C, espiritu, i18n, poderes_orbita as PO
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_comunidades import elegir, fila
from pruebas.test_idiomas_familia_diario import _fragmento, _huecos


def _mapa(robot, *trucos):
    p = _partida(robot, epoca_orbita=True, epoca_magia=True)
    _poner(p, *trucos)
    estado = dict(salud=60, energia=100)
    avisos = []
    PO.abrir(p, estado, lambda: True, avisos.append)
    return p, estado, avisos


def test_los_implantes_gastan_piezas_una_vez_y_se_conservan(robot):
    p, e, avisos = _mapa(robot)
    p.j.objetos["componentes_vehiculo"] = 2
    elegir(robot, "Elegir Biónica")
    antes = len(avisos)
    elegir(robot, "Instalar Coraza")
    assert not PO.blindaje(p, e) and len(avisos) == antes
    instalar = fila(p, "Instalar Tobillos")
    assert instalar.ayuda
    elegir(robot, "Instalar Tobillos")
    instalar.accion()
    assert PO.paso(p, e) == 1 and p.j.objetos["componentes_vehiculo"] == 1
    _poner(p, "piezas_infinitas")
    p.app.pila[-1].refrescar(False)
    elegir(robot, "Instalar Coraza")
    elegir(robot, "Instalar Brazo")
    assert p.j.objetos["componentes_vehiculo"] == 1 and e["energia"] == 100
    copia = json.loads(json.dumps(e))
    assert PO.paso(p, copia) == 1 and PO.blindaje(p, copia) == 4 and PO.ataque(p, copia) == 5
    elegir(robot, "Elegir Psiónica")
    robot.tecla(pygame.K_ESCAPE)
    assert PO.paso(p, e) == 1
    elegir(robot, "Elegir Psiónica")
    elegir(robot, "Sí, cambiar")
    assert not PO.paso(p, e) and not PO.blindaje(p, e) and not PO.ataque(p, e)
    elegir(robot, "Elegir Biónica")
    elegir(robot, "Sí, cambiar")
    assert PO.paso(p, e) == 1 and PO.blindaje(p, e) == 4


def _estacion(robot):
    robot.tecla(pygame.K_m)
    elegir(robot, "Vida de otras épocas")
    elegir(robot, "Estación Meridiano")
    return robot.p.app.pila[-1]


def test_en_la_estacion_la_zancada_respeta_las_paradas_y_se_guarda(robot):
    p = _partida(robot, epoca_orbita=True, epoca_magia=True)
    p.j.objetos["componentes_vehiculo"] = 3
    mapa = _estacion(robot)
    robot.tecla(pygame.K_i)
    elegir(robot, "Elegir Biónica")
    elegir(robot, "Instalar Tobillos")
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_RIGHT, pygame.KMOD_SHIFT)
    assert mapa.pos == (2, 0)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    robot.app.pila[:] = [robot.p]
    mapa = _estacion(robot)
    assert mapa.pos == (2, 0) and PO.paso(robot.p, mapa.d) == 1
    robot.tecla(pygame.K_RIGHT)
    robot.tecla(pygame.K_RIGHT, pygame.KMOD_SHIFT)
    assert mapa.pos == mapa.puntos[1]


def test_en_el_remolcador_disparar_aplica_defensa_y_ataque_en_el_mismo_turno(robot):
    p = _partida(robot, epoca_orbita=True, epoca_magia=True)
    _poner(p, "piezas_infinitas", "poderes_compatibles")
    e = espiritu.estado(p)["meridiano"] = dict(v=1, salud=100, energia=100, sector=1,
                                               patrulla={"humano": dict(salud=70, pos=[1, 0])})
    mapa = _estacion(robot)
    robot.tecla(pygame.K_i)
    elegir(robot, "Instalar Coraza")
    elegir(robot, "Aprender Pulso")
    elegir(robot, "Activar Pulso")
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_SPACE)
    assert mapa.patrulla["humano"]["salud"] == 70 - mapa.reglas["ataque"] - 9
    assert e["salud"] == 100 - mapa.reglas["dano"] + 4 and e["poderes"]["turnos"]["pulso"] == 2


def test_tecnicas_defensivas_y_evasion_expiran_en_su_turno(robot):
    p, e, _ = _mapa(robot)
    elegir(robot, "Elegir Psiónica")
    elegir(robot, "Aprender Pantalla")
    elegir(robot, "Activar Pantalla")
    elegir(robot, "Aprender Senda")
    elegir(robot, "Activar Senda")
    assert e["energia"] == 34 and PO.blindaje(p, e) == 8 and PO.evadir(p, e)
    PO.gastar_turno(e)
    assert PO.evadir(p, e)
    PO.gastar_turno(e)
    assert not PO.evadir(p, e) and PO.blindaje(p, e) == 8
    PO.gastar_turno(e)
    assert not PO.blindaje(p, e)


def test_los_trucos_combinan_sin_regalar_conocimiento_ni_saltar_pacifismo(robot):
    p, e, _ = _mapa(robot, "piezas_infinitas")
    elegir(robot, "Elegir Biónica")
    elegir(robot, "Instalar Coraza")
    _poner(p, "poderes_compatibles", "todos_hechizos", "concentracion_infinita")
    p.app.pila[-1].refrescar(False)
    elegir(robot, "Aprender Pantalla")
    elegir(robot, "Activar Pantalla")
    elegir(robot, "Activar Zancada")
    elegir(robot, "Activar Remiendo")
    elegir(robot, "Activar Lanza")
    assert e["energia"] == 86 and e["salud"] == 90
    assert PO.paso(p, e) == 2 and PO.ataque(p, e) == 12 and PO.blindaje(p, e) == 12
    assert set(e["poderes"]["aprendidos"]) == {"coraza", "pantalla"}
    p.cfg["pacifismo"] = True
    assert not PO.ataque(p, e)
    p.truco_alternar("todos_hechizos")
    assert not PO.paso(p, e) and PO.blindaje(p, e) == 12
    p.truco_alternar("poderes_compatibles")
    assert PO.blindaje(p, e) == 4


def test_una_curacion_real_no_se_cobra_dos_veces_ni_con_salud_llena(robot):
    p, e, _ = _mapa(robot)
    elegir(robot, "Elegir Magia estelar")
    elegir(robot, "Aprender Remiendo")
    e.update(energia=19, salud=95)
    elegir(robot, "Activar Remiendo")
    assert e["salud"] == 95 and e["energia"] == 19
    e["energia"] = 70
    curar = fila(p, "Activar Remiendo").accion
    curar()
    curar()
    elegir(robot, "Activar Remiendo")
    assert e["salud"] == 100 and e["energia"] == 50
    assert e["poderes"]["aprendidos"] == ["remiendo"]


def test_ordenes_viejas_no_cruzan_los_limites_de_edad_sesion_o_configuracion(robot):
    p, e, _ = _mapa(robot, "poderes_compatibles", "todos_hechizos")
    antigua = fila(p, "Activar Remiendo").accion
    f = C.cuerpo(p)
    f["edad_dias"] = 15 * C.ANIO
    antigua()
    assert not PO.opciones(p, e, lambda: True, lambda texto: None)
    f["edad_dias"] = 36 * C.ANIO
    p.cfg["epoca_orbita"] = False
    antigua()
    p.cfg["epoca_orbita"] = True
    p.en_servidor = True
    try:
        antigua()
    finally:
        p.en_servidor = False
    p.truco_alternar("todos_hechizos")
    antigua()
    assert e == dict(salud=60, energia=100)


def test_ficha_imposible_y_mapa_cerrado_no_regalan_mejoras(robot):
    p, e, _ = _mapa(robot, "poderes_compatibles", "todos_hechizos")
    mapa = p.app.pila[-1]
    activar = fila(p, "Activar Zancada").accion
    registro = next(r for r in p.datos["poderes_orbita"] if r["id"] == "zancada")
    n = registro["fuerza"]
    try:
        registro["fuerza"] = -1
        activar()
    finally:
        registro["fuerza"] = n
    p.app.cerrar(mapa)
    activar()
    assert e == dict(salud=60, energia=100)
    e["poderes"] = {"v": 1, "via": "magia", "turnos": {"zancada": 999}, "aprendidos": ["zancada"]}
    assert not PO.paso(p, e)


def test_revisar_el_precio_y_el_permiso_del_mapa_antes_de_cobrar(robot):
    p, e, _ = _mapa(robot, "poderes_compatibles", "piezas_infinitas", "todos_hechizos", "concentracion_infinita")
    p.j.objetos["componentes_vehiculo"] = 5
    instalar = fila(p, "Instalar Brazo").accion
    activar = fila(p, "Activar Lanza").accion
    p.truco_alternar("concentracion_infinita")
    p.truco_alternar("piezas_infinitas")
    instalar()
    activar()
    assert p.j.objetos["componentes_vehiculo"] == 5 and e == dict(salud=60, energia=100)
    p.app.pila[-1].refrescar(False)
    activar = fila(p, "Activar Lanza").accion
    p.cfg["pacifismo"] = True
    activar()
    assert not PO.ataque(p, e) and e["energia"] == 100
    p.app.cerrar()
    vigente = True
    PO.abrir(p, e, lambda: vigente, lambda texto: None)
    vigente = False
    elegir(robot, "Activar Remiendo")
    assert e == dict(salud=60, energia=100)


@pytest.mark.parametrize("idioma", ("de", "en", "pl", "pt", "ru", "vi", "zh"))
def test_ayudas_y_nombres_de_orbita(monkeypatch, idioma):
    original = _fragmento("en", "poderes_orbita")
    textos = _fragmento(idioma, "poderes_orbita")
    assert textos.keys() == original.keys()
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar(idioma) == idioma
        for origen, destino in textos.items():
            assert destino.strip() and _huecos(origen) == _huecos(destino)
            assert i18n.tr(origen) == destino
    finally:
        i18n.cargar(anterior)
