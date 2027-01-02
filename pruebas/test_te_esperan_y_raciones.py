"""Quien te lleva te espera en el coche al bajarte (llevar_conocido.py), avisa antes de irse y no espera si te vas en otro
coche; un paseo con tu pareja se alarga en cada sitio nuevo. Y al cocinar eliges si se come o se guarda todo, y tu pareja
solo come si está en casa (cocina_raciones.py)."""
import pytest

from ayudas import partida
from juego import cocina_raciones as CR, compra as C, config, llevar_conocido as LL
from pruebas.test_183_foro856_social import _persona


def _te_lleva(robot, pareja=True, **opciones):
    """Ya en marcha: alguien te ha traído en su coche y te acabas de bajar."""
    p = partida(robot, llevar_conocidos="conocidos", **opciones)
    pers, _ = _persona(p, pareja=pareja)
    v = p.crear_vehiculo("utilitario", p.j.x, p.j.y, 0.0)
    p.chofer = {"conocido": pers["id"], "nombre": pers["nombre"], "veh": v, "estado": "aqui", "subido": True, "t": 0}
    return p, pers


def _pasa(p, minutos):
    p.reloj += minutos
    LL.actualizar(p, 0.1)


@pytest.mark.parametrize("pareja", [True, False])
def test_te_espera_avisa_y_al_final_se_va(robot, pareja):
    p, pers = _te_lleva(robot, pareja)
    p.reloj = 600.0
    espera = LL.AJ("espera_minutos_pareja" if pareja else "espera_minutos")
    _pasa(p, 0)
    _pasa(p, espera - LL.AJ("espera_aviso") - 5)
    assert p.chofer is not None and not p.chofer.get("espera_avisada") and "se va" not in p.chofer_te_bajas()
    _pasa(p, 10)
    assert p.chofer is not None and p.chofer["espera_avisada"]
    _pasa(p, LL.AJ("espera_aviso"))
    assert p.chofer is None or p.chofer["estado"] != "aqui"


def test_volver_a_subir_reinicia_la_espera(robot):
    p, pers = _te_lleva(robot)
    p.reloj = 600.0
    _pasa(p, 0)
    _pasa(p, 100)
    p.chofer["estado"] = "contigo"
    _pasa(p, 30)
    p.chofer["estado"] = "aqui"
    _pasa(p, 0)
    _pasa(p, 100)
    assert p.chofer is not None and p.chofer["estado"] == "aqui"


def test_con_la_opcion_en_no_se_despide(robot):
    p, pers = _te_lleva(robot, llevar_espera="no")
    assert LL.minutos_espera(p) == 0 and not p.chofer_espera() and "se despide" in p.chofer_te_bajas()
    for _ in range(100):
        LL.actualizar(p, 0.1)
    assert p.chofer is None or p.chofer["estado"] != "aqui"
    assert config.OPCIONES["llevar_espera"] == ["normal", "mucho", "no"]


def test_el_paseo_con_tu_pareja_se_alarga(robot):
    p, pers = _te_lleva(robot)
    ahora = p.dia * 1440 + p.reloj
    p.acompanante = {"pid": pers["id"], "nombre": pers["nombre"], "hasta": ahora + 5, "puntos": 0, "aviso_tarde": True}
    LL.alargar_paseo(p)
    assert p.acompanante["hasta"] == ahora + LL.AJ("paseo_alarga") and "aviso_tarde" not in p.acompanante
    p.acompanante.update(pid="otra", hasta=ahora + 5)
    LL.alargar_paseo(p)
    assert p.acompanante["hasta"] == ahora + 5


def _cocina(robot, en_casa, monkeypatch, **opciones):
    p = partida(robot, **opciones)
    casa = p.lug("casa_abuela")
    p.j.pareja = p.j.convive = "lucia"
    p.relacion("lucia").update(estado="pareja", afinidad=50)
    p.j.convive_casa = casa.id
    monkeypatch.setattr(p, "pareja_en_casa", lambda: en_casa)
    r = next(x for x in C.RECETAS if x.get("raciones", 1) >= 3)
    p.despensa(casa)[:] = [{"id": i, "n": 3, "cad": p.dia + 9} for i in set(r["ingredientes"])]
    return p, casa, r


@pytest.mark.parametrize("comer,en_casa,come", [(True, True, "lucia"), (True, False, None), (False, True, None)])
def test_tu_pareja_solo_come_si_esta_y_se_puede_guardar_todo(robot, monkeypatch, comer, en_casa, come):
    p, casa, r = _cocina(robot, en_casa, monkeypatch, vida_realista=True)
    p.j.hambre = 80.0
    antes = p.relacion("lucia")["afinidad"]
    quien = CR.quien_come(p, casa)
    assert (quien["id"] if quien else None) == ("lucia" if en_casa else None)
    p.cocinar(casa, r, mano=0, comer=comer)
    assert (p.relacion("lucia")["afinidad"] > antes) == (come is not None)
    assert (p.j.hambre < 80.0) == comer
    guardadas = sum(x["n"] for x in p.despensa(casa) if x.get("receta") == r["id"] or x.get("plato") == r["id"])
    assert guardadas == r["raciones"] - (1 if comer else 0) - (1 if come else 0)
    p.cfg["cocinar_pareja"] = False
    assert CR.quien_come(p, casa) is None


@pytest.mark.parametrize("modo,esperado", [("preguntar", None), ("comer", [None]), ("guardar", [None])])
def test_al_cocinar_pregunta_segun_la_opcion(robot, monkeypatch, modo, esperado):
    p, casa, r = _cocina(robot, True, monkeypatch, cocinar_comer=modo)
    hecho, alto = [], len(p.app.pila)
    CR.al_empezar(p, casa, r, hecho.append)
    if esperado is None:
        assert len(p.app.pila) == alto + 1 and not hecho
        assert "Guardarlo todo" in p.app.pila[-1].opciones[1].texto
        p.app.pila[-1].opciones[1].accion()
        assert hecho == [False] and len(p.app.pila) == alto
    else:
        assert hecho == esperado and CR.se_come(p, None) == (modo == "comer")
