"""Actividades anuales del barrio y salidas narradas sin abrir servicios de adultos."""
import copy

from juego import ferias_vivas as FV, colecciones_vivas as CV, conservacion_urbana as CU
from juego import infancia_rutina as R, estado_redes as ER, plan_prision, infancia_actualidad
from pruebas.test_plan_infancia import clase, alternar, elegir


def test_excursion_narrada_y_sin_doble_premio(robot):
    p = clase(robot)
    s = p.sis.infancia
    origen, pantalla = p.pos(), p.app.pila[-1]
    elegir(p.app, "Visitar la feria ambulante")
    assert "Desfile" in robot.dicho()
    assert FV.estado(p)["fichas"] == 1 and FV.estado(p)["cupones"] == 2
    assert s.realizar("visita_feria_itinerante")["practica"]
    assert FV.estado(p)["fichas"] == 1
    elegir(p.app, "Visitar el Museo del Transporte")
    assert "Carruaje" in robot.dicho()
    assert p.pos() == origen and p.app.pila[-1] is pantalla
    elegir(p.app, "Charlas del recreo")
    assert "Los mayores no nos lo quieren contar" in robot.dicho()
    assert any("Los mayores no nos lo quieren contar" in x for x in infancia_actualidad.noticias(s))
    p.dia += 365
    r = s.realizar("visita_museo_vehiculos")
    assert "Tren de mercancías" in r["texto_excursion"]


def test_todas_las_excursiones_en_el_plan(robot):
    p = clase(robot)
    s = p.sis.infancia
    alternar(p)
    salidas = {"visita_" + k for k in CV.CENTROS + FV.FIJOS + FV.GIRA}
    assert salidas.issubset(R.disponibles(s))
    for k in salidas:
        R.elegir(s, k, True)
    assert s.programar_rutina()
    a = s.datos["avance"]
    plan_prision.actividades(s, a, set(R.seleccion(s)))
    assert not a["pendientes"]
    assert salidas.issubset(s.datos["actividades_anuales"])
    assert FV.estado(p)["fichas"] == 7 and FV.estado(p)["cupones"] == 14
    assert set(ER.zona(p)["visitas_escolares"]) == set(CV.CENTROS)
    plan_prision.actividades(s, a, set(R.seleccion(s)))
    assert FV.estado(p)["fichas"] == 7


def test_respetan_edad_opciones_y_averias(robot, monkeypatch):
    p = clase(robot, 3)
    s = p.sis.infancia
    assert not s.realizar("visita_jugueteria")["ok"]
    assert not s.realizar("charla_recreo")["ok"]
    antes = p.reloj, p.dia, copy.deepcopy(s.datos.get("actividades_anuales"))
    p.cfg["colecciones_vivas"] = False
    assert not s.realizar("visita_parque_marino")["ok"]
    assert "visita_museo_historia" not in {a["id"] for a in s.opciones()}
    p.cfg["colecciones_vivas"] = True
    monkeypatch.setattr(CU, "abierto", lambda p, k: False)
    for visita in ("visita_museo_extincion", "visita_circo"):
        assert not s.realizar(visita)["ok"]
    assert (p.reloj, p.dia, s.datos.get("actividades_anuales")) == antes


def test_limites_de_edad_y_sin_tiendas_de_adultos(robot):
    from juego import ciclo_vida as C, industrias as I, juguetes_infancia as J
    p = clase(robot, 0)
    p.cfg["adultos"] = p.cfg["ciudad_adultos"] = True
    s = p.sis.infancia
    temprano = {"visita_" + k for k in CV.CENTROS + ("recinto_ferial", "circo", "circo_itinerante", "caravanas")}
    escolar = {"visita_parque_tematico", "visita_atracciones", "visita_feria_itinerante", J.ID, "charla_recreo"}
    for edad in range(18):
        C.cuerpo(p)["edad_dias"] = edad * C.ANIO
        s._sincronizar()
        activas = {x["id"] for x in s.opciones()}
        assert activas & temprano == (temprano if edad >= 3 else set())
        assert activas & escolar == (escolar if edad >= 6 else set())
        assert activas.isdisjoint({"burdel", "salon", "perfumeria", "confiteria", "intimos"})
        assert {d["grupo"] for d in J._oferta(p).values()} == {"juegos"}
        assert all(d["grupo"] != "intimos" for d in I.catalogo(p).values())
    assert s.reglas.opciones(18) == []
