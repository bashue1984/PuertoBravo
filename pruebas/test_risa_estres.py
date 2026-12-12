"""Native laugh playback relieves stress once; synthetic PCM is not voice-quality evidence."""
from types import SimpleNamespace

import pygame
import pytest

from juego import mente as MN, risa_personaje as R, sonidos_personaje as S, vozgen
from pruebas.test_sonidos_personaje import entorno, _lista, _esperar, _renderizar  # noqa: F401
from pruebas.test_voz_acciones import tecla
from pruebas.test_182_trucos import _poner


def listo(entorno):
    p = entorno[0]
    p.cfg["estres"] = "fuerte"
    s = _lista(p)
    p.mv()["estres"] = 90.
    return p, s


def esperado(antes, veces=1):
    return max(0., antes - veces * MN.AJE("terapia_alivio"))


def test_h_alivia_solo_al_sonar_y_no_repite_durante_reproduccion_o_fundido(entorno):
    p, s = listo(entorno)
    p.mv()["secuelas"]["insomnio"] = p.dia + 3
    anterior = dict(p.mv()["secuelas"]), p.j.salud, p.j.dinero
    tecla(p, pygame.K_h)
    canal = s["canal"]
    assert canal is not None and canal.activo
    assert p.mv()["estres"] == pytest.approx(esperado(90))
    for _ in range(3):
        tecla(p, pygame.K_h)
        R.paso(p.app)
    assert s["canal"] is canal and p.mv()["estres"] == pytest.approx(esperado(90))
    canal.parar()
    tecla(p, pygame.K_h)
    assert p.mv()["estres"] == pytest.approx(esperado(90))
    _renderizar(p.app.mez, 6 * 44100)
    assert canal.fin
    R.paso(p.app)
    assert p.mv()["estres"] == pytest.approx(esperado(90))
    tecla(p, pygame.K_h)
    assert s["canal"] is not canal
    assert p.mv()["estres"] == pytest.approx(esperado(90, 2))
    assert (dict(p.mv()["secuelas"]), p.j.salud, p.j.dinero) == anterior


def test_grupo_de_bajas_alivia_por_una_risa_no_por_cada_enemigo(entorno):
    p, s = listo(entorno)
    for _ in range(5):
        assert R.enemigo_derrotado(p, SimpleNamespace())
    assert p.mv()["estres"] == 90 and s["canal"] is None
    R.paso(p.app)
    assert s["canal"].activo and s["canal"].largo <= 5 * 44100
    assert p.mv()["estres"] == pytest.approx(esperado(90))
    assert not R.enemigo_derrotado(p, SimpleNamespace())
    assert p.mv()["estres"] == pytest.approx(esperado(90))


def test_menu_de_vehiculo_alivia_al_ejecutar_no_al_crear_opciones(entorno):
    p, s = listo(entorno)
    veh = object()
    p.j.veh = veh
    try:
        ops = R.opciones_menu(p, lambda: None, veh)
        assert p.mv()["estres"] == 90
        ops[0].accion()
        assert s["canal"].activo and p.mv()["estres"] == pytest.approx(esperado(90))
    finally:
        p.j.veh = None


def test_risa_sin_datos_no_alivia_ni_se_reproduce_al_llegar_cache(entorno):
    p, s = listo(entorno)
    req = s["solicitudes"]["corta"]
    datos, req.datos = req.datos, None
    assert not R.accion(p, "risa")
    assert p.mv()["estres"] == 90 and s["canal"] is None
    req.datos = datos
    R.paso(p.app)
    assert p.mv()["estres"] == 90 and s["canal"] is None


@pytest.mark.parametrize("rechazo", ["sin_canal", "terminado", "otro_cuerpo"])
def test_reproductor_rechazado_o_cuerpo_reemplazado_no_recibe_alivio(entorno, monkeypatch, rechazo):
    p, s = listo(entorno)
    real = p.app.mez.sonar
    original = p.j
    def sonar(*a, **kw):
        if rechazo == "sin_canal":
            return None
        canal = real(*a, **kw)
        if rechazo == "terminado":
            canal.fin = True
        else:
            from juego.entidades import Jugador
            p.j = Jugador()
            p.mv()["estres"] = 80.
        return canal
    monkeypatch.setattr(p.app.mez, "sonar", sonar)
    try:
        R.accion(p, "risa")
        assert original.mente["estres"] == 90
        if rechazo == "otro_cuerpo":
            assert p.mv()["estres"] == 80
    finally:
        p.j = original


