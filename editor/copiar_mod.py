"""Copiar de otro mod, sin interfaz: leer el otro mod sin fiarse de él, ver qué hace falta para que lo elegido funcione y
ponerlo en el mod que se está editando (la ventana está en dialogo_copiar_mod.py).

- Fuente: el otro mod leído. Lo que esté mal escrito se aparta y se dice; lo demás se puede copiar igual.
- planificar(): lo elegido y lo que necesita (la misión, su lugar, la localidad del lugar, sus vehículos, la misión que va
  antes...), qué hacer con lo que ya existe, los sonidos y las voces, y lo que falta.
- aplicar(): lo pone en el mod, con los identificadores nuevos y sus referencias cambiadas, y apunta los créditos. No escribe
  nada en el disco: los sonidos y las voces se copian al guardar el mod (copiar_archivos).

El otro mod puede venir de cualquiera: de él nunca sale una ruta. Los nombres de sonidos y voces solo valen si son letras,
números y guiones, se buscan solo en las carpetas del mod y se escriben solo en las de sonidos y voces de los mods."""
import copy
import filecmp
import json
import os
import re
import shutil
import zlib

from juego import ambito, cifrado, rutas, voces
from juego.i18n import tr

from . import modelo
from .esquema import ESQUEMAS, SECCIONES
from .esquema_ambito import todos_los_campos

SALTAR, SUSTITUIR, RENOMBRAR = "saltar", "sustituir", "renombrar"
MAX_MOD = 32 * 1024 * 1024               # lo que puede ocupar un mod, también ya descomprimido
MAX_ARCHIVO = 64 * 1024 * 1024           # y cada sonido o voz
_NOMBRE = re.compile(r"[A-Za-z0-9_\-]{1,120}\Z")
_ESQ = {clave: esq for clave, _, esq in SECCIONES}
TITULOS = {clave: titulo for clave, titulo, _ in SECCIONES}

# Lo que apunta a otra cosa en un campo de texto suelto, por el nombre del campo: solo cuenta si en el otro mod hay algo así.
_POR_CLAVE = {"mapa": "mapas", "mapas": "mapas", "mapas_excluidas": "mapas", "a_mapa": "mapas", "lugar": "lugares", "lugares": "lugares",
              "modelo": "vehiculos", "modelos": "vehiculos", "persona": "personas", "personas": "personas", "personaje": "personajes",
              "arma": "armas", "armas": "armas", "mision": "misiones", "misiones": "misiones", "banda": "bandas", "campo": "campos",
              "oficina": "lugares_constructor", "tipo": "tipos_lugar"}
_POR_PREFIJO = (("lugares_", "lugares"), ("modelos_", "vehiculos"), ("armas_", "armas"), ("misiones_", "misiones"))
_VARIAS = {"vendible": ("objetos", "armas"), "objeto_suceso": ("objetos", "objetos_valor"), "mapa": ("mapas",), "lugar": ("lugares",),
           "vivienda_pareja": ("viviendas_pareja",), "norma_casa": ("normas_casa",), "sonido": ("_sonido",)}
# Lo que se conoce por otro campo que no es «id»
_IDENT = ("id", "clave", "tipo", "barrio", "mapa", "nombre")
_POR_NOMBRE = ("comidas", "peces")
# Los campos de texto que el juego entiende también como una lista (misiones.py)
_EN_LISTA = ("requiere_alguna", "si_cruce")


def leer(ruta):
    """Los datos de un mod, de los dos formatos. Si no vale, ValueError con la frase que se le dice a la persona."""
    with open(ruta, "rb") as f:
        datos = f.read(MAX_MOD + 1)
    if len(datos) > MAX_MOD:
        raise ValueError(tr("Es demasiado grande para ser un mod."))
    try:
        crudo = cifrado.descifrar(datos, MAX_MOD) if datos.startswith(cifrado.MARCA) else json.loads(datos.decode("utf-8-sig"))
    except (ValueError, RecursionError, zlib.error) as e:
        raise ValueError(tr("El archivo está dañado o no es un mod.")) from e
    if not isinstance(crudo, dict):
        raise ValueError(tr("El archivo no contiene un mod: debe ser un objeto JSON."))
    return crudo


def _una_linea(v, tope=200):
    """Un texto del otro mod, para enseñarlo: una línea, sin caracteres de control y sin pasarse de largo."""
    t = " ".join("".join(ch if ch.isprintable() else " " for ch in str(v if v is not None else "")).split())
    return t if len(t) <= tope else t[:tope - 1] + "…"


