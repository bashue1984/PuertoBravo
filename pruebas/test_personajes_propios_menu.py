"""Perfiles reutilizables mediante los menús nativos; nunca cambian una vida guardada."""
import copy
from pathlib import Path

import pygame
import pytest

from juego import menus_juego as MJ, menus_vida as MV, personajes_propios as PP
from juego import vida, vozgen
from juego.menus import EntradaTexto, Menu


def _perfil(nombre="Lucía"):
    return vida.personaje_propio(nombre, "Luna", "m",
                                {"conduccion": 3, "punteria": 2, "resistencia": 2, "pesca": 1},
                                "ahorros", "sam", "Lusía")


def _opcion(robot, texto):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu)
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto.startswith(texto))
    return m.opciones[m.i]


def _elegir(robot, texto):
    _opcion(robot, texto)
    robot.tecla(pygame.K_RETURN)


def _escribir(robot, campo, texto):
    _elegir(robot, campo)
    assert isinstance(robot.app.pila[-1], EntradaTexto)
    for _ in range(30):
        robot.tecla(pygame.K_BACKSPACE)
    for c in texto:
        robot.tecla(pygame.K_a, unicode=c)
    robot.tecla(pygame.K_RETURN)


def test_crear_y_reutilizar_conserva_identidad_y_clave_de_voz(robot):
    app = robot.app
    MV.crear_personaje(app)
    _escribir(robot, "Nombre", "Lucía")
    _escribir(robot, "Apellido", "Luna")
    _elegir(robot, "Empezar la partida")  # advertencia de niveles pendientes
    assert PP.listar() == []
    _elegir(robot, "Empezar la partida")
    robot.saltar_dialogos()
    primero = app.partida
    registros = PP.listar()
    assert len(registros) == 1 and primero.j.personaje == "propio"
    clave = vozgen.Personaje.de_jugador(primero.j).clave()
    ident = registros[0]["id"]
    app.volver_al_menu()
    MV.elegir_personaje(app)
    _elegir(robot, "Tus personajes guardados")
    _elegir(robot, "Lucía Luna")
    _elegir(robot, "Elegir este personaje")
    robot.saltar_dialogos()
    assert app.partida is not primero
    assert (app.partida.j.personaje, app.partida.j.nombre, app.partida.j.apellido) == ("propio", "Lucía", "Luna")
    assert vozgen.Personaje.de_jugador(app.partida.j).clave() == clave
    assert [q["id"] for q in PP.listar()] == [ident]


def test_editar_y_borrar_perfil_no_toca_jugador_ranura_ni_voces(robot, monkeypatch, tmp_path):
    registro = PP.crear(_perfil())
    app = robot.app
    app.empezar_partida(None, personaje=PP.personaje(registro))
    robot.saltar_dialogos()
    p = app.partida
    assert MJ.escribir_ranura(p, "1")
    jugador = copy.deepcopy(p.j.a_dict())
    archivo = Path(MJ._archivo("1"))
    guardado = archivo.read_bytes()
    cache = tmp_path / "voces_generadas"
    cache.mkdir()
    voz = cache / "voz.ogg"
    voz.write_bytes(b"existing voice cache")
    monkeypatch.setattr(vozgen, "carpeta_generadas", lambda: str(cache))
    MV.personajes_guardados(app)
    _elegir(robot, "Lucía Luna")
    _elegir(robot, "Cambiar este personaje guardado")
    _escribir(robot, "Nombre", "Noa")
    assert any(o.texto.startswith("Conducción") for o in app.pila[-1].opciones)
    _elegir(robot, "Guardar los cambios del personaje")
    assert PP.listar()[0]["id"] == registro["id"]
    assert PP.personaje(PP.listar()[0])["nombre"] == "Noa"
    assert app.partida is p and p.j.a_dict() == jugador and archivo.read_bytes() == guardado
    _elegir(robot, "Noa Luna")
    _elegir(robot, "Borrar este personaje guardado")
    assert app.pila[-1].opciones[0].texto.startswith("No, conservarlo")
    _elegir(robot, "No, conservarlo")
    assert len(PP.listar()) == 1
    _elegir(robot, "Borrar este personaje guardado")
    _elegir(robot, "Sí, borrar el personaje guardado")
    assert PP.listar() == []
    assert app.partida is p and p.j.a_dict() == jugador and archivo.read_bytes() == guardado
    assert voz.read_bytes() == b"existing voice cache"


def test_biblioteca_crea_sin_empezar_partida_y_cancelar_no_guarda(robot):
    app = robot.app
    anterior = app.partida
    MV.personajes_guardados(app)
    _elegir(robot, "Crear un personaje guardado")
    _escribir(robot, "Nombre", "Noa")
    robot.tecla(pygame.K_ESCAPE)
    assert PP.listar() == []
    _elegir(robot, "Crear un personaje guardado")
    _escribir(robot, "Nombre", "Noa")
    _elegir(robot, "Guardar este personaje")
    _elegir(robot, "Guardar este personaje")
    assert app.partida is anterior and len(PP.listar()) == 1
    assert app.pila[-1].titulo == "Tus personajes guardados"


def test_fallo_de_persistencia_mantiene_el_formulario_y_no_empieza(robot, monkeypatch):
    app = robot.app
    anterior = app.partida
    m = MV.crear_personaje(app)
    _escribir(robot, "Nombre", "Noa")
    crear = PP.crear
    monkeypatch.setattr(PP, "crear", lambda pj: (_ for _ in ()).throw(PP.Error("disk failed")))
    _elegir(robot, "Empezar la partida")
    _elegir(robot, "Empezar la partida")
    assert app.pila[-1] is m and app.partida is anterior and PP.listar() == []
    assert m.opciones[0].texto == "Nombre: Noa"
    monkeypatch.setattr(PP, "crear", crear)
    _elegir(robot, "Empezar la partida")
    robot.saltar_dialogos()
    assert app.partida.j.nombre == "Noa" and len(PP.listar()) == 1


