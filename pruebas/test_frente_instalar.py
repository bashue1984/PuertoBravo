"""Los paquetes de prueba son diminutos y no ejecutables. Sin red ni programas externos."""
import hashlib
import io
from pathlib import Path
import stat
from types import SimpleNamespace
import zipfile

import pygame
import pytest

from juego import frente_instalar as F, frente_sonoro, i18n
from pruebas.ayudas.menus import elegir
from pruebas.test_sedes_recuperadas import _base_militar, vecino as vecino

_INSTALAR = "Instalar Frente Sonoro en la carpeta"
_ACEPTAR = "Sí, descargar e instalar el juego oficial"
_ARCHIVOS = {"FrenteSonoro.exe": b"text fixture", "data/datos/audio.fsd": b"sample",
             "lib/fixture.pyc": b"fixture", "LICENCIAS.md": b"notice\r\n"}


def _paquete(extra=None):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for nombre, datos in _ARCHIVOS.items():
            z.writestr("FrenteSonoro/" + nombre, datos)
        z.writestr("FrenteSonoro/data/vacia/", b"")
        if extra is not None:
            z.writestr(extra, b"no")
    return b.getvalue()


def _fijar(monkeypatch, datos):
    monkeypatch.setattr(F, "_TAMANO", len(datos))
    monkeypatch.setattr(F, "_SHA256", hashlib.sha256(datos).hexdigest())


def test_ficha_fija_de_la_publicacion_1410():
    assert F._URL == "https://github.com/hxebolax/FrenteSonoro/releases/download/v1.4.10/FrenteSonoro-1.4.10.zip"
    assert F._TAMANO == 642270368
    assert F._SHA256 == "a8c931ed97fbac69e2b81f76c32e98b816e583226917eb9649b526255aa8191e"


def test_peticion_sin_credenciales_y_redireccion_solo_al_cdn_del_proyecto(monkeypatch):
    peticiones = []

    def cliente(proxy, redireccion):
        assert proxy.proxies == {} and redireccion is F._Redireccion

        def abrir(peticion, timeout):
            peticiones.append(peticion)
            assert timeout > 0
            return io.BytesIO(b"test")

        return SimpleNamespace(open=abrir)

    monkeypatch.setattr(F.urllib.request, "build_opener", cliente)
    with F._abrir(F._URL, desde=19) as respuesta:
        assert respuesta.read() == b"test"
    peticion, = peticiones
    assert peticion.full_url == F._URL and peticion.get_method() == "GET"
    assert peticion.get_header("Range") == "bytes=19-"
    assert {k.lower() for k, _ in peticion.header_items()} == {"accept", "user-agent", "range"}
    cdn = "https://release-assets.githubusercontent.com/github-production-release-asset/1491744066/a-b?firma=solo-prueba"
    F._validar_url(cdn, True)
    for url in (cdn, F._URL + "?token=a", F._URL.replace("https:", "http:"), F._URL.replace("github.com", "otra.invalid")):
        with pytest.raises(F.A.ErrorActualizacion):
            F._abrir(url)
    for url in (F._URL, cdn.replace("https:", "http:"), cdn.replace("1491744066", "123"),
                cdn.replace("https://", "https://a:b@"), cdn.replace(".com/", ".com:8443/"), cdn.replace("a-b", "../otro")):
        with pytest.raises(F.A.ErrorActualizacion):
            F._validar_url(url, True)
    assert peticiones == [peticion]


@pytest.mark.parametrize("nombre", [
    "../otro", "FrenteSonoro/../otro", "FrenteSonoro/./otro", r"FrenteSonoro\..\otro",
    "//servidor/red", "/FrenteSonoro/x", "C:/otra/cosa", "PuertoBravo.exe", "FrenteSonoro//x",
    "FrenteSonoro/data/datos/Audio.fsd", "FrenteSonoro/DATA/datos/otro", "FrenteSonoro/data/datos/audio.fsd/x",
    "FrenteSonoro/data:otro", "FrenteSonoro/NUL.txt", "FrenteSonoro/com1", "FrenteSonoro/uno. ", "FrenteSonoro/otra.",
])
def test_no_hay_rutas_fuera_del_juego_ni_colisiones(nombre):
    with zipfile.ZipFile(io.BytesIO(_paquete(nombre))) as z, pytest.raises(F.A.ErrorFirma):
        F._plan(z.infolist())


