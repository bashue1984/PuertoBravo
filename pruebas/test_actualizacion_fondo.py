"""Real menu/task code with fake transport/installer; no app, network or subprocess."""
import importlib.util
import importlib
import os
from pathlib import Path
import shutil
import sys
import threading
import types

import pytest

BACKGROUND_INSTALLS = True


@pytest.fixture
def update(monkeypatch, tmp_path):
    compiled = bool(getattr(sys, "frozen", False))
    source = Path(os.environ.get("PB_UPDATE_UNIT_SOURCE", Path(__file__).resolve().parents[1])) / "juego"
    if compiled:
        # The compiled harness verifies these normal imports against its manifest.
        # Never load shipped source or a fabricated game package as a fallback.
        assert not os.environ.get("PB_UPDATE_UNIT_SOURCE")
        name = "juego"
        package = importlib.import_module(name)
        # Load real module bindings before installing dependency doubles. This
        # avoids caching a patched translation/helper in another native module.
        native = {tail: importlib.import_module(name + "." + tail) for tail in (
            "i18n", "registro", "edicion_comunidad", "fuentes_oficiales",
            "vozgen", "actualizador", "menus", "menus_actualizar",
            "actualizacion_preparada", "actualizacion_carpetas", "mando")}
    else:
        name = "_pb_background_update_unit"
        package = types.ModuleType(name)
        package.__path__ = [str(source)]
        package.VERSION = "1.8.3.3"
        monkeypatch.setitem(sys.modules, name, package)

    def module(tail, **values):
        if compiled:
            if tail == "actualizador":
                item = types.ModuleType("_pb_transport_fixture")
                item.__dict__.update(values)
                return item
            item = native[tail]
            if tail == "i18n":
                return item
            for key, value in values.items():
                monkeypatch.setattr(item, key, value, raising=False)
            return item
        item = types.ModuleType(name + "." + tail)
        item.__dict__.update(values)
        monkeypatch.setitem(sys.modules, item.__name__, item)
        setattr(package, tail, item)
        return item

    module("i18n", tr=lambda text: text)
    module("registro", info=lambda *a, **k: None, aviso=lambda *a, **k: None, excepcion=lambda *a, **k: None)
    module("edicion_comunidad", activa=lambda: True, fuentes_texto=lambda: "Included source")
    module("fuentes_oficiales", paso=lambda app: None)
    module("vozgen", parar_prueba=lambda: None, reanudar_prueba=lambda: None)
    if compiled:
        pg = importlib.import_module("pygame")
        monkeypatch.setattr(pg.time, "wait", lambda delay: None)
    else:
        pg = types.ModuleType("pygame")
        constants = {}
        pg.__getattr__ = lambda key: constants.setdefault(key, len(constants) + 1)
        pg.time = types.SimpleNamespace(wait=lambda delay: None)
        monkeypatch.setitem(sys.modules, "pygame", pg)
    class ErrorActualizacion(Exception):
        pass
    class Cancelado(ErrorActualizacion):
        pass
    folder = tmp_path / "community"
    folder.mkdir()
    root = folder / "data" / "actualizacion"
    reserva = {"stage": root / "juego"}
    calls = dict(download=0, extract=0, prepare=0, cleanup=0, launch=0, close=0)
    def download(info, **kwargs):
        calls["download"] += 1
        stage = Path(kwargs["carpeta"])
        stage.mkdir(parents=True, exist_ok=True)
        p = stage / info.archivo
        p.write_bytes(b"verified archive fixture")
        return str(p)
    def extract(archive, destination):
        calls["extract"] += 1
        p = Path(destination)
        p.mkdir(parents=True, exist_ok=True)
        (p / "PuertoBravo.exe").write_bytes(b"new executable fixture")
        return str(p)
    def prepare(new, version):
        calls["prepare"] += 1
        stage = Path(new).parent
        guard = stage / "comunidad-instalar.exe"
        if guard.exists():
            raise ErrorActualizacion("foreign verifier collision")
        guard.write_bytes(b"native verifier fixture")
        p = stage / "instalar_actualizacion.bat"
        p.write_bytes(b"native close-install-reopen fixture")
        return str(p)
    def clean(token=None):
        calls["cleanup"] += 1
        return paths.limpiar(str(root), str(folder), token=token)
    def launch(path, *, al_frente):
        assert Path(path).is_file()
        calls["foreground"] = al_frente
        calls["launch"] += 1
    a = module("actualizador", ErrorActualizacion=ErrorActualizacion, Cancelado=Cancelado,
        A_MANO="Manual update instructions.", FUENTES=("github", "servidor"),
        carpeta_trabajo=lambda: str(root), carpeta_programa=lambda: str(folder),
        descargar=download, extraer=extract, escribir_instalador=prepare, limpiar=clean,
        puede_instalar=lambda: True, problema_para_descargar=lambda *a, **k: "",
        problemas_para_instalar=lambda *a, **k: [], servidores_en_marcha=lambda: [],
        sin_servidor_en_marcha=lambda fichas: False, lanzar_instalador=launch,
        error_de_disco=lambda error, action: error)
    def load(tail):
        if compiled:
            item = native[tail]
            if tail in ("menus_actualizar", "actualizacion_preparada"):
                monkeypatch.setattr(item, "A", a)
            return item
        spec = importlib.util.spec_from_file_location(name + "." + tail, source / (tail + ".py"))
        obj = importlib.util.module_from_spec(spec)
        monkeypatch.setitem(sys.modules, spec.name, obj)
        setattr(package, tail, obj)
        spec.loader.exec_module(obj)
        return obj
    paths = load("actualizacion_carpetas")
    def check():
        try:
            paths.comprobar(str(root))
        except (OSError, ValueError) as e:
            raise ErrorActualizacion(str(e)) from e
    def reserve():
        result = paths.preparar(str(root), str(folder))
        reserva["stage"] = Path(result)
        return result
    def own_token(work):
        token = paths.token(str(root), str(folder), work)
        if token is None:
            raise ErrorActualizacion("La preparación no pertenece a esta actualización.")
        return token
    a.carpeta_preparacion = lambda: paths.carpeta(str(root))
    a.comprobar_preparacion = check
    a.preparar_preparacion = reserve
    a.token_preparacion = own_token
    menus = load("menus")
    update = load("menus_actualizar")
    if compiled or (source / "actualizacion_preparada.py").is_file():
        prepared = load("actualizacion_preparada")
    class Config(dict):
        def guardar(self):
            pass
    class App:
        pruebas = False
        partida = None
        activo = True
        def __init__(self):
            self.cfg = Config(act_auto=True, act_instalar_solo=False, comp_auto=True,
                              act_al_reabrir="delante", act_descarga="cambios",
                              opciones_marcas="nuevas", opciones_nuevas=[],
                              comp_instalar_solo=False, act_fuente="github", act_url="", fuentes_auto=False)
            self.pila = [types.SimpleNamespace()]
            self.dicho = []
            self.sonidos = []
            self.act_servidores = lambda: []
            self.act_comprobar = lambda new: []
        def decir(self, text, *args):
            self.dicho.append(text)
        def son(self, sound, **kwargs):
            self.sonidos.append(sound)
        def abrir(self, screen):
            self.pila.append(screen)
            screen.al_entrar()
        def cerrar(self, screen):
            if screen in self.pila:
                self.pila.remove(screen)
        def salir(self):
            calls["close"] += 1
            self.activo = False
    app = App()
    info = types.SimpleNamespace(version="1.8.4.1", archivo="update.zip", sha256="a"*64,
                                 tamano=1024, urls=["https://example.invalid/update.zip"], novedades="New", fuente="github")
    def start(background=False):
        update.descargar(app, info)
        t = app.pila[-1]
        assert isinstance(t, update.Tarea)
        t.hilo = True
        if background:
            t.tecla(types.SimpleNamespace(key=pg.K_b))
        return t
    def finish(t):
        t._correr()
        if t.en_fondo:
            assert t.paso_fondo()
        else:
            t.actualizar(0)
    class Context(types.SimpleNamespace):
        @property
        def stage(self):
            return reserva["stage"]
    return Context(U=update, A=a, app=app, info=info, calls=calls, start=start, finish=finish,
                   pg=pg, menus=menus, folder=folder, load=load)


