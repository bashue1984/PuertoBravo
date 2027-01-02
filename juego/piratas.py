"""Unirse a una tripulación pirata de alta mar: entrar, subir, dar golpes, repartir, fallarles o irse.

- Entrar: en las tabernas del puerto, invitando a una ronda, acaban por hablarte de ellos (cuanta más fama, antes). También
  puedes pedir hablar con su capitán cuando te salgan al paso en alta mar. Te esperan en Isla Ceniza y te ponen una prueba.
- Golpes, en alta mar: abordar un barco, contrabando o recoger carga a la deriva (piratas_golpes.py). Lo que sacas va a bordo
  y se reparte en Isla Ceniza: lo entregas todo, o te guardas una parte y te arriesgas a que lo noten.
- Rango, lealtad y compañeros: con méritos y lealtad subes, y tu parte con ello. Al puesto de capitán se llega por votación:
  cuenta lo que te aprecien. Si no apareces, la lealtad baja; si baja mucho, avisan antes de echarte.
- La guardia costera: te persigue con ruido o con mala suerte, y si te coge pierdes la carga y pagas una multa. A cierto cabo
  se le puede untar. Y en una comisaría puedes entregarlos: cobras, y luego te buscan.
- Salirse: pagando, en paz; o por las bravas. Con tu propia banda se puede estar a la vez, y llevarte a uno de los tuyos.
- Sin ser de ellos, en alta mar te salen al paso a cobrar peaje.

Cada partida tiene su tripulación, con un capitán justo, codicioso o supersticioso, que lo cambia todo un poco. Opción
«piratas»: no, suave, normal o duro. Solo sin conexión. Subsistema p.sis.piratas, en j.piratas (estado_mar.py)."""
import random

from . import piratas_golpes as golpes
from . import piratas_menus as menus
from .encuentros import dia_semana
from .formato import euros
from .i18n import tr
from .piratas_datos import AJ, AJG, RANGOS, TRIPULACIONES, num
from .subsistemas import Subsistema, registrar

GRADOS = ("no", "suave", "normal", "duro")
REFUGIO = "cz_patio"           # el patio del capitán, en Isla Ceniza (cala_ceniza.json); vale cualquier lugar con «piratas»: "patio"


