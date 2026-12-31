"""El núcleo puede repetir un paseo o una invitación sin saltarse las preferencias."""
from juego import encuentros, encuentros_viaje, sistemas
from pruebas.test_180_noches import _adultos
from pruebas.test_183_foro_c import _en_su_coche


def test_repetir_paseo_y_proponer_otro_plan(robot):
    with _adultos(robot, mi_genero="h", atraccion="mujeres", horarios="apagado") as p:
        pers = p.persona_social("lucia")
        l = p.lugares[pers["lugar"]]
        p.j.x, p.j.y = l.x, l.y
        r = p.relacion("lucia")
        r["hoy"]["paseo"] = p.dia
        assert not sistemas.empezar_paseo(p, pers)
        anterior = p.app.pila[-1]
        encuentros.menu_quedar(p, pers)
        assert p.app.pila[-1] is anterior
        r["afinidad"] = 100
        assert p.sis.nucleo.agregar_social("lucia")
        r["afinidad"] = 5
        encuentros.menu_quedar(p, pers)
        assert p.app.pila[-1] is not anterior and pers["nombre"] in p.app.pila[-1].titulo
        p.app.cerrar()
        assert sistemas.empezar_paseo(p, pers)
        assert p.acompanante["pid"] == "lucia" and r["hoy"]["paseo"] == p.dia
        assert not sistemas.empezar_paseo(p, pers)  # No duplicar al acompañante.


def test_repetir_a_bordo_exige_que_siga_el_interes(robot):
    with _adultos(robot, mi_genero="h", atraccion="mujeres") as p:
        pers, _, _, _, v = _en_su_coche(robot, p)
        v.vel = 0
        pid = pers["id"]
        r = p.relacion(pid)
        r["afinidad"] = 100
        r["hoy"]["noche"] = p.dia
        assert not encuentros_viaje.chofer(p, pers, lambda: True)
        assert p.sis.nucleo.agregar_social(pid)
        opcion, = encuentros_viaje.chofer(p, pers, lambda: True)
        opcion.accion()
        aceptar = p.app.pila[-1].opciones[0].accion
        antes = p.j.animo, dict(p.j.intimos)
        p.cfg["atraccion"] = "hombres"
        assert not encuentros_viaje.chofer(p, pers, lambda: True)
        aceptar()
        assert (p.j.animo, p.j.intimos) == antes and p.j.veh is v
