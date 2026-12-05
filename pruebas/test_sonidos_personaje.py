"""Real OGG/cache/mixer checks with an explicit synthetic backend, not voice-quality evidence."""
import hashlib
import json
import os
from pathlib import Path
import threading
from types import SimpleNamespace

import numpy as np
import pytest
import soundfile as sf

from juego import risa_personaje as R, sonidos_personaje as S, vozgen, rutas_audio
from pruebas.test_182_trucos import _partida


def _ruta_prueba(ruta):
    return Path(rutas_audio.sistema(ruta))


def _renderizar(mezclador, frames):
    """Advance exactly these audio frames through the actual mixer's block API."""
    pendientes = frames
    while pendientes > 0:
        bloque = min(512, pendientes)
        salida = mezclador.render(bloque)
        assert salida.shape == (bloque, 2)
        pendientes -= bloque


def _limpiar_risa(p):
    anteriores = list(getattr(p.app, '_risa_personaje', {}).get('solicitudes', {}).values())
    R.cerrar(p)
    for req in anteriores:
        req.hilo.join(15)
        assert not req.hilo.is_alive()


@pytest.fixture
def entorno(robot, monkeypatch, tmp_path):
    p = _partida(robot)
    _limpiar_risa(p)  # Discard preparation started by the real App hook before this fixture's cache/backend.
    p.cfg['voces_grabadas'] = p.cfg['voces_propias'] = True
    p.app.con_foco = True
    p.app.pruebas = False  # The synthesis backend below is explicitly controlled.
    idioma = ['es']
    rep = {'personajes': {'Encarna': 'encarna'},
           'protagonista': {f'{v}_{s}': f'{v}_{s}' for v in vozgen.VOCES_PROTA for s in 'hm'}}
    for voz in ['encarna', *rep['protagonista'].values()]:
        (_ruta_prueba(tmp_path / (voz + '.safetensors'))).write_bytes(('fixture-' + voz).encode())
    monkeypatch.setattr(vozgen, 'reparto', lambda: rep)
    monkeypatch.setattr(vozgen, 'idioma', lambda: idioma[0])
    monkeypatch.setattr(vozgen, 'carpeta_voces_motor', lambda cod=None: str(tmp_path))
    monkeypatch.setattr(vozgen, 'carpeta_generadas', lambda: str(tmp_path / 'generadas'))
    monkeypatch.setattr(vozgen, 'disponible', lambda: True)
    monkeypatch.setattr(vozgen, 'probando', lambda: False)
    g = vozgen.Generador()
    llamadas = []
    pcm = .2 * np.sin(np.arange(6 * 24000, dtype=np.float32) * (2 * np.pi * 220 / 24000))
    def sintetizar(voz, texto, **kw):
        llamadas.append((voz, texto, kw.get('idioma_motor')))
        return pcm, 24000
    # Synthetic backend: preserve the real queue/cache and join deadlines,
    # while excluding Windows lowest-thread-priority delays under concurrent load.
    # Real-engine tests and production keep their native background priority.
    monkeypatch.setattr('juego.musica.baja_prioridad', lambda: None)
    monkeypatch.setattr(g, 'sintetizar', sintetizar)
    monkeypatch.setattr(vozgen, 'generador', g)
    yield p, g, llamadas, idioma, tmp_path
    R.cerrar(p)
    p.app._sonido_prueba = None
    g.detener()
    if g.hilo is not None:
        g.hilo.join(10)
    assert not g.activo()


def _esperar(req):
    req.hilo.join(15)
    assert req.fin and not req.hilo.is_alive()
    assert req.error is None


def _info_audio(ruta):
    with open(_ruta_prueba(ruta), "rb") as archivo:
        return sf.info(archivo)


def _lista(p):
    R.paso(p.app)
    s = p.app._risa_personaje
    assert set(s['solicitudes']) == {'corta', 'grupo'}
    for req in s['solicitudes'].values():
        _esperar(req)
        assert req.datos is not None
    return s


