"""Gestos y GPS del juego completo en Android."""
import math
import unittest
from unittest.mock import patch
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_original


class Carrera(unittest.TestCase):
    setUp = test_original.Historia.setUp
    iniciar = test_original.Historia.iniciar
    ir = test_original.Historia.ir
    elegir = test_original.Historia.elegir
    empezar = test_original.Historia.empezar
    _calle = test_original.Historia._calle

    def test_gesto_y_ruta_con_el_mismo_ajuste(self):
        p = self._calle()
        origen = p.pos()
        # Una partida que se guardó con la carrera fija del teclado no debe
        # forzar la carrera al desactivarla en la pantalla táctil.
        p.cfg["correr_alternar"] = p.correr_fijo = True
        with patch("original.monotonic") as reloj:
            for automatico in (False, True):
                for correr in (False, True, False):
                    with self.subTest(gps=automatico, correr=correr):
                        p.cfg["correr_por_defecto"] = correr
                        p.j.x, p.j.y = origen
                        p.dist_paso = 0.
                        self.ir("pausa")
                        self.ir("reanudar")
                        reloj.return_value = 200.
                        if automatico:
                            meta = p.j.x, p.j.y + 25.
                            p.fijar_gps(*meta, "Test", callar=True)
                            p.gps["ruta"] = [meta]
                            self.ir("calle:tecla:u")
                            self.assertTrue(p.paseo_auto)
                        else:
                            self.ir("calle:pulsar:up")
                        pasos = []
                        for n in range(48):
                            reloj.return_value = 200. + n / 24
                            pasos.extend(s[3] for s in self.ir("impulso").get("sonidos", ())
                                         if s[0].startswith("paso_") and s[0][-1:] in ("0", "1"))
                        if automatico:
                            self.ir("calle:tecla:u")
                            p.gps = None
                        else:
                            self.ir("soltar:up")
                        self.assertAlmostEqual(math.dist(p.pos(), origen), 12. if correr else 5.2)
                        self.assertEqual(len(pasos), 8 if correr else 6)
                        self.assertTrue(all((tono > 1.1) == correr for tono in pasos), pasos)


if __name__ == "__main__":
    unittest.main()
