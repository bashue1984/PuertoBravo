"""Cola nativa compartida, reparto real, caché íntegra y diálogo accesible."""
import copy
import hashlib
import json
import os
from pathlib import Path
import threading

import numpy as np
import pygame
import pytest
import soundfile as sf

from juego import i18n, vozgen, voces, voces_dialogo as V
from juego.menus import Dialogo
from pruebas.test_182_trucos import _partida


LINEAS = [('Marta', 'Hola, Dani. Buen trabajo.'), ('Dani', 'Gracias. He hecho trampas, jefe.')]
IDIOMA_NATIVO = vozgen.idioma
REPARTO_NATIVO = vozgen.reparto
CARPETA_VOCES_NATIVA = vozgen.carpeta_voces_motor


def _esperar(g):
    h = g.hilo
    if h is not None:
        h.join(10)
    assert not g.activo()


@pytest.fixture
def voces_locales(robot, monkeypatch, tmp_path):
    p = _partida(robot)
    p.cfg['voces_grabadas'] = p.cfg['voces_propias'] = True
    g = vozgen.Generador()
    rep = {'personajes': {nombre: 'voz_' + str(i) for i, nombre in enumerate(
               ['Marta', 'Chispas', 'La Rusa', 'Anselmo', 'Remedios', 'Carmela', 'Aurora'])},
           'protagonista': {f'{v}_{s}': f'{v}_{s}' for v in vozgen.VOCES_PROTA for s in 'hm'}}
    for voz in list(rep['personajes'].values()) + list(rep['protagonista'].values()):
        (tmp_path / (voz + '.safetensors')).write_bytes(b'fixture; nunca se carga como motor')
    monkeypatch.setattr(vozgen, 'generador', g)
    monkeypatch.setattr(vozgen, 'reparto', lambda: rep)
    monkeypatch.setattr(vozgen, 'idioma', lambda: i18n.actual())
    monkeypatch.setattr(vozgen, 'carpeta_voces_motor', lambda cod=None: str(tmp_path))
    monkeypatch.setattr(vozgen, 'carpeta_generadas', lambda: str(tmp_path / 'generadas'))
    monkeypatch.setattr(vozgen, 'disponible', lambda: True)
    # These cases exercise the real cache/worker/menus with an explicitly
    # controlled backend. The separate motor_real test below uses real Phonon.
    muestras = .4 * np.sin(np.arange(24000, dtype=np.float32) * (2 * np.pi * 220 / 24000))
    monkeypatch.setattr(g, 'sintetizar', lambda voz, texto, **kw: (muestras, 24000))
    # Test queue/cache semantics, not Windows lowest-priority I/O throughput.
    # Under parallel native work that scheduling alone can exceed the 10-second join.
    # Keep the real worker, cache/OGG writes and deadline; the motor_real case
    # and production retain their native background priority.
    monkeypatch.setattr('juego.musica.baja_prioridad', lambda: None)
    yield p, g, rep
    g.detener()
    _esperar(g)


@pytest.mark.parametrize('personaje,genero,voz', [
    ('dani', 'h', 'dani_h'), ('alex', 'm', 'alex_m'),
    ('sam', 'h', 'sam_h'), ('cris', 'm', 'cris_m'),
    ('propio', 'm', 'sam_m'),
])
def test_reparto_del_dador_y_protagonista_real_no_se_confunden(voces_locales, personaje, genero, voz):
    p, g, rep = voces_locales
    p.j.personaje, p.j.genero = personaje, genero
    p.j.voz = 'sam' if personaje == 'propio' else 'dani'  # schema nativo de personajes de serie
    p.j.nombre, p.j.apellido, p.j.nombre_dicho = 'Jonathan', 'Mar', 'Yónatan'
    frases = V.frases(p, 'entrega', LINEAS)
    assert frases[0][1] == rep['personajes']['Marta']
    assert frases[1][1] == voz and frases[1][1] != frases[0][1]
    assert frases[0][2] == 'Hola, Yónatan. Buen trabajo.'
    escena = V.crear(p, 'entrega', LINEAS)
    assert type(escena) is Dialogo and escena.lineas[1][0] == 'Jonathan'
    assert escena.lineas[0][1] == 'Hola, Jonathan. Buen trabajo.'
    assert not g.activo()                       # App(pruebas=True) nunca inicia generación oculta


