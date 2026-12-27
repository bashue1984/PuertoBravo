"""Lo que el servidor deja escrito: el registro de lo que va pasando y la auditoría de lo que hace quien administra.

El registro va adonde diga quien arranca el servidor (la consola, el panel, una lista en las pruebas), con la opción
registro_archivo también a registro.txt, y las últimas líneas se quedan en memoria para enseñárselas a la administración
remota. La auditoría es auditoria.txt: fecha, quién, qué y a qué, separados por tabuladores y sin ninguna clave. Los dos
archivos se renuevan al llegar a su tope, guardando el anterior: nadie puede llenar el disco a base de intentos.

Mixin del servidor. Solo la biblioteca de serie.
"""
import collections
import os
import time

from .idioma import tr

MAX_BYTES = 2 * 1024 * 1024
MAX_LINEAS = 2000                 # líneas del registro que se guardan en memoria para la administración remota
MAX_LINEA_REGISTRO = 2000         # letras de cada una de esas líneas: una orden larga (ayuda, cuentas) no ocupa sin fin
AUDITORIA = "auditoria.txt"


def _verdadero(v):
    return str(v).strip().lower() in ("si", "sí", "1", "true", "yes")


def una_linea(texto, tope):
    """El texto en una sola línea y sin caracteres de control: lo que alguien escriba no puede fingir otro apunte."""
    return "".join(c if c.isprintable() else " " for c in str(texto))[:tope]


def renovar(ruta):
    """Si el archivo ha llegado a su tope, pasa a ser el «_anterior» y se empieza otro."""
    if os.path.exists(ruta) and os.path.getsize(ruta) > MAX_BYTES:
        base, ext = os.path.splitext(ruta)
        os.replace(ruta, base + "_anterior" + ext)


class Registros:
    """Mixin del servidor."""

    @property
    def log(self):
        """Quien arranca el servidor dice adónde va el registro con ``srv.log = función``."""
        return self._anotar

    @log.setter
    def log(self, salida):
        self._destino_registro = salida

    def _anotar(self, texto):
        if _verdadero(self.cfg.get("registro_archivo", "no")):
            try:
                ruta = os.path.join(self.cfg["datos"], "registro.txt")
                renovar(ruta)
                with open(ruta, "a", encoding="utf-8", newline="\n") as f:
                    f.write("%s  %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), texto))
                self._fallo_registro = None
            except OSError as e:
                # Que se sepa, una vez, por donde sí sale el registro (la consola, el panel): si no, se pierde sin que nadie
                # se entere (issue 123, B9d). Vuelve a decirse si deja de fallar y falla otra vez.
                if getattr(self, "_fallo_registro", None) is None:
                    self._fallo_registro = str(e)
                    self._destino_registro(tr("No se puede escribir en registro.txt: %s: %s") % (type(e).__name__, e))
        ultimas = self.__dict__.setdefault("_ultimas_lineas", collections.deque(maxlen=MAX_LINEAS))
        self._n_lineas = getattr(self, "_n_lineas", 0) + 1
        ultimas.append((self._n_lineas, "%s  %s" % (time.strftime("%H:%M:%S"), str(texto)[:MAX_LINEA_REGISTRO])))
        self._destino_registro(texto)

    def registro_desde(self, numero, cuantas=500):
        """Las líneas del registro que van detrás de una: (número de la última que hay, [líneas]). Con un número que no
        es de este arranque, desde el principio de lo que se guarda."""
        ultima = getattr(self, "_n_lineas", 0)
        if numero > ultima:
            numero = 0
        return ultima, [t for n, t in getattr(self, "_ultimas_lineas", ()) if n > numero][-cuantas:]

    def _auditar(self, quien, que, resto):
        """Apunta una orden de administración en auditoria.txt, en la carpeta de datos: fecha, quién, la orden y a qué. Sin
        contraseñas ni claves: las órdenes no las llevan. Si no se puede escribir, no para nada."""
        try:
            ruta = os.path.join(self.cfg["datos"], AUDITORIA)
            renovar(ruta)
            linea = (time.strftime("%Y-%m-%d %H:%M:%S"), una_linea(quien, 60), una_linea(que, 60), una_linea(resto, 120))
            with open(ruta, "a", encoding="utf-8") as fa:
                fa.write("\t".join(linea) + "\n")
        except (OSError, KeyError, TypeError):
            pass

    def auditoria_ultimas(self, cuantas=200):
        """Los últimos apuntes de la auditoría, el más nuevo primero: [{cuando, quien, que, resto}]."""
        out = []
        for nombre in (AUDITORIA, "auditoria_anterior.txt"):
            try:
                with open(os.path.join(self.cfg["datos"], nombre), encoding="utf-8", errors="replace") as f:
                    lineas = f.read().splitlines()
            except OSError:
                continue
            for linea in reversed(lineas):
                partes = (linea.split("\t", 3) + ["", "", "", ""])[:4]
                out.append(dict(zip(("cuando", "quien", "que", "resto"), partes)))
                if len(out) >= cuantas:
                    return out
        return out
