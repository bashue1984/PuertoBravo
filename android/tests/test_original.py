"""Pruebas del juego sin pantalla ni bibliotecas de escritorio."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "android/app/src/main/python"))
from original import Original


class Historia(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.carpeta = Path(carpeta.name)
        self.iniciar()

    def iniciar(self):
        self.original = Original(self.carpeta)
        self.ir("inicio")

    def ir(self, tecla):
        datos = self.original.accion(tecla)
        json.dumps(datos, allow_nan=False)
        if "titulo" in datos:
            self.vista = datos
        return datos

    def elegir(self, nombre):
        tecla = next(k for k, v in self.vista["opciones"] if v.startswith(nombre))
        return self.ir(tecla)

    def empezar(self, genero="As female"):
        self.elegir("New game")
        self.elegir("Dani Roca")
        self.elegir(genero)
        self.assertEqual(self.vista["titulo"], "Story")
        self.assertIn("Puerto Bravo", self.vista["texto"])
        self.elegir("Next line")
        self.elegir("Skip scene")
        self.assertIn("tutorial", self.vista["titulo"])
        self.elegir("No, I know how to play")
        self.assertTrue(self.vista["caminar"])
        self.assertTrue(self.vista["calle"])
        self.assertIn("Calle Mayor", self.vista["texto"])

    def test_foco_hablado_sin_activar_y_seleccion_sincronizada(self):
        primera, segunda = self.vista["opciones"][:2]
        self.assertEqual(primera[1], "New game")
        self.assertEqual(segunda[1], "New game from birth")
        self.assertEqual(primera[0], self.vista["seleccion"])
        mover = segunda[0].replace("fila:", "foco:")
        self.ir(mover)
        self.assertEqual(self.ir("inicio")["seleccion"], segunda[0])
        self.assertEqual(self.ir("arriba")["seleccion"], primera[0])
        self.ir("aceptar")
        self.assertIn("Choose your character", self.vista["titulo"])
        original = self.vista["seleccion"]
        self.ir(mover)
        self.assertEqual(self.ir("inicio")["seleccion"], original)

    def test_recorrido_original_y_continuar(self):
        self.empezar()
        p = self.original.app.partida
        self.assertEqual(p.mundo.id, "puerto_bravo")
        y = p.j.y
        self.ir("arriba")
        self.assertGreater(p.j.y, y)
        y = p.j.y
        self.ir("pulsar:up")
        for _ in range(6):
            self.ir("tick")
        self.ir("soltar:up")
        self.assertGreater(p.j.y, y)
        self.assertFalse(self.original.app.teclas)
        self.ir("pulsar:up")
        self.ir("pausa")
        self.assertFalse(self.original.app.teclas)
        self.assertIn("Health", self.ir("estado")["texto"])
        self.elegir("Phone")
        self.assertFalse(self.vista["calle"])
        self.assertIn("Phone", self.vista["titulo"])
        self.elegir("Next page")
        self.elegir("Previous page")
        self.ir("atras")
        self.elegir("Inventory")
        self.ir("atras")
        self.elegir("Quick save")
        self.assertIn("Quick save", self.vista["texto"])
        self.assertTrue(any((self.carpeta / "data/partidas").glob("partida_1.*")))
        self.iniciar()
        self.elegir("Continue")
        self.assertIn("Game loaded", self.vista["texto"])
        self.assertAlmostEqual(p.j.y, self.original.app.partida.j.y)
        self.ir("atras")
        self.assertEqual(self.vista["titulo"], "Pause")
        self.elegir("Resume")
        self.assertTrue(self.vista["reloj"])

    def test_teclas_voz_sonidos_aislamiento(self):
        with patch("socket.socket.connect", side_effect=AssertionError("Offline")):
            self.assertNotIn("Play on a server", dict(self.vista["opciones"]).values())
            self.assertIn("menu_mover", self.ir("abajo")["sonidos"][0])
            self.assertIn("New game", self.ir("arriba")["texto"])
            self.assertTrue(self.ir("ayuda")["texto"])
            self.empezar("As male")
            self.ir("tecla:m")
            self.assertTrue(self.vista["titulo"].startswith("Phone"))
            self.ir("tecla:escape")
            self.assertIn("Calle Mayor", self.ir("tecla:c")["texto"])
            a = self.original.app
            a.mez.oyente = (0., 0., 0.)
            a.mez.sonar("baliza_frente", xy=(-5., 0.))
            a.mez.sonar("baliza_frente", xy=(5., 0.))
            izq, der = self.original.sonidos[-2:]
            self.assertLess(izq[2], 0.)
            self.assertGreater(der[2], 0.)
            self.assertGreater(izq[1], 0.)

    def test_nombre_y_boton_caducado(self):
        viejo = self.vista["opciones"][0][0]
        self.elegir("New game")
        self.ir(viejo)
        self.assertEqual(self.vista["titulo"], "Choose your character")
        self.elegir("Create your own character")
        self.elegir("First name")
        self.assertTrue(self.vista["escribir"])
        self.assertEqual(self.vista["valor"], "")
        campo = self.vista["campo"]
        self.assertNotIn("Windows", self.vista["texto"])
        self.ir("texto:Ána")
        self.assertIn("First name: Ána", dict(self.vista["opciones"]).values())
        self.elegir("First name")
        self.assertEqual(self.vista["valor"], "Ána")
        self.assertGreater(self.vista["campo"], campo)
        self.ir("atras")
        self.ir("atras")
        self.ir("atras")
        pedir = self.original.menus.EntradaTexto(self.original.app, "Code", lambda v: None,
                                                inicial="privado", secreto=True)
        self.original.app.abrir(pedir)
        self.ir("inicio")
        self.assertTrue(self.vista["secreto"])
        self.assertEqual(self.vista["valor"], "")
        self.assertNotIn("privado", json.dumps(self.vista))
        self.ir("atras")
        self.assertTrue(self.elegir("Exit")["salir"])

    def test_menu_personal_de_prision(self):
        from juego import menus_justicia
        from types import SimpleNamespace
        self.empezar()
        eventos = []
        menu = SimpleNamespace(tecla=eventos.append)
        acciones = menus_justicia.opciones_personales(self.original.app.partida, lambda: menu)
        for opcion in acciones[:2]:
            opcion.accion()
        self.assertEqual([e.key for e in eventos], [ord("m"), ord("m")])
        self.assertTrue(eventos[1].mod)
        self.assertTrue(all(e.nueva_pulsacion for e in eventos))

    def test_infancia(self):
        self.elegir("New game from birth")
        self.elegir("Dani Roca")
        self.elegir("As male")
        self.assertIn("Your childhood", self.vista["titulo"])
        self.elegir("Phone (M)")
        self.assertIn("childhood", self.vista["titulo"])
        self.ir("atras")
        self.assertIn("Your childhood", self.vista["titulo"])

    def test_primer_destino_de_la_historia(self):
        self.empezar("As male")
        p = self.original.app.partida
        self.ir("pulsar:right")
        inicio = p.t
        sonidos = set()
        for _ in range(105):
            datos = self.ir("tick")
            sonidos.update(fila[0] for fila in datos.get("sonidos", []))
        self.ir("soltar:right")
        self.assertAlmostEqual(p.t - inicio, 105 * .075)
        self.assertTrue(any(nombre.startswith("paso_") for nombre in sonidos))
        self.assertTrue(any(nombre.startswith("baliza") for nombre in sonidos))
        self.ir("aceptar")
        self.assertIn("Welcome Home", self.vista["titulo"])
        self.assertTrue(any("La Gaviota" in nombre for _, nombre in self.vista["opciones"]))
