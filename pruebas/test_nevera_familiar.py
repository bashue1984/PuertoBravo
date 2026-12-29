"""La despensa sólo sirve a quien está en casa y nunca ofrece un lote peligroso."""
from juego import familia_cuidados as F, nevera_familiar as N, necesidades_npc as NN, sistemas
from pruebas.test_182_trucos import _poner
from pruebas.test_familia_cuidados import _base, _actor, _sitio


def hogar(robot):
    p = _base(robot)
    l = _sitio(p, "casa_abuela")
    return p, l, F._crear(p, "Rosa", 43, l, [], "infancia")


def lote(n=1):
    return {"plato": True, "n": n, "nombre": "Comida", "hambre": 55, "sed": 50, "cad": 0}


def test_servir_una_por_persona_y_guardar_solo_existencias_reales(robot):
    p, l, f = hogar(robot)
    g = F._crear(p, "Sol", 44, l, [], "infancia")
    h = F._crear(p, "Raúl", 25, l, [], "infancia")
    h["muerto"] = True
    a = p.despensa(l)
    a.extend([dict(lote(), comida_alterada={"id": "no"}), dict(lote(), cad=1), lote(4)])
    p.dia = 3
    assert N.compartir(p, l.id, [f, f, g, h], comida=True) == 2
    assert [v["n"] for v in a] == [1, 1, 2]
    assert N.servir(p, l.id)["nombre"] == "Comida"
    assert N.servir(p, l.id)["nombre"] == "Comida"
    assert not N.servir(p, l.id) and len(a) == 2
    assert not N.compartir(p, l.id, [f], comida=True)


def test_residente_con_hambre_come_antes_de_salir_a_comprar(robot):
    p, l, f = hogar(robot)
    q = _actor(p, f)
    p.cfg["vida_realista"] = True
    p.despensa(l).append(lote(4))
    q.hambre = q.sed = 80
    NN.avanzar(p, 1)
    assert q.hambre < 35 and q.sed < 35 and p.despensa(l)[0]["n"] == 3
    NN.avanzar(p, 1)
    assert p.despensa(l)[0]["n"] == 3
    q.hambre = 90.
    q.necesidades_lugar = None
    NN.avanzar(p, 1)
    assert q.hambre > 89 and p.despensa(l)[0]["n"] == 3


def test_cerrar_la_nevera_no_quita_comida_ni_impide_comer_al_jugador(robot):
    p, l, f = hogar(robot)
    p.despensa(l).append(lote(2))
    p.cfg["compartir_nevera"] = False
    assert not N.compartir(p, l.id, [f], comida=True)
    assert N.servir(p, l.id)["plato"] and p.despensa(l)[0]["n"] == 1


def test_comida_en_casa_sirve_al_familiar_y_una_sola_vez(robot):
    p, l, f = hogar(robot)
    q = _actor(p, f)
    q.hambre = q.sed = 90
    a = p.despensa(l)
    a.extend([lote(3), dict(lote(1), cad=p.dia + 1)])
    interior = sistemas.Interior(p, l, {})
    interior._picar_algo()
    assert q.hambre == 35 and q.sed == 40
    assert len(a) == 1 and a[0]["n"] == 3
    interior._picar_algo()
    assert q.hambre == 35 and a[0]["n"] == 3


def test_reserva_en_casa_conserva_la_racion_y_rechaza_una_alterada(robot):
    p, l, f = hogar(robot)
    q = _actor(p, f)
    p.cfg["permitir_trucos"] = True
    _poner(p, "alimentos_infinitos")
    q.hambre = q.sed = 90
    a = p.despensa(l)
    a.append(lote())
    peligro = dict(lote(), comida_alterada={"tipo": "maldicion_brava"})
    p.j.encima.append(peligro)
    assert not F.alimentar(p, q, peligro)
    sistemas.Interior(p, l, {})._picar_algo()
    assert q.hambre == 35 and q.sed == 40
    assert a == [lote()] and peligro in p.j.encima


def test_la_amistad_de_infancia_comparte_la_mesa_solo_desde_el_encuentro(robot):
    from juego import ciclo_vida as C
    from pruebas.test_infancia_integracion import nueva
    from pruebas.test_amistad_infancia import fila

    p = nueva(robot)
    s = p.sis.infancia
    casa = p.lugares[s.datos["hogar"]]
    a = p.despensa(casa)
    a.append(p._lote_de(p.producto("pan"), 10))
    C.cuerpo(p)["edad_dias"] = 17 * C.ANIO
    p.reloj = 12 * 60
    assert s.realizar("alimentacion")["ok"]
    assert a[0]["n"] == 6
    assert s.realizar("amistad")["ok"]
    visita = fila(p)
    visita.setdefault("fisico", {})["hambre"] = 90
    assert s.realizar("alimentacion")["ok"]
    assert a[0]["n"] == 1 and visita["fisico"]["hambre"] < 90
