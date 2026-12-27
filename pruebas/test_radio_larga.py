"""Fallo real de la 1.6.2: una grabación de una hora en «Mi música» colgaba el juego y el ordenador entero.

La radio cargaba la canción entera en memoria: unos 128 megas de pico por cada minuto de audio. Una hora eran más de
siete gigas. Ahora las canciones largas se leen y suenan por tramos de un minuto.
"""
from contextlib import nullcontext
from types import SimpleNamespace
import os
import tracemalloc

import numpy as np
import soundfile as sf

from juego import musica, sintesis
from juego.audio import SR, Mezclador
from juego.musica import Radio


def _grabar(ruta, minutos, hz=220.0, sr=48000):
    """Un archivo largo y pequeño en disco: un tono continuo, para poder comprobar que no hay cortes."""
    n = sr * 10
    with sf.SoundFile(ruta, "w", samplerate=sr, channels=2, format="OGG", subtype="VORBIS") as f:
        for k in range(int(minutos * 6)):
            t = (np.arange(n) + k * n) / sr
            bloque = np.stack([0.3 * np.sin(2 * np.pi * hz * t), 0.3 * np.sin(2 * np.pi * hz * t)], axis=1).astype(np.float32)
            for i in range(0, n, 24000):
                f.write(bloque[i:i + 24000])


def _radio(tmp_path, archivos):
    carpeta = str(tmp_path / "radio")
    os.makedirs(os.path.join(carpeta, "mi_musica"))
    for nombre, minutos in archivos:
        _grabar(os.path.join(carpeta, "mi_musica", nombre), minutos)
    m = Mezclador(dispositivo=False)
    r = Radio(m, carpeta)
    r.esperar()
    return m, r, next(k for k, e in enumerate(r.emisoras) if e["id"] == "usuario")


def _esperar_carga(r):
    for _ in range(1200):                                        # hasta un minuto: con el equipo cargado, decodificar un tramo tarda más
        if r._listo is not None or not r.pendiente:
            break
        r._cargador.join(0.05)
    r.actualizar(0.0)


def test_leer_solo_un_tramo_de_un_archivo(tmp_path):
    ruta = str(tmp_path / "tres.ogg")
    _grabar(ruta, 3)
    assert abs(sintesis.duracion_audio(ruta) - 180.0) < 0.5 and sintesis.duracion_audio(str(tmp_path / "no_existe.ogg")) == 0.0
    entero = sintesis.leer_audio(ruta, mono=False)
    assert abs(len(entero) / SR - 180.0) < 0.5
    tramo = sintesis.leer_audio(ruta, mono=False, desde=60.0, maximo=10.0)
    assert abs(len(tramo) / SR - 10.0) < 0.05 and tramo.ndim == 2
    assert np.allclose(tramo[2000:4000], entero[60 * SR + 2000:60 * SR + 4000], atol=0.02)          # es el mismo sonido
    assert len(sintesis.leer_audio(ruta, mono=True, desde=175.0, maximo=60.0)) / SR < 5.5          # pedir de más no falla
    assert sintesis.MAX_EFECTO == 60


def test_una_hora_de_radio_no_llena_la_memoria(tmp_path):
    m, r, usuario = _radio(tmp_path, [("una_hora.ogg", 62)])
    try:
        tracemalloc.start()
        texto = r.sintonizar(usuario)
        assert texto.startswith("Mi música: una hora")
        _esperar_carga(r)
        actual, pico = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        assert r.canal is not None and not r.canal.fin and r._larga is not None and r._larga["total"] == 62
        assert pico < 400 * 1048576, f"pico de {pico // 1048576} megas"            # antes: unos 8000
        assert actual < 120 * 1048576, f"quedan {actual // 1048576} megas"
        assert abs(len(m.sonidos[r._nombre_pista]) / SR - (musica.TROZO + musica.SOLAPE)) < 0.1      # en memoria, un minuto
        nivel = musica.nivel_musica(m.sonidos[r._nombre_pista][SR:-SR])
        assert abs(nivel - musica.NIVEL_RADIO) < 0.03                              # y al nivel de las demás canciones
        r.apagar()
        assert r._larga is None and r._prox is None
    finally:
        r.cancelar()
        m.cerrar()


