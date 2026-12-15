"""Medidas de clases seguidas y límites de trabajo independientes de la velocidad del equipo."""
from collections import Counter
import copy
import json
from time import perf_counter

import pygame
import pytest

from juego import cafeterias, clientela, comercio_catalogo as K, locales, menus_vida, necesidades_npc as N
from juego.menus import Menu
from juego.vida import HAB_NOMBRE
from pruebas.test_cursos_sin_espera import preparar
from pruebas.test_comercio_local import tienda as tienda
from pruebas.test_necesidades_npc import _base, _persona


def _comercios(p):
    for l in p.lugares.values():
        if l.tipo == "negocio" and l.id not in p.j.propiedades and locales.mostrador_local(p, l):
            p.j.propiedades.append(l.id)
            if len(p.sis.clientela.negocios()) >= 6:
                break
    if not p.sis.clientela.negocios():
        l = p.lug("tienda_paco")
        locales.tomar(p, l, "deuda", elegir=False)
        locales.cambiar_modo(p, l, "propio")
        locales.encargado(p, l)
    return len(p.sis.clientela.negocios())


def _clase(robot, p, hab):
    l = next(l for l in p.lugares.values() if hab in (l.get("cursos") or []))
    menus_vida.academia(p, l)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu)
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith("Curso de " + HAB_NOMBRE[hab] + ":"))
    return m


def test_tiempos_de_primer_curso_repeticiones_y_cambio(robot, monkeypatch):
    p = preparar(robot, "conduccion")
    p.j.hab["punteria"] = 0
    p.cfg["vida_realista"], p.cfg["ciclo_vida"] = True, False
    p.cfg["horarios"] = "nada"
    p.cfg["llamadas_plantilla"], p.cfg["clientela_negocios"] = "no", "sencilla"
    p.reloj = 60.
    p.j.clientela.ultima = clientela._minuto(p)
    negocios = _comercios(p)
    assert negocios > 0
    gente = [_persona(p, dinero=0) for _ in range(8)]
    for q in gente:
        q.hambre, q.sed, q.sueno, q.suciedad = 100., 0., 0., 0.
        q.necesidades_ayuda_dia = p.dia
    carga = Counter()
    ofertas, cuerpo, registros, hora = N._ofertas, N._cuerpo, cafeterias.registros, p.sis.clientela._hora

    def oferta(partida, l, necesidad):
        if necesidad == "hambre":
            carga["locales"] += 1
        return ofertas(partida, l, necesidad)

    def atender(partida, q, minutos):
        if q in gente:
            carga["tramos"] += 1
        return cuerpo(partida, q, minutos)

    def leer(partida):
        carga["catalogos"] += 1
        return registros(partida)

    def clientes(h):
        carga["horas_clientela"] += 1
        return hora(h)

    monkeypatch.setattr(N, "_ofertas", oferta)
    monkeypatch.setattr(N, "_cuerpo", atender)
    monkeypatch.setattr(cafeterias, "registros", leer)
    monkeypatch.setattr(p.sis.clientela, "_hora", clientes)
    medidas, hoy = [], p.dia
    for hab, veces in (("conduccion", 3), ("punteria", 2)):
        m = _clase(robot, p, hab)
        for n in range(veces):
            antes, dinero, precio = p.reloj, p.j.dinero, p.precio("curso", 250)
            carga.clear()
            inicio = perf_counter()
            robot.tecla(pygame.K_RETURN)
            ms = (perf_counter() - inicio) * 1000
            medidas.append(dict(actividad=hab, numero=n + 1, ms=round(ms, 3), **carga))
            assert p.app.pila[-1] is m and p.j.hab[hab] == 320 * (n + 1)
            assert p.j.curso_dia == p.dia == hoy and p.reloj == pytest.approx(antes + 240)
            assert p.j.dinero == dinero - precio
            assert not hasattr(p, "_consulta_catalogo_comercio")
        robot.tecla(pygame.K_ESCAPE)
    print("ACADEMIA_TIEMPOS", json.dumps(dict(negocios=negocios, personas=len(gente),
          puertas=len(p.mundo.lugares), pulsaciones=medidas)), flush=True)
    # Se mide cada pulsación, pero no se impone un tiempo de pared en máquinas distintas.
    assert all(m["horas_clientela"] == 4 and m["tramos"] == len(gente) * 16 for m in medidas)
    assert all(0 < m["locales"] <= len(p.mundo.lugares) for m in medidas)
    assert p.j.hab["conduccion"] == 960 and p.j.hab["punteria"] == 640


