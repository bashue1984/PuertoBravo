"""Las opciones propias de cada partida (propuesta del foro, opciones_propias.py).

Con «Opciones propias de cada partida» puesta, cada ranura tiene sus opciones de juego (dificultad, vida realista,
Permitir trucos...): al cargarla se ponen las suyas, lo que cambias jugando vale solo para ella y las generales, las del
archivo de opciones, no se tocan. Las de sonido, voz e idioma son siempre de todas. Con la opción apagada, que es lo de
serie, todo va como antes; y una partida guardada sin sus opciones carga con las generales."""
import pygame

from ayudas.menus import abrir_opciones, cambiar_opcion, elegir
from juego import cifrado, menus_juego, opciones_dep as dep, opciones_propias as OP
from juego.config import POR_DEFECTO, Config


def _en_disco(app, k):
    """Lo que escribe el guardado de las opciones, leído de nuevo del archivo: las generales. (En las pruebas el guardado
    de la App no escribe; aquí se escribe en la carpeta data de este proceso de pruebas.)"""
    assert Config.guardar(app.cfg)
    return Config(app.cfg.archivo)[k]


def _al_menu(robot):
    robot.app.volver_al_menu()
    robot.frames(2)
    while robot.app.pila and robot.app.pila[-1].titulo != robot.app.pila[0].titulo:      # lo que se abra encima al volver
        robot.app.cerrar(robot.app.pila[-1])


def _partida_con(robot, ranura, **opciones):
    """Una partida nueva, con esas opciones de juego cambiadas jugando, guardada en la ranura."""
    p = robot.nueva_partida()
    for k, v in opciones.items():
        robot.app.cfg[k] = v
    assert menus_juego.escribir_ranura(p, ranura)
    return p


def test_la_opcion_y_lo_que_viaja_con_la_partida():
    assert POR_DEFECTO["opciones_propias"] is False                      # nadie nota nada si no la pone
    assert {"permitir_trucos", "trucos_amigos", "dificultad", "vida_realista", "duracion_dia", "envejecer"} <= set(dep.FOTO)
    for k in ("vol_maestro", "voz_sapi", "idioma", "adultos", "teclas", "servidores", "opciones_propias", "red_nombre"):
        assert k not in dep.FOTO, k                                       # generales siempre


def test_dos_ranuras_con_sus_opciones_y_sus_trucos(robot):
    app = robot.app
    cfg = app.cfg
    cfg["opciones_propias"] = True
    cfg["dificultad"], cfg["vida_realista"], cfg["permitir_trucos"] = "normal", False, False
    cfg.guardar()
    voz = cfg["voz_volumen"]
    # la partida seria: difícil y sin trucos
    _partida_con(robot, "1", dificultad="dificil")
    assert OP.en_marcha(cfg) and _en_disco(app, "dificultad") == "normal"          # las generales no se tocan
    _al_menu(robot)
    assert cfg["dificultad"] == "normal" and not OP.en_marcha(cfg)
    # la de pruebas: con trucos, uno puesto, y la vida realista
    p = _partida_con(robot, "2", permitir_trucos=True, vida_realista=True)
    p.truco_alternar("municion_infinita")
    assert p.truco("municion_infinita")
    cfg["voz_volumen"] = 40                                               # lo general, jugando, sigue siendo general
    assert menus_juego.escribir_ranura(p, "2")
    assert _en_disco(app, "permitir_trucos") is False and _en_disco(app, "voz_volumen") == 40
    # cargar la seria desde la de pruebas: sin trucos, difícil, sin vida realista
    assert menus_juego.cargar(app, "1")
    p1 = app.partida
    assert cfg["dificultad"] == "dificil" and cfg["permitir_trucos"] is False and cfg["vida_realista"] is False
    assert not p1.truco("municion_infinita") and not p1.trucos_marcada()
    assert cfg["voz_volumen"] == 40 and cfg["idioma"] == POR_DEFECTO["idioma"]
    # y otra vez la de pruebas: con sus trucos y su vida realista
    assert menus_juego.cargar(app, "2")
    p2 = app.partida
    assert cfg["permitir_trucos"] is True and cfg["vida_realista"] is True and cfg["dificultad"] == "normal"
    assert p2.truco("municion_infinita") and p2.trucos_marcada()
    _al_menu(robot)
    assert cfg["permitir_trucos"] is False and cfg["vida_realista"] is False and cfg["dificultad"] == "normal"
    assert cfg["voz_volumen"] == 40
    cfg["voz_volumen"] = voz


def test_compartir_nevera_y_magia_se_recuerdan_por_separado(robot):
    app, cfg = robot.app, robot.app.cfg
    cfg["opciones_propias"] = True
    _partida_con(robot, "1", compartir_nevera=True, epoca_magia=False)
    _al_menu(robot)
    _partida_con(robot, "2", compartir_nevera=False, epoca_magia=True)
    assert menus_juego.cargar(app, "1")
    assert cfg["compartir_nevera"] and not cfg["epoca_magia"]
    assert menus_juego.cargar(app, "2")
    assert not cfg["compartir_nevera"] and cfg["epoca_magia"]


