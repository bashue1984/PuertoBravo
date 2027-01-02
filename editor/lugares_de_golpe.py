"""Añadir muchos lugares de golpe a partir de un texto: se lee la lista, se dice qué falla en cada línea, se busca sitio para
cada lugar sin pisar los que ya hay y se pueden quitar después los añadidos. Sin ventanas: están en dialogo_lugares_de_golpe.py.

Cada línea es un lugar: nombre, tipo, sitio y, detrás, lo que se quiera. Las partes van separadas por punto y coma, tabulador,
barra vertical o coma (en ese orden: manda el primero que haya en la línea). Lo de detrás se escribe «campo=valor», y una parte
sin campo es la descripción. Si la primera línea son los nombres de los campos, como en una hoja de cálculo, mandan esas columnas.
"""
import codecs
import copy
import csv
import json
import math
import re
import unicodedata
from dataclasses import dataclass, field

from juego import mundo as M
from juego.i18n import tr

from . import modelo
from .esquema import ESQUEMAS

SEPARADORES = ("\t", ";", "|", ",")
POSICIONES = (36, 62, 18, 76, 48, 30, 8)      # las mismas que prueba el juego cuando una fachada está ocupada
POS_MAXIMA = 72                               # la mayor que admite el formulario de un lugar
LADOS = ("S", "N", "O", "E")
SEPARACION = 13.0                             # metros entre dos lugares
PISADO = 3.0                                  # a menos metros, Intro solo abriría uno de los dos
SEPARACION_MAR = 120.0
LUGARES_MAXIMOS = 500                        # en una sola lista
TAMANO_MAXIMO = 4 * 1024 * 1024               # bytes del archivo que se importa
SIN_LISTA = ("lista", "objeto")
SITIO = "sitio"


@dataclass
class Nuevo:
    linea: int                                # la línea del texto de la que sale, contando desde 1
    datos: dict                               # el lugar, como lo guarda el editor
    donde: str                                # dónde ha quedado, en palabras


@dataclass
class Plan:
    nuevos: list = field(default_factory=list)          # [Nuevo]
    errores: list = field(default_factory=list)         # [(línea, frase)]
    avisos: list = field(default_factory=list)          # [(línea, frase)]


class Fallo(Exception):
    """Lo que hay mal en una línea, ya en palabras para quien la ha escrito."""


def plano(t):
    """Sin tildes, mayúsculas ni signos, para comparar lo que se escribe con los nombres."""
    t = "".join(c for c in unicodedata.normalize("NFKD", str(t).lower()) if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split()) or " ".join(str(t).lower().split())


def _campos():
    return {cp["k"]: cp for cp in ESQUEMAS["lugar"]["campos"]}


def _nombres_de_campo():
    """{lo que se puede escribir, sin tildes: clave}: la clave, la etiqueta del formulario y los nombres cortos de siempre."""
    out = {}
    for k, cp in _campos().items():
        out.setdefault(plano(cp["e"]), k)
    for k in _campos():
        out[plano(k)] = k
    for k, nombres in (("nombre", (tr("nombre"), tr("lugar"))), ("tipo", (tr("tipo"), tr("clase"))), (SITIO, (tr("sitio"), tr("barrio"), tr("dónde"), tr("zona"))),
                       ("mapa", (tr("localidad"), tr("mapa"), tr("ciudad"))), ("bloque", (tr("manzana"), tr("bloque"))), ("lado", (tr("fachada"), tr("lado"))),
                       ("pos", (tr("posición"),)), ("desc", (tr("descripción"), tr("texto"))), ("id", (tr("identificador"),))):
        for n in nombres:
            out[plano(n)] = k
    return out


# --------------------------------------------------------------------------------------------------------------- leer el texto
def leer_archivo(ruta):
    """El texto de un archivo de lista o de una hoja de cálculo guardada como texto (csv), en la codificación que traiga."""
    with open(ruta, "rb") as f:
        crudo = f.read(TAMANO_MAXIMO + 1)
    if len(crudo) > TAMANO_MAXIMO:
        raise ValueError(tr("El archivo es demasiado grande para ser una lista de lugares."))
    if crudo.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return crudo.decode("utf-16")
    if b"\0" in crudo:
        raise ValueError(tr("Ese archivo no es de texto. Guarda la lista como texto (txt) o, desde una hoja de cálculo, como csv."))
    try:
        return crudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        return crudo.decode("cp1252", "replace")


