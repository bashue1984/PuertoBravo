"""Native author update paths; fake signed transport, real file transactions, no launched installer."""
import base64
import hashlib
import io
import json
from pathlib import Path
import zipfile

import pytest

from juego import actualizador as A, componentes as C, musica_componentes as M, ed25519, rutas

SEED = bytes(range(32))


def put(root, rel, value):
    p = root/rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(value if isinstance(value, bytes) else value.encode())
    return p


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def policy(root, musica='conservar', radio='conservar'):
    put(root, 'data/config/config.json', json.dumps({M.CLAVES['musica']:musica, M.CLAVES['radio']:radio}))


def baseline(root, files):
    put(root, M.BASE, json.dumps(dict(formato=1, archivos={r:digest(v) for r,v in files.items()})))


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setattr(rutas, 'base', lambda: str(tmp_path))
    monkeypatch.setattr(rutas, 'DATA', str(tmp_path/'data'))
    (tmp_path/'data/actualizacion').mkdir(parents=True)
    monkeypatch.setattr(A, 'CLAVES_PUBLICAS', (ed25519.publica(SEED).hex(),))
    return tmp_path


def package(root, monkeypatch, folder='musica', files=None, borrar=(), version=1):
    files = files or {f'data/{folder}/piece.ogg':'new'}
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as z:
        for rel, data in files.items():
            z.writestr(rel, data)
    blob = stream.getvalue()
    row = dict(id=folder+'-test', tipo=folder, version=version, nombre='Test', file='test.zip',
               sha256=hashlib.sha256(blob).hexdigest(), size=len(blob), url='https://example.invalid/test.zip', borra=list(borrar))
    manifest = dict(componentes=[row])
    manifest[A.CAMPO_FIRMA] = base64.b64encode(ed25519.firmar(SEED, A.serializar_canonico(manifest))).decode()
    class Response(io.BytesIO):
        def __init__(self, value):
            super().__init__(value)
            self.headers = {'Content-Length':str(len(value))}
    calls = []
    def abrir(url, *a, **kw):
        url = getattr(url, 'full_url', url)
        calls.append(url)
        return Response(blob if url.endswith('.zip') else json.dumps(manifest).encode())
    found = C.consultar('servidor', abrir=abrir)
    assert len(found) == 1
    return next(iter(found.values())), abrir, calls


@pytest.mark.parametrize('folder', M.TIPOS)
def test_conservar_no_descarga_no_apunta_ni_modifica(root, monkeypatch, folder):
    rel = f'data/{folder}/piece.ogg'
    put(root, rel, 'mine')
    c, abrir, calls = package(root, monkeypatch, folder)
    calls.clear()
    result = C.instalar(c, abrir=abrir)
    assert 'no se ha instalado' in result and calls == []
    assert (root/rel).read_text() == 'mine'
    assert c.id not in C.instalados(comprobar=False)


@pytest.mark.parametrize('folder', M.TIPOS)
@pytest.mark.parametrize('mode,expected', [('actualizar','mine'),('reemplazar','new')])
def test_componentes_conservan_privados_y_actualizan_gestionados(root, monkeypatch, folder, mode, expected):
    policy(root, **{folder:mode})
    rel = f'data/{folder}/piece.ogg'
    privado = f'data/{folder}/private.ogg'
    baseline(root, {rel:'old'})
    put(root, rel, 'mine')
    put(root, privado, 'private')
    put(root, 'data/radio/mi_musica/mine.ogg', 'private playlist')
    c, abrir, _ = package(root, monkeypatch, folder, {rel:'new',privado:'collision',f'data/{folder}/added.ogg':'added'})
    C.instalar(c, abrir=abrir)
    assert (root/rel).read_text() == expected
    assert (root/privado).read_text() == 'private'
    assert (root/f'data/{folder}/added.ogg').read_text() == 'added'
    assert (root/'data/radio/mi_musica/mine.ogg').read_text() == 'private playlist'
    assert c.id in C.instalados(comprobar=False)
    if mode == 'reemplazar':
        assert any(p.read_text() == 'mine' for p in (root/'data/actualizacion/musica_respaldo').rglob('piece.ogg'))


def test_cambio_de_politica_durante_descarga_no_instala(root, monkeypatch):
    policy(root, musica='actualizar', radio='actualizar')
    c, abrir, _ = package(root, monkeypatch)
    def changing(url, *a, **kw):
        if str(getattr(url, 'full_url', url)).endswith('.zip'):
            policy(root, radio='actualizar')
        return abrir(url, *a, **kw)
    C.instalar(c, abrir=changing)
    assert not (root/'data/musica/piece.ogg').exists()
    assert c.id not in C.instalados(comprobar=False)


