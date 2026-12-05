"""Persistent local character clips; the single native generator does the synthesis.

New five-field requests carry their own descriptor. Legacy mission requests,
Personaje keys and .txt cache markers retain their original interpretation.
"""
import hashlib
import json
import os
import threading
import uuid

from . import i18n, registro, voces, vozgen
from .rutas_audio import sistema as _ruta_fs, real as _ruta_real

VERSION_CACHE = 1


def idiomas():
    return i18n.actual(), voces.eleccion(), vozgen.idioma()


def frase(pj, voz, texto, *, tipo='muestra', estilo='normal', idioma=None, legado=None):
    """Build a cheap immutable request; disk validation happens on the worker."""
    cod = idioma or vozgen.idioma()
    if (not isinstance(cod, str) or not cod or os.path.basename(cod) != cod
            or any(c in cod for c in '/\\:') or not isinstance(voz, str) or not voz
            or os.path.basename(voz) != voz or any(c in voz for c in '/\\:')):
        return None
    if tipo not in ('risa', 'grito', 'nombre', 'muestra', 'dialogo'):
        raise ValueError('Unknown character clip kind')
    datos = dict(cache_personaje=VERSION_CACHE, receta=1,
                 motor='phonon-40m-q8', version_nativa=vozgen.VERSION,
                 estilo=str(estilo), idioma=cod, voz=voz,
                 texto=vozgen.para_decir(texto),
                 maximo=2.5 if tipo == 'risa' and estilo == 'corta' else 5.0 if tipo in ('risa', 'grito') else 180.0)
    digest = hashlib.sha256(json.dumps(datos, ensure_ascii=False, sort_keys=True,
                                      separators=(',', ':')).encode('utf-8')).hexdigest()
    ruta = os.path.join(vozgen.carpeta_generadas(), 'compartidos', cod, digest + '.ogg')
    datos.update(tipo=tipo, acceso=os.path.join(pj.carpeta(), 'sonidos', digest + '.json') if pj is not None else None,
                 legado=legado)
    return ruta, voz, datos['texto'], 'personaje:' + tipo, datos


def es_sonido(f):
    return len(f) == 5 and isinstance(f[4], dict) and f[4].get('cache_personaje') == VERSION_CACHE


def _hash(ruta):
    h = hashlib.sha256()
    with open(_ruta_fs(ruta), 'rb') as archivo:
        for bloque in iter(lambda: archivo.read(1024 * 1024), b''):
            h.update(bloque)
    return h.hexdigest()


def _huella_voz(f):
    ruta = os.path.join(vozgen.carpeta_voces_motor(f[4]['idioma']), f[1] + '.safetensors')
    try:
        return _hash(ruta)
    except OSError:
        return None


def _descriptor(f):
    return {k: v for k, v in f[4].items() if k not in ('tipo', 'acceso', 'legado')}


def _archivo(f, meta):
    relativo = meta.get('origen')
    if relativo is None:
        return f[0]
    if not isinstance(relativo, str) or os.path.isabs(relativo):
        raise ValueError('Invalid legacy voice reference')
    raiz = _ruta_real(vozgen.carpeta_generadas())
    ruta = _ruta_real(os.path.join(raiz, relativo))
    if os.path.commonpath((raiz, ruta)) != raiz:
        raise ValueError('Legacy voice reference outside the cache')
    return ruta


def _metadata(f):
    if os.path.getsize(_ruta_fs(f[0] + '.json')) > 65536:
        raise ValueError('Oversized character metadata')
    with open(_ruta_fs(f[0] + '.json'), encoding='utf-8') as archivo:
        meta = json.load(archivo)
    if not isinstance(meta, dict) or meta.get('solicitud') != _descriptor(f):
        raise ValueError('Stale character clip descriptor')
    return meta


def ruta_audio(f):
    return _archivo(f, _metadata(f))


