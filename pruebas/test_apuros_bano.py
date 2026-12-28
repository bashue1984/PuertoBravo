"""Apuros en la calle, las grabaciones locales y la oferta del club."""
import wave

import pygame
import pytest

from ayudas import elegir, partida
from juego import charla, i18n, menus_adultos, rutas, sucesos_entorno
from juego.menus import Menu


def _calle(robot):
    p = partida(robot, dinero=5000)
    p.cfg["sucesos"] = True
    p.cfg["sucesos_campo"] = "nunca"
    p.cfg["adultos"] = False
    banco = next(l for l in p.mundo.lugares.values() if l.tipo == "banco")
    p.j.x, p.j.y = banco.x, banco.y
    p.reloj = 720
    p.cfg["sucesos_apagados"] = [s["id"] for s in p.datos["sucesos"] if s["id"] != "apuro_bano"]
    assert [s["id"] for s in p.sucesos_posibles()] == ["apuro_bano"]
    return p


@pytest.mark.parametrize("eleccion", ["Prestar tu abrigo", "Pedir que abran", None])
def test_suceso_normal_sin_contenido_adulto(robot, eleccion):
    p = _calle(robot)
    anterior = p.fijar_gps(100, 100, "Banco", callar=True)
    p.t_evento = 0
    p._eventos(0.1)
    ev = p.evento
    assert ev["tipo"] == "apuro_bano" and p.gps is ev["gps"]
    assert sucesos_entorno.familia(ev["suceso"]) == "calle"
    p.j.x, p.j.y = ev["xy"]
    p.j.x += 7
    p._eventos(0.1)
    assert ev["fase"] == "ir" and p.gps is ev["gps"]
    p.j.x -= 7
    robot.frames(2)
    assert ev["fase"] == "elegir" and p.gps is anterior
    dinero, prestigio = p.j.dinero, p.j.ciudadania
    antes = list(p.personas)
    if eleccion:
        accion = next(o.accion for o in robot.app.pila[-1].opciones if o.texto.startswith(eleccion))
        elegir(robot, eleccion)
        accion()  # un segundo Intro pendiente no debe repetir el encuentro
        assert p.j.ciudadania > prestigio
        nuevos = [q for q in p.personas if q not in antes and getattr(q, "ficha", None)]
        assert len(nuevos) == 1 and charla.ficha(nuevos[0])["edad"] >= 65
        assert nuevos[0].bloque is not None and nuevos[0].dist(*p.pos()) < 5
        assert p.j.stats["sucesos_entorno"] == 1
    else:
        robot.tecla(pygame.K_ESCAPE)
        assert p.j.ciudadania == prestigio
    assert p.j.dinero == dinero and not p.j.estrellas
    assert p.evento is None and p.gps is anterior and robot.app.pila[-1] is p
    if eleccion:
        assert p.persona_para_hablar() is nuevos[0]
        robot.tecla(pygame.K_j)
        assert isinstance(robot.app.pila[-1], Menu)


def test_suceso_apagado_servidor_y_tiempo_agotado(robot):
    p = _calle(robot)
    p.en_servidor = True
    try:
        assert not p.sucesos_posibles()
    finally:
        p.en_servidor = False
    p.t_evento = 0
    p._eventos(0.1)
    p.evento["t"] = 0.01
    p._eventos(1)
    assert p.evento is None and not p.j.estrellas
    p.cfg["sucesos_apagados"].append("apuro_bano")
    assert not p.sucesos_posibles()


def test_traduccion_de_datos_y_disfraz(robot, monkeypatch):
    p = _calle(robot)
    evento = next(s for s in p.datos["sucesos"] if s["id"] == "apuro_bano")
    rol = next(s for s in p.datos["fantasias"] if s["id"] == "rol_enfermeria")
    assert rol["articulo"] == "disfraces"
    idioma = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        assert i18n.tr(evento["nombre"]) == "Bathroom Shenanigans"
        assert i18n.tr(rol["nombre"]) == "The night nurse"
        for fila in evento["opciones"]:
            for k in ("texto", "ayuda", "dice"):
                assert i18n.tr(fila[k]) != fila[k]
    finally:
        i18n.cargar(idioma)


def test_compania_con_eleccion_y_consentimiento(robot, monkeypatch):
    p = partida(robot, dinero=5000)
    p.cfg["adultos"] = True
    robot.app.aplicar_adultos()
    menus_adultos.club(p, p.lugares["club_paraiso"])
    m = robot.app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if "Pagar por compañía" in o.texto)
    o = m.opciones[m.i]
    inicial = o.texto
    robot.tecla(pygame.K_RIGHT)
    assert inicial != o.texto and "izquierda" in o.ayuda.lower()
    assert "años" in o.texto
    dinero = p.j.dinero
    monkeypatch.setattr(p, "sin_consentimiento", lambda: True)
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == dinero
    monkeypatch.setattr(p, "sin_consentimiento", lambda: False)
    p.cfg["adultos"] = False
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == dinero
    p.cfg["adultos"] = True
    robot.tecla(pygame.K_RETURN)
    o.accion()
    assert p.j.stats["pagos"] == 1
    robot.saltar_dialogos()
    assert robot.app.pila[-1] is p


def test_efecto_personal_ausente_corrupto_y_valido(robot, tmp_path, monkeypatch):
    from juego.efectos_personales import preparar
    p = partida(robot)
    monkeypatch.setattr(rutas, "PACKS", str(tmp_path))
    archivo = tmp_path / "comunidad" / "player" / "apuro_suspiro.wav"
    archivo.parent.mkdir(parents=True)
    assert preparar(p.mez, "apuro_suspiro", "evento") == "evento"
    archivo.write_bytes(b"12345678")
    assert preparar(p.mez, "apuro_suspiro", "evento") == "evento"
    with wave.open(str(archivo), "wb") as f:
        f.setparams((1, 2, 22050, 0, "NONE", ""))
        f.writeframes(bytes(22050))
    nombre = preparar(p.mez, "apuro_suspiro", "evento")
    assert nombre != "evento" and nombre in p.mez.sonidos
    archivo.unlink()
    assert preparar(p.mez, "apuro_suspiro", "evento") == "evento"
