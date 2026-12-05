"""Temporary native file locks, signed packages and the author's component paths."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest
from juego import actualizador as A, componentes as C, rutas
from test_musica_politica_autor import root, put, package


def lock(path):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
    kernel.CreateFileW.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel.CreateFileW(str(path), 0x80000000, 1, None, 3, 0, None)
    assert handle != ctypes.c_void_p(-1).value, ctypes.get_last_error()
    return lambda: kernel.CloseHandle(handle)


def fixture(root, monkeypatch):
    rels = ('data/phonon/first.bin', 'data/phonon/locked.bin')
    for rel in rels:
        put(root, rel, 'old')
    c, abrir, calls = package(root, monkeypatch, 'voces', {r:'new' for r in rels})
    return rels, c, abrir


def prepared(root, monkeypatch):
    from juego import componentes_pendientes as P
    rels, c, abrir = fixture(root, monkeypatch)
    nueva = P.crear()
    C.instalar(c, abrir=abrir, diferir=nueva)
    p = P.finalizar(nueva)
    return P, rels, c, nueva, p


def test_staging_locked_files_changes_no_live_file_or_receipt(root, monkeypatch):
    from juego import componentes_pendientes as P
    rels, c, abrir = fixture(root, monkeypatch)
    release = lock(root/rels[1])
    try:
        nueva = P.crear()
        assert C.instalar(c, abrir=abrir, diferir=nueva) == 'prepared'
        p = P.finalizar(nueva)
        assert all((root/r).read_text() == 'old' for r in rels)
        assert c.id not in C.instalados(comprobar=False)
        assert all((Path(nueva)/r).read_text() == 'new' for r in rels)
        assert p['componentes'][0]['id'] == c.id
    finally:
        release()


@pytest.mark.parametrize('tamper', ['stage', 'local', 'receipt'])
def test_changed_preparation_is_rejected(root, monkeypatch, tamper):
    P, rels, c, nueva, p = prepared(root, monkeypatch)
    if tamper == 'stage':
        put(Path(nueva), rels[0], 'tampered')
    elif tamper == 'local':
        put(root, rels[0], 'edited')
    else:
        put(root, P.RECIBO, '{}')
    with pytest.raises(A.ErrorFirma):
        A.escribir_instalador(nueva, str(root), pid=99999999, componentes=p)


def test_repair_retains_existing_files_and_cancellation_changes_nothing(root, monkeypatch):
    from juego import componentes_pendientes as P
    rels, c, abrir = fixture(root, monkeypatch)
    C._apuntar(c.id, c.version, list(rels))
    (root/rels[1]).unlink()
    nueva = P.crear()
    C.instalar(c, abrir=abrir, diferir=nueva)
    p = P.finalizar(nueva)
    assert rels[0] not in p['preparados'] and rels[1] in p['preparados']
    P.cancelar(nueva)
    assert not Path(nueva).parent.exists()
    assert (root/rels[0]).read_text() == 'old' and not (root/rels[1]).exists()


def test_component_script_is_explicit_and_never_mirrors_core(root, monkeypatch):
    P, rels, c, nueva, p = prepared(root, monkeypatch)
    bat = Path(A.escribir_instalador(nueva, str(root), pid=99999999, componentes=p))
    text = bat.read_text(encoding='utf-8')
    assert '/mir' not in text and 'voces_serie' not in text
    assert 'set PASO=componente_0_0' in text
    assert text.index('set PASO=componente_0_0') < text.index('set PASO=recibo_componentes')
    assert '"%APP%\\data\\componentes.json"' in text
    assert 'if %RC% lss 8 goto copia_lista' in text
    assert '--componentes-actualizados' in text


@pytest.mark.parametrize('fail', [False, True])
def test_native_copy_and_rollback_with_windows_lock(root, monkeypatch, fail):
    P, rels, c, nueva, p = prepared(root, monkeypatch)
    # Reuse the production BAT's Windows wait, guard, backup, copy and rollback.
    # Only the application's relaunch is suppressed in this file-only fixture.
    monkeypatch.setattr(A, 'OTROS_PROGRAMAS', ())
    bat = Path(A.escribir_instalador(nueva, str(root), pid=99999999, componentes=p))
    text = bat.read_text(encoding='utf-8')
    lines = [line for line in text.splitlines() if ' start "" ' not in ' '+line+' ' and not line.startswith('start ""')]
    bat.write_text('\n'.join(lines)+'\n', encoding='utf-8', newline='\r\n')
    # Retain unrelated core, saves and extra voice files as sentinels.
    for rel in ('lib/private.bin', 'data/partidas/keep.json', 'data/phonon/local.bin'):
        put(root, rel, 'keep')
    release = lock(root/rels[1]) if fail else lambda: None
    try:
        cmd = Path(os.environ['SystemRoot'])/'System32/cmd.exe'
        result = subprocess.run([str(cmd), '/d', '/c', str(bat)], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=45)
    finally:
        release()
    log = (root/'data/logs/actualizacion.log').read_text(encoding='utf-8', errors='replace')
    assert ('TERMINADA mal' if fail else 'TERMINADA bien') in log, (result.stdout,result.stderr,log)
    assert all((root/r).read_text() == ('old' if fail else 'new') for r in rels)
    assert (c.id in C.instalados(comprobar=False)) is (not fail)
    assert all((root/r).read_text() == 'keep' for r in ('lib/private.bin','data/partidas/keep.json','data/phonon/local.bin'))


def test_real_menu_stages_voice_and_uses_native_shutdown_flow(root, monkeypatch):
    from juego import menus_componentes as menu, menus_actualizar as update
    rels, c, abrir = fixture(root, monkeypatch)
    class App:
        pila=[]; pruebas=True
        def abrir(self, t): self.task=t
        def decir(self,*a): pass
        def son(self,*a): pass
    app=App(); app.act_abrir=abrir; calls=[]
    monkeypatch.setattr(A,'carpeta_programa',lambda: str(root))
    monkeypatch.setattr(update,'_instalar',lambda app,bat: calls.append(bat))
    menu.instalar(app,[c]); app.task._correr()
    assert app.task.error is None
    app.task.al_terminar(app.task.resultado, app.task.error)
    assert len(calls)==1 and Path(calls[0]).is_file()
    assert all((root/r).read_text()=='old' for r in rels)


def test_automatic_entry_waits_for_main_menu(root, monkeypatch):
    from juego import menus_componentes as menu
    _,c,_=fixture(root,monkeypatch); calls=[]
    app=SimpleNamespace(comp_aviso=1,comp_publicados={c.id:c},partida=object(),pila=[object()],cfg={'comp_instalar_solo':True,'comp_sin_interes':[]},son=lambda *a:None,decir=lambda *a:None)
    monkeypatch.setattr(menu,'instalar',lambda *args: calls.append(args))
    menu.paso(app); assert not calls and app.comp_aviso==1
    app.partida=None
    menu.paso(app); assert len(calls)==1


def test_cancelled_menu_cleans_only_its_staging_and_never_restarts(root, monkeypatch):
    from juego import menus_componentes as menu, menus_actualizar as update
    rels,c,abrir=fixture(root,monkeypatch)
    class App:
        pila=[]; pruebas=True
        def abrir(self,t): self.task=t
        def decir(self,*args): pass
        def son(self,*args): pass
    app=App(); calls=[]
    def cancel_on_package(url,*args,**kwargs):
        if str(getattr(url,'full_url',url)).endswith('.zip'):
            app.task.cancelada=True
        return abrir(url,*args,**kwargs)
    app.act_abrir=cancel_on_package
    monkeypatch.setattr(update,'_instalar',lambda *args: calls.append(args))
    marker=put(root,'data/actualizacion/other-session/keep','keep')
    menu.instalar(app,[c]);app.task._correr()
    app.task.al_terminar(app.task.resultado,app.task.error)
    assert isinstance(app.task.error,A.Cancelado) and not calls
    assert marker.read_text()=='keep'
    assert not list((root/'data/actualizacion').glob('voces-reinicio-*'))
    assert all((root/r).read_text()=='old' for r in rels)


def test_component_menu_does_not_take_over_existing_update(root,monkeypatch):
    from juego import menus_componentes as menu
    _,c,_=fixture(root,monkeypatch)
    app=SimpleNamespace(act_lista=('other.bat','1.9'),decir=lambda *args:None)
    menu.instalar(app,[c])
    assert app.act_lista==('other.bat','1.9')


def test_rejected_path_never_changes_live_files(root,monkeypatch):
    from juego import componentes_pendientes as P
    c,abrir,_=package(root,monkeypatch,'voces',{'data/phonon/../escape.bin':'bad'})
    nueva=P.crear()
    with pytest.raises(A.ErrorFirma): C.instalar(c,abrir=abrir,diferir=nueva)
    assert not (root/'data/escape.bin').exists()
    assert c.id not in C.instalados(comprobar=False)
    P.cancelar(nueva)


def test_component_restart_does_not_run_core_obsolete_cleanup(root,monkeypatch):
    from juego import menus_actualizar as update
    calls=[];spoken=[]
    monkeypatch.setattr(update.sys,'argv',['PuertoBravo.exe','--componentes-actualizados'])
    monkeypatch.setattr(A,'borrar_obsoletos',lambda: calls.append('core cleanup'))
    monkeypatch.setattr(A,'puede_instalar',lambda:True)
    app=SimpleNamespace(pruebas=True,decir=lambda text,*args:spoken.append(text))
    backup=put(root,'data/actualizacion/musica_respaldo/keep.ogg','keep')
    update.al_arrancar(app)
    assert not calls and spoken==['Componentes actualizados. El juego vuelve a estar listo.']
    assert backup.read_text()=='keep'