def _partes(linea):
    """Las partes de una línea y el separador que lleva."""
    sep = next((s for s in SEPARADORES if s in linea), ";")
    try:
        partes = next(csv.reader([linea], delimiter=sep, skipinitialspace=True, strict=True))
    except (csv.Error, StopIteration):                     # unas comillas sueltas dentro del texto: se corta tal cual
        partes = linea.split(sep)
    return [p.strip() for p in partes], sep


def _cabecera(partes, nombres):
    """Las claves de las columnas si la línea es una cabecera; si no, None. Tiene que estar el nombre y conocerse todas."""
    claves = [nombres.get(plano(p)) if p else "" for p in partes]
    return claves if "nombre" in claves and sum(bool(k) for k in claves) >= 2 and None not in claves else None


def filas(texto):
    """[(línea, {campo: texto}, fallo o None)], sin las vacías, los comentarios (empiezan por #) ni la cabecera."""
    nombres, out, columnas, primera = _nombres_de_campo(), [], None, True
    for n, linea in enumerate(texto.replace("\r\n", "\n").replace("\r", "\n").split("\n"), 1):
        linea = linea.strip("\ufeff ")
        if not linea.strip() or linea.lstrip().startswith("#"):
            continue
        partes, sep = _partes(linea)
        if not any(partes):
            continue
        if primera:
            primera = False
            columnas = _cabecera(partes, nombres)
            if columnas:
                continue
        try:
            out.append((n, _fila(partes, sep, columnas or ["nombre", "tipo", SITIO], nombres), None))
        except Fallo as e:
            out.append((n, {"nombre": partes[0]}, str(e)))
    return out


def _fila(partes, sep, columnas, nombres):
    d, sueltas = {}, []
    for n, p in enumerate(partes):
        k = columnas[n] if n < len(columnas) else None
        m = re.match(r"\s*([^=]{1,60}?)\s*=\s*(.*)$", p, re.S)
        escrito = nombres.get(plano(m.group(1))) if m else None
        if escrito and (k is None or n >= 1 and k in ("tipo", SITIO)):       # «campo=valor» vale también en el hueco del tipo o del sitio
            if escrito in d:
                raise Fallo(tr("«{campo}» está puesto dos veces.").format(campo=m.group(1)))
            d[escrito] = m.group(2).strip()
        elif k:
            if p:
                d[k] = p
        elif p and n >= len(columnas):
            if m and not escrito and " " not in m.group(1).strip():
                raise Fallo(tr("no existe el campo «{campo}». Los que hay son los del formulario de un lugar.").format(campo=m.group(1)))
            sueltas.append(p)
    if sueltas:
        if "desc" in d or len(sueltas) > 1 and sep != ",":
            raise Fallo(tr("sobra «{texto}». Detrás del sitio solo puede ir una descripción; lo demás se escribe campo=valor.").format(texto=sueltas[-1]))
        d["desc"] = ", ".join(sueltas)                     # separando con comas, las de la descripción son suyas
    return d


# ------------------------------------------------------------------------------------------------------------ entender un valor
def _elige(texto, opciones, que, entero=False):
    """El identificador de una lista de (identificador, nombre), escrito como sea: el identificador, el nombre o, si no se pide
    entero, un trozo del nombre si solo lo tiene uno."""
    t = plano(texto)
    limpias = [(k, plano(k), plano(n)) for k, n in opciones]
    for cual in (1, 2):
        ks = {x[0] for x in limpias if x[cual] == t}
        if len(ks) == 1:
            return ks.pop()
        if len(ks) > 1:
            raise Fallo(tr("hay varios que se llaman «{texto}» en {que}: pon su identificador ({ids}).").format(texto=texto, que=que, ids=", ".join(sorted(ks)[:5])))
    for prueba in () if entero else (lambda n: n.startswith(t + " "), lambda n: f" {t} " in f" {n} "):
        ks = [x[0] for x in limpias if prueba(x[2])]
        if len(ks) == 1:
            return ks[0]
        if ks:
            raise Fallo(tr("«{texto}» puede ser varias cosas en {que}: {ids}. Pon una de ellas.").format(texto=texto, que=que, ids=", ".join(sorted(ks)[:6])))
    raise Fallo(tr("no existe «{texto}» en {que}.").format(texto=texto, que=que))


