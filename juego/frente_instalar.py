"""Instalación voluntaria del juego oficial completo. No es una actualización de Puerto Bravo."""
import ctypes
import hashlib
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile
import threading
import urllib.parse
import urllib.request
import zipfile

from . import actualizacion_carpetas as carpetas, actualizador as A, espacio_actualizacion as espacio
from . import frente_sonoro, menus_actualizar, rutas, rutas_audio
from .i18n import tr
from .menus import Menu, Opcion

# Ficha del activo oficial 881567516. La descarga no decide su destino, su tamaño ni su huella.
_VERSION = "1.4.10"
_NOMBRE = "FrenteSonoro"
_ZIP = "FrenteSonoro-1.4.10.zip"
_URL = "https://github.com/hxebolax/FrenteSonoro/releases/download/v1.4.10/FrenteSonoro-1.4.10.zip"
_TAMANO = 642270368
_SHA256 = "a8c931ed97fbac69e2b81f76c32e98b816e583226917eb9649b526255aa8191e"
_CDN = ("release-assets.githubusercontent.com", "objects.githubusercontent.com")
_RESERVADO = re.compile(r"(CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|CLOCK\$|(?:LPT|COM)[0-9¹²³])", re.I)


def _rechazar():
    raise A.ErrorFirma(tr("No se ha podido verificar el paquete de Frente Sonoro."))


def _validar_url(url, redireccion=False):
    A.comprobar_url(url)
    if not redireccion:
        if url != _URL:
            _rechazar()
        return
    p = urllib.parse.urlsplit(url)
    if (p.netloc not in _CDN or p.fragment or not re.fullmatch(
            r"/github-production-release-asset/1491744066/[a-zA-Z0-9_-]+", p.path)):
        _rechazar()


class _Redireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _validar_url(newurl, redireccion=True)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _abrir(url, desde=0):
    _validar_url(url)
    cabeceras = {"User-Agent": "PuertoBravo", "Accept": "application/octet-stream"}
    if desde:
        cabeceras["Range"] = f"bytes={int(desde)}-"
    cliente = urllib.request.build_opener(urllib.request.ProxyHandler({}), _Redireccion)
    return cliente.open(urllib.request.Request(_URL, headers=cabeceras), timeout=A.TIEMPO)


def _destino():
    base = Path(rutas.base()).absolute()
    if str(base).startswith(("//", "\\\\")) or base == base.parent:
        raise ValueError
    carpetas._raiz(base)
    if not base.is_dir() or base.resolve(strict=True) != base:
        raise ValueError
    destino = base / _NOMBRE
    if os.path.lexists(destino) or frente_sonoro._ejecutable() is not None:
        raise FileExistsError
    return destino


def _identidad(ruta, carpeta=True):
    s = os.lstat(ruta)
    if getattr(s, "st_file_attributes", 0) & 0x400 or stat.S_ISLNK(s.st_mode):
        _rechazar()
    if carpeta:
        if not stat.S_ISDIR(s.st_mode):
            _rechazar()
    elif not stat.S_ISREG(s.st_mode) or s.st_nlink != 1:
        _rechazar()
    return s.st_dev, s.st_ino


def _sitio(base, cantidad):
    if shutil.disk_usage(base).free < cantidad + A.MARGEN_DISCO:
        raise A.ErrorDisco(tr("No hay espacio suficiente para instalar Frente Sonoro."))


