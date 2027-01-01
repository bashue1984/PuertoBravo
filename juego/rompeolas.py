"""Una llamada tras la restauración de la radio. El archivo sumergido de Cénit."""
import pygame

from . import orbita, recursos_infinitos as RI, senderos
from .i18n import tr
from .menus import Menu, Opcion


def plano():
    return {"rompeolas": dict(
        id="rompeolas", nombre=tr("El rompeolas"), enemigos=3,
        mision=tr("Una voz bajo el agua pide ayuda. Repara la bomba, recupera las grabaciones y vuelve a la esclusa."),
        vida=tr("El archivo vuelve a estar a salvo."),
        paradas=[tr("Bomba de achique"), tr("Puesto de socorro"), tr("Archivo sumergido"), tr("Esclusa de salida")],
        filas=[
            "#######################",
            "#.......#..3..#.......#",
            "#.###.#.#.###.#.#.###.#",
            "#.#...#...#.#...#...#.#",
            "#.#.#######.#######.#.#",
            "#...#.............#...#",
            "###.#.###.###.###.#.###",
            "#1..#...#.....#...#..4#",
            "#.#####.###.###.#####.#",
            "#.......#.....#.......#",
            "#.#####.#.###.#.#####.#",
            "#...2...#..0..#.......#",
            "#######################",
        ])}


def opcion(s, menu):
    def entrar():
        if (s.app.pila[-2:] != [s, menu] or not s.vigente() or s.siguiente_obra()
                or s.pos != s.puntos[4] or s.d.get("archivo") in ("ambos", "puerto", "jardin")):
            return
        s.app.cerrar(menu)
        if not s.app.pila or s.app.pila[-1] is not s or not s.vigente():
            return
        d = s.d.setdefault("rompeolas", {})
        if not isinstance(d, dict):
            return
        for k in ("poderes", "energia", "salud"):
            if k in s.d:
                d[k] = s.d[k]

        def vigente():
            return s in s.app.pila and s.vigente() and s.d.get("rompeolas") is d

        s.app.abrir(Archivo(s, d, vigente))

    if s.siguiente_obra():
        return []
    if s.d.get("archivo") in ("ambos", "puerto", "jardin"):
        return [Opcion(_final(s.d["archivo"]))]
    return [Opcion(tr("Explorar el rompeolas"), entrar, ayuda=plano()["rompeolas"]["mision"])]


def _final(clave):
    return {"puerto": tr("Narel transmite las voces perdidas desde la boya. Las familias se reúnen en el muelle."),
            "jardin": tr("Iralú guarda las voces en semillas. Cada primavera el jardín cuenta otra historia."),
            "ambos": tr("Samirén reconoce su propia voz de niño. El archivo florece en el jardín y se oye en el puerto.")}[clave]


class Archivo(orbita.Expedicion):
    sectores = ("rompeolas",)
    sin_prision = True

    def __init__(self, ciudad, d, vigente):
        self.ciudad = ciudad
        super().__init__(ciudad.p, d, plano(), ciudad.reglas, vigente, lambda *args: "")
        if d.get("cintas"):
            self.visitados.add(3)
        self.destino = 4 if 3 in self.visitados else 3 if 1 in self.visitados else 1

    def cerrado(self):
        super().cerrado()
        if self.vigente():
            for k in ("poderes", "energia", "salud"):
                if k in self.d:
                    self.ciudad.d[k] = self.d[k]

    def guia_orbital(self):
        return senderos.ayuda() + " " + tr("Q elige enemigo. Espacio dispara. T negocia. I abre los poderes. X abre la consola.")

    def tecla(self, ev):
        if (ev.key in (pygame.K_p, pygame.K_j, pygame.K_n) and self.vigente()
                and self.app.pila and self.app.pila[-1] is self):
            return self.anunciar(self.guia_orbital())
        return super().tecla(ev)

    def visitar(self):
        if not self.app.pila or self.app.pila[-1] is not self or not self.vigente():
            return
        n = self.mapa[self.pos]
        if n == "2":
            self.d.update(salud=100, energia=100)
            return self.leer(tr("La estación restaura la energía y el traje."))
        if n == "1" and 1 not in self.visitados:
            self.visitados.add(1)
            self.d["paradas"] = [1]
            self.destino = 3
            self.app.son("taller_listo")
            return self.leer(tr("El agua baja. Tras el cristal hay miles de cintas con nombres de pasajeros."))
        if n == "3" and 1 in self.visitados and not self.d.get("cintas"):
            self.d["cintas"] = True
            self.visitados.add(3)
            self.destino = 4
            self.app.son("menu_ok")
            return self.leer(tr("Recoges las cintas. Una voz pregunta dónde duerme la ciudad."))
        if n != "4" or not self.d.get("cintas"):
            self.destino = 4 if self.d.get("cintas") else 3 if 1 in self.visitados else 1
            return self.leer(self.indicacion(self.destino))
        if self.patrulla:
            return self.leer(tr("Quedan fuerzas hostiles. Pulsa Q para localizarlas o T para negociar su retirada."))
        self.repartir()

    def repartir(self):
        def entregar(clave, lote):
            if (self.app.pila[-2:] != [self, menu] or not self.vigente() or self.patrulla
                    or self.pos != self.puntos[4] or not self.d.get("cintas") or self.ciudad.d.get("archivo") in ("ambos", "puerto", "jardin")
                    or clave == "ambos" and len(self.ciudad.d["cafes"]) != 3 or not RI.abastecer(self.p, **lote)):
                return
            self.ciudad.d["archivo"] = clave
            self.app.cerrar(menu)
            self.app.cerrar(self)
            self.anunciar(_final(clave))

        filas = [Opcion(tr("Emitir desde el puerto. Seis piezas."), lambda: entregar("puerto", dict(piezas=6))),
                 Opcion(tr("Plantar en el jardín. Seis materiales."), lambda: entregar("jardin", dict(materiales=6)))]
        if len(self.ciudad.d["cafes"]) == 3:
            filas.append(Opcion(tr("Compartir con ambos. Seis piezas y seis materiales."),
                                lambda: entregar("ambos", dict(piezas=6, materiales=6))))
        else:
            filas.append(Opcion(tr("Puedes volver tras escuchar los tres recuerdos de los cafés.")))
        menu = Menu(self.app, tr("El destino del archivo"), filas)
        self.app.abrir(menu)
