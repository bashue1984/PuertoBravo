"""Recorre la APK recién instalada en un emulador de pruebas sin datos previos."""
import re
import subprocess
import time
import xml.etree.ElementTree as ET

PAQUETE = "org.puertobravo.mobile.preview2"
ACTIVIDAD = PAQUETE + "/org.puertobravo.mobile.PuertoBravo"
ADB = ["adb", "-s", "emulator-5554"]
FALLOS = (
    "isn't responding", "is not responding", "has stopped", "keeps stopping",
    "runtime error", "unable to save", "traceback (most recent call last)", "python error",
    "this action could not run in the android preview",
)
# Cada volcado usa un archivo vacío, de modo que una ventana ocupada no devuelva la pantalla previa.
VOLCAR = (
    'f=$(mktemp /data/local/tmp/puertobravo.XXXXXX) || exit 1; '
    'trap \'rm -f "$f"\' EXIT; uiautomator dump "$f" >/dev/null && cat "$f"'
)


def adb(*args, espera=15):
    r = subprocess.run([*ADB, *map(str, args)], capture_output=True, timeout=espera, check=False)
    if r.returncode:
        raise RuntimeError(f"adb {args[0]} failed: {r.stderr[-300:]!r} {r.stdout[-300:]!r}")
    return r.stdout.decode("utf-8", errors="replace").strip()


def normal(texto):
    return " ".join(texto.casefold().replace("’", "'").split())


def limites(nodo):
    return tuple(map(int, re.findall(r"-?\d+", nodo.get("bounds", ""))))


def texto(nodo):
    return normal(nodo.get("text") or nodo.get("content-desc") or "")


def comprobar_proceso():
    # También detecta una caída seguida de un reinicio automático sin diálogo visible.
    datos = adb("logcat", "-b", "events", "-d", "-s", "am_crash:I", "am_anr:I")
    errores = [l for l in datos.splitlines() if PAQUETE in l]
    if errores:
        raise RuntimeError("Crash or ANR: " + errores[-1][:450])
    errores = adb("logcat", "-b", "main", "-d", "-s", "PuertoBravo:E")
    if "PuertoBravo" in errores:
        raise RuntimeError("PuertoBravo runtime failure: " + errores[-1000:])


def deslizar(nodos, bajar):
    for nodo in nodos:
        if nodo.get("scrollable") != "true":
            continue
        x, y, derecha, abajo = limites(nodo)
        if abajo - y < 140:
            continue
        mitad = (x + derecha) // 2
        margen = (abajo - y) // 5
        inicio, fin = abajo - margen, y + margen
        if not bajar:
            inicio, fin = fin, inicio
        adb("shell", "input", "swipe", mitad, inicio, mitad, fin, 530)
        return True
    return False


def buscar(*frases, boton=None, segundos=25, gestos=False, foco=None, compacto=False):
    """Busca en la jerarquía visible. No repite una pulsación si la respuesta tarda."""
    final = time.monotonic() + segundos
    abajo, limite, ultimo, visible = bool(boton), 0, None, ""
    seleccion = []
    while time.monotonic() < final:
        try:
            raiz = ET.fromstring(adb("shell", VOLCAR))
        except (subprocess.TimeoutExpired, ET.ParseError):
            comprobar_proceso()
            time.sleep(.4)
            continue
        todos = list(raiz.iter("node"))
        nodos = [n for n in todos if n.get("package") == PAQUETE]
        visible = " | ".join(texto(n) for n in nodos if texto(n))
        seleccion = [texto(n) for n in nodos if n.get("selected") == "true" and n.get("clickable") == "true"]
        if any(f in texto(n) for n in todos for f in FALLOS):
            raise RuntimeError("Android error dialog or app failure: " + visible[:460])
        if nodos and all(normal(f) in visible for f in frases) and (foco is None or seleccion == [normal(foco)]):
            if compacto:
                controles = [texto(n) for n in nodos if n.get("clickable") == "true" and n.get("enabled") == "true"
                             and n.get("class") == "android.widget.Button"]
                if not 1 <= len(controles) <= 3:
                    raise AssertionError(f"Expected at most three gesture buttons. Visible: {controles}")
            if boton is None:
                return
            for n in nodos:
                if not (n.get("clickable") == "true" and n.get("enabled") == "true"):
                    continue
                etiqueta = texto(n)
                if etiqueta != normal(boton) and not (boton == "Dani Roca" and etiqueta.startswith("dani roca")):
                    continue
                x, y, derecha, fondo = limites(n)
                if derecha > x and fondo - y >= 20:
                    return (x + derecha) // 2, (y + fondo) // 2
        # Con los gestos del juego, deslizar para buscar cambiaría de pantalla.
        if not gestos and foco is None and limite < 6 and visible != ultimo and deslizar(nodos, abajo):
            ultimo = visible
            limite += 1
            continue
        if visible == ultimo and limite < 6:
            abajo = not abajo
            ultimo = None
            limite += 1
        comprobar_proceso()
        time.sleep(.35)
    raise AssertionError(f"Missing {boton or frases}. Expected focus {foco}, got {seleccion}. Visible: {visible[:1200]}")