def test_cache_vincula_texto_voz_idioma_y_solo_expone_archivo_completo(voces_locales, monkeypatch):
    p, g, rep = voces_locales
    inicial = V.frases(p, 'entrega', LINEAS)
    g._guardar(inicial[0])
    lista = V.preparar(p, 'entrega', LINEAS)
    assert lista[0] == inicial[0][0] and lista[1] is None
    assert sf.info(lista[0]).frames == 24000
    Path(inicial[0][0] + '.txt').write_text('marca equivocada', encoding='ascii')
    assert lista[0] is None
    g._guardar(inicial[0])
    Path(inicial[0][0]).write_bytes(b'incompleto')
    assert lista[0] is None
    g._guardar(inicial[0])
    diferente = V.frases(p, 'entrega', [('Marta', 'Otro texto.'), LINEAS[1]])
    assert diferente[0][0] != inicial[0][0]
    p.j.voz, p.j.personaje = 'sam', 'propio'
    assert V.frases(p, 'entrega', LINEAS)[1][0] != inicial[1][0]
    monkeypatch.setattr(i18n, 'actual', lambda: 'en')
    assert V.frases(p, 'entrega', LINEAS)[0][0] != inicial[0][0] and lista[0] is None
    assert not g.activo()


def test_dialogo_nativo_repite_audio_listo_y_conserva_lector_braille_y_cierre(voces_locales, robot, monkeypatch):
    p, g, _ = voces_locales
    finales, mostradas, llamadas = [], [], []
    real_sonar, mostrar = voces.sonar, p.app.voz.mostrar
    def sonar(app, ruta):
        llamadas.append(ruta)
        return real_sonar(app, ruta)             # decodificación, mezcla y canal nativos
    def mostrar_texto(texto):
        mostradas.append(texto)
        return mostrar(texto)
    monkeypatch.setattr(voces, 'sonar', sonar)
    monkeypatch.setattr(p.app.voz, 'mostrar', mostrar_texto)
    escena = V.crear(p, 'entrega', LINEAS, lambda: finales.append(True))
    p.app.abrir(escena)
    assert 'Hola, Dani.' in robot.dicho() and escena.canal is None and not llamadas
    for f in escena.voces.frases:
        g._guardar(f)
    robot.tecla(pygame.K_UP)
    assert escena.canal is not None and len(llamadas) == 1 and mostradas
    robot.tecla(pygame.K_RETURN)
    assert escena.i == 1 and escena.canal is not None and len(llamadas) == 2
    p.cfg['voces_grabadas'] = False
    robot.tecla(pygame.K_UP)
    assert escena.canal is None and len(llamadas) == 2 and 'He hecho trampas' in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    assert finales == [True] and p.app.pila[-1] is p


@pytest.mark.parametrize('limite', ['grabadas', 'generar', 'pruebas', 'idioma', 'sin_reparto', 'sin_motor'])
def test_permisos_y_ausencia_del_motor_solo_usan_texto(voces_locales, robot, monkeypatch, limite):
    p, g, _ = voces_locales
    monkeypatch.setattr(p.app, 'pruebas', False)
    if limite == 'grabadas':
        p.cfg['voces_grabadas'] = False
    elif limite == 'generar':
        p.cfg['voces_propias'] = False
    elif limite == 'pruebas':
        p.app.pruebas = True
    elif limite == 'idioma':
        monkeypatch.setattr(vozgen, 'idioma', lambda: None)
    elif limite == 'sin_reparto':
        monkeypatch.setattr(vozgen, 'reparto', lambda: {'personajes': {}, 'protagonista': {}})
    else:
        monkeypatch.setattr(vozgen, 'disponible', lambda: False)
        monkeypatch.setattr(vozgen, 'probando', lambda: False)
    cfg = copy.deepcopy(p.cfg.v)
    escena = V.crear(p, 'entrega', LINEAS)
    p.app.abrir(escena)
    assert not g.activo() and not g.cola_dialogos and escena.canal is None
    assert 'Hola, Dani.' in robot.dicho() and p.cfg.v == cfg


