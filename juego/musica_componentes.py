"""Per-folder music choices for the native signed author update channel."""
import hashlib
import base64
import json
import os
import shutil
import uuid

from . import rutas
from .i18n import tr

TIPOS = ('musica', 'radio')
MODOS = ('conservar', 'actualizar', 'reemplazar')
CLAVES = {tipo: 'comp_' + tipo + '_politica' for tipo in TIPOS}
BASE = 'data/componentes_musica_base.json'
ESTADO = 'data/componentes_musica.json'


def _leer(path):
    try:
        if os.path.getsize(path) > 4 * 1024 * 1024:
            return {}
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _json(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.' + uuid.uuid4().hex + '.tmp'
    try:
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(value, f, ensure_ascii=False, sort_keys=True)
        os.replace(tmp, path)
    finally:
        if os.path.isfile(tmp):
            os.remove(tmp)


def leer(cfg=None, raiz=None):
    if cfg is None:
        from . import cifrado
        base = os.path.join(raiz or rutas.base(), 'data', 'config', 'config')
        cfg = {}
        for ext in ((rutas.EXT_CONFIG, '.json') if cifrado.COMPILADO else ('.json', rutas.EXT_CONFIG)):
            if os.path.isfile(base + ext):
                try:
                    cfg = cifrado.leer_json(base + ext)
                except (OSError, ValueError):
                    cfg = {}
                break
    out = {}
    for tipo, key in CLAVES.items():
        try:
            value = cfg[key]
        except (KeyError, TypeError):
            value = None
        out[tipo] = value if value in MODOS else 'conservar'
    return out


def tipo(rel):
    if not isinstance(rel, str) or '\\' in rel or any(c in rel for c in '%"!^&:\r\n'):
        return None
    parts = rel.split('/')
    if len(parts) < 3 or any(p in ('', '.', '..') or p.endswith((' ', '.')) for p in parts):
        return None
    if parts[:2] not in (['data', 'musica'], ['data', 'radio']):
        return None
    if parts[1] == 'radio' and parts[2].lower() == 'mi_musica':
        return None
    return parts[1]


def _ruta(root, rel):
    root = os.path.abspath(root)
    path = os.path.abspath(os.path.join(root, *rel.split('/')))
    if os.path.commonpath((root, path)) != root or path == root:
        raise ValueError('Music path outside the game')
    check = path
    while check != root:
        if os.path.islink(check) or getattr(os.path, 'isjunction', lambda _: False)(check):
            raise ValueError('Music path contains a link')
        check = os.path.dirname(check)
    return path


def _hash(path):
    if not os.path.isfile(path):
        return None
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def estado(root):
    known, private = {}, set()
    for rel in (BASE, ESTADO):
        d = _leer(_ruta(root, rel))
        if d.get('formato') != 1:
            continue
        rows = d.get('archivos')
        for name, digest in (rows if isinstance(rows, dict) else {}).items():
            if tipo(name) and isinstance(digest, str) and len(digest) == 64 and all(c in '0123456789abcdef' for c in digest):
                known[name] = digest
        rows = d.get('privados')
        private.update(name for name in (rows if isinstance(rows, list) else []) if tipo(name))
    return known, private


def plan(root, incoming, borrar=(), elegidas=None):
    """Hash-bound managed files only; unknown colliding files remain private."""
    current = leer(raiz=root)
    if elegidas is not None:
        current = {k: v if elegidas.get(k) == v else 'conservar' for k, v in current.items()}
    known, private = estado(root)
    changes, observed = {}, {}
    for rel, digest in incoming.items():
        t = tipo(rel)
        if t is None or current[t] == 'conservar':
            continue
        path = _ruta(root, rel)
        actual = _hash(path)
        observed[rel] = actual
        if actual is not None and rel not in known:
            private.add(rel)
        if rel in private:
            continue
        if actual is None or actual == known.get(rel) or current[t] == 'reemplazar':
            if actual != digest:
                changes[rel] = digest
        known[rel] = digest
    for rel in borrar:
        t = tipo(rel)
        if t is None or current[t] == 'conservar' or rel in private or rel not in known:
            continue
        actual = _hash(_ruta(root, rel))
        observed[rel] = actual
        if actual is not None and (actual == known[rel] or current[t] == 'reemplazar'):
            changes[rel] = None
            del known[rel]
    return dict(formato=1, raiz=os.path.abspath(root), politicas=current, cambios=changes,
                observados=observed, estado=dict(formato=1, archivos=known, privados=sorted(private)))


def _vigente(p):
    if leer(raiz=p['raiz']) != p['politicas']:
        raise ValueError('Music choices changed during preparation')
    for rel, expected in p['observados'].items():
        if _hash(_ruta(p['raiz'], rel)) != expected:
            raise ValueError('A local music file changed during preparation')


def aplicar(root, incoming, borrar=(), cancelado=None, tipo_objetivo=None):
    """incoming maps relative paths to verified private temporary source files."""
    from . import actualizador as A
    p = plan(root, {r: _hash(src) for r, src in incoming.items()}, borrar)
    if tipo_objetivo in TIPOS and p['politicas'][tipo_objetivo] == 'conservar':
        return False
    if not any(v != 'conservar' for v in p['politicas'].values()):
        return False
    transaction = _ruta(root, 'data/actualizacion/musica_respaldo/' + uuid.uuid4().hex)
    originals, applied = {}, []
    try:
        _vigente(p)
        for rel in [*p['cambios'], ESTADO]:
            path = _ruta(root, rel)
            old = _hash(path)
            originals[rel] = old
            if old is not None:
                backup = _ruta(transaction, rel)
                os.makedirs(os.path.dirname(backup), exist_ok=True)
                shutil.copy2(path, backup)
                if _hash(backup) != old:
                    raise OSError('Music backup verification failed')
        for rel, digest in p['cambios'].items():
            if cancelado and cancelado():
                raise A.Cancelado(tr('Descarga cancelada.'))
            path = _ruta(root, rel)
            if _hash(path) != originals[rel]:
                raise ValueError('Music changed before replacement')
            applied.append(rel)
            if digest is None:
                os.remove(path)
            else:
                if _hash(incoming[rel]) != digest:
                    raise ValueError('Prepared music changed')
                os.makedirs(os.path.dirname(path), exist_ok=True)
                tmp = path + '.' + uuid.uuid4().hex + '.nuevo'
                try:
                    shutil.copyfile(incoming[rel], tmp)
                    os.replace(tmp, path)
                finally:
                    if os.path.isfile(tmp):
                        os.remove(tmp)
        if cancelado and cancelado():
            raise A.Cancelado(tr('Descarga cancelada.'))
        applied.append(ESTADO)
        _json(_ruta(root, ESTADO), p['estado'])
        return True
    except Exception:
        for rel in reversed(applied):
            path = _ruta(root, rel)
            if originals[rel] is None:
                if os.path.isfile(path):
                    os.remove(path)
            else:
                shutil.copy2(_ruta(transaction, rel), path)
        raise


def instalar(c, z, miembros, cancelado=None):
    import tempfile
    root = rutas.base()
    with tempfile.TemporaryDirectory(prefix='musica-', dir=__import__('juego.actualizador', fromlist=['x']).carpeta_trabajo()) as temp:
        sources = {}
        for m in miembros:
            rel = m.filename.replace('\\', '/')
            if m.is_dir() or tipo(rel) != c.tipo:
                continue
            path = _ruta(temp, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with z.open(m) as src, open(path, 'wb') as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)
            sources[rel] = path
        return aplicar(root, sources, c.borra, cancelado, c.tipo)


def aviso(c):
    return tr('{nombre}: se conserva la carpeta local; el componente no se ha instalado.').format(nombre=c.nombre)


def _preparacion(nueva):
    return os.path.join(os.path.dirname(os.path.abspath(nueva)), 'politica_musica.json')


def preparacion(nueva):
    p = _leer(_preparacion(nueva))
    if p.get('nueva') != os.path.abspath(nueva):
        return {}
    return p


def preparar_principal(nueva, root):
    """Filter only verified staged audio, retaining native BAT backup/rollback."""
    existing = preparacion(nueva)
    if existing:
        if existing.get('raiz') != os.path.abspath(root) or existing.get('politicas') != leer(raiz=root):
            raise ValueError('Music policy changed; prepare the update again')
        _vigente(existing)
        for rel, digest in existing['preparados'].items():
            if _hash(_ruta(nueva, rel)) != digest:
                raise ValueError('Prepared music changed; prepare the update again')
        return existing
    sources = {}
    for folder in TIPOS:
        base = _ruta(nueva, 'data/' + folder)
        for directory, dirs, files in os.walk(base, followlinks=False):
            # Check folders too: an empty linked directory must not reach robocopy.
            for name in dirs:
                _ruta(nueva, os.path.relpath(os.path.join(directory, name), nueva).replace('\\', '/'))
            for name in files:
                path = os.path.join(directory, name)
                rel = os.path.relpath(path, nueva).replace('\\', '/')
                _ruta(nueva, rel)
                sources[rel] = path
    incoming = {rel: _hash(path) for rel, path in sources.items() if tipo(rel)}
    p = plan(root, incoming)
    # Do not compare opaque configuration bytes after closure: normal shutdown
    # saves other preferences and may re-encrypt the file. The selected policy is
    # checked here immediately before closing, while audio is checked again later.
    p['observados'][ESTADO] = _hash(_ruta(root, ESTADO))
    _vigente(p)
    backups = _ruta(root, 'data/actualizacion/musica_respaldo/' + uuid.uuid4().hex)
    for rel in p['cambios']:
        original = _ruta(root, rel)
        if p['observados'][rel] is not None:
            backup = _ruta(backups, rel)
            os.makedirs(os.path.dirname(backup), exist_ok=True)
            shutil.copy2(original, backup)
            if _hash(backup) != p['observados'][rel]:
                raise OSError('Music backup verification failed')
    # The main installer has already verified/extracted the signed archive.
    # Removing a staged path cannot broaden its write authority.
    for rel, path in sources.items():
        if rel not in p['cambios']:
            os.remove(path)
    selected = dict(p['cambios'])
    if any(v != 'conservar' for v in p['politicas'].values()):
        _json(_ruta(nueva, ESTADO), p['estado'])
        selected[ESTADO] = _hash(_ruta(nueva, ESTADO))
    else:
        # A release never gets to overwrite this local ownership receipt.
        state = _ruta(nueva, ESTADO)
        if os.path.isfile(state):
            os.remove(state)
    p.update(nueva=os.path.abspath(nueva), preparados=selected,
             nuevos=[rel for rel in selected if not os.path.isfile(_ruta(root, rel))])
    _json(_preparacion(nueva), p)
    return p


def guardia_principal(nueva, plan=None):
    """The native BAT checks unchanged local files after all game processes close."""
    p = plan if plan is not None else preparacion(nueva)
    rows = [{'ruta': _ruta(p['raiz'], rel), 'sha256': digest} for rel, digest in p['observados'].items()]
    rows.extend({'ruta': _ruta(nueva, rel), 'sha256': digest} for rel, digest in p['preparados'].items())
    for row in rows:
        path = row['ruta']
        if os.name == 'nt' and not path.startswith('\\\\?\\'):
            row['ruta'] = ('\\\\?\\UNC\\' + path[2:]) if path.startswith('\\\\') else ('\\\\?\\' + path)
    data = base64.b64encode(json.dumps(rows).encode('utf-8')).decode('ascii')
    script = "$ErrorActionPreference = 'Stop'\ntry {\n"
    script += "$rows = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('" + data + "')) | ConvertFrom-Json\n"
    script += """foreach ($row in $rows) {
    if ($null -eq $row.sha256) {
        if ([IO.File]::Exists($row.ruta) -or [IO.Directory]::Exists($row.ruta)) { exit 2 }
    } else {
        if (-not [IO.File]::Exists($row.ruta)) { exit 2 }
        $stream = [IO.File]::OpenRead($row.ruta)
        $sha = [Security.Cryptography.SHA256]::Create()
        try { $hash = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '').ToLowerInvariant() }
        finally { $stream.Dispose(); $sha.Dispose() }
        if ($hash -ne $row.sha256) { exit 2 }
    }
}
exit 0
} catch { [Console]::Error.WriteLine($_.Exception.GetType().FullName); exit 3 }
"""
    path = os.path.join(os.path.dirname(os.path.abspath(nueva)), 'comprobar_musica.ps1')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(script)
    return path


def copia_principal(nueva):
    grouped = {}
    p = preparacion(nueva)
    for rel in p.get('preparados', {}):
        if (tipo(rel) or rel == ESTADO) and rel not in p.get('nuevos', []):
            folder, name = os.path.split(rel.replace('/', os.sep))
            grouped.setdefault(folder, []).append(name)
    return sorted(grouped.items())


def nuevos_principal(nueva):
    return [rel.replace('/', '\\') for rel in preparacion(nueva).get('nuevos', []) if tipo(rel) or rel == ESTADO]


def opciones(app):
    from .menus import Opcion
    nombres = {'musica': tr('Música de ambiente'), 'radio': tr('Radio')}
    modos = {'conservar': tr('conservar todo'), 'actualizar': tr('actualizar conservando cambios locales'),
             'reemplazar': tr('reemplazar archivos gestionados, con copia anterior')}
    help = tr('Conservar mantiene la carpeta completa. Actualizar conserva los archivos locales editados y añadidos. Reemplazar cambia solo los archivos gestionados y guarda copias anteriores en data/actualizacion/musica_respaldo. Los archivos privados y radio/mi_musica se conservan siempre. Se aplica a componentes y versiones del juego; las fuentes y firmas oficiales no cambian.')
    out = []
    for t in TIPOS:
        def ajustar(d, t=t):
            current = leer(app.cfg)[t]
            app.cfg[CLAVES[t]] = MODOS[(MODOS.index(current) + d) % len(MODOS)]
            app.cfg.guardar()
        out.append(Opcion(lambda t=t: tr('Actualizaciones de {carpeta}: {modo}').format(carpeta=nombres[t], modo=modos[leer(app.cfg)[t]]),
                          ajuste=ajustar, ayuda=help))
    return out
