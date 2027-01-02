"""De agente, un turno dentro de la comisaría (foro 1657): el mostrador de denuncias, a quién se detiene y a quién se multa,
testigos que no cuentan lo mismo y dos versiones de una pelea.

Se empieza en cualquier comisaría, una vez al día y sin estar patrullando. Un turno son unos cuantos casos, sacados al azar y
sin repetir hasta que se han visto todos. En cada uno puedes preguntar antes de decidir (un número limitado de preguntas: no
hay tiempo para todo) y luego eliges entre tres respuestas. Muchos casos tienen más de una verdad posible: los mismos hechos,
pero unas veces miente uno y otras veces otro, y lo que te contestan cambia. Los nombres son distintos cada vez.

Lo que decides cuenta, según la opción «policia_decisiones»:
- para asuntos internos: una mala decisión puede acabar en queja, y una queja en un apercibimiento; un turno limpio acerca el
  borrado de los que tengas, como un aviso bien resuelto;
- para el rango: cada turno bien hecho suma para ascender, y los fallos restan de lo que llevabas ganado dentro;
- para los avisos: de quien trataste bien llega un soplo, y uno de tus avisos siguientes se paga mejor; a quien soltaste sin
  deber te lo encuentras otra vez, con compañía;
- y algunos casos tienen segunda parte: unos días después te enteras de cómo acabó.

Los casos, en comisaria.json (comisaria_casos); los números y las frases, en comisaria_turno. Se guarda en j.turno_comisaria
(estado_comisaria.py). Solo sin conexión, como el oficio. Subsistema p.sis.turno_comisaria."""
import random
import re

from . import cruces
from . import gente as G
from .agente import AJ as AG
from .ajustes import Ajustes, quien_es
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("comisaria_turno", {
    "casos_corto": 3, "casos_normal": 5, "casos_largo": 8, "horas_corto": 4, "horas_normal": 6, "horas_largo": 9, "preguntas": 2,
    "paga_bien": 55, "paga_regular": 20, "prestigio_bien": 0.4, "prestigio_mal": 0.6, "merito_bien": 0.35, "merito_mal": 0.5, "servicio_turno": 1,
    "queja_pct": 35, "queja_suave_pct": 15, "soplo_paga": 20, "soplos_max": 3, "rencor_gente": 1, "rencores_max": 2, "luego_min": 1, "luego_max": 4,
}, {
    "frases_empieza": [tr("Te sientas detrás del mostrador. Hay cola, suena el teléfono y el café está frío."), tr("Hoy te toca dentro. El sargento te deja un montón de partes en la mesa: «Que pase el primero»."),
                       tr("Cuelgas la chaqueta y abres el libro de denuncias. Ya hay alguien esperando.")],
    "frases_otro": [tr("Siguiente."), tr("Firmas el parte y pasa el siguiente."), tr("Suena el teléfono, lo coge otro. Siguiente caso."), tr("Dejas el papel en la bandeja. Otro más.")],
    "frases_sin_preguntas": [tr("Ya no hay tiempo para más preguntas: toca decidir.")],
    "frases_fin": [tr("Acaba tu turno en la comisaría: {bien} bien, {regular} regular y {mal} mal. Cobras {euros}.")],
    "frases_fin_bien": [tr("El sargento hojea los partes y asiente."), tr("«Buen trabajo», te dicen al salir.")],
    "frases_fin_mal": [tr("El sargento se lleva tus partes sin decir nada. Mala señal."), tr("Más de uno se ha ido hoy peor de como vino.")],
    "frases_rango": [tr("El trabajo de mesa también cuenta: suma para tu ascenso.")],
    "frases_queja": [tr("Alguien a quien has atendido hoy pone una queja, y asuntos internos la da por buena.")],
    "frases_queja_nada": [tr("Alguien a quien has atendido hoy pone una queja, pero no va a más.")],
    "frases_hoy": [tr("Hoy ya has hecho tu turno dentro. Vuelve mañana.")],
    "frases_soplo": [tr("Central: alguien a quien ayudaste en el mostrador ha llamado con información sobre este aviso. Si sale bien, se pagará mejor.")],
    "frases_rencor": [tr("Central: cuidado. Entre los del aviso hay alguien a quien dejaste marchar en comisaría, y no viene solo.")],
    "frases_luego": [tr("De la comisaría: {texto}")],
}, cero=("paga_regular", "prestigio_bien", "prestigio_mal", "merito_bien", "merito_mal", "servicio_turno", "queja_pct", "queja_suave_pct", "soplo_paga", "soplos_max", "rencor_gente", "rencores_max",
         "preguntas"))