def test_sonidos_por_personaje_validan_metadata_y_no_migran_cache_nativa(entorno):
    p, g, llamadas, idioma, tmp = entorno
    pj = vozgen.Personaje('Jonathan', 'Mar', 'h', 'alex', 'Yónatan')
    legacy = (str(Path(pj.carpeta()) / 'a_1_1.ogg'), 'encarna', 'Hola, Yónatan.', 'a')
    g._guardar(legacy)
    antes = {n: _ruta_prueba(Path(n)).read_bytes() for n in (legacy[0], legacy[0] + '.txt')}
    f = S.frase(pj, 'alex_h', '¡Ja, ja, ja!', tipo='risa', estilo='corta')
    g._guardar(f)
    assert Path(f[0]).parent == tmp / 'generadas' / 'compartidos' / 'es'
    assert g._vale(f) and _info_audio(f[0]).duration <= 2.5
    for n, contenido in antes.items():
        assert _ruta_prueba(Path(n)).read_bytes() == contenido
    assert g._vale(legacy) and vozgen.VERSION == 1
    meta_path = Path(f[0] + '.json')
    meta = json.loads(_ruta_prueba(meta_path).read_text(encoding='utf-8'))
    assert meta['solicitud']['voz'] == 'alex_h'
    assert 'pronunciacion' not in meta['solicitud']  # Names not spoken here cannot duplicate the laugh.
    assert meta['sha256'] == hashlib.sha256(_ruta_prueba(Path(f[0])).read_bytes()).hexdigest()
    for roto in ({}, [], None, 1, 'broken metadata'):
        _ruta_prueba(meta_path).write_text(json.dumps(roto), encoding='utf-8')
        assert not g._vale(f) and S.leer(f) is None
    g._guardar(f)
    _ruta_prueba(Path(f[0])).write_bytes(b'incomplete ogg')
    assert not g._vale(f) and S.leer(f) is None


def test_cache_persistente_evitar_motor_y_reutilizar_tras_cambios(entorno, monkeypatch):
    p, g, llamadas, idioma, tmp = entorno
    pj = vozgen.Personaje('Jonathan', 'Mar', 'h', 'alex', 'Yónatan')
    f = S.frase(pj, 'encarna', 'Hola, Yónatan.', tipo='nombre')
    a = S.Peticion(f, lambda: True, lambda: True)
    _esperar(a)
    assert a.datos is not None and len(llamadas) == 1
    audio = _ruta_prueba(Path(f[0])).read_bytes()
    meta = _ruta_prueba(Path(f[0] + '.json')).read_bytes()
    monkeypatch.setattr(vozgen, 'disponible', lambda: pytest.fail('A valid cache must not probe/load the model'))
    nuevo_pj = vozgen.Personaje('Jonathan', 'Mar', 'h', 'alex', 'Yónatan')
    b = S.Peticion(S.frase(nuevo_pj, 'encarna', 'Hola, Yónatan.', tipo='nombre'), lambda: True, lambda: True)
    _esperar(b)
    assert b.datos is not None and len(llamadas) == 1
    assert _ruta_prueba(Path(f[0])).read_bytes() == audio and _ruta_prueba(Path(f[0] + '.json')).read_bytes() == meta
    assert S.frase(pj, 'alex_h', f[2], tipo='nombre')[0] != f[0]
    assert S.frase(pj, 'encarna', 'Hola, Jon.', tipo='nombre')[0] != f[0]
    pj.dicho = 'Jon'
    assert S.frase(pj, 'encarna', f[2], tipo='nombre')[0] == f[0]
    assert S.frase(pj, 'encarna', pj.texto('Hola, Dani.'), tipo='nombre')[0] != f[0]
    pj.dicho = 'Yónatan'
    idioma[0] = 'en'
    assert S.frase(pj, 'encarna', f[2], tipo='nombre')[0] != f[0]
    idioma[0] = 'es'
    assert S.frase(pj, 'encarna', f[2], tipo='nombre') == f


