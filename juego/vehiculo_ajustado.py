"""Lo que el truco «Ajustar tu vehículo» (menus_trucos.py) cambia en un vehículo: su velocidad máxima, su aceleración, su
frenada y su resistencia de serie.

Va con ese vehículo y solo con él: en una copia de su modelo (los demás del mismo modelo no cambian) y, al guardarlo, en
su ficha, con la clave «ajuste» (realismo.averias_a_dict). Así vuelve igual al cargar la partida, al sacarlo del garaje o
del hangar, desde Mis vehículos en otra localidad o tras volver a cargar los datos del juego, y la resistencia cuenta
con el blindaje del taller (sistemas.poner la toma del modelo).
"""
import math

# clave del modelo: (lo menos, lo más). La resistencia es la de serie: el blindaje del taller se suma encima.
LIMITES = {"vel_max": (5.0, 200.0), "acel": (0.5, 60.0), "freno": (1.0, 80.0), "salud": (50.0, 5000.0)}


def limpio(ajuste):
    """Los valores de un ajuste que valen, dentro de sus límites. Lo que venga mal en una partida guardada se descarta."""
    out = {}
    if not isinstance(ajuste, dict):
        return out
    for k, (lo, hi) in LIMITES.items():
        try:
            n = float(ajuste[k])
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        if math.isfinite(n):
            out[k] = round(max(lo, min(hi, n)), 2)
    return out


def ajuste(v):
    return limpio(getattr(v, "ajuste_truco", None))


def aplicar(v, valores):
    """Deja el vehículo con esos valores, en una copia de su modelo. Llamar antes de sistemas.poner, que calcula la
    resistencia con el blindaje a partir de la del modelo."""
    aj = limpio(valores)
    v.ajuste_truco = aj
    if aj:
        v.modelo = dict(v.modelo, **aj)


def cambiar(v, clave, paso):
    """Sube o baja un valor por pasos, dentro de sus límites. Devuelve el valor nuevo."""
    lo, hi = LIMITES[clave]
    nuevo = max(lo, min(hi, float(v.modelo.get(clave, lo)) + paso))
    aplicar(v, dict(ajuste(v), **{clave: nuevo}))
    return v.modelo[clave]


def a_dict(v, d):
    """Con la ficha del vehículo que se guarda (realismo.averias_a_dict)."""
    aj = ajuste(v)
    if aj:
        d["ajuste"] = aj


def de_dict(v, d):
    """Al poner en la calle un vehículo guardado (misvehiculos._veh_de_dict), antes de sus mejoras."""
    aplicar(v, d.get("ajuste"))
