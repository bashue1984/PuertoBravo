"""Instalación, reposición y cuotas de la seguridad en los inmuebles del titular."""
import pytest

from juego import seguridad_privada, seguridad_titular
from pruebas.test_182_trucos import _partida


def _inicio(robot):
    p = _partida(robot, trucos=False, seguridad_privada=True, adultos=True, consecuencias="normal")
    p.app.aplicar_adultos()
    j = p.j
    j.propiedades.clear()
    j.locales.clear()
    p.imp()["locales"].clear()
    j.seguridad.contratos.clear()
    j.dinero, j.banco = 100000, 0
    return p


def test_cubre_vivienda_negocio_tienda_y_club_sin_duplicar_titulos(robot):
    p = _inicio(robot)
    j, s = p.j, p.sis.seguridad
    casa = next(l.id for l in p.lugares.values() if l.tipo == "casa")
    j.muebles.pop(casa, None)
    j.propiedades.extend([casa, "lavanderia", "tienda_paco", "mf_club"])
    j.locales["tienda_paco"] = {"modo": "propio"}
    j.locales["restaurante"] = {"modo": "tributo"}
    j.estrellas = 5
    assert seguridad_titular.asegurar(p) == 4
    assert j.seguridad.contratos == dict.fromkeys(j.propiedades, "integral")
    assert sorted(j.muebles[casa]) == ["alarma", "caja_fuerte"]
    assert all(not j.muebles.get(lid) for lid in ("lavanderia", "tienda_paco", "mf_club"))
    assert s.reduce_robo(casa) == pytest.approx(0.965)
    assert seguridad_titular.asegurar(p) == 0
    assert j.dinero == 100000 - 8600 - 3 * 6500 and j.estrellas == 5
    s.opciones_lugar(p.lugares["lavanderia"])[0].accion()
    assert any(o.texto.startswith("Seguridad completa instalada") for o in p.app.pila[-1].opciones)


def test_descuenta_contrato_y_muebles_y_repone_solo_lo_que_falta(robot):
    p = _inicio(robot)
    j = p.j
    casa = next(l.id for l in p.lugares.values() if l.tipo == "casa")
    j.propiedades.extend([casa, "bar_puerto"])
    j.seguridad.contratos.update({casa: "guardia", "bar_puerto": "camaras"})
    j.muebles[casa] = ["caja_fuerte"]
    assert seguridad_titular.asegurar(p) == 2
    assert j.dinero == 100000 - 3400 - 4000
    assert j.muebles[casa] == ["caja_fuerte", "alarma"]
    j.muebles[casa].remove("alarma")
    assert seguridad_titular.asegurar(p) == 1
    assert j.dinero == 100000 - 3400 - 4000 - 900
    assert j.muebles[casa] == ["caja_fuerte", "alarma"]


def test_no_fia_ni_saca_del_banco_y_reintenta_solo_lo_pendiente(robot):
    p = _inicio(robot)
    j = p.j
    j.propiedades.extend(["tienda_paco", "lavanderia"])
    p.entrar_interior(p.lugares["tienda_paco"])
    j.ciudadania, j.dinero, j.banco = 90, 12999, 50000
    assert seguridad_titular.asegurar(p) == 1
    assert j.seguridad.contratos == {"tienda_paco": "integral"}
    assert seguridad_titular.asegurar(p) == 0
    assert j.dinero == 6499 and j.banco == 50000 and not p.hon()["fiado"]
    j.dinero += 1
    assert seguridad_titular.asegurar(p) == 1
    assert j.dinero == 0 and j.banco == 50000 and not p.hon()["fiado"]


def test_cuotas_y_extorsion_del_local_propio_y_del_imperio(robot, monkeypatch):
    p = _inicio(robot)
    j, s = p.j, p.sis.seguridad
    j.locales["restaurante"] = {"modo": "propio"}
    p.imp()["locales"].append("almacen_contrabando")
    assert seguridad_titular.asegurar(p) == 2 and j.dinero == 87000
    monkeypatch.setattr(seguridad_privada.random, "random", lambda: 0.73)
    assert s.disuade_extorsion()
    monkeypatch.setattr(seguridad_privada.random, "random", lambda: 0.75)
    assert not s.disuade_extorsion()
    j.dinero, j.banco = 30, 315
    s._al_dia(p.dia + 1)
    assert j.dinero == 0 and j.banco == 115
    j.locales["restaurante"]["modo"] = "tributo"
    s._al_dia(p.dia + 2)
    assert j.banco == 0 and j.seguridad.contratos == {"almacen_contrabando": "integral"}
    s._al_dia(p.dia + 3)
    assert j.banco == j.dinero == 0 and not j.seguridad.contratos


def test_respeta_otros_titulares_y_no_contrata_fuera_de_la_partida_local(robot, monkeypatch):
    p = _inicio(robot)
    j = p.j
    j.propiedades.append("tienda_paco")
    with monkeypatch.context() as m:
        m.setattr(p.sis.herencias_hogares, "ajena", lambda lid: lid == "tienda_paco")
        assert seguridad_titular.asegurar(p) == 0
    with monkeypatch.context() as m:
        m.setattr(p.sis.posesion, "activa", lambda: True)
        assert seguridad_titular.asegurar(p) == 0
    with monkeypatch.context() as m:
        m.setattr(p, "en_servidor", True)
        assert seguridad_titular.asegurar(p) == 0
    p.cfg["seguridad_privada"] = False
    assert seguridad_titular.asegurar(p) == 0
    assert j.dinero == 100000 and not j.seguridad.contratos
