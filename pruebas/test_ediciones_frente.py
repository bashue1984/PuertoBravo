"""Catálogos personales sin copiar recursos ni cambiar el equipo de otras personas."""
import json

import pygame
import pytest

from juego import catalogo_frente as C, ediciones_frente as F, menus_lugar, menus_juego, puesto_fijo as P
from pruebas.test_182_trucos import _partida
from pruebas.test_cheats_inventario import _elegir


def carpeta(tmp_path, n=2):
    d = tmp_path / "data" / "catalogos_locales" / "FrenteSonoro"
    d.mkdir(parents=True)
    material = {f"modelo_{i}": {"nombre": "Nebulosa", "precio": -999, "ruta": "../no"} for i in range(n)}
    material["a"] = {"nombre": "  Luz  de   día  "}
    (d / "armas.json").write_text(json.dumps(material), encoding="utf-8")
    modelos = {k: dict(nombre="Costa", categoria=k) for k in (*C.CATEGORIAS, "otro")}
    (d / "vehiculos.json").write_text(json.dumps(modelos), encoding="utf-8")
    return d


def test_lectura_por_referencia_agrupa_y_no_escribe(tmp_path):
    d = carpeta(tmp_path, 262)
    antes = {f: f.read_bytes() for f in d.iterdir()}
    datos, veh = {}, []
    C.instalar(datos, lambda d, filas: veh.extend(filas), base=tmp_path)
    fichas = datos["coleccion_frente"]
    assert len(fichas) == 264 and len(set(fichas.values())) == 264
    assert {c for _, _, c in veh} == {"tierra", "aire", "agua"}
    assert all(len(k) == 24 for k in fichas)
    assert ("Luz de día", "personal") in fichas.values()
    assert {f: f.read_bytes() for f in d.iterdir()} == antes
    assert "precio" not in str(fichas) and "ruta" not in str(fichas)


@pytest.mark.parametrize("contenido", [b"[1,2]", b"null", b"{", b'{"k":1,"k":2}', b'{"n":{"nombre":"<html>"}}',
                                       b'{"a/b":{"nombre":"Nombre"}}', b"\xff", b"x" * (C.LIMITE + 1)])
def test_no_cargar_datos_invalidos(tmp_path, contenido):
    ruta = tmp_path / "armas.json"
    ruta.write_bytes(contenido)
    assert not C.filas(ruta)


def partida(robot, monkeypatch, tmp_path, n=2):
    p = _partida(robot)
    carpeta(tmp_path, n)
    d = {}
    C.instalar(d, base=tmp_path)
    monkeypatch.setitem(p.datos, "coleccion_frente", d["coleccion_frente"])
    p.app.pila[:] = [p]
    p.j.dinero = 1000000
    return p


def test_inventario_truco_paginacion_y_equipo_original(robot, monkeypatch, tmp_path):
    p = partida(robot, monkeypatch, tmp_path, n=27)
    assert not F.opcion(p)
    p.truco_hacer("todas_las_armas")
    assert len(p.j.comunidad.ediciones["propias"]) == 29 and not F.conceder(p)
    antes = json.loads(json.dumps(p.j.armas))
    robot.tecla(pygame.K_i)
    _elegir(robot, "Armas")
    _elegir(robot, "Colección de Frente")
    _elegir(robot, "Ediciones personales")
    assert len(p.app.pila[-1].opciones) == 4
    assert p.app.pila[-1].opciones[-1].texto == "Volver"
    robot.tecla(pygame.K_RETURN)
    assert len(p.app.pila[-1].opciones) == F.PAGINA + 1
    assert p.app.pila[-1].opciones[-1].texto == "Volver"
    _elegir(robot, "Luz de día")
    ficha = next(F._bases(p, False))
    robot.tecla(pygame.K_RETURN)
    assert F.nombre(p, ficha).startswith("Luz de día")
    assert p.j.arma == ficha["id"] and p.j.armas == antes
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = robot.app.partida
    assert q.j.comunidad.ediciones == p.j.comunidad.ediciones
    assert "Luz de día" not in str(q.j.comunidad.ediciones)
    monkeypatch.delitem(q.datos, "coleccion_frente", raising=False)
    assert F.nombre(q, ficha) == ficha["nombre"] and F.opcion(q) == []


def test_armeria_compra_y_cancelacion_con_saldo_real(robot, monkeypatch, tmp_path):
    p = partida(robot, monkeypatch, tmp_path)
    p.cfg["permitir_trucos"] = False
    local = next(l for l in p.lugares.values() if l.tipo == "armeria" and l.mapa == p.mundo.id)
    menus_lugar._armeria(p, local)
    _elegir(robot, "Colección de Frente")
    _elegir(robot, "Ediciones personales")
    dinero = p.j.dinero
    _elegir(robot, "Luz de día")
    cobrar = p.app.pila[-1].opciones[0].accion
    robot.tecla(pygame.K_ESCAPE)
    cobrar()
    assert p.j.dinero == dinero and not F.opcion(p)
    _elegir(robot, "Luz de día")
    accion = p.app.pila[-1].opciones[0].accion
    robot.tecla(pygame.K_RETURN)
    assert 0 < p.j.dinero < dinero
    pagado = p.j.dinero
    accion()
    _elegir(robot, "Luz de día")
    assert p.j.dinero == pagado and len(p.j.comunidad.ediciones["propias"]) == 1