def test_cola_aditiva_preserva_historia_no_duplica_y_detiene_al_cambiar_opciones(voces_locales, monkeypatch):
    p, g, _ = voces_locales
    monkeypatch.setattr(p.app, 'pruebas', False)
    entra, soltar = threading.Event(), threading.Event()
    guardadas, guardar = [], g._guardar
    historia = (str(Path(vozgen.carpeta_generadas()) / 'historia.ogg'), 'voz_marta', 'La historia primero.', 'm01')
    def guardar_controlado(f, **kw):
        guardadas.append(f[2])
        if f == historia:
            entra.set()
            assert soltar.wait(5)
        return guardar(f, **kw)
    monkeypatch.setattr(g, '_guardar', guardar_controlado)
    monkeypatch.setattr(vozgen, 'pendientes', lambda *args: [historia])
    try:
        assert g.pedir(vozgen.Personaje.de_jugador(p.j), []) == 1
        assert entra.wait(5)
        hilo = g.hilo
        V.preparar(p, 'entrega', LINEAS)
        V.preparar(p, 'entrega', LINEAS)
        assert len(g.cola_dialogos) == 2 and g.hilo is hilo
        assert g.total == 1 and g.hechas == 0 and g.historia_activa()
        p.cfg['voces_propias'] = False
    finally:
        soltar.set()
        _esperar(g)
    assert guardadas == ['La historia primero.'] and g.hechas == 1 and g.hechas_dialogos == 0
    assert not g.cola_dialogos
    p.cfg['voces_propias'] = True
    V.preparar(p, 'entrega', LINEAS)
    _esperar(g)
    assert g.hechas == 1 and g.hechas_dialogos == 2 and not g.cola_dialogos
    assert all(V.preparar(p, 'entrega', LINEAS)[i] for i in range(2))


def test_solicitud_nativa_de_historia_no_sustituye_dialogos_pendientes(voces_locales, monkeypatch):
    p, g, _ = voces_locales
    monkeypatch.setattr(p.app, 'pruebas', False)
    # Hold only thread creation so both queues can be inspected deterministically;
    # the real shared worker drains them below.
    with monkeypatch.context() as patch:
        patch.setattr(g, '_arrancar', lambda: None)
        V.preparar(p, 'entrega', LINEAS)
        pendientes = list(g.cola_dialogos)
        historia = (str(Path(vozgen.carpeta_generadas()) / 'otra.ogg'), 'voz_marta', 'Dani, sigue.', 'm02')
        patch.setattr(vozgen, 'pendientes', lambda *args: [historia])
        assert g.pedir(vozgen.Personaje.de_jugador(p.j), []) == 1
        assert g.cola_dialogos == pendientes and g.cola == [historia]
    with g.cerrojo:
        g._arrancar()
    _esperar(g)
    assert g.hechas == 1 and g.hechas_dialogos == 2 and not g.cola_dialogos


def test_prueba_asincrona_revalida_sesion_y_permisos_antes_de_encolar(voces_locales, monkeypatch):
    p, g, _ = voces_locales
    monkeypatch.setattr(p.app, 'pruebas', False)
    callbacks = []
    monkeypatch.setattr(vozgen, 'disponible', lambda: False)
    monkeypatch.setattr(vozgen, 'probando', lambda: True)
    monkeypatch.setattr(vozgen, 'cuando_se_sepa', callbacks.append)
    V.preparar(p, 'entrega', LINEAS)
    assert len(callbacks) == 1 and not g.activo()
    p.cfg['voces_propias'] = False
    callbacks.pop()(True)
    assert not g.cola_dialogos and not g.activo()
    p.cfg['voces_propias'] = True
    V.preparar(p, 'entrega', LINEAS)
    monkeypatch.setattr(p.app, 'partida', None)
    callbacks.pop()(True)
    assert not g.cola_dialogos and not g.activo()


