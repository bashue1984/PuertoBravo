"""Controles de las redes y de los riesgos de la ciudad."""
from .i18n import tr


def opciones(si_no):
    return [
        si_no("desastres_urbanos", tr("Daños en varios edificios"),
              tr("Las catástrofes naturales, explosiones graves y grandes incendios pueden afectar a todo un barrio.")),
        si_no("incendios_campo", tr("Incendios forestales y de matorral"),
              tr("Activa los fuegos del monte y el peligro de tirar un puro encendido en el campo.")),
        si_no("averias_red", tr("Incendios por avería"),
              tr("El tendido deteriorado, las centrales y las líneas telefónicas pueden arder.")),
        si_no("averias_mineras", tr("Desgaste de equipos de extracción"),
              tr("Los turnos y el paso de los días desgastan las instalaciones de extracción y refino.")),
        si_no("almacenamiento", tr("Discos, nube y centros de datos"),
              tr("Activa los accesorios, los archivos y el alojamiento. Al apagarlo se suspenden los cobros y se conservan los datos.")),
        si_no("clientes_servicios", tr("Contratos de los vecinos"),
              tr("Los vecinos eligen compañías y pagan los contratos según sus ingresos disponibles.")),
        si_no("clientes_nube", tr("Clientes de la nube"),
              tr("Los vecinos y las empresas contratan almacenamiento en línea.")),
    ]
