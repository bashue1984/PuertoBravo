"""El informe de un fallo en un paso (versión 1.8.3).

«Preparar un informe de fallo» comprime la carpeta de una sesión de data/logs en un ZIP, lo deja en data/informes_fallo, lo
dice, copia su ruta al portapapeles y abre en el navegador la página de incidencias de GitHub para adjuntarlo. No envía
nada por su cuenta: quien juega lo adjunta si quiere. El registro ya va sin datos personales (registro.py); el
fallo_grave.log de la sesión en curso, que Python escribe sin pasar por el filtro, se limpia al meterlo en el ZIP.

Está en Opciones, Registro para informar de fallos, y tras un cierre inesperado: al volver a abrir el juego, si la sesión
anterior se cerró por un error, lo ofrece una vez (opción informe_tras_fallo).
"""
from .i18n import tr
import os
import subprocess
import urllib.parse
import webbrowser
import zipfile

from . import registro, rutas
from .menus import Menu, Opcion

DONDE_ENVIAR = "https://github.com/hxebolax/PuertoBravo/issues"
CARPETA = "informes_fallo"
MARCA_FALLO = "El juego se ha cerrado por un error inesperado"     # lo que app._registrar_error deja en errores.log


def carpeta():
    return rutas.data(CARPETA)


def sesiones():
    """Las sesiones guardadas, de la más reciente a la más antigua: [(nombre, ruta, se_cerro_por_un_fallo)]."""
    raiz = registro.carpeta_logs()
    try:
        nombres = sorted((d for d in os.listdir(raiz) if os.path.isdir(os.path.join(raiz, d))), reverse=True)
    except OSError:
        return []
    return [(n, os.path.join(raiz, n), fallo_en(os.path.join(raiz, n))) for n in nombres]


def fallo_en(ruta):
    """¿Esa sesión se cerró por un error? Un error inesperado anotado, o un fallo_grave.log con algo dentro."""
    try:
        grave = os.path.join(ruta, "fallo_grave.log")
        if os.path.isfile(grave) and os.path.getsize(grave) > 0 and ruta != registro.carpeta_sesion():
            return True
        errores = os.path.join(ruta, "errores.log")
        if os.path.isfile(errores):
            with open(errores, encoding="utf-8", errors="replace") as f:
                return MARCA_FALLO in f.read()
    except OSError:
        pass
    return False


def ultimo_fallo():
    """La sesión anterior del juego, si se cerró por un fallo: (nombre, ruta) o None."""
    actual = registro.carpeta_sesion()
    for nombre, ruta, fallo in sesiones():
        if ruta == actual or "_juego" not in nombre:
            continue
        return (nombre, ruta) if fallo else None                # solo cuenta la última sesión del juego antes de esta
    return None


def preparar(ruta_sesion, destino=None):
    """Comprime la carpeta de una sesión. Devuelve la ruta del ZIP, o None si no se pudo."""
    if not ruta_sesion or not os.path.isdir(ruta_sesion):
        return None
    destino = destino or carpeta()
    nombre = "PuertoBravo_informe_" + os.path.basename(ruta_sesion) + ".zip"
    actual = ruta_sesion == registro.carpeta_sesion()
    try:
        os.makedirs(destino, exist_ok=True)
        ruta_zip = os.path.join(destino, nombre)
        with zipfile.ZipFile(ruta_zip, "w", zipfile.ZIP_DEFLATED) as z:
            for archivo in sorted(os.listdir(ruta_sesion)):
                origen = os.path.join(ruta_sesion, archivo)
                if not os.path.isfile(origen):
                    continue
                dentro = os.path.basename(ruta_sesion) + "/" + archivo
                if actual and archivo == "fallo_grave.log":       # sin pasar aún por el filtro: se limpia línea a línea
                    with open(origen, encoding="utf-8", errors="replace") as f:
                        z.writestr(dentro, "\n".join(registro.limpiar(l) for l in f.read().splitlines()))
                else:
                    z.write(origen, dentro)
        return ruta_zip
    except OSError:
        return None


def direccion_incidencia(archivo=""):
    """La página para abrir una incidencia nueva, con el título y la plantilla; sin datos personales.

    Desde la 1.8.6 (issue 152) la plantilla ya no dice «Adjunto el informe» como si fuera solo: dice qué archivo hay que
    adjuntar y cómo, porque llegaban incidencias con la plantilla vacía y sin el ZIP, y sin él no se sabe qué falló."""
    from . import VERSION
    cuerpo = tr("Qué estaba haciendo cuando falló:\n\nQué pasó:\n\nEl informe del fallo hay que adjuntarlo aquí: arrastra a este cuadro el archivo {a}, de la carpeta data, "
                "informes_fallo, o pulsa el botón para adjuntar archivos, debajo del cuadro, y pega su ruta, que el juego ya ha copiado. "
                "Sin el archivo no se puede saber qué falló.").format(a=archivo or "ZIP")
    return DONDE_ENVIAR + "/new?" + urllib.parse.urlencode({"title": tr("Fallo en la versión {v}").format(v=VERSION), "body": cuerpo})


