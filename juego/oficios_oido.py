"""Los oficios que se trabajan de oído: electricista, cerrajero, veterinario, operador de la centralita de emergencias y
locutor de radio. Cada uno se juega con lo que suena, no eligiendo respuestas:

- Electricista (oido_electricista.py): el circuito que suena mal, cortar la corriente, arreglarlo y dar la luz.
- Cerrajero (oido_cerrajero.py): los pines que hacen clic, y decidir a quién se le abre.
- Veterinario (oido_veterinario.py): auscultar, calmar al animal, el diagnóstico y la dosis.
- Centralita (oido_centralita.py): varias líneas, el sitio que se dice una vez y pocas unidades.
- Locutor (oido_locutor.py): entrar al acabar la canción, el nivel de la voz y los oyentes en directo.

Se empieza en el sitio de cada uno (el menú del lugar) o con un contrato fijo de la oficina de empleo, que cuenta estos
turnos con la clave «oido:<oficio>». Los títulos se sacan en la academia y Veterinaria, en la universidad. Sin título, donde
se admite, se trabaja de aprendiz. Con jornadas bien hechas se asciende, y la antigüedad sube la paga. Un accidente trae una
baja, y un error grave, una suspensión.

Lo aprendido sirve fuera: arreglar la luz de tus casas y negocios, cambiar la cerradura de tu casa, curar gratis a tus
animales o ganar seguidores. La empresa propia, en empresa_oficio.py. Subsistema p.sis.oficios_oido; lo que guarda, en
j.oficios_oido (estado_oficios_oido.py). Los datos, en oficios_oido.json (oido_datos.py)."""
from . import contenido, cruces, oido_datos as D
from .ajustes import quien_es
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .menus_honrado import _ir_a
from .oido_centralita import TurnoCentralita
from .oido_cerrajero import TurnoCerrajero
from .oido_electricista import TurnoElectricista
from .oido_locutor import TurnoLocutor
from .oido_veterinario import TurnoVeterinario
from .subsistemas import Subsistema, registrar

AJ = D.AJ
TURNOS = {"electricista": TurnoElectricista, "cerrajero": TurnoCerrajero, "veterinario": TurnoVeterinario,
          "centralita": TurnoCentralita, "locutor": TurnoLocutor}


def es_de_oido(empleo):
    """¿Este contrato fijo es de un oficio de estos?"""
    return any(str(c).startswith("oido:") for c in empleo.get("cuenta") or [])


