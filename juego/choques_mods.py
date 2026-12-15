"""Quién pone cada entrada de los datos al cargar los mods, y qué pasa cuando dos ponen la misma (issues 180 y 182).

Al cargar, cada mod se pone encima del juego y de los mods de antes por identificador: una entrada con el mismo id (y el
mismo ámbito, ambito.py) sustituye a la que había. Eso es a veces lo que se quiere y a veces un choque sin querer, y antes
pasaba en silencio. Aquí se apunta de dónde viene cada entrada y, al acabar, se dice en una frase por cada pareja:

- un mod que sustituye algo de otro mod, para todo el juego (sin «mapas» ni «epocas»): gana el que se carga después y el
  otro no cuenta. No se dice si el mod que gana necesita al otro («requiere» de su ficha): es un parche suyo, a propósito;
- un mod que sustituye una cosa del juego (una misión, un arma, un vehículo, un lugar, un personaje, un capítulo...): no se
  dice si su ficha lo declara a propósito («sustituye_a_proposito»). Los números y frases de las tablas de ajustes (la
  entrada «general» de una sección y las demás) no son cosas del juego que se pierdan: cambiarlos es lo normal de un mod;
- un lugar con el mismo identificador en dos localidades distintas: la partida los busca por su id y solo encuentra uno.

Con muchas, la frase nombra las primeras y dice cuántas más; la lista entera va al registro de la sesión. Lo que no se
dice nunca: lo de las entradas con ámbito distinto, que no se pisan, y lo que cambian los mods de serie, que no chocan.
"""
from .i18n import tr
from . import registro

JUEGO = ""                       # la fuente de lo que viene con el juego
# Las cosas del juego que un mod sustituye entera al poner el mismo identificador: de eso se avisa.
CONTENIDO = frozenset(("misiones", "armas", "objetos", "vehiculos", "carreras", "comidas", "personajes", "capitulos", "lugares",
                       "personas", "actividades", "regalos", "sustancias"))
ADULTOS = ("personas", "actividades", "regalos", "sustancias")
MAX_DICHAS = 8                   # cuántas se nombran en una frase; del resto se dice cuántas más hay


def _id_mod(texto):
    return str(texto or "").strip().lower()


