"""Los protagonistas que tienen a su padre vivo y la historia de serie, que se escribió para Dani, huérfana o huérfano de padre.

Sam, Ariel o Pau llaman a su padre por teléfono, así que la tumba del Cementerio de la Alameda no puede ser la suya: para quien
tiene al padre vivo, el taxista de la ciudad fue su abuelo. Los textos que hablan de él están por parejas en los datos
(familia_mas.json, textos_padre_vivo): «texto», el de la historia, y «vivo», cómo se dice entonces. Una frase que cambia no
suena con la grabación de la otra: la lee el lector.

También vale para quien hereda de un protagonista que se retiró: su padre está vivo y su abuelo, en la Alameda.
"""
import random

from .ajustes import hueco

TEXTOS = {}


def configurar(d):
    TEXTOS.clear()
    for x in (d or {}).get("textos_padre_vivo") or []:
        if isinstance(x, dict) and str(x.get("texto") or "").strip() and str(x.get("vivo") or "").strip():
            TEXTOS[str(x["texto"])] = str(x["vivo"])


def vivo(j):
    """¿Tiene a su padre vivo este jugador? Lo dice su familia, con la opción «Tu familia» puesta o no."""
    from . import familia_prota  # familia carga justicia y los menús del museo vuelven aquí
    return any(familia_prota.rol_de(x) == "progenitor" and x.get("genero") != "m" and not x.get("difunto") for x in familia_prota.de_jugador(j))


def texto(j, t):
    """El texto, tal como se dice a este jugador."""
    return TEXTOS[t] if isinstance(t, str) and t in TEXTOS and vivo(j) else t


def frase(j, aj, clave, **kw):
    """Una frase al azar de unos ajustes, como se le dice a este jugador, con sus huecos rellenos."""
    return hueco(texto(j, random.choice(aj.lista(clave))) if aj.lista(clave) else "", **kw)


def cambia(j, t):
    """¿Se le dice de otra manera que la grabada?"""
    return isinstance(t, str) and t in TEXTOS and vivo(j)
