"""Controles rotos del catálogo, solo en una copia de pruebas."""
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path.cwd()))
from juego import mundo
import pytest

modo = sys.argv[1]
ruta = Path("data/datos/ciudad.json")
original = ruta.read_bytes()
try:
    if modo in ("centro", "ciudad"):
        datos = json.loads(original)
        if modo == "centro":
            next(l for l in datos["lugares"] if l["id"] == "centro_ocio_bahia").pop("sin_conexion")
            prueba = "pruebas/test_familia_mundo_oficial.py::test_proyeccion_familiar_conserva_el_catalogo_oficial"
        else:
            next(l for l in datos["lugares"] if l["id"] == "casa_abuela")["nombre"] = "Edificio alterado sin autorización"
            prueba = "pruebas/test_oficios_barrio_lugares.py::test_ciudad_conserva_los_datos_oficiales_con_los_locales_comunitarios"
        ruta.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    elif modo == "capacidades":
        nativa = mundo.apuntar_sin_conexion
        def rota(d, mod):
            anteriores = dict(d.get("requiere_capacidades", {}))
            nativa(d, mod)
            d["requiere_capacidades"].update(anteriores)
        mundo.apuntar_sin_conexion = rota
        prueba = "pruebas/test_195_contenido_en_linea.py::test_new_calder_negociado_no_habilita_el_mapa_familiar_comunitario"
    else:
        raise ValueError(modo)
    resultado = pytest.main([prueba, "-q", "--tb=short"])
    if resultado != 1:
        raise RuntimeError("El control roto no falló como se esperaba: " + str(resultado))
    print("CONTROL_DETECTADO", modo)
finally:
    ruta.write_bytes(original)