def copiar_ruta(ruta):
    """Copia la ruta del ZIP al portapapeles de Windows, para pegarla al adjuntar. Devuelve si se pudo."""
    if os.name != "nt":
        return False
    try:
        clip = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "clip.exe")
        subprocess.run([clip], input=ruta.encode("utf-16-le"), check=True, timeout=5,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def preparar_y_decir(app, ruta_sesion, abrir_web=True):
    """Prepara el informe, lo dice, copia su ruta y abre la página de incidencias. Devuelve la ruta del ZIP o None."""
    ruta = preparar(ruta_sesion)
    if not ruta:
        app.son("error")
        app.decir(tr("No se ha podido preparar el informe: no se puede escribir en la carpeta data."), True)
        return None
    registro.info("registro", "Informe de fallo preparado", sesion=os.path.basename(ruta_sesion))
    app.son("informe_fallo")
    copiado = False if app.pruebas else copiar_ruta(ruta)
    texto = tr("Informe preparado: el archivo {a}, en la carpeta data, {c}. No lleva datos personales, y no se ha enviado nada.").format(
        a=os.path.basename(ruta), c=CARPETA)
    if copiado:
        texto += " " + tr("Su ruta está copiada: al adjuntar, pégala en el cuadro del nombre del archivo.")
    if abrir_web and not app.pruebas:
        try:
            webbrowser.open(direccion_incidencia(os.path.basename(ruta)))
            texto += " " + tr("Se abre en tu navegador la página para contar el fallo en GitHub: cuenta qué hacías y adjunta el archivo. También vale enviarlo por Mastodon.")
        except Exception:
            pass
    app.decir(texto, True)
    return ruta


def _nombre_sesion(nombre, fallo, actual):
    partes = nombre.split("_")
    fecha = partes[0] if partes else nombre
    hora = partes[1].replace("-", ":") if len(partes) > 1 else ""
    t = tr("Sesión del {fecha} a las {hora}").format(fecha=fecha, hora=hora)
    if "_editor" in nombre:
        t += tr(", del editor de mods")
    if actual:
        t += tr(", esta sesión")
    if fallo:
        t += tr(", se cerró por un fallo")
    return t


def menu(app):
    """Elegir la sesión y preparar su informe."""
    actual = registro.carpeta_sesion()
    lista = sesiones()
    if not lista:
        app.son("error")
        app.decir(tr("No hay ninguna sesión guardada en la carpeta data, logs."), True)
        return

    def hacer(ruta):
        def f():
            app.cerrar(m)
            preparar_y_decir(app, ruta)
        return f
    ops = [Opcion(_nombre_sesion(n, fallo, ruta == actual), hacer(ruta),
                  ayuda=tr("Comprime esta sesión en un ZIP en la carpeta data, {c}, y abre la página para contar el fallo. No envía nada solo.").format(c=CARPETA))
           for n, ruta, fallo in lista]
    m = Menu(app, tr("Preparar un informe de fallo: elige la sesión"), ops,
             intro=tr("La primera es la más reciente. Si el juego se cerró, elige la que dice que se cerró por un fallo"))
    app.abrir(m)


def ofrecer_tras_fallo(app):
    """Al abrir el juego después de un cierre inesperado, una vez por sesión cerrada, ofrece preparar el informe."""
    cfg = app.cfg
    antes = ""
    if getattr(app, "entrada_recien", False):              # se acaba de poner solo el modo compatible del teclado (1.8.4)
        app.entrada_recien = False
        from . import entrada_compatible
        antes = entrada_compatible.aviso() + " "
    if not cfg["informe_tras_fallo"]:
        if antes:
            app.decir(antes.strip())
        return
    ultimo = ultimo_fallo()
    if not ultimo or cfg["fallo_avisado"] == ultimo[0]:
        if antes:
            app.decir(antes.strip())
        return
    cfg["fallo_avisado"] = ultimo[0]
    cfg.guardar()
    nombre, ruta = ultimo

    def si():
        app.cerrar(m)
        preparar_y_decir(app, ruta)

    def no():
        app.cerrar(m)
    m = Menu(app, antes + tr("La última vez el juego se cerró por un error. ¿Preparas un informe del fallo para ayudar a arreglarlo?"), [
        Opcion(tr("Sí, preparar el informe"), si, ayuda=tr("Comprime el registro de aquella sesión, sin datos personales, en la carpeta data, {c}, y abre la página para contarlo en GitHub. "
                                                            "No se envía nada solo.").format(c=CARPETA)),
        Opcion(tr("Ahora no"), no, ayuda=tr("No vuelve a preguntar por este fallo. El informe se prepara cuando quieras en Opciones, Registro para informar de fallos.")),
    ])
    app.abrir(m)
