"""Actualiza los contratos del chino para 1.8.7.1 desde la revisión oficial fijada.

Ejecutar desde la raíz, con el commit oficial disponible en Git, antes de
actualizar_idiomas_comunidad.py. Nunca escribe en los componentes firmados.
"""
import hashlib
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess


AUTOR = "2550d60e2ffb1533e3cc34013c841c692419b203"
IDIOMA = Path("data/idiomas/zh")
DOCS = Path("data/docs")
DATOS = Path("pruebas/datos")
GENERADOS = re.compile(r"<!-- (TECLAS|ORDENES|OPCIONES):INICIO -->.*?<!-- \1:FIN -->", re.S)
NOVEDADES = {
    "en": "ea0af5ecab2efc85d9a9cd127f40d507c5eb79ff74fa9d8341a38a8f87ef2b46",
    "es": "b36d42a63132661dbd9b645ea44bf4c28afed5616575dce1787b357db9211dc1",
    "zh": "1c126b26c9e3e5f54fbf5a4c13fd096209c7fd749903bc47c067a9af069d7895",
}


def oficial(ruta):
    datos = subprocess.check_output(["git", "show", f"{AUTOR}:{ruta.as_posix()}"])
    return datos.decode("utf-8-sig").replace("\r\n", "\n")


def firma(texto):
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def firma_json(valor):
    return firma(json.dumps(valor, ensure_ascii=False, sort_keys=True, separators=(",", ":")))


def guardar(ruta, datos):
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def catalogo(contrato):
    ruta = IDIOMA / "textos.json"
    original = json.loads(oficial(ruta))["textos"]
    trabajo = Path("traduccion/zh/zh.json")
    archivos = {p: json.loads(p.read_bytes()) for p in (ruta, trabajo)}
    textos = archivos[ruta]["textos"]
    if textos != archivos[trabajo]["textos"]:
        raise ValueError("El catálogo y la traducción de trabajo no coinciden")
    # El catálogo del autor prevalece en las coincidencias nuevas. No tocar
    # ninguna otra clave ni los metadatos de los archivos de trabajo.
    cambios = {k: v for k, v in original.items() if textos.get(k) != v}
    if cambios:
        for archivo, datos in archivos.items():
            datos["textos"].update(cambios)
            guardar(archivo, datos)
        print("Entradas oficiales recuperadas en el catálogo y la copia de trabajo:", len(cambios))
    origen = json.loads(Path("traduccion/origen.json").read_bytes())
    suplementos = {}
    for modulo in sorted((IDIOMA / "mods").glob("*.json")):
        datos = json.loads(modulo.read_bytes())
        entradas = datos["textos"]
        # El motor conserva la traducción del catálogo principal ante una
        # coincidencia. La copia opcional debe ofrecer la misma traducción.
        comunes = {k: textos[k] for k, v in entradas.items() if k in textos and textos[k] != v}
        if comunes:
            entradas.update(comunes)
            guardar(modulo, datos)
            print("Coincidencias actualizadas en", modulo.name, len(comunes))
        suplementos.update(entradas)
    extras = {k: textos[k] for k in sorted(textos.keys() - original.keys())}
    pendientes = sorted(k for k in origen if not textos.get(k))
    ejemplos = [k for k in contrato["ejemplos_sin_traducir"] if k in pendientes and k not in suplementos]
    if len(ejemplos) < 3:
        ejemplos.extend(k for k in pendientes if k not in ejemplos and k not in suplementos and "{" not in k)
    if len(ejemplos) < 3 or not extras:
        raise ValueError("Revisar la cobertura comunitaria parcial del chino")
    contrato.update(cantidad_oficial=len(original), firma_catalogo_oficial=firma_json(original),
                    adiciones_revisadas=extras, comunidad_sin_traducir=pendientes,
                    claves_antiguas_conservadas=sorted(textos.keys() - origen.keys()),
                    ejemplos_sin_traducir=ejemplos[:3])
    print("Chino. Oficiales:", len(original), "adiciones:", len(extras), "pendientes:", len(pendientes))


class Documento(HTMLParser):
    def __init__(self, texto):
        super().__init__()
        self.etiquetas, self.ids = [], set()
        self.feed(GENERADOS.sub("", texto))
        self.close()

    def handle_starttag(self, tag, attrs):
        self.etiquetas.append(("", tag))
        if "id" in dict(attrs):
            self.ids.add(dict(attrs)["id"])

    def handle_endtag(self, tag):
        self.etiquetas.append(("/", tag))


def titulos(texto):
    return [[n, html.unescape(re.sub(r"<[^>]+>", "", t)).strip()]
            for n, t in re.findall(r"<(h[1-6])\b[^>]*>(.*?)</\1>", texto, re.S)]


