"""Bases ganadas en el mapa y acceso voluntario al juego vecino sin iniciar aplicaciones."""
import copy
from types import SimpleNamespace

import pygame
import pytest

from juego import frente_sonoro as frente, i18n, menus_lugar, reconquista, sedes_banda
from pruebas.ayudas.menus import elegir
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_185_sedes import _banda, _comprar


def _ciudad(robot):
    p = _banda(_partida(robot, sin_policia=True, vida_realista=False, guerra_calle=True))
    p.sis.sedes.colocar(forzar=True)
    base = next(l for l in p.mundo.lugares.values() if l.tipo == "base_rival")
    p.rec_banda(base.d["banda"]).update(fuerza=90, golpe=-100, fuera=-1, derrotas=0)
    return p, base


def _visitar(p, l):
    p.j.x, p.j.y = l.x, l.y
    p.sis.sedes.menu_lugar(p, l)
    return p.app.pila[-1]


def _tiene(menu, texto):
    return any(o.texto.startswith(texto) for o in menu.opciones)


def _recargar(robot, p):
    datos = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(datos)
    robot.saltar_dialogos()
    p = robot.p
    p.sis.sedes.colocar(forzar=True)
    return p


@pytest.mark.parametrize("desde_movil,variante", [(False, "arsenal"), (True, "vigias")])
def test_omitir_despiste_en_base_conserva_busqueda_y_objetivos(robot, monkeypatch, desde_movil, variante):
    p, base = _ciudad(robot)
    banda = base.d["banda"]
    p.cfg["sin_policia"] = False
    p.poner_busqueda(3)
    p.actualizar_policia(0)
    puntos = p.j.puntos_busqueda
    assert p.j.estrellas == 3 and "policía" in p.golpe_motivo(banda) and not p.empezar_golpe(banda)
    _poner(p, "omitir_despiste")
    assert not p.golpe_motivo(banda)
    azar = reconquista.random
    monkeypatch.setattr(reconquista, "random", SimpleNamespace(sample=azar.sample,
                        choice=lambda opciones: variante if variante in opciones else azar.choice(opciones)))
    if desde_movil:
        reconquista.menu_reconquista(p)
        elegir(robot, banda + ":")
        elegir(robot, "Dar un golpe a su escondite")
    else:
        p.j.x, p.j.y = base.x, base.y
        menus_lugar.lugar(p, base)
        elegir(robot, "Dar un golpe a la base")
    ms = p.mision
    assert ms["def"]["lugar"] == base.id and ms["def"]["variante"] == variante
    assert "Termina antes" in p.golpe_motivo(banda)
    assert p.j.estrellas == 3 and p.j.puntos_busqueda == puntos
    for i, paso in enumerate(ms["def"]["pasos"]):
        l = p.lugares[paso["lugar"]]
        p.j.x, p.j.y = l.x, l.y
        p.actualizar_mision(.01)
        assert p.mision is ms and ms["paso"] == i and not p.bp().get("bases_por_tomar")
        if paso["tipo"] == "eliminar":
            assert ms["enemigos"]
            for e in ms["enemigos"]:
                e.rendido = True
        else:
            assert paso["tipo"] == "recoger"
            p.recoger(ms["objeto"])
        p.actualizar_mision(.01)
    assert not p.mision and len(p.bp()["bases_por_tomar"]) == 1
    assert p.j.estrellas == 3 and p.j.puntos_busqueda == puntos
    assert "se ha escondido bien" in p.golpe_motivo(banda) and not p.empezar_golpe(banda)


