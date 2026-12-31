"""La búsqueda solo deja de impedir los planes con la persona concreta del núcleo."""
import random

import pytest

from juego import charla, citas_propietario, encuentros, familia_cuidados, familia_vida, llevar_conocido, menus_iglesia
from juego import nucleo_estado as NE, sistemas, visitas_amistad
from pruebas.test_180_noches import _adultos, _cerrar_hasta
from pruebas.test_1810_casa_hijos import _hija, _partida as _familia
from pruebas.test_183_foro856_social import _partida, _persona
from pruebas.test_amistad_infancia import adulto_en_prision, salir, al_bar
from pruebas.test_bodas_nucleo import _alta
from pruebas.test_citas_persecucion import _pareja, _buscan_a_lucia
from pruebas.test_citas_propietario import preparar
from pruebas.test_nucleo_leal import partida, miembro, persona
from pruebas.test_parejas_nucleo import _con_vera


def test_invitacion_telefonica_con_estrellas_solo_para_el_nucleo(robot, monkeypatch):
    from pruebas.test_172 import _invitado
    p, pers, r = _invitado(robot, monkeypatch)
    assert encuentros.invitacion_diaria(p, random.Random(3)) == pers["id"]
    p.reloj = 12 * 60
    p.j.estrellas = 4
    encuentros.avisar_llamada(p)
    assert "suena_hasta" not in r["invitacion"]
    r["afinidad"] = 100
    assert p.sis.nucleo.agregar_social(pers["id"])
    encuentros.avisar_llamada(p)
    assert "suena_hasta" in r["invitacion"] and p.estado_musica() == "tension"
    assert p.j.estrellas == 4


@pytest.mark.parametrize("solo_pareja", [False, True])
def test_al_llegar_al_cine_la_pareja_del_nucleo_no_aplaza(robot, monkeypatch, solo_pareja):
    with _adultos(robot, vida_en_persona=True, horarios="apagado") as p:
        r = _pareja(robot, p)
        r["afinidad"] = 100
        assert p.sis.nucleo.agregar_social("lucia")
        _cerrar_hasta(robot, p)
        l = next(l for l in p.mundo.lugares.values() if l.tipo == "cine")
        p.j.x, p.j.y = l.x, l.y
        if solo_pareja:
            _buscan_a_lucia(p)
        citas = []
        monkeypatch.setattr(encuentros, "iniciar_cita", lambda p, pers, act, lugar: citas.append((pers["id"], act["id"], lugar)))
        encuentros.quedar(p, "lucia", "Lucía", l, encuentros.ahora(p), "cine")
        encuentros.actualizar(p, 2.)
        assert citas == [("lucia", "cine", l)]
        assert p.j.estrellas == (0 if solo_pareja else 1)


def test_cita_con_titular_social_solo_si_sigue_presente(robot):
    p, q, l, m = preparar(robot, social=True)
    p.j.estrellas = 3
    assert not citas_propietario.opciones(p, l, m)
    p.relacion("lucia")["afinidad"] = 100
    assert p.sis.nucleo.agregar_social("lucia")
    assert citas_propietario.opciones(p, l, m)
    p.acompanante = None
    assert not citas_propietario.opciones(p, l, m)


def test_la_cita_con_el_titular_depende_del_actor_presente(robot):
    p, q, l, m = preparar(robot)
    p.j.estrellas = 3
    assert not citas_propietario.opciones(p, l, m)
    q.ficha["confianza"] = 100
    assert p.sis.nucleo.agregar(q)
    assert citas_propietario.opciones(p, l, m)
    from juego import delitos_peatones
    assert delitos_peatones.protegido(p, q)
    q.edad = 17
    assert not citas_propietario.opciones(p, l, m)
    q.edad = 33
    q._familia_id = "madre"
    assert not citas_propietario.opciones(p, l, m)
    q._familia_id = None
    assert citas_propietario.opciones(p, l, m)
    q.ficha["ofendido"] = True
    assert not citas_propietario.opciones(p, l, m)


def test_charla_y_cuidados_con_agente_antes_de_enlazar_su_cuerpo(robot):
    p = partida(robot, pareja_familiar=True)
    _alta(p, "Eva", "m", "hm")
    q = persona(p, tipo="policia", nombre="Eva")
    p.j.estrellas = 3
    assert not charla.conversable(p, q) and not familia_cuidados.disponible(p, q)
    q._vida_social_id = "Eva"
    assert charla.conversable(p, q) and familia_cuidados.disponible(p, q)
    q.hostil = True
    assert not charla.conversable(p, q) and not familia_cuidados.disponible(p, q)