def test_borrados_solo_gestionados_y_con_copia(root, monkeypatch):
    policy(root, musica='reemplazar')
    old, private = 'data/musica/old.ogg', 'data/musica/private.ogg'
    baseline(root, {old:'old'})
    put(root, old, 'edited')
    put(root, private, 'private')
    c, abrir, _ = package(root, monkeypatch, borrar=[old,private,'data/radio/mi_musica/p.ogg'])
    C.instalar(c, abrir=abrir)
    assert not (root/old).exists() and (root/private).read_text() == 'private'
    assert any(p.read_text() == 'edited' for p in (root/'data/actualizacion/musica_respaldo').rglob('old.ogg'))


def test_cancelacion_revierte_archivos_y_recibo(root, tmp_path):
    policy(root, musica='reemplazar')
    rel = 'data/musica/a.ogg'
    baseline(root, {rel:'old'})
    put(root, rel, 'mine')
    src = put(root, 'payload/a.ogg', 'new')
    count = [0]
    def cancel():
        count[0] += 1
        return count[0] >= 2
    with pytest.raises(A.Cancelado):
        M.aplicar(str(root), {rel:str(src)}, cancelado=cancel)
    assert (root/rel).read_text() == 'mine' and not (root/M.ESTADO).exists()


def stage(root, tmp_path):
    nueva = tmp_path/'staging/runtime'
    put(nueva, 'PuertoBravo.exe', 'fixture; never executed')
    put(nueva, 'data/musica/piece.ogg', 'new')
    put(nueva, 'data/radio/piece.ogg', 'radio new')
    put(nueva, 'data/radio/mi_musica/private.ogg', 'must not copy')
    return nueva


@pytest.mark.parametrize('mode,kept', [('conservar',False),('actualizar',False),('reemplazar',True)])
def test_principal_filtra_antes_del_bat_y_anade_rollback(root, tmp_path, mode, kept):
    policy(root, musica=mode)
    rel = 'data/musica/piece.ogg'
    baseline(root, {rel:'old'})
    put(root, rel, 'mine')
    nueva = stage(root, tmp_path)
    bat = Path(A.escribir_instalador(str(nueva), str(root), pid=123, version='test'))
    assert (nueva/rel).exists() == kept
    assert not (nueva/'data/radio/piece.ogg').exists()
    assert not (nueva/'data/radio/mi_musica/private.ogg').exists()
    assert (root/rel).read_text() == 'mine'  # Preparation does not install anything.
    text = bat.read_text(encoding='utf-8')
    if kept:
        assert ('data'+__import__('os').sep+'musica', ['piece.ogg']) in A.plan_copia(str(nueva))
        assert 'data\\componentes_musica.json' in text
    assert 'hxebolax/PuertoBravo' == A.REPOSITORIO_GITHUB


def test_principal_actualiza_original_y_no_reutiliza_politica_cambiada(root, tmp_path):
    policy(root, musica='actualizar')
    rel = 'data/musica/piece.ogg'
    baseline(root, {rel:'old'})
    put(root, rel, 'old')
    nueva = stage(root, tmp_path)
    A.escribir_instalador(str(nueva), str(root), pid=123)
    assert (nueva/rel).read_text() == 'new'
    policy(root)
    with pytest.raises(ValueError):
        A.escribir_instalador(str(nueva), str(root), pid=123)


def test_recibo_malformado_y_rutas_privadas(root):
    put(root, M.ESTADO, '{"formato":1,"archivos":[],"privados":4}')
    assert M.estado(str(root)) == ({}, set())
    for rel in ('../escape','data/radio/mi_musica/a.ogg','data/radio/MI_MUSICA/a.ogg','data/musica/a%PATH%.ogg','data/musica/../a.ogg'):
        assert M.tipo(rel) is None


def test_conflicto_privado_no_se_adopta_por_instalar_otra_version(root, monkeypatch):
    rel = 'data/musica/piece.ogg'
    put(root, rel, 'mine')
    policy(root, musica='actualizar')
    c, abrir, _ = package(root, monkeypatch)
    C.instalar(c, abrir=abrir)
    policy(root, musica='reemplazar')
    c, abrir, _ = package(root, monkeypatch, version=2)
    C.instalar(c, abrir=abrir)
    assert (root/rel).read_text() == 'mine'
    assert rel in M.estado(str(root))[1]