def tocar(boton, segundos=25):
    x, y = buscar(boton=boton, segundos=segundos)
    adb("shell", "input", "tap", x, y)


def tecla(codigo):
    adb("shell", "input", "keyevent", "KEYCODE_" + codigo)


def paso(texto):
    print("PASS " + texto, flush=True)


def lanzar(gestos=False):
    salida = adb("shell", "am", "start", "-W", "-n", ACTIVIDAD, espera=60)
    if "Error" in salida or "Status: ok" not in salida:
        raise RuntimeError(salida)
    buscar(boton="Play Puerto Bravo", segundos=50, foco="Play Puerto Bravo" if gestos else None)


def probar_gestos():
    """Recorre los dos modos sin lector, sin teclado y sin pulsar botones por posición."""
    ancho, alto = map(int, re.findall(r"(\d+)x(\d+)", adb("shell", "wm", "size"))[-1])
    x, y = ancho // 2, alto // 2
    largo = min(ancho, alto) // 4

    def deslizar_dedo(dx, dy):
        adb("shell", "input", "swipe", x, y, x + dx * largo, y + dy * largo, 145)

    def doble():
        # Evita dos viajes al host entre los dos toques.
        tap = f"cmd input tap {x} {y}"
        adb("shell", f"{tap} && sleep 0.075 && {tap}")

    def mantener():
        adb("shell", "input", "swipe", x, y, x, y, 1050)

    # Una exploración lenta cambia de selección sin pulsar el botón. Un barrido rápido
    # a la derecha desde Guided city walk daría otro resultado (Language).
    deslizar_dedo(1, 0)
    px, py = buscar(boton="Play Puerto Bravo", foco="Guided city walk", gestos=True, compacto=True)
    densidad = int(re.findall(r"(\d+)", adb("shell", "wm", "density"))[-1]) / 160
    margen = round(25 * densidad)
    adb("shell", "input", "swipe", px - margen, py, px + margen, py, 850)
    buscar(foco="Play Puerto Bravo", compacto=True)
    paso("Slow drag explores a visible control without activating it")

    # Desde el primer control se pasa al último. Un toque aislado silencia la voz sin cambiar la selección.
    deslizar_dedo(-1, 0)
    buscar(foco="Help and credits")
    adb("shell", "input", "tap", x, y)
    buscar(foco="Help and credits")
    deslizar_dedo(1, 0)
    buscar(foco="Play Puerto Bravo")
    deslizar_dedo(1, 0)
    buscar(foco="Guided city walk")
    registro = adb("logcat", "-d", "-s", "PuertoBravo:I")
    if "Spoken gesture focus" not in registro or "Speech route: Android TTS" not in registro:
        raise AssertionError("Missing spoken focus or Android TTS route without touch exploration")
    paso("Gesture focus wraps both ways, single tap keeps selection, Android speech route requested")
    doble()
    buscar("Go west for 10 metres", segundos=60, gestos=True)
    deslizar_dedo(-1, 0)
    buscar("Go west for 7 metres", gestos=True)
    deslizar_dedo(1, 0)
    buscar("Go west for 10 metres", gestos=True)
    doble()
    buscar("Go west for 10 metres", gestos=True)
    deslizar_dedo(0, 1)
    buscar(foco="Play Puerto Bravo")
    paso("Gesture walk moves west and east, exits movement and returns home")

    doble()
    buscar("Main menu", foco="New game", segundos=90, compacto=True)
    deslizar_dedo(1, 0)
    buscar(foco="New game from birth")
    deslizar_dedo(-1, 0)
    buscar(foco="New game")
    doble()
    buscar("Choose your character", gestos=True)
    deslizar_dedo(0, -1)
    buscar("Quick actions", foco="Repeat message", compacto=True)
    for rotulo in ("Previous announcement", "Next announcement", "Speech settings", "Keys"):
        deslizar_dedo(1, 0)
        buscar("Quick actions", foco=rotulo)
    doble()
    buscar("Keys and messages", gestos=True)
    deslizar_dedo(0, 1)
    buscar("Choose your character", gestos=True)

    # Crear el nombre ab sin teclado del sistema. Aún no se guarda el personaje.
    for _ in range(4):
        deslizar_dedo(1, 0)
    buscar(foco="Create your own character")
    doble()
    buscar(foco="First name: not set")
    doble()
    buscar(foco="Add lowercase A")
    doble()
    deslizar_dedo(1, 0)
    buscar(foco="Next character")
    doble()
    deslizar_dedo(-1, 0)
    buscar(foco="Add lowercase B")
    doble()
    for _ in range(10):
        deslizar_dedo(1, 0)
    buscar(foco="Submit", compacto=True)
    doble()
    buscar(foco="First name: ab")
    paso("Spoken character wheel entered and submitted a name without the system keyboard")
    deslizar_dedo(0, 1)
    # Al recuperar el foco del creador, el encabezado puede quedar fuera de la pantalla.
    buscar(foco="Create your own character")
    deslizar_dedo(0, 1)
    buscar("Main menu", gestos=True)
    deslizar_dedo(0, 1)
    buscar(foco="Play Puerto Bravo")
    paso("Gesture story menu, character selection, Quick actions, Keys and Back")

    def botones():
        # El toque directo solo se elige de forma explícita.
        deslizar_dedo(0, -1)
        buscar("Quick actions", foco="Repeat message", compacto=True)
        deslizar_dedo(1, 0)
        buscar(foco="Speech settings")
        deslizar_dedo(1, 0)
        buscar(foco="Gesture help")
        deslizar_dedo(1, 0)
        buscar(foco="Direct touch")
        doble()
        buscar("Direct touch. Hold anywhere", gestos=True)

    # En un emulador sin sintetizador también se comprueba el modo de gestos.
    voz = "Speech synthesis started"
    def arranques():
        return adb("logcat", "-d", "-s", "PuertoBravo:I").count(voz)

    def comprobar_voz(antes):
        if not antes:
            return
        fin = time.monotonic() + 10
        while arranques() <= antes:
            if time.monotonic() > fin:
                raise AssertionError("No speech start after gesture")
            time.sleep(.25)

    botones()
    for _ in range(2):
        antes = arranques()
        mantener()
        buscar(foco="Play Puerto Bravo", compacto=True)
        comprobar_voz(antes)
        antes = arranques()
        deslizar_dedo(1, 0)
        buscar(foco="Guided city walk")
        comprobar_voz(antes)
    paso("Holding restores spoken gestures and repeated holds keep them enabled")
    botones()
    deslizar_dedo(1, 0)
    buscar(foco="Guided city walk")
    deslizar_dedo(-1, 0)
    buscar(foco="Play Puerto Bravo")
    deslizar_dedo(0, -1)
    buscar("Quick actions", foco="Repeat message")
    deslizar_dedo(1, 0)
    buscar(foco="Speech settings")
    deslizar_dedo(1, 0)
    buscar(foco="Gesture help")
    deslizar_dedo(1, 0)
    buscar(foco="Use spoken gestures")
    doble()
    buscar(foco="Play Puerto Bravo", compacto=True)
    paso("Direct touch navigated by swipe and activated the spoken choice by double tap in a dialog")
    botones()
    tocar("Use spoken gestures")
    buscar(foco="Play Puerto Bravo")
    paso("Direct touch remains available by choice and the shortcut restores gestures")
    # Los recorridos siguientes usan el modo de toque directo incluso al reiniciar.
    botones()