def test_interrupcion_no_publica_par_y_voz_cambiada_invalida(entorno):
    p, g, llamadas, idioma, tmp = entorno
    pj = vozgen.Personaje.de_jugador(p.j)
    f = S.frase(pj, 'dani_h', 'Ha, ha!', tipo='risa', estilo='grupo')
    pcm = np.full(24000, .1, dtype=np.float32)
    assert not S.guardar(f, pcm, 24000, lambda: False)
    assert not _ruta_prueba(Path(f[0])).exists() and not _ruta_prueba(Path(f[0] + '.json')).exists()
    assert not list(_ruta_prueba(Path(f[0]).parent).glob('*.tmp'))
    assert S.guardar(f, pcm, 24000) and S.vale(f)
    (_ruta_prueba(tmp / 'dani_h.safetensors')).write_bytes(b'changed actual voice')
    assert not S.vale(f)


def test_previews_repetidos_deduplican_y_no_hablan_tras_cerrar(entorno, monkeypatch):
    p, g, llamadas, idioma, tmp = entorno
    inicio, continuar = threading.Event(), threading.Event()
    real = g.sintetizar
    def lento(*a, **kw):
        inicio.set()
        assert continuar.wait(10)
        return real(*a, **kw)
    monkeypatch.setattr(g, 'sintetizar', lento)
    pj = vozgen.Personaje.de_jugador(p.j)
    valido = [True]
    assert vozgen.probar(p.app, 'encarna', 'Hola, Dani.', personaje=pj,
                        permitido=lambda: valido[0], tipo='nombre')
    req = p.app._sonido_prueba['peticion']
    assert inicio.wait(10)
    assert vozgen.probar(p.app, 'encarna', 'Hola, Dani.', personaje=pj,
                        permitido=lambda: valido[0], tipo='nombre')
    assert p.app._sonido_prueba['peticion'] is req
    valido[0] = False
    continuar.set()
    _esperar(req)
    antes = tuple(p.app.mez.canales)
    S.paso_prueba(p.app)
    assert p.app._sonido_prueba is None and tuple(p.app.mez.canales) == antes


def test_preview_tras_frase_actual_sin_esperar_historia_y_risa_no_la_adelanta(entorno, monkeypatch):
    p, g, llamadas, idioma, tmp = entorno
    empezo, seguir, risa_en_cola, muestra_en_cola = (threading.Event() for _ in range(4))
    real_sintetizar, real_pedir = g.sintetizar, g.pedir_dialogos
    def sintetizar(voz, texto, **kw):
        if texto.startswith('Primera'):
            empezo.set()
            assert seguir.wait(10)
        return real_sintetizar(voz, texto, **kw)
    def pedir(frases, *args, **kw):
        n = real_pedir(frases, *args, **kw)
        for f in frases:
            if len(f) == 5 and f[4]['tipo'] == 'risa':
                risa_en_cola.set()
            if f[2] == 'Nombre actual.':
                muestra_en_cola.set()
        return n
    monkeypatch.setattr(g, 'sintetizar', sintetizar)
    monkeypatch.setattr(g, 'pedir_dialogos', pedir)
    pj = vozgen.Personaje('Noa')
    misiones = [{'id': 'prioridad', 'pasos': [{'tipo': 'dialogo', 'lineas': [
        ['Encarna', 'Primera, Dani.'], ['Encarna', 'Segunda, Dani.'], ['Encarna', 'Tercera, Dani.']]}]}]
    assert g.pedir(pj, misiones) == 3 and empezo.wait(10)
    risa = S.Peticion(S.frase(pj, 'dani_h', 'Ha, ha!', tipo='risa'), lambda: True, lambda: True)
    assert risa_en_cola.wait(10)
    vieja_valida = [True]
    vieja = S.frase(pj, 'encarna', 'Muestra obsoleta.', tipo='nombre')
    assert g.pedir_dialogos([vieja], lambda: vieja_valida[0], idioma_motor='es') == 1
    vieja_valida[0] = False
    muestra = S.Peticion(S.frase(pj, 'encarna', 'Nombre actual.', tipo='nombre'), lambda: True, lambda: True)
    assert muestra_en_cola.wait(10)
    seguir.set()
    _esperar(muestra)
    _esperar(risa)
    g.hilo.join(15)
    assert not g.activo() and g.fallos == 0
    assert muestra.datos is not None and risa.datos is not None and not _ruta_prueba(Path(vieja[0])).exists()
    assert [t for _, t, _ in llamadas] == [
        'Primera, Noa.', 'Nombre actual.', 'Segunda, Noa.', 'Tercera, Noa.', 'Ha, ha!']


