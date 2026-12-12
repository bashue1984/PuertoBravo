"""Un canal creado en 2D puede moverse sin romper la mezcla espacial real."""
import numpy as np
import pytest

from juego.audio import Mezclador, SR


@pytest.mark.parametrize("bucle", [False, True])
def test_canal_movido_a_3d_suena_como_un_canal_espacial_de_origen(bucle):
    muestra = (.2 * np.sin(np.arange(4410, dtype=np.float32) * (2 * np.pi * 3000 / SR))).astype(np.float32)
    mezcla = Mezclador(dispositivo=False)
    referencia = Mezclador(dispositivo=False)
    try:
        for m in (mezcla, referencia):
            m.registrar("motor_prueba", muestra)
            m.situar_oyente(0, 0, 0)
        c = mezcla.sonar("motor_prueba", bucle=bucle)
        assert c.apag is None and c.xy is None
        c.mover(0, -8)
        esperado = referencia.sonar("motor_prueba", bucle=bucle, xy=(0, -8))
        mezcla.actualizar()
        referencia.actualizar()
        assert c.muf_obj > .02 and c.apag is not None
        assert np.array_equal(c.apag, esperado.apag)
        # El primer bloque completa el fundido y la transición desde el sonido 2D.
        assert np.isfinite(mezcla.render(256)).all()
        assert np.isfinite(referencia.render(256)).all()
        salida, otra = mezcla.render(256), referencia.render(256)
        assert salida.shape == (256, 2) and np.isfinite(salida).all()
        assert np.max(np.abs(salida)) > 0
        assert np.allclose(salida, otra, atol=1e-6)
        filtrado = c.apag
        c.mover(4, -8)
        mezcla.actualizar()
        assert c.apag is filtrado
        assert np.isfinite(mezcla.render(256)).all()
    finally:
        mezcla.cerrar()
        referencia.cerrar()


def test_canal_estereo_movido_conserva_sus_dos_canales():
    muestra = np.full((4410, 2), (.1, .2), dtype=np.float32)
    mezcla = Mezclador(dispositivo=False)
    try:
        mezcla.registrar("motor_estereo_prueba", muestra)
        c = mezcla.sonar("motor_estereo_prueba", bucle=True)
        c.mover(4, -8)
        mezcla.actualizar()
        assert c.apag is None and c.estereo
        salida = mezcla.render(256)
        assert salida.shape == (256, 2) and np.isfinite(salida).all()
        assert np.max(np.abs(salida)) > 0
    finally:
        mezcla.cerrar()