def test_frase_en_curso_no_se_encola_dos_veces(voces_locales, monkeypatch):
    p, g, _ = voces_locales
    monkeypatch.setattr(p.app, 'pruebas', False)
    entra, soltar = threading.Event(), threading.Event()
    originales, guardar = [], g._guardar
    def guardar_despacio(f, **kw):
        originales.append(f[0])
        if len(originales) == 1:
            entra.set()
            assert soltar.wait(5)
        return guardar(f, **kw)
    monkeypatch.setattr(g, '_guardar', guardar_despacio)
    try:
        V.preparar(p, 'entrega', LINEAS)
        assert entra.wait(5)
        hilo = g.hilo
        for _ in range(4):
            V.preparar(p, 'entrega', LINEAS)
        assert g.hilo is hilo and len(g.cola_dialogos) == 1
    finally:
        soltar.set()
        _esperar(g)
    assert len(originales) == len(set(originales)) == 2 and g.hechas_dialogos == 2


def test_cola_finita_y_cancelacion_nativa_descartan_solo_trabajo_pendiente(voces_locales, monkeypatch):
    p, g, _ = voces_locales
    monkeypatch.setattr(p.app, 'pruebas', False)
    monkeypatch.setattr(g, '_arrancar', lambda: None)
    muchas = [('Marta', f'Frase local {n}.') for n in range(80)]
    V.preparar(p, 'muchas', muchas)
    assert len(g.cola_dialogos) == 64
    V.preparar(p, 'muchas', muchas)
    assert len(g.cola_dialogos) == 64 and len({f[0] for f, _, _ in g.cola_dialogos}) == 64
    g.detener()
    assert not g.cola_dialogos and g.parar and not g.activo()


def test_fallo_del_generador_no_bloquea_dialogo_ni_reintenta_sin_limite(voces_locales, robot, monkeypatch):
    p, g, _ = voces_locales
    monkeypatch.setattr(p.app, 'pruebas', False)
    intentos = []
    def fallar(voz, texto, **kw):
        intentos.append(voz)
        raise RuntimeError('backend de prueba fallido')
    monkeypatch.setattr(g, 'sintetizar', fallar)
    muchas = [('Marta', f'Frase local {n}.') for n in range(8)]
    V.preparar(p, 'fallo', muchas)
    _esperar(g)
    assert len(intentos) == g.fallos == 5 and not g.cola_dialogos
    escena = V.crear(p, 'fallo', muchas)
    p.app.abrir(escena)
    assert escena.canal is None and 'Frase local 0.' in robot.dicho()
    assert not g.activo() and len(intentos) == 5


def test_reparto_comunitario_angela_preserva_identidad_y_cede_al_autor(voces_locales):
    p, g, rep = voces_locales
    lineas = [('Ángela', 'Buen trabajo.'), ('Dani', 'Gracias.')]
    f = V.frases(p, 'f02', lineas)
    assert f[0][1] == rep['personajes']['Aurora'] and f[0][1] != f[1][1]
    assert V.crear(p, 'f02', lineas).lineas[0][0] == 'Ángela'
    rep['personajes']['Ángela'] = rep['personajes']['Marta']
    assert V.frases(p, 'f02', lineas)[0][1] == rep['personajes']['Ángela']
    assert V.frases(p, 'f02', lineas)[0][0] != f[0][0]
    del rep['personajes']['Ángela']
    del rep['personajes']['Aurora']
    assert V.frases(p, 'f02', lineas)[0] is None and not g.activo()


@pytest.mark.parametrize('mision', ['m10', 'm18', 'm20', 'e03', 'v04', 's06', 't05', 'f02'])
def test_los_ocho_dadores_reales_conservan_su_reparto(voces_locales, mision):
    from juego import misiones_captura
    p, g, rep = voces_locales
    m = next(m for m in p.datos['misiones'] if m['id'] == mision)
    paso = next(i for i, fila in enumerate(m['pasos']) if fila['tipo'] == 'perseguir')
    clave, lineas = misiones_captura.dialogo(p, {'def': m, 'paso': paso}, {'lugar': m['lugar'], 'plazo': False})
    archivos = V.frases(p, clave, lineas)
    assert len(archivos) == 3 and all(archivos)
    assert archivos[0][1] == archivos[2][1] != archivos[1][1]
    assert V.crear(p, clave, lineas).lineas[0][0] == lineas[0][0]
    assert not g.activo()


