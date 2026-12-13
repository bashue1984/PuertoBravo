"""Controles deliberados de la excepción de documentación, solo en este runner."""
from pathlib import Path
import subprocess
import sys
root = Path(__file__).resolve().parents[1]
source = root / "herramientas/preparar_release.py"
verifier = root / "herramientas/verificar_release.py"
original = source.read_bytes()
original_verifier = verifier.read_bytes()
controls = [
    ("guia_rechazada", source,
     'if V.private(name) and not public_source_guide(source, name):',
     'if V.private(name):',
     'test_reviewed_music_guide_survives_all_three_source_packages'),
    ("bytes_sin_verificar", source,
     'return identity == expected[1]',
     'return True',
     'test_changed_private_path_guide_is_rejected'),
    ("runtime_privado_permitido", verifier,
     'def private(name):\n',
     'def private(name):\n    if name == "data/radio/mi_musica/MUSIC_REFERENCE.txt":\n        return False\n',
     'test_reviewed_music_guide_remains_forbidden_in_runtime'),
]
try:
    for name, path, old, new, test in controls:
        text = path.read_text(encoding="utf-8")
        if text.count(old) != 1:
            raise RuntimeError("Ancla de control inesperada")
        path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
        result = subprocess.run([sys.executable, "-m", "pytest", "-q",
                                 "pruebas/test_preparar_release.py", "-k", test],
                                cwd=root, capture_output=True, text=True, timeout=240)
        source.write_bytes(original)
        verifier.write_bytes(original_verifier)
        print("CONTROL", name, "DETECTADO" if result.returncode == 1 else "NO DETECTADO", flush=True)
        if result.returncode != 1 or "FAILED" not in result.stdout:
            raise RuntimeError("El control no produjo el fallo esperado")
finally:
    source.write_bytes(original)
    verifier.write_bytes(original_verifier)
subprocess.run([sys.executable, "-m", "pytest", "-q", "pruebas/test_preparar_release.py",
                "-k", "reviewed_music_guide or changed_private_path_guide or music_source_allowance"],
               cwd=root, check=True, timeout=300)
