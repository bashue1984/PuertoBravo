"""Los ajustes de baño se encuentran una sola vez y se conservan por partida."""
import pygame

from juego import i18n, menus_juego, opciones_dep
from juego.config import POR_DEFECTO
from pruebas.test_183_opciones_dependientes import _opciones, _seccion, _ir


def test_banos_se_encuentra_una_vez_y_se_configura_sin_trucos(robot):
    cfg = robot.app.cfg
    assert POR_DEFECTO["bano_recarga_auto"] is False and POR_DEFECTO["bano_reaccion"] == "normal"
    cfg["permitir_trucos"] = cfg["vida_realista"] = cfg["opciones_todas"] = False
    raiz = _opciones(robot)
    for clave in ("ir_al_bano", "bano_reaccion", "bano_recarga_auto"):
        assert [s for o, s in raiz.registro.todas() if getattr(o, "clave", None) == clave] == ["Baños"]
    m = _seccion(robot, "Baños")
    nivel = _ir(m, "Ir al baño")
    assert "sin apuros" in nivel.texto
    robot.tecla(pygame.K_RIGHT)
    assert cfg["ir_al_bano"] == "realista"
    reaccion = _ir(m, "Qué hacer cuando urge")
    assert "elige realista" in reaccion.ayuda and "gratuito" in reaccion.ayuda
    assert "GPS" in reaccion.ayuda and "100" in reaccion.ayuda and "Por defecto" in reaccion.texto
    for clave, nombre in [("aqui", "Ir siempre aquí"), ("buscar", "Buscar siempre un baño"),
                          ("dirigir", "Apuntar siempre a alguien"), ("normal", "Por defecto")]:
        robot.tecla(pygame.K_RIGHT)
        assert cfg["bano_reaccion"] == clave and nombre in reaccion.texto
    opcion = _ir(m, "Recargar el esparcidor")
    assert "NPC" in opcion.ayuda and "lo habitual" in opcion.ayuda
    robot.tecla(pygame.K_RIGHT)
    foto = opciones_dep.foto(cfg)
    assert foto["bano_recarga_auto"] and foto["ir_al_bano"] == "realista"
    assert not cfg["vida_realista"] and not cfg["permitir_trucos"]
    robot.tecla(pygame.K_LEFT)
    assert not cfg["bano_recarga_auto"] and "bano_recarga_auto" in opciones_dep.diferencias(cfg, foto)


def test_banos_se_guardan_con_su_ranura(robot):
    from pruebas.test_224_opciones_por_partida import _al_menu, _partida_con
    app, cfg = robot.app, robot.app.cfg
    cfg["opciones_propias"] = True
    cfg["bano_recarga_auto"] = False
    _partida_con(robot, "1", vida_realista=True, ir_al_bano="realista", bano_reaccion="buscar", bano_recarga_auto=True)
    _al_menu(robot)
    assert not cfg["bano_recarga_auto"] and cfg["bano_reaccion"] == "normal"
    assert menus_juego.cargar(app, "1")
    assert cfg["bano_recarga_auto"] and cfg["bano_reaccion"] == "buscar" and cfg["ir_al_bano"] == "realista" and cfg["vida_realista"]


def test_ajustes_de_bano_en_cada_idioma(robot, monkeypatch):
    anterior = i18n.actual()
    try:
        with monkeypatch.context() as m:
            for idioma, titulo in (("es", "Baños"), ("en", "Toilets"), ("de", "Toiletten"), ("pt", "Banheiros"),
                                   ("pl", "Toalety"), ("vi", "Nhà vệ sinh"), ("zh", "厕所")):
                m.setenv("PUERTOBRAVO_IDIOMA", idioma)
                assert i18n.cargar() == idioma
                reg = menus_juego.opciones(robot.app, abrir=False).registro
                filas = [o for o, s in reg.todas() if s == titulo]
                assert [o.clave for o in filas] == ["ir_al_bano", "bano_reaccion", "bano_recarga_auto"]
                if idioma != "es":
                    assert "Qué hacer cuando urge" not in filas[1].texto and "Activa Vida realista" not in filas[1].ayuda
                    assert "Recargar el esparcidor" not in filas[2].texto
                    assert "Activa Vida realista" not in filas[2].ayuda and "Con la vida realista" not in filas[0].ayuda
    finally:
        i18n.cargar(anterior)
