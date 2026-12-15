"""La panadería real de 1929 conserva su compra diaria y sus personas."""
import copy
import json
import math
import os

import pygame
import pytest

from juego import ciclo_vida as C, combate_interiores as CI, necesidades_npc as N
from juego import mundo as M, cifrado, rutas, plano_interior, encuentros
from editor import modelo
from pruebas.test_esquemas_de_datos import _claves_desconocidas
from juego.personal_interiores import clave
from pruebas.test_interiores_fisicos import preparar, abrir, elegir, situar, caminar
from pruebas.test_necesidades_npc import _persona
from pruebas.test_171_cocina import _sin_azar, _ajustar
from pruebas.test_caja_clientes import llegar


def panaderia(robot):
    p, _ = preparar(robot)
    l = p.lugares["nc_panaderia"]
    p.cambiar_mapa(l.mapa, l.x, l.y)
    p.mision = p.trabajo = None
    p.personas, p.vehiculos, p.objetos, p.explosiones = [], [], [], []
    p.t_evento = p.t_poblar = p.t_policia = 1e9
    p.cfg["horarios"] = "todo"
    p.reloj, p.j.dinero, p.j.encima = 12 * 60, 1000, []
    assert p.mundo.id == "new_calder" and p.mundo.epoca == 1929
    assert p.mundo.lugares[l.id] is l and p.lugar_abierto(l)
    assert p.sis.comercio_local.negocio(l) is None
    return p, l


def salir(p, s):
    p.app.cerrar(s)
    while p.app.pila[-1] is not p:
        p.app.cerrar(p.app.pila[-1])


def test_panaderia_camino_real_disponibilidad_diaria_caja_y_puerta(robot):
    p, l = panaderia(robot)
    exterior = p.pos()
    libro = copy.deepcopy(p.j.comercio_local.datos)
    s = abrir(robot, p, l)
    assert s.plano.datos["id"] == "sorrentino" and s.plano.datos["lugar"] == l.id
    dependiente = s._dependiente_fisico
    assert "Sorrentino" in dependiente.nombre and "Paco" not in dependiente.nombre
    punto = next(o for o in s.plano.puntos if o["id"] == "pan")
    caminar(robot, s, (punto["x"], punto["y"]))
    pan = next(prod for pa, genero in p.surtido(l) if pa["id"] == "panaderia" for prod in genero)
    # El producto de oferta nunca se agota: el escenario de escasez debe desactivar esa excepción.
    _ajustar(falta_prob=100, oferta_descuento=0)
    assert p.oferta_de(l) is None and p.agotado(l, pan)
    robot.tecla(pygame.K_RETURN)
    elegir(robot, pan["nombre"] + ":")
    assert p.sis.interiores_fisicos.compras._pedido(s) == {}
    assert p.j.dinero == 1000 and p.j.encima == []
    _sin_azar()
    elegir(robot, pan["nombre"] + ":")
    robot.tecla(pygame.K_ESCAPE)
    assert p.sis.interiores_fisicos.compras._pedido(s) == {pan["id"]: 1}
    caminar(robot, s, (s.plano.mostrador["x"], s.plano.mostrador["y"]))
    precio = p.precio_producto(l, pan)
    robot.tecla(pygame.K_RETURN)
    repetir = elegir(robot, "Pagar el pedido")
    assert p.j.dinero == 1000 - precio and p.j.encima == [p._lote_de(pan)]
    despues = copy.deepcopy((p.j.dinero, p.j.encima, p.j.stats))
    repetir()
    assert (p.j.dinero, p.j.encima, p.j.stats) == despues
    assert p.j.comercio_local.datos == libro
    caminar(robot, s, s.plano.entrada)
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and p.mundo.id == "new_calder" and p.pos() == exterior
    assert abrir(robot, p, l)._dependiente_fisico is dependiente


