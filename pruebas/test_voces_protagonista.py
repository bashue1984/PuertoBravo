"""Existing dialogue, shared physical storage and real native generator acceptance."""
import hashlib
import json
import os
from pathlib import Path
import sys
import threading

import numpy as np
import pygame
import pytest
import soundfile as sf

from juego import sonidos_personaje as S, risa_personaje as R, voces, vozgen
from juego.menus import Dialogo
from pruebas.test_182_trucos import _partida
from pruebas.test_sonidos_personaje import entorno, _esperar, _limpiar_risa, _ruta_prueba


def test_misma_voz_y_texto_comparten_un_audio_con_accesos_por_personaje(entorno):
    p, g, llamadas, idioma, tmp = entorno
    pj = vozgen.Personaje('Dani', 'Roca')
    otro = vozgen.Personaje('Noa', 'Mar', dicho='Nóa')
    a = S.frase(pj, 'dani_h', 'Ha, ha!', tipo='risa', estilo='corta')
    b = S.frase(otro, 'dani_h', 'Ha, ha!', tipo='risa', estilo='corta')
    assert a[0] == b[0] and a[4]['acceso'] != b[4]['acceso']
    ra = S.Peticion(a, lambda: True, lambda: True)
    rb = S.Peticion(b, lambda: True, lambda: True)
    _esperar(ra)
    _esperar(rb)
    assert ra.ruta == rb.ruta and len(llamadas) == 1
    assert len(list((_ruta_prueba(tmp / 'generadas')).rglob('*.ogg'))) == 1
    for f in (a, b):
        ref = Path(f[4]['acceso'])
        datos = json.loads(_ruta_prueba(ref).read_text(encoding='utf-8'))
        assert Path(S._ruta_real(ref.parent / datos['cache'])) == Path(S._ruta_real(f[0] + '.json'))
        assert not list(_ruta_prueba(ref.parent).glob('*.ogg'))  # No mutable copies or hardlinks.
    for tipo in ('nombre', 'muestra', 'dialogo'):
        assert S.frase(otro, 'dani_h', 'Hello.', tipo=tipo)[0] == S.frase(pj, 'dani_h', 'Hello.')[0]


def test_legado_valido_reutilizado_sin_copiar_y_futuros_nombres_no_regeneran(entorno):
    p, g, llamadas, idioma, tmp = entorno
    pj = vozgen.Personaje('Dani')
    legado = (str(Path(pj.carpeta()) / 'historia_1_1.ogg'), 'dani_h', 'Hola.', 'historia')
    g._guardar(legado)
    contenido = _ruta_prueba(Path(legado[0])).read_bytes()
    otro = vozgen.Personaje('Noa')
    f = S.frase(otro, 'dani_h', 'Hola.', tipo='dialogo')
    req = S.Peticion(f, lambda: True, lambda: True)
    _esperar(req)
    assert req.ruta == legado[0] and not _ruta_prueba(Path(f[0])).exists() and len(llamadas) == 1
    futuro = (str(Path(otro.carpeta()) / 'otra_1_1.ogg'), 'dani_h', 'Hola.', 'otra')
    assert g._vale(futuro) and g._guardar(futuro) is True
    assert not _ruta_prueba(Path(futuro[0])).exists() and _ruta_prueba(Path(legado[0])).read_bytes() == contenido
    equivocado = S.frase(otro, 'alex_h', 'Distinto.', tipo='dialogo', legado=legado)
    S.adoptar_legado(equivocado)
    assert not S.vale(equivocado)


