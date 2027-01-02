"""Acciones físicas de interacción, con permiso comprobado al ejecutarlas."""
import random

from . import gente, espiritu_estado as espiritu
from .i18n import tr
from . import estacionamiento, intro_seleccion, menus_distrito


def recoger(self, o):
    if getattr(o, "_recogido_por_vecino", False) or espiritu.observador(self):
        return
    if getattr(o, "tr_obstaculo", None) is not None:
        self.decir(o.nombre + ". " + tr("Usa Retirar tus pinchos y barreras del mapa en el menú de Trucos."))
        return
    from . import trucos_armas
    if trucos_armas.recoger(self, o):
        return
    j = self.j
    if o.tipo == "mision" and self.mision_abrir(o):          # una caja que tarda en abrirse: empieza, y se coge sola al acabar
        return
    if o.tipo == "mision" and getattr(o, "rehen", False):    # tu familiar, en el rescate: le desatas (familia_peligro.py)
        self.fp_liberar(o)
        return
    if o.tipo == "animal_suelto":                            # un animal extraviado, a tu lado (sucesos_entorno.py)
        return self.sis.sucesos_entorno.coger()
    if o.tipo == "golpes_oficios":                           # un punto del golpe, una puerta de servicio, un escombro, un recado... (golpes_oficios.py)
        self.go_recoger(o)
        return
    if o.canal:
        o.canal.parar()
    if o in self.objetos:
        self.objetos.remove(o)
    o.recogido = True
    if o.tipo == "mascota":                                  # la mascota perdida: la coges, o se escapa (mascotas.py)
        o.recogido = False
        self.masc_coger(o)
        return
    if o.tipo == "casquillos":                               # los casquillos que dejaste: una prueba menos (pruebas_crimen.py)
        self.pc_recoger(o)
        return
    if o.tipo in ("municion", "arma"):                       # lo que suelta un enemigo caído
        self.recoger_botin(o)
        return
    if o.tipo == "valor":                                    # un objeto de valor: a la mochila, si cabe (mochila.py)
        self.moc_recoger(o)
        return
    if o.tipo == "placa_policia":                            # la placa de un agente muerto (suplantacion.py, 1.8.4)
        self.sup_coger_placa(o)
        return
    self.son("recoger", cat="interfaz")
    if o.tipo == "dinero" and not self.sis.policia_pruebas.recoger(o):      # de agente, el de un caído es una prueba
        self.dar_dinero(o.valor, tr("Recoges dinero"))
    elif o.tipo == "casete":
        j.casetes.append(o.tag)
        n = len(j.casetes)
        total = self.total_casetes()
        premio = self.precio("casete_premio", 250)
        self.dar_dinero(premio)
        self.decir(tr('Has encontrado un objeto de colección, {nombre}: llevas {n} de {total}. Premio de {premio} euros.').format(nombre=(o.nombre), n=(n), total=(total), premio=(premio)))
        # Cada cinco, un premio. Ni estos ni el lote completo dan fama en la calle: encontrar cosas no es cosa
        # del mundo del delito, y la subían a quien juega limpio sin que lo buscara (issue 28).
        if n % 5 == 0 and n != total:
            self.dar_dinero(self.precio("casete_cinco", 1000))
            self.decir(tr('Ya son {n}. Un coleccionista te adelanta {precio} euros.').format(n=(n), precio=(self.precio('casete_cinco', 1000))))
        if n == total:
            self.dar_dinero(self.precio("casete_todos", 20000))
            self.decir(tr('¡Has encontrado todos los objetos de colección! Un coleccionista te paga {precio} euros por el lote completo.').format(precio=(self.precio('casete_todos', 20000))))
    elif o.tipo == "mision":
        self.decir(tr('Tienes: {nombre}.').format(nombre=(o.nombre)))
        if self.mision and self.mision.get("objeto") is o:
            self.mision["objeto"] = None
            self.mision["recogido"] = True


def interactuar(self):
    if espiritu.observador(self):
        return self.sis.espiritu_acciones.inspeccionar()
    from . import misiones_captura
    if misiones_captura.interactuar(self) or intro_seleccion.usar(self):
        return
    j = self.j
    x, y = self.pos()
    if self.agente_intro() or self.caza_intro():             # de servicio: detener a quien se ha rendido, o tratar con el conductor que ha parado; o esposar a quien buscas por una recompensa (recompensas.py)
        return
    if self.tm_intro() or self.sis.combate_mas.intro() or self.sis.furgon.intro():      # un testigo (testigos.py), un rehén (combate_mas.py) o la caja de un furgón blindado
        return
    if self.sis.nucleo.contacto_alienigena():
        return
    if self.sup_intro():                                     # con la placa de un agente muerto: requisar, pedir paso o sacar información (suplantacion.py)
        return
    mar = self.mundo.tipo == "mar"
    if not j.veh or mar:
        for o in sorted(self.objetos, key=lambda o: o.dist(x, y)):
            if o.dist(x, y) <= (10.0 if mar else 3.0):
                self.recoger(o)
                return
    l = self.lugar_al_alcance()
    if menus_distrito.puerta(self, l, entrar):
        return
    if l:
        return entrar(self, l)
    if not j.veh:
        cerca = [p for p in self.personas if not p.muerto and p.dist(x, y) < 3.5]
        if cerca:
            p = min(cerca, key=lambda p: (p.tipo in ("perro", "aliado"), p.tipo == "aliado", p.dist(x, y)))     # primero la gente de la calle; tu perro y los tuyos siempre están al lado
            if p.tipo == "perro":
                from . import menus_extra
                menus_extra.menu_perro(self)
            elif p.tipo == "aliado":
                self.son("murmullo", xy=(p.x, p.y))
                self.decir(f"{p.nombre}: " + random.choice((tr("Aquí estoy. Tú mandas."), tr("Todo tranquilo por ahora."), tr("Yo te cubro."), tr("Cuando quieras nos movemos.")))
                           + " " + self.salud_aliado_txt(p), True)
            elif p.hostil:
                self.decir(tr('{nombre} no quiere hablar.').format(nombre=(p.nombre)), True)
            elif p.estado == "huye":
                self.decir(tr('{nombre} pasa corriendo, muerto de miedo, y no se para.').format(nombre=(p.nombre)), True)
            else:
                self.son("murmullo", xy=(p.x, p.y))
                self.decir(f"{p.nombre}: {gente.frase_calle(self.reloj)}", True)
            return
    if estacionamiento.interactuar(self):
        return
    self.decir(tr("Aquí no hay nada con lo que interactuar. Pulsa Tabulador para explorar con el radar."), True)


def entrar(self, l):
    """Acción nativa de la puerta, también al elegirla desde la acera del distrito."""
    from . import menus_juego as mj
    j = self.j
    ms = self.misiones_en_lugar(l.id)
    if ms and not self.mision:
        if j.veh and abs(j.veh.vel) > 2:
            self.decir(tr("Detén el vehículo primero."), True)
            return
        marcada = next((m for m in ms if m["id"] == getattr(self, "mision_marcada", None)), None)
        from . import mision_al_entrar                   # preguntar si la haces o solo entras, con su opción (1.8.4, foro)
        mision_al_entrar.decidir(self, l, ms, marcada)   # varias aquí y ninguna marcada: eliges tú, no la primera de la lista
        return
    mj.lugar(self, l)
