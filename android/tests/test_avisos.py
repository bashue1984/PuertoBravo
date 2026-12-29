"""Cobertura del aviso hablado sin lector de pantalla ni servicio de síntesis."""
import json
import re
import unittest
import wave
from pathlib import Path


FUENTE = Path(__file__).resolve().parents[1] / "app" / "src" / "main"
RECURSOS = FUENTE / "res" / "raw"
JAVA = FUENTE / "java" / "org" / "puertobravo" / "mobile"


class Avisos(unittest.TestCase):
    def test_cada_idioma_tiene_ayuda_local_audible(self):
        traducciones = json.loads((RECURSOS / "idiomas.json").read_text("utf-8"))
        nombres = {f"ayuda_voz_{idioma}" for idioma in {"en", *traducciones}}
        recursos = (JAVA / "AyudaVoz.java").read_text("utf-8")
        self.assertEqual(set(re.findall(r"R[.]raw[.](ayuda_voz_\w+)", recursos)), nombres)
        avisos = set()
        for nombre in nombres:
            with self.subTest(nombre=nombre), wave.open(str(RECURSOS / (nombre + ".wav"))) as pista:
                self.assertEqual((pista.getnchannels(), pista.getsampwidth()), (1, 2))
                self.assertTrue(4 <= pista.getnframes() / pista.getframerate() <= 30)
                datos = pista.readframes(pista.getnframes())
                self.assertEqual(len(datos), pista.getnframes() * 2)
                self.assertGreater(len(set(datos)), 128)
                avisos.add(datos)
        self.assertEqual(len(avisos), len(nombres))

    def test_instrucciones_traducidas(self):
        textos = json.loads((RECURSOS / "idiomas.json").read_text("utf-8"))
        fuente = (JAVA / "PuertoBravo.java").read_text("utf-8")
        avisos = [t for t in re.findall(r'Idioma[.]t[(]"([^"]+)"[)]', fuente)
                  if t.startswith(("On the home screen, hold", "Play Puerto Bravo selected.",
                                   "Using a different offline voice.", "Game speech is unavailable.",
                                   "Tap a button, or swipe"))]
        self.assertEqual(len(avisos), 5)
        for codigo, catalogo in textos.items():
            with self.subTest(idioma=codigo):
                for texto in avisos:
                    self.assertTrue(catalogo[texto].strip())
                    self.assertNotEqual(catalogo[texto], texto)