@pytest.mark.parametrize("caso", ["enlace", "union", "cifrado", "sin_juego", "sin_datos", "sin_lib", "tamano"])
def test_no_acepta_enlaces_ni_paquetes_incompletos(caso):
    with zipfile.ZipFile(io.BytesIO(_paquete())) as z:
        miembros = z.infolist()
    if caso == "enlace":
        miembros[0].external_attr = (stat.S_IFLNK | 0o777) << 16
    elif caso == "union":
        miembros[0].external_attr |= 0x400
    elif caso == "cifrado":
        miembros[0].flag_bits |= 1
    elif caso == "tamano":
        miembros[0].file_size = F.A.MAX_EXPANDIDO + 1
    else:
        miembros.pop({"sin_juego": 0, "sin_datos": 1, "sin_lib": 2}[caso])
    with pytest.raises(F.A.ErrorFirma):
        F._plan(miembros)


@pytest.fixture
def base(robot, vecino, monkeypatch):
    externo, llamadas, _ = vecino
    monkeypatch.setattr(F, "_abrir", lambda *a, **kw: pytest.fail("Red real en una prueba"))
    p, menu = _base_militar(robot)
    datos = _paquete()
    _fijar(monkeypatch, datos)
    caso = SimpleNamespace(p=p, app=p.app, menu=menu, datos=datos, externo=externo, programas=llamadas, red=[],
                           destino=Path(F.rutas.base()) / "FrenteSonoro")

    def abrir(url, desde=0):
        caso.red.append(url)
        return io.BytesIO(caso.datos)

    p.app.act_abrir = abrir
    return caso


def _autorizar(robot, caso):
    elegir(robot, _INSTALAR)
    assert str(caso.destino) in caso.app.pila[-1].titulo and not caso.red
    accion = elegir(robot, _ACEPTAR)
    tarea = caso.app.pila[-1]
    assert isinstance(tarea, F._Instalacion) and not tarea.fondo and tarea.cancelacion_segura
    accion.accion()
    assert caso.app.pila[-1] is tarea
    return tarea


def test_opcional_una_vez_sin_abrir_ni_tocar_los_actualizadores(robot, base):
    p, app = base.p, base.app
    raiz = base.destino.parent
    otro = raiz / ".pb-frente-ajeno"
    otro.mkdir()
    (otro / "nota.txt").write_bytes(b"anterior")
    actualizador = raiz / "data" / "actualizacion"
    actualizador.mkdir(parents=True)
    (actualizador / "aviso").write_bytes(b"pb")
    elegir(robot, _INSTALAR)
    robot.tecla(pygame.K_RETURN)
    assert app.pila[-1] is base.menu and not base.red and not base.destino.exists()
    elegir(robot, _INSTALAR)
    robot.tecla(pygame.K_ESCAPE)
    assert app.pila[-1] is base.menu and not base.red
    instante = p.dia, p.reloj, p.pos()
    tarea = _autorizar(robot, base)
    robot.tecla(pygame.K_b)
    assert app.pila[-1] is tarea and not base.red
    app.paso(.1)
    assert tarea.instalado and tarea.resto is None, repr(tarea.error)
    assert app.pila[-1] is base.menu and base.red == [F._URL] and not base.programas
    assert (p.dia, p.reloj, p.pos()) == instante
    assert not any(o.texto.startswith(_INSTALAR) for o in base.menu.opciones)
    assert frente_sonoro._ejecutable() == base.destino / "FrenteSonoro.exe"
    for nombre, original in _ARCHIVOS.items():
        assert (base.destino / nombre).read_bytes() == original
    assert (base.destino / "data" / "vacia").is_dir()
    assert (actualizador / "aviso").read_bytes() == b"pb"
    assert (otro / "nota.txt").read_bytes() == b"anterior"
    assert list(raiz.glob(".pb-frente-*")) == [otro] and not list(raiz.rglob("*.zip"))
    elegir(robot, "Abrir Frente Sonoro")
    assert str(base.destino / "FrenteSonoro.exe") in app.pila[-1].titulo and not base.programas
    robot.tecla(pygame.K_ESCAPE)


