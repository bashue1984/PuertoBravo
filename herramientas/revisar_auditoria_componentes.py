"""Resume las propuestas remotas sin instalarlas ni activar mods opcionales."""
import hashlib
import json
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
AUDITORIA = Path(os.environ["RUNNER_TEMP"]) / "auditoria-componentes-186"
original = json.loads((RAIZ / "data/componentes_base_comunidad.json").read_bytes())
propuesta = json.loads((AUDITORIA / "base-propuesta.json").read_bytes())
informe = json.loads((AUDITORIA / "informe.json").read_bytes())
print("METADATOS_BASE", json.dumps({k: v for k, v in original.items() if k != "archivos"}, ensure_ascii=False))
print("FILAS_BASE", len(original["archivos"]), len(propuesta["archivos"]))
for componente in informe["componentes"]:
    print("DETALLE", componente["id"], json.dumps(componente["cambios"][:8], ensure_ascii=False))
    if componente["id"].startswith("idioma-"):
        for cambio in componente["cambios"]:
            rel = cambio["fuente"]
            if not rel.endswith(".json") or not (AUDITORIA / "propuestas" / rel).is_file():
                continue
            antes = json.loads((RAIZ / rel).read_bytes())
            despues = json.loads((AUDITORIA / "propuestas" / rel).read_bytes())
            if "textos" in antes and "textos" in despues:
                a, b = antes["textos"], despues["textos"]
                nuevas = sorted(set(b) - set(a))
                retiradas = sorted(set(a) - set(b))
                cambiadas = sorted(k for k in set(a) & set(b) if a[k] != b[k])
                print("CATALOGO", rel, json.dumps(dict(nuevas=len(nuevas), retiradas=len(retiradas), cambiadas=len(cambiadas),
                    ejemplo_nuevas=nuevas[:3], ejemplo_cambiadas=cambiadas[:3]), ensure_ascii=False))
    if componente["id"].startswith("mod-"):
        for cambio in componente["cambios"]:
            rel = cambio["fuente"]
            if rel.endswith(".pbm"):
                fuente = RAIZ / (rel[:-4] + ".json")
                print("MOD_FUENTE", rel, fuente.exists())
    if componente["id"].startswith("sonidos-") and componente["cuentas"].get("nuevo", 0):
        nuevos = componente["cambios"]
        print("PACK", componente["id"], json.dumps(dict(nuevos=len(nuevos),
              ya_en_base=sum(bool(x.get("previo")) for x in nuevos), bytes=sum(x["bytes"] for x in nuevos),
              primeros=[x["ruta"] for x in nuevos[:3]]), ensure_ascii=False))
print("PROPUESTA_SHA256", hashlib.sha256((AUDITORIA / "base-propuesta.json").read_bytes()).hexdigest())
