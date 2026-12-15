"""La mediación usa el mapa, las puertas, las horas y el inventario de la partida real."""
import json

import pytest

from juego import cabildos as C, conflictos_barrios as B, reloj_epocas as RE
from juego.entidades import Persona
from pruebas.test_184_epocas import _a_new_calder, _a_puerto_bravo
from pruebas.test_agenda_municipal import elegir
from pruebas.test_cabildos import hacer
from pruebas.test_comunidades import entrar, fila
from pruebas.test_reloj_epocas import base


def preparar(robot, pasado=False):
    p = base(robot, politica_municipal="efectos", vida_comunidades=True, horarios="nada",
             permitir_trucos=False, vida_iglesias=True)
    if pasado:
        _a_new_calder(p)
        p.app.pila[:] = [p]
        p.reloj = 600.
    hacer(p, "abrir")
    d = C.consultar(p)
    sedes = list(B.puestos(p, d))
    assert len(sedes) == len({b["id"] for _, b, _, _ in sedes}) == 3
    assert any(l.get("sede_comunitaria") for _, _, l, _ in sedes)
    assert any(not l.get("sede_comunitaria") for _, _, l, _ in sedes)
    return p, d


def visitar(p, b):
    p.app.pila[:] = [p]
    p.salir_interior(silencio=True)
    l = entrar(p, b["lugar"])
    fila(p, "Red vecinal de ")
    return l


@pytest.mark.parametrize("pasado", [False, True])
def test_rutas_turnos_y_pacto_incluso_durante_la_guerra(robot, pasado):
    p, d = preparar(robot, pasado)
    primero, segundo, tercero = d["barrios"]
    for a in ("a", "b"):
        hacer(p, a)
    RE.avanzar(p, 1440)
    C.menu(p)
    assert d["guerra"] and d["alcance"] == 2
    antes = p.pos()
    l = p.lugares[primero["lugar"]]
    elegir(robot, "Ruta vecinal.")
    assert p.gps["dest"] == (l.x, l.y) and p.pos() == antes
    assert not d["ayuda"] and not C.resolver(p, C.ficha(p), "pacto")
    visitar(p, primero)
    otro = fila(p, "Dirigir la audiencia").accion
    t = RE.transcurrido(p)
    repetir = elegir(robot, "Organizar el reparto vecinal")
    repetir()
    otro()
    assert RE.transcurrido(p) == pytest.approx(t + 60)
    assert d["ayuda"] and primero["turno"] == "reparto"
    assert not C.resolver(p, C.ficha(p), "pacto")
    visitar(p, segundo)
    elegir(robot, "Dirigir la audiencia vecinal")
    assert segundo["turno"] == "acta" and RE.transcurrido(p) == pytest.approx(t + 120)
    assert ("enfermera" if pasado else "camas") in d["cronica"][-1]
    p.app.pila[:] = [p]
    C.menu(p)
    firmar = elegir(robot, "Firmar el pacto entre barrios")
    firmar()
    assert not d["activa"] and d["paz"] == d["pactos"] == 1
    assert d["tregua"] and d["pacto"] and all(b["abierto"] for b in d["barrios"])
    assert not tercero["turno"]
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = robot.p
    assert C.consultar(q) == d and len(list(B.puestos(q, d))) == 3
    if pasado:
        _a_puerto_bravo(q)
        assert not C.consultar(q)
        hacer(q, "abrir")
        for a in ("a", "b", "paz"):
            hacer(q, a)
        assert not C.consultar(q)["ayuda"]


def test_avance_tregua_y_cambio_de_epoca(robot):
    p, d = preparar(robot)
    RE.avanzar(p, 1440)
    p.eventos.emitir("hora", hora=10)
    p.eventos.emitir("hora", hora=10)
    assert d["alcance"] == 2 and d["guerras"] == 1
    assert len(d["cronica"]) == 2 and p.lugares[d["barrios"][1]["lugar"]].nombre in d["cronica"][-1]
    _a_new_calder(p)
    RE.avanzar(p, 5000)
    C.actualizar(p)
    assert d["activa"] and d["alcance"] == 2
    _a_puerto_bravo(p)
    d = C.consultar(p)
    hacer(p, "ayuda")
    hacer(p, "tregua")
    RE.avanzar(p, 2880)
    C.actualizar(p)
    assert d["activa"] and d["alcance"] == 2
    RE.avanzar(p, 1440)
    C.actualizar(p)
    assert d["resultado"] == "aplazada" and d["alcance"] == 2


