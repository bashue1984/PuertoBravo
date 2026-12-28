"""El personal de refuerzo va a trabajar, cobra una jornada y vuelve a la calle."""
import pytest

from juego import ciclo_vida as C, necesidades_npc as N, turnos_peatones as T
from juego.entidades import Persona
from pruebas.test_interiores_fisicos import preparar, abrir
from pruebas.test_necesidades_npc import _persona


def _tienda(robot):
    p, l = preparar(robot)
    p.cfg["vida_realista"] = True
    p.personas.clear()
    q = _persona(p, lugar=l, dinero=0)
    return p, l, q, p.sis.interiores_fisicos.visitas


def _empezar(p, l, q, v):
    assert T.asignar(v)
    r = v.rutas[q]
    assert r["lugar"] is l and q._visita_local == "camino"
    v._exterior(.05)
    assert q._visita_local == "dentro"
    return r


def test_jornada_peaton_cobra_solo_tiempo_trabajado_sale_y_no_repite_al_cargar(robot):
    p, l, q, v = _tienda(robot)
    paga = next(f["paga"] for f in p.datos["jornadas"] if f["id"] == "reponedor")
    dinero = p.j.dinero
    r = _empezar(p, l, q, v)
    assert T.trabajar(v, q, r, 0) and q.dinero == 0
    p.reloj += 240
    v._exterior(.05)
    assert q.dinero == q.tr_bolsillo["dinero"] == paga // 2
    v._exterior(.05)
    assert q.dinero == paga // 2
    p.reloj += 240
    v._exterior(.05)
    assert q._visita_local == "volver"
    v._exterior(.05)
    assert q not in v.rutas and not getattr(q, "_visita_local", None)
    assert q.dinero == q.tr_bolsillo["dinero"] == paga and p.j.dinero == dinero
    assert not T.trabajar(v, q, r, .05)
    recargado = Persona("civil", l.x, l.y)
    N.cargar_persona(recargado, N.guardar_persona(q))
    p.personas[:] = [recargado]
    assert not T.asignar(v)
    assert recargado.dinero == paga
    p.dia += 1
    assert T.asignar(v) and recargado in v.rutas


def test_peaton_recorre_la_tienda_real_sin_sustituir_al_cajero(robot):
    p, l, q, v = _tienda(robot)
    s = abrir(robot, p, l)
    cajero = p.sis.interiores_fisicos.dependiente(s)
    assert cajero is not None and cajero is not q
    s.actualizar(.05)
    assert q in v.rutas
    for _ in range(600):
        s.actualizar(.05)
        if q in s.visitantes and not v.rutas[q]["ruta"]:
            break
    assert q in s.visitantes and q not in s.gente and not v.rutas[q]["ruta"]
    assert s.posiciones[q] != s.posiciones[cajero] and s.posiciones[q] != s.plano.entrada
    p.reloj += 90
    s.actualizar(.05)
    assert q.dinero > 0 and p.sis.interiores_fisicos.dependiente(s) is cajero
    assert p.personas.count(q) == 1 and s.visitantes.count(q) == 1


@pytest.mark.parametrize("caso", ["menor", "hostil", "ocupado", "sin_realismo", "cerrado", "muerto", "menor_sin_cuerpo"])
def test_turno_rechaza_personas_o_local_no_disponibles(robot, caso, monkeypatch):
    p, l, q, v = _tienda(robot)
    if caso == "menor":
        q.ciclo_vida = C.nuevo_cuerpo(p, 17)
    elif caso == "menor_sin_cuerpo":
        q.edad = 16
    elif caso == "hostil":
        q.hostil = True
    elif caso == "ocupado":
        q.tag = "mision"
    elif caso == "sin_realismo":
        p.cfg["vida_realista"] = False
    elif caso == "cerrado":
        monkeypatch.setattr(v, "_abierto", lambda lugar: False)
    elif caso == "muerto":
        q.muerto = True
    assert not T.asignar(v)
    assert q not in v.rutas and q.dinero == 0


def test_visita_corriente_no_es_un_empleo_y_el_cierre_corta_el_turno(robot, monkeypatch):
    p, l, q, v = _tienda(robot)
    v._programar(l, q)
    v._exterior(.05)
    r = v.rutas[q]
    espera = r["espera"]
    assert not T.trabajar(v, q, r, .05) and r["espera"] == espera
    v._soltar(q)
    _empezar(p, l, q, v)
    monkeypatch.setattr(N, "_abierto", lambda p, l: False)
    p.reloj += 1
    v._exterior(.05)
    assert q._visita_local == "volver" and q.dinero == 0


def test_turno_interrumpido_no_cuenta_ausencia_ni_duplica_el_jornal(robot):
    p, l, q, v = _tienda(robot)
    paga = next(f["paga"] for f in p.datos["jornadas"] if f["id"] == "reponedor")
    r = _empezar(p, l, q, v)
    p.reloj += 120
    v._exterior(.05)
    assert q.dinero == paga // 4
    v._soltar(q)
    p.reloj += 60
    assert not T.trabajar(v, q, r, .05)
    otro = Persona("civil", l.x, l.y)
    N.cargar_persona(otro, N.guardar_persona(q))
    p.personas[:] = [otro]
    _empezar(p, l, otro, v)
    p.reloj += 120
    v._exterior(.05)
    assert otro.dinero == paga // 2
    p.reloj += 240
    v._exterior(.05)
    assert otro.dinero == paga and otro._visita_local == "volver"
