"""La telepatía cuida a personas reales, sin premios repetidos ni traslados."""
import json

import pygame
import pytest

from juego import auxilio_nucleo, ayuda_bano, ciclo_vida as C, crisis_cotidianas, cuidados_nucleo as CN
from juego import estres_personas as EP, familia_cuidados as FC, nucleo_estado as NE
from juego import necesidades_npc as N, sistemas, telepatia_nucleo as T
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_boda_familiar import _familia
from pruebas.test_ayuda_bano import _calle, _pedir
from pruebas.test_nucleo_banda_cuerpo import preparado, actuales
from pruebas.test_nucleo_leal import miembro, partida, persona


CUIDAR = "Cuidar de todo el núcleo"


@pytest.mark.parametrize("tipo", ["grito", "fragmentos", "espiritu"])
def test_una_pulsacion_incluso_con_bienestar_al_maximo(robot, tipo):
    p = partida(robot, estres="normal")
    p.cfg["crisis_cotidianas"] = p.cfg["influencias_hostiles"] = p.cfg["discapacidades"] = True
    q = miembro(p, nombre="Pilar")
    otra = persona(p, nombre=q.nombre)
    vida = C.cuerpo(p, q)
    vida["discapacidad"] = {"fisica": {"nivel": 2}, "mental": {"nivel": 2}}
    vida["cuidados_personales"] = {"bienestar": 100., "educacion": 36., "dias": {"jugar": p.dia}}
    for quien in (q, otra):
        quien.crisis_cotidiana = {"tipo": tipo, "minutos": 1.}
        quien.caida_cotidiana = {"tipo": "caida", "resta": 90., "espera": 1440.}
        quien.hambre, quien.sed, quien.suciedad, quien.sueno = 91, 87, 95, 85
        EP.estado(p, quien)["estres"] = 96.
        quien.salud = 5.
    reloj = p.dia, p.reloj
    assert any(r.persona is q for r in ayuda_bano.peticiones(p))
    p.sis.nucleo.estado()["recibir_ayuda"] = False
    p.sis.nucleo.menu()
    assert _textos(robot).count(CUIDAR) == 1
    _elegir(robot, CUIDAR)
    assert not crisis_cotidianas.tipo(p, q) and q.crisis_cotidiana["descanso"] > 0
    assert (q.sed, q.sueno, q.hambre, q.suciedad) == (0., 0., 0., 0.)
    assert q.caida_cotidiana["resta"] == 0 and q.salud >= N.salud_referencia(p, q)
    assert not EP.estado(p, q)["estres"]
    assert not any(r.persona is q for r in ayuda_bano.peticiones(p))
    assert otra.salud == 5 and otra.hambre == 91 and otra.crisis_cotidiana["tipo"] == tipo
    assert EP.estado(p, otra)["estres"] == 96
    assert vida["cuidados_personales"] == {"bienestar": 100., "educacion": 36., "dias": {"jugar": p.dia}}
    assert CN.cuidar(p) == (1, 0)
    assert (p.dia, p.reloj) == reloj


def test_familiar_y_contacto_ausente_llegan_al_maximo_sin_copias(robot):
    p, _, familia = _familia(robot)
    f = familia[0]
    f["confianza"] = 100
    if not NE.miembro(p, f):
        assert p.sis.nucleo.agregar_familiar(f["id"])
    q = miembro(p, nombre="Luz")
    m = NE.ficha(p, q)
    p.personas.remove(q)
    m["vida"]["estres_social"] = {"estres": 89}
    m["vida"]["hambre"] = 87
    antes = list(p.personas)
    total = len(NE.vivos(p))
    assert CN.cuidar(p)[0] == total
    assert p.personas == antes
    assert FC.bienestar(f) == f["bienestar"] == f["cuerpo"]["cuidados_personales"]["bienestar"] == 100.
    assert m["vida"]["estres_social"]["estres"] == m["vida"]["hambre"] == 0.
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    nuevo = p.app.partida
    assert FC.bienestar(C.estado(nuevo)["familia"][f["id"]]) == 100.
    assert NE.miembros(nuevo)[m["id"]]["vida"]["cuidados_personales"]["bienestar"] == 100.


def test_noqueado_y_avisos_pendientes(robot):
    p, _, q = preparado(robot)
    q.salud, q.noqueado = 0., 20.
    sis = p.sis.nucleo
    sis._proxima_voz_mental = p._t_audio + 40
    T.paso(p)
    assert any("Necesito ayuda" in a[0] for a in sis._avisos_mentales)
    T.alarma(p, "otra", (2, 3))
    CN.cuidar(p)
    assert q.salud > 15 and not q.noqueado
    assert all("Necesito ayuda" not in a[0] for a in sis._avisos_mentales)
    assert any(a[1] for a in sis._avisos_mentales)


