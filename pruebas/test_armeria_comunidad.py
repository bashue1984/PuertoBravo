"""El extintor del fuego realista también entra en la cesta sin activar los trucos."""
import pytest

from ayudas import partida
from juego import menus_lugar, trucos_mundo
from juego.caja_articulos import CajaArticulos
from juego.menus import Opcion


@pytest.mark.parametrize("recarga", [False, True])
def test_precio_y_permiso_extintor_sin_truco(robot, recarga):
    p = partida(robot, dinero=5000, fuego_extiende="normal")
    assert not p.truco("armas_incendio")
    if recarga:
        p.dar_arma("extintor")
        p.j.armas["extintor"]["cargador"] = 1
    caja = CajaArticulos(p, lambda: None)
    ops = trucos_mundo.armeria(p, Opcion, lambda a: None, 1.0, lambda: None, caja=caja, municion=recarga)
    assert len(ops) == 1 and ops[0].texto.startswith("Extintor")
    key = ("arma", "extintor")
    assert set(caja.fichas) == {key}
    cotizar, _ = caja.fichas[key]
    assert cotizar() == (p.armas_d["extintor"]["precio"], 1)
    p.cfg["fuego_extiende"] = "no"
    assert cotizar()[1] == 0


@pytest.mark.parametrize("categorias", [True, False])
def test_armeria_extintor_compra_y_recarga(robot, categorias):
    p = partida(robot, dinero=5000, fuego_extiende="normal", armas_categorias=categorias)
    l = next(l for l in p.lugares.values() if l.tipo == "armeria")
    menus_lugar._armeria(p, l)
    raiz = p.app.pila[-1]

    def comprar(categoria):
        if categorias:
            next(o for o in raiz.opciones if o.texto.startswith(categoria + ":")).accion()
        mostrador = p.app.pila[-1]
        opcion = next(o for o in mostrador.opciones if o.texto.startswith("Extintor"))
        antes = p.j.dinero
        opcion.varios(1)
        assert p.j.dinero < antes
        assert p.j.armas["extintor"]["cargador"] == p.armas_d["extintor"]["cargador"]
        if categorias:
            p.app.cerrar(mostrador)

    comprar("Armas")
    p.j.armas["extintor"]["cargador"] = 1
    raiz.refrescar(False)
    comprar("Munición")


def test_cesta_caduca_al_cerrar_la_categoria(robot):
    p = partida(robot, dinero=5000, fuego_extiende="normal", armas_categorias=True)
    l = next(l for l in p.lugares.values() if l.tipo == "armeria")
    menus_lugar._armeria(p, l)
    raiz = p.app.pila[-1]
    next(o for o in raiz.opciones if o.texto.startswith("Armas:")).accion()
    mostrador = p.app.pila[-1]
    anterior = next(o for o in mostrador.opciones if o.texto.startswith("Extintor"))
    p.app.cerrar(mostrador)
    antes = p.j.dinero
    anterior.varios(1)
    assert p.app.pila[-1] is raiz and p.j.dinero == antes and "extintor" not in p.j.armas