@pytest.mark.parametrize("accion", ["editar", "borrar", "elegir"])
def test_ficha_antigua_no_sobrescribe_ni_resucita_un_perfil(robot, accion):
    registro = PP.crear(_perfil())
    MV.personajes_guardados(robot.app)
    _elegir(robot, "Lucía Luna")
    if accion == "editar":
        _elegir(robot, "Cambiar este personaje guardado")
        _escribir(robot, "Nombre", "Otra")
        accion_final = "Guardar los cambios del personaje"
    elif accion == "borrar":
        _elegir(robot, "Borrar este personaje guardado")
        accion_final = "Sí, borrar el personaje guardado"
    else:
        accion_final = "Elegir este personaje"
    m = robot.app.pila[-1]
    PP.borrar(registro["id"], expected_record=registro)
    _elegir(robot, accion_final)
    assert robot.app.pila[-1] is m and PP.listar() == []
    assert robot.app.partida is None


@pytest.mark.parametrize("cambio", ["cerrar", "otra_partida"])
def test_confirmacion_fuera_de_contexto_no_borra_perfil(robot, monkeypatch, cambio):
    registro = PP.crear(_perfil())
    app = robot.app
    MV.personajes_guardados(app)
    _elegir(robot, "Lucía Luna")
    _elegir(robot, "Borrar este personaje guardado")
    m = app.pila[-1]
    confirmar = _opcion(robot, "Sí, borrar el personaje guardado").accion
    if cambio == "cerrar":
        app.cerrar(m)
    else:
        monkeypatch.setattr(app, "partida", object())
    confirmar()
    assert PP.listar() == [registro]


def test_bundled_no_entra_en_biblioteca_y_mismo_nombre_no_lo_modifica(robot):
    originales = copy.deepcopy(robot.app.datos["personajes"])
    MV.elegir_personaje(robot.app)
    assert not any(o.texto.startswith(("Cambiar", "Borrar")) for o in robot.app.pila[-1].opciones)
    _elegir(robot, "Tus personajes guardados")
    assert not any(o.texto.startswith("Dani") for o in robot.app.pila[-1].opciones)
    registro = PP.crear(_perfil("Dani"))
    PP.editar(registro["id"], _perfil("Noa"), expected_record=registro)
    PP.borrar(registro["id"])
    assert robot.app.datos["personajes"] == originales
    with pytest.raises(PP.Error):
        PP.editar("dani", _perfil())
    with pytest.raises(PP.Error):
        PP.borrar("dani")


def test_otra_vida_se_guarda_pero_retocar_vida_no_edita_el_perfil(robot):
    from juego import menus_vida_prot
    p = robot.nueva_partida()
    recibidos = []
    def creado(pj):
        recibidos.append(p.vp_crear(pj)[0])
    MV.crear_personaje(p.app, MV.OTRA_VIDA, creado)
    _escribir(robot, "Nombre", "Noa")
    _elegir(robot, "Empezar esta vida")
    _elegir(robot, "Empezar esta vida")
    assert len(PP.listar()) == 1 and recibidos[0] is not None
    anterior = copy.deepcopy(PP.listar())
    menus_vida_prot.retocar(p, recibidos[0])
    _escribir(robot, "Nombre", "Lía")
    _elegir(robot, "Guardar los cambios")
    assert recibidos[0]["jugador"]["nombre"] == "Lía" and PP.listar() == anterior


def test_selector_entrega_copia_y_ngplus_sigue_independiente(robot):
    from juego import herencia_personaje as H
    registro = PP.crear(_perfil())
    recibidos = []
    antes = copy.deepcopy(robot.app.cfg[H.PREFERENCIAS])
    MV.personajes_guardados(robot.app, al_elegir=recibidos.append)
    _elegir(robot, "Lucía Luna")
    _elegir(robot, "Elegir este personaje")
    recibidos[0]["nombre"] = "Otra"
    assert PP.listar() == [registro] and robot.app.cfg[H.PREFERENCIAS] == antes
    assert robot.app.partida is None


@pytest.mark.parametrize("motor_disponible", [False, True])
def test_muestras_identifican_perfil_y_descartan_contexto_antiguo(robot, monkeypatch, motor_disponible):
    pedidos = []
    monkeypatch.setattr(vozgen, "disponible", lambda: motor_disponible)
    monkeypatch.setattr(vozgen, "probando", lambda: False)
    monkeypatch.setattr(vozgen, "reparto", lambda: {"personajes": {"Encarna": "encarna"}, "protagonista": {"sam_m": "sam"}})
    monkeypatch.setattr(vozgen, "probar", lambda *args, **kwargs: pedidos.append((args, kwargs)))
    monkeypatch.setattr(MV, "frase_grabada", lambda *args: None)
    m = MV.crear_personaje(robot.app, al_elegir=lambda pj: None, inicial=_perfil())
    assert any(o.texto.startswith("Cómo se pronuncia tu nombre") for o in m.opciones)
    _elegir(robot, "Escuchar cómo te llamarán")
    primero = pedidos[-1][1]
    assert primero["tipo"] == "nombre" and primero["personaje"].nombre == "Lucía"
    assert primero["permitido"]()
    _opcion(robot, "Tu voz")
    robot.tecla(pygame.K_RIGHT)
    assert not primero["permitido"]()
    _elegir(robot, "Escuchar tu voz")
    segundo = pedidos[-1][1]
    assert segundo["tipo"] == "muestra" and segundo["permitido"]()
    robot.app.cerrar(m)
    assert not segundo["permitido"]()
    assert PP.listar() == []
