"""Las localidades de los mods: la que está oculta hasta que acabas una misión, y con cuáles conecta cada una.

Lo que dice cada localidad está en sus datos y lo lee conexiones_localidades.py. Aquí, lo que pasa en la partida:

- Una localidad oculta no existe: no está en p.mapas ni sus lugares en p.lugares, así que no sale en los viajes, el GPS, las
  listas ni los mapas, y las misiones que empiezan en ella no se ofrecen. Se descubre al acabar su misión, con su aviso, y ya
  no se vuelve a esconder. También se descubre si una misión te manda allí, si ya habías estado, si tienes algo tuyo allí o si
  empiezas la partida en ella. Si la misión no existe o no se puede jugar, no se esconde.
- Las conexiones que el mod no deja no se ofrecen: las salidas y los muelles que no valen no están, y las estaciones, los
  aeropuertos y los helipuertos no venden ese viaje.
- Nadie se queda encerrado: si por esas conexiones no hay forma de volver a la localidad en la que empezaste y sin ellas sí la
  habría, mientras estés allí no cuentan, y se dice.

Con «Localidades ocultas de los mods» y «Conexiones de los mods» (Opciones, Partidas guardadas) se ve todo desde el principio
y se viaja por todas partes. En un servidor en línea, lo mismo: no se esconde nada ni se corta ningún viaje.

Subsistema p.sis.localidades; el estado en j.localidades. Las frases, en los datos (evolucion.json, localidades_mods).
"""
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Estado, Subsistema, registrar
from . import conexiones_localidades as C

AJ = Ajustes("localidades_mods", {}, {
    "frases_descubierta": [tr("Has descubierto {mapa}: ya puedes ir. {como}")],
    "frases_libre": [tr("Desde {mapa} no hay otra forma de volver a {base}: mientras estés aquí, puedes viajar a cualquier parte.")],
})


class EstadoLocalidades(Estado):
    """j.localidades: las localidades de los mods que has descubierto, de dónde zarpaste y dónde empezaste."""
    CAMPOS = (("descubiertas", "loc_descubiertas", []),
              ("puerto", "loc_puerto", ""),          # la última localidad en la que has estado en tierra: de la que se zarpa
              ("base", "loc_base", ""))              # donde empezó la partida: adonde siempre se puede volver


def nombre_medio(medio):
    return {"carretera": tr("por carretera"), "a_pie": tr("a pie"), "autobus": tr("en autobús"), "tren": tr("en tren"), "avion": tr("en avión"),
            "helicoptero": tr("en helicóptero"), "barco": tr("en barco")}[medio]


def limpiar_mapas(mapas, adultos):
    """Los mapas son los mismos para todas las partidas: lo que escondió otra vuelve a verse."""
    for m in mapas.values():
        if m.ocultos:
            m.ocultos = frozenset()
            m.filtrar(adultos)


