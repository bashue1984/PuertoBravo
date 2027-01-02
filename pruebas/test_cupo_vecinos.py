"""Los cupos solo afectan a altas ambientales, nunca a una amistad existente."""
import json

from juego import calle, ciclo_vida as C, cupo_vecinos as CV
from juego.entidades import Persona
from pruebas.test_identidad_ensenanza import _calle
from pruebas.test_nucleo_leal import miembro


def test_el_ultimo_hueco_no_crea_pareja_y_no_desaparece_por_reclutar(robot, monkeypatch):
    p, q = _calle(robot)
    p.j.comunidad.nucleo["cupo_peatones"] = 1
    monkeypatch.setitem(calle.AJUSTES, "parejas", 100)
    q.bloque = p.mundo.bloque(*p.pos())
    assert not p.pareja_de_paseo(q)
    assert p.personas == [q] and CV.inscrito(p, q, "peatones")
    assert not CV.disponibles(p, "peatones")
    q.ficha = {"confianza": 100}
    assert p.sis.nucleo.agregar(q)
    assert len(CV._totales(p)) == 1
    otro = Persona("civil", *p.pos())
    p.personas.append(otro)
    assert not p.pareja_de_paseo(otro)
    assert p.personas == [q] and not getattr(otro, "ciclo_vida", None)
    assert not CV.registrar(p, otro, "peatones")
    assert CV.disponibles(p, "agentes") == 16
    assert CV.registrar(p, q, "peatones")
    assert len(CV._totales(p)) == 1


def test_los_de_la_historia_y_la_reencarnacion_no_ocupan_dos_plazas(robot):
    p, q = _calle(robot)
    assert CV.disponibles(p, "peatones") == 48
    q.tag = "historia"
    p.presentacion(q)
    assert CV.disponibles(p, "peatones") == 47
    p.presentacion(q)
    q.ficha["confianza"] = 100
    q.tag = None
    assert p.sis.nucleo.agregar(q)
    assert CV.disponibles(p, "peatones") == 47
    original = C.cuerpo(p, q)["id"]
    assert p.sis.nucleo.religar(original, original, C.nuevo_cuerpo(p), "nuevo")
    assert CV.disponibles(p, "peatones") == 47


def test_limite_por_partida_y_mudanza(robot):
    p, q = _calle(robot)
    assert CV.disponibles(p, "agentes") == 16
    assert CV.disponibles(p, "peatones") == 48
    assert CV.registrar(p, q, "peatones")
    p.sis.nucleo.menu()
    menu = p.app.pila[-1]
    next(o for o in menu.opciones if o.texto == "Población pacífica").accion()
    limites = p.app.pila[-1]
    assert "0 de 16" in limites.opciones[0].texto and "1 de 48" in limites.opciones[1].texto
    limites.opciones[1].accion()
    lista = p.app.pila[-1]
    assert lista.opciones[lista.i].texto == "48"
    next(o for o in lista.opciones if o.texto == "1").accion()
    assert p.app.pila[-1] is limites and "1 de 1" in limites.opciones[1].texto
    p.app.pila[:] = [p]
    p.cambiar_mapa("monteferro", 100, 90)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.app.partida
    assert not CV.disponibles(p, "peatones")
    assert CV.disponibles(p, "agentes") == 16
    amiga = miembro(p, nombre="Olga")
    assert CV.inscrito(p, amiga, "peatones") or C.cuerpo(p, amiga)["id"] in CV._totales(p)
    p.j.comunidad.nucleo["cupo_peatones"] = -1
    assert CV.disponibles(p, "peatones") > 128


def test_migrar_pacificos_y_no_duplicar_fila(robot):
    p, q = _calle(robot)
    q.ficha = {"presentado": True}
    C.cuerpo(p, q)
    a = Persona("policia", *p.pos())
    a.policia_pacifico = True
    p.personas.append(a)
    C.cuerpo(p, a)
    p.a_dict()
    p.j.comunidad.nucleo.pop("vecinos_pacificos", None)
    assert CV.disponibles(p, "peatones") == 47 and CV.disponibles(p, "agentes") == 15
    assert CV.inscrito(p, q, "peatones") and CV.inscrito(p, a, "agentes")
    assert len(CV._totales(p)) == 2
