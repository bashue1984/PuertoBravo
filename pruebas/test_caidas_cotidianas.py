"""Los accidentes del paseo son locales. No crean delitos ni curan otras heridas."""
import json

from juego import caidas_cotidianas as CC, ciclo_vida as C, necesidades_npc as N, realismo_npc as RN
from pruebas.test_182_trucos import _poner
from pruebas.test_necesidades_npc import _persona
from pruebas.test_nucleo_regalos import _preparar
from pruebas.test_servicios_calle import _mundo


def _paseo(p, q):
    CC.avanzar(p, q, .01)
    q.x += 1
    CC.avanzar(p, q, 30)


def test_desactivar_no_cancela_una_lesion_previa(robot, monkeypatch):
    p = _mundo(robot)
    q = _persona(p)
    C.cuerpo(p, q)["edad_dias"] = 74 * C.ANIO
    monkeypatch.setattr(CC._AZAR, "random", lambda: 0.)
    p.cfg["caidas_cotidianas"] = False
    _paseo(p, q)
    assert not CC.necesita(p, q)
    p.cfg["caidas_cotidianas"] = True
    _paseo(p, q)
    p.cfg["caidas_cotidianas"] = False
    assert CC.necesita(p, q) and CC.ayudar(p, q)


def test_caida_tras_caminar_perdura_en_el_guardado_y_se_atiende_una_vez(robot, monkeypatch):
    p = _mundo(robot)
    q = _persona(p)
    C.cuerpo(p, q)["edad_dias"] = 74 * C.ANIO
    monkeypatch.setattr(CC._AZAR, "random", lambda: 0.)
    q.salud = 25
    N.avanzar(p, .01)
    q.x += 3
    N.avanzar(p, 30)
    assert CC.necesita(p, q) and "caída" in CC.descripcion(p, q)
    assert N.factor_paso(p, q) < 1 and q.salud == 25 and not q.hostil
    assert not p.j.puntos_busqueda and not p.j.estrellas and not getattr(q, "provocado", False)
    d = json.loads(json.dumps(N.guardar_persona(q)))
    b = _persona(p)
    N.cargar_persona(b, d)
    assert CC.necesita(p, b) and b.caida_cotidiana is not q.caida_cotidiana
    assert CC.ayudar(p, q) and not CC.ayudar(p, q)
    assert N.factor_paso(p, q) == 1 and q.salud == 25
    _paseo(p, q)
    assert not CC.necesita(p, q)
    assert CC.necesita(p, b)
    N.cargar_persona(b, {})
    assert not CC.necesita(p, b)


def test_recuperacion_natural_no_avanza_con_el_reloj_parado(robot, monkeypatch):
    p = _mundo(robot)
    q = _persona(p)
    monkeypatch.setattr(CC._AZAR, "random", lambda: 0.)
    monkeypatch.setattr(p.sis.apoyos_movilidad, "elegible", lambda q: False)
    _paseo(p, q)
    assert "tobillo" in CC.descripcion(p, q)
    CC.avanzar(p, q, 0)
    CC.avanzar(p, q, 89)
    assert CC.necesita(p, q)
    CC.avanzar(p, q, 1)
    assert not CC.necesita(p, q) and CC.factor_paso(p, q) == 1
    _paseo(p, q)
    assert not CC.necesita(p, q)
    CC.avanzar(p, q, 1440)
    _paseo(p, q)
    assert CC.necesita(p, q)


def test_limitacion_y_apoyos_solo_al_andar(robot, monkeypatch):
    p = _mundo(robot)
    p.cfg["ayudas_movilidad"] = True
    monkeypatch.setattr(CC._AZAR, "random", lambda: .012)
    for apoyo in (None, "baston", "silla_manual", "silla_motor"):
        q = _persona(p)
        C.cuerpo(p, q)["edad_dias"] = 43 * C.ANIO
        assert p.sis.salud_social.enfermar("artritis", q)
        if apoyo:
            p.sis.apoyos_movilidad.estado(q, True).update(activo=apoyo, equipo={apoyo: {"carga": 100}})
        _paseo(p, q)
        assert CC.necesita(p, q) == (apoyo is None)
        if not apoyo:
            assert "caída" in CC.descripcion(p, q)
            assert CC.ayudar(p, q)
            assert "artritis" in p.sis.salud_social.afecciones(q)


def test_estando_quieto_en_transporte_o_en_combate_no_se_tropieza(robot, monkeypatch):
    p = _mundo(robot)
    monkeypatch.setattr(CC._AZAR, "random", lambda: 0.)
    q = _persona(p)
    CC.avanzar(p, q, .1)
    CC.avanzar(p, q, 600)
    assert not CC.necesita(p, q)
    for campo in ("veh", "hostil", "dormido", "muerto", "desaparecido", "id_red"):
        q = _persona(p)
        setattr(q, campo, True)
        _paseo(p, q)
        assert not getattr(q, "caida_cotidiana", None)
    p.cfg["vida_realista"] = False
    q = _persona(p)
    _paseo(p, q)
    assert not getattr(q, "caida_cotidiana", None)


def test_el_riesgo_de_caer_depende_de_la_marcha_no_del_apoyo_mental(robot, monkeypatch):
    p = _mundo(robot)
    p.cfg["discapacidades"] = True
    monkeypatch.setattr(CC._AZAR, "random", lambda: .01)
    for tipo in ("fisica", "mental"):
        q = _persona(p)
        cuerpo = C.cuerpo(p, q)
        cuerpo["edad_dias"] = 25 * C.ANIO
        cuerpo["discapacidad"] = {tipo: {"edad": 0, "nivel": 3}}
        _paseo(p, q)
        assert CC.necesita(p, q) == (tipo == "fisica")
        if tipo == "fisica":
            assert CC.ayudar(p, q)
            assert cuerpo["discapacidad"][tipo]["nivel"] == 3


def test_invencibilidad_solo_compartida_con_el_nucleo(robot, monkeypatch):
    p, q = _preparar(robot)
    p.cfg["vida_realista"] = True
    q.estado = "pasea"
    _poner(p, "invencible")
    monkeypatch.setattr(CC._AZAR, "random", lambda: 0.)
    _paseo(p, q)
    assert not CC.necesita(p, q)
    otro = _persona(p)
    _paseo(p, otro)
    assert CC.necesita(p, otro)


def test_lesion_de_trafico_conserva_su_causa_y_su_plazo(robot, monkeypatch):
    p = _mundo(robot)
    p.cfg["atropellos_realistas"] = True
    q = _persona(p)
    q.salud = 34
    RN.lesionar(p, q, "pierna")
    lesion = q.lesion_npc
    monkeypatch.setattr(CC._AZAR, "random", lambda: 0.)
    _paseo(p, q)
    assert "tráfico" in CC.descripcion(p, q) and q.lesion_npc is lesion
    assert not lesion["responsable"] and not p.j.estrellas
    assert CC.ayudar(p, q) and not CC.necesita(p, q) and q.salud == 34
    RN.lesionar(p, q, "herida")
    p.dia += 2
    assert not CC.necesita(p, q) and not CC.ayudar(p, q)
