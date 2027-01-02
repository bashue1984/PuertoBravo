"""Las vacaciones pagadas de tu contrato fijo.

Cada periodo que cumples en la empresa te da días de vacaciones, más cuantos más periodos llevas, hasta un tope. Los pides a tu
jefe desde el móvil o en la oficina de empleo (Tu trabajo, Vacaciones): un día, unos días sueltos o una semana, y cuándo empiezan.

- Cada día de vacaciones cubre su parte de los turnos del periodo: no faltas y cobras la nómina. Un periodo entero fuera se
  evalúa como correcto. Si ese día trabajas igualmente, no gastas vacaciones: el día vuelve a tu cuenta.
- En la temporada alta de tu empresa (temporada_alta, en los datos) el jefe puede decir que no; también si llevas avisos. Cuentan
  su carácter, tus evaluaciones buenas y estar en el sindicato. Te propone otras fechas, y se puede insistir una vez.
- Muchos periodos seguidos sin un día de descanso cansan: los turnos salen peor, hasta que paras.
- Si dejas el puesto o te despiden, te pagan los días que te quedaban.

Un viaje (viaje_familia.py) pregunta aquí si tienes esos días libres. La opción «vacaciones_trabajo» lo hace generoso o
estricto, o lo apaga. En un servidor en línea la nómina la paga él contando turnos, así que no hay vacaciones y se dice.
Subsistema p.sis.vacaciones; el estado, en j.vacaciones."""
import random

from . import ocio
from . import trabajos_mundo as TM
from .ajustes import Ajustes, quien_es
from .encuentros import dia_semana
from .estado_cursos_vacaciones import EstadoVacaciones
from .formato import euros
from .honrado import AJ as HON
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("vacaciones_trabajo", {
    "dias_periodo": 1, "antiguedad_cada": 4, "antiguedad_suma": 0.5, "dias_periodo_tope": 2, "saldo_tope": 14,
    "generosas_pct": 200, "estrictas_pct": 50, "negar_alta_pct": 60, "negar_avisos_pct": 20, "negar_exigente": 15, "negar_paciente": 20,
    "negar_merito": 8, "negar_sindicato": 15, "negar_cortas_pct": 50, "insistir_pct": 35, "insistir_merito": 12, "insistir_animo": 3,
    "animo_dia": 4, "nota_periodo_fuera": 40, "cansancio_periodos": 6, "cansancio_calidad": 4, "cansancio_tope": 16, "cansancio_animo": 4,
    "finiquito_pct": 100, "buscar_dias": 35,
}, {
    "temporada_alta": ["hosteleria|verano", "comercio|invierno", "campo|otoño", "naviera|verano", "museos|primavera", "emergencias|verano", "transporte|verano"],
    "frases_si": [tr("{jefe} mira el calendario y asiente: «Sin problema. Descansa»."),
                  tr("«Te lo has ganado», dice {jefe}. Apunta tus días en el cuadrante."),
                  tr("{jefe} consulta los turnos, tacha tu nombre esos días y te desea buen descanso.")],
    "frases_no_alta": [tr("{jefe} resopla: «¿Ahora? Es cuando más gente hace falta. Imposible»."),
                       tr("«En plena temporada, no puedo prescindir de nadie», dice {jefe}."),
                       tr("{jefe} te enseña el cuadrante lleno: «Mira cómo estamos. En estas fechas, no».")],
    "frases_no_avisos": [tr("{jefe} levanta una ceja: «Con los avisos que llevas, primero cumple y luego hablamos»."),
                         tr("«¿Vacaciones? Antes quiero verte venir a trabajar», dice {jefe}.")],
    "frases_otra": [tr("Te ofrece otras fechas: {cuando}.")],
    "frases_insistir_si": [tr("Insistes, le recuerdas lo que has trabajado, y {jefe} cede: «Está bien. Pero déjalo todo hecho»."),
                           tr("{jefe} suspira: «De acuerdo, ya nos apañaremos. Me debes una».")],
    "frases_insistir_no": [tr("{jefe} corta la conversación: «He dicho que no». Sales con mal cuerpo."),
                           tr("«No me lo pidas otra vez», dice {jefe}, y vuelve a sus papeles.")],
    "frases_empiezan": [tr("Hoy empiezan tus vacaciones: vuelves al trabajo {vuelta}. Disfruta."),
                        tr("Ni despertador ni jefe: estás de vacaciones hasta {ultimo}.")],
    "frases_acaban": [tr("Hoy es tu último día de vacaciones: mañana vuelves al trabajo."),
                      tr("Se acaban las vacaciones. Mañana, otra vez al trabajo.")],
    "frases_devuelto": [tr("Ayer trabajaste estando de vacaciones: ese día vuelve a tu cuenta.")],
    "frases_gana": [tr("Te quedan {dias} de vacaciones.")],
    "frases_cansancio": [tr("Llevas {n} periodos sin parar y se nota: te cuesta concentrarte en el trabajo. Pide unos días de vacaciones."),
                         tr("{n} periodos seguidos sin un descanso. Los turnos te salen peor: a tu cuerpo le hacen falta vacaciones.")],
    "frases_finiquito": [tr("La empresa te paga {dias} de vacaciones que te quedaban: {euros}.")],
}, cero=("antiguedad_suma", "negar_alta_pct", "negar_avisos_pct", "negar_exigente", "negar_paciente", "negar_merito", "negar_sindicato", "insistir_pct",
         "insistir_merito", "insistir_animo", "animo_dia", "cansancio_calidad", "cansancio_animo", "finiquito_pct", "negar_cortas_pct"))


