"""Los controles distinguen a quien conduce de quien va de pasajero."""
import pytest

from juego import equipo_especial as E, justicia_npc as J, ventanillas as VE
from juego import vehiculos_delincuentes as VD, vehiculos_delincuentes_policia as VP
from pruebas.test_responsabilidad_chofer import _preparar, _conductor, _patrulla, _persona


def _control(robot, monkeypatch, modo="chofer"):
    p, v, chofer = _preparar(robot, modo)
    s = p.sis.ventanillas
    s.control = None
    v.vel, v.ventanillas = 10., False
    n = len(robot.app.voz.registro)
    with monkeypatch.context() as m:
        m.setattr(VE.random, "random", lambda: 0.)
        s._control_empieza(v)
    assert s.control is not None and "Control policial" in " | ".join(robot.app.voz.registro[n:])
    assert not p.cfg["sin_policia"] and not p.cfg["permitir_trucos"]
    return p, v, chofer, s


@pytest.mark.parametrize("modo", ["manual", "piloto"])
def test_conductor_jugador_y_piloto_responden_por_el_control(robot, monkeypatch, modo):
    p, v, _, s = _control(robot, monkeypatch, modo)
    antes = p.j.puntos_busqueda
    s._control_paso(v, VE.AJ("control_segundos") + 1)
    assert s.control is None and p.j.puntos_busqueda == antes + VE.AJ("control_delito")
    p.actualizar_policia(0)
    assert p.j.estrellas > 0 and not getattr(v, "delitos_vehiculo", None)


@pytest.mark.parametrize("representado", [False, True])
def test_control_imputa_al_chofer_sin_inculpar_pasajero(robot, monkeypatch, representado):
    p, v, chofer, s = _control(robot, monkeypatch)
    conductor = _conductor(p, v) if representado else None
    control = s.control
    antes = p.j.puntos_busqueda, p.j.estrellas
    s._control_paso(v, VE.AJ("control_segundos") + 1)
    assert s.control is None and (p.j.puntos_busqueda, p.j.estrellas) == antes
    assert p.j.veh is v and p.chofer_conduce()
    evento = control["evento"]
    assert evento.startswith("control:")
    d = v.delitos_vehiculo
    assert d["puntos"] == VE.AJ("control_delito") and d["delitos"] == 1
    assert d["impactos"] == d["muertes"] == 0 and not d["sin_conductor"]
    assert d["conductor_nombre"] == (conductor.nombre if conductor else chofer["nombre"])
    assert d["conductor_id"] == (E.fuente_id(conductor) if conductor else None)
    assert d["eventos"] == [evento] and not VP._valido(p, v)
    assert not VP.infraccion_chofer(p, v, VE.AJ("control_delito"), "control_policial", evento)
    assert d["delitos"] == 1 and d["puntos"] == VE.AJ("control_delito")
    guardado = VP.guardar_vehiculo(v.__dict__, {})
    assert guardado["delitos_vehiculo"] == VP.limpiar(d)
    if conductor:
        assert J.nivel(p, conductor) > 0
        assert E.estado(conductor)["justicia_npc"]["ultimo"]["tipo"] == "control_policial"
    else:
        assert VD.conductor(p, v) is None


@pytest.mark.parametrize("modo", ["manual", "piloto", "chofer"])
def test_carne_del_pasajero_no_es_carne_del_conductor(robot, monkeypatch, modo):
    p, v, _, s = _control(robot, monkeypatch, modo)
    p.cfg["normas_trafico"] = True
    p.j.carne_puntos = 0
    assert p.normas_activas()
    v.vel, v.ventanillas = 0., True
    s._control_paso(v, .1)
    assert s.control is None
    assert p.j.puntos_busqueda == (0 if modo == "chofer" else 2)
    assert not getattr(v, "delitos_vehiculo", None)


def test_pasajero_conserva_delitos_propios_y_agresion_posterior(robot, monkeypatch):
    p, v, _, s = _control(robot, monkeypatch)
    p.delito(2, "Delito propio después de empezar el control", siempre=True)
    p.actualizar_policia(0)
    antes = p.j.puntos_busqueda, p.j.estrellas
    s._control_paso(v, VE.AJ("control_segundos") + 1)
    assert (p.j.puntos_busqueda, p.j.estrellas) == antes and VP.nivel(p, v) > 0
    _patrulla(p, v)
    q = _persona(p, v, 2.)
    p.danar_persona(q, 1.)
    assert q.salud == 9999 and p.j.puntos_busqueda > antes[0]


@pytest.mark.parametrize("al_final", ["manual", "chofer"])
def test_relevo_de_conductor_responde_al_final_del_control(robot, monkeypatch, al_final):
    p, v, chofer, s = _control(robot, monkeypatch, "chofer" if al_final == "manual" else "manual")
    p.chofer = chofer if al_final == "chofer" else None
    assert p.chofer_conduce() == (al_final == "chofer")
    s._control_paso(v, VE.AJ("control_segundos") + 1)
    assert p.j.puntos_busqueda == (0 if al_final == "chofer" else VE.AJ("control_delito"))
    assert (VP.nivel(p, v) > 0) == (al_final == "chofer")


def test_control_solo_con_tiempo_se_vincula_y_responde_el_chofer(robot, monkeypatch):
    p, v, _, s = _control(robot, monkeypatch)
    s.control = {"t": 2.}
    s._control_paso(v, .1)
    assert s.control["vehiculo"] is v and s.control["evento"].startswith("control:")
    s._control_paso(v, 2.)
    assert s.control is None and p.j.puntos_busqueda == 0 and VP.nivel(p, v) > 0


def test_cambiar_de_coche_no_transfiere_el_control_pendiente(robot, monkeypatch):
    p, v, _, s = _control(robot, monkeypatch)
    p.salir_vehiculo(forzado=True)
    otro = p.crear_vehiculo("sedan", v.x, v.y, 1)
    p._subir(otro, False, callar=True)
    otro.vel = 10.
    s._control_paso(otro, VE.AJ("control_segundos") + 1)
    assert s.control is None and p.j.puntos_busqueda == 0
    assert not getattr(v, "delitos_vehiculo", None) and not getattr(otro, "delitos_vehiculo", None)


@pytest.mark.parametrize("estado", ["esperando", "otro_vehiculo"])
def test_un_chofer_inactivo_no_exime_al_jugador(robot, monkeypatch, estado):
    p, v, chofer, s = _control(robot, monkeypatch)
    if estado == "esperando":
        chofer["estado"] = "esperando"
    else:
        chofer["veh"] = p.crear_vehiculo("sedan", v.x + 50., v.y, 1)
    assert not VD.chofer_npc(p, v)
    s._control_paso(v, VE.AJ("control_segundos") + 1)
    assert p.j.puntos_busqueda == VE.AJ("control_delito") and not getattr(v, "delitos_vehiculo", None)


def test_no_registra_una_infraccion_local_para_coche_ajeno_o_red(robot, monkeypatch):
    p, v, _, _ = _control(robot, monkeypatch)
    otro = p.crear_vehiculo("sedan", v.x + 50., v.y, 1)
    assert not VP.infraccion_chofer(p, otro, 2, "control_policial", "control:ajeno")
    with monkeypatch.context() as m:
        m.setattr(p.app, "enlace", object())
        assert not VP.infraccion_chofer(p, v, 2, "control_policial", "control:red")
    assert p.j.puntos_busqueda == 0 and not getattr(v, "delitos_vehiculo", None)