def extraer(texto, patron, huella=None):
    coincidencias = re.findall(patron, texto, re.S)
    if len(coincidencias) != 1 or (huella and firma(coincidencias[0].strip()) != huella):
        raise ValueError(f"Revisar el bloque {patron}")
    return coincidencias[0]


def manual(datos):
    en, zh = DOCS / "manual_en.html", DOCS / "manual_zh.html"
    ingles, chino = en.read_text(encoding="utf-8"), zh.read_text(encoding="utf-8")
    base_en = oficial(en)
    etiquetas = Documento(oficial(zh)).etiquetas
    comunidad, base = Documento(ingles), Documento(base_en)
    parrafos = datos["parrafos_chinos_comunidad_exactos"]
    parrafos.append(extraer(chino, r'<p><strong>手动班次中的时间与控制\.</strong>.*?</p>',
                            "7a9e929ef127fe3a13740ca09dd0974033fa06056505c9caddf3d2992b93457f"))
    bloques = datos["bloques_chinos_comunidad_revisados"]
    for b in bloques:
        if b["id"] == "community-1-8-6-1":
            b["html_exacto"] = b["html_exacto"].replace("社区版 1.8.6.1：当前规则", "社区版 1.8.6.1")
    actual = extraer(chino, r'<section id="community-next-controls">.*?</section>',
                     "241bf129c416d4f0b1d42048688d17ee8b92c9885a743c74892ed9e23f1de5fa")
    bloques.insert(0, {"id": "community-next-controls", "html_exacto": actual,
                       "revision": "Funciones y controles de la comunidad, edición 1.8.7.1"})
    resto = chino
    for texto in [datos["aviso_chino_exacto"], *parrafos, *(b["html_exacto"] for b in bloques)]:
        if resto.count(texto) != 1:
            raise ValueError("Falta un apartado chino revisado: " + texto[:60])
        resto = resto.replace(texto, "", 1)
    if Documento(resto).etiquetas != etiquetas:
        raise ValueError("El manual chino ha perdido parte de su estructura oficial")
    anteriores = titulos(base_en)
    datos.update(cantidad_etiquetas_oficial=len(etiquetas), firma_etiquetas_oficial=firma_json(etiquetas),
                 firma_etiquetas_ingles_comunidad=firma_json(comunidad.etiquetas),
                 ids_oficiales=sorted(base.ids), titulos_oficiales=anteriores,
                 secciones_comunitarias_ingles=sorted(comunidad.ids - base.ids),
                 titulos_comunitarios_ingles=[t for t in titulos(ingles) if t not in anteriores])


def novedades(contrato):
    historial = contrato.pop("historial_conservado_1858")
    anterior = contrato["novedades_comunidad_actual"]["bloques_revisados"]
    for idioma in NOVEDADES:
        ruta = DOCS / f"novedades_{idioma}.html"
        texto, autor = ruta.read_text(encoding="utf-8"), oficial(ruta)
        extraer(texto, r'<section id="community-next-unreleased">.*?</section>', NOVEDADES[idioma])
        entradas = historial[idioma]
        entradas.insert(0, {"id": "1.8.6.1", "patron": r'<section id="community-1-8-6-1">.*?</section>',
                            "sha256": anterior[idioma]})
        # El autor corrigió la entrada china 1.8.5. Se contrasta con su copia
        # publicada en 1.8.7. Las demás huellas anteriores permanecen intactas.
        if idioma == "zh":
            entrada = next(e for e in entradas if e["id"] == "1.8.5")
            entrada["sha256"] = firma(extraer(autor, entrada["patron"]).strip())
        for version in ("1.8.7", "1.8.6"):
            patron = r"<h2>[^<]*" + re.escape(version) + r"</h2>.*?(?=<h2>|</body>)"
            entradas.append({"id": version, "patron": patron, "sha256": firma(extraer(autor, patron).strip())})
        for entrada in entradas:
            extraer(texto, entrada["patron"], entrada["sha256"])
    contrato["historial_conservado_1861"] = historial
    contrato["novedades_comunidad_actual"] = {
        "id": "community-next-unreleased", "version": "1.8.7.1", "apartados": 22,
        "parrafos": 63, "cantidad_puntos": 0, "bloques_revisados": NOVEDADES,
    }


def main():
    contrato = json.loads((DATOS / "chino_comunidad_1851.json").read_bytes())
    # Conservar por separado la auditoría de componentes de la edición anterior.
    contrato["auditoria_186"] = {k: contrato.pop(k) for k in list(contrato) if k.startswith("componente_")}
    contrato.update(version="1.8.7.1", version_base="1.8.7", upstream_commit=AUTOR)
    manual(contrato["manual"])
    novedades(contrato)
    catalogo(contrato)
    guardar(DATOS / "chino_comunidad_1871.json", contrato)


if __name__ == "__main__":
    main()
