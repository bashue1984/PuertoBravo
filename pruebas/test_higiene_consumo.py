"""Higiene solo del jugador y consumo elegido con necesidades desactivadas."""
import copy
import json
from types import SimpleNamespace

import pytest

from juego import compra as C, ciclo_vida, necesidades_npc as N
from juego import menus_lugar as ML, menus_cocina as MC, necesidades
from juego import trucos as T, trucos_supervivencia as S
from test_182_trucos import _partida, _poner
from test_necesidades_npc import _persona
from test_171_cocina import _opcion


def preparar(robot, modo="truco"):
    p = _partida(robot, vida_realista=modo != "apagada", horarios="nada", cafeina="apagado")
    if modo == "truco":
        _poner(p, "sin_necesidades")
    p.j.hambre = p.j.sed = p.j.sueno = 0
    p.j.salud = p.j.salud_max
    return p


def test_higiene_interruptor_limpia_al_instante_y_vuelve_a_ensuciar_al_quitarlo(robot):
    p = preparar(robot, "normal")
    p.j.suciedad = 99
    assert p.apesta() and p.sucio()
    assert not p.truco_guardado("sin_suciedad")
    _poner(p, "sin_suciedad")
    assert p.j.suciedad == 0 and p.limpio() and not p.sucio() and not p.apesta()
    hambre = p.j.hambre
    p.pasar_necesidades(120)
    assert p.j.suciedad == 0 and p.j.hambre > hambre
    _poner(p, "sin_necesidades")
    p.pasar_necesidades(120)
    assert p.j.suciedad == p.j.hambre == p.j.sed == 0
    p.truco_alternar("sin_suciedad")
    p.pasar_necesidades(120)
    assert p.j.suciedad > 0 and p.j.hambre == 0


def test_higiene_guardado_permisos_red_y_efectos_de_olor(robot):
    p = preparar(robot, "normal")
    _poner(p, "sin_suciedad")
    p.j.suciedad = 99
    S.paso(p, 0)
    assert p.j.suciedad == 0
    guardado = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(guardado)
    q = robot.p
    assert q.truco("sin_suciedad")
    q.j.suciedad = 99
    local = next(l for l in q.lugares.values() if l.tipo in necesidades.AJ.lista("locales_exigentes"))
    assert q.portero_no_deja(local) == "" and q.j.suciedad == 0
    for modo in ("permiso", "servidor", "pendiente", "amigos"):
        q.cfg["permitir_trucos"] = modo != "permiso"
        q.en_servidor = modo == "servidor"
        q.app.enlace = object() if modo == "pendiente" else None
        q.red = SimpleNamespace(conectado=True) if modo == "amigos" else None
        q.j.suciedad = 99
        assert not S.higiene(q) and q.j.suciedad == 99 and q.apesta()
    q.cfg["permitir_trucos"] = True
    q.en_servidor, q.app.enlace, q.red = False, None, None
    assert S.higiene(q) and q.j.suciedad == 0


@pytest.mark.parametrize("tipo,accion,total", [("gimnasio", "ducha", True), ("bar", "lavarse", False)])
def test_npcs_se_ensucian_y_se_lavan_con_su_dinero_aunque_jugador_limpio(robot, tipo, accion, total):
    p = preparar(robot, "normal")
    _poner(p, "sin_suciedad", "sin_necesidades")
    l = next(l for l in p.mundo.lugares.values() if l.tipo == tipo and N._abierto(p, l))
    q = _persona(p, lugar=l, dinero=100 if total else 0)
    q.tag = "no_abandonar_mision"
    q.suciedad = 20
    p.pasar_horas(1)
    assert q.suciedad > 20 and p.j.suciedad == 0
    q.tag = None
    q.suciedad = 99
    assert N.persona(p, q, .05)
    a = copy.deepcopy(q.necesidades_npc)
    assert a["fase"] == "cuidado" and a["oferta"]["accion"] == accion
    assert q.suciedad == 99
    N.avanzar(p, a["restante"])
    assert q.suciedad == 0 if total else necesidades.AJ("aseo_minimo") <= q.suciedad < 99
    assert q.tr_bolsillo["dinero"] == (100 - necesidades.AJ.entero("ducha_gimnasio_precio") if total else 0)
    assert p.j.suciedad == 0


@pytest.mark.parametrize("modo", ["apagada", "truco"])
def test_todos_los_alimentos_y_bebidas_consumen_una_unidad_sin_hambre(robot, modo):
    p = preparar(robot, modo)
    comidos = bebidas = 0
    for prod in C.productos(p):
        lote = {"id": prod["id"], "n": 2, "cad": 0}
        info = p.lote_info(lote)
        if not info["comestible"] or info.get("aseo") or info.get("perfume"):
            continue
        p.j.salud = p.j.salud_max
        p.j.hambre = p.j.sed = 0
        lotes = [lote]
        assert p.comer_lote(lotes, lote), prod["id"]
        assert lote["n"] == 1 and lotes == [lote]
        assert p.j.salud <= p.j.salud_max and p.j.hambre == p.j.sed == 0
        comidos += 1
        bebidas += bool(info["bebida"])
    assert comidos >= 10 and bebidas >= 2
    plato = {"plato": True, "nombre": "Guiso de prueba", "n": 2, "hambre": 20, "salud": 10}
    assert p.comer_lote([plato], plato) and plato["n"] == 1


