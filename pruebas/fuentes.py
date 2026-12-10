"""El código de un grupo de módulos de juego/, como un solo texto, para las pruebas que buscan algo en él.

Desde la 1.8.5 (issue 102) menus_juego.py y sintesis.py están partidos en varios módulos: estas funciones juntan el de
siempre con los que salieron de él, así que lo que se buscaba en el archivo sigue encontrándose."""
import glob
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MENUS_JUEGO = ("menus_juego", "menus_partidas", "menus_ajustes", "menus_opciones", "menus_movil", "menus_lugar")


def _leer(nombres):
    partes = []
    for n in nombres:
        with open(os.path.join(RAIZ, "juego", n + ".py"), encoding="utf-8") as f:
            partes.append(f.read())
    return "\n".join(partes)


def menus_juego():
    """menus_juego.py y los menús que salieron de él."""
    return _leer(MENUS_JUEGO)


def sintesis():
    """sintesis.py y sus grupos de sonidos (sintesis_*.py)."""
    otros = sorted(os.path.splitext(os.path.basename(r))[0] for r in glob.glob(os.path.join(RAIZ, "juego", "sintesis_*.py")))
    return _leer(["sintesis"] + otros)