def _textos_en(v):
    """Un texto, o listas de textos una dentro de otra: así se pueden escribir a mano los campos de _EN_LISTA."""
    return isinstance(v, str) or isinstance(v, list) and all(_textos_en(x) for x in v)


def _cambiar_textos(v, f):
    return [_cambiar_textos(x, f) for x in v] if isinstance(v, list) else f(v)


def _forma_correcta(nombre_esq, d):
    """¿Tiene cada campo la forma que espera el editor? Un formulario no puede abrir una lista donde va un texto."""
    if not isinstance(d.get("_extra", {}), dict):
        return False
    for cp in todos_los_campos(ESQUEMAS[nombre_esq]):
        v, t = d.get(cp["k"]), cp["t"]
        if v is None or cp["k"] in _EN_LISTA and _textos_en(v):
            continue
        if t == "lista":
            if not all(isinstance(x, dict) and _forma_correcta(cp["sub"], x) for x in v):
                return False
        elif t == "objeto":
            if not _forma_correcta(cp["sub"], v):
                return False
        elif t in ("refs", "textos", "par"):
            if not isinstance(v, list) or any(isinstance(x, (dict, list)) for x in v) or (t == "refs" and not all(isinstance(x, str) for x in v)):
                return False
        elif isinstance(v, (dict, list)) or (t in ("ref", "opcion") and not isinstance(v, (str, int, float))):
            return False
    return True


def _a_editable(clave, x):
    """Un elemento del otro mod en su forma editable, o None si está mal hecho."""
    esq = _ESQ[clave]
    try:
        json.dumps(x, ensure_ascii=False, allow_nan=False).encode("utf-8")      # lo que luego no se podría guardar
        d = modelo.desempaquetar(esq, x)
        if not isinstance(d.get("id", ""), str) or not _forma_correcta(esq, d):
            return None
        modelo.empaquetar(esq, d)
    except (TypeError, ValueError, KeyError, IndexError, AttributeError, RecursionError):
        return None
    return d


def _identidad(clave, d):
    if clave == "capitulos":
        return str(d.get("clave") or "")
    if any(cp["k"] == "id" for cp in ESQUEMAS[_ESQ[clave]]["campos"]):
        return str(d.get("id") or "")
    return next((str(d[k]) for k in _IDENT if d.get(k)), "")


def titulo(clave, d):
    return _una_linea(modelo.resumen(_ESQ[clave], d)) or _una_linea(_identidad(clave, d)) or tr("sin nombre")


