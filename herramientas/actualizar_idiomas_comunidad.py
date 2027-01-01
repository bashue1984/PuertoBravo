"""Regenera una sola vez los datos de cobertura, sin modificar traducciones ni inventar textos.

Desde la raíz, después de integrar los idiomas, ejecutar con las dependencias
de pruebas: python -m herramientas.actualizar_idiomas_comunidad
Se revisa el resultado antes de subirlo. Nunca se ejecuta desde pytest.
"""
import json
from pathlib import Path

from juego import VERSION, VERSION_BASE
from pruebas import test_184_mando_idiomas as mando
from pruebas.idiomas_comunidad import firma

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "pruebas/datos/idiomas_comunidad_181017.json"
IDIOMAS = ("pt", "ru", "vi", "pl", "de")


def leer(ruta):
    return json.loads((RAIZ / ruta).read_bytes())


def catalogo(d):
    return d.get("textos", d)


def complementos(cod):
    textos = {}
    for ruta in sorted((RAIZ / "data/idiomas" / cod / "mods").glob("*.json")):
        textos.update({k: v for k, v in catalogo(leer(ruta)).items() if isinstance(v, str) and v})
    return textos


def detalle(cod, cat, oficial, origen, mods):
    if not oficial or not oficial.keys() <= cat.keys():
        raise ValueError(f"{cod}: faltan entradas del autor en el catálogo instalado")
    if cat != leer(f"traduccion/{cod}/{cod}.json")["textos"]:
        raise ValueError(f"{cod}: la copia de trabajo no coincide con la instalada")
    # El alemán omite tres artículos con un espacio en el catálogo oficial.
    def articulo(k, v):
        return cod == "de" and k in ("a la ", "el ", "la ") and v == oficial.get(k) == " "
    if any(not isinstance(v, str) or not v.strip() and not articulo(k, v) for k, v in cat.items()):
        raise ValueError(f"{cod}: traducción vacía")
    propios = {k: v for k, v in cat.items() if oficial.get(k) != v}
    original = {k: v for k, v in oficial.items() if k not in propios}
    pendientes = {k for k in origen if not cat.get(k)}
    ampliados = {k: mods[k] for k in sorted(pendientes & mods.keys())}
    faltan = sorted(pendientes - ampliados.keys())
    print(cod, "autor", len(original), "comunidad", len(propios),
          "suplementos", len(ampliados), "pendientes", len(faltan), flush=True)
    return {"cantidad_oficial": len(original), "firma_oficial": firma(original),
            "claves_comunidad_conservadas": sorted(propios), "firma_comunidad_conservada": firma(propios),
            "suplementos": ampliados, "sin_traducir": faltan,
            "claves_antiguas_conservadas": sorted(cat.keys() - set(origen))}


def medir(muestra_oficial, claves):
    muestra = mando._muestra_actual()
    resultados = mando._recoger_resultados(muestra)
    es = resultados["es"]["cambian"]
    if not muestra_oficial or len(es) < 300:
        raise ValueError("Muestra de mando incompleta")
    cobertura, clasificacion = {}, {}
    for cod in mando.IDIOMAS:
        xx = resultados[cod]["cambian"]
        faltan = sorted(k for k, ctx in es.items() if not all(c in xx.get(k, ()) for c in ctx))
        falsos = sorted(xx.keys() - es.keys())
        ausentes = len(set(faltan) - claves[cod])
        cobertura[cod] = {"total": len(es), "correct": len(es) - len(faltan),
                          "missing": faltan, "false_positive": falsos}
        clasificacion[cod] = {"sin_traducir": ausentes, "traducidas_sin_conversion_completa": len(faltan) - ausentes}
        print(cod, "mando", len(es) - len(faltan), "/", len(es), "falsos", len(falsos), flush=True)
    return {"muestra_oficial": muestra_oficial, "firma_muestra_comunidad": firma(muestra),
            "cantidad_muestra_comunidad": len(muestra), "cobertura_comunidad": cobertura,
            "clasificacion_omisiones": clasificacion,
            "nota": "Se conserva la muestra fija oficial 1.8.5 y se mide además la muestra completa de la comunidad 1.8.10.17."}


def main():
    previo = leer("pruebas/datos/idiomas_comunidad_181016.json")
    base = leer("data/componentes_base_comunidad.json")
    incluidos = leer("herramientas/componentes_incluidos_comunidad.json")
    if ((VERSION, VERSION_BASE) != ("1.8.10.17", "1.8.10") or base["version_base"] != VERSION_BASE
            or base["autor_publicado"]["sha256"] != incluidos["manifiesto_sha256"]):
        raise ValueError("No coincide la edición con la base de componentes verificada")
    origen = leer("traduccion/origen.json")
    historico = dict(previo["ingles_historico"])
    historico.update(catalogo(base["archivos"]["data/idiomas/en/textos.json"]["json"]))
    historico.update(leer("traduccion/en/en.json")["textos"])
    historico.update(complementos("en"))
    idiomas, claves, claves_pt = {}, {}, set()
    for cod in mando.IDIOMAS:
        ruta = f"data/idiomas/{cod}/textos.json"
        textos = leer(ruta)["textos"]
        mods = complementos(cod)
        claves[cod] = set(textos) | mods.keys()
        if cod in IDIOMAS:
            idiomas[cod] = detalle(cod, textos, catalogo(base["archivos"][ruta]["json"]), origen, mods)
        if cod == "pt":
            claves_pt = set(textos)
    antiguas = claves_pt - leer("data/idiomas/en/textos.json")["textos"].keys()
    ausentes = sorted(antiguas - historico.keys())
    if ausentes:
        raise ValueError("Faltan referencias inglesas históricas: " + repr(ausentes[:10]))
    salida = {"version": VERSION, "version_base": VERSION_BASE,
              "upstream_commit": "f10869677dbc31109fc179341f36c6cacc5167ba",
              "manifiesto_sha256": incluidos["manifiesto_sha256"],
              "idiomas": idiomas, "ingles_historico": {k: historico[k] for k in sorted(antiguas)},
              "mando": medir(previo["mando"]["muestra_oficial"], claves)}
    SALIDA.write_text(json.dumps(salida, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
