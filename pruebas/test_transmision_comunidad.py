"""Un vecino puede aprender durante un encuentro real y libre en su comunidad."""
import pytest

from juego import ciclo_vida as C, comunidades as CO, discernimiento as D, programa_diario as PD
from juego.entidades import Persona
from pruebas.test_comunidades import entrar, elegir, fila, partida
from pruebas.test_programa_diario import salir


def _visita(robot, ident):
    p = partida(robot)
    grupo, l = next((g, l) for g, l in CO._sedes(p) if g["id"] == ident)
    p.dia = 5
    h, nombre, escena = next(PD.actos(p, grupo, l))
    p.reloj = h * 60 + 1.
    p.j.x, p.j.y = l.x, l.y
    q = Persona("civil", l.x, l.y, nombre="Inés")
    p.personas.append(q)
    q.ciclo_vida = C.nuevo_cuerpo(p, 29)
    visitas = p.sis.interiores_fisicos.visitas
    visitas._programar(l, q)
    visitas.calle(.1, .1)
    assert CO._asistentes(p, l) == [q.nombre]
    return p, grupo, l, q, f"{h:02d}:00. {nombre}.", escena


@pytest.mark.parametrize("ident", ["cristiana", "musulmana", "judia", "hindu", "budista", "humanista", "cultural"])
def test_aprendizaje_en_la_sede_solo_al_terminar_el_acto(robot, monkeypatch, ident):
    p, grupo, l, q, opcion, escena = _visita(robot, ident)
    monkeypatch.setattr(D.AZAR, "random", lambda: 0.)
    entrar(p, l.id)
    elegir(robot, "Programa diario")
    fila(p, "Vecinos presentes. Inés")
    assert not D.doctrina(q)
    hora = p.reloj
    elegir(robot, opcion)
    assert p.reloj == hora + 15 and p.app.voz.registro[-1].startswith(escena)
    if ident == "cultural":
        assert not D.doctrina(q) and p.app.voz.registro[-1] == escena
    else:
        assert D.doctrina(q) == ident
        assert q.nombre in p.app.voz.registro[-1] and grupo["nombre"] in p.app.voz.registro[-1]


def test_el_directorio_no_transmite_pero_el_taller_si(robot, monkeypatch):
    p, grupo, l, q, opcion, _ = _visita(robot, "hindu")
    monkeypatch.setattr(D.AZAR, "random", lambda: 0.)
    assert CO.menu_comunidades(p)
    elegir(robot, l.nombre)
    elegir(robot, "Programa diario")
    elegir(robot, opcion)
    assert not D.doctrina(q)
    salir(robot)
    entrar(p, l.id)
    elegir(robot, "Actividades y celebraciones")
    elegir(robot, grupo["actividad"])
    assert D.doctrina(q) == "hindu"
    assert p.app.voz.registro[-1].startswith(grupo["texto"])


@pytest.mark.parametrize("motivo", ["declina", "sale", "interrumpido", "aprendida", "practica", "ninguna"])
def test_sin_aceptacion_o_asistencia_no_hay_ensenanza(robot, monkeypatch, motivo):
    p, grupo, l, q, opcion, escena = _visita(robot, "budista")
    monkeypatch.setattr(D.AZAR, "random", lambda: 1. if motivo == "declina" else 0.)
    entrar(p, l.id)
    elegir(robot, "Programa diario")
    if motivo == "sale":
        p.sis.interiores_fisicos.visitas.limpiar()
    elif motivo == "interrumpido":
        monkeypatch.setattr(p, "pasar_horas", lambda h: p.eventos.emitir("tiempo", minutos=5., dt=0.))
    elif motivo != "declina":
        q.ciclo_vida["oracion_estrella"] = motivo
    elegir(robot, opcion)
    assert not D.doctrina(q)
    if motivo == "interrumpido":
        assert not CO._registro(p, grupo)
    else:
        assert p.app.voz.registro[-1] == escena
