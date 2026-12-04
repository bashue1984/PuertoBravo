"""Issues 88 y 93: el juego avisaba de una caída que no había ocurrido.

Desde Python 3.14 cada aviso de faulthandler acaba con «Current thread's C stack trace». Al quitar las excepciones
inofensivas de la voz de Windows (0xe0000002) esa línea se quedaba sola en fallo_grave.log, y al abrir el juego otra
vez se creía que la sesión anterior se había cerrado por un error. Además, las marcas se pasaban por tr(), y en ruso
se traducían, así que allí no se quitaba nada.
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from juego import registro  # noqa: E402

INOFENSIVA = """Windows fatal exception: code 0xe0000002

Current thread 0x00007d1c (most recent call first):
  File "juego\\voz.py", line 5 in hablar

Current thread's C stack trace (most recent call first):
  <cannot get C stack on this system>
"""

CAIDA = """Windows fatal exception: access violation

Thread 0x00000620 (most recent call first):
  File "juego\\app.py", line 407 in bucle
  File "main.py", line 62 in main

Current thread's C stack trace (most recent call first):
  <cannot get C stack on this system>
"""


def test_la_excepcion_de_la_voz_de_windows_no_deja_nada():
    assert registro._sin_inofensivas(INOFENSIVA.splitlines()) == []
    assert registro._sin_inofensivas((INOFENSIVA * 3).splitlines()) == []


def test_una_caida_de_verdad_se_queda_entera():
    assert registro._sin_inofensivas(CAIDA.splitlines()) == CAIDA.splitlines()
    mezcla = (INOFENSIVA + CAIDA).splitlines()
    assert registro._sin_inofensivas(mezcla) == CAIDA.splitlines()


def test_al_sanear_se_borra_el_archivo_y_la_sesion_no_cuenta_como_caida(tmp_path):
    from juego import informe_fallo
    sesion = tmp_path / "2026-12-03_12-01-22_juego"
    sesion.mkdir()
    grave = sesion / "fallo_grave.log"
    grave.write_text(INOFENSIVA, encoding="utf-8")
    registro._sanear(str(grave))
    assert not grave.exists()
    assert not informe_fallo.fallo_en(str(sesion))


def test_las_marcas_de_python_no_se_traducen():
    fuente = open(os.path.join(RAIZ, "juego", "registro.py"), encoding="utf-8").read()
    for marca in ("Windows fatal exception:", "Fatal Python error", "Current thread "):
        assert f'tr("{marca}' not in fuente