@pytest.mark.parametrize('personaje,genero,voz,esperada', [
    ('dani', 'h', 'dani', 'dani_h'), ('alex', 'm', 'dani', 'alex_m'),
    ('sam', 'h', 'dani', 'sam_h'), ('cris', 'm', 'dani', 'cris_m'),
    ('propio', 'm', 'sam', 'sam_m')])
def test_risa_utiliza_reparto_real_y_cap_de_cinco_segundos(entorno, personaje, genero, voz, esperada):
    p, g, llamadas, idioma, tmp = entorno
    p.j.personaje, p.j.genero, p.j.voz = personaje, genero, voz
    s = _lista(p)
    assert len(llamadas) == 2 and {v for v, _, _ in llamadas} == {esperada}
    assert all('[' not in t and '(' not in t for _, t, _ in llamadas)
    assert _info_audio(s['solicitudes']['corta'].frase[0]).duration <= 2.5
    assert _info_audio(s['solicitudes']['grupo'].frase[0]).duration <= 5
    assert s['canal'] is None  # Preparation never plays without a NEW defeat.


def test_grupo_un_canal_sin_reinicio_ni_cola_y_nuevo_evento_despues(entorno):
    p, g, llamadas, idioma, tmp = entorno
    s = _lista(p)
    a, b, c, d = (SimpleNamespace() for _ in range(4))
    assert R.enemigo_derrotado(p, a) and R.enemigo_derrotado(p, b)
    assert s['canal'] is None
    R.paso(p.app)
    canal = s['canal']
    assert canal is not None and not canal.fin and not canal.bucle
    assert canal.largo <= 5 * 44100 and canal.nombre == R.SONIDO
    assert not R.enemigo_derrotado(p, c)
    canal.parar()
    assert not canal.activo and not canal.fin
    assert not R.enemigo_derrotado(p, d)
    R.paso(p.app)
    assert s['canal'] is canal
    _renderizar(p.app.mez, 44100 * 6)
    assert canal.fin
    R.paso(p.app)
    assert s['canal'] is canal  # No delayed replay, even though the clip ended.
    assert not R.enemigo_derrotado(p, a) and not R.enemigo_derrotado(p, c)
    R.recuperado(a)  # A real recovery makes a later downing a new episode.
    assert R.enemigo_derrotado(p, a)
    R.paso(p.app)
    assert s['canal'] is not canal and not s['canal'].bucle
    assert s['canal'].largo <= 2.5 * 44100 and len(llamadas) == 2


