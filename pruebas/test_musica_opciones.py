"""Music policies participate in the actual changed-settings and reset flow."""
import pytest

from juego import asistente, musica_componentes as M


@pytest.mark.parametrize("tipo", M.TIPOS)
def test_politicas_de_musica_aparecen_y_se_restablecen_por_separado(app, tipo):
    otra = next(t for t in M.TIPOS if t != tipo)
    clave, otra_clave = M.CLAVES[tipo], M.CLAVES[otra]
    app.cfg[clave] = "actualizar"
    app.cfg[otra_clave] = "reemplazar"
    filas = {k: (mio, serie) for k, mio, serie, _ in asistente.cambiadas(app)}
    assert all(filas[k][0].startswith("Actualizaciones de ") for k in (clave, otra_clave))
    assert filas[clave][0].endswith("actualizar conservando cambios locales")
    assert filas[otra_clave][0].endswith("reemplazar archivos gestionados, con copia anterior")
    assert all(filas[k][1].endswith("conservar todo") for k in (clave, otra_clave))
    asistente.a_la_de_serie(app, clave)
    assert app.cfg[clave] == "conservar" and app.cfg[otra_clave] == "reemplazar"
    restantes = {k for k, *_ in asistente.cambiadas(app)}
    assert clave not in restantes and otra_clave in restantes
