"""Los nietos: un hijo o una hija adulta con pareja puede tener hijos, y tú eres su abuela o su abuelo.

- Nacen solos, con el tiempo, en casa de un hijo mayor que vive con su pareja (la vida de los hijos adultos, familia_vida.py):
  te lo cuenta, a los días llega el bebé y vas a conocerle. Crecen como tus hijos y cumplen años.
- Te piden que los cuides: unas horas, una noche, un día, un fin de semana o unos días. Se acepta, se negocia menos tiempo o
  se dice que no, que baja un poco el cariño, más si es siempre que no. Si aceptas, están en tu casa hasta la hora: hay que
  hacerles caso (los ratos con ellos), y quien vive contigo y tu niñera fija ayudan. Si te busca la policía, vienen a por
  ellos; si no les haces caso, se sabe.
- También los pides tú, sales con ellos (los planes de las salidas en familia) y les llamas.
- Salen en Tu familia, en el árbol, en Por contestar y en la cena de Nochebuena, y cuentan en la herencia: en el testamento se
  les puede dejar algo; si sigues la historia como su madre o su padre, son tus hijos; si sigues como otra persona de la
  familia, tus sobrinos; y un nieto mayor de edad también puede seguirla.

Opciones «nietos» (normal, pocos, muchos o no) y «nietos_cuidar» (a_veces, a_menudo o no: que te pidan cuidarlos).
Subsistema p.sis.nietos; lo suyo, en j.nietos. Una ficha es como la de un hijo (familia.py), así que su edad y su etapa se
miran igual. Números, frases, tiempos y ratos, en familia_mas.json y en el editor. En un servidor no hay hijos ni nietos.
"""
import random

from . import familia as F, familia_vida as FV, menus_familia
from .ajustes import Ajustes
from .encuentros import dia_semana
from .familia_prota import parentesco_txt
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .menus_iglesia import Ceremonia
from .peticion import Peticion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("nietos", {
    "nace_pct": 7, "pocos": 0.4, "muchos": 2.5, "por_hijo": 3, "separacion_dias": 6, "espera_dias": 6,
    "carino_inicial": 50, "hijo_animo": 8, "conocer_minutos": 90, "conocer_carino": 8, "conocer_dias": 4, "conocer_olvido": 6,
    "pide_pct": 12, "menudo": 2.5, "pide_carino": 25, "no_carino": 4, "no_seguido": 2, "sin_respuesta": 6, "se_cansa": 3, "se_cansa_dias": 8,
    "menos_carino": 1, "menos_acepta_pct": 75, "bien_hijo": 5, "mal_hijo": 8, "mal_nieto": 5, "mal_dias": 10, "policia_estrellas": 2, "policia_hijo": 15,
    "pedir_carino": 30, "salir_carino": 25, "llamar_carino": 2, "cumple_minutos": 120, "cumple_carino": 8, "cumple_llamada": 3, "cumple_olvido": 5, "cumple_dias": 5,
    "ayuda_pareja": 1, "ayuda_ninera": 1,
}, {
    "motivos": [tr("tiene turno doble"), tr("celebran su aniversario"), tr("se les casa una amiga"), tr("están de mudanza"), tr("necesitan dormir una noche entera"),
                tr("tienen que ir al médico"), tr("les ha salido un viaje")],
    "regalos_nacer": [tr("un peluche|25|3"), tr("una manta bordada con su nombre|60|5"), tr("una cuna|250|9")],
    "regalos_cumple": [tr("un cuento|20|3"), tr("un juego de construcción|45|5"), tr("una bicicleta|180|9")],
    "frases_espera": [tr("{n} te llama con la voz temblando: {pareja} y {el} van a tener un bebé. Vas a ser [abuelo|abuela]."),
                      tr("«¿Estás sentad[o|a]?», te pregunta {n}. {pareja} y {el} esperan un bebé.")],
    "frases_espera_otro": [tr("{n} te llama riéndose: viene otro bebé en camino.")],
    "frases_nace": [tr("¡Ya está aquí! {n} te llama: ha nacido {nieto}. Te esperan en su casa: ve desde Tu familia, en Tus nietos.")],
    "frases_conocer": [tr("{padre} te abre con ojeras y una sonrisa enorme. «Pasa, pasa. Mira quién está aquí».")],
    "frases_conocer_mayor": [tr("{padre} te abre la puerta. Detrás de sus piernas asoma {n}, que te mira de arriba abajo.")],
    "frases_brazos": [tr("Te ponen a {n} en los brazos. No pesa nada. Te agarra un dedo y no lo suelta."), tr("{n} abre un ojo, te mira y bosteza. «Le caes bien», dice {padre}.")],
    "frases_conocer_fin": [tr("Te vas despacio, sin hacer ruido. Desde hoy, en esa casa te llaman [abuelo|abuela].")],
    "frases_conocer_olvido": [tr("{padre} te escribe: «{n} ya sonríe. Cuando quieras venir a conocerl{lo}, aquí estamos»."),],
    "frases_pide": [tr("{n} te pide que cuides de {ninos} {tiempo}: {motivo}. Contéstale en Tu familia.")],
    "frases_acepta": [tr("{n} te trae a {ninos} con una mochila enorme. «Mil gracias. Vuelvo {cuando}».")],
    "frases_menos": [tr("Le dices que {antes} es mucho, pero que {tiempo} sí. «Me salvas igual», dice {n}.")],
    "frases_menos_no": [tr("«Para eso ya me apaño», dice {n}. No se enfada, pero cuelga pronto.")],
    "frases_no": [tr("Le dices que esta vez no puedes. {n} dice que no pasa nada. Algo pasa."), tr("«Vale, ya buscaré a alguien», dice {n}.")],
    "frases_no_seguido": [tr("«Siempre tienes algo», dice {n}. Y esta vez no lo disimula.")],
    "frases_sin_respuesta": [tr("{n} ha tenido que buscar a otra persona: no le contestaste.")],
    "frases_se_cansa": [tr("{n} deja de pedírtelo por un tiempo. Si quieres verlos, pídeselo tú.")],
    "frases_bien": [tr("Vuelve {n}. {ninos}: «¿Podemos quedarnos otro rato?». No hay mejor nota."), tr("{n} recoge a {ninos}. Vienen dormidos, con los bolsillos llenos de piedras. «Gracias, de verdad».")],
    "frases_regular": [tr("{n} recoge a {ninos}. Han estado bien, aunque un poco aburridos.")],
    "frases_mal": [tr("{n} recoge a {ninos}. Nadie les ha hecho caso en todo el rato, y se lo cuentan. «No me lo esperaba de ti», te dice.")],
    "frases_policia": [tr("{n} ve las noticias y viene corriendo a por {ninos}. «¿Con la policía detrás? ¿Con ellos en casa?» Se van sin despedirse.")],
    "frases_quedan": [tr("Dentro de una hora {n} viene a por {ninos}.")],
    "frases_pedir_si": [tr("«Les va a encantar», dice {n}, y te trae a {ninos}. Vuelve {cuando}.")],
    "frases_pedir_no": [tr("«Hoy no nos viene bien», dice {n}. «Otro día»."), tr("{n} dice que tienen un cumpleaños. «Prueba la semana que viene».")],
    "frases_pedir_mal": [tr("«La última vez me contaron que se pasaron el rato solos», dice {n}. «Deja que pase un tiempo».")],
    "frases_ayuda": [tr("{quien} también ha echado una mano con {ninos}.")],
    "frases_cumple": [tr("Hoy {n}, {que}, cumple {anios}. En Tu familia, Tus nietos, puedes ir a su fiesta, mandarle un regalo o llamar.")],
    "frases_cumple_ir": [tr("Entras con el regalo detrás de la espalda. {n} ya lo ha visto.")],
    "frases_cumple_velas": [tr("Apagan la luz, cantáis todos y {n} sopla. Una vela se resiste.")],
    "frases_cumple_fin": [tr("{n} abre {regalo} y no lo suelta en toda la tarde.")],
    "frases_cumple_regalo": [tr("Le mandas {regalo}. Por la tarde te llama {n}, hablando tan deprisa que no se entiende nada.")],
    "frases_cumple_llamada": [tr("Le cantas el cumpleaños por teléfono. {n} te escucha entero, hasta el final.")],
    "frases_cumple_olvido": [tr("Ayer fue el cumpleaños de {n} y no dijiste nada. Preguntó por ti.")],
    "frases_llamada_bebe": [tr("{padre} le pone el teléfono a {n}, que balbucea algo muy importante.")],
    "frases_llamada": [tr("{n} te cuenta su día entero, con todos los detalles."), tr("{n} te pide que le cuentes otra vez cómo era la ciudad cuando eras joven."),
                       tr("{n} te enseña un dibujo por teléfono. «¿Lo ves?» Le dices que sí.")],
    "frases_llamada_mayor": [tr("{n} te contesta con monosílabos, pero no cuelga."), tr("{n} te pide un consejo y te hace prometer que no se lo dirás a nadie.")],
    "frases_mayor": [tr("{n}, {que}, ya es mayor de edad. Parece que fue ayer.")],
    "frases_relevo_hijos": [tr("{n} es ahora {h:tu hijo|tu hija}, y vive contigo.")],
    "frases_relevo_hijos_varios": [tr("{ninos} son ahora tus hijos, y viven contigo.")],
    "frases_relevo_ex": [tr("{pareja} y tú os separasteis por las malas fechas, pero los niños se quedan contigo.")],
    "frases_relevo_sobrinos": [tr("{ninos}, de tu familia: siguen con sus padres. Les llamas desde el móvil, en Tu familia.")],
}, cero=("nace_pct", "hijo_animo", "conocer_olvido", "pide_pct", "no_carino", "no_seguido", "sin_respuesta", "menos_carino", "bien_hijo", "mal_hijo", "mal_nieto",
         "policia_hijo", "llamar_carino", "cumple_olvido", "cumple_dias", "ayuda_pareja", "ayuda_ninera", "pide_carino", "pedir_carino", "salir_carino", "conocer_minutos", "cumple_minutos"))