@pytest.mark.parametrize("background", [False, True])
@pytest.mark.parametrize("reopen", ["avisar", "delante"])
def test_requested_install_closes_once_in_foreground_or_background(update, background, reopen):
    x = update
    x.app.cfg["act_al_reabrir"] = reopen
    flags = dict(x.app.cfg)
    t = x.start(background)
    x.finish(t)
    if background and not BACKGROUND_INSTALLS:
        assert x.calls["launch"] == x.calls["close"] == 0
        assert x.app.act_lista and x.app.activo
        x.U.opciones(x.app)
        x.app.pila[-1].opciones[0].accion()
        verify = x.app.pila[-1]
        verify.hilo = True
        x.finish(verify)
    assert x.calls["launch"] == x.calls["close"] == 1
    assert x.calls["foreground"] is (reopen == "delante")
    assert x.calls["download"] == x.calls["extract"] == x.calls["prepare"] == 1
    assert x.app.cfg == flags
    t.paso_fondo()
    assert x.calls["launch"] == 1


def test_second_offer_cannot_start_another_writer(update):
    x = update
    t = x.start(True)
    x.U.ofrecer(x.app, x.info)
    offer = x.app.pila[-1]
    offer.opciones[1].accion()
    x.U.descargar(x.app, x.info)
    assert x.app.act_tarea is t
    assert len(getattr(x.app, "tareas_fondo", [])) == 1
    assert x.calls["download"] == 0
    x.finish(t)
    assert x.calls["download"] == x.calls["prepare"] == 1
    assert x.calls["launch"] == int(BACKGROUND_INSTALLS)


