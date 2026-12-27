"""Extrae únicamente las fichas de serie. No lee partidas ni importa módulos del otro juego."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from juego import equipo_especial, vigilancia_armas, flota_local, nave_alienigena, air_services


def mapa(clave, archivo):
    return json.loads((datos / (archivo + ".json")).read_text(encoding="utf-8-sig"))[clave]


datos = Path(__file__).resolve().parents[1] / "data" / "datos"
p = SimpleNamespace(armas_d={}, orden_armas=[])
equipo_especial.registrar(p)
p.armas_d[vigilancia_armas.ID] = vigilancia_armas.ARMA
a = mapa("armas", "armas") + mapa("armas_trucos", "trucos") + list(p.armas_d.values())
v = mapa("vehiculos", "vehiculos") + list(flota_local.SERIE) + [nave_alienigena.modelo(i) for i in nave_alienigena.FLOTA]
heli = next(x for x in v if x["id"] == "helicoptero")
for rol, clave in air_services.MODELS.items():
    v.append(dict(heli, id=clave, nombre="Helicóptero de noticias" if rol == air_services.NEWS else "Helicóptero médico"))
obj = mapa("objetos", "armas") + [dict(id=k, nombre=v[0]) for k, v in equipo_especial.EQUIPO.items()]
print(len(a),len(v),len(obj))
Path(sys.argv[1]).write_text(json.dumps(dict(armas=a, vehiculos=v, objetos=obj, protecciones=mapa("protecciones","vida")),
                                         ensure_ascii=False,indent=1),encoding="utf-8")
