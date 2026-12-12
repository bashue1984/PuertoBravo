"""Signed music packages exercise real copy/merge/restart code in private fixtures."""
import base64
import hashlib
import io
import json
from pathlib import Path
import zipfile

import pytest

from juego import VERSION, VERSION_BASE
from juego import actualizador as A, componentes as C, componentes_comunidad as CC
from juego import componentes_reinicio as R, ed25519, edicion_comunidad as E, rutas
from juego import musica_componentes as M

SEED = bytes(range(32))
AUTHOR = bytes(reversed(range(32)))


def sign(m, seed=SEED):
    m = dict(m)
    m[A.CAMPO_FIRMA] = base64.b64encode(ed25519.firmar(seed, A.serializar_canonico(m))).decode()
    return m


def write(root, rel, value):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(value if isinstance(value, bytes) else value.encode())
    return p


def policy(root, musica="conservar", radio="conservar"):
    from juego import cifrado
    suffix = rutas.EXT_CONFIG if cifrado.COMPILADO else ".json"
    destination = root / "data/config" / ("config" + suffix)
    destination.parent.mkdir(parents=True, exist_ok=True)
    cifrado.escribir_json(str(destination), {M.CLAVES['musica']: musica, M.CLAVES['radio']: radio})


@pytest.fixture
def edition(monkeypatch, tmp_path):
    monkeypatch.setattr(rutas, "DATA", str(tmp_path / 'data'))
    monkeypatch.setattr(rutas, "base", lambda: str(tmp_path))
    monkeypatch.setattr(A, "carpeta_trabajo", lambda: str(tmp_path / 'data/actualizacion'))
    monkeypatch.setattr(E, "CLAVES_PUBLICAS", (ed25519.publica(SEED).hex(),))
    monkeypatch.setattr(A, "CLAVES_PUBLICAS", (ed25519.publica(AUTHOR).hex(),))
    write(tmp_path, 'data/' + E.MARCADOR, json.dumps(dict(formato=1, edicion=E.ID,
        repositorio=E.REPOSITORIO, canal=E.CANAL, version=VERSION, version_base=VERSION_BASE)))
    return tmp_path


def package(tipo, files, *, version=1, origin="comunidad", delete=(), ident=None):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        for name, data in files:
            z.writestr(name, data)
    data = b.getvalue()
    cid = ident or tipo + '-fixture'
    repo = E.REPOSITORIO if origin == 'comunidad' else A.REPOSITORIO_GITHUB
    url = f'https://github.com/{repo}/releases/download/componentes/{cid}.zip'
    row = dict(id=cid, tipo=tipo, version=version, file=cid + '.zip', size=len(data),
               sha256=hashlib.sha256(data).hexdigest(), url=url, borra=list(delete))
    manifest = dict(componentes=[row])
    if origin == 'comunidad':
        manifest['edicion'] = E.ID
    manifest = sign(manifest, SEED if origin == 'comunidad' else AUTHOR)
    feed = E.BASE_URL + C.ARCHIVO if origin == 'comunidad' else C.URL_GITHUB
    c = C.Componente(row, feed, 'github', origen=origin)
    c._componente_firmado = (manifest, feed, 'github', origin)
    return c, data


def install(c, data, **kwargs):
    return C.instalar(c, abrir=lambda *a, **k: io.BytesIO(data), **kwargs)


