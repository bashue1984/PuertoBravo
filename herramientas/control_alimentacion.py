"""Controles deliberadamente rotos, aislados y restaurados siempre."""
from pathlib import Path
import subprocess
import sys

raiz = Path(__file__).resolve().parents[1]
controles = [
    ("juego/trucos_supervivencia.py", 'if not automatico and not (', 'if False and not automatico and not (',
     "lote_saciado_consume_una_unidad"),
    ("juego/compra.py", 'EP.aliviar_actividad(self, alivio)', 'None',
     "lote_saciado_consume_una_unidad"),
    ("pruebas/test_ronda.py", 'if isinstance(cima, PantallaSueno):', 'if False and isinstance(cima, PantallaSueno):',
     "ronda_despierta_por_la_pausa_nativa"),
]
for nombre, viejo, nuevo, seleccion in controles:
    ruta = raiz / nombre
    original = ruta.read_bytes()
    texto = original.decode("utf-8")
    assert viejo in texto
    try:
        ruta.write_text(texto.replace(viejo, nuevo), encoding="utf-8")
        r = subprocess.run([sys.executable, "-m", "pytest", "pruebas/test_alimentacion_alivio.py",
                            "-k", seleccion, "-q", "--tb=short"], cwd=raiz)
        assert r.returncode == 1, (nombre, r.returncode)
        print("CONTROL DETECTADO:", nombre, flush=True)
    finally:
        ruta.write_bytes(original)
subprocess.run([sys.executable, "-m", "pytest", "pruebas/test_alimentacion_alivio.py",
                "-k", "lote_saciado_consume_una_unidad or ronda_despierta_por_la_pausa_nativa",
                "-q", "--tb=short"], cwd=raiz, check=True)