def test_cambio_de_idioma_durante_sintesis_descarta_cache_y_cola_antiguas(voces_locales, monkeypatch):
    p, g, _ = voces_locales
    monkeypatch.setattr(p.app, 'pruebas', False)
    entra, soltar = threading.Event(), threading.Event()
    idioma, codigos = ['es'], []
    monkeypatch.setattr(i18n, 'actual', lambda: idioma[0])
    sintetizar = g.sintetizar
    def sintetizar_lento(voz, texto, **kw):
        codigos.append(kw['idioma_motor'])
        if len(codigos) == 1:
            entra.set()
            assert soltar.wait(5)
        return sintetizar(voz, texto, **kw)
    monkeypatch.setattr(g, 'sintetizar', sintetizar_lento)
    try:
        lista = V.preparar(p, 'entrega', LINEAS)
        assert entra.wait(5)
        idioma[0] = 'en'
    finally:
        soltar.set()
        _esperar(g)
    assert codigos == ['es'] and g.hechas_dialogos == 0 and not g.cola_dialogos
    assert all(not Path(f[0]).exists() for f in lista.frases)
    nueva = V.preparar(p, 'entrega', [('Marta', 'Good work.'), ('Dani', 'Thanks.')])
    _esperar(g)
    assert codigos == ['es', 'en', 'en'] and all(nueva[i] for i in range(2))


def test_motor_real_genera_dos_voces_cache_y_dialogo_nativo(robot, monkeypatch, tmp_path):
    """Real Phonon, native cast/cache/player; no synthetic backend or external TTS."""
    p = _partida(robot)
    monkeypatch.setattr(vozgen, '_estado', {'ok': None, 'motivo': ''})
    if not vozgen.disponible(esperar=True):
        pytest.skip('sin generador en esta copia: ' + vozgen.motivo())
    assert vozgen.idioma() == i18n.actual()
    p.j.personaje, p.j.voz, p.j.genero = 'propio', 'sam', 'm'
    p.j.nombre, p.j.apellido, p.j.nombre_dicho = 'Lía', '', ''
    p.cfg['voces_grabadas'] = p.cfg['voces_propias'] = True
    cfg = copy.deepcopy(p.cfg.v)
    g = vozgen.Generador()
    monkeypatch.setattr(vozgen, 'generador', g)
    monkeypatch.setattr(vozgen, 'carpeta_generadas', lambda: str(tmp_path / 'voz-real'))
    monkeypatch.setattr(p.app, 'pruebas', False)
    lineas = [('Marta', '¿Y cuándo has tenido tiempo de dejarlo tan mejorado?'),
              (vozgen.PROTA, 'He hecho trampas, jefe.'),
              ('Marta', 'Pues sigue haciendo trampas así. Es bueno para el negocio.')]
    try:
        lista = V.preparar(p, 'entrega-prueba-real', lineas)
        h = g.hilo
        assert h is not None
        h.join(240)
        assert not g.activo() and g.fallos == 0 and g.hechas_dialogos == 3
        assert lista.frases[0][1] != lista.frases[1][1]
        assert lista.frases[0][1] == vozgen.reparto()['personajes']['Marta']
        assert lista.frases[1][1] == vozgen.reparto()['protagonista']['sam_m']
        huellas = {}
        for i in range(3):
            ruta = lista[i]
            assert ruta and g._vale(lista.frases[i])
            audio, sr = sf.read(ruta, dtype='float32')
            assert sr == 24000 and .25 < len(audio) / sr < 30
            assert .1 < float(np.abs(audio).max()) <= 1.
            huellas[ruta] = hashlib.sha256(Path(ruta).read_bytes()).hexdigest()
        escena = V.crear(p, 'entrega-prueba-real', lineas)
        p.app.abrir(escena)
        assert escena.canal is not None and not g.activo()
        robot.tecla(pygame.K_RETURN)
        assert escena.canal is not None and escena.i == 1
        p.cfg['voces_grabadas'] = False
        robot.tecla(pygame.K_UP)
        assert escena.canal is None and 'He hecho trampas' in robot.dicho()
        p.cfg['voces_grabadas'] = True
        robot.tecla(pygame.K_RETURN)
        assert escena.i == 2 and escena.canal is not None
        robot.tecla(pygame.K_ESCAPE)
        assert p.cfg.v == cfg and p.app.pila[-1] is p
        assert all(hashlib.sha256(Path(r).read_bytes()).hexdigest() == h for r, h in huellas.items())
    finally:
        g.detener()
        if g.hilo is not None:
            g.hilo.join(30)
        assert not g.activo(), 'el único trabajador de voz debe terminar antes de salir'