def controles():
    """En modo directo, abrir los botones cuando el juego activa el movimiento."""
    ancho, alto = map(int, re.findall(r"(\d+)x(\d+)", adb("shell", "wm", "size"))[-1])
    x, y = ancho // 2, alto // 2
    buscar("Swipe to move", gestos=True, segundos=100)
    adb("shell", "input", "swipe", x, y, x, y, 960)
    buscar("Quick actions", boton="Controls", gestos=True)
    tocar("Controls")
    buscar(boton="Keys", gestos=True)


def paseo():
    tocar("Guided city walk")
    buscar("Go west for 10 metres", segundos=60)
    controles()
    # Un teclado alfabético conectado sustituye la cruceta incluso en algunos emuladores.
    try:
        posicion = buscar(boton="West", segundos=7)
    except AssertionError as fallo:
        if "Missing West." not in str(fallo):
            raise
        posicion = None
    if posicion:
        adb("shell", "input", "tap", *posicion)
    else:
        tecla("DPAD_LEFT")
    buscar("Go west for 7 metres")
    tocar("Status")
    buscar("Go west for 7 metres", "Deliveries completed, 0")
    if posicion:
        tocar("East")
    else:
        tecla("DPAD_RIGHT")
    buscar("Go west for 10 metres")
    paso("Guided walk moved west and east with matching spoken status text")
    tocar("Courier jobs")
    tocar("Grandma's Apartment for 14 euros")
    buscar("Parcel collected for Grandma")
    controles()
    for rumbo in ("west for 7 metres", "west for 4 metres", "west for 1 metre", "north for 15 metres",
                  "north for 12 metres", "north for 9 metres", "north for 6 metres", "north for 3 metres",
                  "At Grandma's Apartment"):
        tocar("Follow route one step")
        buscar(rumbo)
    tocar("Deliver parcel and collect 14 euros")
    buscar("You earned 14 euros", "Balance, 14 euros", gestos=True)
    paso("Nine route steps, arrival and 14 euro payment")
    adb("shell", "am", "force-stop", PAQUETE)
    lanzar()
    tocar("Guided city walk")
    buscar("At Grandma's Apartment", segundos=60)
    controles()
    tocar("Wallet and transport")
    buscar("14 euros. Deliveries completed, 1")
    tecla("BACK")
    buscar("At Grandma's Apartment")
    controles()
    tocar("Home")
    tocar("Guided city walk")
    controles()
    tocar("Status")
    buscar("At Grandma's Apartment", "14 euros. Deliveries completed, 1")
    tocar("Home")
    paso("Position, balance and completed delivery restored after force-stop and Home")