class Fuente:
    """El mod del que se copia."""

    def __init__(self, ruta):
        crudo = leer(ruta)
        self.ruta = os.path.abspath(ruta)
        info = crudo.get("info") if isinstance(crudo.get("info"), dict) else {}
        self.info = {str(k): v for k, v in info.items()}
        self.nombre = _una_linea(self.info.get("nombre")) or os.path.basename(ruta).split(".")[0]
        self.danados = {}                        # {sección: cuántos no se pueden leer}
        self.elementos = {}                      # {sección: [elemento en forma editable]}
        self.de_mapa = {}                        # {posición en «lugares»: identificador de la localidad que ya lo trae dentro}
        for clave, _, _ in SECCIONES:
            self.elementos[clave] = self._leer_seccion(clave, crudo.get(clave))
        self._lugares_de_mapas()
        self.indice = {}
        for clave, lista in self.elementos.items():
            for n, d in enumerate(lista):
                for ident in {_identidad(clave, d)} | ({str(d.get("nombre") or "")} if clave == "bandas" else set()):
                    if ident:
                        self.indice.setdefault((clave, ident), (clave, n))
        self.decisiones = {}                     # {nombre de la decisión: misiones que la plantean}
        self.lineas = {}                         # {línea argumental: personajes que la juegan}
        for n, d in enumerate(self.elementos["misiones"]):
            for p in d.get("pasos") or []:
                if p.get("tipo") == "decision" and isinstance(p.get("clave"), str):
                    self.decisiones.setdefault(p["clave"], []).append(("misiones", n))
        for n, d in enumerate(self.elementos["personajes"]):
            if d.get("historia"):
                self.lineas.setdefault(str(d["historia"]), []).append(("personajes", n))

    def _leer_seccion(self, clave, v):
        if v is None:
            return []
        if clave == "capitulos":
            v = [{"clave": k, "valor": t} for k, t in v.items()] if isinstance(v, dict) else None
            buenos = [x for x in v or [] if isinstance(x["valor"], str) and _a_editable(clave, x)]
        else:
            v = v if isinstance(v, list) else None
            buenos = [d for d in (_a_editable(clave, x) if isinstance(x, dict) else None for x in v or []) if d]
        malos = 1 if v is None else len(v) - len(buenos)
        if malos:
            self.danados[clave] = malos
        return buenos

    def _lugares_de_mapas(self):
        """Los lugares que van dentro de una localidad se ofrecen también sueltos, con su localidad puesta."""
        for m in self.elementos["mapas"]:
            entero = bool(m.get("avenidas") or m.get("islas"))
            for l in m.get("lugares") or []:
                if l.get("id") and isinstance(l["id"], str):
                    if entero:
                        self.de_mapa[len(self.elementos["lugares"])] = str(m.get("id") or "")
                    self.elementos["lugares"].append(dict(copy.deepcopy(l), mapa=m.get("id")))

    def dato(self, *claves):
        return next((_una_linea(self.info[k]) for k in claves if isinstance(self.info.get(k), (str, int, float)) and str(self.info[k]).strip()), "")

    @property
    def licencia(self):
        return self.dato("licencia", "license", "licence")

    def creditos(self):
        """Los créditos que ya traía de otros, línea a línea."""
        v = self.info.get("creditos")
        return [t for t in (_una_linea(x, 400) for x in str(v).splitlines()) if t][:60] if isinstance(v, str) else []

    def ficha(self):
        """Lo que se dice del mod antes de copiar nada: quién lo ha hecho y en qué condiciones."""
        autor = self.dato("autor")
        out = [tr("Mod: {nombre}").format(nombre=self.nombre) + (", " + tr("versión {v}").format(v=self.dato("version")) if self.dato("version") else ""),
               tr("Autor: {quien}").format(quien=autor) if autor else tr("El mod no dice quién lo ha hecho.")]
        if self.dato("voces"):
            out.append(tr("Voces hechas por {quien}").format(quien=self.dato("voces")))
        out.append(tr("Licencia: {licencia}").format(licencia=self.licencia) if self.licencia else
                   tr("El mod no dice con qué licencia se reparte: si vas a publicar el tuyo, pide permiso antes a quien lo hizo."))
        out += [tr("Créditos que trae: {texto}").format(texto=t) for t in self.creditos()]
        necesita = self.info.get("requiere")
        if isinstance(necesita, list) and necesita:
            out.append(tr("Necesita estos otros mods, que no se copian: {lista}").format(lista=_una_linea(", ".join(str(x) for x in necesita))))
        for clave, n in self.danados.items():
            out.append(tr("{seccion}: {n} no se pueden traer, porque están mal hechos.").format(seccion=TITULOS[clave], n=n))
        return out


# ============================================================================ a qué apunta cada cosa
def _destinos(cp):
    """Las secciones a las que apunta un campo del esquema: (secciones, ¿es seguro que apunta a algo?)."""
    if cp["t"] in ("ref", "refs"):
        ref = cp["ref"]
        secs = _VARIAS.get(ref) or ((modelo.SECCION_DE_REF[ref],) if ref in modelo.SECCION_DE_REF else ())
        return secs, True
    if cp["t"] in ("texto", "opcion", "textos"):
        return _por_nombre(cp["k"]), False
    return (), False


def _por_nombre(k):
    if k.startswith("sonido"):
        return ("_sonido",)
    sec = _POR_CLAVE.get(k) or next((s for p, s in _POR_PREFIJO if k.startswith(p)), None)
    return (sec,) if sec else ()


def recorrer(nombre_esq, d, f):
    """Pasa por f(secciones, valor, seguro, etiqueta) todo lo de un elemento que apunta a otra cosa, y deja lo que devuelva."""
    for cp in todos_los_campos(ESQUEMAS[nombre_esq]):
        k, t = cp["k"], cp["t"]
        v = d.get(k)
        if v in modelo.VACIOS:
            continue
        if t == "lista":
            for x in v:
                recorrer(cp["sub"], x, f)
        elif t == "objeto":
            recorrer(cp["sub"], v, f)
        elif nombre_esq == "mision" and k == "capitulo":
            nuevo = str(f(("capitulos",), str(v), False, cp["e"]))
            d[k] = int(nuevo) if nuevo.isdecimal() else v
        elif k == "requiere_alguna":
            d[k] = _cambiar_textos(v, lambda t: re.sub(r"[^\s;,]+", lambda m: f(("misiones",), m.group(), True, cp["e"]), t))
        elif k == "si_clave" and isinstance(v, str):
            f(("_decision",), v, False, cp["e"])
        elif k == "si_cruce":
            _cambiar_textos(v, lambda t: [f(("_decision",), nombre, False, cp["e"]) for nombre in re.findall(r"([^\s;,:]+)\s*:", t)])
        elif nombre_esq == "mision" and k == "historia":
            f(("_linea",), str(v), False, cp["e"])
        else:
            secs, seguro = _destinos(cp)
            if secs:
                d[k] = [f(secs, x, seguro, cp["e"]) if isinstance(x, str) else x for x in v] if isinstance(v, list) else f(secs, v, seguro, cp["e"]) if isinstance(v, str) else v
    if d.get("_extra"):
        _recorrer_crudo(d["_extra"], f)


