"""El derecho de admisión de un titular no borra sus estrellas ni da acceso al vecino."""
import pytest

from juego import acceso_propietarios as AP, menus_lugares, dependiente
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _partida


@pytest.mark.parametrize("tipo", ["tienda", "bar", "hotel"])
def test_atienden_al_dueno_incluso_con_cinco_estrellas(robot, tipo, monkeypatch):
    p = _partida(robot, trucos=False)
    l = next(x for x in p.lugares.values() if x.tipo == tipo)
    p.j.estrellas = 5
    p.j.locales_vetados[l.id] = {"modo": "cerrado", "hasta": p.dia + 1}
    monkeypatch.setattr(p, "ru_familiar_niega", lambda local: True)
    assert p.entrada_vetada(l) and p.hon_negativa(l) and not AP.permite(p, l)
    p.j.propiedades.append(l.id)
    assert AP.permite(p, l) and not p.entrada_vetada(l) and not p.hon_negativa(l)
    assert p.j.estrellas == 5 and l.id in p.j.locales_vetados
    p.j.propiedades.remove(l.id)
    assert p.entrada_vetada(l) and p.hon_negativa(l)


def test_noche_en_hotel_propio_sigue_cobrando(robot):
    p = _partida(robot, trucos=False)
    hotel = next(l for l in p.lugares.values() if l.tipo == "hotel" and not p.limpieza_cerrado(l))
    p.j.estrellas, p.j.dinero = 5, 10000
    menus_lugares.hotel(p, hotel)
    elegir(robot, "Pasar la noche")
    assert p.j.dinero == 10000
    p.j.propiedades.append(hotel.id)
    elegir(robot, "Pasar la noche")
    assert p.j.dinero < 10000


def test_trabajo_de_dependiente_solo_en_su_tienda(robot):
    p = _partida(robot, trucos=False)
    tienda = next(l for l in p.lugares.values() if l.tipo == "tienda")
    p.j.estrellas = 5
    p.j.propiedades.append(tienda.id)
    assert dependiente.puede_trabajar(p)
    p._local = tienda
    assert not dependiente.puede_trabajar(p)
    assert p.j.estrellas == 5
