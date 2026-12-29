"""El título del transporte es el del lugar concreto, nunca el precio de un billete."""
import copy

from juego import patrimonio_epocas as PE
from pruebas.test_182_trucos import _partida


TIPOS = ("estacion", "tranvia", "tren", "taxi", "aeropuerto", "helipuerto", "embarcadero", "muelle")


def _transportes(p):
    return [l for l in p.lugares.values() if l.tipo in TIPOS and PE.edificio(p, l)]


def test_todas_las_propiedades_incluye_transporte_y_comercios(robot):
    p = _partida(robot)
    sedes = _transportes(p)
    assert {l.tipo for l in sedes} == set(TIPOS)
    precios = {l.id: l.get("precio") for l in sedes}
    p.truco_hacer("todas_las_propiedades")
    assert all(l.id in p.j.propiedades and PE.propio(p, l.id) for l in sedes)
    ferris = {linea[k] for linea in p.datos["lineas_ferry"] for k in ("origen", "destino")}
    assert "ferry" in ferris and ferris.issubset(p.j.propiedades)
    assert all(l.id in p.j.propiedades for l in p.lugares.values() if l.tipo in ("tienda", "comida", "pizzeria"))
    assert not any(l.id in p.j.propiedades for l in p.lugares.values() if l.tipo in ("comisaria", "salida", "hospital"))
    assert precios == {l.id: l.get("precio") for l in sedes}
    antes = list(p.j.propiedades)
    p.truco_hacer("todas_las_propiedades")
    assert p.j.propiedades == antes


def test_cartera_completa_antigua_y_venta_posterior(robot):
    p = _partida(robot, trucos=False)
    negocios = [l.id for l in p.lugares.values() if l.tipo == "negocio" and PE.edificio(p, l)]
    assert len(negocios) > 1
    p.j.propiedades.extend(negocios[:-1])
    robot.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    assert not any(l.id in p.j.propiedades for l in _transportes(p))
    p.j.propiedades.append(negocios[-1])
    robot.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    assert all(l.id in p.j.propiedades for l in _transportes(p))
    retirada = _transportes(p)[0].id
    p.j.propiedades.remove(retirada)
    robot.app.empezar_partida(copy.deepcopy(p.a_dict()))
    assert retirada not in robot.p.j.propiedades


def test_compra_directa_ultimo_negocio_y_titulo_individual(robot):
    p = _partida(robot, trucos=False)
    negocios = [l for l in p.lugares.values() if l.tipo == "negocio" and PE.edificio(p, l)]
    p.j.dinero = 10_000_000
    parada = next(l for l in _transportes(p) if l.tipo == "tranvia")
    assert PE.comprar(p, parada)
    assert [l.id for l in _transportes(p) if PE.propio(p, l.id)] == [parada.id]
    p.j.propiedades.extend(l.id for l in negocios[:-1])
    assert PE.comprar(p, negocios[-1])
    assert all(p.j.propiedades.count(l.id) == 1 for l in _transportes(p))


def test_no_recupera_una_parada_retirada_antes_de_completar_la_cartera(robot):
    p = _partida(robot, trucos=False)
    primera, segunda = _transportes(p)[:2]
    p.j.dinero = 10_000_000
    assert PE.comprar(p, primera)
    p.j.propiedades.remove(primera.id)
    PE.sincronizar(p)
    assert primera.id in PE.cartera(p)["retirados"]
    p.j.propiedades.extend(l.id for l in p.lugares.values() if l.tipo == "negocio" and PE.edificio(p, l))
    robot.app.empezar_partida(copy.deepcopy(p.a_dict()))
    assert primera.id not in robot.p.j.propiedades and segunda.id in robot.p.j.propiedades


def test_el_titulo_de_un_jefe_activo_se_negocia_y_no_se_regala(robot):
    from juego import sucesion_laboral as SL
    p = _partida(robot)
    l = next(x for x in _transportes(p) if x.tipo == "taxi")
    jefe = {"id": "jefe-taxi", "lugar": l.id, "nombre": "Sol", "dinero": 20}
    p.j.honra.setdefault(SL.CLAVE, {})[l.id] = jefe
    p.truco_hacer("todas_las_propiedades")
    assert l.id not in p.j.propiedades
    p.j.dinero = coste = PE.precio(p, l)
    assert PE.comprar(p, l) and p.j.propiedades.count(l.id) == 1
    assert jefe["dinero"] == 20 + coste and jefe["empleo_temporal"]["nombre"] == "Sol"