def test_misma_version_repara_solo_audio_permitido(root, monkeypatch):
    policy(root, musica='actualizar')
    c, abrir, _ = package(root, monkeypatch)
    C.instalar(c, abrir=abrir)
    rel = 'data/musica/piece.ogg'
    (root/rel).unlink()
    C.instalar(c, abrir=abrir)
    assert (root/rel).read_text() == 'new'
    put(root, rel, 'mine')
    C.instalar(c, abrir=abrir)
    assert (root/rel).read_text() == 'mine'


def test_fallo_reemplazo_revierte_archivo_previo(root, monkeypatch):
    policy(root, musica='reemplazar')
    a, b = 'data/musica/a.ogg', 'data/musica/b.ogg'
    baseline(root, {a:'old',b:'old'})
    for rel in (a,b):
        put(root, rel, 'mine')
    sources = {a:str(put(root,'payload/a.ogg','new')), b:str(put(root,'payload/b.ogg','new'))}
    replace = M.os.replace
    def failing(src, dst):
        if str(dst).endswith('b.ogg'):
            raise PermissionError('simulated loaded file')
        return replace(src, dst)
    monkeypatch.setattr(M.os, 'replace', failing)
    with pytest.raises(PermissionError):
        M.aplicar(str(root), sources)
    assert (root/a).read_text() == (root/b).read_text() == 'mine'
    assert not (root/M.ESTADO).exists()


def test_preparacion_principal_reutilizable_verifica_archivos(root, tmp_path):
    policy(root, musica='actualizar')
    nueva = stage(root, tmp_path)
    A.escribir_instalador(str(nueva), str(root), pid=123)
    A.escribir_instalador(str(nueva), str(root), pid=123)
    put(nueva,'data/musica/piece.ogg','altered')
    with pytest.raises(ValueError):
        A.escribir_instalador(str(nueva), str(root), pid=123)


@pytest.mark.parametrize('audio', ['data/musica/song.ogg','wrapper/DATA/RADIO/song.mp3',None])
def test_zip_bootstrap_rechaza_audio_antes_de_publicar(tmp_path, audio):
    from herramientas.verificar_zip_actualizacion_musica import comprobar
    path = tmp_path/'update.zip'
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('PuertoBravo.exe', 'test')
        if audio:
            z.writestr(audio, 'audio')
    if audio:
        with pytest.raises(ValueError):
            comprobar(path)
    else:
        assert comprobar(path)


@pytest.mark.parametrize('changed', [None, 'local', 'staged', 'receipt', 'unrelated_config'])
def test_guardia_nativa_lee_hashes_sin_instalar(root, tmp_path, changed):
    import os
    import subprocess
    policy(root, musica='reemplazar')
    rel = 'data/musica/piece.ogg'
    baseline(root, {rel: 'old'})
    put(root, rel, 'mine')
    nueva = stage(root, tmp_path)
    bat = Path(A.escribir_instalador(str(nueva), str(root), pid=123))
    if changed == 'local':
        put(root, rel, 'edited after preparation')
    elif changed == 'staged':
        put(nueva, rel, 'altered stage')
    elif changed == 'receipt':
        put(root, M.ESTADO, '{}')
    elif changed == 'unrelated_config':
        put(root, 'data/config/config.json', '{"comp_musica_politica":"reemplazar","volumen":40}')
    before = (root/rel).read_bytes()
    guard = nueva.parent/'comprobar_musica.ps1'
    shell = Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    result = subprocess.run([str(shell), '-NoLogo', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', str(guard)], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=20)
    assert result.returncode == (2 if changed in ('local', 'staged', 'receipt') else 0), result.stderr
    assert (root/rel).read_bytes() == before
    text = bat.read_text(encoding='utf-8')
    assert text.index('set PASO=verificar_musica') < text.index('set PASO=copia_seguridad')
    assert text.index('if %RC% lss 8 goto copia_lista') < text.index('set PASO=copiar_nueva')
    assert 'goto abrir\n:musica_cambiada' in text


def test_limpieza_del_actualizador_conserva_respaldo_musical(root):
    backup=put(root,'data/actualizacion/musica_respaldo/old/data/musica/mine.ogg','mine')
    stale=put(root,'data/actualizacion/nueva/PuertoBravo.exe','fixture')
    A.limpiar()
    assert backup.read_text()=='mine' and not stale.exists()
