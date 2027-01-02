"""Tu propia empresa de un oficio de oído: electricidad, cerrajería o una consulta veterinaria.

Con el título y la categoría que pide se paga la licencia desde el móvil («Tus oficios de oído y tu empresa») y la empresa
echa a andar: cada día llegan encargos en sitios de verdad de la localidad, a los que se va con el GPS y se hacen de oído
desde el menú del sitio. Hacerlos bien sube el nombre de la empresa, y con más nombre llegan más y se pagan mejor. Hacerlos
mal, o dejar que caduquen, lo baja. Con gente contratada se gana algo cada noche, menos sus sueldos, y a veces alguien la lía.
Si tienes una emisora, tus cuñas suben el nombre un poco cada día.

Solo sin conexión: en un servidor los encargos serían de una ciudad que es de todos. Subsistema p.sis.empresa_oficio; lo que
guarda, en j.empresa_oficio (estado_oficios_oido.py). Los números y las frases, en oficios_oido.json."""
import random

from . import antiguo_dueno, contenido, oido_datos as D
from .ajustes import Ajustes, quien_es
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("ajuste_empresa_oficio", {
    "rep_inicial": 30, "rep_bien": 5, "rep_mal": 8, "rep_caduca": 4, "rep_error": 6, "rep_emisora": 1,
    "encargo_dias": 2, "encargos_max": 4, "encargo_pct": 45, "encargo_rep_pct": 45, "paga_rep_pct": 60,
    "error_pct": 6, "error_coste": 120, "traspaso_pct": 40,
}, {
    "tipos_sitio": ["tienda", "bar", "comida", "pizzeria", "taberna", "farmacia", "ropa", "gimnasio", "hotel", "joyeria", "loteria", "bolera", "cine"],
    "frases_abre": [tr("Ya tienes empresa: {nombre}. Los encargos te llegarán al móvil.")],
    "frases_encargo": [tr("Encargo para {nombre}: te esperan en {lugar}, hasta el día {dia}. Pagan {euros}.")],
    "frases_bien": [tr("Trabajo bien hecho. Cobras {euros}, y el cliente hablará bien de {nombre}.")],
    "frases_mal": [tr("El trabajo ha salido mal. No te pagan, y se corre la voz.")],
    "frases_caduca": [tr("En {lugar} se han cansado de esperar a {nombre}.")],
    "frases_noche": [tr("{nombre}: tu gente deja hoy {euros}, ya pagados los sueldos.")],
    "frases_noche_mal": [tr("{nombre}: hoy los sueldos cuestan {euros} más de lo que entra.")],
    "frases_sin_pagar": [tr("No te llega para los sueldos de {nombre}. Se va alguien de tu gente.")],
    "frases_error": [tr("Alguien de tu gente la ha liado en un trabajo. {nombre} paga {euros}.")],
    "frases_cierra": [tr("Traspasas {nombre} por {euros}.")],
}, cero=("rep_bien", "rep_mal", "rep_caduca", "rep_error", "rep_emisora", "encargo_pct", "encargo_rep_pct", "paga_rep_pct", "error_pct", "error_coste", "traspaso_pct"))

AZAR = random.Random()                                       # sus tiradas no tocan el azar del resto del juego