@pytest.fixture
def voces_por_idioma(voces_locales, monkeypatch, tmp_path):
    """Native language preference/cast loading; only synthesis remains controlled."""
    p, g, reparto = voces_locales
    motor = tmp_path / 'motor-idiomas'
    motor.mkdir()
    repartos = {}
    for cod in ('es', 'en'):
        rep = {grupo: {nombre: voz + '_' + cod for nombre, voz in entradas.items()}
               for grupo, entradas in reparto.items()}
        repartos[cod] = rep
        carpeta = motor / ('voces' if cod == 'es' else 'voces_' + cod)
        carpeta.mkdir()
        for entradas in rep.values():
            for voz in entradas.values():
                (carpeta / (voz + '.safetensors')).write_bytes(b'fixture; backend controlado')
        (motor / ('reparto.json' if cod == 'es' else 'reparto_' + cod + '.json')).write_text(
            json.dumps(rep, ensure_ascii=False), encoding='utf-8')
    monkeypatch.setattr(vozgen, 'carpeta_motor', lambda: str(motor))
    monkeypatch.setattr(vozgen, 'idioma', IDIOMA_NATIVO)
    monkeypatch.setattr(vozgen, 'reparto', REPARTO_NATIVO)
    monkeypatch.setattr(vozgen, 'carpeta_voces_motor', CARPETA_VOCES_NATIVA)
    assert voces.eleccion() == p.cfg['voces_idioma']
    return p, g, repartos


@pytest.mark.parametrize('interfaz,elegido,hablado', [
    ('es', 'en', 'en'), ('ru', 'auto', 'en'), ('en', 'es', 'es'), ('es', 'pl', 'es'),
])
def test_idioma_grabado_nativo_traduce_antes_del_nombre_y_conserva_texto_visible(
        voces_por_idioma, monkeypatch, interfaz, elegido, hablado):
    p, g, repartos = voces_por_idioma
    monkeypatch.setattr(i18n, 'actual', lambda: interfaz)
    p.cfg['voces_idioma'] = elegido
    p.j.personaje, p.j.voz, p.j.genero = 'propio', 'sam', 'm'
    p.j.nombre, p.j.apellido, p.j.nombre_dicho = 'Jonathan', 'Mar', 'Yónatan'
    assert voces.eleccion() == elegido and vozgen.idioma() == hablado
    originales = ['Gracias, Dani. Esto lo has hecho tú.', 'He hecho trampas, jefe.']
    assert all(i18n.en_idioma(t, 'en') != t for t in originales)
    lineas = [('Marta', i18n.en_idioma(originales[0], interfaz)),
              (vozgen.PROTA, i18n.en_idioma(originales[1], interfaz))]
    pj = vozgen.Personaje.de_jugador(p.j)
    pronunciadas = [pj.texto(i18n.en_idioma(t, hablado)) for t in originales]
    assert 'Yónatan' in pronunciadas[0]
    voces_esperadas = [repartos[hablado]['personajes']['Marta'],
                       repartos[hablado]['protagonista']['sam_m']]
    sintetizadas, sintetizar = [], g.sintetizar
    def anotar(voz, texto, **kw):
        sintetizadas.append((voz, texto, kw['idioma_motor']))
        return sintetizar(voz, texto, **kw)
    monkeypatch.setattr(g, 'sintetizar', anotar)
    monkeypatch.setattr(p.app, 'pruebas', False)
    cfg = copy.deepcopy(p.cfg.v)
    escena = V.crear(p, 'idioma-elegido', lineas)
    _esperar(g)
    assert type(escena) is Dialogo and escena.lineas[1][0] == 'Jonathan'
    assert escena.lineas[1][1] == lineas[1][1] and 'Yónatan' not in escena.lineas[0][1]
    if interfaz != hablado:
        assert escena.lineas[1][1] != pronunciadas[1]
    assert sintetizadas == [(voz, texto, hablado) for voz, texto in zip(voces_esperadas, pronunciadas)]
    assert g.hechas_dialogos == 2 and all(escena.voces[i] for i in range(2))
    assert all(Path(f[0]).parent.name == hablado for f in escena.voces.frases)
    assert all(g._vale(f) for f in escena.voces.frases)
    repetida = V.preparar(p, 'idioma-elegido', lineas)
    assert all(repetida[i] == escena.voces[i] for i in range(2))
    assert not g.activo() and len(sintetizadas) == 2 and p.cfg.v == cfg


