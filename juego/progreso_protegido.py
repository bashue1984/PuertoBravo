"""Mínimos del progreso aprendido, ligados al cuerpo y al permiso nativo."""
import copy
from contextlib import contextmanager
import math
import weakref

from .subsistemas import Subsistema, registrar
from .i18n import tr
from . import espiritu_estado as EE

TRUCO = "progreso_protegido"
FUSION = "fusion_armadura"
TOPE_BLINDAJE = 100.0
CLAVE = "progreso_protegido"
ATRIBUTOS = frozenset(("salud", "salud_max", "blindaje", "foco", "animo",
                       "ciudadania", "reputacion", "cocina_practica"))
MAPAS = {"hab": None, "vida_prot": frozenset(("forma",)),
         "joyeria": frozenset(("habilidad",)), "trucos": frozenset(("espiritu",))}
CAMPOS = ATRIBUTOS | MAPAS.keys()
VINCULO = "_progreso_protegido"


def numero(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def plano(v):
    if isinstance(v, dict):
        return {k: plano(x) for k, x in dict.items(v)}
    if isinstance(v, list):
        return [plano(x) for x in v]
    if isinstance(v, tuple):
        return tuple(plano(x) for x in v)
    return v


def politica(j):
    return object.__getattribute__(j, "__dict__").get(VINCULO)


def _atributo(j, nombre):
    # El blindaje físico lo guarda el conjunto de prendas. Los mínimos pertenecen al cuerpo.
    if nombre == "blindaje":
        return object.__getattribute__(j, nombre)
    return object.__getattribute__(j, "__dict__").get(nombre)


def asignar(j, nombre, valor):
    actual = politica(j)
    if actual is not None and nombre in CAMPOS:
        if nombre in MAPAS and isinstance(valor, dict):
            anterior = object.__getattribute__(j, "__dict__").get(nombre)
            if isinstance(anterior, Mapa):
                anterior.sincronizar()
            valor = Mapa(j, nombre, plano(valor))
        elif nombre in ATRIBUTOS:
            anterior = _atributo(j, nombre)
            actual.ajustar(j, "atributos", nombre, anterior)
            nuevo = actual.ajustar(j, "atributos", nombre, valor)
            if nombre == "blindaje" and nuevo != valor:
                return
            valor = nuevo
    object.__setattr__(j, nombre, valor)
    if actual is not None and nombre == "blindaje":
        registro = actual.fusion(j)
        if registro and isinstance(registro.get("prendas"), dict):
            # Asignar una cifra crea prendas físicas de compatibilidad. No son compras nuevas.
            for pieza in j.proteccion.puesta.values():
                clave = "armadura:" + pieza["id"]
                previo = registro["prendas"].get(clave, 0)
                if numero(previo):
                    registro["prendas"][clave] = max(previo, pieza["estado"])
    if actual is not None and nombre in MAPAS and isinstance(valor, Mapa):
        valor.sincronizar()


def leer(j, nombre, valor):
    actual = politica(j)
    if actual is None:
        return valor
    if nombre in ATRIBUTOS:
        nuevo = actual.ajustar(j, "atributos", nombre, valor)
        # Leer el mínimo de blindaje no debe crear prendas al quitarse una o guardarla en casa.
        if nombre != "blindaje" and nuevo != valor:
            object.__setattr__(j, nombre, nuevo)
        return nuevo
    if nombre in MAPAS and isinstance(valor, Mapa):
        valor.sincronizar()
    return valor


@contextmanager
def carga(j):
    actual = politica(j)
    if actual is not None:
        actual.suspendido += 1
    try:
        yield
    finally:
        if actual is not None:
            actual.suspendido -= 1
            actual.vincular()
            actual.sincronizar()


def guardado(j):
    actual = politica(j)
    if actual is not None:
        actual.sincronizar()
    d = dict(object.__getattribute__(j, "__dict__"))
    d.pop(VINCULO, None)
    for nombre in MAPAS:
        if nombre in d:
            d[nombre] = plano(d[nombre])
    return d


class Mapa(dict):
    """Solo protege las claves de progreso; sus copias son diccionarios normales."""
    def __init__(self, j, nombre, valores):
        dict.__init__(self, valores)
        self.dueno, self.nombre = weakref.ref(j), nombre

    def __deepcopy__(self, memo):
        return copy.deepcopy(plano(self), memo)

    def _politica(self):
        j = self.dueno()
        p = politica(j) if j is not None else None
        if j is not None and object.__getattribute__(j, "__dict__").get(self.nombre) is not self:
            p = None
        return j, p

    def sincronizar(self):
        j, p = self._politica()
        if p is not None:
            p.mapa(j, self.nombre, self)

    def __getitem__(self, clave):
        self.sincronizar()
        return dict.__getitem__(self, clave)

    def get(self, clave, defecto=None):
        self.sincronizar()
        return dict.get(self, clave, defecto)

    def __setitem__(self, clave, valor):
        j, p = self._politica()
        if p is not None:
            p.ajustar(j, self.nombre, clave, dict.get(self, clave))
            valor = p.ajustar(j, self.nombre, clave, valor)
        dict.__setitem__(self, clave, valor)

    def __delitem__(self, clave):
        self.sincronizar()
        j, p = self._politica()
        if p is not None and p.minimo(j, self.nombre, clave) is not None:
            return
        dict.__delitem__(self, clave)

    def update(self, otros=(), **kw):
        for k, v in dict(otros, **kw).items():
            self[k] = v

    def setdefault(self, clave, defecto=None):
        self.sincronizar()
        if not dict.__contains__(self, clave):
            self[clave] = defecto
        return dict.__getitem__(self, clave)

    def pop(self, clave, *defecto):
        if len(defecto) > 1:
            raise TypeError("pop expected at most 2 arguments")
        self.sincronizar()
        if not dict.__contains__(self, clave):
            if defecto:
                return defecto[0]
            raise KeyError(clave)
        valor = dict.__getitem__(self, clave)
        del self[clave]
        return valor

    def popitem(self):
        self.sincronizar()
        j, p = self._politica()
        for k in reversed(tuple(dict.keys(self))):
            if p is None or p.minimo(j, self.nombre, k) is None:
                v = dict.__getitem__(self, k)
                dict.__delitem__(self, k)
                return k, v
        raise KeyError("No hay valores que se puedan retirar")

    def clear(self):
        for k in tuple(dict.keys(self)):
            del self[k]

    def __ior__(self, otros):
        self.update(otros)
        return self

    def __iter__(self):
        self.sincronizar()
        return dict.__iter__(self)

    def items(self):
        self.sincronizar()
        return dict.items(self)

    def values(self):
        self.sincronizar()
        return dict.values(self)

    def copy(self):
        self.sincronizar()
        return plano(self)


@registrar
class Progreso(Subsistema):
    nombre = "progreso_protegido"

    def __init__(self, p):
        super().__init__(p)
        self.suspendido = 0
        self.revisando = False
        self.consultando = False
        self.vincular()

    def __deepcopy__(self, memo):
        # Una copia del jugador no se lleva el permiso ni el controlador de su anterior instancia.
        return None

    def conectar(self, eventos):
        eventos.escuchar("jugador", self._paso)
        eventos.escuchar("tiempo", self._paso)

    def _paso(self, **datos):
        self.vincular()
        self.sincronizar()

    def vincular(self):
        j = self.p.j
        object.__setattr__(j, VINCULO, self)
        for nombre in MAPAS:
            valor = object.__getattribute__(j, "__dict__").get(nombre)
            if isinstance(valor, dict) and not (isinstance(valor, Mapa) and valor.dueno() is j):
                object.__setattr__(j, nombre, Mapa(j, nombre, plano(valor)))

    def cuerpo(self, j, crear=False):
        p = self.p
        if (self.suspendido or p.j is not j or getattr(p.app, "partida", None) is not p
                or getattr(p, "_herencia_iniciada", False) or getattr(p, "_herencia_consumida", False)):
            return None
        comunidad = object.__getattribute__(j, "__dict__").get("comunidad")
        c = getattr(comunidad, "ciclo_vida", {}).get("jugador")
        if c is None and crear:
            # entidades importa este módulo: el ciclo de vida solo se importa al usar el truco.
            from . import ciclo_vida as C
            c = C.cuerpo(p)
        if (not isinstance(c, dict) or not isinstance(c.get("id"), str) or not c["id"]
                or c.get("muerto") or c.get("desaparecido")):
            return None
        return c

    def permitido(self, j, grupo):
        p = self.p
        if (self.consultando or self.suspendido or p.j is not j or getattr(p.app, "partida", None) is not p
                or getattr(p, "_herencia_iniciada", False) or getattr(p, "_herencia_consumida", False)):
            return False
        self.consultando = True
        try:
            if EE.minimos(p) is not None:
                return self.cuerpo(j) is not None
            autorizado = p.truco(TRUCO) and p.truco_vale_aqui("habilidades" if grupo == "hab" else "estadisticas")
            return bool(autorizado and self.cuerpo(j, crear=True) is not None)
        finally:
            self.consultando = False

    def umbral(self, grupo, clave):
        if grupo == "atributos":
            return 100.0 if clave in ATRIBUTOS else None
        if grupo == "hab":
            return 6000.0 if isinstance(clave, str) else None
        return 100.0 if clave in MAPAS.get(grupo, ()) else None

    def registro(self, j, crear=False):
        c = self.cuerpo(j)
        if c is None:
            return None
        ilimitados = EE.minimos(self.p)
        if ilimitados is not None:
            return ilimitados
        r = c.get(CLAVE)
        if r is None and crear:
            r = c[CLAVE] = {"v": 1, "persona": c["id"], "minimos": {}}
        if (not isinstance(r, dict) or r.get("v") != 1 or r.get("persona") != c["id"]
                or not isinstance(r.get("minimos"), dict)):
            return None
        return r["minimos"]

    def minimo(self, j, grupo, clave):
        umbral = self.umbral(grupo, clave)
        if umbral is None or not self.permitido(j, grupo):
            return None
        r = self.registro(j)
        v = (r.get(grupo) or {}).get(clave) if r and isinstance(r.get(grupo), dict) else None
        return v if numero(v) and v >= umbral else None

    def fusion(self, j, valor=None, aporte=None):
        """Las lecturas conservan el total. Solo equipar una pieza añade su mejora pendiente."""
        if (self.consultando or self.suspendido or self.p.j is not j
                or getattr(self.p.app, "partida", None) is not self.p):
            return None
        self.consultando = True
        try:
            if not self.p.truco(FUSION):
                return None
            positivo = numero(valor) and valor > 0
            cuerpo = self.cuerpo(j, crear=positivo or aporte is not None)
            if cuerpo is None:
                return None
            registro = cuerpo.get(FUSION)
            if registro is not None:
                if (not isinstance(registro, dict) or registro.get("v") != 1
                        or registro.get("persona") != cuerpo["id"]
                        or not numero(registro.get("blindaje")) or registro["blindaje"] <= 0):
                    return None
                if aporte is None and (not positivo or valor <= registro["blindaje"]):
                    return registro
            if not positivo and aporte is None:
                return None
            if registro is None:
                registro = {"v": 1, "persona": cuerpo["id"], "blindaje": 0., "prendas": {}}
            if aporte is not None:
                clave, puntos = aporte
                prendas = registro.setdefault("prendas", {})
                if not isinstance(prendas, dict):
                    return None
                previo = prendas.get(clave, 0.)
                if not numero(previo) or previo < 0:
                    return None
                if puntos > previo:
                    registro["blindaje"] += puntos - previo
                    prendas[clave] = puntos
            # Nunca se guarda inf: las compras, los menús y la carga necesitan un número finito.
            if positivo:
                registro["blindaje"] = max(valor, registro["blindaje"])
            registro["infinito"] = registro["blindaje"] >= TOPE_BLINDAJE
            cuerpo[FUSION] = registro
            return registro
        finally:
            self.consultando = False

    def ajustar(self, j, grupo, clave, valor):
        if grupo == "atributos" and clave == "blindaje":
            registro = self.fusion(j, valor)
            if registro is not None:
                valor = registro["blindaje"]
        umbral = self.umbral(grupo, clave)
        if umbral is None or not self.permitido(j, grupo):
            return valor
        minimo = self.minimo(j, grupo, clave)
        if numero(valor) and valor >= umbral:
            r = self.registro(j, crear=True)
            if r is not None:
                grupo_r = r.setdefault(grupo, {})
                if isinstance(grupo_r, dict):
                    minimo = max(valor, minimo if minimo is not None else valor)
                    grupo_r[clave] = minimo
        return minimo if minimo is not None and (not numero(valor) or valor < minimo) else valor

    def mapa(self, j, nombre, mapa):
        if self.revisando or not self.permitido(j, nombre):
            return
        self.revisando = True
        try:
            claves = set(dict.keys(mapa))
            r = self.registro(j)
            if r and isinstance(r.get(nombre), dict):
                claves.update(r[nombre])
            for k in claves:
                actual = dict.get(mapa, k)
                nuevo = self.ajustar(j, nombre, k, actual)
                if nuevo is not actual:
                    dict.__setitem__(mapa, k, nuevo)
        finally:
            self.revisando = False

    def sincronizar(self):
        j = self.p.j
        if not (self.permitido(j, "atributos") or self.permitido(j, "hab")):
            self.fusion(j, _atributo(j, "blindaje"))
            return
        for nombre in ATRIBUTOS:
            valor = _atributo(j, nombre)
            nuevo = self.ajustar(j, "atributos", nombre, valor)
            if nombre != "blindaje" and nuevo != valor:
                object.__setattr__(j, nombre, nuevo)
        for nombre in MAPAS:
            valor = object.__getattribute__(j, "__dict__").get(nombre)
            if isinstance(valor, Mapa):
                self.mapa(j, nombre, valor)


def sincronizar(p):
    p.sis.progreso_protegido.vincular()
    p.sis.progreso_protegido.sincronizar()


def ruta(nombre):
    return nombre.split(".", 1) if "." in nombre else ("atributos", nombre)


def valor(p, nombre):
    grupo, clave = ruta(nombre)
    return getattr(p.j, clave) if grupo == "atributos" else getattr(p.j, grupo).get(clave, 0.0)


def poner(p, nombre, v):
    grupo, clave = ruta(nombre)
    if grupo == "atributos":
        setattr(p.j, clave, v)
    else:
        getattr(p.j, grupo)[clave] = v


def minimo(p, nombre):
    grupo, clave = ruta(nombre)
    return p.sis.progreso_protegido.minimo(p.j, grupo, clave)


def fusion_actual(p):
    actual = getattr(p.j, VINCULO, None)
    return actual.fusion(p.j) if actual is not None and actual.p is p else None


def aportar(p, clave, puntos):
    """Una ficha por modelo y cuerpo. Nunca se crea una prenda física con el total acumulado."""
    actual = politica(p.j)
    if actual is None or actual.p is not p or not numero(puntos) or not 0 < puntos <= 100000:
        return False
    antes = actual.fusion(p.j)
    total = antes["blindaje"] if antes else 0.
    registro = actual.fusion(p.j, aporte=(clave, puntos))
    return bool(registro and registro["blindaje"] > total)


def _infinito(registro):
    return bool(registro and registro.get("infinito") is True and registro["blindaje"] >= TOPE_BLINDAJE)


def blindaje_infinito(p):
    return _infinito(fusion_actual(p))


def sufijo_fusion(p):
    registro = fusion_actual(p)
    if registro is None:
        return ""
    return tr(" [fusionado, infinito]") if _infinito(registro) else tr(" [fusionado]")


def sufijo(p, nombre):
    if nombre == "blindaje":
        fusion = sufijo_fusion(p)
        if fusion:
            return fusion
    n = minimo(p, nombre)
    if n is not None and EE.minimos(p) is not None:
        return tr(" [ilimitado]")
    return "" if n is None else tr(" [protegido: mínimo {n}]").format(n=round(n, 2))
