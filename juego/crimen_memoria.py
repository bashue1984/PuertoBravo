"""El crimen tiene memoria (1.8.3): lo común a las siete mecánicas de este bloque.

Lo que haces en la calle es un «suceso» (un homicidio, un atraco a un local, un golpe, unos disparos, un enemigo
abatido, una buena acción...). Cada suceso, según su ficha en los datos, puede dejar pruebas (pruebas_crimen.py), hacer
que la calle hable con versiones por barrio (rumores.py), cambiar lo que opinan de ti los grupos de la ciudad
(grupos_ciudad.py), subir la vigilancia de fondo de la policía (vigilancia.py) y, si la víctima tenía familia, que un
familiar te busque días después (rumores.py). Aquí están el catálogo de sucesos, el estado guardado (Jugador.crimen),
los ganchos que llama la partida cada fotograma y a medianoche, y los huecos de las frases.

Las mecánicas, cada una en su módulo y con su opción (Opciones, La calle: gente, policía y bandas; y la de los
receptadores, en Vida, reputación y consecuencias, junto al mercado negro):
- testigos.py: los testigos corren a denunciar («Los testigos»).
- rivales.py: los rivales que te recuerdan («Rivales que te recuerdan»).
- pruebas_crimen.py: las pruebas del crimen y la policía que investiga («Pruebas del crimen»).
- rumores.py: la calle habla, con versiones por barrio, y los familiares de tus víctimas («Rumores de la calle»).
- conspiraciones.py: las bandas que conspiran y la guerra de sucesión («Conspiraciones de las bandas»).
- mercado_semana.py: la semana de cada receptador («Precios del receptador»).
- vigilancia.py: la vigilancia de fondo de la policía («Vigilancia de fondo»).
- grupos_ciudad.py: los grupos de la ciudad y su opinión («Grupos de la ciudad»).
Las pantallas del móvil están en menus_crimen.py. En un servidor en línea no hay nada de esto (los testigos denuncian
al momento, como siempre): lo que pasa allí lo arbitra el servidor.

Todo el contenido (números, frases, sucesos, apodos, patrones, grupos) está en data/datos/crimen_memoria.json, que un
mod puede cambiar con el editor.
"""
from . import traje_sigilo_estado as TS
from . import contenido
from .i18n import tr
import random

# Cada suceso: {"id", "nombre", "grande" (cuenta con «solo golpes grandes»), "pruebas" (las que puede dejar: huellas,
# casquillos, camara, coche), "vigilancia" (lo que sube la de fondo), "rumor" (si la calle habla de él), "familia" (si la
# víctima puede tener a alguien que te busque), y las versiones del rumor: frases_fiel, frases_exagera, frases_suaviza}
SUCESOS_SERIE = [
    {"id": "homicidio", "nombre": tr("un homicidio"), "grande": True, "pruebas": ["huellas", "casquillos", "camara", "coche"], "vigilancia": 12,
     "rumor": True, "familia": True,
     "frases_fiel": [tr("Dicen que {tu} mató a alguien en {donde}.")],
     "frases_exagera": [tr("Dicen que {tu} se cargó a {n} en {donde}, a sangre fría.")],
     "frases_suaviza": [tr("Algo pasó en {donde}: dicen que fue un accidente, o en defensa propia.")]},
    {"id": "atraco_local", "nombre": tr("un atraco a un local"), "grande": False, "pruebas": ["huellas", "casquillos", "camara", "coche"], "vigilancia": 6,
     "rumor": True, "familia": False,
     "frases_fiel": [tr("Han atracado un local en {donde}. Dicen que fue {tu}.")],
     "frases_exagera": [tr("Dicen que {tu} vació {n} cajas en {donde} en una sola tarde.")],
     "frases_suaviza": [tr("En {donde} hubo un susto en una tienda, pero no se llevaron casi nada.")]},
]
SUCESOS = {s["id"]: dict(s) for s in SUCESOS_SERIE}
TIPOS_PRUEBA = ("huellas", "casquillos", "camara", "coche")


