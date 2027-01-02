"""El objetivo de un encargo (del tablón o de cualquier trabajo) no puede estar en tu casa, en tus negocios, en los locales
que has tomado ni en la casa que le diste a un hijo (1.8.11)."""
import random

from juego import contratos, locales, venta_lugares


def _sitios(p):
    return [l for l in p.mundo.lugares.values() if l.tipo not in ("salida", "muelle", "embarcadero") and "xy" not in l.d]


def _tipo(situacion):
    return next(c for c in contratos.CONTRATOS if c["situacion"] == situacion)


def test_el_tablon_no_manda_a_lo_tuyo(robot):
    p = robot.nueva_partida()
    sitios = _sitios(p)
    tablon = next(l for l in sitios if l.tipo in ("taberna", "bar"))
    libres = [l for l in sitios if l is not tablon][:3]
    resto = [l for l in sitios if l is not tablon and l not in libres]
    p.j.propiedades = [l.id for l in resto[2:]]
    p.j.locales[resto[0].id] = dict(locales._estado_nuevo(p, resto[0], "deuda"), modo="propio")
    p.sis.casa_hijos.casas[resto[1].id] = {"hijo": "x", "nombre": "Ana", "genero": "m"}
    assert all(venta_lugares.lo_tuyo(p, l) for l in resto) and not any(venta_lugares.lo_tuyo(p, l) for l in libres)
    for c in contratos.CONTRATOS:
        for semilla in range(6):
            o = p._oferta(c, tablon, random.Random(semilla))
            if o:
                assert o["lugar"] in libres, (c["id"], o["lugar"].nombre)
                assert o.get("destino") is None or o["destino"] in libres
    for _ in range(30):
        assert p._destino_azar() in libres + [tablon]


def test_el_sitio_fijo_de_un_contrato_si_es_tuyo_se_cambia(robot):
    p = robot.nueva_partida()
    sitios = _sitios(p)
    tablon, tuyo = next(l for l in sitios if l.tipo in ("taberna", "bar")), next(l for l in sitios if l.tipo == "tienda")
    c = dict(_tipo("eliminar"), lugar=tuyo.id)
    assert p._oferta(c, tablon, random.Random(1))["lugar"] is tuyo
    p.j.propiedades.append(tuyo.id)
    assert p._oferta(c, tablon, random.Random(1))["lugar"] is not tuyo
    assert p._oferta(dict(_tipo("distraer"), lugar=tuyo.id), tablon, random.Random(1))["lugar"] is tuyo      # de tu local sí se saca a alguien


def test_si_todo_es_tuyo_no_hay_encargo_y_no_falla(robot):
    p = robot.nueva_partida()
    sitios = _sitios(p)
    p.j.propiedades = [l.id for l in sitios]
    assert p._oferta(_tipo("eliminar"), sitios[0], random.Random(1)) is None