def test_dialogo_nativo_rellena_solo_protagonista_y_reutiliza_otra_identidad(entorno, monkeypatch):
    p, g, llamadas, idioma, tmp = entorno
    monkeypatch.setattr(voces, 'buscar', lambda *a: None)
    lineas = [(vozgen.PROTA, 'He hecho trampas, jefe.'), ('Desconocido', 'Sin reparto.')]
    grabadas = voces.de_dialogo('faltante', 0, lineas, p.j, p=p)
    _esperar(grabadas[0].peticion)
    assert grabadas[0] and grabadas[1] is None and len(llamadas) == 1
    ruta = os.fspath(grabadas[0])
    escena = Dialogo(p.app, lineas, voces=[*grabadas])  # Native full-story concatenation preserves laziness.
    p.app.abrir(escena)
    assert escena.canal is not None
    p.app.cerrar(escena)
    p.j.personaje, p.j.nombre, p.j.nombre_dicho = 'propio', 'Noa', 'Nóa'
    segunda = voces.de_dialogo('otra', 1, lineas, p.j, p=p)
    _esperar(segunda[0].peticion)
    assert os.fspath(segunda[0]) == ruta and len(llamadas) == 1
    assert not grabadas[0]  # Old actor context cannot speak later.
    nombres = [(vozgen.PROTA, 'Soy Dani.')]
    tercera = voces.de_dialogo('nombres', 0, nombres, p.j, p=p)
    _esperar(tercera[0].peticion)
    assert 'Nóa' in llamadas[-1][1] and os.fspath(tercera[0]) != ruta


def test_grabacion_existente_gana_y_reparto_ausente_no_se_inventa(entorno, monkeypatch):
    p, g, llamadas, idioma, tmp = entorno
    lineas = [(vozgen.PROTA, 'Hola.')]
    monkeypatch.setattr(voces, 'buscar', lambda *a: 'existing-original.ogg')
    monkeypatch.setattr(voces, 'idioma_de_ruta', lambda *a: 'es')
    assert voces.de_dialogo('original', 0, lineas, p.j, p=p) == ['existing-original.ogg']
    assert not llamadas
    monkeypatch.setattr(voces, 'buscar', lambda *a: None)
    monkeypatch.setattr(vozgen, 'reparto', lambda: {'protagonista': {}})
    assert voces.de_dialogo('sinvoz', 0, lineas, p.j, p=p) is None and not llamadas


def test_dialogo_comunidad_reutiliza_contenido_y_referencia_vieja_corrupta_se_repara(entorno):
    from juego import voces_dialogo as V
    p, g, llamadas, idioma, tmp = entorno
    primera = V.preparar(p, 'primera', [(vozgen.PROTA, 'Hola.')])
    g.hilo.join(15)
    assert not g.activo() and primera[0]
    ruta = primera[0]
    p.j.personaje, p.j.nombre = 'propio', 'Noa'
    segunda = V.preparar(p, 'otra-escena', [(vozgen.PROTA, 'Hola.')])
    assert segunda[0] == ruta and len(llamadas) == 1
    assert not _ruta_prueba(Path(segunda.frases[0][0])).exists()
    f = S.frase(vozgen.Personaje.de_jugador(p.j), 'dani_h', 'Hola.', tipo='dialogo')
    assert S.vale(f) and not _ruta_prueba(Path(f[0])).exists()
    _ruta_prueba(Path(ruta)).write_bytes(b'legacy replaced with unrelated or partial bytes')
    assert not S.vale(f) and segunda[0] is None
    reparada = S.Peticion(f, lambda: True, lambda: True)
    _esperar(reparada)
    assert reparada.datos is not None and reparada.ruta == f[0] and len(llamadas) == 2
    assert segunda[0] == f[0]


def test_dialogo_comunidad_descarta_actor_editado_durante_generacion(entorno, monkeypatch):
    from juego import voces_dialogo as V
    p, g, llamadas, idioma, tmp = entorno
    entro, seguir = threading.Event(), threading.Event()
    original = g.sintetizar
    def lento(*args, **kw):
        entro.set()
        assert seguir.wait(15)
        return original(*args, **kw)
    monkeypatch.setattr(g, 'sintetizar', lento)
    try:
        lista = V.preparar(p, 'actor-pendiente', [(vozgen.PROTA, 'Hola.')])
        assert entro.wait(10)
        p.j.nombre = 'Otra identidad'
        seguir.set()
        g.hilo.join(15)
        assert not g.activo() and lista[0] is None
        assert not _ruta_prueba(Path(lista.frases[0][0])).exists()
    finally:
        seguir.set()