MODOS = ("normal", "pocos", "muchos", "no")
MODOS_CUIDAR = ("a_veces", "a_menudo", "no")
CON_PAREJA = ("convive", "boda")                                 # con quien vive en casa: entonces pueden tener hijos

# El tiempo que te los dejan, del más corto al más largo: horas, los ratos con ellos que hacen falta y el cariño que da.
TIEMPOS_SERIE = [
    {"id": "horas", "nombre": tr("unas horas"), "horas": 4, "momentos": 1, "carino": 4, "peso": 5},
    {"id": "noche", "nombre": tr("una noche"), "horas": 14, "momentos": 1, "carino": 5, "peso": 3},
    {"id": "dia", "nombre": tr("un día entero"), "horas": 24, "momentos": 2, "carino": 6, "peso": 3},
    {"id": "finde", "nombre": tr("un fin de semana"), "horas": 48, "momentos": 4, "carino": 9, "peso": 2},
    {"id": "dias", "nombre": tr("unos días"), "horas": 96, "momentos": 6, "carino": 12, "peso": 1},
]
# Los ratos con ellos mientras están en tu casa.
RATOS_SERIE = [
    {"id": "biberon", "nombre": tr("Darle el biberón a {n}"), "etapas": ["bebe"], "minutos": 25, "carino": 3, "sonido": "bebe_balbuceo",
     "ayuda": tr("Cuenta como un rato con {el}."), "frases": [tr("{n} se lo bebe entero, con los ojos cerrados y la mano en tu dedo.")]},
    {"id": "nana", "nombre": tr("Dormir a {n}"), "etapas": ["bebe"], "minutos": 30, "carino": 3, "sonido": "sonajero",
     "ayuda": tr("Una nana de las de antes."), "frases": [tr("Le cantas la misma nana que te cantaban a ti. A la tercera vuelta, {n} se duerme.")]},
    {"id": "batallas", "nombre": tr("Contarle historias de antes a {n}"), "etapas": ["nino", "adolescente"], "minutos": 40, "carino": 4, "sonido": "",
     "ayuda": tr("Las que te sabes, con algún adorno."), "frases": [tr("Le cuentas cómo era la ciudad antes. {n} solo se cree la mitad: la mitad que es mentira."),
                                                                      tr("«¿Y era verdad lo del barco?», pregunta {n}. Le dices que sí. Era casi verdad.")]},
    {"id": "merienda", "nombre": tr("Hacer la merienda con {n}"), "etapas": ["nino"], "minutos": 30, "carino": 3, "sonido": "cocina_cortar",
     "ayuda": tr("Pan, chocolate y la cocina perdida."), "frases": [tr("Pan con chocolate. {n} le pone también queso. Dice que está bueno; lo pruebas, y lo está.")]},
    {"id": "jugar", "nombre": tr("Jugar con {n}"), "etapas": ["bebe", "nino"], "minutos": 40, "carino": 4, "sonido": "nino_risa",
     "ayuda": tr("A lo que mande."), "frases": [tr("{n} manda y tú obedeces. Acabas en el suelo, y te cuesta levantarte."), tr("Jugáis al escondite. Haces como que no le oyes reírse detrás de la cortina.")]},
    {"id": "cartas", "nombre": tr("Enseñarle a jugar a las cartas a {n}"), "etapas": ["nino", "adolescente"], "minutos": 45, "carino": 4, "sonido": "",
     "ayuda": tr("Y a no hacer trampas. O a hacerlas bien."), "frases": [tr("Le enseñas a jugar. A la cuarta partida, {n} te gana. A la quinta, también.")]},
    {"id": "charla", "nombre": tr("Hablar con {n}, sin prisa"), "etapas": ["adolescente"], "minutos": 30, "carino": 5, "sonido": "",
     "ayuda": tr("A veces os cuenta lo que no cuenta en casa."), "frases": [tr("{n} te cuenta algo que en su casa no sabe nadie. Le escuchas, y con eso basta.")]},
]
TIEMPOS, RATOS = [], []


