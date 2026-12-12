"""Las regresiones de doblaje deben fallar con las mismas pruebas nativas."""
from pathlib import Path
import os
import sys
sys.path.insert(0, str(Path.cwd()))

from juego import sonidos_personaje, voces_revision, vozgen
import pytest

modo = sys.argv[1]
if modo == "bytes":
    voces_revision.obsoleta = lambda ruta: False
    nombre = "test_solo_los_bytes_publicados_revisados_se_rechazan[es]"
elif modo == "marca":
    def aceptar_sin_marca(j, mision, paso, frase, quien, texto):
        ruta = os.path.join(vozgen.Personaje.de_jugador(j).carpeta(), f"{mision}_{paso + 1}_{frase + 1}.ogg")
        return ruta if os.path.isfile(ruta) and os.path.isfile(ruta + ".txt") else None
    sonidos_personaje.dialogo_legado = aceptar_sin_marca
    nombre = "test_marca_legada_de_otro_texto_no_se_reproduce"
elif modo == "reparto":
    voces_revision.revisada = lambda *args: False
    nombre = "test_frase_revisada_usa_reparto_real_y_reutiliza_su_cache[es-es]"
else:
    raise ValueError(modo)
resultado = pytest.main(["pruebas/test_voces_revision.py::" + nombre, "-q", "--tb=short"])
if resultado != 1:
    raise RuntimeError("No se detectó el control roto: " + modo + " " + str(resultado))
print("CONTROL_DETECTADO", modo)
