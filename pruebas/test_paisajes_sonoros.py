"""Grabadora de mano y archivo de todos los ambientes en partidas locales."""
import json

import pygame

from juego import flota_local, i18n, paisajes_sonoros as PS, sonido_mas
from juego.menus import Opcion
from pruebas.test_comunidades import elegir, fila


def _abrir(p):
    opciones = p.sis.sonido_mas.opciones_movil(Opcion)
    next(o for o in opciones if o.texto == "La grabadora").accion()


def test_una_sesion_los_cuatro_ambientes_y_una_sola_venta(robot, monkeypatch):
    p = robot.nueva_partida()
    sm = p.sis.sonido_mas
    st = p.j.sonido_mas
    assert "Necesitas" in sm.grabar_todo()
    tiempos = []
    monkeypatch.setattr(p, "pasar_horas", tiempos.append)
    st.grabadora = True
    sm.grabar()
    unica = list(st.archivo)
    assert len(unica) == 1
    _abrir(p)
    elegir(robot, "Grabar en todas partes")
    assert len(tiempos) == 2 and tiempos[0] == tiempos[1]
    catalogo = {g: f for g, _, f in PS.catalogo(p)}
    cantidad = sum(len(f) * 4 for f in catalogo.values())
    assert cantidad > 100 and PS.total(p) == cantidad - 1
    assert fila(p, "Tu archivo").texto == f"Tu archivo: {cantidad} paisajes sonoros"
    assert set(catalogo["mapas"]) == set(p.mapas)
    for m in p.mapas.values():
        bases = set(p.sis.sedes._rivales(m)) if p.sis.sedes.activo() else set()
        assert set(catalogo["l/" + m.id]) == set(m.lugares) | bases
    assert {"nave_alienigena", "pod_carrera", "eq_cuadriga", "zepelin"} <= set(catalogo["vehiculos"])
    assert {"-183000000", "1521"} <= set(catalogo["viajes"])
    assert "1912" in catalogo["travesia"] and "1945" in catalogo["guerras"]
    assert "delta" in catalogo["aurora"] and "aduana" in catalogo["orbitas"]
    elegir(robot, "Grabar en todas partes")
    assert len(tiempos) == 2
    p.reloj = (p.reloj + 720) % 1440
    elegir(robot, "Grabar el ambiente de aquí")
    assert st.archivo == unica
    antes = p.j.dinero
    elegir(robot, "Vender las grabaciones")
    assert p.j.dinero == antes + cantidad * sonido_mas.AJ.entero("radio_paga")
    assert "ya tiene" in sm.vender_radio() and PS.pendientes(p) == 0
    robot.tecla(pygame.K_ESCAPE)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    p = robot.p
    assert PS.total(p) == cantidad - 1
    assert "Ya tienes" in p.sis.sonido_mas.grabar_todo()
    assert "ya tiene" in p.sis.sonido_mas.vender_radio()


def test_muestras_y_variantes_sin_repetir(robot, monkeypatch):
    p = robot.nueva_partida()
    st = p.j.sonido_mas
    st.grabadora = True
    monkeypatch.setattr(p, "pasar_horas", lambda horas: None)
    p.cfg["grabacion_global"] = False
    _abrir(p)
    assert not any(o.texto == "Grabar en todas partes" for o in p.app.pila[-1].opciones)
    elegir(robot, "Grabar el ambiente de aquí")
    elegir(robot, "Vender las grabaciones")
    assert st.archivo == st.vendidas
    robot.tecla(pygame.K_ESCAPE)
    p.cfg["grabacion_global"] = True
    _abrir(p)
    elegir(robot, "Grabar en todas partes")
    elegir(robot, "Vender las grabaciones")
    assert PS.pendientes(p) == 0
    monkeypatch.setattr(p.modelos, "nombres", {"tierra": {"nueva": "Carro de prueba"}})
    elegir(robot, "Grabar en todas partes")
    cantidad = sum(1 for k, m in p.modelos.items() if m.get("familia_local") and flota_local.TIPOS.get(k) == "tierra")
    assert cantidad and PS.pendientes(p) == cantidad * 4
    ident = "fl_chispa__nueva"
    monkeypatch.setitem(p.modelos, ident, dict(p.modelos[ident], nombre="Carro nuevo"))
    elegir(robot, "Grabar en todas partes")
    assert PS.pendientes(p) == cantidad * 4
    elegir(robot, "Tu archivo")
    elegir(robot, "Mapas")
    m = p.app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto == p.mundo.nombre)
    robot.tecla(pygame.K_RETURN)
    assert len(p.app.pila[-1].opciones) == 5
    claves = []
    sonar = p.app.son

    def sonar_con_aviso(clave, **kw):
        claves.append(clave)
        return sonar(clave, **kw)

    monkeypatch.setattr(p.app, "son", sonar_con_aviso)
    elegir(robot, "de noche con lluvia")
    assert {"lluvia", "amb_noche"} <= set(claves)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1].titulo == "Mapas"


def test_textos_ingleses(robot, monkeypatch):
    idioma = i18n.actual()
    try:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
        assert i18n.cargar() == "en"
        assert i18n.tr("Grabar en todas partes") == "Record everywhere"
        assert i18n.tr("Aurora, mundo alienígena") == "Aurora, the alien home world"
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", idioma)
        i18n.cargar()
