"""Carreras sin teclado especial, sin apuestas, con copas locales y equipo prestado."""
import json

import pygame

from juego import carreras_epocas as CE, i18n
from juego.entidades import Jugador
from juego.menus import Menu
from pruebas.ayudas import al_juego
from pruebas.test_historica import partida
from pruebas.test_cronicas_mundo import tomo
from juego import hogar_aurora
from pruebas.test_comunidades import elegir, fila
from pruebas.test_vehiculos_inventario import _coche


def abrir(p, anio=None, hogar=False):
    base = Menu(p.app, "Origen", CE.opciones(p, anio, lambda: True, hogar=hogar))
    p.app.abrir(base)
    base.opciones[0].accion()
    assert isinstance(p.app.pila[-1], CE.Campeonato)
    return p.app.pila[-1]


def completar(robot):
    carrera = robot.p.app.pila[-1]
    for forma, lado, _, _ in carrera.puertas:
        elegir(robot, CE._lados()[lado])
        elegir(robot, CE._ritmos()[forma])
    assert carrera.final and carrera.puesto() == 1


def test_aurora_mono_teclado_saldo_guardado_y_revancha(robot):
    p = partida(robot)
    saldo = p.j.dinero
    copa = abrir(p, 2186, True)
    assert copa.opciones[0].texto.startswith("Copa orbital")
    elegir(robot, "Copa orbital")
    elegir(robot, "Cápsulas de carreras")
    c = p.app.pila[-1]
    assert isinstance(c, CE.Carrera)
    forma, lado, _, _ = c.puertas[0]
    elegir(robot, "Repetir la puerta")
    assert CE._lados()[lado] in robot.dicho() and "Tramo 1 de 6" in robot.dicho()
    elegir(robot, "Izquierda")
    robot.tecla(pygame.K_F1)
    assert "reserva" in robot.dicho().lower()
    caducada = fila(p, CE._ritmos()[forma]).accion
    elegir(robot, "Cambiar de lado")
    caducada()
    assert c.n == 0 and c.energia == c.f["reserva"]
    completar(robot)
    assert p.j.dinero == saldo + c.f["premio"] and not p.vehiculos and not p.j.veh
    assert copa.datos["pod_carrera"]["ganadas"] == 1
    assert not CE._historial(p, 2186, False)
    elegir(robot, "Repetir la carrera")
    assert p.app.pila[-1].puertas != c.puertas
    completar(robot)
    assert copa.datos["pod_carrera"]["ganadas"] == 2 and p.j.dinero == saldo + c.f["premio"]
    j = Jugador()
    j.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert j.redes.datos["deporte_aurora"]["circuitos"] == copa.datos


def test_una_vuelta_por_cada_clase_y_las_tres_copas(robot):
    p = partida(robot)
    dia, hora, sitio = p.dia, p.reloj, p.pos()
    copa = abrir(p, 410)
    assert copa.opciones[0].texto.startswith("Monturas y carros")
    for titulo in ("Monturas y carros", "Copa aérea", "Copa orbital"):
        elegir(robot, titulo)
        parrilla = p.app.pila[-1]
        for f in parrilla.opciones[:-1]:
            assert f.ayuda and f.accion
            f.accion()
            carrera = p.app.pila[-1]
            assert isinstance(carrera, CE.Carrera)
            for forma, lado, _, _ in carrera.puertas:
                fila(p, CE._lados()[lado]).accion()
                fila(p, CE._ritmos()[forma]).accion()
            assert carrera.puesto() == 1 and carrera.final
            p.app.cerrar(carrera)
        p.app.cerrar(parrilla)
        assert "Copa conseguida" in fila(p, titulo).texto
    assert set(copa.datos) == {
        "eq_caballo", "eq_vaca", "eq_buey", "eq_camello", "eq_cuadriga", "eq_carruaje", "eq_diligencia",
        "pod_carrera", "nave_alienigena", "lanzadera_personal", "lanzadera_empresa", "lanzadera_horizonte",
        "platillo_centella", "dirigible", "aerobus", "globo_flexible", "zepelin"}
    assert not CE._historial(p, None, False) and not CE._historial(p, 1250, False)
    assert (p.dia, p.reloj, p.pos()) == (dia, hora, sitio)


