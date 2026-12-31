"""Invitaciones desde el inventario. Ninguna interacción sale del recinto actual."""
import pygame
import pytest

from juego import identidad_prision as IP, inventario, menus_lugar, nucleo_estado as NE, romance_penal as RP, sistemas
from pruebas.test_180_noches import _adultos, _cerrar_hasta
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_183_foro_c import _en_su_coche
from pruebas.test_encuentros_viaje import preparar
from pruebas.test_espera_prision import activar
from pruebas.test_parejas_nucleo import VERA, _comprobar_parejas, _propuesta
from pruebas.test_poblacion_prision import guardias
from pruebas.test_ring_calle import _ir
from pruebas.test_romance_penal import _inicio
from pruebas.test_servicios_calle import _interes


def _abrir(robot):
    robot.tecla(pygame.K_i)
    _elegir(robot, "Baños")
    _elegir(robot, "Proponer un encuentro privado")


def _taberna(robot):
    p, pedir = _propuesta(robot)
    pedir()
    _comprobar_parejas(p)
    robot.tecla(pygame.K_ESCAPE)
    local = _ir(robot, p, "mf_taberna", 12)
    p.persona_social(VERA)["lugar"] = local.id
    p.cfg["ir_al_bano"] = "no"
    menus_lugar.lugar(p, local)
    assert p._local is local and any(t.startswith("Vera está aquí") for t in _textos(robot))
    _elegir(robot, "Baños")
    return p, local


def test_vera_en_la_taberna_tiene_una_sola_ficha_sin_cobrar_ni_viajar(robot):
    p, local = _taberna(robot)
    r = p.j.relaciones[VERA]
    _elegir(robot, "Contactos telefónicos")
    assert _textos(robot).count("Vera") == 1
    _elegir(robot, "Vera")
    assert "Llamarle por teléfono" in _textos(robot) and "Quedar en un sitio a una hora" in _textos(robot)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    antes = p.pos(), p.mundo, p.j.dinero, p.j.bano.ganas
    _elegir(robot, "Proponer un encuentro privado")
    assert [t for t in _textos(robot) if t.startswith("Vera")] == ["Vera, Núcleo leal"]
    _elegir(robot, "Vera")
    assert local.nombre in p.app.pila[-1].titulo
    _elegir(robot, "Mejor otro día")
    assert "noche" not in r["hoy"] and p._local is local
    _elegir(robot, "Vera")
    _elegir(robot, "Una noche romántica")
    assert r["hoy"].get("noche") == p.dia and "habitacion" not in r["hoy"]
    assert (p.pos(), p.mundo, p.j.dinero, p.j.bano.ganas) == antes


def test_vera_confirma_si_esta_en_el_local_sin_moverse_ni_consumir_una_cita(robot):
    p, l = _taberna(robot)
    activar(p, 70)
    _elegir(robot, "Contactos telefónicos")
    _elegir(robot, "Vera")
    r = p.j.relaciones[VERA]
    for lugar, texto in ((l.id, "Sí, estoy en"), ("club_paraiso", "Ahora no estoy en")):
        r["contacto"]["lugar"] = lugar
        robot.app.voz.registro.clear()
        _elegir(robot, "Preguntar si está aquí")
        assert texto in robot.dicho() and l.nombre in robot.dicho()
        assert p._local is l and r["contacto"]["lugar"] == lugar
        assert p.j.bano.ganas == 70 and "noche" not in r["hoy"]


@pytest.mark.parametrize("compartido", [False, True])
def test_vera_en_el_nucleo_con_estrellas_se_atienen_las_dos_necesidades(robot, compartido):
    from juego import ciclo_vida
    p, _ = _taberna(robot)
    activar(p, 90)
    p.cfg["noche_por_pasos"], p.cfg["escenas_directas"] = True, False
    p.j.estrellas = 4
    otra = ciclo_vida.social(p, VERA)["cuerpo"]
    otra["ganas_bano"] = 65 if compartido else 0
    p.persona_social(VERA).update(encanta=["juegos_agua"], no_quiere=[])
    antes = p.j.stats.get("banos", 0)
    _elegir(robot, "Proponer juegos de agua al empezar")
    _elegir(robot, "Proponer un encuentro privado")
    assert p.j.bano.ganas == 0 and p.j.stats["banos"] == antes + 1
    _elegir(robot, "Vera")
    _elegir(robot, "Mejor otro día")
    assert otra["ganas_bano"] == (65 if compartido else 0)
    _elegir(robot, "Vera")
    _elegir(robot, "Una noche romántica")
    titulo = p.app.pila[-1].titulo
    assert "aceptáis empezar con juegos de agua" in titulo
    assert ("Os ayudáis mutuamente" if compartido else "puedo ayudarte") in titulo
    assert p.j.estrellas == 4 and otra["ganas_bano"] == 0
    assert p.j.stats["banos"] == antes + 1
    robot.tecla(pygame.K_RETURN)
    assert "juegos de agua" not in p.app.pila[-1].titulo