def test_cambiar_jugando_vale_solo_para_esa_partida(robot):
    app = robot.app
    cfg = app.cfg
    cfg["opciones_propias"] = True
    cfg["combustible"] = False
    cfg.guardar()
    robot.nueva_partida()
    raiz = abrir_opciones(robot)
    assert raiz.titulo.startswith("Opciones de esta partida")
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    r = cambiar_opcion(robot, "combustible", deshacer=False)             # como el jugador, con el menú
    assert r.despues is True and cfg["combustible"] is True
    assert "Es una opción de cada partida: la cambias solo en la que juegas" in r.ayuda
    assert _en_disco(app, "combustible") is False
    assert OP.distintas(cfg) == ["combustible"]
    _al_menu(robot)
    assert cfg["combustible"] is False
    raiz = abrir_opciones(robot)
    assert raiz.titulo.startswith("Opciones generales")
    robot.tecla(pygame.K_ESCAPE)


def test_f1_dice_si_es_general_o_de_cada_partida(robot):
    app = robot.app
    app.cfg["opciones_propias"] = True
    robot.nueva_partida()
    reg = menus_juego.opciones(app, abrir=False).registro
    assert "Es una opción de cada partida" in reg.por_clave["dificultad"].ayuda
    assert "Es una opción de cada partida" in reg.por_clave["permitir_trucos"].ayuda
    assert "Es una opción general" in reg.por_clave["vol_maestro"].ayuda
    app.cfg["opciones_propias"] = False
    OP.al_cambiar(app)
    assert "opción de cada partida" not in reg.por_clave["dificultad"].ayuda and "opción general" not in reg.por_clave["vol_maestro"].ayuda


def test_generales_volver_y_copiar(robot):
    app = robot.app
    cfg = app.cfg
    cfg["opciones_propias"] = True
    cfg["dificultad"] = "normal"
    _partida_con(robot, "3", dificultad="facil", combustible=not cfg["combustible"])
    combustible_3 = cfg["combustible"]
    _al_menu(robot)
    robot.nueva_partida()
    cfg["dificultad"] = "dificil"
    abrir_opciones(robot)
    elegir(robot, "Partidas guardadas")
    elegir(robot, "Volver a las opciones generales en esta partida: 1 distintas")
    assert cfg["dificultad"] == "normal" and "Dificultad: normal, en lugar de difícil" in robot.dicho()
    elegir(robot, "Copiar en esta partida las opciones de otra partida guardada")
    elegir(robot, "Ranura 3")
    assert cfg["dificultad"] == "facil" and cfg["combustible"] == combustible_3
    assert _en_disco(app, "dificultad") == "normal"
    elegir(robot, "Hacer generales las opciones de esta partida")
    assert _en_disco(app, "dificultad") == "facil" and cfg.generales["dificultad"] == "facil"
    # al apagar la opción jugando, la partida se queda con las generales y el archivo con lo de siempre
    cfg["dificultad"] = "dificil"
    elegir(robot, "Opciones propias de cada partida", pygame.K_RIGHT)
    assert cfg["opciones_propias"] is False and not OP.en_marcha(cfg) and cfg["dificultad"] == "facil"


def test_sin_la_opcion_todo_como_antes(robot):
    app = robot.app
    cfg = app.cfg
    assert cfg["opciones_propias"] is False
    cfg["dificultad"] = "normal"
    _partida_con(robot, "4", dificultad="dificil")
    assert not OP.en_marcha(cfg) and _en_disco(app, "dificultad") == "dificil"       # se cambia la de todas
    _al_menu(robot)
    assert cfg["dificultad"] == "dificil"
    cfg["dificultad"] = "normal"
    assert menus_juego.cargar(app, "4")                                    # con avisar, que es lo de serie: se dice y no se pone
    assert cfg["dificultad"] == "normal" and "se guardó con una opción de juego distinta" in robot.dicho()
    assert abrir_opciones(robot).titulo == "Opciones"


def test_una_partida_antigua_sin_opciones_carga_con_las_generales(robot):
    app = robot.app
    cfg = app.cfg
    cfg["opciones_propias"] = True
    cfg["dificultad"] = "normal"
    p = _partida_con(robot, "5", dificultad="dificil")
    d = menus_juego.leer_ranura("5")
    d.pop("opciones_juego")
    cifrado.escribir_json(menus_juego._archivo("5"), d)
    _al_menu(robot)
    app.voz.registro.clear()
    assert menus_juego.cargar(app, "5")
    assert cfg["dificultad"] == "normal" and OP.en_marcha(cfg)
    assert "no tenía sus propias opciones de juego" in robot.dicho()
    assert app.partida is not p and app.partida.opciones_guardadas is None


def test_en_un_servidor_no_hay_opciones_propias(robot):
    app = robot.app
    cfg = app.cfg
    cfg["opciones_propias"] = True
    robot.nueva_partida()
    assert OP.en_marcha(cfg)
    app.enlace = object()                                                  # entrando en un servidor: manda el servidor
    try:
        OP.al_empezar(app, {"opciones_juego": {"dificultad": "dificil"}})
    finally:
        app.enlace = None
    assert not OP.en_marcha(cfg) and cfg["dificultad"] == POR_DEFECTO["dificultad"]


def test_restablecer_deja_todo_de_serie(robot):
    app = robot.app
    cfg = app.cfg
    cfg["opciones_propias"] = True
    robot.nueva_partida()
    cfg["dificultad"] = "dificil"
    cfg.restablecer()
    cfg.guardar()
    assert not OP.en_marcha(cfg) and cfg["dificultad"] == POR_DEFECTO["dificultad"] and _en_disco(app, "opciones_propias") is False
