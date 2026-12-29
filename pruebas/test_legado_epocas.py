"""El legado completo se traslada. No se fabrica una segunda copia al cambiar de siglo."""
import json

from juego import ciclo_vida as C, epocas, espiritu_estado as E, menus_espiritu, progreso_protegido as PP, vidas_epocas as V
from pruebas.test_182_trucos import _poner
from pruebas.test_comunidades import elegir, fila
from pruebas.test_historica import partida, pasado, ir
from pruebas.test_travesia_1912 import abrir


def test_primera_travesia_con_patrimonio_y_aprendizaje(robot):
    p = partida(robot)
    _poner(p, "legado_epocas")
    ident = C.cuerpo(p)["id"]
    p.j.banco = 1800
    p.j.titulos["piloto"] = {"s": 6, "ok": 1}
    p.uni()["graduados"].append("grado_turismo")
    p.j.titulos["grado_turismo"] = {"s": 3, "ok": 1, "universidad": True}
    p.j.objetos["linterna"] = 4
    abrir(robot, p)
    assert p.j.dinero == 50000 and p.j.banco == 1800
    assert p.j.titulos["piloto"]["ok"] and p.j.titulos["grado_turismo"]["universidad"]
    assert p.uni()["graduados"] == ["grado_turismo"]
    assert C.cuerpo(p)["id"] != ident and p.j.objetos["linterna"] == 4
    elegir(robot, "Trabajar en cubierta")
    assert p.j.dinero == 50006


def test_tres_cruces_con_recarga_y_fin_del_truco(robot):
    p = partida(robot)
    p.j.banco = 1100
    p.almacen("casa_abuela")["dinero"] = 123
    p.almacen("casa_abuela")["objetos"].append({"id": "reloj", "robado": True})
    p.j.deportes.cuadra["eq_camello"] = {"agua": 40., "pienso": 55.}
    p.j.objetos["linterna"] = 2
    pasado(p)
    p.j.banco, p.j.dinero = 100, 11
    p.almacen("casa_abuela")["dinero"] = 12
    p.j.objetos["linterna"] = 1
    p.j.hab["conduccion"] = 8
    _poner(p, "legado_epocas")
    ir(p, "casa_abuela")
    assert (p.j.dinero, p.j.banco, p.j.objetos["linterna"]) == (50011, 1200, 3)
    assert p.j.hab["conduccion"] == 8
    p.j.dinero -= 500
    p.j.objetos["linterna"] -= 2
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    p = robot.p
    pasado(p)
    assert (p.j.dinero, p.j.banco, p.j.objetos["linterna"]) == (49511, 1200, 1)
    assert not V.actual(p)["perfiles"][V.PRESENTE]["dinero"]
    assert p.almacen("casa_abuela")["dinero"] == 135 and len(p.almacen("casa_abuela")["objetos"]) == 1
    assert p.j.deportes.cuadra["eq_camello"] == {"agua": 40., "pienso": 55.}
    ir(p, "casa_abuela")
    assert (p.j.dinero, p.j.banco, p.j.objetos["linterna"]) == (49511, 1200, 1)
    menus_espiritu.abrir(p)
    elegir(robot, "Recuerdos de todas")
    assert fila(p, "1929")
    p.app.pila[:] = [p]
    p.truco_alternar("legado_epocas")
    pasado(p)
    assert not p.j.dinero and not p.j.banco and not p.j.objetos.get("linterna")
    menus_espiritu.abrir(p)
    assert not any(o.texto.startswith("Recuerdos de todas") for o in p.app.pila[-1].opciones)


def test_cambiar_protagonista_conserva_una_sola_cartera_y_dos_identidades(robot):
    p = partida(robot)
    otro, aviso = p.vp_crear("alex", "m")
    assert otro, aviso
    anterior = C.cuerpo(p)["id"]
    p.completadas = ["m01"]
    p.j.objetos["linterna"] = 8
    p.j.banco = 1500
    p.j.hab["pesca"] = 9
    otro["jugador"]["dinero"] = 234
    otro["jugador"]["banco"] = 0
    otro["jugador"]["objetos"]["linterna"] = 1
    _poner(p, "legado_epocas")
    assert p.vp_cambiar_a(otro)[0]
    q = robot.p
    assert q.truco("legado_epocas") and C.cuerpo(q)["id"] != anterior
    assert "m01" not in q.completadas and q.j.hab["pesca"] == 9
    assert (q.j.dinero, q.j.banco, q.j.objetos["linterna"]) == (50234, 1500, 9)
    q.j.dinero -= 100
    q.j.objetos["linterna"] -= 1
    assert q.vp_cambiar_a(q.vp_otros[0])[0]
    r = robot.p
    assert C.cuerpo(r)["id"] == anterior and "m01" in r.completadas
    assert (r.j.dinero, r.j.banco, r.j.objetos["linterna"]) == (50134, 1500, 8)


