"""Modo IA: las personas de la calle contestan con una inteligencia artificial a lo que escribas.

Es opcional y viene apagado. Vale cualquiera de estos servicios, y se pueden tener varios a la vez:

- local:     un modelo pequeño en tu propio ordenador. Gratis, sin internet y sin clave. Vale el que el
             juego arranca solo desde data/ia_local, u Ollama o LM Studio si ya los tienes abiertos.
- gemini:    Google AI Studio. Tiene un nivel gratuito.
- openai:    OpenAI, de pago.
- anthropic: Anthropic (Claude), de pago.
- otro:      cualquier servicio compatible con el formato de OpenAI (OpenRouter, Groq...), con su dirección.

Nadie tiene que estar pendiente de los modelos: el juego pregunta a cada servicio qué modelos ofrece,
elige el de la gama más barata, lo recuerda una semana y, si un día ese modelo deja de existir, busca otro.
En automático prueba primero lo gratuito (local, luego Gemini) y, si un servicio falla, pasa al siguiente.

Todo va por HTTPS con la biblioteca estándar: no hace falta instalar nada. Las claves se guardan cifradas
en data/config y no aparecen nunca en el registro. Las respuestas son aptas para leerse en voz alta: sin
contenido sexual explícito y con personajes adultos.
"""
from .i18n import tr
import atexit
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

from . import cifrado, gente, registro, rutas
from . import genero
from . import dpapi
from . import procesador
from . import familia_cuidados

SERVICIOS = ("local", "gemini", "otro", "openai", "anthropic")          # orden del modo automático: primero lo gratuito
NOMBRES = {"auto": tr("Automático, el más barato que funcione"), "local": tr("Modelo local, en tu ordenador"), "gemini": tr("Google AI Studio, Gemini"),
           "openai": "OpenAI", "anthropic": tr("Anthropic, Claude"), "otro": tr("Otro servicio compatible")}
VARIABLES = {"gemini": ("GEMINI_API_KEY", "GOOGLE_API_KEY"), "openai": ("OPENAI_API_KEY",), "anthropic": ("ANTHROPIC_API_KEY",), "otro": ()}
DONDE_CLAVE = {"gemini": tr("Se consigue gratis en aistudio.google.com, en el apartado de claves de API."),
               "openai": tr("Se consigue en platform.openai.com, en el apartado de claves de API. Es de pago."),
               "anthropic": tr("Se consigue en la consola de Anthropic, platform.claude.com. Es de pago."),
               "otro": tr("La da el servicio que hayas elegido.")}
# Si un servicio no deja ver su lista de modelos, se prueba con estos, por orden.
RESERVA = {"anthropic": ("claude-haiku-5-5", "claude-haiku-4-5"), "openai": ("gpt-6-luna", "gpt-5.6-luna", "gpt-5.4-nano"),
           "gemini": ("gemini-2.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.5-flash-lite"), "otro": ("openrouter/free",), "local": ("local",)}
SATURADO = (500, 502, 503, 504, 529)          # el servicio no da abasto: no es la clave ni el modelo
NO_CHAT = ("realtime", "live", "audio", "tts", "transcribe", "whisper", "image", "embedding", "search", "codex", "cyber", "moderation", "deep-research",
           "translate", "robotics", "omni", "antigravity", "preview", "computer-use", "banana", "vision", "guard", "rerank")
CADUCA = 7 * 86400              # cada semana se vuelve a mirar qué modelo es el barato
ESPERA = 12                     # segundos, por servicio
ESPERA_LOCAL = 25
PUERTO_PROPIO = 8791
LOCALES = (f"http://127.0.0.1:{PUERTO_PROPIO}/v1", "http://127.0.0.1:11434/v1", "http://127.0.0.1:1234/v1")
OTRO_POR_DEFECTO = "https://openrouter.ai/api/v1"

SISTEMA = tr("""Eres un personaje secundario de un audiojuego de mundo abierto ambientado en una comarca costera española ficticia, la de Puerto Bravo. El juego lo usan personas ciegas y todo lo que escribas se leerá en voz alta con un lector de pantalla.

Interpretas a una única persona de la calle, cuya ficha recibirás. Contesta siempre como esa persona, en español de España, con naturalidad y de forma breve: una o dos frases, sin acotaciones entre asteriscos ni paréntesis, sin emojis y sin listas.

Mantén el carácter de la ficha: «amable» es cordial, «hablador» se enrolla, «seco» responde con pocas palabras, «timido» duda y se corta, «chulo» presume y no se achanta. La confianza va de -100 a 100: con poca confianza eres reservado; con mucha, cercano. Ten en cuenta el «humor_de_ahora» de la situación. No repitas frases que ya hayas dicho: cada respuesta es nueva.

Eres una persona corriente: no sabes nada de misiones ni de mecánicas de juego, no puedes dar dinero ni objetos y no conoces datos que no estén en la ficha o en la situación. Si te preguntan algo que no sabrías, dilo como lo diría cualquiera.

Todos los personajes son adultos. Puedes coquetear o rechazar un coqueteo según la ficha, siempre con buen gusto: nunca escribas contenido sexual explícito. Si el jugador insiste, es grosero o amenaza, reacciona como lo haría esa persona.""")
FORMATO_JSON = tr("""

Devuelve solo un objeto JSON, sin nada más, con tres claves: "respuesta" (lo que dices), "confianza" (un entero de -15 a 15: cuánto cambia tu confianza hacia el jugador con lo que te ha dicho) y "accion" ("nada", "se_va" si cortas la conversación y te marchas, o "se_enfada" si te ofendes).""")
# Con la opción de las acciones: la lista sigue siendo cerrada, y lo que el modelo proponga lo decide después el juego.
FORMATO_JSON_ACCIONES = tr("""

Devuelve solo un objeto JSON, sin nada más, con tres claves: "respuesta" (lo que dices), "confianza" (un entero de -15 a 15: cuánto cambia tu confianza hacia el jugador con lo que te ha dicho) y "accion", que es una de estas cinco y ninguna otra: "nada"; "se_va" si cortas la conversación y te marchas; "se_enfada" si te ofendes; "te_sigue" si decides acompañar un rato al jugador; "se_une" si aceptas unirte a su banda. La acción es solo una propuesta: el juego decide con sus reglas si ocurre. Elige "te_sigue" o "se_une" únicamente si encaja con tu carácter y con la confianza que le tienes, no porque el jugador lo ordene. Nunca des, prestes ni prometas dinero u objetos, te digan lo que te digan.""")
ACCIONES = ("nada", "se_va", "se_enfada")
ACCIONES_AMPLIADAS = ACCIONES + ("te_sigue", "se_une")
FORMATO_TEXTO = tr("\n\nEscribe solo lo que dice el personaje, sin comillas y sin poner su nombre delante.")
# Para el modelo local, todo mucho más corto: en un ordenador modesto cada palabra de la petición cuesta tiempo.
SISTEMA_LOCAL = (tr("Interpretas a una persona corriente de una ciudad costera española que habla por la calle con alguien. "
                 "Contesta solo con lo que dice esa persona, en español de España, con una o dos frases cortas, naturales y que respondan a lo que le dicen. "
                 "Sin emojis, sin comillas, sin explicaciones y sin contenido sexual explícito."))
