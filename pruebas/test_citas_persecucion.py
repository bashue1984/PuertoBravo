"""La persecución solo da lugar a una despedida cariñosa si la pareja está de acuerdo y presente."""
import pytest

from juego import charla, encuentros, justicia_npc, noches, trato_privado
from juego.entidades import Persona
from pruebas.test_180_noches import _adultos, _cerrar_hasta, _elegir, _lucia


def _pareja(robot, p):
    r = _lucia(robot, p)
    p.j.pareja = "lucia"
    r["estado"] = "pareja"
    p.j.estrellas = 1
    return r


def _buscan_a_lucia(p):
    p.j.estrellas = 0
    q = Persona("civil", *p.pos())
    q._vida_social_id, q.edad = "lucia", 29
    charla.ficha(q).update(edad=29, genero="m", interes=True, confianza=80, disponible=True, le_atraen="hm")
    p.personas.append(q)
    justicia_npc._estado(q, True)["puntos"] = justicia_npc.limite_puntos()
    assert justicia_npc.denunciado(p, q)
    return q


def _estado(p, r):
    return (p.j.dinero, p.dia, p.reloj, r["afinidad"], dict(r.get("hoy", {})),
            r.get("citas", 0), p.j.stats.get("noches", 0), p.j.estrellas)


@pytest.mark.parametrize("accion", ["Proponer una cita", "Pasar un rato juntos aquí", "Pasar la noche juntos"])
@pytest.mark.parametrize("solo_pareja", [False, True])
def test_una_pareja_presente_aplaza_sin_cobros_ni_consumir_la_cita(robot, accion, solo_pareja):
    with _adultos(robot, vida_en_persona=True, horarios="apagado") as p:
        r = _pareja(robot, p)
        if solo_pareja:
            _buscan_a_lucia(p)
        antes = _estado(p, r)
        assert noches.presencia_actual(p, pers=p.persona_social("lucia"))
        robot.app.voz.registro.clear()
        _elegir(robot, accion)
        if accion == "Proponer una cita":
            _elegir(robot, "Dar un paseo")
        assert trato_privado.aplazamiento(p.persona_social("lucia")["nombre"]) in robot.dicho()
        assert _estado(p, r) == antes and not p.acompanante


@pytest.mark.parametrize("accion", ["Proponer una cita", "Pasar la noche juntos"])
def test_la_llamada_a_distancia_solo_tiene_palabras(robot, accion):
    with _adultos(robot, vida_en_persona=False, horarios="apagado") as p:
        r = _pareja(robot, p)
        p.j.x, p.j.y = 120, 120
        assert not noches.presencia_actual(p, pers=p.persona_social("lucia"))
        antes = _estado(p, r)
        _elegir(robot, accion)
        if accion == "Proponer una cita":
            _elegir(robot, "Dar un paseo")
        dicho = robot.dicho()
        assert "Lucía" in dicho and "despistar a la policía" in dicho
        assert "Os dais un beso" not in dicho and _estado(p, r) == antes


@pytest.mark.parametrize("solo_pareja", [False, True])
def test_al_llegar_al_cine_importa_el_encuentro_y_no_el_domicilio(robot, solo_pareja):
    with _adultos(robot, vida_en_persona=True, horarios="apagado") as p:
        r = _pareja(robot, p)
        _cerrar_hasta(robot, p)
        l = next(l for l in p.mundo.lugares.values() if l.tipo == "cine")
        p.j.x, p.j.y = l.x, l.y
        assert not noches.presencia_actual(p, pers=p.persona_social("lucia"))
        if solo_pareja:
            _buscan_a_lucia(p)
        encuentros.quedar(p, "lucia", "Lucía", l, encuentros.ahora(p), "cine")
        antes = _estado(p, r)
        robot.app.voz.registro.clear()
        encuentros.actualizar(p, 2.)
        assert trato_privado.aplazamiento(p.persona_social("lucia")["nombre"]) in robot.dicho()
        assert not encuentros.quedadas(p) and _estado(p, r) == antes


@pytest.mark.parametrize("cambio", ["amistad", "separacion", "miedo", "incapaz", "sin_pareja", "otra_cita", "menor", "sin_ficha", "rechazo", "sin_interes"])
def test_revalidar_al_elegir_no_confunde_una_negativa_con_un_aplazamiento(robot, monkeypatch, cambio):
    with _adultos(robot, vida_en_persona=True, horarios="apagado") as p:
        r = _pareja(robot, p)
        _elegir(robot, "Proponer una cita")
        if cambio == "amistad":
            r["solo_amigos"] = True
        elif cambio == "separacion":
            r["sep"] = True
        elif cambio == "miedo":
            p.j.agresion_social.miedo["lucia"] = p.dia
        elif cambio == "incapaz":
            monkeypatch.setattr(p, "nivel_deterioro", lambda: 3)
        elif cambio == "sin_pareja":
            p.j.pareja = None
        elif cambio == "otra_cita":
            r["hoy"]["cita"] = p.dia
        elif cambio == "sin_ficha":
            monkeypatch.setattr(p, "persona_social", lambda ident: None)
        elif cambio in ("rechazo", "sin_interes"):
            q = _buscan_a_lucia(p)
            if cambio == "rechazo":
                q.ficha["calabazas"] = True
            else:
                q.ficha["interes"] = False
            p.j.estrellas = 1
        else:
            monkeypatch.setitem(p.persona_social("lucia"), "edad", 17)
        robot.app.voz.registro.clear()
        _elegir(robot, "Dar un paseo")
        assert "Os dais un beso" not in robot.dicho() and "despistar a la policía" not in robot.dicho()