def _numero(texto, cp):
    t = texto.strip().replace(" ", "")
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+", t) and cp["t"] == "entero":
        t = t.replace(".", "")                             # 120.000 son ciento veinte mil
    try:
        v = float(t.replace(",", "."))
    except ValueError:
        v = math.nan
    if not math.isfinite(v) or cp["t"] == "entero" and v != int(v):
        raise Fallo(tr("«{e}» tiene que ser un número, y pone «{v}».").format(e=cp["e"], v=texto))
    if "minimo" in cp and v < cp["minimo"]:
        raise Fallo(tr("«{e}» no puede ser menor que {minimo}.").format(e=cp["e"], minimo=cp["minimo"]))
    if "maximo" in cp and v > cp["maximo"]:
        raise Fallo(tr("«{e}» no puede ser mayor que {maximo}.").format(e=cp["e"], maximo=cp["maximo"]))
    return int(v) if v == int(v) else v


def _par(texto):
    m = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*(?:[,;x/]|\s)\s*(-?\d+(?:\.\d+)?)\s*", texto)
    return [int(float(x)) if float(x) == int(float(x)) else float(x) for x in m.groups()] if m else None


def _opciones_tipo(cat, mod):
    cp = _campos()["tipo"]
    return list(cp["ops"]) + [tuple(o[:2]) for o in (cp["mas"](cat, mod) if cp.get("mas") else [])]


def _valor(cp, texto, cat, mod):
    t, e = cp["t"], cp["e"]
    if t in ("entero", "decimal", "kmh"):
        return _numero(texto, cp)
    if t == "si_no":
        p = plano(texto)
        if p in (plano(tr("sí")), "si", "s", "1", "x", "true"):
            return True
        if p in (plano(tr("no")), "no", "n", "0", "false"):
            return False
        raise Fallo(tr("«{e}» tiene que ser sí o no, y pone «{v}».").format(e=e, v=texto))
    if t == "opcion":
        ops = _opciones_tipo(cat, mod) if cp["k"] == "tipo" else cp["ops"]
        return _elige(texto, ops, tr("los tipos de lugar") if cp["k"] == "tipo" else tr("las opciones de «{e}»").format(e=e))
    if t == "ref":
        return _elige(texto, cat.opciones(cp["ref"], mod), tr("las opciones de «{e}»").format(e=e))
    if t == "refs":
        ops = cat.opciones(cp["ref"], mod)
        return [_elige(x.strip(), ops, tr("las opciones de «{e}»").format(e=e)) for x in re.split(r"[+,/]", texto) if x.strip()]
    if t == "par":
        v = _par(texto)
        if v is None:
            raise Fallo(tr("«{e}» son dos números, como 3,1, y pone «{v}».").format(e=e, v=texto))
        return v
    if t in SIN_LISTA:
        raise Fallo(tr("«{e}» es una lista: créalo sin eso y ponlo después en el formulario del lugar.").format(e=e))
    return texto


