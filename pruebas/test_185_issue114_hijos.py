"""Issue 114, ideas cinco y seis (1.8.5): la niñera y la guardería (ninera.py) y la ropa de tus hijos (ropa_hijos.py)."""
from juego import menus_familia
from juego import ninera as N
from juego import ropa_hijos as R
from test_183_familia_peligro import _hijo, _pareja, _partida


def _bebe(p):
    h = p.fam_nacer("Vega", sexo="m", via="parto", pareja=p.j.pareja)
    assert p.fam_etapa(h)["id"] == "bebe"
    return h


def _laborable(p, hora=8):
    while (p.dia - 1) % 7 >= 5:                                     # el primer día de la partida es lunes
        p.dia += 1
    p.reloj = hora * 60.0


def _textos(p):
    m = p.app.pila[-1]
    return " | ".join(o.texto if isinstance(o.texto, str) else o.texto() for o in m.opciones)


def test_un_dia_sin_nadie_llora_y_la_ninera_corta_la_racha(robot):
    p = _partida(robot, ninera="normal")
    _pareja(p)
    h = _bebe(p)
    _laborable(p)
    N.AJ.n["pareja_trabaja_pct"] = 100                            # hoy trabaja: no hay nadie en casa
    s = p.sis.ninera
    assert s.necesita(h) and s.cuida_hoy(h) == ""
    s._hora_llega(N.AJ.entero("aviso_hora"), p.dia)
    assert "trabaja" in robot.dicho()
    carino = h["carino"]
    for k in range(3):                                              # tres días seguidos sin nadie
        s._hora_llega(N.AJ.entero("hasta"), p.dia + 7 * k)
    assert h["racha_solo"] == 3 and h["carino"] < carino
    assert p.fam()["alarma"] > 0 and "servicios sociales" in robot.dicho()
    _laborable(p, hora=9)
    dinero = p.j.dinero
    ok, texto = s.llamar_ninera(h)
    assert ok and p.j.dinero == dinero - N.AJ.entero("ninera_precio") and s.cuida_hoy(h) == "ninera"
    s._hora_llega(N.AJ.entero("hasta"), p.dia)
    assert h["racha_solo"] == 0 and "tranquil" in robot.dicho()


def test_con_suave_pesa_la_mitad_y_no_llegan_los_servicios_sociales(robot):
    p = _partida(robot, ninera="suave")
    _pareja(p)
    h = _bebe(p)
    _laborable(p)
    N.AJ.n["pareja_trabaja_pct"] = 100
    for k in range(4):
        p.sis.ninera._hora_llega(N.AJ.entero("hasta"), p.dia + 7 * k)
    assert h["racha_solo"] == 4 and p.fam()["alarma"] == 0


def test_la_pareja_que_no_trabaja_y_tus_momentos_cuentan(robot):
    p = _partida(robot)
    _pareja(p)
    h = _bebe(p)
    _laborable(p)
    N.AJ.n["pareja_trabaja_pct"] = 0
    assert p.sis.ninera.cuida_hoy(h) == "pareja"
    N.AJ.n["pareja_trabaja_pct"] = 100
    h["hoy"] = {"cuidar": p.dia, "biberon": p.dia}
    assert p.sis.ninera.cuida_hoy(h) == "tu"


def test_la_guarderia_se_lleva_y_se_recoge(robot):
    p = _partida(robot)
    _pareja(p)
    h = _bebe(p)
    _laborable(p)
    N.AJ.n["pareja_trabaja_pct"] = 100
    s = p.sis.ninera
    casa = p.fam_casa(h)
    menus_familia.menu_hijo(p, h, casa)
    assert "Llevar a Vega a la guardería" in _textos(p) and "Llamar a la niñera" in _textos(p)
    ok, _ = s.llevar_guarderia(h)
    assert ok and s.cuida_hoy(h) == "guarderia"
    carino = h["carino"]
    s._hora_llega(N.AJ.entero("recoger_hasta"), p.dia)             # nadie fue a recogerle
    assert h["cuida"]["recogido"] and h["carino"] < carino and "guardería" in robot.dicho()


def test_la_ninera_lleva_y_recoge_al_nino_del_colegio(robot):
    p = _partida(robot)
    _pareja(p)
    h = _hijo(p)
    _laborable(p)
    ok, texto = p.sis.ninera.llamar_ninera(h)
    assert ok and "colegio" in texto
    assert h["hoy"]["colegio"] == p.dia and h["hoy"]["recoger"] == p.dia


def test_con_no_no_hay_ninera(robot):
    p = _partida(robot, ninera="no")
    _pareja(p)
    h = _bebe(p)
    _laborable(p)
    assert p.sis.ninera.opciones_hijo(h, True, lambda: None) == []
    p.sis.ninera._al_tiempo(60)
    assert not h.get("racha_solo")


def test_la_ropa_de_los_hijos(robot):
    p = _partida(robot)
    _pareja(p)
    h = _bebe(p)
    s = p.sis.ropa_hijos
    assert [o.texto for o in s.opciones_tienda()] == ["Ropa para tus hijos"]
    pelele, patucos, buzo = (R.prenda(i) for i in ("pelele", "patucos", "buzo"))
    dinero, carino = p.j.dinero, h["carino"]
    ok, texto = s.comprar(h, pelele)
    assert ok and "pelele" in texto and p.j.dinero == dinero - pelele["precio"] and h["carino"] > carino
    assert "pelele" in s.ropa(h)["armario"] and s.lleva_txt(h).startswith("lleva un pelele")
    s.comprar(h, patucos)
    ok, texto = s.comprar(h, buzo)                                  # abrigo con abrigo: conjuntado
    assert s.conjuntado(h) and "conjuntad" in texto
    dinero = p.j.dinero
    s.comprar(h, pelele)                                            # ya es suyo: se lo pones gratis
    assert p.j.dinero == dinero and not s.conjuntado(h)
    menus_familia.menu_hijo(p, h, p.fam_casa(h))
    assert "Vestir a Vega" in _textos(p)
    s._al_dia()
    h["nacio"] -= p._fam_duracion(p.fam_etapa(h)) + 2              # crece: la ropa se le queda pequeña
    s._al_dia()
    assert "pequeña" in robot.dicho() and s.ropa(h)["puesta"] == {}
    assert all("nino" in x["etapas"] for x in s.de_su_edad(h))


def test_con_no_no_hay_ropa_de_hijos(robot):
    p = _partida(robot, ropa_hijos=False)
    _pareja(p)
    h = _bebe(p)
    assert p.sis.ropa_hijos.opciones_tienda() == [] and p.sis.ropa_hijos.opciones_hijo(h, True, lambda: None) == []
