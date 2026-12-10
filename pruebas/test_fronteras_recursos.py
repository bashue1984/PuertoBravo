"""Los fallos de arranque liberan recursos y conservan su excepción y registro."""
import sys
import threading

import pytest

from juego import fuentes_oficiales as F, musica


@pytest.mark.parametrize("operacion", ["lector", "cancion", "tramo"])
@pytest.mark.parametrize("fallar", [False, True])
def test_inicio_radio_conserva_estado_y_error(monkeypatch, operacion, fallar):
    error = RuntimeError("sin recursos para otro hilo")
    anotados, creados = [], []
    class Hilo:
        def __init__(self, **kw):
            self.iniciado = False
            creados.append(self)
        def is_alive(self):
            return self.iniciado
        def start(self):
            if fallar:
                raise error
            self.iniciado = True
    monkeypatch.setattr(musica.threading, "Thread", Hilo)
    monkeypatch.setattr(musica.registro, "excepcion", lambda *a, **kw: anotados.append(sys.exception()))
    r = object.__new__(musica.Radio)
    r._trabajadores, r._carga_lock = set(), threading.Lock()
    r.cancelado = r._carga_activa = r.pendiente = r._leyendo = False
    r._pedido, r._por_cargar, r._larga = 0, None, object()
    atributo = "_cargador" if operacion == "cancion" else "_lector"
    def iniciar():
        if operacion == "lector":
            r._iniciar_lector(lambda: None, atributo)
        elif operacion == "cancion":
            r._pedir("prueba.ogg")
        else:
            r._pedir_trozo(1)
    if fallar:
        with pytest.raises(RuntimeError) as capturado:
            iniciar()
        assert capturado.value is error
        assert anotados and all(e is error for e in anotados)
        assert not r._trabajadores and getattr(r, atributo) is None
        assert not r._carga_activa and not r.pendiente and not r._leyendo
        assert r._por_cargar is None
    else:
        iniciar()
        assert not anotados and r._trabajadores == {creados[0]}
        assert getattr(r, atributo) is creados[0] and creados[0].iniciado
        if operacion == "cancion":
            assert r._carga_activa and r.pendiente and r._por_cargar
        elif operacion == "tramo":
            assert r._leyendo


@pytest.mark.parametrize("respuesta", ["oficial", "ajena", "error", "cierre"])
def test_conexion_cierra_respuesta_rechazada_y_conserva_error(monkeypatch, respuesta):
    url = F.API + "/git/trees/prueba"
    error = RuntimeError("respuesta interrumpida")
    anotados = []
    class Respuesta:
        cerrada = False
        def geturl(self):
            if respuesta in ("error", "cierre"):
                raise error
            return url if respuesta == "oficial" else "https://example.invalid/"
        def close(self):
            self.cerrada = True
            if respuesta == "cierre":
                raise OSError("no se pudo cerrar")
    r = Respuesta()
    monkeypatch.setattr(F.registro, "excepcion", lambda *a, **kw: anotados.append(sys.exception()))
    if respuesta == "oficial":
        assert F._conexion(lambda u: r, url) is r
        assert not r.cerrada and not anotados
    else:
        tipo = OSError if respuesta == "cierre" else RuntimeError if respuesta == "error" else F.ErrorFuentes
        with pytest.raises(tipo) as capturado:
            F._conexion(lambda u: r, url)
        assert r.cerrada and anotados == [error if respuesta == "cierre" else capturado.value]
        if respuesta == "error":
            assert capturado.value is error
