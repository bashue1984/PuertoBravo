"""El reproche depende de dos vidas concretas, nunca del nombre ni de la zona."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, discernimiento as D, karma_vidas as K, mapas_ultratumba as M, ultratumba as U
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_necesidades_npc import _persona
from pruebas.test_ultratumba import _abrir, _ir


OPCION = "Oír el reproche de Lara a Saúl"


def _vidas(p, rechaza=False):
    alumno, maestro, homonimo = (_persona(p) for _ in range(3))
    alumno.nombre, maestro.nombre, homonimo.nombre = "Lara", "Saúl", "Saúl"
    for q in (maestro, homonimo):
        C.cuerpo(p, q)["faccion_ronda"] = "psiquiatria"
    if rechaza:
        C.cuerpo(p, alumno)["oracion_estrella"] = "ninguna"
    assert D.transmitir(p, alumno, "psiquiatria", "extrema", guia=maestro) is not rechaza
    for _ in range(10):
        for q in (alumno, maestro, homonimo):
            assert K.registrar(p, q, "muerte")
        K.avanzar(p, 365)
    return alumno, maestro, homonimo


def _despedir(p, q):
    c = C.cuerpo(p, q)
    assert K.destino(p, c) == "infierno"
    q.muerto = True
    C.baja(p, q, False)
    return "vida:" + c["id"]


def test_reproche_entre_zonas_solo_al_guia_real_sin_otra_condena(robot):
    p, s = _abrir(robot)
    alumno, maestro, homonimo = _vidas(p)
    almas = U.consultar(p)["almas"]
    aprendiz = almas[_despedir(p, alumno)]
    _despedir(p, homonimo)
    _ir(robot, s, M.ZONAS.index(aprendiz["zona"]))
    assert OPCION not in _textos(robot)
    robot.tecla(pygame.K_ESCAPE)
    clave = _despedir(p, maestro)
    assert "vida:" + aprendiz["guia_doctrina"] == clave and aprendiz["origen_doctrina"] == "psiquiatria"
    assert almas[clave]["zona"] != aprendiz["zona"]
    robot.tecla(pygame.K_j)
    assert _textos(robot).count(OPCION) == 1
    antes = copy.deepcopy(almas), K.balance(p)
    _elegir(robot, OPCION)
    texto = p.app.voz.registro[-1]
    assert all(x in texto for x in ("Lara", "Saúl", "Infierno", "mentiras"))
    assert antes == (almas, K.balance(p))


@pytest.mark.parametrize("quien", ["alumno", "maestro"])
def test_el_reproche_caduca_si_uno_llega_al_cielo_o_renace(robot, quien):
    p, s = _abrir(robot)
    alumno, maestro, _ = _vidas(p)
    guia, discipulo = _despedir(p, maestro), _despedir(p, alumno)
    almas = U.consultar(p)["almas"]
    _ir(robot, s, M.ZONAS.index(almas[discipulo]["zona"]))
    accion = next(o.accion for o in robot.app.pila[-1].opciones if o.texto == OPCION)
    clave = guia if quien == "maestro" else discipulo
    assert U.auxilio(p, clave, "escuchar") and U.auxilio(p, clave, "guiar")
    n = len(p.app.voz.registro)
    accion()
    assert OPCION not in _textos(robot) and not any("mentiras" in t for t in p.app.voz.registro[n:])
    almas[clave]["prefiere_paz"] = False
    assert U.ofrecer_vida(p, clave)
    U.retornos(p)
    assert almas[clave]["reino"] == "mortal"
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_j)
    assert OPCION not in _textos(robot)


def test_rechazar_no_crea_vinculo_incluso_si_ambos_acaban_en_el_infierno(robot):
    p, s = _abrir(robot)
    alumno, maestro, _ = _vidas(p, rechaza=True)
    _despedir(p, maestro)
    a = U.consultar(p)["almas"][_despedir(p, alumno)]
    _ir(robot, s, M.ZONAS.index(a["zona"]))
    assert OPCION not in _textos(robot) and "guia_doctrina" not in a