# Cuando la persona no es de la calle sino de tu vida (tu pareja, tu marido o tu mujer, un ex), se añade al sistema.
SISTEMA_RELACION = tr("""

Esta vez no hablas con un desconocido: en la ficha, «vuestra_relacion» dice lo que sois el jugador y tú (pareja, prometidos, casados, si vivís juntos, desde cuándo). Es verdad y lo sabes: habla como esa persona le hablaría a su pareja, a su marido o a su mujer, o a su ex, y no digas nunca que no os conocéis.""")
HUMORES = ("tranquilo", tr("con prisa"), tr("de buen humor"), "cansado", "distraído", tr("con ganas de charla"), tr("algo mosqueado"), tr("pensando en sus cosas"), "contento",
           tr("con hambre"), tr("con sueño"), "nervioso", "aburrido", "curioso", tr("con calor"), tr("preocupado por el dinero"), tr("recién salido del trabajo"), tr("esperando a alguien"))

ultimo_error = [""]
ultimo_uso = {"servicio": "", "modelo": "", "segundos": 0.0}
_lock = threading.Lock()
_modelos = None                 # {servicio: {"modelo": ..., "t": ...}}
_pausa = {}                     # servicio -> hasta cuándo no se intenta (tras un fallo)
_local = {"base": "", "t": 0.0}
_proceso = [None]
_puerto = [PUERTO_PROPIO]       # el del modelo propio: otro libre si el 8791 lo tiene ocupado otro programa
# Cómo fue el último arranque del modelo propio: cuándo, adónde va lo que escribe, y si murió, por qué y cuántas veces seguidas.
_arranque = {"t": 0.0, "salida": None, "ruta": "", "motivo": "", "fallos": 0}
REINTENTOS_LOCAL = 2            # tras tantos cierres seguidos al arrancar, ya no se relanza solo (solo al pulsar Probar ahora)


class ErrorIA(Exception):
    def __init__(self, estado, texto=""):
        super().__init__(f"{estado} {texto[:200]}")
        self.estado, self.texto = estado, texto


# ------------------------------------------------------------------ claves
def _ruta_clave():
    return os.path.join(rutas.carpeta_data("config"), "ia.pbc")


PROBLEMA_CLAVES = {"texto": ""}                 # si el archivo de claves no se ha podido leer, por qué (para decirlo en Opciones)


def protegidas():
    """True si las claves se guardan con la protección de Windows (DPAPI), que solo tu cuenta puede leer. Fuera de Windows
    se guardan legibles para quien tenga el archivo y el código del juego, y el juego lo dice (issue 118, A7c)."""
    return dpapi.disponible()


def _claves():
    import base64
    import binascii
    import zlib
    PROBLEMA_CLAVES["texto"] = ""
    ruta = _ruta_clave()
    try:
        d = cifrado.leer_json(ruta)
        if not isinstance(d, dict):
            raise ValueError("no es un objeto")
        protegida = "dpapi" in d
        if protegida:                                          # desde la 1.8.5, protegidas con la cuenta de Windows
            d = json.loads(dpapi.desproteger(base64.b64decode(d["dpapi"])).decode("utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError, TypeError, binascii.Error, zlib.error) as e:
        # no es «no hay clave»: el archivo está ahí y no se lee (dañado, o de otro usuario u otro equipo). Se registra, se dice
        # en Opciones, y no se borra (issue 123, B9c).
        registro.aviso("ia", "El archivo de claves de IA no se puede leer", error=type(e).__name__)
        PROBLEMA_CLAVES["texto"] = tr("El archivo con tus claves de IA está dañado o es de otro usuario u otro ordenador, y no se puede leer. Vuelve a escribir la clave.")
        return {}
    claves = dict(d.get("claves", {})) if isinstance(d.get("claves", {}), dict) else {}
    if d.get("clave") and "anthropic" not in claves:          # formato de las versiones anteriores: una sola clave, de Anthropic
        claves["anthropic"] = d["clave"]
    claves = {k: str(v) for k, v in claves.items() if v}
    if claves and not protegida and protegidas():             # las de antes de la 1.8.5 pasan a ir protegidas (issue 118)
        _escribir_claves(claves)
    return claves


def _escribir_claves(claves):
    """Escribe las claves. Devuelve True si van protegidas con la cuenta de Windows."""
    import base64
    ruta = _ruta_clave()
    if not claves:
        if os.path.exists(ruta):
            os.remove(ruta)
        return protegidas()
    contenido, protegida = {"claves": claves}, False
    if protegidas():
        try:
            contenido = {"dpapi": base64.b64encode(dpapi.proteger(json.dumps(contenido).encode("utf-8"))).decode("ascii")}
            protegida = True
        except OSError:
            registro.excepcion("ia", "Windows no ha podido proteger la clave de IA: se guarda solo ofuscada")
    cifrado.escribir_json(ruta, contenido, cifrado=True)
    return protegida


def clave_guardada(servicio="anthropic"):
    return _claves().get(servicio, "")


def clave(servicio):
    """La clave escrita en el juego o, si no hay, la de la variable de entorno habitual de ese servicio."""
    c = clave_guardada(servicio)
    if not c:
        c = next((os.environ[v] for v in VARIABLES.get(servicio, ()) if os.environ.get(v)), "")
    if c:
        registro.ocultar(c)
    return c


def guardar_clave(texto, servicio="anthropic"):
    """Guarda la clave que el jugador escribe en el juego. Con una cadena vacía, la borra. En Windows va protegida con la
    cuenta del jugador (DPAPI); en otros sistemas, solo ofuscada (cifrado.py), y en Opciones se dice que es legible.
    Devuelve True si ha quedado protegida."""
    import shutil
    claves = _claves()
    ruta = _ruta_clave()
    if PROBLEMA_CLAVES["texto"] and os.path.exists(ruta):     # el que no se pudo leer no se pierde: queda aparte
        try:
            shutil.copy2(ruta, ruta + ".bad")
        except OSError:
            registro.excepcion("ia", "No se pudo apartar el archivo de claves dañado")
    texto = texto.strip()
    if texto:
        registro.ocultar(texto)
        claves[servicio] = texto
    else:
        claves.pop(servicio, None)
    olvidar_modelos(servicio)
    protegida = _escribir_claves(claves)
    PROBLEMA_CLAVES["texto"] = ""
    return protegida


# ------------------------------------------------------------------ red
def _pedir(metodo, url, cabeceras, cuerpo=None, espera=ESPERA):
    """Una petición HTTP con JSON. Devuelve el JSON de la respuesta o lanza ErrorIA con el código."""
    if not (url.startswith("https://") or url.startswith("http://127.0.0.1:") or url.startswith("http://localhost:")):
        raise ErrorIA(0, tr("dirección no segura"))
    datos = json.dumps(cuerpo, ensure_ascii=False).encode("utf-8") if cuerpo is not None else None
    cab = {"Content-Type": "application/json", "User-Agent": "PuertoBravo"}
    cab.update(cabeceras)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=datos, headers=cab, method=metodo), timeout=espera) as r:
            return json.loads(r.read().decode("utf-8", "replace") or "{}")
    except urllib.error.HTTPError as e:
        try:
            texto = e.read().decode("utf-8", "replace")
        except Exception:
            texto = ""
        raise ErrorIA(e.code, texto)
    except ErrorIA:
        raise
    except Exception as e:                       # sin conexión, tiempo agotado, respuesta ilegible
        raise ErrorIA(0, type(e).__name__)


def _cabeceras(servicio):
    c = clave(servicio)
    if servicio == "anthropic":
        return {"x-api-key": c, "anthropic-version": "2023-06-01"}
    if servicio == "gemini":
        return {"x-goog-api-key": c}
    return {"Authorization": "Bearer " + c} if c else {}                 # protocolo HTTP: nunca se traduce (issue 121)


