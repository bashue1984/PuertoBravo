"""La colisión se imputa a quien conduce, sin quitar daños ni delitos propios."""
import random

import pytest

from juego import equipo_especial as E, justicia_npc as J, mundo as M, realismo_npc as RN
from juego import vehiculos_calle as VC, vehiculos_delincuentes as V, vehiculos_delincuentes_policia as P
from juego.entidades import Persona
from pruebas.test_184_atascos import _en_su_coche


def _preparar(robot, modo="chofer", realista=False):
    random.seed(5)
    p = robot.nueva_partida()
    v = _en_su_coche(robot, p)
    c = p.chofer
    # Estas pruebas de contacto aíslan los actores, sin desactivar leyes ni daño.
    for otro in list(p.vehiculos):
        if otro is not v:
            p.quitar_vehiculo(otro)
    p.personas[:] = []
    v.x, v.y, v.dir, v.rumbo = 3 * M.B + 40., p.mundo.carril("H", 3, 1), 1, 90.
    p.j.x, p.j.y = v.x, v.y
    v.vel, v.t_choque = 10., 0.
    p.j.salud = p.j.salud_max = v.salud = v.salud_max = 10000.
    p.cfg["atropellos_realistas"] = realista
    p.cfg["piloto_gps"] = modo == "piloto"
    if modo != "chofer":
        p.chofer = None
    if modo == "piloto":
        destino = max(p.mundo.lugares.values(), key=lambda l: (l.x - v.x) ** 2 + (l.y - v.y) ** 2)
        p.gps_a_lugar(destino, callar=True)
        assert p.piloto_completo()
    assert not p.cfg["permitir_trucos"] and not p.cfg["invulnerable"]
    assert p.chofer_conduce() == (modo == "chofer")
    return p, v, c


def _patrulla(p, v, dx=2., vel=0.):
    o = p.crear_vehiculo("sedan", v.x + dx, v.y, 1, "policia")
    o.rumbo, o.vel, o.ocupado = 90., vel, True
    o.salud = o.salud_max = 10000.
    return o


def _persona(p, v, dx=1.):
    q = Persona("civil", v.x + dx, v.y, "Testigo de la colisión")
    q.salud, q.hostil, q.activo, q.estado = 10000., False, False, "quieto"
    p.personas.append(q)
    return q


def _conductor(p, v):
    q = _persona(p, v, 0.)
    p.personas.remove(q)
    q.nombre = "Conductor real"
    v.pasajeros, v.conductor = [q], q
    assert V.conductor(p, v) is q
    return q


@pytest.mark.parametrize("modo", ["manual", "piloto"])
def test_jugador_y_su_piloto_responden_por_chocar_patrulla(robot, modo):
    p, v, _ = _preparar(robot, modo)
    o = _patrulla(p, v)
    p._choques_jugador(v)
    assert v.salud < 10000 and o.salud < 10000
    p.actualizar_policia(0)  # el delito suma puntos; este paso normal actualiza las estrellas
    assert p.j.puntos_busqueda > 0 and p.j.estrellas > 0
    assert not getattr(v, "delitos_vehiculo", None)


@pytest.mark.parametrize("representado", [False, True])
def test_patrulla_imputa_chofer_y_no_pasajero(robot, representado):
    p, v, c = _preparar(robot)
    conductor = _conductor(p, v) if representado else None
    o = _patrulla(p, v)
    antes = p.j.puntos_busqueda, p.j.estrellas
    p._choques_jugador(v)
    assert v.salud < 10000 and o.salud < 10000
    assert (p.j.puntos_busqueda, p.j.estrellas) == antes
    assert p.j.veh is v and p.chofer_conduce()
    d = v.delitos_vehiculo
    assert d["impactos"] == 1 and d["delitos"] == 1 and P.nivel(p, v) > 0
    assert d["conductor_nombre"] == (conductor.nombre if conductor else c["nombre"])
    assert d["sin_conductor"] is False
    assert o._rn_causa_jugador is False and o._rn_autor is conductor
    if conductor:
        assert J.nivel(p, conductor) > 0
        assert d["conductor_id"] == E.estado(conductor)["id_fuente"]
    else:
        assert V.conductor(p, v) is None and d["conductor_id"] is None
    # El registro no significa que se arreste el vehículo ocupado ni al pasajero.
    assert not P._valido(p, v)
    assert not P.registrar(p, v, o, conductor, tipo="choque")
    assert d["delitos"] == 1


@pytest.mark.parametrize("modo", ["manual", "piloto", "chofer"])
@pytest.mark.parametrize("realista", [False, True])
def test_atropello_conserva_dano_y_responsable(robot, modo, realista):
    p, v, _ = _preparar(robot, modo, realista)
    q = _persona(p, v)
    p._choques_jugador(v)
    assert q.salud < 10000 and v.vel == pytest.approx(8.)
    if modo == "chofer":
        assert p.j.puntos_busqueda == 0 and p.j.estrellas == 0
        assert v.delitos_vehiculo["impactos"] == 1 and P.nivel(p, v) > 0
        assert not getattr(q, "_causa_baja_jugador", False)
    else:
        assert p.j.puntos_busqueda > 0
        assert not getattr(v, "delitos_vehiculo", None)


def test_umbral_modificado_no_suprime_dano_antiguo_del_chofer(robot, monkeypatch):
    p, v, _ = _preparar(robot)
    q = _persona(p, v)
    original = VC.AJ
    monkeypatch.setattr(VC, "AJ", lambda clave: 90 if clave == "vel_minima" else original(clave))
    p._choques_jugador(v)
    assert q.salud == pytest.approx(10000 - 80)
    assert p.j.puntos_busqueda == 0 and P.nivel(p, v) > 0