def test_apoyo_de_un_aliado_ausente_sin_traerlo_de_vuelta(robot):
    p, _, q = preparado(robot)
    m = NE.ficha(p, q)
    q.crisis_cotidiana = {"tipo": "fragmentos", "minutos": 2}
    q.sed, q.salud = 96, 3
    sistemas.despedir(p)
    assert CN.cuidar(p)[1] >= 1
    assert not actuales(p, m["cuerpo"])
    _, fila = auxilio_nucleo._destino(p, m)
    assert fila["salud"] > 3 and fila["cuerpo"]["sed"] == 0
    assert fila["cuerpo"]["crisis_cotidiana"]["descanso"] > 0
    assert m["vida"]["cuidados_personales"]["bienestar"] == 100.


def test_callback_antiguo_y_persona_fallecida_no_reciben_ayuda(robot):
    p = partida(robot)
    q = miembro(p)
    muerto = miembro(p, nombre="Otro")
    muerto.muerto = True
    m = NE.ficha(p, muerto)
    p.sis.nucleo.menu()
    op = next(o for o in p.app.pila[-1].opciones if o.texto == CUIDAR)
    robot.tecla(pygame.K_ESCAPE)
    op.accion()
    assert "cuidados_personales" not in NE.ficha(p, q)["vida"]
    assert CN.cuidar(p)[0] == 1
    assert "cuidados_personales" not in m["vida"]


def test_angustia_silenciosa_solo_fuera_del_nucleo(robot, monkeypatch):
    p = _calle(robot)
    p.cfg["avisos_ayuda"] = p.cfg["crisis_cotidianas"] = True
    q = _pedir(p, "Inés", 0)
    amiga = miembro(p, nombre="Luz")
    notas = []
    monkeypatch.setattr(p, "decir", lambda texto, *args, **kw: notas.append(texto))
    monkeypatch.setattr(crisis_cotidianas._AZAR, "randrange", lambda n: 0)
    assert crisis_cotidianas.iniciar(p, q, "fragmentos", espontaneo=True)
    q.crisis_cotidiana["preferencia"] = "apoyo"
    assert crisis_cotidianas.en_silencio(p, q)
    ayuda_bano.avisar(p)
    assert any("en silencio" in t for t in notas)
    assert not any("pide ayuda" in t for t in notas)
    assert crisis_cotidianas.iniciar(p, amiga, "grito", espontaneo=True)
    assert not crisis_cotidianas.en_silencio(p, amiga)
    CN.cuidar(p)
    assert not crisis_cotidianas.tipo(p, amiga) and crisis_cotidianas.tipo(p, q) == "fragmentos"
    robot.tecla(pygame.K_i)
    _elegir(robot, "Peticiones de ayuda")
    assert any(t.startswith("Inés") and "No ha pedido ayuda" in t for t in _textos(robot))
    _elegir(robot, "Inés")
    assert not crisis_cotidianas.tipo(p, q) and not q.hostil


@pytest.mark.parametrize("preferencia", ["espacio", "compania"])
@pytest.mark.parametrize("grupo", [False, True])
def test_reserva_no_impone_atencion_ni_repite_oferta(robot, preferencia, grupo):
    p = _calle(robot)
    p.cfg["crisis_cotidianas"], p.cfg["estres"] = True, "normal"
    q = _pedir(p, "Sol", 0)
    otro = _pedir(p, "Pablo", 89)
    EP.estado(p, q)["estres"] = 90
    q.crisis_cotidiana = dict(tipo="grito", en_silencio=True, preferencia=preferencia, minutos=0.)
    robot.tecla(pygame.K_i)
    _elegir(robot, "Peticiones de ayuda")
    assert not any("Estrella por Sol" in t for t in _textos(robot))
    _elegir(robot, "Ayudar a todos" if grupo else "Sol")
    assert q.crisis_cotidiana["ofrecido"]
    assert not any(t.startswith("Sol") for t in _textos(robot))
    assert not crisis_cotidianas.rezar(p, q)
    assert (otro.ganas_bano == 0.) is grupo
    if preferencia == "espacio":
        assert EP.estado(p, q)["estres"] == 90
        assert not q.crisis_cotidiana.get("acompanada")
    else:
        assert EP.estado(p, q)["estres"] < 90 and q.crisis_cotidiana["acompanada"]
    crisis_cotidianas.pasar(p, [q], 30.)
    assert q.crisis_cotidiana["via"] == ("pausa" if preferencia == "espacio" else "compania")