@pytest.mark.parametrize("acepta", [False, True])
def test_confirmacion_adicional_antes_de_compartir_el_bano(robot, acepta):
    from juego import ciclo_vida
    p, _ = _taberna(robot)
    activar(p, 84)
    p.cfg["escenas_directas"] = True
    p.j.intimos["preservativos"] = 2
    otra = ciclo_vida.social(p, VERA)["cuerpo"]
    otra["ganas_bano"] = 60
    _elegir(robot, "Proponer un encuentro privado")
    _elegir(robot, "Vera")
    _elegir(robot, "Una noche romántica")
    assert p.j.bano.ganas == 0 and otra["ganas_bano"] == 60
    _elegir(robot, "Decir que sí" if acepta else "No, despedirte")
    assert otra["ganas_bano"] == (0 if acepta else 60)
    if acepta:
        assert "vais al baño" in p.app.pila[-1].titulo


def test_estrellas_no_aplazan_cita_del_nucleo_ni_desaparecen(robot):
    from juego import trato_privado
    p, q = _interes(robot)
    q.ficha["confianza"] = 100
    assert p.sis.nucleo.agregar(q)
    p.j.estrellas = 3
    q.ganas_bano = 65
    _abrir(robot)
    _elegir(robot, q.ficha["nombre"])
    assert not trato_privado.pendiente_de_retomar(p, q)
    assert p.j.estrellas == 3 and p.j.bano.ganas == q.ganas_bano == 0


@pytest.mark.parametrize("cambio", ["local", "ausente", "amistad", "miedo", "identidad"])
def test_la_propuesta_del_local_revalida_presencia_e_identidad(robot, cambio):
    p, local = _taberna(robot)
    _elegir(robot, "Proponer un encuentro privado")
    menu = p.app.pila[-1]
    assert any(t.startswith("Vera") for t in _textos(robot))
    r = p.j.relaciones[VERA]
    if cambio == "local":
        p._local = None
    elif cambio == "ausente":
        r["contacto"]["lugar"] = "club_paraiso"
    elif cambio == "amistad":
        r["solo_amigos"] = True
    elif cambio == "miedo":
        p.j.agresion_social.miedo[VERA] = p.dia
    else:
        r["contacto"] = dict(r["contacto"])
    _elegir(robot, "Vera")
    assert p.app.pila[-1] is menu and "noche" not in r["hoy"]
    if cambio != "identidad":
        menu.refrescar(False)
        assert not any(t.startswith("Vera") for t in _textos(robot))


@pytest.mark.parametrize("lugar", ["tienda_paco", "bolera_pb", "iglesia", "casa_abuela"])
def test_contacto_de_visita_y_telefono_en_recintos_distintos(robot, lugar):
    p, q = _interes(robot, False)
    q.ficha["nombre"] = "Solo en la calle"
    p.cfg["vida_iglesias"] = True
    p.cfg["citas_culto"] = False
    l = _ir(robot, p, lugar, 12)
    pers = p.persona_social("lucia")
    p.relacion("lucia")["afinidad"] = 100
    assert sistemas.empezar_paseo(p, pers)
    if lugar == "casa_abuela":
        p.app.abrir(sistemas.Interior(p, l, {}))
        robot.tecla(pygame.K_i)
    else:
        menus_lugar.lugar(p, l)
    assert _textos(robot).count("Baños") == 1
    _elegir(robot, "Baños")
    assert "Contactos telefónicos" in _textos(robot)
    if lugar == "iglesia":
        assert "Proponer un encuentro privado" not in _textos(robot)
        p.cfg["citas_culto"] = True
        p.app.pila[-1].refrescar(False)
    _elegir(robot, "Proponer un encuentro privado")
    assert _textos(robot).count(pers["nombre"]) == 1 and "Solo en la calle" not in _textos(robot)
    _elegir(robot, pers["nombre"])
    assert l.nombre in p.app.pila[-1].titulo
    p.acompanante = None
    _elegir(robot, "Una noche romántica")
    assert "noche" not in p.j.relaciones["lucia"]["hoy"]


