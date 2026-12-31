"""Un día no decide el destino de una vida. Solo cuentan decisiones propias."""
import copy
import json

import pygame

from juego import ayuda_alienigena as AV, ciclo_vida as C, defensa_propia, espiritu_estado
from juego import justicia_npc as J, karma_vidas as K, necesidades_npc, trucos_armas, trucos_robo
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_182_trucos import _enemigo
from pruebas.test_ayuda_alienigena import calle
from pruebas.test_ayuda_bano import _calle, _pedir
from pruebas.test_cheats_guerras_persistentes import _escena
from pruebas.test_cheats_robo import _bolsillo
from pruebas.test_espiritu_core import partida, entrar
from pruebas.test_necesidades_npc import _persona


def test_mesura_sin_crear_memoria_por_consultar_ni_por_pasar_tiempo(robot):
    p = partida(robot)
    q = _persona(p)
    K.avanzar(p, 40000)
    assert K.balance(p) == K.balance(p, q) == 0 and K.destino(p) == "libre"
    assert p.j.comunidad.alma == {} and not getattr(q, "ciclo_vida", None)
    assert not K.registrar(p, acto="inexistente")
    assert K.registrar(p, acto="agresion")
    assert K.registrar(p, acto="robo")
    assert K.registrar(p, acto="muerte")
    for _ in range(150):
        assert not K.registrar(p, acto="conquista")
        assert not K.registrar(p, acto="muerte")
    assert K.balance(p) == -3 and K.riesgo(p) == 0 and K.destino(p) == "libre"
    assert not espiritu_estado.retorno(p) and not espiritu_estado.datos(p)["revelada"]
    assert K.registrar(p) and not K.registrar(p)
    assert K.balance(p) == -2 and K.registrar(p, acto="rescate")
    assert K.balance(p) == 0 and K.registrar(p, acto="rescate")
    assert K.balance(p) == 2 and K.destino(p) == "libre"
    K.avanzar(p, C.ANIO * 12)
    assert K.riesgo(p) == 0 and K.destino(p) == "libre"


def test_diez_anos_no_diez_instantes_y_cambio_de_rumbo(robot):
    p = partida(robot, trucos=False)
    q = _persona(p)
    for _ in range(10):
        assert K.registrar(p, acto="muerte")
        assert K.registrar(p, q, "ayuda")
        assert K.riesgo(p) == 0 and K.destino(p, q) == "libre"
        K.avanzar(p, C.ANIO)
    assert K.destino(p) == "infierno" and K.destino(p, q) == "cielo"
    assert 0 < K.riesgo(p) < 1 and K.riesgo(p, q) == 0
    inicial = K.riesgo(p)
    for _ in range(6):
        K.registrar(p, acto="muerte")
        K.avanzar(p, C.ANIO)
    assert K.riesgo(p) > inicial
    for _ in range(13):
        K.registrar(p, acto="rescate")
        K.avanzar(p, C.ANIO)
    assert K.destino(p) == "cielo" and K.riesgo(p) == 0
    assert len(espiritu_estado.datos(p)["karma_vidas"]["anos"]) <= 20
    assert K.destino(p, q) == "libre" and K.balance(p, q) == 0
    assert "cielo" in K.descripcion(p)


def test_persiste_en_el_alma_y_en_cuerpos_independientes(robot):
    p = partida(robot, trucos=False)
    q = _persona(p)
    for _ in range(10):
        K.registrar(p, acto="rescate")
        K.registrar(p, q, "muerte")
        K.avanzar(p, C.ANIO)
    datos = json.loads(json.dumps(necesidades_npc.guardar_persona(q)))
    otro = _persona(p)
    necesidades_npc.cargar_persona(otro, datos)
    anterior = C.cuerpo(p, otro)
    anterior["muerto"] = True
    assert K.destino(p, anterior) == "infierno" and K.riesgo(p, {"cuerpo": anterior}) > 0
    nuevo = C.nuevo_cuerpo(p, 18)
    K.renovar(anterior, nuevo)
    K.registrar(p, nuevo, "ayuda")
    assert K.balance(p, nuevo) == K.balance(p, anterior) + 1
    c = C.cuerpo(p)
    assert K.balance(p, c) == 20
    entrar(p)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    p = robot.p
    assert K.destino(p) == "cielo" and p.sis.espiritu.reencarnar()
    assert c["id"] != C.cuerpo(p)["id"] and K.balance(p) == 20


def test_agresor_robado_y_muerte_defensiva_una_vez_sin_confundir_la_ley(robot):
    p = partida(robot, defensa_propia=True)
    q = _bolsillo(_enemigo(p, p.j.x + 1, p.j.y))
    assert defensa_propia.recibir(p, q)
    assert K.balance(p) == 0 and K.balance(p, q) == -1
    assert trucos_robo._tomar(p, q)
    assert K.balance(p) == -2
    assert defensa_propia.legitima(p, q)
    p.danar_persona(q, 100000)
    assert q.muerto and K.balance(p) == -3 and K.destino(p) == "libre"
    assert not p.j.estrellas


def test_un_tercero_y_el_entorno_no_son_el_jugador(robot):
    p = partida(robot)
    a, b, c = [_persona(p) for _ in range(3)]
    p.herir_por_otro(a, 10000, b)
    assert a.muerto and K.balance(p, b) == -3 and K.balance(p) == 0
    trucos_armas.con_area(p, False, False, p.danar_persona, c, 10000)
    assert c.muerto and K.balance(p) == 0
    d = _persona(p)
    d.crisis_cotidiana = {"tipo": "espiritu", "minutos": 5}
    assert J.registrar(p, d, p.j, tipo="ataque", evento="prueba", testigo=True)
    assert K.balance(p, d) == 0
    p._cm_autor_npc = d
    d.crisis_cotidiana = {}
    p.danar_persona(_persona(p), 10000)
    assert K.balance(p, d) == -3 and K.balance(p) == 0


def test_mision_de_ayuda_y_saldo_de_la_persona_que_ayuda(robot):
    p = _calle(robot)
    _pedir(p, "Pablo", 70)
    robot.tecla(pygame.K_i)
    _elegir(robot, "Peticiones de ayuda")
    _elegir(robot, "Pablo")
    assert K.balance(p) == 1


def test_vecino_rescata_sin_prestar_su_karma_al_protagonista(robot):
    p, q = calle(robot)
    AV._resolver(p, q)
    assert K.balance(p, q) == 2 and K.balance(p) == 0


def test_banco_de_alimentos_y_reloj_compartido_sin_duplicar_dias(robot):
    p = partida(robot, vida_realista=True)
    p.sis.puesto_mercado.ayudar("banco")
    assert K.balance(p) == 1
    p.sis.puesto_mercado.ayudar("banco")
    assert K.balance(p) == 1
    p.dia += 2
    C.dia(p)
    C.dia(p)
    assert espiritu_estado.datos(p)["dias_karma"] == 2
    p.sis.puesto_mercado.ayudar("banco")
    assert K.balance(p) == 2


def test_toma_de_barrio_por_la_fuerza(robot):
    p, b = _escena(robot)
    assert K.balance(p) == 0
    p._guerra_ganada()
    assert b["id"] in p.j.territorios and K.balance(p) == -3


def test_partida_remota_no_registra_actos(robot, monkeypatch):
    p = partida(robot)
    antes = copy.deepcopy(p.j.comunidad.alma)
    monkeypatch.setattr(p, "en_servidor", True)
    assert not K.registrar(p, acto="robo")
    K.avanzar(p, 4000)
    assert p.j.comunidad.alma == antes
