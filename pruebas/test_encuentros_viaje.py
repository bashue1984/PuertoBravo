"""Citas breves en el mismo vehículo, sin saltar el trayecto ni forzar una respuesta."""
import pygame
import pytest

from juego import charla, encuentros_viaje as EV, i18n, misvehiculos, pantallas, pasaje
from juego.menus import Menu
from pruebas.test_180_noches import _adultos, _elegir
from pruebas.test_180_vehiculos import _coche
from pruebas.test_hablar_vehiculos import _subir


def preparar(robot, p, modelo="sedan"):
    p.cfg["interiores_transporte"] = True
    p.vehiculos.clear()
    p.personas.clear()
    v = _coche(robot, p, modelo)
    q = _subir(v, "Sara")
    charla.ficha(q).update(edad=31, genero="m", nombre="Sara", caracter="amable", confianza=90,
                           disponible=True, interes=True, le_atraen="hm")
    p.j.intimos["preservativos"] = 1
    return v, q


def invitar(p, q, v, conduciendo=True):
    opciones = EV.opciones(p, [q, q], v, conduciendo=conduciendo)
    assert len(opciones) == 1 and opciones[0].ayuda and "Sara" in opciones[0].texto
    opciones[0].accion()
    return p.app.pila[-1]


def test_j_en_mi_coche_detiene_sin_perder_la_ruta_ni_dormir(robot):
    with _adultos(robot, atraccion="todos") as p:
        v, q = preparar(robot, p)
        robot.tecla(pygame.K_j)
        charla_abierta = p.app.pila[-1]
        assert isinstance(charla_abierta, Menu)
        v.vel = 11.
        antes = p.reloj, p.dia, p.j.dinero, p.pos(), p.gps
        _elegir(robot, "Proponer un encuentro a bordo")
        assert v.vel == 11. and p.j.intimos["preservativos"] == 1
        _elegir(robot, "Parar primero")
        assert not v.vel and p.j.intimos["preservativos"] == 0
        assert p.app.pila[-1] is charla_abierta and p.j.veh is v and v.pasajeros == [q]
        assert (p.reloj, p.dia, p.j.dinero, p.pos(), p.gps) == antes
        assert not EV.opciones(p, [q], v, conduciendo=True)


@pytest.mark.parametrize("cambio", ["menor", "ciclo", "familia", "indispuesto", "enemigo", "rechazo", "inconsciente",
                                    "alejado", "apagado", "buscado", "online", "sin_confianza", "sin_interes", "preso"])
def test_revalidar_al_confirmar_sin_efectos(robot, cambio):
    with _adultos(robot, atraccion="todos") as p:
        v, q = preparar(robot, p)
        v.vel = 8
        m = invitar(p, q, v)
        aceptar = m.opciones[0].accion
        if cambio == "menor":
            q.ficha["edad"] = 17
        elif cambio == "ciclo":
            q.ciclo_vida = {"edad_dias": 14 * 365}
        elif cambio == "familia":
            q._familia_id = "tia"
        elif cambio == "indispuesto":
            q.salud = 0
        elif cambio == "enemigo":
            q.hostil = True
        elif cambio == "rechazo":
            q.ficha["calabazas"] = True
        elif cambio == "inconsciente":
            q.dormido = True
        elif cambio == "alejado":
            v.pasajeros.remove(q)
        elif cambio == "apagado":
            p.cfg["adultos"] = False
        elif cambio == "buscado":
            p.j.estrellas = 2
        elif cambio == "online":
            p.en_servidor = True
        elif cambio == "sin_confianza":
            q.ficha["confianza"] = 2
        elif cambio == "sin_interes":
            q.ficha["interes"] = False
        else:
            q.rehen = True
        try:
            aceptar()
            assert v.vel == 8 and p.j.intimos["preservativos"] == 1
        finally:
            p.en_servidor = False


@pytest.mark.parametrize("susto", [True, False])
def test_con_persona_temeraria_solo_hay_riesgo_si_lo_eliges(robot, monkeypatch, susto):
    with _adultos(robot, atraccion="todos") as p:
        v, q = preparar(robot, p)
        v.vel = 9
        q.ficha["caracter"] = "chulo"
        m = invitar(p, q, v)
        assert m.opciones[0].texto.startswith("Parar primero")
        monkeypatch.setattr(EV.random, "random", lambda: 0. if susto else .99)
        m.opciones[1].accion()
        assert v.vel == (0 if susto else 9)
        assert p.j.intimos["preservativos"] == int(susto)


def test_cancelar_o_subir_solo_no_sustituye_consentimiento(robot):
    with _adultos(robot, atraccion="todos") as p:
        v, q = preparar(robot, p)
        assert not EV.opciones(p, [q], None)
        v.vel = 8
        m = invitar(p, q, v)
        assert len(m.opciones) == 2
        m.opciones[-1].accion()
        m.opciones[0].accion()
        assert p.app.pila[-1] is p and v.vel == 8 and p.j.intimos["preservativos"] == 1


