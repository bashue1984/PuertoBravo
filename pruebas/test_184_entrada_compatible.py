"""Modo compatible del teclado y el mando (1.8.4, foro 914): se pone solo tras un cierre al leer el teclado."""
import os

from juego import entrada_compatible as EC

GRAVE_BUCLE = r"""Windows fatal exception: access violation

Thread 0x0000180c (most recent call first):
  File "juego/app.py", line 407 in bucle
  File "main.py", line 62 in main
  File "main.py", line 67 in <module>
"""
GRAVE_OTRO = r"""Windows fatal exception: access violation

Thread 0x0000180c (most recent call first):
  File "juego/audio_al.py", line 90 in _hilo
"""


class Cfg(dict):
    guardado = 0

    def guardar(self):
        self.guardado += 1


def _sesion(tmp_path, texto):
    d = tmp_path / "2026-12-04_11-22-24_juego"
    d.mkdir()
    (d / "fallo_grave.log").write_text(texto, encoding="utf-8")
    return str(d)


def test_reconoce_el_cierre_al_leer_el_teclado(tmp_path):
    assert EC.fallo_al_leer(_sesion(tmp_path, GRAVE_BUCLE))


def test_no_confunde_otros_cierres(tmp_path):
    assert not EC.fallo_al_leer(_sesion(tmp_path, GRAVE_OTRO))
    assert not EC.fallo_al_leer(str(tmp_path / "no_existe"))


def test_automatico_se_pone_solo_y_se_queda(tmp_path, monkeypatch):
    ruta = _sesion(tmp_path, GRAVE_BUCLE)
    from juego import informe_fallo
    monkeypatch.setattr(informe_fallo, "ultimo_fallo", lambda: ("s", ruta))
    cfg = Cfg(entrada_compatible="auto", entrada_compatible_puesta=False)
    assert EC.decidir(cfg) == (True, True)
    assert cfg["entrada_compatible_puesta"] and cfg.guardado == 1
    monkeypatch.setattr(informe_fallo, "ultimo_fallo", lambda: None)
    assert EC.decidir(cfg) == (True, False)              # se queda puesto aunque ya no haya fallo


def test_si_y_no_mandan(monkeypatch):
    from juego import informe_fallo
    monkeypatch.setattr(informe_fallo, "ultimo_fallo", lambda: None)
    assert EC.decidir(Cfg(entrada_compatible="si", entrada_compatible_puesta=False)) == (True, False)
    assert EC.decidir(Cfg(entrada_compatible="no", entrada_compatible_puesta=True)) == (False, False)
    assert EC.decidir(Cfg(entrada_compatible="auto", entrada_compatible_puesta=False)) == (False, False)


def test_aplicar_pone_las_pistas(monkeypatch):
    from juego import informe_fallo
    monkeypatch.setattr(informe_fallo, "ultimo_fallo", lambda: None)
    for k in EC.PISTAS:
        monkeypatch.delenv(k, raising=False)
    EC.aplicar(Cfg(entrada_compatible="si", entrada_compatible_puesta=False, mando_ps_completo=True))
    assert all(os.environ.get(k) == v for k, v in EC.PISTAS.items())


def test_la_opcion_existe():
    from juego.config import POR_DEFECTO
    assert POR_DEFECTO["entrada_compatible"] == "auto"
    assert EC.aviso()


def test_los_mandos_de_playstation_sin_cable_piden_el_modo_completo(monkeypatch):
    """Por Bluetooth, sin estas pistas el botón del micrófono (el objetivo de la misión) no llega al juego."""
    from juego import informe_fallo
    monkeypatch.setattr(informe_fallo, "ultimo_fallo", lambda: None)
    for puesta, valor in ((True, "1"), (False, "0")):
        for k in EC.PISTAS_PS:
            monkeypatch.setenv(k, "x")
        EC.aplicar(Cfg(entrada_compatible="no", entrada_compatible_puesta=False, mando_ps_completo=puesta))
        assert [os.environ[k] for k in EC.PISTAS_PS] == [valor, valor]


def test_el_modo_completo_viene_puesto_y_se_cambia_en_opciones(robot):
    from juego import menus_extra
    app = robot.app
    assert app.cfg["mando_ps_completo"] is True
    menus_extra.opciones_mando(app)
    o = next(o for o in app.pila[-1].opciones if "PlayStation sin cable" in (o.texto() if callable(o.texto) else o.texto))
    o.ajuste(1)
    assert app.cfg["mando_ps_completo"] is False
    app.cerrar()
