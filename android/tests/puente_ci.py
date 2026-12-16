"""Carga las dos modalidades con los ficheros exactos preparados por Gradle."""
from pathlib import Path
import json
import sys
import tempfile

base = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(base / "generated/python"), str(base / "app/src/main/python")]
import puente

with tempfile.TemporaryDirectory() as carpeta:
    for modo in ("paseo", "original", "paseo"):
        info = json.loads(puente.accion(modo, "inicio", carpeta))
        assert info["titulo"] and info["opciones"] and info["texto"], info
        print(modo, info["titulo"], len(info["opciones"]), "actions")
    assert "juego" in sys.modules and "paseo_pb" in sys.modules
    assert Path(sys.modules["juego"].__file__).resolve().is_relative_to(base / "generated/python")
