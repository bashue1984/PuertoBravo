"""Incidentes opcionales de la flota histórica. Las decisiones siguen al vehículo."""
from .i18n import tr
from .menus import Menu, Opcion

HISTORICOS = {"fl_titanic", "fl_olympic", "fl_concorde", "fl_comet"}


class Salvamento:
    def __init__(self):
        self.fase = "alerta"
        self.a_salvo = set()
        self.salvado = self.finalizado = False

    def opciones(self, s, volver):
        aire = s.tipo == "avion"
        nombre = tr("Fallo de motor") if aire else tr("Iceberg a proa")
        if self.finalizado:
            nombre = tr("A salvo") if self.salvado else tr("Evacuación terminada")
        return [Opcion(nombre, lambda: self.abrir(s, volver()),
                       ayuda=tr("Emergencia opcional. Puedes salvar a los viajeros y al vehículo."))]

    def abrir(self, s, volver):
        p, v, app = s.p, s.vehiculo, s.app
        if app.pila[-1] is not volver or not s.control_valido():
            return
        app.cerrar(volver)
        if self.finalizado:
            return app.decir(tr("Personas a salvo: {n}.").format(n=len(self.a_salvo)), True)
        aire = s.tipo == "avion"
        tripulacion = s.estado["equipo"]
        nombres = {"tecnica": "Lidia", "musico": "Bruno", "oficial": "Inés"}

        def vivos():
            return {k for k in nombres if not tripulacion[k].muerto and tripulacion[k].salud > 0
                    and not getattr(tripulacion[k], "desaparecido", False)}

        def vigente():
            return (app.pila[-1] is menu and s.control_valido() and not self.finalizado
                    and getattr(p, "_combate_interior", None) is s and not p.transicion)

        def terminar(salvar, truco=False):
            if not vigente() or (truco and not p.truco("vehiculo_indestructible")):
                return
            if truco:
                p.trucos_usar()
            if salvar:
                self.a_salvo.update(vivos())
                v.salud = max(v.salud, self.salud)
                self.salvado = True
            self.finalizado = True
            app.cerrar(menu)
            app.decir((tr("Peligro superado. El vehículo puede seguir su viaje.") if salvar else
                       tr("Evacuación terminada. El vehículo necesita reparaciones.")) +
                      " " + tr("Personas a salvo: {n}.").format(n=len(self.a_salvo)), True)

        def avanzar(fase):
            if not vigente():
                return
            if fase == "socorro":
                if not p.truco_veh_intacto(v) and not p.truco("vehiculo_indestructible"):
                    v.salud = max(1., v.salud * .55)
                p.son("error", cat="interfaz")
            self.fase = fase
            menu.i = 0
            menu.al_entrar()

        def ayudar(k):
            if not vigente() or k not in vivos():
                return
            self.a_salvo.add(k)
            if vivos() <= self.a_salvo:
                terminar(False)
            else:
                menu.refrescar(True)

        def titulo():
            if self.fase == "alerta":
                return tr("Vibración en el motor. Hay una pista cercana.") if aire else tr("El vigía avisa de hielo por delante.")
            if self.fase == "socorro":
                return tr("Hay daños. Lidia propone una reparación.") if "tecnica" in vivos() else tr("Hay daños.")
            if self.fase == "reparar":
                return tr("La tripulación espera tu señal.")
            return tr("Evacuación")

        def ops():
            filas = []
            if self.fase == "alerta":
                filas.append(Opcion(tr("Dar la alarma"), lambda: avanzar("socorro"),
                                    ayuda=tr("Prepara la evacuación. El vehículo sufrirá daños.")))
                filas.append(Opcion(tr("Desviarse a la pista de emergencia") if aire else tr("Cambiar el rumbo para evitar el hielo"),
                                    lambda: terminar(True)))
            elif self.fase == "socorro":
                filas.append(Opcion(tr("Abrir todas las salidas") if aire else tr("Abrir los botes a todos"),
                                    lambda: avanzar("evacuar"),
                                    ayuda=tr("Rechaza el reparto injusto de plazas y ayuda a quien lo necesite.")))
                filas.append(Opcion(tr("Organizar las reparaciones"), lambda: avanzar("reparar")))
            elif self.fase == "reparar":
                filas.append(Opcion(tr("Comprobar el motor de reserva") if aire else tr("Cerrar las puertas estancas y activar las bombas"),
                                    lambda: terminar(True)))
                filas.append(Opcion(tr("Evacuar"), lambda: avanzar("evacuar")))
            else:
                for k in sorted(vivos() - self.a_salvo):
                    filas.append(Opcion(tr("Ayudar a {nombre}").format(nombre=nombres[k]), lambda k=k: ayudar(k)))
                if not filas:
                    filas.append(Opcion(tr("Terminar la evacuación"), lambda: terminar(False)))
            if p.truco("vehiculo_indestructible"):
                filas.append(Opcion(tr("Rescate inmediato"), lambda: terminar(True, True)))
            return filas

        if self.fase == "alerta":
            self.salud = v.salud
        menu = Menu(app, titulo, ops)
        app.abrir(menu)
