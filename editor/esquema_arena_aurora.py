"""El editor comparte los rivales con la arena y el circuito de luces."""
from juego.i18n import tr


def agregar(esquemas, secciones):
    titulo = tr("Rivales de la arena de Aurora")
    esquemas["rival_aurora"] = dict(titulo=titulo, campos=[
        dict(k="id", e=tr("Identificador"), t="texto", req=True,
             ayuda=tr("Cada rival conserva su clasificación con este identificador.")),
        dict(k="nombre", e=tr("Nombre"), t="texto", req=True),
        dict(k="historia", e=tr("Presentación del rival"), t="texto", req=True),
        dict(k="secuencia", e=tr("Secuencia de señales"), t="texto", req=True, defecto="rcb",
             ayuda=tr("Escribe de tres a treinta y dos letras. Rayo, r. Carga, c. Barrera, b. Incluye las tres en minúsculas.")),
        dict(k="escudo", e=tr("Escudo inicial del rival"), t="entero", req=True, minimo=1, maximo=300, defecto=100),
        dict(k="golpe", e=tr("Pérdida de escudo por fallo"), t="entero", req=True, minimo=1, maximo=100, defecto=25),
        dict(k="premio", e=tr("Premio inicial por victoria"), t="entero", req=True, minimo=1, maximo=1000000, defecto=150),
    ])
    secciones.append(("arena_aurora", titulo, "rival_aurora"))
