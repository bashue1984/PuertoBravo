"""juego/formato.py: cómo se dicen las cantidades, y que no salgan más copias locales (issue 127, E4)."""
import ast
import glob
import os

from juego import formato, golpes_comun, ocio, talleres, universidad

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Los módulos que aún tienen su propia euros()/_euros() al poner la prueba. Se van quitando al pasarlos a juego/formato.py
# (y entonces se quitan de aquí); no se añaden.
COPIAS_EUROS = {
    "biblioteca.py", "bolsa.py", "compra.py", "constructor.py", "dependiente.py", "mecanico_mas.py", "menus_museo.py",
    "ocio_mesa.py", "policia_golpes.py", "taller_red.py", "torneos.py",
}


def test_euros_en_singular_y_en_plural():
    assert formato.euros(1) == "1 euro"
    assert formato.euros(2) == "2 euros"
    assert formato.euros(0) == "0 euros"
    assert formato.euros(1500) == "1500 euros"
    assert formato.euros(7.9) == "7 euros"              # los céntimos se cortan
    assert formato.euros("3") == "3 euros"


def test_los_modulos_pasados_dicen_un_euro():
    # golpes_comun decía «1 euros»
    for m in (golpes_comun, ocio, talleres, universidad):
        assert m.euros(1) == "1 euro", m.__name__
        assert m.euros(40) == "40 euros", m.__name__


def _con_copia():
    fuera = set()
    for ruta in glob.glob(os.path.join(RAIZ, "juego", "*.py")):
        with open(ruta, encoding="utf-8") as f:
            arbol = ast.parse(f.read())
        if any(isinstance(n, ast.FunctionDef) and n.name in ("euros", "_euros") for n in arbol.body):
            fuera.add(os.path.basename(ruta))
    return fuera - {"formato.py"}


def test_no_salen_copias_nuevas_de_euros():
    nuevas = _con_copia() - COPIAS_EUROS
    assert not nuevas, f"{sorted(nuevas)} definen su propia euros(): usa «from .formato import euros»"


def test_la_lista_de_copias_esta_al_dia():
    pasadas = COPIAS_EUROS - _con_copia()
    assert not pasadas, f"{sorted(pasadas)} ya usan juego/formato.py: quítalos de COPIAS_EUROS"