def original():
    tocar("Play Puerto Bravo")
    tocar("New game", segundos=90)
    buscar("Choose your character")
    tocar("Keys")
    buscar("Keys and messages")
    tocar("Close")
    # La orden de Android vuelve antes de que se retire la ventana modal.
    # Comprobar que el juego recuperó el foco antes de enviar Escape.
    buscar("Choose your character")
    tecla("ESCAPE")
    buscar("Main menu")
    paso("Escape returned from character selection after closing Keys")
    tocar("New game")
    tocar("Dani Roca")
    tocar("As male")
    tocar("Skip scene")
    tocar("No, I know how to play")
    controles()
    buscar(boton="Phone", segundos=60)
    buscar(boton="Talk or vehicle jobs")
    buscar(boton="Select target")
    tocar("Keys")
    buscar(boton="Inventory")
    buscar(boton="Talk or vehicle jobs")
    buscar(boton="Vehicle windows")
    tocar("Close")
    paso("Story actions and shortcuts for Talk, Inventory, windows and targeting")
    buscar(boton="Quick save", segundos=45)
    paso("Original menu, Escape, character selection and live game actions")
    tecla("BACK")
    tocar("Resume")
    controles()
    buscar(boton="Phone")
    tocar("Phone")
    buscar("Notifications")
    tecla("BACK")
    controles()
    tocar("Quick save", segundos=45)
    buscar("Quick save")
    adb("shell", "am", "force-stop", PAQUETE)
    lanzar()
    tocar("Play Puerto Bravo")
    tocar("Continue", segundos=90)
    controles()
    buscar(boton="Phone", segundos=60)
    paso("Original story quick save and Continue after force-stop")
    tocar("Home")
    buscar(boton="Guided city walk")
    paso("Android Back, resume and Home")


if __name__ == "__main__":
    if adb("shell", "getprop", "ro.kernel.qemu") != "1":
        raise RuntimeError("Run this test only on a disposable Android emulator")
    if adb("shell", "settings", "get", "secure", "touch_exploration_enabled") == "1":
        raise RuntimeError("Start with touch exploration disabled for the self-voicing tests")
    lanzar(gestos=True)
    probar_gestos()
    tocar("Help and credits")
    buscar("Touch", "Help and credits")
    tocar("Close")
    paso("Launcher and help")
    paseo()
    original()
    comprobar_proceso()
    paso("No errors, Android crashes or ANRs recorded for this package")