GRADOS = ("no", "corto", "normal", "largo")
PESOS = ("cuentan", "suave", "no")
NOTAS = ("bien", "regular", "mal")
TIPOS = {"denuncia": tr("Denuncia"), "calle": tr("Detener, multar o soltar"), "testigos": tr("Testigos"), "versiones": tr("Dos versiones"), "guardia": tr("En la guardia")}
CASOS = []
_HUECO = re.compile(r"\{([hm])(\d)\}")


def _vale(x):
    """Un caso, o una de sus verdades: con tres respuestas que digan algo."""
    ops = x.get("opciones")
    return isinstance(ops, list) and len([o for o in ops if isinstance(o, dict) and o.get("t") and o.get("r")]) >= 2


def configurar(d):
    """mundo.configurar_modulos: los casos del mostrador, los de serie y los de los mods."""
    CASOS[:] = [c for c in d.get("comisaria_casos") or [] if isinstance(c, dict) and c.get("id") and c.get("texto")
                and (_vale(c) or any(isinstance(v, dict) and _vale(v) for v in c.get("variantes") or []))]


@registrar
class TurnoComisaria(Subsistema):
    nombre = "turno_comisaria"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    @property
    def st(self):
        return self.j.turno_comisaria

    # ------------------------------------------------------------------ las opciones
    def grado(self):
        g = self.p.cfg["policia_turno_dentro"]
        return g if g in GRADOS else "normal"

    def activo(self):
        return self.grado() != "no" and not self.p.en_servidor and bool(CASOS) and self.p.policia_activa()

    def peso(self):
        """Lo que cuentan tus decisiones: 1 enteras, 0,5 con suave y 0 si solo se cobra."""
        return {"no": 0.0, "suave": 0.5}.get(self.p.cfg["policia_decisiones"], 1.0)

    def motivo(self):
        """Por qué no puedes hacer ahora un turno dentro, o cadena vacía."""
        p = self.p
        if p.suspension_motivo():
            return p.suspension_motivo()
        if p.de_servicio():
            return tr("Estás patrullando: termina antes ese turno.")
        if p.j.estrellas:
            return tr("La policía te está buscando.")
        if p.mision or p.trabajo:
            return tr("Termina antes lo que tienes entre manos.")
        return AJ.frase("frases_hoy") if self.st.ultimo == p.dia else ""

    def opciones_comisaria(self, l):
        """En el menú de la comisaría, siendo agente (agente.opciones_comisaria)."""
        if not self.activo() or not self.j.policia.get("alta"):
            return []
        g, st = self.grado(), self.st

        def texto():
            t = tr("Hacer un turno dentro de la comisaría: {n} casos, unas {h} horas").format(n=AJ.entero("casos_" + g), h=AJ.entero("horas_" + g))
            m = self.motivo()
            if m:
                return t + ". " + m
            return t + (tr(". Llevas {n} turnos hechos").format(n=st.turnos) if st.turnos > 1 else "")
        return [Opcion(texto, self.empezar, ayuda=tr("Atiendes el mostrador: denuncias, a quién se detiene y a quién se multa, testigos que se contradicen y versiones que no cuadran. En cada caso puedes hacer alguna "
                                                     "pregunta antes de decidir, y luego eliges entre tres respuestas. Lo que decidas cuenta para asuntos internos, para tu ascenso y para los avisos que te lleguen "
                                                     "después, según tus Opciones. Uno al día."))]

    # ------------------------------------------------------------------ elegir los casos
    def _sacar(self, n):
        """n casos al azar: primero los que no has visto, procurando que no sean todos de la misma clase."""
        st = self.st
        vistos = set(st.vistos)
        nuevos = [c for c in CASOS if c["id"] not in vistos]
        if len(nuevos) < n:                                      # ya los conoces casi todos: se empieza otra vuelta
            st.vistos = []
            nuevos = list(CASOS)
        random.shuffle(nuevos)
        elegidos, clases = [], {}
        for c in nuevos:
            clases.setdefault(c.get("tipo", "guardia"), []).append(c)
        while len(elegidos) < n and any(clases.values()):
            for k in random.sample(list(clases), len(clases)):
                if clases[k] and len(elegidos) < n:
                    elegidos.append(clases[k].pop())
        random.shuffle(elegidos)
        st.vistos = (st.vistos + [c["id"] for c in elegidos])[-len(CASOS):]
        return elegidos

    def montar(self, c):
        """Un caso listo para jugar: con una de sus verdades y los nombres de esta vez."""
        verdades = [v for v in c.get("variantes") or [] if isinstance(v, dict) and _vale(v)]
        v = random.choice(verdades) if verdades else c
        nombres = {}

        def nombre(m):
            k = m.group(0)
            if k not in nombres:
                usados = set(nombres.values())
                lista = [x for x in G.nombres(m.group(1)) if x not in usados] or list(G.nombres(m.group(1)))
                nombres[k] = random.choice(lista)
            return nombres[k]

        def llenar(t):
            return quien_es(_HUECO.sub(nombre, str(t or "")))
        preguntas = [{"t": llenar(x.get("t")), "r": llenar(x.get("r"))} for x in (v.get("preguntas") or c.get("preguntas") or []) if isinstance(x, dict) and x.get("t")]
        opciones_ = [dict(x, t=llenar(x.get("t")), r=llenar(x.get("r")), luego=llenar(x.get("luego"))) for x in v["opciones"] if isinstance(x, dict) and x.get("t") and x.get("r")]
        random.shuffle(opciones_)
        return {"id": c["id"], "tipo": c.get("tipo", "guardia"), "sonido": c.get("sonido"), "texto": llenar(c["texto"]), "preguntas": preguntas, "opciones": opciones_}

    # ------------------------------------------------------------------ el turno
    def empezar(self):
        p = self.p
        motivo = self.motivo()
        if motivo:
            p.app.son("error")
            p.decir(motivo, True)
            return False
        self.st.ultimo = p.dia
        casos = [self.montar(c) for c in self._sacar(AJ.entero("casos_" + self.grado()))]
        cuenta = {"bien": 0, "regular": 0, "mal": 0, "hechos": [], "total": len(casos)}
        p.son("sello_documentos", cat="interfaz", vol=0.6)
        p.app.decir(AJ.frase("frases_empieza"), True)
        self._caso(casos, cuenta)
        return True

    def _caso(self, casos, cuenta):
        p, app = self.p, self.p.app
        if not casos:
            return self._fin(cuenta)
        c = casos[0]
        hechas = []
        n = cuenta["total"] - len(casos) + 1
        if c["sonido"]:
            p.son(c["sonido"], cat="interfaz", vol=0.5)

        def quedan():
            return max(0, min(AJ.entero("preguntas"), len(c["preguntas"])) - len(hechas))

        def preguntar(x):
            def f():
                hechas.append(x)
                x["hecha"] = True
                p.son("murmullo", cat="interfaz", vol=0.5)
                m.i = 0
                m.refrescar(False)
                app.decir(x["r"] + (" " + AJ.frase("frases_sin_preguntas") if not quedan() and len(c["preguntas"]) > len(hechas) else ""), True)
            return f

        def decidir(x):
            def f():
                app.cerrar(m)
                nota = x.get("nota") if x.get("nota") in NOTAS else "regular"
                cuenta[nota] += 1
                cuenta["hechos"].append(x)
                p.son({"bien": "nivel", "regular": "menu_mover", "mal": "error"}[nota], cat="interfaz", vol=0.6)
                app.decir(x["r"] + ("" if len(casos) == 1 else " " + AJ.frase("frases_otro")), True)
                self._caso(casos[1:], cuenta)
            return f

        def repetir():
            app.decir(" ".join([c["texto"]] + [x["r"] for x in hechas]), True)

        def ops():
            lista = [Opcion(x["t"], preguntar(x), callado=True, ayuda=tr("Preguntas antes de decidir. Te quedan {n}.").format(n=quedan())) for x in c["preguntas"] if not x.get("hecha")] if quedan() else []
            lista += [Opcion(tr("Decides: {que}").format(que=x["t"]), decidir(x), callado=True, ayuda=tr("Con esto se cierra el caso.")) for x in c["opciones"]]
            return lista + [Opcion(tr("Repasar lo que sabes"), repetir, callado=True, ayuda=tr("Te vuelve a contar el caso y lo que te han contestado."))]
        m = Menu(app, tr("Caso {n} de {total}. {tipo}. {texto}").format(n=n, total=cuenta["total"], tipo=TIPOS.get(c["tipo"], TIPOS["guardia"]), texto=c["texto"]), ops, escapable=False)
        app.abrir(m)

    def _fin(self, cuenta):
        """Se acaba el turno: pasan las horas, cobras y cuenta lo que has decidido."""
        p, j, st = self.p, self.j, self.st
        antes, peso = p.rango_policia(), self.peso()
        paga = cuenta["bien"] * AJ("paga_bien") + cuenta["regular"] * AJ("paga_regular")
        paga = int(paga * (1.0 + AG("rango_extra") / 100.0 * antes) * p.sis.policia_servicio.factor_paga() * cruces.factor_paga(p))
        p.pasar_horas(AJ.entero("horas_" + self.grado()))
        st.turnos += 1
        j.stats["turnos_comisaria"] = int(j.stats.get("turnos_comisaria", 0)) + 1
        bueno = cuenta["bien"] > cuenta["mal"]
        texto = [AJ.frase("frases_fin", bien=cuenta["bien"], regular=cuenta["regular"], mal=cuenta["mal"], euros=euros(paga)), quien_es(AJ.frase("frases_fin_bien" if bueno else "frases_fin_mal"))]
        p.son("jornada", cat="interfaz", vol=0.7)
        if paga:
            p.dar_dinero(paga, tr("Tu turno en la comisaría"))
        p.cambiar_ciudadania((cuenta["bien"] * AJ("prestigio_bien") - cuenta["mal"] * AJ("prestigio_mal")) * (peso or 0.5))
        if peso:
            texto += self._decisiones(cuenta, peso, bueno)
        p.app.decir(" ".join(t for t in texto if t))
        if p.rango_policia() > antes:
            p.son("ascenso", cat="interfaz")
            p.decir(AG.frase("frases_ascenso", rango=p.rango_policia_txt(), extra=AG.entero("rango_extra") * p.rango_policia()))
        if peso:
            self._quejas(cuenta, peso)

    def _decisiones(self, cuenta, peso, bueno):
        """El rango, los avisos que vendrán y las segundas partes. Devuelve lo que se dice."""
        p, st, dicho = self.p, self.st, []
        st.meritos = round(max(-1.0, st.meritos + peso * (cuenta["bien"] * AJ("merito_bien") - cuenta["mal"] * AJ("merito_mal") + (AJ("servicio_turno") if bueno else 0))), 3)
        enteros = int(st.meritos)
        if enteros > 0:                                          # cada mérito entero vale como un aviso resuelto
            st.meritos = round(st.meritos - enteros, 3)
            self.j.stats["serv_policia"] = int(self.j.stats.get("serv_policia", 0)) + enteros
            dicho.append(AJ.frase("frases_rango"))
        for x in cuenta["hechos"]:
            if x.get("avisos") == "soplo":
                st.soplos = min(AJ.entero("soplos_max"), st.soplos + 1)
            elif x.get("avisos") == "rencor":
                st.rencores = min(AJ.entero("rencores_max"), st.rencores + 1)
            if x.get("luego"):
                st.luego = (st.luego + [{"dia": p.dia + random.randint(*sorted((AJ.entero("luego_min"), AJ.entero("luego_max")))), "texto": x["luego"]}])[-12:]
        if bueno and not cuenta["mal"]:
            p.caducar_apercibimientos(servicio_limpio=True)      # un turno limpio cuenta como un aviso bien resuelto
        return dicho

    def _quejas(self, cuenta, peso):
        """Asuntos internos: cada decisión que se queja, una tirada; con una que prospere, un apercibimiento por turno."""
        p = self.p
        rigor = {"tolerante": 0.5, "estricto": 1.5}.get(p.cfg["policia_rigor"], 1.0)
        prob = (AJ("queja_suave_pct") if peso < 1 else AJ("queja_pct")) * rigor
        quejas = [x for x in cuenta["hechos"] if x.get("queja")]
        if not quejas:
            return
        if any(random.random() * 100 < prob for _ in quejas):
            p.son("multa", cat="interfaz")
            p.decir(AJ.frase("frases_queja"))
            p.apercibir(tr("una queja por tu turno en la comisaría"))
        else:
            p.decir(AJ.frase("frases_queja_nada"))

    # ------------------------------------------------------------------ lo que viene después
    def al_aviso(self, a):
        """reserva_policia.pol_progreso, con un aviso recién creado: un soplo que lo paga mejor, o alguien que te la guarda."""
        st = self.st
        if not self.peso() or not self.activo():
            return
        if st.rencores > 0 and a["def"].get("tipo", a["tipo"]) == "robo" and random.random() < 0.5:
            st.rencores -= 1
            a["n_mas"] = int(a.get("n_mas", 0)) + AJ.entero("rencor_gente")
            a["nota_comisaria"] = AJ.frase("frases_rencor")
        elif st.soplos > 0 and random.random() < 0.5:
            st.soplos -= 1
            a["paga_mult"] = float(a.get("paga_mult", 1.0)) * (1.0 + AJ("soplo_paga") / 100.0)
            a["nota_comisaria"] = AJ.frase("frases_soplo")

    def _al_dia(self, dia=None):
        """Las segundas partes de los casos que llevaste: te enteras unos días después."""
        st, p = self.st, self.p
        if not st.luego:
            return
        tocan = [x for x in st.luego if isinstance(x, dict) and int(x.get("dia", 0)) <= p.dia]
        if not tocan:
            return
        x = tocan[0]                                             # una al día, para no soltarlas todas de golpe
        st.luego = [y for y in st.luego if y is not x]
        if self.activo() and x.get("texto"):
            p.sis.movil.notificar(AJ.frase("frases_luego", texto=x["texto"]))


