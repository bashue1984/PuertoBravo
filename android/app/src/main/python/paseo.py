"""Paseo y reparto en las calles del juego. La interfaz de Android solo recibe acciones y resultados."""
import json
import math
import os
from pathlib import Path
import tempfile

from movil_idioma import actual, t
from paseo_pb import rutas, i18n

# La edición móvil extrae el paquete entero a una ubicación privada de solo lectura para la partida.
rutas.DATA = str(Path(rutas.__file__).resolve().parent / "data")
os.environ["PUERTOBRAVO_IDIOMA"] = actual()
if i18n.cargar(actual()) != actual():
    raise RuntimeError("No se pudo abrir el catálogo del paseo")

from paseo_pb import mundo
from paseo_pb.formato import euros

DIRECCIONES = dict(zip(("norte", "este", "sur", "oeste"), mundo.DIRS))
TEXTO = {k: v.lower() if actual() == "en" else t(v) for k, v in zip(DIRECCIONES, ("North", "East", "South", "West"))}
RADIO = 2.25
PASO = 3.0


def _sentido(a, b):
    if a[0] != b[0]:
        return "este" if b[0] > a[0] else "oeste"
    return "norte" if b[1] > a[1] else "sur"


def _metros(n):
    return f"{round(n)} " + (t("metre") if round(n) == 1 else t("metres"))


def _datos():
    mapas = {}
    for ficha in sorted(Path(rutas.data("datos")).glob("*.json")):
        datos = i18n.traducir_datos(json.loads(ficha.read_text(encoding="utf-8")))
        ciudad = mundo.Mundo(datos)
        ciudad.filtrar(False)
        mapas[ciudad.id] = ciudad
    return mapas


def _esquina(a, b):
    return (b[0], a[1])


def _recta(ciudad, a, b):
    """En una recta, basta probar cada cambio de manzana, incluidos los extremos de la vía."""
    if a[0] != b[0] and a[1] != b[1]:
        return False
    dist = math.dist(a, b)
    if not ciudad.transitable(*b):
        return False
    if dist == 0:
        return True
    # Los tramos bloqueados ocupan el ancho de una manzana menos las dos aceras.
    for i in range(1, math.ceil(dist / mundo.ACERA)):
        p = i * mundo.ACERA / dist
        if not ciudad.transitable(a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p):
            return False
    return True


def _tramos(ciudad, a, b):
    # Primero probamos el camino a pie, pasando por plazas o parques abiertos.
    for esquina in (_esquina(a, b), _esquina(b, a)):
        if _recta(ciudad, a, esquina) and _recta(ciudad, esquina, b):
            return [b] if esquina in (a, b) else [esquina, b]
    # La ruta del juego optimiza tramos de calzada y puede suprimir un giro de menos de dos metros.
    origen = ciudad.ancla(*a)[0]
    fin = ciudad.ancla(*b)[0]
    puntos = [a]
    for q in [origen, *ciudad.ruta(*origen, *fin), fin, b]:
        p = puntos[-1]
        if p == q:
            continue
        if p[0] != q[0] and p[1] != q[1]:
            esquina = _esquina(p, q)
            if not (_recta(ciudad, p, esquina) and _recta(ciudad, esquina, q)):
                esquina = _esquina(q, p)
            puntos.append(esquina)
        puntos.append(q)
    return puntos[1:]


