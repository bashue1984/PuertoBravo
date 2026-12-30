"""Tu propia funeraria (issue 168): la Funeraria La Alameda, que se compra como cualquier negocio.

Se compra, se lleva y da lo de cada día como los demás negocios (menus_lugar._negocio, honrado.py: empleados, precios,
horario, tapadera), y como negocio nuevo (negocios_mas.py, tipos_negocio_mas «funeraria»: los coches fúnebres de la
flota, cómo se lleva, de precios justos a lo más caro, y cuánto lava cuando hace de tapadera). Además, lo suyo:

- El almacén: los ataúdes (de cada pieza de la carpintería con precio de servicio, piezas_carpinteria) y los ramos de
  flores. Se compran al proveedor o se hacen en el taller de ataúdes (carpinteria_ataudes.py).
- Las familias: cada medianoche vienen unas cuantas a organizar un entierro (más con más empleados). Cada una pide un
  ataúd; si no lo hay, se conforma con otro o se va a otra funeraria. Cada entierro gasta flores y deja su precio. El día
  de Todos los Santos se venden muchas más flores.
- Atender tú a una familia: escuchar y aconsejar lo que necesitan, ofrecer lo más caro o hacer un precio de amigo.
- El lado turbio, con su opción: de vez en cuando alguien de los bajos fondos pide un ataúd con doble fondo para que
  alguien desaparezca, por dinero negro. Cada encargo sube lo que sabe la policía (j.funeraria.investigacion): cada noche
  puede caer, con búsqueda (combate.delito), un antecedente, lo que se va sabiendo de tu otra vida (hon_sospechar), una
  multa y la funeraria precintada unos días. Pagar para que callen lo baja.

Los números y las frases están en evolucion.json, sección funeraria_propia, y en el editor. Opciones «Tu propia
funeraria» y «El lado turbio de tu funeraria». Subsistema p.sis.funeraria_propia; lo de cada funeraria tuya, en
j.funeraria.casas.
"""
import random

from . import contenido, hacienda_local as HL
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Menu, Opcion
from .formato import euros
from . import carpinteria_ataudes as CA, funeraria_comun as FC, menus_extra
from .negocios_mas import tipo_de

