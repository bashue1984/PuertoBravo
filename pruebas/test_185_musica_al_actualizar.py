"""PR 107 (1.8.5): la opción «Al actualizar, la música y la radio». Cada versión trae siempre su música y su radio de serie,
enteras. Con «las de la versión nueva» (de serie) sustituyen a las que tengas, como siempre. Con «las mías», lo que ya
tienes no se sobrescribe y solo se añade lo que te falte. Se prueba ejecutando el instalador de verdad."""
import pytest
from juego import actualizador as A, config
from pruebas.test_actualizador import _edicion_oficial

from pruebas.test_171_actualizar_servidor import EL_SERVIDOR_GUARDA, _arbol, _correr_instalador, _juego_con_servidor, _leer, _sin_programas_del_juego

pytestmark = pytest.mark.usefixtures("_edicion_oficial")


def _con_novedades(tmp_path):
    programa, nueva = _juego_con_servidor(tmp_path)
    _arbol(nueva, {"data/musica/menu/estreno.ogg": b"pieza nueva", "data/radio/nueva_emisora.mp3": b"emisora nueva"})
    return programa, nueva


def test_la_opcion_y_su_valor_de_serie():
    assert config.POR_DEFECTO["act_musica_radio"] == "nueva" and config.OPCIONES["act_musica_radio"] == ["nueva", "mias"]


def test_de_serie_la_musica_y_la_radio_de_la_version_sustituyen_a_las_tuyas(tmp_path):
    _sin_programas_del_juego()
    programa, nueva = _con_novedades(tmp_path)
    _correr_instalador(A.escribir_instalador(str(nueva), str(programa), pid=999999, version="99.0.0"), EL_SERVIDOR_GUARDA)
    assert A.leer_registro_instalador(A.ruta_registro_instalador(str(programa)))["bien"] is True
    assert _leer(programa, "data/musica/menu/tema.ogg") == b"musica v2" and _leer(programa, "data/radio/bravo.mp3") == b"radio v2"
    assert _leer(programa, "data/musica/menu/estreno.ogg") == b"pieza nueva" and _leer(programa, "data/radio/nueva_emisora.mp3") == b"emisora nueva"
    assert _leer(programa, "data/musica/menu/la_mia.ogg") == b"mi musica"            # lo que no trae la versión, nunca se borra


def test_con_las_mias_lo_tuyo_no_se_toca_y_lo_nuevo_llega(tmp_path):
    _sin_programas_del_juego()
    programa, nueva = _con_novedades(tmp_path)
    bat = A.escribir_instalador(str(nueva), str(programa), pid=999999, version="99.0.0", conservar_musica=True)
    texto = open(bat, encoding="utf-8").read()
    assert "PASO anadir_musica" in texto and "PASO anadir_radio" in texto and "/xc /xn /xo" in texto
    _correr_instalador(bat, EL_SERVIDOR_GUARDA)
    r = A.leer_registro_instalador(A.ruta_registro_instalador(str(programa)))
    assert r["bien"] is True and not r["error"]
    assert _leer(programa, "data/musica/menu/tema.ogg") == b"musica v1" and _leer(programa, "data/radio/bravo.mp3") == b"radio v1"
    assert _leer(programa, "data/musica/menu/estreno.ogg") == b"pieza nueva" and _leer(programa, "data/radio/nueva_emisora.mp3") == b"emisora nueva"
    assert _leer(programa, "data/musica/menu/la_mia.ogg") == b"mi musica"
    assert _leer(programa, "PuertoBravo.exe") == b"nuevo" and _leer(programa, "data/sonidos/por_defecto/paso.flac") == b"sonido v2"   # lo demás, como siempre