def _num(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return serie


def _textos(v):
    return [str(x) for x in v if str(x).strip()] if isinstance(v, list) else []


def _suceso(s):
    return {"id": str(s["id"]), "nombre": str(s.get("nombre") or s["id"]), "grande": bool(s.get("grande")),
            "pruebas": [t for t in _textos(s.get("pruebas")) if t in TIPOS_PRUEBA], "vigilancia": max(0.0, _num(s.get("vigilancia"), 0.0)),
            "rumor": bool(s.get("rumor")), "familia": bool(s.get("familia")),
            "frases_fiel": _textos(s.get("frases_fiel")), "frases_exagera": _textos(s.get("frases_exagera")), "frases_suaviza": _textos(s.get("frases_suaviza"))}


def configurar(datos):
    """Los sucesos, los apodos de los rivales, los patrones de los receptadores y los grupos de la ciudad, de los datos."""
    lista = [x for x in (datos.get("sucesos_crimen") or []) if isinstance(x, dict) and x.get("id")]
    SUCESOS.clear()
    for s in (lista or SUCESOS_SERIE):
        SUCESOS[str(s["id"])] = _suceso(s)
    from . import rivales, mercado_semana, grupos_ciudad
    rivales.configurar(datos)
    mercado_semana.configurar(datos)
    grupos_ciudad.configurar(datos)


def pares(lista):
    """De una lista de textos «clave=valor» (como «homicidio=-8»), un diccionario {clave: número}."""
    out = {}
    for t in lista or []:
        if "=" in str(t):
            k, v = str(t).split("=", 1)
            try:
                out[k.strip()] = float(v.strip().replace(",", "."))
            except ValueError:
                continue
    return out


def huecos(texto, g=None, **kw):
    """Rellena una frase: los huecos que se pasen y lo que cambia si la otra persona es hombre o mujer ({o}, {el}, {lo},
    {h:él|ella}); las marcas del protagonista ([o|a]) se resuelven también."""
    from .familia import huecos as _huecos
    if "Quien" not in kw and "quien" in kw:
        q = str(kw["quien"])
        kw["Quien"] = q[:1].upper() + q[1:]
    return _huecos(str(texto), {"genero": g or "h", "nombre": kw.get("n", "")}, **kw)


def may(t):
    t = str(t)
    return t[:1].upper() + t[1:]


def activo_aqui(p):
    """Nada de este bloque en un servidor en línea: lo que pasa allí lo arbitra el servidor."""
    return contenido.permite(p, "crimen_memoria")


class CrimenMemoria:
    """Mixin de Partida: el estado común, los sucesos y los ganchos de cada fotograma y de medianoche."""

    def cm(self):
        d = getattr(self.j, "crimen", None)
        if not isinstance(d, dict):
            d = self.j.crimen = {}
        d.setdefault("n", 0)                 # contador para dar identificador a rivales, pruebas y rumores
        d.setdefault("rivales", [])          # rivales.py
        d.setdefault("pruebas", [])          # pruebas_crimen.py
        d.setdefault("rumores", [])          # rumores.py: lo que se dice de ti
        d.setdefault("chismes", {})          # rumores.py: los chismes de la calle de hoy {"dia", "lista"}
        d.setdefault("familiares", [])       # rumores.py: quien te busca por lo que le hiciste a los suyos
        d.setdefault("conspira", None)       # conspiraciones.py: el golpe que prepara una banda
        d.setdefault("sucesion", None)       # conspiraciones.py: la guerra de sucesión de una banda sin jefe
        d.setdefault("cons_descanso", 0)
        d.setdefault("vigilancia", 0.0)      # vigilancia.py, de 0 a 100
        d.setdefault("delitos_dia", {})      # {día: delitos}, para saber si te has quedado quiet[o|a]
        d.setdefault("grupos", {})           # grupos_ciudad.py: {grupo: opinión}
        d.setdefault("grupos_dicho", {})     # cuándo te dijo cada grupo lo que piensa
        d.setdefault("sabidos", {})          # mercado_semana.py: {receptador: semana} lo que has oído de su semana
        d.setdefault("hoy_rumor", {})        # un rumor por suceso y día
        return d

    def cm_id(self):
        d = self.cm()
        d["n"] = int(d.get("n", 0)) + 1
        return d["n"]

    def cm_ahora(self):
        return self.dia * 1440 + self.reloj

    def cm_barrio(self, x=None, y=None):
        """El barrio de un punto (o donde estás), o None en el mar."""
        if self.mundo.tipo == "mar":
            return None
        if x is None:
            x, y = self.pos()
        try:
            return self.mundo.barrio(x, y)
        except Exception:
            return None

    def cm_donde(self, x=None, y=None, lugar=None):
        """Cómo se dice dónde ha pasado algo: el lugar, si lo hay cerca, o el barrio."""
        if lugar is not None:
            return lugar.nombre
        if x is None:
            x, y = self.pos()
        try:
            l = self.lugar_cercano(25)
        except Exception:
            l = None
        if l is not None and abs(l.x - x) < 30 and abs(l.y - y) < 30:
            return l.nombre
        b = self.cm_barrio(x, y)
        return b["nombre"] if b else self.mundo.nombre

    # ------------------------------------------------------------------ los sucesos
    def cm_suceso(self, tipo, x=None, y=None, lugar=None, victima=None, n=1):
        """Ha pasado algo que la ciudad recuerda: pruebas, rumores, grupos, vigilancia y familia, según su ficha."""
        if not activo_aqui(self):
            return
        s = SUCESOS.get(tipo)
        if s is None or (tipo != "buena_accion" and TS.activo(self)):
            return
        if x is None:
            if lugar is not None:
                x, y = lugar.x, lugar.y
            else:
                x, y = self.pos()
        b = self.cm_barrio(x, y)
        if tipo != "buena_accion":
            dd = self.cm()["delitos_dia"]
            dd[str(self.dia)] = int(dd.get(str(self.dia), 0)) + 1
            for k in [k for k in dd if not str(k).lstrip("-").isdigit() or int(k) < self.dia - 1]:
                dd.pop(k, None)
        for paso in (lambda: self.pc_dejar(s, x, y, lugar),
                     lambda: None if self.sis.mascaras.nombre_callado() and tipo != "buena_accion" else self.ru_nacer(s, b, n, x, y, lugar),
                     lambda: self.gr_suceso(tipo, b),
                     lambda: self.vg_subir(s["vigilancia"] * self.sis.mascaras.factor_vigilancia()),
                     lambda: self.ru_familia(victima, s, x, y) if victima is not None and s["familia"] else None):
            paso()

    def cm_disparo(self, x, y):
        """Has disparado un arma de fuego: los casquillos quedan en el suelo por si el disparo acaba en un suceso."""
        if not TS.activo(self):
            self._pc_tiro = (self.t, x, y)

    # ------------------------------------------------------------------ cada fotograma y a medianoche
    def actualizar_crimen_memoria(self, dt):
        if not activo_aqui(self):
            return
        self.tm_actualizar(dt)                                   # el testigo que corre a denunciar
        if self.j.veh is not None and not TS.activo(self):
            self._pc_coche = (self.j.veh, self.t)                # el último vehículo que llevaste, por si acaba siendo una prueba
        self._cm_t = getattr(self, "_cm_t", 0.0) - dt
        if self._cm_t > 0:
            return
        self._cm_t = 1.0
        self.rv_revisar()                                        # rivales que escapan, caen o vuelven
        self.pc_revisar()                                        # la policía encuentra lo que dejaste
        self.ru_revisar()                                        # el familiar que te busca
        self.cs_revisar()                                        # la guerra de sucesión que se oye
        self.vg_revisar()                                        # sirenas lejanas y el coche camuflado
        self.gr_revisar()                                        # al entrar en la zona de un grupo, y sus avisos

    def dia_crimen_memoria(self):
        if not activo_aqui(self):
            return
        for paso in (self.dia_pruebas, self.dia_rumores, self.dia_conspiraciones, self.dia_vigilancia, self.dia_grupos):
            paso()
