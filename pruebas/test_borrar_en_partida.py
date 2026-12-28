"""Borrar todas las ranuras sin abandonar la partida local."""
from pathlib import Path

import pygame
import pytest

from juego import i18n, menus_juego, menus_partidas as MP, recuperado, saved_games as SG
from pruebas.test_cheats import _borrado_archivo, _borrado_carpeta, _borrado_elegir
from pruebas.test_poblacion_prision import entrar_modulo


BORRAR = "Borrar todas las partidas guardadas"
SI = "Sí, borrar estas partidas y sus copias"


def _preparar(robot, monkeypatch, tmp_path, prision=False):
    p = entrar_modulo(robot)[0] if prision else robot.nueva_partida()
    data = _borrado_carpeta(monkeypatch, tmp_path)
    p.cfg["guardado_por_ranura"] = True
    assert MP.escribir_ranura(p, "3")
    p.j.dinero += 12
    assert MP.escribir_ranura(p, "3")
    return p, data


def _abrir(robot):
    robot.tecla(pygame.K_ESCAPE)
    _borrado_elegir(robot, "Guardar partida")
    ranuras = robot.app.pila[-1]
    _borrado_elegir(robot, BORRAR)
    assert robot.app.pila[-1].i == 0
    return ranuras


@pytest.mark.parametrize("prision", [True, False])
def test_borrar_y_guardar_una_sola_ranura_sin_perder_el_mundo(robot, monkeypatch, tmp_path, prision):
    p, data = _preparar(robot, monkeypatch, tmp_path, prision)
    intacto = _borrado_archivo(data / "otro" / "partida_3.json")
    for nombre in ("partida_auto.pbs", "partida_rapido.json", "partida_recuperado.pbs",
                   "anteriores/partida_recuperado.json", "vidas_anteriores/vida_01234567-89ab-4cde-8123-456789abcdef.pbs"):
        _borrado_archivo(data / "partidas" / nombre)
    partida, jugador, dinero, dia = p.id_partida, p.j, p.j.dinero, p.dia
    anterior = p.app.pila[-1]
    if prision:
        condena, xy = p.jus_preso(), anterior.xy
    ranuras = _abrir(robot)
    _borrado_elegir(robot, SI)
    assert p.app.pila[-1] is ranuras and p.app.partida is p and p.j is jugador
    assert p.id_partida == partida and p.ranura is None and (p.j.dinero, p.dia) == (dinero, dia)
    assert not [f for f in (data / "partidas").rglob("*") if f.is_file()]
    assert intacto.exists() and "Guarda a mano" in robot.dicho()
    assert ranuras.i == 0 and ranuras.opciones[0].texto.startswith("Ranura 1: vacía")
    MP.autoguardar(p)
    assert not SG.inventory()["files"]
    robot.tecla(pygame.K_RETURN)
    assert p.ranura == "1" and MP.leer_ranura("1")["jugador"]["dinero"] == dinero
    assert len(SG.inventory()["files"]) == 1
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is anterior
    if prision:
        assert p.jus_preso() is condena and anterior.xy == xy
    p.j.dinero += 1
    MP.autoguardar(p)
    assert MP.leer_ranura("1")["jugador"]["dinero"] == dinero + 1


def test_cancelar_y_confirmaciones_caducadas_no_borran(robot, monkeypatch, tmp_path):
    p, _ = _preparar(robot, monkeypatch, tmp_path)
    ranuras = _abrir(robot)
    confirmar = p.app.pila[-1].opciones[1].accion
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is ranuras
    confirmar()
    _borrado_elegir(robot, BORRAR)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is ranuras
    _borrado_elegir(robot, BORRAR)
    confirmar = p.app.pila[-1].opciones[1].accion
    with monkeypatch.context() as m:
        m.setattr(p.app, "enlace", object())
        confirmar()
    with monkeypatch.context() as m:
        m.setattr(p.app, "partida", None)
        confirmar()
    assert p.ranura == "3" and len(SG.inventory()["files"]) == 2
    p.j.dinero += 2
    MP.autoguardar(p)
    assert MP.leer_ranura("3")["jugador"]["dinero"] == p.j.dinero
    confirmar()
    assert MP.leer_ranura("3") and MP.leer_ranura("3", anterior=True)


