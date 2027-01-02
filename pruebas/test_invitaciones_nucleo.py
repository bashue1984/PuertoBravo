"""La invitación entre vecinos es una decisión propia, sin cortejo ni coste para el jugador."""
import copy
import json

from juego import ciclo_vida as C, invitaciones_nucleo as I, justicia_npc as J, nucleo_estado as NE
from pruebas.test_nucleo_leal import miembro, partida, persona


def _encuentro(robot, confianza=0):
    p = partida(robot)
    p.personas.clear()
    p.j.x, p.j.y = 100., 90.
    a = miembro(p, nombre="Irina")
    b = persona(p, nombre="Ciro", confianza=confianza)
    a.x, b.x = 107., 108.
    b.ficha.update(nombre=b.nombre, edad=29, disponible=False, le_atraen="")
    return p, a, b


def test_charlar_no_es_cortejar_ni_subir_confianza_del_jugador(robot):
    p, a, b = _encuentro(robot, 7)
    antes = copy.deepcopy((p.j.dinero, p.j.relaciones, b.ficha, a.dinero, b.dinero))
    assert not I.paso(p, 0)
    assert not I.paso(p, 4)
    assert I.confianza(p, a, b) == 0
    for n in range(1, 5):
        assert not I.paso(p, 1 if n == 1 else 5)
        assert I.confianza(p, a, b) == n * 20
        assert not p.sis.nucleo.acepta(b) and not NE.miembro(p, b)
    assert I.paso(p, 5) == "Irina invita a Ciro, que acepta unirse al núcleo leal."
    assert NE.miembro(p, b) and NE.ficha(p, b)["vida"] is b.ciclo_vida
    assert antes == (p.j.dinero, p.j.relaciones, b.ficha, a.dinero, b.dinero)
    assert not I.paso(p, 5000) and len(NE.miembros(p)) == 2


def test_una_sola_alta_por_ronda_con_confianza_previa_y_sin_permiso(robot):
    p, a, b = _encuentro(robot, 100)
    c = persona(p, nombre="Ciro")
    c.x = 109.
    p.sis.nucleo._tiempo(600)
    assert NE.miembro(p, b) and not NE.miembro(p, c)
    assert len(NE.miembros(p)) == 2
    p.sis.nucleo._tiempo(0)
    assert not NE.miembro(p, c)
    p.sis.nucleo._tiempo(5)
    assert NE.miembro(p, c) and NE.ficha(p, b) is not NE.ficha(p, c)


def test_la_confianza_separa_anfitriones_y_resiste_ausencias(robot):
    p, a, b = _encuentro(robot)
    assert not I.paso(p, 10000)
    assert I.confianza(p, a, b) == 20
    c = miembro(p, nombre="Irina")
    c.x, a.x = a.x, p.j.x
    assert not I.paso(p, 5)
    assert I.confianza(p, c, b) == I.confianza(p, a, b) == 20
    b.x += 20.
    assert not I.paso(p, 5)
    assert I.confianza(p, c, b) == 20


def test_sin_contacto_fisico_o_con_actor_no_disponible(robot, monkeypatch):
    p, a, b = _encuentro(robot, 100)
    with monkeypatch.context() as m:
        m.setattr(J, "linea_visible", lambda *args: False)
        assert not I.paso(p, 5)
    for actor in (a, b):
        for campo, valor in (("hostil", True), ("estado", "huye"), ("estado", "ataca"), ("mapa", "otra_ciudad"),
                             ("inconsciente", True), ("muerto", True), ("de_mision", True), ("veh", True),
                             ("ko", 1), ("activo", False), ("rehen", True), ("_visita_local", "dentro")):
            with monkeypatch.context() as m:
                m.setattr(actor, campo, valor, raising=False)
                assert not I.paso(p, 5), campo
    assert not NE.miembro(p, b)
    assert I.paso(p, 5)


def test_no_suplanta_cuerpos_ni_elude_el_acuerdo_alienigena(robot):
    p, a, b = _encuentro(robot, 100)
    c = C.cuerpo(p, b)
    c["bando_alienigena"] = "captura"
    assert not I.paso(p, 5)
    c.pop("bando_alienigena")
    copia = copy.copy(b)
    p.personas.append(copia)
    assert not I.paso(p, 5)
    p.personas.remove(copia)
    p.en_servidor = True
    assert not I.paso(p, 5)
    p.en_servidor = False
    assert not NE.miembro(p, b) and I.paso(p, 5)


def test_la_amistad_real_se_conserva_al_guardar_y_cargar(robot):
    p, a, b = _encuentro(robot)
    assert not I.paso(p, 5)
    id_a, id_b = NE.identidad(p, a), NE.identidad(p, b)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    p = robot.p
    a, = (q for q in p.personas if NE.identidad(p, q) == id_a)
    b, = (q for q in p.personas if NE.identidad(p, q) == id_b)
    assert I.confianza(p, a, b) == 20 and not NE.miembro(p, b)
    for _ in range(3):
        assert not I.paso(p, 5)
    assert I.paso(p, 5) and NE.miembro(p, b)