# ----------------------------------------------------------------------------------------------------------------- las localidades
class Localidad:
    """Una localidad montada con todo lo que tiene ya (lo del juego, lo del mod y el transporte que añade el juego), a la que se
    le van apuntando los lugares nuevos."""

    def __init__(self, ident, cat, mod):
        self.id = ident
        crudo = copy.deepcopy(modelo._mapa_crudo(cat, mod, ident))
        base = next((m for m in cat.base["mapas"] if m.get("id") == ident), None)
        if base is not None and not crudo.get("avenidas") and not crudo.get("islas"):
            crudo = M.mezclar_mapa(copy.deepcopy(base), crudo)
        propios = []
        for l in mod.secciones.get("lugares", []):
            if l.get("mapa", "puerto_bravo") == ident and l.get("id"):
                propios.append({k: v for k, v in copy.deepcopy(modelo.empaquetar("lugar", l)).items() if k != "mapa"})
        suyos = {l["id"] for l in propios}
        crudo["lugares"] = [l for l in crudo.get("lugares") or [] if l.get("id") not in suyos] + propios
        self.mar = crudo.get("tipo") == "mar"
        if self.mar:
            crudo["lugares"] = [l for l in crudo["lugares"] if "xy" in l]
        self.mundo = M.Mar(crudo) if self.mar else M.Mundo(crudo)
        self.nombre = self.mundo.nombre
        self.puestos = [(l.x, l.y, l.nombre) for l in self.mundo.lugares.values()]
        self.nombres = {plano(l.nombre) for l in self.mundo.lugares.values()}
        self.barrios = [(b.get("id") or b["nombre"], b["nombre"]) for b in self.mundo.barrios]
        self.lugares = [(l.id, l.nombre) for l in self.mundo.lugares.values()]

    def existe(self, bloque):
        return 0 <= bloque[0] < self.mundo.NX - 1 and 0 <= bloque[1] < self.mundo.NY - 1

    def manzanas(self, barrio=None):
        """Las manzanas de un barrio, o todas."""
        return [(i, j) for i in range(self.mundo.NX - 1) for j in range(self.mundo.NY - 1)
                if barrio is None or self._id_barrio((i, j)) == barrio]

    def _id_barrio(self, bloque):
        b = self.mundo._barrio_de.get(bloque) or {}
        return b.get("id") or b.get("nombre")

    def _punto(self, d):
        l = M.Lugar(dict(d, id="?", nombre="?", tipo=d.get("tipo", "monumento")), self.mundo)
        return l.x, l.y

    def cerca(self, x, y):
        """(metros, nombre) de lo que hay más cerca de un punto."""
        return min(((math.hypot(ox - x, oy - y), n) for ox, oy, n in self.puestos), default=(math.inf, ""))

    def colocar(self, d, manzanas):
        """Le da manzana, fachada y posición al lugar en la primera de esas manzanas que esté más vacía. False si no cabe."""
        lados = [d["lado"]] if d.get("lado") else LADOS
        posiciones = [d["pos"]] if d.get("pos") is not None else [min(p, POS_MAXIMA) for p in POSICIONES]
        llenas = {b: sum(self.mundo.bloque(x, y) == b for x, y, _ in self.puestos) for b in manzanas}
        for b in sorted(manzanas, key=lambda b: llenas[b]):        # sin perder su orden entre las igual de llenas
            for lado in lados:
                for pos in posiciones:
                    prueba = {"bloque": list(b), "lado": lado, "pos": pos}
                    x, y = self._punto(prueba)
                    if self.mundo.transitable(x, y) and self.cerca(x, y)[0] >= SEPARACION:
                        d.update(prueba)
                        return True
        return False

    def colocar_en_el_mar(self, d):
        n, ancho, alto = 24, self.mundo.ancho, self.mundo.alto
        puntos = [(round((i + 0.5) * ancho / n), round((j + 0.5) * alto / n)) for i in range(n) for j in range(n)]
        puntos.sort(key=lambda p: math.hypot(p[0] - ancho / 2, p[1] - alto / 2))      # desde el centro hacia fuera
        for separacion in (SEPARACION_MAR, SEPARACION_MAR / 3):
            for x, y in puntos:
                if self.mundo.superficie(x, y) == "agua" and self.cerca(x, y)[0] >= separacion:
                    d["xy"] = [x, y]
                    return True
        return False

    def apuntar(self, d):
        """Se queda con el sitio del lugar. Fallo si no se puede pisar o si ya hay otro justo ahí."""
        x, y = self._punto(d)
        if not self.mundo.transitable(x, y):
            raise Fallo(tr("ese punto de {localidad} no se puede pisar: cae dentro de un edificio o fuera.").format(localidad=self.nombre) if not self.mar
                        else tr("ese punto de {localidad} no es agua navegable.").format(localidad=self.nombre))
        metros, otro = self.cerca(x, y)
        if metros < PISADO:
            raise Fallo(tr("en ese mismo punto ya está {otro}. Cambia la posición o quítala, y se busca un hueco solo.").format(otro=otro))
        self.puestos.append((x, y, d["nombre"]))
        self.nombres.add(plano(d["nombre"]))
        self.lugares.append((d["id"], d["nombre"]))

    def en_palabras(self, d):
        """Dónde ha quedado: «Puerto Bravo, barrio Centro, en Calle Mayor, manzana 3,1»."""
        if self.mar:
            return tr("{localidad}, en el mar, a {x} metros al este y {y} al norte").format(localidad=self.nombre, x=d["xy"][0], y=d["xy"][1])
        i, j = d["bloque"]
        barrio = (self.mundo._barrio_de.get((i, j)) or self.mundo.barrios[0])["nombre"]
        if d.get("xy"):
            return tr("{localidad}, {barrio}, dentro de la manzana {i},{j}").format(localidad=self.nombre, barrio=barrio, i=i, j=j)
        via = {"S": (self.mundo.calles, j), "N": (self.mundo.calles, j + 1), "O": (self.mundo.avenidas, i), "E": (self.mundo.avenidas, i + 1)}[d["lado"]]
        via = via[0][via[1]]
        via = via.get("nombre", "") if isinstance(via, dict) else str(via)
        return tr("{localidad}, {barrio}, en {via}, manzana {i},{j}").format(localidad=self.nombre, barrio=barrio, via=via, i=i, j=j)