@pytest.mark.parametrize('tipo', M.TIPOS)
@pytest.mark.parametrize('mode', M.MODOS)
def test_policy_preserves_private_files_and_replaces_only_managed_with_backup(edition, tipo, mode):
    root = edition
    policy(root, **{tipo: mode})
    prefix = 'data/' + tipo + '/'
    stock = {prefix+'stock.mp3': b'old-stock', prefix+'edited.mp3': b'old-edited', prefix+'remove.mp3': b'old-remove'}
    for rel, value in stock.items():
        write(root, rel, value)
    write(root, prefix+'edited.mp3', b'local-edit')
    write(root, prefix+'remove.mp3', b'local-remove')
    write(root, prefix+'private.mp3', b'private')
    write(root, prefix+'collision.mp3', b'private-collision')
    write(root, 'data/radio/mi_musica/personal.mp3', b'personal')
    write(root, 'data/'+CC.BASE, json.dumps({'archivos': {rel: {'sha256': hashlib.sha256(value).hexdigest()} for rel, value in stock.items()}}))
    files = [(prefix+'stock.mp3', b'new-stock'), (prefix+'edited.mp3', b'new-edited'),
             (prefix+'new.mp3', b'new'), (prefix+'collision.mp3', b'new-collision')]
    c, data = package(tipo, files, delete=[prefix+'remove.mp3'])
    message = install(c, data)
    assert (root / (prefix+'private.mp3')).read_bytes() == b'private'
    assert (root / (prefix+'collision.mp3')).read_bytes() == b'private-collision'
    assert (root / 'data/radio/mi_musica/personal.mp3').read_bytes() == b'personal'
    assert (root / (prefix+'stock.mp3')).read_bytes() == (b'old-stock' if mode == 'conservar' else b'new-stock')
    assert (root / (prefix+'edited.mp3')).read_bytes() == (b'new-edited' if mode == 'reemplazar' else b'local-edit')
    assert (root / (prefix+'new.mp3')).exists() == (mode != 'conservar')
    assert (root / (prefix+'remove.mp3')).exists() == (mode != 'reemplazar')
    assert (c.id in C.instalados(comprobar=False)) == (mode != 'conservar')
    if mode == 'conservar':
        assert 'no se ha instalado' in message
        assert not (root / 'data/actualizacion').exists()
    if mode == 'reemplazar':
        copies = list(Path(R._fs(root / 'data/actualizacion/musica_respaldo')).rglob('*.mp3'))
        assert {p.read_bytes() for p in copies} == {b'old-stock', b'local-edit', b'local-remove'}
        # An incoming name collision remains private across later versions too.
        c2, data2 = package(tipo, [(prefix+'collision.mp3', b'next')], version=2)
        install(c2, data2)
        assert (root / (prefix+'collision.mp3')).read_bytes() == b'private-collision'


@pytest.mark.parametrize('tipo', M.TIPOS)
def test_author_music_cannot_enter_by_discovery_direct_or_restart(edition, tipo):
    policy(edition, musica='reemplazar', radio='reemplazar')
    c, data = package(tipo, [('data/'+tipo+'/author.mp3', b'author')], origin='autor', version=999)
    m = c._componente_firmado[0]
    def network(url, *a, **kw):
        empty = sign(dict(edicion=E.ID, componentes=[]))
        return io.BytesIO(json.dumps(empty if E.REPOSITORIO in url else m).encode())
    assert c.id not in C.consultar(abrir=network)
    with pytest.raises(A.ErrorFirma):
        install(c, data)
    with pytest.raises(A.ErrorFirma):
        C._reinicio_componente([*c._componente_firmado, c.id])
    assert not (edition / ('data/'+tipo+'/author.mp3')).exists()


@pytest.mark.parametrize('origin', ['autor', 'comunidad'])
def test_sound_components_still_install_from_each_allowed_editor(edition, origin):
    c, data = package('sonidos', [('data/sonidos/test/effect.wav', b'effect')], origin=origin)
    install(c, data)
    assert (edition / 'data/sonidos/test/effect.wav').read_bytes() == b'effect'


@pytest.mark.parametrize('rel', ['data/radio/mi_musica/private.mp3', 'data/radio/MI_MUSICA/private.mp3'])
@pytest.mark.parametrize('deletion', [False, True])
def test_private_playlist_is_rejected_before_restart_preparation(edition, rel, deletion):
    policy(edition, radio='reemplazar')
    c, data = package('radio', [('data/radio/public.mp3', b'public')] if deletion else [(rel, b'incoming')], delete=[rel] if deletion else [])
    with pytest.raises((A.ErrorFirma, ValueError)):
        R.preparar([c], abrir=lambda *a, **k: io.BytesIO(data))


@pytest.mark.parametrize('mode', ['actualizar', 'reemplazar'])
def test_restart_uses_real_root_choice_and_keeps_backups(edition, mode):
    policy(edition, radio=mode)
    rel = 'data/radio/bravo.mp3'
    write(edition, rel, b'edited')
    write(edition, 'data/'+CC.BASE, json.dumps({'archivos': {rel: {'sha256': hashlib.sha256(b'old').hexdigest()}}}))
    music, data = package('radio', [(rel, b'new')])
    voice, voice_data = package('voces', [('data/voces/fixture/voice.wav', b'voice')])
    def network(url, *a, **k):
        return io.BytesIO(voice_data if voice.archivo in url else data)
    plan = R.preparar([voice, music], abrir=network)
    assert not (Path(plan).parent / 'trabajo/data/config').exists()
    assert R.aplicar(plan, esperar=lambda *a: True)
    assert (edition / 'data/voces/fixture/voice.wav').read_bytes() == b'voice'
    assert (edition / rel).read_bytes() == (b'new' if mode == 'reemplazar' else b'edited')
    assert C.instalados(comprobar=False)[music.id] == 1
    if mode == 'reemplazar':
        assert [p.read_bytes() for p in Path(R._fs(edition / 'data/actualizacion/musica_respaldo')).rglob('bravo.mp3')] == [b'edited']


