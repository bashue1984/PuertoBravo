"""La adhesión espontánea depende de las dos decisiones reales, no del nivel de confianza."""
import pytest

from juego import alianza_alienigena as AA, ciclo_vida, nucleo_estado as NE
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida
from pruebas.test_alianza_alienigena import _a_pie


def crear(p, lado, confianza=0):
    q = Persona("civil", *p.pos(), "Testigo")
    p.personas.append(q)
    q.ficha = {"nombre": "Testigo", "confianza": confianza}
    if lado:
        ciclo_vida.cuerpo(p, q)["bando_alienigena"] = lado
    return q


@pytest.mark.parametrize("lado,otro", [("ayuda", "captura"), ("captura", "ayuda")])
def test_eleccion_en_ambos_sentidos_y_lealtad_posterior(robot, lado, otro):
    p = _partida(robot)
    _a_pie(p)
    aliado = crear(p, lado)
    contrario = crear(p, otro, 100)
    neutral = crear(p, "", 100)
    AA.conversion(p)
    assert not NE.miembro(p, aliado)
    accion = AA.rescatar if lado == "ayuda" else AA._entregar
    assert accion(p, "mirador_puerto")
    assert NE.miembro(p, aliado)
    assert not p.sis.nucleo.acepta(contrario) and not p.sis.nucleo.agregar(contrario)
    assert not NE.miembro(p, contrario) and p.sis.nucleo.agregar(neutral)
    antes = NE.ficha(p, aliado)
    p.sis.nucleo._tiempo(1., .05)
    assert NE.ficha(p, aliado) is antes
    _a_pie(p, "desguace")
    cambio = AA._entregar if lado == "ayuda" else AA.rescatar
    assert cambio(p, "desguace")
    assert NE.miembro(p, contrario) and NE.ficha(p, aliado) is antes


def test_no_se_recluta_un_cadaver_ni_un_atacante_ni_un_ausente(robot):
    p = _partida(robot)
    _a_pie(p)
    assert AA.rescatar(p, "mirador_puerto")
    caido, enemigo, ausente, tardio = [crear(p, "ayuda") for _ in range(4)]
    caido.muerto = enemigo.hostil = True
    p.personas.remove(ausente)
    p.sis.nucleo._tiempo(1., .05)
    assert NE.miembro(p, tardio)
    assert not any(NE.miembro(p, q) for q in (caido, enemigo, ausente))