def test_el_menu_pasa_la_opcion_al_instalador(app, monkeypatch, tmp_path):
    """Descargar desde Opciones, Actualizaciones: el instalador recibe lo que diga la opción. La descarga, la extracción
    y la tarea en segundo plano se sustituyen: aquí solo cuenta lo que se le pasa al instalador."""
    import types
    from juego import actualizacion_preparada as P, menus_actualizar as MA
    pasado = []

    class _Tarea:
        def __init__(self, _app, _titulo, trabajo, _fin):
            self.cancelada, self.estado = False, ""
            trabajo(self)

        def decir(self, *_a, **_k):
            pass
    monkeypatch.setattr(MA, "Tarea", _Tarea)
    monkeypatch.setattr(app, "abrir", lambda *_a, **_k: None)
    monkeypatch.setattr(A, "carpeta_trabajo", lambda: str(tmp_path / "trabajo"))
    monkeypatch.setattr(A, "descargar", lambda info, **k: str(tmp_path / "v.zip"))
    monkeypatch.setattr(A, "extraer", lambda ruta, destino: destino)
    monkeypatch.setattr(A, "escribir_instalador", lambda nueva, **k: pasado.append(k.get("conservar_musica")) or "x.bat")
    monkeypatch.setattr(P, "recordar", lambda *a, **k: {"bat": "x.bat"})
    for valor in ("nueva", "mias"):
        app.cfg["act_musica_radio"] = valor
        app.act_lista = app.act_preparacion = app.act_tarea = None
        MA.descargar(app, types.SimpleNamespace(version="99.0.0", tamano=0))
        A.limpiar()  # Esta prueba aislada no ejecuta el instalador ficticio.
    assert pasado == [False, True]


@pytest.mark.parametrize("conservar", [False, True])
def test_actualizador_nativo_actualiza_originales_sin_tocar_player(tmp_path, conservar):
    _sin_programas_del_juego()
    programa, nueva = _con_novedades(tmp_path)
    personales = ("data/musica/menu/Player/tema.ogg", "data/radio/player/sub/notas.txt")
    _arbol(programa, {rel: b"personal intacto" for rel in personales})
    _arbol(nueva, {rel: b"personal entrante rechazado" for rel in personales})
    _correr_instalador(A.escribir_instalador(str(nueva), str(programa), pid=999999,
                                           version="99.0.0", conservar_musica=conservar), EL_SERVIDOR_GUARDA)
    assert A.leer_registro_instalador(A.ruta_registro_instalador(str(programa)))["bien"] is True
    for rel in personales:
        assert _leer(programa, rel) == b"personal intacto"
    assert _leer(programa, "data/musica/menu/tema.ogg") == (b"musica v1" if conservar else b"musica v2")
    assert _leer(programa, "data/radio/bravo.mp3") == (b"radio v1" if conservar else b"radio v2")
    assert _leer(programa, "data/radio/nueva_emisora.mp3") == b"emisora nueva"


@pytest.mark.parametrize("carpeta", ["data/musica/menu", "data/radio"])
@pytest.mark.parametrize("conservar", [False, True])
@pytest.mark.parametrize("forzar_fallo", [False, True])
def test_core_no_reemplaza_padre_de_player_por_un_archivo_y_recupera(tmp_path, carpeta, conservar, forzar_fallo):
    from pruebas.test_cheats_instalador import _bloquear
    _sin_programas_del_juego()
    programa, nueva = _con_novedades(tmp_path)
    privado = carpeta + "/PlAyEr/sub/privado.txt"
    _arbol(programa, {privado: b"personal intacto"})
    (nueva / carpeta).rename(tmp_path / "musica_apartada")
    (nueva / carpeta).write_bytes(b"un archivo no puede sustituir esa carpeta")
    bat = A.escribir_instalador(str(nueva), str(programa), pid=999999, version="99.0.0",
                               conservar_musica=conservar)
    kernel, handle = _bloquear(nueva / "EditorMods.exe", 0) if forzar_fallo else (None, None)
    try:
        _correr_instalador(bat, EL_SERVIDOR_GUARDA)
    finally:
        if kernel is not None:
            kernel.CloseHandle(handle)
    registro = A.leer_registro_instalador(A.ruta_registro_instalador(str(programa)))
    assert _leer(programa, privado) == b"personal intacto"
    # Robocopy omite el archivo que colisiona con una subcarpeta; si colisiona
    # con la raíz, falla. Una avería posterior también debe recuperar el núcleo.
    fallo = forzar_fallo or carpeta == "data/radio"
    assert registro["bien"] is (not fallo), registro
    assert _leer(programa, "PuertoBravo.exe") == (b"viejo" if fallo else b"nuevo")
    texto = open(A.ruta_registro_instalador(str(programa)), encoding="utf-8", errors="replace").read()
    assert ("RESULTADO restaurar" in texto) == fallo
