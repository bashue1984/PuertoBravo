"""Cruces de personas autónomas sin cambiar de mapa al jugador."""
import json

import pytest

from juego import ciclo_vida, necesidades_npc as N, viajeros_peatones as V
from juego.entidades import Persona, Vehiculo
from pruebas.ayudas import partida


def inicio(robot, puerta="lyons_entrada"):
    p = partida(robot, vida_realista=False, horarios="apagado", mundo_se_abre=False, permitir_trucos=False)
    p.dia, p.reloj = 1, 600
    l = p.lugares[puerta]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    q = Persona("civil", l.x, l.y, "Viajera")
    p.personas.append(q)
    q.tr_bolsillo = {"dinero": 37, "objetos": [], "municion": 0}
    q.hambre = 21
    return p, p.sis.interiores_fisicos.visitas, l, q


@pytest.mark.parametrize("puerta,final", [
    ("lyons_entrada", "lyons_vestibulo"), ("lyons_vestibulo", "lyons_entrada"),
    ("lyons_escalera_baja", "lyons_escalera_alta"), ("lyons_ascensor_alta", "lyons_ascensor_baja"),
    ("salida_norte", "vs_salida_sur"), ("vs_salida_sur", "salida_norte"),
])
def test_camino_autonomo_una_identidad_bolsillo_y_regreso(robot, puerta, final):
    p, visitas, l, q = inicio(robot, puerta)
    d = p.lugares[final]
    assert V.enlace(p, l) is d
    origen, pos, reloj = p.mundo, p.pos(), p.reloj
    cuerpo = ciclo_vida.cuerpo(p, q)["id"]
    N.guardar(p)
    identidad = q.necesidades_id
    p.objetivo = q
    q.x, q.y = next((l.x + dx, l.y + dy) for dx, dy in [(3, 0), (-3, 0), (0, 3), (0, -3)]
                    if p.mundo.transitable(l.x + dx, l.y + dy))
    visitas.calle(.1, 0)
    assert not visitas.rutas and q in p.personas
    visitas.calle(.1, .1)
    assert visitas.rutas[q]["viaje"] is d and q in p.personas
    inicio_xy = q.x, q.y
    for _ in range(600):
        visitas.calle(.1, .1)
        if q not in p.personas:
            break
    assert q not in p.personas and q not in visitas.rutas and p.objetivo is None
    assert q.dist(*inicio_xy) > 1 and q.dist(l.x, l.y) <= 1.5
    assert (p.mundo, p.pos(), p.reloj) == (origen, pos, reloj)
    assert not any(r["cuerpo"]["necesidades_id"] == identidad for r in p._necesidades_npc["mapas"][origen.id])
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    p.cambiar_mapa(d.mapa, d.x, d.y)
    N.restaurar(p)
    viajera, = [a for a in p.personas if getattr(a, "necesidades_id", None) == identidad]
    assert viajera.tr_bolsillo == q.tr_bolsillo and viajera.hambre == 21
    assert ciclo_vida.cuerpo(p, viajera)["id"] == cuerpo
    assert tuple(viajera.bloque) == p.mundo.bloque(d.x, d.y) and viajera.dist(d.x, d.y) <= 1
    assert not V.proponer(p.sis.interiores_fisicos.visitas)
    p.cambiar_mapa(origen.id, *pos)
    assert not any(getattr(a, "necesidades_id", None) == identidad for a in p.personas)


@pytest.mark.parametrize("cambio", ["cierra", "desvincula", "otra_epoca", "sin_cupo", "ocupado", "otra_mision"])
def test_revalidar_al_llegar_sin_llevarse_a_nadie(robot, monkeypatch, cambio):
    p, visitas, l, q = inicio(robot)
    assert V.proponer(visitas)
    r = visitas.rutas[q]
    d = r["viaje"]
    m = p.mapas[d.mapa]
    if cambio == "cierra":
        monkeypatch.setattr(N, "_abierto", lambda p, sitio: False)
    elif cambio == "desvincula":
        monkeypatch.setitem(d.d, "a_lugar", "hospital")
    elif cambio == "otra_epoca":
        monkeypatch.setattr(m, "epoca", 1929, raising=False)
    elif cambio == "sin_cupo":
        monkeypatch.setattr(m, "peatones", 0)
    elif cambio == "ocupado":
        v = Vehiculo(p.modelos["utilitario"], l.x, l.y, 0, "aparcado")
        v.pasajeros = [q]
        p.vehiculos.append(v)
    else:
        q.tag = "objetivo"
    V.cruzar(visitas, q, r)
    assert q in p.personas and q._visita_local == "volver"
    assert not N._estado(p)["mapas"].get(m.id)


def test_limite_del_destino_y_salida_aun_cerrado(robot, monkeypatch):
    p, visitas, l, q = inicio(robot, "lyons_vestibulo")
    monkeypatch.setattr(N, "_abierto", lambda p, sitio: False)
    d = V.enlace(p, l)
    assert d is p.lugares["lyons_entrada"]
    monkeypatch.setattr(p.mapas[d.mapa], "peatones", 1)
    assert V.proponer(visitas)
    visitas._exterior(.1)
    assert q not in p.personas
    otro = Persona("civil", l.x, l.y)
    p.personas.append(otro)
    assert not V.proponer(visitas)
    assert otro in p.personas and len(N._estado(p)["mapas"][d.mapa]) == 1


def test_no_se_lleva_a_un_trabajador_objetivo_aliado_o_cliente(robot):
    p, visitas, l, q = inicio(robot, "salida_norte")
    q.tag = "personal"
    for tipo, valores in [("aliado", {}), ("civil", {"tag": "objetivo"}),
                          ("civil", {"necesidades_npc": {"fase": "camino"}}),
                          ("policia", {"hostil": True, "estado": "ataca"}),
                          ("civil", {"muerto": True}), ("civil", {"conocido": {"clave": 1}})]:
        otro = Persona(tipo, l.x, l.y)
        vars(otro).update(valores)
        p.personas.append(otro)
    assert not V.proponer(visitas) and not visitas.rutas
    q.tag = None
    p.en_servidor = True
    assert V.enlace(p, l) is None and not V.proponer(visitas)


def test_antes_de_cruzar_no_invita_a_un_segundo_ni_se_repite_la_llegada(robot):
    p, visitas, l, q = inicio(robot, "salida_este")
    q.tipo = "banda"
    otro = Persona("civil", l.x, l.y)
    p.personas.append(otro)
    assert V.proponer(visitas) and not V.proponer(visitas)
    r = visitas.rutas[q]
    d = r["viaje"]
    assert V.cruzar(visitas, q, r)
    assert not V.cruzar(visitas, q, r)
    assert not getattr(q, "_visita_local", None)
    assert p.personas == [otro]
    fila, = N._estado(p)["mapas"][d.mapa]
    assert fila["tipo"] == "banda" and fila["cuerpo"]["necesidades_id"] == q.necesidades_id


def test_solo_carreteras_publicas_reciprocas_y_disponibles(robot, monkeypatch):
    p, visitas, l, q = inicio(robot, "salida_norte")
    d = V.enlace(p, l)
    assert d is p.lugares["vs_salida_sur"]
    for clave, valor in (("privado", True), ("a_mapa", "otro"), ("a_pie", True), ("requiere", "pendiente")):
        with monkeypatch.context() as cambios:
            cambios.setitem(d.d, clave, valor)
            assert V.enlace(p, l) is None and not V.proponer(visitas)
    monkeypatch.setattr(p.sis.mundo_abierto, "cerrada", lambda mid: "Cerrada")
    assert V.enlace(p, l) is None and not V.proponer(visitas)