class _Analisis:
    def __init__(self, cat, mod, mapa):
        self.cat, self.mod, self.mapa = cat, mod, mapa
        self.mapas = cat.opciones("mapa", mod)
        self.localidades = {}
        self.campos = _campos()
        self.ids = {k for k, _ in cat.opciones("lugar", mod)}

    def localidad(self, ident):
        if ident not in self.localidades:
            try:
                self.localidades[ident] = Localidad(ident, self.cat, self.mod)
            except (KeyError, ValueError, TypeError, IndexError, AttributeError) as e:      # un mapa del mod a medio hacer
                self.localidades[ident] = str(e)
        loc = self.localidades[ident]
        if isinstance(loc, str):
            raise Fallo(tr("la localidad «{mapa}» no se puede montar todavía: compruébala con F5 y arréglala antes.").format(mapa=ident))
        return loc

    def _sitio(self, d, texto):
        """Las manzanas en las que puede ir, según lo escrito: un barrio, una manzana, otro lugar, una localidad o «localidad: sitio»."""
        if ":" in texto:
            antes, despues = texto.split(":", 1)
            d["mapa"] = _elige(antes, self.mapas, tr("las localidades"))
            texto = despues.strip()
        loc = self.localidad(d["mapa"])
        if not texto:
            return loc.manzanas()
        bloque = _par(texto)
        if bloque is not None and not loc.mar:
            d["bloque"] = bloque
            return self._manzana(loc, bloque)
        if loc.mar:
            if bloque is None and plano(texto) not in (plano(loc.nombre), plano(loc.id)):
                raise Fallo(tr("{localidad} es mar: el sitio son sus coordenadas, como 300,450, o nada y se busca solo.").format(localidad=loc.nombre))
            if bloque is not None:
                d["xy"] = bloque
            return []
        sitios = ((loc.barrios, tr("los barrios de {localidad}").format(localidad=loc.nombre)), (loc.lugares, tr("los lugares de {localidad}").format(localidad=loc.nombre)),
                  (self.mapas, tr("las localidades")))
        fallo = None
        for entero in (True, False):                          # primero los nombres enteros: «mar» es la localidad, no un lugar con «mar» en el nombre
            for opciones, que in sitios:
                try:
                    cual = _elige(texto, opciones, que, entero)
                except Fallo as e:
                    fallo = fallo or e
                    continue
                if opciones is loc.barrios:
                    return loc.manzanas(cual)
                if opciones is self.mapas:
                    d["mapa"] = cual
                    return self.localidad(cual).manzanas()
                x, y = next((x, y) for x, y, n in loc.puestos if n == dict(loc.lugares)[cual])
                return sorted(loc.manzanas(), key=lambda b: math.hypot((b[0] + 0.5) * M.B - x, (b[1] + 0.5) * M.B - y))[:9]     # esa manzana y las de alrededor
        raise Fallo(str(fallo) + " " + tr("Los barrios son: {lista}.").format(lista=", ".join(n for _, n in loc.barrios)))

    def _manzana(self, loc, bloque):
        if not all(isinstance(x, int) for x in bloque) or not loc.existe(bloque):
            raise Fallo(tr("la manzana {i},{j} no existe en {localidad}: la última es la {ni},{nj}, y se empieza a contar en 0,0.").format(
                i=bloque[0], j=bloque[1], localidad=loc.nombre, ni=loc.mundo.NX - 2, nj=loc.mundo.NY - 2))
        return [tuple(bloque)]

    def _identificador(self, d):
        if d.get("id"):
            if not re.fullmatch(r"[a-z0-9_]+", d["id"]):
                raise Fallo(tr("el identificador «{id}» solo puede llevar minúsculas sin tilde, números y guiones bajos.").format(id=d["id"]))
            if d["id"] in self.ids:
                raise Fallo(tr("el identificador «{id}» ya lo tiene otro lugar. Quítalo y se pone uno solo.").format(id=d["id"]))
            return d["id"]
        limpio = re.sub(r"[^a-z0-9]+", "_", unicodedata.normalize("NFKD", d["nombre"]).encode("ascii", "ignore").decode().lower()).strip("_")[:40] or "lugar"
        raiz = "_".join(x for x in (modelo.prefijo(self.mod), limpio) if x)
        ident, n = raiz, 2
        while ident in self.ids:
            ident, n = f"{raiz}_{n}", n + 1
        return ident

    def lugar(self, escrito):
        """El lugar de una línea, ya colocado, y su localidad."""
        for k, e in (("nombre", tr("falta el nombre.")), ("tipo", tr("falta el tipo de lugar, detrás del nombre."))):
            if not escrito.get(k):
                raise Fallo(e)
        d = {"nombre": escrito["nombre"], "tipo": _valor(self.campos["tipo"], escrito["tipo"], self.cat, self.mod),
             "mapa": _valor(self.campos["mapa"], escrito["mapa"], self.cat, self.mod) if escrito.get("mapa") else self.mapa}
        for k, v in escrito.items():
            if k in d or k == SITIO or not v:
                continue
            cp = self.campos[k]
            if cp.get("si") and not cp["si"](dict(d, **{x: True for x in escrito if x not in d})):
                raise Fallo(tr("«{e}» no vale para un lugar de tipo {tipo}.").format(e=cp["e"], tipo=dict(_opciones_tipo(self.cat, self.mod))[d["tipo"]].lower()))
            d[k] = _valor(cp, v, self.cat, self.mod)
        d["id"] = self._identificador(d)
        manzanas = self._sitio(d, escrito.get(SITIO, ""))
        loc = self.localidad(d["mapa"])
        if loc.mar:
            if not d.get("xy") and not loc.colocar_en_el_mar(d):
                raise Fallo(tr("no queda sitio en {localidad}.").format(localidad=loc.nombre))
        elif d.get("bloque"):
            self._manzana(loc, d["bloque"])
            if not d.get("xy") and (not d.get("lado") or d.get("pos") is None) and not loc.colocar(d, [tuple(d["bloque"])]):
                raise Fallo(tr("no cabe ningún lugar más en la manzana {i},{j} de {localidad}.").format(i=d["bloque"][0], j=d["bloque"][1], localidad=loc.nombre))
        elif d.get("xy"):
            raise Fallo(tr("para una posición interior hace falta también la manzana."))
        elif not loc.colocar(d, manzanas):
            raise Fallo(tr("no queda ningún hueco libre en ese sitio de {localidad}. Prueba con otro barrio.").format(localidad=loc.nombre))
        repetido = plano(d["nombre"]) in loc.nombres
        loc.apuntar(d)
        self.ids.add(d["id"])
        return {k: d[k] for k in self.campos if k in d}, loc, repetido