def test_grito_y_muestra_de_risa_no_son_risa_del_jugador(entorno):
    p, s = listo(entorno)
    assert R.accion(p, "grito")
    _esperar(s["grito"])
    _renderizar(p.app.mez, 6 * 44100)
    assert R.accion(p, "grito")
    assert p.mv()["estres"] == 90
    _renderizar(p.app.mez, 6 * 44100)
    assert S.probar(p.app, "dani_h", "Ha, ha!", personaje=vozgen.Personaje.de_jugador(p.j), tipo="risa")
    _esperar(p.app._sonido_prueba["peticion"])
    S.paso_prueba(p.app)
    assert p.app._canal_prueba_personaje.activo
    assert p.mv()["estres"] == 90


def test_risa_alivia_con_reloj_parado_y_nunca_baja_de_cero(entorno):
    p, s = listo(entorno)
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = 0
    p.mv()["estres"] = 1.
    reloj = p.reloj
    tecla(p, pygame.K_h)
    assert p.mv()["estres"] == 0 and p.reloj == reloj
    _renderizar(p.app.mez, 6 * 44100)
    tecla(p, pygame.K_h)
    assert p.mv()["estres"] == 0 and p.reloj == reloj


def test_reaccion_nativa_sin_voluntad_alivia_sin_borrar_trance_y_comparte_canal(entorno):
    p, s = listo(entorno)
    p.cfg["drogas_voluntad"] = "suave"
    v = p.sis.voluntad
    v.empezar({"id": "prueba", "nombre": "Prueba"}, {"acciones": ["reir"], "segundos": 20})
    canal = s["canal"]
    assert canal is not None and canal.activo and canal.nombre == "risa"
    assert v.trance["accion"] == "reir" and v.trance["queda"] == 20
    assert p.mv()["estres"] == pytest.approx(esperado(90))
    v._nueva_accion()
    assert not R.accion(p, "risa")
    R.paso(p.app)
    assert s["canal"] is canal and canal.activo
    assert p.mv()["estres"] == pytest.approx(esperado(90))
    _renderizar(p.app.mez, canal.largo + 44100)
    assert canal.fin
    v._nueva_accion()
    assert s["canal"] is not canal and p.mv()["estres"] == pytest.approx(esperado(90, 2))
    assert v.trance is not None
    v.terminar()


def test_baile_nativo_rie_en_escena_y_no_premia_risas_ajenas(entorno, robot, monkeypatch):
    from juego import nochevieja as NV
    from juego.menus import Menu
    from pruebas.test_184_nochevieja import _noche, _conocido
    p, s = listo(entorno)
    p.cfg["nochevieja_plaza"] = "completa"
    f, dia = _noche(p)
    lugar = p.fi_lugar(f)
    assert lugar is not None
    _conocido(p, "Amistad de prueba", 80)
    monkeypatch.setattr(NV.random, "random", lambda: 0.)
    persona = next(c for c in NV.candidatos(p) if c["nombre"] == "Amistad de prueba")
    assert NV.invitar(p, persona, dia)[0]
    esc = NV.vivir(p, lugar, f)
    assert p.app.pila[-1] is esc
    esc.son("risa", vol=.5)  # Ambient/NPC laughter has no player action marker.
    assert p.mv()["estres"] == 90
    next(fn for _, parte, fn in esc.pasos if parte == "las actuaciones")()
    menu = p.app.pila[-1]
    assert isinstance(menu, Menu)
    menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto.startswith("Bailar con Amistad"))
    opcion = menu.opciones[menu.i]
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is esc and s["canal"].activo
    assert p.mv()["estres"] == pytest.approx(esperado(90))
    R.paso(p.app)
    assert s["canal"].activo
    opcion.accion()
    assert p.mv()["estres"] == pytest.approx(esperado(90))
    R.cerrar(p)


def test_risa_efecto_rechazada_y_escena_terminada_no_alivian(entorno):
    from juego.ciudad_viva import Escena
    p, s = listo(entorno)
    assert not R.efecto(p, lambda: None)
    assert p.mv()["estres"] == 90
    esc = Escena(p, "Escena terminada")
    esc.acabado = True
    assert not R.efecto(p, lambda: pytest.fail("Stale scene played audio"), escena=esc)
    assert p.mv()["estres"] == 90
