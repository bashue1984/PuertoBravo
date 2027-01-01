"""La lista municipal es local. El truco debe llegar también a los mapas inactivos."""
import math

from ayudas import al_juego, elegir
from juego import alerta_entorno as AE, conservacion_urbana as CU, emergencias_edificios as EE
from juego import estado_redes as ER, impactos_urbanos as IU, incendios_persistentes as F
from juego import menus_partidas as MP, menus_trucos as MT, redes_urbanas as R
from pruebas.test_182_trucos import _partida, _poner


ACCION = "reparar_todos_los_mapas"


def test_explosion_junto_a_la_prision_reparada_desde_otra_ciudad(robot):
    p = _partida(robot)
    _poner(p, "armas_incendio")
    p.cambiar_mapa("monteferro", 100, 100)
    prision = p.lugares["mf_prision"]
    local = min((l for l in CU.inmuebles(p) if l is not prision and l.tipo != "salida"),
                key=lambda l: math.dist((l.x, l.y), (prision.x, prision.y)))
    k = CU.edif(local.id)
    assert IU.explosion(p, local.x, local.y, radio=50, potencia=500)[k] == 100
    assert not CU.salud(p, k)
    assert F.ignite(p, local.x, local.y)
    assert EE.incendio(p, "linea", *ER.punto(p, "linea"))
    CU.datos(p).setdefault("emergencias", {})[k] = dict(resta=1., derrumbe=True)
    p.cambiar_mapa("villaseca", 100, 100)
    assert not CU.abierto(p, k)
    original = p.mundo, p.pos(), p.j.dinero, p.j.banco, list(p.j.propiedades), p.dia
    MT.menu_principal(p)
    elegir(robot, "Propiedades, negocios y bandas")
    elegir(robot, "Reparar todos los edificios y servicios")
    al_juego(robot)
    assert original == (p.mundo, p.pos(), p.j.dinero, p.j.banco, list(p.j.propiedades), p.dia)
    assert CU.abierto(p, k)
    assert MP.escribir_ranura(p, "1") and MP.cargar(p.app, "1")
    q = p.app.partida
    q.cambiar_mapa("monteferro", 100, 100)
    assert CU.salud(q, k) == 100
    EE.paso(q, 2)
    assert not any(CU._leer(q).get(c) for c in ("estado", "emergencias", "caidas", "focos", "causas"))
    assert not any(f.get("averia_urbana") == "linea" for f in q.vc_fuegos)
    assert CU.desgaste(q, k, 15, "uso") == 15


def test_red_cortes_y_ruta_historica_sin_cambiar_contratos_ni_clima(robot):
    p = _partida(robot)
    p.j.dinero = 0
    zona = ER.zona(p)
    zona["proveedores"] = {"marca": "Horizonte"}
    r = zona.setdefault("ecologia", {})["riesgos"] = dict(actual="terremoto", hasta=p.dia+2, corte="ambos")
    assert CU.desgaste(p, "presa", 100, "desastre")
    assert CU.desgaste(p, "via_H_1", 42, "vehiculo")
    assert CU.desgaste(p, "ruta:energia", 100, "desastre", 1912)
    red = R.red(p)
    red.update(fecha=p.dia, averias=["fibra", "centralita"], reparados=["nudo"])
    assert R.averiada(p, "fibra") and not R.red_publica(p, "agua")
    assert EE.incendio(p, "centralita", *ER.punto(p, "centralita"))
    assert "Reparaciones" in p.truco_hacer(ACCION)
    assert not R.averiada(p, "fibra") and R.red_publica(p, "agua")
    assert r["reparado"] and r["actual"] == "terremoto" and not AE.corte(p, "luz")
    assert red["reparados"] == ["nudo"] and not p.j.dinero
    assert CU.salud(p, "via_H_1") == CU.salud(p, "ruta:energia", 1912) == 100
    assert not p.vc_fuegos and not CU._leer(p).get("focos")
    assert zona["proveedores"] == {"marca": "Horizonte"}
    assert "buen estado" in p.truco_hacer(ACCION) and p.tru()["usos"] == 1


def test_apagado_y_en_linea_no_reparan_y_no_se_extingue_el_monte(robot):
    p = _partida(robot, trucos=False)
    assert CU.desgaste(p, "cobre", 20, "uso")
    d = CU.datos(p)
    d["focos"] = {"monte:1": {"t": 60}}
    p.truco_hacer(ACCION)
    p.cfg["permitir_trucos"] = True
    p.en_servidor = True
    p.truco_hacer(ACCION)
    p.en_servidor = False
    assert CU.salud(p, "cobre") == 80 and not p.trucos_marcada()
    p.truco_hacer(ACCION)
    assert CU.salud(p, "cobre") == 100 and "monte:1" in d["focos"]
