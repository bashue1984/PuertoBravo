"""1.8.5, issue 130: la canción de la radio no se corta ni cambia cuando suenan muchos sonidos a la vez.

Desde la 1.8.4 («Sonidos a la vez»), con el mezclador lleno, un sonido importante quitaba el que menos se oía para
hacerse sitio, y podía ser la canción de la radio: la radio la daba por acabada y saltaba al tramo siguiente o ponía otra.
Con un menú abierto, los sonidos de la calle se quedan en pausa sin soltar su sitio, y por eso pasaba al abrir el móvil
o la lista de lugares. La música (la radio, el hilo musical, Mi música) no cuenta para ese tope ni cede su sitio."""
import numpy as np

from juego.audio import LIMITES, Mezclador


def _lleno(grado="normal"):
    m = Mezclador(dispositivo=False)
    m.poner_limite(grado)
    m.registrar("calle", np.zeros((44100 * 5, 2), np.float32) + 0.001)
    m.registrar("radio_pista", np.zeros((44100 * 60, 2), np.float32) + 0.2)
    m.registrar("aviso_movil", np.zeros((4410, 2), np.float32) + 0.3)
    radio = m.sonar("radio_pista", cat="musica", vol=0.01)          # bajita: es la que menos se oye
    for k in range(LIMITES[grado][2] + 4):
        m.sonar("calle", cat="efectos", xy=(10.0 + k, 0.0))
    m.mundo_pausado = True                                          # un menú abierto: la calle en pausa, ocupando su sitio
    return m, radio


def test_un_sonido_importante_no_quita_la_radio():
    for grado in LIMITES:
        m, radio = _lleno(grado)
        for _ in range(10):
            m.sonar("aviso_movil", cat="efectos")
        m.render(512)
        assert not radio.fin, grado


def test_la_cancion_siguiente_entra_aunque_el_mezclador_este_lleno():
    m, radio = _lleno("minimo")
    siguiente = m.encadenar(radio, "radio_pista", 44100 * 60, cat="musica", vol=0.01)
    assert not siguiente.fin


def test_la_radio_no_se_calla_por_el_tope_de_mezcla():
    m, radio = _lleno("minimo")
    assert radio not in m._sobran(list(m.canales))