def test_cache_compartida_sin_pesos_instalados_sigue_sonando(entorno, monkeypatch):
    from juego import voces_dialogo as V
    p, g, llamadas, idioma, tmp = entorno
    f = S.frase(vozgen.Personaje.de_jugador(p.j), 'dani_h', 'Hola.', tipo='dialogo')
    g._guardar(f)
    (_ruta_prueba(tmp / 'dani_h.safetensors')).unlink()
    monkeypatch.setattr(vozgen, 'disponible', lambda: pytest.fail('Cached speech must not load TTS'))
    req = S.Peticion(f, lambda: True, lambda: True)
    _esperar(req)
    assert req.datos is not None and len(llamadas) == 1
    dialogo = V.preparar(p, 'sin-pesos', [(vozgen.PROTA, 'Hola.')])
    assert dialogo[0] == f[0] and len(llamadas) == 1


def test_nombre_dicho_por_npc_reutiliza_compartida_sin_otra_copia_nativa(entorno, monkeypatch):
    p, g, llamadas, idioma, tmp = entorno
    monkeypatch.setattr(voces, 'buscar', lambda *a: None)
    p.j.personaje, p.j.nombre = 'propio', 'Noa'
    pj = vozgen.Personaje.de_jugador(p.j)
    f = S.frase(pj, 'encarna', pj.texto('Hola, Dani.'), tipo='nombre')
    g._guardar(f)
    lineas = [('Encarna', 'Hola, Dani.')]
    grabadas = voces.de_dialogo('otra-mision', 0, lineas, p.j)
    assert grabadas == [f[0]] and len(llamadas) == 1
    assert not (_ruta_prueba(Path(pj.carpeta()) / 'otra-mision_1_1.ogg')).exists()


def test_explicacion_nativa_conserva_voces_pendientes_y_arriba_repite_audio(entorno, monkeypatch, robot):
    p, g, llamadas, idioma, tmp = entorno
    monkeypatch.setattr(voces, 'buscar', lambda *a: None)
    entro, seguir = threading.Event(), threading.Event()
    original = g.sintetizar
    def lento(voz, texto, **kw):
        if 'trampas' in texto:
            entro.set()
            assert seguir.wait(15)
        return original(voz, texto, **kw)
    monkeypatch.setattr(g, 'sintetizar', lento)
    m = {'id': 'prueba-explicacion-voces', 'pasos': [
        {'tipo': 'dialogo', 'lineas': [(vozgen.PROTA, 'He hecho trampas, jefe.')]}]}
    try:
        assert p.voces_activas() and p.explicacion(m)
        escena = p.app.pila[-1]
        assert isinstance(escena, Dialogo) and entro.wait(10)
        assert escena.voces is not None and not escena.voces[0] and escena.canal is None
        seguir.set()
        req = escena.voces[0].peticion
        _esperar(req)
        assert g.fallos == 0, (g.fallos, req.error)
        assert escena.voces[0].permitido()  # Native dialogue must preserve its owning actor/context.
        assert req.datos is not None and req.ruta is not None  # A completed worker is not proof of usable audio.
        _ruta_prueba(Path(os.fspath(escena.voces[0]))).write_bytes(b'replaced after the validated decode')
        assert not S.vale(escena.voces[0].peticion.frase)
        robot.tecla(pygame.K_UP)
        assert escena.i == 0 and escena.canal is not None  # Plays the validated buffer, never replaced disk bytes.
        robot.tecla(pygame.K_RETURN)
        assert m['id'] in p.completadas and p.app.pila[-1] is p
    finally:
        seguir.set()


