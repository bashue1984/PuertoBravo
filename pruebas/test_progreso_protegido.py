"""Mínimos nativos por cuerpo: permisos, menús, mapas, carga y sucesión."""
import copy
import json

import pygame
import pytest

from juego import ciclo_vida as C, progreso_protegido as P, menus_trucos as MT, trucos as T
from juego import herencia_personaje as H
from juego.entidades import Jugador, Persona
from pruebas.test_herencia_personaje import hijo, perfil, elegir


def preparar(robot, activar=True):
    robot.nueva_partida()
    p = robot.p
    p.cfg["permitir_trucos"] = True
    C.cuerpo(p)
    if activar:
        p.truco_alternar(P.TRUCO)
        assert p.truco(P.TRUCO)
    return p


def test_permitir_no_activa_ni_marca_y_antes_del_umbral_no_bloquea(robot):
    p = preparar(robot, False)
    p.j.animo = 100
    p.j.animo = 20
    p.j.hab["punteria"] = 6000
    p.j.hab["punteria"] = 20
    assert p.j.animo == 20 and p.j.hab["punteria"] == 20
    assert not p.trucos_marcada() and P.CLAVE not in C.cuerpo(p)
    p.truco_alternar(P.TRUCO)
    assert p.trucos_marcada()
    p.j.animo = 99
    p.j.animo = 30
    assert p.j.animo == 30


@pytest.mark.parametrize("campo", sorted(P.ATRIBUTOS))
def test_estadisticas_directas_conservan_el_mayor_valor_y_no_nan(robot, campo):
    p = preparar(robot)
    setattr(p.j, campo, 150.5)
    for v in (120, 0, -1, float("nan"), float("inf"), None, False):
        setattr(p.j, campo, v)
        assert getattr(p.j, campo) == 150.5
    setattr(p.j, campo, 180)
    setattr(p.j, campo, 175)
    assert getattr(p.j, campo) == 180


@pytest.mark.parametrize("ruta", ["vida_prot.forma", "joyeria.habilidad", "trucos.espiritu"])
def test_valores_anidados_y_sustitucion_del_mapa_preservan_minimos(robot, ruta):
    p = preparar(robot)
    grupo, clave = P.ruta(ruta)
    P.poner(p, ruta, 120)
    getattr(p.j, grupo)[clave] = 20
    assert P.valor(p, ruta) == 120
    nuevo = {"otro": 1}
    if grupo == "trucos":
        nuevo["activos"] = list(p.tru()["activos"])
    setattr(p.j, grupo, nuevo)
    assert P.valor(p, ruta) == 120


@pytest.mark.parametrize("operacion", ["item", "update", "ior", "pop", "clear", "del", "replace"])
def test_experiencia_no_se_reduce_con_mutaciones_de_diccionario(robot, operacion):
    p = preparar(robot)
    p.j.hab["punteria"] = 7200
    p.j.hab["prueba_sin_umbral"] = 3
    if operacion == "item":
        p.j.hab["punteria"] = 1
    elif operacion == "update":
        p.j.hab.update({"punteria": 1})
    elif operacion == "ior":
        p.j.hab |= {"punteria": 1}
    elif operacion == "pop":
        assert p.j.hab.pop("punteria") == 7200
    elif operacion == "clear":
        p.j.hab.clear()
    elif operacion == "del":
        del p.j.hab["punteria"]
    else:
        p.j.hab = {"punteria": 1}
    assert p.j.hab["punteria"] == 7200 and p.nivel("punteria") == 10
    assert p.j.hab.setdefault("punteria", 1) == 7200
    p.j.hab["punteria"] = 8400
    assert p.j.hab.get("punteria") == 8400


def test_mutadores_sin_umbral_y_popitem_conservan_semantica_normal(robot):
    p = preparar(robot)
    p.j.hab = {"punteria": 6000, "otra": 20}
    assert p.j.hab.popitem() == ("otra", 20)
    assert p.j.hab.setdefault("otra", 30) == 30
    assert p.j.hab.pop("otra") == 30
    assert p.j.hab.pop("ausente", 8) == 8
    with pytest.raises(KeyError):
        p.j.hab.pop("ausente")
    with pytest.raises(TypeError):
        p.j.hab.pop("ausente", 1, 2)
    with pytest.raises(KeyError):
        p.j.hab.popitem()
    assert dict(p.j.hab.items())["punteria"] == 6000