def test_sede_sin_suma_repetida_y_sin_red(robot, monkeypatch, tmp_path):
    p = partida(robot, monkeypatch, tmp_path)
    assert F.conceder(p) == 4
    sede = {"resistencia": 20}
    F.opcion(p, sede=sede, vigente_sede=lambda: True)[0].accion()
    _elegir(robot, "Instalaciones fijas")
    _elegir(robot, "Costa")
    valor = sede["resistencia"]
    _elegir(robot, "Costa")
    assert valor == sede["resistencia"] > 20
    p.en_servidor = True
    assert not F.opcion(p, factor=1.) and not F.conceder(p)


def test_portatil_conserva_el_equipo_y_deja_la_plaza_en_la_base(robot, monkeypatch, tmp_path):
    p = partida(robot, monkeypatch, tmp_path)
    p.truco_hacer("todas_las_armas")
    fijo = next(k for k, (_, tipo) in p.datos["coleccion_frente"].items() if tipo == "fijo")
    sede = {"resistencia": 40, "exposicion_frente": fijo}
    antes = json.loads(json.dumps(p.j.armas))
    F.opcion(p)[0].accion()
    _elegir(robot, "Instalaciones fijas")
    _elegir(robot, "Costa")
    assert p.app.pila[-1].titulo.startswith("Edición portátil")
    ficha = next(F._bases(p, False))
    robot.tecla(pygame.K_RETURN)
    assert F.nombre(p, ficha).startswith("Edición portátil")
    assert p.j.armas == antes
    assert "Costa" in F.opcion(p, sede=sede, vigente_sede=lambda: True)[0].texto
    assert sede == {"resistencia": 40, "exposicion_frente": fijo}
    p.app.pila[:] = [p]
    assert p.j.arma == ficha["id"] and P.quieto(p) and not P.sentado(p)
    sitio = p.pos()
    robot.tecla(pygame.K_UP)
    p.app.teclas.add(pygame.K_UP)
    p.caminar(.1)
    p.app.teclas.discard(pygame.K_UP)
    assert p.pos() == sitio
    robot.tecla(pygame.K_0)
    assert p.j.arma == "punos" and not P.quieto(p) and "Costa" in robot.dicho()
    p.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_0, mod=0, nueva_pulsacion=False))
    assert p.j.arma == "punos"
    robot.tecla(pygame.K_0)
    assert p.j.arma == ficha["id"] and P.quieto(p)
    assert p.j.armas == antes and not P.sentado(p)
    monkeypatch.delitem(p.datos, "coleccion_frente")
    assert not P.quieto(p)


def test_al_cargar_datos_solo_nombres_locales_fuera_del_servidor(tmp_path, monkeypatch):
    from juego import flota_local, mundo, rutas

    carpeta(tmp_path)
    real = rutas.base
    monkeypatch.setattr(C, "carpetas", lambda base: iter([tmp_path / "data" / "catalogos_locales" / "FrenteSonoro"]))
    d = mundo.cargar_datos()
    assert rutas.base is real
    assert len(d["coleccion_frente"]) == 4
    assert set(d["nombres_flota_local"]) == {"agua", "tierra", "aire"}
    modelos = flota_local.Catalogo(((x["id"], x) for x in d["vehiculos"]), nombres=d["nombres_flota_local"])
    for familia in ("fl_verbena", "fl_mirlo", "fl_estela"):
        par, = modelos.etiquetas(familia)
        assert par[0] in d["solo_sin_conexion"]["vehiculos"]
        assert modelos[par[0]]["nombre"].startswith("Costa")
    for dl in (mundo.cargar_datos(traducir=False), mundo.cargar_datos(con_mods=False)):
        assert "coleccion_frente" not in dl and not dl.get("nombres_flota_local")



def test_puesto_personal_sin_catalogo_local_se_puede_quitar(robot):
    p = _partida(robot)
    p.app.pila[:] = [p]
    p.truco_hacer("todas_las_armas")
    ficha = next(F._bases(p, False))
    p.elegir_arma(ficha["id"])
    assert not P.quieto(p)
    menus_juego.menu_armas(p)
    _elegir(robot, "Usar como puesto portátil")
    assert p.app.pila[-1] is p and P.quieto(p)
    robot.tecla(pygame.K_0)
    assert not P.quieto(p)
    robot.tecla(pygame.K_0)
    assert P.quieto(p)
    menus_juego.menu_armas(p)
    _elegir(robot, "Quitar el puesto portátil")
    assert not P.quieto(p) and p.j.arma == ficha["id"]
