"""El vehículo aparcado delante de un sitio: el de tu negocio se coge con su llave, y el de un servicio, para hacer un turno.

Delante de muchos edificios hay un vehículo suyo (campo «vehiculo» del lugar): la moto de la mensajería, la ambulancia del
hospital, el autobús de la estación. Al subir con la F:

- Si el negocio es tuyo, tienes la llave: ni pregunta ni es delito. Sigue siendo del negocio, así que no se puede vender ni
  poner a tu nombre.
- Si es de un servicio en el que ya has trabajado, te lo dejan: subes sin robarlo, y la J empieza el turno.
- Si es de un servicio en el que nunca has trabajado, se te ofrece empezar un turno. También puedes robarlo o dejarlo.

El coche patrulla va aparte, con el oficio de policía (agente.py). Opción «Llaves de los vehículos de tus negocios y de los
servicios» (Opciones, Movimiento y conducción). Las frases, con las de novatos.py. Subsistema p.sis.vehiculo_puerta."""
from .i18n import tr
from . import pacifismo, espiritu_estado as espiritu
from .menus import Menu, Opcion
from .novatos import AJ
from .subsistemas import Subsistema, registrar

MODOS = ("si", "negocios", "no")


@registrar
class VehiculoPuerta(Subsistema):
    nombre = "vehiculo_puerta"

    def __init__(self, p):
        super().__init__(p)
        self._robar = []                                         # los que ya has dicho que quieres robar

    def modo(self):
        try:
            v = self.p.cfg["llaves_puerta"]
        except (KeyError, TypeError, AttributeError):
            v = "si"
        return v if v in MODOS else "si"

    def lugar_de(self, v):
        """El sitio al que pertenece un vehículo aparcado en su puerta, o None."""
        plaza = getattr(v, "plaza", None)
        if v.ia != "aparcado" or not isinstance(plaza, str) or not plaza.startswith("L:"):
            return None
        return self.p.lugares.get(plaza[2:])

    def es_tuyo(self, l):
        """¿Es tuyo este negocio? Comprado, o un local que has montado tú. Con el precinto puesto, no se saca nada."""
        j, p = self.j, self.p
        e = (j.locales or {}).get(l.id)
        suyo = l.id in j.propiedades or (isinstance(e, dict) and e.get("modo") == "propio")
        return suyo and not p.sis.licitaciones.precintado(l)

    def _prestar(self, v):
        v.cerrado = v.con_alarma = False
        v.propio = v.alquilado = v.de_trabajo = True             # con su llave, y no es tuyo para venderlo (desguace.py)

    def al_entrar(self, v, *, remoto=False):
        """La F va a subir a este vehículo (conduccion._entrar_salir). True si se ha abierto la pregunta y hay que esperar."""
        p, modo = self.p, self.modo()
        l = self.lugar_de(v) if modo != "no" and not getattr(v, "propio", False) else None
        if l is None:
            return False
        if self.es_tuyo(l):
            self._prestar(v)
            p.decir(AJ.frase("frases_llave_negocio", lugar=l.nombre), True)
            return False
        mo = p.vehiculo_oficio_del_lugar(l)
        if modo != "si" or mo is None or mo["id"] != v.modelo.get("id") or p.mision or p.trabajo or (p.j.estrellas and not p.truco("trabajar_buscado")):
            return False
        if p.servicios_de(mo["trabajo"]):
            self._prestar(v)
            p.decir(AJ.frase("frases_llave_servicio", lugar=l.nombre), True)
            return False
        if v in self._robar:                                     # ya has dicho que lo quieres robar
            return False
        self._preguntar(v, l, mo, remoto=remoto)
        return True

    def confirmar(self, v, *, remoto=False):
        """Una confirmación no vuelve a elegir entre los coches de la calle."""
        p = self.p
        if (p.app.partida is not p or p.transicion or (p.j.veh is not None and not remoto)
                or p.j.veh is v or v.muerto
                or v not in p.vehiculos or v.salud <= 0 or espiritu.observador(p)):
            return
        if remoto and p.truco("entrar_en_cualquiera"):
            return p._tomar_mandos_remoto(v)
        if v.dist(*p.pos()) <= 5.5 and not getattr(v, "volando", False):
            return p._tomar_mandos(v)
        p.decir(tr("Esa plaza ya no está disponible."), True)

    def _preguntar(self, v, l, mo, *, remoto=False):
        from .trabajos import NOMBRE_TRABAJO
        p = self.p
        app = p.app

        def turno():
            app.cerrar(m)
            p.coger_vehiculo_oficio(l)

        def robar():
            if pacifismo.avisar(p):
                return
            app.cerrar(m)
            self._robar = [x for x in self._robar if not x.muerto][-8:] + [v]
            self.confirmar(v, remoto=remoto)

        def dejar():
            app.cerrar(m)
            p.decir(AJ.frase("frases_llave_dejar"), True)
        oficio = NOMBRE_TRABAJO[mo["trabajo"]]
        m = Menu(app, AJ.frase("frases_llave_pregunta", vehiculo=str(v.nombre), lugar=l.nombre, oficio=oficio), [
            Opcion(tr("Empezar un turno"), turno, ayuda=tr("Te lo prestan para trabajar: no es robarlo. La J, ya dentro, termina el turno. Desde tu primer servicio, "
                                                            "la próxima vez te subes sin que te pregunten.")),
            Opcion(tr("Robarlo"), robar, ayuda=tr("Fuerzas la cerradura y te lo llevas. Es un delito: la policía puede buscarte.")),
            Opcion(tr("No, dejarlo"), dejar, ayuda=tr("No haces nada."))])
        m.i = 0
        app.abrir(m)


def opciones(si_no, lista_p, D):
    return [lista_p("llaves_puerta", tr("Llaves de los vehículos de tus negocios y de los servicios"),
                    {"si": tr("negocios y servicios"), "negocios": tr("solo tus negocios"), "no": tr("ninguna")},
                    tr("Qué pasa al subirte al vehículo que hay aparcado delante de un sitio. Con negocios y servicios, que es lo de serie, el de un negocio tuyo, como la moto "
                       "de tu mensajería, se coge con su llave, sin robarlo; y el de un servicio, como la ambulancia del hospital, el camión de bomberos, el taxi o el "
                       "autobús, te lo dejan si ya has trabajado en eso, y si no, te ofrecen empezar un turno. No son tuyos: no se venden ni se ponen a tu nombre. "
                       "Con solo tus negocios, los de los servicios cuentan como robo, salvo si empiezas el turno desde el menú del sitio. Con ninguna, todos cuentan como robo."))]