@pytest.mark.parametrize("como", ["interruptor", "permiso", "servidor"])
def test_quitar_es_inmediato_y_poner_recupera_el_pico_sin_fotogramas(robot, como):
    p = preparar(robot)
    p.j.animo = 130
    p.j.hab["punteria"] = 7800
    if como == "interruptor":
        p.truco_alternar(P.TRUCO)
    elif como == "permiso":
        p.cfg["permitir_trucos"] = False
    else:
        p.en_servidor, p.sv = True, {"info": {"trucos_nivel": "personaje"}}
    p.j.animo = 20
    p.j.hab["punteria"] = 5
    assert p.j.animo == 20 and p.j.hab["punteria"] == 5
    if como == "interruptor":
        p.truco_alternar(P.TRUCO)
    elif como == "permiso":
        p.cfg["permitir_trucos"] = True
    else:
        p.en_servidor = False
    assert p.j.animo == 130 and p.j.hab["punteria"] == 7800


def test_guardado_normal_carga_y_copia_no_guardan_enlaces_ni_controladores(robot):
    p = preparar(robot)
    p.j.animo = 140
    p.j.hab["punteria"] = 7400
    ident = C.cuerpo(p)["id"]
    datos = copy.deepcopy(p.a_dict())
    assert type(datos["jugador"]["hab"]) is dict
    assert type(datos["jugador"]["trucos"]) is dict
    assert P.VINCULO not in datos["jugador"]
    json.dumps(datos)
    copia = copy.deepcopy(p.j)
    assert P.politica(copia) is None and type(copia.hab) is dict
    copia.animo = 1
    assert p.j.animo == 140
    # La carga debe restaurar el mínimo del cuerpo guardado, no uno de la instancia abandonada.
    datos["jugador"]["animo"] = 15
    datos["jugador"]["hab"]["punteria"] = 2
    p.app.empezar_partida(datos)
    q = p.app.partida
    assert C.cuerpo(q)["id"] == ident and q.j.animo == 140 and q.j.hab["punteria"] == 7400
    assert isinstance(q.j.hab, P.Mapa)
    q.j.hab.update(punteria=1)
    assert q.j.hab["punteria"] == 7400


def test_carga_otro_cuerpo_no_hereda_minimos_y_un_mapa_viejo_no_gobierna_el_nuevo(robot):
    p = preparar(robot)
    p.j.animo = 150
    viejo = p.j.hab
    datos = copy.deepcopy(p.j.a_dict())
    nuevo = C.nuevo_cuerpo(p, edad=30)
    datos["ciclo_vida"]["jugador"] = nuevo
    datos["animo"], datos["hab"] = 40, {"punteria": 50}
    p.j.de_dict(datos)
    assert C.cuerpo(p)["id"] == nuevo["id"]
    assert p.j.animo == 40 and p.j.hab["punteria"] == 50
    assert P.CLAVE not in nuevo or "animo" not in nuevo[P.CLAVE]["minimos"].get("atributos", {})
    viejo["punteria"] = 9000
    assert p.j.hab["punteria"] == 50


def test_solo_protagonista_vivo_no_necesidades_cifras_ni_npcs(robot):
    p = preparar(robot)
    for campo in ("hambre", "sed", "sueno", "suciedad", "estrellas", "dinero", "banco"):
        setattr(p.j, campo, 100)
        setattr(p.j, campo, 1)
        assert getattr(p.j, campo) == 1
    p.mv()["estres"] = 100
    p.mv()["estres"] = 1
    assert p.mv()["estres"] == 1
    npc = Persona("civil", 0, 0)
    npc.salud = 100
    npc.salud = 1
    assert npc.salud == 1
    p.j.animo = 150
    C.cuerpo(p)["muerto"] = True
    p.j.salud = 0
    p.j.animo = 20
    assert p.j.salud == 0 and p.j.animo == 20


