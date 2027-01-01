"""Escenas de Android con grabaciones simuladas y el diálogo real de Puerto Bravo."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

raiz = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(raiz), str(raiz / "android/app/src/main/python")]
from movil_medios import Biblioteca
from original import Original


class EscenasMoviles(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        base = Path(carpeta.name)
        self.pistas = ["voces/historia_principal_en/a01_1_1.ogg", "voces/historia_principal_en/a01_1_2.ogg"]
        indice = base / "medios.json"
        indice.write_text(json.dumps({f: [.01, 100] for f in self.pistas}), encoding="utf8")
        with patch("movil_motor.Biblioteca", lambda _, ajustes: Biblioteca(indice, ajustes)):
            self.juego = Original(base)
        self.app = self.juego.app
        self.juego.accion("inicio")

    def configurar(self, fin=0, hablando=0, leer=True, seguir=True):
        self.juego.configurar_voz(True, False, leer, seguir, fin, hablando)

    def empezar(self, voces=True, escena=True):
        from juego.menus import Dialogo
        self.escena = Dialogo(self.app, [("Uno", "First line."), ("Dos", "Second line.")],
                              voces=self.pistas if voces else None, escena=escena)
        self.app.abrir(self.escena)
        return self.juego.accion("inicio")

    def pulsos(self, n=8):
        return [v for _ in range(n) if (v := self.juego.accion("tick"))]

    def test_espera_a_la_grabacion_y_al_lector(self):
        self.configurar()
        vista = self.empezar()
        self.assertTrue(vista["grabada"] and vista["leerSubtitulo"])
        self.assertIn("First line", vista["texto"])
        self.assertIn("pausaHistoria", dict(vista["opciones"]))
        voz = self.escena.canal
        voz.hasta = 0.  # La carga asíncrona tarda más que la duración de la ficha.
        self.assertFalse(self.pulsos(20))
        self.assertTrue(voz.activo)
        self.configurar(voz.identificador, hablando=1)
        self.pulsos()
        self.assertFalse(voz.activo)
        self.assertEqual(self.escena.i, 0)
        self.configurar(voz.identificador)
        avance, = self.pulsos()
        self.assertTrue(avance["grabada"] and avance["leerSubtitulo"])
        self.assertIn("Second line", avance["texto"])
        self.configurar(voz.identificador)
        self.pulsos()
        self.assertTrue(self.escena.canal.activo)
        self.configurar(self.escena.canal.identificador)
        self.pulsos(20)
        self.assertNotIn(self.escena, self.app.pila)
        self.assertIsInstance(self.app.pila[-1], self.juego.menus.Menu)

    def test_manual_doble_toque_y_aviso_tardio(self):
        inicio = self.empezar()
        self.assertNotIn("pausaHistoria", dict(inicio["opciones"]))
        primera = self.escena.canal.identificador
        segunda = self.juego.accion("aceptar")
        self.assertIn("Second line", segunda["texto"])
        self.assertTrue(segunda["leerSubtitulo"])
        self.configurar(-primera, seguir=False)
        self.assertFalse(self.pulsos())
        self.assertTrue(self.escena.canal.activo)
        self.configurar(self.escena.canal.identificador, seguir=False)
        self.pulsos(30)
        self.assertIs(self.app.pila[-1], self.escena)

    def test_pausar_reanudar_y_saltar(self):
        self.configurar()
        self.empezar()
        anterior = self.escena.canal.identificador
        self.juego.accion("pausaHistoria")
        self.configurar(anterior)
        self.pulsos()
        self.assertTrue(self.escena.pausado)
        self.juego.accion("pausaHistoria")
        self.assertNotEqual(self.escena.canal.identificador, anterior)
        self.juego.accion("atras")
        self.pulsos()
        self.assertNotIn(self.escena, self.app.pila)
        self.assertEqual(self.juego.accion("pausaHistoria"), {})

    def test_error_de_grabacion_recurre_al_texto_una_vez(self):
        self.configurar(leer=False)
        vista = self.empezar()
        self.assertTrue(vista["grabada"])
        self.assertFalse(vista["leerSubtitulo"])
        fallo = -self.escena.canal.identificador
        self.configurar(fallo, leer=False)
        self.assertEqual(self.juego.accion("tick")["texto"], vista["texto"])
        self.configurar(fallo, hablando=1, leer=False)
        self.assertFalse(self.pulsos())
        self.assertEqual(self.escena.i, 0)

    def test_sin_grabaciones_solo_se_avanza_en_escenas(self):
        self.configurar(hablando=1)
        self.empezar(voces=False)
        self.pulsos()
        self.assertEqual(self.escena.i, 0)
        self.configurar()
        self.pulsos(6)
        self.assertEqual(self.escena.i, 1)
        self.juego.accion("atras")
        self.empezar(voces=False, escena=False)
        self.pulsos(40)
        self.assertEqual(self.escena.i, 0)

    def test_lector_externo_espera_estimacion_y_fin_real(self):
        self.configurar(hablando=-1)
        self.empezar()
        self.configurar(self.escena.canal.identificador, hablando=-1)
        self.pulsos(12)
        self.assertEqual(self.escena.i, 0)
        self.pulsos(180)
        self.assertEqual(self.escena.i, 1)
        self.assertTrue(self.escena.canal.activo)
