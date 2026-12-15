"""Fallas deliberadas en custodia, preparación, entrega y procedencia del pedido."""
import argparse
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = {
    "recibo": (
        "import inspect\n"
        "from juego import compra_actor as C\n"
        "s = inspect.getsource(C.pagar)\n"
        "s = s.replace(' or presupuesto[\\\"ident\\\"] in recibos', '')\n"
        "exec(s, C.__dict__)\n",
        "test_copia_del_presupuesto_consumido_no_repite_el_recibo[False]"),
    "custodia": (
        "from juego import inventario_lotes as L\n"
        "L.meter = lambda p, lotes, lote: p.j.encima.append(lote)\n",
        "test_caminar_estante_caja_y_salida_entrega_solo_lotes_al_cuerpo"),
    "preparacion": (
        "from juego.comercio_local import ComercioLocal as C\n"
        "_anotar = C._anotar\n"
        "def anotar(self, *a, **kw):\n"
        "    d, r = _anotar(self, *a, **kw)\n"
        "    self.j.comercio_local.datos = d\n"
        "    return d, r\n"
        "C._anotar = anotar\n",
        "test_fallo_al_preparar_segundo_lote_no_compromete_la_primera_linea"),
    "transferencia": (
        "from juego import inventario_npc as I\n"
        "I.transferir = lambda *a: False\n",
        "test_carga_fresca_y_salida_entregan_lotes_validos_una_vez_sin_borrar_mods[False]"),
    "procedencia": (
        "from juego import inventario_lotes as L\n"
        "_meter = L.meter\n"
        "def meter(p, lotes, lote):\n"
        "    lote.pop('procedencia_negocio', None)\n"
        "    for previo in lotes:\n"
        "        if isinstance(previo, dict):\n"
        "            previo.pop('procedencia_negocio', None)\n"
        "    _meter(p, lotes, lote)\n"
        "L.meter = meter\n",
        "test_procedencia_distinta_no_fusiona_lotes_con_misma_caducidad"),
}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", choices=tuple(CONTROLES), required=True)
    clave = parser.parse_args().control
    cambio, caso = CONTROLES[clave]
    seleccion = "pruebas/test_posesion_compras.py::" + caso
    codigo = cambio + "\nimport pytest\nraise SystemExit(pytest.main(" + repr([seleccion, "-q"]) + "))"
    resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
    if resultado.returncode != 1:
        raise SystemExit("El control debe fallar por una aserción, no al importar ni al recoger pruebas.")
    print("La prueba detectó el fallo intencionado de " + clave + ".")