def _comprobacion(plan, mod, cat):
    """Pasa la comprobación de siempre del mod con los lugares puestos y se queda con lo que es nuevo, cada cosa en su línea."""
    def problemas(m):
        return [list(x) for x in modelo.comprobar(m, cat)]
    antes = problemas(mod)
    prueba = copy.copy(mod)
    prueba.secciones = dict(mod.secciones, lugares=list(mod.secciones["lugares"]) + [n.datos for n in plan.nuevos])
    lineas = {n.datos["id"]: n.linea for n in plan.nuevos}
    malas = set()
    for cual, (lista, viejos) in enumerate(zip(problemas(prueba), antes)):
        for frase in lista:
            if frase in viejos:
                continue
            linea = next((x for i, x in lineas.items() if f"«{i}»" in frase), None)
            if linea is None:
                continue
            (plan.avisos if cual else plan.errores).append((linea, frase))
            if not cual:
                malas.add(linea)
    plan.nuevos = [n for n in plan.nuevos if n.linea not in malas]


def analizar(texto, mapa, cat, mod):
    """Lo que saldría de ese texto, sin tocar el mod. «mapa» es la localidad de las líneas que no digan otra."""
    plan = Plan()
    a = _Analisis(cat, mod, mapa)
    lineas = filas(texto)
    if len(lineas) > LUGARES_MAXIMOS:
        plan.errores.append((lineas[LUGARES_MAXIMOS][0], tr("la lista tiene {n} lugares, y de una vez caben {maximo}. Hazlo en varias veces.").format(n=len(lineas), maximo=LUGARES_MAXIMOS)))
        return plan
    fijos = {n: bool(d.get("bloque") or _par(d.get(SITIO, "").rpartition(":")[2])) for n, d, _ in lineas}
    for n, escrito, fallo in sorted(lineas, key=lambda x: not fijos[x[0]]):      # primero, los que dicen su manzana: los demás se buscan hueco
        if fallo:
            plan.errores.append((n, fallo))
            continue
        try:
            d, loc, repetido = a.lugar(escrito)
        except Fallo as e:
            plan.errores.append((n, str(e)))
            continue
        plan.nuevos.append(Nuevo(n, d, loc.en_palabras(d)))
        if repetido:
            plan.avisos.append((n, tr("en {localidad} ya hay otro lugar que se llama {nombre}.").format(localidad=loc.nombre, nombre=d["nombre"])))
    if plan.nuevos:
        _comprobacion(plan, mod, cat)
    for x in (plan.errores, plan.avisos):
        x.sort(key=lambda e: e[0])
    plan.nuevos.sort(key=lambda x: x.linea)
    return plan


