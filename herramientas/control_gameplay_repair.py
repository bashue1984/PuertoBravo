"""Controles deliberados de las cuentas y la identidad; restaura cada módulo."""
from pathlib import Path
import subprocess
import sys

CASOS = (
    ("juego/cafeterias.py", 'if not espiritu_estado.local(p) or not p.cfg.v.get("instalaciones_ocio", True):',
     'if not p.cfg.v.get("instalaciones_ocio", True):',
     "pruebas/test_comercio_carretera.py", "test_cafeterias_locales_no_resuelven"),
    ("juego/cafeterias.py", 'negocio=area.id if area is not None else l.get("edificio_id") or l.id',
     'negocio=l.get("edificio_id") or l.id',
     "pruebas/test_comercio_carretera.py", "test_cafeteria_del_hotel_vende"),
    ("juego/vuelo.py", ' or getattr(m, "epoca", None) != getattr(self.mundo, "epoca", None):', ':',
     "pruebas/test_171_vuelo.py", "test_destinos_aereos_no_cruzan_epocas"),
    ("juego/areas_servicio.py", 'caja["saldo"] += cantidad', 'caja["saldo"] += 0',
     "pruebas/test_carretera_lugares.py", "test_surtidor_nativo_reposta"),
    ("juego/espiritu.py", '"filas": D.entradas(datos, ident)', '"filas": []',
     "pruebas/test_infancia_diario.py", "test_sucesion_conserva_el_diario"),
    ("juego/vidas_epocas.py", "d = copy.deepcopy(perfil)", "d = capturar(p)",
     "pruebas/test_184_epocas.py", "test_dos_vidas_conservan_equipo"),
    ("juego/epocas.py", 'if antes == despues or not contenido.permite(p, "epocas"):',
     'if True:', "pruebas/test_184_epocas.py", "test_baul_nativo_separa"),
)
if sys.argv[1:] == ["vuelo"]:
    CASOS = tuple(caso for caso in CASOS if caso[0] == "juego/vuelo.py")
for nombre, bueno, roto, prueba, caso in CASOS:
    ruta = Path(nombre)
    original = ruta.read_text(encoding="utf-8")
    assert original.count(bueno) == (2 if nombre == "juego/vuelo.py" else 1), nombre
    orden = [sys.executable, "herramientas/probar_rapido.py", prueba, "-n", "1", "-k", caso,
             "--", "-m", "not unit or slow"]
    try:
        ruta.write_text(original.replace(bueno, roto), encoding="utf-8")
        control = subprocess.run(orden, capture_output=True, text=True, encoding="utf-8")
        salida = control.stdout + control.stderr
        print("CONTROL", nombre, "SALIDA", control.returncode, flush=True)
        print(salida[-18000:], flush=True)
        assert control.returncode != 0 and "Fallo 1 de " in salida and (prueba + "::" + caso) in salida, nombre
    finally:
        ruta.write_text(original, encoding="utf-8")
    sano = subprocess.run(orden)
    assert sano.returncode == 0, nombre
print(f"{len(CASOS)} controles detectados y restaurados.", flush=True)