@pytest.mark.parametrize("conductor", [False, True])
def test_el_bano_a_bordo_solo_propone_a_quien_viaja_contigo(robot, conductor):
    with _adultos(robot, mi_genero="h", atraccion="mujeres") as p:
        _cerrar_hasta(robot, p)
        if conductor:
            pers, _, _, _, v = _en_su_coche(robot, p)
            nombre = pers["nombre"]
        else:
            v, q = preparar(robot, p)
            nombre = q.ficha["nombre"]
        v.vel = 0
        _abrir(robot)
        assert sum(nombre in t for t in _textos(robot)) == 1
        _elegir(robot, "Proponer un encuentro a bordo con " + nombre)
        _elegir(robot, "Dejarlo para otro día")
        assert p.j.veh is v and not p.j.stats.get("aventuras")


@pytest.mark.parametrize("guardia", [True, False])
def test_bano_penal_con_miembro_del_nucleo(robot, guardia):
    p, s, interno = _inicio(robot)
    activar(p, 0)
    q = guardias(s)[1] if guardia else interno
    s.objetivo = q
    s.posiciones[q] = s.xy
    if RP._descansa(p, q):
        p.dia += 1
    p.jus_sumar_confianza(q.prision_id, 100)
    with s.contexto():
        assert p.sis.nucleo.agregar(q)
    assert NE.miembro(p, q)
    r = p.relacion(IP.clave(q.prision_id))
    r["afinidad"] = 100
    antes = p.jus_preso()
    _abrir(robot)
    assert q.nombre in _textos(robot)[0]
    assert sum(q.nombre in t for t in _textos(robot)) == 1
    _elegir(robot, q.nombre)
    assert r["hoy"]["penal_privado"] == p.dia and p.jus_preso() is antes
    assert p.j.bano.ganas == 0
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1].titulo == "Baños"


def test_bano_penal_revalida_turno_y_presencia(robot):
    p, s, _ = _inicio(robot)
    activar(p)
    q = guardias(s)[0]
    s.posiciones[q] = s.xy
    r = p.relacion(IP.clave(q.prision_id))
    r["afinidad"] = 100
    _abrir(robot)
    _elegir(robot, q.nombre)
    assert "penal_privado" not in r["hoy"]
    p.reloj = 20 * 60
    q.muerto = True
    _elegir(robot, q.nombre)
    assert "penal_privado" not in r["hoy"]


def test_conocido_del_nucleo_en_calle_sin_objetivo_ni_apuro(robot):
    p, q = _interes(robot, False)
    q.ficha["confianza"] = 100
    assert p.sis.nucleo.agregar(q)
    inventario.abrir(p)
    _elegir(robot, "Baños")
    assert not any("acoso" in t for t in _textos(robot))
    _elegir(robot, "Proponer un encuentro privado")
    assert any(q.ficha["nombre"] in t for t in _textos(robot))


@pytest.mark.parametrize("modo", ["sin_bano", "ir_al_bano", "vida_realista"])
def test_menu_de_banos_siempre_con_contactos_y_encuentros(robot, modo):
    from pruebas.test_182_trucos import _poner
    p, s, _ = _inicio(robot)
    activar(p, 0)
    if modo == "sin_bano":
        p.cfg["permitir_trucos"] = True
        _poner(p, "sin_bano")
    else:
        p.cfg[modo] = False if modo == "vida_realista" else "no"
    ahora = p.dia, p.reloj, p.j.dinero
    robot.tecla(pygame.K_i)
    _elegir(robot, "Baños")
    _elegir(robot, "Usar el baño de la prisión")
    assert (p.dia, p.reloj, p.j.dinero) == ahora and not p.j.stats.get("banos")
    _elegir(robot, "Contactos telefónicos")
    assert p.app.pila[-1].titulo == "Contactos telefónicos"
    robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Proponer un encuentro privado")
    assert any(q.nombre in t for q in guardias(s) for t in _textos(robot))


def test_menu_de_banos_disponible_en_el_local_y_el_bano_de_casa_sin_necesidad(robot):
    from juego import menus_vida_prot, sistemas
    from juego.menus import Menu
    p, _ = _interes(robot, False)
    p.cfg["ir_al_bano"] = "no"
    bar = next(l for l in p.mundo.lugares.values() if l.tipo == "bar")
    p._local = bar
    p.app.abrir(Menu(p.app, bar.nombre, lambda: p.sis.bano.opciones_lugar(bar)))
    _elegir(robot, "Baños")
    assert "Contactos telefónicos" in _textos(robot)
    _elegir(robot, "Proponer un encuentro privado")
    assert "No hay nadie disponible para un encuentro aquí." in _textos(robot)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    p._local = None
    casa = sistemas.Interior(p, p.lugares["casa_abuela"], {})
    p.app.abrir(casa)
    menus_vida_prot.bano(p, casa)
    _elegir(robot, "Baños")
    assert "Ir al baño" in _textos(robot) and "Contactos telefónicos" in _textos(robot)
