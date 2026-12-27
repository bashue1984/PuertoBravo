"""Cómo son los vehículos por fuera: la forma, el tamaño, el color habitual y los detalles de cada modelo, para quien no los
puede ver. El texto de cada modelo es el campo «aspecto» de los datos (vehiculos.json y los vehículos de los mods), y a un
vehículo tuyo le puedes escribir tu propia descripción, que se guarda con él.

Dónde se oye (opción «Cómo son los vehículos por fuera», vehiculos_aspecto):
- aparte, lo de serie: nada de lo que ya se decía se alarga. En los concesionarios y las náuticas hay una lista aparte con
  cómo es cada uno; al mirar un coche aparcado (Mayúsculas I) se oye al pulsar otra vez, si no hay nada que coger; y las
  motos, las bicicletas, los barcos y las aeronaves, que no tienen ventanilla que mirar, dicen cómo son a la primera.
- siempre: va seguido, en la F1 de la tienda y al mirar.
- no: solo se oye la descripción que escribas tú.
En Mis vehículos es siempre una línea más del menú de cada vehículo.

La descripción propia va en el vehículo (aspecto_propio) y en su ficha guardada («aspecto»), como el palmarés. En la calle de un
servidor el vehículo es del servidor, que no la conoce: se guarda en tu personaje por el número del vehículo (j.aspecto_vehiculos)."""
from . import registro
from .i18n import tr
from .menus import EntradaTexto, Menu, Opcion
from .subsistemas import Estado, Subsistema, registrar

GRADOS = ("aparte", "siempre", "no")
MAXIMO = 300                                                     # letras de una descripción tuya
OTRA_VEZ = 15.0                                                  # segundos para que volver a mirar el mismo coche diga cómo es


class EstadoAspecto(Estado):
    CAMPOS = (("red", "av_red", {}),)                            # {número del vehículo en el servidor: [modelo, tu descripción]}


def limpio(t):
    return " ".join(str(t or "").split())[:MAXIMO] if isinstance(t, str) else ""


def a_dict(v, d):
    """Con la ficha del vehículo que se guarda (realismo.averias_a_dict)."""
    t = limpio(getattr(v, "aspecto_propio", ""))
    if t:
        d["aspecto"] = t


def de_dict(v, d):
    v.aspecto_propio = limpio(d.get("aspecto"))
    if v.aspecto_propio:
        registro.ocultar(v.aspecto_propio)                       # lo que escribes no se anota en el registro del juego


def de_modelo(mo):
    """Cómo es ese modelo, o vacío si nadie lo ha escrito (los mods de antes)."""
    return limpio((mo or {}).get("aspecto"))


def modo(p):
    cfg = getattr(p, "cfg", None)
    v = cfg["vehiculos_aspecto"] if cfg is not None else "aparte"
    return v if v in GRADOS else "aparte"


def en_la_ayuda(p, mo):
    """Lo que se suma a la F1 de un modelo a la venta (ficha_vehiculo.ayuda_compra)."""
    return de_modelo(mo) if modo(p) == "siempre" else ""


