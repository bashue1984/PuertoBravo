"""Comprueba el APK construido antes de probarlo en el emulador."""
from pathlib import Path
from zipfile import ZipFile
import sys
import hashlib

apk = Path(sys.argv[1])
with ZipFile(apk) as z:
    if z.testzip():
        raise ValueError("Damaged APK")
    archivos = z.namelist()
    for abi in ("arm64-v8a", "x86_64"):
        assert "lib/" + abi + "/libpython3.12.so" in archivos, abi
    assert "assets/LICENSE.txt" in archivos
    assert "assets/CREDITOS-frente.md" in archivos
    assert "assets/sonidos/fs_disparo_fusil.ogg" in archivos
    assert "assets/sonidos/paso_acera0.ogg" in archivos
    assert len([f for f in archivos if f.startswith("assets/sonidos/")]) >= 800
    assert all(z.getinfo(f).compress_type == 0 for f in archivos if f.endswith(".ogg"))
    assert not any(f.lower().endswith((".exe", ".dll", ".pbs", ".jks", ".keystore")) for f in archivos)
    print("Signed preview", apk.stat().st_size, hashlib.sha256(apk.read_bytes()).hexdigest())
