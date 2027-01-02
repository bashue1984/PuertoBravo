"""El tablón y el negocio usan al mismo Iván, nunca al interno del mismo apodo."""
import copy

from juego import ciclo_vida as C, nucleo_estado as NE, recambios_lozano as RL
from pruebas.test_180_policia import _empezar


IVAN = "buscado:el_chispas"


def _oferta(p):
    for _ in range(60):
        b = next((b for b in p.caza_tablon() if b["id"] == "el_chispas"), None)
        if b:
            return b
        p.dia += 1
    raise AssertionError("No se publicó la recompensa")


def _aparecer(p):
    c = p.j.caza
    p.j.x, p.j.y = c["x"], c["y"]
    p.actualizar_caza(.01)
    return p.caza_obj


def test_buscado_con_un_solo_cuerpo_y_sin_duplicados_al_cargar(robot):
    p = _empezar(robot)
    b = _oferta(p)
    assert p.caza_aceptar(b)
    assert not p.caza_aceptar(b)
    q = _aparecer(p)
    assert NE.identidad(p, q) == IVAN
    assert RL.consultar(p)["cuerpo"] is q.ciclo_vida
    p._caza_aparece(p.j.caza)
    assert [a for a in p.personas if NE.identidad(p, a) == IVAN] == [q]
    p.caza_obj = None
    assert _aparecer(p) is q
    assert [a for a in p.personas if NE.identidad(p, a) == IVAN] == [q]
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    q = _aparecer(p)
    assert NE.identidad(p, q) == IVAN
    assert RL.consultar(p)["cuerpo"] is q.ciclo_vida
    assert [a for a in p.personas if NE.identidad(p, a) == IVAN] == [q]


def test_encargo_de_partida_antigua_y_el_chispas_de_la_prision_son_distintos(robot):
    p = _empezar(robot)
    assert p.sis.nucleo._registrar(C.nuevo_cuerpo(p, 30, "prision:chispas"), "Chispas")
    oferta = _oferta(p)
    assert p.caza_aceptar(oferta)
    datos = copy.deepcopy(p.a_dict())
    datos["jugador"]["ciclo_vida"].get("titulares", {}).pop(IVAN, None)
    p.app.empezar_partida(datos)
    p = robot.p
    q = _aparecer(p)
    assert q and NE.identidad(p, q) == IVAN and not NE.miembro(p, q)
    assert NE.miembro(p, "prision:chispas")
    q.rendido = True
    antes = p.j.dinero
    assert p.caza_intro() and p.j.dinero == antes + oferta["vivo"]
    assert not p.caza_intro()


def test_aliado_hace_el_papel_y_vuelve_con_sus_pertenencias(robot):
    p = _empezar(robot)
    oferta = _oferta(p)
    assert p.sis.nucleo._registrar(C.nuevo_cuerpo(p, 20, IVAN), "Iván")
    assert any(b["id"] == "el_chispas" for b in p.caza_tablon())
    miembro = NE.miembros(p)[IVAN]
    miembro["vida"]["vehiculos_inventario"] = {"sedan": {"nombre": "Lucero"}}
    assert p.caza_aceptar(oferta)
    q = _aparecer(p)
    assert NE.ficha(p, q) is miembro and not q.hostil
    assert p.caza_alto()
    antes = p.j.dinero
    assert p.caza_intro() and p.j.dinero == antes + oferta["vivo"]
    assert q in p.personas and NE.ficha(p, q) is miembro and not q.muerto and not q.rendido
    assert not q.caza and not q.hostil and not p.caza_intro()
    assert miembro["vida"]["vehiculos_inventario"]["sedan"]["nombre"] == "Lucero"
    assert not p.caza_tablon() or all(b["id"] != "el_chispas" for b in p.caza_tablon())


def test_se_une_al_nucleo_durante_el_encargo_y_sale_sin_perder_nada(robot):
    p = _empezar(robot)
    assert p.caza_aceptar(_oferta(p))
    q = _aparecer(p)
    assert p.sis.nucleo._registrar(C.cuerpo(p, q), "Iván")
    q.rendido = True
    antes = p.j.dinero
    assert p.caza_intro()
    p.actualizar_caza(.01)
    assert not p.j.caza and not p.caza_obj and p.j.dinero > antes and q in p.personas
    assert not q.hostil and not q.rendido and not q.caza
    assert "el_chispas" in p.j.caza_hechos
    assert NE.miembro(p, q)


def test_sin_tienda_y_sin_revincular_a_un_difunto(robot, monkeypatch):
    p = _empezar(robot)
    monkeypatch.delitem(p.lugares, RL.LUGAR, raising=False)
    oferta = _oferta(p)
    assert p.caza_aceptar(oferta)
    q = _aparecer(p)
    assert q.ciclo_vida is RL.consultar(p)["cuerpo"]
    p.caza_dejar()
    q.ciclo_vida["muerto"] = True
    assert not any(b["id"] == "el_chispas" for b in p.caza_tablon())
    assert not p.caza_aceptar(oferta) and not p.j.caza
