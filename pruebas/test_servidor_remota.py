"""La administración remota del servidor (servidor/remota.py), con un servidor de verdad en este equipo.

Cada prueba habla HTTP con él por un enchufe, como lo haría quien quisiera saltarse algo: sin sesión, sin la seña, con
otra página de origen, con peticiones rotas o enormes, probando claves. Y lo que tiene que ir bien: entrar, cada acción
con su apunte en la auditoría, los permisos, cambiar la clave, reiniciar y restaurar una copia.
"""
import asyncio
import http.client
import json
import os
import re
import socket
import ssl
import subprocess
import sys
import threading
import time
import zipfile

import pytest

from panel_servidor import motor as M
from servidor import acciones, nucleo, opciones, remota, remota_acceso as acceso, remota_http, remota_web
from test_servidor_capacidad import Ligero
from test_servidor_panel import Banquito, _conf, _esperar

CLAVE = "una frase larga de prueba"
MALA = "otra frase que no es la buena"


class Sitio:
    """Un servidor en marcha con su administración remota, y un cliente que manda lo que se le diga."""

    def __init__(self, tmp_path, clave=CLAVE, **mas):
        self.ruta = _conf(tmp_path, **dict({"remota": "si", "remota_puerto": 0}, **mas))
        self.datos = str(tmp_path / "datos_servidor")
        if clave:
            acceso.poner(self.datos, clave)
        self.lineas = []
        self.m = M.Motor(self.ruta, registrar=self.lineas.append)
        self.galleta, self.csrf, self.vistas = "", "", {}

    def arrancar(self, abierta=True):
        self.m.arrancar()
        assert _esperar(self.m.en_marcha, 40), self.lineas
        if abierta:
            assert _esperar(lambda: self.puerto, 20), self.lineas
        return self

    @property
    def srv(self):
        return self.m.srv

    @property
    def servicio(self):
        return getattr(self.m.srv, "remota", None)

    @property
    def puerto(self):
        return self.servicio and self.servicio.puerto

    def en_hilo(self, f):
        """Hace algo dentro del hilo del servidor y espera el resultado."""
        r, listo = [], threading.Event()
        self.m.pedir(f, lambda v, e: (r.append((v, e)), listo.set()))
        assert listo.wait(10)
        assert r[0][1] is None, r[0][1]
        return r[0][0]

    def pedir(self, metodo, camino, cuerpo=None, cabeceras=None, bruto=None):
        """(estado, objeto o bytes). Las cabeceras de la respuesta quedan en ``vistas``."""
        con = http.client.HTTPConnection("127.0.0.1", self.puerto, timeout=15)
        h = {"Cookie": self.galleta, "X-CSRF": self.csrf}
        if cuerpo is not None or bruto is not None:
            h["Content-Type"] = "application/json"
        h.update(cabeceras or {})
        h = {k: v for k, v in h.items() if v}
        try:
            con.request(metodo, camino, body=bruto if bruto is not None else None if cuerpo is None else json.dumps(cuerpo), headers=h)
            r = con.getresponse()
            datos = r.read()
            self.vistas = {k.lower(): v for k, v in r.getheaders()}
            return r.status, json.loads(datos) if "json" in (r.getheader("Content-Type") or "") else datos
        finally:
            con.close()

    def directo(self, bruto, fin=True, ip="127.0.0.1", espera=10.0):
        """Atiende unos bytes tal cual, sin enchufe de por medio, y devuelve lo que contesta el servidor. Los filtros de red
        que hay en algunos equipos arreglan las peticiones rotas y cambian las cabeceras: por ahí no se podría comprobar."""
        class Escritor:
            def __init__(self):
                self.b = b""

            def write(self, b):
                self.b += b

            async def drain(self):
                pass

            def close(self):
                pass

            def get_extra_info(self, que):
                return (ip, 5) if que == "peername" else None
        e = Escritor()

        async def atender():
            lector = asyncio.StreamReader(limit=remota_http.MAX_CABECERA)
            lector.feed_data(bruto)
            if fin:
                lector.feed_eof()
            await asyncio.create_task(self.servicio._atender(lector, e))
        asyncio.run_coroutine_threadsafe(atender(), self.m.loop).result(espera)
        return e.b

    def a_pelo(self, bruto, espera=8.0):
        """Manda unos bytes tal cual y devuelve todo lo que contesta hasta que cierra o se cansa."""
        with socket.create_connection(("127.0.0.1", self.puerto), timeout=espera) as s:
            try:
                s.sendall(bruto)
            except OSError:
                pass
            out = b""
            try:
                while True:
                    t = s.recv(65536)
                    if not t:
                        break
                    out += t
            except OSError:
                pass
            return out

    def entrar(self, clave=CLAVE, cliente="web"):
        e, d = self.pedir("POST", "/api/entrar", {"clave": clave, "cliente": cliente})
        if e == 200:
            self.galleta, self.csrf = self.vistas["set-cookie"].split(";")[0], d["csrf"]
        return e, d

    def accion(self, nombre, sola=False, **datos):
        return self.pedir("POST", "/api/accion", {"accion": nombre, "datos": datos, "sola": sola})

    def hecha(self, nombre, **datos):
        e, d = self.accion(nombre, **datos)
        assert e == 200 and d["ok"], (nombre, e, d)
        return d

    def auditoria(self):
        try:
            with open(os.path.join(self.datos, "auditoria.txt"), encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            return ""

    def parar(self):
        if self.m.estado != M.PARADO:
            self.m.parar()
            self.m.esperar_parado(20)


@pytest.fixture(autouse=True)
def deprisa(monkeypatch):
    monkeypatch.setattr(remota, "CADA", 0.1)
    monkeypatch.setattr(nucleo.firma, "verificar", lambda *a: True)


@pytest.fixture
def sitio(tmp_path):
    hechos = []

    def hacer(arrancar=True, abierta=True, **mas):
        s = Sitio(tmp_path, **mas)
        hechos.append(s)
        return s.arrancar(abierta) if arrancar else s
    yield hacer
    for s in hechos:
        s.parar()


# ================================================================= cuándo se abre
def test_de_serie_esta_apagada_y_sin_clave_no_se_abre(sitio):
    serie = opciones.valores_de_serie()
    assert serie["remota"] == "no" and serie["remota_interfaz"] == "127.0.0.1"
    s = sitio(clave=None, remota="no", abierta=False)
    time.sleep(0.5)
    assert s.servicio is not None and s.puerto is None
    # se enciende en marcha: sin clave sigue cerrada, y lo dice una sola vez
    s.en_hilo(lambda srv: srv.ajustes_cambiar({"remota": "si"}, "consola"))
    assert _esperar(lambda: any("no tiene clave" in l for l in s.lineas), 5)
    time.sleep(0.5)
    assert s.puerto is None and sum("no tiene clave" in l for l in s.lineas) == 1
    # la clave por archivo, sin órdenes: se recoge, se borra, y se abre sola
    archivo = os.path.join(s.datos, acceso.ARCHIVO_CLAVE)
    with open(archivo, "w", encoding="utf-8-sig") as f:
        f.write(CLAVE + "\n")
    assert _esperar(lambda: s.puerto, 10) and not os.path.exists(archivo)
    guardado = open(os.path.join(s.datos, acceso.ARCHIVO), encoding="utf-8").read()
    assert CLAVE not in guardado and "scrypt" in guardado and not any(CLAVE in l for l in s.lineas)
    assert s.entrar()[0] == 200
    # apagarla en marcha cierra el puerto
    puerto = s.puerto
    s.en_hilo(lambda srv: srv.ajustes_cambiar({"remota": "no"}, "consola"))
    assert _esperar(lambda: s.puerto is None, 5)
    with pytest.raises(OSError):
        socket.create_connection(("127.0.0.1", puerto), timeout=3).close()
    s.en_hilo(lambda srv: srv.ajustes_cambiar({"remota": "si"}, "consola"))
    assert _esperar(lambda: s.puerto, 10) and s.accion("estado")[0] == 401      # y al volver a encenderla, hay que entrar otra vez


def test_una_clave_mala_en_el_archivo_no_se_pone_y_se_borra(tmp_path):
    ruta = tmp_path / acceso.ARCHIVO_CLAVE
    ruta.write_text("corta", encoding="utf-8")
    dicho = acceso.recoger(str(tmp_path))
    assert "no vale" in dicho and "corta" not in dicho and not ruta.exists() and acceso.leer(str(tmp_path)) is None
    for mala in ("", "corta", "aaaaaaaaaaaaaaaa", "x" * 300, "con\nsalto de linea"):
        with pytest.raises(ValueError):
            acceso.poner(str(tmp_path), mala)
    acceso.poner(str(tmp_path), "contraseña larga")
    d = acceso.leer(str(tmp_path))
    assert acceso.comprobar("contrasen\u0303a larga", d) and not acceso.comprobar("contrasena larga", d)      # la misma ñ, escrita de dos maneras
    (tmp_path / acceso.ARCHIVO).write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError):
        acceso.leer(str(tmp_path))


