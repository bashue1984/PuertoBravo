"""Con la cara tapada nadie te saluda por quien eres y los agentes te piden que te descubras (foro 1582); y el 112 atiende el
atraco del que te acaban de avisar aunque estés lejos (foro 1589)."""
import pytest

from ayudas import al_juego, elegir, partida
from juego import aviso_112, cara_tapada as CT
from juego.entidades import Persona
from test_calle_1556 import _asalto, _tapado


def _pon(p, m):
    m.j.mascaras.tienes, m.j.mascaras.puesta = {"media": 3}, "media"


def _agente_mira(p, m):
    p.cfg["sin_policia"] = False
    _pon(p, m)
    p.personas[:] = [Persona("policia", p.j.x + 4, p.j.y, "Agente")]
    for _ in range(7):
        m._al_tiempo(dt=1)


def test_el_agente_te_pide_la_cara_y_si_te_descubres_te_deja(robot):
    p, m = _tapado(robot)
    _agente_mira(p, m)
    assert robot.app.pila[-1] is not p and p.j.puntos_busqueda == 0
    elegir(robot, "Descubrirte")
    assert m.puesta() is None and p.j.puntos_busqueda == 0 and robot.app.pila[-1] is p


def test_si_no_le_haces_caso_te_buscan(robot):
    p, m = _tapado(robot)
    _agente_mira(p, m)
    elegir(robot, "No hacerle caso")
    robot.frames(2)
    assert p.j.estrellas > 0 and m.puesta()


def test_la_excusa_cuela_o_no(robot):
    p, m = _tapado(robot)
    CT.AJ.n.update(excusa_pct=100, excusa_frio_pct=100)
    try:
        _agente_mira(p, m)
        elegir(robot, "Poner una excusa")
        assert m.puesta() and p.j.puntos_busqueda == 0 and p.sis.cara_tapada.en_tregua()
        for _ in range(7):
            m._al_tiempo(dt=1)
        assert robot.app.pila[-1] is p                           # no te lo piden otra vez a los dos pasos
        p.t += 1000
        CT.AJ.n.update(excusa_pct=0, excusa_frio_pct=0)
        for _ in range(7):
            m._al_tiempo(dt=1)
        elegir(robot, "Poner una excusa")
        textos = [o.texto for o in robot.app.pila[-1].opciones]
        assert "Poner una excusa" not in textos and "Descubrirte la cara" in textos
    finally:
        CT.AJ.n.update(excusa_pct=25, excusa_frio_pct=70)


def test_en_un_control_con_la_cara_tapada_primero_te_la_piden(robot):
    p, m = _tapado(robot)
    p.cfg["sin_policia"] = False
    hecho = []
    c = p.sis.cara_tapada
    assert not c.en_control(lambda: hecho.append(1))             # sin nada puesto, el control de siempre
    _pon(p, m)
    assert c.en_control(lambda: hecho.append(1)) and not hecho
    elegir(robot, "Descubrirte")
    assert hecho == [1] and m.puesta() is None
    _pon(p, m)
    c.en_control(lambda: hecho.append(2))
    elegir(robot, "No hacerle caso")
    robot.frames(2)
    assert hecho == [1] and p.j.estrellas >= 2


def test_el_control_de_las_ventanillas_lo_mira(robot):
    p, m = _tapado(robot)
    p.cfg["sin_policia"] = False
    v = p.crear_vehiculo("sedan", p.j.x, p.j.y, 0, None)
    p._subir(v, False, callar=True)
    v.vel, v.ventanillas = 0.0, True
    _pon(p, m)
    s = p.sis.ventanillas
    from juego import ventanillas as V
    s.control = {"t": 20}
    if not V.bajadas(v):
        v.ventanillas = not v.ventanillas
    s._control_paso(v, 0.1)
    assert "Descubrirte la cara" in [o.texto for o in robot.app.pila[-1].opciones]


@pytest.mark.parametrize("modo", ["normal", "callada", "no"])
def test_con_la_cara_tapada_no_te_reconocen_y_al_descubrirte_si(robot, modo):
    p, m = _tapado(robot, mascaras_gente=modo)
    c = p.sis.cara_tapada
    dichos = []
    p.gr_frase = lambda g: dichos.append(g) or "Hola."
    p.cm_barrio = lambda *a: {"id": "x", "nombre": "El Barrio"}
    p.gr_de_barrio = lambda b: [{"id": "g", "nombre": "los vecinos"}]
    p.gr_opinion = lambda g: 100
    assert not c.no_te_conocen()
    _pon(p, m)
    p.gr_revisar()
    assert bool(dichos) == (modo == "no") and c.no_te_conocen() == (modo != "no")
    m.quitar()
    p.gr_revisar()
    assert dichos                                                # en cuanto se te ve la cara
    _pon(p, m)
    assert bool(c.conocido("Lucía")) == (modo != "no")


