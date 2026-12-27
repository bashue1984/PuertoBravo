"""Ver una agresión no convierte al testigo en su autor, tampoco en New Calder."""
import copy

import pytest

from juego import caos, equipo_especial as E, justicia_npc as J, patrulla_ordenes
from juego import riesgos_persistentes as R, trucos_armas as A
from juego.entidades import Persona
from pruebas.test_historica import partida, pasado
from pruebas.test_equipo_especial import preparar, enemigo
from pruebas.test_171_calle import _al_descubierto


def _historial(p):
    return (p.j.puntos_busqueda, p.j.estrellas, p.j.ciudadania, p.j.reputacion,
            p.j.stats.get("caos_peatones", 0), copy.deepcopy(p.cm()["delitos_dia"]))


@pytest.mark.parametrize("historico", [False, True])
@pytest.mark.parametrize("pacifico", [False, True])
def test_explosion_de_tercero_junto_a_un_testigo_inmovil(robot, monkeypatch, historico, pacifico):
    p = partida(robot, sin_policia=False, defensa_propia=False, pacifismo=pacifico)
    if historico:
        pasado(p)
    x, y = p.pos()
    autor = Persona("enemigo", x + 4, y, "Agresor")
    victima = Persona("civil", x + 10, y, "Transeúnte")
    victima.salud = 100.
    p.personas = [autor, victima, Persona("policia", x + 2, y, "Testigo")]
    avisos = []
    monkeypatch.setattr(caos, "_conciencia", lambda p: avisos.append(True))
    monkeypatch.setattr(p, "pd_en_golpe", lambda: True)
    monkeypatch.setattr(p, "_agentes_cerca", lambda radio: True)
    monkeypatch.setattr(p, "pd_escalar", avisos.append)
    monkeypatch.setattr(J, "observado", lambda *args: True)
    antes = _historial(p)
    p._estallar(dict(x=victima.x, y=victima.y, radio=3., dano=15., jugador=False,
                     autor_id=E.fuente_id(autor), arma="granada"))
    assert 0 < victima.salud < 100 and J.denunciado(p, autor)
    assert _historial(p) == antes and not avisos and not getattr(victima, "provocado", False)
    assert p.pos() == (x, y)


@pytest.mark.parametrize("orden", [False, True])
def test_el_aliado_solo_comparte_responsabilidad_por_orden_explicita(robot, monkeypatch, orden):
    p = preparar(robot)
    _al_descubierto(p)
    blanco = enemigo(p, p.j.x + 15, p.j.y)
    civil = Persona("civil", blanco.x, blanco.y + 1, "Transeúnte")
    a = Persona("aliado", *p.pos(), "Guardaespaldas")
    a.activo, a.arma = True, "especial_aturdidora"
    p.personas.extend([civil, a])
    p.orden_aliados = "atacar" if orden else ""
    denuncias = []
    monkeypatch.setattr(p, "delito", lambda *args, **kw: denuncias.append(args))
    assert E.turno_npc(p, a, .1, blanco, jugador=True)
    e = p.explosiones.pop()
    assert E.responsabilidad_jugador(e) is orden
    p.orden_aliados = "" if orden else "atacar"  # No cambia la autoría en pleno vuelo.
    p._estallar(e)
    assert E.estado(civil)["aturdido"] > 0
    assert bool(denuncias) is orden
    assert bool(getattr(civil, "provocado", False)) is orden


def test_defensa_espontanea_de_patrulla_es_del_companero(robot, monkeypatch):
    p = partida(robot, defensa_propia=False)
    x, y = p.pos()
    agente = Persona("policia", x + 1, y, "Compañera")
    rival = enemigo(p)
    p.personas.append(agente)
    monkeypatch.setitem(patrulla_ordenes.AJ.n, "defiende_acierto", 100)
    antes = _historial(p)
    golpes = []
    herir = p.herir_por_otro

    def anotar(q, dano, autor):
        golpes.append((q, autor))
        return herir(q, dano, autor)

    monkeypatch.setattr(p, "herir_por_otro", anotar)
    p.sis.patrulla_ordenes._defender(agente, .1)
    assert golpes == [(rival, agente)] and rival.salud < 100
    assert _historial(p) == antes


@pytest.mark.parametrize("origen", ["objeto", "guardado", "desconocido"])
def test_los_restos_arden_por_la_causa_actual_no_un_golpe_anterior(robot, origen):
    p = partida(robot, bomberos_acuden=True)
    x, y = p.pos()
    autor = Persona("enemigo", x + 2, y, "Incendiario")
    p.personas.append(autor)
    v = p.crear_vehiculo("sedan", x + 15, y, 0, "aparcado")
    v._rn_causa_jugador = True
    v._world_fire_owner = {"objeto": autor, "guardado": R.fuente(p, autor), "desconocido": None}[origen]
    assert not A.area_vehiculo(p, v)[0]
    p.vc_restos(v)
    fuego = p.vc_fuegos[-1]
    assert not fuego["rn_jugador"]
    assert fuego["rn_autor"] is (None if origen == "desconocido" else autor)