@pytest.mark.parametrize("caso", ["antes", "durante", "extrayendo", "tamano", "huella", "ruta", "sin_disco", "sin_base", "colision"])
def test_cancelacion_o_error_sin_publicar_residuos_ni_sobrescribir(robot, base, monkeypatch, caso):
    tarea = _autorizar(robot, base)
    if caso == "antes":
        robot.tecla(pygame.K_ESCAPE)
    elif caso == "durante":
        class Cancelar(io.BytesIO):
            def read(self, n=-1):
                robot.tecla(pygame.K_ESCAPE)
                return super().read(n)
        base.app.act_abrir = lambda url: Cancelar(base.datos)
    elif caso == "extrayendo":
        leer = zipfile.ZipExtFile.read

        def cancelar(archivo, n=-1):
            robot.tecla(pygame.K_ESCAPE)
            return leer(archivo, n)

        monkeypatch.setattr(zipfile.ZipExtFile, "read", cancelar)
    elif caso == "tamano":
        base.datos += b"x"
    elif caso == "huella":
        base.datos = b"x" + base.datos[1:]
    elif caso == "ruta":
        base.datos = _paquete("FrenteSonoro/../fuera")
        _fijar(monkeypatch, base.datos)
    elif caso == "sin_disco":
        monkeypatch.setattr(F, "shutil", SimpleNamespace(disk_usage=lambda _: SimpleNamespace(free=0)))
    elif caso == "sin_base":
        base.p.j.x += 100
    elif caso == "colision":
        activar = F._Preparacion.activar

        def colision(intento):
            base.destino.mkdir()
            activar(intento)

        monkeypatch.setattr(F._Preparacion, "activar", colision)
    base.app.paso(.1)
    assert tarea.error is not None and not tarea.instalado and tarea.resto is None
    assert base.app.pila[-1] is base.menu and not base.programas
    if caso in ("antes", "sin_disco", "sin_base"):
        assert not base.red
    if caso in ("antes", "durante", "extrayendo"):
        assert isinstance(tarea.error, F.A.Cancelado)
    if caso == "colision":
        assert base.destino.is_dir() and not list(base.destino.iterdir())
    else:
        assert not base.destino.exists()
    assert not list(base.destino.parent.glob(".pb-frente-*")) and not (base.destino.parent / "fuera").exists()


def test_carpeta_ya_presente_y_juego_vecino_se_respetan(robot, base):
    base.destino.mkdir()
    (base.destino / "nota.txt").write_bytes(b"propio")
    elegir(robot, _INSTALAR)
    assert not base.red and base.app.pila[-1] is base.menu
    assert (base.destino / "nota.txt").read_bytes() == b"propio"
    base.externo.touch()
    base.menu.refrescar(False)
    assert not any(o.texto.startswith(_INSTALAR) for o in base.menu.opciones)
    elegir(robot, "Abrir Frente Sonoro")
    assert str(base.externo) in base.app.pila[-1].titulo and not base.programas and not base.red


def test_limpieza_no_toca_una_carpeta_que_sustituye_a_la_propia(tmp_path):
    intento = F._Preparacion(tmp_path / "FrenteSonoro")
    intento.raiz.rename(tmp_path / "apartada")
    intento.raiz.mkdir()
    ajeno = intento.raiz / F._ZIP
    ajeno.write_bytes(b"otra descarga")
    with pytest.raises(F.A.ErrorFirma):
        intento.limpiar()
    assert ajeno.read_bytes() == b"otra descarga"


def test_no_sustituye_un_directorio_vacio(tmp_path):
    origen = tmp_path / "nueva"
    origen.mkdir()
    destino = tmp_path / "FrenteSonoro"
    destino.mkdir()
    with pytest.raises(FileExistsError):
        F._publicar(origen, destino)
    assert origen.is_dir() and destino.is_dir()


def test_instalacion_en_ingles(monkeypatch):
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
    try:
        i18n.cargar()
        assert i18n.tr("Instalar Frente Sonoro en la carpeta de Puerto Bravo") == "Install Frente Sonoro in the Puerto Bravo folder"
        assert i18n.tr("Sí, descargar e instalar el juego oficial") == "Yes, download and install the official game"
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "es")
        i18n.cargar()