def test_existing_updates_menu_refreshes_and_keeps_focus_and_help(update):
    x = update
    x.U.opciones(x.app)
    menu = x.app.pila[-1]
    menu.i = next(i for i, row in enumerate(menu.opciones) if row.texto == "Buscar actualizaciones ahora")
    chosen = menu.opciones[menu.i]
    x.app.act_comprobar = lambda new: ["Editor is open"]
    x.finish(x.start(True))
    menu.actualizar(0)
    rows = [row for row in menu.opciones if row.texto.startswith("Instalar la versión descargada")]
    assert len(rows) == 1
    assert menu.opciones[menu.i].texto == chosen.texto
    assert menu.opciones[menu.i].ayuda == chosen.ayuda
    menu.al_entrar()
    menu.actualizar(0)
    assert len([o for o in menu.opciones if o.texto.startswith("Instalar la versión descargada")]) == 1


def blocked(update):
    x = update
    x.app.act_comprobar = lambda new: ["Editor is open"]
    x.finish(x.start(True))
    assert x.calls["launch"] == 0 and x.app.act_lista
    x.app.act_comprobar = lambda new: []
    return x


def test_rechecking_ready_version_reuses_preparation_without_capacity_or_download(update, monkeypatch):
    x = blocked(update)
    monkeypatch.setattr(x.A, "problema_para_descargar", lambda *a, **k: pytest.fail("No second download capacity check"))
    x.U.ofrecer(x.app, x.info)
    x.app.pila[-1].opciones[1].accion()
    verify = x.app.pila[-1]
    assert isinstance(verify, x.U.Tarea)
    verify.hilo = True
    x.finish(verify)
    assert x.calls["launch"] == x.calls["download"] == x.calls["extract"] == x.calls["prepare"] == 1
    assert x.calls["cleanup"] == 0