@registrar
class OficiosOido(Subsistema):
    nombre = "oficios_oido"

    def activo(self):
        return bool(self.p.cfg["oficios_oido"]) and contenido.permite(self.p, "oficios_oido")

    def st(self):
        return self.j.oficios_oido

    def oficios(self):
        return [o for o in D.tabla("oficios_oido") if o["id"] in TURNOS]

    def nombre_de(self, o):
        return quien_es(str(o.get("nombre", o["id"])))

    def registro(self, ident):
        r = self.st().oficios.setdefault(ident, {})
        for k, v in (("jornadas", 0), ("bien", 0), ("categoria", 0), ("ultima", -1), ("desde", -1), ("nota", 0)):
            r.setdefault(k, v)
        return r

    # ------------------------------------------------------------------ títulos, categorías y antigüedad
    def titulado(self, ident):
        """¿Tienes un título de este oficio? Uno cualquiera de los suyos."""
        o = D.oficio(ident)
        return o is not None and bool(set(o.get("titulos") or []) & set(self.p.hon_titulos()))

    def categorias(self, o):
        return [c for c in o.get("categorias") or [] if isinstance(c, dict)] or [{"nombre": o.get("nombre", ""), "bien": 0}]

    def categoria_txt(self, o):
        cs = self.categorias(o)
        return quien_es(str(cs[min(len(cs) - 1, int(self.registro(o["id"])["categoria"]))].get("nombre", "")))

    def antiguedad_pct(self, ident):
        """Lo que sube la paga por los años en el oficio: un poco cada tantas jornadas, con tope."""
        return min(AJ("antiguedad_max_pct"), self.registro(ident)["jornadas"] // max(1, AJ.entero("antiguedad_cada")) * AJ("antiguedad_pct"))

    def paga(self, o, nota=100.0, parte=1.0):
        """Lo que se cobra por una jornada con esa nota; parte, los trabajos hechos de los que había."""
        r = self.registro(o["id"])
        f = AJ("paga_minima_pct") / 100.0 + (1 - AJ("paga_minima_pct") / 100.0) * max(0.0, min(100.0, nota)) / 100.0
        f *= 1 + AJ("categoria_pct") * r["categoria"] / 100.0 + self.antiguedad_pct(o["id"]) / 100.0
        if not self.titulado(o["id"]):
            f *= AJ("aprendiz_pct") / 100.0
        return int(D.num(o, "paga", 120) * f * parte * cruces.factor_paga(self.p))

    def motivo(self, o):
        """Lo que impide trabajar hoy de esto, o vacío."""
        p, st = self.p, self.st()
        if not o.get("aprendiz") and not self.titulado(o["id"]):
            return tr("te falta un título: {lista}").format(lista=self.titulos_txt(o))
        if st.baja > p.dia:
            return AJ.frase("frases_de_baja", dia=st.baja)
        if int(st.suspendido.get(o["id"], -1)) > p.dia:
            return AJ.frase("frases_suspendido", dia=st.suspendido[o["id"]])
        if o.get("limpio") and p.hon_graves():
            return tr("es un puesto de confianza y tienes antecedentes graves")
        if p.j.estrellas:
            return tr("la policía te busca")
        if self.registro(o["id"])["ultima"] == p.dia:
            return AJ.frase("frases_hoy_ya")
        return ""

    def titulos_txt(self, o):
        return tr(" o ").join(self.p.hon_titulo_nombre(t) for t in o.get("titulos") or [])

    # ------------------------------------------------------------------ los sitios
    def se_trabaja(self, o, l):
        return l.id in (o.get("lugares") or []) or l.tipo in (o.get("tipos") or [])

    def sitio(self, o):
        """El sitio más cercano de esta localidad donde se trabaja de eso, o None."""
        p = self.p
        x, y = p.pos()
        ls = [l for l in p.mundo.lugares.values() if self.se_trabaja(o, l)]
        return min(ls, key=lambda l: (l.x - x) ** 2 + (l.y - y) ** 2) if ls else None

    def opciones_lugar(self, l):
        """En el menú de un sitio: trabajar allí, cambiar la cerradura de tu casa y los encargos de tu empresa."""
        if l is None or not hasattr(l, "tipo") or not self.activo():
            return []
        ops = [self._opcion_trabajar(o, l) for o in self.oficios() if self.se_trabaja(o, l)]
        return ops + self._opcion_cerradura(l) + self.p.sis.empresa_oficio.opciones_lugar(l)

    def _opcion_trabajar(self, o, l):
        motivo = self.motivo(o)
        t = tr("Trabajar de {oficio}: unos {euros}").format(oficio=self.nombre_de(o), euros=euros(self.paga(o)))
        return Opcion(t + (". " + tr("Ahora no: {motivo}").format(motivo=motivo) if motivo else ""), lambda: self.jornada(o, l), callado=True, ayuda=quien_es(str(o.get("desc", ""))))

    # ------------------------------------------------------------------ la jornada
    def jornada(self, o, l=None, semilla=None):
        p = self.p
        motivo = self.motivo(o)
        if motivo:
            p.app.son("error")
            p.app.decir(tr("Ahora no: {motivo}").format(motivo=motivo), True)
            return None
        r = self.registro(o["id"])
        r["ultima"] = p.dia
        if r["desde"] < 0:
            r["desde"] = p.dia
        aprendiz = not self.titulado(o["id"])
        if aprendiz:
            p.app.decir(AJ.frase("frases_aprendiz"), True)
        t = TURNOS[o["id"]](p, o, lambda turno, motivo: self.cerrar_jornada(o, l, turno), semilla, dif="facil" if aprendiz else None)
        p.app.abrir(t)
        return t

    def cerrar_jornada(self, o, l, t):
        """Cobrar, apuntar el turno en el contrato, ascender y lo que traen los accidentes y los errores graves."""
        p = self.p
        r = self.registro(o["id"])
        if not t.notas:
            return p.app.decir(AJ.frase("frases_fin_nada"), True)
        p.pasar_horas(max(1, int(D.num(o, "horas", 6) * len(t.notas) / max(1, t.total))))
        nota = t.media()
        r["jornadas"] += 1
        r["nota"] = int(nota)
        n = max(0, self.paga(o, nota, len(t.notas) / max(1, t.total)) - t.gastos)
        if n:
            contenido.ingreso(p, "oficios", n)
            p.dar_dinero(n)
        texto = AJ.frase("frases_fin", oficio=self.nombre_de(o), bien=t.bien(), total=t.total, nota=int(nota), euros=euros(n))
        buena = nota >= AJ("bien_desde")
        if buena:
            r["bien"] += 1
            p.cambiar_animo(AJ("animo_bien"))
        p.cambiar_ciudadania(AJ("prestigio_bien") if buena else -AJ("prestigio_mal"))
        p.j.stats["jornadas_oficio"] = p.j.stats.get("jornadas_oficio", 0) + 1
        texto += self._ascenso(o, r) + self._seguidores(o, nota)
        p.app.decir(texto, True)
        self._turno_contrato(o, nota)
        self._lo_que_trae(o, t)
        return n

    def _ascenso(self, o, r):
        cs = self.categorias(o)
        sig = r["categoria"] + 1
        if sig >= len(cs) or r["bien"] < int(D.num(cs[sig], "bien", 6)):
            return ""
        pide = cs[sig].get("titulo") or ""
        falta = pide and pide not in self.p.hon_titulos()
        if falta or not self.titulado(o["id"]):
            return " " + AJ.frase("frases_falta_titulo", categoria=quien_es(str(cs[sig].get("nombre", ""))), titulo=self.p.hon_titulo_nombre(pide) if falta else self.titulos_txt(o))
        r["categoria"] = sig
        self.p.son("nivel", cat="interfaz")
        return " " + AJ.frase("frases_sube", categoria=self.categoria_txt(o))

    def _seguidores(self, o, nota):
        """El locutor gana público con cada programa bueno, y si la emisora es suya lo nota su nombre."""
        p = self.p
        if o["id"] != "locutor" or nota < AJ("bien_desde"):
            return ""
        for l in p.sis.negocios_mas.emisoras():
            e = p.hon_emp(l)
            e["rep"] = min(100.0, float(e["rep"]) + AJ("emisora_reputacion"))
        n = int(AJ("seguidores") * nota / 100.0 * (1 + self.registro("locutor")["categoria"]))
        if not n:
            return ""
        red = p.vp()["red"]
        red["seguidores"] = int(red["seguidores"]) + n
        return " " + AJ.frase("frases_seguidores", n=n)

    def _turno_contrato(self, o, nota):
        """El turno cuenta para el contrato fijo, y cómo ha ido, para la evaluación."""
        ct = self.j.contrato
        antes = len(ct.get("calidad") or []) if ct else 0
        self.p.hon_turno("oido:" + o["id"])
        if ct and len(ct.get("calidad") or []) > antes:
            ct["calidad"][-1] = max(0.0, min(100.0, (ct["calidad"][-1] + 2 * nota) / 3.0))

    def _lo_que_trae(self, o, t):
        """La baja tras varios accidentes y la suspensión tras varios errores graves."""
        p, st, f = self.p, self.st(), D.consecuencias(self.p)
        if not f:
            return
        mio = bool(self.j.contrato) and p.hon_cuenta_turno("oido:" + o["id"])
        if t.accidentes >= AJ.entero("baja_accidentes"):
            dias = max(1, int(round(AJ("baja_dias") * f)))
            st.baja = p.dia + dias
            n = AJ.entero("baja_paga") * dias
            p.dar_dinero(n)
            contenido.ingreso(p, "oficios", n)
            if mio:
                self.j.contrato["fin"] += dias               # los días de baja no cuentan para el cupo
            p.decir(AJ.frase("frases_baja", dia=st.baja, euros=euros(n)))
        if t.graves:
            p.cambiar_ciudadania(-AJ("grave_prestigio") * f * t.graves)
            p.cambiar_animo(-AJ("grave_animo") * f)
        if t.graves >= AJ.entero("graves_suspension"):
            st.suspendido[o["id"]] = p.dia + max(1, int(round(AJ("suspension_dias") * f)))
            if mio:
                self.j.contrato["avisos"] += 1
            p.decir(AJ.frase("frases_suspension", dia=st.suspendido[o["id"]]))

    # ------------------------------------------------------------------ lo aprendido, fuera del trabajo
    def _suelto(self, ident, al_acabar, **kw):
        """Un trabajo suelto, sin jornada: en tu casa, en tu negocio o para tu empresa."""
        t = TURNOS[ident](self.p, D.oficio(ident), lambda turno, motivo: al_acabar(turno), casos=1, **kw)
        return t

    def opciones_arreglo(self, averia, hecho):
        """La luz de una casa o un negocio tuyo, arreglada por ti: hecho() es lo que la da por arreglada."""
        if not self.activo() or D.oficio("electricista") is None or not self.titulado("electricista"):
            return []

        def fin(t):
            if t.notas and t.notas[0] >= AJ("bien_desde"):
                hecho()
                self.p.app.decir(AJ.frase("frases_arreglo_propio", averia=averia), True)

        return [Opcion(tr("Arreglarlo tú, que eres electricista: {averia}").format(averia=averia), lambda: self.p.app.abrir(self._suelto("electricista", fin)), callado=True,
                       ayuda=tr("Abres el cuadro y lo arreglas de oído. No te cuesta nada. Si sale mal, sigue averiado."))]

    def es_de_luz(self, averia):
        return averia in AJ.lista("averias_electricas_casa")

    def _opcion_cerradura(self, l):
        p = self.p
        if l.tipo != "casa" or l.id not in p.j.propiedades or D.oficio("cerrajero") is None or not self.titulado("cerrajero"):
            return []
        hasta = int(self.st().cerraduras.get(l.id, -1))

        def poner():
            if not p.pagar(AJ.entero("cerradura_precio")):
                return
            t = self._suelto("cerrajero", fin)
            t.solo_cerradura = True
            p.app.abrir(t)

        def fin(t):
            if t.notas and t.notas[0] >= AJ("bien_desde"):
                self.st().cerraduras[l.id] = p.dia + AJ.entero("cerradura_dias")
                p.app.decir(AJ.frase("frases_cerradura", casa=p.nombre_lugar(l)), True)
        return [Opcion(tr("Poner tú una cerradura nueva: {euros}").format(euros=euros(AJ.entero("cerradura_precio"))) + (". " + tr("La de ahora protege hasta el día {d}").format(d=hasta) if hasta >= p.dia else ""),
                       poner, callado=True, ayuda=tr("La montas y la pruebas de oído. Mientras es nueva, es más difícil que entren a robar en esta casa."))]

    def factor_robo(self, casa_id):
        """Por cuánto se multiplica la probabilidad de que entren a robar en una casa tuya."""
        if not self.activo() or int(self.st().cerraduras.get(casa_id, -1)) < self.p.dia:
            return 1.0
        return 1.0 - min(100.0, AJ("cerradura_robo_pct")) / 100.0

    def factor_ganzua(self):
        """Quien es cerrajero hace menos ruido con la ganzúa."""
        return 1.0 - min(100.0, AJ("ganzua_ruido_pct")) / 100.0 if self.activo() and self.titulado("cerrajero") else 1.0

    def cura_propia(self):
        """Quien es veterinario cura gratis a sus animales."""
        return self.activo() and self.titulado("veterinario")

    # ------------------------------------------------------------------ en el móvil
    def opciones_movil(self, Opcion_):
        if not self.activo() or not self.oficios():
            return []
        return [Opcion_(tr("Tus oficios de oído y tu empresa"), self.menu,
                        ayuda=tr("Electricista, cerrajero, veterinario, centralita y locutor: qué hace falta, dónde se trabaja, cómo te va y los encargos de tu propia empresa."))]

    def empleos_visibles(self, empleos):
        """Los contratos fijos de la oficina: sin los de estos oficios si están apagados, salvo el que ya tengas."""
        return [c for c in empleos if self.activo() or not es_de_oido(c) or c.get("id") == (self.j.contrato or {}).get("empleo")]

    def turno_txt(self, ident):
        o = D.oficio(ident)
        return tr("turnos de {oficio}").format(oficio=self.nombre_de(o)) if o is not None else ident

    def opciones_ir(self, ident):
        """En «Tu trabajo»: el GPS hasta donde se hace el turno de ese oficio."""
        o = D.oficio(ident)
        return [Opcion(tr("Ir a hacer un turno de {nombre}").format(nombre=self.nombre_de(o)), self.ir(o), ayuda=tr("Marca en el GPS el sitio más cercano donde se trabaja. Cada turno cuenta para tu contrato."))] if o is not None else []

    def ir(self, o):
        """Lo que hace la opción de ir: el GPS hasta el sitio de ese oficio en esta localidad."""
        p = self.p

        def f():
            l = self.sitio(o)
            if l is None:
                p.app.son("error")
                return p.app.decir(tr("En esta localidad no hay dónde trabajar de {oficio}.").format(oficio=self.nombre_de(o)), True)
            _ir_a(p, l, tr("Destino: {nombre}. Allí, en su menú, eliges trabajar de {oficio}.").format(nombre=l.nombre, oficio=self.nombre_de(o)))
        return f

    def ficha_txt(self, o):
        r = self.registro(o["id"])
        t = tr("{oficio}: {categoria}, {n} jornadas, {b} bien hechas").format(oficio=self.nombre_de(o).capitalize(), categoria=self.categoria_txt(o), n=r["jornadas"], b=r["bien"]) if r["jornadas"] else (
            tr("{oficio}: aún no has trabajado de esto").format(oficio=self.nombre_de(o).capitalize()))
        pct = int(self.antiguedad_pct(o["id"]))
        return t + (", " + tr("{n} por ciento más por antigüedad").format(n=pct) if pct else "")

    def menu(self):
        p = self.p

        def ops():
            return p.sis.empresa_oficio.opciones_menu(lambda: m.refrescar(False)) + [
                Opcion(self.ficha_txt(o) + (". " + tr("Ahora no: {motivo}").format(motivo=self.motivo(o)) if self.motivo(o) else ""), self.ir(o),
                       ayuda=quien_es(str(o.get("desc", ""))) + " " + tr("Títulos que valen: {lista}.").format(lista=self.titulos_txt(o)) + " " + tr("Intro te lleva con el GPS.")) for o in self.oficios()]
        m = Menu(p.app, tr("Tus oficios de oído"), ops)
        p.app.abrir(m)
        return m


def opciones(si_no, lista_p, D_):
    con = D_("oficios_oido", cuando=lambda c: bool(c["oficios_oido"]))
    return [
        si_no("oficios_oido", tr("Oficios que se trabajan de oído"),
              tr("Con sí, que es lo de serie, puedes ser electricista, cerrajero, veterinario, operador de la centralita de emergencias o locutor de radio. Se trabaja en su sitio o con un "
                 "contrato fijo, y cada uno se juega con lo que suena. Con no, no salen, ni sus contratos ni la empresa propia.")),
        lista_p("oido_dificultad", tr("Lo difíciles que son los oficios de oído"), {"facil": tr("fácil"), "normal": tr("normal"), "dificil": tr("difícil")},
                tr("Con normal, que es lo de serie, {n} trabajos por jornada. Con fácil, {f}, con más tiempo, más pistas y sin errores mortales. Con difícil, {d}, con menos tiempo y más "
                   "circuitos, pines y llamadas.").format(n=AJ.entero("casos_normal"), f=AJ.entero("casos_facil"), d=AJ.entero("casos_dificil")), depende=con),
        lista_p("oido_reloj", tr("El reloj de los oficios de oído"), {"con_tiempo": tr("con tiempo"), "mucho": tr("con el doble de tiempo"), "sin_prisa": tr("sin prisas")},
                tr("Con tiempo, que es lo de serie, cada trabajo tiene su plazo. Con el doble de tiempo, el doble. Sin prisas no hay plazos y las llamadas de la centralita entran de una en una. "
                   "Se cobra igual. El tiempo de más de Accesibilidad se suma a esto."), depende=con),
        lista_p("oido_palabras", tr("Decir con palabras lo que suena en los oficios"), {"tecla": tr("al pulsar H"), "siempre": tr("siempre")},
                tr("Con al pulsar H, que es lo de serie, trabajas de oído y la tecla H te dice con palabras lo que suena, a cambio de un poco de nota. Con siempre, se dice solo cada vez y no "
                   "resta nada."), depende=con),
        lista_p("oido_consecuencias", tr("Accidentes y errores en los oficios de oído"), {"no": tr("sin consecuencias"), "suaves": tr("suaves"), "normales": tr("normales")},
                tr("Con normales, que es lo de serie, un calambrazo o un mordisco quitan salud y dos seguidos traen una baja; un error grave quita prestigio, y dos, una suspensión. Con suaves, "
                   "la mitad. Sin consecuencias, solo baja la nota."), depende=con),
        si_no("oido_empresa", tr("Tu propia empresa de un oficio"),
              tr("Con sí, que es lo de serie, con el título y experiencia puedes montar tu empresa de electricidad, de cerrajería o tu consulta veterinaria: encargos por la ciudad, gente a tu "
                 "cargo y un nombre que cuidar. Con no, no sale. Solo sin conexión."), depende=con),
    ]