@registrar
class EmpresaOficio(Subsistema):
    nombre = "empresa_oficio"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    def activa(self):
        return bool(self.p.cfg["oido_empresa"]) and self.p.sis.oficios_oido.activo() and contenido.permite(self.p, "empresa_oficio")

    def mias(self):
        """{oficio: tu empresa}, solo las de oficios que siguen en los datos."""
        return {k: e for k, e in self.j.empresa_oficio.empresas.items() if self.ficha(k) is not None and isinstance(e, dict)}

    def ficha(self, ident):
        return next((x for x in D.tabla("empresas_oficio") if x["id"] == ident), None)

    # ------------------------------------------------------------------ abrir y cerrar
    def falta(self, f):
        """Lo que falta para poder abrirla, o vacío."""
        of = self.p.sis.oficios_oido
        o = D.oficio(f["id"])
        if o is None or not of.titulado(f["id"]):
            return tr("el título del oficio")
        k = int(D.num(f, "categoria", 1))
        if of.registro(f["id"])["categoria"] < k:
            cs = of.categorias(o)
            return tr("llegar a {categoria}").format(categoria=quien_es(str(cs[min(k, len(cs) - 1)].get("nombre", ""))))
        return ""

    def abrir(self, f):
        p = self.p
        falta = self.falta(f)
        if falta:
            p.app.son("error")
            return p.app.decir(tr("Te falta {falta}.").format(falta=falta), True)
        if f["id"] in self.j.empresa_oficio.empresas or not p.pagar_sin_fiar(int(D.num(f, "licencia", 3000))):
            return None
        nombre = AZAR.choice([str(x) for x in f.get("nombres") or []] or [str(f.get("nombre", ""))]).replace("{apellido}", str(p.j.apellido or p.j.nombre or ""))
        self.j.empresa_oficio.empresas[f["id"]] = {"nombre": nombre, "rep": AJ("rep_inicial"), "empleados": 0, "encargos": [], "hechos": 0, "fallidos": 0, "ganado": 0}
        p.son("mision_ok", cat="interfaz", vol=0.6)
        p.app.decir(AJ.frase("frases_abre", nombre=nombre), True)
        self.nuevo_encargo(f["id"])
        return nombre

    def cerrar(self, ident):
        e = self.j.empresa_oficio.empresas.pop(ident)
        n = int(D.num(self.ficha(ident), "licencia", 3000) * AJ("traspaso_pct") / 100.0 * e["rep"] / 100.0)
        if n:
            self.p.dar_dinero(n)
        self.p.app.decir(AJ.frase("frases_cierra", nombre=e["nombre"], euros=euros(n)), True)

    def cambiar_rep(self, e, n):
        e["rep"] = max(0.0, min(100.0, float(e["rep"]) + n))

    # ------------------------------------------------------------------ los encargos
    def paga(self, ident):
        e = self.mias()[ident]
        return int(D.num(self.ficha(ident), "encargo", 140) * (1 + AJ("paga_rep_pct") / 100.0 * e["rep"] / 100.0))

    def nuevo_encargo(self, ident):
        p, e = self.p, self.mias()[ident]
        ocupados = {x["lugar"] for s in self.mias().values() for x in s["encargos"]}
        sitios = [l for l in p.mundo.lugares.values() if l.tipo in AJ.lista("tipos_sitio") and l.id not in ocupados]
        if not sitios or len(e["encargos"]) >= AJ.entero("encargos_max"):
            return None
        l = AZAR.choice(sorted(sitios, key=lambda s: s.id))
        x = {"lugar": l.id, "hasta": p.dia + AJ.entero("encargo_dias"), "paga": self.paga(ident)}
        e["encargos"].append(x)
        p.son("notificacion", cat="interfaz", vol=0.5)
        p.decir(AJ.frase("frases_encargo", nombre=e["nombre"], lugar=p.nombre_lugar(l), dia=x["hasta"], euros=euros(x["paga"])))
        return x

    def opciones_lugar(self, l):
        """En el menú del sitio: el encargo que te espera allí."""
        if not self.activa():
            return []
        return [Opcion(tr("Hacer el encargo de {nombre}: {euros}").format(nombre=e["nombre"], euros=euros(x["paga"])), (lambda k=k, x=x: self.hacer(k, x)), callado=True,
                       ayuda=tr("Un trabajo de tu oficio, de oído. Si sale bien, cobras y tu empresa gana nombre; si sale mal, no te pagan."))
                for k, e in self.mias().items() for x in e["encargos"] if x["lugar"] == l.id]

    def hacer(self, ident, x):
        p = self.p
        e = self.mias().get(ident)
        if e is None or x not in e["encargos"]:
            p.app.son("menu_borde")
            return p.app.decir(tr("Ese encargo ya está hecho."), True)
        baja = self.j.oficios_oido.baja
        if baja > p.dia:
            p.app.son("error")
            return p.app.decir(D.AJ.frase("frases_de_baja", dia=baja), True)

        def fin(t):
            if not t.notas:
                return
            if x in e["encargos"]:
                e["encargos"].remove(x)
            p.pasar_horas(1)
            n = max(0, int(x["paga"] * t.notas[0] / 100.0) - t.gastos)
            if t.notas[0] >= D.AJ("bien_desde"):
                e["hechos"] += 1
                e["ganado"] += n
                self.cambiar_rep(e, AJ("rep_bien"))
                p.dar_dinero(n)
                return p.app.decir(AJ.frase("frases_bien", euros=euros(n), nombre=e["nombre"]), True)
            e["fallidos"] += 1
            self.cambiar_rep(e, -AJ("rep_mal"))
            p.app.decir(AJ.frase("frases_mal"), True)
        t = p.sis.oficios_oido._suelto(ident, fin)
        p.app.abrir(t)
        return t

    # ------------------------------------------------------------------ cada noche
    def _al_dia(self, dia):
        if not self.activa():
            return
        p = self.p
        for ident, e in self.mias().items():
            for x in [x for x in e["encargos"] if x["hasta"] < p.dia]:
                e["encargos"].remove(x)
                self.cambiar_rep(e, -AJ("rep_caduca"))
                l = p.lug(x["lugar"])
                p.decir(AJ.frase("frases_caduca", lugar=p.nombre_lugar(l) if l is not None else tr("un sitio"), nombre=e["nombre"]))
            if p.sis.negocios_mas.emisoras():
                self.cambiar_rep(e, AJ("rep_emisora"))
            self._noche(ident, e)
            if AZAR.random() * 100 < AJ("encargo_pct") + AJ("encargo_rep_pct") * e["rep"] / 100.0:
                self.nuevo_encargo(ident)

    def _noche(self, ident, e):
        """Lo que deja tu gente, menos sus sueldos, y a veces un error que se paga."""
        p, f, n = self.p, self.ficha(ident), int(e["empleados"])
        if not n:
            return
        entra = int(n * D.num(f, "ingreso_empleado", 90) * (0.4 + e["rep"] / 100.0) - n * D.num(f, "sueldo", 60))
        if AZAR.random() * 100 < AJ("error_pct") * n:
            entra -= AJ.entero("error_coste")
            self.cambiar_rep(e, -AJ("rep_error"))
            p.decir(AJ.frase("frases_error", nombre=e["nombre"], euros=euros(AJ.entero("error_coste"))))
        if entra < 0 and p.j.banco + p.j.dinero < -entra:
            e["empleados"] -= 1
            return p.decir(AJ.frase("frases_sin_pagar", nombre=e["nombre"]))
        e["ganado"] += entra
        if entra < 0:
            p.hon_cobrar_de_cuentas(-entra)
            return p.decir(AJ.frase("frases_noche_mal", nombre=e["nombre"], euros=euros(-entra)))
        p.hon_ingresar(entra)
        p.decir(AJ.frase("frases_noche", nombre=e["nombre"], euros=euros(entra)))

    # ------------------------------------------------------------------ en el móvil
    def opciones_menu(self, refrescar):
        """Las empresas que tienes y las que puedes abrir."""
        if not self.activa():
            return []
        mias, ops = self.mias(), []
        for f in D.tabla("empresas_oficio"):
            if D.oficio(f["id"]) is None:
                continue
            if f["id"] in mias:
                e = mias[f["id"]]
                ops.append(Opcion(tr("{nombre}: nombre {r} de 100, {n} encargos pendientes").format(nombre=e["nombre"], r=int(e["rep"]), n=len(e["encargos"])), lambda k=f["id"]: self.menu(k),
                                  ayuda=tr("Tu empresa: los encargos, tu gente y las cuentas.")))
                continue
            falta = self.falta(f)
            ops.append(Opcion(tr("Abrir {nombre}: {euros}").format(nombre=f.get("nombre", ""), euros=euros(int(D.num(f, "licencia", 3000)))) + (". " + tr("Te falta {falta}").format(falta=falta) if falta else ""),
                              (lambda f=f: (self.abrir(f), refrescar())), callado=True, ayuda=str(f.get("desc", ""))))
        return ops

    def menu(self, ident):
        p = self.p

        def contratar():
            e = self.mias()[ident]
            if e["empleados"] >= int(D.num(self.ficha(ident), "empleados_max", 4)):
                p.app.son("error")
                return p.app.decir(tr("No cabe más gente en tu empresa."), True)
            e["empleados"] += 1
            p.app.decir(tr("Contratas a alguien más. Sois {n}, contigo.").format(n=e["empleados"] + 1), True)
            m.refrescar(False)

        def despedir():
            e = self.mias()[ident]
            e["empleados"] = max(0, e["empleados"] - 1)
            p.app.decir(tr("Despides a una persona. Sois {n}, contigo.").format(n=e["empleados"] + 1), True)
            m.refrescar(False)

        def traspasar():
            def si():
                p.app.cerrar(c)
                p.app.cerrar(m)
                self.cerrar(ident)
            c = Menu(p.app, tr("¿Traspasas la empresa?"), [Opcion(tr("Sí, traspasarla"), si, ayuda=tr("Cobras según el nombre que tenga. Su gente se va con ella.")), Opcion(tr("No"), lambda: p.app.cerrar(c))])
            p.app.abrir(c)

        def ops():
            e = self.mias().get(ident)
            if e is None:
                return []
            f = self.ficha(ident)
            lista = []
            for x in e["encargos"]:
                l = p.lug(x["lugar"])
                if l is not None:
                    lista.append(Opcion(tr("Encargo en {lugar}: {euros}, hasta el día {d}").format(lugar=p.nombre_lugar(l), euros=euros(x["paga"]), d=x["hasta"]), (lambda l=l: antiguo_dueno.ir_con_gps(p, l)),
                                        ayuda=tr("Intro lo marca en el GPS. Se hace allí, desde el menú del sitio.")))
            if not lista:
                lista.append(Opcion(tr("No hay encargos pendientes"), ayuda=tr("Llegan solos, más cuanto mejor es el nombre de tu empresa.")))
            lista += [Opcion(tr("Cómo va: {h} encargos bien hechos, {m} mal, {euros} ganados").format(h=e["hechos"], m=e["fallidos"], euros=euros(int(e["ganado"]))), ayuda=tr("Solo informa.")),
                      Opcion(tr("Contratar a alguien: {s} al día. Tienes a {n}").format(s=euros(int(D.num(f, "sueldo", 60))), n=e["empleados"]), contratar, callado=True,
                             ayuda=tr("Cada persona trae dinero cada noche, más cuanto mejor es el nombre de la empresa. Con poco nombre, puede costar más de lo que deja."))]
            if e["empleados"]:
                lista.append(Opcion(tr("Despedir a alguien"), despedir, callado=True, ayuda=tr("Un sueldo menos.")))
            lista.append(Opcion(tr("Traspasar la empresa"), traspasar, ayuda=tr("Te pregunta antes. Cobras según el nombre que tenga.")))
            return lista
        m = Menu(p.app, lambda: str((self.mias().get(ident) or {}).get("nombre", "")), ops)
        p.app.abrir(m)
        return m
