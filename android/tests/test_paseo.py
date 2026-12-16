"""Pruebas con la misma extracción de las calles que recibe Chaquopy."""
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ANDROID = Path(__file__).resolve().parents[1]


class PruebaPaseo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        paquete = tempfile.TemporaryDirectory()
        cls.addClassCleanup(paquete.cleanup)
        ruta = sys.path[:]
        cls.addClassCleanup(sys.path.__setitem__, slice(None), ruta)
        sys.path[:0] = [str(ANDROID), str(ANDROID / "app/src/main/python"), paquete.name]
        import preparar_mundo
        preparar_mundo.preparar(paquete.name)
        with patch.dict(os.environ, PUERTOBRAVO_IDIOMA="en"):
            import paseo
        cls.paseo = paseo

    def setUp(self):
        privada = tempfile.TemporaryDirectory()
        self.addCleanup(privada.cleanup)
        self.raiz = Path(privada.name)
        self.p = self.paseo.Paseo(self.raiz)

    def hacer(self, clave):
        r = self.p.accion(clave)
        json.dumps(r, allow_nan=False)
        if not r.get("salir"):
            self.assertTrue(r["titulo"].strip())
            self.assertTrue(r["texto"].strip())
            self.assertLessEqual(abs(r["balance"]), 1)
            self.assertEqual(len(r["opciones"]), len(dict(r["opciones"])))
        return r

    def test_ir_a_casa_con_la_cruceta(self):
        self.assertEqual(self.hacer("inicio")["titulo"], "Puerto Bravo")
        self.assertIn("Encarna", self.hacer("entrar/bar_gaviota")["texto"])
        self.assertTrue(self.hacer("atras")["caminar"])
        self.assertLess(self.hacer("rumbo")["balance"], 0)
        for paso in ["oeste"] * 4 + ["norte"] * 5:
            final = self.hacer(paso)
        self.assertEqual(final["efecto"], "llegada")
        self.assertIn("Grandma's Apartment", final["texto"])
        self.assertFalse(self.hacer("entrar/casa_abuela")["caminar"])
        self.hacer("atras")
        self.assertTrue(self.hacer("atras")["salir"])

    def test_reparto_reanudar_cobro_unico_y_bici(self):
        opcion, nombre = self.hacer("trabajo")["opciones"][0]
        self.assertIn("14 euros", nombre)
        self.hacer(opcion)
        self.assertEqual(self.hacer("entregar")["efecto"], "error")
        for _ in range(3):
            self.hacer("seguir")
        posicion = self.p.posicion
        self.p = self.paseo.Paseo(self.raiz)
        self.assertEqual(posicion, self.p.posicion)
        self.assertIn("Deliver to", self.hacer("inicio")["texto"])
        for _ in range(6):
            final = self.hacer("seguir")
        self.assertEqual(final["efecto"], "llegada")
        self.assertEqual(self.hacer("entregar")["efecto"], "dinero")
        self.assertEqual(self.hacer("entregar")["efecto"], "error")
        self.assertIn("14 euros", self.hacer("mochila")["texto"])
        self.hacer("alquilar")
        origen = self.p.posicion
        self.hacer("este")
        self.assertEqual(math.dist(origen, self.p.posicion), 9)
        self.p = self.paseo.Paseo(self.raiz)
        self.assertIn("4 euros", self.hacer("mochila")["texto"])
        self.hacer("bajar")
        self.assertFalse(self.p.d["bicicleta"])

    def test_cancelar_y_viajar_sin_cobrar(self):
        self.hacer(self.hacer("trabajo")["opciones"][0][0])
        self.assertNotIn("ir/villaseca", dict(self.hacer("viajar")["opciones"]))
        self.assertEqual(self.hacer("ir/villaseca")["efecto"], "error")
        self.hacer("trabajo")
        self.hacer("renunciar")
        self.hacer("viajar")
        self.hacer("ir/villaseca")
        self.assertEqual(self.p.ciudad.id, "villaseca")
        self.assertEqual(self.p.d["dinero"], 0)

    def test_limites_y_paredes(self):
        origen = self.p.posicion
        self.assertEqual(self.hacer("sur")["efecto"], "pared")
        self.assertEqual(origen, self.p.posicion)
        self.p.d.update(x=0.0, y=0.0)
        self.p._ruta()
        for _ in range(3):
            self.hacer("sur")
        r = self.hacer("sur")
        self.assertEqual(r["efecto"], "pared")
        self.assertIn("limit", r["texto"])

    def test_todas_las_puertas_con_ruta_a_pie(self):
        self.assertEqual(len(self.p.mapas), 8)
        total = 0
        for mid, ciudad in self.p.mapas.items():
            if mid != self.p.ciudad.id:
                self.hacer("viajar")
                self.hacer("ir/" + mid)
            inicio = self.p.posicion
            for lugar in ciudad.lugares.values():
                with self.subTest(mapa=mid, lugar=lugar.id):
                    total += 1
                    self.assertTrue(ciudad.transitable(lugar.x, lugar.y))
                    self.p.d.update(x=inicio[0], y=inicio[1])
                    self.p._marcar(lugar)
                    for _ in range(650):
                        if self.p._distancia(lugar) <= self.paseo.RADIO:
                            break
                        sentido = self.paseo._sentido(self.p.posicion, self.p.puntos[0])
                        self.assertNotEqual(self.p._paso(sentido)[1], "pared")
                    self.assertLessEqual(self.p._distancia(lugar), self.paseo.RADIO)
                    self.assertIn("entrar/" + lugar.id, dict(self.hacer("inicio")["opciones"]))
        self.assertGreaterEqual(total, 347)

    def test_truco_opcional_y_listas(self):
        self.assertEqual(self.hacer("saltar")["efecto"], "error")
        self.hacer("trucos")
        self.hacer("alternar")
        self.hacer("atras")
        self.hacer("lugares")
        self.hacer("lista/todos/0")
        opcion = self.hacer("lista/todos/1")["opciones"][0][0]
        self.hacer(opcion)
        self.hacer("saltar")
        self.assertEqual(self.p.destino.id, opcion.split("/")[1])
        self.assertEqual(self.p.posicion, (self.p.destino.x, self.p.destino.y))
        self.hacer("trucos")
        self.hacer("alternar")
        self.hacer("atras")
        self.assertNotIn("saltar", dict(self.hacer("inicio")["opciones"]))

    def test_partidas_danadas_y_fallo_al_guardar(self):
        archivo = self.p.archivo
        for cambio in (dict(x=float("nan")), dict(mapa=[]), dict(version=200), dict(y=5e5),
                       dict(x=139, y=259.5), dict(pago=12, encargo="falso")):
            archivo.write_text(json.dumps({**self.p.d, **cambio}), encoding="utf-8")
            self.p = self.paseo.Paseo(self.raiz)
            self.assertIn("could not be read", self.hacer("inicio")["texto"])
        archivo.write_text("{", encoding="utf-8")
        self.p = self.paseo.Paseo(self.raiz)
        self.hacer("oeste")
        antes = archivo.read_bytes()
        origen = self.p.posicion
        with patch.object(os, "replace", side_effect=OSError):
            self.assertIn("undone", self.hacer("oeste")["texto"])
        self.assertEqual(archivo.read_bytes(), antes)
        self.assertEqual(origen, self.p.posicion)
        self.assertEqual(list(self.raiz.iterdir()), [archivo])

    def test_boton_atras_sin_bucles(self):
        for menu in ("lugares", "viajar", "trabajo", "trucos", "mochila", "entrar/bar_gaviota"):
            self.assertFalse(self.hacer(menu)["caminar"])
            self.hacer("ayuda")
            self.hacer("ayuda")
            self.assertFalse(self.hacer("atras")["caminar"])
            self.assertTrue(self.hacer("atras")["caminar"])
            self.assertTrue(self.hacer("atras")["salir"])
