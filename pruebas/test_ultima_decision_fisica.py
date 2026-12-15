"""El último instante de una persona concreta nunca es una resurrección."""
from types import SimpleNamespace

import pytest

from juego import ciclo_vida as C, familia_cuidados as FC, nucleo_combate as NC
from juego import nucleo_estado as NE
from juego.entidades import Persona, Vehiculo
from pruebas.test_infancia_integracion import nueva
from pruebas.test_infancia_familia_adulta import terminar_familia
from pruebas.test_nucleo_leal import partida, miembro


def madre(robot, infancia=False):
    p = nueva(robot)
    if infancia:
        FC.entrando_mapa(p)
    else:
        terminar_familia(p)
    q, f = next((q, f) for q, f in p._familia_actores.items() if f.get("parentesco") == "madre")
    q.necesidades_lugar = q.necesidades_mapa = None
    f["confianza"] = 100
    q.ficha = dict(getattr(q, "ficha", None) or {}, confianza=100)
    q.dinero = 51
    assert not q.muerto and q.ciclo_vida is f["cuerpo"] and q in p.personas
    return p, q, f


def comprobar(p, q, f):
    assert q.ciclo_vida is f["cuerpo"] and NE.espiritual(p, q)
    assert not f.get("muerto") and not q.muerto and not f["cuerpo"].get("muerto")
    assert not f["cuerpo"].get("botin_solto") and q.salud > 0
    assert NE.ficha(p, q)["vida"] is f["cuerpo"]
    assert q in p.personas and not getattr(q, "_causa_baja_notificada", False)


@pytest.mark.parametrize("infancia", [True, False])
def test_dano_terminal_al_familiar_antes_de_la_baja_y_nunca_con_un_rasguno(robot, infancia):
    p, q, f = madre(robot, infancia)
    salud, dinero, objetos = q.salud, q.dinero, list(p.objetos)
    p.herir_por_otro(q, 1, None)
    assert q.salud == salud - 1 and not NE.miembro(p, q)
    if infancia:
        p.herir_por_otro(q, q.salud, None)
    else:
        p.danar_persona(q, q.salud, atropello=True)
    comprobar(p, q, f)
    assert q.dinero == dinero and p.objetos == objetos
    assert C.estado(p)["familia"][f["id"]] is f


def test_pasajera_que_acepta_sale_con_el_mismo_cuerpo(robot):
    p, q, f = madre(robot)
    x, y = p.pos()
    v = Vehiculo(p.modelos["sedan"], x + 50., y, 0)
    p.vehiculos.append(v)
    p.personas.remove(q)
    v.pasajeros = [q]
    v._rn_causa_jugador = True
    p.explotar(v)
    comprobar(p, q, f)
    assert q not in v.pasajeros and p.personas.count(q) == 1


def test_el_primer_noqueo_no_es_una_baja(robot):
    p, q, f = madre(robot)
    p.cfg["banda_heridos"] = "realista"
    q.tipo = "aliado"
    p.sis.heridos.herir(q, q.salud)
    assert not NE.miembro(p, q) and q.salud == 0 and q.noqueado > 0
    p.sis.heridos.herir(q, 1)
    comprobar(p, q, f)
    assert q.noqueado == 0


def test_no_reofrece_ni_cambia_la_mortalidad_de_un_miembro(robot, monkeypatch):
    p = partida(robot)
    q = miembro(p)
    llamadas = []
    monkeypatch.setattr(p.sis.nucleo, "ultima_decision", lambda *a, **kw: llamadas.append(a))
    p.herir_por_otro(q, q.salud, None)
    assert not llamadas and q.muerto and not NE.espiritual(p, q)


def test_no_asigna_cuerpos_a_un_peaton_ajeno_ni_a_un_animal(robot):
    p = partida(robot)
    for tipo in ("civil", "perro"):
        q = Persona(tipo, *p.pos(), "Sin ficha")
        p.personas.append(q)
        assert not NC.ultima_decision(p, q) and not getattr(q, "ciclo_vida", None)
    assert not NC.ultima_decision(SimpleNamespace(), q)


def test_un_vecino_presente_durante_la_infancia_tiene_su_propia_decision(robot):
    p = nueva(robot)
    q = Persona("civil", *p.pos(), "Vecino")
    q.ficha = {"confianza": 100}
    p.personas.append(q)
    p.herir_por_otro(q, q.salud, None)
    assert not q.muerto and NE.espiritual(p, q)
    assert q.ciclo_vida is NE.ficha(p, q)["vida"]


def test_si_declina_la_baja_familiar_sigue_su_curso(robot, monkeypatch):
    p, q, f = madre(robot)
    observadas = []

    def declinar(c, r=None, q=None):
        observadas.append((c, q, q.muerto, q.salud))
        return False

    monkeypatch.setattr(p.sis.nucleo, "ultima_decision", declinar)
    salud = q.salud
    p.herir_por_otro(q, salud, None)
    assert observadas == [(f["cuerpo"], q, False, salud)]
    assert q.muerto and f["muerto"] and f["cuerpo"]["muerto"] and not NE.miembro(p, q)


def test_baja_de_aliado_ya_inconsciente_en_otra_ruta(robot):
    p, q, f = madre(robot)
    q.tipo = "aliado"
    q.noqueado, q.salud = 5., 0.
    assert NC.ultima_decision(p, q)
    comprobar(p, q, f)
    assert q.noqueado == 0