def test_la_cancion_larga_suena_seguida_sin_cortes(tmp_path):
    m, r, usuario = _radio(tmp_path, [("siete.ogg", 7)])
    try:
        m.vols["maestro"], m.vols["musica"] = 1.0, 1.0
        r.sintonizar(usuario)
        _esperar_carga(r)
        assert r._larga["total"] == 7 and r._larga["trozo"] == 0
        paso = 2048
        dt = paso / SR
        oido, tramos = [], [0]
        for k in range(int(7.3 * 60 / dt)):
            if r.pendiente and r._listo is None:
                r._cargador.join(2)
            lector = getattr(r, "_lector", None)
            if r._leyendo and lector is not None:
                lector.join(2)
            r.actualizar(dt)
            bloque = m.render(paso)
            oido.append(float(np.sqrt(np.mean(bloque[:, 0].astype(np.float64) ** 2))))
            if r._larga is not None and r._larga["trozo"] != tramos[-1]:
                tramos.append(r._larga["trozo"])
            if len(tramos) > 7:
                break
        assert tramos[:8] == [0, 1, 2, 3, 4, 5, 6, 0], tramos                      # todos los tramos, en orden, y al acabar vuelve a empezar
        oido = np.array(oido[20:int(6.9 * 60 / dt)])                               # sin el arranque ni el final
        medio = float(np.median(oido))
        assert medio > 0.05
        assert oido.min() > 0.8 * medio and oido.max() < 1.2 * medio, (oido.min() / medio, oido.max() / medio)       # ni huecos ni golpes en las costuras
        m.actualizar()                                                             # el juego lo hace en cada fotograma
        assert len([c for c in m.canales if not c.fin]) <= 2                       # los tramos ya tocados no se quedan sonando
    finally:
        r.cancelar()
        m.cerrar()


def test_las_canciones_normales_siguen_como_siempre(tmp_path):
    m, r, usuario = _radio(tmp_path, [("a_corta.ogg", 1), ("b_larga.ogg", 6)])
    try:
        r.sintonizar(usuario)
        _esperar_carga(r)
        assert r._larga is None and abs(len(m.sonidos[r._nombre_pista]) / SR - 60.0) < 0.5      # la corta, entera
        texto = r.siguiente_pista()
        assert texto == "Mi música: b larga"
        _esperar_carga(r)
        assert r._larga is not None and r._larga["total"] == 6                     # la larga, por tramos
        texto = r.siguiente_pista()
        _esperar_carga(r)
        assert texto == "Mi música: a corta" and r._larga is None and r._prox is None
    finally:
        r.cancelar()
        m.cerrar()


# Solicitudes obsoletas: coordinación por eventos, sin pausas ni semillas aleatorias.
def _radio_lectores_controlados(tmp_path, monkeypatch):
    # El lector conserva el archivo abierto entre las muestras de una pista.
    def abrir(ruta):
        return nullcontext(SimpleNamespace(ruta=ruta, frames=SR * sintesis.duracion_audio(ruta), samplerate=SR))

    monkeypatch.setattr(sintesis, "audio_abierto", abrir)
    monkeypatch.setattr(sintesis, "leer_de", lambda f, **kw: sintesis.leer_audio(f.ruta, **kw))
    monkeypatch.setattr(musica, "EMISORAS", [{"id": "apagada", "nombre": "Apagada"},
                                             {"id": "usuario", "nombre": "Mi música"}])
    m = Mezclador(dispositivo=False)
    r = Radio(m, str(tmp_path / "radio_controlada"))
    r.esperar()
    return m, r


def _muestras_lector():
    return np.linspace(-0.1, 0.1, 1024, dtype=np.float32)


def _limpiar_lectores(r, hilos, eventos=()):
    for evento in eventos:
        evento.set()
    r.cancelar()
    for hilo in set(hilos):
        hilo.join(10)
        assert not hilo.is_alive(), "La prueba dejó un lector vivo"