def _plan(miembros):
    if not miembros or len(miembros) > A.MAX_MIEMBROS or sum(m.file_size for m in miembros) > A.MAX_EXPANDIDO:
        _rechazar()
    rutas_zip, explicitas, ficheros = {}, set(), []
    for m in miembros:
        nombre = m.orig_filename.replace("\\", "/")
        modo = stat.S_IFMT(m.external_attr >> 16)
        directorio = m.is_dir()
        if (nombre != m.filename.replace("\\", "/") or m.flag_bits & 1 or m.external_attr & 0x400
                or m.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                or modo not in (0, stat.S_IFDIR if directorio else stat.S_IFREG)
                or (directorio and m.file_size) or m.file_size > 2 ** 31):
            _rechazar()
        partes = tuple(nombre.removesuffix("/").split("/"))
        if (len(nombre) > 1024 or partes[0] != _NOMBRE or len(partes) > 40 or partes in explicitas
                or (len(partes) == 1 and not directorio)):
            _rechazar()
        explicitas.add(partes)
        for i, tramo in enumerate(partes, 1):
            if (not tramo or len(tramo) > 255 or tramo.endswith((" ", ".")) or not tramo.isprintable()
                    or any(c in tramo for c in '<>:"|?*') or _RESERVADO.fullmatch(tramo.partition(".")[0].rstrip())):
                _rechazar()
            prefijo = partes[:i]
            clave = "/".join(prefijo).casefold()
            entrada = (prefijo, i < len(partes) or directorio)
            if rutas_zip.setdefault(clave, entrada) != entrada or len(rutas_zip) > 2 * A.MAX_MIEMBROS:
                _rechazar()
        if not directorio:
            ficheros.append((partes, m))
    if not any(p == (_NOMBRE, "FrenteSonoro.exe") and m.file_size for p, m in ficheros):
        _rechazar()
    for zona in ("data", "lib"):
        if not any(len(p) > 2 and p[1] == zona and m.file_size for p, m in ficheros):
            _rechazar()
    return [p for p, directorio in rutas_zip.values() if directorio], ficheros


def _publicar(origen, destino):
    """Una sola operación, sin sustituir ni siquiera un directorio vacío."""
    if os.path.lexists(destino):
        raise FileExistsError
    if os.name == "nt":
        # En Windows rename, a diferencia de replace, falla si el destino ya existe.
        os.rename(origen, destino)
        return
    if sys.platform.startswith("linux"):
        renombrar = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
        if renombrar is not None:
            if renombrar(-100, os.fsencode(origen), -100, os.fsencode(destino), 1) == 0:
                return
            codigo = ctypes.get_errno()
            raise OSError(codigo, os.strerror(codigo))
    raise OSError


class _Preparacion:
    """Un intento en el mismo volumen. Nunca se recuperan ni se borran intentos ajenos."""
    def __init__(self, destino):
        self.destino = destino
        self.base = destino.parent
        self.base_id = _identidad(self.base)
        temporal = tempfile.mkdtemp(prefix=".pb-frente-", dir=self.base)
        self.raiz = Path(rutas_audio.sistema(temporal))
        self.raiz_id = _identidad(self.raiz)
        self.carpetas = {}
        self.archivos = {}
        self.escritos = {}

    def verificar(self):
        carpetas._raiz(self.base)
        if _identidad(self.base) != self.base_id or _identidad(self.raiz) != self.raiz_id:
            _rechazar()

    def _ruta(self, partes):
        if _identidad(self.raiz) != self.raiz_id:
            _rechazar()
        ruta = self.raiz
        for nombre in partes[:-1]:
            ruta = ruta / nombre
            if self.carpetas.get(ruta) != _identidad(ruta):
                _rechazar()
        return ruta / partes[-1]

    def extraer(self, paquete, tarea):
        miembros = paquete.infolist()
        directorios, archivos = _plan(miembros)
        _sitio(self.base, espacio.inventario_zip(miembros, espacio.unidad(self.base))["requerido"])
        tarea.estado = tr("Paquete verificado. Extrayendo Frente Sonoro.")
        tarea.decir(tarea.estado)
        for partes in directorios:
            tarea.comprobar()
            ruta = self._ruta(partes)
            ruta.mkdir()
            self.carpetas[ruta] = _identidad(ruta)
        for i, (partes, miembro) in enumerate(archivos, 1):
            tarea.comprobar()
            destino = self._ruta(partes)
            with paquete.open(miembro) as fuente, destino.open("xb") as salida:
                self.archivos[destino] = _identidad(destino, False)
                copiado = 0
                while bloque := fuente.read(256 * 1024):
                    tarea.comprobar()
                    copiado += len(bloque)
                    if copiado > miembro.file_size:
                        _rechazar()
                    salida.write(bloque)
                if copiado != miembro.file_size:
                    _rechazar()
            datos = destino.lstat()
            if datos.st_size != miembro.file_size:
                _rechazar()
            self.escritos[destino] = (datos.st_size, datos.st_mtime_ns)
            tarea.estado = tr("Extrayendo Frente Sonoro. Archivo {n} de {total}.").format(n=i, total=len(archivos))

    def comprobar_arbol(self, tarea):
        self.verificar()
        for ruta, identidad in self.carpetas.items():
            tarea.comprobar()
            if _identidad(ruta) != identidad:
                _rechazar()
            with os.scandir(ruta) as entradas:
                for elemento in entradas:
                    nombre = ruta / elemento.name
                    if nombre not in self.carpetas and nombre not in self.archivos:
                        _rechazar()
        for ruta, identidad in self.archivos.items():
            tarea.comprobar()
            if _identidad(ruta, False) != identidad:
                _rechazar()
            datos = ruta.lstat()
            if (datos.st_size, datos.st_mtime_ns) != self.escritos[ruta]:
                _rechazar()

    def activar(self):
        self.verificar()
        if _destino() != self.destino:
            _rechazar()
        if _identidad(self.raiz / _NOMBRE) != self.carpetas[self.raiz / _NOMBRE]:
            _rechazar()
        _publicar(self.raiz / _NOMBRE, self.destino)
        self.carpetas.clear()
        self.archivos.clear()

    def limpiar(self):
        self.verificar()
        # Solo archivos propios. No se recorre un árbol que alguien pueda haber sustituido.
        for ruta, identidad in self.carpetas.items():
            if _identidad(ruta) != identidad:
                _rechazar()
        for ruta, identidad in self.archivos.items():
            if os.path.lexists(ruta):
                if _identidad(ruta, False) != identidad:
                    _rechazar()
                ruta.unlink()
        for ruta in reversed(self.carpetas):
            ruta.rmdir()
        for nombre in (_ZIP, _ZIP + ".parcial"):
            ruta = self.raiz / nombre
            if os.path.lexists(ruta):
                _identidad(ruta, False)
                ruta.unlink()
        self.raiz.rmdir()


