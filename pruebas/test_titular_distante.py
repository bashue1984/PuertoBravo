"""Las consultas de titularidad no dan acceso ni cambian la partida."""
import copy
import random
from types import SimpleNamespace

from juego import nombres_titular, titular_distante as TD
from juego.mundo import Lugar
from pruebas.test_182_trucos import _partida
from pruebas.test_premisas_epocas import preparar, cruzar


def _avisos(monkeypatch, p):
    avisos = []
    monkeypatch.setattr(p, "decir", lambda texto, *a, **k: avisos.append(texto))
    return avisos


def _puerta(monkeypatch, p, tipo, **campos):
    l = Lugar(dict(id="titular_prueba", nombre="Puerta", tipo=tipo, xy=[p.j.x + 99, p.j.y], **campos), p.mundo)
    monkeypatch.setitem(p.mundo.lugares, l.id, l)
    monkeypatch.setitem(p.lugares, l.id, l)
    return l


def test_solo_puerta_real_y_lejana(robot, monkeypatch):
    p = _partida(robot)
    avisos = _avisos(monkeypatch, p)
    l = _puerta(monkeypatch, p, "casa")
    assert not TD.anunciar(p, None)
    assert not TD.anunciar(p, object())
    assert not TD.anunciar(p, copy.copy(l))
    p.j.x, p.j.y = l.x - 7, l.y
    assert not TD.anunciar(p, l)
    p.j.x -= .1
    assert TD.anunciar(p, l)
    assert avisos.pop() == "Puerta. No consta quién es el titular."
    l.tipo = "salida"
    assert not TD.anunciar(p, l)
    l.tipo = "casa"
    monkeypatch.delitem(p.mundo.lugares, l.id)
    assert not TD.anunciar(p, l)
    assert not avisos


def test_vehiculo_puerta_gps_y_mar(robot, monkeypatch):
    p = _partida(robot)
    l = _puerta(monkeypatch, p, "casa")
    avisos = _avisos(monkeypatch, p)
    v = SimpleNamespace(x=l.x - 16, y=l.y)
    monkeypatch.setattr(p.j, "veh", v)
    monkeypatch.setattr(p, "pos", lambda: (v.x, v.y))
    assert not TD.anunciar(p, l)
    v.x = l.x - 26
    assert TD.anunciar(p, l)
    monkeypatch.setattr(p.mundo, "tipo", "mar")
    assert not TD.anunciar(p, l)
    monkeypatch.setattr(TD.acceso_vehiculo, "puerta_gps", lambda _: l)
    v.x = l.x - 45
    assert not TD.anunciar(p, l)
    v.x -= .1
    assert TD.anunciar(p, l)
    assert len(avisos) == 2


def test_titulares_de_historia_y_comerciales_sin_altas(robot, monkeypatch):
    p = _partida(robot)
    avisos = _avisos(monkeypatch, p)
    p.j.x, p.j.y = -200, -200
    p.j.imperio = {}
    p.j.comunidad.herencias_hogares = {}

    def estado():
        j = p.j
        return (p.pos(), p.mundo.id, p.dia, j.dinero, p.gps, j.imperio, j.locales, j.propiedades,
                j.ciclo_vida, j.justicia, j.trucos, j.honra, j.empresa, j.comunidad.herencias_hogares,
                random.getstate())

    antes = copy.deepcopy(estado())
    for lid, nombre in (("taller_chispas", "Kevin Ruiz"), ("pb_recambios_lozano", "Iván Lozano"),
                        ("bar_gaviota", "Encarna"), ("tienda_paco", "Paco"), ("boutique", "Valeria")):
        assert TD.anunciar(p, p.lugares[lid])
        assert nombre in avisos.pop().split("Titular: ")[1]
    l = _puerta(monkeypatch, p, "tienda")
    assert TD.anunciar(p, l)
    assert nombres_titular.nombre(p, l) in avisos.pop()
    assert estado() == antes
    p.j.locales[l.id] = dict(modo="tributo", dueno="Titular anterior")
    assert TD.anunciar(p, l) and "Titular anterior" in avisos.pop()
    p.j.locales[l.id]["modo"] = "propio"
    assert TD.anunciar(p, l) and p.j.nombre in avisos.pop()


def test_vivienda_compartida_cedida_y_heredada(robot, monkeypatch):
    p = _partida(robot)
    l = _puerta(monkeypatch, p, "casa")
    avisos = _avisos(monkeypatch, p)
    p.j.ciclo_vida = {"familia": {
        "madre": dict(nombre="Sofía", apellido="Soler", propiedades=[l.id]),
        "padre": dict(nombre="Mateo", apellido="Alba", propiedades=[l.id]),
        "visita": dict(nombre="Visitante", casa=l.id)}}
    assert TD.anunciar(p, l)
    assert avisos.pop() == "Puerta. Titular: Sofía Soler, Mateo Alba."
    p.j.propiedades.append(l.id)
    assert TD.anunciar(p, l) and p.j.nombre in avisos.pop()
    p.j.propiedades.remove(l.id)
    p.j.cesiones = {"cedidos": {l.id: {"tipo": "sueno", "a": "María"}}}
    assert TD.anunciar(p, l) and avisos.pop() == "Puerta. Titular: María."


def test_bases_y_solares(robot, monkeypatch):
    p = _partida(robot)
    avisos = _avisos(monkeypatch, p)
    l = _puerta(monkeypatch, p, "base_rival", banda="Rivales")
    assert TD.anunciar(p, l) and avisos.pop() == "Puerta. Titular: Rivales."
    del l.d["banda"]
    l.d["ejercito"] = True
    assert TD.anunciar(p, l) and "guarnición" in avisos.pop()
    del l.d["ejercito"]
    l.d["solar_de"] = l.id
    assert TD.anunciar(p, l) and avisos.pop() == "Puerta. No tiene dueño."
    l.tipo, l.d["sede"] = "sede_banda", 991
    p.j.sedes.lista.append(dict(uid=991, nucleo_leal=True))
    assert TD.anunciar(p, l) and "núcleo leal" in avisos.pop()


def test_mostrador_usa_al_titular_del_negocio(robot, monkeypatch):
    p = _partida(robot)
    avisos = _avisos(monkeypatch, p)
    l = _puerta(monkeypatch, p, "tienda", edificio_id="tienda_paco")
    monkeypatch.setitem(p.datos, "comercios_historicos", [
        dict(id="mostrador", lugar=l.id, negocio="tienda_paco", nombre="Mostrador")])
    assert TD.anunciar(p, l)
    assert avisos.pop() == "Puerta. Titular: Paco."


def test_sucursal_y_original_en_otro_mapa_sin_viajar(robot, monkeypatch):
    p = preparar(robot)
    l = cruzar(p, "tienda_paco")
    avisos = _avisos(monkeypatch, p)
    original = p.lugares["tienda_paco"]
    assert original.mapa != p.mundo.id
    p.j.x, p.j.y = original.x, original.y
    antes = p.mundo, p.pos(), p.gps
    assert TD.anunciar(p, original) and p.j.nombre in avisos.pop()
    assert antes == (p.mundo, p.pos(), p.gps)
    p.j.x, p.j.y = l.x + 80, l.y
    assert TD.anunciar(p, l) and p.j.nombre in avisos.pop()
