"""La cuenta de cada negocio tuyo: de dónde sale lo que da cada medianoche.

Aquí se hace la cuenta, una sola vez, y de ella salen la cifra que se cobra (noche), la que dicen los menús (neto, que usa
honrado.ingreso_negocio) y su explicación (lineas): lo que da de base, con las salas, el permiso y las averías si lo has
construido tú; las mejoras, los empleados, el nombre, los precios y el horario; los sueldos; y lo de hoy: la gente por la
calle, el barrio, la plantilla que falta, el género que se acabó, las averías, las reseñas y las ampliaciones.

En el menú de cada negocio, en el de un local tomado que llevas tú y al llamar a su encargado: «De dónde sale lo que da».
La opción «La cuenta de tus negocios» (cuenta_negocios) decide si además se explica a medianoche cuando uno da mucho menos
de lo suyo. Si uno no da nada, se dice siempre por qué. Subsistema p.sis.cuenta_negocio; la última noche, en
j.cuenta_negocio; los números y las frases, en negocios_ampliar.json (ajuste_cuenta_negocio).
"""
from . import constructor, honrado, locales, rehabilitacion
from . import conservacion_urbana as CU, direccion_negocios as DN, comercio_catalogo
from . import talleres as T
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("ajuste_cuenta_negocio", {"aviso_pct": 50}, {
    "frases_nada": [tr("{local} no ha dado nada esta noche. {motivo}")],
    "frases_poco": [tr("{local} ha dado {euros}, bastante menos de lo suyo. Lo que más le ha quitado: {motivo}.")],
}, cero=("aviso_pct",))

# Cómo se dice cada cosa que sube o baja lo que da un negocio
TEXTOS = {
    "nivel": tr("las mejoras del negocio"), "empleados": tr("el trabajo de tus empleados"), "nombre": tr("su nombre entre la clientela"), "precios": tr("los precios"),
    "horario": tr("el horario ampliado"), "dano": tr("los destrozos sin arreglar"), "abandono": tr("que nadie pasa por allí"), "sueldos": tr("los sueldos de la gente contratada"),
    "calle": tr("la gente que hay hoy por la calle"), "especialidad": tr("la especialidad"), "barrio": tr("cómo está el barrio"), "faltan": tr("la gente que hoy ha faltado"),
    "plantilla": tr("la gente de la Oficina de Empleo"), "averia_local": tr("la avería del local, sin arreglar"), "cierre": tr("las horas que ha estado cerrado por orden tuya"),
    "ventas": tr("los clientes que se van sin lo suyo por falta de género"), "gente": tr("la clientela atendida hoy, frente a un día corriente"),
    "averia": tr("la avería que dejaste para otro día"), "incendio": tr("el incendio de hoy"), "rival": tr("el rival que ha abierto cerca"),
    "nota": tr("las reseñas, la limpieza y lo que pasa en la ciudad"), "estilo": tr("tu estilo de juego"), "cocina": tr("la carta y la calidad de lo que sirves"), "propio": tr("el programa, la flota y la publicidad"),
    "ampliaciones": tr("las ampliaciones"), "gastos_ampliar": tr("el mantenimiento y el ahorro de las ampliaciones"),
}