def test_actor_idioma_opciones_y_audio_no_dependen_del_reloj_del_mundo(entorno):
    p, g, llamadas, idioma, tmp = entorno
    s = _lista(p)
    assert R.enemigo_derrotado(p, SimpleNamespace())
    R.paso(p.app)
    canal = s['canal']
    # The PCM channel progresses independently of a simulation-clock advance.
    antes = p.t
    _renderizar(p.app.mez, 44100 * 3)
    assert canal.fin and p.t == antes
    q = SimpleNamespace()
    assert R.enemigo_derrotado(p, q)
    p.j.nombre = 'Otro protagonista'
    R.paso(p.app)
    assert s['canal'] is canal and s['cuantos'] == 0
    for req in s['solicitudes'].values():
        _esperar(req)
    p.cfg['voces_grabadas'] = False
    R.paso(p.app)
    assert s['contexto'] is None and not R.enemigo_derrotado(p, SimpleNamespace())


def test_risa_cede_a_menu_dialogo_y_muestra_explicita_sin_soltar_latch(entorno):
    from juego.menus import Menu, Opcion, Dialogo
    p, g, llamadas, idioma, tmp = entorno
    s = _lista(p)
    for pantalla in (Menu(p.app, 'Pausa', [Opcion('Volver')]),
                     Dialogo(p.app, [('Narrador', 'Mensaje importante.')])):
        assert R.enemigo_derrotado(p, SimpleNamespace())
        R.paso(p.app)
        canal = s['canal']
        assert canal.activo
        p.app.abrir(pantalla)
        R.paso(p.app)
        assert canal.parando and not canal.fin and s['canal'] is canal
        assert not R.enemigo_derrotado(p, SimpleNamespace())
        _renderizar(p.app.mez, 44100)
        assert canal.fin
        p.app.cerrar(pantalla)
        R.paso(p.app)
        assert s['canal'] is canal  # Closing a menu does not replay the old reaction.
    assert R.enemigo_derrotado(p, SimpleNamespace())
    R.paso(p.app)
    canal = s['canal']
    pj = vozgen.Personaje.de_jugador(p.j)
    assert vozgen.probar(p.app, 'dani_h', 'Hola.', personaje=pj)
    req = p.app._sonido_prueba['peticion']
    R.paso(p.app)
    assert canal.parando and s['canal'] is canal
    _esperar(req)
    R.paso(p.app)
    assert p.app._canal_prueba_personaje is not None
    assert not R.enemigo_derrotado(p, SimpleNamespace())


def test_recinto_real_admite_reaccion_y_menu_vista_ajena_o_escena_terminada_no(entorno):
    from juego import combate_interiores as CI
    from juego.entidades import Persona
    from juego.menus import Menu, Opcion
    p, g, llamadas, idioma, tmp = entorno
    s = _lista(p)
    lugar = next(l for l in p.mundo.lugares.values() if l.tipo in ('bar', 'comida', 'tienda'))
    p.j.x, p.j.y = lugar.x, lugar.y
    q = Persona('enemigo', lugar.x, lugar.y, 'Enemigo del recinto')
    q.necesidades_lugar, q.necesidades_mapa = lugar.id, lugar.mapa
    p.personas.append(q)
    assert CI.abrir(p, lugar)
    escena = p.app.pila[-1]
    assert isinstance(escena, CI.Escena) and p._combate_interior is escena
    with escena.contexto():
        assert q in p.personas
        assert R.enemigo_derrotado(p, q)  # Qualified defeat event from the owning combat layer.
    R.paso(p.app)
    canal = s['canal']
    assert canal is not None and not canal.fin
    _renderizar(p.app.mez, 3 * 44100)
    assert canal.fin
    menu = Menu(p.app, 'Pausa', [Opcion('Volver')])
    p.app.abrir(menu)
    assert not R.enemigo_derrotado(p, SimpleNamespace())
    p.app.cerrar(menu)
    assert R.enemigo_derrotado(p, SimpleNamespace())
    p.app.abrir(menu)
    R.paso(p.app)  # A menu opened after the event also discards the batch.
    assert s['canal'] is canal
    p.app.cerrar(menu)
    vista = SimpleNamespace(_recinto_control=True, p=p, terminada=False)
    p.app.pila.append(vista)
    assert not R.enemigo_derrotado(p, SimpleNamespace())
    p.app.pila.pop()
    escena.terminada = True
    assert not R.enemigo_derrotado(p, SimpleNamespace())
    p.app.cerrar(escena)



