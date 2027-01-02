"""El personal y los habituales de cada local comparten la mesa una sola vez."""
import json

from juego import nucleo_estado as NE, trato_universal as TU
from pruebas.test_180_noches import _adultos
from pruebas.test_nucleo_leal import partida, persona
from pruebas.test_personal_fachadas import _entrar, _habituales


def _personal(p, l):
    return TU._persona(p, l, "personal", TU._oficio(l), None)


def test_personal_guardado_en_otra_ciudad_con_ficha_anidada(robot):
    p = partida(robot)
    p.j.comunidad.nucleo["cupo_mapa"] = 0
    local, otro = p.lugares["mf_taberna"], p.lugares["tienda_paco"]
    q = _personal(p, local)
    ofendido = _personal(p, otro)
    ofendido.ficha["ofendido"] = True
    registros = p.j.ciclo_vida["personal_lugares"]
    for r in registros.values():
        r.pop("lugar", None)
        r.pop("mapa", None)
    p.truco_hacer("mesa_nucleo")
    m = NE.ficha(p, q)
    assert m and m["nombre"] == q.nombre and m["genero"] == q.genero
    assert m["mapa_alta"] == local.mapa and m["plaza_mesa"]
    assert q.ficha["confianza"] == 100 and not NE.miembro(p, ofendido)
    assert NE.ficha(p, _personal(p, local)) is m
    assert not NE.miembro(p, _personal(p, otro))


def test_personas_del_catalogo_con_local_y_sin_agenda(robot):
    with _adultos(robot, permitir_trucos=True) as p:
        assert "lucia" not in p.j.relaciones
        p.j.agresion_social.muertos["andres"] = True
        p.truco_hacer("mesa_nucleo")
        m = NE.contacto(p, "lucia")
        assert m and m["nombre"] == p.persona_social("lucia")["nombre"]
        assert p.relacion("lucia")["confianza"] == 100
        assert not NE.contacto(p, "andres")


def test_primera_visita_despues_de_guardar_sin_contagiar_al_cliente(robot):
    p = partida(robot)
    p.j.comunidad.nucleo["cupo_mapa"] = 0
    p.truco_hacer("mesa_nucleo")
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    l = p.lugares["tienda_paco"]
    q = _personal(p, l)
    assert NE.miembro(p, q) and q.ficha["confianza"] == 100
    misma = _personal(p, l)
    assert NE.ficha(p, misma) is NE.ficha(p, q)
    s = _entrar(p, l.id)
    cajero = s._dependiente_fisico
    assert cajero and NE.miembro(p, cajero)
    p.app.cerrar(s)
    s = _entrar(p, "recta")
    pilotos = _habituales(s)
    assert len(pilotos) == 2 and all(NE.miembro(p, piloto) for piloto in pilotos)
    p.app.cerrar(s)
    visita = persona(p, confianza=0)
    visita.necesidades_lugar, visita.necesidades_mapa = l.id, l.mapa
    assert NE.miembro(p, _personal(p, l))
    assert not NE.miembro(p, visita)
    registro = p.j.ciclo_vida["personal_lugares"]
    del registro[repr((l.mapa, l.id, "personal"))]
    assert not NE.miembro(p, _personal(p, l))


def test_no_recluta_sin_activar_el_truco_ni_al_desactivarlo(robot):
    p = partida(robot)
    q = _personal(p, p.lugares["tienda_paco"])
    assert not NE.miembro(p, q)
    p.truco_hacer("mesa_nucleo")
    p.cfg["permitir_trucos"] = False
    assert not NE.miembro(p, _personal(p, p.lugares["gimnasio_pb"]))
