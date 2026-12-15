"""Las clasificaciones de un servidor sin entrar en él (issue 165), como la consulta de qué se juega (contenido_red.consultar).

Se abre la conexión, se manda {"t": "clasif"} como primera línea y el servidor contesta con sus tablas y cierra. Uno de
antes de la 1.8.7 no entiende esa línea y corta sin decir nada: así se sabe que es antiguo. Uno que no acepta la conexión
o no contesta a tiempo, no contesta. El tiempo es corto: esto se pregunta a todos los servidores de la lista a la vez.
"""
import binascii
import json
import socket

from . import ed25519, enlinea, identidad_red, red

NO_CONTESTA, ANTIGUO, APAGADAS, BIEN = "no_contesta", "antiguo", "apagadas", "bien"
TIEMPO = 3.0


def mi_pub():
    """Tu identidad pública en los servidores, para que te diga dónde estás tú. Vacío si aún no tienes, o si está dañada:
    no se crea ninguna por mirar las clasificaciones."""
    s = identidad_red.identidad(crear=False)
    return binascii.hexlify(ed25519.publica(s)).decode("ascii") if s else ""


def consultar(servidor, filtro=None, timeout=TIEMPO, pub=""):
    """(estado, respuesta) de un servidor de la lista: BIEN con sus tablas; APAGADAS si las tiene apagadas; ANTIGUO si
    es de una versión que no las conoce; NO_CONTESTA si no se ha podido hablar con él."""
    d = red.analizar_direccion(servidor.get("dir", ""))
    if d is None:
        return NO_CONTESTA, None
    host, puerto = d
    if ":" not in servidor.get("dir", "").replace(red.PREFIJO, ""):
        puerto = enlinea.PUERTO
    pedido = {"t": "clasif", "filtro": filtro or {}}
    if pub:
        pedido["pub"] = pub
    linea = (json.dumps(pedido, ensure_ascii=False) + "\n").encode("utf-8")
    cli = enlinea.ClienteServidor()
    estado = NO_CONTESTA
    for tls in (True, False):
        s = None
        try:
            s, _ = cli._abrir(host, puerto, timeout, tls)
            s.settimeout(timeout)
            s.sendall(linea)
            try:
                r = enlinea._Lineas(s).leer()
            except (ConnectionResetError, ConnectionAbortedError):
                r = None                                 # corta de golpe: igual que cortar sin contestar
            if r is None:
                estado = ANTIGUO                         # ha aceptado la conexión y ha cortado sin contestar
            elif r.get("t") == "clasif":
                return (BIEN if r.get("activa") else APAGADAS), r
        except (OSError, ValueError, socket.timeout):
            pass
        finally:
            if s is not None:
                try:
                    s.close()
                except OSError:
                    pass
    return estado, None
