"""Una niñera fija (o un niñero): la contratas, viene a casa todos los días de su horario y le pagas cada semana.

Es aparte de la niñera que se llama para un día (ninera.py). Se contrata en Tu familia, entre quienes buscan trabajo esa
semana: cada cual con su carácter, su sueldo y sus cosas (datos, nineras_fijas), y con media jornada, jornada completa o
también los fines de semana.

- El día que viene, cuida de los hijos que están contigo, lleva al colegio a los que van y, con jornada completa, les recoge.
  Su carácter se les pega: quien es muy cariñosa les da cariño; quien es estricta, estudios.
- Cada semana cobra. Si no te llega o no le pagas, al día siguiente no viene, y se nota: los niños se quedan sin nadie
  (ninera.py: lloran, se descuidan y, con «normal», llegan los servicios sociales), nadie les lleva al colegio, y tu pareja
  te lo echa en cara. Si pasan los días, se despide, los niños la echan de menos, y nadie más quiere trabajar para ti
  hasta que pagues lo que debes; si tampoco pagas, lo reclama con recargo.
- El trato cuenta: pagar a tiempo y tener un detalle la anima; deberle dinero o negarle una subida, no.

Opción «ninera_fija»: normal, tranquila (te espera: sin cobrar no viene, pero no se despide ni reclama) o no. Subsistema
p.sis.ninera_fija; lo suyo, en j.ninera_fija. Números, frases y personas, en familia_mas.json y en el editor.
"""
import random
import zlib

from . import familia as F, familia_vida
from .ajustes import Ajustes
from .encuentros import dia_semana
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("ninera_fija", {
    "pago_dias": 7, "buscan": 3, "media_hasta": 14, "completa_hasta": 18, "media_pct": 60, "finde_pct": 110,
    "trato_inicial": 60, "trato_pago": 4, "trato_debe": 8, "trato_detalle": 8, "detalle_precio": 30, "detalle_dias": 7, "falla_menos": 50,
    "pareja_reproche": 2, "echa_carino": 6, "echa_dias": 7, "reclama_dias": 5, "recargo_pct": 20, "reclama_prestigio": 3,
    "subida_dias": 21, "subida_pct": 15, "subida_probabilidad": 20, "subida_trato": 12, "se_va_trato": 15,
}, {
    "frases_contratas": [tr("Le das la mano a {quien}. Empieza mañana: {horario}, a {euros} al día. Cobra cada {dias} días.")],
    "frases_llega": [tr("Llaman a la puerta: es {quien}, que viene a estar con los niños.")],
    "frases_falla": [tr("{quien} te avisa: hoy no puede venir. Se ha puesto mal{o}."), tr("{quien} te escribe a primera hora: hoy no llega, ha perdido el autobús.")],
    "frases_pagas": [tr("Le pagas a {quien} la semana: {euros}.")],
    "frases_no_llega": [tr("Hoy tocaba pagar a {quien}: {euros}. No te llega, y mañana no vendrá hasta que cobre.")],
    "frases_a_mano": [tr("Hoy tocaba pagar a {quien}: {euros}. Págale en Tu familia; si no, mañana no vendrá.")],
    "frases_no_viene": [tr("{quien} no viene: le debes {euros}. Los niños se quedan sin {el}."), tr("Hoy no llama nadie a la puerta. A {quien} le debes {euros}.")],
    "frases_pareja": [tr("{pareja} te lo echa en cara: «Teníamos a quien cuidara de los niños y no le has pagado»."),
                      tr("{pareja} ha tenido que pedir el día en el trabajo porque {quien} no ha venido. No te habla en toda la tarde.")],
    "frases_ultimo_aviso": [tr("{quien} te escribe: «Me gustan los niños, pero yo también pago un alquiler. Si mañana no cobro, lo dejo».")],
    "frases_se_despide": [tr("{quien} se despide: «Trabajar gratis, no». Los niños {h:lo|la} echan de menos."), tr("{quien} deja las llaves en el buzón y no vuelve. Le sigues debiendo {euros}.")],
    "frases_reclama": [tr("{quien} ha reclamado lo que le debías. Pagas {euros}, con el recargo, y el barrio se entera.")],
    "frases_saldada": [tr("Le pagas a {quien} lo que le debías: {euros}. Ya puedes buscar a otra persona.")],
    "frases_vuelve": [tr("Le pagas a {quien} lo que le debías: {euros}. Vuelve al trabajo el próximo día que le toque.")],
    "frases_detalle": [tr("Le das a {quien} un detalle y las gracias. Se le nota la alegría.")],
    "frases_despides": [tr("Le dices a {quien} que ya no hace falta. Cobra lo suyo, {euros}, y se despide de los niños.")],
    "frases_ya_mayores": [tr("Ya no hay niños pequeños en casa. {quien} cobra lo suyo, {euros}, y se despide con un abrazo.")],
    "frases_subida": [tr("{quien} te pide una subida: {euros} más al día. Contéstale en Tu familia.")],
    "frases_subida_si": [tr("Le subes el sueldo. {quien} te da las gracias: trabajará con más ganas.")],
    "frases_subida_mitad": [tr("Lo dejáis en la mitad: {euros} más al día. {quien} lo acepta.")],
    "frases_subida_no": [tr("Le dices que ahora no puede ser. {quien} asiente, pero no le ha gustado.")],
    "frases_se_va_mal": [tr("{quien} ha encontrado otra casa donde {h:lo|la} tratan mejor y se marcha.")],
    "frases_mala_fama": [tr("Se ha corrido la voz: le debes {euros} a {quien}, y nadie quiere trabajar para ti hasta que pagues.")],
}, cero=("trato_pago", "trato_debe", "trato_detalle", "detalle_precio", "falla_menos", "pareja_reproche", "echa_carino", "recargo_pct", "reclama_prestigio",
         "subida_probabilidad", "subida_trato", "se_va_trato"))

