"""Sucesión local de agresiones, testigos reales y respuesta proporcional."""
import pytest

from juego import antichauvinismo as A, caos, charla
from juego.entidades import Persona
from test_182_trucos import _partida


@pytest.fixture
def partida(robot):
    p = _partida(robot, trucos=False, antichauvinismo=True, sin_policia=False, testigos="corren")
    p.mision = None
    p.j.x, p.j.y = 0., 0.
    return p


def persona(p, genero="m", tipo="civil", caracter="chulo", confianza=0):
    q = Persona(tipo, 1., 0.)
    charla.ficha(q).update(genero=genero, caracter=caracter, confianza=confianza, edad=30)
    p.personas.append(q)
    return q


def golpear(p, n, genero="m"):
    for _ in range(n):
        A.ataque(p, persona(p, genero))


@pytest.mark.parametrize("grupo,otro", [("m", "h"), ("h", "m")])
def test_tres_personas_distintas_y_un_solo_aviso(partida, grupo, otro):
    p = partida
    testigo, leal, neutral = persona(p, otro), persona(p, otro, confianza=80), persona(p, grupo)
    victima = persona(p, grupo)
    for _ in range(6):
        A.ataque(p, victima)
    golpear(p, 1, grupo)
    assert not testigo.hostil
    golpear(p, 1, grupo)
    assert testigo.hostil and testigo.estado == "ataca" and not leal.hostil and not neutral.hostil
    tardio = persona(p, otro)
    golpear(p, 3, grupo)
    assert not tardio.hostil


@pytest.mark.parametrize("cambio", ["otro", "tiempo", "salto", "apagar", "red"])
def test_interrupcion_de_la_serie(partida, cambio):
    p = partida
    testigo = persona(p, "h")
    golpear(p, 2)
    if cambio == "otro":
        golpear(p, 1, "h")
    elif cambio == "tiempo":
        p.t += A.VENTANA
    elif cambio == "salto":
        p.reloj += 60
    elif cambio == "apagar":
        p.cfg["antichauvinismo"] = False
        golpear(p, 1)
        p.cfg["antichauvinismo"] = True
    else:
        p.en_servidor = True
        golpear(p, 1)
        p.en_servidor = False
    golpear(p, 1)
    assert not testigo.hostil


def test_excepciones_y_autoria(partida):
    p = partida
    testigo = persona(p, "h")
    golpear(p, 2)
    for atributo in ("agresor", "deportivo", "inofensivo", "de_banda"):
        q = persona(p)
        setattr(q, atributo, True)
        A.ataque(p, q)
    p._cm_autor_npc = testigo
    golpear(p, 1)
    p._cm_autor_npc = None
    p._dano_aliado = .5
    golpear(p, 1)
    p._dano_aliado = None
    assert not testigo.hostil
    golpear(p, 1)
    assert testigo.hostil


@pytest.mark.parametrize("caracter,confianza,puntos", [("timido", 0, 2), ("chulo", 0, 6), ("chulo", 60, 2)])
def test_agente_testigo_real_y_una_sola_actuacion(partida, monkeypatch, caracter, confianza, puntos):
    p = partida
    agente = persona(p, "h", "policia", caracter, confianza)
    llamadas = []
    monkeypatch.setattr(p, "delito", lambda valor, texto, siempre: llamadas.append((valor, siempre)))
    agente.x = 120.
    golpear(p, 1)
    agente.x = 1.
    golpear(p, 2)
    assert not llamadas
    golpear(p, 4)
    assert llamadas == [(puntos, True)]


def test_denuncia_pendiente_necesita_un_testigo_vivo(partida, monkeypatch):
    p = partida
    testigo = persona(p, "h", caracter="timido")
    llamadas = []
    monkeypatch.setattr(p, "delito", lambda *a, **kw: llamadas.append(kw))
    golpear(p, 3)
    assert not llamadas and not testigo.hostil
    aviso, = caos._rt(p)["pendientes"]
    assert aviso["q"] is testigo
    testigo.muerto = True
    p.t = aviso["t"] + 1.
    caos.actualizar(p, .05)
    assert not llamadas
