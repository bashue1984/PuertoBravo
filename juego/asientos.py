"""Los asientos al jugar en línea: en cuál subes al vehículo de otra persona, quién va en los demás y cambiarte de sitio.

Vale en un servidor y en la partida de un amigo. A pie, la F junto al vehículo parado de otro abre la lista de sus asientos,
con quién ocupa cada uno, o te sube al primero libre (opción «asiento_en_linea»). Dentro, Mayúsculas F abre la misma lista
para cambiarte con el vehículo parado, y el móvil la tiene también para quien conduce.

Quien reparte los asientos es el servidor (servidor/asientos.py) o el juego de quien abre la partida (asientos_amigos.py):
aquí se pide uno y se espera la respuesta. En un servidor vas en el vehículo, no con quien lo conduce: si esa persona se
baja, sigues sentado, y el volante queda libre para quien quiera cogerlo. Si el servidor o el amigo van con una versión que no
sabe de asientos, subes de pasajero sin más.

Sentado, oyes desde tu asiento: el motor delante (o detrás, según el vehículo), más apagado en las filas de atrás; la radio en
el salpicadero, y los mensajes de quienes van contigo desde donde va cada uno, que también se dice.

Las plazas de cada vehículo están en su ficha (vehiculos.json: «plazas» y «plazas_delante»), y los números y las frases, en
data/datos/aliento_motos.json (sección asientos_linea). Subsistema p.sis.asientos."""
import math

from . import asientos_plan as AP
from . import mundo as M
from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion
from .motos import dos_ruedas
from .subsistemas import Subsistema, registrar

AJ = Ajustes("asientos_linea", {
    "plazas_coche": 5, "plazas_moto": 2, "plazas_camion": 3, "plazas_barco": 5, "plazas_aereo": 4, "metros_subir": 8,
    "motor_delante": 75, "motor_detras": 50,
}, {
    "frases_cambio": [tr("Te cambias de sitio: {asiento}.")],
    "frases_cambia_otro": [tr("{nombre} se cambia de sitio: {asiento}.")],
    "frases_sube_otro": [tr("{nombre} sube también: {asiento}.")],
    "frases_baja_otro": [tr("{nombre} se baja.")],
    "frases_sin_conductor": [tr("{nombre} deja el volante y el vehículo se queda parado. Sigues dentro: {asiento}.")],
    "frases_nuevo_conductor": [tr("Ahora conduce {nombre}.")],
}, cero=("motor_delante", "motor_detras"))

MODOS = ("preguntar", "primero", "delante", "detras")
SIN_CONDUCTOR = 0                                                # Partida.pasajero cuando vas en un vehículo que no conduce nadie
DE_CAMION = ("motor_camion", "motor_trailer", "motor_tractor")
MOTOR_DETRAS = ("motor_superdeportivo", "motor_lancha", "motor_barco")      # lo llevan a la espalda


def plazas_de(modelo):
    """[plazas, delante, moto] de un modelo, contando la de quien conduce. Lo que su ficha no diga sale de su clase."""
    modelo = modelo or {}
    moto = dos_ruedas(modelo) and not modelo.get("plazas_delante")
    motor = modelo.get("motor", "")
    clase = ("moto" if moto else "barco" if modelo.get("barco") else "aereo" if modelo.get("vuela") else "camion" if motor in DE_CAMION else "coche")
    return (AP.plazas_validas([modelo.get("plazas") or AJ.entero("plazas_" + clase), modelo.get("plazas_delante") or (3 if clase == "camion" and not modelo.get("plazas") else 2), moto])
            or [5, 2, 0])


def nombre_asiento(asiento):
    """Cómo se dice un asiento, para detrás de dos puntos o de una coma."""
    fijos = {"conductor": tr("conductor"), "delante_der": tr("copiloto"), "delante_centro": tr("delante, en el centro"), "delante_izq": tr("delante, a la izquierda"),
             "detras_izq": tr("detrás, a la izquierda"), "detras_centro": tr("detrás, en el centro"), "detras_der": tr("detrás, a la derecha"), "moto": tr("detrás de quien conduce")}
    if asiento in fijos:
        return fijos[asiento]
    n = AP.fila_de(asiento)
    lado = asiento.partition("_")[2]
    if lado == "izq":
        return tr("fila {n}, a la izquierda").format(n=n)
    if lado == "der":
        return tr("fila {n}, a la derecha").format(n=n)
    return tr("fila {n}, en el centro").format(n=n) if lado else tr("detrás, puesto {n}").format(n=n - 1)