@pytest.mark.parametrize("modo,comenta", [("normal", True), ("callada", False), ("no", False)])
def test_la_gente_lo_comenta_segun_la_opcion(robot, modo, comenta):
    p, m = _tapado(robot, mascaras_gente=modo)
    _pon(p, m)
    p.personas[:] = [Persona("civil", p.j.x + 3, p.j.y, "Vecino")]
    c = p.sis.cara_tapada
    c.t = 0.0
    antes = len(robot.dicho())
    c._al_tiempo(dt=0.1)
    assert (len(robot.dicho()) > antes) == comenta and "[" not in robot.dicho()[antes:]


# ====================================================================== el 112
def _asaltan(robot, tuyo=False, ident="asalto_tienda"):
    p = partida(robot, sin_policia=False)
    p.cfg["sucesos"] = True
    p.reloj = 12 * 60
    s = _asalto(p, ident)
    if tuyo:
        for l in p.sis.asaltos.cerca(s):
            p.j.propiedades.append(l.id)
    p.nar_bloquea = lambda: False
    p.sucesos_posibles = lambda: [s]
    p.t_evento = 0
    p._eventos(0.1)
    ev = p.evento
    a = p.sis.aviso_112
    x, y = a.centro(ev)
    p.j.x, p.j.y = p.mundo.punto_libre(x + 130, y)               # lejos: antes, el 112 decía que no pasaba nada
    return p, ev, a


@pytest.mark.parametrize("tuyo", [False, True])
def test_el_112_manda_una_patrulla_al_sitio_del_asalto(robot, tuyo):
    p, ev, a = _asaltan(robot, tuyo)
    assert ("¡Es tuyo!" in robot.dicho()) == tuyo
    p.llamar_112()
    d = robot.dicho()
    assert "Una patrulla va para allá" in d and p.sis.asaltos.lugar.nombre in d and ("y es tuyo" in d) == tuyo
    v = ev["patrulla_112"]
    assert v.auxilio_xy == pytest.approx(a.centro(ev), abs=3) and p.auxilio_destino(v) == v.auxilio_xy and ev["t"] > 60
    dinero = p.j.dinero
    p.llamar_112()
    assert "otra vez" in robot.dicho()
    v.x, v.y = v.auxilio_xy                                      # llegan
    p._eventos(0.1)
    assert p.evento is None and p.j.dinero == dinero and "112" in robot.dicho()[-200:]
    assert v.auxilio is None and v.auxilio_xy is None and not any(q.tipo == "enemigo" for q in p.personas)


def test_si_estas_delante_se_ve_lo_que_pasa(robot):
    p, ev, a = _asaltan(robot)
    p.llamar_112()
    v = ev["patrulla_112"]
    v.x, v.y = v.auxilio_xy
    p.j.x, p.j.y = a.centro(ev)
    p._eventos(0.1)
    assert p.evento is ev


def test_si_la_patrulla_no_llega_se_resuelve_igual_al_cumplirse_el_plazo(robot):
    p, ev, a = _asaltan(robot)
    p.llamar_112()
    p.quitar_vehiculo(ev["patrulla_112"])
    p._eventos(0.1)
    assert p.evento is ev
    p.t = ev["hasta_112"] + 1
    p._eventos(0.1)
    assert p.evento is None


def test_sin_policia_y_sin_nada_que_contar(robot):
    p, ev, a = _asaltan(robot)
    p.cfg["sin_policia"] = True
    p.llamar_112()
    assert "no hay policía" in robot.dicho() and "patrulla_112" not in ev
    p.cfg["sin_policia"] = False
    ev["t"] = 0
    p._eventos(0.1)
    assert p.evento is None
    p.llamar_112()
    assert any(f in robot.dicho() for f in aviso_112.AJ.lista("frases_nota"))
    n = len(robot.dicho())
    p.llamar_112()
    assert "Toman nota" not in robot.dicho()[n:]
    al_juego(robot)
