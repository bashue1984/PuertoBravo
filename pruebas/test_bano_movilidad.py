"""La movilidad cambia el margen de los NPC tras la urgencia, no la duración de todo el día."""
import pytest

from juego import ciclo_vida as C, servicios_calle as sc
from pruebas.test_necesidades_npc import _persona
from pruebas.test_nucleo_regalos import _preparar
from pruebas.test_servicios_calle import _mundo


def mayor(p):
    q = _persona(p)
    C.cuerpo(p, q)["edad_dias"] = 73 * C.ANIO
    q.ganas_bano = 90.
    q.suciedad = 0.
    return q


def test_solo_se_acorta_el_tramo_urgente_y_el_testigo_no_tiene_culpa(robot):
    p = _mundo(robot)
    a = mayor(p)
    b = _persona(p)
    b.ganas_bano = a.ganas_bano = 84.
    for q in (a, b):
        sc.avanzar_npc(p, q, 36, False, "")
        assert q.ganas_bano == 90
        sc.avanzar_npc(p, q, 42, False, "")
    assert a.ganas_bano == 0 and a.suciedad == 100 and b.ganas_bano == 97
    assert "no ha llegado al baño a tiempo" in " ".join(p.app.voz.registro)
    assert not p.j.puntos_busqueda and not p.j.estrellas and not p.j.suciedad


def test_movilidad_limitada_y_ayuda_cambian_el_margen(robot):
    p = _mundo(robot)
    q = mayor(p)
    s = p.sis.apoyos_movilidad
    assert p.sis.salud_social.enfermar("artritis", q)
    limitado = s.urgencia(q)
    assert limitado > 1.5
    p.cfg["ayudas_movilidad"] = True
    s.estado(q, True).update(activo="silla_motor", equipo={"silla_motor": {"carga": 100}})
    assert s.urgencia(q) < limitado
    sc.avanzar_npc(p, q, 30, False, "")
    assert q.ganas_bano > 90 and not q.suciedad


def test_enfermedad_sin_vejez_y_mismo_tiempo_en_distintos_pasos(robot):
    p = _mundo(robot)
    a, b = _persona(p), _persona(p)
    for q in (a, b):
        C.cuerpo(p, q)["edad_dias"] = 40 * C.ANIO
        assert p.sis.salud_social.enfermar("neumonia", q)
        q.ganas_bano = 89
    sc.avanzar_npc(p, a, 30, False, "")
    for _ in range(3):
        sc.avanzar_npc(p, b, 10, False, "")
    assert a.ganas_bano > 94 and a.ganas_bano == pytest.approx(b.ganas_bano)


def test_sin_acelerar_al_nucleo(robot):
    p, q = _preparar(robot)
    p.cfg["vida_realista"], p.cfg["ir_al_bano"] = True, "realista"
    C.cuerpo(p, q)["edad_dias"] = 78 * C.ANIO
    q.ganas_bano = 90
    sc.avanzar_npc(p, q, 42, False, "")
    assert q.ganas_bano == 97


def test_sin_apuros_o_dormido_no_causa_accidente(robot):
    p = _mundo(robot, "sin_apuros")
    q = mayor(p)
    sc.avanzar_npc(p, q, 120, False, "")
    assert q.ganas_bano == 100 and not q.suciedad
    p.cfg["ir_al_bano"] = "realista"
    q.ganas_bano = 88
    sc.avanzar_npc(p, q, 120, True, "")
    assert q.ganas_bano == 90 and not q.suciedad