def _validar(f):
    """Validate full audio and its atomic commit marker, without loading TTS."""
    import numpy as np
    import soundfile as sf
    meta = _metadata(f)
    ruta = _archivo(f, meta)
    if meta.get('origen') is not None:
        # An alias still depends on its native commit marker. A separately
        # generated shared OGG has its own JSON commit and needs no .txt file.
        marca = meta.get('marca_legada')
        if (not isinstance(marca, str) or len(marca) != 12
                or any(c not in '0123456789abcdef' for c in marca)):
            raise ValueError('Missing legacy voice commit identity')
        with open(_ruta_fs(ruta + '.txt'), encoding='ascii') as archivo:
            if archivo.read().strip() != marca:
                raise ValueError('The legacy voice commit has changed')
    if os.path.getsize(_ruta_fs(ruta)) > f[4]['maximo'] * 96000 * 8 + 1048576:
        raise ValueError('Oversized character audio')
    if os.path.getsize(_ruta_fs(ruta)) != meta['bytes'] or _hash(ruta) != meta['sha256']:
        raise ValueError('Incomplete character audio')
    huella = meta.get('voz_sha256')
    if not isinstance(huella, str) or len(huella) != 64 or any(c not in '0123456789abcdef' for c in huella):
        raise ValueError('Missing character voice identity')
    actual = _huella_voz(f)
    if actual is not None and actual != huella:
        raise ValueError('The character voice has changed')
    with open(_ruta_fs(ruta), "rb") as entrada, sf.SoundFile(entrada) as archivo:
        sr, frames, channels = archivo.samplerate, archivo.frames, archivo.channels
        if (not 8000 <= sr <= 96000 or channels not in (1, 2)
                or not .08 <= frames / sr <= f[4]['maximo'] + 1 / sr
                or [sr, frames, channels] != meta['audio']):
            raise ValueError('Invalid character audio length or format')
        pcm = archivo.read(dtype='float32')
    if not np.isfinite(pcm).all() or float(np.max(np.abs(pcm), initial=0)) < 1e-5:
        raise ValueError('Empty or invalid character audio')
    return meta


def vale(f):
    try:
        _validar(f)
        return True
    except (OSError, ValueError, TypeError, KeyError, RuntimeError):
        return False


def leer(f):
    if not vale(f):
        return None
    from .sintesis import leer_audio
    try:
        return leer_audio(ruta_audio(f), mono=False, maximo=f[4]['maximo'])
    except (OSError, ValueError, RuntimeError):
        return None


def _escribir_json(ruta, datos):
    os.makedirs(_ruta_fs(os.path.dirname(ruta)), exist_ok=True)
    temporal = ruta + '.' + uuid.uuid4().hex + '.tmp'
    try:
        with open(_ruta_fs(temporal), 'w', encoding='utf-8', newline='\n') as archivo:
            json.dump(datos, archivo, ensure_ascii=False, sort_keys=True)
            archivo.flush()
            os.fsync(archivo.fileno())
        os.replace(_ruta_fs(temporal), _ruta_fs(ruta))
    finally:
        try:
            os.remove(_ruta_fs(temporal))
        except FileNotFoundError:
            pass


def anotar_acceso(f):
    """A character owns a reference, never a writable copy/hardlink of audio."""
    acceso = f[4].get('acceso')
    if acceso is None:
        return
    datos = {'version': 1, 'cache': os.path.relpath(f[0] + '.json', os.path.dirname(acceso))}
    try:
        with open(_ruta_fs(acceso), encoding='utf-8') as archivo:
            if json.load(archivo) == datos:
                return
    except (OSError, ValueError):
        pass
    _escribir_json(acceso, datos)


def adoptar_legado(f):
    """Reference an exact existing native voice/text recording without copying it."""
    import numpy as np
    import soundfile as sf
    legado = f[4].get('legado')
    if (legado is None or legado[1] != f[1]
            or vozgen.para_decir(legado[2]) != f[2] or vale(f)):
        return
    try:
        marca = vozgen.Generador._marca(legado)
        with open(_ruta_fs(legado[0] + '.txt'), encoding='ascii') as archivo:
            if archivo.read().strip() != marca:
                return
        if os.path.getsize(_ruta_fs(legado[0])) > f[4]['maximo'] * 96000 * 8 + 1048576:
            return
        with open(_ruta_fs(legado[0]), "rb") as entrada, sf.SoundFile(entrada) as archivo:
            info = archivo.samplerate, archivo.frames, archivo.channels
            if (not 8000 <= info[0] <= 96000 or info[2] not in (1, 2)
                    or not .08 <= info[1] / info[0] <= f[4]['maximo']):
                return
            pcm = archivo.read(dtype='float32')
        if not np.isfinite(pcm).all() or np.max(np.abs(pcm), initial=0) < 1e-5:
            return
        voz_hash = _huella_voz(f)
        if not voz_hash:
            return
        meta = dict(solicitud=_descriptor(f), origen=os.path.relpath(legado[0], vozgen.carpeta_generadas()),
                    marca_legada=marca,
                    bytes=os.path.getsize(_ruta_fs(legado[0])), sha256=_hash(legado[0]),
                    voz_sha256=voz_hash, audio=list(info))
        _archivo(f, meta)  # Restrict references to existing files inside the native cache.
        _escribir_json(f[0] + '.json', meta)
    except (OSError, ValueError, RuntimeError):
        return


