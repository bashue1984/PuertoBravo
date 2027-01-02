"""Dos miembros del núcleo pueden entrenar a su aire sin apropiarse del asalto del jugador."""
import copy

from juego import ciclo_vida as C, entrenamiento_nucleo as EN, estres_personas as EP, nucleo_estado as NE
from pruebas.test_nucleo_leal import miembro, partida, persona


def _calle(robot):
    p = partida(robot)
    p.personas.clear()
    p.vehiculos.clear()
    p.j.x, p.j.y = 100., 90.
    a, b = miembro(p, nombre="Rosa"), miembro(p, nombre="Juan")
    a.x, b.x = 107., 108.
    a.estado = b.estado = "quieto"
    return p, a, b, p.sis.nucleo


def test_entrenan_por_iniciativa_propia_con_un_solo_aviso(robot, monkeypatch):
    p, a, b, n = _calle(robot)
    for q in (a, b):
        EP.estado(p, q).update(animo=40, estres=60)
    p.objetivo = persona(p, nombre="Una amiga")
    seleccion = p.objetivo
    def datos():
        return [(q.salud, q.dinero, copy.deepcopy(q.tr_bolsillo)) for q in (a, b)] + [p.j.salud, p.j.dinero, p.j.estrellas]
    antes = datos()
    avisos = []
    monkeypatch.setattr(p, "decir", lambda *a, **kw: avisos.append((a, kw)))
    assert EN.paso(p, 7.) is None and not getattr(n, "asalto_pares", None)
    p.actualizar_personas(1.)
    r = n.asalto_pares
    assert r.pareja == (a, b) and not getattr(n, "asalto", None)
    EN.paso(p, 0.)
    assert r.puntos == [100, 100]
    EN.paso(p, .25)
    assert r.puntos == [100, 75]
    EN.paso(p, .25)
    assert r.puntos == [75, 75] and not avisos
    EN.paso(p, 1.25)
    assert r.puntos == [25, 0] and n.asalto_pares is None
    assert len(avisos) == 1 and avisos[0][1].get("prioridad") == "secundario"
    assert all(q.nombre in avisos[0][0][0] and EP.estado(p, q)["animo"] > 40
               and not q.hostil and not q.muerto for q in (a, b))
    assert p.objetivo is seleccion and datos() == antes
    assert not p.explosiones and not getattr(n, "asalto", None)
    EN.paso(p, 89.)
    assert not n.asalto_pares and len(avisos) == 1
    EN.paso(p, 1.)
    assert n.asalto_pares.pareja == (b, a)


def test_no_interrumpen_a_quien_espera_un_encuentro_o_un_asalto(robot, monkeypatch):
    p, a, b, n = _calle(robot)
    p.j.quedadas = [{"vida_id": NE.identidad(p, a), "con": "c:1", "estado": "pendiente"}]
    EN.paso(p, 10.)
    assert not n.asalto_pares
    p.j.quedadas.clear()
    n.reto = object()
    with monkeypatch.context() as mp:
        mp.setattr(EN.reto_distancia, "paso", lambda *_: None)
        EN.paso(p, 10.)
        assert not n.asalto_pares
    n.reto = None
    EN.paso(p, 8.)
    assert n.asalto_pares
    assert EN.golpe(p, p.j, a, 25, "punos")
    actual = n.asalto
    assert EN.paso(p, .08) is a
    assert n.asalto is actual and actual.puntos == [65, 75] and not n.asalto_pares


def test_solo_dos_adultos_disponibles_y_presentes(robot, monkeypatch):
    p, a, b, n = _calle(robot)
    for obj, campo, valor in ((a, "hostil", True), (b, "servicio", True), (b, "mapa", "otra"),
                             (b, "veh", True), (b, "dormido", True), (a, "de_mision", True),
                             (a, "activo", False), (a, "x", 99.), (a, "alt", 6.), (b, "salud", 0.),
                             (a, "estado", "sigue"), (p, "en_servidor", True)):
        with monkeypatch.context() as mp:
            mp.setattr(obj, campo, valor, raising=False)
            EN.paso(p, 8.)
            assert not n.asalto_pares, campo
    for d, clave, valor in ((a.ficha, "acepta_entrenar", False), (b.ficha, "ofendido", True),
                            (b.ciclo_vida, "edad_dias", 12 * C.ANIO), (p.cfg.v, "pacifismo", True),
                            (p.cfg.v, "entrenamiento_nucleo", False)):
        with monkeypatch.context() as mp:
            mp.setitem(d, clave, valor)
            EN.paso(p, 8.)
            assert not n.asalto_pares, clave
    with monkeypatch.context() as mp:
        mp.setattr(EN.J, "linea_visible", lambda *_: False)
        EN.paso(p, 8.)
        assert not n.asalto_pares
    copia = copy.copy(a)
    p.personas.append(copia)
    EN.paso(p, 8.)
    assert not n.asalto_pares
    p.personas.remove(copia)
    EN.paso(p, 8.)
    assert n.asalto_pares
    p.personas.remove(b)
    miembro(p, nombre=b.nombre)
    EN.paso(p, 1.)
    assert not n.asalto_pares


def test_cambio_de_decision_o_peligro_termina_sin_sustituto(robot):
    p, a, b, n = _calle(robot)
    EN.paso(p, 8.)
    r = n.asalto_pares
    b.ficha["acepta_entrenar"] = False
    EN.paso(p, .25)
    assert not n.asalto_pares and r.puntos == [100, 100]
    b.ficha["acepta_entrenar"] = True
    EN.paso(p, 8.)
    assert n.asalto_pares
    p.vc_fuegos.append(dict(x=b.x, y=b.y))
    EN.paso(p, .25)
    assert not n.asalto_pares
    p.vc_fuegos.clear()
