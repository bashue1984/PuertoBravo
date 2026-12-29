"""Reliquias ficticias de los capítulos históricos y de la calle."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    titulo = tr("Reliquias de época")
    esquemas["reliquia_epoca"] = {
        "titulo": titulo,
        "resumen": lambda d: d.get("nombre", d.get("id", "")),
        "campos": [
            dict(k="id", e=tr("Identificador"), t="opcion", req=True, ops=[
                ("eco_origen", tr("Eco del origen")),
                ("eco_lago", tr("Tambor del lago")),
                ("eco_bronce", tr("Sol de bronce")),
                ("eco_jano", tr("Águila de Jano")),
                ("eco_dragon", tr("Campana del dragón")),
                ("eco_espejo", tr("Espejo de obsidiana")),
                ("eco_coro", tr("Coro de trincheras")),
                ("eco_aurora", tr("Aurora del convoy")),
                ("eco_prisma", tr("Prisma de 1929")),
                ("eco_puerto", tr("Pulso de Puerto Bravo"))]),
            dict(k="nombre", e=tr("Nombre"), t="texto", req=True),
            dict(k="alcance", e=tr("Alcance de la reliquia"), t="entero", minimo=1, maximo=100, req=True),
            dict(k="radio", e=tr("Radio del efecto"), t="entero", minimo=1, maximo=30, req=True),
            dict(k="dano", e=tr("Daño por enemigo"), t="entero", minimo=1, maximo=500, req=True),
            dict(k="maximo", e=tr("Máximo de enemigos"), t="entero", minimo=1, maximo=30, req=True),
            dict(k="cadencia", e=tr("Segundos entre usos"), t="entero", minimo=1, maximo=60, req=True),
            dict(k="precio", e=tr("Precio"), t="entero", minimo=1, maximo=1000000, req=True),
            dict(k="cargas", e=tr("Cargas por lote"), t="entero", minimo=1, maximo=100, req=True),
            dict(k="precio_cargas", e=tr("Precio de las cargas"), t="entero", minimo=1, maximo=1000000, req=True),
        ],
    }
    secciones.append(("arsenal_epocas", titulo, "reliquia_epoca"))