def test_rutas_largas_guardan_validan_y_reproducen_cache_y_legado(entorno, monkeypatch):
    from io import BytesIO
    from juego import sintesis
    p, g, llamadas, idioma, tmp = entorno
    base = tmp / ('voces-' + 'a' * 90) / ('personajes-' + 'b' * 90)
    monkeypatch.setattr(vozgen, 'carpeta_generadas', lambda: str(base))
    pj = vozgen.Personaje('Noa', 'Mar')
    legado = (str(Path(pj.carpeta()) / 'historia_larga_1_1.ogg'), 'encarna', 'Hola, Noa.', 'historia_larga')
    compartida = S.frase(pj, 'dani_h', 'Ha, ha!', tipo='risa', estilo='grupo')
    assert len(legado[0]) > 260 and len(compartida[0]) > 260
    assert g._guardar(legado) is True and g._guardar(compartida) is True
    alias = S.frase(pj, 'encarna', 'Hola, Noa.', tipo='dialogo', legado=legado)
    assert S.vale(alias) and S.ruta_audio(alias) == legado[0]
    with pytest.raises(ValueError):
        S._archivo(alias, dict(S._metadata(alias), origen=os.path.relpath(tmp / 'outside.ogg', base)))
    assert not _ruta_prueba(Path(alias[0])).exists()  # A native recording is referenced, never copied.
    assert S.vale(compartida) and S.leer(compartida) is not None
    assert S.leer(alias) is not None and len(llamadas) == 2
    assert sintesis.duracion_audio(compartida[0]) == pytest.approx(5.0, abs=1 / 24000)
    assert sintesis.duracion_audio(legado[0]) == pytest.approx(6.0, abs=1 / 24000)
    # Bypass only the test-session sound-pack cache; exercise the real public decoder.
    leer = getattr(sintesis.leer_audio, 'original', sintesis.leer_audio)
    tramo = leer(Path(compartida[0]), mono=False, desde=.1, maximo=.25)
    assert len(tramo) == 11025 and np.isfinite(tramo).all() and np.max(np.abs(tramo)) > 1e-5
    memoria = BytesIO(_ruta_prueba(Path(compartida[0])).read_bytes())
    assert sintesis.duracion_audio(memoria) == pytest.approx(5.0, abs=1 / 24000)
    assert not memoria.closed
    memoria.seek(0)
    assert np.allclose(leer(memoria, mono=False, desde=.1, maximo=.25), tramo)
    assert not memoria.closed  # Existing caller-owned streams stay caller-owned.
    cancelada = S.frase(pj, 'dani_h', 'Cancelada.', tipo='dialogo')
    assert not S.guardar(cancelada, np.full(24000, .1, dtype=np.float32), 24000, lambda: False)
    assert not _ruta_prueba(Path(cancelada[0])).exists() and not _ruta_prueba(Path(cancelada[0] + '.json')).exists()
    assert not list(_ruta_prueba(base).rglob('*.tmp'))  # Writer/reader handles closed before cleanup/publication.
    _ruta_prueba(Path(compartida[0])).write_bytes(b'incomplete audio after commit')
    assert not S.vale(compartida) and S.leer(compartida) is None
    assert S.vale(alias)  # Corruption did not damage the separate native reference.



