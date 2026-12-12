"""Foro 1055 (1.8.6): con media ciudad ardiendo se seguían oyendo los pasos y los disparos. Los bucles del fuego no cuentan
para el tope de sonidos a la vez."""
import numpy as np

from juego.audio import SR, Mezclador


def test_muchos_fuegos_no_dejan_sin_sitio_a_un_disparo():
    m = Mezclador(dispositivo=False)
    m.registrar("fuego", np.zeros(SR, dtype=np.float32))
    m.registrar("disparo_pistola", np.zeros(SR // 4, dtype=np.float32))
    m.registrar("paso_asfalto0", np.zeros(SR // 8, dtype=np.float32))
    for k in range(m.limites[0] + 10):
        m.sonar("fuego", bucle=True, xy=(k * 3.0, 5.0))
    assert not m.sonar("disparo_pistola", xy=(1.0, 1.0)).fin
    assert not m.sonar("paso_asfalto0").fin