@registrar
class CuentaNegocio(Subsistema):
    nombre = "cuenta_negocio"

    # ------------------------------------------------------------------ la cuenta
    def _tomado(self, l):
        e = (self.j.locales or {}).get(l.id)
        return e if l.id not in self.j.propiedades and isinstance(e, dict) and e.get("modo") == "propio" else None

    def base(self, l):
        """Lo que da de base: lo de sus datos. Precintado, nada."""
        if comercio_catalogo.gestionado(self.p, l) or not CU.abierto(self.p, CU.edif(l.id)):
            return 0
        if self._tomado(l):
            return locales.base(self.p, l)
        return 0 if self.p.sis.licitaciones.precintado(l) else int(rehabilitacion.dato_negocio(self.p, l, "ingresos", 0))

    def factores(self, l):
        """[(clave, lo que multiplica)] de lo que depende de ti: mejoras, empleados, nombre, precios y horario."""
        p = self.p
        e = self._tomado(l)
        if e:
            DN.aplicar(p, e, True)
            return locales.factores_ingreso(p, e)
        if not p.en_servidor and l.id not in self.j.empresa and l.id in self.j.propiedades and p.truco("negocios_preferidos"):
            p.hon_emp(l)
        if p.en_servidor or l.id not in self.j.empresa:
            return []
        A, e = honrado.AJ, p.hon_emp(l)
        m = p.hon_mejora(int(e["nivel"]))
        partes = [("nivel", 1.0 + (honrado._n(m, "ingresos") if m else 0.0) / 100.0), ("empleados", 1.0 + e["emp"] * A("empleado_rinde") / 100.0),
                  ("nombre", p.hon_rep_factor(e)),
                  ("precios", 1.0 + {"bajos": -A("precios_bajos_ingreso"), "altos": A("precios_altos_ingreso")}.get(e["precios"], 0.0) / 100.0)]
        if e["horario"] == "ampliado" and DN.ampliar(e):
            partes.append(("horario", 1.0 + A("horario_ingreso") / 100.0))
        if e.get("dano", 0) > 0:
            partes.append(("dano", 1.0 - A("extorsion_dano") / 100.0))
        return partes

    def sueldos(self, l, base=None):
        p, base = self.p, self.base(l) if base is None else base
        e = self._tomado(l)
        if e:
            return locales.sueldos(p, l, e)
        if p.en_servidor or l.id not in self.j.empresa:
            return 0
        A, e = honrado.AJ, p.hon_emp(l)
        n = int(e["emp"] * base * A("empleado_sueldo") / 100.0)
        return n + (int(base * A("encargado_sueldo") / 100.0) if e.get("encargado") else 0)

    def neto(self, l):
        """(lo que da al día con sus sueldos pagados, los sueldos)."""
        base = self.base(l)
        bruto = base
        for _, f in self.factores(l):
            bruto *= f
        sueldos = self.sueldos(l, base)
        return max(0, int(bruto) - sueldos), sueldos

    def factores_hoy(self, l):
        """[(clave, lo que multiplica)] de lo que ha pasado hoy, en el orden en que se aplica."""
        s = self.p.sis
        partes = []
        if not self._tomado(l):
            partes += [("calle", s.apagones.factor_negocio(l))] + s.negocios.partes(l) + [("averia_local", s.desgaste.factor_negocio(l))]
        partes += s.clientela.partes(l)
        if not self._tomado(l):
            partes.append(("propio", s.negocios_mas.factor(l)))
        return partes + [("ampliaciones", s.ampliaciones.factor(l))]

    def hoy(self, l):
        """Lo que daría esta medianoche si el día acabara ahora."""
        n = self.neto(l)[0]
        f = 1.0
        for _, x in self.factores_hoy(l):
            f *= x
        return self._con_gastos(l, int(n * max(0.0, f)))

    def _con_gastos(self, l, n):
        return max(0, n + self.p.sis.ampliaciones.neto(l)) if self.base(l) > 0 else 0

    def noche(self, l):
        """A medianoche: lo que da el negocio, con los encargos que hayan traído sus ampliaciones. Apunta la cuenta y, si es para
        contarlo, dice por qué ha dado poco o nada."""
        n = self.hoy(l)
        if self.p.en_servidor:
            return n
        lineas = self.lineas(l)
        extra, texto = self.p.sis.ampliaciones.encargo(l) if n > 0 else (0, "")
        if extra:
            n += extra
            lineas[-1:] = [tr("Por un encargo, {euros} más").format(euros=euros(extra)), tr("En total: {euros}").format(euros=euros(n))]
            self.p.decir(texto)
        antes = self.j.cuenta_negocio.anoche.get(l.id) or {}
        self.j.cuenta_negocio.anoche = {k: v for k, v in self.j.cuenta_negocio.anoche.items() if k in self.j.propiedades or k in self.j.locales}
        self.j.cuenta_negocio.anoche[l.id] = {"dia": int(self.p.dia), "total": n, "lineas": lineas}
        self._contar(l, n, repetido=antes.get("total") == 0)
        return n

    def _contar(self, l, n, repetido=False):
        p = self.p
        if n <= 0:
            if not repetido:                                     # la primera noche; las siguientes, lo mismo está en su menú
                p.decir(AJ.frase("frases_nada", local=l.nombre, motivo=self.por_que_nada(l)))
        elif p.cfg["cuenta_negocios"] == "noche" and n < self.neto(l)[0] * AJ("aviso_pct") / 100.0:
            quita = min(self._pasos(l), key=lambda x: x[1], default=None)
            if quita and quita[1] < 0:
                p.decir(AJ.frase("frases_poco", local=l.nombre, euros=euros(n), motivo=TEXTOS.get(quita[0], quita[0])))

    # ------------------------------------------------------------------ la explicación
    def _pasos(self, l):
        """[(clave, euros que suma o quita)], en orden, desde lo que da de base."""
        v = float(self.base(l))
        out = []
        for k, f in self.factores(l):
            out.append((k, v * f - v))
            v *= f
        s = self.sueldos(l)
        out.append(("sueldos", -float(min(s, v))))
        v = max(0.0, v - s)
        for k, f in self.factores_hoy(l):
            out.append((k, v * f - v))
            v *= f
        out.append(("gastos_ampliar", float(self.p.sis.ampliaciones.neto(l))))
        return out

    def _obra(self, l):
        """Si lo has construido tú: de qué sale la base, y lo que le quitan el permiso y las averías."""
        p = self.p
        pr = constructor.proyecto(p, l.d.get("constructor")) if constructor.es_edificio(l) and not p.en_servidor else None
        h = (pr or {}).get("hecho")
        if not h:
            return []
        rinden = {}
        for x in constructor.habitaciones(h.get("plano") or {"plantas": []}):
            if float(x["est"].get("rinde") or 0) > 0:
                nombre = str(x["est"].get("nombre", "?"))
                rinden[nombre] = rinden.get(nombre, 0) + 1
        out = [tr("Lo que da dinero en este edificio: {lista}. Cuantas más casillas, más da").format(lista=", ".join(f"{n}: {k}" for n, k in rinden.items())) if rinden
               else tr("Este edificio no tiene ninguna sala que dé dinero: añádela con una reforma")]
        if not h.get("uso_ok"):
            out.append(tr("No tiene permiso de uso: se queda en el {n} por ciento. Se pide en la oficina de urbanismo").format(n=constructor.AJ.entero("sin_certificado_ingresos_pct")))
        if h.get("averias"):
            out.append(tr("Averías de la obra sin arreglar: {n}, y cada una quita un {pct} por ciento").format(n=len(h["averias"]), pct=constructor.AJ.entero("averia_ingresos_pct")))
        return out

    def por_que_nada(self, l):
        """El motivo principal de que un negocio no dé nada."""
        dias = self.p.sis.licitaciones.precintado(l) if not self._tomado(l) else 0
        if dias:
            return tr("Está precintado hasta el día {d}.").format(d=dias)
        if self.base(l) <= 0:
            return ". ".join(self._obra(l) or [tr("De base no da nada: sus datos no dicen cuánto gana")]) + "."
        pasos = sorted(self._pasos(l), key=lambda x: x[1])
        return tr("Lo que más le quita: {lista}.").format(lista=tr(" y ").join(TEXTOS.get(k, k) for k, v in pasos[:2] if v < -0.5) or tr("todo un poco"))

    def lineas(self, l):
        """La cuenta entera, una frase por cosa: la base, lo que sube, lo que baja y el total."""
        out = [tr("De base: {euros} al día").format(euros=euros(self.base(l)))] + self._obra(l)
        for k, v in self._pasos(l):
            n = int(round(v))
            if n:
                out.append((tr("Por {que}, {euros} más") if n > 0 else tr("Por {que}, {euros} menos")).format(que=TEXTOS.get(k, k), euros=euros(abs(n))))
        if not self.p.en_servidor and T.es_mio(self.p, l) and int(self.p.tal_mio(l).get("mecanicos", 0)) > 0:
            out.append(tr("Aparte, tus mecánicos dejan lo suyo en el banco cada noche"))
        total = self.hoy(l)
        if total <= 0:
            out.append(self.por_que_nada(l).rstrip("."))
        return out + [tr("En total: {euros}").format(euros=euros(total))]

    # ------------------------------------------------------------------ el menú
    def opciones_negocio(self, l):
        p = self.p
        if p.en_servidor or p.cfg["cuenta_negocios"] == "no":
            return []
        return [Opcion(lambda: tr("De dónde sale lo que da: si el día acabara ahora, {euros}").format(euros=euros(self.hoy(l))), lambda: self.menu(l),
                       ayuda=tr("La cuenta entera, línea a línea: lo que da de base, lo que lo sube y lo que lo baja hoy. También la de anoche."))]

    def menu(self, l):
        app = self.p.app

        def filas(lineas):
            return [Opcion(t, lambda t=t: app.decir(t, True), ayuda=tr("Intro lo vuelve a leer.")) for t in lineas]

        def ops():
            out = filas(self.lineas(l))
            a = self.j.cuenta_negocio.anoche.get(l.id)
            if a:
                out.append(Opcion(tr("La cuenta de anoche: {euros}").format(euros=euros(int(a.get("total", 0)))),
                                  lambda: app.abrir(Menu(app, tr("Lo que dio anoche {local}").format(local=l.nombre), filas(a.get("lineas") or []))),
                                  ayuda=tr("Lo mismo, con lo que pasó de verdad hasta la última medianoche.")))
            return out
        app.abrir(Menu(app, tr("De dónde sale lo que da {local}").format(local=l.nombre), ops))


def opciones(si_no, lista_p, D):
    """La opción, en Vida, reputación y consecuencias (opciones_mas.py)."""
    return [lista_p("cuenta_negocios", tr("La cuenta de tus negocios"),
                    {"noche": tr("en su menú, y avisa si uno da mucho menos"), "menu": tr("solo en su menú"), "no": tr("no")},
                    tr("En el menú de cada negocio tuyo, De dónde sale lo que da explica la cifra línea a línea: la base, las mejoras, los sueldos, el género, la clientela, "
                       "las averías y los permisos. Con lo de serie, además, a medianoche te dice lo que más le ha quitado a un negocio que ha dado mucho menos de lo suyo. "
                       "Con no, no sale la explicación; si un negocio no da nada, se dice siempre por qué. Cámbialo con las flechas izquierda y derecha."))]