@registrar
class Piratas(Subsistema):
    nombre = "piratas"

    def __init__(self, p):
        super().__init__(p)
        self.golpe = None                        # el golpe que se está dando
        self.pendiente = None                    # {"tipo", "prueba"}: empieza en cuanto salgas a alta mar
        self.pers = None                         # la patrullera, o la lancha, que te persigue
        self.t_peaje = None
        self.peajes = [-1, 0]                    # [día, los que llevas]

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)
        eventos.escuchar("dia_nuevo", self._al_dia)

    # ------------------------------------------------------------------ cuándo vale
    def st(self):
        return self.j.piratas

    def grado(self):
        g = self.p.cfg["piratas"]
        return g if g in GRADOS else "normal"

    def activo(self):
        p = self.p
        return (self.grado() != "no" and p.cfg["mar_abierto"] != "no" and not p.en_servidor and not p.online_activo()
                and bool(TRIPULACIONES) and "alta_mar" in p.mapas)

    def dentro(self):
        return bool(self.st().nombre) and self.activo()

    def en_movil(self):
        st = self.st()
        return self.activo() and bool(st.nombre or st.contacto or st.encima)

    def perseguido(self):
        return self.pers is not None and self.pers.quien == "guardia"

    def deja_atracar(self):
        """¿Te dejan atracar en su isla? A los suyos, a quien va de parte de alguien y a quien ya no le queda nadie que le eche."""
        return not self.activo() or bool(self.st().nombre or self.st().contacto)

    # ------------------------------------------------------------------ quiénes son
    def tripulacion(self):
        """La tuya o, si no estás en ninguna, la que manda ahora en estas aguas: sale de la partida, y cambia si la entregas."""
        st = self.st()
        t = next((x for x in TRIPULACIONES if x["id"] == st.nombre), None)
        if t is not None:
            return t
        caidas = {h.get("id") for h in st.historial if isinstance(h, dict) and h.get("como") == "traicion"}
        hay = [x for x in TRIPULACIONES if x["id"] not in caidas] or TRIPULACIONES
        return random.Random("{}-piratas-{}".format(getattr(self.j, "semilla", 0), len(caidas))).choice(hay)

    def huecos(self):
        t = self.tripulacion()
        return {"tripulacion": t["nombre"], "capitan": self.capitan_txt()}

    def capitan_txt(self):
        """Quien manda; si mandas tú, quien te sigue en el mando."""
        if self.rango().get("votacion") and self.dentro():
            return self.companeros()[0]["n"]
        return str(self.tripulacion().get("capitan") or self.tripulacion()["nombre"])

    def caracter(self):
        return self.tripulacion().get("caracter", "justo")

    def rango(self):
        st = self.st()
        return next((r for r in RANGOS if r["id"] == st.rango), RANGOS[0])

    def nivel(self):
        """El puesto de tu rango, de 0 en adelante."""
        r = self.rango()
        return next((k for k, x in enumerate(RANGOS) if x["id"] == r["id"]), 0)

    def rango_txt(self, r=None):
        return str((r or self.rango())["nombre"])

    def siguiente(self):
        n = self.nivel() + 1
        return RANGOS[n] if n < len(RANGOS) else None

    def parte(self):
        """Tu parte del botín, por ciento: la del rango, algo más con un capitán justo y algo menos con uno codicioso."""
        extra = {"justo": AJ("caracter_parte"), "codicioso": -AJ("caracter_parte")}.get(self.caracter(), 0)
        r = self.rango()
        return max(1, min(95, int(round(num(r, "parte", 10) + (0 if r.get("votacion") else extra)))))

    def companeros(self):
        st = self.st()
        if not st.compa:
            r = random.Random("{}-tripulantes-{}".format(getattr(self.j, "semilla", 0), self.tripulacion()["id"]))
            m = r.sample(AJ.lista("nombres_m"), min(2, len(AJ.lista("nombres_m"))))
            h = r.sample(AJ.lista("nombres_h"), min(2, len(AJ.lista("nombres_h"))))
            st.compa = [{"n": n, "g": "m", "lealtad": r.randint(20, 45), "charla": -1} for n in m] + [{"n": n, "g": "h", "lealtad": r.randint(20, 45), "charla": -1} for n in h]
        return st.compa

    # ------------------------------------------------------------------ entrar
    def motivo_no(self):
        """Por qué no puedes entrar ahora, o vacío."""
        p, st = self.p, self.st()
        if p.es_agente():
            return tr("Con placa de policía no te querría ninguna tripulación.")
        if st.vetado > p.dia:
            return tr("En Isla Ceniza no quieren verte hasta el {dia}.").format(dia=p.fecha_txt(int(st.vetado)))
        return ""

    def ronda(self):
        """Invitas en la taberna: con suerte y con fama, te hablan de ellos."""
        p, st = self.p, self.st()
        if st.ronda == p.dia:
            return tr("Hoy ya has invitado. Mañana habrá otra gente en la barra.")
        if not p.pagar(AJ.entero("ronda_precio")):
            return ""
        st.ronda = p.dia
        p.son("tomar_copa", cat="interfaz")
        pct = AJ("ronda_pct") + AJ("ronda_fama_pct") * min(100.0, float(self.j.reputacion))
        if random.random() * 100 < pct:
            st.contacto = True
            return AJ.frase("frases_contacto", **self.huecos())
        return AJ.frase("frases_rumor", **self.huecos())

    def pedir_prueba(self):
        p, st = self.p, self.st()
        motivo = self.motivo_no()
        if motivo:
            return motivo
        st.prueba = {"desde": p.dia}
        self.pendiente = {"tipo": "rescate", "prueba": True}
        return AJ.frase("frases_capitan", **self.huecos()) + " " + AJ.frase("frases_prueba", dias=AJ.entero("prueba_dias"))

    def entrar(self):
        """La prueba, superada."""
        p, st = self.p, self.st()
        t = self.tripulacion()
        st.nombre, st.desde, st.rango = t["id"], p.dia, RANGOS[0]["id"]
        st.meritos, st.lealtad, st.sospecha = 0.0, float(AJ("lealtad_inicio")), 0.0
        st.prueba, st.contacto, st.aviso, st.ultimo, st.compa = None, True, -1, p.dia, []
        st.encima = None
        p.son("banda_ascenso", cat="interfaz")
        if p.cr_activa():
            p.cr_escribir(tr("Entras en {tripulacion}, una tripulación pirata de alta mar.").format(tripulacion=t["nombre"]))
        return AJ.frase("frases_dentro", rango=self.rango_txt(), parte=self.parte(), **self.huecos())

    # ------------------------------------------------------------------ los golpes
    def golpes_hoy(self):
        """Los golpes que hay hoy: con más rango se elige entre más. Con un capitán supersticioso, los martes no se sale."""
        p, st = self.p, self.st()
        if self.caracter() == "supersticioso" and dia_semana(p) == 1 and not self.rango().get("votacion"):
            return []
        if st.dia_golpe == p.dia and st.hoy >= AJ.entero("golpes_dia"):
            return []
        r = random.Random("{}-golpes-{}-{}".format(getattr(self.j, "semilla", 0), p.dia, st.hoy if st.dia_golpe == p.dia else 0))
        tipos = list(golpes.TIPOS)
        r.shuffle(tipos)
        return tipos[:max(1, min(len(tipos), 1 + self.nivel()))]

    def sin_golpes_txt(self):
        if self.caracter() == "supersticioso" and dia_semana(self.p) == 1 and not self.rango().get("votacion"):
            return tr("Es martes, y {capitan} no zarpa en martes. Mañana será otro día.").format(capitan=self.capitan_txt())
        return tr("Por hoy ya está bien: mañana habrá más.")

    def elegir_golpe(self, tipo):
        """Uno de los de hoy: si ya estás en alta mar, empieza; si no, al salir."""
        self.pendiente = {"tipo": tipo, "prueba": False}
        if self._puede_empezar():
            return ""
        return tr("{golpe}: empieza en cuanto salgas a alta mar con tu barco.").format(golpe=golpes.nombres()[tipo])

    def _puede_empezar(self):
        p = self.p
        v = p.j.veh
        return (p.sis.mar_abierto.fuera() and v is not None and v.modelo.get("barco") and self.golpe is None and self.pers is None
                and not p.evento and not p.mision and not p.trabajo and not p.pesca and not p.transicion)

    def empezar_golpe(self, tipo, prueba=False):
        p, st = self.p, self.st()
        self.pendiente = None
        if not prueba:
            st.hoy = st.hoy + 1 if st.dia_golpe == p.dia else 1
            st.dia_golpe = st.ultimo = p.dia
        self.golpe = golpes.CLASES[tipo](self, prueba)
        self.golpe.empezar()
        return self.golpe

    def dejar_golpe(self):
        if self.golpe is not None:
            self.golpe.acabar(0, AJG.frase("frases_dejas_golpe"))

    def fin_golpe(self, g, valor, texto):
        """Cómo ha acabado. valor: lo que va a bordo; 0, salió mal; menos de 0, les dejaste ir."""
        p, st = self.p, self.st()
        self.golpe = None
        p.t_evento = max(float(getattr(p, "t_evento", 0) or 0), 45.0)
        if g.prueba:
            if valor > 0:
                st.encima = {"valor": valor, "golpe": "prueba"}
                texto += " " + tr("Llévalo a Isla Ceniza.")
            else:
                texto += " " + tr("La prueba sigue en pie: vuelve a intentarlo desde el móvil, en El mar.")
            p.decir(texto.strip(), True)
            self._gps_refugio() if valor > 0 else None
            return
        if valor > 0:
            if self.caracter() == "supersticioso" and p.sis.mar_abierto.fuerza() >= 3:
                valor = int(valor * 1.2)                         # con temporal, creen que el mar está de su parte, y se crecen
            antes = int(num(st.encima, "valor")) if isinstance(st.encima, dict) else 0
            st.encima = {"valor": valor + antes, "golpe": g.tipo}
            st.golpes[g.tipo] = int(st.golpes.get(g.tipo, 0) or 0) + 1
            st.lealtad = min(100.0, st.lealtad + AJ("lealtad_golpe"))
            st.meritos += AJ("meritos_golpe") + valor / max(1.0, AJ("meritos_euros"))
            p.son("logro", cat="interfaz", vol=0.6)
            texto += " " + golpes.frase_botin(valor + antes)
            self._gps_refugio()
        else:
            st.fallados = int(st.fallados) + 1
            st.lealtad = max(0.0, st.lealtad - AJ("lealtad_dejar" if valor < 0 else "lealtad_fallo"))
        p.decir(texto.strip(), True)

    def _gps_refugio(self):
        p = self.p
        l = next((x for x in p.mundo.lugares.values() if x.get("refugio")), None)
        if l is not None and p.gps is None:
            p.gps_a_lugar(l, callar=True)

    def al_naufragar(self):
        """Te quedas sin barco: lo que llevabas a bordo se va con él, y lo que estabais haciendo, también."""
        self._callar_todo()
        self.st().encima = None

    def _callar_todo(self):
        if self.golpe is not None:
            self.golpe.acabado = True
            self.golpe.callar()
            self.golpe = None
        if self.pers is not None:
            self.pers.fin()
            self.pers = None

    # ------------------------------------------------------------------ el reparto
    def repartir(self, escondido_pct=0):
        """Entregas el botín. Con un tanto por ciento escondido, te lo quedas... si no lo notan. Devuelve lo que se dice."""
        p, st = self.p, self.st()
        if not isinstance(st.encima, dict):
            return tr("No llevas ningún botín.")
        total = int(num(st.encima, "valor"))
        st.encima = None
        st.ultimo = p.dia
        escondido = int(total * escondido_pct / 100.0)
        parte = int((total - escondido) * self.parte() / 100.0)
        t = AJ.frase("frases_reparto", valor=euros(total - escondido), parte=euros(parte), capitan=self.capitan_txt())
        gana = parte
        if escondido > 0:
            factor = AJ("sospecha_codicioso") if self.caracter() == "codicioso" else 1.0
            st.sospecha = min(100.0, st.sospecha + AJ("esconder_sospecha") * escondido_pct * factor)
            if random.random() * 100 < st.sospecha * AJ("esconder_pillado"):
                st.lealtad = max(0.0, st.lealtad - AJ("pillado_lealtad"))
                st.sospecha = 50.0
                p.son("go_descubierto", cat="interfaz")
                t += " " + AJ.frase("frases_pillado", escondido=euros(escondido), capitan=self.capitan_txt())
            else:
                gana += escondido
                st.escondido = int(st.escondido) + escondido
                t += " " + AJ.frase("frases_escondes", escondido=euros(escondido))
        else:
            st.lealtad = min(100.0, st.lealtad + AJ("lealtad_entrega"))
        p.dar_dinero(gana)
        p.hon_negro(gana)
        p.hon_sospechar(1)
        st.botin = int(st.botin) + gana
        return (t + " " + self._subir()).strip()

    def _subir(self):
        """Con los méritos y la lealtad, al rango siguiente; al de capitán, solo por votación."""
        st, r = self.st(), self.siguiente()
        if r is None or r.get("votacion") or st.meritos < num(r, "meritos") or st.lealtad < num(r, "lealtad"):
            return ""
        st.rango = r["id"]
        self.p.son("banda_ascenso", cat="interfaz")
        self.p.cambiar_reputacion(3)
        return AJ.frase("frases_ascenso", rango=self.rango_txt(), parte=self.parte(), capitan=self.capitan_txt())

    def falta_txt(self):
        """Lo que te falta para el rango siguiente."""
        st, r = self.st(), self.siguiente()
        if r is None:
            return tr("No hay rango más alto: mandas tú.")
        faltan = []
        if st.meritos < num(r, "meritos"):
            faltan.append(tr("{n} méritos").format(n=int(num(r, "meritos") - st.meritos + 0.999)))
        if st.lealtad < num(r, "lealtad"):
            faltan.append(tr("{n} puntos de lealtad").format(n=int(num(r, "lealtad") - st.lealtad + 0.999)))
        nombre = self.rango_txt(r)
        if not faltan:
            return tr("Ya puedes pedir la votación para ser {rango}.").format(rango=nombre) if r.get("votacion") else tr("En el próximo reparto subes a {rango}.").format(rango=nombre)
        return tr("Para ser {rango} te faltan {lista}.").format(rango=nombre, lista=tr(" y ").join(faltan))

    # ------------------------------------------------------------------ la vida a bordo
    def charlar(self, c):
        p, st = self.p, self.st()
        if int(num(c, "charla", -1)) >= p.dia - AJ.entero("charla_cada") + 1:
            return tr("Hoy ya has estado con {nombre}.").format(nombre=c["n"])
        c["charla"] = p.dia
        c["lealtad"] = min(100, int(num(c, "lealtad") + AJ("charla_lealtad")))
        st.ultimo = p.dia
        p.pasar_horas(0.5)
        return AJ.frase("frases_charla", nombre=c["n"])

    def convidar(self):
        p, st = self.p, self.st()
        if st.ronda == p.dia:
            return tr("Hoy ya has pagado una ronda.")
        if not p.pagar(AJ.entero("convidar_precio")):
            return ""
        st.ronda = st.ultimo = p.dia
        st.lealtad = min(100.0, st.lealtad + AJ("convidar_lealtad"))
        for c in self.companeros():
            c["lealtad"] = min(100, int(num(c, "lealtad") + AJ("convidar_lealtad")))
        p.son("tomar_copa", cat="interfaz")
        p.pasar_horas(2)
        return AJ.frase("frases_convidas")

    def puede_votar(self):
        st, r = self.st(), self.siguiente()
        return bool(r and r.get("votacion") and st.meritos >= num(r, "meritos") and st.lealtad >= num(r, "lealtad"))

    def votar(self):
        """La votación para ser capitán: cada compañero levanta la mano según lo que te aprecie. Hace falta más de la mitad."""
        p, st = self.p, self.st()
        if p.dia < int(st.voto):
            return tr("Aún es pronto para volver a pedirlo: espera al {dia}.").format(dia=p.fecha_txt(int(st.voto)))
        gente = self.companeros()
        manos = sum(1 for c in gente if random.random() * 100 < AJ("votar_pct") + AJ("votar_compa") * num(c, "lealtad"))
        if manos * 2 > len(gente):
            capitan = self.capitan_txt()
            st.rango = self.siguiente()["id"]
            p.son("banda_ascenso", cat="interfaz")
            p.cambiar_reputacion(8)
            return AJ.frase("frases_voto_si", capitan=capitan, tripulacion=self.tripulacion()["nombre"], parte=self.parte())
        st.voto = p.dia + AJ.entero("votar_dias")
        st.lealtad = max(0.0, st.lealtad - AJ("votar_pierde"))
        return AJ.frase("frases_voto_no", n=manos, dias=AJ.entero("votar_dias"), capitan=self.capitan_txt())

    def untar(self):
        """Pagar al cabo de la guardia costera para que mire a otro lado unos días."""
        p, st = self.p, self.st()
        if not p.pagar(AJ.entero("limpio_precio")):
            return ""
        st.limpio = p.dia + AJ.entero("limpio_dias")
        p.hon_sospechar(2)
        return AJ.frase("frases_limpio", dias=AJ.entero("limpio_dias"))

    def limpio(self):
        return self.st().limpio > self.p.dia

    # ------------------------------------------------------------------ con tu banda
    def tuyos(self):
        """Los de tu propia banda que pueden venir."""
        p = self.p
        if int(getattr(p.j, "banda", 0) or 0) <= 0:
            return []
        return [f for f in p.banda_fichas() if int(f.get("baja", 0) or 0) < p.dia and not f.get("detenido")]

    def con_tuyo(self):
        """El de tu banda que va contigo, si sigue pudiendo; o None."""
        n = self.st().uno_tuyo
        return next((f for f in self.tuyos() if f.get("n") == n), None) if n else None

    def herido_tuyo(self, parte):
        """En un asalto que va mal, a veces le toca al tuyo."""
        f = self.con_tuyo()
        if f is None or random.random() < 0.35 + 0.6 * parte:
            return
        f["baja"] = self.p.dia + AJ.entero("banda_baja")
        f["lealtad"] = max(0, int(f.get("lealtad", 50)) - 4)
        self.st().uno_tuyo = ""
        self.p.decir(AJG.frase("frases_herido_tuyo", nombre=f["n"]))

    # ------------------------------------------------------------------ irse
    def _salir(self, como):
        p, st = self.p, self.st()
        t = self.tripulacion()
        self._callar_todo()
        st.historial.append({"id": t["id"], "nombre": t["nombre"], "desde": int(st.desde), "hasta": p.dia, "rango": st.rango, "como": como})
        st.nombre, st.rango, st.encima, st.prueba, st.contacto = "", "", None, None, False
        st.meritos = st.lealtad = st.sospecha = 0.0
        st.compa, st.uno_tuyo, st.aviso = [], "", -1
        self.pendiente = None
        if como != "paz":
            st.vetado = p.dia + AJ.entero("veto_dias")
        if como in ("bravas", "traicion"):
            st.venganza = p.dia + AJ.entero("venganza_dias")
        return t

    def salida_precio(self):
        """Lo que cuesta irse en paz: nada si te aprecian de verdad."""
        return 0 if self.st().lealtad >= AJ("salida_lealtad") else AJ.entero("salida_precio") * (1 + self.nivel())

    def salir_en_paz(self):
        p = self.p
        n = self.salida_precio()
        if n and not p.pagar(n):
            return ""
        h = self.huecos()
        self._salir("paz")
        return AJ.frase("frases_salida" if n else "frases_salida_amigos", euros=euros(n), **h)

    def salir_bravas(self):
        h = self.huecos()
        self._salir("bravas")
        return AJ.frase("frases_salida_bravas", **h)

    def echar(self):
        h = self.huecos()
        self._salir("echado")
        return AJ.frase("frases_fuera", **h)

    def sabe_bastante(self):
        return sum(int(v or 0) for v in self.st().golpes.values()) >= AJ("trato_golpes")

    def entregar(self):
        """En la comisaría, los entregas: cobras, los vecinos lo agradecen, la calle no; y alguno escapa."""
        p = self.p
        if not self.sabe_bastante():
            return AJ.frase("frases_trato_poco")
        h = self.huecos()
        paga = int(AJ("trato_paga") * (1 + 0.25 * self.nivel()))
        self._salir("traicion")
        self.st().golpes = {}
        self.st().trato = int(self.st().trato) + 1
        p.dar_dinero(paga)
        p.cambiar_ciudadania(AJ("trato_prestigio"))
        p.cambiar_reputacion(-AJ("trato_fama"))
        p.cambiar_animo(-3)
        return AJ.frase("frases_entregas", euros=euros(paga), **h) + " " + AJ.frase("frases_entregas_ojo")

    # ------------------------------------------------------------------ cada día
    def _al_dia(self, dia):
        p, st = self.p, self.st()
        if not self.activo():
            return
        if isinstance(st.prueba, dict) and dia - int(num(st.prueba, "desde")) > AJ("prueba_dias"):
            st.prueba = None
            self.pendiente = None
            if isinstance(st.encima, dict) and st.encima.get("golpe") == "prueba":
                st.encima = None
            p.sis.movil.notificar(AJ.frase("frases_prueba_tarde", **self.huecos()))
        if st.venganza >= 0 and dia >= st.venganza and not self.dentro():
            self._venganza(dia)
        if not st.nombre:
            return
        if p.es_agente():
            texto = AJ.frase("frases_placa", **self.huecos())
            self._salir("bravas")
            self._avisar(texto)
            return
        st.sospecha = max(0.0, st.sospecha - AJ("sospecha_baja"))
        fuera = dia - int(st.ultimo)
        if fuera > AJ("dias_ocioso") and not self.rango().get("votacion"):
            st.lealtad = max(0.0, st.lealtad - AJ("lealtad_ocioso"))
            if fuera == AJ.entero("dias_ocioso") + 1:
                self._avisar(AJ.frase("frases_ocioso", dias=fuera, **self.huecos()))
        if st.lealtad > AJ("aviso_lealtad"):
            if st.aviso >= 0:
                st.aviso = -1
                self._avisar(AJ.frase("frases_aviso_fin", **self.huecos()))
        elif st.aviso < 0:
            st.aviso = dia + AJ.entero("aviso_dias")
            self._avisar(AJ.frase("frases_aviso", dias=AJ.entero("aviso_dias"), **self.huecos()))
        elif dia >= st.aviso:
            self._avisar(self.echar())

    def _venganza(self, dia):
        """Los que quedan de una tripulación a la que fallaste: durante unos días, alguno te busca."""
        p, st = self.p, self.st()
        if dia - int(st.venganza) > 12:
            st.venganza = -1
            return
        if self.j.represalias or random.random() * 100 >= AJ("venganza_pct") * {"suave": 0.5, "duro": 1.5}.get(self.grado(), 1.0):
            return
        nombre = next((h.get("nombre") for h in reversed(st.historial) if isinstance(h, dict)), self.tripulacion()["nombre"])
        self.j.represalias.append({"cuando": p.dia * 1440.0 + p.reloj + random.uniform(3, 10) * 60.0, "lugar": nombre, "n": AJ.entero("venganza_gente")})
        st.venganza = -1
        self._avisar(AJ.frase("frases_venganza", tripulacion=nombre))

    def _avisar(self, texto):
        p = self.p
        p.sis.movil.notificar(texto)
        p.son("notificacion", cat="interfaz", vol=0.7)
        p.decir(texto)

    # ------------------------------------------------------------------ cada fotograma
    def _al_tiempo(self, minutos=0.0, dt=0.0):
        if self.golpe is None and self.pers is None and not self.p.sis.mar_abierto.fuera():
            return
        p = self.p
        if p.transicion:
            return
        v = p.j.veh
        if not p.sis.mar_abierto.fuera() or v is None or not v.modelo.get("barco") or not self.activo():
            if self.golpe is not None or self.pers is not None:
                self._dejar_mar()
            return
        if self.golpe is not None:
            p.t_evento = max(float(getattr(p, "t_evento", 0) or 0), 30.0)      # mientras tanto, no salen otros sucesos
            self.golpe.actualizar(dt)
        elif self.pendiente is not None and self._puede_empezar():
            self.empezar_golpe(self.pendiente["tipo"], self.pendiente["prueba"])
        elif not self.dentro() and self.pers is None:
            self._peaje(dt)
        if self.pers is not None:
            p.t_evento = max(float(getattr(p, "t_evento", 0) or 0), 30.0)
            que = self.pers.paso(dt)
            if que:
                quien = self.pers.quien
                self.pers.fin()
                self.pers = None
                (self._guardia if quien == "guardia" else self._lancha)(que)

    def _dejar_mar(self):
        """Sales de alta mar, o te quedas sin barco, con algo entre manos."""
        if self.pers is not None:
            quien = self.pers.quien
            self.pers.fin()
            self.pers = None
            self.p.decir(AJG.frase("frases_guardia_pierde") if quien == "guardia" else AJ.frase("frases_peaje_escapas"))
        self.dejar_golpe()

    # ------------------------------------------------------------------ la guardia costera
    def llamar_guardia(self, avisar=True, desde=None):
        """Sale una patrullera a por ti, si el cabo no mira a otro lado."""
        if self.pers is not None or self.limpio():
            return False
        p = self.p
        x, y = desde or golpes.punto(p, AJG("persigue_dist") * 0.9, AJG("persigue_dist") * 1.1)
        self.pers = golpes.Perseguidor(self, "guardia", x, y)
        p.son("sirena", xy=(x, y), ref=30, maxd=500, vol=0.7)
        p.j.stats["guardacostas"] = p.j.stats.get("guardacostas", 0) + 1
        if avisar:
            p.decir(AJG.frase("frases_guardia", situar=p.situar(x, y, tr("Está"))), prioridad="urgente")
        return True

    def _guardia(self, que):
        p, st = self.p, self.st()
        if que == "perdido":
            p.son("policia_perdida", cat="interfaz")
            p.decir(AJG.frase("frases_guardia_pierde"), True)
            return
        culpable = st.encima is not None or self.golpe is not None
        valor = num(st.encima, "valor") if isinstance(st.encima, dict) else 0
        if self.golpe is not None:
            self.golpe.acabado = True
            self.golpe.callar()
            self.golpe = None
            st.fallados = int(st.fallados) + 1
            st.lealtad = max(0.0, st.lealtad - AJ("lealtad_fallo"))
        if not culpable:
            p.decir(AJG.frase("frases_guardia_limpia"), True)
            return
        st.encima = None
        multa = int((AJG("multa") + AJG("multa_pct") / 100.0 * valor) * {"suave": 0.5, "duro": 1.5}.get(self.grado(), 1.0))
        p.imp_multa(multa)
        p.imp_pillado(tr("Piratería"), 2 if self.grado() == "duro" else 1, 2)
        p.j.stats["decomisos"] = p.j.stats.get("decomisos", 0) + 1
        if p.j.veh is not None:
            p.j.veh.vel = 0.0
        p.decir(AJG.frase("frases_guardia_coge", euros=euros(multa)), True)

    def tirar_carga(self):
        """La carga, por la borda: la patrullera se queda a recogerla."""
        p, st = self.p, self.st()
        st.encima = None
        if self.golpe is not None:
            self.golpe.acabar(0)
        if self.pers is not None:
            self.pers.fin()
            self.pers = None
        p.son("salpicadura", vol=0.9)
        p.decir(AJG.frase("frases_tiras"), True)

    # ------------------------------------------------------------------ el peaje, sin ser de ellos
    def _peaje(self, dt):
        p = self.p
        if self.t_peaje is None:
            self.t_peaje = AJ.entre("peaje_min_seg", "peaje_max_seg") * {"suave": 1.6, "duro": 0.7}.get(self.grado(), 1.0)
        if p.evento or p.mision or p.trabajo or p.pesca or p.j.estrellas or p.sis.mar_abierto.al_abrigo():
            return
        self.t_peaje -= dt
        if self.t_peaje > 0:
            return
        self.t_peaje = None
        if self.peajes[0] != p.dia:
            self.peajes = [p.dia, 0]
        if self.peajes[1] >= AJ("peaje_dia"):
            return
        self.peajes[1] += 1
        x, y = golpes.punto(p, AJG("persigue_dist") * 0.9, AJG("persigue_dist") * 1.1)
        self.pers = golpes.Perseguidor(self, "piratas", x, y)
        p.son("sirena_barco", xy=(x, y), ref=30, maxd=500, vol=0.6)
        p.decir(AJ.frase("frases_peaje", situar=p.situar(x, y, tr("Está"))), prioridad="urgente")

    def _lancha(self, que):
        p = self.p
        if que == "perdido":
            p.decir(AJ.frase("frases_peaje_escapas"), True)
            return
        if p.j.veh is not None:
            p.j.veh.vel = 0.0
        menus.peaje(self)

    def peaje_euros(self):
        return int(max(AJ("peaje_min"), min(AJ("peaje_max"), self.j.dinero * AJ("peaje_pct") / 100.0)))

    def rencor(self):
        """¿Te buscan los de una tripulación a la que fallaste?"""
        st = self.st()
        return st.venganza >= 0 or any(isinstance(h, dict) and h.get("como") in ("bravas", "traicion") and self.p.dia - int(num(h, "hasta")) < AJ("veto_dias") for h in st.historial)

    def pagar_peaje(self):
        p = self.p
        n = self.peaje_euros()
        if p.j.dinero < n:
            p.j.dinero = 0
            return AJ.frase("frases_peaje_sin")
        p.j.dinero -= n
        p.son("caja", cat="interfaz")
        return AJ.frase("frases_peaje_paga", euros=euros(n))

    def hablar_peaje(self):
        """Pides hablar con su capitán: es otra forma de entrar en contacto."""
        motivo = self.motivo_no()
        if motivo:
            return motivo + " " + self.pagar_peaje()
        self.st().contacto = True
        return AJ.frase("frases_contacto_mar", **self.huecos())

    def plantar_cara(self):
        p = self.p
        p.app.abrir(golpes.Asalto(p, self, 1, self._tras_peaje))

    def _tras_peaje(self, parte):
        p = self.p
        self.herido_tuyo(parte)
        if parte * 100 >= AJG("asalto_gana_pct"):
            p.cambiar_reputacion(3)
            p.decir(AJ.frase("frases_peaje_ganas"), True)
            return
        n = min(p.j.dinero, self.peaje_euros() * 2)
        p.j.dinero -= n
        p.decir(AJ.frase("frases_peaje_pierdes", euros=euros(n)), True)

    # ------------------------------------------------------------------ lo que se dice y los menús
    def estado_txt(self):
        """Cómo estás con ellos, en una frase o dos."""
        st = self.st()
        t = tr("Eres {rango} en {tripulacion}, con el {parte} por ciento de cada botín. Lealtad, {lealtad} de 100.").format(
            rango=self.rango_txt(), tripulacion=self.tripulacion()["nombre"], parte=self.parte(), lealtad=int(st.lealtad))
        if st.sospecha >= 30:
            t += " " + tr("Empiezan a mirarte las manos al repartir.")
        return t + " " + self.falta_txt()

    def ahora_txt(self):
        """Lo que toca hacer ahora: para el móvil y para quien se pierda."""
        st = self.st()
        if self.golpe is not None:
            return golpes.nombres()[self.golpe.tipo] + ". " + self.golpe.estado_txt()
        if isinstance(st.encima, dict):
            return tr("Llevas un botín de {valor}: llévalo a Isla Ceniza, en alta mar.").format(valor=euros(int(num(st.encima, "valor")))) if st.nombre else \
                tr("Llevas el fardo de la prueba: llévalo a Isla Ceniza, en alta mar.")
        if isinstance(st.prueba, dict):
            return tr("La prueba: sal a alta mar con un barco y recoge los fardos.")
        if not st.nombre:
            return tr("Te esperan en Isla Ceniza, en alta mar: pregunta por {capitan}.").format(capitan=self.capitan_txt())
        return tr("Nada pendiente con {tripulacion}.").format(tripulacion=self.tripulacion()["nombre"])

    def en_patio(self, l):
        return l is not None and (l.id == REFUGIO or l.get("piratas") == "patio")

    def opciones_lugar(self, l):
        return menus.opciones_lugar(self, l)

    def opciones_mar(self, a_navegar):
        return menus.opciones_mar(self, a_navegar)


opciones = menus.opciones