def compartida_legada(f, idioma=None):
    """A future legacy request may reuse content already produced on demand."""
    q = frase(None, f[1], f[2], tipo='dialogo', idioma=idioma)
    return ruta_audio(q) if q is not None and vale(q) else None


def dialogo_legado(j, mision, paso, n, quien, texto):
    """Resolve an existing shared native name-line; do not generate new NPC lines."""
    pj, rep = vozgen.Personaje.de_jugador(j), vozgen.reparto()
    if not isinstance(rep, dict):
        return None
    if voces.depende(quien, texto)[2]:
        elegida = j.personaje if j.personaje in vozgen.VOCES_PROTA else pj.voz
        grupo, clave = rep.get('protagonista'), f'{elegida}_{pj.genero}'
    else:
        grupo, clave = rep.get('personajes'), i18n.original(quien)
    voz = grupo.get(clave) if isinstance(grupo, dict) else None
    if not voz:
        return None
    f = (os.path.join(pj.carpeta(), voces.nombre(mision, paso, n) + '.ogg'),
         voz, pj.texto(vozgen.texto_en_idioma(texto)), mision)
    return vozgen.generador.ruta_generada(f)


def guardar(f, pcm, sr, permitido=None):
    """Commit audio first and descriptor/hash last; never publish a partial pair."""
    import numpy as np
    import soundfile as sf
    if not es_sonido(f) or not 8000 <= sr <= 96000:
        raise ValueError('Invalid character clip request')
    d = np.asarray(pcm, dtype=np.float32)
    if d.ndim not in (1, 2) or (d.ndim == 2 and d.shape[1] not in (1, 2)):
        raise ValueError('Invalid channel count')
    d = d[:int(f[4]['maximo'] * sr)].copy()
    if len(d) < int(.08 * sr) or not np.isfinite(d).all() or np.max(np.abs(d)) < 1e-5:
        raise ValueError('No usable character audio')
    # A short fade also avoids a click when a longer laugh was capped.
    n = min(len(d), max(1, int(sr * .025)))
    fade = np.linspace(1, 0, n, dtype=np.float32)
    d[-n:] *= fade if d.ndim == 1 else fade[:, None]
    voz_hash = _huella_voz(f)
    if not voz_hash:
        raise ValueError('Missing actual character voice')
    os.makedirs(_ruta_fs(os.path.dirname(f[0])), exist_ok=True)
    sufijo = '.' + uuid.uuid4().hex + '.tmp'
    audio_tmp, meta_tmp = f[0] + sufijo, f[0] + '.json' + sufijo
    try:
        vozgen.escribir_ogg(audio_tmp, d, sr)
        with open(_ruta_fs(audio_tmp), "rb") as entrada:
            info = sf.info(entrada)
        meta = dict(solicitud=_descriptor(f), bytes=os.path.getsize(_ruta_fs(audio_tmp)),
                    sha256=_hash(audio_tmp), voz_sha256=voz_hash,
                    audio=[info.samplerate, info.frames, info.channels])
        with open(_ruta_fs(meta_tmp), 'w', encoding='utf-8', newline='\n') as archivo:
            json.dump(meta, archivo, ensure_ascii=False, sort_keys=True)
            archivo.flush()
            os.fsync(archivo.fileno())
        if permitido is not None and not permitido():
            return False
        os.replace(_ruta_fs(audio_tmp), _ruta_fs(f[0]))
        os.replace(_ruta_fs(meta_tmp), _ruta_fs(f[0] + '.json'))
        return True
    finally:
        for ruta in (audio_tmp, meta_tmp):
            try:
                os.remove(_ruta_fs(ruta))
            except FileNotFoundError:
                pass


def _pendiente(g, f):
    with g.cerrojo:
        return (g._en_curso is not None and g._en_curso[0] == f[0]
                or any(q[0][0] == f[0] for q in g.cola_dialogos)
                or any(q[0] == f[0] for q in g.cola))


