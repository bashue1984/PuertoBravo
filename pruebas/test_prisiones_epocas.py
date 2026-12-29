"""La prisión viajera conserva el turno, la identidad y los límites de la partida local."""
import json

import pygame
import pytest

from editor import modelo
from juego import ciclo_vida as C, i18n, prisiones_epocas as PE, vidas_epocas as V
from pruebas.test_182_trucos import _poner
from pruebas.test_comunidades import elegir, fila
from pruebas.test_cronicas_mundo import tomo
from pruebas.test_diario_guerra import diario
from pruebas.test_historica import partida, pasado
from pruebas.test_orbita import telefono
from pruebas.test_trayectoria import carrera, tarea
from pruebas.test_idiomas_familia_diario import _fragmento, _huecos


def ir(robot, parada):
    mapa = robot.p.app.pila[-1]
    robot.tecla(pygame.K_l)
    robot.tecla(pygame.K_HOME)
    for _ in range(parada - 1):
        robot.tecla(pygame.K_DOWN)
    robot.tecla(pygame.K_RETURN)
    robot.tecla(pygame.K_u)
    for _ in range(30):
        if not mapa.pasos:
            break
        mapa.actualizar(.25)
    assert mapa.pos == mapa.puntos[parada]
    robot.tecla(pygame.K_RETURN)


def condena(robot):
    ir(robot, 1)
    elegir(robot, "Cumplir condena local")


def tribunal(robot):
    ir(robot, 4)
    assert "puede morir" in fila(robot.p, "Cancelar").texto
    assert robot.p.app.pila[-1].i == 0
    return fila(robot.p, "Confirmar la ejecución").accion


def test_p_en_el_tomo_no_completa_la_historia(robot):
    p = tomo(robot)
    elegir(robot, "Roma, año")
    elegir(robot, "Explorar el mapa")
    mapa = p.app.pila[-1]
    robot.tecla(pygame.K_F1)
    assert PE.ayuda() in robot.dicho()
    robot.tecla(pygame.K_p)
    assert "Roma" in p.app.pila[-1].titulo
    condena(robot)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is mapa and mapa.pagina.d["paso"] == 0


def test_p_en_el_diario_no_completa_el_servicio(robot):
    p = diario(robot)
    elegir(robot, "Segunda")
    elegir(robot, "1944")
    elegir(robot, "Vida civil")
    elegir(robot, "Compartir")
    elegir(robot, "Ir al puesto")
    plano = p.app.pila[-1]
    antes = p.j.dinero, dict(plano.t)
    robot.tecla(pygame.K_p)
    assert "1944" in p.app.pila[-1].titulo
    condena(robot)
    ir(robot, 2)
    elegir(robot, "Preguntar por el pasadizo")
    ir(robot, 3)
    assert p.app.pila[-1] is plano and antes == (p.j.dinero, plano.t)


def test_el_telefono_de_1929_y_la_tecla_p_de_meridiano(robot):
    p = partida(robot)
    pasado(p)
    telefono(robot)
    elegir(robot, "Prisión de época")
    assert p.app.pila[-1].clave == "1929"
    condena(robot)
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Estación Meridiano")
    sector = p.app.pila[-1]
    robot.tecla(pygame.K_p)
    assert p.app.pila[-1].clave == "aduana"
    condena(robot)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is sector and not sector.d.get("convoyes")
    assert len(C.cuerpo(p)["prisiones_epocas"]) == 2


def test_los_cinco_senderos_y_el_refugio_de_1929_comparten_prision(robot):
    p = partida(robot)
    pasado(p)
    telefono(robot)
    elegir(robot, "Senderos y climas")
    claves = ("Desierto de", "Selva tropical", "Costa subtropical", "Valle templado", "Paso nevado")
    for i, clave in enumerate(claves):
        elegir(robot, clave)
        senda = p.app.pila[-1]
        robot.tecla(pygame.K_F1)
        assert PE.ayuda() in robot.dicho()
        robot.tecla(pygame.K_p)
        if not i:
            condena(robot)
        prision = p.app.pila[-1]
        assert prision.clave == "1929" and prision.d["turnos"]
        robot.tecla(pygame.K_ESCAPE)
        assert p.app.pila[-1] is senda and not senda.visitados
        robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Cuidados y refugios")
    elegir(robot, "Recorrer los pasadizos")
    robot.tecla(pygame.K_p)
    assert p.app.pila[-1].d is prision.d