def test_motor_real_risas_y_frase_compartida_entre_personajes(robot, monkeypatch, tmp_path):
    """Actual Phonon/OGG/playback; audible naturalness requires separate listening."""
    p = _partida(robot)
    _limpiar_risa(p)
    monkeypatch.setattr(vozgen, '_estado', {'ok': None, 'motivo': ''})
    if not vozgen.disponible(esperar=True):
        if getattr(sys, 'frozen', False):
            pytest.fail('El ejecutable debe incluir el generador: ' + vozgen.motivo())
        pytest.skip('sin generador en esta copia: ' + vozgen.motivo())
    g = vozgen.Generador()
    monkeypatch.setattr(vozgen, 'generador', g)
    monkeypatch.setattr(vozgen, 'carpeta_generadas', lambda: str(tmp_path / 'voz-real-compartida'))
    monkeypatch.setattr(p.app, 'pruebas', False)
    p.cfg['voces_grabadas'] = p.cfg['voces_propias'] = True
    p.j.personaje, p.j.voz, p.j.genero = 'dani', 'dani', 'h'
    p.app.con_foco = True
    llamadas, original = [], g.sintetizar
    def contar(*args, **kw):
        llamadas.append((args, kw))
        return original(*args, **kw)  # Count the real native engine; do not substitute it.
    monkeypatch.setattr(g, 'sintetizar', contar)
    pendientes, vigente = [], [True]
    try:
        R.paso(p.app)
        estado = p.app._risa_personaje
        pendientes += list(estado['solicitudes'].values())
        pj = vozgen.Personaje.de_jugador(p.j)
        voz = vozgen.reparto()['protagonista']['dani_h']
        texto = pj.texto(vozgen.texto_en_idioma('He hecho trampas, jefe.'))
        f = S.frase(pj, voz, texto, tipo='dialogo')
        pendientes.append(S.Peticion(f, lambda: vigente[0], lambda: vigente[0]))
        for req in pendientes:
            req.hilo.join(240)
            assert req.fin and req.error is None and req.datos is not None
            assert S.vale(req.frase)
            with open(_ruta_prueba(req.ruta), "rb") as archivo:
                pcm, sr = sf.read(archivo, dtype='float32')
            assert np.isfinite(pcm).all() and float(np.max(np.abs(pcm))) > 1e-5
            assert .08 <= len(pcm) / sr <= req.frase[4]['maximo'] + 1 / sr
        assert len(llamadas) == 3
        huellas = {r.ruta: hashlib.sha256(_ruta_prueba(Path(r.ruta)).read_bytes()).hexdigest() for r in pendientes}
        otro = vozgen.Personaje('Noa', 'Mar', 'h', 'dani', 'Nóa')
        for req in list(pendientes):
            anterior = req.frase
            nuevo = S.frase(otro, voz, anterior[2], tipo=anterior[4]['tipo'], estilo=anterior[4]['estilo'])
            assert nuevo[0] == anterior[0]
            copiada = S.Peticion(nuevo, lambda: vigente[0], lambda: vigente[0])
            pendientes.append(copiada)
            copiada.hilo.join(30)
            assert copiada.fin and copiada.datos is not None and copiada.ruta == req.ruta
        assert len(llamadas) == 3
        assert all(hashlib.sha256(_ruta_prueba(Path(r)).read_bytes()).hexdigest() == h for r, h in huellas.items())
        nombrada = S.frase(otro, voz, otro.texto('Soy Dani.'), tipo='nombre')
        assert nombrada[0] != S.frase(pj, voz, pj.texto('Soy Dani.'), tipo='nombre')[0]
        canal = voces.sonar(p.app, pendientes[0].ruta)
        assert canal is not None and not canal.bucle
    finally:
        vigente[0] = False
        pendientes += list(getattr(p.app, '_risa_personaje', {}).get('solicitudes', {}).values())
        R.cerrar(p)
        g.detener()
        if g.hilo is not None:
            g.hilo.join(240)
        for req in pendientes:
            req.hilo.join(30)
        assert not g.activo() and all(not r.hilo.is_alive() for r in pendientes)