def test_reabrir_tras_el_plazo_comida_unica_y_cierre(robot):
    p, d = preparar(robot)
    for alcance in (2, 3, 3):
        RE.avanzar(p, 1440)
        C.actualizar(p)
        assert d["alcance"] == alcance
    b = d["barrios"][-1]
    assert not b["abierto"] and not d["activa"]
    l = visitar(p, b)
    repetir = elegir(robot, "Reabrir el comedor vecinal")
    assert b["abierto"]
    t = RE.transcurrido(p)
    repetir()
    assert t == RE.transcurrido(p)
    p.cfg["vida_realista"] = True
    p.j.hambre = p.j.sed = 85.
    dinero = p.j.dinero
    servir = elegir(robot, "Comida solidaria gratis")
    valores = p.j.hambre, p.j.sed
    assert b["comida"] and max(valores) < 85.
    servir()
    assert (p.j.hambre, p.j.sed) == valores and p.j.dinero == dinero
    RE.avanzar(p, 1440)
    assert not C.resolver(p, C.ficha(p), ("ruta", l))
    assert not p.sis.cabildos.opciones_lugar(l, p.app.pila[-1])
    hacer(p, "abrir")
    assert not any(b["comida"] or b["abierto"] for b in d["barrios"])


def test_una_hora_real_incluso_si_la_protesta_avanza(robot, monkeypatch):
    p, d = preparar(robot)
    b = d["barrios"][0]
    RE.avanzar(p, 1410)
    visitar(p, b)
    with monkeypatch.context() as parche:
        parche.setattr(p, "pasar_horas", lambda h: None)
        elegir(robot, "Organizar el reparto vecinal")
    assert not b["turno"] and not d["ayuda"] and len(d["cronica"]) == 1
    elegir(robot, "Organizar el reparto vecinal")
    assert b["turno"] == "reparto" and d["guerra"] and d["alcance"] == 2


def test_domicilio_remoto_y_opciones_obsoletas_no_acreditan_turnos(robot):
    p, d = preparar(robot)
    b = d["barrios"][0]
    l = visitar(p, b)
    t = RE.transcurrido(p)
    vieja = fila(p, "Organizar el reparto vecinal").accion
    assert not any(o.texto.startswith("Dirigir la audiencia") for o in p.app.pila[-1].opciones)
    p.j.x, p.j.y = l.x + 100, l.y
    vieja()
    assert not p.sis.cabildos.opciones_lugar(l, p.app.pila[-1])
    p.j.x = l.x
    p.cfg["politica_municipal"] = "noticias"
    vieja()
    assert not p.sis.cabildos.opciones_lugar(l, p.app.pila[-1])
    p.cfg["politica_municipal"] = "efectos"
    hacer(p, "a")
    vieja()
    assert RE.transcurrido(p) == t and not d["ayuda"] and not b["turno"]


def test_la_cocina_solo_reparte_entre_vecinos_vivos_del_barrio(robot):
    p, d = preparar(robot)
    (_, b, l, _), (_, _, lejos, _), _ = B.puestos(p, d)
    vecino, muerto, otro = [Persona("civil", q.x, q.y) for q in (l, l, lejos)]
    muerto.muerto = True
    dentro = Persona("civil", l.x, l.y)
    dentro.necesidades_mapa, dentro.necesidades_lugar = l.mapa, l.id
    p.personas[:] = [vecino, muerto, otro, dentro]
    for q in p.personas:
        q.hambre = q.sed = 80.
    assert B._repartir(p, b["id"]) == 0
    p.cfg["vida_realista"] = True
    assert B._repartir(p, b["id"]) == 1
    assert max(vecino.hambre, vecino.sed) < 80.
    assert muerto.hambre == otro.hambre == muerto.sed == otro.sed == 80.
    assert dentro.hambre == dentro.sed == 80.


def test_migrar_el_expediente_activo_sin_reiniciar_su_plazo(robot):
    p, d = preparar(robot)
    hacer(p, "a")
    revision, limite = d["revision"], d["vence"]
    for k in ("alcance", "barrios", "pacto"):
        del d[k]
    C.actualizar(p)
    assert d["revision"] == revision and d["vence"] == limite and d["escuchados"] == ["a"]
    assert len(d["barrios"]) == 3
    hacer(p, "voto_a")
    assert not d["barrios"][0]["abierto"]
    assert len(B.rutas(p, d, None, False)) == 1
