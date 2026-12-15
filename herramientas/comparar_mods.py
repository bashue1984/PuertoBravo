"""Comparador de dos mods (1.8.6, issue 146): qué trae uno que el otro no, y qué cambia en lo que traen los dos.

Para quien hace mods: dos versiones del mismo mod, o dos mods distintos que quieres usar a la vez. Lee los dos (escritos a
mano o guardados con el editor) y dice, sección a sección, lo que solo está en uno, lo que está en los dos con cambios (y qué
campos cambian) y lo que los dos tocan a la vez, que es donde pueden chocar: si se cargan juntos, gana el que va después.

Uso:
    .venv\\Scripts\\python.exe herramientas\\comparar_mods.py mod_a.json mod_b.pbm
"""
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)


def leer(ruta):
    from juego import mundo as M
    return M._leer_json(ruta)


def _ident(x):
    return str(x.get("id") or x.get("clave") or x.get("nombre") or json.dumps(x, ensure_ascii=False, sort_keys=True)[:60]) if isinstance(x, dict) else str(x)


def comparar(a, b):
    """Devuelve las líneas del informe."""
    lineas = []
    secciones = sorted((set(a) | set(b)) - {"info"})
    for s in secciones:
        la, lb = a.get(s), b.get(s)
        if not isinstance(la, list) and not isinstance(lb, list):
            if la != lb:
                lineas.append(f"{s}: distinto en cada mod.")
            continue
        da = {_ident(x): x for x in (la or []) if isinstance(x, dict)}
        db = {_ident(x): x for x in (lb or []) if isinstance(x, dict)}
        solo_a, solo_b = sorted(set(da) - set(db)), sorted(set(db) - set(da))
        cambian = []
        for k in sorted(set(da) & set(db)):
            if da[k] != db[k]:
                campos = sorted(c for c in set(da[k]) | set(db[k]) if da[k].get(c) != db[k].get(c))
                cambian.append(f"{k} ({', '.join(campos)})")
        if solo_a or solo_b or cambian:
            lineas.append(f"Sección {s}:")
            if solo_a:
                lineas.append("  Solo en el primero: " + ", ".join(solo_a))
            if solo_b:
                lineas.append("  Solo en el segundo: " + ", ".join(solo_b))
            if cambian:
                lineas.append("  En los dos, con cambios (si se cargan juntos, gana el segundo): " + "; ".join(cambian))
    ia, ib = a.get("info") or {}, b.get("info") or {}
    for k in ("nombre", "id", "version", "formato", "requiere", "incompatible", "juego_min", "sustituye_a_proposito"):
        if ia.get(k) != ib.get(k):
            lineas.append(f"Ficha, {k}: {ia.get(k)} / {ib.get(k)}")
    return lineas or ["Los dos mods traen exactamente lo mismo."]


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 1
    print("\n".join(comparar(leer(sys.argv[1]), leer(sys.argv[2]))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
