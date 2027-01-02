"""Los distritos acercan los portales sin crear duplicados ni cortar los accesos."""
import json
import math
from types import SimpleNamespace

from juego import calles_distrito as calles, distritos, entradas_justicia, mundo


def _direcciones(p):
    return {(m.id, l.id): (l.x, l.y) for m in p.mapas.values() if m.tipo == "ciudad"
            for l in m.lugares_todos.values()}


def test_bajos_fondos_en_fila_con_entradas_independientes(robot):
    p = robot.nueva_partida()
    fila = [p.mundo.lugares_todos[clave] for clave in ("nave_exportacion", "almacen_contrabando", "guarida", "trastienda")]
    assert len({(tuple(l.get("bloque")), l.get("lado")) for l in fila}) == 1
    distancias = [math.dist((a.x, a.y), (b.x, b.y)) for a in fila for b in fila if a != b]
    assert min(distancias) == 18 and max(distancias) == 54
    for l in fila:
        assert distritos.grupo(l) == "bajos_fondos"
        if l.id not in p.mundo.lugares:
            continue
        p.j.x, p.j.y = l.x, l.y
        assert p.lugar_al_alcance() is l
    ultima = p.lugar_al_alcance().id
    antes = _direcciones(p)
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    assert antes.items() <= _direcciones(robot.p).items()
    assert robot.p.lugar_al_alcance().id == ultima


def test_todos_los_distritos_respetan_barrio_reservas_y_portales(robot):
    p = robot.nueva_partida()
    grupos = set()
    ciudades = set()
    for m in p.mapas.values():
        justicia = entradas_justicia.puertas(m)
        for l, d, x, y in getattr(m, "_calles_distrito", ()):
            assert m.tipo == "ciudad"
            assert m.lugares_todos[l.id] is l
            if l.id in m.lugares:
                assert p.lugares[l.id] is l
            assert l.id == d["id"] and l.get("requiere") == d.get("requiere")
            assert m.barrio(x, y)["id"] == m.barrio(l.x, l.y)["id"]
            assert m.superficie(l.x, l.y) == "acera" and m.transitable(l.x, l.y)
            puerta = mundo.Lugar(l.d, m)
            assert (l.x, l.y) == (puerta.x, puerta.y)
            assert all(math.dist((l.x, l.y), (otro.x, otro.y)) >= 13
                       for otro in m.lugares_todos.values() if otro is not l)
            if justicia:
                assert l not in justicia[:2]
                assert math.dist((l.x, l.y), justicia[2]) >= 13
            grupos.add(distritos.grupo(l))
            ciudades.add(m.id)
    assert len(ciudades) >= 4
    assert {"comercio", "comida", "bajos_fondos", "ocio"} <= grupos


def test_las_partidas_en_red_conservan_las_direcciones_oficiales(robot):
    p = robot.nueva_partida()
    local = _direcciones(p)
    originales = [(l, d, x, y) for m in p.mapas.values()
                  for l, d, x, y in getattr(m, "_calles_distrito", ())]
    assert originales
    p.en_servidor = True
    entradas_justicia.preparar(p)
    calles.preparar(p)
    assert all(l.d is d and (l.x, l.y) == (x, y) for l, d, x, y in originales)
    assert _direcciones(p) != local
    p.en_servidor = False
    entradas_justicia.preparar(p)
    calles.preparar(p)
    assert _direcciones(p) == local


def test_reserva_direcciones_de_partidas_anteriores(robot):
    p = robot.nueva_partida()
    l = p.lugares["nave_exportacion"]
    # Una base de la versión anterior ocupa uno de los nuevos portales.
    vecino = p.lugares["almacen_contrabando"]
    xy = [vecino.x, vecino.y]
    assert xy != [l.x, l.y]
    p.j.sedes.xy = {"base_rival_prueba": xy, "monteferro:base_rival_otra": [120, 60],
                    "sede_banda_7": [24, 50]}
    p.j.sedes.lista = [{"uid": 7, "mapa": "san_damian"}]
    p.j.constructor = {"xy": {"cons_materiales_mf": [40, 70]}}
    p.j.mudanza = {"puertas": {"a": {"mapa": "monteferro", "xy": [70, 40]}}}
    guardado = {"jugador": p.j.a_dict()}
    guardadas = calles._puertas_guardadas(guardado)
    assert guardadas["san_damian"] == [(24, 50)]
    assert set(guardadas["monteferro"]) == {(40, 70), (70, 40), (120, 60)}
    calles.preparar(p, guardado)
    assert all(math.dist((l.x, l.y), xy) >= 6 for l in p.mundo.lugares_todos.values())


def test_justicia_respeta_una_base_guardada_y_recupera_la_fila_original(robot):
    p = robot.nueva_partida()
    m = p.mapas["monteferro"]
    prision, comisaria, deposito = entradas_justicia.puertas(m)
    casa = (comisaria.x, comisaria.y)
    p.j.sedes.xy = {"monteferro:base_rival_prueba": list(casa)}
    calles.preparar(p, {"jugador": p.j.a_dict()})
    carcel, estacion, patio = entradas_justicia.puertas(m)
    assert carcel is prision and estacion is comisaria
    assert (carcel.x, carcel.y) == (45., 367.5)
    assert min(math.dist(casa, xy) for xy in ((estacion.x, estacion.y), patio)) >= 6
    calles.preparar(p)
    assert (comisaria.x, comisaria.y) == casa and entradas_justicia.puertas(m)[2] == deposito


def test_un_unico_proveedor_se_acerca_al_local_fijo_sin_moverlo(robot):
    p = robot.nueva_partida()
    m = p.mundo
    ancla = mundo.Lugar(dict(m.lugares_todos["nave_exportacion"].d, puerta_fija=True), m)
    otra = mundo.Lugar(dict(m.lugares_todos["almacen_contrabando"].d, bloque=[0, 1]), m)
    mapa = SimpleNamespace(id=m.id, tipo=m.tipo, barrio=m.barrio, superficie=m.superficie,
                           transitable=m.transitable, lugares={}, lugares_todos={ancla.id: ancla, otra.id: otra})
    sitio = (ancla.x, ancla.y)
    assert math.dist(sitio, (otra.x, otra.y)) > 18
    calles.preparar(SimpleNamespace(mapas={m.id: mapa}, app=p.app))
    assert (ancla.x, ancla.y) == sitio
    assert math.dist(sitio, (otra.x, otra.y)) == 18
    assert otra.get("bloque") == ancla.get("bloque") and otra.get("lado") == ancla.get("lado")
