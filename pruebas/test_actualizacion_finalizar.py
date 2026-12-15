"""La aceptación del actualizador sucede después de construir la aplicación."""
import importlib
from types import SimpleNamespace

import pygame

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


@pytest.mark.parametrize("cancelar", [False, True])
def test_la_limpieza_se_programa_y_la_cancelacion_llega_al_trabajador(monkeypatch, tmp_path, cancelar):
    pasos, voces, pantallas = [], [], []
    monkeypatch.setattr(AF.sys, "argv", ["PuertoBravo.exe", "--tras-actualizar"])
    monkeypatch.setattr(AF.A, "carpeta_programa", lambda: str(tmp_path))
    monkeypatch.setattr(registro, "info", lambda *args, **kwargs: None)
    monkeypatch.setattr(registro, "aviso", lambda *args, **kwargs: None)
    app = SimpleNamespace(pruebas=True, abrir=pantallas.append,
                          cerrar=lambda pantalla: pasos.append("cerrar"),
                          decir=lambda texto, *args: voces.append(texto),
                          son=lambda *args, **kwargs: None)
    def finalizar(programa, argumentos, cancelado=None):
        pasos.append("verificar")
        assert programa == str(tmp_path)
        assert argumentos == ["PuertoBravo.exe", "--tras-actualizar"]
        assert cancelado() is cancelar
        return {"completados": 0 if cancelar else 1, "pendientes": 1 if cancelar else 0,
                "error": "Limpieza cancelada" if cancelar else "", "rutas": []}
    monkeypatch.setattr(AF, "finalizar", finalizar)
    AF.al_arrancar(app)
    assert pasos == [] and len(pantallas) == 1
    tarea = pantallas[0]
    assert tarea.cancelacion_segura and tarea.hilo is None
    if cancelar:
        tarea.tecla(SimpleNamespace(key=pygame.K_ESCAPE))
    tarea.actualizar(0)
    assert pasos == ["verificar", "cerrar"]
    assert tarea.entregada and tarea.hecho
    tarea.paso_fondo()
    assert pasos == ["verificar", "cerrar"]
    terminado = "volverá a intentar" if cancelar else "eliminado sus copias"
    assert sum(terminado in texto for texto in voces) == 1


def test_arranque_normal_sin_recibos_no_abre_tarea(monkeypatch, tmp_path):
    pantallas = []
    monkeypatch.setattr(AF.sys, "argv", ["PuertoBravo.exe"])
    monkeypatch.setattr(AF.A, "carpeta_programa", lambda: str(tmp_path))
    AF.al_arrancar(SimpleNamespace(abrir=pantallas.append))
    assert pantallas == []
