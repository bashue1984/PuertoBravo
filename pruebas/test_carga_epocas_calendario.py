"""La carga perecedera conserva su vida útil entre calendarios pausados."""
import copy
import json

import pytest

from juego import carga_epocas as CE, empresa_temporal as ET, viajes_temporales as VT
from pruebas.test_historica import partida, pasado, ir


def _calendarios(robot, dia_pasado=3):
    p = partida(robot, epoca_presente="pausa")
    p.dia = 20
    pasado(p)
    p.dia = dia_pasado
    ir(p, "casa_abuela")
    assert p.dia == 20
    return p


def _lote(p, tipo, cad):
    if tipo == "plato":
        lote = {"plato": "tortilla", "nombre": "Tortilla de la sonda", "n": 2,
                "hambre": 25, "sed": 0, "salud": 3, "animo": 1}
        clave = "tortilla"
    else:
        lote = {"id": "sandwich", "n": 2}
        clave = "sandwich"
    lote.update(cad=cad, marca="pieza única", calidad=73)
    p.j.encima.append(lote)
    assert CE.guardar(p, tipo, clave, pieza=lote)
    return lote


@pytest.mark.parametrize("tipo", ["producto", "plato"])
@pytest.mark.parametrize("origen", ["presente", "1929"])
def test_carga_conserva_dias_comestibles_en_ambas_direcciones(robot, tipo, origen, monkeypatch):
    p = _calendarios(robot)
    if origen == "1929":
        pasado(p)
    lote = _lote(p, tipo, p.dia + 2)
    antes = copy.deepcopy(lote)
    recibir = CE.recibir
    rechazadas = []
    def comprobar(partida, viaje):
        inventario = copy.deepcopy(CE.consultar(partida))
        assert recibir(partida, dict(viaje, dia=viaje["dia"] + 10)) == 0
        assert CE.consultar(partida) == inventario
        rechazadas.append(True)
        return recibir(partida, viaje)
    monkeypatch.setattr(CE, "recibir", comprobar)
    if origen == "presente":
        pasado(p)
        assert p.dia == 3
    else:
        ir(p, "casa_abuela")
        assert p.dia == 20
    recibido = next(x for x in p.j.encima if x.get("marca") == "pieza única")
    assert recibido["cad"] - p.dia == 2 and rechazadas == [True]
    assert {k: v for k, v in recibido.items() if k != "cad"} == {k: v for k, v in antes.items() if k != "cad"}
    assert not CE.consultar(p)
    p.dia += 2
    assert p.comer_lote(p.j.encima, recibido) and recibido["n"] == 1
    p.dia += 1
    assert p.comer_lote(p.j.encima, recibido) is None and recibido["n"] == 1


def test_lote_caducado_no_se_vuelve_infinito_al_llegar_al_primer_dia(robot):
    p = _calendarios(robot, dia_pasado=1)
    _lote(p, "producto", p.dia - 1)
    pasado(p)
    lote = next(x for x in p.j.encima if x.get("marca") == "pieza única")
    assert p.dia == 1 and lote["cad"] and lote["cad"] < p.dia
    assert p.comer_lote(p.j.encima, lote) is None and lote["n"] == 2
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = robot.p
    lote = next(x for x in q.j.encima if x.get("marca") == "pieza única")
    assert lote["cad"] and lote["cad"] < q.dia
    assert q.comer_lote(q.j.encima, lote) is None and lote["n"] == 2


def test_carga_sin_caducidad_conserva_el_cero(robot):
    p = _calendarios(robot)
    lote = _lote(p, "producto", 0)
    pasado(p)
    assert next(x for x in p.j.encima if x.get("marca") == "pieza única") == lote


def test_capacidad_guardado_y_repeticion_no_desplazan_caducidad_dos_veces(robot, monkeypatch):
    p = _calendarios(robot)
    _lote(p, "producto", p.dia + 2)
    monkeypatch.setattr(p, "encima_cabe", lambda n: 0)
    repeticiones = []
    def repetir(viaje):
        antes = copy.deepcopy(CE.consultar(p))
        assert CE.recibir(p, viaje) == 0
        assert CE.consultar(p) == antes
        repeticiones.append(True)
    p.eventos.escuchar("viaje_temporal_completado", repetir)
    pasado(p)
    paquete = CE.consultar(p)[0]
    assert paquete["datos"]["cad"] == 5 and repeticiones == [True]
    assert not VT.llegar(p, copy.deepcopy(ET.consultar(p)["viajes"]["ultimo"]))
    guardado = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(guardado)
    q = robot.p
    paquete = CE.consultar(q)[0]
    assert paquete["datos"]["cad"] == 5
    assert CE.retirar(q, paquete["id"])
    lote = next(x for x in q.j.encima if x.get("marca") == "pieza única")
    assert lote["cad"] == 5 and lote["n"] == 2
    assert not CE.retirar(q, paquete["id"])


@pytest.mark.parametrize("dias", [1, 3])
def test_reintento_demora_real_no_rejuvenece_la_carga_ni_duplica_viaje(robot, dias):
    p = _calendarios(robot)
    _lote(p, "producto", p.dia + 2)
    assert p.sis.historica.preparar_mapa("puerto_bravo_1929")
    registro = ET.consultar(p)["viajes"]
    pendiente = copy.deepcopy(registro["pendiente"])
    anterior = copy.deepcopy(registro["ultimo"])
    llegadas = copy.deepcopy(ET.consultar(p)["patrimonio"]["llegadas"])
    assert pendiente["dia"] == 20 and CE.consultar(p)[0]["datos"]["n"] == 2
    # La salida no terminó. El mismo cuerpo sigue viviendo antes de volver a intentarlo.
    p.pasar_horas(24 * dias)
    assert p.dia == 20 + dias
    assert ET.consultar(p)["viajes"]["ultimo"] == anterior
    assert ET.consultar(p)["patrimonio"]["llegadas"] == llegadas
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = robot.p
    q.app.pila[:] = [q]
    assert len(CE.consultar(q)) == 1
    pasado(q)
    viaje = ET.consultar(q)["viajes"]["ultimo"]
    assert viaje["id"] == pendiente["id"] and viaje["numero"] == pendiente["numero"]
    assert ET.consultar(q)["viajes"]["contador"] == pendiente["numero"]
    assert viaje["dia"] == 20 + dias, "la salida reintentada conserva una fecha vencida"
    assert not VT.vigente(q, dict(viaje, dia=pendiente["dia"]), completado=True)
    assert q.dia == 3 and not CE.consultar(q)
    lotes = [x for x in q.j.encima if x.get("marca") == "pieza única"]
    assert len(lotes) == 1 and lotes[0]["n"] == 2
    assert lotes[0]["cad"] - q.dia == 2 - dias
    antes = copy.deepcopy(lotes[0])
    resultado = q.comer_lote(q.j.encima, lotes[0])
    if dias == 1:
        assert resultado and lotes[0]["n"] == 1
    else:
        assert resultado is None and lotes[0] == antes
    assert not VT.llegar(q, viaje)
    assert len([x for x in q.j.encima if x.get("marca") == "pieza única"]) == 1
