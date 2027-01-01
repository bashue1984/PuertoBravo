"""Se gasta de la mochila real. Un capítulo no prende fuego a otra ciudad o a otro siglo."""
import pygame

from juego import conservacion_urbana as CU, estado_redes as ER, fuego_silvestre as FS
from juego import materiales_inventario as MI, menus_juego, productos_limpieza as PL, proveedores as P
from juego import ecologia_local, fenomenos_locales as FL, emergencias_edificios as EE
from pruebas.ayudas import elegir
from pruebas.test_cronicas_mundo import tomo
from pruebas.test_historica import partida, pasado
from pruebas.test_182_trucos import _poner


def test_armas_comparten_reservas_y_no_confirman_solamente_al_elegir(robot):
    p = partida(robot, adultos=True)
    p.j.sustancias["alcohol"] = 1
    p.j.objetos["bidon"] = 1
    p.sis.silvicultura.st().productos["aguarras"] = 1
    p.teletransportar(*ER.punto(p, "selva"))
    menus_juego.menu_armas(p)
    elegir(robot, "Fuego y explosivos")
    elegir(robot, "Bidón de gasolina, reservas para el fuego, 1")
    assert any("Marcado" in o.texto for o in p.app.pila[-1].opciones)
    robot.tecla(pygame.K_ESCAPE)
    assert p.j.objetos["bidon"] == 1
    elegir(robot, "Aguarrás, reservas para el fuego, 1")
    elegir(robot, "Alcohol")
    elegir(robot, "Confirmar fuego combinado")
    assert p.vc_fuegos[-1]["intensidad"] == 3 and p.j.objetos["bidon"] == 1
    assert p.j.sustancias["alcohol"] == p.sis.silvicultura.st().productos["aguarras"] == 0
    assert p.app.pila[-1].titulo == "Fuego y explosivos"
    assert not any(o.texto.startswith("Aguarrás") for o in p.app.pila[-1].opciones)


def test_romanos_y_aurora_comparten_la_bolsa_pero_no_los_efectos(robot):
    p = tomo(robot)
    p.cfg["adultos"] = True
    p.j.redes.datos["productos"] = {"aerosol": 1}
    p.j.dinero = 10000
    inicio = p.pos(), p.mundo.id, p.j.estrellas, p.dia
    elegir(robot, "Roma, año")
    elegir(robot, "Objetos del viajero")
    elegir(robot, "Pintar el punto")
    assert PL._usos(p, "aerosol") == 0
    elegir(robot, "Comprar Lágrima del Oráculo")
    elegir(robot, "Comprar Eco de Aurora")
    elegir(robot, "Materiales inflamables")
    elegir(robot, "Lágrima del Oráculo")
    elegir(robot, "Eco de Aurora")
    elegir(robot, "Confirmar fuego combinado")
    e = ecologia_local.Paraje(p, 410)
    assert FL._vigente(e) == "matorral" and e.d["ultimo_incendio_provocado"]["intensidad"] == 3
    assert e.d["grafiti"] and not MI.inventario(p) and p.j.dinero < 10000
    assert not p.vc_fuegos and inicio == (p.pos(), p.mundo.id, p.j.estrellas, p.dia)
    assert not FL._vigente(ecologia_local.Paraje(p)) and not FL._vigente(ecologia_local.Paraje(p, 2186))
    assert not ecologia_local.Paraje(p, 2186).d.get("grafiti")
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Objetos del viajero")
    assert any("Grafiti en el punto" in o.texto for o in p.app.pila[-1].opciones)


def test_mapas_fisicos_y_cruce_de_1929(robot):
    p = partida(robot, adultos=True)
    _poner(p, "inventario_epocas")
    p.j.objetos["bidon"] = 3
    p.j.sustancias["eco_aurora"] = 2
    p.j.redes.datos["productos"] = {"aerosol": 16}
    mundo = p.mundo
    for m in p.mapas.values():
        p.mundo = m
        assert PL._usos(p, "aerosol") == 16
        assert {"bidon", "eco_aurora"} <= MI.inventario(p).keys(), m.id
        if m.tipo in ("mar", "recinto", "interior"):
            continue
        assert CU.activo(p) and P.activo(p), m.id
        assert FS.suelo(p, *ER.punto(p, "selva")), m.id
    p.mundo = mundo
    pasado(p)
    assert ER.era(p) == 1929 and PL._usos(p, "aerosol") == 16
    assert {"bidon", "eco_aurora"} <= MI.inventario(p).keys()
    p.teletransportar(*ER.punto(p, "selva"))
    assert FS.suelo(p, *p.pos()), (p.mundo.tipo, p.mundo.superficie(*p.pos()), p.pos(), ER.punto(p, "selva"),
                                   FS.habilitado(p), CU.protegida(p), CU.activo(p), p.mundo.ancho, p.mundo.alto)
    assert FS.colilla(p, *p.pos(), p.j, "material")
    assert p.mundo.transitable(-1, -1)
    assert EE.incendio(p, "esquina", -1, -1)
    p.vc_fuegos.clear()
    EE.paso(p, .5)
    assert len(p.vc_fuegos) == 2 and any(f["x"] == -1 and f["y"] == -1 for f in p.vc_fuegos)
