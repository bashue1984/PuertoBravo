"""La aceptación del actualizador sucede después de construir la aplicación."""
import importlib

import pytest

from juego import actualizacion_finalizar as AF, app as aplicacion, componentes_reinicio, procesador, registro


@pytest.mark.parametrize("fallar", [False, True])
def test_el_arranque_no_finaliza_actualizacion_antes_de_construir_app(monkeypatch, fallar):
    entrada = importlib.import_module("main")
    pasos = []
    monkeypatch.setattr(entrada.sys, "argv", ["PuertoBravo.exe"])
    monkeypatch.setattr(entrada, "ya_abierto", lambda: False)
    monkeypatch.setattr(componentes_reinicio, "inicio_seguro", lambda: True)
    monkeypatch.setattr(componentes_reinicio, "aviso", lambda: "")
    monkeypatch.setattr(procesador, "preparar", lambda: True)
    monkeypatch.setattr(procesador, "resumen", lambda: {})
    for nombre in ("iniciar", "cerrar", "info", "excepcion"):
        monkeypatch.setattr(registro, nombre, lambda *args, **kwargs: None)
    class Aplicacion:
        def __init__(self):
            pasos.append("construir")
            if fallar:
                raise RuntimeError("Fallo real del arranque simulado")
        def bucle(self):
            pasos.append("bucle")
    monkeypatch.setattr(aplicacion, "App", Aplicacion)
    monkeypatch.setattr(AF, "al_arrancar", lambda app: pasos.append("finalizar"))
    if fallar:
        with pytest.raises(RuntimeError, match="Fallo real del arranque"):
            entrada.main()
        assert pasos == ["construir"]
    else:
        assert entrada.main() == 0
        assert pasos == ["construir", "finalizar", "bucle"]
