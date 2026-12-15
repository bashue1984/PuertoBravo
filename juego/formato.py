"""Cómo se dicen las cantidades, en un solo sitio para todo el juego: el dinero, con la moneda de donde estás.

El dinero del juego son números enteros (lo que llevas, el banco, los precios de los datos): una unidad de la moneda. Cómo
se dice esa unidad lo deciden los datos (evolucion.json, sección «moneda», issue 186): su nombre en singular y en plural,
su símbolo, cuántos decimales se dicen y, si hace falta, la forma entera («{simbolo}{n}», «{n} {nombre}»). Como cualquier
entrada de los datos, puede decir dónde vale («mapas», «epocas», «perfil», juego/ambito.py): un mod de otra localidad o de
otra época pone ahí su moneda y, al llegar allí, todo se dice en ella.

Sin moneda en los datos, o con la de serie (el euro, sin decimales), todo se dice exactamente como siempre: «1 euro»,
«N euros», con las mismas frases traducidas. Con otra moneda:

- euros(n) la dice con su nombre, su símbolo y sus decimales;
- en_moneda(texto) cambia en lo que se va a decir las cantidades y la palabra «euros» que traen las frases del juego (la
  voz pasa por aquí todo lo que dice, voz.py), en el idioma del juego: así las frases de siempre, también las traducidas,
  hablan de la moneda de aquí sin tener que cambiar ni una.

Las copias locales de euros() que quedan en algunos módulos se van pasando aquí al tocar cada uno (pruebas/test_formato.py
no deja que haya más)."""
import re

from .i18n import tr

# La de serie: lo que se dice sin una moneda en los datos.
SERIE = {"nombre": "euro", "plural": "euros", "simbolo": "€", "decimales": 0, "separador_decimal": ",", "separador_miles": "", "formato": ""}
_MONEDA = dict(SERIE)
_PATRONES = {}                     # las expresiones de en_moneda, hechas una vez por moneda e idioma


def _texto(v, serie):
    return str(v).strip() if isinstance(v, (str, int, float)) and not isinstance(v, bool) and str(v).strip() else serie


def leer(c):
    """Una entrada de la sección «moneda» de los datos, con lo que falte o venga mal puesto como en la de serie."""
    c = c if isinstance(c, dict) else {}
    m = {k: _texto(c.get(k), SERIE[k]) for k in ("nombre", "separador_decimal")}
    m["simbolo"] = _texto(c.get("simbolo"), SERIE["simbolo"] if m["nombre"] in (SERIE["nombre"], tr("euro")) else "")      # otra moneda sin símbolo: ninguno
    m["plural"] = _texto(c.get("plural"), SERIE["plural"] if m["nombre"] in (SERIE["nombre"], tr("euro")) else m["nombre"])      # sin plural: el mismo nombre
    try:
        m["decimales"] = max(0, min(3, int(c.get("decimales", 0))))
    except (TypeError, ValueError):
        m["decimales"] = 0
    m["separador_miles"] = str(c.get("separador_miles") or "")[:1] if isinstance(c.get("separador_miles"), str) else ""
    m["formato"] = c.get("formato").strip() if isinstance(c.get("formato"), str) and "{n}" in c.get("formato") else ""
    return m


def configurar(d):
    """La moneda de donde estás (mundo.configurar_modulos; otra vez al cambiar de localidad si un mod tiene la suya). De
    las entradas que valen aquí, la última: la de un mod va detrás de la del juego."""
    lista = [x for x in (d.get("moneda") or []) if isinstance(x, dict)] if isinstance(d, dict) else []
    _MONEDA.clear()
    _MONEDA.update(leer(lista[-1] if lista else None))
    _PATRONES.clear()


def moneda():
    """La moneda de ahora, como la leen las pruebas y el editor."""
    return dict(_MONEDA)


def de_serie():
    """¿Se dice el dinero como siempre? Con la moneda de serie, también con su nombre ya traducido por los datos."""
    m = _MONEDA
    return (m["nombre"] in (SERIE["nombre"], tr("euro")) and m["plural"] in (SERIE["plural"], tr("euros")) and m["simbolo"] == SERIE["simbolo"]
            and not m["decimales"] and not m["formato"] and not m["separador_miles"])


