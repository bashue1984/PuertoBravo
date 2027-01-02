"""Prepara, sin instalar, la base de componentes de Puerto Bravo 1.8.11.

En una copia de integración con los datos y las traducciones ya fusionados:
  python -m herramientas.integrar_componentes_1811 --salida <RUNNER_TEMP>/base1811

La salida es un árbol nuevo que se revisa antes de incorporar sus archivos.
No publica, no cambia la copia de trabajo y no necesita credenciales.
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
from juego import actualizador as A, cifrado, componentes as C, componentes_comunidad as CC, ed25519  # noqa: E402


RAIZ = Path(__file__).resolve().parents[1]
VERSION = "1.8.11"
FICHA_IDIOMA = "componente.json"
FUENTE = "585b0ef3b61601d5114b5a413500d5ca4acc50ee"
URL = "https://github.com/hxebolax/PuertoBravo/releases/download/componentes/"
BASE = "data/componentes_base_comunidad.json"
INCLUIDOS = "herramientas/componentes_incluidos_comunidad.json"
EXTRAS = {"sonidos-genny", "sonidos-alquimia", "sonidos-modelado-fisico", "mod-marisma_negra"}
# Mínimos de herramientas/componentes_publicados.json en FUENTE. La identidad
# de cada ZIP la determina el manifiesto firmado, nunca este historial.
MINIMAS = {
    "idioma-de": 3,
    "idioma-en": 23,
    "idioma-pl": 17,
    "idioma-pt": 23,
    "idioma-ru": 23,
    "idioma-vi": 24,
    "idioma-zh": 12,
    "voces-de": 1,
    "voces-en": 10,
    "voces-es": 10,
    "voces-pl": 4,
    "docs-es": 21,
    "sonidos-alternativo": 19,
    "sonidos-envolvente": 19,
    "sonidos-realista": 19,
    "sonidos-retro": 19,
    "mod-bahia_del_ocaso": 19,
    "mod-costa_dorada": 19,
    "mod-el_diablo": 12,
    "mod-isla_de_los_vientos": 19,
    "mod-motor_y_asfalto": 19,
    "mod-nadie_salio_del_muelle": 3,
    "mod-new_calder": 10,
    "mod-noches_de_neon": 19,
    "mod-oficios_y_recados": 19,
    "mod-penas_altas": 19,
    "mod-rocaviva": 11,
    "mod-san_damian": 3,
    "mod-tierra_mansa": 6,
    "mod-valdeolmos": 19,
    "mod-marisma_negra": 11,
    "sonidos-alquimia": 6,
    "sonidos-genny": 14,
    "sonidos-modelado-fisico": 9
}
# Estos cuatro archivos llevan -text en .gitattributes para conservar el SHA-256.
FINES_DE_LINEA = {
    "componentes_extra/sonidos_genny/pack/CREDITOS.txt",
    "componentes_extra/sonidos_alquimia/pack/CREDITOS.txt",
    "componentes_extra/sonidos_modelado_fisico/pack/CREDITOS.txt",
    "componentes_extra/sonidos_modelado_fisico/pack/pack.json",
}


def _sha(datos):
    return hashlib.sha256(datos).hexdigest()


def _unicos(pares):
    d = dict(pares)
    if len(d) != len(pares):
        raise ValueError("Clave repetida en el manifiesto")
    return d


def verificar(datos):
    """No interpretar ninguna entrada sin autenticar el documento completo."""
    if not 0 < len(datos) <= A.MAX_MANIFIESTO:
        raise ValueError("Tamaño de manifiesto no permitido")
    m = json.loads(datos.decode("utf-8-sig"), object_pairs_hook=_unicos)
    if not isinstance(m, dict) or m.get("formato") != 1 or "edicion" in m:
        raise ValueError("Se requiere el manifiesto del autor")
    firma = base64.b64decode(m.get(A.CAMPO_FIRMA, ""), validate=True)
    mensaje = A.serializar_canonico(m)
    if not any(ed25519.verificar(bytes.fromhex(k), mensaje, firma) for k in A.CLAVES_PUBLICAS):
        raise ValueError("Firma del autor no válida")
    paquetes = {}
    for fila in m["componentes"]:
        cid, tipo, v = fila["id"], fila["tipo"], fila["version"]
        if (cid not in MINIMAS or cid in paquetes or tipo != ("documentacion" if cid == "docs-es" else cid.split("-")[0])
                or type(v) is not int or v < MINIMAS[cid] or fila.get("requiere_juego") != VERSION):
            raise ValueError(f"Identidad o versión de componente no prevista para {VERSION}: {cid}")
        nombre = f"{cid}_{v}.zip"
        if (fila["file"] != nombre or fila.get("espejos", {}).get("github") != URL + nombre
                or not re.fullmatch("[0-9a-f]{64}", fila["sha256"])
                or type(fila["size"]) is not int or not 0 < fila["size"] <= C.MAX_COMPONENTE):
            raise ValueError("Paquete no permitido: " + cid)
        paquetes[cid] = fila
    if paquetes.keys() != MINIMAS.keys():
        raise ValueError("Faltan componentes: " + str(sorted(MINIMAS.keys() - paquetes.keys())))
    return paquetes


class _Github(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        CC.validar_url(newurl, "autor", redireccion=True)
        if not newurl.startswith(URL) and urllib.parse.urlsplit(newurl).hostname not in {
                "release-assets.githubusercontent.com", "objects.githubusercontent.com"}:
            raise ValueError("Redirección ajena a GitHub")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _abrir(url):
    if not url.startswith(URL):
        raise ValueError("URL de componente no permitida")
    CC.validar_url(url, "autor")
    req = urllib.request.Request(url, headers={"User-Agent": "PuertoBravo-Componentes"})
    return urllib.request.build_opener(_Github).open(req, timeout=90)


def _descargar(fila, temporal, abrir):
    ruta = temporal / fila["file"]
    for intento in range(3):
        sha = hashlib.sha256()
        total = 0
        try:
            with abrir(URL + fila["file"]) as respuesta, ruta.open("wb") as f:
                while bloque := respuesta.read(1024 * 1024):
                    total += len(bloque)
                    if total > fila["size"]:
                        raise ValueError("ZIP mayor de lo firmado: " + fila["id"])
                    sha.update(bloque)
                    f.write(bloque)
        except OSError:
            if intento == 2:
                raise
            time.sleep(2 ** intento)
            continue
        if total != fila["size"] or sha.hexdigest() != fila["sha256"]:
            raise ValueError("Tamaño o SHA-256 incorrecto: " + fila["id"])
        return ruta


def _archivo(raiz, rel):
    fichero = raiz / rel
    if (".." in Path(rel).parts or not fichero.is_file() or fichero.stat().st_size == 0
            or fichero.resolve() != fichero or not fichero.is_relative_to(raiz)):
        raise ValueError("Falta el archivo de la fusión o hay un enlace: " + rel)
    return fichero


def _escribir(raiz, rel, datos):
    destino = raiz / rel
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("xb") as f:
        f.write(datos)


def _extra(cid, rel):
    if cid == "mod-marisma_negra":
        prefijo = "componentes_extra/mod_marisma_negra/"
        if rel == "data/mods/marisma_negra.pbm":
            return prefijo + "_paquete/marisma_negra.pbm"
        if re.fullmatch(r"data/idiomas/[a-z]{2}/mods/marisma_negra\.json", rel):
            return "traduccion/" + rel.removeprefix("data/idiomas/")
        if re.fullmatch(r"data/voces/marisma_negra_(es|en|pl|de)/[^/]+\.ogg", rel):
            return prefijo + rel.removeprefix("data/")
    else:
        pack = cid.removeprefix("sonidos-").replace("-", "_")
        prefijo = f"data/sonidos/{pack}/"
        if rel.startswith(prefijo) and rel.endswith((".flac", ".ogg", ".txt", ".json")):
            return f"componentes_extra/sonidos_{pack}/pack/" + rel.removeprefix(prefijo)
    raise ValueError("Archivo inesperado en " + cid + ": " + rel)


def _incluir(raiz, salida, cid, rel, datos):
    fuente = _extra(cid, rel)
    original = _archivo(raiz, fuente).read_bytes()
    if original != datos:
        if fuente not in FINES_DE_LINEA or original.replace(b"\r\n", b"\n") != datos.replace(b"\r\n", b"\n"):
            raise ValueError("El componente incluido difiere de los bytes firmados: " + fuente)
        _escribir(salida, fuente, datos)
    return {"fuente": fuente, "sha256": _sha(datos)}


# Archivos por paquete en el registro de la etiqueta, con componente.json para
# cada idioma. Es un límite inferior, no una fuente de huellas ni de versiones.
CANTIDADES = {
    "idioma-en": 10, "idioma-pt": 10, "idioma-pl": 10, "idioma-vi": 10,
    "idioma-ru": 7, "idioma-zh": 11, "docs-es": 6,
    "voces-en": 2749, "voces-es": 2794, "voces-pl": 2356,
    "sonidos-genny": 871, "sonidos-alquimia": 1156, "sonidos-modelado-fisico": 1085,
    "mod-marisma_negra": 407,
    **{"sonidos-" + k: 871 for k in ("alternativo", "envolvente", "realista", "retro")},
}


def _comprobar_fuente(raiz, fila, rel, datos, salida):
    """Contrasta con la fusión. La base siempre registra el original firmado."""
    cid, tipo = fila["id"], fila["tipo"]
    sufijo = cid.split("-", 1)[1]
    if tipo in ("documentacion", "idioma") and re.fullmatch(r"data/docs/[^/]+_" + sufijo + r"\.html", rel):
        _archivo(raiz, rel)  # La edición conserva sus propios manuales y novedades.
        return
    if tipo == "idioma" and re.fullmatch(f"data/idiomas/{sufijo}/" + r"[^/]+\.json", rel):
        remoto = json.loads(datos)
        if rel.endswith("/" + FICHA_IDIOMA):
            if remoto != {k: fila[k] for k in ("id", "version", "requiere_juego")}:
                raise ValueError("Identidad de idioma incorrecta: " + rel)
            return  # Solo se genera al compilar.
        local = json.loads(_archivo(raiz, rel).read_bytes())
        if CC._es_catalogo(rel):
            originales = remoto.get("textos", remoto)
            fusion = local.get("textos", local)
            if (not isinstance(originales, dict) or not isinstance(fusion, dict)
                    or not originales or not fusion or not (originales.keys() & fusion.keys())
                    or len(datos) > CC.MAX_CATALOGO_JSON):
                raise ValueError("Falta fusionar el catálogo: " + rel)
            faltan = originales.keys() - fusion.keys()
            if faltan:
                # Solo añade las frases del original ausentes en la edición.
                for clave in sorted(faltan):
                    fusion[clave] = originales[clave]
                combinado = _json(local)
                if len(combinado) > CC.MAX_CATALOGO_JSON:
                    raise ValueError("El catálogo combinado excede el límite: " + rel)
                _escribir(salida, rel, combinado)
                print(f"{rel}: {len(faltan)} textos originales recuperados")
        return
    if tipo == "mod" and rel == f"data/mods/{sufijo}.pbm":
        local = json.loads(_archivo(raiz, rel[:-4] + ".json").read_bytes())
        if cifrado.descifrar(datos) != local and cid != "mod-new_calder":
            raise ValueError("El mod fuente no coincide con el publicado: " + rel)
        return
    if tipo == "sonidos" and rel.startswith(f"data/sonidos/{sufijo}/"):
        nombre = Path(rel).name
        if nombre == "pack.pbd":
            # El empaquetado de cada compilación utiliza otra sal. El pack
            # comunitario admite entradas adicionales, que no se sobrescriben.
            remoto = cifrado.descifrar(datos)
            local = json.loads(_archivo(raiz, rel[:-4] + ".json").read_bytes())
            if not isinstance(local, dict) or not isinstance(remoto, dict) or not remoto.keys() <= local.keys():
                raise ValueError("Falta fusionar la ficha del pack: " + rel)
            return
        if nombre == "CREDITOS.txt":
            _archivo(raiz, rel)
            return
        if rel.endswith((".ogg", ".flac")) and _archivo(raiz, rel).read_bytes() == datos:
            return
    if tipo == "voces":
        if rel == f"data/phonon/reparto_{sufijo}.json":
            json.loads(_archivo(raiz, rel).read_bytes())
            return
        if (re.fullmatch(r"data/voces/[^/]+_" + sufijo + r"/[^/]+\.ogg", rel)
                or re.fullmatch(f"data/phonon/voces_{sufijo}/" + r"[^/]+\.safetensors", rel)):
            if _archivo(raiz, rel).read_bytes() == datos:
                return
    raise ValueError("Ruta no prevista o bytes sin integrar en " + cid + ": " + rel)


def _musica(raiz):
    """Mantener la referencia de música comunitaria, sin explorar música del jugador."""
    anterior = json.loads(_archivo(raiz, BASE).read_bytes())
    musica = {}
    for tipo in ("musica", "radio"):
        prefijo = f"data/{tipo}/"
        for rel, fila in anterior["archivos"].items():
            if not rel.startswith(prefijo):
                continue
            if (CC.ruta_permitida(rel, tipo) != rel or "player" in rel.casefold().split("/")
                    or not re.fullmatch("[0-9a-f]{64}", fila["sha256"])):
                raise ValueError("Entrada de música no permitida: " + rel)
            musica[rel] = fila
        if not any(rel.startswith(prefijo) for rel in musica):
            raise ValueError("Falta la base de " + tipo)
    return musica


def _paquete(raiz, salida, fila, ruta, archivos, vistos):
    cid, tipo = fila["id"], fila["tipo"]
    extras, rutas = {}, set()
    with zipfile.ZipFile(ruta) as z:
        miembros = C._comprobar_zip(z, tipo)
        if (len(miembros) < CANTIDADES.get(cid, 1)
                or sum(m.file_size for m in miembros) > A.MAX_EXPANDIDO):
            raise ValueError("Paquete incompleto o demasiado grande: " + cid)
        for miembro in miembros:
            rel = CC.ruta_permitida(miembro.filename, tipo)
            if (miembro.is_dir() or rel != miembro.filename or rel.casefold() in vistos
                    or not 0 < miembro.file_size <= 128 * 1024 ** 2):
                raise ValueError("Entrada de ZIP no permitida: " + rel)
            vistos.add(rel.casefold())
            rutas.add(rel)
            datos = z.read(miembro)
            if cid in EXTRAS:
                extras[rel] = _incluir(raiz, salida, cid, rel, datos)
            else:
                _comprobar_fuente(raiz, fila, rel, datos, salida)
            archivos[rel] = CC._fila(datos, rel) if rel.endswith(".json") else {"sha256": _sha(datos)}
    if tipo == "idioma":
        prefijo = "data/idiomas/" + cid.split("-", 1)[1] + "/"
        if not {prefijo + FICHA_IDIOMA, prefijo + "textos.json"} <= rutas:
            raise ValueError("Idioma incompleto: " + cid)
    return extras


def _json(objeto):
    return (json.dumps(objeto, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def construir(raiz, salida, abrir=_abrir):
    """Solo se hace visible el resultado completo, en una ruta que no existía."""
    raiz, salida = Path(raiz).resolve(strict=True), Path(salida)
    if salida.is_symlink() or salida.exists() or salida.resolve().is_relative_to(raiz):
        raise ValueError("La salida debe ser una ruta nueva fuera del código fuente")
    salida = salida.resolve()
    with abrir(URL + C.ARCHIVO) as respuesta:
        crudo = respuesta.read(A.MAX_MANIFIESTO + 1)
    paquetes = verificar(crudo)
    huella = _sha(crudo)
    versiones = {cid: fila["version"] for cid, fila in paquetes.items()}
    previas = json.loads(_archivo(raiz, INCLUIDOS).read_bytes())["versiones_autor"]
    if any(versiones.get(cid, 0) < v for cid, v in previas.items()):
        raise ValueError("No se admite retroceder componentes")
    with tempfile.TemporaryDirectory(dir=salida.parent) as carpeta:
        temporal = Path(carpeta)
        # Antes de abrir el primer ZIP deben coincidir todos los tamaños y SHA.
        zips = {cid: _descargar(f, temporal, abrir) for cid, f in paquetes.items()}
        arbol = temporal / "arbol"
        archivos = _musica(raiz)
        incluidos, recibos = {}, {}
        vistos = {rel.casefold() for rel in archivos}
        for cid, fila in paquetes.items():
            extras = _paquete(raiz, arbol, fila, zips[cid], archivos, vistos)
            if extras:
                incluidos[cid] = {"tipo": fila["tipo"], "version": fila["version"], "archivos": extras}
            recibos[cid] = {k: fila[k] for k in ("version", "file", "size", "sha256")}
        # No se atribuye al juego completo la huella de un ZIP de componentes.
        origen = {"version_base": VERSION, "fuente": FUENTE, "manifiesto": URL + C.ARCHIVO,
                  "sha256": huella, "paquetes": recibos}
        _escribir(arbol, BASE, _json({"formato": 1, "version_base": VERSION,
                                     "autor_publicado": origen, "archivos": archivos}))
        _escribir(arbol, INCLUIDOS, _json({"formato": 1, "version_base": VERSION,
                                          "manifiesto_sha256": huella, "componentes": incluidos,
                                          "versiones_autor": versiones}))
        arbol.rename(salida)
    return huella, len(paquetes), len(archivos)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--salida", required=True, type=Path)
    salida = p.parse_args().salida
    temporal = os.environ.get("RUNNER_TEMP")
    if (os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("GITHUB_REPOSITORY", "").lower() != "bashue1984/puertobravo"
            or not temporal or salida.resolve().parent != Path(temporal).resolve()):
        p.error("Ejecutar en GitHub Actions de la comunidad con una salida nueva bajo RUNNER_TEMP")
    firma, paquetes, entradas = construir(RAIZ, salida)
    print(f"{VERSION}: {paquetes} componentes comprobados. {entradas} entradas. SHA-256 del manifiesto: {firma}")


if __name__ == "__main__":
    main()
