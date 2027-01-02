"""Issue 121 (B6a, B6b, B6c): lo que es protocolo no se traduce. Una cabecera HTTP, el prefijo de la identidad exportada,
las palabras que escribe el instalador en su registro o los nombres de las instrucciones del procesador no se dicen al
jugador: si pasan por tr(), otro idioma los cambia («Portador», «ПБ1-», «ШАГ») y lo que los lee deja de entenderlos."""
import glob
import json
import os
import re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Trozos de protocolo que no pueden ser nunca una clave de un catálogo.
PROTOCOLO = ("Bearer", "PB1-", "Authorization", "x-api-key", "x-goog-api-key", "anthropic-version", "Content-Type", "User-Agent")

# Claves sin ninguna letra minúscula que sí se dicen al jugador, y por eso se pueden traducir. Cualquier otra clave sin
# minúsculas (un código, un prefijo, unas siglas técnicas) tiene que quedarse igual en todos los idiomas, o mejor, no pasar
# por tr(). Si añades una que se dice al jugador, ponla aquí.
MOSTRADAS = {"  GRABADA", "A {casa}", "A {d}, {que}", "A {l}.", "A {metros}, {donde}.", "ABCDEFGHIJKLMNÑOPQRSTUVWXYZÁÉÍÓÚÜ", "DJ: {nombre}", "GPS: {n}",
             "{v:.1f} GB", "{n} KB", "F1"}


def _catalogos():
    rutas = glob.glob(os.path.join(RAIZ, "data", "idiomas", "*", "textos.json"))
    for d in glob.glob(os.path.join(RAIZ, "traduccion", "*")):
        f = os.path.join(d, os.path.basename(d) + ".json")
        if os.path.isfile(f):
            rutas.append(f)
    assert rutas
    for ruta in rutas:
        with open(ruta, encoding="utf-8-sig") as f:
            d = json.load(f)
        yield os.path.relpath(ruta, RAIZ), d.get("textos", d) if isinstance(d.get("textos"), dict) else d


def _sin_palabras(clave):
    resto = re.sub(r"\{[^{}]*\}", "", clave)
    return any(c.isalnum() for c in resto) and not any(c.islower() for c in resto)


def test_ningun_catalogo_traduce_protocolo():
    malas = [(ruta, k) for ruta, d in _catalogos() for k in d if any(p in k for p in PROTOCOLO)]
    assert not malas, malas


def test_una_clave_sin_palabras_no_cambia_al_traducirla():
    malas = []
    for ruta, d in _catalogos():
        for k, v in d.items():
            if isinstance(v, str) and _sin_palabras(k) and k not in MOSTRADAS and v != k:
                malas.append((ruta, k, v))
    assert not malas, malas


def test_el_registro_del_instalador_se_lee_en_cualquier_idioma(tmp_path, monkeypatch):
    from juego import actualizador as A, i18n
    monkeypatch.setattr(i18n, "tr", lambda t: "XX" + t)          # un idioma que lo cambiara todo
    monkeypatch.setattr(A, "tr", i18n.tr)
    ruta = tmp_path / "actualizacion.log"
    ruta.write_text("PASO copiar_nueva\nFALLO paso=copiar_nueva codigo=8 motivo=copia\nSERVIDOR relanzado tipo=consola estado=parado\n"
                    "TERMINADA mal\n", encoding="utf-8")
    r = A.leer_registro_instalador(str(ruta))
    assert r["bien"] is False and r["paso"] == "copiar_nueva" and r["codigo"] == 8 and r["relanzados"] == ["consola"] and r.get("parados") == 1


def test_el_procesador_usa_los_nombres_de_siempre():
    from juego import procesador
    assert ("SSE4.1", 37) in procesador.INSTRUCCIONES and "SSE4.2" in procesador.NECESARIAS