def test_transporte_windows_conserva_rutas_logicas_y_objetos_ajenos(monkeypatch):
    from io import BytesIO
    monkeypatch.setattr(rutas_audio, '_WINDOWS', True)
    pares = [
        (r'C:\cache\voz.ogg', '\\\\?\\C:\\cache\\voz.ogg'),
        (r'\\servidor\recurso\voz.ogg', '\\\\?\\UNC\\servidor\\recurso\\voz.ogg'),
    ]
    for logica, extendida in pares:
        assert rutas_audio.sistema(logica) == extendida
        assert rutas_audio.sistema(Path(logica)) == extendida
        assert rutas_audio.sistema(extendida) == extendida
        assert rutas_audio._logica(extendida) == logica
    relativo = 'voz.ogg'
    assert rutas_audio.sistema(relativo) == rutas_audio.sistema(os.path.abspath(relativo))
    nombre = br'C:\cache\voz.ogg'
    assert rutas_audio.sistema(nombre) == os.fsencode(pares[0][1])
    class RutaComoFrase:
        def __fspath__(self):
            return pares[0][0]
    assert rutas_audio.sistema(RutaComoFrase()) == pares[0][1]
    memoria = BytesIO(b'caller owned')
    assert rutas_audio.sistema(memoria) is memoria
    with rutas_audio.abrir(memoria, 'rb') as mismo:
        assert mismo is memoria and mismo.read() == b'caller owned'
    assert not memoria.closed
    grabacion = BytesIO()
    vozgen.escribir_ogg(grabacion, np.full(24000, .1, dtype=np.float32), 24000)
    assert not grabacion.closed
    grabacion.seek(0)
    with sf.SoundFile(grabacion) as archivo:
        assert (archivo.samplerate, archivo.frames, archivo.channels) == (24000, 24000, 1)
        assert (archivo.format, archivo.subtype) == ('OGG', 'VORBIS')
    assert not grabacion.closed
    monkeypatch.setattr(rutas_audio, '_WINDOWS', False)
    objeto = Path('voz.ogg')
    assert rutas_audio.sistema(objeto) is objeto
    assert rutas_audio.sistema(nombre) is nombre



@pytest.mark.parametrize('rotura', ['ausente', 'equivocada', 'truncada', 'no_ascii'])
def test_alias_legado_revalida_marca_original_y_repara_cache(entorno, rotura):
    p, g, llamadas, idioma, tmp = entorno
    pj = vozgen.Personaje('Noa')
    legado = (str(Path(pj.carpeta()) / 'marca_original_1_1.ogg'),
              'dani_h', '«Hola...»', 'marca_original')
    assert g._guardar(legado) is True
    f = S.frase(pj, 'dani_h', legado[2], tipo='dialogo', legado=legado)
    marca = g._marca(legado)
    assert f[2] == 'Hola.' and marca != g._marca(f)
    assert S._metadata(f)['marca_legada'] == marca
    assert S.vale(f) and S.ruta_audio(f) == legado[0]
    assert not _ruta_prueba(f[0]).exists() and len(llamadas) == 1
    equivalente = (str(Path(pj.carpeta()) / 'equivalente_1_1.ogg'), 'dani_h', f[2], 'equivalente')
    assert marca != g._marca(equivalente)
    assert g.ruta_generada(equivalente) == legado[0] and g._guardar(equivalente) is True
    assert not _ruta_prueba(equivalente[0]).exists() and len(llamadas) == 1
    audio = _ruta_prueba(legado[0]).read_bytes()
    marcador = _ruta_prueba(legado[0] + '.txt')
    assert marcador.read_text(encoding='ascii') == marca
    if rotura == 'ausente':
        marcador.unlink()
    elif rotura == 'no_ascii':
        marcador.write_bytes(b'\xff')
    else:
        marcador.write_text('0' * 12 if rotura == 'equivocada' else marca[:-1], encoding='ascii')
    assert not S.vale(f) and S.leer(f) is None
    assert g.ruta_generada(legado) is None
    req = S.Peticion(f, lambda: True, lambda: False)
    _esperar(req)
    assert req.datos is None and req.ruta is None and not req.generando
    assert len(llamadas) == 1 and not g.activo()
    assert _ruta_prueba(legado[0]).read_bytes() == audio
    if rotura == 'no_ascii':
        assert g._guardar(legado) is True  # Real generation repairs the marker and adopts the new complete audio.
        assert len(llamadas) == 2 and marcador.read_text(encoding='ascii') == marca
    else:
        marcador.write_text(marca, encoding='ascii')
    S.adoptar_legado(f)
    reparada = S.Peticion(f, lambda: True, lambda: False)
    _esperar(reparada)
    assert reparada.datos is not None and reparada.ruta == legado[0] and not reparada.generando
    assert S.vale(f) and len(llamadas) == (2 if rotura == 'no_ascii' else 1)
    assert not _ruta_prueba(f[0]).exists()


