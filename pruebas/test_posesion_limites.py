"""La posesión conserva el alma y liquida al actor canónico una sola vez."""
import copy

import pytest

from juego import ciclo_vida as C, espiritu_estado as E, causas_combate, botin_caidos, menus_juego as MJ
from pruebas.test_182_trucos import _poner, _enemigo
from pruebas.test_espiritu_acciones import preparar


def _persona(p, tipo="enemigo"):
    x, y = p.mundo.punto_libre(p.j.x + 4, p.j.y + 4)
    q = _enemigo(p, x, y, salud=60., tipo=tipo)
    C.cuerpo(p, q)["edad_dias"] = 30 * C.ANIO
    return q


def _alma(p):
    return copy.deepcopy({
        "cuerpo": C.cuerpo(p)["id"], "nombre": p.j.nombre, "apellido": p.j.apellido,
        "salud": p.j.salud, "salud_max": p.j.salud_max,
        "dinero": p.j.dinero, "banco": p.j.banco,
        "armas": p.j.armas, "objetos": p.j.objetos, "mochila": p.j.mochila,
        "hab": p.j.hab, "alma": p.j.comunidad.alma,
        "doble": p.j.comunidad.doble,
        "trucos": {k: p.j.trucos.get(k) for k in ("activos", "espiritu", "bajas")},
    })


def _identidad(datos):
    return {k: v for k, v in datos.items() if k not in ("dinero", "armas", "objetos", "mochila")}


@pytest.mark.parametrize("tipo", ["civil", "enemigo", "policia"])
def test_controla_la_persona_canonica_y_devuelve_sus_heridas(robot, tipo):
    p = preparar(robot, True)
    q = _persona(p, tipo)
    _poner(p, "invencible", "inmortal", "municion_infinita", "eliminar_al_contacto",
           "devolver_disparos", "recoger_todo", "espiritu_letal")
    p.cfg["invulnerable"] = True
    j, cuerpo, antes = p.j, C.cuerpo(p, q), _alma(p)
    assert p.sis.posesion.entrar(q)
    assert p.sis.posesion.actor() is q and p.j is j
    assert C.cuerpo(p, q) is cuerpo
    assert sum(actor is q for actor in p.personas) == 1
    p.danar_jugador(10., "impacto de prueba")
    assert q.salud == pytest.approx(50.) and not q.muerto
    assert _alma(p) == antes
    q.x, q.y = p.mundo.punto_libre(q.x + 6, q.y + 3)
    posicion = q.x, q.y
    assert p.sis.posesion.liberar()
    assert not p.sis.posesion.activa() and p.sis.posesion.actor() is None
    assert q.salud == pytest.approx(50.) and not q.muerto
    assert (q.x, q.y) == posicion and p.pos() == pytest.approx(posicion)
    assert _identidad(_alma(p)) == _identidad(antes) and p.cfg["invulnerable"] is True
    assert E.en_espiritu(p) and p.truco("invencible")
    assert p.sis.posesion.liberar() is False


def test_muerte_nativa_del_huesped_se_liquida_una_sola_vez(robot, monkeypatch):
    p = preparar(robot, True)
    q = _persona(p)
    _poner(p, "invencible", "inmortal", "recoger_todo", "doble_mortal")
    p.cfg["invulnerable"] = True
    antes, j = _alma(p), p.j
    bajas, botines = [], []
    baja, botin = causas_combate.baja, botin_caidos.ajeno

    def registrar_baja(partida, persona, *args, **kw):
        if persona is q:
            bajas.append(persona)
        return baja(partida, persona, *args, **kw)

    def registrar_botin(partida, persona, *args, **kw):
        if persona is q:
            botines.append(persona)
        return botin(partida, persona, *args, **kw)

    monkeypatch.setattr(causas_combate, "baja", registrar_baja)
    monkeypatch.setattr(botin_caidos, "ajeno", registrar_botin)
    assert p.sis.posesion.entrar(q)
    posicion = q.x, q.y
    p.danar_jugador(200., "impacto fatal de prueba")
    assert q.muerto and C.cuerpo(p, q)["muerto"]
    assert bajas == [q] and botines == [q]
    p.sis.posesion.vigilar()
    assert p.j is j and E.en_espiritu(p) and not p.sis.posesion.activa()
    assert p.pos() == pytest.approx(posicion) and _identidad(_alma(p)) == _identidad(antes)
    p.sis.posesion.vigilar()
    p.herir_por_otro(q, 200., None)
    assert bajas == [q] and botines == [q]
    assert p.sis.posesion.liberar() is False


def test_observacion_sin_poderes_no_permite_posesion(robot):
    p = preparar(robot, False)
    q = _persona(p)
    antes = _alma(p)
    assert p.sis.posesion.entrar(q) is False
    assert not p.sis.posesion.activa() and _alma(p) == antes


def test_objetivo_muerto_o_menor_no_recibe_un_control_nuevo(robot):
    p = preparar(robot, True)
    menor = _persona(p, "civil")
    C.cuerpo(p, menor)["edad_dias"] = 17 * C.ANIO
    muerto = _persona(p)
    p.herir_por_otro(muerto, 200., None)
    antes = _alma(p)
    for q in (menor, muerto):
        assert p.sis.posesion.entrar(q) is False
        assert not p.sis.posesion.activa()
    assert _alma(p) == antes


def test_quitar_poderes_libera_sin_borrar_las_otras_elecciones(robot):
    p = preparar(robot, True)
    q = _persona(p)
    _poner(p, "invencible", "inmortal", "municion_infinita")
    activos = set(p.tru()["activos"])
    assert p.sis.posesion.entrar(q)
    p.truco_alternar("espiritu_poderes")
    p.sis.posesion.vigilar()
    assert not p.sis.posesion.activa() and E.observador(p)
    assert set(p.tru()["activos"]) == activos - {"espiritu_poderes"}
    assert q.salud == 60. and not q.muerto

def test_guardar_y_cargar_reconecta_el_mismo_cuerpo_y_no_repite_transferencia(robot):
    p = preparar(robot, True)
    q = _persona(p, "civil")
    p.personas[:] = [q]
    q.dinero = 43
    q.tr_bolsillo = {"dinero": 43, "objetos": [], "municion": 3}
    ident = C.cuerpo(p, q)["id"]
    efectivo = p.j.dinero
    assert p.sis.posesion.entrar(q)
    p.danar_jugador(7, "herida persistente")
    assert q.salud == 53
    assert MJ.escribir_ranura(p, "1")
    assert MJ.cargar(robot.app, "1")
    nuevo = robot.app.partida
    assert nuevo is not p
    robot.frames(1)
    host = nuevo.sis.posesion.actor()
    assert host is not None and host is not q
    assert C.cuerpo(nuevo, host)["id"] == ident
    assert sum(C.cuerpo(nuevo, actor)["id"] == ident for actor in nuevo.personas) == 1
    assert host.salud == 53 and host.dinero == 43
    assert nuevo.j.dinero == efectivo
    assert nuevo.sis.posesion.liberar()
    assert nuevo.j.dinero == efectivo + 43 and host.dinero == 0
    assert MJ.escribir_ranura(nuevo, "1")
    assert MJ.cargar(robot.app, "1")
    robot.frames(1)
    ultimo = robot.app.partida
    assert not ultimo.sis.posesion.activa()
    assert ultimo.j.dinero == efectivo + 43
    assert ultimo.sis.posesion.liberar() is False