def test_muebles_sorrentino_son_solidos_y_la_ruta_no_atraviesa_el_pan(robot):
    p, l = panaderia(robot)
    s = abrir(robot, p, l)
    s.xy = (45., 50.)
    robot.tecla(pygame.K_LEFT)
    robot.frames(50, mantener=(pygame.K_LEFT,), dt=.05)
    assert 44 < s.xy[0] < 45 and s.xy[1] == pytest.approx(50)
    assert s.mundo.superficie(43, 50) == "pared"
    ruta = s.mundo.ruta(45, 50, 41, 50)
    assert ruta[0] == (45, 50) and ruta[-1] == (41, 50)
    assert all(s.mundo.transitable(*punto) for punto in ruta)
    assert any(y < 47 or y > 53 for _, y in ruta)


def test_horario_historico_impide_entrada_sin_crear_personal_y_permite_salir(robot):
    p, l = panaderia(robot)
    p.reloj = 3 * 60
    assert p.lugar_abierto(l)  # El permiso narrativo no es el horario del comercio.
    assert not encuentros.local_abierto(p, l)[0] and not N._abierto(p, l)
    assert not CI.abrir(p, l)
    assert clave(l) not in p.j.comunidad.interiores.get("personal", {})
    p.reloj = 12 * 60
    s = abrir(robot, p, l)
    p.reloj = 3 * 60
    assert not p.sis.interiores_fisicos.abierto(l)
    situar(s, "salida")
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and p.mundo.id == "new_calder"


def test_dependientes_distintos_conservan_bolsillos_al_viajar_guardar_y_cargar(robot):
    p, paco = preparar(robot)
    cuerpo_presente = C.cuerpo(p)["id"]
    s = abrir(robot, p, paco)
    primero = s._dependiente_fisico
    id_paco = C.cuerpo(p, primero)["id"]
    primero.dinero = primero.tr_bolsillo["dinero"] = 81
    primero.tr_bolsillo["objetos"] = [{"id": "objeto_de_mod", "serie": "Paco"}]
    salir(p, s)
    l = p.lugares["nc_panaderia"]
    p.cambiar_mapa(l.mapa, l.x, l.y)
    p.reloj = 12 * 60
    s = abrir(robot, p, l)
    segundo = s._dependiente_fisico
    id_panaderia = C.cuerpo(p, segundo)["id"]
    assert C.cuerpo(p)["id"] != cuerpo_presente
    assert id_panaderia != id_paco and segundo is not primero
    assert primero not in p.personas
    segundo.dinero = segundo.tr_bolsillo["dinero"] = 37
    segundo.tr_bolsillo["objetos"] = [{"id": "objeto_de_mod", "serie": "Sorrentino"}]
    d = json.loads(json.dumps(p.a_dict()))
    filas = d["jugador"]["interiores_fisicos"]["personal"]
    assert filas[clave(paco)]["cuerpo"]["ciclo_vida"]["id"] == id_paco
    assert filas[clave(l)]["cuerpo"]["ciclo_vida"]["id"] == id_panaderia
    salir(p, s)
    p.app.empezar_partida(d)
    p = robot.p
    l = p.lugares["nc_panaderia"]
    s = abrir(robot, p, l)
    q = s._dependiente_fisico
    assert C.cuerpo(p, q)["id"] == id_panaderia and q.dinero == q.tr_bolsillo["dinero"] == 37
    assert q.tr_bolsillo["objetos"] == [{"id": "objeto_de_mod", "serie": "Sorrentino"}]
    salir(p, s)
    paco = p.lugares["tienda_paco"]
    p.cambiar_mapa(paco.mapa, paco.x, paco.y)
    p.reloj = 12 * 60
    s = abrir(robot, p, paco)
    q = s._dependiente_fisico
    assert C.cuerpo(p)["id"] == cuerpo_presente
    assert C.cuerpo(p, q)["id"] == id_paco and q.dinero == q.tr_bolsillo["dinero"] == 81
    assert q.tr_bolsillo["objetos"] == [{"id": "objeto_de_mod", "serie": "Paco"}]
    assert sum(C.cuerpo(p, a)["id"] == id_paco for a in p.personas) == 1