def cifra(n):
    """El número de una cantidad con los decimales y los separadores de la moneda: 1500, 1.500 o 1.500,00."""
    m = _MONEDA
    dec = m["decimales"]
    try:
        v = round(float(n), dec) if dec else int(n)
    except (TypeError, ValueError):
        v = 0
    signo = "-" if v < 0 else ""
    entero = int(abs(v))
    txt = f"{entero:,}".replace(",", m["separador_miles"]) if m["separador_miles"] else str(entero)
    if dec:
        txt += m["separador_decimal"] + f"{abs(v):.{dec}f}".split(".")[1]
    return signo + txt


def _una(n):
    try:
        return abs(float(n)) == 1
    except (TypeError, ValueError):
        return False


def dinero(n):
    """Una cantidad dicha en la moneda de ahora, sea la que sea."""
    m = _MONEDA
    nombre = m["nombre"] if _una(n) else m["plural"]
    if m["formato"]:
        return m["formato"].replace("{n}", cifra(n)).replace("{simbolo}", m["simbolo"]).replace("{nombre}", nombre)
    return tr("{n} {moneda}").format(n=cifra(n), moneda=nombre)


def euros(n):
    """«1 euro» o «N euros», en unidades enteras (los decimales se cortan), con la moneda de serie; con otra, en la suya."""
    if not de_serie():
        return dinero(n)
    n = int(n)
    return tr("1 euro") if n == 1 else tr("{n} euros").format(n=n)


def _limites(palabra, patron):
    """Que la palabra no sea un trozo de otra: en los idiomas que separan las palabras con espacios."""
    if not palabra:
        return patron
    antes = r"(?<![^\W\d_])" if palabra[0].isalpha() and ord(palabra[0]) < 0x2E80 else ""
    despues = r"(?![^\W\d_])" if palabra[-1].isalpha() and ord(palabra[-1]) < 0x2E80 else ""
    return antes + patron + despues


def _patrones():
    """Lo que hay que buscar en una frase, en el idioma del juego: «N euros», «1 euro», «N €» y la palabra suelta."""
    clave = (tr("{n} euros"), tr("1 euro"))
    if clave in _PATRONES:
        return _PATRONES[clave]
    plantilla, uno = clave
    antes, _, despues = plantilla.partition("{n}") if "{n}" in plantilla else ("", "", " euros")
    num = r"(?<![\w.,])(-?\d{1,3}(?:\.\d{3})+|-?\d+)"
    pares = []
    if despues.strip():
        pares.append((re.compile(_limites(despues.strip(), re.escape(antes) + num + re.escape(despues))), "n"))
    pares.append((re.compile(num + r"\s?€"), "n"))
    palabra_uno = uno.replace("1", "", 1).strip()
    if palabra_uno:
        pares.append((re.compile(r"(?<![\w.,])" + _limites(palabra_uno, re.escape(uno))), "uno"))
    sueltas = [(despues.strip(), "plural"), (palabra_uno, "nombre"), ("€", "simbolo")]
    for palabra, que in sueltas:
        if palabra:
            pares.append((re.compile(_limites(palabra, re.escape(palabra)), re.IGNORECASE), que))
    _PATRONES[clave] = pares
    return pares


def en_moneda(texto):
    """Lo que se va a decir, con el dinero en la moneda de aquí. Con la de serie, el texto tal cual."""
    if not texto or not isinstance(texto, str) or de_serie():
        return texto
    m = _MONEDA
    for patron, que in _patrones():
        if que in ("plural", "nombre") and patron.search(m["nombre"] + " " + m["plural"]):
            continue                   # la moneda nueva lleva la palabra dentro («euros nuevos»): se deja como está
        if que == "n":
            texto = patron.sub(lambda r: dinero(int(r.group(1).replace(".", ""))), texto)
        elif que == "uno":
            texto = patron.sub(lambda r: dinero(1), texto)
        elif que == "simbolo":
            texto = patron.sub(lambda r: m["simbolo"] or m["plural"], texto)
        else:
            texto = patron.sub(lambda r, v=m[que]: v[:1].upper() + v[1:] if r.group(0)[:1].isupper() else v, texto)
    return texto
