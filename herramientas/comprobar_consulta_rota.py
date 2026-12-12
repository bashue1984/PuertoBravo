"""El conteo de trabajo debe detectar la reconstrucción por cada local."""
from pathlib import Path
import sys
from contextlib import nullcontext
sys.path.insert(0, str(Path.cwd()))
from juego import comercio_catalogo
import pytest
comercio_catalogo.consulta = lambda p: nullcontext()
r = pytest.main(["pruebas/test_consulta_comercio.py::test_busqueda_nativa_equivalente_con_una_sola_lectura_del_mundo", "-q"])
if r != 1:
    raise RuntimeError("El trabajo repetido no fue detectado: " + str(r))
print("CONTROL_RECONSTRUCCION_DETECTADO")
