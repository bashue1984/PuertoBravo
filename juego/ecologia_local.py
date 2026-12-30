"""Rutas naturales y comercio del poblado. Cada época conserva sus propias poblaciones."""
from . import redes_urbanas as R, saneamiento, pacifismo, habitats, fauna_poblados, entorno_activo, fenomenos_locales
from . import rutas_habitat
from .almacen_industrial import zona, existencias
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


SITIOS = {
    "selva": tr("Selva y vivero"),
    "poblado": tr("Poblado y mercado del bosque"),
    "rio": tr("Río, pesca y humedales"),
    "costa": tr("Océano y reserva marina"),
    **habitats.SITIOS,
    "reserva_natural": tr("Centro de reservas naturales"),
}
BIENES = {
    "madera": tr("Madera del bosque"), "fibra": tr("Fibra vegetal"),
    "pescado": tr("Pescado de la zona"), "carne_caza": tr("Carne de caza"),
    "aceite_ballena": tr("Aceite de ballena"),
}
RENDIMIENTO = {"pescado": 2, "fibra": 2, "carne_caza": 3, "aceite_ballena": 5}
SONIDOS = {**habitats.SONIDOS, "selva": "pajaro", "poblado": "hojas_rama", "rio": "pajaro", "costa": "gaviota"}


def vida(anio):
    if anio < -300000:
        return tr("Un bosque anterior a los poblados. Solo puedes explorar y observar.")
    if anio < -5000:
        return tr("El campamento sigue los rebaños. Cada familia aporta fibras y comparte la pesca del río.")
    if anio < 1800:
        return tr("En las terrazas cultivan huertos. En la plaza, las familias tejen cestas y cambian la pesca por madera.")
    if anio < 1950:
        return tr("Los aserraderos envían troncos río abajo. Las familias reservan una franja de árboles para proteger sus huertos.")
    if anio < 2100:
        return tr("Guías y viveristas se turnan para censar animales y cuidar los árboles. La cooperativa reparte los ingresos de la tala selectiva.")
    return tr("El poblado cultiva árboles bajo cúpulas y vigila las ballenas con boyas autónomas.")


def _datos(p):
    fichas = p.datos.get("ecologia_local", ())
    return fichas[0] if fichas else {}


def _valida(f, anio):
    return (isinstance(f, dict) and isinstance(f.get("id"), str) and isinstance(f.get("nombre"), str)
            and f.get("habitat") in ("rio", "costa", "selva", *habitats.SITIOS)
            and f.get("producto") in (*RENDIMIENTO, "observar")
            and type(f.get("cupo")) is int and 0 < f["cupo"] <= 10000
            and type(f.get("desde")) is int and type(f.get("hasta")) is int and f["desde"] <= anio <= f["hasta"])


def _permiso(p):
    return (saneamiento.activo(p) and not p.transicion and not p.jus_preso() and not getattr(p, "_combate_interior", None))