class _Instalacion(menus_actualizar.Tarea):
    """La pantalla de progreso nativa permanece en primer plano hasta acabar la limpieza."""
    def __init__(self, app, sede, vigente, destino):
        super().__init__(app, tr("Instalando Frente Sonoro"), self._instalar, self._fin)
        self.sede, self.vigente, self.destino = sede, vigente, destino
        self.cancelacion_segura = True
        self._cierre = threading.Lock()
        self._publicando = False
        self.resto = None
        self.instalado = False

    def actualizar(self, dt):
        if self.hilo is None and not self.app.pruebas:
            # Al cerrar el juego el trabajo se cancela y limpia antes de terminar Python.
            self.hilo = threading.Thread(target=self._correr, daemon=False)
            try:
                self.hilo.start()
            except RuntimeError as error:
                self.error = error
                self.hecho = True
        super().actualizar(dt)

    def tecla(self, ev):
        with self._cierre:
            if self._publicando:
                self.app.decir(tr("Terminando la instalación de Frente Sonoro."), True)
            else:
                super().tecla(ev)

    def _cancelada(self):
        return self.cancelada or not self.app.activo or self.app.pila[-2:] != [self.sede, self]

    def comprobar(self):
        if self._cancelada():
            raise A.Cancelado()

    def _descargar(self, intento):
        abrir = menus_actualizar._abrir(self.app) if self.app.pruebas else _abrir

        def conectar(url, desde=0):
            self.comprobar()
            intento.verificar()
            _validar_url(url)
            respuesta = abrir(url, desde=desde) if desde else abrir(url)
            try:
                intento.verificar()
                _identidad(intento.raiz / (_ZIP + ".parcial"), False)
                self.comprobar()
            except (A.ErrorActualizacion, OSError, ValueError):
                respuesta.close()
                raise
            return respuesta

        def progreso(hecho, total):
            self.estado = menus_actualizar.texto_progreso(hecho, total)

        info = A.Info(_VERSION, _ZIP, _SHA256, _TAMANO, [_URL], "", "github")
        # Transporte nativo de paquetes con reintentos. El canal y la huella de esta
        # dependencia son fijos y no usan ni modifican los canales de actualización.
        A._descargar_paquete(info, str(intento.raiz), progreso, self._cancelada, conectar)
        self.comprobar()
        intento.verificar()
        ruta = intento.raiz / _ZIP
        identidad = _identidad(ruta, False)
        self.estado = tr("Verificando el archivo de Frente Sonoro.")
        with ruta.open("rb") as archivo:
            ficha = os.fstat(archivo.fileno())
            if identidad != (ficha.st_dev, ficha.st_ino) or ficha.st_size != _TAMANO:
                _rechazar()
            # Verificar el mismo descriptor que se usará para extraer el contenido.
            firma = hashlib.sha256()
            while bloque := archivo.read(1024 * 1024):
                self.comprobar()
                firma.update(bloque)
            if firma.hexdigest() != _SHA256:
                _rechazar()
            archivo.seek(0)
            with zipfile.ZipFile(archivo) as paquete:
                intento.extraer(paquete, self)

    def _instalar(self, tarea):
        self.comprobar()
        if not self.vigente():
            raise A.Cancelado()
        if _destino() != self.destino:
            _rechazar()
        _sitio(self.destino.parent, _TAMANO)
        intento = _Preparacion(self.destino)
        try:
            self._descargar(intento)
            intento.comprobar_arbol(self)
            with self._cierre:
                self.comprobar()
                if not self.vigente():
                    raise A.Cancelado()
                self._publicando = True
            intento.activar()
            self.instalado = True
        finally:
            try:
                intento.limpiar()
            except (A.ErrorActualizacion, OSError, ValueError):
                self.resto = str(intento.base / intento.raiz.name)

    def _fin(self, resultado, error):
        if self.instalado:
            mensaje = tr("Frente Sonoro instalado. Elige Abrir Frente Sonoro cuando quieras jugar.")
        elif isinstance(error, A.Cancelado):
            mensaje = tr("Instalación de Frente Sonoro cancelada.")
        elif isinstance(error, FileExistsError):
            mensaje = _existe()
        elif isinstance(error, (A.ErrorFirma, zipfile.BadZipFile)):
            mensaje = tr("El paquete de Frente Sonoro no es válido. No se ha instalado.")
        elif isinstance(error, A.ErrorRed):
            mensaje = tr("No se ha podido descargar Frente Sonoro. Comprueba la conexión y vuelve a intentarlo.")
        else:
            mensaje = tr("No se ha podido instalar Frente Sonoro. Comprueba el espacio libre y los permisos de la carpeta.")
        if self.resto:
            mensaje += " " + tr("No se pudo limpiar la carpeta temporal {ruta}.").format(ruta=self.resto)
        self.app.son("guardado" if self.instalado else "menu_atras" if isinstance(error, A.Cancelado) else "error")
        self.app.decir(mensaje, True)