def en_texto(plan, cat, mod):
    """La vista previa, en renglones: primero lo que falla, después los avisos y al final lo que se va a crear."""
    tipos = dict(_opciones_tipo(cat, mod))
    out = []

    def tanda(titulo, renglones):
        if renglones:
            out.extend([""] * bool(out) + [titulo] + renglones)
    en_linea = tr("Línea {n}: {texto}")
    tanda(tr("Líneas con errores, que no se van a crear: {n}").format(n=len({n for n, _ in plan.errores})), [en_linea.format(n=n, texto=t) for n, t in plan.errores])
    tanda(tr("Avisos, que conviene revisar: {n}").format(n=len(plan.avisos)), [en_linea.format(n=n, texto=t) for n, t in plan.avisos])
    tanda(tr("Lugares que se van a crear: {n}").format(n=len(plan.nuevos)), [en_linea.format(n=x.linea, texto=tr("{nombre}. {tipo}. {donde}.").format(
        nombre=x.datos["nombre"], tipo=tipos[x.datos["tipo"]], donde=x.donde)) for x in plan.nuevos])
    return "\n".join(out) or tr("La lista está vacía: escribe un lugar en cada línea.")


def guia(mapa, cat, mod):
    """Cómo se escribe la lista, con los barrios de esa localidad y todos los tipos."""
    try:
        loc = Localidad(mapa, cat, mod)
        barrios, localidad = ", ".join(n for _, n in loc.barrios), loc.nombre
    except (KeyError, ValueError, TypeError, IndexError, AttributeError):
        barrios, localidad = "", mapa
    sin_lista = [cp["e"] for cp in _campos().values() if cp["t"] not in SIN_LISTA and cp["k"] not in ("nombre", "tipo", "mapa", "id", "bloque", "lado", "pos", "xy", "desc")]
    return "\n".join([
        tr("Un lugar en cada línea: nombre, tipo y sitio, separados por punto y coma. También valen el tabulador, la barra vertical y la coma."),
        tr("Ejemplos:"),
        tr("Panadería La Espiga; tienda; {barrio}").format(barrio=barrios.split(", ")[0] if barrios else "3,1"),
        tr("Hostal del Puerto; hotel; 2,1; Un hostal pequeño con vistas.; precio_noche=45"),
        tr("Casa del Faro; casa; ; precio=90000; garaje=1"),
        "",
        tr("El sitio puede ser un barrio, una manzana como 3,1 (avenida y calle, contando desde cero), otro lugar, para que quede cerca, u otra localidad. "
           "Con dos puntos se dicen las dos cosas: la localidad, dos puntos y el barrio. Si lo dejas vacío, se pone donde haya hueco."),
        tr("No hace falta decir la posición exacta: se busca una fachada libre, sin pisar ningún lugar."),
        tr("Detrás del sitio puede ir una descripción y todo lo que quieras escrito campo=valor."),
        tr("Las líneas vacías y las que empiezan por almohadilla no cuentan. Si la primera línea son los nombres de las columnas, como en una hoja de cálculo, pueden ir en cualquier orden."),
        "",
        tr("Barrios de {localidad}: {lista}.").format(localidad=localidad, lista=barrios or tr("ninguno")),
        "",
        tr("Tipos de lugar. Vale el identificador o el nombre:"),
        *[f"{k}: {n}" for k, n in _opciones_tipo(cat, mod)],
        "",
        tr("Campos que se pueden añadir con campo=valor, además de desc (la descripción), mapa (la localidad), lado (N, S, E u O), pos (de 0 a 72) e id (el identificador):"),
        *[f"{k}: {cp['e']}" for k, cp in _campos().items() if cp["e"] in sin_lista],
    ])


