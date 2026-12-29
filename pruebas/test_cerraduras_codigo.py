"""Puertas con teclado de la ciudad, uso compartido y salida de los dos centros de datos."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, menus_lugar, navegacion_interiores as N
from juego import espiritu, i18n, programa_llaves as programa, recursos_infinitos as RI
from juego import necesidades_npc, viajeros_peatones
from juego.entidades import Persona
from juego.menus import EntradaTexto, Menu, Opcion
from pruebas.ayudas import elegir
from pruebas.test_navegacion_interiores import colocar, nueva, recargar
from pruebas.test_idiomas_familia_diario import _fragmento, _huecos


CENTROS = [("pb_datos_puerto", "datos_puerto", "4172"), ("pb_datos_torres", "datos_torres", "6035")]


def teclado(p, puerta="pb_datos_puerto"):
    l = colocar(p, puerta)
    menus_lugar.lugar(p, l)
    m = p.app.pila[-1]
    assert isinstance(m, Menu) and "Introducir el código" in m.opciones[0].texto
    return l, m


def escribir(robot, codigo):
    elegir(robot, "Introducir el código")
    assert isinstance(robot.app.pila[-1], EntradaTexto)
    for cifra in codigo:
        robot.tecla(ord(cifra), unicode=cifra)
    robot.tecla(pygame.K_RETURN)


@pytest.mark.parametrize("puerta,mapa,codigo", CENTROS)
def test_teclado_error_acierto_guardar_recargar_y_salir_con_opcion_apagada(robot, puerta, mapa, codigo):
    p = nueva(robot)
    p.cfg["pacifismo"] = True
    p.j.objetos["ganzua"] = 2
    l, m = teclado(p, puerta)
    antes = copy.deepcopy((p.j.objetos, p.j.dinero, p.completadas, p.decisiones, p.dia, p.reloj))
    robot.dicho()
    robot.tecla(pygame.K_F1)
    assert " ".join(codigo) in robot.dicho()
    escribir(robot, "0000")
    assert p.app.pila[-1] is m and p.mundo.id == "puerto_bravo"
    escribir(robot, codigo)
    assert p.mundo.id == mapa and p.app.pila[-1] is p
    assert antes == (p.j.objetos, p.j.dinero, p.completadas, p.decisiones, p.dia, p.reloj)
    assert p.mundo.tipo == "interior" and p.mundo.transitable(*p.pos())
    assert p.pos() == pytest.approx((p.lugares[l.get("a_lugar")].x, p.lugares[l.get("a_lugar")].y))
    q = recargar(robot, p)
    assert q.mundo.id == mapa
    q.cfg["llaves_electronicas"] = False
    robot.tecla(pygame.K_RETURN)
    assert isinstance(q.app.pila[-1], N.PasoInterior)
    elegir(robot, q.app.pila[-1].opciones[0].texto)
    assert q.mundo.id == "puerto_bravo" and q.pos() == pytest.approx((l.x, l.y))
    menus_lugar.lugar(q, q.lugares[puerta])
    assert q.app.pila[-1] is q


def test_codigo_con_cero_inicial_y_entrada_cerrada_no_admite_otra_respuesta(robot):
    p = nueva(robot)
    l = colocar(p, "pb_datos_puerto")
    l.d = dict(l.d, codigo_puerta="0420")
    _, m = teclado(p)
    elegir(robot, "Introducir el código")
    entrada = p.app.pila[-1]
    antigua = entrada.al_aceptar
    for cifra in "420":
        robot.tecla(ord(cifra), unicode=cifra)
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is m
    antigua("0420")
    assert p.app.pila[-1] is m and p.mundo.id == "puerto_bravo"
    escribir(robot, "0420")
    assert p.mundo.id == "datos_puerto"


def test_ganzua_usa_una_sola_unidad_y_no_modifica_el_objetivo(robot):
    p = nueva(robot)
    p.j.objetos["ganzua"] = 2
    puerta = colocar(p, "pb_datos_puerto")
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1].titulo == puerta.nombre
    antes = p.completadas[:], dict(p.decisiones)
    antigua = next(o.accion for o in p.app.pila[-1].opciones if o.texto == "Usar una ganzúa")
    elegir(robot, "Usar una ganzúa")
    assert p.mundo.id == "datos_puerto" and p.j.objetos["ganzua"] == 1
    antigua()
    assert p.mundo.id == "datos_puerto" and p.j.objetos["ganzua"] == 1
    assert (p.completadas, p.decisiones) == antes


@pytest.mark.parametrize("cambio", ["cerrar", "cubrir", "volver", "mision", "cuerpo", "lugar",
                                    "destino", "lejos", "pacifismo", "red", "sin_ganzua", "opcion"])
def test_una_orden_caducada_no_gasta_ni_cruza(robot, cambio):
    p = nueva(robot)
    p.j.objetos["ganzua"] = 1
    l, m = teclado(p)
    usar = next(o.accion for o in m.opciones if o.texto.startswith("Usar una ganzúa"))
    if cambio == "cerrar":
        robot.tecla(pygame.K_ESCAPE)
    elif cambio in ("cubrir", "volver"):
        otro = Menu(p.app, "Otro", [Opcion("Esperar")])
        p.app.abrir(otro)
        if cambio == "volver":
            p.app.cerrar(otro)
    elif cambio == "mision":
        l.d = dict(l.d, requiere="pendiente")
    elif cambio == "cuerpo":
        C.estado(p)["jugador"] = C.nuevo_cuerpo(p, 21)
    elif cambio == "lugar":
        l.d = dict(l.d, codigo_puerta="9999")
    elif cambio == "destino":
        d = p.lugares[l.get("a_lugar")]
        d.d = dict(d.d, a_lugar="otro")
    elif cambio == "lejos":
        p.j.x += 80
    elif cambio == "pacifismo":
        p.cfg["pacifismo"] = True
    elif cambio == "red":
        p.en_servidor = True
    elif cambio == "sin_ganzua":
        p.j.objetos["ganzua"] = 0
    else:
        p.cfg["llaves_electronicas"] = False
    antes = p.j.objetos["ganzua"], p.reloj, p.mundo, p.pos(), list(p.app.pila)
    try:
        usar()
        assert antes == (p.j.objetos["ganzua"], p.reloj, p.mundo, p.pos(), p.app.pila)
    finally:
        p.en_servidor = False


def test_ni_menores_ni_misiones_sin_cumplir_entran_por_una_puerta_de_codigo(robot):
    p = nueva(robot)
    l = colocar(p, "pb_datos_torres")
    C.cuerpo(p)["edad_dias"] = 17 * C.ANIO
    menus_lugar.lugar(p, l)
    assert p.app.pila[-1] is p
    C.cuerpo(p)["edad_dias"] = 28 * C.ANIO
    l.d = dict(l.d, requiere="pendiente")
    menus_lugar.lugar(p, l)
    assert p.app.pila[-1] is p
    assert p.mundo.id == "puerto_bravo" and "pendiente" not in p.completadas


def test_instalar_el_programa_en_la_ciudad_y_reutilizarlo_en_el_otro_centro(robot):
    p = nueva(robot)
    p.j.objetos["ganzua"] = 2
    coste = programa.reglas(p)["programa"]
    p.j.objetos[RI.COMPONENTES] = coste
    _, menu = teclado(p)
    antigua = next(o.accion for o in menu.opciones if o.texto.startswith("Instalar el programa de llaves"))
    elegir(robot, "Instalar el programa de llaves")
    assert programa.instalado(p) and p.j.objetos[RI.COMPONENTES] == 0
    assert p.app.pila[-1] is menu
    p.j.objetos[RI.COMPONENTES] = coste
    antigua()
    elegir(robot, "Usar el programa de llaves")
    assert p.mundo.id == "datos_puerto" and p.j.objetos["ganzua"] == 2
    q = recargar(robot, p)
    assert programa.instalado(q)
    robot.tecla(pygame.K_RETURN)
    elegir(robot, q.app.pila[-1].opciones[0].texto)
    teclado(q, "pb_datos_torres")
    elegir(robot, "Usar el programa de llaves")
    assert q.mundo.id == "datos_torres" and q.j.objetos["ganzua"] == 2
    assert q.j.objetos[RI.COMPONENTES] == coste


@pytest.mark.parametrize("puerta,mapa,codigo", CENTROS)
def test_una_terminal_solo_recarga_desde_dentro_y_con_las_opciones_activas(robot, puerta, mapa, codigo):
    p = nueva(robot)
    d = espiritu.estado(p)["meridiano"] = dict(v=1, salud=34, energia=17, sector=1)
    teclado(p, puerta)
    escribir(robot, codigo)
    assert p.mundo.id == mapa
    l = colocar(p, mapa + "_terminal")
    for clave in ("epoca_orbita", "tecnologia_orbital", "llaves_electronicas"):
        p.cfg[clave] = False
        menus_lugar.lugar(p, l)
        assert p.app.pila[-1] is p
        p.cfg[clave] = True
    robot.tecla(pygame.K_RETURN)
    m = p.app.pila[-1]
    assert m.titulo == l.nombre
    recarga = m.opciones[0].accion
    p.j.y += 20
    recarga()
    assert d["salud"] == 34 and d["energia"] == 17
    p.j.y = l.y
    elegir(robot, "Recargar el traje de Meridiano")
    assert d == dict(v=1, salud=100, energia=100, sector=1)
    robot.tecla(pygame.K_ESCAPE)
    d["salud"] = 50
    recarga()
    assert d["salud"] == 50


@pytest.mark.parametrize("puerta,mapa,codigo", CENTROS)
def test_visitante_camino_autonomo_ida_vuelta_y_teclado_independiente(robot, puerta, mapa, codigo):
    p = nueva(robot)
    l = colocar(p, puerta)
    p.j.objetos["ganzua"] = 2
    q = Persona("civil", l.x + 3, l.y, "Visitante")
    p.personas.append(q)
    q.tr_bolsillo = {"dinero": 89, "objetos": [], "municion": 0}
    cuerpo = C.cuerpo(p, q)["id"]
    necesidades_npc.guardar(p)
    identidad = q.necesidades_id

    def caminar(q, l):
        visitas = p.sis.interiores_fisicos.visitas
        antes = p.mundo, p.pos(), p.reloj, p.j.objetos["ganzua"]
        visitas.calle(.1, .1)
        d = p.lugares[l.get("a_lugar")]
        assert visitas.rutas[q]["viaje"] is d and q in p.personas
        for _ in range(600):
            visitas.calle(.1, .1)
            if q not in p.personas:
                break
        assert q not in p.personas, (q.x, q.y, q.vel, getattr(q, "_visita_local", None),
                                     visitas.rutas.get(q, {}).get("ruta"))
        assert q not in visitas.rutas and q.dist(l.x, l.y) <= 1.5
        assert antes == (p.mundo, p.pos(), p.reloj, p.j.objetos["ganzua"])
        fila, = [r for r in p._necesidades_npc["mapas"][d.mapa]
                 if r["cuerpo"]["necesidades_id"] == identidad]
        assert fila["cuerpo"]["necesidades_npc"]["puerta_llegada"] == d.id

    caminar(q, l)
    p = recargar(robot, p)
    teclado(p, puerta)
    escribir(robot, "0000")
    assert p.mundo.id == "puerto_bravo"
    escribir(robot, codigo)
    assert p.mundo.id == mapa
    necesidades_npc.restaurar(p)
    dentro, = [a for a in p.personas if getattr(a, "necesidades_id", None) == identidad]
    assert C.cuerpo(p, dentro)["id"] == cuerpo and dentro.tr_bolsillo == q.tr_bolsillo
    salida = p.lugares[mapa + "_salida"]
    visitas = p.sis.interiores_fisicos.visitas
    assert not viajeros_peatones.proponer(visitas)
    p.cfg["llaves_electronicas"] = False
    # Deja que pasee por el edificio y vuelva a escoger la puerta sin recolocarlo.
    se_alejo = False
    for _ in range(1200):
        p.actualizar_personas(.4, entorno=False)
        se_alejo |= dentro.dist(salida.x, salida.y) > 18
        visitas.calle(.4, .4)
        if dentro in visitas.rutas:
            break
    assert se_alejo and dentro in visitas.rutas
    caminar(dentro, salida)
    robot.tecla(pygame.K_RETURN)
    elegir(robot, p.app.pila[-1].opciones[0].texto)
    necesidades_npc.restaurar(p)
    fuera, = [a for a in p.personas if getattr(a, "necesidades_id", None) == identidad]
    assert p.mundo.id == "puerto_bravo" and C.cuerpo(p, fuera)["id"] == cuerpo
    assert fuera.tr_bolsillo == q.tr_bolsillo and p.j.objetos["ganzua"] == 2


@pytest.mark.parametrize("puerta,mapa,codigo", CENTROS)
def test_poblacion_interior_y_revalidar_al_cruzar(robot, puerta, mapa, codigo, azar_fijo):
    p = nueva(robot)
    l = colocar(p, puerta)
    q = Persona("civil", l.x, l.y, "Visitante")
    p.personas.append(q)
    visitas = p.sis.interiores_fisicos.visitas
    assert viajeros_peatones.proponer(visitas)
    p.cfg["llaves_electronicas"] = False
    assert not viajeros_peatones.cruzar(visitas, q, visitas.rutas[q])
    assert q in p.personas and viajeros_peatones.enlace(p, l) is None
    p.cfg["llaves_electronicas"] = True
    l.d = dict(l.d, codigo_puerta="XX")
    assert viajeros_peatones.enlace(p, l) is None
    l.d = dict(l.d, codigo_puerta=codigo)
    p.en_servidor = True
    try:
        assert viajeros_peatones.enlace(p, l) is None
    finally:
        p.en_servidor = False
    colocar(p, mapa + "_terminal")
    p.lluvia = False
    for _ in range(40):
        p._poblar()
    civiles = [a for a in p.personas if a.tipo == "civil" and not a.tag and not a.muerto]
    assert civiles and all(p.mundo.transitable(a.x, a.y) for a in civiles)
    assert not any(v.ia == "trafico" for v in p.vehiculos)


@pytest.mark.parametrize("idioma", ["en", "de", "pl", "pt", "ru", "vi", "zh"])
def test_etiquetas_del_teclado_y_los_centros(monkeypatch, idioma):
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar(idioma) == idioma
        textos = _fragmento(idioma, "cerraduras_codigo")
        assert textos.keys() == _fragmento("en", "cerraduras_codigo").keys()
        for clave, valor in textos.items():
            assert i18n.tr(clave) == valor and _huecos(clave) == _huecos(valor)
    finally:
        i18n.cargar(anterior)
