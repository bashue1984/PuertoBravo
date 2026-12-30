"""La relación, la lealtad y los planes amistosos no sustituyen a la atracción elegida."""
import pytest

from juego import encuentros, encuentros_viaje, menus_adultos, noches, nucleo_estado, vinculos_encuentros
from pruebas.test_180_noches import _adultos, _elegir, _lucia, _textos
from pruebas.test_183_foro_c import _en_su_coche


@pytest.mark.parametrize("pid, preferencia", [("andres", "mujeres"), ("lucia", "hombres")])
def test_pareja_del_nucleo_sigue_en_el_movil_pero_no_propone_intimidad(robot, pid, preferencia):
    with _adultos(robot, mi_genero="h", atraccion=preferencia, social_solo_atrae=True) as p:
        r = p.relacion(pid)
        r.update(afinidad=100, estado="pareja")
        p.j.pareja = pid
        assert p.sis.nucleo.agregar_social(pid)
        assert encuentros.sale_en_vida_social(p, pid)
        menus_adultos.vida_social(p, directo=pid)
        m = p.app.pila[-1]
        opciones = _textos(m)
        assert "Hablarle con tus palabras" in opciones and "Hacer un plan juntos" in opciones
        assert "Pasar la noche juntos" not in opciones and "Pasar un rato juntos aquí" not in opciones
        assert "Preguntarle qué le gustaría probar" not in opciones
        p.cfg["atraccion"] = "todos"
        assert "Pasar la noche juntos" in _textos(m)
        assert p.j.pareja == pid and r["afinidad"] == 100 and nucleo_estado.contacto(p, pid)


def test_guardar_numero_conserva_preferencias_de_la_otra_persona(robot):
    with _adultos(robot, mi_genero="h", atraccion="mujeres") as p:
        f = dict(nombre="Eva", apellido="Paz", edad=30, genero="m", oficio="cantante",
                 caracter="amable", confianza=90, le_atraen="h")
        pers = vinculos_encuentros.crear_ficha(p, "contacto_eva", f, *p.pos())
        assert pers["le_atraen"] == "h"
        p.relacion(pers["id"])["afinidad"] = 80
        menus_adultos.vida_social(p, directo=pers["id"])
        m = p.app.pila[-1]
        assert "Pasar la noche juntos" in _textos(m)
        p.cfg["mi_genero"] = "m"
        assert "Pasar la noche juntos" not in _textos(m)
        assert "Hablarle con tus palabras" in _textos(m)
        p.cfg["mi_genero"] = "x"
        assert "Pasar la noche juntos" in _textos(m)


def test_cambiar_la_preferencia_con_la_ficha_abierta_no_reserva_ni_gasta_turno(robot):
    with _adultos(robot, mi_genero="h", atraccion="mujeres", horarios="apagado") as p:
        r = _lucia(robot, p)
        m = p.app.pila[-1]
        _textos(m)
        abrir = next(o.accion for o in m.opciones if o.texto == "Pasar la noche juntos")
        preguntar = next(o.accion for o in m.opciones if o.texto == "Preguntarle qué le gustaría probar")
        antes = p.j.dinero, p.reloj, dict(r["hoy"]), r["afinidad"]
        p.cfg["atraccion"] = "hombres"
        abrir()
        preguntar()
        assert p.app.pila[-1] is m and (p.j.dinero, p.reloj, r["hoy"], r["afinidad"]) == antes


def test_invitacion_ya_abierta_se_revisa_antes_de_aceptar(robot):
    with _adultos(robot, mi_genero="h", atraccion="mujeres", horarios="apagado") as p:
        r = _lucia(robot, p)
        noches.AJ.n["propone_pct"] = 100
        _elegir(robot, "Pasar un rato juntos aquí")
        _elegir(robot, "te propone algo")
        antes = p.j.dinero, p.reloj, dict(r["hoy"]), dict(r["intima"]["sabe"]), r["afinidad"]
        p.cfg["atraccion"] = "hombres"
        assert noches.propuesta_de_hoy(p, "lucia", p.persona_social("lucia")) is None
        _elegir(robot, "Decir que sí")
        assert (p.j.dinero, p.reloj, r["hoy"], r["intima"]["sabe"], r["afinidad"]) == antes
        assert not p.j.stats.get("noches")


def test_pareja_al_volante_no_elude_las_preferencias(robot):
    with _adultos(robot, mi_genero="h", atraccion="mujeres") as p:
        pers, _, _, _, v = _en_su_coche(robot, p)
        v.vel = 0
        op, = encuentros_viaje.chofer(p, pers, lambda: True)
        op.accion()
        aceptar = p.app.pila[-1].opciones[0].accion
        r = p.relacion(pers["id"])
        p.cfg["atraccion"] = "hombres"
        assert not encuentros_viaje.chofer(p, pers, lambda: True)
        aceptar()
        assert "noche" not in r["hoy"] and p.j.veh is v


def test_contacto_antiguo_de_brava_cita_conserva_lo_que_busca(robot):
    with _adultos(robot, mi_genero="h", atraccion="mujeres") as p:
        perfil = next(pf for pf in p.vp_perfiles(todos=True) if pf.get("le_gustan") == "h")
        p.vp()["citas"]["matches"][perfil["id"]] = dict(msg=20, af=100, dia=p.dia)
        pers, _ = p.vp_quedar(perfil)
        assert pers and noches.atraccion_contacto(p, pers)
        p.cfg["mi_genero"] = "m"
        assert not noches.atraccion_contacto(p, pers)
        assert p.persona_social(pers["id"])["nombre"] == perfil["nombre"]