def test_el_legado_no_transfiere_parentesco_ni_inventa_pareja(robot):
    p = partida(robot)
    p.j.relaciones["amiga"] = {"contacto": {"id": "amiga", "nombre": "Alicia"}, "amistad": 91}
    p.j.relaciones["otra"] = {"contacto": {"id": "otra", "nombre": "Mar"}, "amistad": 80}
    pasado(p)
    for pid in ("amiga", "otra"):
        p.j.relaciones[pid] = {"contacto": {"id": pid, "nombre": "Alicia"}, "amistad": 20}
    _poner(p, "legado_epocas")
    ir(p, "casa_abuela")
    pasado(p)
    assert p.j.relaciones["amiga"]["amistad"] == 91
    assert p.j.relaciones["otra"]["amistad"] == 20
    assert not p.j.pareja


def test_legado_prevalece_sobre_separar_equipo_sin_cambiar_preferencias(robot):
    p = partida(robot, epoca_equipo="epoca")
    p.j.armas["uzi"] = {"cargador": 2, "reserva": 5}
    p.j.arma = "uzi"
    _poner(p, "legado_epocas")
    epocas.cruzar(p, None, 1929)
    assert "uzi" in p.j.armas and not epocas.separa_vehiculos(p)
    assert p.cfg["epoca_equipo"] == "epoca"
    p.cfg["permitir_trucos"] = False
    assert epocas.separa_armas(p) and epocas.separa_objetos(p) and epocas.separa_vehiculos(p)


def test_reencarnacion_no_vuelve_a_sumar_la_misma_prenda_y_viaja_el_limite(robot):
    p = partida(robot)
    otro, aviso = p.vp_crear("alex", "m")
    assert otro, aviso
    _poner(p, "legado_epocas", PP.FUSION)
    assert PP.aportar(p, "ropa:anillo", 150)
    assert p.sis.espiritu.desbloquear_1929()
    for _ in range(10):
        assert p.sis.espiritu.entrar()
        assert p.sis.espiritu.reencarnar()
        assert not PP.aportar(p, "ropa:anillo", 150)
        assert PP.blindaje_infinito(p)
    assert E.forma(p)["ilimitados"]
    pasado(p)
    assert E.forma(p)["ilimitados"] and PP.blindaje_infinito(p)
    ir(p, "casa_abuela")
    assert p.vp_cambiar_a(otro)[0]
    assert E.forma(robot.p)["ilimitados"] and PP.blindaje_infinito(robot.p)
    json.dumps(robot.p.a_dict(), allow_nan=False)


def test_el_grimorio_pasa_a_la_nueva_vida_solo_con_legado_y_se_guarda(robot):
    from juego import magia
    from pruebas.test_magia import escuela

    p = escuela(robot)
    elegir(robot, "Practicar como mago")
    elegir(robot, "Aprender")
    p.app.pila[:] = [p]
    _poner(p, "legado_epocas", "alimentos_infinitos")
    ir(p, "casa_abuela")
    assert p.sis.espiritu.desbloquear_1929()
    antes = C.cuerpo(p)["id"]
    assert p.sis.espiritu.entrar()
    assert p.sis.espiritu.reencarnar()
    assert antes != C.cuerpo(p)["id"]
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    q = robot.p
    assert magia.aprendidos(q) == [magia.SUTURA]
    assert q.truco("alimentos_infinitos") and q.j.trucos["alimentos_dia"] == q.dia
    q.truco_alternar("legado_epocas")
    assert not magia.aprendidos(q)
    assert q.sis.espiritu.entrar() and q.sis.espiritu.reencarnar()
    assert "magia" not in C.cuerpo(q)