@registrar
class AspectoVehiculos(Subsistema):
    nombre = "aspecto_vehiculos"

    def __init__(self, p):
        super().__init__(p)
        self._mirado = (None, 0.0)                               # el último coche mirado, y hasta cuándo vale volver a mirarlo

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)

    def modo(self):
        return modo(self.p)

    # ------------------------------------------------------------------ la descripción propia
    def _numero(self, cosa):
        """El número del vehículo en la calle del servidor, o cadena vacía."""
        n = cosa.get("id") if isinstance(cosa, dict) else getattr(cosa, "id_red", None)
        return str(n) if n is not None and getattr(self.p, "en_servidor", False) else ""

    def _modelo(self, cosa):
        if isinstance(cosa, dict):
            return self.p.modelos.get(cosa.get("modelo")) or {}
        return cosa.modelo

    def propio(self, cosa):
        """La descripción que le has puesto a un vehículo tuyo (de la calle o su ficha guardada), o vacío."""
        t = limpio(cosa.get("aspecto") if isinstance(cosa, dict) else getattr(cosa, "aspecto_propio", ""))
        if not t:
            modelo, texto = (list(self.j.aspecto_vehiculos.red.get(self._numero(cosa)) or []) + ["", ""])[:2]
            t = limpio(texto) if modelo and modelo == self._modelo(cosa).get("id") else ""
        return t

    def texto(self, cosa):
        """Lo que se oye de un vehículo: tu descripción, o la del modelo si la opción no la calla."""
        return self.propio(cosa) or ("" if self.modo() == "no" else de_modelo(self._modelo(cosa)))

    def poner(self, cosa, texto):
        """Le pone (o le quita, con texto vacío) tu descripción a un vehículo tuyo."""
        t = limpio(texto)
        if t:
            registro.ocultar(t)
        if isinstance(cosa, dict):
            cosa.pop("aspecto", None)
            if t:
                cosa["aspecto"] = t
        else:
            cosa.aspecto_propio = t
        red, n = self.j.aspecto_vehiculos.red, self._numero(cosa)
        if n:
            red.pop(n, None)
            if t:
                red[n] = [self._modelo(cosa).get("id"), t]

    def _al_tiempo(self, minutos=0, dt=0.0):
        """En un servidor, lo tuyo que sale a su calle recibe un número: tu descripción queda apuntada con él."""
        if not getattr(self.p, "en_servidor", False):
            return
        red = self.j.aspecto_vehiculos.red
        for v in self.p.vehiculos:
            t = getattr(v, "aspecto_propio", "")
            if t and self._numero(v):
                red[self._numero(v)] = [v.modelo["id"], t]

    def a_la_ficha(self, d):
        """Un vehículo de la calle del servidor que entra en tu garaje: tu descripción pasa a su ficha."""
        t = self.propio(d)
        self.j.aspecto_vehiculos.red.pop(self._numero(d), None)
        return {"aspecto": t} if t else {}

    def escribir(self, cosa, nombre, al_terminar=None):
        app = self.p.app

        def hecho(t):
            if not limpio(t):
                return self.borrar(cosa, nombre, al_terminar)
            self.poner(cosa, t)
            if not isinstance(cosa, dict):
                self.p.hacer_mio(cosa)                           # como al ponerle nombre: lo que describes es tuyo
            app.son("menu_ok")
            app.decir(tr("Apuntado. {nombre} es así: {texto}").format(nombre=nombre, texto=self.propio(cosa)), True)
            if al_terminar:
                al_terminar()
            return None
        app.abrir(EntradaTexto(app, tr("Tu descripción de {nombre}").format(nombre=nombre), hecho, inicial=self.propio(cosa), maximo=MAXIMO,
                               ayuda=tr("Hasta {n} letras: la forma, el color, lo que quieras recordar de él. Se oye en vez de la descripción del modelo. Si lo dejas vacío, "
                                        "se borra. Solo la oyes tú.").format(n=MAXIMO)))

    def borrar(self, cosa, nombre, al_terminar=None):
        self.poner(cosa, "")
        self.p.app.son("menu_ok")
        self.p.app.decir(tr("Borras tu descripción de {nombre}. Vuelve la del modelo.").format(nombre=nombre) if self.texto(cosa) else
                         tr("Borras tu descripción de {nombre}.").format(nombre=nombre), True)
        if al_terminar:
            al_terminar()

    def opciones_de(self, cosa, nombre, al_terminar=None, tuyo=True):
        """Las líneas del menú de un vehículo: cómo es, escribir tu descripción y borrarla."""
        ops, t = [], self.texto(cosa)
        if t:
            ops.append(Opcion(tr("Cómo es por fuera: ") + t, ayuda=tr("Tu descripción.") if self.propio(cosa) else tr("La forma, el tamaño, el color habitual y los detalles de este modelo.")))
        if tuyo:
            ops.append(Opcion(tr("Cambiar tu descripción") if self.propio(cosa) else tr("Escribir tu propia descripción"), lambda: self.escribir(cosa, nombre, al_terminar),
                              ayuda=tr("Cuenta con tus palabras cómo es este vehículo. Se guarda con él, y se oye en vez de la descripción del modelo.")))
            if self.propio(cosa):
                ops.append(Opcion(tr("Borrar tu descripción"), lambda: self.borrar(cosa, nombre, al_terminar), ayuda=tr("Vuelve a oírse la descripción del modelo.")))
        return ops

    def menu_barco(self, b):
        """Uno de tus barcos, desde Tus propiedades del móvil."""
        app, nombre = self.p.app, b.get("nombre") or b.get("modelo")
        m = Menu(app, nombre, lambda: self.opciones_de(b, nombre, lambda: m.refrescar(False)))
        app.abrir(m)

    # ------------------------------------------------------------------ en las tiendas
    def opcion_tienda(self, modelos):
        """La lista aparte de una tienda: cómo es cada uno de los que vende."""
        con = [mo for mo in modelos if de_modelo(mo)]
        if self.modo() != "aparte" or not con:
            return []
        app = self.p.app
        return [Opcion(tr("Cómo es cada uno por fuera"), lambda: app.abrir(Menu(app, tr("Cómo es cada uno por fuera"), [
            Opcion(mo["nombre"], lambda mo=mo: app.decir(de_modelo(mo), True), ayuda=de_modelo(mo), callado=True) for mo in con])),
                       ayuda=tr("La forma, el tamaño, el color habitual y los detalles de cada modelo que hay aquí. Intro sobre uno lo cuenta."))]

    # ------------------------------------------------------------------ mirar uno aparcado (Mayúsculas I)
    def al_mirar(self, v):
        """Lo que se suma a lo que se ve por la ventanilla: con «siempre», cómo es; si no, se queda para la segunda vez."""
        t = self.texto(v)
        if self.modo() == "siempre":
            return " " + t if t else ""
        self._mirado = (v, self.p.t + OTRA_VEZ)
        return ""

    def otra_vez(self, v):
        """Vuelves a mirar enseguida el mismo coche: cómo es por fuera. Devuelve si se ha dicho."""
        mirado, hasta = self._mirado
        self._mirado = (None, 0.0)
        t = self.texto(v)
        if mirado is not v or self.p.t > hasta or self.modo() == "siempre" or not t:
            return False
        self.p.decir(f"{v.nombre}. {t}", True)
        return True

    def sin_ventanilla(self, metros):
        """Al lado no hay ningún coche, pero sí una moto, una bicicleta, un barco o una aeronave aparcados: cómo son."""
        x, y = self.p.pos()
        cerca = [v for v in self.p.vehiculos if not v.muerto and v.ia == "aparcado" and v.dist(x, y) <= metros and self.texto(v)]
        if not cerca:
            return False
        v = min(cerca, key=lambda v: v.dist(x, y))
        self.p.decir(f"{v.nombre}. {self.texto(v)}", True)
        return True


def opciones(si_no, lista_p, D):
    return [lista_p("vehiculos_aspecto", tr("Cómo son los vehículos por fuera"),
                    {"aparte": tr("aparte, sin alargar lo demás"), "siempre": tr("siempre, seguido"), "no": tr("solo lo que escriba yo")},
                    tr("Cada modelo tiene escrito cómo es: la forma, el tamaño, el color habitual y los detalles. Con aparte, que es lo de serie, se oye cuando lo pides: en Mis "
                       "vehículos, en una línea de cada uno; en los concesionarios y las náuticas, en la opción Cómo es cada uno por fuera; y a pie, junto a un vehículo aparcado, con "
                       "Mayúsculas I: en un coche, al pulsarlo otra vez si no hay nada que coger, y en una moto, una bicicleta, un barco o una aeronave, a la primera. Con siempre, "
                       "va además seguido, en la F1 de la tienda y al mirar el coche. Con solo lo que escriba yo, no se oye la de los modelos. En Mis vehículos puedes escribir "
                       "la tuya para cada vehículo."))]