@pytest.mark.parametrize("change", ["payload", "batch", "guard", "added", "removed"])
def test_changed_preparation_is_rejected_and_preserved(update, change):
    x = blocked(update)
    names = {"payload": "nueva/PuertoBravo.exe", "batch": "instalar_actualizacion.bat", "guard": "comunidad-instalar.exe"}
    if change in names:
        path = x.stage / names[change]
        old_stat = path.stat()
        path.write_bytes(b"!" * old_stat.st_size)
        os.utime(path, ns=(old_stat.st_atime_ns, old_stat.st_mtime_ns))
    elif change == "added":
        (x.stage / "foreign.txt").write_text("foreign", encoding="utf-8")
    else:
        (x.stage / "nueva/PuertoBravo.exe").unlink()
    x.U.opciones(x.app)
    x.app.pila[-1].opciones[0].accion()
    verify = x.app.pila[-1]
    verify.hilo = True
    x.finish(verify)
    assert x.calls["launch"] == x.calls["cleanup"] == 0
    assert x.calls["download"] == 1 and x.stage.exists() and x.app.act_lista
    assert any("ha cambiado" in text for text in x.app.dicho)


@pytest.mark.parametrize("change", ["version", "digest", "size"])
def test_different_signed_package_does_not_replace_ready_preparation(update, change):
    x = blocked(update)
    info = types.SimpleNamespace(**vars(x.info))
    if change == "version": info.version = "1.8.5.1"
    elif change == "digest": info.sha256 = "b" * 64
    else: info.tamano += 1
    before = dict(x.app.act_preparacion)
    x.U.descargar(x.app, info)
    assert x.app.act_preparacion == before
    assert x.calls["download"] == 1 and x.calls["cleanup"] == x.calls["launch"] == 0


def test_foreign_staging_does_not_block_or_supply_the_installer(update):
    x = update
    previous = x.stage
    previous.mkdir(parents=True)
    foreign = previous / "comunidad-instalar.exe"
    foreign.write_bytes(b"another preparation")
    task = x.start(True)
    x.finish(task)
    assert x.calls["download"] == x.calls["prepare"] == x.calls["launch"] == 1
    assert x.stage != previous and x.stage.parent == previous.parent
    assert Path(x.app.act_lista[0]).parent == x.stage
    assert x.calls["cleanup"] == 0
    assert foreign.read_bytes() == b"another preparation"


def test_cancellation_keeps_writer_owned_until_thread_stops(update, monkeypatch):
    x = update
    started, release = threading.Event(), threading.Event()
    original = x.A.descargar
    def wait_download(*args, **kwargs):
        started.set()
        assert release.wait(5)
        return original(*args, **kwargs)
    monkeypatch.setattr(x.A, "descargar", wait_download)
    t = x.start()
    thread = threading.Thread(target=t._correr)
    t.hilo = thread
    thread.start()
    try:
        assert started.wait(2)
        t.tecla(types.SimpleNamespace(key=x.pg.K_ESCAPE))
        t.actualizar(3)
        x.U.descargar(x.app, x.info)
        assert x.app.act_tarea is t and not t.hecho
        assert x.calls["cleanup"] == 0
    finally:
        release.set()
        thread.join(5)
    assert not thread.is_alive()
    t.actualizar(0)
    assert x.calls["launch"] == 0 and x.calls["cleanup"] == 1
    assert x.app.act_tarea is None and x.app.act_lista is None
    assert not x.stage.exists()


def test_escape_after_worker_finishes_still_cancels_before_install(update):
    x = update
    t = x.start()
    t._correr()
    t.tecla(types.SimpleNamespace(key=x.pg.K_ESCAPE))
    t.actualizar(0)
    assert x.calls["launch"] == 0 and x.calls["cleanup"] == 1


def test_notification_only_check_does_not_download_or_change_preferences(update):
    x = update
    before = dict(x.app.cfg)
    x.app.act_aviso = x.info
    x.U.paso(x.app)
    assert x.calls["download"] == 0
    assert getattr(x.app, "act_tarea", None) is None
    assert x.app.activo and x.app.cfg == before


def test_enabled_automatic_install_can_finish_after_backgrounding(update):
    x = update
    x.app.cfg["act_instalar_solo"] = True
    before = dict(x.app.cfg)
    x.app.act_aviso = x.info
    x.U.paso(x.app)
    t = x.app.pila[-1]
    t.hilo = True
    t.tecla(types.SimpleNamespace(key=x.pg.K_b))
    x.finish(t)
    assert x.calls["launch"] == int(BACKGROUND_INSTALLS) and x.app.cfg == before
    if not BACKGROUND_INSTALLS:
        assert x.app.act_lista and x.app.activo


