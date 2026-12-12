"""El piloto del GPS en todos los vehículos (issue 156): barcos, lanchas, helicópteros y avionetas, no solo en tierra.

El piloto del GPS de los coches (conduccion.py) va por las calles. Para lo que navega o vuela ya había un piloto, solo con
sus trucos (trucos_mundo.pilotar): el barco va solo hasta el destino rodeando la tierra, y el aparato en el aire vuela
hasta él y se para encima. Con la opción «piloto_todos», que es lo de serie, ese piloto funciona sin trucos: se pone
igual, con la Y, y se marca el destino en el GPS. Despegar y aterrizar siguen siendo cosa tuya; en una travesía en vuelo
entre localidades está su propio piloto automático, el Tabulador.
"""
from .i18n import tr


def activo(p):
    try:
        return p.cfg["piloto_todos"] is True
    except (KeyError, TypeError):
        return True


def aviso_y(p, v):
    """Lo que se dice al poner el piloto del GPS con la Y en el agua o en el aire. None si no es para esto."""
    if not activo(p):
        return None
    if v.modelo.get("vuela"):
        texto = tr("Piloto del GPS activado: ya en el aire, el aparato vuela solo hasta el destino que marques y se para encima. Para aterrizar, la F. "
                   "Las flechas te devuelven el mando.")
        if p.vuelo_real():
            texto += " " + tr("En las travesías entre localidades está el piloto automático del vuelo, con el Tabulador.")
        return texto
    return tr("Piloto del GPS activado: el barco navega solo hasta el destino que marques en el GPS, rodeando la tierra. Las flechas y Espacio te devuelven el mando.")


def opciones(si_no):
    return [si_no("piloto_todos", tr("El piloto del GPS también en barcos y aeronaves"),
                  tr("Con sí, que es lo de serie, el piloto del GPS, que se pone con la Y, lleva también los barcos, las lanchas, los helicópteros y las avionetas: "
                     "marca un destino en el GPS y el barco navega solo hasta él rodeando la tierra, o el aparato, ya en el aire, vuela hasta él y se para encima. "
                     "Despegar y aterrizar, con la F, siguen siendo cosa tuya. Las flechas te devuelven el mando. Con no, el piloto del GPS solo conduce en tierra."))]
