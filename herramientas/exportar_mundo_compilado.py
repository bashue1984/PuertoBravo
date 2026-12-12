"""Exporta y firma el mundo real de la compilación después de incluir sus componentes."""
from contextlib import contextmanager
import json
from pathlib import Path
import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "herramientas"))
from juego import mundo, rutas  # noqa: E402
import exportar_mundo_servidor as exportador  # noqa: E402


@contextmanager
def datos_compilados(destino):
    raiz = Path(destino).resolve()
    if raiz == RAIZ or not (raiz / "data/datos").is_dir():
        raise ValueError("Se requiere una compilación separada y completa")
    data = Path(rutas.DATA)
    anteriores = {k: v for k, v in vars(rutas).items()
                  if isinstance(v, str) and Path(v).is_absolute() and Path(v).is_relative_to(data)}
    try:
        for k, v in anteriores.items():
            setattr(rutas, k, str(raiz / "data" / Path(v).relative_to(data)))
        yield raiz
    finally:
        for k, v in anteriores.items():
            setattr(rutas, k, v)
        mundo.cargar_datos()


def exportar(destino):
    with datos_compilados(destino) as raiz:
        datos = mundo.cargar_datos(traducir=False)
        if datos["errores_mods"]:
            raise ValueError("La compilación contiene errores de mods: " + "; ".join(datos["errores_mods"]))
        salidas = (raiz / "lib/servidor/mundo.json", raiz / "servidor/otros_sistemas/servidor/mundo.json")
        for salida in salidas:
            salida.parent.mkdir(parents=True, exist_ok=True)
        out = exportador.exportar(str(salidas[0]))
        salidas[1].write_bytes(salidas[0].read_bytes())
        firmado = exportador.firmar(str(raiz / "data/datos"))
        firma = raiz / "data/datos/mundo.firma"
        if not firmado and firma.exists():
            firma.unlink()  # solo la firma de la compilación; no se distribuye una firma ajena del mundo anterior
        return {"huella": out["huella"], "mapas": len(out["mapas"]), "firmado": firmado}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Indica la carpeta del juego compilado")
    print(json.dumps(exportar(sys.argv[1]), ensure_ascii=False))
