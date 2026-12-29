"""La cita no vende el negocio. Solo una oferta libre confirmada puede cambiar el título."""
import pygame
import pytest

from juego import citas_propietario as CP, ciclo_vida as C, menus_lugar as ML, oferta_propietario as OP
from pruebas.ayudas import elegir
from pruebas.test_servicios_calle import _interes


def preparar(robot, *, social=False, regalo=False):
    p, q = _interes(robot)
    l = next(x for x in p.mundo.lugares.values() if x.tipo == "negocio" and x.id not in p.j.propiedades)
    p.j.x, p.j.y = q.x, q.y = l.x, l.y
    if social:
        p.personas.remove(q)
        pid = "lucia"
        p.relacion(pid)["afinidad"] = 80
        p.acompanante = {"pid": pid, "nombre": "Lucía", "x": l.x, "y": l.y}
        titulo = {"social_id": pid}
    else:
        titulo = {"vida_id": C.cuerpo(p, q)["id"]}
    if regalo:
        p.j.cesiones.setdefault("cedidos", {})[l.id] = {"tipo": "sueno", "a": "Lucía", "pid": pid, "era": "comprado"}
    else:
        p.j.trucos.setdefault("vida", {})["Titular"] = {"negocio": l.id, "dinero": 21, "titular_negocio": titulo}
    ML._negocio(p, l)
    m = p.app.pila[-1]
    ML._ampliar_edificio(p, l, m)
    return p, q, l, m


def opcion(m, inicio):
    return next(o for o in m.opciones if o.texto.startswith(inicio))


@pytest.mark.parametrize("regalo", [False, True])
def test_cita_normal_y_cesion_separada_sin_cobrar(robot, monkeypatch, regalo):
    p, q, l, m = preparar(robot, social=True, regalo=regalo)
    monkeypatch.setattr(CP, "random", lambda: 0.)
    saldo = p.j.dinero
    assert opcion(m, "Vida social").ayuda
    opcion(m, "Proponer una cita a").accion()
    assert p.j.relaciones["lucia"]["afinidad"] > 80 and l.id not in p.j.propiedades
    aviso = p.app.pila[-1]
    assert aviso is not m and aviso.opciones[0].texto == "No" and l.nombre in aviso.titulo
    aceptar = opcion(aviso, "Sí").accion
    aceptar()
    aceptar()
    assert p.j.propiedades.count(l.id) == 1 and p.j.dinero == saldo
    assert p.j.empresa[l.id]["encargado"] and OP.titular(p, l) is None


def test_cita_privada_sin_regalo_y_una_por_dia(robot, monkeypatch):
    p, q, l, m = preparar(robot, social=True)
    monkeypatch.setattr(CP, "random", lambda: 1.)
    invitar = opcion(m, "Proponer un encuentro privado").accion
    invitar()
    afinidad = p.j.relaciones["lucia"]["afinidad"]
    assert afinidad > 80 and p.app.pila[-1] is m and l.id not in p.j.propiedades
    invitar()
    assert p.j.relaciones["lucia"]["afinidad"] == afinidad and l.id not in p.j.propiedades


@pytest.mark.parametrize("respuesta", ["No", "Escape", "otro", "rechazo", "segundo"])
def test_no_aceptar_un_regalo_ni_confirmar_una_oferta_caducada(robot, monkeypatch, respuesta):
    p, q, l, m = preparar(robot)
    monkeypatch.setattr(CP, "random", lambda: 0.)
    opcion(m, "Proponer un encuentro privado").accion()
    aviso = p.app.pila[-1]
    assert aviso is not m and l.nombre in aviso.titulo
    aceptar = opcion(aviso, "Sí").accion
    if respuesta == "No":
        elegir(robot, "No")
    elif respuesta == "Escape":
        robot.tecla(pygame.K_ESCAPE)
    elif respuesta == "otro":
        OP.titular(p, l)[1]["titular_negocio"]["vida_id"] = "otra"
    elif respuesta == "rechazo":
        q.ficha["interes"] = False
    else:
        p.j.trucos["vida"]["Segundo"] = dict(OP.titular(p, l)[1], negocio="bar_puerto")
    aceptar()
    assert l.id not in p.j.propiedades and OP.titular(p, l)[1]["dinero"] == 21


def test_contacto_real_tiene_una_sola_ficha(robot):
    p, q, l, m = preparar(robot)
    opcion(m, "Seguir en contacto").accion()
    pid = q.ficha["contacto_id"]
    assert p.persona_social(pid) and C.cuerpo(p, q)["id"] == OP.titular(p, l)[1]["titular_negocio"]["vida_id"]
    opcion(m, "Vida social").accion()
    assert p.app.pila[-1] is not m and p.persona_social(pid)["nombre"] in p.app.pila[-1].titulo


def test_se_revisan_los_limites_antes_de_cada_aceptacion(robot, monkeypatch):
    p, q, l, m = preparar(robot)
    invitar = opcion(m, "Proponer un encuentro privado").accion
    antes = dict(q.ficha)
    for datos, campo, valor in (
            (q.ficha, "edad", 17), (C.cuerpo(p), "edad_dias", 1200), (C.cuerpo(p, q), "edad_dias", 1200),
            (q.ficha, "calabazas", True), (q.ficha, "interes", False), (q.ficha, "le_atraen", ""),
            (q.__dict__, "rehen", True), (q.__dict__, "_familia_id", "familiar"), (q.__dict__, "hostil", True),
            (q.__dict__, "dormido", True), (q.__dict__, "x", q.x + 10), (p.j.contrato, "sucesion_lugar", l.id)):
        with monkeypatch.context() as cambio:
            cambio.setitem(datos, campo, valor)
            assert not CP.opciones(p, l, m), campo
            invitar()
        assert q.ficha == antes and l.id not in p.j.propiedades
    monkeypatch.setattr(p, "nivel_deterioro", lambda: 3)
    invitar()
    assert not CP.opciones(p, l, m) and q.ficha == antes and p.app.pila[-1] is m


def test_limites_del_contacto_social_sin_actor_en_la_calle(robot, monkeypatch):
    p, q, l, m = preparar(robot, social=True)
    r = p.relacion("lucia")
    invitar = opcion(m, "Proponer una cita a").accion
    for campo, valor in (("sep", True), ("planton", p.dia), ("calabazas", True), ("interes", False),
                         ("disponible", False), ("afinidad", 5)):
        with monkeypatch.context() as cambio:
            cambio.setitem(r, campo, valor)
            assert not CP.opciones(p, l, m)
            invitar()
            assert "cita_titular" not in r["hoy"]
    p.acompanante = None
    invitar()
    assert r["afinidad"] == 80 and l.id not in p.j.propiedades


def test_cita_con_propietario_residente_y_otra_propiedad_comercial(robot, monkeypatch):
    p, q, l, m = preparar(robot)
    p.j.trucos["vida"].clear()
    otro = next(x.id for x in p.mundo.lugares.values() if x.tipo == "negocio" and x is not l)
    r = dict(cuerpo=C.cuerpo(p, q), propiedades=[l.id, otro], nombre=q.nombre)
    p.j.ciclo_vida.setdefault("residentes", {})["vecino"] = r
    m.refrescar(False)
    monkeypatch.setattr(CP, "random", lambda: 0.)
    opcion(m, "Proponer una cita a").accion()
    assert q.ficha["hoy"]["cita_titular"] == p.dia and p.app.pila[-1] is m
    assert r["propiedades"] == [l.id, otro] and l.id not in p.j.propiedades
