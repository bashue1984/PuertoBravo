"""Las patrullas y sus oyentes pueden reconsiderar sus ideas al escuchar, nunca al abrir un menú."""
import json
from pathlib import Path

import pytest

from herramientas.i18n.fusionar import problema

from juego import aprender_estrella as AE, ciclo_vida as C, discernimiento as D, predicacion
from juego import comunidades_datos, rondas_cabildo, ultratumba as U, visitantes_cielo as V
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_ensenanza_estrella import _bien, TODOS
from pruebas.test_invitaciones_nucleo import _encuentro
from pruebas.test_nucleo_leal import miembro, persona
from pruebas.test_visitantes_cielo import _visita


def _afiliar(p, q, tipo="inquisicion"):
    c = C.cuerpo(p, q)
    c["faccion_ronda"] = tipo
    assert D.adepto(p, q)
    return c


def _comprobar(p, q):
    assert C.cuerpo(p, q)["camino_estrella"]
    assert not predicacion.afiliacion(p, q)
    assert AE.decision(p, q) == "aprendida"


@pytest.mark.parametrize("tipo", rondas_cabildo.TIPOS)
def test_aplazar_una_leccion_no_es_rechazar_toda_ayuda(robot, monkeypatch, tipo):
    p, _, q = _encuentro(robot)
    c = _afiliar(p, q, tipo)
    antes = _bien(p)
    monkeypatch.setattr(AE.AZAR, "choice", lambda opciones: pytest.fail("No es una decisión genérica"))
    monkeypatch.setattr(D.AZAR, "random", lambda: .999)
    assert "ahora" in AE.ensenar(p, q)
    assert c["faccion_ronda"] == tipo and not AE.decision(p, q) and _bien(p) == antes
    monkeypatch.setattr(D.AZAR, "random", lambda: 0.)
    assert "Madre/Padre Dios" in AE.ensenar(p, q)
    _comprobar(p, q)
    assert not AE.ensenar(p, q) and _bien(p) == antes + 1


def test_leccion_entre_vecinos_y_decisiones_anteriores(robot, monkeypatch):
    p, a, b = _encuentro(robot)
    monkeypatch.setattr(D.AZAR, "random", lambda: 0.)
    assert AE.ensenar(p, a)
    _afiliar(p, b, "psiquiatria")
    for decision in ("practica", "ninguna"):
        q = persona(p, nombre="Nadia")
        q.x = a.x
        _afiliar(p, q)[AE.CLAVE] = decision
        assert not AE.ensenar(p, q)
    assert AE.paso(p, 15)
    _comprobar(p, b)
    assert _bien(p, a) == 1 and _bien(p) == 1 and not _bien(p, b)
    assert not AE.paso(p, 15)
    assert all(predicacion.afiliacion(p, q) for q in p.personas if q.nombre == "Nadia")


def test_quien_acepto_una_doctrina_local_puede_cambiar_de_parecer(robot, monkeypatch):
    p, _, _ = _encuentro(robot)
    monkeypatch.setattr(D.AZAR, "random", lambda: 0.)
    antes = _bien(p)
    doctrinas = comunidades_datos.CULTOS.union(("humanista",))
    for doctrina in sorted(doctrinas):
        q = persona(p, nombre="Alex")
        c = C.cuerpo(p, q)
        c["edad_dias"] = 26 * C.ANIO
        assert D.transmitir(p, q, doctrina) and c["ensenanza_local"] == doctrina
        assert AE.ensenar(p, q)
        _comprobar(p, q)
        assert "ensenanza_local" not in c and not D.transmitir(p, q, doctrina)
    assert _bien(p) == antes + len(doctrinas)


def test_el_nucleo_incluye_a_la_persona_ausente_sin_cambiar_a_otras(robot, monkeypatch):
    p, a, _ = _encuentro(robot)
    b = miembro(p, nombre="Carla")
    c = miembro(p, nombre="Tomás")
    _afiliar(p, a)
    _afiliar(p, b, "psiquiatria")
    p.personas.remove(b)
    monkeypatch.setattr(D.AZAR, "random", lambda: .999)
    assert AE.ensenar(p, a)
    _comprobar(p, a)
    p.sis.nucleo.menu()
    assert predicacion.afiliacion(p, b)
    _elegir(robot, TODOS)
    _comprobar(p, b)
    assert AE.decision(p, c) == "aprendida" and not C.cuerpo(p, c).get("camino_estrella")
    _elegir(robot, TODOS)
    assert _bien(p) == 3


def test_solo_dar_noticias_del_cielo_permite_oir_el_testimonio(robot, monkeypatch):
    p = _visita(robot, monkeypatch)
    monkeypatch.setattr(D.AZAR, "random", lambda: 0.)
    U.consultar(p)["almas"]["cielo:luz"]["reformada"] = True
    lejos = persona(p, nombre="Ariadna")
    lejos.x += 22.
    _afiliar(p, lejos)
    for tipo, texto, nombre in (("inquisicion", "bienvenida", "Lidia"), ("psiquiatria", "cúspide", "Clara")):
        q = persona(p, nombre=nombre)
        _afiliar(p, q, tipo)
        _elegir(robot, "Pedir consejo a Elio")
        assert not AE.decision(p, q)
        _elegir(robot, "Pedir noticias del Cielo a Elio")
        assert texto in robot.dicho() and q.nombre in robot.dicho()
        _comprobar(p, q)
    assert V.visita(p)["nombre"] == "Elio" and not _bien(p)
    assert predicacion.afiliacion(p, lejos) and not AE.decision(p, lejos)


def test_traducciones_de_la_decision_personal():
    originales = None
    for idioma in ("en", "de", "pt", "pl", "ru", "vi", "zh"):
        ruta = Path("data/idiomas") / idioma / "mods/revelacion_estrella.json"
        textos = json.loads(ruta.read_bytes())["textos"]
        if originales is None:
            originales = set(textos)
        assert set(textos) == originales and len(textos) == 2
        for es, traduccion in textos.items():
            assert not problema(es, traduccion) and "{n}" in traduccion