def _recorrer_crudo(d, f):
    """Lo mismo con lo que el editor no conoce, por el nombre de cada campo."""
    for k, v in d.items() if isinstance(d, dict) else enumerate(d):
        secs = _por_nombre(k) if isinstance(k, str) else ()
        if isinstance(v, str) and secs:
            d[k] = f(secs, v, False, str(k))
        elif isinstance(v, list) and secs:
            d[k] = [f(secs, x, False, str(k)) if isinstance(x, str) else x for x in v]
        elif isinstance(v, (dict, list)):
            _recorrer_crudo(v, f)


# ============================================================================ lo que ya hay en el mod que se edita
def _donde_esta(mod, clave, d):
    """Dónde tiene ya el mod algo con ese identificador (y el mismo ámbito): (lista, posición), o None."""
    ident = _identidad(clave, d)
    if not ident:
        return None
    for n, x in enumerate(mod.secciones.get(clave, [])):
        if _identidad(clave, x) == ident and ambito.clave(x, clave) == ambito.clave(d, clave):
            return mod.secciones[clave], n
    if clave == "lugares":
        for m in mod.secciones.get("mapas", []):
            for n, l in enumerate(m.get("lugares") or []):
                if l.get("id") == ident:
                    return m["lugares"], n
    return None


def _renombrable(clave, d):
    """¿Puede llevar otro nombre sin dejar de servir? Los ajustes de una parte del juego solo valen con el suyo."""
    if clave == "capitulos":
        return str(d.get("clave", "")).isdecimal()
    return clave in _POR_NOMBRE or bool(d.get("id")) and d["id"] != "general" and not _ESQ[clave].startswith("ajuste_")


class Pieza:
    """Algo que se va a traer."""

    def __init__(self, clave, n, datos, por=None):
        self.clave, self.n, self.datos, self.por = clave, n, datos, por
        self.ident = _identidad(clave, datos)
        self.accion = "nuevo"                    # nuevo | igual | saltar | sustituir | renombrar
        self.nuevo_id = ""
        self.del_juego = False                   # el juego tiene uno con ese identificador, y este lo sustituye

    @property
    def par(self):
        return self.clave, self.n

    def texto(self):
        """La línea de la lista de lo que se va a traer."""
        t = tr("{seccion}: {que}").format(seccion=TITULOS[self.clave], que=titulo(self.clave, self.datos))
        if self.ident and self.ident not in t:
            t += f" [{_una_linea(self.ident, 60)}]"
        if self.por:
            t += ", " + tr("lo necesita {quien}").format(quien=self.por)
        if self.accion == "igual":
            t += ", " + tr("ya lo tienes igual: no se toca")
        elif self.accion == "saltar":
            t += ", " + tr("ya existe en tu mod: se queda el tuyo")
        elif self.accion == "sustituir":
            t += ", " + tr("ya existe en tu mod: sustituye al tuyo")
        elif self.accion == "renombrar":
            t += ", " + tr("ya existe en tu mod: viene como {nuevo}").format(nuevo=self.nuevo_id)
        elif self.del_juego:
            t += ", " + tr("sustituye al del juego, igual que en ese mod")
        return t


class Plan:
    def __init__(self, fuente, mod, politica):
        self.fuente, self.mod, self.politica = fuente, mod, politica
        self.piezas = []
        self.sonidos = {}                        # {nombre: (archivo de origen, nombre con el que queda)}
        self.voces = []                          # [(archivo de origen, archivo de destino)]
        self.faltan = []                         # frases: lo que apunta a algo que no está en ningún sitio, los sonidos que no aparecen
        self.avisos = []

    def vienen(self):
        """Lo que entra en el mod. Un lugar elegido suelto que ya viene dentro de su localidad no se trae dos veces."""
        vale = [p for p in self.piezas if p.accion in ("nuevo", SUSTITUIR, RENOMBRAR)]
        mapas = {p.ident for p in vale if p.clave == "mapas"}
        return [p for p in vale if not (p.clave == "lugares" and self.fuente.de_mapa.get(p.n) in mapas)]

    def lineas(self):
        """Lo que se dice debajo de la lista: los archivos, lo que falta y los créditos."""
        out = [p.texto() + "." for p in self.piezas if p.accion in ("igual", SALTAR)]
        if self.sonidos:
            out.append(tr("Sonidos que se copiarán al guardar: {lista}.").format(lista=", ".join(sorted(self.sonidos))))
        if self.voces:
            out.append(tr("Voces grabadas que se copiarán al guardar: {n}.").format(n=len(self.voces)))
        out += self.avisos
        if self.faltan:
            out.append(tr("Lo que falta o no se puede traer:"))
            out += self.faltan
        out.append(tr("En los datos de tu mod, en Créditos, quedará escrito de quién es lo que traes."))
        if not self.fuente.licencia:
            out.append(tr("El mod no dice con qué licencia se reparte: si vas a publicar el tuyo, pide permiso antes a quien lo hizo."))
        return out