def test_consultas_de_propiedad_no_generan_comedores_ni_confunden_anexos(robot, monkeypatch):
    p = _base(robot)
    p.datos = copy.deepcopy(p.datos)
    p.datos["areas_servicio"] = []
    a, b, c = list(p.mundo.lugares.values())[:3]
    p.datos["comercios_historicos"] = [
        dict(id="principal", lugar=a.id, negocio=b.id),
        dict(id="anexo", lugar=c.id, negocio=c.id, anexo=True)]
    lecturas, original = [], cafeterias.registros

    def contar(partida):
        lecturas.append(partida)
        return original(partida)

    monkeypatch.setattr(cafeterias, "registros", contar)
    for _ in range(50):
        assert K.gestionado(p, a) and K.gestionado(p, b) and not K.gestionado(p, c)
    assert not lecturas
    with K.consulta(p):
        with K.consulta(p):
            assert K.gestionado(p, b) and not K.gestionado(p, c)
            assert K.servicios(p, c)[0]["id"] == "anexo"
            datos = K.servicios(p, a)
            datos[0]["id"] = "otra"
            assert K.servicios(p, a)[0]["id"] == "principal"
    assert lecturas == [p] and not hasattr(p, "_consulta_catalogo_comercio")
    p.datos["comercios_historicos"].clear()
    assert not K.gestionado(p, a) and not K.gestionado(p, b)


def test_ofertas_solo_del_tramo_con_bolsillos_rutas_y_ultimo_articulo_independientes(tienda, monkeypatch):
    p, l, c = tienda
    p.datos["comercios_historicos"][0]["existencias"] = 1
    monkeypatch.setattr(N, "_abierto", lambda partida, sitio: sitio is l)
    a, b, sin_dinero, ultimo = [_persona(p, lugar=l, dinero=n) for n in (100, 100, 0, 100)]
    for q in (a, b, sin_dinero, ultimo):
        N._preparar(p, q)
        q.hambre, q.sed, q.sueno, q.suciedad = 100., 0., 0., 0.
    busqueda = N._BusquedaSalto()
    assert N._planear(p, a, sin_ofertas=busqueda)
    assert N._planear(p, b, sin_ofertas=busqueda)
    assert not N._planear(p, sin_dinero, sin_ofertas=busqueda)
    x, y = a.necesidades_npc, b.necesidades_npc
    assert x["ruta"] == y["ruta"] and x["ruta"] is not y["ruta"]
    assert x["oferta"] == y["oferta"] and x["oferta"] is not y["oferta"]
    assert x["solicitud_comercio"] != y["solicitud_comercio"]
    assert N.persona(p, a, 1, salto=True, sin_ofertas=busqueda)
    assert a.dinero < 100 and c.caja(l)["saldo"] == 100 - a.dinero
    assert not N._planear(p, ultimo, sin_ofertas=busqueda)
    N.persona(p, b, 1, salto=True, sin_ofertas=busqueda)
    assert b.dinero == ultimo.dinero == 100 and len(c.datos["recibos"]) == 1
    assert c.datos["almacenes"]["mostrador"]["stock"]["sandwich"] == 0
    p.dia += 1
    assert N._planear(p, ultimo, sin_ofertas=busqueda)


def test_igual_recorrido_con_obstaculo_y_movilidad_recalculada_por_tramo(robot, monkeypatch):
    p = _base(robot)
    q = _persona(p)
    N._preparar(p, q)
    x, y = q.x, q.y
    intentos, calculos = [], []
    monkeypatch.setattr(p.sis.servicios_mayores, "velocidad_npc", lambda persona: 2.)

    def transitable(tx, ty):
        intentos.append((tx, ty))
        return tx <= x + 3.

    def factor(partida, persona):
        calculos.append(persona)
        return .9 if persona.sed < 85 else .6

    monkeypatch.setattr(p.mundo, "transitable", transitable)
    monkeypatch.setattr(N, "paso_total", factor)

    def recorrido(salto):
        q.x, q.y, q.sed = x, y, 0.
        q.necesidades_npc = dict(fase="camino", mapa=p.mundo.id, ruta=[[x + 100., y]], sin_mover=0.)
        intentos.clear()
        calculos.clear()
        assert N.persona(p, q, 4., salto=salto)
        q.sed = 95.
        assert N.persona(p, q, 2., salto=salto)
        return (q.x, q.y, list(intentos)), len(calculos)

    normal, antes = recorrido(False)
    rapido, despues = recorrido(True)
    assert normal == rapido and len(rapido[2]) > 24
    assert antes > 24 and despues == 2