def test_el_refugio_de_guerra_abre_la_prision_del_mismo_anio(robot):
    p = diario(robot)
    elegir(robot, "Primera")
    elegir(robot, "1917")
    elegir(robot, "Cuidados y refugios")
    elegir(robot, "Recorrer los pasadizos")
    robot.tecla(pygame.K_p)
    assert p.app.pila[-1].clave == "1917"


def test_una_muerte_en_el_diario_no_elige_terminar_los_contratos(robot):
    p = carrera(robot)
    elegir(robot, "Trabajar en el vehículo")
    tarea(robot)
    tarea(robot)
    robot.tecla(pygame.K_f)
    elegir(robot, "Cobrar ")
    anuario = p.app.pila[-1]
    d = V.actual(p)["titanic"]
    assert d["trayectoria"]["anio"] == 1914
    antes = p.j.stats["muertes"]
    elegir(robot, "Diario de guerra")
    elegir(robot, "Prisión de época")
    condena(robot)
    tribunal(robot)
    elegir(robot, "Confirmar la ejecución")
    assert p.j.stats["muertes"] == antes + 1
    assert not d.get("terminada") and d["trayectoria"]["anio"] == 1914
    assert anuario in p.app.pila and not V.actual(p).get("guerras")


def test_las_23_prisiones_son_independientes_y_persisten(robot):
    p = partida(robot)
    antes = p.j.dinero, p.dia, p.reloj, p.pos()
    fichas = p.datos["prisiones_epocas"]
    errores, avisos = modelo.comprobar(modelo.Mod.desde_crudo({"prisiones_epocas": fichas}), modelo.Catalogo())
    assert not errores, (errores, avisos)
    sedes = [-4400000, -300000, -1200, 410, 1250, 1521, *range(1914, 1919), *range(1939, 1946),
             1929, "aduana", "remolcador", "refugio", "puerto"]
    for clave in sedes:
        PE.abrir(p, clave, lambda: True)
        prision = p.app.pila[-1]
        assert isinstance(prision, PE.Prision) and not prision.d.get("turnos")
        condena(robot)
        assert prision.d["turnos"] > 0
        robot.tecla(pygame.K_ESCAPE)
    assert len(C.cuerpo(p)["prisiones_epocas"]) == len(fichas) == len(sedes) == 23
    assert antes == (p.j.dinero, p.dia, p.reloj, p.pos())
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    p = robot.p
    p.app.pila[:] = [p]
    PE.abrir(p, "puerto", lambda: True)
    prision = p.app.pila[-1]
    assert prision.d["turnos"] > 0 and prision.pos == prision.puntos[1]
    for _ in range(prision.d["turnos"]):
        ir(robot, 1)
        elegir(robot, "Esperar un turno")
    assert not prision.d["turnos"] and p.app.pila[-1] is p
    assert sum(bool(d["turnos"]) for d in C.cuerpo(p)["prisiones_epocas"].values()) == 22


@pytest.mark.parametrize("proteccion", ["invencible", "invulnerable", "inmortal", "ninguna"])
def test_sentencia_opcional_cancelable_y_protecciones_nativas(robot, proteccion):
    p = partida(robot)
    if proteccion == "invulnerable":
        p.cfg["invulnerable"] = True
    elif proteccion != "ninguna":
        _poner(p, proteccion)
    PE.abrir(p, "aduana", lambda: True)
    prision = p.app.pila[-1]
    salud, muertes, saldo = p.j.salud, p.j.stats["muertes"], p.j.dinero
    condena(robot)
    cancelada = tribunal(robot)
    robot.tecla(pygame.K_RETURN)
    cancelada()
    assert p.j.stats["muertes"] == muertes and prision.d["turnos"]
    antigua = tribunal(robot)
    elegir(robot, "Confirmar la ejecución")
    antigua()
    assert p.j.stats["muertes"] == muertes + int(proteccion == "ninguna")
    assert not prision.d["turnos"]
    if proteccion in ("invencible", "invulnerable"):
        assert prision.d["verdugo_muerto"] and p.j.salud == salud and p.j.dinero == saldo
        assert "muere el verdugo" in robot.dicho()
        PE.abrir(p, "aduana", lambda: True)
        condena(robot)
        ir(robot, 4)
        assert isinstance(p.app.pila[-1], PE.Prision)
    else:
        assert not prision.d.get("verdugo_muerto")


