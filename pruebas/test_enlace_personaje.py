"""Intercambio de cantidades, sin sustituir partidas ni repetir premios."""
import json

import pygame
import pytest

from enlace_frente import pasaporte as P
from juego import enlace_personaje as EP, menus_juego
from pruebas.test_182_trucos import _partida
from pruebas.test_agenda_municipal import elegir


def inicio(robot, tmp_path, monkeypatch):
    p = _partida(robot)
    p.app.pila[:] = [p]
    p.tru()["avisado"] = True
    ruta = P.ruta_frente(tmp_path)
    monkeypatch.setattr(EP, "_ruta", lambda: ruta)
    return p, ruta


def test_ida_y_vuelta_respeta_compras_y_no_suma_regalos_dos_veces(robot, tmp_path, monkeypatch):
    p, ruta = inicio(robot, tmp_path, monkeypatch)
    j = p.j
    j.objetos["botiquin"] = 4
    j.dinero = 5000
    j.hab["conduccion"] = 156.5
    primera = EP.exportar(p, None)
    assert primera["objetos"]["botiquin"] == 4 and primera["habilidades"]["conduccion"] == 156.5
    assert "punos" in primera["armas"] and primera["origen"] == "pb"
    assert not {"misiones", "campana", "servidor", "trucos"}.intersection(primera)
    enviado = P.leer(ruta)
    enviado["dinero"] += 25
    enviado["objetos"]["botiquin"] -= 1
    enviado["objetos"]["fs_torre"] = 1
    enviado["armas"]["fs_equipo"] = dict(cargador=4, reserva=3)
    enviado["fs"]["robos"] = 1
    d = P.guardar(ruta, enviado, "fs", 1)
    j.dinero -= 300
    j.objetos["botiquin"] += 2
    with pytest.raises(ValueError):
        EP.exportar(p, d)
    mision = p.mision
    EP._recibir(p, d)
    assert j.dinero == 4725 and j.objetos["botiquin"] == 5
    assert p.mision is mision and "fs_equipo" not in j.armas and "fs_torre" not in j.objetos
    with pytest.raises(ValueError):
        EP._recibir(p, d)
    assert j.dinero == 4725
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = robot.app.partida
    assert EP._guardado(q)["fs"] == {"robos": 1}
    nuevo = EP.exportar(q, d)
    assert nuevo["revision"] == 3 and nuevo["dinero"] == 4725
    assert nuevo["armas"]["fs_equipo"] == dict(cargador=4, reserva=3) and nuevo["objetos"]["fs_torre"] == 1


def test_opcion_del_movil_confirmacion_y_cambio_de_archivo(robot, tmp_path, monkeypatch):
    p, ruta = inicio(robot, tmp_path, monkeypatch)
    menus_juego.movil(p)
    elegir(robot, "Enlace de personaje")
    elegir(robot, "Enviar a Frente")
    robot.tecla(pygame.K_ESCAPE)
    assert not ruta.exists()
    elegir(robot, "Enviar a Frente")
    otro = P.guardar(ruta, P.nuevo("Río"), "fs", 0)
    elegir(robot, "Sí, continuar")
    assert P.leer(ruta) == otro and not EP._guardado(p)
    assert "No se pudo" in robot.dicho()


def test_partida_nueva_desde_frente_separa_el_origen(robot, tmp_path, monkeypatch):
    app = robot.app
    app.cfg["permitir_trucos"] = True
    r = P.ruta_frente(tmp_path)
    monkeypatch.setattr(EP, "_ruta", lambda: r)
    perfil = P.nuevo("Eva", "Del Río", "m")
    perfil.update(dinero=1234, salud=75, objetos={"botiquin": 3, "fs_documentos": 1}, habilidades={"conduccion": 42.5})
    P.guardar(r, perfil, "fs", 0)
    assert app.partida is None
    EP.desde_inicio(app)
    elegir(robot, "Sí, continuar")
    q = app.partida
    assert q.j.nombre == "Eva" and q.j.apellido == "Del Río" and q.j.genero == "m"
    assert q.j.hab["conduccion"] == 42.5 and q.j.dinero == 1234 and q.j.objetos["botiquin"] == 3
    assert q.j.salud == pytest.approx(.75 * q.j.salud_max) and q.tru()["marcada"]
    assert "fs_documentos" not in q.j.objetos
    assert EP._guardado(q)["id"] == perfil["id"]
    assert P.leer(r)["revision"] == 1


@pytest.mark.parametrize("modo", ["red", "no", "infancia", "enlace"])
def test_sin_intercambio_fuera_de_partida_local_apta(robot, tmp_path, monkeypatch, modo):
    p, r = inicio(robot, tmp_path, monkeypatch)
    if modo == "red":
        monkeypatch.setattr(p, "en_servidor", True)
    elif modo == "no":
        p.cfg["permitir_trucos"] = False
    elif modo == "infancia":
        monkeypatch.setattr(p.j.infancia, "datos", {"fase": "infancia"})
    else:
        monkeypatch.setattr(p.app, "enlace", object(), raising=False)
    assert EP.opciones_movil(p) == []
    with pytest.raises(ValueError):
        EP.exportar(p, None)
    assert not r.exists()


def test_no_recuperar_objetos_consumidos_y_conservar_el_equipo_del_otro_juego(robot, tmp_path, monkeypatch):
    p, ruta = inicio(robot, tmp_path, monkeypatch)
    clave = next(x["id"] for x in p.datos["objetos"] if x["id"] != "botiquin" and x.get("precio"))
    p.j.objetos[clave] = 1
    d = EP.exportar(p, None)
    assert d["objetos"][clave] == 1
    d["objetos"]["fs_documentos"] = 1
    respuesta = P.guardar(ruta, d, "fs", d["revision"])
    EP._recibir(p, respuesta)
    del p.j.objetos[clave]
    nuevo = EP.exportar(p, respuesta)
    assert clave not in nuevo["objetos"]
    assert nuevo["objetos"]["fs_documentos"] == 1