def test_pedidos_rapidos_coalescen_la_lectura_sin_acumular_hilos(tmp_path, monkeypatch):
    import threading
    m, r = _radio_lectores_controlados(tmp_path, monkeypatch)
    dentro, soltar = threading.Event(), threading.Event()
    lock = threading.Lock()
    leidas, hilos = [], []
    activos = maximos = 0
    monkeypatch.setattr(sintesis, "duracion_audio", lambda ruta: 1.0)

    def leer(ruta, **kw):
        nonlocal activos, maximos
        with lock:
            leidas.append(ruta)
            hilos.append(threading.current_thread())
            activos += 1
            maximos = max(maximos, activos)
        try:
            if ruta == "primera":
                dentro.set()
                assert soltar.wait(10), "Faltó liberar la primera lectura"
            return _muestras_lector()
        finally:
            with lock:
                activos -= 1
    monkeypatch.setattr(sintesis, "leer_audio", leer)
    try:
        r._pedir("primera")
        assert dentro.wait(10)
        primera = hilos[0]
        r._pedir("intermedia")
        r._pedir("ultima")
        soltar.set()
        primera.join(10)
        assert not primera.is_alive()
        r.esperar()
        assert leidas == ["primera", "ultima"]
        assert maximos == 1
        assert r.sonando == "ultima" and not r.pendiente
        assert r.canal is not None and not r.canal.fin
    finally:
        _limpiar_lectores(r, hilos, (soltar,))
        m.cerrar()


def test_resultado_obsoleto_no_pisa_la_cancion_nueva_ya_cargada(tmp_path, monkeypatch):
    import threading
    m, r = _radio_lectores_controlados(tmp_path, monkeypatch)
    dentro = threading.Event()
    hilos, leidas = [], []
    monkeypatch.setattr(sintesis, "duracion_audio", lambda ruta: 1.0)

    def leer(ruta, **kw):
        hilos.append(threading.current_thread())
        leidas.append(ruta)
        if ruta == "vieja":
            dentro.set()
            r._pedir("nueva")
            nueva = r._cargador
            # Si arranca otro hilo, acaba primero: la vieja no debe pisar su resultado.
            # La carga coalescida conserva este mismo hilo: no se espera a sí misma.
            if nueva is not threading.current_thread():
                nueva.join(10)
                assert not nueva.is_alive()
        return _muestras_lector()
    monkeypatch.setattr(sintesis, "leer_audio", leer)
    try:
        r._pedir("vieja")
        assert dentro.wait(10)
        vieja = hilos[0]
        vieja.join(10)
        assert not vieja.is_alive()
        r.esperar()
        assert leidas == ["vieja", "nueva"]
        assert r.sonando == "nueva", "Un resultado obsoleto perdió la canción válida"
        assert not r.pendiente and r._listo is None
        assert r.canal is not None and not r.canal.fin
    finally:
        _limpiar_lectores(r, hilos)
        m.cerrar()


def test_cancelar_espera_tambien_al_cargador_obsoleto(tmp_path, monkeypatch):
    import threading
    m, r = _radio_lectores_controlados(tmp_path, monkeypatch)
    dentro, soltar = threading.Event(), threading.Event()
    aviso_join, cerrado = threading.Event(), threading.Event()
    hilos, errores = [], []
    cierre = None
    monkeypatch.setattr(sintesis, "duracion_audio", lambda ruta: 1.0)

    def leer(ruta, **kw):
        hilos.append(threading.current_thread())
        if ruta == "vieja":
            r._pedir("nueva")
            nueva = r._cargador
            if nueva is not threading.current_thread():
                nueva.join(10)
                assert not nueva.is_alive()
            dentro.set()
            assert soltar.wait(10)
        return _muestras_lector()
    monkeypatch.setattr(sintesis, "leer_audio", leer)
    try:
        r._pedir("vieja")
        assert dentro.wait(10)
        vieja = hilos[0]
        join_original = vieja.join

        def join_observado(*a, **kw):
            aviso_join.set()
            return join_original(*a, **kw)
        monkeypatch.setattr(vieja, "join", join_observado)

        def cancelar():
            try:
                r.cancelar()
            except BaseException as exc:
                errores.append(exc)
            finally:
                cerrado.set()
                aviso_join.set()
        cierre = threading.Thread(target=cancelar)
        cierre.start()
        assert aviso_join.wait(10)
        assert not cerrado.is_set(), "cancelar volvió dejando al lector obsoleto vivo"
        soltar.set()
        cierre.join(10)
        assert not cierre.is_alive() and not errores
        assert not vieja.is_alive() and cerrado.is_set()
        assert r._listo is None and r._prox is None and not r.pendiente
    finally:
        soltar.set()
        if cierre is not None:
            cierre.join(10)
            assert not cierre.is_alive()
        _limpiar_lectores(r, hilos)
        m.cerrar()


