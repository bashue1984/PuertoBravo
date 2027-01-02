"""Cómo es la gente con más detalle: la ropa, la voz, las manos, el olor y la forma de andar de cada persona adulta.

Es el grado «detallado» de la opción «aspecto_gente» (aspecto_gente.py), para quien no ve: a la descripción completa le suma
lo que se nota estando delante. Solo de personas adultas, con respeto y sin nada íntimo.

- La voz, las manos, el olor y la forma de andar son siempre los mismos para la misma persona, y van con su edad.
- La ropa cambia: cada pocos días se pone otra cosa, más abrigada en invierno y más ligera en verano. En una localidad de
  otra época, la de entonces.

Las palabras y las frases están en data/datos/vida_cotidiana.json, sección detalle_gente; el formulario, en
editor/esquema_aspecto_gente.py.
"""
import random

from . import epocas, genero as G
from .ajustes import Ajustes
from .i18n import tr

ADULTO = 18
AJ = Ajustes("detalle_gente", {
    "ropa_dias": 2,                  # cada cuántos días se cambia de ropa
    "mayor_desde": 65,               # a partir de esta edad, la voz y el paso de una persona mayor
}, {
    "frases_detalle": [tr("Lleva {ropa}. Tiene {voz} y {manos}. Huele a {olor}. {andar}."),
                       tr("{andar}. Hoy lleva {ropa}. Habla con {voz}, tiene {manos} y huele a {olor}.")],
    "ropa_h": [tr("una camisa de cuadros con las mangas dobladas"), tr("un polo azul y unos vaqueros gastados"), tr("una camisa blanca bien planchada y un pantalón oscuro"),
               tr("una sudadera gris con capucha"), tr("una camiseta lisa y unas zapatillas de correr"), tr("una americana de lino sobre una camiseta"),
               tr("un mono de trabajo con las rodillas gastadas"), tr("un jersey fino de rayas")],
    "ropa_m": [tr("una blusa blanca y unos vaqueros"), tr("un vestido azul a media pierna y unas sandalias planas"), tr("una camisa de cuadros con las mangas dobladas"),
               tr("una falda larga y una camiseta lisa"), tr("una sudadera gris con capucha"), tr("un traje de chaqueta oscuro"),
               tr("unos pantalones anchos y unas zapatillas de correr"), tr("un jersey fino de rayas")],
    "ropa_frio": [tr("un abrigo largo y una bufanda de lana"), tr("un chaquetón marinero abrochado hasta arriba"), tr("un plumas que cruje al moverse"),
                  tr("un jersey gordo de cuello alto"), tr("una gabardina y unas botas"), tr("una cazadora de cuero que también cruje"), tr("un gorro de lana y unos guantes")],
    "ropa_calor": [tr("una camisa de manga corta con estampado de flores"), tr("unas bermudas y una camiseta de tirantes"), tr("una camisa de lino muy ligera"),
                   tr("un sombrero de paja y unas alpargatas"), tr("una camiseta de colores y unas chanclas que se oyen al andar")],
    "ropa_epoca": [tr("un traje de chaqueta con un sombrero a juego"), tr("ropa de trabajo remendada, muy limpia"), tr("un abrigo largo de paño con botones grandes"),
                   tr("una camisa de cuello duro y zapatos de charol"), tr("una gorra de paño y una chaqueta de pana")],
    "voces": [tr("la voz grave y tranquila"), tr("la voz clara y alegre"), tr("la voz algo ronca"), tr("la voz suave, casi en susurros"), tr("la voz fuerte, de quien habla desde lejos"),
              tr("la voz un poco nasal"), tr("la voz cálida, de locución de radio"), tr("la voz rápida, comiéndose el final de las palabras")],
    "voces_mayor": [tr("la voz cascada y pausada"), tr("la voz grave, con un hilo de aire al final"), tr("la voz clara para su edad"), tr("la voz temblorosa y dulce"), tr("la voz ronca de toda una vida")],
    "manos": [tr("las manos grandes y ásperas"), tr("las manos finas y frías"), tr("las manos pequeñas y cuidadas"), tr("las manos fuertes, con algún callo"), tr("las manos largas, que mueve mucho al hablar"),
              tr("las manos calientes y el apretón firme")],
    "olores": [tr("jabón y a ropa recién lavada"), tr("colonia fresca"), tr("café"), tr("crema de manos"), tr("tabaco y a caramelo de menta"), tr("madera y a barniz"), tr("salitre, como quien vive junto al muelle"),
               tr("un perfume dulce, sin pasarse"), tr("champú de manzanilla"), tr("pan recién hecho")],
    "andares": [tr("Camina deprisa, con pasos cortos"), tr("Anda despacio, sin ninguna prisa"), tr("Pisa fuerte y se le oye llegar"), tr("Camina con mucha ligereza, casi sin ruido"),
                tr("Arrastra un poco los pies"), tr("Anda muy derech[o|a], con paso firme"), tr("Se balancea un poco al andar, como la gente del mar"), tr("Anda con una cojera muy leve")],
    "andares_mayor": [tr("Anda despacio, apoyándose en un bastón"), tr("Camina encorvad[o|a] y con pasos cortos"), tr("Anda derech[o|a] y a buen paso para su edad"), tr("Se para cada poco a tomar aire")],
})


def _estacion(p):
    """«frio», «calor» o nada, según la estación de la partida."""
    e = p.cl_estacion() if hasattr(p, "cl_estacion") else None
    return {"invierno": "frio", "verano": "calor"}.get(e["id"], "") if e else ""


def _lista_ropa(p, g):
    """La ropa que puede llevar hoy: la de siempre, y con el frío o el calor también la de la estación."""
    if epocas.en_otra(p):
        return AJ.lista("ropa_epoca")
    de_estacion = _estacion(p)
    return AJ.lista("ropa_" + de_estacion) if de_estacion else AJ.lista("ropa_m" if g == "m" else "ropa_h")


def describir(p, semilla, g, edad):
    """Lo que se suma a la descripción completa de una persona adulta. De un menor, nada."""
    if edad < ADULTO:
        return ""
    g = g if g in ("h", "m") else "h"
    fijo = random.Random("detalle:" + semilla)
    mayor = edad >= AJ("mayor_desde")
    voz, andar = fijo.random(), fijo.random()
    voces, andares = AJ.lista("voces_mayor" if mayor else "voces"), AJ.lista("andares_mayor" if mayor else "andares")
    manos, olor = fijo.choice(AJ.lista("manos")), fijo.choice(AJ.lista("olores"))
    turno = int(getattr(p, "dia", 0)) // max(1, AJ.entero("ropa_dias"))
    ropa = random.Random(f"ropa:{semilla}:{turno}").choice(_lista_ropa(p, g))
    t = AJ.frase("frases_detalle", rng=fijo, ropa=ropa, voz=voces[int(voz * len(voces))], manos=manos, olor=olor, andar=andares[int(andar * len(andares))])
    return G.resolver(t, g)
