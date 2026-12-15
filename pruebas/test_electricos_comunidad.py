"""La batería de los nuevos modelos respeta la propiedad y las referencias de venta."""
import pytest

from juego import combustible, vehicle_conversion as VC
from pruebas.test_baterias_truco import preparar, _poner, TRUCO


@pytest.mark.parametrize("modelo,referencia", [
    ("coche_electrico", "sedan"), ("taxi_electrico", "taxi"), ("autobus_electrico", "autobus")])
def test_no_se_preste_la_bateria_ni_se_pierda_el_valor_del_tipo(robot, modelo, referencia):
    p = preparar(robot)
    x, y = p.pos()
    v, otro = (p.crear_vehiculo(modelo, x + dx, y, 0) for dx in (4, -4))
    assert p.hacer_mio(v, callar=True)
    assert VC.quote(p, v) == VC.REFERENCE_EUROS[referencia]
    _poner(p, TRUCO)
    v.litros, otro.litros = 2., 2.
    assert p.litros(v) == combustible.capacidad(v) > 2
    assert p.litros(otro) == 2.
    assert p.gastar_combustible(v, 1., 10.) and v.litros == combustible.capacidad(v)
    assert p.gastar_combustible(otro, 1., 10.) and 0. < otro.litros < 2.