# ------------------------------------------------------------------------------------------------------------- crear y deshacer
def crear(plan, mod):
    """Mete en el mod los lugares del plan. Devuelve la tanda, que es lo que pide «quitar»."""
    nuevos = [x.datos for x in plan.nuevos]
    mod.secciones["lugares"].extend(nuevos)
    return copy.deepcopy(nuevos)


def estado(tanda, mod):
    """De una tanda ya creada: (los que siguen en el mod, cuáles se han cambiado después, cuáles usa otra cosa del mod)."""
    ahora = {l.get("id"): l for l in mod.secciones["lugares"]}
    siguen = [l for l in tanda if l["id"] in ahora]
    cambiados = [l for l in siguen if ahora[l["id"]] != l]
    ids = {l["id"] for l in siguen}
    resto = json.dumps({k: [x for x in v if k != "lugares" or x.get("id") not in ids] for k, v in mod.secciones.items()}, ensure_ascii=False, default=str)
    return siguen, cambiados, [l for l in siguen if f'"{l["id"]}"' in resto]


def quitar(tanda, mod):
    """Quita del mod los lugares de esa tanda que sigan en él. Devuelve cuántos."""
    ids = {l["id"] for l in tanda}
    lista = mod.secciones["lugares"]
    antes = len(lista)
    lista[:] = [l for l in lista if l.get("id") not in ids]
    return antes - len(lista)