def test_menus_nativos_anuncian_minimo_y_no_recortan_xp_superior(robot):
    p = preparar(robot)
    p.j.hab["punteria"] = 7200
    MT._habilidades(p, T.POR_ID["habilidades"])
    menu = p.app.pila[-1]
    menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto.startswith("Puntería:"))
    assert "mínimo 7200" in menu.opciones[menu.i].texto
    robot.tecla(pygame.K_LEFT)
    assert p.j.hab["punteria"] == 7200
    robot.tecla(pygame.K_RIGHT)
    assert p.j.hab["punteria"] == 7800 and p.nivel("punteria") == 10
    p.app.cerrar(menu)
    p.j.animo = 150
    MT._estadisticas(p, T.POR_ID["estadisticas"])
    menu = p.app.pila[-1]
    menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto.startswith("Ánimo:"))
    robot.tecla(pygame.K_LEFT)
    assert p.j.animo == 150
    robot.tecla(pygame.K_RIGHT)
    assert p.j.animo == 160 and "mínimo 160" in menu.opciones[menu.i].texto


@pytest.mark.parametrize("heredero", [False, True])
def test_sucesion_archiva_minimos_sin_adjudicarlos_a_otra_persona(robot, heredero):
    p = preparar(robot)
    p.j.animo = 155
    anterior = C.cuerpo(p)["id"]
    if heredero:
        sucesor = hijo(p)
    else:
        p.cfg[H.PREFERENCIAS] = perfil()
    p.truco_alternar(P.TRUCO)
    p.j.salud = 0
    assert H.muerte_natural(p)
    if heredero:
        elegir(robot, "Continuar con " + sucesor["nombre"])
    q = robot.p
    assert q is not p and C.cuerpo(q)["id"] != anterior
    assert P.CLAVE not in C.cuerpo(q)
    assert q.j.animo != 155


def test_registro_futuro_o_ajeno_no_se_sobrescribe(robot):
    p = preparar(robot)
    r = {"v": 90, "persona": "otra", "dato": [1, 2]}
    C.cuerpo(p)[P.CLAVE] = copy.deepcopy(r)
    p.j.animo = 150
    p.j.animo = 20
    assert p.j.animo == 20 and C.cuerpo(p)[P.CLAVE] == r


def test_control_negativo_detecta_perdida_del_pico(robot, monkeypatch):
    p = preparar(robot)
    p.j.hab["punteria"] = 7200
    monkeypatch.setattr(P.Progreso, "ajustar", lambda self, j, grupo, clave, valor: valor)
    p.j.hab["punteria"] = 1
    with pytest.raises(AssertionError):
        assert p.j.hab["punteria"] == 7200


@pytest.mark.parametrize("contexto", ["permiso", "servidor"])
@pytest.mark.parametrize("escritura", ["referencia", "mapa"])
def test_reactivar_y_escribir_sin_lectura_captura_el_valor_actual(robot, contexto, escritura):
    p = preparar(robot)
    p.j.animo = 130
    p.j.hab["punteria"] = 7800
    guardado = p.j.hab
    if contexto == "permiso":
        p.cfg["permitir_trucos"] = False
    else:
        p.en_servidor, p.sv = True, {"info": {"trucos_nivel": "personaje"}}
    p.j.animo = 150
    guardado["punteria"] = 9000
    if contexto == "permiso":
        p.cfg["permitir_trucos"] = True
    else:
        p.en_servidor = False
    p.j.animo = 20
    if escritura == "referencia":
        guardado["punteria"] = 1
    else:
        p.j.hab = {"punteria": 1}
    assert p.j.animo == 150 and p.j.hab["punteria"] == 9000


def test_no_inventa_picos_del_periodo_apagado_ya_perdidos(robot):
    p = preparar(robot)
    p.j.animo = 130
    p.cfg["permitir_trucos"] = False
    p.j.animo = 180
    p.j.animo = 20
    p.cfg["permitir_trucos"] = True
    p.j.animo = 10
    assert p.j.animo == 130


@pytest.mark.parametrize("marca", ["_herencia_iniciada", "_herencia_consumida"])
def test_no_restaurar_salud_de_una_vida_ya_archivada(robot, marca):
    p = preparar(robot)
    p.j.salud_max = p.j.salud = 150
    setattr(p, marca, True)
    p.j.salud = 0
    assert p.j.salud == 0
