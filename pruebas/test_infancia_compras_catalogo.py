"""Referencias reales de las compras infantiles en el editor de datos."""
import copy

import pytest

from editor import modelo
from juego import mundo


@pytest.fixture(scope="module")
def catalogo():
    return modelo.Catalogo(mundo.cargar_datos(con_mods=False, traducir=False))


def compras(catalogo):
    return modelo.Mod.desde_crudo({"infancia_compras": copy.deepcopy(catalogo.base["infancia_compras"])})


def test_compras_de_serie_resuelven_actividades_y_mostradores(catalogo):
    mod = compras(catalogo)
    errores, _ = modelo.comprobar(mod, catalogo)
    assert not errores, errores
    for fila in mod.secciones["infancia_compras"]:
        assert fila["id"] in dict(catalogo.opciones("actividad_infancia", mod))
        assert fila["servicio"] in dict(catalogo.opciones("comercio_historico", mod))


@pytest.mark.parametrize("campo", ["id", "servicio", "lugar", "productos"])
def test_referencia_inexistente_se_rechaza(catalogo, campo):
    mod = compras(catalogo)
    fila = mod.secciones["infancia_compras"][0]
    fila[campo] = ["inexistente"] if campo == "productos" else "inexistente"
    errores, _ = modelo.comprobar(mod, catalogo)
    assert len(errores) == 1, errores
    assert "inexistente" in errores[0] and "que no existe" in errores[0]


def test_referencias_admiten_actividad_y_mostrador_del_mismo_mod(catalogo):
    ficha = copy.deepcopy(catalogo.base["infancia_compras"][0])
    actividad = copy.deepcopy(next(x for x in catalogo.base["infancia_actividades"] if x["id"] == ficha["id"]))
    mostrador = copy.deepcopy(next(x for x in catalogo.base["comercios_historicos"] if x["id"] == ficha["servicio"]))
    ficha["id"] = actividad["id"] = "compra_familiar_mod"
    ficha["servicio"] = mostrador["id"] = "mostrador_familiar_mod"
    mod = modelo.Mod.desde_crudo({"infancia_compras": [ficha], "infancia_actividades": [actividad],
                                 "comercios_historicos": [mostrador]})
    errores, _ = modelo.comprobar(mod, catalogo)
    assert not errores, errores
    for clave, campo in (("infancia_actividades", "id"), ("comercios_historicos", "servicio")):
        guardado = mod.secciones[clave]
        mod.secciones[clave] = []
        errores, _ = modelo.comprobar(mod, catalogo)
        assert len(errores) == 1 and ficha[campo] in errores[0], errores
        mod.secciones[clave] = guardado