@pytest.mark.parametrize("modo", ["apagada", "truco"])
def test_restaurante_y_botella_cobran_tambien_sin_hambre_ni_sed(robot, modo):
    p = preparar(robot, modo)
    p.j.dinero = 1000
    for c in [
        {"nombre": "Comida", "precio": 12, "salud": 20},
        {"nombre": "Menú", "precio": 19, "hambre": 50, "sed": 20, "salud": 10},
        {"nombre": "Zumo", "tipo": "bebida", "precio": 5, "sed": 30},
    ]:
        saldo = p.j.dinero
        ML._comprar_comida(p, c)()
        assert p.j.dinero == saldo - c["precio"] and p.j.salud == p.j.salud_max
    saldo = p.j.dinero
    ML._agua(p)[0].accion()
    assert p.j.dinero == saldo - p.precio("agua", 1)
    p.j.dinero = p.j.banco = 0
    ML._comprar_comida(p, {"nombre": "Comida", "precio": 12, "salud": 20})()
    assert p.j.dinero == p.j.banco == 0


@pytest.mark.parametrize("modo", ["apagada", "truco"])
def test_agua_de_cocina_disponible_y_consumida_con_sonido(robot, monkeypatch, modo):
    p = preparar(robot, modo)
    sonidos = []
    monkeypatch.setattr(p.mez, "sonar", lambda nombre, *a, **kw: sonidos.append(nombre))
    m = MC.menu_cocina(p, p.lugares["casa_abuela"])
    _opcion(m, "Beber agua del grifo").accion()
    assert "beber" in sonidos and p.j.sed == 0


def test_necesidades_normales_permiten_consumir_y_cobrar_sin_ganas(robot):
    p = preparar(robot, "normal")
    lotes = [{"id": "sandwich", "n": 2, "cad": 0}]
    assert p.comer_lote(lotes, lotes[0]) and lotes[0]["n"] == 1
    saldo = p.j.dinero
    ML._comprar_comida(p, {"nombre": "Comida", "precio": 1, "salud": 10})()
    ML._agua(p)[0].accion()
    assert p.j.dinero == saldo - 1 - p.precio("agua", 1)
    assert p.j.salud == p.j.salud_max and p.j.hambre == p.j.sed == 0
    p.j.hambre = 30
    assert p.comer_lote(lotes, lotes[0]) and not lotes and p.j.hambre < 30


def test_crecer_comiendo_sin_hambre_conserva_precio_del_agua_y_limites_de_aseo(robot):
    p = preparar(robot, "normal")
    _poner(p, "comer_saciado")
    lotes = [{"id": "sandwich", "n": 1, "cad": 0}]
    salud = p.j.salud_max
    assert p.comer_lote(lotes, lotes[0]) and not lotes and p.j.salud_max > salud
    p.j.salud = p.j.salud_max
    saldo = p.j.dinero
    ML._agua(p)[0].accion()
    assert p.j.dinero == saldo - p.precio("agua", 1) and p.j.sed == 0
    aseo = next(x for x in C.productos(p) if x.get("aseo") and not x.get("perfume"))
    lotes = [{"id": aseo["id"], "n": 1, "cad": 0}]
    assert p.comer_lote(lotes, lotes[0]) is None and lotes[0]["n"] == 1


def test_no_elude_caducidad_ingredientes_confirmacion_ni_infancia(robot):
    p = preparar(robot)
    p.dia = 10
    crudo = next(x for x in C.productos(p) if not C.comestible(x))
    for lote in ({"id": crudo["id"], "n": 1, "cad": 0},
                 {"id": "sandwich", "n": 1, "cad": 9}):
        lotes = [lote]
        assert p.comer_lote(lotes, lote) is None and lote["n"] == 1
    lote = {"id": "sandwich", "n": 1, "cad": 0}
    assert p.comer_lote([lote], lote, confirmar=lambda: False) is None and lote["n"] == 1
    p.j.infancia.datos = {"fase": "infancia", "guardian_id": "madre"}
    ciclo_vida.cuerpo(p)["edad_dias"] = 10 * ciclo_vida.ANIO
    assert p.comer_lote([lote], lote) is None and lote["n"] == 1


def test_catalogo_higiene_coincide_con_permiso_del_codigo(robot):
    preparar(robot)
    t = T.POR_ID["sin_suciedad"]
    assert t["categoria"] == "salud" and t["tipo"] == T.I
    assert t["donde"] == "solo" and T.TIPOS[t["id"]] == (T.I, "solo")


@pytest.mark.parametrize("modo", ["apagada", "truco"])
def test_fuente_del_mapa_permite_beber_sin_necesidad_simulada(robot, modo):
    p = preparar(robot, modo)
    l = next(l for l in p.mundo.lugares.values() if l.get("fuente") and p.lugar_abierto(l))
    p.j.x, p.j.y = l.x, l.y
    ML.lugar(p, l)
    m = p.app.pila[-1]
    saldo = p.j.dinero
    _opcion(m, "Beber agua de la fuente").accion()
    assert p.j.dinero == saldo and p.j.sed == 0