def test_changed_restart_policy_skips_music_without_installed_receipt(edition):
    policy(edition, radio='actualizar')
    music, data = package('radio', [('data/radio/bravo.mp3', b'new')])
    voice, voice_data = package('voces', [('data/voces/fixture/voice.wav', b'voice')])
    plan = R.preparar([voice, music], abrir=lambda url, *a, **k: io.BytesIO(voice_data if voice.archivo in url else data))
    policy(edition)
    assert R.aplicar(plan, esperar=lambda *a: True)
    assert not (edition / 'data/radio/bravo.mp3').exists()
    assert music.id not in C.instalados(comprobar=False)
    assert C.instalados(comprobar=False)[voice.id] == 1


def test_same_version_replace_is_explicit_and_preserve_never_repairs(edition):
    policy(edition, radio='actualizar')
    rel = 'data/radio/bravo.mp3'
    c, data = package('radio', [(rel, b'published')])
    install(c, data)
    write(edition, rel, b'edited')
    install(c, data)
    assert (edition / rel).read_bytes() == b'edited'
    policy(edition, radio='reemplazar')
    install(c, data)
    assert (edition / rel).read_bytes() == b'published'
    (edition / rel).unlink()
    policy(edition)
    install(c, data)
    assert not (edition / rel).exists()


def test_config_changed_during_download_skips_before_any_music_write(edition):
    policy(edition, radio='reemplazar')
    c, data = package('radio', [('data/radio/bravo.mp3', b'new')])
    def network(*a, **k):
        policy(edition)
        return io.BytesIO(data)
    message = C.instalar(c, abrir=network)
    assert 'no se ha instalado' in message
    assert not (edition / 'data/radio/bravo.mp3').exists()
    assert c.id not in C.instalados(comprobar=False)


def test_preserved_only_restart_batch_never_downloads_or_creates_a_plan(edition):
    c, data = package('radio', [('data/radio/bravo.mp3', b'new')])
    assert R.preparar([c], abrir=lambda *a, **k: pytest.fail('Preserved music must not download')) is None
    assert not (edition / R.CARPETA).exists()


def test_cancelled_music_install_keeps_existing_files(edition):
    policy(edition, radio='reemplazar')
    write(edition, 'data/radio/bravo.mp3', b'existing')
    c, data = package('radio', [('data/radio/bravo.mp3', b'new')])
    with pytest.raises(A.Cancelado):
        install(c, data, cancelado=lambda: True)
    assert (edition / 'data/radio/bravo.mp3').read_bytes() == b'existing'
    assert c.id not in C.instalados(comprobar=False)


def test_separate_policy_defaults_and_saved_choices_are_round_tripped(edition):
    from juego.config import Config
    cfg = Config()
    assert M.leer(cfg) == {'musica': 'conservar', 'radio': 'conservar'}
    cfg[M.CLAVES['musica']] = 'actualizar'
    cfg[M.CLAVES['radio']] = 'reemplazar'
    cfg.guardar()
    assert M.leer(Config()) == M.leer() == {'musica': 'actualizar', 'radio': 'reemplazar'}
    policy(edition, musica='invalid', radio='conservar')
    assert M.leer() == {'musica': 'conservar', 'radio': 'conservar'}


def test_restart_failure_restores_music_and_receipts(edition, monkeypatch):
    policy(edition, radio='reemplazar')
    rel = 'data/radio/bravo.mp3'
    write(edition, rel, b'edited')
    write(edition, 'data/'+CC.BASE, json.dumps({'archivos': {rel: {'sha256': hashlib.sha256(b'old').hexdigest()}}}))
    music, data = package('radio', [(rel, b'new')])
    voice, vd = package('voces', [('data/voces/fixture/voice.wav', b'voice')])
    plan = R.preparar([voice, music], abrir=lambda url, *a, **k: io.BytesIO(vd if voice.archivo in url else data))
    original = R._reemplazar
    def fail_after_music(src, dst, expected):
        if R._normal(src).is_relative_to(Path(plan).parent / 'trabajo') and R._normal(dst) == edition / 'data/voces/fixture/voice.wav':
            raise OSError('fixture copy failure after music')
        return original(src, dst, expected)
    monkeypatch.setattr(R, '_reemplazar', fail_after_music)
    assert not R.aplicar(plan, esperar=lambda *a: True)
    assert (edition / rel).read_bytes() == b'edited'
    assert not (edition / 'data/voces/fixture/voice.wav').exists()
    assert music.id not in C.instalados(comprobar=False)
    assert voice.id not in C.instalados(comprobar=False)


