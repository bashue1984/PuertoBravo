"""Sustituir la voz de escritorio sin perder canales ni la ayuda de cada opción."""
from pathlib import Path
import sys
import tempfile
import unittest

raiz = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(raiz), str(raiz / "android/app/src/main/python")]
from original import Original


class VozMovil(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.juego = Original(Path(carpeta.name))
        self.inicio = self.juego.accion("inicio")
        self.app = self.juego.app

    def test_posicion_y_ayuda_de_voz(self):
        from juego.menus import Menu, Opcion
        self.juego.configurar_voz(False, True)
        opciones = [Opcion("Play", ayuda="Start a story."), Opcion("Load", ayuda="Pick a save.")]
        self.app.abrir(Menu(self.app, "Choose", opciones))
        vista = self.juego.accion("inicio")
        self.assertNotIn("1 of 3", vista["texto"])
        self.assertIn("Start a story.", vista["texto"])
        segunda = self.juego.accion("tecla:down")
        self.assertNotIn("2 of 3", segunda["texto"])
        self.assertEqual(segunda["texto"].count("Pick a save."), 1)
        self.assertEqual(segunda["ayudas"][vista["seleccion"]], "Start a story.")
        self.juego.configurar_voz(True, False)
        primera = self.juego.accion("tecla:up")
        self.assertIn("1 of 3", primera["texto"])
        self.assertNotIn("Start a story.", primera["texto"])
        self.assertNotIn("ayudas", primera)

    def test_primera_fila_sin_indice_al_volver(self):
        with tempfile.TemporaryDirectory() as carpeta:
            inicio = Original(Path(carpeta), False, True).accion("inicio")
            self.assertIn("New game", inicio["texto"])
            self.assertNotIn("1 of ", inicio["texto"])
            self.assertIn("ayudas", inicio)

    def test_ajustes_de_voz_del_juego(self):
        opcion = next(k for k, v in self.inicio["opciones"] if v == "Options")
        filas = self.juego.accion(opcion)["opciones"]
        boton, = [k for k, nombre in filas if nombre == "Speech settings"]
        self.assertTrue(self.juego.accion(boton)["abrirVoz"])
        self.assertNotIn("abrirVoz", self.juego.accion("inicio"))

    def test_avisos_y_gps_conservan_su_canal(self):
        self.app.voz.decir("Mercado", canal="gps")
        self.app.voz.decir("Llamada", canal="avisos")
        self.app.voz.decir("Nota")
        self.assertEqual(self.juego.accion("inicio")["locuciones"],
                         [["gps", "Mercado"], ["avisos", "Llamada"], ["principal", "Nota"]])