def planificar(fuente, elegidos, mod, cat, politica=SALTAR):
    """Lo que hay que traer para que funcione lo elegido, que es [(sección, posición en la fuente)]."""
    plan = Plan(fuente, mod, politica)
    hechos, cola, dichos = set(), [(par, None) for par in elegidos], set()
    existen = {}

    def existe(ref_secs, valor):
        """¿Lo tiene ya el juego, o el mod que se edita?"""
        for sec in ref_secs:
            if sec not in existen:
                existen[sec] = {_identidad(sec, x) for x in list(cat.elementos_base(sec)) + list(mod.secciones.get(sec, [])) if isinstance(x, dict)}
                if sec == "lugares":
                    existen[sec] |= {l.get("id") for m in mod.secciones.get("mapas", []) for l in m.get("lugares") or []}
            if valor in existen[sec]:
                return True
        return False

    def pide(par, quien):
        if par not in hechos:
            cola.append((par, quien))

    while cola:
        par, por = cola.pop(0)
        if par in hechos:
            continue
        hechos.add(par)
        clave, n = par
        pieza = Pieza(clave, n, copy.deepcopy(fuente.elementos[clave][n]), por)
        plan.piezas.append(pieza)
        sitio = _donde_esta(mod, clave, pieza.datos)
        if sitio is not None:
            tuyo = dict(sitio[0][sitio[1]])
            suyo = dict(pieza.datos)
            if clave == "lugares":
                tuyo.pop("mapa", None)
                suyo.pop("mapa", None)
            if modelo.empaquetar(_ESQ[clave], tuyo) == modelo.empaquetar(_ESQ[clave], suyo):      # como quedan en el archivo
                pieza.accion = "igual"
            elif politica == RENOMBRAR and not _renombrable(clave, pieza.datos):
                pieza.accion = SALTAR
                plan.avisos.append(tr("{que} no puede tener otro nombre: se queda el tuyo.").format(que=f"{TITULOS[clave]}, «{_una_linea(pieza.ident, 60)}»"))
            else:
                pieza.accion = politica
        if pieza.accion in ("igual", SALTAR):
            continue
        pieza.del_juego = pieza.accion == "nuevo" and bool(pieza.ident) and any(
            _identidad(clave, x) == pieza.ident for x in cat.elementos_base(clave)) and not ambito.tiene(pieza.datos)
        quien = titulo(clave, pieza.datos)

        def mira(secs, valor, seguro, etiqueta, quien=quien, propia=pieza):
            if secs == ("_sonido",):
                _sonido(plan, cat, valor, seguro, quien)
            elif secs == ("_decision",):
                for otra in fuente.decisiones.get(valor, ()):
                    pide(otra, quien)
            elif secs == ("_linea",):
                for otro in fuente.lineas.get(valor, ()):
                    pide(otro, quien)
            else:
                otro = next((fuente.indice[(s, valor)] for s in secs if (s, valor) in fuente.indice), None)
                if otro is not None and otro[0] == "lugares" and otro[1] in fuente.de_mapa:      # el lugar viene con su localidad
                    otro = fuente.indice.get(("mapas", fuente.de_mapa[otro[1]]), otro)
                if otro is not None:
                    if otro != propia.par:
                        pide(otro, quien)
                elif seguro and (secs, valor) not in dichos and secs[0] in _ESQ and not existe(secs, valor):
                    dichos.add((secs, valor))
                    plan.faltan.append(tr("{quien}: apunta a «{valor}» ({seccion}), que no está en ese mod ni en el juego. Tendrás que ponerlo tú.").format(
                        quien=quien, valor=_una_linea(valor, 60), seccion=TITULOS[secs[0]]))
            return valor
        recorrer(_ESQ[clave], pieza.datos, mira)
        if clave == "mapas" and por is None:                     # una localidad elegida viene con los lugares que van sueltos
            for i, l in enumerate(fuente.elementos["lugares"]):
                if i not in fuente.de_mapa and l.get("mapa") == pieza.ident:
                    pide(("lugares", i), quien)
    _nombres_nuevos(plan, cat)
    _voces(plan)
    return plan