class Paraje:
    def __init__(self, p, anio=None):
        self.p, self.mundo, self.j = p, p.mundo, p.j
        self.anio = anio
        self.fecha = R.era(p) if anio is None else anio
        self.reglas = _datos(p)
        self.fichas = {f["id"]: f for f in self.reglas.get("especies", ()) if _valida(f, self.fecha)}
        self.d = zona(p, anio).setdefault("ecologia", {
            "bosque": 100, "confianza": 0, "dia": p.dia, "poblaciones": {}, "censos": {}, "cupos": {},
        })
        self.bienes = existencias(p, anio)

    def valido(self):
        p = self.p
        return (p.j is self.j and p.mundo is self.mundo and p.app.partida is p and _permiso(p)
                and (self.anio is not None or self.fecha == R.era(p)))

    def sitios(self):
        if self.anio is None and self.mundo.tipo == "mar":
            return ["costa"]
        return [k for k in SITIOS if self.fecha >= -300000 or k not in ("poblado", "reserva_natural")]

    def habitats(self):
        return [k for k in self.sitios() if k not in ("poblado", "reserva_natural")]

    def cerca_poblado(self):
        return self.fecha >= -300000 and any(self.cerca(k) for k in ("poblado", *habitats.ALDEAS))

    def cerca(self, k):
        return self.valido() and k in self.sitios() and (self.anio is not None or R.alcance(self.p, k))

    def precio(self, k):
        v = self.reglas.get(k)
        return v if type(v) is int and 0 < v <= 10000 else 1

    def cabida(self, f):
        cubierta = self.d["bosque"]
        if f["habitat"] == "selva":
            return f["cupo"] * cubierta // 100
        if f["habitat"] == "rio":
            return f["cupo"] * (100 + cubierta) // 200
        return f["cupo"]

    def actual(self, clave):
        return self.d["poblaciones"].get(clave, self.cabida(self.fichas[clave]))

    def _cubierta(self, cambio):
        antes = {k: self.actual(k) for k in self.fichas}
        self.d["bosque"] = min(100, max(0, self.d["bosque"] + cambio))
        for k, f in self.fichas.items():
            self.d["poblaciones"][k] = min(antes[k], self.cabida(f))

    def _apoyo(self, cambio):
        self.d["confianza"] = max(-100, min(100, self.d["confianza"] + cambio))
        if self.anio is None and self.p.sis.campo_vida.si():
            self.p.sis.campo_vida.prestigio(cambio)

    def _depositar(self, k, n):
        self.bienes[k] = self.bienes.get(k, 0) + n
        return tr("Al almacén, {nombre}, {n} unidades.").format(nombre=BIENES[k], n=n)

    def avanzar(self):
        """El salto de calendario recupera el hábitat. Solo se paga el turno del día en curso."""
        p, d = self.p, self.d
        dias = p.dia - d["dia"]
        if dias <= 0:
            return
        d["dia"] = p.dia
        fauna_poblados.dia(self)
        if d["bosque"] > 0:
            self._cubierta((4 if habitats.protegida(self, "selva") else 2) * dias)
        for k, f in self.fichas.items():
            n = self.actual(k)
            if n > 0:
                d["poblaciones"][k] = min(self.cabida(f), n + dias * (2 if habitats.protegida(self, f["habitat"]) else 1))
        if d.get("cuadrilla") and self.anio is None:
            coste = self.precio("jornal")
            if p.j.dinero < coste:
                d["cuadrilla"] = False
                p.decir(tr("La cuadrilla forestal se retira por falta de fondos."), True)
            elif p.pagar(coste):
                if d["bosque"] >= 60 and not habitats.protegida(self, "selva"):
                    self._depositar("madera", 3)
                    self._depositar("fibra", 2)
                self._cubierta(5)
                self._apoyo(1)

    def furtiva(self):
        return self.fecha >= -300000 and self.p.sis.caza_furtiva.si() and not pacifismo.activo(self.p)

    def _infraccion(self, delito):
        self._apoyo(-6)
        if self.anio is None:
            self.p.delito(10, delito)
        return tr("El poblado pierde confianza en ti.")

    def _trabajo(self, sonido, mensaje):
        self.p.son(sonido, cat="interfaz", vol=.5)
        if self.anio is None:
            self.p.pasar_horas(.25)
        return mensaje

    def talar(self, ilegal):
        if not self.cerca("selva") or self.fecha < -300000 or (ilegal and not self.furtiva()):
            return ""
        if habitats.protegida(self, "selva"):
            return tr("Tala prohibida en la reserva.")
        if self.d["bosque"] < (20 if ilegal else 60):
            return tr("No queda suficiente bosque. Vuelve a plantar.")
        if not ilegal and not self.p.pagar(self.precio("tarifa")):
            return ""
        self._cubierta(-20 if ilegal else -4)
        aviso = self._depositar("madera", 8 if ilegal else 3)
        if ilegal:
            aviso += " " + self._infraccion(tr("Tala clandestina"))
        else:
            self._apoyo(1)
        alarma = fauna_poblados.desplazamiento(self, "tala")
        return self._trabajo("hacha", " ".join((aviso, self.resumen(), alarma)).strip())

    def plantar(self):
        if not self.cerca("selva") or self.fecha < -300000 or self.d["bosque"] >= 100:
            return ""
        self._cubierta(15)
        self._apoyo(1)
        return self._trabajo("hojas_rama", self.resumen())

    def contratar(self):
        if not self.cerca("poblado") or self.anio is not None:
            return ""
        self.d["cuadrilla"] = not self.d.get("cuadrilla")
        return (tr("La cuadrilla empieza mañana.") if self.d["cuadrilla"]
                else tr("La cuadrilla termina el contrato."))

    def capturar(self, clave, ilegal):
        f = self.fichas.get(clave)
        if not f or not self.cerca(f["habitat"]) or self.fecha < -300000:
            return ""
        if habitats.protegida(self, f["habitat"]):
            return tr("No se extraen recursos de una reserva.")
        k = f["producto"]
        if k not in RENDIMIENTO or (ilegal and (not self.furtiva() or k == "fibra")):
            return ""
        if self.d.get("refugio", {}).get(clave) == self.p.dia:
            return tr("Deja que se adapten los recién llegados. Vuelve mañana.")
        n = self.actual(clave)
        if not n:
            return tr("Esta especie ha desaparecido del lugar.")
        if not ilegal:
            if k not in ("pescado", "fibra") or self.d["cupos"].get(clave) == self.p.dia or n * 2 <= f["cupo"]:
                return tr("Veda o cupo agotado. Prueba otra especie.")
            self.d["cupos"][clave] = self.p.dia
        self.d["poblaciones"][clave] = n - 1
        texto = self._depositar(k, RENDIMIENTO[k])
        if ilegal:
            delito = tr("Caza ilegal de ballenas") if k == "aceite_ballena" else tr("Captura furtiva")
            texto += " " + self._infraccion(delito)
        return self._trabajo(SONIDOS[f["habitat"]], texto)

    def censar(self, sitio):
        if not self.cerca(sitio):
            return ""
        if self.fecha >= -300000 and self.d["censos"].get(sitio) != self.p.dia:
            self.d["censos"][sitio] = self.p.dia
            self._apoyo(1)
        return self._trabajo(SONIDOS[sitio], ". ".join(self.etiqueta(k) for k, f in self.fichas.items() if f["habitat"] == sitio))

    def restaurar(self, clave):
        f = self.fichas.get(clave)
        if not f or not self.cerca(f["habitat"]) or self.fecha < -300000 or self.actual(clave) > 0:
            return ""
        if not self.cabida(f):
            return tr("Primero hay que restaurar el hábitat.")
        if self.d["censos"].get(f["habitat"]) != self.p.dia:
            return tr("Haz el censo de hoy antes de solicitar ejemplares.")
        self.d["poblaciones"][clave] = min(2, self.cabida(f))
        self.d.setdefault("refugio", {})[clave] = self.p.dia
        self._apoyo(1)
        return self._trabajo("menu_ok", tr("La reserva vecina aporta ejemplares. {estado}.").format(
            estado=self.etiqueta(clave)))

    def ayudar(self):
        if not self.cerca("poblado") or self.d.get("ayuda") == self.p.dia:
            return ""
        if self.bienes.get("fibra", 0) <= 0:
            return tr("Recoge fibras en el bosque o junto al agua.")
        self.bienes["fibra"] -= 1
        self.d["ayuda"] = self.p.dia
        self._apoyo(3)
        return self._trabajo("hojas_rama", tr("Las familias reciben las cestas. {estado}").format(
            estado=self.resumen()))

    def vender(self, k):
        lugar = "poblado" if "poblado" in self.sitios() else "costa"
        if self.fecha < -300000 or k not in BIENES or not self.cerca(lugar) or self.bienes.get(k, 0) <= 0:
            return ""
        n = self.bienes[k] * self.precio(k)
        self.bienes[k] = 0
        self.p.dar_dinero(n)
        return tr("Has vendido el lote por {importe}.").format(importe=euros(n))

    def resumen(self):
        return tr("Cubierta forestal {n} %. Confianza del poblado {valor}.").format(
            n=self.d["bosque"], valor=self.d["confianza"])

    def etiqueta(self, clave):
        return tr("{especie}, población local {n}").format(
            especie=tr(self.fichas[clave]["nombre"]), n=self.actual(clave))