@pytest.mark.parametrize("tipo", M.TIPOS)
@pytest.mark.parametrize("mode", M.MODOS)
@pytest.mark.parametrize("reinicio", [False, True])
def test_player_siempre_privado_aunque_recibo_anterior_lo_declare_gestionado(edition, tipo, mode, reinicio):
    policy(edition, **{tipo: mode})
    rel = "data/" + tipo + "/original.mp3"
    privado = "data/" + tipo + "/sub/Player/original.mp3"
    write(edition, rel, b"serie anterior")
    write(edition, privado, b"personal")
    write(edition, "data/" + CC.BASE, json.dumps({"archivos": {
        rel: {"sha256": hashlib.sha256(b"serie anterior").hexdigest()},
        privado: {"sha256": hashlib.sha256(b"personal").hexdigest()},
    }}))
    c, data = package(tipo, [(rel, b"serie nueva")])
    if reinicio:
        plan = R.preparar([c], abrir=lambda *a, **k: io.BytesIO(data))
        assert (plan is None) == (mode == "conservar")
        if plan:
            assert R.aplicar(plan, esperar=lambda *a: True)
    else:
        install(c, data)
    assert (edition / privado).read_bytes() == b"personal"
    assert (edition / rel).read_bytes() == (b"serie anterior" if mode == "conservar" else b"serie nueva")


@pytest.mark.parametrize("rel", [
    "data/radio/player/private.mp3", "data/radio/sub/PLAYER/private.txt",
    "data/musica/menu/Player/private.flac", "data/musica/player/sub/private.txt",
])
@pytest.mark.parametrize("deletion", [False, True])
@pytest.mark.parametrize("reinicio", [False, True])
@pytest.mark.parametrize("comunitaria", [False, True])
def test_player_entrante_o_borrado_rechazado_antes_de_tocar_la_instalacion(edition, monkeypatch, rel, deletion, reinicio, comunitaria):
    monkeypatch.setattr(E, "activa", lambda: comunitaria)
    policy(edition, musica="reemplazar", radio="reemplazar")
    tipo = rel.split("/")[1]
    original = "data/" + tipo + "/serie.mp3"
    write(edition, original, b"serie anterior")
    write(edition, rel, b"personal")
    c, data = package(tipo, [(original, b"serie nueva")] if deletion else [(original, b"serie nueva"), (rel, b"entrante")],
                      delete=[rel] if deletion else [], origin="comunidad" if comunitaria else "autor")
    with pytest.raises((A.ErrorFirma, ValueError), match="rutas no permitidas|datos personales|música personal"):
        if reinicio:
            R.preparar([c], abrir=lambda *a, **k: io.BytesIO(data))
        else:
            install(c, data)
    assert (edition / original).read_bytes() == b"serie anterior"
    assert (edition / rel).read_bytes() == b"personal"
    assert c.id not in C.instalados(comprobar=False)


def test_reversion_de_lote_no_devuelve_una_copia_vieja_de_player(edition, monkeypatch):
    policy(edition, radio="reemplazar")
    rel, privado = "data/radio/bravo.mp3", "data/radio/player/bravo.mp3"
    write(edition, rel, b"serie anterior")
    write(edition, privado, b"personal anterior")
    write(edition, "data/" + CC.BASE, json.dumps({"archivos": {
        rel: {"sha256": hashlib.sha256(b"serie anterior").hexdigest()}}}))
    music, data = package("radio", [(rel, b"serie nueva")])
    voice, vd = package("voces", [("data/voces/fixture/voice.wav", b"voz")])
    plan = R.preparar([music, voice], abrir=lambda url, *a, **k: io.BytesIO(vd if voice.archivo in url else data))
    copiar = R._reemplazar

    def fallo(src, dst, esperado):
        if R._normal(src).is_relative_to(Path(plan).parent / "trabajo") and R._normal(dst) == edition / "data/voces/fixture/voice.wav":
            write(edition, privado, b"edicion personal mas reciente")
            raise OSError("fallo deliberado despues de actualizar musica")
        return copiar(src, dst, esperado)

    monkeypatch.setattr(R, "_reemplazar", fallo)
    assert not R.aplicar(plan, esperar=lambda *a: True)
    assert (edition / rel).read_bytes() == b"serie anterior"
    assert (edition / privado).read_bytes() == b"edicion personal mas reciente"
    assert music.id not in C.instalados(comprobar=False)