def quitar(plan, pares):
    """El plan sin lo que la persona ha desmarcado, ni los sonidos y las voces que solo eran de eso."""
    pares = set(pares)
    fuera = {p.ident.lower() for p in plan.piezas if p.par in pares and p.clave == "misiones"}
    plan.piezas = [p for p in plan.piezas if p.par not in pares]
    # lo que apuntaba con el nombre nuevo a algo que ya no viene, se queda con el viejo, que es el tuyo
    vivos = {(p.clave, p.ident) for p in plan.vienen()}
    vivos |= {("lugares", str(l.get("id") or "")) for p in plan.vienen() if p.clave == "mapas" for l in p.datos.get("lugares") or []}
    plan.cambios = {k: v for k, v in plan.cambios.items() if k in vivos}
    usan = set()

    def mira(secs, valor, seguro, etiqueta):
        if secs == ("_sonido",):
            usan.add(valor)
        return valor
    for p in plan.vienen():
        recorrer(_ESQ[p.clave], p.datos, mira)
    plan.sonidos = {k: v for k, v in plan.sonidos.items() if k in usan}
    plan.voces = [(o, d) for o, d in plan.voces if not any(os.path.basename(o).lower().startswith(m + "_") for m in fuera)]
    return plan


def _nombres_nuevos(plan, cat):
    """Los identificadores nuevos, y {(sección, identificador viejo): nuevo} para cambiar lo que apunta a ellos."""
    mod, fuente = plan.mod, plan.fuente
    plan.cambios = {}
    pre = modelo.prefijo(mod)

    def usados(clave):
        out = {_identidad(clave, x) for x in list(cat.elementos_base(clave)) + mod.secciones.get(clave, []) + fuente.elementos[clave]}
        if clave == "lugares":
            out |= {l.get("id") for m in mod.secciones.get("mapas", []) for l in m.get("lugares") or []}
        return out | {v for (c, _), v in plan.cambios.items() if c == clave}

    def otro(clave, viejo):
        hay = usados(clave)
        if clave == "capitulos":
            n = max([int(x) for x in hay if x.isdecimal()] + [0]) + 1
            return str(n)
        if clave in _POR_NOMBRE:
            base, sep = viejo, " "
        else:
            base, sep = (viejo if not pre or viejo.startswith(pre + "_") else f"{pre}_{viejo}"), "_"
        nuevo, n = base, 2
        while nuevo in hay:
            nuevo, n = f"{base}{sep}{n}", n + 1
        return nuevo

    for p in plan.piezas:
        if p.accion == RENOMBRAR:
            p.nuevo_id = plan.cambios[(p.clave, p.ident)] = otro(p.clave, p.ident)
    # los lugares que vienen dentro de una localidad y chocan con uno tuyo de otra localidad: con otro identificador
    traidos = {p.ident for p in plan.vienen() if p.clave == "mapas"}
    tuyos = {str(l.get("id")) for l in mod.secciones.get("lugares", [])}
    tuyos |= {str(l.get("id")) for m in mod.secciones.get("mapas", []) if not (m.get("id") in traidos and plan.politica == SUSTITUIR) for l in m.get("lugares") or []}
    for p in plan.vienen():
        for l in (p.datos.get("lugares") or []) if p.clave == "mapas" else []:
            viejo = str(l.get("id") or "")
            if viejo in tuyos and ("lugares", viejo) not in plan.cambios:
                plan.cambios[("lugares", viejo)] = nuevo = otro("lugares", viejo)
                plan.avisos.append(tr("El lugar {viejo}, de {mapa}, choca con uno tuyo: viene como {nuevo}.").format(
                    viejo=_una_linea(viejo, 60), mapa=titulo("mapas", p.datos), nuevo=nuevo))


# ============================================================================ sonidos y voces
def _dentro(ruta, carpeta):
    try:
        return os.path.commonpath([os.path.realpath(ruta), os.path.realpath(carpeta)]) == os.path.realpath(carpeta)
    except ValueError:                           # en otra unidad
        return False


def _archivo_bueno(ruta, carpeta):
    try:
        return os.path.isfile(ruta) and _dentro(ruta, carpeta) and 0 < os.path.getsize(ruta) <= MAX_ARCHIVO
    except OSError:
        return False


