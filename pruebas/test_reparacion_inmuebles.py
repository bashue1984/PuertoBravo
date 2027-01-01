"""La reparación global alcanza las averías privadas sin cobrar ni regalar bienes."""
import copy

from juego import constructor as C, reparacion_inmuebles as R
from pruebas.test_184_constructor import _partida, _con_casa, _plano, _pasar_dia, _terminar_con_empresa
from pruebas.test_186_clientela import _tienda


def test_cuenta_cada_inmueble_una_vez_y_respeta_otros_datos(robot):
    p, l, e = _tienda(robot)
    j = p.j
    j.desgaste.armas["pistola"] = 62
    j.desgaste.locales.update({l.id: "caldera", "otra_casa": "gotera"})
    j.clientela.averias.append(l.id)
    j.clientela.incendio.extend([l.id, "otro_negocio"])
    j.clientela.rival[l.id] = p.dia + 2
    antes = copy.deepcopy((j.dinero, j.banco, j.propiedades, e, j.desgaste.armas, j.clientela.rival))
    assert R.reparar(p) == 3
    assert not j.desgaste.locales and not j.clientela.averias and not j.clientela.incendio
    assert R.reparar(p) == 0
    assert antes == (j.dinero, j.banco, j.propiedades, e, j.desgaste.armas, j.clientela.rival)


def test_resuelve_solo_avisos_de_danos_y_no_reaparecen_al_caducar(robot):
    p, l, _ = _tienda(robot)
    sis, cl = p.sis.clientela, p.j.clientela
    for tipo in ("averia", "incendio", "rival"):
        sis._llamada(l, tipo)
    assert len(cl.avisos) == 3
    ref = cl.avisos[-1]["uid"]
    fondos = p.j.dinero, p.j.banco
    assert R.reparar(p) == 1
    assert [a["tipo"] for a in cl.avisos] == ["rival"]
    assert [n["accion"]["ref"] for n in p.sis.movil.pendientes() if n["accion"]["sis"] == "clientela"] == [ref]
    sis._caducar(cl.avisos[0]["hasta"] + 1)
    assert not cl.incendio and not cl.averias and l.id in cl.rival
    assert (p.j.dinero, p.j.banco) == fondos


def test_edificio_propio_recupera_rendimiento_sin_cambiar_la_obra(robot):
    p = _partida(robot)
    pid = "par_pb_puerto"
    plano = _plano([["TTTT", "TTTW", "AAOO"]], puertas=((1, 0, 0),), ventanas=((0, 0, 0),))
    pr = _con_casa(p, plano=plano, edificio="tienda")
    C.pedir_licencia(p, pid)
    _pasar_dia(p, n=C.dias_licencia(p))
    _terminar_con_empresa(p, pid)
    lid = C.lid_de(pid)
    ingreso = p.lugares[lid].get("ingresos")
    antes = copy.deepcopy(pr)
    pr["hecho"]["averias"].extend([{"id": "incendio", "coste": 600}, {"id": "grieta", "coste": 300}])
    p.j.desgaste.locales[lid] = "gotera"
    C.colocar(p, forzar=True)
    assert p.lugares[lid].get("ingresos") < ingreso
    assert R.reparar(p) == 1
    assert antes == pr and p.lugares[lid].get("ingresos") == ingreso
    assert R.reparar(p) == 0


def test_sin_danos_no_inicializa_obra_ni_modifica_partida_en_red(robot):
    p = _partida(robot)
    p.j.constructor = {}
    assert R.reparar(p) == 0 and p.j.constructor == {}
    p.en_servidor = True
    p.j.desgaste.locales["casa"] = "tubería"
    assert R.reparar(p) == 0 and p.j.desgaste.locales == {"casa": "tubería"}
