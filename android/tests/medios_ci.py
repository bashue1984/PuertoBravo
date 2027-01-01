"""Pruebas sin salida del catálogo local completas sobre la preparación del APK."""
from pathlib import Path
import json
import sys
import tempfile
from unittest.mock import patch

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
    elegir("Options")
    assert vista["opciones"][0][1] == "Game audio"
    elegir("Game audio")
    assert "Background music, off" in dict(vista["opciones"]).values()
    ir("atras")
    assert vista["opciones"][0][1] == "Game audio"
    ir("atras")
    elegir("Game audio")
    for etiqueta in ("Background music, off", "Music on the radio, off"):
        assert etiqueta in dict(vista["opciones"]).values()
    portada = elegir("Background music, off")["entorno"]
    assert any(f[1].startswith("media/musica/menu/") and f[5] for f in portada)
    ir("pausa")
    assert ir("reanudar")["entorno"] == portada
    assert not any(f[1].startswith("media/musica/") for f in elegir("Background music, on")["entorno"])
    print("Menu music with stopped clock, pause, resume and mute OK")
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
    assert datos["leerSubtitulo"]
    print("Story dialogue channel and simultaneous subtitle speech OK")
    p = app.partida
    from juego import pantallas
    viaje = pantallas.Viaje(app, 70., lambda: None, autobus=True, destino="Centro")
    app.abrir(viaje)
    datos = ir("inicio")
    assert "tecla:f" in dict(datos["opciones"]), datos
    assert any(f[0] == viaje.motor.identificador and f[6] for f in bib.anterior), bib.anterior
    asientos = ir("tecla:f")
    assert asientos["calle"], asientos
    assert dict(asientos["opciones"])["tecla:l"] == "On board"
    assert app.pila[-1].tipo == "autobus"
    assert "opciones" in ir("tecla:l")
    ir("atras")
    assert app.pila[-1].tipo == "autobus"
    ir("tecla:f")
    assert app.pila[-1] is viaje
    ir("aceptar")
    assert app.pila[-1] is p
    p.personas, p.vehiculos = [], []
    x, y = p.pos()
    coche = p.crear_vehiculo("sedan", x, y, 0, None)
    coche.cerrado = False
    asientos = ir("tecla:f")
    assert [texto for _, texto in asientos["opciones"][:2]] == ["Drive", "Board as a passenger"]
    ir(vista["opciones"][1][0])
    assert getattr(app.pila[-1], "tipo", "") == "asiento", (app.pila[-1], vista)
    assert not vista["calle"]
    ir("tecla:f")
    assert app.pila[-1] is p and not p.j.veh
    ir("tecla:f")
    ir(vista["opciones"][0][0])
    assert p.j.veh is coche
    print("Asiento del coche, paseo en el autobús y vuelta a los mandos")
    p._arrancar_ya(coche)
    assert ir("inicio")["enVehiculo"]
    identificador = coche.canal.identificador
    tasas = set()
    ir("pulsar:up")
    comienzo = p.t
    # El bucle de prueba no incluye la espera del reloj de la actividad.
    with patch("original.monotonic", side_effect=[n * .04 for n in range(25)]):
        for _ in range(25):
            ir("impulso")
            motor = next(f for f in bib.anterior if f[0] == identificador)
            assert motor[6], motor
            tasas.add(motor[4])
    ir("soltar:up")
    assert abs(p.t - comienzo - 1) < .0001
    assert len(tasas) >= 3
    print("Motor del conductor: canal único, aceleración y cambio de tono")
    # Primer diario con la interfaz real del móvil. No se inicia otra partida ni se usa otra ciudad.
    from juego import menus_lugares, vidas_epocas
    p.salir_vehiculo(forzado=True)
    p.mision = p.trabajo = None
    p.completadas = ["m01", "nc00"]
    p.cfg["mundo_se_abre"] = False
    p.j.estrellas = 0
    baul = p.lugares["pb_baul_new_calder"]
    p.j.x, p.j.y = baul.x, baul.y
    menus_lugares.salida(p, baul)
    ir("inicio")
    ir(vista["opciones"][0][0])
    assert "1912" in vista["titulo"], vista
    for texto in ("Work on deck", "Stand watch", "Run a drill", "Call a vote", "Explore the Titanic"):
        elegir(texto)
    ir("tecla:l")
    elegir("Iceberg ahead")
    elegir("Change course")
    ir("tecla:f")
    elegir("Play through 1913")
    trayectoria = vidas_epocas.actual(p)["titanic"]["trayectoria"]
    inicial = p.j.dinero
    for anio in range(1913, 1929):
        assert trayectoria["anio"] == anio and str(anio) in vista["titulo"], vista
        elegir("Work on the vehicle")
        for objetivo in ("Assignment.", "Assignment.", "Extra shift."):
            ir("tecla:l")
            elegir(objetivo)
            ir("tecla:return")
        ir("tecla:f")
        elegir("Collect ")
    assert p.j.dinero == inicial + 1680000
    assert trayectoria["fama"] == 100 and len(trayectoria["prensa"]) == 16
    print("Los dieciséis contratos, turnos extra y fama se completan desde el móvil")
    elegir("Command the Ciudad de Brava")
    ir("tecla:l")
    elegir("Bridge. Ask the tug")
    for orden in range(1, 4):
        ir("tecla:return")
        assert trayectoria["ordenes"] == orden
    travesia = vidas_epocas.actual(p)["titanic"]
    assert travesia["salvado"] and travesia["mando"] and travesia["terminada"]
    print("Diario de 1912, votación, salvamento y maniobra en el puente del Ciudad de Brava")
    from juego import reparto
    m = next(m for m in p.datos["misiones"] if m["id"] == "nc01")
    saludo, voces = reparto.dialogo(p, m, 0, m["pasos"][0])
    assert "your last order" in saludo[0][1] and "another trunk" in saludo[2][1], saludo
    assert not voces or not any(voces[:3])
    antes = p.j.dinero
    p.cfg["mod_dinero"] = False
    p.iniciar_mision(m)
    ir("tecla:escape")
    ir("tecla:escape")
    assert p.mision["paso"] == 3
    p.mision["paso"] = 5
    p._siguiente_paso()
    ir("tecla:escape")
    assert p.mision is None and p.j.dinero == antes + 400
    elegir("Honour the old note")
    assert vidas_epocas.actual(p)["pagare_ugarte"]["confianza"] == 50 and p.j.dinero == antes + 100
    print("Saludo de Remedios, pagaré voluntario y confianza en el móvil")
    ir("pausa")
    juego = Original(carpeta)
    assert juego.medios.ajustes["pack"] == "alquimia"
    assert not juego.medios.ajustes["emisoras"] and not juego.medios.ajustes["fondo"]
    print("Audio settings survived a fresh session")