def opciones(si_no, lista_p, D):
    con = D("policia_turno_dentro", "oficio_policia", cuando=lambda c: c["oficio_policia"] and c["policia_turno_dentro"] != "no")
    return [
        lista_p("policia_turno_dentro", tr("De agente, turnos dentro de la comisaría"),
                {"normal": tr("normales, {n} casos").format(n=AJ.entero("casos_normal")), "corto": tr("cortos, {n} casos").format(n=AJ.entero("casos_corto")),
                 "largo": tr("largos, {n} casos").format(n=AJ.entero("casos_largo")), "no": tr("no")},
                tr("Siendo agente y sin estar patrullando, en cualquier comisaría puedes hacer un turno en el mostrador, una vez al día: denuncias, a quién se detiene y a quién se multa, testigos que se "
                   "contradicen y dos versiones de lo mismo. En cada caso puedes hacer alguna pregunta y luego eliges entre tres respuestas. Aquí eliges lo largo que es cada turno; cuantos más casos, más horas y más "
                   "dinero. Normales es lo de serie. Con no, solo se patrulla. Cámbialo con las flechas izquierda y derecha."), depende="oficio_policia"),
        lista_p("policia_decisiones", tr("De agente, lo que decides en la comisaría"),
                {"cuentan": tr("cuenta para todo"), "suave": tr("cuenta la mitad"), "no": tr("solo se cobra")},
                tr("Con «cuenta para todo», que es lo de serie, un turno bien hecho suma para tu ascenso y acerca el borrado de un apercibimiento; una mala decisión puede acabar en una queja y en un apercibimiento. Quien "
                   "salió contento te pasa un soplo y algún aviso se paga mejor; a quien soltaste sin deber te lo puedes encontrar en la calle con compañía. Y de algunos casos te enteras días después de cómo "
                   "acabaron. Con «cuenta la mitad», lo mismo, pero más flojo y con menos quejas. Con «solo se cobra», nada de eso. Cámbialo con las flechas izquierda y derecha."), depende=con),
    ]
