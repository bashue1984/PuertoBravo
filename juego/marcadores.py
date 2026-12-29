"""Los marcadores personales, completos (1.8.3).

Ya se podía guardar el punto donde estás (j.marcadores: nombre, mapa y coordenadas), ir a uno con el GPS si estaba en
esta localidad y borrar el último. Ahora además:
- al guardarlo le pones nombre (o dejas el que se propone) y una nota, y los dos se cambian después;
- se ven en una lista, de más cerca a más lejos, y se borra cualquiera;
- el GPS lleva también a uno de otra localidad: primero a la salida, la estación o el embarcadero, como con los lugares,
  y al llegar a esa localidad sigue solo hasta el marcador;
- salen en el radar (con su filtro en F6 y su sonido) y en el explorador de mapa, con su sonido, junto al cursor;
- jugando con amigos o en un servidor se pasan a otro jugador, que decide si lo acepta. Viaja como una acción más entre
  jugadores («act»): un servidor no tiene que saber nada, y un juego anterior simplemente no lo recibe.

Los números y las frases están en data/datos/agenda_ayudas.json (sección marcadores_personales).
"""
import math

from .i18n import tr
from .ajustes import Ajustes
from . import mundo as M, seleccion_robo

AJ = Ajustes("marcadores_personales", {"radar_metros": 250, "maximo": 100, "ofertas_max": 10}, {
    "frases_recibido": [tr("{nombre} te pasa un marcador: {marca}. Para aceptarlo, abre el móvil con M y entra en Marcadores personales.")],
    "frases_aceptado": [tr("Marcador aceptado: {marca}. Ya está en tu lista.")],
    "frases_enviado": [tr("Le pasas a {nombre} el marcador {marca}. Decide si lo acepta.")],
    "frases_llegas": [tr("Ya estás en {localidad}: el GPS sigue hasta tu marcador {marca}.")],
})


class Marca:
    """Un marcador visto como un sitio: para el radar, el explorador de mapa y el GPS."""
    tipo = "marcador"
    sonido_radar = "marcador_radar"

    def __init__(self, d, k):
        self.d = d
        self.k = k
        self.id = f"marcador:{k}"
        self.nombre = tr("tu marcador {n}").format(n=d.get("nombre", ""))
        self.desc = d.get("nota") or tr("Un punto que guardaste.")
        self.mapa = d.get("mapa")
        self.x = float(d.get("x", 0))
        self.y = float(d.get("y", 0))

    def dist(self, x, y):
        return math.hypot(self.x - x, self.y - y)


def nombre_auto(p):
    x, y = p.pos()
    return p.mundo.describir(x, y)


