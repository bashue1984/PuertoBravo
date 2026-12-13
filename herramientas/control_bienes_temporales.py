"""Fallos deliberados que deben detectar las pruebas de conservación."""
from pathlib import Path
import subprocess
import sys

raiz = Path(__file__).resolve().parents[1]
controles = [
    ("juego/patrimonio_epocas.py", 'if viaje["id"] in e["llegadas"] or viaje["numero"] <= cartera(p).get("ultima_llegada", 0):', 'if False:',
     "pruebas/test_patrimonio_epocas.py", "dos_oyentes"),
    ("juego/honrado.py", 'if e.get("antiguo_propietario"):', 'if False:',
     "pruebas/test_patrimonio_epocas.py", "antiguo_propietario_metadata"),
    ("juego/fabricacion_vehiculos.py", 'p.j.objetos[RH.COMPONENTES] -= piezas', 'p.j.objetos[RH.COMPONENTES] -= 0',
     "pruebas/test_vehiculos_epocas.py", "fabricar_requiere_recursos"),
    ("juego/vehiculos_epocas.py", 'actual.mio_n = p.mio_sec', 'actual.mio_n = int(fila["n"])',
     "pruebas/test_vehiculos_epocas.py", "indices_de_propiedad"),
]
for nombre, viejo, nuevo, prueba, seleccion in controles:
    ruta = raiz / nombre
    original = ruta.read_bytes()
    texto = original.decode("utf-8")
    assert viejo in texto
    try:
        roto = texto.replace(viejo, nuevo)
        if nombre.endswith("patrimonio_epocas.py"):
            roto = roto.replace('salida = e["salidas"].pop(viaje["id"], None)', 'salida = e["salidas"].get(viaje["id"])')
        ruta.write_text(roto, encoding="utf-8")
        r = subprocess.run([sys.executable, "-m", "pytest", prueba, "-k", seleccion, "-q", "--tb=short"], cwd=raiz)
        assert r.returncode == 1, (nombre, r.returncode)
        print("CONTROL DETECTADO:", nombre, flush=True)
    finally:
        ruta.write_bytes(original)
subprocess.run([sys.executable, "-m", "pytest", "pruebas/test_patrimonio_epocas.py", "pruebas/test_vehiculos_epocas.py",
    "-k", "dos_oyentes or antiguo_propietario_metadata or fabricar_requiere_recursos or indices_de_propiedad",
    "-q", "--tb=short"], cwd=raiz, check=True)
