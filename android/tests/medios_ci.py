"""Pruebas sin salida del catálogo local completas sobre la preparación del APK."""
from pathlib import Path
import json
import sys
import tempfile

base = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(base / "generated/python"), str(base / "app/src/main/python")]
from original import Original


def elegir(opcion):
    clave = next((k for k, t in vista["opciones"] if t.startswith(opcion)), None)
    assert clave, (opcion, vista)
    return ir(clave)


def ir(clave):
    global vista
    datos = juego.accion(clave)
    json.dumps(datos, allow_nan=False)
    if datos.get("titulo"):
        vista = datos
    return datos


with tempfile.TemporaryDirectory() as carpeta:
    juego = Original(carpeta)
    from juego import llamadas_comunidad, voces
    bib = juego.medios
    assert len(bib.packs) == 8
    assert set(bib.voces) == {"en", "de", "es", "pl"}
    assert len(bib.fichas) >= 20000
    app = juego.app
    ir("inicio")
    elegir("Game audio")
    assert dict(vista["opciones"]).values()
    for etiqueta in ("Background music, off", "Music on the radio, off"):
        assert etiqueta in dict(vista["opciones"]).values()
    elegir("Sound pack, Original")
    elegir("Alternative")
    sonidos = elegir("Test sound pack")["sonidos"]
    assert any(s[0].startswith("media/sonidos/alternativo/paso_acera0.") for s in sonidos), sonidos
    print("Short pack sample and both music settings OK")
    elegir("Recorded story voices")
    elegir("English")
    lineas = elegir("Test recorded voice")["entorno"]
    assert any(a[1].startswith("media/voces/historia_principal_en/a01_1_1.") for a in lineas), lineas
    assert voces.buscar("a01", 0, 0).startswith("voces/historia_principal_en/")
    print("Recorded voice sample and live line lookup OK")
    ir("atras")
    elegir("New game")
    elegir("Dani Roca")
    elegir("As male")
    assert vista["titulo"] == "Story"
    print("First story screen", vista.get("grabada"), len(vista.get("entorno", [])))
    elegir("Skip scene")
    elegir("No, I know how to play")
    assert vista["calle"]
    canal = app.mez.sonar("sirena", bucle=True, xy=app.partida.pos())
    ir("tick")
    assert canal.activo and any(a[0] == canal.identificador and a[5] for a in bib.anterior)
    canal.parar()
    ir("tick")
    assert not any(a[0] == canal.identificador for a in bib.anterior)
    print("Street loop creation and removal OK")
    clave = llamadas_comunidad.preparar(app.mez, "musulmana")
    assert clave == "llamada_mezquita"
    larga = app.mez.sonar(clave, cat="interfaz")
    assert larga.activo and bib.fichas[larga.archivo][0] > 180
    assert any("llamada_mezquita" in a[1] for a in ir("tick")["entorno"])
    larga.parar()
    print("Uncut mosque call and streamed channel OK")
    elegir("Game audio")
    elegir("Sound pack")
    elegir("Alchemy")
    tomas = {app.mez.sonar("bala_impacto").archivo for _ in range(5)}
    assert len(tomas) > 1 and any("/tomas/" in t for t in tomas)
    print("Multiple alternate takes OK")
    elegir("Music on the radio, off")
    radio = app.radio
    emisora = next(i for i, e in enumerate(radio.emisoras) if e["id"] == "bravo")
    radio.sintonizar(emisora)
    assert radio.canal and radio.canal.activo and radio.canal.archivo.startswith("radio/"), radio.pistas
    elegir("Music on the radio, on")
    assert radio.canal is None and not radio.sonando_ahora()
    radio.apagar()
    elegir("Background music, off")
    app.ambiente.actualizar(.1, "exploracion", .5)
    assert app.ambiente._movil.activo and app.ambiente._movil.archivo.startswith("musica/exploracion/")
    elegir("Background music, on")
    assert not app.ambiente._movil.activo
    print("Radio and background track routing and separate mute OK")
    ir("atras")
    from juego.menus import Dialogo
    frase = voces.buscar("a01", 0, 0)
    app.abrir(Dialogo(app, [("Dani", "Mobile voice.")], voces=[frase]))
    datos = ir("inicio")
    assert datos["grabada"] and any(a[1] == "media/" + frase for a in datos["entorno"])
    assert datos["texto"] and app.pila[-1].canal.activo
    elegir("Skip scene")
    print("Story dialogue channel and suppression of duplicate TTS OK")
    ir("pausa")
    juego = Original(carpeta)
    assert juego.medios.ajustes["pack"] == "alquimia"
    assert not juego.medios.ajustes["emisoras"] and not juego.medios.ajustes["fondo"]
    print("Audio settings survived a fresh session")