@pytest.mark.parametrize('marca_guardada', [None, 'z' * 12, '0' * 12])
def test_alias_rechaza_marca_metadata_invalida_y_readopta_original(entorno, marca_guardada):
    p, g, llamadas, idioma, tmp = entorno
    pj = vozgen.Personaje('Noa')
    legado = (str(Path(pj.carpeta()) / 'marca_metadata_1_1.ogg'),
              'dani_h', '«Hola...»', 'marca_metadata')
    assert g._guardar(legado) is True
    f = S.frase(pj, 'dani_h', legado[2], tipo='dialogo')
    meta = S._metadata(f)
    assert 'origen' in meta and meta['marca_legada'] == g._marca(legado)
    assert marca_guardada != meta['marca_legada']
    if marca_guardada is None:
        del meta['marca_legada']
    else:
        meta['marca_legada'] = marca_guardada
    _ruta_prueba(f[0] + '.json').write_text(json.dumps(meta), encoding='utf-8')
    assert not S.vale(f)
    req = S.Peticion(f, lambda: True, lambda: False)
    _esperar(req)
    assert req.datos is None and req.ruta is None and not req.generando
    con_original = S.frase(pj, 'dani_h', legado[2], tipo='dialogo', legado=legado)
    S.adoptar_legado(con_original)
    assert S._metadata(f)['marca_legada'] == g._marca(legado)
    reparada = S.Peticion(f, lambda: True, lambda: False)
    _esperar(reparada)
    assert reparada.datos is not None and reparada.ruta == legado[0]
    assert len(llamadas) == 1 and not g.activo() and not _ruta_prueba(f[0]).exists()


def test_audio_compartido_independiente_no_depende_de_marca_legada_ajena(entorno):
    p, g, llamadas, idioma, tmp = entorno
    pj = vozgen.Personaje('Noa')
    f = S.frase(pj, 'dani_h', 'Hola.', tipo='dialogo')
    assert g._guardar(f) is True
    assert 'origen' not in S._metadata(f) and 'marca_legada' not in S._metadata(f)
    assert _ruta_prueba(f[0]).is_file() and not _ruta_prueba(f[0] + '.txt').exists()
    audio = _ruta_prueba(f[0]).read_bytes()
    legado = (str(Path(pj.carpeta()) / 'ajena_1_1.ogg'), 'dani_h', 'Hola.', 'ajena')
    _ruta_prueba(Path(legado[0]).parent).mkdir(parents=True, exist_ok=True)
    _ruta_prueba(legado[0]).write_bytes(b'incompleto')
    _ruta_prueba(legado[0] + '.txt').write_text('marca equivocada', encoding='ascii')
    assert S.vale(f) and g.ruta_generada(legado) == f[0]
    assert g._guardar(legado) is True
    req = S.Peticion(f, lambda: True, lambda: False)
    _esperar(req)
    assert req.datos is not None and req.ruta == f[0] and not req.generando
    assert len(llamadas) == 1 and not g.activo()
    assert _ruta_prueba(f[0]).read_bytes() == audio
    assert _ruta_prueba(legado[0]).read_bytes() == b'incompleto'
    assert _ruta_prueba(legado[0] + '.txt').read_text(encoding='ascii') == 'marca equivocada'