@pytest.mark.parametrize('nueva_eleccion,idioma_nuevo', [('es', 'es'), ('auto', 'en'), ('interfaz', 'en')])
def test_cambiar_idioma_o_preferencia_durante_sintesis_descarta_incluso_el_mismo_motor(
        voces_por_idioma, monkeypatch, nueva_eleccion, idioma_nuevo):
    p, g, _ = voces_por_idioma
    interfaz = ['ru']
    monkeypatch.setattr(i18n, 'actual', lambda: interfaz[0])
    monkeypatch.setattr(p.app, 'pruebas', False)
    p.cfg['voces_idioma'] = 'en'
    lineas = [('Marta', i18n.en_idioma('Gracias, Dani. Esto lo has hecho tú.', 'ru')),
              (vozgen.PROTA, i18n.en_idioma('He hecho trampas, jefe.', 'ru'))]
    entra, soltar = threading.Event(), threading.Event()
    codigos, sintetizar = [], g.sintetizar
    def lento(voz, texto, **kw):
        codigos.append(kw['idioma_motor'])
        if len(codigos) == 1:
            entra.set()
            assert soltar.wait(5)
        return sintetizar(voz, texto, **kw)
    monkeypatch.setattr(g, 'sintetizar', lento)
    try:
        anterior = V.preparar(p, 'preferencia-en-curso', lineas)
        assert entra.wait(5)
        if nueva_eleccion == 'interfaz':
            interfaz[0] = 'es'       # The explicitly selected English motor remains the same.
        else:
            p.cfg['voces_idioma'] = nueva_eleccion
        assert vozgen.idioma() == idioma_nuevo
        assert i18n.actual() == ('es' if nueva_eleccion == 'interfaz' else 'ru')
    finally:
        soltar.set()
        _esperar(g)
    assert codigos == ['en'] and g.hechas_dialogos == 0 and not g.cola_dialogos
    assert all(not Path(f[0]).exists() and not Path(f[0] + '.txt').exists() for f in anterior.frases)
    assert all(anterior[i] is None for i in range(2))
    nueva = V.preparar(p, 'preferencia-en-curso', lineas)
    _esperar(g)
    assert codigos == ['en', idioma_nuevo, idioma_nuevo] and g.hechas_dialogos == 2
    assert all(nueva[i] for i in range(2)) and all(anterior[i] is None for i in range(2))


def test_cache_lista_no_reproduce_preferencia_anterior_ni_sustituye_un_reparto_ausente(
        voces_por_idioma, monkeypatch):
    p, g, repartos = voces_por_idioma
    monkeypatch.setattr(i18n, 'actual', lambda: 'ru')
    p.cfg['voces_idioma'] = 'en'
    lineas = [('Marta', i18n.en_idioma('He hecho trampas, jefe.', 'ru'))]
    anterior = V.preparar(p, 'cache-idioma', lineas)
    g._guardar(anterior.frases[0], idioma_motor='en')
    assert anterior[0]
    p.cfg['voces_idioma'] = 'auto'   # Same actual English, but a different explicit preference.
    assert vozgen.idioma() == 'en' and anterior[0] is None
    actual = V.preparar(p, 'cache-idioma', lineas)
    assert actual[0] == anterior.frases[0][0] and not g.activo()
    sin_marta = copy.deepcopy(repartos['en'])
    del sin_marta['personajes']['Marta']
    (Path(vozgen.carpeta_motor()) / 'reparto_en.json').write_text(
        json.dumps(sin_marta), encoding='utf-8')
    assert V.frases(p, 'cache-idioma', lineas) == [None]
    p.cfg['voces_idioma'] = 'es'
    assert V.frases(p, 'cache-idioma', lineas)[0][1] == repartos['es']['personajes']['Marta']
    assert actual[0] is None and not g.activo()