def test_golpe_a_base_real_reserva_sin_ocupar_y_conserva_sitio(robot):
    p, base = _ciudad(robot)
    original, sitio = base.id, (base.x, base.y)
    assert not _tiene(_visitar(p, base), "Convertir esta base")
    elegir(robot, "Dar un golpe a la base")
    assert p.mision["def"]["lugar"] == original
    assert not p.bp().get("bases_por_tomar")
    p._completar_mision()
    robot.saltar_dialogos()
    assert not p.sis.sedes.lista() and len(p.bp()["bases_por_tomar"]) == 1
    p = _recargar(robot, p)
    l = p.lugares[original]
    assert l.tipo == "base_rival" and (l.x, l.y) == sitio
    _visitar(p, l)
    anterior = p.j.dinero
    op = elegir(robot, "Convertir esta base")
    op.accion()
    assert p.j.dinero == anterior
    assert not p.bp()["bases_por_tomar"] and len(p.sis.sedes.lista()) == 1
    x, = p.sis.sedes.lista()
    assert x["base_rival"] == original and x["mapa"] == p.mundo.id
    assert p.bp_mantenimiento() == p.sis.sedes.def_tipo("piso_franco")["mantenimiento"]
    assert original not in p.lugares and original not in p.mundo.lugares_todos
    assert _tiene(p.app.pila[-1], "Pasar lista")
    elegir(robot, "Designar esta sede")
    robot.tecla(pygame.K_ESCAPE)
    p = _recargar(robot, p)
    x, = p.sis.sedes.lista()
    nuevo = p.lugares[sedes_banda.PREFIJO + str(x["uid"])]
    assert nuevo.tipo == "sede_banda" and nuevo.nombre.startswith("Base militar.")
    assert (nuevo.x, nuevo.y) == sitio and original not in p.lugares
    assert p.sis.sedes.sede_de_lugar(nuevo) is x and x["militar"] is True
    assert _tiene(_visitar(p, nuevo), "Abrir Frente Sonoro")


@pytest.mark.parametrize("caso", ["abandono", "fallo", "sin_base"])
def test_no_se_adquiere_por_fracaso_ni_destino_aleatorio(robot, monkeypatch, caso):
    p, base = _ciudad(robot)
    if caso == "sin_base":
        monkeypatch.setattr(p.sis.sedes, "base_de", lambda banda: None)
    assert p.empezar_golpe(base.d["banda"])
    if caso == "sin_base":
        p._completar_mision()
    elif caso == "fallo":
        p.fallar_mision("Prueba")
    else:
        p.abandonar_mision()
    assert not p.sis.sedes.lista() and not p.bp().get("bases_por_tomar")
    assert p.lugares[base.id] is base


def _sede(p):
    _comprar(p)
    uid = p.sis.sedes.lista()[-1]["uid"]
    return p.lugares[sedes_banda.PREFIJO + str(uid)]


def test_designacion_exclusiva_revocable_y_solo_en_persona(robot):
    p, _ = _ciudad(robot)
    a, b = _sede(p), _sede(p)
    primera, segunda = p.sis.sedes.lista()
    assert not _tiene(_visitar(p, a), "Abrir Frente Sonoro")
    elegir(robot, "Designar esta sede")
    assert primera["militar"] and not segunda.get("militar")
    robot.tecla(pygame.K_ESCAPE)
    _visitar(p, b)
    elegir(robot, "Designar esta sede")
    assert segunda["militar"] and not primera.get("militar")
    assert "Base militar." in b.nombre and "Base militar." not in a.nombre
    elegir(robot, "Quitar la designación")
    assert not any(x.get("militar") for x in p.sis.sedes.lista())
    assert not _tiene(p.app.pila[-1], "Abrir Frente Sonoro")
    elegir(robot, "Designar esta sede")
    robot.tecla(pygame.K_ESCAPE)
    p.j.x, p.j.y = b.x + 100, b.y + 40
    p.sis.sedes.menu_lugar(p, b)
    assert not _tiene(p.app.pila[-1], "Abrir Frente Sonoro")
    robot.tecla(pygame.K_ESCAPE)
    p.app.enlace = object()
    assert not _tiene(_visitar(p, b), "Abrir Frente Sonoro")
    p.app.enlace = None


def test_disolver_suelta_la_base_pero_no_da_reembolso_por_ocuparla(robot):
    p, base = _ciudad(robot)
    s = p.sis.sedes
    assert s.ganar_base(s.ficha_base(base))
    _visitar(p, base)
    elegir(robot, "Convertir esta base")
    elegir(robot, "Designar esta sede")
    robot.tecla(pygame.K_ESCAPE)
    assert p.bp_devolucion() == 0 and len(s.lista()) == 1
    p.bp_disolver()
    s.colocar(forzar=True)
    assert not s.lista() and not p.bp().get("bases_por_tomar")
    assert p.lugares[base.id].tipo == "base_rival"