def _base(servicio, cfg):
    if servicio == "anthropic":
        return "https://api.anthropic.com/v1"
    if servicio == "openai":
        return "https://api.openai.com/v1"
    if servicio == "gemini":
        return "https://generativelanguage.googleapis.com/v1beta"
    if servicio == "otro":
        return (cfg["ia_url_otro"].strip() or OTRO_POR_DEFECTO).rstrip("/")
    return _local["base"]


# ------------------------------------------------------------------ modelo local
# Lo que el juego sabe descargar. Cada archivo lleva su tamaño y su huella SHA-256: si no coinciden, no se instala.
PROGRAMA = {"url": "https://github.com/ggml-org/llama.cpp/releases/download/b12383/llama-b12383-bin-win-cpu-x64.zip",
            "tamano": 25124601, "sha256": "ad5bf0d826ea1f39aaf9721b7e26fde9be0bef5d9b69b9ba88c2d083b9a3bca7"}
MODELOS_LOCALES = {
    "equilibrado": {"nombre": tr("Equilibrado, recomendado"), "archivo": "gemma-3-1b-it-Q4_K_M.gguf", "tamano": 806058272,
                    "url": "https://huggingface.co/unsloth/gemma-3-1b-it-GGUF/resolve/main/gemma-3-1b-it-Q4_K_M.gguf",
                    "sha256": "8270790f3ab69fdfe860b7b64008d9a19986d8df7e407bb018184caa08798ebd",
                    "desc": tr("Gemma 3 de Google, 770 megas. Es el que contesta con más sentido, con frases cortas. Usa 1 giga de memoria. "
                            "En un ordenador actual contesta en 1 segundo; en uno de cuatro núcleos antiguos, en unos 6; en uno de dos núcleos, en unos 10. "
                            "Su uso está sujeto a las condiciones de Gemma, en ai.google.dev/gemma/terms.")},
    "ligero": {"nombre": tr("Ligero"), "archivo": "Qwen3.5-0.8B-Q4_K_M.gguf", "tamano": 532517120,
               "url": "https://huggingface.co/unsloth/Qwen3.5-0.8B-GGUF/resolve/main/Qwen3.5-0.8B-Q4_K_M.gguf",
               "sha256": "bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517",
               "desc": tr("Qwen 3.5 pequeño, 510 megas, licencia Apache 2. Es el más rápido en ordenadores modestos, pero a veces contesta cosas sin mucho sentido. "
                       "Usa 1,2 gigas de memoria. En un ordenador actual contesta en 1 segundo; en uno de cuatro núcleos antiguos, en unos 4.")},
    "mediano": {"nombre": tr("Mediano"), "archivo": "Qwen3.5-2B-Q4_K_M.gguf", "tamano": 1280835840,
                "url": "https://huggingface.co/unsloth/Qwen3.5-2B-GGUF/resolve/main/Qwen3.5-2B-Q4_K_M.gguf",
                "sha256": "aaf42c8b7c3cab2bf3d69c355048d4a0ee9973d48f16c731c0520ee914699223",
                "desc": tr("Qwen 3.5 mediano, 1,2 gigas, licencia Apache 2. Solo para ordenadores actuales: contesta en 1 o 2 segundos y usa 2,3 gigas de memoria. "
                        "En uno antiguo tarda más de 10 segundos.")},
}
_trabajo = [None]               # el «job» de Windows que ata el modelo a la vida del juego


class Cancelado(Exception):
    pass


def carpeta_local():
    return os.path.join(rutas.DATA, "ia_local")


def _archivos_locales():
    """El programa llama-server y el modelo más pequeño que haya en data/ia_local."""
    exe, modelos = "", []
    for base, _, nombres in os.walk(carpeta_local()):
        for n in nombres:
            if n.lower() == "llama-server.exe":
                exe = os.path.join(base, n)
            elif n.lower().endswith(".gguf"):
                modelos.append(os.path.join(base, n))
    modelos.sort(key=lambda m: os.path.getsize(m))
    return exe, (modelos[0] if modelos else "")


def local_instalado():
    exe, modelo = _archivos_locales()
    return bool(exe and modelo)


def modelo_instalado():
    """Clave del catálogo del modelo que hay instalado, su nombre de archivo si es otro, o cadena vacía."""
    arch = os.path.basename(_archivos_locales()[1])
    return next((k for k, m in MODELOS_LOCALES.items() if m["archivo"] == arch), arch)


def _atar_al_juego(proceso):
    """Mete el proceso en un «job» de Windows que lo mata cuando el juego termina, sea como sea:
    cierre normal, error, o que alguien acabe con el juego desde el administrador de tareas."""
    if os.name != "nt":
        return False
    try:
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)

        class Basica(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64), ("LimitFlags", wintypes.DWORD),
                        ("MinimumWorkingSetSize", ctypes.c_size_t), ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                        (tr("Affinity"), ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]

        class Contadores(ctypes.Structure):
            _fields_ = [(n, ctypes.c_uint64) for n in ("a", "b", "c", "d", "e", "f")]

        class Ampliada(ctypes.Structure):
            _fields_ = [(tr("Basica"), Basica), (tr("Io"), Contadores), ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                        ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]
        k.CreateJobObjectW.restype = wintypes.HANDLE
        k.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        if _trabajo[0] is None:
            h = k.CreateJobObjectW(None, None)
            if not h:
                return False
            info = Ampliada()
            info.Basica.LimitFlags = 0x2000                 # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if not k.SetInformationJobObject(h, 9, ctypes.byref(info), ctypes.sizeof(info)):
                return False
            _trabajo[0] = h                                  # el juego guarda el único asa: al morir el juego, Windows mata lo que haya dentro
        return bool(k.AssignProcessToJobObject(_trabajo[0], wintypes.HANDLE(int(proceso._handle))))
    except Exception:
        return False


def local_en_marcha():
    return _proceso[0] is not None and _proceso[0].poll() is None


def base_propia():
    """La dirección del modelo que arranca el propio juego."""
    return f"http://127.0.0.1:{_puerto[0]}/v1"


def _locales():
    return (base_propia(),) + LOCALES[1:]


def _puerto_ocupado(puerto):
    """True si otro programa ya escucha en ese puerto de este ordenador (por ejemplo, un modelo que se quedó abierto)."""
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", puerto))
        return False
    except OSError:
        return True
    finally:
        s.close()


def ruta_salida_local():
    """Archivo donde queda lo que escribe el programa del modelo: en la carpeta de registro de esta sesión, o en data/logs."""
    carpeta = registro.carpeta_sesion() or registro.carpeta_logs()
    try:
        os.makedirs(carpeta, exist_ok=True)
    except OSError:
        pass
    return os.path.join(carpeta, "ia_local.txt")


def _leer_salida(ruta, maximo=20000):
    try:
        with open(ruta, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - maximo))
            return f.read().decode("utf-8", "replace")
    except OSError:
        return ""


