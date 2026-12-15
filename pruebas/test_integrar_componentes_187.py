"""Integración 1.8.7 en un árbol efímero, con firma Ed25519 real y sin red."""
import base64
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from herramientas import integrar_componentes_187 as H


SEMILLA = bytes(range(32))
TEXTO = "data/idiomas/en/textos.json"
FICHA = "data/idiomas/en/componente.json"
DOC = "data/docs/manual_en.html"
CREDITO = "data/sonidos/genny/CREDITOS.txt"
SONIDO = "data/sonidos/genny/muestra.flac"
VOZ = "data/voces/historia_principal_en/voz.ogg"
MOD = "data/mods/tierra_mansa.pbm"
IDIOMA = {"id": "idioma-en", "version": 19, "requiere_juego": "1.8.7"}


def _zip(entradas):
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for ruta, contenido in entradas.items():
            z.writestr(ruta, contenido)
    return buf.getvalue()


class Integracion(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        raiz = Path(tmp.name).resolve()
        self.fuente = raiz / "fuente"
        self.salida = raiz / "salida"
        self.red = {}
        self.filas = []
        self.musica = {rel: {"sha256": H._sha(rel.encode())} for rel in
                       ("data/musica/exploracion/tema.mp3", "data/radio/noticias.mp3")}
        self.archivo(H.BASE, H._json({"archivos": dict(self.musica, viejo={})}))
        self.archivo(H.INCLUIDOS, H._json({"versiones_autor": {"idioma-en": 18}}))
        self.archivo(TEXTO, H._json({"textos": {"Menú": "Main menu", "Propio": "Community"}}))
        self.archivo(DOC, b"Manual comunitario")
        self.archivo(VOZ, b"voz")
        self.archivo("data/mods/tierra_mansa.json", H._json({"nombre": "Tierra Mansa"}))
        self.archivo(H._extra("sonidos-genny", CREDITO), b"autor\n")
        self.archivo(H._extra("sonidos-genny", SONIDO), b"audio")
        self.archivo("data/radio/player/noticias.mp3", b"personal")
        self.paquete("idioma-en", 19, {FICHA: H._json(IDIOMA), DOC: b"Manual",
                                      TEXTO: H._json({"textos": {"Menú": "Menu"}})})
        self.paquete("sonidos-genny", 10, {CREDITO: b"autor\r\n", SONIDO: b"audio"})
        self.paquete("mod-tierra_mansa", 2, {MOD: H.cifrado.cifrar({"nombre": "Tierra Mansa"})})
        self.paquete("voces-en", 8, {VOZ: b"voz"})
        for destino, atributo, valor in (
                (H, "MINIMAS", {f["id"]: f["version"] for f in self.filas}),
                (H, "CANTIDADES", {}),
                (H.A, "CLAVES_PUBLICAS", (H.ed25519.publica(SEMILLA).hex(),))):
            cambio = patch.object(destino, atributo, valor)
            cambio.start()
            self.addCleanup(cambio.stop)
        self.firmar()

    def archivo(self, rel, datos):
        H._escribir(self.fuente, rel, datos)

    def paquete(self, cid, version, entradas):
        datos = _zip(entradas)
        nombre = f"{cid}_{version}.zip"
        self.red[H.URL + nombre] = datos
        self.filas.append({"id": cid, "version": version, "tipo": cid.split("-")[0],
                           "file": nombre, "size": len(datos), "sha256": H._sha(datos),
                           "espejos": {"github": H.URL + nombre}, "requiere_juego": H.VERSION})

    def firmar(self, **extras):
        m = {"formato": 1, "componentes": self.filas, **extras}
        firma = H.ed25519.firmar(SEMILLA, H.A.serializar_canonico(m))
        m[H.A.CAMPO_FIRMA] = base64.b64encode(firma).decode("ascii")
        self.red[H.URL + H.C.ARCHIVO] = H._json(m)

    def ejecutar(self):
        return H.construir(self.fuente, self.salida, lambda url: BytesIO(self.red[url]))

    def datos_fuente(self):
        return {r.relative_to(self.fuente).as_posix(): r.read_bytes()
                for r in self.fuente.rglob("*") if r.is_file()}

    def test_integra_originales_sin_tocar_la_fusion_ni_la_musica(self):
        antes = self.datos_fuente()
        sha, cantidad, total = self.ejecutar()
        self.assertEqual(sha, H._sha(self.red[H.URL + H.C.ARCHIVO]))
        self.assertEqual((cantidad, total), (4, 9))
        self.assertEqual(antes, self.datos_fuente())
        base = json.loads((self.salida / H.BASE).read_bytes())
        incluidos = json.loads((self.salida / H.INCLUIDOS).read_bytes())
        credito = H._extra("sonidos-genny", CREDITO)
        self.assertEqual({r.relative_to(self.salida).as_posix() for r in self.salida.rglob("*") if r.is_file()},
                         {H.BASE, H.INCLUIDOS, credito})
        self.assertEqual((self.salida / credito).read_bytes(), b"autor\r\n")
        self.assertEqual(base["autor_publicado"]["sha256"], sha)
        self.assertEqual(base["autor_publicado"]["paquetes"]["idioma-en"]["sha256"], self.filas[0]["sha256"])
        self.assertEqual(base["archivos"][TEXTO]["json"], {"textos": {"Menú": "Menu"}})
        self.assertEqual(base["archivos"][DOC]["sha256"], H._sha(b"Manual"))
        self.assertEqual(base["archivos"][VOZ]["sha256"], H._sha(b"voz"))
        self.assertNotIn("viejo", base["archivos"])
        for rel, fila in self.musica.items():
            self.assertEqual(base["archivos"][rel], fila)
        self.assertEqual(incluidos["version_base"], "1.8.7")
        self.assertEqual(incluidos["manifiesto_sha256"], sha)
        self.assertEqual(incluidos["versiones_autor"], H.MINIMAS)
        self.assertEqual(incluidos["componentes"]["sonidos-genny"]["archivos"][CREDITO],
                         {"fuente": credito, "sha256": H._sha(b"autor\r\n")})

    def test_firma_antes_de_pedir_zips(self):
        url = H.URL + H.C.ARCHIVO
        self.red = {url: self.red[url].replace(b"idioma-en", b"idioma-pt")}
        with self.assertRaisesRegex(ValueError, "Firma"):
            self.ejecutar()
        self.assertFalse(self.salida.exists())

    def test_rechaza_mezcla_de_canales_repetidos_ausencias_y_versiones(self):
        originales = self.filas
        for filas in [originales[:-1], originales + originales[:1],
                      [dict(originales[0], tipo="musica")] + originales[1:],
                      [dict(originales[0], requiere_juego="1.8.8")] + originales[1:],
                      [dict(originales[0], version=17)] + originales[1:],
                      [dict(originales[0], espejos={"github": "https://example.org/"})] + originales[1:]]:
            self.filas = filas
            self.firmar()
            with self.assertRaises(ValueError):
                self.ejecutar()
        self.filas = originales
        self.firmar(edicion="comunidad")
        with self.assertRaises(ValueError):
            self.ejecutar()
        self.assertFalse(self.salida.exists())

    def test_ultimo_zip_danado_impide_abrir_incluso_el_primero(self):
        url = H.URL + self.filas[-1]["file"]
        self.red[url] = bytes(len(self.red[url]))
        with patch.object(H.zipfile, "ZipFile", side_effect=AssertionError("Se abrió un ZIP sin verificar")):
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                self.ejecutar()
        self.assertFalse(self.salida.exists())

    def test_ruta_peligrosa_firmada_no_se_extrae(self):
        self.filas.pop()
        self.paquete("voces-en", 8, {"data/voces/../externo.ogg": b"voz"})
        self.firmar()
        with self.assertRaises(H.A.ErrorFirma):
            self.ejecutar()
        self.assertFalse(self.salida.exists())

    def test_sin_salida_parcial_si_falta_fusionar(self):
        for rel in (TEXTO, VOZ, H._extra("sonidos-genny", SONIDO), "data/mods/tierra_mansa.json"):
            ruta = self.fuente / rel
            original = ruta.read_bytes()
            ruta.write_bytes(b"{}")
            with self.assertRaises(ValueError):
                self.ejecutar()
            self.assertFalse(self.salida.exists())
            ruta.write_bytes(original)

    def test_no_escribe_en_fuente_ni_sobre_una_salida_existente(self):
        self.salida.mkdir()
        with self.assertRaises(ValueError):
            self.ejecutar()
        self.salida = self.fuente / "otra"
        with self.assertRaises(ValueError):
            self.ejecutar()


if __name__ == "__main__":
    unittest.main()