class Marcadores:
    """Mixin de Partida."""

    def marc_lista(self):
        lista = getattr(self.j, "marcadores", None)
        if not isinstance(lista, list):
            lista = self.j.marcadores = []
        lista[:] = [m for m in lista if isinstance(m, dict) and m.get("mapa") is not None]
        for m in lista:
            m.setdefault("nota", "")
        return lista

    def marc_aqui(self, metros=None):
        """Los marcadores de esta localidad cerca de ti: [Marca]."""
        x, y = self.pos()
        metros = AJ("radar_metros") if metros is None else metros
        return [Marca(m, k) for k, m in enumerate(self.marc_lista()) if m["mapa"] == self.mundo.id and math.hypot(m["x"] - x, m["y"] - y) <= metros]

    def marc_radar(self, x, y, filtro):
        """Lo que añaden los marcadores al radar: (nombre, x, y, objeto)."""
        if filtro not in ("todo", "marcadores"):
            return []
        return [(mk.nombre, mk.x, mk.y, mk) for mk in self.marc_aqui()]

    def marc_cerca_de(self, mapa, x, y, metros):
        return [Marca(m, k) for k, m in enumerate(self.marc_lista()) if m["mapa"] == mapa and math.hypot(m["x"] - x, m["y"] - y) <= metros]

    def marc_guardar(self, nombre, nota=""):
        lista = self.marc_lista()
        if len(lista) >= AJ.entero("maximo"):
            return None
        x, y = self.pos()
        mk = {"nombre": (nombre or nombre_auto(self)).strip()[:80], "nota": (nota or "").strip()[:200], "mapa": self.mundo.id, "x": x, "y": y}
        lista.append(mk)
        return mk

    def gps_a_marcador(self, mk, desvio=False):
        """El GPS hasta un marcador, también en otra localidad: primero a la salida, y al llegar, hasta el marcador."""
        if mk["mapa"] == self.mundo.id:
            g = self.fijar_gps(mk["x"], mk["y"], mk["nombre"], radio=6, desvio=desvio)
            g["final_marca"] = dict(mk)
            return True
        m = self.mapas.get(mk["mapa"])
        if m is None:
            self.app.son("error")
            self.decir(tr("Ese marcador es de una localidad que ahora no está en tu juego."), True)
            return False
        # La referencia para la conexión no debe ser un edificio aún cerrado por la historia.
        cerca = min(m.lugares.values(), key=lambda l: (not self.lugar_abierto(l),
                    math.hypot(l.x - mk["x"], l.y - mk["y"])), default=None)
        if cerca is None:
            self.app.son("error")
            self.decir(tr("No encuentro cómo llegar a {n}.").format(n=m.nombre), True)
            return False
        anterior = self.gps
        self.gps_a_lugar(cerca, elegido=True, desvio=desvio)
        if self.gps is None or self.gps is anterior:
            return False
        self.gps["final_marca"] = dict(mk)
        return True

    def marc_al_cambiar_mapa(self, marca):
        """Llegas a la localidad de un marcador al que ibas: el GPS sigue hasta él."""
        if not isinstance(marca, dict) or not self.gps:
            return
        if marca.get("mapa") != self.mundo.id:
            self.gps["final_marca"] = marca
            return
        eleccion = seleccion_robo.ruta_elegida(self)
        g = self.fijar_gps(marca["x"], marca["y"], marca["nombre"], radio=6, callar=True)
        g["final_marca"] = marca
        if eleccion:
            seleccion_robo.marcar_ruta(self, g, eleccion)
        self.decir(AJ.frase("frases_llegas", localidad=self.mundo.nombre, marca=marca["nombre"]))

    # ------------------------------------------------------------------ pasarlos a otro jugador
    def marc_ofertas(self):
        o = getattr(self, "_marc_ofertas", None)
        if o is None:
            o = self._marc_ofertas = []
        return o

    def marc_compartir(self, mk, remoto):
        if not self.online_activo() or remoto.id not in self.remotos:
            self.app.son("error")
            self.decir(tr("Esa persona ya no está conectada."), True)
            return False
        self._act(que="marcador", a=remoto.id, nombre=str(mk["nombre"])[:80], nota=str(mk.get("nota", ""))[:200], mapa=mk["mapa"],
                  x=round(float(mk["x"]), 1), y=round(float(mk["y"]), 1))
        self.app.son("marcador_enviar", cat="interfaz")
        self.decir(AJ.frase("frases_enviado", nombre=remoto.nombre, marca=mk["nombre"]), True)
        return True

    def marc_recibido(self, de, nombre, d):
        """Otro jugador te pasa un marcador: queda en espera hasta que lo aceptes o lo rechaces."""
        if getattr(self, "red", None) is None or d.get("a") != self.red.id:
            return
        try:
            mk = {"nombre": str(d.get("nombre", ""))[:80] or tr("Marcador"), "nota": str(d.get("nota", ""))[:200], "mapa": str(d.get("mapa")),
                  "x": float(d.get("x")), "y": float(d.get("y"))}
        except (TypeError, ValueError):
            return
        if mk["mapa"] not in self.mapas:
            return
        ofertas = self.marc_ofertas()
        ofertas.append({"de": nombre, "marca": mk})
        del ofertas[:-AJ.entero("ofertas_max")]
        self.son("marcador_radar", cat="interfaz")
        self.decir(AJ.frase("frases_recibido", nombre=nombre, marca=mk["nombre"]))