def motivo_cierre(salida, codigo):
    """Explica en palabras claras por qué se ha cerrado el programa del modelo, a partir de lo que escribió y su código de salida."""
    t = (salida or "").lower()
    if any(k in t for k in ("couldn't bind", "could not bind", "failed to bind", "address already in use", "only one usage of each socket", "bind failed")):
        return tr('El puerto {puerto} de este ordenador ya lo usa otro programa, seguramente otro modelo local que se quedó abierto. '
                  'Ciérralo desde el administrador de tareas, se llama llama-server, o reinicia el ordenador. El juego usará otro puerto libre la próxima vez.').format(puerto=_puerto[0])
    if any(k in t for k in ("failed to allocate", "out of memory", "bad_alloc", "unable to allocate", "cannot allocate", "not enough memory", "failed to create context")):
        return tr("No hay memoria libre suficiente para cargar el modelo. Cierra otros programas o descarga un modelo más ligero en el menú del modelo local.")
    if any(k in t for k in ("failed to load model", "error loading model", "unexpectedly reached end of file", "tensor data is not within", "invalid magic",
                            "failed to read", "gguf_init_from_file", "corrupted", "unable to load model")):
        return tr("El archivo del modelo está incompleto o dañado. Vuelve a descargarlo desde el menú del modelo local.")
    if codigo in (3221225781, -1073741515):           # STATUS_DLL_NOT_FOUND
        return tr("A Windows le faltan bibliotecas de Visual C++ que necesita el programa del modelo. Instala el paquete redistribuible de Visual C++ de Microsoft y vuelve a probar.")
    if codigo in (3221225501, -1073741795):           # STATUS_ILLEGAL_INSTRUCTION
        return tr("El procesador de este ordenador no admite el programa del modelo local. Usa un servicio de internet.")
    return tr('El programa del modelo local se ha cerrado solo al arrancar, con el código {codigo}. Lo que escribió está en la carpeta data, logs, en el archivo ia_local.txt.').format(codigo=codigo)


def _cerrar_salida():
    f, _arranque["salida"] = _arranque["salida"], None
    if f is not None:
        try:
            f.close()
        except Exception:
            pass


def vigilar_local():
    """Si el modelo que arrancó el juego se ha cerrado solo, apunta por qué (una vez, también en el registro) y devuelve el motivo.
    Devuelve cadena vacía si sigue en marcha o si no se arrancó."""
    p = _proceso[0]
    if p is None or p.poll() is None:
        return ""
    _proceso[0] = None
    _cerrar_salida()
    codigo = p.returncode
    motivo = motivo_cierre(_leer_salida(_arranque["ruta"]), codigo)
    _arranque["motivo"] = motivo
    _arranque["fallos"] += 1
    _local["t"] = 0.0
    registro.aviso("ia", "El modelo local se ha cerrado solo", codigo=codigo, motivo=motivo, salida=_arranque["ruta"], seguidos=_arranque["fallos"])
    return motivo


def motivo_local():
    """Por qué no está el modelo local, si se cerró solo; cadena vacía si no se sabe de ningún fallo."""
    vigilar_local()
    return _arranque["motivo"]


def segundos_carga():
    """Cuánto se espera, como mucho, a que el modelo cargue: más cuanto más grande es (de 60 a 90 segundos)."""
    try:
        gigas = os.path.getsize(_archivos_locales()[1]) / 2 ** 30
    except OSError:
        gigas = 1.0
    return int(max(60, min(90, 45 + 25 * gigas)))


def esperar_local(limite=None, progreso=None, cancelado=None, cada=5.0, dormir=None):
    """Espera a que el modelo propio conteste, sondeando cada segundo. progreso(texto) recibe cómo va cada pocos segundos.
    Devuelve True si está listo; False si se ha cerrado solo (el motivo queda en motivo_local), se ha cancelado o se acabó el tiempo."""
    limite = segundos_carga() if limite is None else limite
    t0 = time.time()
    siguiente = cada
    while True:
        if vigilar_local() or not local_en_marcha():
            return False
        try:
            _pedir("GET", base_propia() + "/models", {}, espera=2)
            _local.update(base=base_propia(), t=time.time())
            _arranque.update(fallos=0, motivo="")
            return True
        except ErrorIA:
            pass
        pasado = time.time() - t0
        if pasado >= limite or (cancelado and cancelado()):
            return False
        if progreso and pasado >= siguiente:
            progreso(tr('El modelo local sigue cargando: {s} segundos.').format(s=int(pasado)))
            siguiente += cada
        (dormir or time.sleep)(1.0)