class Paseo:
    def __init__(self, carpeta):
        self.mapas = _datos()
        self.archivo = Path(carpeta) / "paseo.json"
        self.pantallas = []
        self.aviso = ""
        self._nueva()
        try:
            if self.archivo.stat().st_size > 65536:
                raise ValueError
            estado = json.loads(self.archivo.read_text(encoding="utf-8"))
            if not self._valido(estado):
                raise ValueError
            self.d = estado
        except FileNotFoundError:
            pass
        except (OSError, ValueError, OverflowError, RecursionError):
            self.aviso = t("The walking save could not be read. Starting at La Gaviota.") + " "
        self._ruta()

    def _nueva(self):
        bar = self.mapas["puerto_bravo"].lugares["bar_gaviota"]
        self.d = dict(version=1, mapa="puerto_bravo", x=bar.x, y=bar.y, destino="casa_abuela",
                      encargo="", pago=0, dinero=0, entregas=0, trucos=False, bicicleta=False)

    @property
    def ciudad(self):
        return self.mapas[self.d["mapa"]]

    @property
    def posicion(self):
        return self.d["x"], self.d["y"]

    @property
    def destino(self):
        return self.ciudad.lugares[self.d["destino"]]

    def _valido(self, d):
        if not isinstance(d, dict) or d.keys() != self.d.keys():
            return False
        if any(type(d[k]) is not type(self.d[k]) for k in d if k not in ("x", "y")):
            return False
        if d["version"] != 1 or d["mapa"] not in self.mapas:
            return False
        m = self.mapas[d["mapa"]]
        if not all(type(d[k]) in (float, int) and math.isfinite(d[k]) for k in ("x", "y")):
            return False
        return (m.transitable(d["x"], d["y"]) and d["destino"] in m.lugares
                and (d["encargo"] in m.lugares if d["pago"] else d["encargo"] == "")
                and 0 <= d["pago"] <= 999 and min(d["entregas"], d["dinero"]) >= 0)

    def _guardar(self):
        self.archivo.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=self.archivo.parent, delete=False, mode="w", encoding="utf-8") as f:
            temporal = Path(f.name)
            try:
                json.dump(self.d, f, allow_nan=False)
                f.flush()
                os.fsync(f.fileno())
            except OSError:
                f.close()
                temporal.unlink(missing_ok=True)
                raise
        try:
            os.replace(temporal, self.archivo)
        finally:
            temporal.unlink(missing_ok=True)

    def _distancia(self, lugar):
        return math.dist(self.posicion, (lugar.x, lugar.y))

    def _ruta(self):
        self.puntos = _tramos(self.ciudad, self.posicion, (self.destino.x, self.destino.y))

    def _indicacion(self):
        if self._distancia(self.destino) <= RADIO:
            return t("At {place}.", place=self.destino.nombre)
        punto = self.puntos[0]
        sentido = _sentido(self.posicion, punto)
        return t("Go {direction} for {distance}.", direction=TEXTO[sentido], distance=_metros(math.dist(self.posicion, punto)))

    def _estado(self):
        entrega = self.d["encargo"]
        texto = f"{self.ciudad.describir(*self.posicion)}. {self.ciudad.barrio(*self.posicion)['nombre']}. "
        if entrega:
            texto += t("Deliver to {place} for {price}.", place=self.ciudad.lugares[entrega].nombre, price=euros(self.d["pago"])) + " "
        if self._distancia(self.destino) > RADIO:
            texto += t("Going to {place}.", place=self.destino.nombre) + " "
        return texto + self._indicacion()

    def _marcar(self, lugar):
        self.d["destino"] = lugar.id
        self._ruta()
        self.pantallas.clear()

    def _paso(self, sentido):
        dx, dy = DIRECCIONES[sentido]
        x, y = self.posicion
        anterior = self._distancia(self.destino)
        guiado = anterior > RADIO and _sentido((x, y), self.puntos[0]) == sentido
        paso = PASO * (3 if self.d["bicicleta"] else 1)
        if guiado:
            paso = min(paso, math.dist((x, y), self.puntos[0]))
        if not _recta(self.ciudad, (x, y), (x + dx * paso, y + dy * paso)):
            limite = self.ciudad.superficie(x + dx * paso, y + dy * paso) == "fuera"
            return (t("Town limit.") + " " if limite else t("Wall.") + " ") + self._indicacion(), "pared"
        self.d.update(x=x + dx * paso, y=y + dy * paso)
        if guiado and self.posicion == self.puntos[0]:
            self.puntos.pop(0)
        elif not guiado:
            self._ruta()
        if self._distancia(self.destino) <= RADIO:
            return self._indicacion(), "llegada"
        return self._indicacion(), "paso"

    def _cercanos(self):
        return sorted(self.ciudad.lugares.values(), key=self._distancia)

    def _opciones_calle(self):
        ops = []
        entrega = self.d["encargo"]
        if entrega and self._distancia(self.ciudad.lugares[entrega]) <= RADIO:
            ops.append(("entregar", t("Deliver parcel and collect") + " " + euros(self.d["pago"])))
        if self._distancia(self.destino) > RADIO:
            ops.extend([("seguir", t("Follow route one step")), ("rumbo", "Directions and beacon")])
            if self.d["trucos"]:
                ops.append(("saltar", t("Teleport to") + " " + self.destino.nombre))
        for l in self._cercanos():
            if self._distancia(l) > RADIO:
                break
            ops.append(("entrar/" + l.id, t("Visit") + " " + l.nombre))
        ops.extend([("lugares", t("Places")), ("trabajo", t("Current delivery") if entrega else t("Courier jobs")),
                    ("viajar", t("Travel")), ("mochila", t("Wallet and transport")), ("trucos", t("Cheats"))])
        return self.ciudad.nombre, self._estado(), ops

    def _lugares(self, grupo, pagina):
        lugares = self._cercanos()
        if grupo == "cerca":
            lugares = lugares[:8]
        elif grupo == "todos":
            lugares.sort(key=lambda l: l.nombre.casefold())
        else:
            lugares = [l for l in lugares if self.ciudad.barrio(l.x, l.y)["id"] == grupo]
        ops = [("marcar/" + l.id, f"{l.nombre}, {_metros(self._distancia(l))}") for l in lugares[pagina * 8:pagina * 8 + 8]]
        if (pagina + 1) * 8 < len(lugares):
            ops.append((f"lista/{grupo}/{pagina + 1}", t("Next page")))
        if pagina:
            ops.append((f"lista/{grupo}/{pagina - 1}", t("Previous page")))
        return t("Places"), t("Page {page}. Choose a destination. Distances are in a straight line.", page=pagina + 1), ops

    def _trabajo(self):
        entrega = self.d["encargo"]
        if entrega:
            l = self.ciudad.lugares[entrega]
            ops = [("marcar/" + entrega, t("Resume delivery route")), ("renunciar", t("Cancel delivery"))]
            return t("Current delivery"), t("Take the parcel to {place} for {price}.", place=l.nombre, price=euros(self.d["pago"])), ops
        destinos = [l for l in self._cercanos() if l.tipo not in ("salida", "tranvia") and self._distancia(l) > RADIO]
        ops = []
        for i in sorted({0, len(destinos) // 2, len(destinos) - 1}):
            l = destinos[i]
            pago = 10 + round(self._distancia(l) / 5)
            ops.append((f"aceptar/{l.id}/{pago}", t("{place} for {price}", place=l.nombre, price=euros(pago))))
        return t("Courier jobs"), t("Choose a parcel. Walk to its destination, then press Deliver parcel."), ops

    def _pantalla(self):
        d = self.d
        if not self.pantallas:
            return self._opciones_calle()
        clave, *partes = self.pantallas[-1].split("/")
        if clave == "lugares":
            ops = [("lista/cerca/0", t("Nearest places")), ("lista/todos/0", t("All places A to Z"))]
            barrios = {self.ciudad.barrio(l.x, l.y)["id"] for l in self.ciudad.lugares.values()}
            for b in self.ciudad.barrios:
                if b["id"] in barrios:
                    ops.append((f"lista/{b['id']}/0", b["nombre"]))
            return t("Places"), t("Browse nearby, alphabetically or by neighbourhood."), ops
        if clave == "lista":
            return self._lugares(partes[0], int(partes[1]))
        if clave == "trabajo":
            return self._trabajo()
        if clave == "entrar":
            l = self.ciudad.lugares[partes[0]]
            ops = [("salir", t("Return to the street"))]
            if l.id == d["encargo"]:
                ops.insert(0, ("entregar", t("Deliver parcel and collect") + " " + euros(d["pago"])))
            return l.nombre, l.desc or self.ciudad.describir(l.x, l.y), ops
        if clave == "mochila":
            texto = euros(d["dinero"]) + ". " + t("Deliveries completed, {total}.", total=d["entregas"]) + " "
            if d["bicicleta"]:
                return t("Wallet and transport"), texto + t("On a bicycle. Nine metres per move."), [("bajar", t("Return bicycle"))]
            return t("Wallet and transport"), texto + t("On foot. Three metres per move."), [("alquilar", t("Hire a bicycle for 10 euros"))]
        if clave == "trucos":
            texto = (t("on") if d["trucos"] else t("off")).capitalize()
            return t("Cheats"), t("Use Teleport on the street after choosing a destination."), [("alternar", t("Teleport") + ", " + texto)]
        if clave == "viajar":
            if d["encargo"]:
                return t("Travel"), t("Finish or cancel your delivery before travelling."), [("trabajo", t("Current delivery"))]
            return t("Travel"), t("Choose another town. This trip is free."), [
                ("ir/" + k, m.nombre) for k, m in self.mapas.items() if k != d["mapa"]]
        if clave == "ayuda":
            return t("Walking help"), t("Choose Places for a destination. Follow route walks one step. The beacon sounds left for west and right for east. Visit a place on arrival. Earn money with Courier jobs and hire a bicycle in Wallet and transport. The walk saves automatically."), [("salir", "Return to the street")]
        raise ValueError("Unknown screen")

    def _hacer(self, clave):
        d = self.d
        if clave == "inicio":
            self.pantallas.clear()
            return "", "menu"
        if clave == "atras":
            self.pantallas.pop()
            return "", "cancelar"
        if clave == "ayuda":
            if self.pantallas[-1:] != ["ayuda"]:
                self.pantallas.append("ayuda")
            return "", "menu"
        if clave == "estado":
            return self._estado() + " " + euros(d["dinero"]) + ". " + t("Deliveries completed, {total}.", total=d["entregas"]), "objetivo"
        if not self.pantallas and clave in DIRECCIONES:
            return self._paso(clave)
        if clave not in dict(self._pantalla()[2]):
            return t("That action is unavailable here."), "error"
        codigo, *partes = clave.split("/")
        if codigo in ("lista", "lugares", "trabajo", "viajar", "mochila", "entrar", "trucos"):
            if codigo == "lista" and self.pantallas[-1].startswith("lista/"):
                self.pantallas.pop()
            self.pantallas.append(clave)
            return "", "menu"
        if codigo == "seguir":
            return self._paso(_sentido(self.posicion, self.puntos[0]))
        if codigo == "rumbo":
            return f"{self.destino.nombre}. {self._indicacion()}", "objetivo"
        if codigo == "saltar":
            d.update(x=self.destino.x, y=self.destino.y)
            self._ruta()
            return self._indicacion(), "llegada"
        if codigo == "alternar":
            d["trucos"] = not d["trucos"]
            return t("Teleport on.") if d["trucos"] else t("Teleport off."), "aceptar"
        if codigo == "salir":
            self.pantallas.clear()
            return "", "cancelar"
        if codigo in ("marcar", "aceptar"):
            l = self.ciudad.lugares[partes[0]]
            self._marcar(l)
            if codigo == "aceptar":
                d.update(encargo=l.id, pago=int(partes[1]))
                return t("Parcel collected for {place}.", place=l.nombre) + " " + self._indicacion(), "aceptar"
            return f"{l.nombre}. {self._indicacion()}", "objetivo"
        if codigo in ("renunciar", "entregar"):
            self.pantallas.clear()
            pago = d["pago"]
            d.update(encargo="", pago=0)
            if codigo == "renunciar":
                return t("Delivery cancelled."), "cancelar"
            d.update(dinero=d["dinero"] + pago, entregas=d["entregas"] + 1)
            return t("Delivered. You earned {pay}. Balance, {balance}.", pay=euros(pago), balance=euros(d["dinero"])), "dinero"
        if codigo == "alquilar":
            if d["dinero"] < 10:
                return t("You need 10 euros. Try a courier job."), "error"
            d.update(bicicleta=True, dinero=d["dinero"] - 10)
            self.pantallas.clear()
            return t("Bicycle hired. Nine metres per move."), "dinero"
        if codigo == "bajar":
            d.update(bicicleta=False)
            self.pantallas.clear()
            return t("On foot. Three metres per move."), "aceptar"
        if codigo == "ir":
            d["mapa"] = partes[0]
            l = next((l for l in self.ciudad.lugares.values() if l.tipo in ("estacion", "embarcadero")),
                     next(iter(self.ciudad.lugares.values())))
            d.update(x=l.x, y=l.y)
            self._marcar(l)
            return t("Welcome to {place}.", place=self.ciudad.nombre) + " " + l.nombre + ".", "agua" if self.ciudad.tipo == "isla" else "coche"
        raise ValueError("Unknown action")

    def accion(self, clave):
        if clave == "atras" and not self.pantallas:
            return {"salir": True}
        antes = self.d.copy()
        texto, efecto = self._hacer(clave)
        if self.d != antes:
            try:
                self._guardar()
            except OSError:
                self.d = antes
                self.pantallas.clear()
                self._ruta()
                texto, efecto = t("Unable to save. Your last action was undone. Check free space."), "error"
        titulo, mensaje, opciones = self._pantalla()
        balance = 0.0
        if self.puntos and efecto in ("objetivo", "paso") and self._distancia(self.destino) > RADIO:
            balance = DIRECCIONES[_sentido(self.posicion, self.puntos[0])][0] * 0.8
        salida = dict(titulo=titulo, texto=self.aviso + (texto or mensaje), opciones=[list(o) for o in opciones],
                      caminar=not self.pantallas, efecto=efecto, balance=balance)
        self.aviso = ""
        return salida