# ====================================================================== el menú
def menu(p):
    from .menus import EntradaTexto, Menu, Opcion
    app = p.app

    def volver_al_juego():
        while len(app.pila) > 1 and app.pila[-1] is not p:
            app.pila.pop()
        app.teclas.clear()

    def guardar():
        if len(p.marc_lista()) >= AJ.entero("maximo"):
            app.son("error")
            app.decir(tr("Tienes demasiados marcadores: borra alguno."), True)
            return
        propuesto = nombre_auto(p)

        def con_nombre(nombre):
            def con_nota(nota):
                mk = p.marc_guardar(nombre.strip() or propuesto, nota)
                app.son("guardado")
                m.refrescar(False)
                app.decir(tr("Guardado: {nombre}.").format(nombre=mk["nombre"]), True)
            app.abrir(EntradaTexto(app, tr("Una nota para el marcador, si quieres"), con_nota, maximo=200,
                                   ayuda=tr("Algo que te ayude a recordar por qué lo guardaste. Puedes dejarlo vacío: Intro lo guarda sin nota. Lo que escribas no se anota en el registro del juego.")))
        app.abrir(EntradaTexto(app, tr("Nombre del marcador"), con_nombre, inicial=propuesto, maximo=80,
                               ayuda=tr("Ya viene escrito dónde estás: cámbialo o pulsa Intro para dejarlo así. Escape no guarda nada."),
                               propuestas=[propuesto]))

    def lejos_txt(mk):
        if mk["mapa"] != p.mundo.id:
            mapa = p.mapas.get(mk["mapa"])
            return tr("en {n}").format(n=mapa.nombre if mapa else tr("otra localidad"))
        x, y = p.pos()
        return f"{M.metros(math.hypot(mk['x'] - x, mk['y'] - y))}, {p.direccion_txt(mk['x'], mk['y'])}"

    def ordenados():
        x, y = p.pos()
        lista = p.marc_lista()
        return sorted(lista, key=lambda mk: (mk["mapa"] != p.mundo.id, math.hypot(mk["x"] - x, mk["y"] - y) if mk["mapa"] == p.mundo.id else 0, str(mk["nombre"]).lower()))

    def baliza(mk):
        """Elige este marcador como baliza (orientacion.py, 1.8.3), o lo quita. Solo uno a la vez."""
        nuevo = not mk.get("baliza")
        for otro in p.marc_lista():
            otro.pop("baliza", None)
        if nuevo:
            mk["baliza"] = True
        app.son("menu_ok")
        if nuevo and not p.cfg["balizas_varias"]:
            app.decir(tr("Marcador elegido como baliza. Para que suene, pon Varias balizas a la vez en Opciones, Orientación y avisos."), True)
        else:
            app.decir(tr("Marcador elegido como baliza.") if nuevo else tr("Ya no es tu baliza."), True)

    def abrir_marca(mk):
        def f():
            def ir():
                volver_al_juego()
                p.gps_a_marcador(mk)

            def renombrar():
                def hecho(t):
                    if t.strip():
                        mk["nombre"] = t.strip()[:80]
                        app.decir(tr("Ahora se llama {n}.").format(n=mk["nombre"]), True)
                app.abrir(EntradaTexto(app, tr("Nombre del marcador"), hecho, inicial=mk["nombre"], maximo=80))

            def nota():
                def hecho(t):
                    mk["nota"] = t.strip()[:200]
                    app.decir(tr("Nota guardada.") if mk["nota"] else tr("Nota quitada."), True)
                app.abrir(EntradaTexto(app, tr("Nota del marcador"), hecho, inicial=mk.get("nota", ""), maximo=200,
                                       ayuda=tr("Déjala vacía para quitarla. Lo que escribas no se anota en el registro del juego.")))

            def borrar():
                if mk in p.marc_lista():
                    p.marc_lista().remove(mk)
                app.son("menu_atras")
                app.cerrar(sub)
                m.refrescar(False)
                app.decir(tr("Marcador borrado: {n}.").format(n=mk["nombre"]), True)

            def compartir():
                rem = list(getattr(p, "remotos", {}).values()) if p.online_activo() else []
                if not rem:
                    app.son("error")
                    app.decir(tr("No hay nadie conectado contigo. Se comparte jugando con amigos o en un servidor."), True)
                    return
                elige = Menu(app, tr("¿A quién se lo pasas?"), [Opcion(r.nombre, (lambda r=r: (app.cerrar(elige), p.marc_compartir(mk, r))),
                                                                     ayuda=tr("Le llega al momento y decide si lo acepta.")) for r in rem] + [Opcion(tr("Cancelar"), lambda: app.cerrar(elige))])
                app.abrir(elige)
            sub = Menu(app, lambda: f"{mk['nombre']}, {lejos_txt(mk)}" + (f". {mk['nota']}" if mk.get("nota") else ""), [
                Opcion(tr("Ir con el GPS"), ir, ayuda=tr("Vuelves al juego con el GPS hacia el marcador. Si está en otra localidad, te lleva primero a la salida, la estación o el embarcadero, y al llegar allí sigue solo hasta él.")),
                Opcion(tr("Cambiar el nombre"), renombrar, ayuda=tr("Cómo lo dicen la lista, el radar y el GPS.")),
                Opcion(lambda: tr("Nota: {n}").format(n=mk.get("nota") or tr("ninguna")), nota, ayuda=tr("Intro para escribirla o cambiarla.")),
                Opcion(tr("Pasárselo a un amigo"), compartir, ayuda=tr("Jugando con amigos o en un servidor, se lo pasas a otro jugador, que decide si lo guarda.")),
                Opcion(lambda: tr("Usarlo como baliza: {v}").format(v=tr("sí") if mk.get("baliza") else tr("no")), lambda: baliza(mk),
                       ayuda=tr("Con la opción Varias balizas a la vez, de Orientación y avisos, el marcador elegido como baliza suena con su timbre mientras estás en su localidad. "
                                "Solo uno a la vez: elegir este quita el anterior.")),
                Opcion(tr("Borrar este marcador"), borrar, ayuda=tr("Lo quita de la lista. No se puede deshacer.")),
                Opcion(tr("Volver"), lambda: app.cerrar(sub))])
            app.abrir(sub)
        return f

    def ofertas():
        def ops_o():
            lista = []
            for o in list(p.marc_ofertas()):
                def aceptar(o=o):
                    if len(p.marc_lista()) >= AJ.entero("maximo"):
                        app.son("error")
                        app.decir(tr("Tienes demasiados marcadores: borra alguno."), True)
                        return
                    p.marc_lista().append(dict(o["marca"]))
                    p.marc_ofertas().remove(o)
                    app.son("guardado")
                    sub.refrescar(False)
                    app.decir(AJ.frase("frases_aceptado", marca=o["marca"]["nombre"]), True)

                def rechazar(o=o):
                    p.marc_ofertas().remove(o)
                    app.son("menu_atras")
                    sub.refrescar(False)
                    app.decir(tr("Rechazado."), True)
                mapa = p.mapas.get(o["marca"]["mapa"])
                texto = tr("De {de}: {n}, en {loc}").format(de=o["de"], n=o["marca"]["nombre"], loc=mapa.nombre if mapa else "")
                lista.append(Opcion(tr("Aceptar. ") + texto, aceptar, ayuda=o["marca"].get("nota") or tr("Lo guarda en tu lista.")))
                lista.append(Opcion(tr("Rechazar. ") + texto, rechazar, ayuda=tr("No lo guardas.")))
            if not lista:
                lista.append(Opcion(tr("No queda ninguno"), ayuda=tr("Cuando otro jugador te pase un marcador, saldrá aquí.")))
            return lista
        sub = Menu(app, tr("Marcadores que te pasan"), ops_o)
        app.abrir(sub)

    def ops():
        lista = [Opcion(tr("Guardar un marcador en mi posición actual"), guardar,
                        ayuda=tr("Recuerda este punto exacto para volver luego con el GPS. Le pones nombre y, si quieres, una nota."))]
        if p.marc_ofertas():
            lista.append(Opcion(lambda: tr("Marcadores que te pasan: {n}").format(n=len(p.marc_ofertas())), ofertas,
                                ayuda=tr("Los que te han pasado otros jugadores. Tú decides cuáles guardas.")))
        for mk in ordenados():
            lista.append(Opcion(f"{mk['nombre']}, {lejos_txt(mk)}", abrir_marca(mk),
                                ayuda=mk.get("nota") or tr("Intro para ir con el GPS, cambiarle el nombre o la nota, pasárselo a un amigo o borrarlo.")))
        return lista
    m = Menu(app, lambda: tr("Marcadores personales: {n}").format(n=len(p.marc_lista())), ops,
             intro=tr("De más cerca a más lejos. Intro abre cada uno. En el radar y en el explorador de mapa suenan con su sonido"))
    app.abrir(m)