MODOS = ("normal", "tranquila", "no")
JORNADAS = ("media", "completa", "finde")


# Quien busca trabajo de niñera o niñero: lo que cobra al día con jornada completa y lo que deja en tus hijos cada día.
NINERAS_SERIE = [
    {"id": "marta", "nombre": tr("Marta"), "genero": "m", "caracter": tr("cariñosa y habladora"), "sueldo": 45, "carino": 2, "cuidado": 10, "estudios": 0, "falla_pct": 6, "paciencia": 3,
     "desc": tr("Abraza, canta y se sabe todos los cuentos. Los deberes se le olvidan."),
     "cuentos": [tr("Hoy hemos cantado toda la tarde."), tr("Hemos hecho un fuerte con las sábanas. Ya lo recogeré mañana.")]},
    {"id": "elvira", "nombre": tr("Elvira"), "genero": "m", "caracter": tr("estricta y puntual"), "sueldo": 55, "carino": 0, "cuidado": 14, "estudios": 1, "falla_pct": 1, "paciencia": 1,
     "desc": tr("Treinta años en el oficio. No falta nunca, los deberes se hacen y la cuenta se paga el día que toca."),
     "cuentos": [tr("Deberes hechos, dientes limpios y ni una protesta."), tr("Hoy han aprendido a hacerse la cama.")]},
    {"id": "tomas", "nombre": tr("Tomás"), "genero": "h", "caracter": tr("tranquilo y paciente"), "sueldo": 50, "carino": 1, "cuidado": 12, "estudios": 1, "falla_pct": 4, "paciencia": 4,
     "desc": tr("Fue maestro y no levanta la voz. Entiende que un mes venga malo."),
     "cuentos": [tr("Hemos contado barcos desde la ventana: catorce."), tr("Me han hecho cien preguntas. He sabido contestar sesenta.")]},
    {"id": "yoli", "nombre": tr("Yoli"), "genero": "m", "caracter": tr("divertida y despistada"), "sueldo": 32, "carino": 3, "cuidado": 6, "estudios": 0, "falla_pct": 16, "paciencia": 3,
     "desc": tr("Barata y divertidísima. Algún día se duerme y no llega."),
     "cuentos": [tr("Hemos merendado dos veces. ¿O eran tres?"), tr("Nos hemos reído tanto que ha venido el vecino.")]},
    {"id": "bruno", "nombre": tr("Bruno"), "genero": "h", "caracter": tr("deportista e incansable"), "sueldo": 48, "carino": 2, "cuidado": 9, "estudios": 0, "falla_pct": 5, "paciencia": 2,
     "desc": tr("Les saca al parque llueva o no. Vuelven molidos y con barro."),
     "cuentos": [tr("Hemos corrido hasta el puerto y vuelta."), tr("Hoy han aprendido a botar el balón sin mirar.")]},
    {"id": "amparo", "nombre": tr("Amparo"), "genero": "m", "caracter": tr("de otra época, con mano de santa"), "sueldo": 60, "carino": 2, "cuidado": 15, "estudios": 1, "falla_pct": 3, "paciencia": 2,
     "desc": tr("La mejor del barrio, y cobra como tal. Cocina, cose y cura rodillas."),
     "cuentos": [tr("Han comido lentejas. Sí, las tres cucharadas del final también."), tr("He cosido el botón del abrigo y he curado una rodilla.")]},
]
GENTE = []


