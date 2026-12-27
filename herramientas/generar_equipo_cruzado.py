"""Dos catálogos estáticos de datos de juego. Uso desde la copia de desarrollo, sin leer perfiles."""
from pathlib import Path
import json
import sys

pb = Path(__file__).resolve().parents[1]
fs, snapshot = map(Path, sys.argv[1:])


def leer(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def datos(clave):
    return {k: v for k, v in leer(fs / "data/datos" / (clave + ".json")).items() if not k.startswith("_")}


def idiomas(raiz):
    return [leer(raiz / "data/idiomas" / idioma / "textos.json")["textos"] for idioma in ("en", "zh")]


def nombres(x, trad):
    n = x["nombre"]
    return (n, *(t.get(n) or n for t in trad))


def escribir(ruta, tablas, credito):
    lineas = ['"""' + credito, "CC BY-NC-SA 4.0. Adaptación de fichas. Sin partidas, voces ni otros recursos.",
              'Generado con herramientas/generar_equipo_cruzado.py de PuertoBravo cheats."""', '']
    for etiqueta, filas in tablas.items():
        lineas.append(etiqueta + " = {")
        for k, v in filas.items():
            lineas.append(f"    {k!r}: {v!r},")
        lineas.extend(["}", ""])
    ruta.write_text("\n".join(lineas), encoding="utf-8", newline="\n")


def frente():
    t = idiomas(fs)
    a, v, kits = {}, {}, {}
    for k, x in datos("armas").items():
        a[k] = (nombres(x, t), x["modo"], x["arquetipo"], x.get("daño", 0), x.get("alcance", x.get("alcance_lanzamiento", 2)),
                x["cadencia"], x["cargador"], x["reserva"], x.get("radio", 0), x.get("automatica", False),
                x.get("dispersion", 1), x.get("silenciada", False))
    for k, x in datos("vehiculos").items():
        puestos = tuple(dict.fromkeys(arma for seat in x["asientos"] for arma in seat.get("armas", ())))
        assert all(arma in a for arma in puestos), (k, puestos)
        v[k] = (nombres(x, t), x["categoria"], x["locomocion"], x["vida"], x["blindaje"], x["velocidad_max"],
                x.get("aceleracion", 0), puestos)
    for k, x in datos("clases").items():
        kits[k] = (nombres(x, t), tuple(x["armas"]))
    contra = {k: x["daño_vehiculo"] for k, x in datos("armas").items() if "daño_vehiculo" in x}
    escribir(pb / "juego/datos_equipo_fs.py", {"ARMAS": a, "VEHICULOS": v, "CLASES": kits, "CONTRA": contra},
             "Frente Sonoro (https://xebolax.synology.me/FrenteSonoro), de Héctor J. Benítez Corredera y colaboradores. 1.4.12.")


def puerto():
    t = idiomas(pb)
    c = leer(snapshot)
    a, v, prot, obj = {}, {}, {}, {}
    for x in c["armas"]:
        a[x["id"]] = (nombres(x, t), x["tipo"], x.get("dano", 0), x.get("alcance", 0), x.get("cadencia", 1),
                      x.get("cargador", 0), x.get("balas", 0), x.get("radio", 0), x.get("automatica", False),
                      x.get("precision", 1), x.get("ruido", 0))
    for x in c["vehiculos"]:
        familia = "helicoptero" if x.get("vuela") and x["id"] not in ("avioneta", "fl_mirlo", "lanzadera_horizonte") else (
            "caza" if x.get("vuela") else "lancha" if x.get("barco") else "blindado" if x["id"] in ("blindado", "furgon_asalto") else "jeep")
        v[x["id"]] = (nombres(x, t), familia, x["salud"], x["vel_max"], x["acel"])
    for x in c["protecciones"]:
        prot[x["id"]] = (nombres(x, t), x.get("zona", "cuerpo"), x["blindaje"], x.get("absorbe", 80))
    for x in c["objetos"]:
        obj[x["id"]] = nombres(x, t)
    escribir(fs / "juego/simulacion/datos_equipo_pb.py", {"ARMAS": a, "VEHICULOS": v, "PROTECCIONES": prot, "OBJETOS": obj},
             "Puerto Bravo, de Héctor J. Benítez Corredera y colaboradores. Edición comunitaria 1.8.10.1.")


if __name__ == "__main__":
    frente()
    puerto()