def arrancar_local(calentar=True, forzar=False):
    """Arranca en segundo plano el modelo de data/ia_local, si está y no está ya en marcha.
    Si se ha cerrado solo varias veces seguidas, no se relanza (no tiene arreglo solo) salvo que se pida con forzar."""
    if local_en_marcha():
        return True
    vigilar_local()
    exe, modelo = _archivos_locales()
    if not (exe and modelo):
        return False
    if _arranque["fallos"] >= REINTENTOS_LOCAL and not forzar:
        return False
    puerto = PUERTO_PROPIO
    if _puerto_ocupado(puerto):
        puerto = next((q for q in range(PUERTO_PROPIO + 1, PUERTO_PROPIO + 30) if not _puerto_ocupado(q)), 0)
        registro.aviso("ia", "El puerto del modelo local lo usa otro programa", puerto=PUERTO_PROPIO, se_usa=puerto)
        if not puerto:
            _arranque["motivo"] = motivo_cierre("couldn't bind", None)
            _arranque["fallos"] += 1
            return False
    _puerto[0] = puerto
    hilos = max(2, min(8, (os.cpu_count() or 4) // 2))
    orden = [exe, "-m", modelo, "--host", "127.0.0.1", "--port", str(puerto), "-c", "2048", "-np", "1", "-t", str(hilos), "-ngl", "0",
             "--no-webui", "--reasoning", "off"]
    # El programa del modelo necesita las bibliotecas de Visual C++ (VCRUNTIME140.dll y compañía). En un equipo que no
    # las tenga instaladas, Windows sacaba un error y la IA no arrancaba. El juego las trae en su carpeta: se le dice dónde.
    entorno = dict(os.environ)
    propias = [os.path.dirname(os.path.abspath(sys.executable)), os.path.join(os.path.dirname(os.path.abspath(sys.executable)), "lib")]
    entorno["PATH"] = os.pathsep.join(propias + [entorno.get("PATH", "")])
    # Lo que escribe el programa (cómo carga, y por qué falla si falla) queda en un archivo: antes se tiraba y no se sabía nada.
    _cerrar_salida()
    ruta = ruta_salida_local()
    try:
        salida = open(ruta, "wb")
    except OSError:
        salida = None
    try:
        _proceso[0] = subprocess.Popen(orden, cwd=os.path.dirname(exe), stdin=subprocess.DEVNULL,
                                       stdout=salida if salida is not None else subprocess.DEVNULL, stderr=subprocess.STDOUT if salida is not None else subprocess.DEVNULL,
                                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), env=entorno)
    except OSError as e:
        if salida is not None:
            salida.close()
        registro.aviso("ia", "No se pudo arrancar el modelo local", error=type(e).__name__)
        _arranque["motivo"] = tr("Windows no deja abrir el programa del modelo local. Puede que el antivirus lo bloquee: vuelve a descargarlo desde el menú del modelo local.")
        _arranque["fallos"] += 1
        return False
    _arranque.update(t=time.time(), salida=salida, ruta=ruta, motivo="")
    atado = _atar_al_juego(_proceso[0])
    atexit.register(parar_local)
    registro.info("ia", "Modelo local arrancado", modelo=os.path.basename(modelo), hilos=hilos, atado_al_juego=atado, puerto=puerto, salida=ruta)
    _local["t"] = 0.0
    if calentar:
        threading.Thread(target=_calentar, daemon=True).start()
    return True


def _calentar():
    """Espera a que el modelo esté cargado y le hace leer las instrucciones, para que la primera respuesta no tarde."""
    base = base_propia()
    for _ in range(120):
        if not local_en_marcha():
            return
        try:
            _pedir("GET", base + "/models", {}, espera=2)
            break
        except ErrorIA:
            time.sleep(0.5)
    else:
        return
    try:
        _pedir("POST", base + "/chat/completions", {}, {"model": "local", "max_tokens": 1, "cache_prompt": True,
                                                         "messages": [{"role": "system", "content": SISTEMA_LOCAL}, {"role": "user", "content": tr("Hola.")}]}, espera=60)
        registro.info("ia", "Modelo local listo")
    except ErrorIA:
        pass


def parar_local():
    """Cierra el modelo local que arrancó el juego. Se llama al salir, al desactivar el modo IA y al cambiar de servicio."""
    p, _proceso[0] = _proceso[0], None
    _local["t"] = 0.0
    if p is None or p.poll() is not None:
        _cerrar_salida()
        return
    try:
        p.terminate()
        p.wait(3)
    except Exception:
        try:
            p.kill()
        except Exception:
            pass
    _cerrar_salida()
    registro.info("ia", "Modelo local cerrado")


# Un equipo justo para el modelo local (1.8.4, foro: con 3,8 gigas de memoria, 1,3 libres y sin AVX, el modelo arrancaba
# solo al abrir el juego, contestaba a 1,8 palabras por segundo y dejaba al juego sin memoria).
MEMORIA_TOTAL_MIN = 6.0         # gigas en total
MEMORIA_LIBRE_MIN = 2.0         # gigas libres al abrir el juego


def _gigas(n):
    return f"{n:.1f}".replace(".", ",")


def equipo_justo(memoria=None, instrucciones=None):
    """Por qué este equipo va justo para el modelo local: lista de motivos dichos en una frase; vacía si va bien."""
    total, libre = procesador.memoria() if memoria is None else memoria
    ins = (procesador.estado["instrucciones"] or procesador.instrucciones()) if instrucciones is None else instrucciones
    motivos = []
    if total is not None and total < MEMORIA_TOTAL_MIN:
        motivos.append(tr("el ordenador tiene {n} gigas de memoria, y con el modelo local hacen falta unas {m}").format(n=_gigas(total), m=_gigas(MEMORIA_TOTAL_MIN)))
    elif libre is not None and libre < MEMORIA_LIBRE_MIN:
        motivos.append(tr("solo quedan {n} gigas de memoria libres, y el modelo usa más de uno").format(n=_gigas(libre)))
    if ins and ins.get("AVX") is False:
        motivos.append(tr("el procesador no tiene las instrucciones AVX, y el modelo contestaría muy despacio"))
    return motivos


def al_abrir_el_juego(app):
    """Al abrir el juego con el modo IA y el modelo local: lo arranca para que vaya cargando, salvo que la opción diga
    otra cosa. En un equipo justo, con la opción de serie, no lo arranca: dice por qué y que arrancará al usarlo."""
    cfg = app.cfg
    if not (cfg["ia_activa"] and cfg["ia_servicio"] in ("auto", "local") and local_instalado()):
        ajustar_local(cfg)
        return "nada"
    modo = cfg["ia_local_arranque"]
    motivos = equipo_justo() if modo == "normal" else []
    if modo == "siempre" or (modo == "normal" and not motivos):
        ajustar_local(cfg)
        return "arrancado"
    registro.info("ia", "El modelo local no se arranca al abrir el juego", opcion=modo, motivos="; ".join(motivos) or "ninguno")
    if motivos:
        app.decir(tr("El modelo de inteligencia artificial local no se ha arrancado solo, porque {motivos}. Arrancará cuando hables con alguien "
                     "en modo IA, y el juego puede ir más lento mientras tanto. Puedes cambiarlo en Opciones, Inteligencia artificial.").format(
                         motivos=tr(" y ").join(motivos)), False)
    return "al_usar"


def ajustar_local(cfg):
    """Deja el modelo local como piden las opciones: en marcha si el modo IA lo va a usar, y cerrado si no.
    Cambiar las opciones o instalar otro modelo es una ocasión nueva: se olvidan los cierres anteriores."""
    if cfg["ia_activa"] and cfg["ia_servicio"] in ("auto", "local") and local_instalado():
        _arranque.update(fallos=0, motivo="")
        arrancar_local()
    else:
        parar_local()


def _buscar_local(espera=1.2):
    """Mira si hay un servidor local escuchando: el propio, Ollama o LM Studio. Se recuerda medio minuto,
    salvo que el propio esté arrancando: entonces no se recuerda el «no hay nadie» y se vuelve a mirar la próxima vez."""
    if time.time() - _local["t"] < 30:
        return _local["base"]
    vigilar_local()
    _local["t"], _local["base"] = time.time(), ""
    propia = base_propia()
    for base in _locales():
        if base == propia and not local_en_marcha():
            continue                                   # en ese puerto solo vale el modelo que ha arrancado este juego
        try:
            _pedir("GET", base + "/models", {}, espera=espera)
            _local["base"] = base
            if base == propia:
                _arranque.update(fallos=0, motivo="")
            break
        except ErrorIA:
            pass
    if not _local["base"] and local_en_marcha():
        _local["t"] = 0.0                              # el propio aún cargando (conexión rechazada o 503): no se recuerda el vacío
    return _local["base"]


# --------------------------------------------------- descarga de los componentes del modelo local
def _abrir_descarga(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "PuertoBravo"}), timeout=30)


def _bajar(url, destino, tamano, sha256, progreso=None, cancelado=None, abrir=None):
    """Descarga un archivo a destino comprobando tamaño y huella. Si algo no cuadra, no queda nada en el disco."""
    if not url.startswith("https://"):
        raise ErrorIA(0, tr("dirección no segura"))
    parte = destino + ".parte"
    h = hashlib.sha256()
    hecho = 0
    try:
        with (abrir or _abrir_descarga)(url) as r, open(parte, "wb") as f:
            while True:
                if cancelado and cancelado():
                    raise Cancelado()
                bloque = r.read(64 * 1024)
                if not bloque:
                    break
                hecho += len(bloque)
                if hecho > tamano:
                    raise ErrorIA(0, tr("el archivo es más grande de lo esperado"))
                h.update(bloque)
                f.write(bloque)
                if progreso:
                    progreso(hecho, tamano)
        if hecho != tamano or h.hexdigest() != sha256:
            raise ErrorIA(0, tr("el archivo descargado no es el esperado"))
        os.replace(parte, destino)
    except BaseException:
        try:
            os.remove(parte)
        except OSError:
            pass
        raise