def test_frente_sonoro_en_ingles(monkeypatch):
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
    try:
        i18n.cargar()
        assert i18n.tr("Abrir Frente Sonoro") == "Open Frente Sonoro"
        assert i18n.tr("Designar esta sede como base militar") == "Designate this headquarters as a military base"
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "es")
        i18n.cargar()


@pytest.fixture
def vecino(monkeypatch, tmp_path):
    juego = tmp_path / "PuertoBravo cheats"
    juego.mkdir()
    carpeta = tmp_path / "FrenteSonoro"
    carpeta.mkdir()
    ruta = carpeta / "FrenteSonoro.exe"
    monkeypatch.setattr(frente.rutas, "base", lambda: str(juego))
    llamadas = []
    proceso = SimpleNamespace(estado=None, fallo=False)

    def poll():
        if proceso.fallo:
            raise OSError("sin proceso")
        return proceso.estado

    def abrir(args, *, cwd, shell):
        llamadas.append((args, cwd, shell))
        if proceso.fallo:
            raise OSError("no se puede abrir")
        return proceso

    proceso.poll = poll
    monkeypatch.setattr(frente, "subprocess", SimpleNamespace(Popen=abrir))
    return ruta, llamadas, proceso


def _base_militar(robot):
    p, _ = _ciudad(robot)
    l = _sede(p)
    menu = _visitar(p, l)
    elegir(robot, "Designar esta sede")
    return p, menu


@pytest.mark.parametrize("caso", ["ausente", "cancelar", "retirado", "sin_permiso", "otra_puerta", "conectado"])
def test_confirmacion_fija_y_cancelable(robot, vecino, caso):
    ruta, llamadas, proceso = vecino
    p, menu = _base_militar(robot)
    p.bp()["ejecutable"] = str(ruta.parent / "otro.exe")
    (ruta.parent / "otro.exe").touch()
    if caso != "ausente":
        ruta.touch()
    volumen = p.app.mez.vols["maestro"]
    elegir(robot, "Abrir Frente Sonoro")
    assert not llamadas
    if caso == "ausente":
        assert "No encuentro Frente Sonoro" in robot.dicho()
    else:
        assert str(ruta) in p.app.pila[-1].titulo
        if caso == "retirado":
            ruta.unlink()
        if caso == "sin_permiso":
            proceso.fallo = True
        if caso == "otra_puerta":
            p.j.x += 100
        if caso == "conectado":
            p.app.enlace = object()
        if caso == "cancelar":
            robot.tecla(pygame.K_RETURN)
        else:
            elegir(robot, "Sí, abrir Frente Sonoro")
        if caso == "conectado":
            p.app.enlace = None
    assert len(llamadas) == int(caso == "sin_permiso")
    assert p.app.pila[-1] is menu and p.app.mez.vols["maestro"] == volumen


@pytest.mark.parametrize("salida", [0, 1, "error"])
def test_espera_no_bloquea_no_avanza_y_restaura_mezcla(robot, vecino, salida):
    ruta, llamadas, proceso = vecino
    ruta.touch()
    p, menu = _base_militar(robot)
    app = p.app
    app.mez.vols["maestro"] = .37
    elegir(robot, "Abrir Frente Sonoro")
    op = elegir(robot, "Sí, abrir Frente Sonoro")
    op.accion()
    assert llamadas == [([str(ruta)], str(ruta.parent), False)]
    espera = app.pila[-1]
    assert isinstance(espera, frente.Espera)
    instante = (p.dia, p.reloj, p.pos())
    robot.tecla(pygame.K_ESCAPE)
    for _ in range(15):
        app.paso(.1)
    assert app.pila[-1] is espera and app.mez.vols["maestro"] == 0 and app.mez.mundo_pausado
    assert instante == (p.dia, p.reloj, p.pos())
    proceso.fallo, proceso.estado = salida == "error", salida
    app.paso(.1)
    assert app.pila[-1] is menu and app.mez.vols["maestro"] == .37
    assert app._frente_sonoro is None and espera not in app.pila
    robot.tecla(pygame.K_ESCAPE)
    assert app.pila[-1] is p and len(llamadas) == 1
