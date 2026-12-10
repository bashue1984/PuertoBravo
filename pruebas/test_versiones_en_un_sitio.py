"""Cada número de versión sale de un solo sitio (issue 126, D7).

- La versión del juego: VERSION en juego/__init__.py. Los LEEME de texto la repiten; herramientas/poner_version.py se la
  pone al compilar, y aquí se mira que no se queden atrás.
- La versión del protocolo del servidor dedicado: VERSION_RED y PROTOCOLO_MIN, en juego/enlinea.py (lo que habla el juego)
  y en servidor/nucleo.py (lo que habla el servidor). Tienen que ser las mismas: si se sube una, se sube la otra.
  (juego/red.py tiene VERSION_AMIGOS, la de jugar con amigos, que no tiene nada que ver con estas.)"""
import ast
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "herramientas"))
import poner_version  # noqa: E402

sys.path.remove(os.path.join(RAIZ, "herramientas"))


def test_version_comunitaria_no_acumula_sufijos_al_compilar():
    texto = "Puerto Bravo\nCommunity version 1.8.5.1, based on official 1.8.5.\n"
    nuevo, anterior = poner_version._cambiar(texto, "1.8.6.1")
    assert anterior == "1.8.5.1"
    assert nuevo == "Puerto Bravo\nCommunity version 1.8.6.1, based on official 1.8.5.\n"
    assert poner_version._cambiar(nuevo, "1.8.6.1") == (nuevo, "1.8.6.1")


def _constantes(ruta, nombres):
    with open(os.path.join(RAIZ, ruta), encoding="utf-8") as f:
        arbol = ast.parse(f.read())
    fuera = {}
    for n in arbol.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id in nombres:
            fuera[n.targets[0].id] = ast.literal_eval(n.value)
    return fuera


def test_el_juego_y_el_servidor_hablan_el_mismo_protocolo():
    nombres = ("VERSION_RED", "PROTOCOLO_MIN")
    juego = _constantes(os.path.join("juego", "enlinea.py"), nombres)
    servidor = _constantes(os.path.join("servidor", "nucleo.py"), nombres)
    assert set(juego) == set(servidor) == set(nombres), (juego, servidor)
    assert juego == servidor, f"juego/enlinea.py {juego} y servidor/nucleo.py {servidor} tienen que coincidir"


def test_los_leeme_dicen_la_version_del_juego():
    from juego import VERSION
    assert poner_version.version() == VERSION
    assert poner_version.diferencias() == [], "Ejecuta herramientas/poner_version.py (compilar.bat lo hace solo)"


def test_poner_version_cambia_solo_la_cabecera():
    texto = "TITULO\nJuego accesible. Versión 1.2.3.\nTexto\n\nNovedades de la 1.0.0\n"
    nuevo, tenia = poner_version._cambiar(texto, "9.8.7")
    assert tenia == "1.2.3"
    assert nuevo == "TITULO\nJuego accesible. Versión 9.8.7.\nTexto\n\nNovedades de la 1.0.0\n"
    assert poner_version._cambiar("Sin nada\n", "9.8.7") == ("Sin nada\n", None)