AJ = Ajustes("funeraria_propia", {
    "familias_min": 1, "familias_max": 3, "por_empleado": 1, "capacidad": 2, "flores_entierro": 3, "flores_precio": 12, "flores_venta": 30,
    "flores_dia": 2, "flores_santos": 12, "sin_flores_pct": 70, "atender_dia": 2, "caro_pct": 160, "amigo_pct": 50,
    "prestigio_bien": 0.5, "prestigio_caro": 1.0, "prestigio_amigo": 1.5, "rumor_pct": 30,
    "turbio_pct": 35, "turbio_paga": 6000, "turbio_sube": 25, "investigacion_baja": 3, "investigacion_pct": 25, "busqueda": 8,
    "multa": 12000, "precinto_dias": 5, "sospecha": 15, "callar_precio": 3000, "callar_baja": 30,
}, {
    "frases_almacen": [tr("En el almacén: {ataudes}; y {flores} ramos de flores.")],
    "frases_compra": [tr("El proveedor te trae {pieza}. Lo dejan en el almacén.")],
    "frases_flores": [tr("Te traen diez ramos frescos: lirios, crisantemos y claveles blancos.")],
    "frases_parte": [tr("{local}: hoy han venido {familias} familias: {hechos} entierros, {euros}.")],
    "frases_perdidas": [tr("{n} familias no han encontrado lo que buscaban y se han ido a otra funeraria. Revisa el almacén.")],
    "frases_flores_dia": [tr("{local}: han vendido {n} ramos de flores a quien venía a ver a los suyos, {euros}.")],
    "familias": [tr("una mujer mayor que acaba de perder a su marido después de cincuenta años juntos"),
                 tr("dos hermanos que no se hablaban y hoy no se separan"), tr("un hombre joven con los ojos rojos que ha perdido a su madre"),
                 tr("una familia entera, con los niños callados, que despide al abuelo"), tr("una viuda joven que no sabe por dónde empezar")],
    "frases_familia": [tr("Entra {familia}. Se sientan frente a tu mesa. ¿Cómo les atiendes?")],
    "frases_familia_bien": [tr("Les escuchas sin prisa, les explicas cada paso y eliges con ellos lo que necesitan. Al irse, te dan las gracias de corazón.")],
    "frases_familia_caro": [tr("Les hablas del ataúd de nogal, de las flores, del coche más elegante. Firman sin mirar el precio. Al salir, alguien murmura.")],
    "frases_familia_amigo": [tr("Ves que no les llega y les haces un precio de amigo. No lo olvidarán, y el barrio tampoco.")],
    "frases_familia_sin": [tr("No te queda ningún ataúd en el almacén. La familia se va a otra funeraria.")],
    "frases_atendidas": [tr("Hoy ya has atendido a todas las familias que podías. El resto lo lleva tu plantilla.")],
    "frases_turbio": [tr("A última hora entra alguien sin quitarse el abrigo. Habla bajo: necesita que en el entierro de mañana el ataúd lleve doble fondo, "
                         "y que nadie pregunte. Paga {euros} en negro.")],
    "frases_turbio_si": [tr("Al día siguiente el entierro sale a su hora. Nadie nota nada. El sobre ya está en tu bolsillo.")],
    "frases_turbio_no": [tr("Le dices que aquí no se hace eso. Se va sin decir nada.")],
    "frases_turbio_sin": [tr("Para eso hace falta un ataúd en el almacén.")],
    "frases_investigacion": [tr("La policía entra de madrugada en {local}: alguien ha hablado de los ataúdes con doble fondo. Precintan la funeraria "
                                "{dias} días, te ponen una multa de {euros} y te buscan.")],
    "frases_rumor": [tr("Se dice por ahí que la policía hace preguntas sobre {local}.")],
    "frases_callar": [tr("Unos sobres en los bolsillos adecuados. Las preguntas sobre la funeraria se enfrían.")],
    "frases_precinto": [tr("{local} sigue precintada por la policía: hoy no viene nadie.")],
    "frases_apagado": [tr("Tu propia funeraria está apagada en Opciones, en Vida, reputación y consecuencias.")],
}, cero=("familias_min", "por_empleado", "flores_dia", "flores_santos", "flores_entierro", "sin_flores_pct", "prestigio_bien", "prestigio_caro",
         "prestigio_amigo", "rumor_pct", "turbio_pct", "investigacion_baja", "multa", "precinto_dias", "sospecha", "busqueda"))

_AZAR = random.Random()                                         # sus tiradas no tocan el azar del resto del juego


def ataudes():
    """Las piezas de la carpintería que se usan en un entierro: las que tienen precio de servicio."""
    return [x for x in CA.piezas(muebles=False) if CA._n(x, "servicio") > 0]


