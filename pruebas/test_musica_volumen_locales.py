"""PR 108 (1.8.5): el volumen de la música también manda en la música de los locales y de las escenas, aunque se pida
como interfaz o ambiente. La emisora y las señales de los lugares siguen con su volumen."""
import numpy as np
import pytest

from juego.audio import Mezclador


@pytest.mark.parametrize("nombre,cat", [
    ("radio_taller", "interfaz"), ("musica_local", "ambiente"),
    ("musica_local_interior", "ambiente"), ("concierto_pop", "interfaz"),
    ("opera_aria", "interfaz"), ("amb_nc_jazz", "ambiente"),
])
def test_musica_cero_silencia_la_grabacion_y_conserva_senales(nombre, cat):
    mez = Mezclador(dispositivo=False)
    muestra = np.full(4410, .1, dtype=np.float32)
    mez.sonidos.update({nombre: muestra, "emisora": muestra, "lugar_club": muestra})
    mez.vols.update(musica=0., interfaz=1., ambiente=1., efectos=1., maestro=1.)
    musical = mez.sonar(nombre, cat=cat, xy=(2., 0.))
    despacho = mez.sonar("emisora", cat="interfaz")
    lugar = mez.sonar("lugar_club", cat="ambiente", xy=(2., 0.))
    assert musical.gl_obj == musical.gr_obj == 0.
    assert max(despacho.gl_obj, despacho.gr_obj) > 0.
    assert max(lugar.gl_obj, lugar.gr_obj) > 0.
    assert musical.xy == (2., 0.)
    mez.vols["musica"] = 1.
    otra = mez.sonar(nombre, cat=cat, xy=(2., 0.))
    assert max(otra.gl_obj, otra.gr_obj) > 0.