def test_sin_guardado_automatico_hasta_que_funcione_f5(robot, monkeypatch, tmp_path):
    p, _ = _preparar(robot, monkeypatch, tmp_path)
    menus_juego.opciones(p.app)
    _borrado_elegir(robot, "Partidas guardadas")
    _borrado_elegir(robot, BORRAR)
    _borrado_elegir(robot, SI)
    for _ in range(5):
        if p.app.pila[-1] is p:
            break
        robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p and not SG.inventory()["files"]
    with monkeypatch.context() as m:
        def fallo(*args, **kwargs):
            raise OSError("disco lleno")
        m.setattr(MP.cifrado, "escribir_json", fallo)
        robot.tecla(pygame.K_F5)
        assert "No se pudo guardar" in p.app.voz.registro[-1] and p.ranura is None
    p.cfg["autoguardado_minutos"] = "10"
    p.sis.mundo_abierto._al_tiempo(0., 610.)
    assert not SG.inventory()["files"]
    p.cfg["guardado_emergencia_aparte"] = False
    assert MP.guardar_por_si_acaso(p) == "aparte"
    assert recuperado.leer() and MP.mas_reciente() is None
    robot.tecla(pygame.K_F5)
    assert MP.leer_ranura("1")["id_partida"] == p.id_partida and p.ranura == "1"
    assert "Partida guardada en la ranura 1." in robot.dicho()
    p.j.dinero += 1
    p.sis.mundo_abierto._al_tiempo(0., 610.)
    assert MP.leer_ranura("1")["jugador"]["dinero"] == p.j.dinero


@pytest.mark.parametrize("idioma,etiqueta,cancelar,confirmar,guardar,pausa", [
    ("en", "Erase all saved games", "No, keep saved games", "Yes, erase these saves and their copies",
     "Save manually", "Autosaving pauses"),
    ("zh", "删除所有存档", "否，保留存档", "是，删除这些存档及其副本", "手动保存", "自动保存将暂停"),
    ("vi", "Xóa tất cả trò chơi đã lưu", "Không, giữ lại trò chơi đã lưu", "Có, xóa các bản lưu này và bản sao của chúng",
     "Hãy lưu thủ công", "Tự động lưu sẽ tạm dừng"),
], ids=["en", "zh", "vi"])
def test_ayuda_y_aviso_traducidos(robot, monkeypatch, tmp_path, idioma, etiqueta, cancelar, confirmar, guardar, pausa):
    idiomas = Path(i18n.carpeta())
    p, _ = _preparar(robot, monkeypatch, tmp_path)
    anterior = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        monkeypatch.setattr(i18n, "carpeta", lambda cod=None: str(idiomas / (cod or "")))
        assert i18n.cargar(idioma) == idioma
        MP.menu_guardar(p)
        m = p.app.pila[-1]
        m.i = next(i for i, o in enumerate(m.opciones) if o.texto == etiqueta)
        robot.tecla(pygame.K_F1)
        assert guardar in robot.dicho()
        robot.tecla(pygame.K_RETURN)
        assert p.app.pila[-1].opciones[0].texto == cancelar
        assert pausa in robot.dicho()
        _borrado_elegir(robot, confirmar)
        assert guardar in p.app.voz.registro[-1] and p.app.pila[-1] is m
    finally:
        i18n.cargar(anterior)


def test_otros_protagonistas_no_reactivan_el_guardado_automatico(robot, monkeypatch, tmp_path):
    p, _ = _preparar(robot, monkeypatch, tmp_path)
    _abrir(robot)
    _borrado_elegir(robot, SI)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    otro, mensaje = p.vp_crear("alex", "m")
    assert otro, mensaje
    p.vp_cambiar_a(otro, guardar=False)
    nuevo = robot.p
    assert nuevo is not p and nuevo.id_partida == p.id_partida
    MP.autoguardar(nuevo)
    assert not SG.inventory()["files"]


@pytest.mark.parametrize("bloquear_actual", [True, False])
def test_fallo_parcial_solo_desvincula_si_borro_la_ranura_actual(robot, monkeypatch, tmp_path, bloquear_actual):
    p, _ = _preparar(robot, monkeypatch, tmp_path)
    bloqueado = Path(MP._archivo("3", anterior=not bloquear_actual))
    unlink = Path.unlink
    def fallar(path, *a, **k):
        if path == bloqueado:
            raise PermissionError("archivo ocupado")
        return unlink(path, *a, **k)
    _abrir(robot)
    with monkeypatch.context() as m:
        m.setattr(Path, "unlink", fallar)
        _borrado_elegir(robot, SI)
    assert bloqueado.exists() and "PermissionError" in robot.dicho()
    assert p.ranura == ("3" if bloquear_actual else None)
    p.j.dinero += 3
    MP.autoguardar(p)
    if bloquear_actual:
        assert MP.leer_ranura("3")["jugador"]["dinero"] == p.j.dinero
    else:
        assert MP.mas_reciente() is None
