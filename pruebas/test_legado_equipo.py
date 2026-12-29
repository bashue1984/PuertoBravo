"""Equipaje entre dos cuerpos. Cada cruce sigue conservando una sola cuenta por objeto."""
import json

from juego import ciclo_vida as C, progreso_protegido as PP, vidas_epocas as V
from juego import inventario_epocas as IE, legado_equipo as LE
from pruebas.test_182_trucos import _poner
from pruebas.test_historica import partida, pasado, ir


def test_dos_armas_y_dos_trajes_con_el_mismo_id_no_multiplican_cargas(robot):
    p = partida(robot)
    a, b = V.capturar(p), V.nuevo_pasado(p)
    for perfil, silenciador, cargas, tiempo in ((a, True, 7, 230), (b, False, 4, 125)):
        perfil["armas"]["pistola"] = dict(cargador=cargas, reserva=30,
                                           ampliado=not silenciador, silenciador=silenciador)
        perfil["armas"]["pulverizador_orina"] = dict(cargador=cargas, reserva=0)
        perfil["dg_armas"]["pistola"] = 40 if silenciador else 20
        perfil["equipo_especial"]["traje_sigilo"] = dict(puesto=True, minutos=tiempo)
    a.update(arma="pistola", arma_guardada="pulverizador_orina")
    a["equipo_especial"].update(mascara_gas=True, id_fuente="no copiar")
    a["objetos"]["mascara_gas"] = 1
    a["mascaras_tienes"]["lobo"] = 3
    a["mascaras_puesta"] = "lobo"
    for partida_origen, destino in ((a, b), (b, a), (a, b)):
        LE.mover(partida_origen, destino)
        IE.compartir(p, partida_origen, destino, p.dia)
        assert destino["arma"] == "pistola" and destino["arma_guardada"] == "pulverizador_orina"
        assert "pistola" not in partida_origen["armas"] and partida_origen["arma"] == "punos"
        assert destino["armas"]["pistola"] == dict(cargador=7, reserva=64, silenciador=True, ampliado=True)
        assert destino["armas"]["pulverizador_orina"]["cargador"] == 11
        assert destino["dg_armas"]["pistola"] == 40
        assert destino["equipo_especial"]["traje_sigilo"]["minutos"] == 230
        assert partida_origen["equipo_especial"]["traje_sigilo"]["minutos"] == 125
        assert destino["equipo_especial"]["mascara_gas"] and destino["objetos"]["mascara_gas"] == 1
        assert destino["mascaras_puesta"] == "lobo" and destino["mascaras_tienes"] == {"lobo": 3}
    assert "id_fuente" not in b["equipo_especial"]


def test_colisiones_de_joyas_no_cambian_el_dueno_del_regalo(robot):
    p = partida(robot)
    a, b = V.capturar(p), V.nuevo_pasado(p)
    for perfil, metal in ((a, "oro"), (b, "plata")):
        perfil["joyeria"] = dict(n=1, piezas=[dict(uid=1, metal=metal)], metales={"oro": 8})
        perfil["jp_puestas"] = {"cuello": 1}
    a["jp_regaladas"] = {"persona": [dict(uid=2)]}
    b["jp_robadas"] = [dict(pieza=dict(uid=3), dia=1)]
    for ida, vuelta in ((a, b), (b, a), (a, b)):
        LE.mover(ida, vuelta)
        joyas = vuelta["joyeria"]
        assert len(joyas["piezas"]) == 2 and joyas["metales"] == {"oro": 16}
        ids = {x["uid"] for x in joyas["piezas"]}
        assert len(ids) == 2 and 2 not in ids and 3 not in ids
        assert next(x for x in joyas["piezas"] if x["uid"] == vuelta["jp_puestas"]["cuello"])["metal"] == "oro"
    assert a["jp_regaladas"]["persona"] and not b["jp_regaladas"]


def test_cruce_real_ropa_proteccion_y_fusion_por_cuerpo(robot):
    p = partida(robot)
    p.cfg["proteccion_modo"] = "piezas"
    p.j.ropa = "abrigo de viaje"
    p.j.calzado = "botas de viaje"
    p.j.accesorios["ojos"] = "Gafas de viaje"
    p.j.tiendas_casa.calzado[p.j.calzado] = 59
    p.sis.proteccion.comprar("chaleco_ligero", 10)
    origen = C.cuerpo(p)["id"]
    _poner(p, PP.FUSION, "legado_epocas")
    PP.aportar(p, "ropa:viaje", 60)
    puntos = p.j.blindaje
    assert PP.blindaje_infinito(p)
    pasado(p)
    destino = C.cuerpo(p)["id"]
    assert destino != origen and PP.fusion_actual(p)["persona"] == destino
    assert p.j.blindaje == puntos and p.j.proteccion.total() == 55.
    assert p.j.ropa == "abrigo de viaje" and "Gafas de viaje" in p.j.vestuario["complementos"]
    assert p.j.tiendas_casa.calzado["botas de viaje"] == 59
    assert not V.actual(p)["perfiles"][V.PRESENTE]["proteccion_puesta"]
    p.j.dinero = 1_000
    p.sis.proteccion.comprar("casco", 10)
    nuevo = p.j.blindaje
    assert nuevo > puntos
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    p = robot.p
    ir(p, "casa_abuela")
    assert C.cuerpo(p)["id"] == origen and PP.fusion_actual(p)["persona"] == origen
    assert set(p.j.proteccion.puesta) == {"cuerpo", "cabeza"} and not p.j.proteccion.encima
    assert p.j.blindaje == nuevo and not PP.aportar(p, "ropa:viaje", 60)
    pasado(p)
    assert C.cuerpo(p)["id"] == destino and p.j.blindaje == nuevo
    assert p.j.vestuario["prendas"].count("abrigo de viaje") == 1