def test_derrota_reserva_agotada_caducidad_y_opcion(robot):
    p = partida(robot)
    saldo = p.j.dinero
    copa = abrir(p, 1912)
    elegir(robot, "Monturas y carros")
    elegir(robot, "Cuádrigas")
    c = p.app.pila[-1]
    for i, (forma, lado, _, _) in enumerate(c.puertas):
        elegir(robot, CE._lados()[(lado + 1) % 3])
        if i == 2:
            assert not any(o.texto == "Acelerar a fondo" for o in c.opciones)
        elegir(robot, "Acelerar a fondo" if i < 2 else "Mantener el ritmo")
    assert c.puesto() == 3 and p.j.dinero == saldo
    assert not copa.datos["eq_cuadriga"]["ganadas"]
    elegir(robot, "Repetir la carrera")
    elegir(robot, "Izquierda")
    ahora = p.app.pila[-1]
    avance = fila(p, "Mantener el ritmo").accion
    p.cfg["carreras_epocas"] = False
    avance()
    assert not ahora.n and CE.opciones(p, 410, lambda: True) == []
    p.cfg["carreras_epocas"] = True
    robot.tecla(pygame.K_ESCAPE)
    avance()
    assert not ahora.n and copa.datos["eq_cuadriga"]["total"] == 1


def test_vehiculo_personal_y_cambio_de_mapa(robot):
    p = partida(robot)
    v = _coche(p)
    antes = p.pos(), p.dia, p.reloj, v.salud
    abrir(p)
    elegir(robot, "Competir al mando")
    completar(robot)
    assert p.j.veh is v and (p.pos(), p.dia, p.reloj, v.salud) == antes
    elegir(robot, "Repetir la carrera")
    c = p.app.pila[-1]
    lado = c.opciones[0].accion
    p.mundo = p.mapas["villaseca"]
    lado()
    assert c.lado is None and not c.n


def test_pistas_invalidas_y_textos_ingleses(robot, monkeypatch):
    p = partida(robot)
    pistas = list(CE._pistas(p))
    assert len(pistas) == 17
    f = pistas[0]
    monkeypatch.setitem(p.datos, "carreras_epocas", [None, {}, f, f, dict(f, id="otra", tramos=["una"]),
                                                      dict(f, id="sin_premio", premio=-1), dict(f, id="sin_reserva", reserva=True)])
    assert list(CE._pistas(p)) == [f]
    anterior = i18n.actual()
    try:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
        assert i18n.cargar("en") == "en"
        for prueba in pistas:
            for texto in (prueba["nombre"], prueba["pista"], *prueba["tramos"]):
                assert i18n.tr(texto) != texto, texto
        copa = abrir(p, 410)
        assert copa.titulo == "Era races" and "Mounts and chariots" in copa.opciones[0].texto
        elegir(robot, "Mounts and chariots")
        elegir(robot, "Saddle horses")
        assert "Section 1 of 6" in p.app.pila[-1].titulo
        assert "Pick a line" in p.app.pila[-1].opciones[0].ayuda
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", anterior)
        i18n.cargar(anterior)


def test_inventario_real_y_vuelta_tomo(robot):
    p = tomo(robot)
    elegir(robot, "Roma, año")
    elegir(robot, "Carreras de la época")
    elegir(robot, "Monturas y carros")
    elegir(robot, "Cuádrigas")
    completar(robot)
    assert CE._historial(p, 410, False)["eq_cuadriga"]["ganadas"] == 1
    for _ in range(3):
        robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1].titulo.startswith("Roma, año")
    al_juego(robot)
    robot.tecla(pygame.K_i)
    elegir(robot, "Carreras de la época")
    elegir(robot, "Copa aérea")
    elegir(robot, "Zepelines")
    completar(robot)
    assert CE._historial(p, None, False)["zepelin"]["ganadas"] == 1
    assert "eq_cuadriga" not in CE._historial(p, None, False)


def test_copa_orbital_en_el_planeta_reconquistado(robot):
    p = partida(robot)
    p.cfg["hogar_aurora"] = True
    a = p.j.comunidad.nucleo.setdefault("alianza_alienigena", {})
    a["aurora"] = {"aterrizaje": True, "repatriacion": True, "distritos": list(hogar_aurora.DISTRITOS)}
    hogar_aurora._abrir(p, a)
    elegir(robot, "Carreras de Aurora")
    elegir(robot, "Copa orbital")
    elegir(robot, "Naves espaciales")
    completar(robot)
    assert CE._historial(p, 2186, True)["nave_alienigena"]["ganadas"] == 1
    assert not CE._historial(p, 2186, False)