def test_cliente_historico_camino_caja_y_compra_nativa_sin_copia(robot):
    p, l = panaderia(robot)
    p.cfg["vida_realista"], p.cfg["permitir_trucos"] = True, False
    q = _persona(p, lugar=l, dinero=100)
    q.estado, q.arma, q.hostil, q.activo = "quieto", None, False, False
    N._preparar(p, q)
    ident = C.cuerpo(p, q)["id"]
    q.hambre = 90
    oferta = next(o for o in N._ofertas(p, l, "hambre") if o.get("producto") and not o.get("comercio"))
    q.necesidades_npc = {"fase": "camino", "mapa": l.mapa, "lugar": l.id, "necesidad": "hambre",
                        "oferta": oferta, "ruta": [],
                        "retorno": {"xy": [l.x, l.y], "bloque": q.bloque, "u": q.u, "estado": "quieto"}}
    s = abrir(robot, p, l)
    robot.frames(2, dt=.05)
    caja = p.sis.interiores_fisicos.caja
    assert caja.esperando(q) and s.gente.count(q) == 1
    assert q.dinero == 100 and not q.necesidades_npc.get("pagado")
    dinero_jugador = p.j.dinero
    llegar(robot, s, q, caja)
    assert q.necesidades_npc["fase"] == "cuidado"
    assert q.necesidades_npc["pagado"] == oferta["precio"]
    assert q.dinero == q.tr_bolsillo["dinero"] == 100 - oferta["precio"]
    assert q.necesidades_compras == 1 and C.cuerpo(p, q)["id"] == ident
    assert math.dist(s.posiciones[q], (s.plano.mostrador["x"], s.plano.mostrador["y"])) <= 2.1
    assert p.j.dinero == dinero_jugador and not caja.cobrar(s)


def test_mod_dependiente_y_catalogo_nativo_sin_contaminar_datos_base(tmp_path, monkeypatch):
    addon = cifrado.leer_json(os.path.join(rutas.MODS, "new_calder_interiores.json"))
    calder = cifrado.leer_json(os.path.join(rutas.MODS, "new_calder.json"))
    base = M.cargar_datos(con_mods=False, traducir=False)
    assert {d["lugar"] for d in base["interiores_fisicos"]} == {
        "tienda_paco", "tienda_centro", "mercado_pb", "sl_super", "sl_mercado",
        "mf_economato", "cb_tienda", "ff_tienda", "vs_tienda",
    }
    assert all(m["id"] != "new_calder" for m in base["mapas"])
    monkeypatch.setattr(rutas, "MODS", str(tmp_path))
    (tmp_path / "new_calder_interiores.json").write_text(json.dumps(addon), encoding="utf-8")
    sin_calder = M.cargar_datos(con_mods=True, traducir=False)
    for seccion in ("interiores_fisicos", "rutinas_vehiculos"):
        assert not any(d["lugar"] in ("nc_panaderia", "nc_almacenes") for d in sin_calder[seccion])
    assert any("new_calder" in error for error in sin_calder["errores_mods"])
    (tmp_path / "new_calder.json").write_text(json.dumps(calder), encoding="utf-8")
    completos = M.cargar_datos(con_mods=True, traducir=False)
    assert not completos["errores_mods"]
    for seccion in ("interiores_fisicos", "rutinas_vehiculos"):
        assert {d["lugar"] for d in completos[seccion] if d["mapa"] == "new_calder"} == {"nc_panaderia", "nc_almacenes"}
    mod = modelo.Mod.desde_crudo(addon)
    errores, _ = modelo.comprobar(mod, modelo.Catalogo(completos))
    assert errores == []
    assert _claves_desconocidas(mod.secciones["interiores_fisicos"], "interiores_fisicos", []) == []
    for fila in addon["interiores_fisicos"]:
        plano = plano_interior.Plano(fila)
        assert plano.ruta(*plano.entrada, plano.mostrador["x"], plano.mostrador["y"])