def _n(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float(serie)


def configurar(d):
    """El tiempo que te los dejan y los ratos con ellos, de los datos; si faltan, los de serie."""
    TIEMPOS.clear()
    for x in (d or {}).get("tiempos_nietos") or TIEMPOS_SERIE:
        if isinstance(x, dict) and x.get("id") and x.get("nombre"):
            TIEMPOS.append({"id": str(x["id"]), "nombre": str(x["nombre"]), "horas": max(1.0, _n(x.get("horas"), 4)), "momentos": max(0, int(_n(x.get("momentos"), 1))),
                            "carino": _n(x.get("carino"), 4), "peso": max(0.0, _n(x.get("peso"), 1))})
    TIEMPOS.sort(key=lambda t: t["horas"])
    RATOS.clear()
    for x in (d or {}).get("ratos_nietos") or RATOS_SERIE:
        if isinstance(x, dict) and x.get("id") and x.get("nombre"):
            RATOS.append({"id": str(x["id"]), "nombre": str(x["nombre"]), "etapas": [str(e) for e in x.get("etapas") or []], "minutos": max(0, int(_n(x.get("minutos"), 30))),
                          "carino": _n(x.get("carino"), 3), "sonido": str(x.get("sonido") or ""), "ayuda": str(x.get("ayuda") or ""),
                          "frases": [str(t) for t in x.get("frases") or [] if str(t).strip()]})


configurar({})


def tiempo(ident):
    return next((t for t in TIEMPOS if t["id"] == ident), TIEMPOS[0])


def que_es(n):
    return tr("tu nieta") if n.get("genero") == "m" else tr("tu nieto")


def _regalos(clave):
    """[(nombre, precio, cariño)] de las líneas «nombre|precio|cariño»."""
    out = []
    for linea in AJ.lista(clave):
        partes = [x.strip() for x in linea.split("|")]
        if partes[0]:
            out.append((partes[0], max(0, int(_n(partes[1] if len(partes) > 1 else 0))), _n(partes[2] if len(partes) > 2 else 3)))
    return out


def lista_nombres(gente):
    """«Alba, Leo y Hugo»."""
    ns = [x.get("nombre") or tr("el bebé") for x in gente]
    return ns[0] if len(ns) == 1 else tr("{lista} y {ultimo}").format(lista=", ".join(ns[:-1]), ultimo=ns[-1]) if ns else ""


@registrar
class Nietos(Subsistema):
    nombre = "nietos"

    def __init__(self, p):
        super().__init__(p)
        self.azar = random.Random()                              # sus tiradas no tocan el azar del resto del juego

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)
        eventos.escuchar("tiempo", self._al_tiempo)

    # ------------------------------------------------------------------ qué hay
    def st(self):
        return self.j.nietos

    def modo(self):
        v = self.p.cfg["nietos"]
        return v if v in MODOS else "normal"

    def activos(self):
        return self.modo() != "no" and F.activo(self.p) and not self.p.en_servidor

    def lista(self, h=None):
        """Tus nietos (los de ese hijo, si se dice)."""
        return [n for n in self.st().gente if isinstance(n, dict) and (h is None or n.get("de") == h.get("id"))]

    def hijo_de(self, n):
        """El hijo tuyo que es su madre o su padre, o None."""
        return next((h for h in self.p.fam_hijos() if h.get("id") == n.get("de")), None)

    def _hijo(self, hid):
        return next((h for h in self.p.fam_hijos() if str(h.get("id")) == str(hid)), None)

    def padres(self):
        """Tus hijos mayores que hacen su vida: los que pueden tener hijos."""
        p = self.p
        return [h for h in p.fam_hijos() if p.fam_es_adulto(h) and not h.get("tutela") and not p.sis.historia_mas._vida_de(h)]

    def _ahora(self):
        return self.p.dia * 1440 + self.p.reloj

    def _menores(self, h):
        """Los nietos de ese hijo que ya conoces y aún no son mayores: los que se cuidan."""
        return [n for n in self.lista(h) if n.get("visto") and not self.p.fam_es_adulto(n)]

    def contigo(self, n=None):
        """Los nietos que tienes hoy en casa, o si lo está ese."""
        ids = self.st().contigo.get("ids") or []
        if n is not None:
            return n.get("id") in ids
        return [x for x in self.lista() if x.get("id") in ids]

    def _frase(self, clave, h, **kw):
        kw.setdefault("pareja", (FV.vida(self.p, h).get("pareja_nombre") if h.get("vida") else "") or tr("su pareja"))
        return F.huecos(AJ.frase(clave, **kw), h)

    def _carino(self, x, n):
        x["carino"] = max(0.0, min(100.0, _n(x.get("carino"), 50) + n))

    def _resuelta(self, texto):
        pet = self.st().peticion
        if pet:
            self.p.sis.movil.resuelta(self.nombre, pet.get("uid"), texto)
        self.st().peticion = {}

    def cuando(self, fin):
        """«hoy a las 20:00», «mañana a las 9:00» o «el sábado a las 10:00»."""
        dia, minuto = int(fin // 1440), int(fin % 1440)
        hora = "{h}:{m:02d}".format(h=minuto // 60, m=minuto % 60)
        faltan = dia - self.p.dia
        if faltan <= 0:
            return tr("hoy a las {h}").format(h=hora)
        if faltan == 1:
            return tr("mañana a las {h}").format(h=hora)
        dias = (tr("el lunes"), tr("el martes"), tr("el miércoles"), tr("el jueves"), tr("el viernes"), tr("el sábado"), tr("el domingo"))
        return tr("{dia} a las {h}").format(dia=dias[dia_semana(self.p, dia)], h=hora)

    # ------------------------------------------------------------------ nacer
    def _ritmo(self):
        return {"pocos": AJ("pocos"), "muchos": AJ("muchos")}.get(self.modo(), 1.0)

    def puede_tener(self, h):
        """¿Puede tener un hijo ahora? Vive con su pareja, no espera otro y no acaba de nacerle uno."""
        if not FV.vida_adulta_activa(self.p) or str(h.get("id")) in self.st().espera or FV.vida(self.p, h).get("pareja") not in CON_PAREJA:
            return False
        suyos = self.lista(h)
        return len(suyos) < AJ.entero("por_hijo") and all(self.p.dia - int(_n(n.get("nacio"))) >= AJ("separacion_dias") for n in suyos)

    def anunciar(self, h):
        """Te cuenta que espera un bebé."""
        p = self.p
        self.st().espera[str(h["id"])] = {"dia": p.dia + max(1, int(round(AJ("espera_dias") * p.fam_ritmo()))), "otro": FV.vida(p, h).get("pareja_nombre") or ""}
        p.cambiar_animo(AJ("hijo_animo"))
        t = self._frase("frases_espera_otro" if self.lista(h) else "frases_espera", h)
        p.sis.avisador.avisar(t, "normal")
        return t

    def nacer(self, h, callado=False):
        """Nace el bebé de ese hijo. Devuelve la ficha del nieto."""
        p, st = self.p, self.st()
        e = st.espera.pop(str(h["id"]), None) or {}
        g = self.azar.choice("hm")
        usados = {x.get("nombre") for x in self.lista() + p.fam_hijos()}
        nombres = F.AJ.lista("nombres_nina" if g == "m" else "nombres_nino") or [tr("Sol")]
        libres = [x for x in nombres if x not in usados] or list(nombres)
        st.sigue = int(st.sigue) + 1
        n = {"id": f"n{st.sigue}", "nombre": self.azar.choice(libres), "genero": g, "nacio": p.dia, "edad": 0.0, "edad_dia": p.dia, "de": h["id"],
             "otro": e.get("otro") or FV.vida(p, h).get("pareja_nombre") or "", "visto": False, "carino": AJ("carino_inicial"), "cuidado": 80, "cumple": 0,
             "pareja": "", "custodia": "tuya", "via": "nieto", "hoy": {}, "etapa": ""}
        n["etapa"] = p.fam_etapa(n)["id"]
        st.gente.append(n)
        p.j.stats["nietos"] = p.j.stats.get("nietos", 0) + 1
        if not callado:
            p.cambiar_animo(AJ("hijo_animo"))
            t = F.huecos(AJ.frase("frases_nace", nieto=n["nombre"]), h)
            p.sis.avisador.avisar(t, "contestar")
        return n

    # ------------------------------------------------------------------ cada día
    def _al_dia(self, dia=None):
        p, st = self.p, self.st()
        activos = self.activos()
        for n in self.lista():
            p._fam_apuntar_edad(n, crece=activos)                # con la opción apagada, en pausa: no crecen
        if not activos:
            return
        st.gente = [n for n in self.lista() if self.hijo_de(n) is not None]
        for hid in [k for k in st.espera if self._hijo(k) is None]:
            del st.espera[hid]
        for h in self.padres():
            e = st.espera.get(str(h["id"]))
            if e and p.dia >= int(e["dia"]):
                self.nacer(h)
            elif not e and self.puede_tener(h) and self.azar.random() * 100 < AJ("nace_pct") * self._ritmo():
                self.anunciar(h)
        for n in self.lista():
            self._dia_nieto(n)
        self._dia_peticion()

    def _dia_nieto(self, n):
        p, h = self.p, self.hijo_de(n)
        if not n.get("visto"):
            if p.dia - int(_n(n.get("nacio"))) == AJ.entero("conocer_dias"):
                self._carino(h, -AJ("conocer_olvido"))
                p.sis.avisador.avisar(F.huecos(AJ.frase("frases_conocer_olvido", padre=h.get("nombre", "")), n), "normal")
        if n.get("cumple_hoy") is not None and int(n["cumple_hoy"]) < p.dia:
            n.pop("cumple_hoy")
            self._carino(n, -AJ("cumple_olvido"))
            p.decir(F.huecos(AJ.frase("frases_cumple_olvido"), n))
        etapa = p.fam_etapa(n)["id"]
        if etapa != n.get("etapa"):
            n["etapa"] = etapa
            if p.fam_es_adulto(n):
                p.decir(F.huecos(AJ.frase("frases_mayor", que=que_es(n)), n))
        anios = p.fam_anios(n)
        if anios > int(_n(n.get("cumple"))):
            n["cumple"] = anios
            if n.get("visto") and p.dia - int(_n(n.get("cumple_dia"), -99)) >= AJ("cumple_dias"):      # crecen deprisa: no hay fiesta todos los días
                n["cumple_hoy"] = n["cumple_dia"] = p.dia
                p.son("cumple_aviso", cat="interfaz", vol=0.5)
                p.decir(F.huecos(AJ.frase("frases_cumple", que=que_es(n), anios=tr("un año") if anios == 1 else tr("{a} años").format(a=anios)), n))

    def _dia_peticion(self):
        """Lo que te pidió ayer y no contestaste, y si hoy te pide que los cuides."""
        p, st = self.p, self.st()
        if st.peticion and p.dia > int(st.peticion["dia"]):
            h = self._hijo(st.peticion["hijo"])
            t = self._frase("frases_sin_respuesta", h) if h else ""
            if h:
                self._carino(h, -AJ("sin_respuesta"))
                p.decir(t)
            self._resuelta(t or tr("Ya no espera respuesta."))
            return
        modo = p.cfg["nietos_cuidar"]
        if st.peticion or st.contigo or modo == "no" or self.motivo_cuidar():
            return
        pct = AJ("pide_pct") * (AJ("menudo") if modo == "a_menudo" else 1.0)
        for h in self.padres():
            if self._menores(h) and _n(h.get("carino"), 50) >= AJ("pide_carino") and not self._cansado(h) and not self._escarmentado(h) and self.azar.random() * 100 < pct:
                self.pedir(h)
                return

    def _cansado(self, h):
        veces, dia = (self.st().negado.get(str(h["id"])) or [0, 0])[:2]
        return veces >= AJ.entero("se_cansa") and self.p.dia - int(dia) < AJ("se_cansa_dias")

    def _escarmentado(self, h):
        dia = self.st().mal.get(str(h["id"]))
        return dia is not None and self.p.dia - int(dia) < AJ("mal_dias")

    def motivo_cuidar(self):
        """Por qué no puedes tenerlos ahora en casa, o cadena vacía."""
        p = self.p
        if self.st().contigo:
            return tr("Ya tienes nietos en casa.")
        if p.fam_casa_propia() is None:
            return tr("No tienes casa donde tenerlos.")
        if p.j.estrellas:
            return tr("Con la policía buscándote, no es momento.")
        return ""

    # ------------------------------------------------------------------ te piden que los cuides
    def pedir(self, h, t=None):
        """Ese hijo te pide que cuides de los suyos."""
        p = self.p
        t = t or self.azar.choices(TIEMPOS, weights=[x["peso"] or 0.01 for x in TIEMPOS])[0]
        motivo = self.azar.choice(AJ.lista("motivos"))
        self.st().peticion = {"uid": f"{p.dia}.{h['id']}", "hijo": h["id"], "tipo": t["id"], "motivo": motivo, "dia": p.dia}
        texto = self._frase("frases_pide", h, ninos=lista_nombres(self._menores(h)), tiempo=t["nombre"], motivo=motivo)
        p.sis.avisador.avisar(texto, "contestar", vol=0.5)
        p.sis.movil.peticion(texto, self.nombre, self.st().peticion["uid"])
        return texto

    def _empezar(self, h, t):
        st = self.st()
        fin = self._ahora() + t["horas"] * 60
        st.contigo = {"hijo": h["id"], "ids": [n["id"] for n in self._menores(h)], "fin": fin, "tipo": t["id"], "momentos": t["momentos"], "hechos": 0, "avisado": False}
        st.negado.pop(str(h["id"]), None)
        self.p.son("nino_risa", cat="interfaz", vol=0.6)
        return fin

    def aceptar(self):
        """Aceptas lo que te pide. Devuelve la frase, o el motivo por el que no puedes."""
        pet = self.st().peticion
        h = self._hijo(pet.get("hijo")) if pet else None
        no = self.motivo_cuidar()
        if h is None or no:
            return no or tr("Ya no espera respuesta.")
        fin = self._empezar(h, tiempo(pet["tipo"]))
        texto = self._frase("frases_acepta", h, ninos=lista_nombres(self.contigo()), cuando=self.cuando(fin))
        self._resuelta(texto)
        return texto

    def menos(self, t):
        """Le ofreces menos tiempo del que pide: casi siempre le vale, más cuanto más os queréis."""
        pet = self.st().peticion
        h = self._hijo(pet.get("hijo")) if pet else None
        no = self.motivo_cuidar()
        if h is None or no:
            return no or tr("Ya no espera respuesta.")
        antes = tiempo(pet["tipo"])
        self._carino(h, -AJ("menos_carino"))
        if self.azar.random() * 100 >= AJ("menos_acepta_pct") + (_n(h.get("carino"), 50) - 50) / 2:
            texto = self._frase("frases_menos_no", h)
        else:
            fin = self._empezar(h, t)
            texto = self._frase("frases_menos", h, antes=antes["nombre"], tiempo=t["nombre"]) + " " + tr("Vuelve {cuando}.").format(cuando=self.cuando(fin))
        self._resuelta(texto)
        return texto

    def negar(self):
        """Le dices que no: baja un poco el cariño, y más si es siempre que no."""
        st, pet = self.st(), self.st().peticion
        h = self._hijo(pet.get("hijo")) if pet else None
        if h is None:
            return tr("Ya no espera respuesta.")
        clave = str(h["id"])
        veces = int((st.negado.get(clave) or [0, 0])[0])
        if self.p.dia - int((st.negado.get(clave) or [0, self.p.dia])[1]) >= AJ("se_cansa_dias"):
            veces = 0                                            # ha pasado tiempo: se empieza de cero
        self._carino(h, -(AJ("no_carino") + AJ("no_seguido") * veces))
        st.negado[clave] = [veces + 1, self.p.dia]
        texto = self._frase("frases_no_seguido" if veces else "frases_no", h)
        if veces + 1 >= AJ.entero("se_cansa"):
            texto += " " + self._frase("frases_se_cansa", h)
        self._resuelta(texto)
        return texto

    def abrir_peticion(self, ref, al_resolver=None):
        """Desde la notificación del móvil. False si ya no espera respuesta."""
        pet = self.st().peticion
        if not pet or str(pet.get("uid")) != str(ref) or self._hijo(pet.get("hijo")) is None:
            return False
        self.menu_peticion(al_resolver)
        return True

    # ------------------------------------------------------------------ mientras están contigo
    def _al_tiempo(self, minutos, dt=0.0):
        c = self.st().contigo
        if not c or not self.activos():
            return
        if self.p.j.estrellas >= AJ("policia_estrellas"):
            self._vienen_por_ellos()
        elif self._ahora() >= c["fin"]:
            self.devolver()
        elif not c.get("avisado") and c["fin"] - self._ahora() <= 60:
            c["avisado"] = True
            h = self._hijo(c["hijo"])
            if h and dt:
                self.p.decir(self._frase("frases_quedan", h, ninos=lista_nombres(self.contigo())))

    def _vienen_por_ellos(self):
        """Te busca la policía con ellos en casa: vienen a por ellos, y eso no se olvida."""
        st = self.st()
        h = self._hijo(st.contigo["hijo"])
        ninos = lista_nombres(self.contigo())
        st.contigo = {}
        if h is None:
            return
        self._carino(h, -AJ("policia_hijo"))
        st.mal[str(h["id"])] = self.p.dia
        self.p.sis.avisador.avisar(self._frase("frases_policia", h, ninos=ninos), "normal")

    def _ayudas(self, dias):
        """Quien te echa una mano: quien vive contigo y tu niñera fija. [(nombre, ratos)]"""
        out = []
        pers = self.p.conviviente()
        if pers and AJ("ayuda_pareja"):
            out.append((pers["nombre"], AJ("ayuda_pareja") * dias))
        fija = self.p.sis.ninera_fija
        if fija.activa() and fija.st().hoy.get("viene") and AJ("ayuda_ninera"):
            out.append((fija.persona()["nombre"], AJ("ayuda_ninera") * dias))
        return out

    def devolver(self):
        """Vuelve a por ellos: según los ratos que has pasado con ellos. Devuelve la frase."""
        p, st, c = self.p, self.st(), self.st().contigo
        h, ninos = self._hijo(c["hijo"]), self.contigo()
        st.contigo = {}
        if h is None or not ninos:
            return ""
        t = tiempo(c["tipo"])
        nombres = lista_nombres(ninos)
        hechos = _n(c.get("hechos"))
        ayudas = self._ayudas(max(1, int(t["horas"] // 24))) if hechos else []      # ayudan, pero no te sustituyen
        suma = hechos + sum(x[1] for x in ayudas)
        if suma >= _n(c.get("momentos")) and hechos or not c.get("momentos"):
            clave, hijo, nieto = "frases_bien", AJ("bien_hijo"), t["carino"]
        elif hechos:
            clave, hijo, nieto = "frases_regular", AJ("bien_hijo") / 3.0, t["carino"] / 3.0
        else:
            clave, hijo, nieto = "frases_mal", -AJ("mal_hijo"), -AJ("mal_nieto")
            st.mal[str(h["id"])] = p.dia
        self._carino(h, hijo)
        h["ultimo"] = p.dia
        for n in ninos:
            self._carino(n, nieto)
        p.j.stats["nietos_cuidados"] = p.j.stats.get("nietos_cuidados", 0) + 1
        texto = self._frase(clave, h, ninos=nombres)
        if ayudas and clave == "frases_bien":
            texto += " " + self._frase("frases_ayuda", h, quien=ayudas[0][0], ninos=nombres)
        p.sis.avisos.sonar_y_decir("timbre", texto)
        return texto

    def ratos(self, n):
        """Los ratos que se pueden pasar ahora con ese nieto: [(rato, motivo o cadena vacía)]."""
        p = self.p
        etapa = p.fam_etapa(n)["id"]
        return [(r, tr("ya lo habéis hecho hoy") if (n.get("hoy") or {}).get(r["id"]) == p.dia else "") for r in RATOS if etapa in r["etapas"]]

    def en_casa(self):
        """¿Estás en tu casa, donde están ellos?"""
        p, casa = self.p, self.p.fam_casa_propia()
        if casa is None or casa.mapa != p.mundo.id:
            return False
        x, y = p.pos()
        return abs(casa.x - x) + abs(casa.y - y) < 60

    def pasar_rato(self, n, r):
        """Un rato con él: cariño, y cuenta para cuando vuelvan a por ellos. Devuelve la frase."""
        p, c = self.p, self.st().contigo
        n.setdefault("hoy", {})[r["id"]] = p.dia
        self._carino(n, r["carino"])
        c["hechos"] = _n(c.get("hechos")) + 1
        if r["sonido"]:
            p.son(r["sonido"], cat="interfaz", vol=0.7)
        p.cambiar_animo(2)
        texto = F.huecos(self.azar.choice(r["frases"]), n) if r["frases"] else ""
        if r["minutos"]:
            p.pasar_horas(r["minutos"] / 60.0)
        return texto

    # ------------------------------------------------------------------ lo que haces tú
    def pedir_verlos(self, h, t):
        """Le pides que te los deje. Depende de cómo os llevéis y de cómo fue la última vez. Devuelve (dice que sí, frase)."""
        st = self.st()
        no = self.motivo_cuidar()
        if no:
            return False, no
        if not self._menores(h):
            return False, tr("Primero ve a conocerles.")
        if st.pedido.get(str(h["id"])) == self.p.dia:
            return False, tr("Ya se lo has pedido hoy.")
        st.pedido[str(h["id"])] = self.p.dia
        if self._escarmentado(h):
            return False, self._frase("frases_pedir_mal", h)
        carino = _n(h.get("carino"), 50)
        if carino < AJ("pedir_carino") or self.azar.random() * 100 >= 40 + carino * 0.6 - TIEMPOS.index(t) * 5:
            return False, self._frase("frases_pedir_no", h)
        if st.peticion and str(st.peticion.get("hijo")) == str(h["id"]):
            self._resuelta(tr("Te has ofrecido tú."))
        fin = self._empezar(h, t)
        return True, self._frase("frases_pedir_si", h, ninos=lista_nombres(self.contigo()), cuando=self.cuando(fin))

    def llamar(self, n):
        """Una llamada, una vez al día."""
        p, h = self.p, self.hijo_de(n)
        hoy = n.setdefault("hoy", {})
        if hoy.get("llamada") == p.dia:
            return tr("Hoy ya habéis hablado.")
        hoy["llamada"] = p.dia
        cumple = n.pop("cumple_hoy", None) == p.dia
        self._carino(n, AJ("cumple_llamada") if cumple else AJ("llamar_carino"))
        p.son("movil", cat="interfaz", vol=0.5)
        etapa = p.fam_etapa(n)["id"]
        clave = "frases_cumple_llamada" if cumple else "frases_llamada_bebe" if etapa == "bebe" else "frases_llamada" if etapa == "nino" else "frases_llamada_mayor"
        return F.huecos(AJ.frase(clave, padre=(h or {}).get("nombre", "")), n)

    def _escena(self, titulo, al_acabar):
        estado = {"final": ""}
        e = Ceremonia(self.p, titulo, al_acabar=al_acabar, final=lambda: estado["final"])
        return e, estado

    def _elegir_regalo(self, e, clave, texto, al_elegir):
        """Un momento de la escena: qué le llevas. La última, nada."""
        def tomar(r):
            def f():
                if r[1] and not self.p.pagar_sin_fiar(r[1]):
                    al_elegir(None)
                    return
                al_elegir(r)
            return f
        ops = [(tr("{r}: {e}").format(r=r[0].capitalize(), e=euros(r[1])), "", tomar(r)) for r in _regalos(clave)]
        e.elegir(texto, ops + [(tr("Nada, solo un beso"), "", lambda: al_elegir(None))])

    def conocer(self, n, al_acabar=None):
        """Vas a conocerle: la escena. Con Escape antes del final, no cuenta."""
        p, h = self.p, self.hijo_de(n)
        if p.j.estrellas:
            p.app.son("error")
            p.app.decir(tr("Con la policía buscándote, no es momento."), True)
            return None
        padre = h.get("nombre", "")
        e, estado = self._escena(tr("A conocer a {n}").format(n=n["nombre"]), al_acabar)
        bebe = p.fam_etapa(n)["id"] == "bebe"
        suma = [AJ("conocer_carino")]
        e.paso(0.3, tr("la puerta"), lambda: (e.son("timbre"), e.decir(F.huecos(AJ.frase("frases_conocer" if bebe else "frases_conocer_mayor", padre=padre), n))))

        def regalo():
            def hecho(r):
                if r:
                    suma[0] += r[2]
                    e.decir(tr("{padre} abre el paquete: {r}. «No hacía falta», dice, y no lo suelta.").format(padre=padre, r=r[0]))
            self._elegir_regalo(e, "regalos_nacer", tr("¿Qué le llevas a {n}?").format(n=n["nombre"]), hecho)
        e.paso(1.5, tr("el regalo"), regalo)

        def brazos():
            e.son("bebe_balbuceo" if bebe else "nino_risa", vol=0.7)
            e.decir(F.huecos(AJ.frase("frases_brazos", padre=padre), n) if bebe else F.huecos(tr("{n} te enseña su cuarto, sus juguetes y una piedra que dice que es mágica."), n))
        e.paso(2.0, tr("con {n}").format(n=n["nombre"]), brazos)

        def fin():
            n["visto"] = True
            n.setdefault("hoy", {})["visita"] = p.dia
            self._carino(n, suma[0])
            self._carino(h, suma[0])
            h["ultimo"] = p.dia
            p.cambiar_animo(AJ("hijo_animo"))
            estado["final"] = F.huecos(AJ.frase("frases_conocer_fin"), n)
            if AJ("conocer_minutos"):
                p.pasar_horas(AJ("conocer_minutos") / 60.0)
        e.paso(3.0, tr("la despedida"), fin)
        p.app.abrir(e)
        return e

    def ir_cumple(self, n, al_acabar=None):
        """Su fiesta de cumpleaños, con tu regalo."""
        p = self.p
        e, estado = self._escena(tr("El cumpleaños de {n}").format(n=n["nombre"]), al_acabar)
        llevo = [None]

        def regalo():
            def hecho(r):
                llevo[0] = r
                e.decir(F.huecos(AJ.frase("frases_cumple_ir"), n) if r else tr("Llegas con las manos vacías y los brazos abiertos."))
            self._elegir_regalo(e, "regalos_cumple", tr("¿Qué le llevas a {n}?").format(n=n["nombre"]), hecho)
        e.paso(0.3, tr("el regalo"), regalo)
        e.paso(2.0, tr("las velas"), lambda: (e.son("cumple_fiesta"), e.decir(F.huecos(AJ.frase("frases_cumple_velas"), n))))

        def fin():
            n.pop("cumple_hoy", None)
            self._carino(n, AJ("cumple_carino") + (llevo[0][2] if llevo[0] else 0))
            h = self.hijo_de(n)
            if h:
                self._carino(h, AJ("cumple_llamada"))
                h["ultimo"] = p.dia
            p.cambiar_animo(AJ("hijo_animo") / 2)
            estado["final"] = F.huecos(AJ.frase("frases_cumple_fin", regalo=llevo[0][0]), n) if llevo[0] else F.huecos(tr("{n} te guarda el trozo de tarta más grande."), n)
            if AJ("cumple_minutos"):
                p.pasar_horas(AJ("cumple_minutos") / 60.0)
        e.paso(3.0, tr("los regalos"), fin)
        p.app.abrir(e)
        return e

    def mandar_regalo(self, n, r):
        if r[1] and not self.p.pagar_sin_fiar(r[1]):
            return ""
        n.pop("cumple_hoy", None)
        self._carino(n, AJ("cumple_llamada") + r[2])
        return F.huecos(AJ.frase("frases_cumple_regalo", regalo=r[0]), n)

    def motivo_salir(self, ninos):
        """Por qué no se puede salir ahora con ellos, o cadena vacía."""
        p = self.p
        if p.j.estrellas:
            return tr("con la policía buscándote no es momento de salir con ellos")
        if any((n.get("hoy") or {}).get("salida") == p.dia for n in ninos):
            return tr("ya habéis salido hoy")
        if not FV.AJ("salida_desde") <= p.reloj / 60.0 < FV.AJ("salida_hasta"):
            return tr("ahora no es hora: se sale de {a} a {b}").format(a=FV.AJ.entero("salida_desde"), b=FV.AJ.entero("salida_hasta"))
        h = self.hijo_de(ninos[0])
        if not self.contigo(ninos[0]) and (h is None or self._escarmentado(h) or _n(h.get("carino"), 50) < AJ("salir_carino")):
            return tr("ahora no os lleváis bien con sus padres")
        return ""

    def salir(self, ninos, plan, con_hijos=False, al_acabar=None):
        """Una salida en familia con ellos (familia_vida.salir); con tus hijos pequeños también, si se dice."""
        p = self.p
        todos = list(ninos) + (FV.hijos_para_salir(p) if con_hijos else [])

        def fin():
            if self.st().contigo and any((n.get("hoy") or {}).get("salida") == p.dia and self.contigo(n) for n in ninos):
                self.st().contigo["hechos"] = _n(self.st().contigo.get("hechos")) + 2       # una salida vale por dos ratos
            if al_acabar:
                al_acabar()
        return FV.salir(p, plan, todos, cerca=p.fam_casa_propia(), al_acabar=fin)

    # ------------------------------------------------------------------ en otros sitios
    def arbol(self):
        """Las líneas del árbol de familia (historia_mas.arbol)."""
        if not self.activos():
            return []
        out = []
        for n in self.lista():
            h = self.hijo_de(n)
            out.append(tr("{n}: {que}, de {h}").format(n=n["nombre"], que=que_es(n), h=(h or {}).get("nombre", "")))
        return out

    def para_la_cena(self):
        """Los que vienen a la cena de Nochebuena con sus padres, si os lleváis bien."""
        if not self.activos():
            return []
        return [n["nombre"] for n in self.lista() if n.get("visto") and self.hijo_de(n) and _n(self.hijo_de(n).get("carino"), 50) >= 50]

    def por_contestar(self):
        """En Por contestar, en el móvil: conocerles y sus cumpleaños. Lo de cuidarlos sale por su notificación."""
        if not self.activos():
            return []
        out = []
        for n in self.lista():
            if not n.get("visto"):
                out.append(Peticion("nieto:" + n["id"], tr("Te esperan para que conozcas a {n}").format(n=n["nombre"]), tr("Vas a su casa: un rato corto, con un regalo si quieres."),
                                    abrir=lambda n=n: self.conocer(n)))
            elif n.get("cumple_hoy") == self.p.dia:
                out.append(Peticion("nieto_cumple:" + n["id"], tr("Hoy es el cumpleaños de {n}, {que}").format(n=n["nombre"], que=que_es(n)),
                                    tr("Ir a la fiesta, mandarle un regalo o llamar."), abrir=lambda n=n: self.menu_nieto(n)))
        return out

    # ------------------------------------------------------------------ la herencia y los relevos
    def herederos(self):
        """Para el testamento (vida_sigue.vs_herederos): [(clave, nombre)]."""
        return [("n:" + n["id"], n["nombre"]) for n in self.lista()] if self.activos() else []

    def candidatos(self):
        """Los nietos mayores de edad, que también pueden seguir tu historia (vida_sigue.vs_candidatos)."""
        p = self.p
        if not self.activos():
            return []
        return [{"clave": "n:" + n["id"], "nombre": n["nombre"], "genero": n.get("genero", "h"), "edad": p.vs_anios_hijo(n), "que": que_es(n)}
                for n in self.lista() if p.fam_es_adulto(n)]

    def ficha(self, clave):
        return next((n for n in self.lista() if "n:" + n["id"] == clave), None)

    def _vacia(self):
        st = self.st()
        if st.peticion:
            self._resuelta(tr("Ya no espera respuesta."))
        st.gente, st.espera, st.contigo, st.negado, st.mal, st.pedido = [], {}, {}, {}, {}, {}

    def al_relevo(self, tipo, heredero=None, quita=""):
        """La historia sigue con otra persona: «hijo» (`heredero`, su ficha), «hermano», «pareja» o «nieto» (`quita`, la clave de
        quien eres ahora). Los hijos de quien sigue pasan a ser sus hijos; los demás nietos, de la familia. Devuelve las frases
        de lo que pasa. Se llama después de familia_prota.al_relevo."""
        p, st = self.p, self.st()
        if tipo == "pareja":                                     # sus hijos siguen siendo sus hijos, y sus nietos, sus nietos
            return []
        if heredero is not None and str(heredero.get("id")) in st.espera:
            self.nacer(heredero, callado=True)                   # el bebé que esperaba ya es suyo
        lineas, suyos, otros = [], [], []
        for n in self.lista():
            if heredero is not None and n.get("de") == heredero.get("id"):
                suyos.append(n)
            elif "n:" + n["id"] != quita:
                otros.append(n)
        self._vacia()
        ab = p.j.abuelos                                         # quien se quedaba con los hijos de quien llevabas, ya no
        ab.con, ab.veces, ab.oferta = {}, {}, {}
        if suyos:
            otro = next((n.get("otro") for n in suyos if n.get("otro")), "")
            for n in suyos:
                p.fam()["hijos"].append(self.como_hijo(n))
            lineas.append(F.huecos(AJ.frase("frases_relevo_hijos_varios" if len(suyos) > 1 else "frases_relevo_hijos", ninos=lista_nombres(suyos)), suyos[0]))
            if otro:
                lineas.append(AJ.frase("frases_relevo_ex", pareja=otro))
        fp = p.sis.familia_prota
        rol = "primo" if tipo == "nieto" else "sobrino"
        for n in otros:
            que = parentesco_txt(rol, n.get("genero"))
            x = fp._de_hijo(n, rol, que)
            fp.st().extra = list(fp.st().extra or []) + [x]
        if otros:
            lineas.append(AJ.frase("frases_relevo_sobrinos", ninos=lista_nombres(otros)))
        return [F.huecos(t) for t in lineas]

    def como_hijo(self, n):
        """La ficha de un hijo tuyo hecha con la de un nieto, con otro identificador."""
        p = self.p
        h = {k: v for k, v in n.items() if k not in ("de", "otro", "visto", "cumple_hoy", "cumple_dia")}
        h.update(id=max([int(_n(x.get("id"))) for x in p.fam()["hijos"] if isinstance(x, dict)] + [0]) + 1, pareja="", custodia="tuya", via="familia",
                 medico=p.dia, ultimo=p.dia, hoy={}, cuidado=max(60.0, _n(n.get("cuidado"), 60)))
        return h

    # ------------------------------------------------------------------ los menús
    def resumen(self, h=None):
        return ", ".join(tr("{n} ({edad})").format(n=n["nombre"], edad=self.p.fam_edad_txt(n)) for n in self.lista(h))

    def opciones_familia(self, refrescar):
        """En Tu familia (menus_familia.menu_familia): lo que te piden y tus nietos."""
        if not self.activos():
            return []
        ops, pet = [], self.st().peticion
        h = self._hijo(pet.get("hijo")) if pet else None
        if h is not None:
            ops.append(Opcion(tr("{n} te pide que cuides de {ninos} {tiempo}").format(n=h["nombre"], ninos=lista_nombres(self._menores(h)), tiempo=tiempo(pet["tipo"])["nombre"]),
                              lambda: self.menu_peticion(refrescar), ayuda=tr("Puedes aceptar, ofrecerle menos tiempo o decirle que no. Si no contestas hoy, le sienta peor que un no.")))
        if self.lista():
            ops.append(Opcion(lambda: tr("Tus nietos: {lista}").format(lista=self.resumen()), lambda: self.menu(refrescar=refrescar),
                              ayuda=tr("Conocerles, llamarles, salir con ellos, sus cumpleaños y pedir que te los dejen.")))
        return ops

    def opciones_hijo(self, h, refrescar):
        """En el menú de un hijo mayor (menus_familia.menu_hijo)."""
        if not self.activos() or not self.p.fam_es_adulto(h):
            return []
        e = self.st().espera.get(str(h.get("id")))
        ops = []
        if e:
            dias = max(0, int(e["dia"]) - self.p.dia)
            ops.append(Opcion(F.huecos(tr("{n} espera un bebé: nace en unos {dias} días") if dias > 1 else tr("{n} espera un bebé: nace ya mismo"), h, dias=dias), ayuda=tr("Te avisará.")))
        if self.lista(h):
            ops.append(Opcion(lambda: tr("Sus hijos: {lista}").format(lista=self.resumen(h)), lambda: self.menu(h, refrescar), ayuda=tr("Tus nietos: llamarles, verles y salir con ellos.")))
        return ops

    def _dice(self, f, tras):
        def g():
            t = f()
            if t:
                self.p.app.decir(t, True)
            tras()
        return g

    def menu_peticion(self, refrescar=None):
        """Lo que te pide: aceptar, menos tiempo, que no o pensarlo."""
        app, pet = self.p.app, self.st().peticion
        h = self._hijo(pet["hijo"])
        t = tiempo(pet["tipo"])

        def fin():
            if not self.st().peticion:
                app.cerrar(m)
            if refrescar:
                refrescar()
        ops = [Opcion(tr("Claro que sí, {t}").format(t=t["nombre"]), self._dice(self.aceptar, fin), callado=True,
                      ayuda=tr("Se quedan en tu casa hasta que vuelva. Pasa ratos con ellos: {n} en total basta. Quien vive contigo y tu niñera fija ayudan.").format(n=t["momentos"]))]
        for x in reversed([x for x in TIEMPOS if x["horas"] < t["horas"]]):
            ops.append(Opcion(tr("Solo {t}").format(t=x["nombre"]), self._dice(lambda x=x: self.menos(x), fin), ayuda=tr("Le ofreces menos tiempo. Casi siempre le vale.")))
        ops += [Opcion(tr("Decirle que no puedes"), self._dice(self.negar, fin), ayuda=tr("Lo entiende, pero le duele un poco. Si siempre es que no, más.")),
                Opcion(tr("Pensarlo"), lambda: app.cerrar(m), ayuda=tr("Tienes hasta medianoche."))]
        m = Menu(app, tr("{n} te pide que cuides de {ninos} {tiempo}: {motivo}").format(n=h["nombre"], ninos=lista_nombres(self._menores(h)), tiempo=t["nombre"], motivo=pet["motivo"]), ops)
        app.abrir(m)

    def menu(self, h=None, refrescar=None):
        """Tus nietos, o los de ese hijo."""
        app = self.p.app

        def ops():
            lista = []
            c = self.st().contigo
            if c:
                lista.append(Opcion(tr("{ninos}, en tu casa: {n} vuelve {cuando}").format(ninos=lista_nombres(self.contigo()), n=(self._hijo(c["hijo"]) or {}).get("nombre", ""),
                                                                                       cuando=self.cuando(c["fin"])),
                                    ayuda=tr("Hazles caso: ratos con ellos en casa, o una salida, que vale por dos. Llevas {a} de {b}.").format(a=int(_n(c.get("hechos"))), b=c["momentos"])))
            for n in self.lista(h):
                lista.append(Opcion(lambda n=n: self.linea(n), lambda n=n: self.menu_nieto(n, refresca), ayuda=tr("Intro abre lo que podéis hacer.")))
            for x in ([h] if h is not None else self.padres()):
                if self._menores(x) and not c:
                    lista.append(Opcion(tr("Pedirle a {n} que te deje a {ninos}").format(n=x["nombre"], ninos=lista_nombres(self._menores(x))), lambda x=x: self.menu_pedir(x, refresca),
                                        ayuda=tr("Una vez al día. Depende de cómo os llevéis y de cómo fue la última vez.")))
            return lista + [Opcion(tr("Volver"), lambda: app.cerrar(m))]

        def refresca():
            m.refrescar(False)
            if refrescar:
                refrescar()
        m = Menu(app, tr("Tus nietos") if h is None else tr("Los hijos de {n}").format(n=h.get("nombre", "")), ops)
        app.abrir(m)

    def linea(self, n):
        h = self.hijo_de(n) or {}
        c = _n(n.get("carino"), 50)
        que = (tr("aún no le conoces") if not n.get("visto") else tr("te adora") if c >= 80 else tr("te quiere mucho") if c >= 55 else tr("te quiere") if c >= 30
               else tr("casi no te conoce"))
        t = tr("{n}, {edad}, de {h}: {que}").format(n=n["nombre"], edad=self.p.fam_edad_txt(n), h=h.get("nombre", ""), que=que)
        if n.get("cumple_hoy") == self.p.dia:
            t += ". " + tr("Hoy es su cumpleaños")
        return t

    def menu_pedir(self, h, refrescar):
        app = self.p.app

        def pedir(t):
            def f():
                app.cerrar(m)
                ok, texto = self.pedir_verlos(h, t)
                app.decir(texto, True)
                refrescar()
            return f
        m = Menu(app, tr("¿Cuánto tiempo?"), [Opcion(t["nombre"].capitalize(), pedir(t), callado=True, ayuda=tr("El tiempo que los tendrás contigo.")) for t in TIEMPOS] + [Opcion(tr("Volver"), lambda: app.cerrar(m))])
        app.abrir(m)

    def _menu_regalo(self, n, refrescar):
        app = self.p.app

        def mandar(r):
            def f():
                t = self.mandar_regalo(n, r)
                if t:
                    app.cerrar(m)
                    app.decir(t, True)
                    refrescar()
            return f
        m = Menu(app, tr("¿Qué le mandas a {n}?").format(n=n["nombre"]), [Opcion(tr("{r}: {e}").format(r=r[0].capitalize(), e=euros(r[1])), mandar(r), callado=True, ayuda=tr("Se lo mandas ahora y lo pagas al momento.")) for r in _regalos("regalos_cumple")]
                 + [Opcion(tr("Volver"), lambda: app.cerrar(m))])
        app.abrir(m)

    def _menu_salir(self, n, refrescar):
        """Los planes para salir con él, o con todos los suyos y tus hijos pequeños."""
        p, app = self.p, self.p.app
        ninos = [x for x in self._menores(self.hijo_de(n))] if self.hijo_de(n) else [n]
        no = self.motivo_salir([n])
        if no:
            app.son("error")
            app.decir(no[0].upper() + no[1:] + ".", True)
            return

        def ir(quienes, plan, con):
            def f():
                app.cerrar(m)
                self.salir(quienes, plan, con, refrescar)
            return f

        def ops():
            lista = []
            grupos = [([n], False, tr("con {n}").format(n=n["nombre"]))]
            if len(ninos) > 1:
                grupos.append((ninos, False, tr("con {n}").format(n=lista_nombres(ninos))))
            mios = FV.hijos_para_salir(p)
            if mios:
                grupos.append((ninos, True, tr("con {n}").format(n=lista_nombres(ninos + mios))))
            for quienes, con, txt in grupos:
                todos = quienes + (mios if con else [])
                for plan in FV.planes_para(p, todos):
                    coste = FV.precio(p, plan, todos)
                    lista.append(Opcion(tr("{plan}, {con}").format(plan=plan["nombre"], con=txt) + (": " + euros(coste) if coste else ""), ir(quienes, plan, con), callado=True,
                                        ayuda=tr("Salís todos juntos. Si cuesta algo, lo pagas tú.")))
            return lista + [Opcion(tr("Volver"), lambda: app.cerrar(m))]
        m = Menu(app, tr("Salir con tus nietos"), ops)
        app.abrir(m)

    def menu_nieto(self, n, refrescar=None):
        """Lo que se puede hacer con un nieto."""
        p, app = self.p, self.p.app

        def refresca():
            m.refrescar(False)
            if refrescar:
                refrescar()

        def ops():
            lista = [Opcion(lambda: self.linea(n), ayuda=tr("{que}. Crece como tus hijos, y en casa de los suyos.").format(que=que_es(n).capitalize()))]
            if not n.get("visto"):
                return lista + [Opcion(tr("Ir a conocer a {n}").format(n=n["nombre"]), lambda: self.conocer(n, refresca), callado=True, ayuda=tr("Un rato corto en su casa, con un regalo si quieres.")),
                                Opcion(tr("Volver"), lambda: app.cerrar(m))]
            if n.get("cumple_hoy") == p.dia:
                lista += [Opcion(tr("Ir a su fiesta de cumpleaños"), lambda: self.ir_cumple(n, refresca), callado=True, ayuda=tr("Con un regalo, si quieres. Pasan un par de horas.")),
                          Opcion(tr("Mandarle un regalo"), lambda: self._menu_regalo(n, refresca), ayuda=tr("Si no puedes ir."))]
            if self.contigo(n):
                if self.en_casa():
                    for r, motivo in self.ratos(n):
                        lista.append(Opcion(F.huecos(r["nombre"], n) + (": " + motivo if motivo else ""),
                                            (lambda motivo=motivo: app.decir(motivo.capitalize(), True)) if motivo else self._dice(lambda r=r: self.pasar_rato(n, r), refresca),
                                            callado=not motivo, ayuda=F.huecos(r["ayuda"], n) or None))
                else:
                    casa = p.fam_casa_propia()
                    lista.append(Opcion(tr("Está en tu casa: Intro la marca en el GPS"), lambda: menus_familia._gps(p, casa), ayuda=tr("Allí salen los ratos con {n}.").format(n=n["nombre"])))
            if FV.salidas_activas(p) and not p.fam_es_adulto(n):
                lista.append(Opcion(tr("Salir con {n}").format(n=n["nombre"]), lambda: self._menu_salir(n, refresca), ayuda=tr("Los mismos planes que con tus hijos. Si está en su casa, le recoges y le devuelves.")))
            if not self.contigo(n):
                lista.append(Opcion(tr("Llamar a {n}").format(n=n["nombre"]), self._dice(lambda: self.llamar(n), refresca), callado=True, ayuda=tr("Una vez al día.")))
            return lista + [Opcion(tr("Volver"), lambda: app.cerrar(m))]
        m = Menu(app, n["nombre"], ops)
        app.abrir(m)


def opciones(si_no, lista_p, D):
    con_hijos = D("tener_hijos", "hijos_adultos", cuando=lambda c: c["tener_hijos"] and c["hijos_adultos"] != "no")
    return [lista_p("nietos", tr("Nietos"),
                    {"normal": tr("normal"), "pocos": tr("pocos"), "muchos": tr("muchos"), "no": tr("no")},
                    tr("Un hijo o una hija adulta que vive con su pareja puede tener hijos: tus nietos. Te lo cuenta, vas a conocerles, crecen, cumplen años, les llamas y sales con ellos. "
                       "Están en Tu familia, en Tus nietos. En el testamento se les puede dejar algo, y si sigues la historia como uno de tus hijos, los suyos son tus hijos. "
                       "Con normal, que es lo de serie, llegan de vez en cuando; con pocos o muchos, menos o más; con no, no nacen, y los que ya tengas quedan en pausa. Necesita "
                       "La vida de tus hijos adultos."), depende=con_hijos),
            lista_p("nietos_cuidar", tr("Que te pidan cuidar de tus nietos"),
                    {"a_veces": tr("a veces"), "a_menudo": tr("a menudo"), "no": tr("no")},
                    tr("Tus hijos te piden que cuides de los suyos unas horas, una noche, un día, un fin de semana o unos días. Puedes aceptar, ofrecer menos tiempo o decir que no, que baja "
                       "un poco el cariño. Mientras están en tu casa, pasa ratos con ellos. Con no, no te lo piden, pero tú puedes pedir que te los dejen."),
                    depende=D("tener_hijos", "hijos_adultos", "nietos", cuando=lambda c: c["tener_hijos"] and c["hijos_adultos"] != "no" and c["nietos"] != "no"))]