def test_cancelar_espera_al_lector_del_siguiente_tramo(tmp_path, monkeypatch):
    import threading
    m, r = _radio_lectores_controlados(tmp_path, monkeypatch)
    dentro, soltar = threading.Event(), threading.Event()
    aviso_join, cerrado = threading.Event(), threading.Event()
    hilos, errores = [], []
    cierre = None

    def leer(ruta, **kw):
        hilos.append(threading.current_thread())
        dentro.set()
        assert soltar.wait(10)
        return _muestras_lector()
    monkeypatch.setattr(sintesis, "leer_audio", leer)
    try:
        r._larga = {"ruta": "larga", "base": 0.0, "g": 1.0, "total": 3}
        r._pedir_trozo(1)
        assert dentro.wait(10)
        lector = r._lector
        join_original = lector.join

        def join_observado(*a, **kw):
            aviso_join.set()
            return join_original(*a, **kw)
        monkeypatch.setattr(lector, "join", join_observado)

        def cancelar():
            try:
                r.cancelar()
            except BaseException as exc:
                errores.append(exc)
            finally:
                cerrado.set()
                aviso_join.set()
        cierre = threading.Thread(target=cancelar)
        cierre.start()
        assert aviso_join.wait(10)
        assert not cerrado.is_set(), "cancelar no esperó al lector de tramos"
        soltar.set()
        cierre.join(10)
        assert not cierre.is_alive() and not errores
        assert not lector.is_alive() and not r._leyendo and r._prox is None
    finally:
        soltar.set()
        if cierre is not None:
            cierre.join(10)
            assert not cierre.is_alive()
        _limpiar_lectores(r, hilos)
        m.cerrar()


def test_apagar_corta_muestras_obsoletas_y_permite_volver_a_sintonizar(tmp_path, monkeypatch):
    import threading
    m, r = _radio_lectores_controlados(tmp_path, monkeypatch)
    dentro, soltar = threading.Event(), threading.Event()
    hilos, leidas = [], []
    monkeypatch.setattr(sintesis, "duracion_audio", lambda ruta: musica.LARGA + 60 if ruta == "larga" else 1.0)

    def leer(ruta, **kw):
        leidas.append((ruta, kw.get("maximo")))
        hilos.append(threading.current_thread())
        if ruta == "larga":
            dentro.set()
            assert soltar.wait(10)
        return _muestras_lector()
    monkeypatch.setattr(sintesis, "leer_audio", leer)
    try:
        r._pedir("larga")
        assert dentro.wait(10)
        primero = hilos[0]
        r.apagar()
        soltar.set()
        primero.join(10)
        assert not primero.is_alive()
        assert leidas == [("larga", 5.0)], "La petición apagada siguió leyendo muestras o el primer tramo"
        assert r._listo is None and not r.pendiente and r.canal is None
        r._pedir("corta")
        r.esperar()
        assert r.sonando == "corta" and r.canal is not None and not r.pendiente
    finally:
        _limpiar_lectores(r, hilos, (soltar,))
        m.cerrar()


def test_cancelar_es_terminal_y_repetible_sin_nuevas_lecturas(tmp_path, monkeypatch):
    m, r = _radio_lectores_controlados(tmp_path, monkeypatch)
    leidas = []
    monkeypatch.setattr(sintesis, "duracion_audio", lambda ruta: 1.0)
    monkeypatch.setattr(sintesis, "leer_audio", lambda ruta, **kw: leidas.append(ruta) or _muestras_lector())
    try:
        r.cancelar()
        r.cancelar()
        r._pedir("despues_del_cierre")
        r.esperar()
        assert leidas == [] and not r.pendiente and r._listo is None
        assert r.canal is None
    finally:
        r.cancelar()
        m.cerrar()


def test_fallo_de_lectura_no_bloquea_la_siguiente_cancion(tmp_path, monkeypatch):
    m, r = _radio_lectores_controlados(tmp_path, monkeypatch)
    monkeypatch.setattr(sintesis, "duracion_audio", lambda ruta: 1.0)

    def leer(ruta, **kw):
        if ruta == "rota":
            raise OSError("Archivo de prueba ilegible")
        return _muestras_lector()
    monkeypatch.setattr(sintesis, "leer_audio", leer)
    try:
        r._pedir("rota")
        r.esperar()
        assert not r.pendiente and r.canal is None
        r._pedir("valida")
        r.esperar()
        assert r.sonando == "valida" and not r.pendiente
        assert r.canal is not None and not r.canal.fin
    finally:
        r.cancelar()
        m.cerrar()


