"""Foro 1088 y 1089 (1.8.6): Mi música sigue por donde iba también al volver a jugar, y sin pausa, si ha sonado entera
sin ti, va por la siguiente canción."""
import time

from juego import musica
from juego.musica import Radio
from test_radio_larga import _esperar_carga, _radio


def test_recuerda_por_donde_iba_al_volver_a_jugar(tmp_path):
    m, r, u = _radio(tmp_path, [("a.ogg", 4), ("b.ogg", 4)])
    r.sintonizar(u)
    _esperar_carga(r)
    r._t_ini_larga = time.time() - 70.0
    r.apagar()
    otra = Radio(m, r.carpeta)                                   # como al abrir el juego otra vez
    otra.esperar()
    ruta, pos = otra.recuerdo_de("usuario")
    assert ruta.endswith("a.ogg") and 69.0 <= pos <= 71.5
    otra.sintonizar(u)
    _esperar_carga(otra)
    assert 69.0 <= otra._larga["base"] <= 71.5


def test_sin_pausa_va_por_la_siguiente_si_acabo_sin_ti(tmp_path):
    m, r, u = _radio(tmp_path, [("a.ogg", 4), ("b.ogg", 4)])
    r.pausa = False
    r.sintonizar(u)
    _esperar_carga(r)
    r._t_ini_larga = time.time() - 100.0
    r.apagar()
    r._recuerdo["cuando"] -= 500.0                               # fuera más de lo que quedaba de canción
    texto = r.sintonizar(u)
    assert "b" in texto and r.pista_idx == 1
