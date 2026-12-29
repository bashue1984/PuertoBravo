"""El diario solo abre la travesía para un antepasado nuevo y en persona."""
import pygame

from juego import ciclo_vida as C, menus_lugares, vidas_epocas as V
from pruebas.test_comunidades import elegir, fila
from pruebas.test_historica import partida, fuente


def abrir(robot, p):
    p.completadas = ["m01", "nc00"]
    l = p.lugares["pb_baul_new_calder"]
    p.j.x, p.j.y = l.x, l.y
    menus_lugares.salida(p, l)
    p.app.pila[-1].opciones[0].accion()
    robot.frames(2)


def test_primer_diario_sin_techo_hasta_el_mando_y_regreso(robot):
    p = partida(robot)
    origen, dinero = C.cuerpo(p)["id"], p.j.dinero
    diario = fuente(p)
    abrir(robot, p)
    d = V.actual(p)["titanic"]
    assert "1912" in p.app.pila[-1].titulo and V.actual(p)["diario"] == diario
    assert C.cuerpo(p)["id"] != origen and not p.j.dinero and not p.j.banco and not d["litera"]
    elegir(robot, "Trabajar en cubierta")
    assert d["litera"] and p.j.dinero > 0
    elegir(robot, "Cubrir la guardia")
    elegir(robot, "Hacer un simulacro")
    elegir(robot, "Reclamar el mando")
    assert d["mando"]
    elegir(robot, "Recorrer el Titanic")
    s = p.app.pila[-1]
    assert s.a_bordo and s.mando and s.conductor.nombre != "Bruno"
    robot.tecla(pygame.K_l)
    elegir(robot, "Iceberg")
    elegir(robot, "Cambiar el rumbo")
    robot.tecla(pygame.K_f)
    sueldo = p.j.dinero
    elegir(robot, "Continuar en 1929")
    assert d["terminada"] and d["salvado"] and p.j.dinero == sueldo and C.edad(p) == 35
    assert p.app.pila[-1] is p
    l = p.lugares["pb_baul_new_calder"]
    p.cambiar_mapa("puerto_bravo", l.x, l.y)
    assert C.cuerpo(p)["id"] == origen and p.j.dinero == dinero
    abrir(robot, p)
    assert p.app.pila[-1] is p and V.actual(p)["titanic"]["terminada"]
    assert p.j.dinero == sueldo and C.edad(p) == 35


def test_familia_ya_existente_no_repite_y_cancelar_no_atrapa(robot):
    p = partida(robot)
    abrir(robot, p)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p and V.actual(p)["titanic"]["terminada"]
    robot.frames(6)
    assert p.app.pila[-1] is p


def test_guardado_en_la_travesia_recuerda_guardia_sueldo_e_iceberg(robot):
    import copy
    import json
    p = partida(robot)
    abrir(robot, p)
    elegir(robot, "Trabajar en cubierta")
    elegir(robot, "Recorrer el Titanic")
    robot.tecla(pygame.K_l)
    elegir(robot, "Iceberg")
    elegir(robot, "Dar la alarma")
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_f)
    datos = copy.deepcopy(p.a_dict())
    json.dumps(datos, allow_nan=False)
    assert V.actual(p)["titanic"]["fase"] == "socorro"
    p.app.empezar_partida(datos)
    q = robot.p
    q.app.pila[:] = [q]
    robot.frames(3)
    assert "1912" in q.app.pila[-1].titulo
    assert q.j.dinero == 6 and V.actual(q)["titanic"]["turno"] == 1
    elegir(robot, "Cubrir la guardia")
    elegir(robot, "Recorrer el Titanic")
    robot.tecla(pygame.K_l)
    elegir(robot, "Iceberg")
    elegir(robot, "Organizar las reparaciones")
    elegir(robot, "Cerrar las puertas")
    robot.tecla(pygame.K_f)
    elegir(robot, "Continuar en 1929")
    assert V.actual(q)["titanic"]["salvado"] and q.j.dinero == 16


def test_diario_en_casa_y_edad_con_inmortalidad(robot):
    from juego import epocas
    from pruebas.test_182_trucos import _poner
    p = partida(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "inmortal")
    p.completadas += ["m01", "nc00"]
    casa = p.lugares["casa_abuela"]
    p.j.x, p.j.y = casa.x, casa.y
    p.j.baul_epoca["casa"] = casa.id
    epocas.viajar_desde_casa(p, casa)
    robot.frames(3)
    assert "1912" in p.app.pila[-1].titulo
    elegir(robot, "Continuar en 1929")
    assert C.edad(p) == 18 and V.actual(p)["titanic"]["terminada"]


def test_litera_solo_tras_ganarla_en_cubierta(robot):
    p = partida(robot)
    abrir(robot, p)
    for entrar in (False, True):
        if entrar:
            elegir(robot, "Trabajar en cubierta")
        elegir(robot, "Recorrer el Titanic")
        p.j.sueno = 60
        robot.tecla(pygame.K_l)
        assert ("Trabajar en cubierta" in fila(p, "Camarotes").ayuda) == (not entrar)
        elegir(robot, "Camarotes")
        robot.tecla(pygame.K_RETURN)
        assert p.j.sueno == (35 if entrar else 60)
        robot.tecla(pygame.K_f)


def test_j_conserva_identidades_y_oficios_del_relato(robot):
    p = partida(robot)
    abrir(robot, p)
    elegir(robot, "Recorrer el Titanic")
    s = p.app.pila[-1]
    for clave, nombre, oficio in (("guia", "Vidal", "Capitán"), ("tecnica", "Lidia", "mecánica"),
                                  ("musico", "Bruno", "músico"), ("oficial", "Inés", "primera oficial")):
        q = s.estado["equipo"][clave]
        s.xy = s.posiciones[q]
        robot.tecla(pygame.K_j)
        assert p.app.pila[-1] is not s and q.ficha["presentado"]
        assert q.nombre == q.ficha["nombre"] == nombre and q.ficha["oficio"] == oficio
        assert q.ficha["edad"] >= 18
        p.app.cerrar()
    q.ficha["confianza"] = 68
    robot.tecla(pygame.K_f)
    elegir(robot, "Recorrer el Titanic")
    assert p.app.pila[-1].estado["equipo"]["oficial"] is q and q.ficha["confianza"] == 68


def test_encuentro_solo_en_el_barco_del_diario_vigente(robot):
    from pruebas.test_180_noches import _adultos
    with _adultos(robot, atraccion="todos", mundo_se_abre=False, vida_realista=False) as p:
        p.app.pila[:] = [p]
        abrir(robot, p)
        elegir(robot, "Recorrer el Titanic")
        s = p.app.pila[-1]
        assert s.vehiculo not in p.vehiculos
        q = s.estado["equipo"]["tecnica"]
        s.xy = s.posiciones[q]
        q.ficha.update(confianza=90, interes=True, disponible=True, le_atraen="hm")
        p.j.intimos["preservativos"] = 1
        robot.tecla(pygame.K_l)
        elegir(robot, "Proponer un encuentro a bordo con Lidia")
        d = V.actual(p)["titanic"]
        d["terminada"] = True
        elegir(robot, "Aceptar la invitación")
        assert p.j.intimos["preservativos"] == 1
        p.app.cerrar()
        d["terminada"] = False
        s.xy = s.posiciones[q]
        robot.tecla(pygame.K_j)
        elegir(robot, "Proponer un encuentro a bordo con Lidia")
        elegir(robot, "Aceptar la invitación")
        assert p.j.intimos["preservativos"] == 0 and s.vehiculo not in p.vehiculos