def test_cancelar_no_declara_drenado_un_lector_que_agota_el_plazo(tmp_path, monkeypatch):
    import threading
    import pytest
    m, r = _radio_lectores_controlados(tmp_path, monkeypatch)
    dentro, soltar = threading.Event(), threading.Event()
    hilos, plazos = [], []
    join_original = None

    def leer(ruta, **kw):
        hilos.append(threading.current_thread())
        dentro.set()
        assert soltar.wait(10)
        return _muestras_lector()
    monkeypatch.setattr(sintesis, "leer_audio", leer)
    try:
        r._larga = {"ruta": "larga", "base": 0.0, "g": 1.0, "total": 3}
        r._pedir_trozo(1)
        assert dentro.wait(10)
        lector = r._lector
        join_original = lector.join
        # Simula que join devuelve por su plazo, sin esperar diez segundos ni terminar el hilo.
        monkeypatch.setattr(lector, "join", lambda timeout=None: plazos.append(timeout))
        with pytest.raises(TimeoutError, match="lectores activos"):
            r.cancelar()
        assert lector.is_alive() and lector in r._trabajadores
        assert len(plazos) == 1 and 0 <= plazos[0] <= 10
        monkeypatch.setattr(lector, "join", join_original)
        soltar.set()
        r.cancelar()
        assert not lector.is_alive() and r._prox is None
    finally:
        soltar.set()
        if join_original is not None:
            monkeypatch.setattr(hilos[0], "join", join_original)
        _limpiar_lectores(r, hilos)
        m.cerrar()


def test_la_cancion_larga_se_abre_una_vez_y_su_volumen_no_se_vuelve_a_medir(tmp_path, monkeypatch):
    m, r, usuario = _radio(tmp_path, [("emisora entera.ogg", 6)])
    otra = None
    try:
        abiertos, medidas, de_verdad, medir = [], [], sintesis.audio_abierto, r._ganancia_larga
        monkeypatch.setattr(sintesis, "audio_abierto", lambda ruta: abiertos.append(ruta) or de_verdad(ruta))
        monkeypatch.setattr(r, "_pedir_trozo", lambda k: None)       # solo lo que hace falta para que empiece a sonar
        monkeypatch.setattr(r, "_ganancia_larga", lambda *a: medidas.append(1) or medir(*a))
        r.sintonizar(usuario)
        _esperar_carga(r)
        assert r.canal is not None and len(abiertos) == 1 and len(medidas) == 1
        g = r._larga["g"]
        r.apagar()                                                   # queda guardado para la próxima vez que se juegue
        otra = Radio(m, r.carpeta)
        otra.esperar()
        monkeypatch.setattr(otra, "_ganancia_larga", lambda *a: medidas.append(1) or medir(*a))
        otra.sintonizar(usuario)
        _esperar_carga(otra)
        assert otra.canal is not None and len(medidas) == 1 and otra._larga["g"] == g
    finally:
        if otra is not None:
            otra.cancelar()
        r.cancelar()
        m.cerrar()


def test_una_cancion_que_no_se_lee_se_dice(tmp_path):
    m, r, usuario = _radio(tmp_path, [("b_buena.ogg", 1)])
    try:
        with open(os.path.join(r.usuario, "a_falsa.mp3"), "wb") as f:
            f.write(b"esto no es musica" * 500)
        r.sintonizar(usuario)
        _esperar_carga(r)
        assert "No se puede leer «a falsa»" in r.aviso
        _esperar_carga(r)
        assert r.canal is not None and r.sonando.endswith("b_buena.ogg")        # y sigue con la buena
        os.remove(os.path.join(r.usuario, "b_buena.ogg"))
        r.pista_idx, r.aviso = 0, ""
        r.sintonizar(usuario)
        _esperar_carga(r)
        assert "ninguna canción de Mi música" in r.aviso and not r.pendiente    # sin buena, se dice y se para
    finally:
        r.cancelar()
        m.cerrar()