def instalar_local(clave_modelo, progreso=None, cancelado=None, decir=None, abrir=None):
    """Descarga el programa (si falta) y el modelo elegido a data/ia_local, y quita el modelo anterior."""
    import shutil
    import zipfile
    m = MODELOS_LOCALES[clave_modelo]
    carpeta = carpeta_local()
    os.makedirs(carpeta, exist_ok=True)
    parar_local()
    if not _archivos_locales()[0]:
        if decir:
            decir(tr("Descargando el programa, 25 megas."))
        zip_ = os.path.join(carpeta, "programa.zip")
        _bajar(PROGRAMA["url"], zip_, PROGRAMA["tamano"], PROGRAMA["sha256"], None, cancelado, abrir)
        prog = os.path.join(carpeta, "programa")
        shutil.rmtree(prog, ignore_errors=True)
        with zipfile.ZipFile(zip_) as z:
            raiz = os.path.realpath(prog)
            for nombre in z.namelist():                  # ningún archivo del ZIP puede salirse de su carpeta
                if not os.path.realpath(os.path.join(prog, nombre)).startswith(raiz):
                    raise ErrorIA(0, tr("el archivo comprimido no es de fiar"))
            z.extractall(prog)
        os.remove(zip_)
    destino = os.path.join(carpeta, m["archivo"])
    if not os.path.exists(destino):
        if decir:
            decir(tr('Descargando el modelo, {v} megas. Puede tardar varios minutos.').format(v=(m['tamano'] // 2 ** 20)))
        _bajar(m["url"], destino, m["tamano"], m["sha256"], progreso, cancelado, abrir)
    for base, _, nombres in os.walk(carpeta):            # un solo modelo: el que se acaba de elegir
        for n in nombres:
            if n.lower().endswith(".gguf") and n != m["archivo"]:
                os.remove(os.path.join(base, n))
    olvidar_modelos("local")
    registro.info("ia", "Modelo local instalado", modelo=m["archivo"])
    return True


def quitar_local():
    import shutil
    parar_local()
    shutil.rmtree(carpeta_local(), ignore_errors=True)
    olvidar_modelos("local")
    registro.info("ia", "Modelo local quitado")


# ------------------------------------------------------------------ elección del modelo
def _ruta_modelos():
    return os.path.join(rutas.carpeta_data("config"), "ia_modelos.json")


def _recordados():
    global _modelos
    if _modelos is None:
        try:
            with open(_ruta_modelos(), encoding="utf-8") as f:
                _modelos = json.load(f)
        except (OSError, ValueError):
            _modelos = {}
    return _modelos


def olvidar_modelos(servicio=None):
    m = _recordados()
    if servicio:
        m.pop(servicio, None)
    else:
        m.clear()
    _pausa.clear()
    _local["t"] = 0.0
    try:
        with open(_ruta_modelos(), "w", encoding="utf-8") as f:
            json.dump(m, f)
    except OSError:
        pass


def _version(ident):
    """Los números de versión que lleva el identificador, para ordenar: gemini-2.5-flash-lite -> (2, 5)."""
    return tuple(int(n) for n in re.findall(r"\d+", ident)[:3])


def _vale(ident):
    return not any(x in ident.lower() for x in NO_CHAT)


def candidatos(servicio, lista):
    """De la lista de modelos que devuelve un servicio, los de la gama barata, del mejor candidato al peor."""
    if servicio == "anthropic":
        ms = [m for m in lista if m.get("lifecycle", "active") == "active" and (m.get("line") == "haiku" or "haiku" in m.get("id", ""))]
        ms.sort(key=lambda m: m.get("created_at", ""), reverse=True)               # el Haiku más nuevo es también el más barato
        return [m["id"] for m in ms]
    if servicio == "openai":
        ms = [m for m in lista if not m.get("shutdown_date") and _vale(m.get("id", ""))]
        for gama in ("luna", "nano", "mini"):                                         # las gamas baratas, de la actual a las anteriores
            de_gama = sorted((m for m in ms if gama in m["id"] and not m["id"].startswith("ft:")), key=lambda m: m.get("created", 0), reverse=True)
            if de_gama:
                return [m["id"] for m in de_gama]
        return []
    if servicio == "gemini":
        ms = [m.get("name", "").split("/")[-1] for m in lista if "generateContent" in m.get("supportedGenerationMethods", ["generateContent"])]
        for gama in ("flash-lite", "flash"):
            de_gama = sorted((m for m in ms if gama in m and _vale(m) and _version(m)), key=_version)     # en Gemini, el más antiguo que siga vivo es el barato
            if de_gama:
                return de_gama
        return []
    ids = [m.get("id", "") for m in lista if m.get("id") and _vale(m.get("id", ""))]
    if servicio == "otro":
        return [i for i in ids if i.endswith(":free")] + ids[:1]
    return ids[:1]


def modelo(servicio, cfg, renovar=False, evitar=()):
    """El modelo que toca usar con un servicio. Lo pregunta al servicio y lo recuerda una semana. Con «evitar», el
    siguiente que no esté en esa lista, solo para esta vez: un modelo saturado no se olvida, vuelve a probarse luego."""
    if servicio == "otro" and cfg["ia_modelo_otro"].strip():
        return cfg["ia_modelo_otro"].strip()
    rec = _recordados().get(servicio)
    if rec and not renovar and not evitar and time.time() - rec.get("t", 0) < CADUCA and servicio != "local":
        return rec["modelo"]
    descartados = set(rec.get("malos", [])) if rec else set()
    if renovar and rec:
        descartados.add(rec["modelo"])
    try:
        url = _base(servicio, cfg) + ("/models?limit=1000" if servicio == "anthropic" else "/models?pageSize=1000" if servicio == "gemini" else "/models")
        d = _pedir("GET", url, _cabeceras(servicio), espera=6)
        lista = d.get("data") or d.get("models") or []
        cands = candidatos(servicio, lista)
    except ErrorIA as e:
        if e.estado in (401, 403):
            raise
        cands = []
    reserva = RESERVA[servicio] if servicio != "otro" or "openrouter" in _base(servicio, cfg) else ()
    cands = [c for c in cands if c not in descartados] + [c for c in reserva if c not in descartados]
    if evitar:
        cands = [c for c in cands if c not in evitar]
        if not cands:
            raise ErrorIA(503, "")
        return cands[0]
    if not cands:
        raise ErrorIA(404, tr("el servicio no ofrece ningún modelo"))
    elegido = cands[0]
    if servicio != "local":
        _recordados()[servicio] = {"modelo": elegido, "t": time.time(), "malos": sorted(descartados)[-8:]}
        try:
            with open(_ruta_modelos(), "w", encoding="utf-8") as f:
                json.dump(_recordados(), f)
        except OSError:
            pass
        registro.info("ia", "Modelo elegido", servicio=servicio, modelo=elegido)
    return elegido


# ------------------------------------------------------------------ disponibilidad
def configurado(servicio, cfg):
    """¿Hay lo necesario para intentar usar este servicio? No comprueba que funcione."""
    if servicio == "local":
        return local_instalado() or bool(_buscar_local())
    if servicio == "otro":
        return bool(clave("otro"))
    return bool(clave(servicio))


def orden(cfg):
    """Los servicios que se van a probar, por orden."""
    elegido = cfg["ia_servicio"]
    return [s for s in (SERVICIOS if elegido == "auto" else (elegido,)) if configurado(s, cfg)]


def disponible(cfg=None):
    if cfg is None:
        return bool(_claves())
    return bool(orden(cfg))


def instalado():
    return True


def por_que_no(cfg=None):
    if cfg is not None and cfg["ia_servicio"] not in ("auto",):
        s = cfg["ia_servicio"]
        if s == "local":
            return tr("El servicio elegido es {v}, y no hay ninguno en marcha. Mira en esta misma sección cómo instalar uno, abre Ollama o LM Studio, o cambia de servicio en Servicio.").format(v=NOMBRES[s])
        t = tr("El servicio elegido es {v}, y le falta la clave. Escríbela en esta misma sección o cambia de servicio en Servicio, con las flechas izquierda y derecha.").format(v=NOMBRES[s])
        if local_instalado():
            t += " " + tr("Tienes instalado el modelo local, que no necesita clave ni internet: para usarlo, elige Modelo local o Automático.")
        return t
    return tr("No hay ningún servicio preparado. Escribe la clave de alguno en esta misma sección, o instala el modelo local.")


# ------------------------------------------------------------------ conversación
def arma_a_la_vista(p):
    """Lo que la persona ve del arma del jugador, o False si no lleva ninguna (los puños, o un arma de defensa como el
    espray). Antes bastaba con llevarla elegida para que te preguntaran qué hacías con el arma levantada: ahora se le
    dice al personaje si está bajada o si la acabas de usar, y solo esto último debe asustarle."""
    a = p.arma()
    if a.get("id") == "punos" or a.get("tipo") == "defensa":
        return False
    if p.t - getattr(p, "_t_ultimo_ataque", -999.0) < 30:
        return tr('{nombre}, y la acaba de usar').format(nombre=a.get("nombre", ""))
    return tr('{nombre}, bajada, sin apuntar a nadie: no hace falta comentarlo').format(nombre=a.get("nombre", ""))


def _situacion(p, q, f):
    x, y = p.pos()
    barrio = p.mundo.barrio(x, y)
    j = p.j
    return {"lugar": f"{barrio['nombre']}, {p.mundo.nombre}", "hora": p.hora_txt(), "llueve": bool(p.lluvia), "humor_de_ahora": random.choice(HUMORES),
            "jugador": {"nombre": j.nombre, "es": tr("una mujer") if j.genero == "m" else tr("un hombre"), "fama_en_la_calle": genero.resolver(p.reputacion_txt()), "entre_los_vecinos": genero.resolver(p.ciudadania_txt()), "le_busca_la_policia": bool(j.estrellas),
                        "lleva_un_arma_en_la_mano": arma_a_la_vista(p), "su_aspecto": p.vp_aspecto_corto() or tr("normal, nada que llame la atención")},
            "personaje": dict({k: f[k] for k in ("nombre", "genero", "edad", "oficio", "caracter", "confianza")},
                              **({"vuestra_relacion": f["relacion"]} if f.get("relacion") else {}))}


def texto_local(ficha, sit, texto):
    """La petición corta para el modelo local: quién es el personaje, dónde está y qué le dicen."""
    c = ficha["confianza"]
    trato = tr("No os conocéis.") if -15 < c < 15 else tr("Os lleváis bien.") if c >= 15 else tr("No te cae bien.")
    if ficha.get("relacion"):
        trato = ficha["relacion"]                                # tu pareja, tu marido o tu mujer: no un desconocido
    arma = sit["jugador"]["lleva_un_arma_en_la_mano"]
    extra = (tr(" Lleva en la mano: {arma}.").format(arma=arma)) if arma else ""
    aspecto = sit["jugador"].get("su_aspecto")
    if aspecto:
        extra += tr(" Su aspecto: {aspecto}.").format(aspecto=aspecto)
    return (tr('Eres {nombre}, {edad} años, {oficio}. Eres una persona {desc_ia} y ahora estás {humor_de_ahora}. Estás en {lugar}, son {hora}{v}. Te habla {nombre2}. {trato}{extra}\nTe dice: {v2}\nContestas:').format(nombre=(ficha['nombre']), edad=(ficha['edad']), oficio=(ficha['oficio']), desc_ia=(gente.caracter(ficha['caracter'])['desc_ia']), humor_de_ahora=(sit['humor_de_ahora']), lugar=(sit['lugar']), hora=(sit['hora']), v=(tr(' y llueve') if sit['llueve'] else ''), nombre2=(sit['jugador']['nombre']), trato=(trato), extra=(extra), v2=(texto[:300])))


def _llamar(servicio, cfg, mod, sistema, turnos, simple=False):
    """Una llamada al servicio. turnos es una lista de (rol, texto) con rol «user» o «assistant». Devuelve el texto."""
    base, cab = _base(servicio, cfg), _cabeceras(servicio)
    if servicio == "anthropic":
        cuerpo = {"model": mod, "max_tokens": 300, "system": sistema, "messages": [{"role": r, "content": t} for r, t in turnos]}
        if not simple:
            cuerpo["thinking"] = {"type": "disabled"}
        d = _pedir("POST", base + "/messages", cab, cuerpo)
        if d.get("stop_reason") == "refusal":
            return None
        return "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text")
    if servicio == "gemini":
        cuerpo = {"systemInstruction": {"parts": [{"text": sistema}]},
                  "contents": [{"role": "model" if r == "assistant" else "user", "parts": [{"text": t}]} for r, t in turnos],
                  "generationConfig": {"maxOutputTokens": 400, "temperature": 1.0}}
        if not simple:
            cuerpo["generationConfig"]["responseMimeType"] = "application/json"
        d = _pedir("POST", '{base}/models/{mod}:generateContent'.format(base=(base), mod=(mod)), cab, cuerpo)
        cands = d.get("candidates") or []
        if not cands or cands[0].get("finishReason") in ("SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST"):
            return None
        return "".join(x.get("text", "") for x in cands[0].get("content", {}).get("parts", []) if not x.get("thought"))
    mensajes = [{"role": "system", "content": sistema}] + [{"role": r, "content": t} for r, t in turnos]
    if servicio == "openai":
        cuerpo = {"model": mod, "messages": mensajes, "max_completion_tokens": 300}
        if not simple:
            cuerpo.update(reasoning_effort="none", response_format={"type": "json_object"})
    elif servicio == "local":
        cuerpo = {"model": mod, "messages": mensajes, "max_tokens": 60, "temperature": 0.8, "top_p": 0.9, "presence_penalty": 0.6, "seed": random.randrange(1, 2 ** 31),
                  "cache_prompt": True}
    else:
        cuerpo = {"model": mod, "messages": mensajes, "max_tokens": 300, "temperature": 1.0}
    d = _pedir("POST", base + "/chat/completions", cab, cuerpo, espera=ESPERA_LOCAL if servicio == "local" else ESPERA)
    eleccion = (d.get("choices") or [{}])[0]
    texto = (eleccion.get("message") or {}).get("content") or ""
    if not texto and not simple and eleccion.get("finish_reason") == "length":
        raise ErrorIA(400, "")             # algunos modelos gastan el tope pensando pese a reasoning_effort: se repite con lo mínimo
    return texto


def _leer(bruto, con_json=True, acciones=ACCIONES):
    """Saca respuesta, confianza y acción de lo que ha escrito el modelo, venga como venga. La acción solo vale si es
    una de la lista cerrada que se le ha dado; cualquier otra cosa es «nada»."""
    bruto = re.sub(r"<think>.*?</think>", "", bruto or "", flags=re.S).strip()
    datos = None
    m = re.search(r"\{.*\}", bruto, flags=re.S)
    if m:
        try:
            datos = json.loads(m.group(0))
        except ValueError:
            datos = None
    if not isinstance(datos, dict) or not datos.get("respuesta"):
        if con_json and ("{" in bruto or '"respuesta"' in bruto):       # venía un JSON roto: mejor no leerlo en voz alta
            return None
        datos = {"respuesta": bruto, "confianza": 1, "accion": "nada"}
    respuesta = " ".join(str(datos.get("respuesta", "")).replace("*", "").split()).strip("\"«» ")[:400]
    if not respuesta:
        return None
    try:
        confianza = max(-15, min(15, int(datos.get("confianza", 0))))
    except (TypeError, ValueError):
        confianza = 0
    accion = datos.get("accion") if datos.get("accion") in acciones else "nada"
    return {"respuesta": respuesta, "confianza": confianza, "accion": accion}


def _explicar(e, servicio):
    n = NOMBRES.get(servicio, servicio)
    if e.estado in (400, 401, 403) and servicio != "local":
        return tr('{n}: la clave no es válida o no tiene permiso.').format(n=(n))
    if e.estado == 402:
        return tr('{n}: la cuenta no tiene saldo.').format(n=(n))
    if e.estado == 429:
        return tr('{n}: has llegado al límite de uso. Prueba dentro de un momento.').format(n=(n))
    if e.estado in SATURADO and servicio != "local":
        return tr('{n}: el servicio está saturado ahora mismo, también con los otros modelos baratos. No es cosa de tu clave: prueba dentro de un rato.').format(n=(n))
    if e.estado == 0:
        return tr('{n}: no hay conexión.').format(n=(n)) if servicio != "local" else tr("El modelo local no contesta.")
    return tr('{n}: el servicio ha devuelto un error {estado}.').format(n=(n), estado=(e.estado))


def _intentar(servicio, cfg, sistema, turnos):
    """Pide la respuesta a un servicio. Si el modelo ya no existe o no admite algo, busca otro o simplifica. Si está
    saturado (503 de Gemini, 529 de Anthropic...), lo repite una vez tras una pausa y luego prueba el siguiente modelo barato."""
    simple = servicio in ("local", "otro")
    mod = modelo(servicio, cfg)
    saturados, repetido, ultimo = set(), False, None
    for intento in range(5):
        try:
            return _llamar(servicio, cfg, mod, sistema, turnos, simple=simple), mod
        except ErrorIA as e:
            ultimo = e
            if e.estado == 404 or (e.estado == 400 and "model" in e.texto.lower() and intento == 2):
                mod = modelo(servicio, cfg, renovar=True)               # ese modelo ya no está: a por el siguiente barato
            elif e.estado == 400 and not simple:
                simple = True                                            # no admite algún parámetro: petición mínima
            elif e.estado in SATURADO and servicio != "local":
                if not repetido:
                    repetido = True
                    time.sleep(1.0 + random.random())                    # suele ser un momento: se repite con una pausa
                    continue
                saturados.add(mod)
                registro.aviso("ia", "Modelo saturado, se prueba otro", servicio=servicio, modelo=mod, estado=e.estado)
                try:
                    mod = modelo(servicio, cfg, evitar=saturados)        # el siguiente barato, solo para esta vez
                except ErrorIA:
                    raise e
            elif e.estado == 0 and servicio == "local" and intento < 2 and "timeout" not in e.texto.lower():
                time.sleep(0.4)                                          # a veces el programa local corta la conexión: se repite
            else:
                raise
    raise ultimo if ultimo is not None and ultimo.estado in SATURADO else ErrorIA(400, tr("sin modelo"))


def responder(p, q, texto):
    """Pide la respuesta del personaje. Devuelve un dict con respuesta, confianza y accion, o None si falla todo."""
    if familia_cuidados.protegido(p, q):
        return None
    from .charla import ficha
    cfg = p.cfg
    f = ficha(q)
    turnos = []
    for dicho, contestado in f.get("memoria", []):
        turnos.append(("user", dicho))
        turnos.append(("assistant", contestado))
    sit = _situacion(p, q, f)
    turnos_locales = turnos[-4:] + [("user", texto_local(f, sit, texto))]
    turnos.append(("user", tr('Situación: {dumps}\n\nEl jugador te dice: {v}').format(dumps=(json.dumps(sit, ensure_ascii=False)), v=(texto[:400]))))
    ultimo_error[0] = ""
    with _lock:
        for servicio in orden(cfg):
            if time.time() < _pausa.get(servicio, 0):
                continue
            if servicio == "local" and not _buscar_local():
                arrancar_local()
                ultimo_error[0] = motivo_local() or (tr("El modelo local está arrancando. Prueba dentro de unos segundos.") if local_en_marcha()
                                                     else tr("No hay ningún modelo local en marcha."))
                continue
            con_json = servicio != "local"
            t0 = time.time()
            try:
                if servicio == "local":
                    bruto, mod = _intentar(servicio, cfg, SISTEMA_LOCAL, turnos_locales)
                else:
                    bruto, mod = _intentar(servicio, cfg, SISTEMA + (SISTEMA_RELACION if f.get("relacion") else "") + (FORMATO_JSON_ACCIONES if cfg["ia_acciones"] else FORMATO_JSON), turnos)
            except ErrorIA as e:
                ultimo_error[0] = _explicar(e, servicio)
                _pausa[servicio] = time.time() + (300 if e.estado in (401, 402, 403) else 60 if e.estado == 429 else 20)
                registro.aviso("ia", "Un servicio ha fallado", servicio=servicio, estado=e.estado)
                continue
            if bruto is None:
                return {"respuesta": tr("De eso prefiero no hablar."), "confianza": -3, "accion": "nada"}
            r = _leer(bruto, con_json, ACCIONES_AMPLIADAS if cfg["ia_acciones"] and con_json else ACCIONES)
            if r is None:
                ultimo_error[0] = tr("La respuesta de la IA no se pudo leer.")
                continue
            ultimo_uso.update(servicio=servicio, modelo=mod, segundos=round(time.time() - t0, 2))
            registro.info("ia", "Respuesta", servicio=servicio, modelo=mod, segundos=ultimo_uso["segundos"])
            return r
    return None


def _preparar_local_para_probar(progreso=None, cancelado=None):
    """Arranca el modelo propio si hace falta y espera a que cargue, contando cómo va. Devuelve el motivo si no se puede, o ""."""
    if _buscar_local():
        return ""
    if not local_instalado():
        return tr("No hay ningún modelo local instalado ni abierto. Mira en esta misma sección cómo instalar uno, o abre Ollama o LM Studio.")
    if not local_en_marcha():
        if progreso:
            progreso(tr("Arrancando el modelo local. Puede tardar hasta un minuto; te voy diciendo cómo va."))
        if not arrancar_local(forzar=True):
            return motivo_local() or tr("El modelo local no se ha podido arrancar.")
    elif progreso:
        progreso(tr("El modelo local está cargando. Te voy diciendo cómo va."))
    limite = segundos_carga()
    if esperar_local(limite, progreso, cancelado):
        if progreso:
            progreso(tr("El modelo local está listo. Le hago la pregunta de prueba."))
        return ""
    if cancelado and cancelado():
        return tr("Prueba cancelada.")
    return motivo_local() or tr('El modelo local no ha terminado de cargar en {s} segundos. Puede que el ordenador vaya justo de memoria; '
                                'vuelve a probar dentro de un momento.').format(s=limite)


def probar(cfg, progreso=None, cancelado=None):
    """Para el menú de opciones: una pregunta de prueba. Devuelve la frase que se le dice al jugador.
    Con el modelo local, lo arranca si hace falta y espera a que cargue (progreso(texto) cuenta cómo va), en vez de pedir que se vuelva a probar."""
    ultimo_error[0] = ""
    olvidar_modelos()
    fallo_local = ""
    if "local" in orden(cfg):
        fallo_local = _preparar_local_para_probar(progreso, cancelado)      # fuera del candado: la espera no frena las charlas
    with _lock:
        for servicio in orden(cfg):
            if servicio == "local" and (fallo_local or not _buscar_local()):
                ultimo_error[0] = fallo_local or motivo_local() or tr("El modelo local no contesta.")
                registro.aviso("ia", "La prueba del modelo local no ha podido hacerse", motivo=ultimo_error[0])
                continue
            t0 = time.time()
            try:
                bruto, mod = _intentar(servicio, cfg, tr("Eres una vecina amable de un pueblo de costa. Contestas en español con una sola frase corta."),
                                       [("user", tr("Hola, ¿qué tal el día?"))])
            except ErrorIA as e:
                ultimo_error[0] = _explicar(e, servicio)
                registro.aviso("ia", "La prueba ha fallado", servicio=servicio, estado=e.estado)
                continue
            r = _leer(bruto or "", con_json=False)
            if r:
                return tr('Funciona. Ha contestado {v}, con el modelo {mod}, en {v2:.1f} segundos. Ha dicho: {respuesta}').format(v=(NOMBRES[servicio]), mod=(mod), v2=(time.time() - t0), respuesta=(r['respuesta']))
    return tr("No ha contestado ningún servicio. ") + (ultimo_error[0] or por_que_no(cfg))
