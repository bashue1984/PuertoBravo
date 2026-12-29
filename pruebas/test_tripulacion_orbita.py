"""Movimiento autónomo, puertas y sonido de los cuatro sectores."""
import json

import pygame

from juego import musica, musica_personal, sonidos_orbita
from pruebas.test_historica import partida
from pruebas.test_musica import _cancion
from pruebas.test_orbita import embarcar


def test_personal_caminar_entrar_salir_y_cambiar_de_sector(robot):
    p = partida(robot)
    s = embarcar(robot)
    t = s.tripulacion
    asientos = dict(t.posiciones())
    assert len(asientos) == 4 and asientos["Nara Vale"] == ("aduana", (0, 0), 0, 0)
    robot.frames(6, dt=.2)
    assert dict(t.posiciones())["Nara Vale"][1] == (1, 0)
    for _ in range(4):
        robot.tecla(pygame.K_PERIOD)
    robot.tecla(pygame.K_j)
    assert "Dentro de Radio de socorro" in robot.dicho()
    robot.tecla(pygame.K_x)
    previo = t.t
    robot.frames(20, dt=.2)
    assert t.t == previo
    robot.tecla(pygame.K_ESCAPE)
    for _ in range(3):
        robot.tecla(pygame.K_PERIOD)
    assert not dict(t.posiciones())["Nara Vale"][2]
    sectores, puertas = set(), set()
    for _ in range(len(t.ruta)):
        robot.tecla(pygame.K_PERIOD)
        estado = dict(t.posiciones())
        assert estado.keys() == asientos.keys()
        mapa, xy, dentro, _ = estado["Nara Vale"]
        assert s.mapas[mapa]["filas"][xy[1]][xy[0]] != "#"
        sectores.add(mapa)
        if dentro:
            puertas.add((mapa, dentro))
    assert sectores == set(s.mapas) and all((k, 5) in puertas for k in sectores)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    robot.app.pila[:] = [robot.p]
    s = embarcar(robot)
    assert dict(s.tripulacion.posiciones()) == estado
    robot.p.cfg["viajeros_epocas"] = False
    assert not list(s.tripulacion.posiciones())


def test_sonidos_de_meridiano_y_reserva_sin_archivo(robot, monkeypatch, tmp_path):
    p = partida(robot)
    for aviso in ("enlace", "rechazo", "suspension"):
        sonidos_orbita.sonar(p.app, aviso)
        assert len(p.app.mez.sonidos["meridiano_" + aviso]) > 1000
    monkeypatch.setattr(sonidos_orbita.rutas, "DATOS", str(tmp_path))
    sonidos_orbita.sonar(p.app, "ausente")
    assert "meridiano_ausente" not in p.app.mez.sonidos


def test_musica_personal_con_una_pista_local_y_prioridad_de_la_radio(robot, tmp_path, monkeypatch):
    p = partida(robot)
    for nombre in musica.AMBIENTES:
        carpeta = tmp_path / nombre
        carpeta.mkdir()
        (carpeta / "_originales.txt").write_text("x")
        _cancion(carpeta / "prueba.wav", .01)
    personal = tmp_path / "meridiano" / "player"
    inicial = musica.MusicaAmbiente(p.app.mez, str(tmp_path))
    try:
        inicial.esperar()
        assert personal.is_dir() and not list(personal.iterdir())
        assert "meridiano" not in inicial.listas
    finally:
        inicial.cancelar()
    assert musica_personal.es_personal("data/musica/meridiano/player/prueba.wav")
    _cancion(personal / "prueba.wav", .03)
    (personal / "invalida.mp3").write_bytes(b"")
    amb = musica.MusicaAmbiente(p.app.mez, str(tmp_path))
    try:
        amb.esperar()
        assert "meridiano" in amb.listas and len(amb.pistas["meridiano"]) == 1
        assert amb.cargar_ahora(amb.pistas["meridiano"][0][0])
        monkeypatch.setattr(p.app, "ambiente", amb)
        monkeypatch.setattr(p.app.radio, "sonando_ahora", lambda: False)
        p.app.cfg["musica_ambiente"] = True
        embarcar(robot)
        p.app._musica(.1)
        assert amb.actual == "meridiano"
        robot.tecla(pygame.K_x)
        p.app._musica(.1)
        assert amb.actual == "meridiano"
        monkeypatch.setattr(p.app.radio, "sonando_ahora", lambda: True)
        p.app._musica(.1)
        assert amb.actual is None
        monkeypatch.setattr(p.app.radio, "sonando_ahora", lambda: False)
        p.app.cfg["musica_ambiente"] = False
        p.app._musica(.1)
        assert amb.actual is None
    finally:
        amb.cancelar()