@registrar
class FunerariaPropia(Subsistema):
    nombre = "funeraria_propia"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    def activa(self):
        return bool(FC.cfg(self.p, "funeraria_negocio", True)) and contenido.permite(self.p, "negocios_mas")

    def turbia(self):
        return self.activa() and bool(FC.cfg(self.p, "funeraria_turbia", True)) and contenido.permite(self.p, "bajos_fondos")

    def mia(self, l):
        return l is not None and FC.es_funeraria(l) and l.id in self.p.j.propiedades

    def mias(self):
        p = self.p
        return [l for l in (p.lug(i) for i in p.j.propiedades) if self.mia(l)]

    def estado(self, l):
        casas = self.j.funeraria.casas
        e = casas.get(l.id)
        if not isinstance(e, dict):
            e = casas[l.id] = {}
        for k, v in (("ataudes", {}), ("flores", 0), ("familias", 0), ("perdidas", 0), ("precinto", -1), ("atendidas", 0), ("dia", -1), ("ganado", 0)):
            e.setdefault(k, v)
        if e["dia"] != self.p.dia:
            e["dia"], e["atendidas"] = self.p.dia, 0
        return e

    def precintada(self, l):
        return self.estado(l)["precinto"] >= self.p.dia

    def almacenar(self, l, pid, n=1):
        """Un ataúd más en el almacén de esa funeraria tuya (del taller o del proveedor)."""
        if l is None or not self.mia(l):
            return
        e = self.estado(l)
        e["ataudes"][pid] = int(e["ataudes"].get(pid, 0)) + n

    def almacen_txt(self, l):
        e = self.estado(l)
        partes = [tr("{n} de {pieza}").format(n=int(e["ataudes"].get(x["id"], 0)), pieza=x["nombre"].lower()) for x in ataudes()]
        return AJ.frase("frases_almacen", ataudes=", ".join(partes) or tr("ningún ataúd"), flores=int(e["flores"]))

    def capacidad(self, l):
        emp = 0
        if hasattr(self.p, "hon_emp"):
            emp = int(self.p.hon_emp(l).get("emp", 0) or 0)
        return AJ.entero("capacidad") + emp * AJ.entero("por_empleado")

    def factor_precio(self, l):
        """Cómo se lleva (negocios_mas: el programa) también cambia lo que se cobra por cada entierro."""
        pr = self.p.sis.negocios_mas.programa(l) if tipo_de(l) else None
        return 1.0 + CA._n(pr or {}, "ingreso_pct") / 100.0

    # ------------------------------------------------------------------ en el menú de la funeraria (negocios_mas)
    def opciones_lugar(self, l, dueno):
        """Lo propio de la funeraria, para quien no es su dueño (el taller y el coche fúnebre) y para su dueño (además, el
        almacén, las familias y el lado turbio)."""
        p = self.p
        if not FC.es_funeraria(l):
            return []
        ops = p.sis.carpinteria.opciones_lugar(l)
        if p.sis.coche_funebre.activo():
            ops += p.opciones_vehiculo_oficio(l, Opcion, lambda: menus_extra._volver_al_juego(p))
        if not dueno or not self.activa():
            return ops
        app = p.app
        e = self.estado(l)

        def comprar(x):
            def f():
                if p.pagar(int(CA._n(x, "proveedor", 500))):
                    self.almacenar(l, x["id"])
                    p.son("carga_cajas", cat="interfaz", vol=0.5)
                    app.decir(AJ.frase("frases_compra", pieza=x["nombre"].lower()), True)
            return f

        def flores():
            if p.pagar(AJ.entero("flores_precio") * 10):
                e["flores"] = int(e["flores"]) + 10
                p.son("flores_tumba", cat="interfaz", vol=0.5)
                app.decir(AJ.frase("frases_flores"), True)

        def menu_almacen():
            m = Menu(app, lambda: self.almacen_txt(l),
                     lambda: [Opcion(lambda x=x: tr("Comprar al proveedor {pieza}: {euros}. Tienes {n}").format(pieza=x["nombre"].lower(), euros=euros(int(CA._n(x, "proveedor", 500))),
                                                                                                             n=int(e["ataudes"].get(x["id"], 0))), comprar(x), callado=True,
                                     ayuda=tr("Cada entierro de este tipo se cobra {euros}. En el taller de ataúdes te sale más barato, si lo haces tú.").format(
                                         euros=euros(int(CA._n(x, "servicio"))))) for x in ataudes()]
                     + [Opcion(lambda: tr("Comprar diez ramos de flores: {euros}. Tienes {n}").format(euros=euros(AJ.entero("flores_precio") * 10), n=int(e["flores"])),
                               flores, callado=True, ayuda=tr("Cada entierro gasta unos ramos, y los que vienen a ver a los suyos compran flores; en Todos los Santos, muchas."))])
            app.abrir(m)

        ops += [Opcion(lambda: tr("El almacén: {a}").format(a=self.almacen_txt(l)), menu_almacen, callado=True,
                       ayuda=tr("Los ataúdes y las flores que tienes. Cada familia que viene pide un ataúd; si no lo hay, se conforma con otro o se va.")),
                Opcion(tr("Atender tú a una familia"), lambda: self.atender(l), callado=True,
                       ayuda=tr("Una familia viene a organizar un entierro y la atiendes en persona: escuchar y aconsejar, ofrecer lo más caro o hacer un precio de amigo. "
                                "Cada cosa tiene su precio y lo que piensa el barrio de ti.")),
                Opcion(lambda: self.parte_txt(l), lambda: app.decir(self.parte_txt(l), True),
                       ayuda=tr("Cuántas familias han venido, cuántas se han ido sin lo que buscaban y lo que ha dejado."))]
        if self.turbia():
            ops.append(Opcion(lambda: tr("Lo que no sale en los libros: {estado}").format(estado=self.investigacion_txt()), lambda: self.menu_turbio(l), callado=True,
                              ayuda=tr("Los encargos de los bajos fondos y lo que sabe la policía. Cada encargo se paga en negro y deja rastro.")))
        return ops

    def parte_txt(self, l):
        e = self.estado(l)
        t = tr("Cómo va: {f} entierros, {p} familias perdidas, {euros} desde que es tuya").format(f=int(e["familias"]), p=int(e["perdidas"]), euros=euros(int(e["ganado"])))
        if self.precintada(l):
            t += ". " + tr("Precintada por la policía")
        return t

    # ------------------------------------------------------------------ atender a una familia
    def atender(self, l, azar=_AZAR):
        p = self.p
        app = p.app
        e = self.estado(l)
        if self.precintada(l):
            app.son("error")
            return app.decir(AJ.frase("frases_precinto", local=l.nombre), True)
        if e["atendidas"] >= AJ.entero("atender_dia"):
            return app.decir(AJ.frase("frases_atendidas"), True)
        hay = [x for x in ataudes() if int(e["ataudes"].get(x["id"], 0)) > 0]
        if not hay:
            app.son("error")
            return app.decir(AJ.frase("frases_familia_sin"), True)
        e["atendidas"] += 1
        p.son("campanilla_tienda", cat="interfaz", vol=0.4)
        familia = AJ.frase("familias")
        normal = min(hay, key=lambda x: CA._n(x, "servicio"))
        caro = max(hay, key=lambda x: CA._n(x, "servicio"))

        def cerrar_con(x, pct, prestigio, clave):
            def f():
                app.cerrar(m)
                e["ataudes"][x["id"]] = int(e["ataudes"][x["id"]]) - 1
                e["flores"] = max(0, int(e["flores"]) - AJ.entero("flores_entierro"))
                n = int(round(CA._n(x, "servicio") * pct / 100.0 * self.factor_precio(l)))
                e["familias"] += 1
                e["ganado"] += n
                contenido.ingreso(p, "negocios", n)       # en un servidor que lo tiene en privado, se justifica (contenido.py)
                p.dar_dinero(n)
                if prestigio:
                    p.cambiar_ciudadania(prestigio)
                p.son("sello_documentos", cat="interfaz", vol=0.5)
                app.decir(AJ.frase(clave) + " " + tr("{pieza}: {euros}.").format(pieza=x["nombre"], euros=euros(n)), True)
            return f
        m = Menu(app, AJ.frase("frases_familia", familia=familia), [
            Opcion(tr("Escucharles y aconsejar lo que necesitan"), cerrar_con(normal, 100, AJ("prestigio_bien"), "frases_familia_bien"), callado=True,
                   ayuda=tr("El precio justo. El barrio lo agradece.")),
            Opcion(tr("Ofrecerles lo más caro"), cerrar_con(caro, AJ("caro_pct"), -AJ("prestigio_caro"), "frases_familia_caro"), callado=True,
                   ayuda=tr("Ganas más, pero se nota, y el barrio te ve peor.")),
            Opcion(tr("Hacerles un precio de amigo"), cerrar_con(normal, AJ("amigo_pct"), AJ("prestigio_amigo"), "frases_familia_amigo"), callado=True,
                   ayuda=tr("Ganas menos y el barrio te aprecia más."))])
        app.abrir(m)
        return m

    # ------------------------------------------------------------------ el lado turbio
    def investigacion_txt(self):
        n = float(self.j.funeraria.investigacion or 0.0)
        if n <= 0:
            return tr("nadie sabe nada")
        if n < 30:
            return tr("hay quien se hace preguntas")
        if n < 60:
            return tr("la policía hace preguntas")
        return tr("la policía está muy cerca")

    def menu_turbio(self, l, azar=_AZAR):
        p = self.p
        app = p.app
        st = self.j.funeraria.turbios
        st.setdefault("dia", -1)
        st.setdefault("hechos", 0)
        ops = []
        if st["dia"] != p.dia and not self.precintada(l):
            ops.append(Opcion(tr("Esperar a ver si llega algún encargo esta noche"), lambda: self.encargo_turbio(l, azar), callado=True,
                              ayuda=tr("No siempre llega nadie. Si llega, decides tú.")))
        if float(self.j.funeraria.investigacion or 0) > 0:
            ops.append(Opcion(tr("Pagar para que callen: {euros}").format(euros=euros(AJ.entero("callar_precio"))), self.callar, callado=True,
                              ayuda=tr("Sobres para quien habla demasiado. Lo que sabe la policía baja.")))
        ops.append(Opcion(lambda: tr("Lo que sabe la policía: {e}").format(e=self.investigacion_txt()), lambda: app.decir(self.investigacion_txt(), True),
                          ayuda=tr("Cuánto sospecha la policía de tu funeraria. Cuanto más sabe, más fácil es que investigue, te multe o la precinte.")))
        m = Menu(app, tr("Lo que no sale en los libros"), ops)
        app.abrir(m)
        return m

    def encargo_turbio(self, l, azar=_AZAR):
        p = self.p
        app = p.app
        st = self.j.funeraria.turbios
        st["dia"] = p.dia
        if app.pila and isinstance(app.pila[-1], Menu):
            app.cerrar(app.pila[-1])
        if azar.random() * 100 >= AJ("turbio_pct"):
            return app.decir(tr("Esperas hasta tarde. Esta noche no viene nadie."), True)
        n = AJ.entero("turbio_paga")
        e = self.estado(l)

        def aceptar():
            app.cerrar(m)
            hay = [x for x in ataudes() if int(e["ataudes"].get(x["id"], 0)) > 0]
            if not hay:
                app.son("error")
                return app.decir(AJ.frase("frases_turbio_sin"), True)
            x = max(hay, key=lambda y: CA._n(y, "servicio"))
            e["ataudes"][x["id"]] = int(e["ataudes"][x["id"]]) - 1
            p.j.dinero += n                                      # en negro, sin factura (honrado.py)
            p.j.stats["dinero_ganado"] += n
            p.hon_negro(n)
            contenido.ingreso(p, "bajos_fondos", n)
            st["hechos"] = int(st.get("hechos", 0)) + 1
            self.j.funeraria.investigacion = min(100.0, float(self.j.funeraria.investigacion or 0) + AJ("turbio_sube"))
            p.son("dinero", cat="interfaz", vol=0.5)
            return app.decir(AJ.frase("frases_turbio_si"), True)

        def rechazar():
            app.cerrar(m)
            app.decir(AJ.frase("frases_turbio_no"), True)
        p.son("susurro", cat="interfaz", vol=0.5)
        m = Menu(app, AJ.frase("frases_turbio", euros=euros(n)), [
            Opcion(tr("Aceptar el encargo"), aceptar, callado=True, ayuda=tr("Gastas un ataúd del almacén, cobras en negro y la policía sabe algo más.")),
            Opcion(tr("Decir que no"), rechazar, callado=True, ayuda=tr("Aquí no se hace eso."))])
        app.abrir(m)
        return m

    def callar(self):
        p = self.p
        if float(self.j.funeraria.investigacion or 0) <= 0 or not p.pagar(AJ.entero("callar_precio")):
            return
        self.j.funeraria.investigacion = max(0.0, float(self.j.funeraria.investigacion) - AJ("callar_baja"))
        p.son("po_secreto", cat="interfaz", vol=0.5)
        p.app.decir(AJ.frase("frases_callar"), True)

    def _investigacion_dia(self, azar=_AZAR):
        """Cada noche, lo que sabe la policía puede acabar en una investigación; si no, se enfría un poco."""
        p = self.p
        n = float(self.j.funeraria.investigacion or 0.0)
        if n <= 0:
            return
        mias = self.mias()
        if mias and azar.random() * 100 < n * AJ("investigacion_pct") / 100.0:
            l = mias[0]
            e = self.estado(l)
            e["precinto"] = p.dia + AJ.entero("precinto_dias")
            multa = HL.multa(p, AJ.entero("multa"), l.mapa)
            p.j.banco -= multa
            self.j.funeraria.investigacion = 0.0
            p.son("estrella_sube", cat="interfaz", vol=0.6)
            p.decir(AJ.frase("frases_investigacion", local=l.nombre, dias=AJ.entero("precinto_dias"), euros=euros(multa)))
            p.hon_sospechar(AJ("sospecha"))
            p.hon_antecedente(3, tr("encubrir una desaparición en una funeraria"))
            p.delito(AJ("busqueda"), tr("encubrir una desaparición"), siempre=True)
            return
        self.j.funeraria.investigacion = max(0.0, n - AJ("investigacion_baja"))
        if mias and n >= 30 and azar.random() * 100 < AJ("rumor_pct"):        # un aviso de que algo se mueve
            p.decir(AJ.frase("frases_rumor", local=mias[0].nombre))

    # ------------------------------------------------------------------ cada medianoche
    def _al_dia(self, dia=None, azar=_AZAR):
        if not self.activa():
            return
        p = self.p
        for l in self.mias():
            e = self.estado(l)
            if e["precinto"] >= p.dia:
                p.decir(AJ.frase("frases_precinto", local=l.nombre))
                continue
            familias = azar.randint(*sorted((AJ.entero("familias_min"), AJ.entero("familias_max")))) if AJ.entero("familias_max") else 0
            familias = min(familias, self.capacidad(l))
            hechos, perdidas, total = 0, 0, 0
            lista = ataudes()
            for _ in range(familias):
                if not lista:
                    break
                pide = azar.choice(lista)
                x = pide if int(e["ataudes"].get(pide["id"], 0)) > 0 else next((y for y in lista if int(e["ataudes"].get(y["id"], 0)) > 0), None)
                if x is None:
                    perdidas += 1
                    continue
                e["ataudes"][x["id"]] = int(e["ataudes"][x["id"]]) - 1
                f = 1.0
                if int(e["flores"]) >= AJ.entero("flores_entierro"):
                    e["flores"] = int(e["flores"]) - AJ.entero("flores_entierro")
                else:
                    f = AJ("sin_flores_pct") / 100.0
                total += int(round(CA._n(x, "servicio") * f * self.factor_precio(l)))
                hechos += 1
            vendidas = min(int(e["flores"]), AJ.entero("flores_santos") if FC.es_todos_santos(p) else AJ.entero("flores_dia"))
            e["flores"] = int(e["flores"]) - vendidas
            flores = vendidas * AJ.entero("flores_venta")
            e["familias"] += hechos
            e["perdidas"] += perdidas
            e["ganado"] += total + flores
            if total + flores:
                contenido.ingreso(p, "negocios", total + flores)
                p.j.banco += total + flores
            if familias:
                p.decir(AJ.frase("frases_parte", local=l.nombre, familias=familias, hechos=hechos, euros=euros(total)))
            if perdidas:
                p.decir(AJ.frase("frases_perdidas", n=perdidas))
            if vendidas:
                p.decir(AJ.frase("frases_flores_dia", local=l.nombre, n=vendidas, euros=euros(flores)))
        if self.turbia():
            self._investigacion_dia(azar)
