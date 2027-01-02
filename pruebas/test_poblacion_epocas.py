"""Cupo de la partida entera y rescates en regiones muy pobladas."""
import json

from juego import ciclo_vida as C, cupo_vecinos as CV, karma_vidas as K, ultratumba as U
from juego.entidades import Persona
from pruebas.test_historica import partida, pasado, ir


def test_los_cupos_se_comparten_al_viajar_y_recargar_en_1929(robot):
    p = partida(robot)
    ident = C.cuerpo(p)["id"]
    p.j.comunidad.nucleo.update(cupo_peatones=2, cupo_agentes=1)
    for tipo, grupo in (("civil", "peatones"), ("policia", "agentes")):
        assert CV.registrar(p, Persona(tipo, *p.pos()), grupo)
    pasado(p)
    antiguo = C.cuerpo(p)["id"]
    assert ident != antiguo
    assert CV.disponibles(p, "peatones") == 1 and not CV.disponibles(p, "agentes")
    assert CV.registrar(p, Persona("civil", *p.pos()), "peatones")
    p.j.comunidad.nucleo["cupo_agentes"] = 4
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    p = robot.app.partida
    ir(p, "casa_abuela")
    assert ident == C.cuerpo(p)["id"]
    assert not CV.disponibles(p, "peatones") and CV.disponibles(p, "agentes") == 3
    pasado(p)
    assert antiguo == C.cuerpo(p)["id"] and not CV.disponibles(p, "peatones")


def test_seiscientas_almas_sin_busqueda_cuadratica_ni_borrar_al_maestro(robot, monkeypatch):
    p = partida(robot)
    e = U.inicializar(p)
    e["balizas_aurora"] = True
    almas = e["almas"] = {}
    for i in range(600):
        almas["vida:" + str(i)] = dict(nombre="Alma " + str(i), zona="cristiana", paso=0,
            reino="cielo" if i < 200 else "infierno", repara_ensenanza=i < 200, rebelde=i >= 400)
    almas["vida:596"]["guia_doctrina"] = "180"
    llamadas = []
    disponible = U._libre_para_auxilio
    monkeypatch.setattr(U, "_libre_para_auxilio", lambda *a: llamadas.append(1) or disponible(*a))
    opciones = U.oportunidades(p)
    assert len(llamadas) <= 600 and len(opciones) == 200
    assert opciones["vida:180"] == "vida:596" and opciones["vida:0"] == "vida:200"
    U._cadena(p, e)
    assert almas["vida:596"]["reino"] == "custodia" and almas["vida:180"]["karma_rescates"] == 2
    assert U.rescatar_en_cadena(p, "vida:0", "vida:200")
    assert almas["vida:200"]["reino"] == "cielo" and len(almas) == 600
    monkeypatch.setattr(K, "destino", lambda *a: "cielo")
    vida = dict(id="fin", muerto=True, nombre="Nuria")
    U.despedir(p, vida)
    assert "vida:fin" not in almas and len(almas) == 600
    almas["vida:201"]["reino"] = "mortal"
    U.despedir(p, vida)
    assert len(almas) == 600 and "vida:fin" in almas and "vida:201" not in almas
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    almas = U.consultar(robot.app.partida)["almas"]
    assert len(almas) == 600 and almas["vida:596"]["entregada"] and almas["vida:200"]["reformada"]