class Peticion:
    """Cache/decode worker only; synthesis is always the one native queue.

    Completion only publishes PCM. It never plays or queues a gameplay event.
    Superseded context exits promptly even while another request synthesizes.
    """
    def __init__(self, f, permitido, generar):
        self.frase, self.permitido, self.generar = f, permitido, generar
        self.datos = None
        self.ruta = None
        self.fin = False
        self.generando = False
        self.error = None
        self.hilo = vozgen.hilo_con_pila(self._correr, 'sonido-personaje')

    def _correr(self):
        pausa = threading.Event()
        try:
            if not self.permitido():
                return
            d = leer(self.frase)
            legado = self.frase[4].get('legado')
            if d is None and legado is not None:
                while _pendiente(vozgen.generador, legado):
                    if not self.permitido():
                        return
                    pausa.wait(.05)
                adoptar_legado(self.frase)
                d = leer(self.frase)
            if d is None and self.generar():
                while not vozgen.disponible():
                    if not vozgen.probando() or not self.permitido() or not self.generar():
                        return
                    pausa.wait(.05)
                g = vozgen.generador
                permiso = lambda: self.permitido() and self.generar()
                # One retry handles a same-path older request cancelled while
                # the native worker was already finishing its synthesis.
                for intento in range(2):
                    if not permiso():
                        return
                    self.generando = True
                    g.pedir_dialogos([self.frase], permiso, idioma_motor=self.frase[4]['idioma'])
                    while _pendiente(g, self.frase):
                        if not permiso():
                            return
                        pausa.wait(.05)
                    d = leer(self.frase)
                    if d is not None or g.fallos >= 5:
                        break
            if d is not None and self.permitido():
                anotar_acceso(self.frase)
                self.ruta = ruta_audio(self.frase)
                self.datos = d
        except Exception as exc:
            self.error = type(exc).__name__
            registro.una_vez('vozgen', 'No se pudo preparar un sonido del personaje', error=self.error)
        finally:
            self.fin = True


def probar(app, voz, texto, al_terminar=None, *, personaje=None, permitido=None, tipo='muestra'):
    """Explicit preview: persistent, cache-first, with no late menu playback."""
    pj = personaje
    p = getattr(app, 'partida', None)
    if pj is None:
        pj = vozgen.Personaje.de_jugador(p.j) if p is not None else vozgen.Personaje('')
    lengua = idiomas()
    f = frase(pj, voz, texto, tipo=tipo, idioma=lengua[2])
    if f is None:
        app.son('error')
        app.decir(i18n.tr('No se ha podido generar la prueba.'), True)
        return False
    cima = app.pila[-1] if app.pila else None
    contexto = lambda: (getattr(app, 'partida', None) is p and idiomas() == lengua
                         and bool(app.pila) and app.pila[-1] is cima
                         and (permitido is None or permitido()))
    viejo = getattr(app, '_sonido_prueba', None)
    if viejo and viejo['peticion'].frase == f and not viejo['peticion'].fin and viejo['contexto']():
        return True
    ficha = dict(contexto=contexto, avisado=False)
    app._sonido_prueba = ficha
    valido = lambda: getattr(app, '_sonido_prueba', None) is ficha and contexto()
    ficha['peticion'] = Peticion(f, valido, lambda: True)
    return True


def paso_prueba(app):
    ficha = getattr(app, '_sonido_prueba', None)
    if not ficha:
        return
    if not ficha['contexto']():
        app._sonido_prueba = None
        return
    peticion = ficha['peticion']
    if peticion.generando and not ficha['avisado']:
        ficha['avisado'] = True
        app.decir(i18n.tr('Un momento.'), True)
    if not peticion.fin:
        return
    app._sonido_prueba = None
    if peticion.datos is None:
        app.son('error')
        app.decir(i18n.tr('No se ha podido generar la prueba.'), True)
        return
    # Register already decoded PCM on the main thread, without rereading disk.
    anterior = getattr(app, '_canal_prueba_personaje', None)
    if anterior is not None and anterior.activo:
        anterior.parar()
    app.mez.registrar(voces.SONIDO, peticion.datos)
    app._canal_prueba_personaje = app.mez.sonar(voces.SONIDO, cat='interfaz', bucle=False)