def girar(x, y, rumbo, lat, lon):
    """El punto que está a «lat» metros a la derecha y «lon» hacia delante de un vehículo."""
    r = math.radians(rumbo)
    return x + math.sin(r) * lon + math.cos(r) * lat, y + math.cos(r) * lon - math.sin(r) * lat


def motivo(m):
    """Por qué no te han dado el asiento."""
    por = m.get("por")
    if por == "ocupado":
        return tr("Ese asiento lo ocupa {nombre}.").format(nombre=m["de"]) if m.get("de") else tr("Ese asiento está ocupado.")
    return {"lleno": tr("No queda ningún asiento libre en ese vehículo."), "lejos": tr("Ese vehículo está demasiado lejos."),
            "marcha": tr("El vehículo está en marcha: espera a que pare."), "no_hay": tr("Ese vehículo no tiene ese asiento."),
            "conduces": tr("Ya vas al volante de un vehículo.")}.get(por, tr("Ese vehículo ya no está."))


@registrar
class AsientosEnLinea(Subsistema):
    nombre = "asientos"

    def __init__(self, p):
        super().__init__(p)
        self.s = None                                            # tu asiento, si vas en el vehículo de otro
        self.vid = None                                          # en un servidor, el número del vehículo en el que vas
        self.prestado = None                                     # el vehículo que llevas porque su dueño te ha dejado el volante
        self._llevo = False                                      # ya lo estás conduciendo
        self._red = None                                         # con qué conexión se ha contado a quién llevas
        self._quien = ""                                         # el nombre de quien conduce o conducía
        self._gente = {}                                         # los de tu mundo que llevas: lo último que se ha contado
        self._t_gente = 0.0
        self._veh = None                                         # el vehículo que conducías la última vez que se miró

    # ------------------------------------------------------------ qué hay
    def sabe(self):
        """¿Reparte asientos el servidor en el que estás, o el juego del amigo que ha abierto la partida?"""
        p = self.p
        if not p.online_activo():
            return False
        return p.sv_sabe("asientos") if p.en_servidor else "asientos" in getattr(p.red, "sabe", ())

    def sentado(self):
        """Tu asiento en el vehículo de otro, o None."""
        return self.s if getattr(self.p, "pasajero", None) is not None else None

    def _ficha(self, vid):
        return self.p.sv["vehs"].get(vid) if vid is not None and self.p.en_servidor else None

    def _coche(self):
        """El vehículo en el que estás, conduzcas o no: (remoto que conduce o None, número en el servidor o None), o None."""
        p = self.p
        if p.j.veh is not None:
            return None, getattr(p.j.veh, "id_red", None)
        if getattr(p, "pasajero", None) is not None:
            return p.remotos.get(p.pasajero), self.vid
        return None

    def _modelo(self, r, vid):
        p = self.p
        if p.j.veh is not None and r is None and vid == getattr(p.j.veh, "id_red", None):
            return p.j.veh.modelo
        d = self._ficha(vid)
        return p.modelos.get(r.veh if r is not None and r.veh else (d or {}).get("modelo")) or {}

    def _dentro(self, r, vid):
        """Los jugadores que van de pasajeros en ese vehículo: {asiento: remoto}."""
        de = r.id if r is not None else (self.p.red.id if self.p.j.veh is not None and vid == getattr(self.p.j.veh, "id_red", None) else None)
        return {o.asiento: o for o in self.p.remotos.values()
                if o.asiento and not o.veh and ((vid is not None and o.en_vid == vid) or (de is not None and o.pasajero_de == de))}

    def ocupados(self, r, vid):
        """{asiento: quién} de un vehículo: quien conduce, los demás jugadores, los del mundo de quien conduce y tú."""
        p = self.p
        conduzco = p.j.veh is not None and r is None and vid == getattr(p.j.veh, "id_red", None)
        out = dict(self._gente if conduzco else r.gente if r is not None else {})
        out.update({a: o.nombre for a, o in self._dentro(r, vid).items()})
        if conduzco:
            out[AP.CONDUCTOR] = tr("ti")
        elif r is not None:
            out[AP.CONDUCTOR] = r.nombre
        if self.sentado() and self._coche() == (r, vid):
            out[self.s] = tr("ti")
        return out

    def _lista(self, r, vid):
        """Los asientos del vehículo, con el del conductor el primero."""
        return [AP.CONDUCTOR] + AP.asientos(*plazas_de(self._modelo(r, vid)))

    # ------------------------------------------------------------ subir
    def subir(self, r):
        """A pie, junto al vehículo parado de otra persona (con la F)."""
        self._ofrecer(r, getattr(r, "vid", None) if self.p.en_servidor else None)

    def subir_aparcado(self, v):
        """La F junto al vehículo que otro jugador dejó aparcado: el volante está libre. Se pregunta el asiento, o te pones al
        volante, según la opción; si es tuyo, siempre al volante."""
        p, vid = self.p, v.id_red
        suyo = getattr(v, "red_dueno", False) or vid in (p.sv.get("mios") or ())
        if suyo or not self.sabe():
            p.red.enviar({"t": "veh_subir", "id": vid})
        elif p.cfg["asiento_en_linea"] == "preguntar" and self._ficha(vid) is not None:
            self._ofrecer(None, vid)
        else:
            self.pedir(None, vid, AP.CONDUCTOR)

    def _ofrecer(self, r, vid):
        p = self.p
        ocupados = self.ocupados(r, vid)
        libres = [a for a in self._lista(r, vid) if a not in ocupados]
        if not libres:
            p.app.son("error")
            p.decir(motivo({"por": "lleno"}), True)
            return
        if p.cfg["asiento_en_linea"] != "preguntar" or len(libres) == 1:
            self.pedir(r, vid, libres[0] if len(libres) == 1 else "")
            return
        self._menu(r, vid)

    def pedir(self, r, vid, asiento=""):
        """Pide un asiento a quien los reparte; vacío, el primero libre según la opción. La respuesta llega a mensaje()."""
        p = self.p
        modo = p.cfg["asiento_en_linea"]
        p.red.enviar({"t": "asiento_subir", "a": r.id if r is not None else None, "vid": vid, "s": asiento, "pref": modo if modo in ("delante", "detras") else "",
                      "pz": plazas_de(self._modelo(r, vid))})

    def _menu(self, r, vid):
        """La lista de asientos, con quién va en cada uno. Se pone al día sola mientras está abierta."""
        p = self.p
        app = p.app

        def texto(a):
            quien = self.ocupados(r, vid).get(a)
            n = nombre_asiento(a)
            n = n[:1].upper() + n[1:]
            return tr("{asiento}: ocupado por {nombre}").format(asiento=n, nombre=quien) if quien else tr("{asiento}: libre").format(asiento=n)

        def elegir(a):
            quien = self.ocupados(r, vid).get(a)
            if quien is not None:
                app.son("error")
                app.decir(tr("Ese asiento es el tuyo.") if quien == tr("ti") else motivo({"por": "ocupado", "de": quien}), True)
                return
            app.cerrar(m)
            while app.pila[-1] is not p and isinstance(app.pila[-1], Menu):      # desde el móvil: de vuelta al juego
                app.cerrar(app.pila[-1])
            if p.j.veh is not None:
                self.dejar_volante(a)
            else:
                self.pedir(r, vid, a)
        lista = self._lista(r, vid)
        ayuda = tr("Intro para sentarte ahí. El vehículo tiene que estar parado. Si lo ocupa alguien, no puedes.")
        ayuda_volante = (tr("Conduces tú. Si no es tuyo y quien lo tiene no va dentro, es llevárselo: depende de las normas del servidor.") if p.en_servidor
                         else tr("En la partida de un amigo, cada vehículo lo conduce quien lo ha traído."))
        ops = [Opcion((lambda a=a: texto(a)), (lambda a=a: elegir(a)), ayuda=ayuda_volante if a == AP.CONDUCTOR else ayuda) for a in lista]
        modelo = self._modelo(r, vid).get("nombre") or tr("el vehículo")
        m = Menu(app, tr("Asientos de {vehiculo}, de {nombre}").format(vehiculo=modelo, nombre=r.nombre) if r is not None else tr("Asientos de {vehiculo}").format(vehiculo=modelo),
                 ops + [Opcion(tr("Volver"), lambda: app.cerrar(m))])
        ocupados = self.ocupados(r, vid)
        m.i = next((k for k, a in enumerate(lista) if a not in ocupados), 0)
        app.abrir(m)

    # ------------------------------------------------------------ cambiar de sitio
    def parado(self):
        p = self.p
        if p.j.veh is not None:
            return abs(p.j.veh.vel) < AP.VEL_PARADO
        r = p.remotos.get(p.pasajero)
        return r is None or r.vel < AP.VEL_PARADO

    def menu_cambiar(self):
        """Mayúsculas F dentro del vehículo de otro, o desde el móvil: quién va en cada asiento, y cambiarte."""
        p = self.p
        c = self._coche()
        if c is None or not self.sabe():
            p.app.son("error")
            p.decir(tr("No vas en ningún vehículo.") if c is None else
                    tr("Quien lleva este servidor, o esta partida, va con una versión anterior del juego, que no reparte asientos: vas de pasajero, sin más."), True)
            return
        if not self.parado():
            p.app.son("error")
            p.decir(self.quienes(*c) + " " + tr("Para cambiarte de sitio, el vehículo tiene que estar parado."), True)
            return
        self._menu(*c)

    def quienes(self, r, vid):
        """Quién va en cada asiento ocupado, en una frase."""
        ocupados = self.ocupados(r, vid)
        return tr("Van: {lista}.").format(lista="; ".join(tr("{nombre}, {asiento}").format(nombre=tr("tú") if ocupados[a] == tr("ti") else ocupados[a], asiento=nombre_asiento(a))
                                                         for a in self._lista(r, vid) if a in ocupados))

    def opciones(self):
        """Para el móvil y el menú de quien va en un vehículo: la lista de asientos."""
        if self._coche() is None or not self.sabe():
            return []
        return [Opcion(tr("Asientos: quién va dentro y cambiarte de sitio"), self.menu_cambiar,
                       ayuda=tr("Dice quién va en cada asiento del vehículo en el que estás y cuáles quedan libres. Con el vehículo parado, Intro en uno libre te cambia a él. "
                                "De pasajero, también con Mayúsculas F. En un servidor, quien conduce puede dejar el volante y sentarse en otro asiento, para que conduzca otra persona."))]

    def dejar_volante(self, asiento):
        """Quien conduce se pasa a otro asiento: el vehículo queda aparcado a su nombre, con el volante libre."""
        p = self.p
        v = p.j.veh
        vid = getattr(v, "id_red", None)
        if not p.en_servidor:
            texto = tr("En la partida de un amigo, cada vehículo lo conduce quien lo ha traído: no puedes dejar el volante.")
        elif vid is None or not getattr(v, "red_mio", False) or v.tag:
            texto = tr("Este vehículo no lo puede llevar otra persona.")
        elif v.modelo.get("vuela") or v.modelo.get("barco"):
            texto = tr("El mando de un barco o de un aparato no se deja así: párate en un sitio seguro y bájate.")
        elif not self.parado():
            texto = tr("Para cambiarte de sitio, el vehículo tiene que estar parado.")
        else:
            p.salir_vehiculo(forzado=True)
            self.s, self._quien = None, ""
            p.red.enviar({"t": "asiento_subir", "a": None, "vid": vid, "s": asiento, "pz": plazas_de(v.modelo)})
            return
        p.app.son("error")
        p.decir(texto, True)

    def bajar(self):
        """Le dice a quien reparte los asientos que te bajas, y devuelve dónde quedas: a pie, por el lado de tu puerta."""
        p, s = self.p, self.sentado()
        c = self._coche()
        x, y, rumbo = p.j.x, p.j.y, p.oy_rumbo
        if self.sabe():
            p.red.enviar({"t": "asiento_bajar"})
        elif c is not None and c[0] is not None:
            p._act(que="baja", a=c[0].id)
        self.s = self.vid = None
        if not s:
            return p.mundo.punto_libre(x + 2, y + 2)
        return p.mundo.punto_libre(*girar(x, y, rumbo, -2.2 if AP.sitio(s)[0] < 0 else 2.2, 0.0))

    # ------------------------------------------------------------ lo que contesta quien los reparte
    def mensaje(self, m):
        p = self.p
        if m.get("devuelto") is not None:                        # tu vehículo, otra vez aparcado a tu nombre
            self._es_mio(m["devuelto"], True)
            return
        if not m.get("ok"):
            self._negado(m)
            return
        s, vid = AP.leer(m.get("s")), m.get("vid")
        if s is None:
            return
        if s == AP.CONDUCTOR:                                    # enseguida llega el vehículo (enlinea._svm_veh_ok)
            p.pasajero, self.s, self.vid = None, None, None
            self.prestado = vid if m.get("prestado") else None
            return
        if p.j.veh is not None:                                  # mientras contestaba, te has subido a otro vehículo
            p.red.enviar({"t": "asiento_bajar"})
            return
        if isinstance(m.get("v"), dict):
            p.sv["vehs"][vid] = m["v"]
        r = p.remotos.get(m.get("a"))
        p.pasajero, self.s, self.vid = r.id if r is not None else SIN_CONDUCTOR, s, vid
        p.parar_paseo()
        x, y, rumbo = self._donde(r)
        modelo = self._modelo(r, vid)
        p.oy_rumbo = rumbo
        p.j.x, p.j.y = girar(x, y, rumbo, *AP.sitio(s, plazas_de(modelo)[2]))
        if m.get("cambio"):
            p.son("levantarse", vol=0.6)
            p.decir(AJ.frase("frases_cambio", asiento=nombre_asiento(s)), True)
            return
        p.son_puerta_modelo(modelo, xy=p.pos())                  # la puerta de su vehículo: una moto no tiene
        self._quien = r.nombre if r is not None else ""
        t = (tr("Subes de pasajero con {nombre}: {asiento}.").format(nombre=r.nombre, asiento=nombre_asiento(s)) if r is not None else
             tr("Te sientas en {vehiculo}, sin nadie al volante: {asiento}.").format(vehiculo=modelo.get("nombre") or tr("el vehículo"), asiento=nombre_asiento(s)))
        otros = [tr("{nombre}, {asiento}").format(nombre=q, asiento=nombre_asiento(a)) for a, q in self.ocupados(r, vid).items() if a not in (s, AP.CONDUCTOR) and AP.leer(a)]
        if otros:
            t += " " + tr("Van también: {lista}.").format(lista="; ".join(otros))
        p.decir(t + " " + tr("Pulsa F para bajarte cuando pare, y Mayúsculas F para cambiarte de sitio."), True)

    def _negado(self, m):
        p = self.p
        if m.get("por") == "volante":                            # no te lo puedes llevar: el servidor ya ha dicho por qué
            s = AP.leer(m.get("s"))
            if s is not None:
                p.pasajero, self.s, self.vid = SIN_CONDUCTOR, s, m.get("vid")
            return
        if m.get("fuera"):                                       # el vehículo se fue sin ti
            if getattr(p, "pasajero", None) is not None:
                p.pasajero = self.s = self.vid = None
                p.decir(tr("El vehículo se ha ido sin ti: te quedas a pie."), True)
            return
        p.app.son("error")
        p.decir(motivo(m), True)

    def del_estado(self, r, e):
        """Lo que cuenta un servidor de un jugador que tienes cerca: con quién va, en qué vehículo y asiento, y a quién lleva."""
        r.pasajero_de = e.get("pj") if isinstance(e.get("pj"), int) else None
        r.asiento, r.en_vid = AP.leer(e.get("as")), e.get("pv") if isinstance(e.get("pv"), int) else None
        r.gente = AP.gente(e.get("ga")) if "ga" in e else {}

    def aviso(self, de, quien, d):
        """Alguien sube, se baja o se cambia de sitio, contado por quien reparte los asientos. True si se ha dicho algo."""
        p, que = self.p, d.get("que")
        r = p.remotos.get(de)
        if r is None:
            return False
        antes = r.asiento
        if que == "gente":
            r.gente = AP.gente(d.get("l"))
            return True
        r.asiento = AP.leer(d.get("as")) if que != "baja" else None
        r.en_vid = d.get("vid") if que != "baja" else None
        if que == "asiento":
            r.pasajero_de = d.get("a") if isinstance(d.get("a"), int) else None
        a = d.get("a")
        al_mio = a == p.red.id
        conmigo = getattr(p, "pasajero", None) is not None and ((a is not None and a == p.pasajero) or (self.vid is not None and d.get("vid") == self.vid))
        if que == "asiento" and (al_mio or conmigo) and r.asiento:
            p.decir(AJ.frase("frases_cambia_otro", nombre=quien, asiento=nombre_asiento(r.asiento)))
        elif conmigo and not al_mio:
            if que == "baja":
                p.decir(AJ.frase("frases_baja_otro", nombre=quien))
            elif r.asiento:
                p.decir(AJ.frase("frases_sube_otro", nombre=quien, asiento=nombre_asiento(r.asiento)))
            suyo = r.asiento or antes
            if suyo and p.pas_activo():
                p.pas_puertas(None, 1, asientos=[suyo], retraso=0.3, modelo=self._modelo(p.remotos.get(p.pasajero), self.vid), xy=self._centro(), rumbo=p.oy_rumbo)
        return True

    # ------------------------------------------------------------ cada fotograma
    def _donde(self, r):
        """Dónde está y hacia dónde mira el vehículo en el que vas: (x, y, rumbo)."""
        if r is not None and r.visto and (r.veh or self.vid is None):
            return r.x, r.y, r.rumbo
        d = self._ficha(self.vid) or {}
        return float(d.get("x", self.p.j.x)), float(d.get("y", self.p.j.y)), float(d.get("r") or 0.0)

    def _centro(self):
        return self._donde(self.p.remotos.get(self.p.pasajero))[:2]

    def paso(self, dt=0.0):
        """Vas donde va el vehículo, en tu asiento. Y quien conduce cuenta a los demás quién más lleva de su mundo."""
        p = self.p
        self._paso_volante()
        if getattr(p, "pasajero", None) is None:
            if self.s is not None and self.sabe():               # ya no vas dentro (un desmayo, una detención): el asiento queda libre
                p.red.enviar({"t": "asiento_bajar"})
            self.s = self.vid = None
            return
        r = p.remotos.get(p.pasajero)
        if self.vid is not None and p.en_servidor:
            d = self._ficha(self.vid)
            if d is None:
                p.bajar_de_amigo(tr("El vehículo ya no está y te quedas a pie."))
                return
            por = d.get("por") if d.get("por") is not None else SIN_CONDUCTOR
            if por != p.pasajero and por != p.red.id:
                self._cambia_conductor(por)
                r = p.remotos.get(por)
            mapa = r.mapa if r is not None and r.visto and r.veh else d.get("m")
        elif r is None or not r.veh:
            p.bajar_de_amigo(tr("Tu amigo ha dejado el vehículo y te bajas."))
            return
        else:
            mapa = r.mapa
        x, y, rumbo = self._donde(r)
        if mapa != p.mundo.id and mapa in p.mapas:
            tx, ty = (r.tx, r.ty) if r is not None and r.mapa == mapa else (x, y)
            p.cambiar_mapa(mapa, tx, ty)
            x, y = tx, ty
        if self.s is None:                                       # quien reparte no sabe de asientos: vas en el centro
            p.j.x, p.j.y = x, y
            return
        p.oy_rumbo += M.norm180(rumbo - p.oy_rumbo) * min(1.0, (dt or 0.03) * 4)
        p.j.x, p.j.y = girar(x, y, rumbo, *AP.sitio(self.s, plazas_de(self._modelo(r, self.vid))[2]))

    def _cambia_conductor(self, por):
        p = self.p
        p.pasajero = por
        r = p.remotos.get(por)
        if r is not None:
            self._quien = r.nombre
            p.decir(AJ.frase("frases_nuevo_conductor", nombre=r.nombre), True)
        elif por == SIN_CONDUCTOR:
            p.son("puerta_coche", xy=girar(*self._donde(None), *AP.sitio(AP.CONDUCTOR)), ref=5, maxd=40)
            p.decir(AJ.frase("frases_sin_conductor", nombre=self._quien or tr("Quien conducía"), asiento=nombre_asiento(self.s)), True)

    def _paso_volante(self):
        p = self.p
        v = p.j.veh
        if p.red is not self._red:                               # otra partida o de vuelta tras un corte: se cuenta todo otra vez
            self._red, self._gente, self.prestado, self._llevo = p.red, {}, None, False
        if self.prestado is not None:
            if v is not None and getattr(v, "id_red", None) == self.prestado:
                v.alquilado = self._llevo = True                 # no es tuyo: no se vende ni va a tu garaje
            elif self._llevo:                                    # te has bajado: aparcado otra vez a nombre de su dueño
                copia = p._sv_copia(self.prestado)
                if copia is not None:
                    copia.alquilado = False
                self._es_mio(self.prestado, False)
                self.prestado, self._llevo = None, False
        if not self.sabe() or p.t < self._t_gente:
            return
        self._t_gente = p.t + 1.0
        if v is not self._veh:
            self._veh = v
            vid = getattr(v, "id_red", None)
            if v is not None and self._dentro(None, vid):        # te pones al volante con gente ya sentada
                p.decir(self.quienes(None, vid))
        gente = self._gente_ahora(v)
        if gente != self._gente:
            self._gente = gente
            p.red.enviar({"t": "asiento_gente", "l": [[a, n] for a, n in gente.items()]})

    def _gente_ahora(self, v):
        """Los de tu mundo que llevas, cada uno en su asiento. Se aprietan: siempre queda sitio para un jugador más."""
        p = self.p
        if v is None:
            return {}
        nombres = [str(p.acompanante["nombre"])] if getattr(p, "acompanante", None) else []
        nombres += [str(q.nombre) for q in p._pas_viajan()]
        vid = getattr(v, "id_red", None)
        lista = AP.asientos(*plazas_de(v.modelo))
        de_jugadores = self._dentro(None, vid)
        out = {}
        for n in nombres[:max(0, len(lista) - len(de_jugadores) - 1)]:
            a = AP.primero_libre(lista, {**out, **de_jugadores})
            out[a] = n
        return out

    def _es_mio(self, vid, mio):
        p = self.p
        mios = p.sv.setdefault("mios", set())
        (mios.add if mio else mios.discard)(vid)
        v = p._sv_copia(vid)
        if v is not None:
            v.red_dueno = mio

    def sin_prestado(self, d):
        """Tu personaje para el servidor: el vehículo que te han dejado no va en él, que es de otra persona."""
        v = self.j.veh
        if self.prestado is not None and v is not None and getattr(v, "id_red", None) == self.prestado:
            d.pop("veh", None)
        return d

    # ------------------------------------------------------------ lo que se oye
    def motor(self, r, canal):
        """El motor del vehículo de otro: si vas en él, desde donde lo lleva y más o menos apagado según tu fila."""
        if not self.sentado() or r.id != self.p.pasajero:
            canal.mover(r.x, r.y)
            canal.volumen(0.6)
            return
        modelo = self._modelo(r, self.vid)
        plazas, delante, moto = plazas_de(modelo)
        fondo = AP.sitio((AP.asientos(plazas, delante, moto) or ["moto"])[-1], moto)[1]
        lon = 0.0 if moto else fondo - 1.0 if modelo.get("motor") in MOTOR_DETRAS else 2.0
        canal.mover(*girar(r.x, r.y, r.rumbo, 0.0, lon))
        canal.volumen(0.6 * AJ("motor_delante" if AP.fila_de(self.s) == 1 or moto else "motor_detras") / 100.0)

    def radio_xy(self):
        """De dónde sale la radio de quien te lleva: del salpicadero; sin asientos, de donde estás."""
        if not self.sentado():
            return self.p.pos()
        return girar(*self._donde(self.p.remotos.get(self.p.pasajero)), 0.0, 1.0)

    def _sitio_de(self, ident):
        """El asiento de otro jugador que va en tu mismo vehículo, o None."""
        c = self._coche()
        if c is None or ident is None:
            return None
        if c[0] is not None and ident == c[0].id:
            return AP.CONDUCTOR
        return next((a for a, o in self._dentro(*c).items() if o.id == ident), None)

    def _respecto_a_mi(self, a):
        """(metros a tu derecha, metros delante de ti) de un asiento de tu vehículo."""
        c = self._coche()
        moto = plazas_de(self._modelo(*c))[2]
        yo = self.sentado() or AP.CONDUCTOR
        (x0, y0), (x1, y1) = AP.sitio(yo, moto), AP.sitio(a, moto)
        return x1 - x0, y1 - y0

    def son_chat(self, de):
        """El aviso de un mensaje: si lo manda quien va en tu vehículo, desde su asiento."""
        p = self.p
        a = self._sitio_de(de) if self.sabe() else None
        if a is None or (p.j.veh is None and not self.sentado()):
            return p.son("chat", cat="interfaz")
        x, y = p.pos()
        rumbo = p.j.veh.rumbo if p.j.veh is not None else p.oy_rumbo
        lat, lon = self._respecto_a_mi(a) if p.j.veh is None else AP.sitio(a, plazas_de(p.j.veh.modelo)[2])
        return p.son("chat", cat="interfaz", xy=girar(x, y, rumbo, lat, lon), ref=5, maxd=40)

    def desde(self, de):
        """Dónde va, respecto a ti, quien te habla desde tu mismo vehículo: se dice detrás de «Ana dice». Vacío, si no va contigo."""
        a = self._sitio_de(de) if self.sabe() else None
        if a is None or (self.p.j.veh is None and not self.sentado()):
            return ""
        lat, lon = self._respecto_a_mi(a)
        if lon > 0.3:
            return tr(", delante de ti") if abs(lat) < 0.3 else tr(", delante a tu derecha") if lat > 0 else tr(", delante a tu izquierda")
        if lon < -0.3:
            return tr(", detrás de ti") if abs(lat) < 0.3 else tr(", detrás a tu derecha") if lat > 0 else tr(", detrás a tu izquierda")
        return tr(", a tu derecha") if lat > 0 else tr(", a tu izquierda")


def opciones(lista_p):
    return [lista_p("asiento_en_linea", tr("En línea, al subir al vehículo de otra persona"),
                    {"preguntar": tr("elegir el asiento"), "primero": tr("al primer asiento libre"), "delante": tr("delante si se puede"), "detras": tr("detrás si se puede")},
                    tr("Jugando con amigos o en un servidor, qué hace la F junto al vehículo parado de otra persona. Con elegir el asiento, que es lo de serie, abre la lista de sus asientos, "
                       "según el vehículo, con cuáles están libres y quién ocupa los demás; si solo queda uno, subes a ese. Con al primer asiento libre, subes sin preguntas: el de copiloto "
                       "o, si no, el que haya. Con delante o detrás si se puede, también sin preguntas, pero buscando antes en esa parte. Dentro, con el vehículo parado, Mayúsculas F te "
                       "cambia de sitio. Desde cada asiento se oyen el motor, la radio y los mensajes de los demás donde les toca. En un servidor o en la partida de un amigo con una versión "
                       "anterior no hay asientos: subes de pasajero, sin más."))]