def _n(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float(serie)


def configurar(d):
    """Quien busca trabajo, de los datos; si no hay, lo de serie."""
    GENTE.clear()
    for x in (d or {}).get("nineras_fijas") or NINERAS_SERIE:
        if isinstance(x, dict) and x.get("id") and x.get("nombre"):
            GENTE.append({"id": str(x["id"]), "nombre": str(x["nombre"]), "genero": "h" if x.get("genero") == "h" else "m", "caracter": str(x.get("caracter") or ""),
                          "desc": str(x.get("desc") or ""), "sueldo": max(1, int(_n(x.get("sueldo"), 45))), "carino": _n(x.get("carino")), "cuidado": _n(x.get("cuidado"), 10),
                          "estudios": _n(x.get("estudios")), "falla_pct": max(0.0, _n(x.get("falla_pct"))), "paciencia": max(1, int(_n(x.get("paciencia"), 3))),
                          "cuentos": [str(t) for t in x.get("cuentos") or [] if str(t).strip()]})


configurar({})


@registrar
class NineraFija(Subsistema):
    nombre = "ninera_fija"

    def __init__(self, p):
        super().__init__(p)
        self.azar = random.Random()                              # sus tiradas no tocan el azar del resto del juego
        self._dicho = None                                       # el día en que se ha dicho que llega, para no repetirlo

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)
        eventos.escuchar("tiempo", self._al_tiempo)

    # ------------------------------------------------------------------ qué hay
    def st(self):
        return self.j.ninera_fija

    def modo(self):
        v = self.p.cfg["ninera_fija"]
        return v if v in MODOS else "normal"

    def activa(self):
        return self.modo() != "no" and F.activo(self.p) and not self.p.en_servidor

    def persona(self, ident=None):
        """Quien trabaja para ti (o la del identificador que se diga), o None."""
        ident = self.st().contrato.get("id") if ident is None else ident
        return next((x for x in GENTE if x["id"] == ident), None)

    def menores(self):
        return [h for h in self.p.fam_hijos() if not self.p.fam_es_adulto(h)]

    def a_cargo(self):
        """Los hijos menores que están hoy contigo, en una casa: de quienes cuida."""
        p = self.p
        return [h for h in self.menores() if p.fam_contigo(h) and p.fam_casa(h) is not None]

    def jornal(self, x, jornada):
        """Lo que cobra al día con esa jornada, sin contar las subidas."""
        pct = {"media": AJ("media_pct"), "finde": AJ("finde_pct")}.get(jornada, 100)
        return max(1, int(round(x["sueldo"] * pct / 100.0)))

    def jornada_txt(self, jornada):
        return {"media": tr("media jornada, de lunes a viernes hasta las {h}").format(h=AJ.entero("media_hasta")),
                "finde": tr("todos los días, también el fin de semana, hasta las {h}").format(h=AJ.entero("completa_hasta"))}.get(
            jornada, tr("jornada completa, de lunes a viernes hasta las {h}").format(h=AJ.entero("completa_hasta")))

    def le_toca(self, dia):
        return self.st().contrato.get("jornada") == "finde" or dia_semana(self.p, dia) < 5

    def cubre(self, h, dia=None):
        """Lo que cubre hoy de este hijo: «entera», «media» o cadena vacía (ninera.cuida_hoy)."""
        dia = self.p.dia if dia is None else dia
        st = self.st()
        if not self.activa() or not st.contrato or st.hoy.get("dia") != dia or not st.hoy.get("viene"):
            return ""
        return "media" if st.contrato.get("jornada") == "media" else "entera"

    def buscan(self):
        """Quien busca trabajo esta semana: fijo para cada semana de cada partida."""
        p = self.p
        rng = random.Random(zlib.crc32(f"ninera:{p.j.semilla}:{p.dia // 7}".encode("utf-8")))
        gente = list(GENTE)
        rng.shuffle(gente)
        return gente[:max(1, AJ.entero("buscan"))]

    def _frase(self, clave, x, **kw):
        x = x or {"nombre": tr("la niñera"), "genero": "m"}
        return F.huecos(AJ.frase(clave, quien=x["nombre"], **kw), x)

    def _trato(self, n):
        c = self.st().contrato
        c["trato"] = max(0.0, min(100.0, _n(c.get("trato"), AJ("trato_inicial")) + n))

    # ------------------------------------------------------------------ contratar
    def motivo_no(self):
        """Por qué no se puede contratar ahora, o cadena vacía."""
        if self.st().contrato:
            return tr("Ya tienes a alguien.")
        if not self.a_cargo():
            return tr("Ahora no hay niños contigo en casa.")
        for ident, d in self.st().deudas.items():
            return self._frase("frases_mala_fama", self.persona(ident), euros=euros(int(d["euros"])))
        return ""

    def contratar(self, x, jornada):
        """La contratas. Devuelve la frase, o el motivo por el que no."""
        no = self.motivo_no()
        if no:
            return no
        p = self.p
        sueldo = self.jornal(x, jornada)
        self.st().contrato = {"id": x["id"], "jornada": jornada, "desde": p.dia, "sueldo": sueldo, "debe": 0, "prox": p.dia + AJ.entero("pago_dias"), "impago": -1,
                              "trato": AJ("trato_inicial"), "auto": True, "subida": p.dia, "detalle": -99}
        self.st().hoy = {}
        p.son("llaves_local", cat="interfaz", vol=0.5)
        return self._frase("frases_contratas", x, horario=self.jornada_txt(jornada), euros=euros(sueldo), dias=AJ.entero("pago_dias"))

    def cambiar_jornada(self, jornada):
        c, x = self.st().contrato, self.persona()
        extra = int(c["sueldo"]) - self.jornal(x, c["jornada"])      # lo que le has subido, se conserva
        c["jornada"] = jornada
        c["sueldo"] = max(1, self.jornal(x, jornada) + extra)
        return tr("Desde mañana, {horario}, a {euros} al día.").format(horario=self.jornada_txt(jornada), euros=euros(c["sueldo"]))

    def _cobra(self, n):
        """Pagas n euros, de lo que llevas y del banco. False si no llega."""
        j = self.p.j
        if max(0, j.dinero) + max(0, j.banco) < n:
            return False
        self.p._fam_cobrar(n)
        return True

    def pagar(self):
        """Le pagas ahora lo que le debes. Devuelve (hecho, frase)."""
        c, x = self.st().contrato, self.persona()
        n = int(c.get("debe", 0))
        if not n:
            return False, tr("No le debes nada.")
        if not self._cobra(n):
            return False, tr("No te llega: le debes {e}, y entre el bolsillo y el banco tienes {t}.").format(e=euros(n), t=euros(int(max(0, self.j.dinero) + max(0, self.j.banco))))
        volvia = int(c.get("impago", -1)) >= 0
        c.update(debe=0, impago=-1, prox=self.p.dia + AJ.entero("pago_dias"))
        self._trato(0 if volvia else AJ("trato_pago"))
        self.p.son("caja", cat="interfaz", vol=0.6)
        return True, self._frase("frases_vuelve" if volvia else "frases_pagas", x, euros=euros(n))

    def saldar(self, ident):
        """Pagas lo que quedó a deber a quien se despidió. Devuelve (hecho, frase)."""
        d = self.st().deudas.get(ident)
        if not d:
            return False, ""
        n = int(d["euros"])
        if not self._cobra(n):
            return False, tr("No te llega: le debes {e}.").format(e=euros(n))
        del self.st().deudas[ident]
        self.p.son("caja", cat="interfaz", vol=0.6)
        return True, self._frase("frases_saldada", self.persona(ident), euros=euros(n))

    def detalle(self):
        """Un detalle con ella: sube el trato. Devuelve (hecho, frase)."""
        c, x = self.st().contrato, self.persona()
        if self.p.dia - int(c.get("detalle", -99)) < AJ.entero("detalle_dias"):
            return False, tr("Ya has tenido un detalle hace poco. Deja pasar unos días.")
        if not self.p.pagar_sin_fiar(AJ.entero("detalle_precio")):
            return False, ""
        c["detalle"] = self.p.dia
        self._trato(AJ("trato_detalle"))
        return True, self._frase("frases_detalle", x)

    def despedir(self, clave="frases_despides"):
        """Se acaba el contrato por las buenas: cobra lo suyo. Si no te llega, se queda como deuda."""
        c, x = self.st().contrato, self.persona()
        n = int(c.get("debe", 0))
        if n and not self._cobra(n):
            self.st().deudas[c["id"]] = {"euros": n, "dia": self.p.dia}
        self._la_echan_de_menos()
        self._fin()
        return self._frase(clave, x, euros=euros(n))

    def _fin(self):
        st = self.st()
        if st.peticion:
            self.p.sis.movil.resuelta(self.nombre, st.peticion.get("uid"), tr("Ya no trabaja para ti."))
        st.contrato, st.hoy, st.peticion = {}, {}, {}

    def _la_echan_de_menos(self):
        """Tras unos días con ellos, los niños notan que no vuelve."""
        if self.p.dia - int(self.st().contrato.get("desde", self.p.dia)) < AJ.entero("echa_dias") or not self.p.fam_cuidados():
            return
        for h in self.a_cargo():
            h["carino"] = max(0.0, _n(h.get("carino"), 50) - AJ("echa_carino"))

    # ------------------------------------------------------------------ cada día
    def _al_dia(self, dia=None):
        if not self.activa():
            self.st().hoy = {}
            return
        dia = self.p.dia if dia is None else dia
        self._deudas_viejas(dia)
        c, x = self.st().contrato, self.persona()
        if not c:
            return
        if x is None:                                            # ya no está en los datos (un mod que se quitó)
            self._fin()
            return
        if not self.menores():
            self.p.decir(self.despedir("frases_ya_mayores"))
            return
        if int(c.get("impago", -1)) < 0 and int(c.get("debe", 0)) and dia >= int(c.get("prox", dia)):
            self._dia_de_pago(c, x, dia)
        if int(c.get("impago", -1)) >= 0 and dia > int(c["impago"]):
            self._sin_cobrar(c, x, dia)
            return
        self._jornada(c, x, dia)
        self._subida(c, x, dia)

    def _dia_de_pago(self, c, x, dia):
        n = int(c["debe"])
        if c.get("auto", True) and self._cobra(n):
            c.update(debe=0, prox=dia + AJ.entero("pago_dias"))
            self._trato(AJ("trato_pago"))
            self.p.decir(self._frase("frases_pagas", x, euros=euros(n)), prioridad="secundario")
            return
        c["impago"] = dia                                        # hoy aún viene; mañana, no
        self.p.sis.avisador.avisar(self._frase("frases_no_llega" if c.get("auto", True) else "frases_a_mano", x, euros=euros(n)), "contestar", vol=0.5)

    def _jornada(self, c, x, dia):
        """Un día de trabajo: si le toca y no falla, está con los niños hasta su hora."""
        p, st = self.p, self.st()
        hijos = self.a_cargo()
        st.hoy = {"dia": dia, "viene": False, "cuenta": ""}
        if not self.le_toca(dia) or not hijos:
            return
        trato = _n(c.get("trato"), 60)
        if self.azar.random() * 100 < x["falla_pct"] * (1.0 - AJ("falla_menos") / 100.0 * trato / 100.0):
            p.sis.avisador.avisar(self._frase("frases_falla", x), "normal", vol=0.5)
            return
        st.hoy["viene"] = True
        st.hoy["cuenta"] = self.azar.choice(x["cuentos"]) if x["cuentos"] else ""
        c["debe"] = int(c.get("debe", 0)) + int(c["sueldo"])
        ganas = (0.5 + trato / 100.0) * (0.6 if c["jornada"] == "media" else 1.0)
        for h in hijos:
            h["cuidado"] = max(0.0, min(100.0, _n(h.get("cuidado"), 50) + x["cuidado"] * ganas))
            h["carino"] = max(0.0, min(100.0, _n(h.get("carino"), 50) + x["carino"] * ganas * 0.5))
            if x["estudios"]:
                familia_vida.sumar(h, {"estudios": x["estudios"] * ganas})
            if p.fam_etapa(h)["id"] == "nino" and dia_semana(p, dia) < 5:
                hoy = h.setdefault("hoy", {})
                hoy["colegio"] = dia                             # le lleva al colegio y, con la jornada completa, le recoge
                if c["jornada"] != "media":
                    hoy["recoger"] = dia

    def _sin_cobrar(self, c, x, dia):
        """No viene porque no ha cobrado: se nota en casa y, con los días, se va."""
        p = self.p
        self.st().hoy = {"dia": dia, "viene": False, "cuenta": ""}
        if not self.le_toca(dia):
            return
        dias = dia - int(c["impago"])
        debe = euros(int(c["debe"]))
        self._trato(-AJ("trato_debe"))
        normal = self.modo() == "normal"
        if normal and dias > x["paciencia"]:
            self.st().deudas[x["id"]] = {"euros": int(c["debe"]), "dia": dia}
            self._la_echan_de_menos()
            self._fin()
            p.sis.avisador.avisar(self._frase("frases_se_despide", x, euros=debe), "contestar", vol=0.5)
            return
        clave = "frases_ultimo_aviso" if normal and dias == x["paciencia"] else "frases_no_viene"
        p.sis.avisador.avisar(self._frase(clave, x, euros=debe), "contestar", vol=0.5)
        pers = p.conviviente()
        if pers and self.a_cargo() and p.fam_cuidados() and AJ("pareja_reproche"):
            p._fam_reproche(pers["id"], max(1, int(round(AJ("pareja_reproche") * (1 if normal else 0.5)))))
            p.decir(self._frase("frases_pareja", x, pareja=pers["nombre"]))

    def _deudas_viejas(self, dia):
        """Lo que quedó a deber y no pagas, lo reclama: con recargo y a la vista del barrio."""
        if self.modo() != "normal":
            return
        for ident, d in list(self.st().deudas.items()):
            if dia - int(d["dia"]) >= AJ.entero("reclama_dias"):
                n = int(round(int(d["euros"]) * (1 + AJ("recargo_pct") / 100.0)))
                del self.st().deudas[ident]
                self.p._fam_cobrar(n)
                if AJ("reclama_prestigio"):
                    self.p.cambiar_ciudadania(-AJ("reclama_prestigio"))
                self.p.sis.avisador.avisar(self._frase("frases_reclama", self.persona(ident), euros=euros(n)), "contestar", vol=0.5)

    def _subida(self, c, x, dia):
        st = self.st()
        if st.peticion and dia - int(st.peticion["dia"]) >= 3:   # sin respuesta: lo toma como un no
            self.p.decir(self.contestar_subida("no"))
        if not st.contrato or st.peticion:
            return
        if _n(c.get("trato"), 60) < AJ("se_va_trato") and self.modo() == "normal":
            self.p.decir(self._frase("frases_se_va_mal", x))
            self.despedir()
            return
        if dia - int(c.get("subida", dia)) < AJ.entero("subida_dias") or self.azar.random() * 100 >= AJ("subida_probabilidad"):
            return
        n = max(1, int(round(c["sueldo"] * AJ("subida_pct") / 100.0)))
        c["subida"] = dia
        st.peticion = {"uid": f"subida.{dia}", "euros": n, "dia": dia}
        t = self._frase("frases_subida", x, euros=euros(n))
        self.p.sis.avisador.avisar(t, "contestar", vol=0.5)
        self.p.sis.movil.peticion(t, self.nombre, st.peticion["uid"])

    def contestar_subida(self, que):
        """«si», «mitad» o «no» a la subida que pide. Devuelve la frase."""
        st, x = self.st(), self.persona()
        n = int(st.peticion.get("euros", 0))
        if que == "mitad":
            n = max(1, n // 2)
        if que in ("si", "mitad"):
            st.contrato["sueldo"] += n
            self._trato(AJ("subida_trato") * (1 if que == "si" else 0.3))
        else:
            self._trato(-AJ("subida_trato"))
        t = self._frase({"si": "frases_subida_si", "mitad": "frases_subida_mitad"}.get(que, "frases_subida_no"), x, euros=euros(n))
        self.p.sis.movil.resuelta(self.nombre, st.peticion.get("uid"), t)
        st.peticion = {}
        return t

    def abrir_peticion(self, ref, al_resolver=None):
        """Desde la notificación del móvil. False si ya no espera respuesta."""
        if not self.st().peticion or str(self.st().peticion.get("uid")) != str(ref):
            return False
        self.menu(al_resolver)
        return True

    def _al_tiempo(self, minutos, dt=0.0):
        """Si estás en casa cuando llega, se oye el timbre."""
        st, p = self.st(), self.p
        if not st.contrato or not st.hoy.get("viene") or self._dicho == p.dia or st.hoy.get("dia") != p.dia or not 8 <= p.reloj / 60.0 < 9 or not self.activa():
            return
        self._dicho = p.dia
        casa = next((p.fam_casa(h) for h in self.a_cargo()), None)
        x, y = p.pos()
        if casa is not None and casa.mapa == p.mundo.id and abs(casa.x - x) + abs(casa.y - y) < 40:
            p.sis.avisos.sonar_y_decir("timbre", self._frase("frases_llega", self.persona()))

    # ------------------------------------------------------------------ los menús
    def opciones_familia(self, refrescar):
        """En Tu familia (menus_familia.menu_familia)."""
        if not self.activa():
            return []
        st = self.st()
        ops = []
        for ident, d in st.deudas.items():
            x = self.persona(ident) or {"nombre": tr("la niñera")}
            ops.append(Opcion(tr("Pagar a {n} lo que le debes: {e}").format(n=x["nombre"], e=euros(int(d["euros"]))), self._hacer(lambda i=ident: self.saldar(i)[1], refrescar),
                              callado=True, ayuda=tr("Se despidió sin cobrar. Hasta que pagues, nadie quiere trabajar para ti; si no pagas, lo reclama con recargo.")))
        if st.contrato:
            ops.append(Opcion(lambda: tr("{n}, quien cuida de los niños: {t}").format(n=self.persona()["nombre"], t=self.estado_txt()) if self.persona() else "", lambda: self.menu(refrescar),
                              ayuda=tr("Su horario, su sueldo, pagarle, tener un detalle o despedirla.")))
        elif self.menores():
            ops.append(Opcion(tr("Contratar a una niñera fija"), lambda: self.menu_contratar(refrescar),
                              ayuda=tr("Viene a casa todos los días de su horario y cobra cada semana. Cuida de los niños, les lleva al colegio y, con la jornada completa, les recoge. "
                                       "Cada persona tiene su carácter y su precio. Si no le pagas, no viene.")))
        return ops

    def estado_txt(self):
        c, st = self.st().contrato, self.st()
        if int(c.get("impago", -1)) >= 0:
            return tr("no vendrá hasta que le pagues {e}").format(e=euros(int(c["debe"])))
        if st.peticion:
            return tr("te ha pedido una subida")
        if st.hoy.get("dia") == self.p.dia and st.hoy.get("viene"):
            return tr("hoy viene")
        return tr("hoy no viene")

    def _hacer(self, f, refrescar):
        def g():
            t = f()
            if t:
                self.p.app.decir(t, True)
            refrescar()
        return g

    def menu_contratar(self, refrescar):
        app = self.p.app
        no = self.motivo_no()
        if no:
            app.son("error")
            app.decir(no, True)
            return

        def elegir(x):
            def f():
                def firmar(jornada):
                    def g():
                        app.cerrar(mj)
                        app.cerrar(m)
                        app.decir(self.contratar(x, jornada), True)
                        refrescar()
                    return g
                mj = Menu(app, tr("¿Con qué horario, {n}?").format(n=x["nombre"]), [
                    Opcion(tr("{j}: {e} al día").format(j=self.jornada_txt(k).capitalize(), e=euros(self.jornal(x, k))), firmar(k), callado=True,
                           ayuda=tr("Con media jornada les lleva al colegio, pero no les recoge, y de un bebé cuida solo por la mañana: por la tarde, pásate tú un rato.") if k == "media" else
                           tr("Les lleva al colegio y les recoge, y de un bebé cuida todo el día.")) for k in JORNADAS] + [Opcion(tr("Volver"), lambda: app.cerrar(mj))])
                app.abrir(mj)
            return f
        m = Menu(app, tr("Buscan trabajo esta semana"), [
            Opcion(tr("{n}, {c}: {e} al día con jornada completa").format(n=x["nombre"], c=x["caracter"], e=euros(x["sueldo"])), elegir(x), ayuda=x["desc"]) for x in self.buscan()]
            + [Opcion(tr("Volver"), lambda: app.cerrar(m))])
        app.abrir(m)

    def menu(self, refrescar=None):
        app, st = self.p.app, self.st()

        def refresca():
            if not st.contrato:
                app.cerrar(m)
            else:
                m.refrescar(False)
            if refrescar:
                refrescar()

        def despedir():
            def si():
                app.cerrar(mc)
                app.decir(self.despedir(), True)
                refresca()
            mc = Menu(app, tr("¿Despedir a {n}?").format(n=self.persona()["nombre"]), [
                Opcion(tr("No, que siga"), lambda: app.cerrar(mc)),
                Opcion(tr("Sí, despedirla") if self.persona()["genero"] == "m" else tr("Sí, despedirle"), si, ayuda=tr("Cobra lo que le debes. Si lleva tiempo en casa, los niños lo notan."))])
            app.abrir(mc)

        def auto():
            st.contrato["auto"] = not st.contrato.get("auto", True)

        def jornada(d=1):
            k = JORNADAS.index(st.contrato["jornada"]) if st.contrato["jornada"] in JORNADAS else 0
            app.decir(self.cambiar_jornada(JORNADAS[(k + d) % len(JORNADAS)]), True)

        def ops():
            c, x = st.contrato, self.persona()
            if not c or x is None:
                return [Opcion(tr("Ya no trabaja para ti"), ayuda=tr("Puedes contratar a otra persona en Tu familia."))]
            lista = []
            if st.peticion:
                e = int(st.peticion["euros"])
                lista += [Opcion(tr("Subirle {e} al día").format(e=euros(e)), self._hacer(lambda: self.contestar_subida("si"), refresca), ayuda=tr("Trabajará con más ganas.")),
                          Opcion(tr("Dejarlo en la mitad"), self._hacer(lambda: self.contestar_subida("mitad"), refresca), ayuda=tr("Suele aceptarlo.")),
                          Opcion(tr("Decirle que ahora no"), self._hacer(lambda: self.contestar_subida("no"), refresca), ayuda=tr("No le va a gustar. Si el trato va a peor, acaba yéndose."))]
            if int(c.get("debe", 0)):
                lista.append(Opcion(tr("Pagarle lo que lleva trabajado: {e}").format(e=euros(int(c["debe"]))), self._hacer(lambda: self.pagar()[1], refresca), callado=True,
                                    ayuda=tr("De lo que llevas encima y, si no llega, del banco.")))
            trato = _n(c.get("trato"), 60)
            como = tr("está encantad{o} contigo") if trato >= 75 else tr("está a gusto") if trato >= 45 else tr("no está a gusto") if trato >= 20 else tr("está pensando en irse")
            como = F.huecos(como, x)
            lista += [Opcion(tr("{n}: {c}; {t}").format(n=x["nombre"], c=x["caracter"], t=como), ayuda=x["desc"])]
            if st.hoy.get("dia") == self.p.dia and st.hoy.get("viene") and st.hoy.get("cuenta"):
                lista.append(Opcion(tr("Cómo ha ido hoy: «{t}»").format(t=st.hoy["cuenta"]), ayuda=tr("Lo que cuenta de los niños.")))
            lista += [Opcion(tr("Horario: {j}, a {e} al día").format(j=self.jornada_txt(c["jornada"]), e=euros(int(c["sueldo"]))), jornada, ajuste=jornada,
                             ayuda=tr("Intro, o las flechas izquierda y derecha, cambian el horario. Vale desde mañana.")),
                      Opcion(tr("Pagarle cada semana: {v}").format(v=tr("solo, del bolsillo o del banco") if c.get("auto", True) else tr("a mano, desde aquí")), self._hacer(auto, refresca),
                             ayuda=tr("Si lo pagas a mano y se te pasa el día, no viene hasta que cobre.")),
                      Opcion(tr("Tener un detalle: {e}").format(e=euros(AJ.entero("detalle_precio"))), self._hacer(lambda: self.detalle()[1], refresca), callado=True,
                             ayuda=tr("De vez en cuando, mejora el trato: falta menos y cuida mejor.")),
                      Opcion(tr("Despedirla") if x["genero"] == "m" else tr("Despedirle"), despedir, ayuda=tr("Pide confirmación.")),
                      Opcion(tr("Volver"), lambda: app.cerrar(m))]
            return lista
        m = Menu(app, tr("Quien cuida de los niños"), ops)
        app.abrir(m)


def opciones(si_no, lista_p, D):
    return [lista_p("ninera_fija", tr("Una niñera fija"),
                    {"normal": tr("normal"), "tranquila": tr("tranquila, te espera si no le pagas"), "no": tr("no")},
                    tr("En Tu familia puedes contratar a una niñera o a un niñero que viene a casa cada día, con su horario, su carácter y su sueldo. Cuida de los niños, les lleva al "
                       "colegio y cobra cada semana. Con normal, que es lo de serie, si no le pagas no viene, tu pareja te lo echa en cara y, con los días, se despide y reclama lo suyo. "
                       "Con tranquila, tampoco viene sin cobrar, pero te espera. Con no, solo está la niñera que llamas para un día. Hace falta la opción La niñera y la guardería."),
                    depende=D("tener_hijos", "ninera", cuando=lambda c: c["tener_hijos"] and c["ninera"] != "no"))]