def test_fuera_de_este_equipo_no_se_abre_sin_certificado(sitio, monkeypatch):
    """Sin TLS no se escucha en otra dirección que la de este equipo. No se llega a abrir nada hacia fuera."""
    abiertas = []
    monkeypatch.setattr(nucleo.Servidor, "_contexto_tls", lambda self, modo=None: None)
    s = sitio(arrancar=False, remota_interfaz="0.0.0.0")
    de_verdad = remota.asyncio.start_server

    async def espia(f, interfaz, puerto, **mas):
        abiertas.append((interfaz, mas.get("ssl")))
        return await de_verdad(f, "127.0.0.1", 0, **mas)
    monkeypatch.setattr(remota.asyncio, "start_server", espia)
    s.arrancar(abierta=False)
    assert _esperar(lambda: any("no hay certificado para cifrar" in l for l in s.lineas), 10)
    assert s.puerto is None and ("0.0.0.0", None) not in abiertas


def test_con_cifrado_da_el_certificado_del_servidor(sitio):
    s = sitio(cifrado="auto")
    assert s.servicio.cifrado and s.servicio.huella == s.srv.huella_cert and len(s.servicio.huella) == 64
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE
    con = http.client.HTTPSConnection("127.0.0.1", s.puerto, timeout=10, context=ctx)
    con.request("POST", "/api/entrar", body=json.dumps({"clave": CLAVE}), headers={"Content-Type": "application/json"})
    r = con.getresponse()
    r.read()
    galleta = r.getheader("Set-Cookie")
    con.close()
    assert r.status == 200 and galleta.startswith("__Host-pb_admin=") and all(x in galleta for x in ("; Secure", "; HttpOnly", "; SameSite=Strict", "; Path=/"))
    assert not s.a_pelo(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n", 5).startswith(b"HTTP/1.1 200")      # sin cifrar no contesta nada


# ================================================================= entrar
def test_entrar_y_salir(sitio):
    s = sitio()
    assert s.pedir("GET", "/api/sesion")[1] == {"ok": True, "dentro": False, "codigo": "sin_sesion"}
    e, d = s.entrar()
    assert e == 200 and d["permiso"] == "todo" and d["queda"] > 1700 and "HttpOnly" in s.vistas["set-cookie"] and "SameSite=Strict" in s.vistas["set-cookie"]
    assert s.hecha("estado")["datos"]["nombre"] == "Servidor de pruebas del panel"
    assert s.pedir("GET", "/api/sesion")[1]["csrf"] == s.csrf
    # en la memoria del servidor no está el identificador, solo su resumen
    ident = s.galleta.split("=", 1)[1]
    assert ident not in repr(s.servicio.sesiones._de)
    assert s.pedir("POST", "/api/salir", {})[0] == 200 and "Max-Age=0" in s.vistas["set-cookie"]
    e, d = s.accion("estado")
    assert e == 401 and d["codigo"] == "sin_sesion"
    a = s.auditoria()
    assert "remota web 1\tentrar" in a and "remota web 1\tsalir" in a and CLAVE not in a and "127.0.0.1" not in a


def test_clave_mala_y_bloqueo(sitio):
    s = sitio(remota_intentos=3, remota_bloqueo_minutos=1)
    for _ in range(2):
        e, d = s.entrar(MALA)
        assert e == 401 and d["codigo"] == "clave"
    e, d = s.entrar(MALA)
    assert e == 429 and d["codigo"] == "bloqueo" and int(s.vistas["retry-after"]) >= 59
    assert s.entrar()[0] == 429                                  # bloqueado: ni con la buena
    a = s.auditoria()
    assert a.count("clave mala") == 3 and "bloqueo" in a and MALA not in a and not any(MALA in l for l in s.lineas)
    s.servicio.intentos.reloj = lambda: time.monotonic() + 61    # pasa un minuto
    assert s.entrar()[0] == 200


def test_claves_que_no_son_texto(sitio):
    s = sitio(remota_intentos=50)
    for rara in (None, 5, ["x"], {"a": 1}, "", "x" * 1000, "\u0000"):
        assert s.entrar(rara)[0] == 401
    assert s.entrar("á" * 1500)[0] == 413                        # antes de entrar solo se admite un cuerpo pequeño


def test_muchos_intentos_a_la_vez_no_se_saltan_el_bloqueo(sitio):
    s = sitio(remota_intentos=4, remota_peticiones=6000)
    estados = []

    def probar():
        con = http.client.HTTPConnection("127.0.0.1", s.puerto, timeout=20)
        try:
            con.request("POST", "/api/entrar", body=json.dumps({"clave": MALA}), headers={"Content-Type": "application/json"})
            estados.append(con.getresponse().status)
        except (OSError, http.client.HTTPException):
            estados.append(0)
        finally:
            con.close()
    hilos = [threading.Thread(target=probar) for _ in range(14)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join(30)
    assert estados.count(401) <= 3 and estados.count(429) >= 1 and 200 not in estados
    assert s.auditoria().count("clave mala") <= 4                # claves que se han llegado a comprobar


def test_sesion_caducada(sitio):
    s = sitio(remota_sesion_minutos=5, remota_sesion_horas=1)
    s.entrar()
    salto = [0.0]
    s.servicio.sesiones.reloj = lambda: time.monotonic() + salto[0]
    salto[0] = 200
    assert s.accion("estado", sola=True)[0] == 200               # lo que se refresca solo no la alarga
    salto[0] = 290
    assert s.accion("estado", sola=True)[1]["queda"] <= 11
    salto[0] = 310
    e, d = s.accion("estado")
    assert e == 401 and d["codigo"] == "caducada"
    s.entrar()
    for minuto in range(1, 13):                                  # usándola cada cuatro minutos dura, pero no más de una hora en total
        salto[0] = 310 + 240 * minuto
        assert s.accion("estado")[0] == 200
    salto[0] = 310 + 3601
    assert s.accion("estado")[1]["codigo"] == "caducada"


# ================================================================= lo que no se atiende
def test_sin_sesion_sin_sena_o_desde_otra_pagina(sitio):
    s = sitio()
    for camino in ("/api/accion", "/api/clave", "/api/salir"):
        e, d = s.pedir("POST", camino, {"accion": "estado"})
        assert e == 401 and d["codigo"] == "sin_sesion"
    s.entrar()
    antes = s.auditoria()
    buena, aviso = s.csrf, {"accion": "aviso", "datos": {"texto": "Hola"}}
    for sena in ("", "x", buena[:-1], buena + "x"):
        s.csrf = sena
        e, d = s.pedir("POST", "/api/accion", aviso)
        assert e == 403 and d["codigo"] == "sena"
    s.csrf = buena
    for cabeceras in ({"Origin": "https://malo.example"}, {"Origin": "null"}, {"Sec-Fetch-Site": "cross-site"}, {"Sec-Fetch-Site": "same-site"}):
        e, d = s.pedir("POST", "/api/accion", aviso, cabeceras)
        assert e == 403 and d["codigo"] == "otra_pagina", cabeceras
        assert s.pedir("POST", "/api/entrar", {"clave": CLAVE}, cabeceras)[0] == 403
    assert s.pedir("POST", "/api/accion", aviso, {"Content-Type": "text/plain"})[0] == 415      # lo que un formulario ajeno sí puede mandar
    assert s.pedir("GET", "/api/accion")[0] == 404 and s.pedir("PUT", "/api/accion", aviso)[0] == 405
    assert s.auditoria() == antes
    # la galleta repetida no vale: ninguna de las dos
    e, d = s.pedir("POST", "/api/accion", aviso, {"Cookie": s.galleta + "; pb_admin=otra"})
    assert e == 401
    assert s.pedir("POST", "/api/accion", aviso, {"Origin": "http://127.0.0.1:%d" % s.puerto, "Sec-Fetch-Site": "same-origin"})[0] == 200


def test_peticiones_rotas_y_enormes(sitio):
    s = sitio(remota_peticiones=6000)
    s.entrar()
    H = b"Host: x\r\n"
    casos = {
        b"hola\r\n\r\n": 400, b"GET / HTTP/1.1\r\n\r\n": 400, b"GET / HTTP/3.0\r\n" + H + b"\r\n": 505, b"GET http://x/ HTTP/1.1\r\n" + H + b"\r\n": 400,
        b"GET / HTTP/1.1\r\n" + H + b" doblada: x\r\n\r\n": 400, b"GET / HTTP/1.1\r\n" + H + b"sin dos puntos\r\n\r\n": 400,
        b"GET / HTTP/1.1\r\n" + H + b"X: \xff\r\n\r\n": 400, b"GET / HTTP/1.1\r\n" + H + b"X: a\x00b\r\n\r\n": 400,
        b"GET / HTTP/1.1\r\n" + H + H + b"\r\n": 400,
        b"POST /api/entrar HTTP/1.1\r\n" + H + b"Transfer-Encoding: chunked\r\n\r\n0\r\n\r\n": 400,
        b"POST /api/entrar HTTP/1.1\r\n" + H + b"Content-Length: 5\r\nContent-Length: 6\r\n\r\n": 400,
        b"POST /api/entrar HTTP/1.1\r\n" + H + b"Content-Length: -5\r\n\r\n": 400, b"POST /api/entrar HTTP/1.1\r\n" + H + b"Content-Length: +5\r\n\r\n": 400,
        b"POST /api/entrar HTTP/1.1\r\n" + H + b"Content-Type: application/json\r\n\r\n": 411,
        b"POST /api/entrar HTTP/1.1\r\n" + H + b"Content-Type: application/json\r\nContent-Length: 9999999999\r\n\r\n": 413,
        b"GET / HTTP/1.1\r\n" + H + b"X: " + b"a" * 9000 + b"\r\n\r\n": 431, b"GET / HTTP/1.1\r\n" + H + b"X: a\r\n" * 60 + b"\r\n": 431,
        b"A" * 20000: 431,
    }
    for bruto, estado in casos.items():
        r = s.directo(bruto)
        assert r.startswith(b"HTTP/1.1 %d " % estado), (bruto[:80], r[:80])
        assert r.count(b"HTTP/1.1 ") == 1 and b"Traceback" not in r           # se contesta una vez y se corta
    for cuerpo in (b"{", b"[1]", b"5", b"{\"a\": NaN}", b"\xff\xfe", b"[" * 1500):
        e, d = s.pedir("POST", "/api/entrar", bruto=cuerpo)
        assert e == 400 and d["codigo"] == "json", cuerpo
    e, d = s.pedir("POST", "/api/accion", bruto=b"{\"accion\": \"" + b"a" * (300 * 1024) + b"\"}")
    assert e == 413 and d["codigo"] == "grande"
    # dos peticiones seguidas por la misma conexión, y una que no lee su cuerpo no confunde a la siguiente
    r = s.directo(b"POST /nada HTTP/1.1\r\n" + H + b"Content-Length: 31\r\n\r\nGET /admin.css HTTP/1.1\r\nHost:x" + b"GET /api/sesion HTTP/1.1\r\n" + H + b"Connection: close\r\n\r\n")
    assert r.count(b"HTTP/1.1 ") == 2 and b"404" in r and b"\"dentro\": false" in r and b"text/css" not in r
    # y ninguna ruta saca archivos
    for camino in ("/admin.html", "/../servidor.conf", "/%2e%2e/servidor.conf", "//etc/passwd", "/web/admin.js", "/admin.css/", "/api/", "/api"):
        assert s.pedir("GET", camino)[0] == 404, camino
    assert s.hecha("estado")                                     # y sigue en pie
    assert not any("Error en la administración" in l for l in s.lineas), s.lineas


def test_conexiones_mudas_y_tope_por_origen(sitio, monkeypatch):
    monkeypatch.setattr(remota_http, "OCIOSA_SIN_SESION", 1.0)
    monkeypatch.setattr(remota_http, "ESPERA_CABECERA", 1.0)
    s = sitio()
    t0 = time.time()
    assert s.directo(b"", fin=False) == b"" and s.directo(b"GET / HT", fin=False).startswith(b"HTTP/1.1 408") and time.time() - t0 < 7
    monkeypatch.setattr(remota_http, "OCIOSA_SIN_SESION", 30.0)
    mudas = [socket.create_connection(("127.0.0.1", s.puerto), timeout=5) for _ in range(remota.MAX_POR_ORIGEN)]
    try:
        assert _esperar(lambda: len(s.servicio._tareas) == remota.MAX_POR_ORIGEN, 5)
        assert s.a_pelo(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n", 5) == b""
    finally:
        for m in mudas:
            m.close()
    assert _esperar(lambda: not s.servicio._tareas, 5) and s.entrar()[0] == 200


def test_ritmo_de_peticiones(sitio):
    s = sitio(remota_peticiones=60)
    estados = [s.pedir("GET", "/api/sesion")[0] for _ in range(45)]
    assert estados[:25] == [200] * 25 and 429 in estados


def test_lista_de_direcciones(sitio):
    s = sitio(remota_ips="10.0.0.0/8")
    assert s.entrar()[0] == 200                                  # desde este mismo equipo, siempre
    sirve = s.servicio._ip_admitida
    galleta, csrf = s.galleta.encode(), s.csrf.encode()
    uno = b"POST /api/accion HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\nCookie: " + galleta + b"\r\nX-CSRF: " + csrf + b"\r\nContent-Length: 20\r\n\r\n{\"accion\": \"estado\"}"
    assert s.directo(uno, ip="10.1.2.3").startswith(b"HTTP/1.1 200") and s.directo(uno, ip="11.1.2.3") == b""
    assert sirve("10.1.2.3") and sirve("::ffff:10.1.2.3") and not sirve("11.1.2.3") and not sirve("2001:db8::1") and not sirve("")
    assert s.directo(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n", ip="11.1.2.3") == b""      # ni una respuesta
    assert acceso.origen("2001:db8::1") == acceso.origen("2001:db8::ffff") != acceso.origen("2001:db8:0:1::1")


# ================================================================= la página
def test_la_pagina_y_sus_cabeceras(sitio):
    s = sitio()
    for camino, tipo in (("/", "text/html"), ("/admin.css", "text/css"), ("/admin.js", "text/javascript"), ("/textos.json", "application/json")):
        cabecera, contenido = s.directo(b"GET " + camino.encode() + b" HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n").split(b"\r\n\r\n", 1)
        lineas = cabecera.decode("ascii").split("\r\n")
        v = {k.lower(): x for k, x in (l.split(": ", 1) for l in lineas[1:])}
        assert lineas[0] == "HTTP/1.1 200 OK" and v["content-type"].startswith(tipo) and int(v["content-length"]) == len(contenido)
        csp = v["content-security-policy"]
        assert "default-src 'none'" in csp and "script-src 'self';" in csp and "unsafe" not in csp and "frame-ancestors 'none'" in csp
        assert v["x-frame-options"] == "DENY" and v["x-content-type-options"] == "nosniff" and v["referrer-policy"] == "no-referrer" and v["cache-control"] == "no-store"
        assert "server" not in v
        if camino == "/":
            html = contenido.decode("utf-8")
    assert '<html lang="es" dir="ltr">' in html and "{{" not in html
    assert not re.search(r"<script(?![^>]*\bsrc=)|\son\w+=|\sstyle=|javascript:|https?://", html)       # nada en línea ni de fuera
    js = open(os.path.join(remota_web.CARPETA, "admin.js"), encoding="utf-8").read()
    assert not re.search(r"innerHTML|outerHTML|insertAdjacent|document\.write|\beval\(|new Function|localStorage|sessionStorage|https?://", js)
    # cada campo con su etiqueta, cada tabla con su título y cada referencia, a algo que existe
    ids = re.findall(r'\sid="([^"]+)"', html)
    assert len(ids) == len(set(ids))
    for x in re.findall(r'(?:for|aria-labelledby|aria-describedby)="([^"]+)"', html):
        assert set(x.split()) <= set(ids), x
    for x in re.findall(r"<(?:input|select)\b[^>]*>", html):
        assert " hidden" in x or 'for="%s"' % re.search(r'id="([^"]+)"', x).group(1) in html, x
    assert html.count("<table") == html.count("<caption") and html.count("<h1") == 1 and html.count("<main") == 1
    # si el código no llegara a cargarse, el navegador no puede poner una clave en la dirección de la página
    assert html.count("<form") == len(re.findall(r'<form[^>]* method="(?:post|dialog)"', html)) and not re.search(r"<input[^>]* name=", html)
    # lo que crea el código lleva su propio prefijo: un campo no puede llamarse como algo que ya está en la página
    assert not any(i.startswith(("pc-", "opc-")) for i in ids) and '"pc-" + c.id' in js and '"opc-" + o.clave' in js
    t = remota_web.textos()
    for clave in set(re.findall(r'\bT\("(\w+)"', js)) - {"entrada_"}:
        assert clave in t, clave
    assert s.pedir("GET", "/favicon.ico")[0] == 204 and s.directo(b"HEAD / HTTP/1.1\r\nHost: x\r\n\r\n").endswith(b"\r\n\r\n")


def test_sin_pagina_web_queda_el_panel(sitio):
    s = sitio(remota_web="no")
    assert s.pedir("GET", "/")[0] == 404 and s.pedir("GET", "/textos.json")[0] == 404
    assert s.entrar(cliente="panel")[0] == 200 and "remota panel 1\tentrar" in s.auditoria()


# ================================================================= las acciones
def _numero(s, nombre):
    return next(c["id"] for c in s.hecha("listas")["datos"]["cuentas"] if c["nombre"] == nombre)


def test_cada_accion_y_su_auditoria(sitio):
    s = sitio()
    s.entrar()
    juego = Banquito(s.m.foto["puerto"])
    ana, luis = Ligero(juego, "Ana"), Ligero(juego, "Luis")
    assert ana.ok and luis.ok
    d = s.hecha("estado", registro_desde=0)["datos"]
    assert {g["nombre"] for g in d["jugadores"]} == {"Ana", "Luis"} and d["registro"] and d["registro_n"] >= len(d["registro"])
    assert s.hecha("estado", registro_desde=s.hecha("estado", registro_desde=0)["datos"]["registro_n"])["datos"]["registro"] == []
    n = _numero(s, "Luis")
    vistas = set()

    def con_apunte(nombre, apunte, **datos):
        antes = s.auditoria()
        r = s.hecha(nombre, **datos)
        nuevas = s.auditoria()[len(antes):]
        assert "\tremota web 1\t%s" % apunte in nuevas, (nombre, nuevas)
        vistas.add(nombre)
        return r
    con_apunte("aviso", "aviso", texto="Reinicio a las ocho")
    con_apunte("decir", "decir", cuenta=n, texto="Hola")
    con_apunte("administrador", "admin", cuenta=n, poner=True)
    con_apunte("administrador", "quitaradmin", cuenta=n, poner=False)
    con_apunte("expulsar", "expulsar", cuenta=n, motivo="Prueba")
    assert _esperar(lambda: {g["nombre"] for g in s.hecha("estado")["datos"]["jugadores"]} == {"Ana"}, 5)
    con_apunte("vetar", "vetar", cuenta=n, motivo="Prueba")
    assert next(c for c in s.hecha("listas")["datos"]["cuentas"] if c["id"] == n)["vetado"]
    con_apunte("perdonar", "perdonar", cuenta=n)
    con_apunte("renombrar", "renombrar", cuenta=n, nuevo="Luisa")
    assert _numero(s, "Luisa") == n
    con_apunte("borrar_cuenta", "borrarcuenta", cuenta=n)
    assert "ya no existe" in s.accion("vetar", cuenta=n)[1]["texto"]
    codigo = con_apunte("invitar", "invitar")["datos"]["codigo"]
    assert codigo in [i["codigo"] for i in s.hecha("listas")["datos"]["invitaciones"]]
    con_apunte("anular_invitacion", "anular", codigo=codigo)
    con_apunte("guardar", "guardar")
    con_apunte("copia", "copia")
    copias = s.hecha("copias")["datos"]
    assert copias and set(copias[0]) == {"nombre", "momento", "bytes", "automatica"} and os.sep not in copias[0]["nombre"]
    con_apunte("mensaje_dia", "", texto="Bienvenidos")
    assert opciones.leer(s.ruta)[0]["mensaje_dia"] == "Bienvenidos" and s.hecha("estado")["datos"]["mensaje_dia"] == "Bienvenidos"
    con_apunte("orden", "guardar", texto="guardar")
    calle = s.hecha("calle")["datos"]
    assert calle["sucesos"]
    con_apunte("suceso_programar", "temporada programar", suceso=calle["sucesos"][0]["id"], hora="23:59", minutos=5)
    con_apunte("suceso_lanzar", "temporada lanzar", suceso=calle["sucesos"][0]["id"], minutos=5)
    con_apunte("suceso_terminar", "temporada parar")
    con_apunte("nota_borrar", "notas borrar", nota=1)
    con_apunte("notas_borrar", "notas borrar")
    if calle["productos"]:
        con_apunte("precio", "mercado", producto=calle["productos"][0]["id"], pct=110)
    else:
        vistas.add("precio")
    con_apunte("boletin", "mercado boletin")
    con_apunte("ajustar", "", cambios={"bienvenida": "Hola"})
    apuntes = s.hecha("auditoria", cuantas=500)["datos"]
    assert apuntes[0]["cuando"] and any(a["quien"] == "remota web 1" and a["que"].startswith("vetar") for a in apuntes)
    assert s.hecha("ordenes")["datos"] and s.hecha("opciones")["datos"]
    # no queda ninguna acción sin probar: las tres que paran el servidor tienen su prueba aparte
    assert vistas | {"estado", "listas", "calle", "auditoria", "ordenes", "copias", "opciones", "reiniciar", "apagar", "restaurar"} == set(acciones.ACCIONES)


def test_datos_que_no_valen(sitio):
    s = sitio()
    s.entrar()
    antes = s.auditoria()
    malos = [("no_existe", {}), ("aviso", {}), ("aviso", {"texto": 5}), ("aviso", {"texto": "x" * 301}), ("aviso", {"texto": "a", "otro": 1}), ("vetar", {"cuenta": "1"}),
             ("vetar", {"cuenta": True}), ("vetar", {"cuenta": -1}), ("vetar", {"cuenta": 999}), ("administrador", {"cuenta": 1, "poner": "si"}), ("reiniciar", {"aviso": 9999}),
             ("restaurar", {"copia": "../../otra.zip"}), ("restaurar", {"copia": "no_hay.zip"}), ("ajustar", {"cambios": []}), ("renombrar", {"cuenta": 1, "nuevo": "a:b"})]
    for nombre, datos in malos:
        e, d = s.pedir("POST", "/api/accion", {"accion": nombre, "datos": datos})
        assert e == 400 and not d["ok"] and d["texto"], (nombre, datos, e)
    for raro in (None, 5, ["estado"], {"a": 1}):
        assert s.pedir("POST", "/api/accion", {"accion": raro})[0] == 400
    assert s.pedir("POST", "/api/accion", {"accion": "estado", "datos": [1]})[0] == 400
    assert s.auditoria() == antes and s.m.en_marcha()
    # un texto con saltos de línea no puede colar otra orden ni otra línea en la auditoría
    s.hecha("aviso", texto="uno\napagar\t2020-01-01")
    nuevas = s.auditoria()[len(antes):]
    assert nuevas.count("\n") == 1 and nuevas.count("\t") == 3 and s.m.en_marcha()


def test_opciones_a_distancia(sitio):
    s = sitio(clave="una frase larga de prueba")
    s.entrar()
    todas = {o["clave"]: o for x in s.hecha("opciones")["datos"] for o in x["opciones"]}
    assert set(todas) == {o.clave for o in opciones.OPCIONES}
    d = s.hecha("ajustar", cambios={"clave": "secreto de jugadores", "max_jugadores": 7, "puerto": 47999})["datos"]
    assert "max_jugadores" in d["aplicadas"] and d["reinicio"] == ["puerto"] and not d.get("errores")
    assert s.m.srv.cfg["max_jugadores"] == 7 and opciones.leer(s.ruta)[0]["max_jugadores"] == 7
    todas = {o["clave"]: o for x in s.hecha("opciones")["datos"] for o in x["opciones"]}
    assert todas["clave"]["puesto"] and "secreto de jugadores" not in json.dumps(todas) + s.auditoria() + "".join(s.lineas)
    # una mala entre varias: no se toca ninguna
    r = s.hecha("ajustar", cambios={"max_jugadores": 9, "remota_interfaz": "cualquiera", "no_existe": 1})["datos"]
    assert set(r["errores"]) == {"remota_interfaz", "no_existe"} and s.m.srv.cfg["max_jugadores"] == 7


@pytest.mark.parametrize("permiso,puede,no_puede", [
    ("ver", ("estado", "listas", "calle"), ("aviso", "copias", "guardar", "opciones", "auditoria", "orden", "apagar")),
    ("moderar", ("estado", "guardar", "copias", "invitar"), ("opciones", "ajustar", "orden", "reiniciar", "apagar", "restaurar", "borrar_cuenta", "administrador", "auditoria"))])
def test_permisos(sitio, permiso, puede, no_puede):
    s = sitio(remota_permisos=permiso)
    assert s.entrar()[1]["permiso"] == permiso
    for nombre in puede:
        s.hecha(nombre)
    for nombre in no_puede:
        e, d = s.accion(nombre, **({"texto": "apagar"} if nombre in ("orden", "aviso") else {}))
        assert e == 403 and d["codigo"] == "permiso", nombre
    assert s.pedir("POST", "/api/clave", {"actual": CLAVE, "nueva": "otra frase bien larga"})[0] == 403
    assert "sin permiso\t" + no_puede[0] in s.auditoria()


def test_moderando_no_se_hace_administrador_a_nadie(sitio):
    """La opción admins da la administración por el nombre: con permiso de moderar no se le puede poner a nadie ese nombre."""
    s = sitio(remota_permisos="moderar", admins="Jefa", primer_admin="no")
    s.entrar()
    assert Ligero(Banquito(s.m.foto["puerto"]), "Luis").ok
    for nombre in ("Jefa", "jefa", " JEFA ", "Je\u200bfa"):
        e, d = s.accion("renombrar", cuenta=_numero(s, "Luis"), nuevo=nombre)
        assert e == 400 or not next(c for c in s.hecha("listas")["datos"]["cuentas"])["admin"], nombre
    assert [c["admin"] for c in s.hecha("listas")["datos"]["cuentas"]] == [False] and "admins" in s.accion("renombrar", cuenta=1, nuevo="jefa")[1]["texto"]


def test_cambiar_la_clave_cierra_las_demas_sesiones(sitio):
    s = sitio()
    s.entrar()
    otra = s.galleta, s.csrf
    s.galleta = s.csrf = ""
    s.entrar()
    assert s.pedir("POST", "/api/clave", {"actual": MALA, "nueva": "otra frase bien larga"})[0] == 403
    e, d = s.pedir("POST", "/api/clave", {"actual": CLAVE, "nueva": "corta"})
    assert e == 400 and "al menos" in d["texto"]
    assert s.pedir("POST", "/api/clave", {"actual": CLAVE, "nueva": "otra frase bien larga"})[0] == 200
    time.sleep(0.5)                                              # y el vigilante no la toma por una clave puesta desde fuera
    assert s.accion("estado")[0] == 200
    mia = s.galleta, s.csrf
    s.galleta, s.csrf = otra
    assert s.accion("estado")[0] == 401
    s.galleta = s.csrf = ""
    assert s.entrar()[0] == 401 and s.entrar("otra frase bien larga")[0] == 200
    # si la cambian desde el propio equipo, se cierran todas
    acceso.poner(s.datos, "la tercera frase larga")
    s.galleta, s.csrf = mia
    assert _esperar(lambda: s.accion("estado")[0] == 401, 5)


# ================================================================= parar, reiniciar y restaurar
def test_reiniciar_y_restaurar_desde_fuera(sitio):
    s = sitio()
    s.entrar()
    ana = Ligero(Banquito(s.m.foto["puerto"]), "Ana")
    assert ana.ok
    s.hecha("guardar")
    s.hecha("copia")
    copia = s.hecha("copias")["datos"][0]["nombre"]
    with zipfile.ZipFile(os.path.join(s.datos, "copias", copia)) as z:
        assert not any(acceso.ARCHIVO in n for n in z.namelist())
    s.hecha("borrar_cuenta", cuenta=_numero(s, "Ana"))
    assert s.hecha("listas")["datos"]["cuentas"] == []
    s.hecha("restaurar", copia=copia)
    assert "ya se está parando" in s.accion("reiniciar")[1].get("texto", "ya se está parando")
    assert s.m.esperar_parado(30) and s.m.causa_parada == "reinicio"      # el panel, con esa causa, lo vuelve a arrancar
    assert any("Copia restaurada" in l for l in s.lineas), s.lineas[-5:]
    s.m.hilo.join(10)
    s.arrancar()
    s.galleta = s.csrf = ""
    assert s.entrar()[0] == 200                                  # la clave no va en las copias, y sigue siendo la misma
    assert [c["nombre"] for c in s.hecha("listas")["datos"]["cuentas"]] == ["Ana"]
    a = s.auditoria()
    assert "restaurar\t" + copia in a
    s.hecha("reiniciar", aviso=0)
    assert s.m.esperar_parado(30) and s.m.causa_parada == "reinicio"
    s.m.hilo.join(10)
    s.arrancar()
    s.galleta = s.csrf = ""
    s.entrar()
    s.hecha("apagar")
    assert s.m.esperar_parado(30) and s.m.causa_parada != "reinicio"


def test_por_consola_la_clave_y_el_reinicio(tmp_path):
    """El servidor de verdad, en su propio programa, como en Linux: se le pone la clave por la entrada, se le manda
    reiniciar desde fuera y vuelve a arrancar solo, con el mismo puerto."""
    with socket.socket() as x:
        x.bind(("127.0.0.1", 0))
        puerto = x.getsockname()[1]
    ruta = _conf(tmp_path, remota="si", remota_puerto=puerto, datos=str(tmp_path / "datos"))
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PUERTOBRAVO_IDIOMA="es")
    orden = [sys.executable, "-m", "servidor", ruta]
    r = subprocess.run(orden + ["--clave-administracion"], input="corta\n", capture_output=True, text=True, encoding="utf-8", cwd=raiz, env=env, timeout=60)
    assert r.returncode == 1 and "al menos" in r.stdout
    r = subprocess.run(orden + ["--clave-administracion"], input=CLAVE + "\n", capture_output=True, text=True, encoding="utf-8", cwd=raiz, env=env, timeout=60)
    assert r.returncode == 0 and CLAVE not in r.stdout + r.stderr, r.stdout + r.stderr
    p = subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", cwd=raiz, env=env)
    salida = []
    threading.Thread(target=lambda: salida.extend(iter(p.stdout.readline, "")), daemon=True).start()

    class Suelto(Sitio):
        def __init__(self):
            self.galleta, self.csrf = "", ""
        puerto = property(lambda self: puerto)

    def entra(s):
        try:
            return s.entrar()[0] == 200
        except (OSError, http.client.HTTPException):
            return False
    try:
        s = Suelto()
        assert _esperar(lambda: entra(s), 40), salida
        assert s.hecha("reiniciar", aviso=0)["ok"]
        assert _esperar(lambda: any("vuelve a arrancar" in l for l in salida), 40), salida
        assert _esperar(lambda: entra(s), 40), salida
        s.hecha("apagar")
        p.wait(40)
        assert p.returncode == 0
    finally:
        if p.poll() is None:
            p.kill()
            p.wait(10)