@pytest.mark.parametrize("medio", ["billete", "pasajero", "conductor", "aterrizar", "pasajero_avion"])
def test_actores_de_cabina_y_mando_conservan_el_viaje(robot, medio):
    with _adultos(robot, atraccion="todos") as p:
        v, q = preparar(robot, p)
        p.j.veh = None
        v.vel = 17
        if medio == "billete":
            viaje = pantallas.Viaje(p.app, 20, lambda: None, destino="Costa", medio="avion")
            p.app.abrir(viaje)
            s = pasaje.abrir(p, "avion", "Vuelo", viaje=viaje)
            v, perfil = None, q.ficha
            q = next(a for a in s.gente if a is not s.conductor)
            q.ficha = perfil
        else:
            if medio in ("aterrizar", "pasajero_avion"):
                v.alt = 500
            s = pasaje.abrir(p, "asiento", v.nombre, vehiculo=v, mando=medio.startswith("pasajero"))
        s.posiciones[q] = (15, 10)
        assert not EV.opciones(p, [q], v)
        s.posiciones[q] = s.xy
        if medio == "aterrizar":
            assert not EV.opciones(p, [q], v)
        else:
            m = invitar(p, q, v, False)
            m.opciones[0].accion()
            assert p.j.intimos["preservativos"] == 0 and p.app.pila[-1] is s
            if v:
                assert v.vel == (0 if medio == "conductor" else 17)
        p.app.cerrar(s)
        assert not p._combate_interior


@pytest.mark.parametrize("via", ["mis_vehiculos", "cabina_l", "cabina_j"])
def test_menus_de_viaje_reales_revalidan_consentimiento(robot, via):
    with _adultos(robot, atraccion="todos") as p:
        v, q = preparar(robot, p)
        if via == "mis_vehiculos":
            misvehiculos.menu_mis_vehiculos(p)
        else:
            p.j.veh = None
            s = pasaje.abrir(p, "asiento", v.nombre, vehiculo=v)
            s.posiciones[q] = s.xy
            robot.tecla(pygame.K_j if via == "cabina_j" else pygame.K_l)
        _elegir(robot, "Proponer un encuentro a bordo")
        q.ficha["interes"] = False
        _elegir(robot, "Aceptar la invitación")
        assert p.j.intimos["preservativos"] == 1
        p.app.cerrar()
        if via != "mis_vehiculos":
            p.app.cerrar(s)


def test_contacto_solo_amigos_miedo_y_citas_previas_se_respetan(robot):
    with _adultos(robot, atraccion="todos") as p:
        v, q = preparar(robot, p)
        q._vida_social_id = "lucia"
        r = p.relacion("lucia")
        r.update(afinidad=80, solo_amigos=True)
        assert not EV.opciones(p, [q], v, conduciendo=True)
        r["solo_amigos"] = False
        p.j.agresion_social.miedo["lucia"] = p.dia
        assert not EV.opciones(p, [q], v, conduciendo=True)
        p.j.agresion_social.miedo.clear()
        m = invitar(p, q, v)
        r["hoy"]["noche"] = p.dia
        m.opciones[0].accion()
        assert p.j.intimos["preservativos"] == 1 and r["afinidad"] == 80


def test_encuentro_y_ayuda_en_todos_los_idiomas(monkeypatch):
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    anterior = i18n.actual()
    try:
        for idioma in ("en", "de", "pt", "ru", "pl", "vi", "zh"):
            assert i18n.cargar(idioma) == idioma
            for texto in ("Proponer un encuentro a bordo con {nombre}", "Parar primero y aceptar",
                          "Una distracción puede obligaros a frenar y cancelar el encuentro."):
                assert i18n.tr(texto) != texto
                assert i18n.tr(texto).format(nombre="Sara").count("Sara") == texto.count("{nombre}")
    finally:
        i18n.cargar(anterior)


@pytest.mark.parametrize("tipo", ["avion", "crucero", "autobus", "tren"])
def test_j_tambien_sirve_para_conocer_a_la_tripulacion(robot, tipo):
    with _adultos(robot, atraccion="todos") as p:
        viaje = pantallas.Viaje(p.app, 20, lambda: None, destino="Costa", medio="avion")
        p.app.abrir(viaje)
        s = pasaje.abrir(p, tipo, "A bordo", viaje=viaje)
        q = s.conductor
        s.xy = s.posiciones[q]
        robot.tecla(pygame.K_j)
        assert isinstance(p.app.pila[-1], Menu) and q.ficha["presentado"]
        assert not any("encuentro a bordo" in o.texto for o in p.app.pila[-1].opciones)
        p.app.cerrar()
        assert p.app.pila[-1] is s and not s.terminada
        p.app.cerrar(s)
