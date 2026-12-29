"""Con cinco estrellas, la excepción es del titular y de su propio servicio."""
import pytest

from juego import ferrocarril, menus_extra, menus_lugar, menus_lugares, taxi_alquilado
from juego.menus import Menu
from pruebas.ayudas import elegir
from pruebas.test_181_trabajos_mundo import _entrar, _ir
from pruebas.test_182_trucos import _partida


def _buscado(robot, tipo):
    p = _partida(robot, viajes_trayecto=False, vuelo_real=True)
    l = next(l for l in p.mundo.lugares.values() if l.tipo == tipo)
    p.j.x, p.j.y = l.x, l.y
    p.j.dinero = 5000
    p.j.estrellas = 5
    return p, l


@pytest.mark.parametrize("tipo,abrir,billete", [
    ("estacion", menus_lugares.estacion, "Autobús a "),
    ("tranvia", menus_lugares.tranvia, "Ir a "),
    ("tren", menus_lugares.tren, "Tren a "),
    ("aeropuerto", menus_lugares.aeropuerto, "Vuelo a "),
    ("helipuerto", menus_extra.helipuerto, "Volar a "),
])
def test_solo_el_titular_puede_comprar_billete_buscado(robot, tipo, abrir, billete):
    p, l = _buscado(robot, tipo)
    abrir(p, l)
    assert p.app.pila[-1] is p and p.j.dinero == 5000
    p.j.propiedades.append(l.id)
    abrir(p, l)
    assert isinstance(p.app.pila[-1], Menu) and p.j.estrellas == 5
    elegir(robot, billete)
    assert p.j.dinero < 5000
    if tipo == "tranvia":
        assert p.j.stats["tranvias"] == 1
        assert (p.j.x, p.j.y) != (l.x, l.y)
    else:
        assert p.mundo.id != l.mapa


@pytest.mark.parametrize("abrir,opcion", [
    (lambda p, l: menus_lugar._taxi(p, l), "Que te lleven"),
    (lambda p, l: menus_extra.servicios(p), "Pedir un taxi"),
])
def test_taxi_en_la_parada_o_por_telefono(robot, abrir, opcion):
    p, l = _buscado(robot, "taxi")
    abrir(p, l)
    m = p.app.pila[-1]
    elegir(robot, opcion)
    assert p.app.pila[-1] is m
    p.j.propiedades.append(l.id)
    elegir(robot, opcion)
    assert p.app.pila[-1] is not m and p.app.pila[-1].titulo.startswith("Taxi:")
    assert p.j.estrellas == 5


def test_ferry_desde_terminal_propia(robot):
    p = _partida(robot, viajes_trayecto=False)
    l = _ir(robot, p, "ferry", 11 * 60 + 50)
    p.j.estrellas, p.j.dinero = 5, 100
    m = _entrar(robot, p, l)
    elegir(robot, "Billete del Ciudad de Poniente a las 12:00")
    assert p.app.pila[-1] is m and p.j.dinero == 100
    p.j.propiedades.append(l.id)
    elegir(robot, "Billete del Ciudad de Poniente a las 12:00")
    assert p.mundo.id == "isla_tortuga" and p.j.dinero == 82


@pytest.mark.parametrize("tipo", ["estacion", "taxi"])
def test_servicio_reconoce_la_sede_durante_todo_el_turno(robot, tipo):
    p, l = _buscado(robot, tipo)

    def empezar():
        if tipo == "taxi":
            return taxi_alquilado.alquilar(p, l, lambda: None)
        return p.coger_vehiculo_oficio(l)

    assert not empezar() and not p.trabajo
    p.j.propiedades.append(l.id)
    assert empezar()
    t = p.trabajo
    assert t and t["veh"] is p.j.veh and p.j.estrellas == 5
    p.j.veh.x, p.j.veh.y = t["lugar"].x, t["lugar"].y
    p.actualizar_trabajo(.1)
    assert p.trabajo is t
    p.j.propiedades.remove(l.id)
    p.actualizar_trabajo(.1)
    assert not p.trabajo


def test_cabina_y_cocheras_respetan_la_mision(robot):
    p, l = _buscado(robot, "tranvia")
    assert ferrocarril.motivo(p, lugar=l)
    p.j.propiedades.append(l.id)
    assert not ferrocarril.motivo(p, lugar=l)
    p.mision = {"tipo": "viaje"}
    assert ferrocarril.motivo(p, lugar=l)


def test_la_empresa_de_taxis_reconoce_el_silbido_del_titular(robot):
    p, l = _buscado(robot, "taxi")
    p.sis.sonido_mas.silbar("taxi")
    assert p.app.pila[-1] is p
    p.j.propiedades.append("pb_taxis")
    p.sis.sonido_mas.silbar("taxi")
    assert p.app.pila[-1].titulo.startswith("Taxi:") and p.j.estrellas == 5


def test_aeropuerto_propio_conserva_el_vuelo_pero_exige_licencia(robot):
    p, l = _buscado(robot, "aeropuerto")
    p.j.propiedades.append(l.id)
    assert p.piloto_motivo(l)
    p.j.titulos["piloto"] = {"ok": True}
    assert p.piloto_aceptar(l, p.piloto_ofertas(l)[0])
    p._piloto_paso(.1)
    assert p.vuelo_trabajo and p.j.estrellas == 5
    p.j.propiedades.remove(l.id)
    p._piloto_paso(.1)
    assert not p.vuelo_trabajo


def test_vacaciones_desde_aeropuerto_propio(robot):
    p, l = _buscado(robot, "aeropuerto")
    agencia = p.sis.mundo_vida
    agencia.viajar("la Sierra Alta", 3)
    assert not agencia.st().viajes and p.j.dinero == 5000
    p.j.propiedades.append(l.id)
    agencia.viajar("la Sierra Alta", 3)
    assert agencia.st().viajes == 1 and p.j.dinero < 5000