def test_prepared_recheck_background_policy_matches_the_edition(update):
    x = blocked(update)
    x.U.opciones(x.app)
    x.app.pila[-1].opciones[0].accion()
    verify = x.app.pila[-1]
    verify.hilo = True
    verify.tecla(types.SimpleNamespace(key=x.pg.K_b))
    x.finish(verify)
    assert x.calls["launch"] == int(BACKGROUND_INSTALLS)
    assert x.calls["download"] == x.calls["prepare"] == 1
    if not BACKGROUND_INSTALLS:
        assert x.app.act_lista and x.app.activo


def test_cancelled_recheck_preserves_the_original_prepared_download(update):
    x = blocked(update)
    before = dict(x.app.act_preparacion)
    x.U.opciones(x.app)
    x.app.pila[-1].opciones[0].accion()
    verify = x.app.pila[-1]
    verify.hilo = True
    verify.tecla(types.SimpleNamespace(key=x.pg.K_ESCAPE))
    x.finish(verify)
    assert x.calls["launch"] == x.calls["cleanup"] == 0
    assert x.app.act_preparacion == before and x.app.act_lista and x.stage.exists()


def test_prepared_update_cannot_be_reused_for_a_different_installation(update, monkeypatch):
    x = blocked(update)
    monkeypatch.setattr(x.A, "carpeta_programa", lambda: str(x.folder.parent / "official"))
    x.U.opciones(x.app)
    x.app.pila[-1].opciones[0].accion()
    verify = x.app.pila[-1]
    verify.hilo = True
    x.finish(verify)
    assert x.calls["launch"] == x.calls["cleanup"] == 0
    assert x.calls["download"] == 1 and x.stage.exists()


def test_late_callback_cannot_clean_or_replace_another_operations_state(update):
    x = update
    t = x.start(True)
    other = types.SimpleNamespace(titulo="Other owner")
    x.app.act_tarea = other
    x.app.act_lista = ("another.bat", "another version")
    x.app.act_preparacion = {"other": "preparation"}
    t.error = x.A.ErrorActualizacion("late error")
    t.hecho = True
    t.paso_fondo()
    assert x.app.act_tarea is other
    assert x.app.act_lista == ("another.bat", "another version")
    assert x.app.act_preparacion == {"other": "preparation"}
    assert x.calls["cleanup"] == 0



@pytest.mark.parametrize("sibling", ["componentes", "componentes_conflictos", "musica_respaldo", "componentes_reinicio"])
def test_component_work_does_not_block_update_or_get_deleted(update, sibling):
    x = update
    keep = x.stage.parent / sibling / "receipt-or-local-copy.bin"
    keep.parent.mkdir(parents=True)
    keep.write_bytes(b"component recovery bytes")
    task = x.start(True)
    x.finish(task)
    assert x.calls["download"] == x.calls["extract"] == x.calls["launch"] == 1
    x.A.limpiar()
    assert not x.stage.exists()
    assert keep.read_bytes() == b"component recovery bytes"


def test_legacy_ready_batch_still_resumes_without_redownload(update):
    x = update
    legacy = x.stage.parent
    (legacy / "nueva").mkdir(parents=True)
    (legacy / "nueva" / "PuertoBravo.exe").write_bytes(b"verified legacy update")
    bat = legacy / "instalar_actualizacion.bat"
    bat.write_text("legacy installer", encoding="utf-8")
    prepared = x.load("actualizacion_preparada")
    x.app.act_preparacion = prepared.recordar(x.info, str(bat), str(x.folder), str(legacy))
    x.app.act_lista = (str(bat), x.info.version)
    x.U.descargar(x.app, x.info)
    task = x.app.pila[-1]
    task.hilo = True
    x.finish(task)
    assert x.calls["download"] == x.calls["extract"] == x.calls["cleanup"] == 0
    assert x.calls["launch"] == x.calls["close"] == 1
    assert bat.read_text(encoding="utf-8") == "legacy installer"