def test_delito_previo_y_agresion_independiente_siguen_siendo_del_jugador(robot):
    p, v, _ = _preparar(robot)
    p.delito(2, "Delito anterior del pasajero", siempre=True)
    p.actualizar_policia(0)
    assert p.j.estrellas > 0
    antes = p.j.puntos_busqueda, p.j.estrellas
    _patrulla(p, v)
    p._choques_jugador(v)
    assert (p.j.puntos_busqueda, p.j.estrellas) == antes
    q = _persona(p, v, 2.)
    p.danar_persona(q, 1.)
    assert q.salud == 9999 and p.j.puntos_busqueda > antes[0]


@pytest.mark.parametrize("modo", ["manual", "chofer"])
@pytest.mark.parametrize("velocidad,culpa", [(2., False), (.8, True)])
def test_patrulla_por_detras_conserva_umbral_tras_frenar(robot, modo, velocidad, culpa):
    p, v, _ = _preparar(robot, modo)
    v.vel = -2.
    o = _patrulla(p, v, -2., velocidad)
    p._choques_jugador(v)
    assert o.salud < 10000 and o.vel == pytest.approx(velocidad * .6)
    if modo == "chofer":
        assert p.j.puntos_busqueda == 0
        assert (P.nivel(p, v) > 0) == culpa
    else:
        assert (p.j.puntos_busqueda > 0) == culpa


@pytest.mark.parametrize("estado", ["sin_chofer", "estado_antiguo", "otro_vehiculo"])
def test_no_exime_diccionario_antiguo_o_ajeno(robot, estado):
    p, v, c = _preparar(robot)
    if estado == "sin_chofer":
        p.chofer = None
    elif estado == "estado_antiguo":
        c["estado"] = "esperando"
    else:
        c["veh"] = p.crear_vehiculo("sedan", v.x + 50, v.y, 1)
    _patrulla(p, v)
    p._choques_jugador(v)
    assert not V.chofer_npc(p, v) and p.j.puntos_busqueda > 0
    assert not getattr(v, "delitos_vehiculo", None)


def test_lesion_del_chofer_conserva_autor_evento_y_dano_tardio(robot, monkeypatch):
    p, v, _ = _preparar(robot, realista=True)
    conductor = _conductor(p, v)
    q = _persona(p, v)
    clase = dict(VC.clase_de(v.modelo), vel_mortal=0, fractura_pct=0, herida_pct=100)
    monkeypatch.setattr(VC, "clase_de", lambda modelo: clase)
    monkeypatch.setattr(RN.random, "random", lambda: .5)
    p._choques_jugador(v)
    assert q.lesion_npc["id"] == "herida" and q.lesion_npc["responsable"] is False
    assert q._rn_lesion_autor is conductor and q.lesion_npc["evento"]
    antes = q.salud
    puntos = E.estado(conductor)["justicia_npc"]["puntos"]
    RN.paso(p, 60., [q])
    assert q.salud < antes and E.estado(conductor)["justicia_npc"]["puntos"] == puntos
    q.salud = .01
    RN.paso(p, 60., [q])
    assert q.muerto and not getattr(q, "_causa_baja_jugador", False)
    assert p.j.puntos_busqueda == 0
    assert J.evento_actual(p) is None and J.testigo_actual(p) is None


def test_salida_posterior_no_transfiere_al_pasajero_el_choque(robot, monkeypatch):
    """Límite de devolución: no afirma que el chófer se caiga de una moto."""
    p, v, _ = _preparar(robot)
    o = _patrulla(p, v)
    sonidos = []
    original = p.son

    def sonar(nombre, *args, **kwargs):
        sonidos.append(nombre)
        return original(nombre, *args, **kwargs)

    def salir(vehiculo, impacto):
        assert vehiculo is v and impacto > 0
        p.salir_vehiculo(forzado=True)
        return True

    monkeypatch.setattr(p, "son", sonar)
    monkeypatch.setattr(p, "mt_caida", salir)
    p._choques_jugador(v)
    assert p.j.veh is None and v.salud < 10000 and o.salud < 10000
    assert "choque" in sonidos
    assert p.j.puntos_busqueda == 0 and P.nivel(p, v) > 0


def test_caida_real_del_motorista_no_borra_su_responsabilidad(robot):
    p, viejo, _ = _preparar(robot, "manual")
    p.salir_vehiculo(forzado=True)
    v = p.crear_vehiculo("moto_rayo", viejo.x, viejo.y, 1)
    p.quitar_vehiculo(viejo)
    p._subir(v, False, callar=True)
    p.cfg["caidas_moto"] = "realista"
    v.salud = v.salud_max = 10000.
    v.rumbo, v.vel, v.t_choque = 90., 40., 0.
    o = _patrulla(p, v)
    p._choques_jugador(v)
    assert p.j.veh is None and v.tumbada and p.j.stats["caidas_moto"] == 1
    assert v.salud < 10000 and o.salud < 10000 and p.j.salud < 10000
    assert p.j.puntos_busqueda > 0 and not getattr(v, "delitos_vehiculo", None)


@pytest.mark.parametrize("estado", ["servidor", "cliente", "anfitrion", "enlace"])
def test_estado_en_linea_no_usa_la_atribucion_local_del_chofer(robot, monkeypatch, estado):
    p, v, _ = _preparar(robot)
    assert V.chofer_npc(p, v)
    if estado == "servidor":
        monkeypatch.setattr(p, "en_servidor", True)
    elif estado == "cliente":
        monkeypatch.setattr(p, "online_activo", lambda: True)
    elif estado == "anfitrion":
        monkeypatch.setattr(p, "es_anfitrion", lambda: True)
    else:
        monkeypatch.setattr(p.app, "enlace", object())
    assert p.chofer_conduce() and not V.chofer_npc(p, v)
