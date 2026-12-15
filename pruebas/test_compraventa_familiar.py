"""La compraventa y la herencia son dos formas alternativas de obtener el mismo título."""
import copy

import pytest

from juego import familia_cuidados as FC, menus_lugar as ML, patrimonio_epocas as P
from pruebas.test_herencias_hogares import preparar, titulo, miembro_familiar, fallecer
from pruebas.test_infancia_familia_adulta import terminar_familia


def _familia(robot):
    p, fs = preparar(robot)
    terminar_familia(p)
    p.j.dinero = 5000000
    return p, fs


def _actor(p, f):
    return next(q for q, r in p._familia_actores.items() if r is f)


def _oferta(p):
    return next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith("Adquirir la vivienda"))


@pytest.mark.parametrize("via", ["guardar", "baja"])
def test_baja_confirmada_transmite_al_momento_y_solo_una_vez(robot, via):
    p, fs = _familia(robot)
    r = fs["tutora"]
    q = _actor(p, r)
    lid = "casa_tutora_familia"
    dinero = p.j.dinero
    q.muerto, q.salud = True, 0
    if via == "guardar":
        FC.guardar(p)
    else:
        assert FC.baja(p, q, False)
    assert r["cuerpo"]["muerto"] and r["muerto"] and p.j.propiedades.count(lid) == 1
    recibo = copy.deepcopy(titulo(p, lid)["entregado"])
    FC.guardar(p)
    assert not FC.baja(p, q, False) and p.j.dinero == dinero
    assert titulo(p, lid)["entregado"] == recibo and p.j.propiedades.count(lid) == 1


def test_cobro_por_ambos_propietarios_y_misma_casa_sin_desalojo(robot):
    p, fs = _familia(robot)
    l = p.lugares["casa_padres"]
    p.j.x, p.j.y = l.x, l.y
    padres = [_actor(p, fs[k]) for k in ("madre", "padre")]
    saldo = sum(q.tr_bolsillo["dinero"] for q in padres)
    dinero, precio = p.j.dinero, P.precio(p, l)
    ML.lugar(p, l)
    comprar = _oferta(p)
    comprar()
    assert p.j.propiedades.count(l.id) == 1 and p.j.dinero == dinero - precio
    assert sum(q.tr_bolsillo["dinero"] for q in padres) == saldo + precio
    assert all(fs[k]["lugar"] == l.id and l.id not in fs[k]["propiedades"] for k in ("madre", "padre"))
    comprar()
    assert p.j.dinero == dinero - precio and p.j.propiedades.count(l.id) == 1


def test_sucesion_en_espera_se_puede_comprar_sin_duplicar_la_herencia(robot):
    p, fs = _familia(robot)
    p.cfg["heredar_viviendas_familia"] = False
    l = p.lugares["casa_tutora_familia"]
    fallecer(p, fs["tutora"])
    assert l.id not in p.j.propiedades
    inicio, dinero = p.pos(), p.j.dinero
    P.menu_inmueble(p, l)
    menu = p.app.pila[-1]
    comprar = _oferta(p)
    comprar()
    assert p.pos() == inicio and p.app.pila[-1] is menu
    assert l.id in P.cartera(p)["titulos"] and p.j.dinero == dinero - P.precio(p, l)
    p.cfg["heredar_viviendas_familia"] = True
    p.sis.herencias_hogares.preparar()
    comprar()
    assert p.j.propiedades.count(l.id) == 1 and p.j.dinero == dinero - P.precio(p, l)


def test_fallecimiento_entre_oferta_y_pago_no_cobra_la_herencia(robot):
    p, fs = _familia(robot)
    l = p.lugares["casa_tutora_familia"]
    P.menu_inmueble(p, l)
    compra = _oferta(p)
    dinero = p.j.dinero
    fallecer(p, fs["tutora"])
    compra()
    assert p.j.propiedades.count(l.id) == 1 and p.j.dinero == dinero


def test_cotitular_nucleo_no_se_vende(robot):
    p, r, q = miembro_familiar(robot, "madre")
    l = p.lugares["casa_padres"]
    assert p.sis.herencias_hogares.oferta(l) is None
    P.menu_inmueble(p, l)
    assert not any(o.texto.startswith("Adquirir la vivienda") for o in p.app.pila[-1].opciones)


def test_catalogo_de_la_epoca_actual_sin_transporte(robot):
    p, _ = _familia(robot)
    pos, mundo = p.pos(), p.mundo
    op = next(o for o in P.opciones_movil(p) if o.texto == "Inmuebles de esta época")
    op.accion()
    assert any(o.texto.startswith(mundo.nombre) for o in p.app.pila[-1].opciones)
    assert p.pos() == pos and p.mundo is mundo


def test_marcador_de_familia_caducado_no_sigue_a_un_fallecido(robot, monkeypatch):
    p, fs = _familia(robot)
    r = fs["tutora"]
    # Dos familiares pueden tener el mismo nombre y apellidos, pero viven en casas distintas.
    madre = fs["madre"]
    for familiar in (madre, r):
        familiar["nombre"], familiar["apellido"] = "Ana", "Ruiz"
    casa_tutora, casa_madre = p.lugares[r["lugar"]], p.lugares[madre["lugar"]]
    assert casa_tutora is not casa_madre
    marcador = []
    monkeypatch.setattr(p, "gps_a_lugar", marcador.append)
    FC.menu(p)
    opciones = p.app.pila[-1].opciones
    opcion = next(o for o in opciones if o.texto.startswith("Ana Ruiz (Tutora de la familia)"))
    otra = next(o for o in opciones if o.texto.startswith("Ana Ruiz (Madre)"))
    opcion.accion()
    assert marcador == [p.lugares[r["lugar"]]]
    fallecer(p, r)
    opcion.accion()
    assert len(marcador) == 1
    FC.menu(p)
    assert not any(o.texto.startswith("Ana Ruiz (Tutora de la familia)") for o in p.app.pila[-1].opciones)
    assert any(o.texto.startswith("Ana Ruiz (Madre)") for o in p.app.pila[-1].opciones)
    otra.accion()
    assert marcador == [casa_tutora, casa_madre]