@registrar
class Localidades(Subsistema):
    nombre = "localidades"

    def __init__(self, p):
        super().__init__(p)
        self.todos = p.mapas                                     # todas, también las ocultas
        self.reglas = any(C.reglas(m).oculta_hasta or C.reglas(m).limita() for m in self.todos.values())
        self.ocultas = {}                                        # {localidad oculta: la misión que la descubre}
        self.libre = False                                       # las conexiones no cuentan: no habría forma de volver
        self._avisos = []
        self._firma = None
        self._libre_dicho = None
        self._grafo = None
        self._listo = False

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)

    @property
    def cambia_algo(self):
        """¿Hay algo escondido o cortado ahora mismo? Sin ello, todo va por lo de siempre."""
        return self.reglas and (bool(self.ocultas) or self._cuentan())

    def _cuentan(self):
        """¿Cuentan las conexiones de los mods?"""
        return self.reglas and not self.libre and not self.p.en_servidor and self.p.cfg["conexiones_mods"] == "mod"

    # ------------------------------------------------------------------ lo que preguntan los demás
    def permite(self, a, b, medio):
        """¿Se puede ir de una localidad a otra (sus ids) por ese medio?"""
        ma, mb = self.todos.get(a), self.todos.get(b)
        if a == b or ma is None or mb is None or b in self.ocultas:
            return b not in self.ocultas
        return not self._cuentan() or C.conecta(ma, mb, medio)

    def muelles(self, mar, desde):
        """Los muelles de un mar en los que se puede atracar si se zarpa de esa localidad."""
        adultos = self.p.cfg["adultos"]
        return [l for l in mar.lugares_todos.values() if (adultos or not l.get("adultos")) and l.get("a_mapa") not in self.ocultas
                and (not l.get("a_mapa") or self.permite(desde, l.get("a_mapa"), "barco"))]

    def lugar(self, ident):
        """El lugar al que manda una misión: si está en una localidad oculta, se descubre."""
        mapa = next((m for m in self.ocultas if ident in self.todos[m].lugares_todos), None)
        if mapa is not None:
            self.descubrir(mapa)
        return self.p.lugares.get(ident)

    def antes_de_viajar(self, mapa):
        """Algo te lleva a una localidad: si estaba oculta, se descubre."""
        if mapa in self.ocultas:
            self.descubrir(mapa)

    def completar(self, mision):
        """Una misión cuenta como hecha. Lo que descubre ya está a la vista cuando se mira qué misiones nuevas hay."""
        self.p.completadas.append(mision)
        if self.ocultas:
            self.poner()

    def descubrir(self, mapa):
        if mapa not in self.j.localidades.descubiertas:
            self.j.localidades.descubiertas.append(mapa)
        self.poner()

    # ------------------------------------------------------------------ qué está oculto
    def _estuviste(self):
        """Las localidades en las que has estado o tienes algo tuyo."""
        p, j = self.p, self.j
        de_barrio = {}
        for m in self.todos.values():
            for b in m.barrios:
                de_barrio.setdefault(b["id"], set()).add(m.id)
        de_lugar = {k: m.id for m in self.todos.values() for k in m.lugares_todos}
        out = {p.mundo.id} | {de_lugar[x] for x in [*j.visitados, *j.propiedades] if x in de_lugar}
        out |= {next(iter(de_barrio[b])) for b in j.barrios_vistos if len(de_barrio.get(b, ())) == 1}
        out |= {d.get("mapa") for d in [p.veh_fuera, *(getattr(p, "mis_lejos", None) or [])] if isinstance(d, dict)}
        return out

    def _esconder(self):
        """{localidad: misión} de las que están ocultas ahora. Apunta las que se acaban de descubrir."""
        p, st = self.p, self.j.localidades
        if p.en_servidor or p.cfg["localidades_ocultas"] == "vista":
            return {}
        misiones = {m["id"]: m for m in p.datos["misiones"]}
        out, estuviste = {}, None
        for m in self.todos.values():
            mid = C.reglas(m).oculta_hasta
            if not mid or m.tipo in C.SIN_COSTA or m.id in st.descubiertas or mid not in misiones or misiones[mid].get("repetible") or (misiones[mid].get("adultos") and not p.cfg["adultos"]):
                continue
            if estuviste is None:
                estuviste = self._estuviste()
            if mid in p.completadas or m.id in estuviste:
                st.descubiertas.append(m.id)
            else:
                out[m.id] = mid
        return out

    def _aqui(self):
        """La localidad en la que estás o, en el mar, de la que zarpaste. None si no se sabe."""
        m = self.p.mundo
        return m.id if m.tipo not in C.SIN_COSTA else (self.j.localidades.puerto or None)

    def _sin_vuelta(self):
        """¿Las conexiones de los mods no dejan volver a donde empezaste, y sin ellas sí se podría?"""
        aqui, base = self._aqui(), self.j.localidades.base
        if not aqui or aqui == base or base not in self.todos or not any(C.reglas(m).limita() for m in self.todos.values()):
            return False
        if self._grafo is None:
            self._grafo = tuple(C.enlaces(self.todos, self.p.datos.get("lineas_ferry", ()), con_reglas=r) for r in (True, False))
        con, sin = (C.alcance(g, [aqui], self.ocultas) for g in self._grafo)
        return base not in con and base in sin

    def _lugares_ocultos(self, m):
        """Los lugares de un mapa que llevan adonde no se puede ir."""
        out = set()
        desde = self._aqui()
        for l in m.lugares_todos.values():
            hasta = l.get("a_mapa")
            if hasta not in self.todos or l.tipo not in ("salida", "muelle", "embarcadero"):
                continue
            if hasta in self.ocultas:
                out.add(l.id)
            elif m.tipo == "mar":                                # sin saber de dónde se zarpó, o de vuelta al puerto, todos valen
                if desde and desde != hasta and not self.permite(desde, hasta, "barco"):
                    out.add(l.id)
            elif l.tipo == "salida" and self.todos[hasta].tipo not in C.SIN_COSTA and not self.permite(m.id, hasta, C.medio_salida(l)):
                out.add(l.id)
        return frozenset(out)

    def poner(self):
        """Pone al día lo que se ve: las localidades ocultas, las salidas y los muelles. Devuelve si ha cambiado algo."""
        p, st = self.p, self.j.localidades
        self._listo = True
        if not self.reglas:
            return False
        if p.mundo.tipo not in C.SIN_COSTA:
            st.puerto = p.mundo.id
        st.base = st.base or self._base()
        self._firma = self._mirar()
        antes = self.ocultas
        self.ocultas = self._esconder()
        self._avisos += [m for m in antes if m not in self.ocultas and m in st.descubiertas]
        self.libre = False
        self.libre = self._cuentan() and self._sin_vuelta()
        cambia = antes.keys() != self.ocultas.keys()
        for m in self.todos.values():
            ocultos = self._lugares_ocultos(m)
            if ocultos != m.ocultos:
                m.ocultos = ocultos
                m.filtrar(p.cfg["adultos"])
                cambia = True
        if cambia:
            p.mapas = {k: m for k, m in self.todos.items() if k not in self.ocultas} if self.ocultas else self.todos
            p.reconstruir_lugares()
        return cambia

    def _base(self):
        """Dónde empezó la partida: una ya empezada, en la localidad de siempre si se ha estado en ella."""
        p, serie = self.p, self.p.app.mundo
        vista = any(b["id"] in self.j.barrios_vistos for b in serie.barrios)
        return serie.id if vista or p.mundo.tipo in C.SIN_COSTA else p.mundo.id

    # ------------------------------------------------------------------ mientras se juega
    def _mirar(self):
        """Lo que, si cambia, obliga a mirar otra vez qué se ve."""
        p = self.p
        return (id(p.j), p.mundo.id, len(p.completadas), len(p.j.propiedades), p.en_servidor, p.cfg["adultos"], p.cfg["localidades_ocultas"], p.cfg["conexiones_mods"])

    def _al_tiempo(self, minutos, dt=0.0):
        if not self.reglas or not self._listo:
            return
        if self._mirar() != self._firma:
            self.poner()
        p = self.p
        if not p.app.pila or p.app.pila[-1] is not p:
            return
        while self._avisos:
            m = self.todos[self._avisos.pop(0)]
            p.son("logro", cat="interfaz")
            propia = C.reglas(m).frase_descubrir
            p.decir(" ".join(t for t in (propia, self.como_se_va(m.id)) if t) if propia else AJ.frase("frases_descubierta", mapa=m.nombre, como=self.como_se_va(m.id)).strip())
        if self.libre and self._libre_dicho != p.mundo.id and p.mundo.tipo not in C.SIN_COSTA:
            self._libre_dicho = p.mundo.id
            p.decir(AJ.frase("frases_libre", mapa=p.mundo.nombre, base=self.todos[self.j.localidades.base].nombre))
        elif not self.libre:
            self._libre_dicho = None

    def como_se_va(self, mapa):
        """«Se va por carretera desde Puerto Bravo, y en barco desde Isla Tortuga.», o vacío si no hay un viaje directo."""
        desde = {}
        for a, enlaces in C.enlaces(self.todos, self.p.datos.get("lineas_ferry", ()), con_reglas=self._cuentan()).items():
            for b, medio in enlaces:
                if b == mapa and a not in self.ocultas:
                    desde.setdefault(medio, []).append(self.todos[a].nombre)
        aqui = self.p.mundo.nombre
        partes = []
        for medio in C.MEDIOS:
            if medio in desde:
                sitios = sorted(desde[medio], key=lambda n: (n != aqui, n))
                otros = tr(" y de otros sitios") if len(sitios) > 1 else ""
                partes.append(tr("{medio} desde {lugar}{otros}").format(medio=nombre_medio(medio), lugar=sitios[0], otros=otros))
        return tr("Se va {lista}.").format(lista=", ".join(partes)) if partes else ""


def opciones(si_no, lista_p, D):
    return [
        lista_p("localidades_ocultas", tr("Localidades ocultas de los mods"),
                {"mod": tr("como diga cada mod"), "vista": tr("todas a la vista")},
                tr("Un mod puede esconder una localidad hasta que acabes una misión: no sale en los viajes, el GPS ni las listas, y al acabarla te avisa de que la has descubierto. Con "
                   "«como diga cada mod», que es lo de serie, se respeta. Con «todas a la vista», todas están desde el principio. Las localidades del juego no se esconden nunca con esto, y "
                   "en un servidor en línea no se esconde ninguna.")),
        lista_p("conexiones_mods", tr("Conexiones de los mods"),
                {"mod": tr("como diga cada mod"), "todas": tr("todas abiertas")},
                tr("Un mod puede decir con qué localidades conecta la suya y cómo se viaja: solo en barco, por ejemplo, o solo entre las del mod. Con «como diga cada mod», que es lo de serie, "
                   "se respeta; y si desde una no hubiera forma de volver a donde empezaste, se abren todas mientras estés en ella. Con «todas abiertas», se viaja por todos los medios que "
                   "haya, como si el mod no dijera nada. En un servidor en línea están todas abiertas.")),
    ]
