"""El truco usa la persona de cada empleo, no coincidencias de nombre."""
import json

from juego import nucleo_estado as NE
from pruebas.test_nucleo_leal import partida


def test_plantilla_encargado_y_piso_superior_se_conservan(robot):
    p = partida(robot)
    l = p.lugares["tienda_paco"]
    p.j.comunidad.nucleo["cupo_mapa"] = 0
    p.j.propiedades.append(l.id)
    e = p.hon_emp(l)
    e.update(emp=2, encargado=True)
    e["plantas"] = {"altas": [{"nombre": "Paco", "identidad": {"vida_id": "titular:tienda_paco"}}]}
    equipo = p.sis.negocios.plantilla(l)
    for f in equipo:
        f.update(n="Isa", g="m")
    encargado = p.j.llamar_encargado.nombres[l.id] = {"n": "Isa", "g": "m"}
    dinero = p.j.dinero
    p.truco_hacer("mesa_nucleo")
    assert NE.miembro(p, "titular:tienda_paco")
    ids = {r["vida_id"] for r in [*equipo, encargado]}
    assert len(ids) == 3
    for ident in ids:
        m = NE.ficha(p, ident)
        assert m["nombre"] == "Isa" and m["vida"]["confianza"] == 100 and m["plaza_mesa"]
    assert dinero == p.j.dinero and e["emp"] == 2
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    p.truco_hacer("mesa_nucleo")
    guardados = p.j.negocios_vida.plantilla[l.id] + [p.j.llamar_encargado.nombres[l.id]]
    assert {f["vida_id"] for f in guardados} == ids
    assert all(NE.miembro(p, ident) for ident in ids)


def test_encargado_anterior_no_crea_un_doble_ni_contrata_a_nadie(robot):
    p = partida(robot)
    l = p.lugares["tienda_paco"]
    p.j.propiedades.append(l.id)
    e = p.hon_emp(l)
    e.update(emp=0, encargado=True, antiguo_propietario=dict(nombre="Paco", tipo_titular="local", clave_titular=l.id))
    p.j.llamar_encargado.nombres[l.id] = {"n": "Anterior", "g": "h"}
    p.truco_hacer("mesa_nucleo")
    assert NE.miembro(p, "titular:tienda_paco")
    assert "vida_id" not in p.j.llamar_encargado.nombres[l.id]
    assert e["emp"] == 0 and not p.j.negocios_vida.plantilla.get(l.id)