@pytest.mark.parametrize("civil", [True, False])
def test_boda_comprueba_el_vinculo_y_la_separacion(robot, civil):
    p = partida(robot, pareja_familiar=True, boda_iglesia_casados=True)
    r = _alta(p, "Eva", "m", "hm", unirse=False)
    _alta(p, "Otra", "m", "hm")
    p.j.pareja, p.j.estrellas = "Eva", 4
    pers = p.persona_social("Eva")
    r.update(estado="pareja", compromiso="prometidos" if civil else "casados", compromiso_dia=p.dia - 100)
    motivo = p.hon_boda_motivo if civil else lambda x: menus_iglesia._motivo(p, x)
    assert "policía" in motivo(pers)
    assert p.sis.nucleo.agregar_social("Eva")
    assert not motivo(pers)
    if civil:
        r["compromiso_dia"] = p.dia
    else:
        r["sep"] = True
    assert motivo(pers)


def test_planes_de_amistad_exigen_el_contacto_vigente(robot):
    p = _con_vera(robot)
    k = p.j.conocidos[0]
    p.j.estrellas = 3
    hacer = p.sis.amistades.hacer_plan
    plan = dict(nombre="Un paseo", horas=0)
    assert not hacer(dict(k), plan)
    assert hacer(k, plan)
    assert not hacer(k, plan)


def test_paseo_y_continuacion_de_la_cita_no_fracasan_por_las_estrellas(robot):
    p = partida(robot, pareja_familiar=True, fin_cita="elegir")
    _alta(p, "Eva", "m", "hm")
    p.j.estrellas = 3
    p.sis.fin_cita.al_acabar(p.persona_social("Eva"), None, True)
    p.app.pila[-1].opciones[0].accion()
    assert p.acompanante and p.acompanante["pid"] == "Eva"
    sistemas.paso_acompanante(p, .1)
    assert "susto" not in p.acompanante["sitios"] and p.j.estrellas == 3


@pytest.mark.parametrize("prestamo", [True, False])
def test_pedir_un_favor_a_la_pareja_del_nucleo(robot, monkeypatch, prestamo):
    p = _partida(robot)
    pers, r = _persona(p, pareja=True, afinidad=100)
    assert p.sis.nucleo.agregar_social(pers["id"])
    p.j.estrellas = 4
    monkeypatch.setattr(random, "random", lambda: 0.)
    if prestamo:
        assert p.cp_pedir(pers)[0]
        v = p.cp_vehiculo()
        p.j.x, p.j.y = v.x, v.y
        assert p.cp_devolver(pers)[0] and r["afinidad"] == 100
    else:
        assert llevar_conocido.pedir(p, pers, None)[0]
    assert p.j.estrellas == 4


def test_bromas_con_la_persona_elegida_y_revalidacion_de_su_invitacion(robot):
    with _adultos(robot, cosquillas=True) as p:
        p.personas.clear()
        q = miembro(p)
        otra = persona(p, nombre=q.nombre)
        p.j.estrellas = 2
        s = p.sis.cosquillas
        assert not s.para_broma(otra, palmada=True)
        assert s.para_broma(q, palmada=True)
        q.ficha["ofendido"] = True
        assert not s.para_broma(q, palmada=True)
        q.ficha["ofendido"] = False
        s.espera = 0
        s.tiempo(dt=.1)
        assert s.propuesta and s.propuesta[3] is q
        NE.miembros(p).clear()
        s.usar()
        assert not s.propuesta and "ya no está disponible" in robot.dicho()


def test_salir_y_visitar_a_la_hija_adulta_exige_su_propia_identidad(robot):
    p, a, b = _familia(robot)
    h, otra = _hija(p), _hija(p)
    h["carino"] = 100
    assert p.sis.nucleo.agregar_anfitrion("hogar:hijo:" + str(h["id"]), h["nombre"], h)
    p.j.propiedades[:] = [a.id, b.id]
    casa = p.sis.casa_hijos
    casa.regalar(h, a)
    p.j.estrellas = 3
    assert familia_vida.motivo_salida(p, otra)
    assert not familia_vida.motivo_salida(p, h)
    casa.visitar(a, casa.ficha(a), h)
    assert isinstance(p.app.pila[-1], menus_iglesia.Ceremonia)


def test_visita_de_amistad_ya_adulta_solo_con_el_vinculo_vigente(robot):
    p = adulto_en_prision(robot, 40)
    salir(robot, p)
    al_bar(p)
    pid = p.j.infancia.datos["amistad_persona"]["id"]
    p.reloj, p.j.estrellas = 720, 3
    assert not visitas_amistad.opciones(p)
    p.relacion(pid)["afinidad"] = 100
    assert p.sis.nucleo.agregar_social(pid)
    assert visitas_amistad.opciones(p)
