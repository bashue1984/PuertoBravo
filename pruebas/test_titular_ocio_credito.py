"""Visitas y compras a crédito en el establecimiento del titular durante una búsqueda."""
import pytest

from pruebas.test_182_trucos import _partida
from pruebas.test_patrimonio import abrir, foto, nueva


@pytest.mark.parametrize("ident", ["pat_vauxhall", "pat_automat", "pat_dreamland", "pat_fornos", "pat_montjuic"])
def test_visita_solo_en_la_recreacion_propia(robot, ident):
    p, l = nueva(robot, ident)
    p.j.estrellas = 5
    p.j.propiedades.append("tienda_paco")
    assert not p.sis.patrimonio.presente(l)
    p.j.propiedades.append(l.id)
    m = abrir(p, l)
    assert m.vigente() and p.j.estrellas == 5


def test_atraccion_revalida_el_titulo_y_cobra_una_sola_vez(robot):
    p, l = nueva(robot, "pat_dreamland")
    p.j.estrellas = 5
    p.j.propiedades.append(l.id)
    m = abrir(p, l)
    subir = next(o.accion for o in m.opciones if o.texto.startswith("Subir a"))
    subir()
    assert p.j.dinero == 9994 and p.sis.comercio_local.caja(l)["saldo"] == 6
    assert p.j.estrellas == 5 and p.j.stats["visitas_patrimonio"] == 1
    despues = foto(p)
    subir()
    assert foto(p) == despues
    repetir = next(o.accion for o in m.opciones if o.texto.startswith("Subir a"))
    p.j.propiedades.remove(l.id)
    repetir()
    assert foto(p) == despues


@pytest.mark.parametrize("ident", ["tienda_paco", "restaurante", "pizzeria", "farmacia", "ropa_pb"])
def test_fiado_en_el_comercio_propio_respeta_el_limite(robot, ident):
    p = _partida(robot, trucos=False, consecuencias="normal")
    j = p.j
    j.ciudadania, j.dinero, j.estrellas = 45, 10, 5
    j.propiedades.append("tienda_centro")
    p.entrar_interior(p.lugares[ident])
    assert not p.pagar(30) and j.dinero == 10 and not p.hon()["fiado"]
    j.propiedades.append(ident)
    assert p.pagar(30) and j.dinero == 0 and p.hon()["fiado"] == 20
    credito_disponible = p.hon_fiado_limite() - p.hon()["fiado"]
    assert not p.pagar(credito_disponible + 1)
    assert p.hon()["fiado"] == 20 and j.estrellas == 5
    j.propiedades.remove(ident)
    assert not p.pagar(1) and p.hon()["fiado"] == 20
