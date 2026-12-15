"""Contratos de componentes en la copia compilada; solo importa módulos nativos en ejecución."""
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile

INCLUIDOS = {"mod-marisma_negra": 10, "sonidos-alquimia": 2, "sonidos-genny": 10, "sonidos-modelado-fisico": 5}
IDIOMA_EN = 19
PACKS = ("genny", "modelado_fisico", "alquimia")


def comprobar_packs(raiz, recibo, comprobar):
    from juego import componentes, packs, sintesis, voces

    voces.recoger_puente()
    serie = json.loads((raiz / "data/componentes_de_serie.json").read_bytes())
    instalados = componentes.instalados()
    comprobar(recibo, "components_native_receipts",
              all(serie["de_serie"].get(cid) == v and instalados.get(cid) == v for cid, v in INCLUIDOS.items())
              and "sonidos-modelado_fisico" not in serie["de_serie"],
              installed={cid: instalados.get(cid) for cid in INCLUIDOS})
    comprobar(recibo, "components_author_version_not_invented",
              serie["de_serie"].get("idioma-en") == IDIOMA_EN and instalados.get("idioma-en") == IDIOMA_EN)
    comprobar(recibo, "components_voice_bridge_consumed",
              not (raiz / "data/datos/voces_puente").exists()
              and (raiz / "data/voces/marisma_negra_es").is_dir()
              and (raiz / "data/voces/marisma_negra_en").is_dir())
    publicados = {p["id"]: p for p in packs.listar()}
    necesarios = packs.sonidos_del_juego()
    comprobar(recibo, "components_all_sound_packs_complete",
              bool(necesarios) and all(ident in publicados and necesarios <= set(
                  sintesis.archivos_de(str(raiz / "data/sonidos" / ident))) for ident in PACKS),
              sounds=len(necesarios), packs=list(PACKS))
    comprobar(recibo, "components_extended_pack_variants",
              all(publicados[ident]["clase"]["tipo"] == "extendido"
                  and publicados[ident]["clase"]["tomas"] > 0
                  and publicados[ident]["clase"]["lejos"] > 0
                  and publicados[ident]["clase"]["interior"] > 0
                  for ident in ("modelado_fisico", "alquimia")))


def comprobar_mundo(raiz, recibo, comprobar):
    from juego import cifrado, enlinea, mundo

    archivo = raiz / "data/mods/marisma_negra.pbm"
    mod = cifrado.leer_json(str(archivo))
    datos = mundo.cargar_datos(traducir=False)
    comprobar(recibo, "components_marisma_protected_offline",
              cifrado.esta_cifrado(str(archivo)) and mod.get("info", {}).get("sin_conexion") is True
              and not archivo.with_suffix(".json").exists() and not datos["errores_mods"])
    comprobar(recibo, "components_marisma_locally_loaded",
              "marisma_negra" in {m["id"] for m in datos["mapas"]}
              and "mn_fisga" in {a["id"] for a in datos["armas"]}
              and "mn_barca" in {v["id"] for v in datos["vehiculos"]}
              and "mn01" in {m["id"] for m in datos["misiones"]})
    mundo_red = enlinea.mundo_servidor()
    excluidos = all({r["id"] for r in mod[origen]}.isdisjoint(mundo_red[destino])
                    for origen, destino in (("mapas", "mapas"), ("armas", "armas"),
                                            ("vehiculos", "modelos"), ("misiones", "misiones")))
    lugares = {l["id"] for m in mundo_red["mapas"].values() for l in m["lugares"]}
    comprobar(recibo, "components_marisma_not_exported_online",
              excluidos and {"mn_pb_salida", "mn_mar_muelle", "joyeria_pb"}.isdisjoint(lugares)
              and "gas_pimienta" not in mundo_red["armas"])
    exports = {}
    for rel in ("lib/servidor/mundo.json", "servidor/otros_sistemas/servidor/mundo.json"):
        exports[rel] = cifrado.leer_json(str(raiz / rel))
    comprobar(recibo, "components_both_packaged_world_exports",
              all(e == mundo_red for e in exports.values()),
              fingerprints={p: e["huella"] for p, e in exports.items()})
    cambiado = copy.deepcopy(datos)
    for ident in ("gas_pimienta", "mn_fisga"):
        arma = next(a for a in cambiado["armas"] if a["id"] == ident)
        arma.update(dano=9876, alcance=5432, cadencia=.123, precision=.987)
    sin_tienda = copy.deepcopy(datos)
    for mapa in sin_tienda["mapas"]:
        mapa["lugares"] = [l for l in mapa.get("lugares", []) if l["id"] != "joyeria_pb"]
    comprobar(recibo, "components_offline_and_defense_fingerprint",
              enlinea.huella_datos(cambiado) == mundo_red["huella"]
              and enlinea.huella_datos(sin_tienda) == mundo_red["huella"])
    next(a for a in cambiado["armas"] if a["id"] in mundo_red["armas"])["dano"] += 1
    comprobar(recibo, "components_online_weapon_fingerprint_control",
              enlinea.huella_datos(cambiado) != mundo_red["huella"])


def comprobar_editor(raiz, recibo, comprobar):
    from juego import cifrado, mundo, rutas
    from editor import modelo

    originales = rutas.MODS
    comprobar(recibo, "components_editor_native_compiled", cifrado.COMPILADO)
    with tempfile.TemporaryDirectory(prefix="smoke-componentes-", dir=raiz) as temporal:
        copia = Path(temporal) / "mods"
        shutil.copytree(originales, copia)
        archivo = copia / "prueba_editor.json"
        try:
            rutas.MODS = str(copia)
            cifrado.escribir_json(str(archivo), {"comidas": [{"nombre": "Pan de la prueba del editor",
                                 "precio": 1, "salud": 999}]}, cifrado=False)
            rechazado = mundo.cargar_datos()
            comprobar(recibo, "components_editor_rejects_plaintext",
                      any("prueba_editor.json" in e and "editor de mods" in e for e in rechazado["errores_mods"])
                      and not any(c["nombre"] == "Pan de la prueba del editor" for c in rechazado["comidas"]))
            mod = modelo.Mod.cargar(str(archivo))
            apartado = mod.guardar()
            aceptado = mundo.cargar_datos()
            comprobar(recibo, "components_editor_native_conversion",
                      mod.ruta.endswith(".pbm") and cifrado.esta_cifrado(mod.ruta)
                      and apartado.endswith(".json.original") and Path(apartado).is_file()
                      and not aceptado["errores_mods"]
                      and any(c["nombre"] == "Pan de la prueba del editor" for c in aceptado["comidas"]))
        finally:
            rutas.MODS = originales
            mundo.cargar_datos()
    comprobar(recibo, "components_editor_cleanup",
              rutas.MODS == originales and not copia.exists()
              and not any(c["nombre"] == "Pan de la prueba del editor" for c in mundo.cargar_datos()["comidas"]))


def ejecutar(app, pygame, recibo, comprobar, elegir):
    raiz = Path(recibo["runtime"]).resolve()
    comprobar(recibo, "components_frozen_only",
              getattr(sys, "frozen", False) and Path(sys.executable).resolve() == raiz / "PuertoBravo.exe")
    comprobar_packs(raiz, recibo, comprobar)
    comprobar_mundo(raiz, recibo, comprobar)
    comprobar_editor(raiz, recibo, comprobar)
