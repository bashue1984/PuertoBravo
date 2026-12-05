"""Verified voice components installed by the existing native BAT after closure."""
import json
import os
import shutil
import tempfile

from . import actualizador as A, rutas
from . import musica_componentes as M

ARCHIVO = 'componentes_pendientes.json'
RECIBO = 'data/componentes.json'


def crear():
    os.makedirs(A.carpeta_trabajo(), exist_ok=True)
    folder = tempfile.mkdtemp(prefix='voces-reinicio-', dir=A.carpeta_trabajo())
    nueva = os.path.join(folder, 'nueva')
    os.mkdir(nueva)
    M._json(os.path.join(folder, ARCHIVO), dict(formato=1, nueva=nueva, raiz=os.path.abspath(rutas.base()),
           preparados={}, observados={}, retirar=[], componentes=[], nuevos=[]))
    return nueva


def leer(nueva):
    p = M._leer(os.path.join(os.path.dirname(nueva), ARCHIVO))
    if p.get('formato') != 1 or p.get('nueva') != os.path.abspath(nueva) or p.get('raiz') != os.path.abspath(rutas.base()):
        raise A.ErrorFirma('Invalid pending component installation')
    return p


def _permitido(rel):
    parts = rel.split('/')
    return (rel.startswith(('data/voces/', 'data/phonon/')) and
            all(x and x not in ('.', '..') and not x.endswith((' ', '.')) for x in parts) and
            not any(c in rel for c in '\\%"!^&:\r\n'))


def _guardar(nueva, p):
    M._json(os.path.join(os.path.dirname(nueva), ARCHIVO), p)


def cancelar(nueva):
    # Only this module's owned, bounded transaction can be removed.
    p = leer(nueva)
    folder = os.path.dirname(p['nueva'])
    base = os.path.abspath(A.carpeta_trabajo())
    if os.path.dirname(folder) != base or not os.path.basename(folder).startswith('voces-reinicio-'):
        raise ValueError('Unsafe component staging path')
    shutil.rmtree(folder)


def preparar(c, z, miembros, nueva, reparar=False, cancelado=None):
    if c.tipo != 'voces':
        raise A.ErrorFirma('Only voice components use the closed-game installer')
    p = leer(nueva)
    files = []
    for m in miembros:
        if m.is_dir():
            continue
        rel = m.filename.replace('\\', '/')
        if not _permitido(rel) or rel in files:
            raise A.ErrorFirma('Invalid pending component path')
        files.append(rel)
    for m in miembros:
        if m.is_dir():
            continue
        if cancelado and cancelado():
            raise A.Cancelado('Cancelled')
        rel = m.filename.replace('\\', '/')
        target = M._ruta(p['raiz'], rel)
        old = M._hash(target)
        if reparar and old is not None:
            continue
        staged = M._ruta(nueva, rel)
        os.makedirs(os.path.dirname(staged), exist_ok=True)
        with z.open(m) as src, open(staged, 'wb') as dst:
            shutil.copyfileobj(src, dst, 1024 * 1024)
        p['preparados'][rel] = M._hash(staged)
        p['observados'].setdefault(rel, old)
        if rel in p['retirar']:
            p['retirar'].remove(rel)
    for rel in (() if reparar else c.borra):
        rel = rel.replace('\\', '/')
        if not _permitido(rel):
            raise A.ErrorFirma('Invalid retired component path')
        if rel in p['preparados']:
            continue
        old = M._hash(M._ruta(p['raiz'], rel))
        p['observados'].setdefault(rel, old)
        if old is not None and rel not in p['retirar']:
            p['retirar'].append(rel)
    if cancelado and cancelado():
        raise A.Cancelado('Cancelled')
    p['componentes'].append(dict(id=c.id, version=c.version, archivos=files))
    _guardar(nueva, p)
    return 'prepared'


def finalizar(nueva):
    p = leer(nueva)
    old = M._ruta(p['raiz'], RECIBO)
    receipt = M._leer(old)
    for key in ('instalados', 'archivos'):
        if not isinstance(receipt.get(key), dict):
            receipt[key] = {}
    for c in p['componentes']:
        receipt['instalados'][c['id']] = c['version']
        receipt['archivos'][c['id']] = c['archivos']
    M._json(M._ruta(nueva, RECIBO), receipt)
    p['preparados'][RECIBO] = M._hash(M._ruta(nueva, RECIBO))
    p['observados'][RECIBO] = M._hash(old)
    p['nuevos'] = [r for r in p['preparados'] if p['observados'].get(r) is None]
    _guardar(nueva, p)
    comprobar(nueva, p)
    return p


def comprobar(nueva, p):
    if p != leer(nueva):
        raise A.ErrorFirma('Pending component plan changed')
    for rel, digest in p['preparados'].items():
        if rel != RECIBO and not _permitido(rel):
            raise A.ErrorFirma('Invalid pending component path')
        if M._hash(M._ruta(nueva, rel)) != digest:
            raise A.ErrorFirma('Prepared component changed')
    for rel, digest in p['observados'].items():
        if rel != RECIBO and not _permitido(rel):
            raise A.ErrorFirma('Invalid pending component target')
        if M._hash(M._ruta(p['raiz'], rel)) != digest:
            raise A.ErrorFirma('Local component changed')


def grupos(relativos):
    groups = {}
    for rel in relativos:
        folder, name = os.path.split(rel.replace('/', os.sep))
        groups.setdefault(folder, []).append(name)
    return sorted(groups.items())


def copia(p):
    return grupos(r for r, old in p['observados'].items() if old is not None)
