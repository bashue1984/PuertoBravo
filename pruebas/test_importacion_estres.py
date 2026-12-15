"""El mando y las reglas de estrés también cargan con el intérprete vacío."""
import os
from pathlib import Path
import subprocess
import sys

import pytest

RAIZ = Path(__file__).resolve().parents[1]


@pytest.mark.unit
@pytest.mark.parametrize("primero", ["mando", "trucos_armas", "trucos", "menus_trucos", "enlinea", "contenido_red", "mente", "estres_personas", "justicia_npc", "realismo_npc"])
def test_importacion_en_frio_de_controles_y_estres(primero):
    entorno = dict(os.environ, PUERTOBRAVO_IDIOMA="es", SDL_VIDEODRIVER="dummy",
                   SDL_AUDIODRIVER="dummy", PYGAME_HIDE_SUPPORT_PROMPT="1")
    codigo = (
        "from juego import " + primero + "\n"
        "from juego import mando, estres_personas, ciclo_vida, trucos, trucos_ajustes, trucos_armas, trucos_robo, trucos_mundo\n"
        "from juego import menus_trucos, enlinea, contenido_red\n"
        "from juego.ajustes import _TODOS\n"
        "assert callable(menus_trucos.SUBMENUS['elegir_categoria_objetivo'])\n"
        "assert callable(menus_trucos.SUBMENUS['elegir_categoria_atraco'])\n"
        "assert callable(contenido_red.consultar) and callable(enlinea.ClienteServidor)\n"
        "assert trucos.AJ is trucos_ajustes.AJ is trucos_armas.AJ is trucos_robo.AJ is trucos_mundo.AJ\n"
        "assert trucos.ARMAS is trucos_mundo.ARMAS is trucos_ajustes.ARMAS\n"
        "assert trucos._num is trucos_mundo._num and trucos._num('nan', 7) == 7\n"
        "assert sum(a.seccion == 'ajustes_trucos' for a in _TODOS) == 1\n"
        "assert callable(estres_personas.delito)\n"
        "assert callable(ciclo_vida.cuerpo)\n"
        "print('IMPORTACIONES_COMPLETAS')\n"
    )
    resultado = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, env=entorno,
                               text=True, encoding="utf-8", errors="replace",
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
    assert resultado.returncode == 0, resultado.stdout
    assert "IMPORTACIONES_COMPLETAS" in resultado.stdout
