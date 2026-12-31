"""Parquímetros, entradas reales, permisos y recogida sin perder el vehículo."""
import json
import pytest
from juego import estacionamiento as E, expulsion_vehiculos as EV, menus_movil, equitacion
from pruebas.test_cheats_justicia_npc import _base
from pruebas.test_expulsion_vehiculos import _cerca
from pruebas.test_180_policia import _en_coche
from pruebas.test_184_caos import _coche


def estacionar(robot):
    p = _base(robot)
    p.cfg["sin_policia"] = False
    p.cfg["parquimetros"] = True
    p.j.dinero, p.reloj, p.j.propiedades = 1000, 600, []
    v = _en_coche(p)
    v.mio, v.mio_n = True, 1
    p.salir_vehiculo()
    assert v in p.vehiculos and v is p.ultimo_veh and v._parquimetro["vence"] == E.ahora(p) + 15
    return p, v


def test_parking_ciclo_real_desde_el_coche_hasta_el_deposito(robot):
    p, v = estacionar(robot)
    q = _cerca(p, v, "policia")
    for minuto in (614, 615, 629, 630):
        p.reloj = minuto
        EV.paso(p, .4, True)
        assert len(E.estado(p)["multas"]) == int(minuto >= 615)
        assert (v in p.vehiculos) == (minuto < 630)
    assert not p.j.estrellas and p.ultimo_veh is None
    assert not E.incautar(p, q, v)
    assert len(p.pd_deposito()) == 1
    E._marcar_deposito(p)
    assert p.gps["dest"] == E.entrada(p)
    p.j.x, p.j.y = E.entrada(p)
    p.personas = []
    p.interactuar()
    assert p.app.pila[-1].titulo == "Depósito municipal de vehículos"
    pago = p.app.pila[-1].opciones[0].accion
    pago()
    pago()
    assert not p.pd_deposito() and p.j.dinero == 950
    assert p.ultimo_veh in p.vehiculos and p.es_mio(p.ultimo_veh) and p.ultimo_veh.nombre == v.nombre
    assert getattr(p.ultimo_veh, "_parquimetro", None) is None


def test_prorroga_ticket_pago_unico_y_sin_dinero(robot):
    p, v = estacionar(robot)
    E.extender(p, v)
    assert p.j.dinero == 998
    p.reloj = 674
    E.paso(p)
    assert not E.estado(p)["multas"]
    p.reloj += 1
    E.paso(p)
    m, = E.estado(p)["multas"]
    p.j.dinero = 0
    E.pagar(p, m)
    assert m in E.estado(p)["multas"]
    p.j.dinero = 100
    E.pagar(p, m)
    E.pagar(p, m)
    assert p.j.dinero == 75 and not E.estado(p)["multas"]
    assert v._parquimetro["vence"] == E.ahora(p) + 15
    p._subir(v, False, callar=True)
    assert v._parquimetro is None


@pytest.mark.parametrize("tipo", [0, 1, 2])
def test_oficinas_y_permisos_no_se_mezclan_y_sobreviven(robot, tipo):
    p, v = estacionar(robot)
    z = v._parquimetro
    z["tipo"] = tipo
    E.permiso(p, z, tipo)
    E.permiso(p, z, tipo)
    assert p.j.dinero == 1000 - E.oficinas()[tipo][2]
    assert not E._amparado(p, dict(z, tipo=(tipo+1)%3), E.ahora(p))
    assert not E._amparado(p, dict(z, barrio="otro"), E.ahora(p))
    p.dia += 29
    E.paso(p)
    assert not E.estado(p)["multas"]
    guardado = json.loads(json.dumps(p.a_dict()))
    assert guardado["mis_vehiculos"][0]["parquimetro"] == z
    assert guardado["jugador"]["golpes_oficios"]["estacionamiento"]["permisos"]
    p.dia += 2
    E.paso(p)
    assert len(E.estado(p)["multas"]) == 1


def test_nada_de_multas_al_desactivar_ni_en_un_coche_ajeno(robot):
    p, v = estacionar(robot)
    otro = _coche(p)
    q = _cerca(p, otro, "policia")
    p.cfg["parquimetros"] = False
    p.reloj += 35
    E.paso(p)
    assert not E.estado(p)["multas"] and not E.incautar(p, q, v)
    p.cfg["parquimetros"] = True
    p._subir(v, False, callar=True)
    E.paso(p)
    p.reloj += 35
    E.paso(p)
    assert E.incautar(p, q, otro)
    assert not E.estado(p)["multas"] and not p.pd_deposito()
    assert E.estado(p)["depositos"][p.mundo.id][0]["nombre"] == otro.nombre


def test_movil_abre_el_menu_y_marca_el_parquimetro(robot):
    p, v = estacionar(robot)
    p.cfg["movil_categorias"] = "lista"
    menus_movil.movil(p)
    fila = next(o for o in p.app.pila[-1].opciones if o.texto == E.titulo())
    fila.accion()
    menu = p.app.pila[-1]
    assert menu.titulo == E.titulo()
    next(o for o in menu.opciones if o.texto.startswith("Parquímetro más cercano")).accion()
    assert p.gps["nombre"] == "Parquímetro"
    assert all(any(nombre in o.texto for o in menu.opciones) for nombre, _, _ in E.oficinas())
    next(o for o in menu.opciones if "Ampliar" in o.texto).accion()
    assert p.j.dinero == 998


def test_permisos_por_propiedad_y_reloj_detenido(robot):
    p, v = estacionar(robot)
    z = v._parquimetro
    z["local"] = "mi_casa"
    p.j.propiedades.append("mi_casa")
    p.reloj += 180
    E.paso(p)
    assert not E.estado(p)["multas"]
    p.j.propiedades.remove("mi_casa")
    for _ in range(50):
        EV.paso(p, .5, True)
    assert not E.estado(p)["multas"]
    p.reloj += 15
    E.paso(p)
    assert len(E.estado(p)["multas"]) == 1


@pytest.mark.parametrize("ident", list(equitacion.MONTURAS))
def test_montura_aparcada_conserva_nombre_y_no_se_duplica(robot, ident):
    p = _base(robot)
    p.cfg["parquimetros"], p.cfg["sin_policia"] = True, False
    p.j.propiedades, p.j.dinero, p.reloj = [], 500, 600
    equitacion._llamar(p, ident)
    v = p.ultimo_veh
    assert v.modelo["id"] == ident
    p._subir(v, False, callar=True)
    p.salir_vehiculo()
    p.ultimo_veh = None
    E.paso(p)
    p.reloj += 31
    q = _cerca(p, v, "policia")
    E.paso(p)
    assert E.incautar(p, q, v)
    assert not p.j.estrellas and v not in p.vehiculos
    assert "comisaría" in equitacion._llamar(p, ident)
    assert not any(w.modelo["id"] == ident for w in p.vehiculos)
    p.j.x, p.j.y = E.entrada(p)
    E.abrir_deposito(p)
    p.app.pila[-1].opciones[0].accion()
    assert p.ultimo_veh.modelo["id"] == ident and p.ultimo_veh.nombre == v.nombre
    assert not p.pd_deposito()