def opciones(si_no, lista_p, D):
    return [lista_p("vacaciones_trabajo", tr("Vacaciones pagadas en tu empleo fijo"),
                    {"normal": tr("normales"), "generosas": tr("generosas"), "estrictas": tr("estrictas"), "no": tr("no")},
                    tr("Con contrato fijo, cada periodo te da días de vacaciones pagadas, más cuanta más antigüedad tienes. Se piden desde el móvil, en Tu trabajo, o en la "
                       "oficina de empleo. Esos días no tienes que cubrir turnos y cobras igual. En temporada alta el jefe puede negarse, y trabajar muchos periodos sin "
                       "descansar hace que los turnos salgan peor. Con generosas ganas el doble de días, el jefe no se niega y no te cansas. Con estrictas ganas la mitad y en temporada "
                       "alta siempre es que no. Con no, no hay vacaciones ni cansancio. En un servidor en línea no están: la nómina la paga él contando turnos."))]


def dias_txt(n):
    n = int(n)
    return tr("1 día") if n == 1 else tr("{n} días").format(n=n)


def _num(v, serie=0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float(serie)


@registrar
class Vacaciones(Subsistema):
    nombre = "vacaciones"

    def __init__(self, p):
        super().__init__(p)
        self.azar = random.Random()
        self._decir_luego = []                                   # lo que se dice después de la escena que lo ha causado

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)
        eventos.escuchar("tiempo", self._al_tiempo)

    # ------------------------------------------------------------------ cuándo vale
    @property
    def st(self):
        return self.j.vacaciones

    def modo(self):
        return self.p.cfg["vacaciones_trabajo"]

    def activa(self):
        return self.modo() != "no" and not self.p.en_servidor

    def contrato(self):
        """Tu contrato, con sus vacaciones al día, o None si no tienes o la opción está apagada."""
        ct = self.j.contrato
        if not ct or not self.activa() or not self.p.hon_empleo():
            return None
        self._al_corriente(ct)
        return ct

    def _al_corriente(self, ct):
        """Un contrato nuevo empieza sin días; el de una partida de antes, con los que ya se habría ganado."""
        st, clave = self.st, f"{ct.get('empleo')}:{ct.get('desde')}"
        if st.contrato != clave:
            st.contrato, st.plan, st.negado = clave, {}, {}
            st.periodo = st.seguidos = 0
            st.turnos = int(ct.get("turnos", 0))
            st.visto = self.p.dia - 1
            st.saldo = min(AJ("saldo_tope") / 2.0, int(ct.get("periodos", 0)) * self._por_periodo(0))

    def _por_periodo(self, periodos):
        """Los días que da un periodo cumplido, con la antigüedad que llevas."""
        n = min(AJ("dias_periodo_tope"), AJ("dias_periodo") + (int(periodos) // max(1, AJ.entero("antiguedad_cada"))) * AJ("antiguedad_suma"))
        return n * {"generosas": AJ("generosas_pct"), "estrictas": AJ("estrictas_pct")}.get(self.modo(), 100) / 100.0

    def saldo(self):
        return int(self.st.saldo + 1e-6) if self.contrato() else 0

    def de_vacaciones(self, dia=None):
        """¿Ese día (hoy, sin decirlo) lo tienes concedido?"""
        plan, dia = self.st.plan, self.p.dia if dia is None else dia
        return bool(plan and self.contrato() and plan["ini"] <= dia <= plan["fin"])

    # ------------------------------------------------------------------ cada día
    def _al_dia(self, dia=None):
        ct = self.contrato()
        if not ct:
            return
        self._cerrar(ct)
        p, plan = self.p, self.st.plan
        if not plan:
            return
        if p.dia == plan["ini"]:
            p.son("fp_fuera", cat="interfaz", vol=0.5)
            self._avisar(AJ.frase("frases_empiezan", vuelta=self.fechas_txt(plan["fin"] + 1, 1), ultimo=self.fechas_txt(plan["fin"], 1)))
        elif p.dia == plan["fin"]:
            self._avisar(AJ.frase("frases_acaban"))

    def _al_tiempo(self, minutos=0, dt=0):
        if self._decir_luego:
            for t in self._decir_luego:
                self.p.decir(t)
            self._decir_luego = []

    def _avisar(self, t):
        t = quien_es(t)
        self.p.sis.movil.notificar(t)
        self.p.decir(t)

    def _cerrar(self, ct):
        """Mira los días que han pasado: los de vacaciones cubren turnos, y los que has trabajado vuelven a tu cuenta."""
        st, p = self.st, self.p
        for dia in range(max(int(st.visto) + 1, p.dia - 60), p.dia):
            plan = st.plan
            hechos = int(ct.get("turnos", 0))
            if plan and plan["ini"] <= dia <= plan["fin"]:
                if hechos > int(st.turnos):
                    st.saldo += 1
                    self._decir_luego.append(quien_es(AJ.frase("frases_devuelto")))
                else:
                    st.periodo += 1
                    self.j.stats["dias_vacaciones"] = self.j.stats.get("dias_vacaciones", 0) + 1
                    p.cambiar_animo(AJ("animo_dia"))
            st.turnos = hechos
            if plan and dia >= plan["fin"]:
                st.plan = {}
        st.visto = max(int(st.visto), p.dia - 1)

    # ------------------------------------------------------------------ la evaluación (honrado._hon_dia_contrato)
    def _cupo(self, cupo, dias):
        """Los turnos que te tocan, quitando los que cubren esos días de vacaciones."""
        return max(0, int(round(cupo * (1.0 - min(1.0, dias / max(1.0, HON("periodo_dias")))) + 1e-6)))

    def faltan(self, ct, cupo):
        """Los turnos que te faltan este periodo, contando las vacaciones pasadas y las ya concedidas."""
        if not self.contrato():
            return cupo - ct["turnos"]
        self._cerrar(ct)
        plan = self.st.plan
        luego = max(0, min(plan["fin"], ct["fin"] - 1) - max(plan["ini"], self.p.dia) + 1) if plan else 0
        return self._cupo(cupo, self.st.periodo + luego) - ct["turnos"]

    def evaluar(self, ct, cupo):
        """(cumplimiento de 0 a 1, calidad de 0 a 100) del periodo que acaba. Y los días que te da haberlo cumplido."""
        calidad = sum(ct["calidad"]) / len(ct["calidad"]) if ct["calidad"] else 0.0
        if not self.contrato():
            return min(1.0, ct["turnos"] / cupo), calidad
        self._cerrar(ct)
        st = self.st
        toca = self._cupo(cupo, st.periodo)
        cumplimiento = min(1.0, ct["turnos"] / toca) if toca else 1.0
        if not toca and not ct["calidad"]:
            calidad = AJ("nota_periodo_fuera")
        if st.periodo:
            st.seguidos = 0
        elif ct["turnos"]:
            st.seguidos += 1
            pasa = st.seguidos - AJ.entero("cansancio_periodos")
            if pasa >= 0 and self.modo() != "generosas" and AJ("cansancio_calidad"):
                calidad = max(0.0, calidad - min(AJ("cansancio_tope"), (pasa + 1) * AJ("cansancio_calidad")))
                self.p.cambiar_animo(-AJ("cansancio_animo"))
                self._decir_luego.append(quien_es(AJ.frase("frases_cansancio", n=st.seguidos)))
        antes = int(st.saldo)
        if cumplimiento >= 0.5:
            st.saldo = max(st.saldo, min(AJ("saldo_tope"), st.saldo + self._por_periodo(ct["periodos"])))
        if int(st.saldo) > antes:
            self._decir_luego.append(AJ.frase("frases_gana", dias=dias_txt(st.saldo)))
        st.periodo = st.turnos = 0
        return cumplimiento, calidad

    def descansar(self):
        """Un viaje sin vacaciones pedidas también te quita el cansancio."""
        self.st.seguidos = 0

    def dejar_contrato(self, ct):
        """Se acaba el contrato, por lo que sea: te pagan los días que te quedaban."""
        p = self.p
        c, puesto = p.hon_empleo(), p.hon_puesto()
        vale = bool(self.contrato()) and bool(c and puesto)
        if vale:
            self._cerrar(ct)
            plan = self.st.plan
            dias = int(self.st.saldo + 1e-6) + (max(0, plan["fin"] - max(plan["ini"], p.dia) + 1) if plan else 0)
        self.j.contrato = {}
        self.j.vacaciones = EstadoVacaciones()
        if vale and dias > 0 and AJ("finiquito_pct"):
            n = int(p.hon_sueldo_puesto(c, puesto) / max(1.0, HON("periodo_dias")) * dias * AJ("finiquito_pct") / 100.0)
            if n > 0:
                p.hon_ingresar(n)
                self._decir_luego.append(AJ.frase("frases_finiquito", dias=dias_txt(dias), euros=euros(n)))

    # ------------------------------------------------------------------ pedirlas
    def en_alta(self, ini, dias):
        """¿Cae algún día en la temporada alta de tu empresa?"""
        empleo = str(self.j.contrato.get("empleo"))
        altas = {est.strip() for e, _, est in (x.partition("|") for x in AJ.lista("temporada_alta")) if e.strip() == empleo}
        return any(ocio.estacion(self.p, d)[0] in altas for d in range(ini, ini + dias))

    def alta_txt(self):
        empleo = str(self.j.contrato.get("empleo"))
        return tr(" y ").join(TM.en_estacion(est.strip()) for e, _, est in (x.partition("|") for x in AJ.lista("temporada_alta")) if e.strip() == empleo)

    def _sindicato(self):
        return bool(self.p.sis.mundo_vida.si("sociedad") and self.j.mundo_vida.sindicato)

    def prob_no(self, ini, dias):
        """(probabilidad de que el jefe se niegue, por qué: «alta», «avisos» o vacío)."""
        ct = self.j.contrato
        alta, avisos = self.en_alta(ini, dias), int(ct.get("avisos", 0))
        if self.modo() == "generosas":
            return 0.0, ""
        if self.modo() == "estrictas" and alta:
            return 100.0, "alta"
        n = (AJ("negar_alta_pct") if alta else 0.0) + avisos * AJ("negar_avisos_pct")
        if n <= 0:
            return 0.0, ""
        caracter = str(ct.get("caracter", ""))
        n += AJ("negar_exigente") if caracter.startswith("exigente") else -AJ("negar_paciente") if caracter.startswith("paciente") else 0
        n -= int(ct.get("meritos", 0)) * AJ("negar_merito") + (AJ("negar_sindicato") if self._sindicato() else 0)
        if dias <= 2:
            n *= AJ("negar_cortas_pct") / 100.0
        return max(0.0, min(95.0, n)), "alta" if alta else "avisos"

    def motivo(self, dias=1):
        """Por qué no puedes pedirlas ahora, o vacío."""
        if self.p.en_servidor:
            return tr("En un servidor en línea no hay vacaciones: la nómina la paga el servidor, contando tus turnos.")
        if not self.contrato():
            return tr("No tienes un contrato fijo del que pedir vacaciones.")
        if self.st.plan:
            return tr("Ya tienes vacaciones concedidas. Cuando pasen, o si las anulas, puedes pedir otras.")
        if self.saldo() < dias:
            return tr("No tienes tantos días: te quedan {dias}.").format(dias=dias_txt(self.saldo()))
        if self.st.negado.get("dia") == self.p.dia:
            return tr("Tu jefe ya te ha contestado hoy. Vuelve a preguntarle mañana.")
        return ""

    def conceder(self, ini, dias):
        self.st.saldo -= dias
        self.st.plan = {"ini": int(ini), "fin": int(ini) + int(dias) - 1}
        self.st.negado = {}

    def otra_fecha(self, dias):
        """La primera fecha, desde mañana, en la que no es temporada alta, o None."""
        manana = self.p.dia + 1
        return next((d for d in range(manana, manana + AJ.entero("buscar_dias")) if not self.en_alta(d, dias)), None)

    def pedir(self, ini, dias, seguro=False):
        """Le pides esos días a tu jefe. Devuelve (concedidas, lo que se dice). Con seguro, son las que él ha propuesto."""
        p, st = self.p, self.st
        motivo = "" if seguro and not st.plan and self.saldo() >= dias else self.motivo(dias)
        if motivo:
            return False, motivo
        jefe = self.j.contrato["jefe"]
        prob, por = (0.0, "") if seguro else self.prob_no(ini, dias)
        if self.azar.random() * 100 < prob:
            otra = self.otra_fecha(dias) if por == "alta" else None
            st.negado = {"dia": p.dia, "ini": ini, "dias": dias, "otra": otra, "insistido": False}
            t = AJ.frase("frases_no_" + por, jefe=jefe, rng=self.azar)
            if otra is not None:
                t += " " + AJ.frase("frases_otra", cuando=self.fechas_txt(otra, dias))
            return False, quien_es(t)
        self.conceder(ini, dias)
        return True, quien_es(AJ.frase("frases_si", jefe=jefe, rng=self.azar)) + " " + self.plan_txt()

    def insistir(self):
        """Una vez más, después de un no."""
        st, ct = self.st, self.j.contrato
        x = st.negado
        if not x or x.get("insistido") or x.get("dia") != self.p.dia:
            return False, tr("Ahora no hay nada en lo que insistir.")
        x["insistido"] = True
        prob = AJ("insistir_pct") + int(ct.get("meritos", 0)) * AJ("insistir_merito")
        if self.modo() == "estrictas":
            prob /= 2.0
        if self.azar.random() * 100 < prob and self.saldo() >= x["dias"]:
            self.conceder(x["ini"], x["dias"])
            return True, quien_es(AJ.frase("frases_insistir_si", jefe=ct["jefe"], rng=self.azar)) + " " + self.plan_txt()
        self.p.cambiar_animo(-AJ("insistir_animo"))
        return False, quien_es(AJ.frase("frases_insistir_no", jefe=ct["jefe"], rng=self.azar))

    def anular(self):
        """Renuncias a los días que aún no has gastado: vuelven a tu cuenta."""
        plan = self.st.plan
        if not plan:
            return 0
        n = max(0, plan["fin"] - max(plan["ini"], self.p.dia) + 1)
        self.st.saldo += n
        self.st.plan = {} if plan["ini"] >= self.p.dia else dict(plan, fin=self.p.dia - 1)
        if self.st.plan and self.st.plan["fin"] < self.st.plan["ini"]:
            self.st.plan = {}
        return n

    def cubre(self, ini, dias):
        """¿Cuántos de esos días tienes ya de vacaciones?"""
        plan = self.st.plan if self.contrato() else {}
        return sum(1 for d in range(ini, ini + dias) if plan and plan["ini"] <= d <= plan["fin"])

    # ------------------------------------------------------------------ cómo se dice
    def fechas_txt(self, ini, dias):
        p = self.p
        if dias == 1:
            return tr("el {dia}").format(dia=p.fecha_txt(ini))
        return tr("del {a} al {b}").format(a=p.fecha_txt(ini), b=p.fecha_txt(ini + dias - 1))

    def plan_txt(self):
        plan = self.st.plan
        if not plan:
            return ""
        dias = plan["fin"] - plan["ini"] + 1
        if plan["ini"] <= self.p.dia:
            return tr("Estás de vacaciones hasta el {b}.").format(b=self.p.fecha_txt(plan["fin"]))
        return tr("Tienes vacaciones {fechas}.").format(fechas=self.fechas_txt(plan["ini"], dias))

    def resumen(self):
        if not self.contrato():
            return ""
        t = tr("Te quedan {dias} de vacaciones").format(dias=dias_txt(self.saldo()))
        return (self.plan_txt() + " " + t if self.st.plan else t) + "."

    # ------------------------------------------------------------------ los menús
    def opciones_contrato(self, refrescar):
        """La línea de «Tu trabajo» (menus_honrado.menu_contrato)."""
        if self.p.en_servidor and self.modo() != "no" and self.j.contrato:
            return [Opcion(tr("Vacaciones: no hay en un servidor en línea"), lambda: self.p.app.decir(self.motivo(), True), ayuda=self.motivo())]
        if not self.contrato():
            return []
        return [Opcion(lambda: tr("Vacaciones. ") + self.resumen(), lambda: self.menu(refrescar),
                       ayuda=tr("Cada periodo cumplido te da días pagados, más cuanta más antigüedad tienes. Desde aquí se los pides a tu jefe."))]

    def _inicios(self):
        """[(día, texto)] de cuándo pueden empezar."""
        p = self.p
        m = p.dia + 1
        lunes = next(d for d in range(m, m + 7) if dia_semana(p, d) == 0)
        out = []
        for d, t in ((m, tr("mañana, {dia}")), (lunes, tr("el próximo lunes, {dia}")), (p.dia + 7, tr("dentro de una semana, {dia}")), (p.dia + 14, tr("dentro de dos semanas, {dia}"))):
            if d not in [x[0] for x in out]:
                out.append((d, t.format(dia=p.fecha_txt(d))))
        return sorted(out)

    def menu(self, al_volver=None):
        p = self.p

        def ops():
            if not self.contrato():
                return [Opcion(tr("Ya no tienes este contrato"), lambda: p.app.cerrar(m), ayuda=tr("Sin contrato fijo no hay vacaciones que pedir. Intro cierra el menú."))]
            st = self.st
            lista = [Opcion(self.resumen(), ayuda=tr("Ganas {dias} por cada periodo cumplido, con un tope de {tope}. Si dejas el puesto, te pagan los que te queden.").format(
                dias=self._cifra(self._por_periodo(self.j.contrato.get("periodos", 0))), tope=AJ.entero("saldo_tope")))]
            alta = self.alta_txt()
            if alta:
                lista.append(Opcion(tr("Temporada alta de tu empresa: {cuando}").format(cuando=alta), ayuda=tr("En esas fechas tu jefe puede negarse. Los días sueltos, los méritos y el sindicato ayudan.")))
            if st.plan:
                lista.append(Opcion(tr("Anular las vacaciones que te quedan"), anular, ayuda=tr("Los días que aún no has gastado vuelven a tu cuenta y los turnos vuelven a contar.")))
            elif st.negado.get("dia") == p.dia:
                x = st.negado
                if x.get("otra") is not None and self.saldo() >= x["dias"]:
                    lista.append(Opcion(tr("Aceptar las fechas que te ofrece: {cuando}").format(cuando=self.fechas_txt(x["otra"], x["dias"])),
                                        lambda: responder(*self.pedir(x["otra"], x["dias"], seguro=True)), ayuda=tr("Te las concede seguro.")))
                if not x.get("insistido"):
                    lista.append(Opcion(tr("Insistir"), lambda: responder(*self.insistir()), ayuda=tr("Una vez. Con buenas evaluaciones es más fácil. Si no cede, te quedas con mal cuerpo.")))
            else:
                saldo = self.saldo()
                for n in sorted({1, 2, 3, 7, saldo}):
                    if 0 < n <= saldo:
                        texto = tr("Pedir una semana") if n == 7 else tr("Pedir todos: {dias}").format(dias=dias_txt(n)) if n == saldo and n > 3 else tr("Pedir {dias}").format(dias=dias_txt(n))
                        lista.append(Opcion(texto, lambda n=n: cuando(n), ayuda=tr("Después eliges cuándo empiezan.")))
            return lista + [Opcion(tr("Volver"), lambda: p.app.cerrar(m))]

        def responder(bien, texto):
            p.app.son("sello_documentos" if bien else "error")
            p.app.decir(texto, True)
            m.refrescar(False)
            if al_volver:
                al_volver()

        def anular():
            n = self.anular()
            responder(True, tr("Le dices a tu jefe que al final no te vas. Recuperas {dias}.").format(dias=dias_txt(n)))

        def cuando(n):
            def elegir(d):
                def f():
                    p.app.cerrar(c)
                    responder(*self.pedir(d, n))
                return f
            c = Menu(p.app, tr("¿Cuándo empiezan?"), [Opcion(t[:1].upper() + t[1:] + (tr(". Temporada alta") if self.en_alta(d, n) else ""), elegir(d),
                                                            ayuda=tr("Serían {fechas}.").format(fechas=self.fechas_txt(d, n))) for d, t in self._inicios()]
                     + [Opcion(tr("Volver"), lambda: p.app.cerrar(c))])
            p.app.abrir(c)
        m = Menu(p.app, tr("Vacaciones"), ops)
        p.app.abrir(m)

    @staticmethod
    def _cifra(n):
        if float(n).is_integer():
            return dias_txt(n)
        return tr("medio día") if n == 0.5 else tr("{n} días").format(n=str(round(n, 1)).replace(".", ","))

    def agenda(self, entrada):
        """Las fechas, en la agenda del móvil (agenda.py)."""
        plan = self.st.plan if self.contrato() else {}
        if plan:
            if plan["ini"] > self.p.dia:
                entrada(f"vacaciones:{plan['ini']}", plan["ini"], tr("Empiezan tus vacaciones"))
            entrada(f"vuelta:{plan['fin']}", plan["fin"] + 1, tr("Vuelves al trabajo después de las vacaciones"))
