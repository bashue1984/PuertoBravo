"""Foro 977 a 995 (1.8.5): lo que publican los tuyos en El Muelle (979), el historial de mensajes dentro de las casas y
los locales (983), los fondos del ayuntamiento con un truco (988)."""
import pygame

from juego import muelle_gente
from juego.menus import Opcion


def _partida(robot, **cfg):
    p = robot.nueva_partida()
    for k, v in dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada").items():
        p.cfg[k] = v
    for k, v in cfg.items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.personas = []
    p.t_poblar = 1e9
    return p


def test_tus_conocidos_publican_y_se_reacciona_una_vez(robot):
    p = _partida(robot)
    p.j.conocidos.append({"nombre": "Lola", "genero": "m", "edad": 30, "oficio": "panadera", "caracter": "alegre", "mapa": p.mundo.id, "dia": 1, "ultimo": 0, "amistad": 10})
    pubs = p.sis.muelle.publicaciones()
    assert pubs and pubs == p.sis.muelle.publicaciones()          # las mismas en todo el día
    pub = next(x for x in pubs if x["nombre"] == "Lola")
    assert "Lola" in pub["texto"]
    t = p.sis.muelle.reaccionar(pub, "bonito")
    assert "Lola" in t and p.j.conocidos[-1]["amistad"] == 10 + muelle_gente.AJ.entero("conocido_bonito")
    assert p.sis.muelle.reaccionar(pub, "gusta") == muelle_gente.AJ.frase("frases_ya")
    p.cfg["muelle_gente"] = False
    assert p.sis.muelle.publicaciones() == [] and p.sis.muelle.opcion_menu(Opcion) == []


def test_el_historial_se_repasa_dentro_de_casa(robot):
    from juego import sistemas
    p = _partida(robot)
    casa = p.lugares[p.j.propiedades[0]]
    interior = sistemas.Interior(p, casa, {})
    p.app.abrir(interior)
    p.decir("Mensaje de prueba uno")
    p.decir("Mensaje de prueba dos")
    llamadas = []
    p.app.voz.repasar = lambda d: llamadas.append(d)
    interior.tecla(type("Ev", (), {"key": pygame.K_PAGEUP, "mod": 0, "unicode": ""})())
    assert llamadas == [-1]


def test_el_truco_de_los_fondos_del_ayuntamiento(robot):
    from juego import menus_trucos
    p = _partida(robot)
    mid = p.alc_localidades()[0]
    antes = int(p.alc_l(mid).get("arcas") or 0)
    menus_trucos._fondos_ayuntamiento(p, {"ayuda": ""})
    m = p.app.pila[-1]
    op = next(o for o in m.opciones if callable(o.accion) and o.texto.startswith(p.alc_nombre_loc(mid)))
    op.accion()
    assert int(p.alc_l(mid)["arcas"]) == antes + 10000