def _misma_carpeta(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def _sonido(plan, cat, nombre, seguro, quien):
    """Un sonido del que habla lo que se trae: si es del juego, nada; si es del mod, se copia al guardar; si no está, se avisa."""
    if nombre in plan.sonidos or nombre in set(cat.sonidos) - set(cat.sonidos_mods):
        return
    carpeta = os.path.join(os.path.dirname(plan.fuente.ruta), "sonidos")
    aqui = _misma_carpeta(carpeta, rutas.SONIDOS_MODS)
    if _NOMBRE.match(nombre):
        origen = next((r for r in (os.path.join(carpeta, nombre + e) for e in rutas.EXT_AUDIO) if _archivo_bueno(r, carpeta)), None)
        if origen is not None:
            if not aqui:
                plan.sonidos[nombre] = (origen, _nombre_sonido(nombre, origen, cat, plan.mod))
            return
    if nombre in cat.sonidos_mods:
        return
    frase = tr("{quien}: el sonido «{sonido}» no está con el mod. Añádelo con Añadir un sonido propio, o elige otro.").format(quien=quien, sonido=_una_linea(nombre, 60))
    if seguro and frase not in plan.faltan:
        plan.faltan.append(frase)


def _nombre_sonido(nombre, origen, cat, mod):
    """El nombre con que queda: el suyo, si no hay otro sonido distinto que ya se llame así."""
    nuevo, n = nombre.lower(), 2
    while True:
        otros = [os.path.join(rutas.SONIDOS_MODS, nuevo + e) for e in rutas.EXT_AUDIO]
        otros = [r for r in otros if os.path.exists(r)] + [o for o, d in mod.archivos if d in otros and os.path.exists(o)]
        del_juego = nuevo in cat.sonidos and nuevo not in cat.sonidos_mods
        if not del_juego and all(filecmp.cmp(origen, r, shallow=False) for r in otros):
            return nuevo
        nuevo, n = f"{nombre.lower()}_{n}", n + 1


def _voces(plan):
    """Las grabaciones de las misiones que se traen. Las del propio juego ya suenan si la misión conserva su nombre."""
    misiones = [p for p in plan.vienen() if p.clave == "misiones" and _NOMBRE.match(p.ident)]
    if not misiones:
        return
    propia, junto = voces.carpeta(), os.path.dirname(plan.fuente.ruta)
    raices = [r for r in (os.path.join(junto, "voces"), os.path.join(os.path.dirname(junto), "voces")) if os.path.isdir(r)]
    por_mision = {p.ident.lower(): p for p in misiones}
    patron = re.compile(r"([a-z0-9_\-]+?)((?:_\d+){2}(?:@[a-z0-9_]+)?)(\.(?:ogg|wav|flac|mp3))\Z", re.IGNORECASE)
    con_voz, vistos = set(), set()
    for raiz in raices:
        nuestra = _misma_carpeta(raiz, propia)
        for base, _, nombres in os.walk(raiz):
            for nombre in nombres:
                m = patron.match(nombre)
                p = por_mision.get(m.group(1).lower()) if m else None
                origen = os.path.join(base, nombre)
                if p is None or not _archivo_bueno(origen, raiz):
                    continue
                con_voz.add(p.ident)
                if nuestra and not p.nuevo_id:
                    continue
                primera = os.path.relpath(origen, raiz).split(os.sep)[0]
                idioma = voces.idioma_de_carpeta(primera) if primera != nombre else None
                carpeta = os.path.join(propia, f"mod_{modelo.prefijo(plan.mod) or 'traido'}_{idioma}") if idioma else voces.carpeta_propias()
                destino = os.path.join(carpeta, (p.nuevo_id or p.ident) + m.group(2).lower() + m.group(3).lower())
                if destino not in vistos and not os.path.exists(destino):
                    vistos.add(destino)
                    plan.voces.append((origen, destino))
    mudas = [p for p in misiones if p.ident not in con_voz and any(x.get("tipo") == "dialogo" for x in p.datos.get("pasos") or [])]
    if mudas and (con_voz or plan.fuente.dato("voces")):
        plan.faltan.append(tr("No se han encontrado voces grabadas de {n} misiones: sus diálogos los leerá el lector de pantalla. Son {lista}.").format(
            n=len(mudas), lista=_una_linea(", ".join(p.ident for p in mudas), 300)))


def copiar_archivos(mod):
    """Al guardar el mod: copia los sonidos y las voces traídos. Nunca pisa uno que ya esté ni escribe fuera de las carpetas de
    sonidos y voces. Devuelve los nombres de los que no se han podido copiar, que se quedan pendientes."""
    quedan = []
    for origen, destino in mod.archivos:
        if os.path.exists(destino):
            continue
        try:
            if not (_dentro(destino, rutas.SONIDOS_MODS) or _dentro(destino, voces.carpeta())) or not destino.lower().endswith(rutas.EXT_AUDIO):
                raise OSError("fuera de sitio")
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            shutil.copyfile(origen, destino + ".tmp")
            os.replace(destino + ".tmp", destino)
        except OSError:
            quedan.append((origen, destino))
    if mod.archivos:
        voces.refrescar()
    mod.archivos = quedan
    return [os.path.basename(d) for _, d in quedan]


# ============================================================================ ponerlo en el mod
def aplicar(plan):
    """Pone en el mod lo que dice el plan. Devuelve cuántas cosas han venido. No guarda nada: eso lo decide la persona."""
    mod = plan.mod
    vienen = plan.vienen()

    def cambia(secs, valor, seguro, etiqueta):
        if secs == ("_sonido",):
            return plan.sonidos[valor][1] if valor in plan.sonidos else valor
        return next((plan.cambios[(s, valor)] for s in secs if (s, valor) in plan.cambios), valor)

    for p in vienen:
        recorrer(_ESQ[p.clave], p.datos, cambia)
        if p.clave == "mapas":
            for l in p.datos.get("lugares") or []:
                l["id"] = plan.cambios.get(("lugares", l.get("id")), l.get("id"))
        if p.nuevo_id:
            k = "clave" if p.clave == "capitulos" else "nombre" if p.clave in _POR_NOMBRE else "id"
            p.datos[k] = p.nuevo_id
        sitio = _donde_esta(mod, p.clave, p.datos) if p.accion == SUSTITUIR else None
        if sitio is None:
            mod.secciones[p.clave].append(p.datos)
        elif sitio[0] is mod.secciones[p.clave]:
            sitio[0][sitio[1]] = p.datos
        else:                                    # el tuyo va dentro de una localidad: se quita de allí y el nuevo dice la suya
            del sitio[0][sitio[1]]
            mod.secciones[p.clave].append(p.datos)
    ya = {d for _, d in mod.archivos}
    nuevos = [(o, os.path.join(rutas.SONIDOS_MODS, n + os.path.splitext(o)[1].lower())) for o, n in plan.sonidos.values()] + plan.voces
    mod.archivos += [x for x in nuevos if x[1] not in ya]
    if vienen:
        _apuntar_creditos(plan, vienen)
        mod.modificado = True
    return len(vienen)


def _apuntar_creditos(plan, vienen):
    f = plan.fuente
    cuenta = {}
    for p in vienen:
        cuenta[p.clave] = cuenta.get(p.clave, 0) + 1
    linea = tr("De «{mod}», de {autor}: {lista}.").format(
        mod=f.nombre + (" " + f.dato("version") if f.dato("version") else ""), autor=f.dato("autor") or tr("autor sin indicar"),
        lista=", ".join(f"{TITULOS[k].lower()} ({n})" for k, n in cuenta.items()))
    if f.dato("voces") and "misiones" in cuenta:
        linea += " " + tr("Voces hechas por {quien}").format(quien=f.dato("voces")) + "."
    if f.licencia:
        linea += " " + tr("Licencia: {licencia}").format(licencia=f.licencia) + "."
    antes = [t for t in str(plan.mod.info.get("creditos") or "").splitlines() if t.strip()]
    plan.mod.info["creditos"] = "\n".join(antes + [t for t in [linea] + f.creditos() if t not in antes])


def sin_resolver(plan, cat):
    """Tras traerlo: lo que apunta a algo que al final no está (porque se quitó de la lista o no lo tenía nadie), en frases."""
    out = []
    for p in plan.vienen():
        def mira(secs, valor, seguro, etiqueta, p=p):
            if seguro and secs[0] in _ESQ and not any(
                    any(_identidad(s, x) == valor for x in list(cat.elementos_base(s)) + plan.mod.secciones.get(s, [])) or
                    (s == "lugares" and any(l.get("id") == valor for m in plan.mod.secciones["mapas"] for l in m.get("lugares") or [])) for s in secs):
                frase = tr("{quien}: «{campo}» apunta a «{valor}», que no está en tu mod ni en el juego.").format(
                    quien=titulo(p.clave, p.datos), campo=etiqueta, valor=_una_linea(valor, 60))
                if frase not in out:
                    out.append(frase)
            return valor
        recorrer(_ESQ[p.clave], p.datos, mira)
    return out