def dia(p):
    if R.disponible(p) and ("ecologia" in zona(p) or entorno_activo.fenomenos(p)):
        e = Paraje(p)
        e.avanzar()
        fenomenos_locales.dia(e)


def opcion(p):
    return Opcion(tr("Naturaleza y poblados"), lambda: abrir(p),
                  ayuda=tr("Visita los hábitats, ayuda a las comunidades o crea reservas. Intro localiza cada destino."))


def opciones_epoca(p, anio, vigente):
    if not _permiso(p):
        return []
    return [Opcion(tr("Naturaleza y poblados"), lambda: abrir(p, anio) if vigente() else None,
                   ayuda=tr("Visita los hábitats de esta época por turnos, sin mover el reloj de la calle."))]


def abrir(p, anio=None):
    if not _permiso(p) or (anio is None and p.mundo.tipo == "recinto"):
        return
    e = Paraje(p, anio)
    e.avanzar()
    app = p.app
    titulo = tr("Naturaleza y poblados")
    ayuda_estado = tr("La tala reduce el número de animales y plantas. El bosque necesita al menos un árbol para recuperarse solo.")

    def ruta(k):
        if e.valido() and saneamiento._calle(p):
            p.fijar_gps(*R.punto(p, k), SITIOS[k], radio=R.regla(p, "radio", 8))
            p.repetir_gps_suave()

    def visitar(k):
        if not e.valido() or not app.pila or app.pila[-1] is not guia:
            return
        if not e.cerca(k):
            return ruta(k)

        def opcion_local(nombre, accion, ayuda):
            def ejecutar():
                if not activa():
                    return
                txt = accion()
                if activa():
                    menu.refrescar(False)
                    if txt:
                        p.decir(txt, True)
            return Opcion(nombre, ejecutar, ayuda=ayuda)

        def activa():
            return guia in app.pila and app.pila[-1] is menu and e.cerca(k)

        def poblado():
            yield opcion_local(tr("Escuchar a las familias"), lambda: vida(e.fecha), vida(e.fecha))
            if e.d.get("ayuda") != p.dia:
                yield opcion_local(tr("Tejer cestas con las familias"), e.ayudar,
                                   tr("Aporta una fibra al día del almacén local y gana tres puntos de confianza."))
            if e.anio is None:
                importe = euros(e.precio("jornal"))
                nombre = (tr("Despedir a la cuadrilla forestal") if e.d.get("cuadrilla")
                          else tr("Contratar cuadrilla forestal, {paga} al día").format(paga=importe))
                yield opcion_local(nombre, e.contratar,
                                   tr("Desde mañana guardan tres maderas y dos fibras al día. En reservas o con menos del 60 % de bosque, solo replantan."))
            yield from ventas()

        def ventas():
            for bien, nombre in BIENES.items():
                n = e.bienes.get(bien, 0)
                if n:
                    venta = tr("Vender {n} de {nombre} por {paga}").format(
                        n=n, nombre=nombre, paga=euros(n * e.precio(bien)))
                    yield opcion_local(venta, lambda bien=bien: e.vender(bien),
                                       tr("Vende todas las unidades del almacén local. No estarán disponibles para las fábricas."))

        def selva():
            coste = euros(e.precio("tarifa"))
            protegida = habitats.protegida(e, k)
            if not protegida:
                yield opcion_local(tr("Tala de comercio justo, {coste}").format(coste=coste),
                                   lambda: e.talar(False),
                                   tr("Pagas al poblado por tres maderas. Se suspende por debajo del 60 % de cubierta."))
            if e.d["bosque"] < 100:
                yield opcion_local(tr("Reforestar la selva"), e.plantar,
                                   tr("Planta árboles para recuperar hasta quince puntos de cubierta forestal."))
            if not protegida and e.furtiva():
                yield opcion_local(tr("Tala clandestina"), lambda: e.talar(True),
                                   tr("Obtienes ocho maderas, pierdes veinte puntos de bosque y te pueden denunciar."))

        def especie(clave, f):
            def escuchar():
                if e.actual(clave):
                    p.son("ballena_canto" if clave == "ballena" else SONIDOS[k], cat="interfaz", vol=.5)
                return e.etiqueta(clave)
            yield opcion_local(e.etiqueta(clave), escuchar, tr("Escucha el entorno y consulta la población actual."))
            if e.fecha < -300000:
                return
            nombre = tr(f["nombre"])
            if not e.actual(clave):
                yield opcion_local(tr("Reintroducir {nombre}").format(nombre=nombre),
                                   lambda: e.restaurar(clave),
                                   tr("Necesitas el censo de hoy y suficiente hábitat para traer ejemplares de otra reserva."))
                return
            if habitats.protegida(e, k):
                return
            bien = f["producto"]
            if bien in ("pescado", "fibra"):
                etiqueta = tr("Pesca con cupo, {nombre}") if bien == "pescado" else tr("Recolectar fibras, {nombre}")
                yield opcion_local(etiqueta.format(nombre=nombre), lambda: e.capturar(clave, False),
                                   tr("Una captura por especie y día, mientras quede más de la mitad de su población."))
            if bien in ("pescado", "carne_caza", "aceite_ballena") and e.furtiva():
                etiqueta = tr("Caza ilegal de ballenas") if bien == "aceite_ballena" else tr("Captura furtiva, {nombre}").format(nombre=nombre)
                yield opcion_local(etiqueta, lambda: e.capturar(clave, True),
                                   tr("Sin cupo. El poblado pierde confianza y los testigos pueden denunciarte. Obtienes {bien}.").format(bien=BIENES[bien]))

        def reservas():
            for habitat in e.habitats():
                nombre = SITIOS[habitat]
                texto = tr("Reserva protegida. {nombre}") if habitats.protegida(e, habitat) else tr("Zona sin proteger. {nombre}")
                def ir(habitat=habitat):
                    if activa():
                        app.cerrar(menu)
                        visitar(habitat)
                yield Opcion(texto.format(nombre=nombre), ir,
                             ayuda=tr("Intro te dirige al lugar. Allí puedes hacer el censo y proteger el hábitat."))

        def filas():
            if k == "reserva_natural":
                yield from reservas()
                return
            if k == "poblado" or k in habitats.ALDEAS:
                yield from fauna_poblados.opciones(e, opcion_local)
            if k == "poblado":
                yield from poblado()
            else:
                yield opcion_local(tr("Censar especies"), lambda: e.censar(k),
                                   tr("Escucha las poblaciones de este lugar. El primer censo del día mejora la confianza."))
                if e.anio is None and e.mundo.tipo == "mar":
                    yield from ventas()
                yield from rutas_habitat.opciones(e, k, opcion_local, guia)
                yield from habitats.opciones(e, k, opcion_local)
                yield from fenomenos_locales.terreno(e, k, opcion_local)
                if k == "selva" and e.fecha >= -300000:
                    yield from selva()
                for clave, ficha in e.fichas.items():
                    if ficha["habitat"] == k:
                        yield from especie(clave, ficha)
            yield opcion_local(e.resumen(), e.resumen, ayuda_estado)

        menu = Menu(app, SITIOS[k], filas, intro=vida(e.fecha) if k == "poblado" else e.resumen())
        app.abrir(menu)

    def zonas():
        alarma = fauna_poblados.aviso(e)
        if alarma and "poblado" in e.sitios():
            yield Opcion(alarma, lambda: visitar("poblado"),
                         ayuda=tr("Intro localiza el poblado o abre las opciones de rescate."))
        if entorno_activo.fenomenos(p):
            yield fenomenos_locales.opcion(e)
        for k in e.sitios():
            ayuda = tr("Intro abre las actividades de este lugar.")
            nombre = SITIOS[k]
            if not e.cerca(k):
                ayuda = tr("Intro marca el GPS. Vuelve al menú al llegar.")
                nombre = p.situar(*R.punto(p, k), nombre)
            yield Opcion(nombre, lambda k=k: visitar(k), ayuda=ayuda)

    introduccion = vida(e.fecha) if e.fecha < -300000 else e.resumen()
    guia = Menu(app, titulo, zonas, intro=(fenomenos_locales.aviso(e) + " " + introduccion).strip())
    app.abrir(guia)
