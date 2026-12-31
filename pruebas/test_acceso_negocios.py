"""El derecho de admisión de un titular no borra sus estrellas ni da acceso al vecino."""
import pytest

from juego import acceso_propietarios as AP, menus_adultos, menus_lugar, menus_lugares, dependiente, vestuario
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _partida
from pruebas.test_vinculos_encuentros import _club, _fila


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


def test_reservado_con_busqueda_solo_en_el_club_propio(robot, monkeypatch):
    p, l = _club(robot)
    p.cfg["permitir_trucos"] = False
    p.cfg["vida_realista"] = False
    p.j.estrellas = 5
    p.j.propiedades.append("mf_club")
    antes = p.j.dinero, p.reloj, p.j.stats.get("pagos", 0)
    pago = _fila(p.app.pila[-1], "Pagar por compañía")
    pago.accion()
    assert "El portero te ha reconocido" in robot.dicho()
    assert (p.j.dinero, p.reloj, p.j.stats.get("pagos", 0)) == antes
    p.j.propiedades.append(l.id)
    monkeypatch.setattr(menus_adultos.random, "random", lambda: .5)
    precio = p.precio("club_compania", 150)
    pago.accion()
    assert p.j.stats["pagos"] == antes[2] + 1 and p.j.dinero == antes[0] - precio
    assert p.j.estrellas == 5 and p.reloj == pytest.approx(antes[1] + 60)


def test_el_portero_revalida_al_titular_antes_del_cobro_tras_aseo(robot):
    p, l = _club(robot)
    p.cfg["vida_realista"] = True
    p.j.estrellas, p.j.suciedad = 0, 95
    antes = p.j.dinero, p.reloj
    elegir(robot, "Pagar por compañía")
    p.j.estrellas = 5
    elegir(robot, "Ducharos juntos")
    assert "El portero te ha reconocido" in robot.dicho()
    assert (p.j.dinero, p.reloj) == antes and p.j.suciedad == 95 and not p.j.stats.get("pagos")


def test_aseo_del_titular_antes_del_reservado_sin_doble_pago(robot, monkeypatch):
    p, l = _club(robot)
    p.cfg["vida_realista"] = True
    p.j.propiedades.append(l.id)
    p.j.estrellas, p.j.suciedad = 5, 78
    antes = p.j.dinero
    monkeypatch.setattr(menus_adultos.random, "random", lambda: .5)
    elegir(robot, "Pagar por compañía")
    assert p.j.estrellas == 5 and p.j.suciedad < 70 and p.j.stats["pagos"] == 1
    assert p.j.dinero == antes - p.precio("club_compania", 150)


def _entrada(robot):
    p = _partida(robot, trucos=False, vida_realista=True, ropa_olor="realista",
                 puerta_sucio="realista", horarios="apagado")
    l = p.lugares["restaurante"]
    p.j.x, p.j.y = l.x, l.y
    p.j.propiedades.append(l.id)
    p.j.estrellas, p.j.suciedad, p.j.dinero = 2, 98, 1000
    p.mv()["ropa"][p.j.ropa] = {"m": {"barro": 95}, "g": 5}
    return p, l


def test_solo_la_entrada_real_lava_la_prenda_puesta(robot):
    p, l = _entrada(robot)
    p.mv()["ropa"]["otra"] = {"m": {"barro": 98}, "g": 10}
    assert not p.portero_no_deja(l) and p.j.suciedad == 98 and p.vs_mancha_visible()
    antes = p.j.ropa, p.j.calzado, p.j.dinero, p.reloj
    menus_lugar.lugar(p, l)
    assert p.app.pila[-1] is not p and p.j.suciedad == 0 and not p.vs_ropa()["m"]
    assert antes == (p.j.ropa, p.j.calzado, p.j.dinero, p.reloj)
    assert p.mv()["ropa"]["otra"] == {"m": {"barro": 98}, "g": 10}


@pytest.mark.parametrize("saldo", [0, 1000])
def test_solo_renueva_lo_irrecuperable_sin_fiar_ni_quitar_estrellas(robot, saldo):
    p, l = _entrada(robot)
    p.j.dinero = saldo
    ru = p.sis.ropa_usada
    ru.poner_desgaste("prendas", p.j.ropa, 100)
    ru.poner_desgaste("calzado", p.j.calzado, 100)
    coste = vestuario.prenda(p, p.j.ropa)["precio"] + vestuario.calzado(p, p.j.calzado)["precio"]
    menus_lugar.lugar(p, l)
    assert p.app.pila[-1] is not p and p.j.suciedad == 0 and p.j.estrellas == 2
    assert p.j.dinero == (saldo - coste if saldo else 0)
    assert ru.desgaste(p.j.ropa) == ru.desgaste(p.j.calzado, "calzado") == (0 if saldo else 100)
    p.sis.puerta_sucio.asear_titular(l)
    assert p.j.dinero == (saldo - coste if saldo else 0)
