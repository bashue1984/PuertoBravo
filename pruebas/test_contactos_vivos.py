"""Las bajas se comprueban al abrir las listas y de nuevo al actuar."""
import copy

import pytest

from juego import ciclo_vida as C, contactos_vivos as CV, encuentros as E
from juego import espectaculos as ES, familia_origen as O, menus_charla as MC
from juego import menus_estadio as ME, nucleo_espiritu as NS, ocio
from pruebas.test_infancia_integracion import nueva
from pruebas.test_infancia_familia_adulta import terminar_familia


def adulto(robot):
    p = nueva(robot)
    terminar_familia(p)
    return p, {f["parentesco"]: f for f in O.registros(p)}


def numero(p, f):
    return next(k for k in p.j.conocidos if k.get("familia_id") == f["id"])


def taquilla(p):
    local = next(l for l in p.lugares.values() if l.tipo == "cine")
    funcion = {"titulo": "Prueba", "genero": "comedia", "precio": 12, "quien": ""}
    return ES.taquilla(p, local, p.dia * 1440 + p.reloj + 120, funcion)


@pytest.mark.parametrize("rol,clave,cuerpo", [
    ("madre", "muerto", True), ("padre", "muerto", False), ("tutora", "desaparecido", True),
])
def test_sin_numero_activo_visita_ni_entrada_para_una_baja(robot, rol, clave, cuerpo):
    p, familia = adulto(robot)
    f = familia[rol]
    k = numero(p, f)
    (f["cuerpo"] if cuerpo else f)[clave] = True
    hogar = f["hogar_familiar"]
    MC.conocidos(p)
    assert not any(k["nombre"] in o.texto for o in p.app.pila[-1].opciones)
    assert not any(k["nombre"] in o.texto for o in taquilla(p).opciones)
    assert not any(o.texto.startswith(k["nombre"] + ":")
                   for o in O.opciones_hogar(p, p.lugares[hogar], None))
    assert k not in CV.conocidos(p) and k not in ocio.amigos(p)
    assert not any(v[2] is k for v in p.vs_gente())
    assert not any(v[3] is k for v in p.sis.muelle._autores())
    assert not any(c.get("ficha") is k for c in ME._candidatos(p))
    assert all(numero(p, v) in CV.conocidos(p) for v in familia.values() if v is not f)
    assert numero(p, f) is k and f["hogar_familiar"] == hogar


def test_fallecimiento_en_infancia_no_crea_numero_al_crecer(robot):
    p = nueva(robot)
    f = next(f for f in O.registros(p) if f["parentesco"] == "padre")
    f["muerto"] = f["cuerpo"]["muerto"] = True
    terminar_familia(p)
    assert not any(k.get("familia_id") == f["id"] for k in p.j.conocidos)
    assert C.estado(p)["familia"][f["id"]] is f and f.get("hogar_familiar")


def test_taquilla_abierta_no_cobra_tras_la_baja_y_sobrevive_el_historial(robot, monkeypatch):
    p, familia = adulto(robot)
    f = familia["tutora"]
    k = numero(p, f)
    p.j.dinero = 500
    monkeypatch.setitem(ES.AJ.n, "viene_pct", 100)
    m = taquilla(p)
    comprar = next(o.accion for o in m.opciones if k["nombre"] in o.texto)
    assert C.cerrar_cuerpo(p, f["cuerpo"])
    antes = p.j.dinero, p.reloj, p.j.stats.get("entradas_espectaculo"), k["ultimo"]
    comprar()
    assert p.app.pila[-1] is m
    assert antes == (p.j.dinero, p.reloj, p.j.stats.get("entradas_espectaculo"), k["ultimo"])
    p.app.cerrar(m)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = p.app.partida
    assert numero(q, f) not in CV.conocidos(q)
    assert not any(k["nombre"] in o.texto for o in taquilla(q).opciones)


def test_baja_durante_espera_no_reaparece_en_la_sala(robot, monkeypatch):
    p, familia = adulto(robot)
    f = familia["madre"]
    k = numero(p, f)
    p.j.dinero = 500
    monkeypatch.setitem(ES.AJ.n, "viene_pct", 100)
    sala = []
    monkeypatch.setattr(ES, "funcion", lambda p, l, pelicula, asistentes: sala.append(asistentes))
    monkeypatch.setattr(p, "pasar_horas", lambda h: C.cerrar_cuerpo(p, f["cuerpo"]))
    m = taquilla(p)
    next(o.accion for o in m.opciones if k["nombre"] in o.texto)()
    assert sala == [[]] and p.j.stats["entradas_espectaculo"] == 2


def test_un_espiritu_real_conserva_su_numero_pero_una_marca_suelta_no(robot):
    p, familia = adulto(robot)
    f = familia["madre"]
    k = numero(p, f)
    f["confianza"] = 100
    assert p.sis.nucleo.agregar_familiar(f["id"])
    assert NS.entrar(p, f["cuerpo"])
    assert CV.conocido(p, k) and any(c.get("ficha") is k for c in ME._candidatos(p))
    assert "Hablas por teléfono" in p.llamar_conocido(k)
    otra = familia["tutora"]
    otra.update(muerto=True, espiritual={"forma": "espiritu", "cuerpo": otra["cuerpo"]["id"]})
    assert not CV.conocido(p, numero(p, otra))


def test_conocidos_homonimos_no_comparten_la_baja_ni_la_cita(robot):
    p, _ = adulto(robot)
    c = C.nuevo_cuerpo(p, edad=23)
    k = {"nombre": "Sol", "oficio": "piloto", "vida_id": c["id"], "dia": p.dia, "ultimo": -1}
    homonimo = dict(k, vida_id="otro_cuerpo")
    p.j.conocidos.extend([k, homonimo])
    l = next(l for l in p.lugares.values() if l.tipo == "bar")
    E.quedar(p, "c:Sol", "Sol", l, E.ahora(p) + 10, vida_id=c["id"])
    q = E.quedadas(p)[-1]
    assert C.cerrar_cuerpo(p, c)
    assert k not in CV.conocidos(p) and homonimo in CV.conocidos(p)
    antes = p.j.dinero, p.reloj, p.j.animo
    E._con_conocido(p, q, l)
    assert antes == (p.j.dinero, p.reloj, p.j.animo)
    assert k["ultimo"] == homonimo["ultimo"] == -1
