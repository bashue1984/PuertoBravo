"""La dosis sigue al consumidor, incluidos los cuidados, la compra y el guardado de cada PNJ."""
import copy

import pytest

from juego import cafeina as C, necesidades_npc as N
from pruebas.test_182_trucos import _poner
from pruebas.test_comercio_local import tienda
from pruebas.test_necesidades_npc import _base, _persona
from pruebas.test_nucleo_leal import miembro, partida


def test_opciones_dosis_y_aislamiento(robot, monkeypatch):
    p = _base(robot)
    cafe = p.producto("cafe_lata")
    antes = copy.deepcopy((p.j.sueno, p.j.salud, p.j.animo, p.j.stats, p.j.cafeina))
    for nombre in ("decir", "son", "cambiar_animo"):
        monkeypatch.setattr(p, nombre, lambda *a, **kw: pytest.fail("Efecto del PNJ en el jugador"))
    for grado, quita in (("apagado", 0), ("suave", 5), ("normal", 10), ("fuerte", 15)):
        p.cfg["cafeina"] = grado
        q = _persona(p)
        q.sueno = 80.
        assert C.tomar(p, cafe, q) == ""
        assert q.sueno == 80 - quita
        assert (C.factor_sueno(p, q) < 1.) == bool(quita)
    q.salud = 50.
    assert not C.tomar(p, {"cafeina": 5}, q)
    assert q.salud == 38 and C.factor_descanso(p, q) < 1 and C.temblor(p, q) < 0
    assert (p.j.sueno, p.j.salud, p.j.animo, p.j.stats, p.j.cafeina) == antes
    p.cfg["vida_realista"] = False
    assert C.temblor(p, q) == 0 and C.factor_sueno(p, q) == C.factor_descanso(p, q) == 1
    assert not C.tomar(p, cafe, q) and q.salud == 38


def test_energia_de_la_compra_se_toma_una_vez_y_viaja_con_el_cuerpo(tienda):
    p, l, comercio = tienda
    p.cfg["cafeina"] = "normal"
    p.datos["comercios_historicos"][0]["productos"] = ["bebida_energetica"]
    q = _persona(p, lugar=l)
    q.sed, q.sueno = 95., 70.
    assert N._planear(p, q) and N._entrar(p, q)
    assert not getattr(q, "cafeina", None) and q.sueno == 70.
    assert q.necesidades_npc["oferta"]["cafeina"] == 1.6
    saldo = comercio.caja(l)["saldo"]
    N._terminar(p, q)
    assert q.sueno == 54 and q.cafeina["cuerpo"] == 1.6
    assert comercio.caja(l)["saldo"] == saldo and not p.j.cafeina.get("cuerpo")
    otro = _persona(p)
    N.cargar_persona(otro, N.guardar_persona(q))
    assert otro.cafeina == q.cafeina and otro.cafeina is not q.cafeina
    C.pasar(p, 300, otro)
    assert otro.cafeina["cuerpo"] == pytest.approx(.8) and q.cafeina["cuerpo"] == 1.6
    N.cargar_persona(otro, {})
    assert not getattr(otro, "cafeina", None)


def test_reloj_pulso_descanso_y_recuperacion_individual(robot):
    p = _base(robot)
    p.cfg["cafeina"] = "normal"
    p.reloj = 1435
    q, otro = _persona(p), _persona(p)
    q.sueno = 95.
    C.tomar(p, {"cafeina": 3}, q)
    otro.sueno = q.sueno
    assert N.factor_punteria(p, q) == pytest.approx(N.factor_punteria(p, otro) - C.AJ("temblor"))
    tol = q.cafeina["tolerancia"]
    for a in (q, otro):
        N._cuerpo(p, a, 10)
    assert q.sueno < otro.sueno and q.cafeina["tolerancia"] == tol - C.AJ("tolerancia_baja_dia")
    assert C.temblor(p, q) == 0
    for a in (q, otro):
        a.sueno = 80.
        a.necesidades_npc = {"fase": "cuidado", "oferta": {"accion": "dormir"}, "restante": 420}
        N._cuerpo(p, a, 60)
    assert q.sueno > otro.sueno
    C.pasar(p, 1440, q)
    assert C.factor_descanso(p, q) == C.factor_sueno(p, q) == 1
    assert q.cafeina["tolerancia"] == 0 and not getattr(otro, "cafeina", None)


def test_proteccion_del_nucleo_y_limite_local(robot):
    p = partida(robot)
    p.cfg["cafeina"] = "normal"
    q, otro = miembro(p), _persona(p)
    _poner(p, "invencible")
    for a in (q, otro):
        a.salud = 50.
        C.tomar(p, {"cafeina": 6}, a)
    assert q.salud == 50 and otro.salud == 42
    p.en_servidor = True
    assert not C.tomar(p, {"cafeina": 6}, otro) and otro.salud == 42
