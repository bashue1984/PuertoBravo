"""Cénit, la ciudad que perdió su frecuencia tras la evacuación de Aurora."""
import pygame

from . import distritos_cenit, oficios_cenit, orbita, recursos_infinitos as RI, rompeolas, senderos
from .i18n import tr
from .menus import Menu, Opcion


def _aurora(p):
    a = (p.j.comunidad.nucleo or {}).get("alianza_alienigena")
    if isinstance(a, dict) and isinstance(d := a.get("aurora"), dict) and d.get("repatriacion") is True:
        return d


def opcion(p, *, contexto=None):
    aurora = _aurora(p)
    if aurora is None:
        return []
    permiso = senderos.permiso(p, "hogar_aurora")
    app = p.app

    def vigente():
        return (permiso() and p.cfg["epoca_orbita"] and _aurora(p) is aurora and orbita._adulto(p)
                and not p.caida and not p.rendido and not getattr(p, "capturado", False)
                and not p.sis.posesion.vista_remota() and (contexto is None or contexto()))

    def entrar():
        if not vigente() or not app.pila or fila not in getattr(app.pila[-1], "opciones", ()):
            return
        datos = orbita._datos(p)
        if not datos:
            return
        origen = app.pila[-1]
        d = aurora.get("cenit")
        if not isinstance(d, dict):
            d = aurora["cenit"] = {"v": 1}
        for k in ("poderes", "energia"):
            if k in aurora:
                d[k] = aurora[k]

        def en_ciudad():
            return vigente() and origen in app.pila and aurora.get("cenit") is d

        app.abrir(Distrito(p, d, distritos_cenit.planos(), datos[1], en_ciudad, lambda *args: ""))

    if not vigente():
        return []
    fila = Opcion(tr("Explorar Cénit"), entrar,
                  ayuda=tr("Tres barrios esperan noticias de Aurora. Repara la radio, conoce a la gente o trabaja por tu cuenta."))
    return [fila]