@pytest.mark.parametrize("comunitaria", [False, True])
@pytest.mark.parametrize("reinicio", [False, True])
@pytest.mark.parametrize("carpeta", ["data/musica/exploracion", "data/radio/sub"])
def test_sustituir_carpeta_padre_por_archivo_no_mueve_player(edition, monkeypatch, comunitaria, reinicio, carpeta):
    monkeypatch.setattr(E, "activa", lambda: comunitaria)
    policy(edition, musica="reemplazar", radio="reemplazar")
    tipo = carpeta.split("/")[1]
    original, privado = "data/" + tipo + "/serie.mp3", carpeta + "/Player/sub/privado.txt"
    write(edition, original, b"serie anterior")
    write(edition, privado, b"personal intacto")
    c, data = package(tipo, [(original, b"serie nueva"), (carpeta, b"no es una carpeta")],
                      origin="comunidad" if comunitaria else "autor")
    if reinicio:
        plan = R.preparar([c], abrir=lambda *a, **k: io.BytesIO(data))
        assert not R.aplicar(plan, esperar=lambda *a: True)
    else:
        with pytest.raises(A.ErrorFirma, match="rutas no permitidas"):
            install(c, data)
    assert (edition / privado).read_bytes() == b"personal intacto"
    assert (edition / original).read_bytes() == b"serie anterior"
    assert not (edition / (carpeta + ".anterior")).exists()
    assert c.id not in C.instalados(comprobar=False)


@pytest.mark.parametrize("comunitaria", [False, True])
@pytest.mark.parametrize("reinicio", [False, True])
@pytest.mark.parametrize("carpeta", ["data/musica/exploracion", "data/radio/sub", "data/radio/"])
def test_borra_solo_archivos_nunca_purga_carpeta_padre_de_player(edition, monkeypatch, comunitaria, reinicio, carpeta):
    monkeypatch.setattr(E, "activa", lambda: comunitaria)
    policy(edition, musica="reemplazar", radio="reemplazar")
    tipo = carpeta.split("/")[1]
    original = "data/" + tipo + "/serie.mp3"
    privado = carpeta.rstrip("/") + "/PlAyEr/privado.txt"
    write(edition, original, b"serie anterior")
    write(edition, privado, b"personal intacto")
    write(edition, "data/" + CC.BASE, json.dumps({"archivos": {
        original: {"sha256": hashlib.sha256(b"serie anterior").hexdigest()}}}))
    c, data = package(tipo, [(original, b"serie nueva")], delete=[carpeta],
                      origin="comunidad" if comunitaria else "autor")
    if reinicio:
        if carpeta.endswith("/"):
            with pytest.raises(ValueError, match="Ruta de componente no válida"):
                R.preparar([c], abrir=lambda *a, **k: io.BytesIO(data))
        else:
            plan = R.preparar([c], abrir=lambda *a, **k: io.BytesIO(data))
            assert not R.aplicar(plan, esperar=lambda *a: True)
    else:
        install(c, data)
    assert (edition / privado).read_bytes() == b"personal intacto"
    assert (edition / original).read_bytes() == (b"serie anterior" if reinicio else b"serie nueva")
    assert (c.id in C.instalados(comprobar=False)) == (not reinicio)


def test_player_creado_despues_de_preparar_no_se_mueve_al_confirmar(edition, monkeypatch):
    monkeypatch.setattr(E, "activa", lambda: False)
    original, carpeta = "data/radio/serie.mp3", "data/radio/sub"
    privado = carpeta + "/Player/privado.txt"
    write(edition, original, b"serie anterior")
    c, data = package("radio", [(original, b"serie nueva"), (carpeta, b"archivo entrante")], origin="autor")
    poner = C._poner_todo_o_nada

    def crear_durante_preparacion(nuevos):
        write(edition, privado, b"personal recien creado")
        return poner(nuevos)

    monkeypatch.setattr(C, "_poner_todo_o_nada", crear_durante_preparacion)
    with pytest.raises(A.ErrorActualizacion):
        install(c, data)
    assert (edition / privado).read_bytes() == b"personal recien creado"
    assert (edition / original).read_bytes() == b"serie anterior"
    assert not (edition / (carpeta + ".anterior")).exists()
    assert not (edition / (original + ".anterior")).exists()
    assert c.id not in C.instalados(comprobar=False)
