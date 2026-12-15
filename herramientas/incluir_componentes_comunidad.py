"""Incluye los extras publicados y verificados sin duplicar sus assets en el repositorio.

Se ejecuta antes de cifrar los datos y otra vez, con --registrar, después del
publicador nativo. No descarga nada, no modifica el proyecto ni acepta rutas de
música. El manifiesto contiene únicamente los bytes publicados para la base.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from juego import componentes as C, componentes_comunidad as CC, cifrado, packs, rutas  # noqa: E402

MANIFIESTO = "herramientas/componentes_incluidos_comunidad.json"


def leer(raiz=RAIZ):
    return json.loads((Path(raiz) / MANIFIESTO).read_bytes())


def _dentro(base, rel):
    ruta = Path(base) / rel
    if not ruta.resolve().is_relative_to(Path(base).resolve()):
        raise ValueError("Ruta fuera de la carpeta prevista: " + rel)
    return ruta


def _huella(ruta):
    with Path(ruta).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def en_compilacion(rel):
    return rel.replace("data/voces/", "data/datos/voces_puente/", 1) if rel.startswith("data/voces/") else rel


def ruta_protegida(rel):
    return rel[:-5] + ".pbd" if rel.startswith("data/sonidos/") and rel.endswith(".json") else rel


def _coincide(final, fuente, sha, protegido):
    if not final.is_file():
        return False
    return cifrado.leer_json(str(final)) == cifrado.leer_json(str(fuente)) if protegido else _huella(final) == sha


def plan(raiz, destino, manifiesto, compilado=False):
    raiz, destino = Path(raiz), Path(destino)
    if destino.resolve() == raiz.resolve():
        raise ValueError("La compilación no puede ser la carpeta fuente")
    entradas, vistos = [], set()
    for cid, comp in manifiesto["componentes"].items():
        if comp["tipo"] not in ("sonidos", "mod") or int(comp["version"]) < 1 or not comp["archivos"]:
            raise ValueError("Componente incluido no permitido: " + cid)
        for rel, fila in comp["archivos"].items():
            CC.ruta_permitida(rel, comp["tipo"])
            if rel.casefold() in vistos:
                raise ValueError("Ruta repetida: " + rel)
            vistos.add(rel.casefold())
            fuente = _dentro(raiz, fila["fuente"])
            if not fila["fuente"].startswith(("componentes_extra/", "traduccion/")):
                raise ValueError("Fuente de assets no permitida")
            if not fuente.is_file() or _huella(fuente) != fila["sha256"]:
                raise ValueError("Los bytes fuente no coinciden con la publicación: " + rel)
            protegido = compilado and ruta_protegida(rel) != rel
            final = _dentro(destino, en_compilacion(ruta_protegida(rel) if compilado else rel))
            if final.exists() and not _coincide(final, fuente, fila["sha256"], protegido):
                raise ValueError("Se conserva el archivo propio de la compilación: " + rel)
            # Un mod editable propio nunca queda oculto por otro archivo protegido.
            if rel.endswith(".pbm") and final.with_suffix(".json").exists():
                raise ValueError("Se conserva el mod editable propio: " + rel)
            if rel.startswith("data/sonidos/") and rel.endswith(".json") and not compilado and final.with_suffix(".pbd").exists():
                raise ValueError("Metadatos de pack duplicados: " + rel)
            entradas.append((cid, rel, fuente, final, fila["sha256"]))
    return entradas


def incluir(destino, raiz=RAIZ, manifiesto=None):
    manifiesto = leer(raiz) if manifiesto is None else manifiesto
    entradas = plan(raiz, destino, manifiesto)  # valida todo antes de escribir
    for _cid, _rel, fuente, final, _sha in entradas:
        final.parent.mkdir(parents=True, exist_ok=True)
        if not final.exists():
            shutil.copyfile(fuente, final)
    return len(entradas)


def _ajustar_idioma(destino, cid, version, base):
    """Mantiene el recibo de fábrica y su ficha local en la misma versión del autor."""
    if not cid.startswith(C.PREFIJO_IDIOMA):
        return
    cod = cid[len(C.PREFIJO_IDIOMA):]
    if not cod.replace("-", "").replace("_", "").isalnum():
        raise ValueError("Código de idioma no válido: " + cid)
    ruta = _dentro(destino, f"data/idiomas/{cod}/{C.MANIFIESTO}")
    ficha = C.leer_manifiesto(str(ruta))
    if not ficha or ficha["id"] != cid or not ficha["de_serie"]:
        return
    # instalada() toma la mayor de ambas versiones. Una huella distinta por
    # las traducciones de la comunidad no debe ocultar la próxima publicación.
    ficha["version"] = version
    if base:
        ficha["requiere_juego"] = base
    ruta.write_text(json.dumps(ficha, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def registrar(destino, raiz=RAIZ, manifiesto=None):
    manifiesto = leer(raiz) if manifiesto is None else manifiesto
    entradas = plan(raiz, destino, manifiesto, compilado=True)
    if any(not _coincide(final, fuente, sha, ruta_protegida(rel) != rel)
           for _cid, rel, fuente, final, sha in entradas):
        raise ValueError("La compilación no contiene todos los assets incluidos")
    ruta = Path(destino) / "data" / C.ARCHIVO_SERIE
    datos = json.loads(ruta.read_bytes())
    publicados = manifiesto.get("versiones_autor", {})
    canonicos = {cid.replace("-", "_"): cid for cid in publicados}
    for cid in list(datos["de_serie"]):
        canonico = canonicos.get(cid.replace("-", "_"))
        if canonico is None:
            continue
        datos["de_serie"][canonico] = publicados[canonico]
        _ajustar_idioma(destino, canonico, publicados[canonico], manifiesto.get("version_base"))
        if cid != canonico:
            datos["de_serie"].pop(cid)
            if cid in datos.get("archivos", {}):
                datos["archivos"][canonico] = datos["archivos"].pop(cid)
    for cid, comp in manifiesto["componentes"].items():
        # El publicador nativo deriva el ID de la carpeta; el canal publicado usa
        # guiones en Modelado físico. Solo queda el ID canónico del manifiesto.
        for viejo in list(datos["de_serie"]):
            if viejo != cid and viejo.replace("-", "_") == cid.replace("-", "_"):
                datos["de_serie"].pop(viejo)
                datos.setdefault("archivos", {}).pop(viejo, None)
        datos["de_serie"][cid] = comp["version"]
        datos.setdefault("archivos", {})[cid] = sorted(ruta_protegida(rel) for rel in comp["archivos"])
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return {cid: c["version"] for cid, c in manifiesto["componentes"].items()}


def packs_documentados(raiz=RAIZ):
    """El inventario nativo que se incluirá, sin copiar audio a la carpeta fuente."""
    presentes = {p["id"]: p for p in packs.listar()}
    for comp in leer(raiz)["componentes"].values():
        if comp["tipo"] != "sonidos":
            continue
        rel, fila = next((rel, fila) for rel, fila in comp["archivos"].items() if rel.endswith(".flac"))
        prefijo = "/".join(rel.split("/")[:3])
        ident = rel.split("/")[2]
        if ident in presentes:
            continue
        partes = Path(rel[len(prefijo) + 1:]).parts
        fuente_pack = (Path(raiz) / fila["fuente"]).parents[len(partes) - 1]
        anterior = rutas.PACKS
        try:
            rutas.PACKS = str(fuente_pack.parent)
            opciones = packs.listar()
        finally:
            rutas.PACKS = anterior
        opcion = next(p for p in opciones if p["id"] == fuente_pack.name)
        presentes[ident] = dict(opcion, id=ident)
    return [presentes[k] for k in sorted(presentes)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino")
    parser.add_argument("--registrar", action="store_true")
    args = parser.parse_args()
    print(registrar(args.destino) if args.registrar else incluir(args.destino))


if __name__ == "__main__":
    main()