def test_cambia_el_cuerpo_la_proteccion_el_permiso_o_la_partida(robot, monkeypatch):
    p = partida(robot)
    _poner(p, "invencible")
    PE.abrir(p, 1521, lambda: True)
    prision = p.app.pila[-1]
    condena(robot)
    confirmar = tribunal(robot)
    for obj, clave, valor in ((p, "en_servidor", True), (p, "es_anfitrion", lambda: True),
                              (p, "online_activo", lambda: True), (p.app, "enlace", object())):
        with monkeypatch.context() as mp:
            mp.setattr(obj, clave, valor, raising=False)
            confirmar()
            assert prision.d["turnos"]
    for clave in ("pacifismo", "prisiones_epocas", "permitir_trucos"):
        with monkeypatch.context() as mp:
            mp.setitem(p.cfg.v, clave, clave == "pacifismo")
            confirmar()
            assert prision.d["turnos"]
    C.estado(p)["jugador"] = C.nuevo_cuerpo(p, 24)
    confirmar()
    assert prision.d["turnos"] and not prision.d.get("verdugo_muerto")


def test_sin_peligro_en_modo_pacifista_y_sin_acceso_con_datos_invalidos(robot, monkeypatch):
    p = partida(robot, pacifismo=True)
    PE.abrir(p, 410, lambda: True)
    prision = p.app.pila[-1]
    condena(robot)
    ir(robot, 4)
    ir(robot, 3)
    assert prision.d["turnos"] and p.app.pila[-1] is prision
    ir(robot, 2)
    elegir(robot, "Preguntar por el pasadizo")
    ir(robot, 3)
    assert p.app.pila[-1] is p and not prision.d["turnos"]
    PE.abrir(p, 1914, lambda: False)
    assert p.app.pila[-1] is p
    with monkeypatch.context() as mp:
        mp.setitem(C.cuerpo(p), "edad_dias", C.ANIO * 10)
        PE.abrir(p, 410, lambda: True)
        assert p.app.pila[-1] is p
    ficha = p.datos["prisiones_epocas"][0]
    for defecto in (dict(turnos=False), dict(filas=["0123#4"]), dict(guardia=None)):
        monkeypatch.setitem(p.datos, "prisiones_epocas", [dict(ficha, **defecto)])
        PE.abrir(p, -4400000, lambda: True)
        assert p.app.pila[-1] is p


@pytest.mark.parametrize("activada", [False, True])
def test_fuga_y_nueva_detencion_solo_con_condena_pendiente(robot, activada):
    p = partida(robot, ejecucion_fuga=activada)
    _poner(p, "invencible")
    PE.abrir(p, 410, lambda: True)
    prision = p.app.pila[-1]
    ir(robot, 2)
    elegir(robot, "Protección de")
    elegir(robot, "Avisar a la inspección")
    assert prision.d["amparo"]
    robot.tecla(pygame.K_ESCAPE)
    condena(robot)
    intento = prision.d["interrogatorio"]
    ir(robot, 1)
    elegir(robot, "Esperar un turno")
    assert prision.d["interrogatorio"] is intento
    pendientes = prision.d["turnos"]
    ir(robot, 2)
    elegir(robot, "Preguntar por el pasadizo")
    ir(robot, 3)
    assert prision.d["fuga"] == pendientes > 0
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    p = robot.p
    p.app.pila[:] = [p]
    PE.abrir(p, 410, lambda: True)
    prision = p.app.pila[-1]
    assert prision.d["fuga"] == pendientes and not prision.d["turnos"]
    ir(robot, 1)
    elegir(robot, "Presentarte al guardia")
    assert not prision.d["fuga"] and prision.d["turnos"] == pendientes
    assert prision.d["interrogatorio"]["apartado"]
    if activada:
        assert "puede morir" in fila(p, "Cancelar").texto
        elegir(robot, "Confirmar la ejecución")
        assert prision.d["verdugo_muerto"]
    else:
        assert p.app.pila[-1] is prision
        for _ in range(pendientes):
            ir(robot, 1)
            elegir(robot, "Esperar un turno")
        assert not prision.d.get("verdugo_muerto")
    assert not prision.d["turnos"] and prision.d["amparo"] and p.app.pila[-1] is p
    PE.abrir(p, 410, lambda: True)
    condena(robot)


@pytest.mark.parametrize("idioma", ["en", "de", "pl", "pt", "ru", "vi", "zh"])
def test_idiomas(monkeypatch, idioma):
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar(idioma) == idioma
        textos = _fragmento(idioma, "prisiones_epocas")
        assert textos.keys() == _fragmento("en", "prisiones_epocas").keys()
        for clave, valor in textos.items():
            assert i18n.tr(clave) == valor and _huecos(clave) == _huecos(valor)
    finally:
        i18n.cargar(anterior)
