"""Reloj de menús y canales de vehículos, con fichas sintéticas sin reproducir audio."""
import json
from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app/src/main/python"))
from movil_medios import Biblioteca, lote_sonoro


class Mezcla:
    mono = False
    vols = {"maestro": 1.}

    def __init__(self, biblioteca):
        self.biblioteca = biblioteca
        self.canales = []
        self.sonidos = biblioteca.packs["por_defecto"]

    def sonar(self, nombre, *, cat="efectos", archivo=None, vol=.6, bucle=False, xy=None):
        c = SimpleNamespace(nombre=nombre, bucle=bucle, cat=cat, rate_obj=1.,
                            xy=xy, gl_obj=vol, gr_obj=vol, protegido=False, propio=False,
                            fundido=1., activo=True)
        c.parar = lambda: setattr(c, "activo", False)
        return self.biblioteca.enviar(self, c, [], None, archivo)


class AudioMovil(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        base = Path(carpeta.name)
        indice = base / "medios.json"
        indice.write_text(json.dumps({
            "musica/menu/menu_1.mp3": [160., 4000000],
            "musica/exploracion/uno.mp3": [75., 2000000],
            "sonidos/por_defecto/motor_coche.flac": [1., 44100],
            "sonidos/por_defecto/motor_largo.flac": [12., 550000],
            "sonidos/por_defecto/sirena.flac": [2., 88200],
            "sonidos/por_defecto/pajaros.flac": [1., 44100],
            "sonidos/por_defecto/enlace.flac": [1., 44100],
            **{f"datos/sonidos_meridiano/{nombre}.mp3": [.4, 19800]
               for nombre in ("enlace", "rechazo", "suspension")},
        }), encoding="utf8")
        self.b = Biblioteca(indice, base / "ajustes.json")
        self.mez = Mezcla(self.b)
        self.app = SimpleNamespace(mez=self.mez)
        self.pantalla = SimpleNamespace(pausa_mundo=False)

    def test_picos_de_guias_en_tres_fotogramas_y_una_calle_llena(self):
        for nombre in ("radar", "baliza_destino", "loc_mision", "mision_ok", "marcador_radar"):
            mezcla = [[f"transeunte{i}", .4, 0, 1.] for i in range(16)]
            for izq, der in ((.1, .1), (.2, 1.), (.3, .15)):
                c = SimpleNamespace(nombre=nombre, bucle=False, cat="interfaz", rate_obj=1.,
                                    gl_obj=izq, gr_obj=der)
                self.b.enviar(self.mez, c, mezcla, None, "sonidos/por_defecto/enlace.flac")
            mezcla.extend([["suela", .4, 0., 1., 77], ["paso", .4, 0., 1., 77]])
            entorno = {}
            lote = lote_sonoro(mezcla, entorno)
            self.assertEqual(len(lote), 12)
            self.assertEqual(lote[:2], mezcla[-2:])
            self.assertEqual(entorno["guias"], {"2": [nombre, 1000]})
            self.assertEqual(lote[2][1:], [.5, .8, 1.])
            self.assertEqual(json.loads(json.dumps(lote)), lote)

    def test_ambiente_no_cambia_y_las_guias_largas_comparten_margen(self):
        pista = "sonidos/por_defecto/motor_largo.flac"
        for nombre in ("baliza", "radar", "baliza", "pajaros"):
            self.mez.sonar(nombre, archivo=pista, vol=.8)
        filas = self.filas()
        self.assertEqual(len(filas), 3)
        self.assertEqual(sorted(f[2] for f in filas), [.25, .25, .8])

    def test_senales_de_meridiano_no_sustituyen_otros_efectos(self):
        self.assertEqual(self.mez.sonidos["enlace"], ["sonidos/por_defecto/enlace.flac"])
        for nombre in ("enlace", "rechazo", "suspension"):
            c = self.mez.sonar("meridiano_" + nombre, cat="interfaz")
            self.assertEqual(c.archivo, f"datos/sonidos_meridiano/{nombre}.mp3")

    def filas(self):
        return self.b.entorno(self.app, self.pantalla)["entorno"]

    def test_menu_sin_pulsos_respeta_silencio_y_no_reinicia(self):
        motor = SimpleNamespace(mez=self.mez)
        self.b._fondo(motor, 0, "menu", .4)
        self.assertFalse(self.mez.canales)
        self.b.ajustes["fondo"] = True
        self.b._fondo(motor, 0, "menu", .4)
        primero, = self.filas()
        self.assertTrue(primero[5])
        self.assertEqual(primero[2], .16)
        self.b._fondo(motor, 0, "menu", .4)
        self.assertEqual(self.b.entorno(self.app, self.pantalla), {})
        self.b._fondo(motor, 0, "exploracion", .4)
        calle, = self.filas()
        self.assertFalse(calle[5])
        self.assertNotEqual(primero[0], calle[0])
        self.b.ajustes["fondo"] = False
        self.b._fondo(motor, 0, "menu", .4)
        self.assertEqual(self.filas(), [])

    def test_motor_corto_conserva_canal_al_acelerar(self):
        motor = self.mez.sonar("motor_coche", bucle=True)
        audio = self.b.entorno(self.app, self.pantalla)
        fila, = audio["entorno"]
        self.assertTrue(fila[6])
        self.assertIn(fila[1], audio["precarga"])
        self.assertNotIn("media/sonidos/por_defecto/motor_largo.flac", audio["precarga"])
        motor.rate_obj = 1.7
        motor.gl_obj = .3
        actual, = self.filas()
        self.assertEqual((actual[0], actual[2], actual[4]), (fila[0], .3, 1.7))
        motor.parar()
        self.assertEqual(self.filas(), [])

    def test_conserva_mi_motor_frente_a_ocho_vehiculos_mas_fuertes(self):
        motor = self.mez.sonar("motor_coche", bucle=True, vol=.12)
        for i in range(9):
            self.mez.sonar("sirena", xy=(i, 3), bucle=True, vol=.95)
        filas = self.filas()
        self.assertEqual(len(filas), 8)
        self.assertEqual(filas[0][0], motor.identificador)
        self.pantalla.pausa_mundo = True
        self.assertEqual(self.filas(), [])

    def test_viaje_en_pausa_solo_oye_su_vehiculo(self):
        motor = self.mez.sonar("motor_coche", bucle=True)
        self.mez.sonar("sirena", bucle=True, xy=(5, 5))
        self.pantalla = SimpleNamespace(pausa_mundo=True, motor=motor, canales=[motor])
        fila, = self.filas()
        self.assertEqual(fila[0], motor.identificador)
        self.assertTrue(fila[6])
        self.pantalla = SimpleNamespace(pausa_mundo=True)
        self.assertEqual(self.filas(), [])

    def test_no_se_recortan_grabaciones_largas_ni_ambientes(self):
        self.mez.sonar("motor_largo", bucle=True)
        self.mez.sonar("pajaros", cat="ambiente", bucle=True)
        self.assertEqual([f[6] for f in self.filas()], [False, False])


class AccionesViaje(unittest.TestCase):
    def test_asiento_y_viaje_sin_teclado(self):
        from original import Original
        original = Original.__new__(Original)
        original.menus = SimpleNamespace(Menu=tuple)
        original.mapas = (dict,)
        original.prision = list
        original.interior = SimpleNamespace
        asiento = SimpleNamespace(a_bordo=True, l=SimpleNamespace(nombre="Coach"),
                                  control=SimpleNamespace(vehiculo=lambda: None))
        asiento.tipo = "asiento"
        self.assertFalse(original._movimiento(asiento))
        asiento.tipo = "avion"
        self.assertTrue(original._movimiento(asiento))
        titulo, botones = original._pantalla(asiento)
        self.assertEqual(titulo, "Coach")
        self.assertIn(["tecla:l", "On board"], botones)
        self.assertIn(["tecla:f", "Return to controls or leave"], botones)
        self.assertNotIn("tecla:escape", dict(botones))
        for tecla in ("return", "j", "q", "space", "i"):
            self.assertIn("tecla:" + tecla, dict(botones))
        viaje = type("Viaje", (), {"permite_paseo": True})()
        titulo, botones = original._pantalla(viaje)
        self.assertEqual(titulo, "On board")
        self.assertEqual(dict(botones)["tecla:f"], "Walk around on board")
        self.assertIn("aceptar", dict(botones))
        self.assertIn("atras", dict(botones))