def _existe():
    return tr("Ya hay una instalación o una carpeta FrenteSonoro. Se conserva sin cambios.")


def confirmar(app, sede, vigente):
    """La consulta de red solo llega tras una segunda elección afirmativa en la propia base."""
    def disponible():
        return (app.pila and app.pila[-1] is sede and vigente() and not getattr(app, "_frente_sonoro", None)
                and not getattr(app, "act_tarea", None) and not getattr(app, "tareas_fondo", None))

    if not disponible():
        return app.decir(tr("Vuelve a la base militar cuando hayan terminado las demás descargas."), True)
    try:
        destino = _destino()
    except FileExistsError:
        return app.decir(_existe(), True)
    except (OSError, ValueError, RuntimeError):
        return app.decir(tr("No se puede instalar Frente Sonoro en esta ubicación."), True)

    def aceptar():
        if app.pila[-2:] != [sede, pregunta]:
            return
        app.cerrar(pregunta)
        if not disponible():
            return app.decir(tr("Vuelve a la base militar cuando hayan terminado las demás descargas."), True)
        app.abrir(_Instalacion(app, sede, vigente, destino))

    pregunta = Menu(app, tr("¿Descargar de GitHub el Frente Sonoro oficial {version} e instalarlo en {ruta}?").format(
        version=_VERSION, ruta=str(destino)), [
            Opcion(tr("No, volver a la base"), lambda: app.cerrar(pregunta), ayuda=tr("No descarga ni instala nada.")),
            Opcion(tr("Sí, descargar e instalar el juego oficial"), aceptar,
                   ayuda=tr("No se abre al instalar. Escape cancela durante la descarga o la extracción. Ambos juegos conservan sus propios actualizadores."))],
        intro=tr("Descarga de 642 MB para uso no comercial. El juego oficial se abre en otra ventana. Solo puedes compartir el resultado de una partida local, no el personaje."))
    app.abrir(pregunta)