class Distrito(orbita.Expedicion):
    sectores = ("muelle", "jardin", "observatorio")
    sin_prision = True

    def cargar(self, sector):
        super().cargar(sector)
        d = self.d
        obras = d.get("obras")
        if not isinstance(obras, list) or obras != list(self.sectores[:len(obras)]):
            d["obras"] = []
        cafes = d.get("cafes")
        d["cafes"] = [k for k in self.sectores if isinstance(cafes, list) and k in cafes]
        self.visitados = {1} if self.clave in d["obras"] else set()
        self.destino = 1 if self.siguiente_obra() == self.clave else 4

    def cerrado(self):
        super().cerrado()
        if self.vigente():
            aurora = _aurora(self.p)
            for k in ("poderes", "energia"):
                if k in self.d:
                    aurora[k] = self.d[k]

    def siguiente_obra(self):
        return next((k for k in self.sectores if k not in self.d["obras"]), None)

    def objetivo(self):
        clave = self.siguiente_obra()
        if clave is None:
            return tr("Cénit y Aurora vuelven a hablar por radio.")
        m = self.mapas[clave]
        return tr("Próxima reparación. {lugar}, {barrio}.").format(lugar=m["paradas"][0], barrio=m["nombre"])

    def guia_orbital(self):
        return " ".join((self.objetivo(), senderos.ayuda(),
                         tr("J o H para hablar de cerca. N localiza a los vecinos. I abre los poderes. O abre los oficios. La cuarta parada comunica los barrios.")))

    def tecla(self, ev):
        if (ev.key not in (pygame.K_p, pygame.K_x, pygame.K_h, pygame.K_j, pygame.K_o)
                or not self.app.pila or self.app.pila[-1] is not self or not self.vigente()):
            return super().tecla(ev)
        if (getattr(ev, "mod", 0) & (pygame.KMOD_CTRL | pygame.KMOD_ALT)
                or not getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False))):
            return
        self.radar.parar()
        if ev.key == pygame.K_j and not self.radar.cerca() and self.tripulacion.personal and self.p.cfg["viajeros_epocas"]:
            return self.tripulacion.localizar()
        if ev.key in (pygame.K_h, pygame.K_j):
            return self.hablar()
        if ev.key == pygame.K_o:
            return oficios_cenit.abrir(self)
        return self.anunciar(self.guia_orbital())

    def hablar(self):
        cercanos = self.radar.cerca()
        for nombre in sorted(cercanos, key=lambda n: self.radar.seguir != ("persona", n)):
            origen = next(k for k in self.sectores if self.mapas[k]["tripulante"] == nombre)
            antes = (tr("Soy piloto. En la niebla reconozco el puerto por su silbido. Desde el éxodo no oigo nada."),
                     tr("Las raíces de mis árboles vibran con las llamadas del muelle. Ayer volvió a moverse una hoja."),
                     tr("Mi hermana se quedó en Aurora. Le prometí que la primera llamada sería para ella."))
            despues = (tr("Hoy he traído el primer barco sin ver la orilla. ¡Qué bien suena mi ciudad!"),
                       tr("¿Ves esas flores? Se abren al oír las voces de quienes las plantaron."),
                       tr("Mi hermana contestó antes de que pudiera decir mi nombre. Me reconoció por la risa."))
            texto = antes if self.siguiente_obra() else despues
            return self.anunciar(nombre + ". " + texto[self.sectores.index(origen)] + " " + self.objetivo())
        self.anunciar(tr("No hay nadie a dos pasos. Pulsa J para localizar a los vecinos."))

    def visitar(self):
        if not self.app.pila or self.app.pila[-1] is not self or not self.vigente():
            return
        n = self.mapa[self.pos]
        if n == "1":
            return self.reparar()
        if n == "2":
            self.d.update(salud=100, energia=100)
            self.app.son("menu_ok")
            return self.leer(tr("La estación restaura la energía y el traje."))
        if n == "3":
            return self.cafe()
        if n == "4":
            return self.enlace()
        self.leer(self.objetivo())

    def reparar(self):
        if self.siguiente_obra() != self.clave:
            return self.leer(self.objetivo())
        if not RI.abastecer(self.p, agua=1, materiales=1, piezas=1):
            return self.leer()
        self.d["obras"].append(self.clave)
        self.visitados.add(1)
        self.destino = 4
        escenas = (tr("Quitas la sal del contacto. La boya silba dos veces. Narel reconoce una llamada de auxilio del jardín."),
                   tr("Unes los cables entre las raíces. Iralú oye el eco de la boya y descubre que la cúpula transmite al vacío."),
                   tr("Giras la antena hacia Aurora. Samirén llama a su hermana. Al otro lado, una voz pide que no cuelgue."))
        self.app.son("menu_ok")
        self.leer(" ".join((escenas[self.d["sector"]], tr("Recibes una unidad de agua, una de materiales y una pieza."),
                            self.objetivo())))

    def cafe(self):
        cafes = self.d["cafes"]
        if self.clave not in cafes:
            cafes.append(self.clave)
            self.p.cambiar_animo(2)
        recuerdos = (tr("Con el café te sirven una cinta del último barco. Entre los silbidos, un niño pregunta dónde duerme la ciudad."),
                     tr("En una taza de té flota una flor de papel. Dentro hay un dibujo infantil de una cama bajo las estrellas."),
                     tr("El camarero guarda una carta sin firma. «He encontrado mi cama. Desde aquí veo todas las casas a la vez»."))
        texto = recuerdos[self.d["sector"]]
        if len(cafes) == len(self.sectores):
            texto += " " + tr("Reconoces la cama del dibujo en la cúpula. El niño era Samirén. Nunca dejó de vigilar las casas vacías.")
        else:
            texto += " " + tr("Recuerdos de los cafés, {n} de tres.").format(n=len(cafes))
        self.leer(texto)

    def enlace(self):
        origen = self.clave

        def viajar(clave):
            if (self.app.pila[-2:] != [self, menu] or not self.vigente() or self.clave != origen
                    or self.pos != self.puntos[4] or self.d["sector"] != self.sectores.index(origen)):
                return
            for k in ("pos", "patrulla", "paradas"):
                self.d.pop(k, None)
            self.cargar(self.sectores.index(clave))
            self.app.cerrar(menu)

        filas = [Opcion(tr("Viajar a {nombre}").format(nombre=self.mapas[k]["nombre"]), lambda k=k: viajar(k))
                 for k in self.sectores if k != origen]
        menu = Menu(self.app, self.nombre(4), [], intro=self.objetivo())
        menu._fuente = lambda: filas + rompeolas.opcion(self, menu)
        self.app.abrir(menu)
