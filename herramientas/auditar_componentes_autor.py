"""Audita componentes firmados publicados para la base 1.8.6 sin tocar la copia de trabajo."""
import base64
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import zipfile

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from juego import actualizador as A, componentes as C, componentes_comunidad as CC  # noqa: E402

MANIFIESTO = "https://github.com/hxebolax/PuertoBravo/releases/download/componentes/componentes.json"
HUELLA = "d733630aff6427f324f6b9a3a9a1d589a9839ce62f27cfe4ea9de32a917e43f0"
BASE = "1.8.6"
FUENTE = "b1cda596969c685ee1b0a86905c169ebe12ce5fe"
SALIDA = Path(os.environ["RUNNER_TEMP"]) / "auditoria-componentes-186"


def guardar(ruta, obj):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def descargar(url, destino, huella, tamano=None):
    CC.validar_url(url, "autor")
    sha, n = hashlib.sha256(), 0
    with CC._abridor("autor")(url, tiempo=180) as r, destino.open("wb") as f:
        while bloque := r.read(1024 * 1024):
            n += len(bloque)
            if n > (tamano if tamano is not None else 8 * 1024 * 1024):
                raise ValueError("Tamaño del componente no permitido")
            sha.update(bloque)
            f.write(bloque)
    if sha.hexdigest() != huella or tamano is not None and n != tamano:
        raise ValueError("El componente no coincide con su firma")


def ruta_fuente(rel):
    destino = RAIZ / rel
    puente = RAIZ / rel.replace("data/voces/", "data/datos/voces_puente/", 1)
    if not destino.exists() and rel.startswith("data/voces/") and puente.exists():
        return puente
    return destino


def auditar(c, bases, carpeta):
    archivo = carpeta / c.archivo
    url = next(u for u in c.urls if u.startswith("https://github.com/hxebolax/PuertoBravo/releases/download/"))
    descargar(url, archivo, c.sha256, c.tamano)
    filas, cambios, cuentas, total = {}, [], {}, 0
    with zipfile.ZipFile(archivo) as z:
        miembros = C._comprobar_zip(z, c.tipo)
        vistos = set()
        for miembro in miembros:
            rel = CC.ruta_permitida(miembro.filename, c.tipo, miembro.is_dir())
            if rel.casefold() in vistos:
                raise ValueError("Ruta duplicada: " + rel)
            vistos.add(rel.casefold())
            if miembro.is_dir():
                continue
            total += miembro.file_size
            if total > A.MAX_EXPANDIDO:
                raise ValueError("Componente expandido excesivo")
            datos = z.read(miembro)
            fila = CC._fila(datos, rel)
            filas[rel] = fila
            local = ruta_fuente(rel)
            previa = bases.get(rel, {})
            actual = hashlib.sha256(local.read_bytes()).hexdigest() if local.is_file() else None
            estado = "igual" if actual == fila["sha256"] else "nuevo" if actual is None else (
                "actualizar" if actual == previa.get("sha256") else "conservar")
            fusion = None
            if estado == "conservar" and CC._es_catalogo(rel):
                mezcla = CC._fusionar_catalogo(rel, previa, fila, str(local))
                if mezcla is not None:
                    fusion, conflicto = mezcla
                    estado = "fusion_con_conflictos" if conflicto else "fusion"
            if estado == "conservar" and all(isinstance(x, dict) for x in (previa.get("json"), fila.get("json"))):
                try:
                    contenido = json.loads(local.read_bytes())
                except (ValueError, UnicodeError):
                    contenido = None
                if isinstance(contenido, dict):
                    fusion, conflicto = CC._mezclar(previa["json"], contenido, fila["json"])
                    estado = "fusion_con_conflictos" if conflicto else "fusion"
            cuentas[estado] = cuentas.get(estado, 0) + 1
            if estado != "igual":
                cambios.append(dict(ruta=rel, fuente=local.relative_to(RAIZ).as_posix(), estado=estado,
                                    previo=previa.get("sha256"), actual=actual, nuevo=fila["sha256"], bytes=len(datos)))
            if estado in ("nuevo", "actualizar"):
                destino = SALIDA / "propuestas" / local.relative_to(RAIZ)
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_bytes(datos)
            elif fusion is not None:
                guardar(SALIDA / "propuestas" / local.relative_to(RAIZ), fusion)
    archivo.unlink()
    print(json.dumps(dict(id=c.id, version=c.version, requiere=c.requiere, cuentas=cuentas), ensure_ascii=False), flush=True)
    return filas, dict(id=c.id, tipo=c.tipo, version=c.version, requiere=c.requiere,
                      archivo=c.archivo, sha256=c.sha256, size=c.tamano, cuentas=cuentas, cambios=cambios,
                      retirados=c.borra)


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    ruta_base = RAIZ / "data" / CC.BASE
    base = json.loads(ruta_base.read_bytes())
    filas = base.get("archivos", {})
    print("BASE", json.dumps(dict(claves=list(base), archivos=len(filas),
                                  filas_json=sum(isinstance(x, dict) and "json" in x for x in filas.values())), ensure_ascii=False), flush=True)
    with tempfile.TemporaryDirectory(prefix="componentes-186-") as tmp:
        carpeta = Path(tmp)
        ruta = carpeta / "componentes.json"
        descargar(MANIFIESTO, ruta, HUELLA)
        manifiesto = json.loads(ruta.read_bytes())
        firma = base64.b64decode(manifiesto[A.CAMPO_FIRMA], validate=True)
        mensaje = A.serializar_canonico(manifiesto)
        if manifiesto.get("edicion") or not any(A.ed25519.verificar(bytes.fromhex(k), mensaje, firma) for k in A.CLAVES_PUBLICAS):
            raise ValueError("Firma del autor no válida")
        candidatos, excluidos = [], []
        for d in manifiesto["componentes"]:
            c = C.Componente(d, MANIFIESTO, "github", origen="autor")
            if c.tipo in ("musica", "radio") or A.clave_version(c.requiere) > A.clave_version(BASE):
                excluidos.append(dict(id=c.id, tipo=c.tipo, requiere=c.requiere))
            else:
                candidatos.append(c)
        print("MANIFIESTO", json.dumps(dict(componentes=len(candidatos), excluidos=excluidos,
                                            bytes=sum(c.tamano for c in candidatos)), ensure_ascii=False), flush=True)
        resultados = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            for nuevas, resultado in pool.map(lambda c: auditar(c, filas, carpeta), candidatos):
                filas.update(nuevas)
                resultados.append(resultado)
    procedencia = dict(version_base=BASE, fuente=FUENTE, manifiesto=MANIFIESTO, sha256=HUELLA,
                       asset=865969719, fecha="2026-12-11T15:25:24Z")
    base["archivos"] = filas
    base["autor_publicado"] = procedencia
    guardar(SALIDA / "base-propuesta.json", base)
    informe = dict(procedencia=procedencia, excluidos=excluidos, componentes=resultados)
    guardar(SALIDA / "informe.json", informe)
    guardar(SALIDA / "resumen.json", dict(procedencia=procedencia, excluidos=excluidos,
        componentes=[{k: v for k, v in c.items() if k not in ("cambios", "retirados")} for c in resultados]))
    print("AUDITORIA_COMPLETA", str(SALIDA), flush=True)


if __name__ == "__main__":
    main()