class Choques:
    """Lo que pone cada mod al cargarse, para avisar de lo que pisa."""

    def __init__(self):
        self.origen = {}         # (sección, id, ámbito): la fuente que la puso
        self.lugares = {}        # (localidad, id del lugar): la fuente que lo puso
        self.pisadas = []        # [(mod, otro, sección, id)], en el orden en que pasan
        self.mod = None
        self.contexto = {}       # nombre de archivo del mod: (sustituye a propósito, los mods que necesita)
        self.ids = {}            # nombre de archivo del mod: su identificador (el de su ficha, o el nombre sin extensión)

    # ---------------------------------------------------------------- lo del juego
    def juego(self, d):
        """Apunta como del juego lo que ya hay en los datos antes de los mods."""
        for seccion in CONTENIDO - {"capitulos", "lugares"} - set(ADULTOS):
            for x in d.get(seccion) or []:
                if isinstance(x, dict) and x.get("id"):
                    self.origen[(seccion, str(x["id"]), ())] = JUEGO
        for seccion in ADULTOS:
            for x in (d.get("adultos") or {}).get(seccion) or []:
                if isinstance(x, dict) and x.get("id"):
                    self.origen[(seccion, str(x["id"]), ())] = JUEGO
        for k in d.get("capitulos") or {}:
            self.origen[("capitulos", str(k), ())] = JUEGO
        for m in d.get("mapas") or []:
            for l in (m.get("lugares") or []) if isinstance(m, dict) else []:
                if isinstance(l, dict) and l.get("id"):
                    self.lugares[(m.get("id"), str(l["id"]))] = JUEGO

    # ---------------------------------------------------------------- cada mod
    def empezar(self, nombre, mod, ident):
        """Lo que sigue lo pone este mod (nombre: su archivo; ident: el identificador de su ficha, o el nombre sin extensión)."""
        info = mod.get("info") if isinstance(mod.get("info"), dict) else {}
        req = info.get("requiere")
        self.mod = nombre
        self.ids[nombre] = ident
        self.contexto[nombre] = (bool(info.get("sustituye_a_proposito")), frozenset(_id_mod(r) for r in (req if isinstance(req, list) else [])))

    def _pisa(self, mod, otro, seccion, ident):
        a_proposito, necesita = self.contexto.get(mod, (False, frozenset()))
        if otro == JUEGO and (seccion not in CONTENIDO or a_proposito):
            return
        if otro != JUEGO and (_id_mod(otro.rsplit(".", 1)[0]) in necesita or _id_mod(self.ids.get(otro)) in necesita):
            return                                               # un parche del otro mod: lo pisa a propósito
        self.pisadas.append((mod, otro, seccion, str(ident)))

    def anotar(self, seccion, ident, ambito_clave=()):
        """El mod de ahora pone esta entrada. Si ya la había puesto otro (con el mismo ámbito), se apunta lo que pisa."""
        if not ident or self.mod is None:
            return
        k = (seccion, str(ident), ambito_clave)
        otro = self.origen.get(k)
        self.origen[k] = self.mod
        if otro is not None and otro != self.mod and not any(ambito_clave):
            self._pisa(self.mod, otro, seccion, ident)

    def lugar(self, mapa, ident, mod=None):
        """Un lugar que pone un mod (el de ahora, o el que se diga) en una localidad."""
        mod = mod or self.mod
        if not ident or mod is None:
            return
        k = (mapa, str(ident))
        otro = self.lugares.get(k)
        self.lugares[k] = mod
        if otro is not None and otro != mod:
            self._pisa(mod, otro, "lugares", ident)

    # ---------------------------------------------------------------- al acabar
    def repetidos_entre_localidades(self, mapas):
        """Los lugares de los mods con el mismo identificador en dos localidades: [(id, [(localidad, fuente)])]."""
        donde = {}
        for m in mapas:
            for l in (m.get("lugares") or []) if isinstance(m, dict) else []:
                if isinstance(l, dict) and l.get("id"):
                    donde.setdefault(str(l["id"]), []).append((m.get("id"), self.lugares.get((m.get("id"), str(l["id"])), JUEGO)))
        return [(i, v) for i, v in donde.items() if len({x[0] for x in v}) > 1 and any(f != JUEGO for _, f in v)]

    def frases(self, mapas=()):
        """Los avisos, una frase por cada pareja (mod y lo que pisa) y otra por cada lugar repetido entre localidades."""
        grupos, orden = {}, []
        for mod, otro, seccion, ident in self.pisadas:
            if (mod, otro) not in grupos:
                grupos[(mod, otro)] = []
                orden.append((mod, otro))
            cosa = tr("{seccion} «{ident}»").format(seccion=seccion, ident=ident)
            if cosa not in grupos[(mod, otro)]:
                grupos[(mod, otro)].append(cosa)
        out = []
        for mod, otro in orden:
            cosas = grupos[(mod, otro)]
            registro.aviso("mods", "Un mod pisa lo que había", mod=mod, otro=otro or "el juego", cuantas=len(cosas), lista="; ".join(cosas))
            lista = ", ".join(cosas[:MAX_DICHAS])
            if len(cosas) > MAX_DICHAS:
                lista = tr("{lista} y {n} más (la lista entera está en el registro)").format(lista=lista, n=len(cosas) - MAX_DICHAS)
            if otro == JUEGO:
                out.append(tr("{mod} sustituye cosas del juego con el mismo identificador: {lista}. Vale lo del mod. Si es a propósito, "
                              "marca «Cambia a propósito cosas del juego» en los datos del mod, con el editor, y no se avisará más.").format(mod=mod, lista=lista))
            else:
                out.append(tr("{mod} y {otro} ponen los dos lo mismo para todo el juego: {lista}. Vale lo de {mod}, que se carga después, "
                              "y lo de {otro} no cuenta. Si cada mod es de su localidad o su época, poned en cada entrada «mapas» o «epocas»; "
                              "si uno completa al otro, que lo diga en «Mods que necesita».").format(mod=mod, otro=otro, lista=lista))
        for ident, sitios in self.repetidos_entre_localidades(mapas):
            dichos = ", ".join(tr("{mapa} ({fuente})").format(mapa=m, fuente=f or tr("el juego")) for m, f in sitios)
            out.append(tr("El lugar «{ident}» está en varias localidades a la vez: {sitios}. La partida busca los lugares por su "
                          "identificador y solo encontrará uno; cambia el de los otros.").format(ident=ident, sitios=dichos))
        return out
