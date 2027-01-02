"""Una banda viva (1.8.6, issue 139): los de tu banda son personas, no solo un nombre con rango, paga y lealtad.

- Hablar con cada uno, en su menú de la banda: su historia, su familia, lo que le da miedo y con qué sueña (cada uno lo
  suyo, sacado de los datos y fijo para toda la partida), y cómo está. Una charla al día le acerca a ti.
- Entre ellos se llevan bien o mal: se hacen amigos o se cogen manía, y a veces se pelean y tienes que poner orden (de
  parte de uno, del otro o poniendo paz), cada cosa con su efecto en la lealtad. Dos que se llevan muy bien pueden acabar
  juntos: piden unos días libres para su boda o por un hijo, y si vas, la banda lo agradece.
- La sede está viva: se oye a los tuyos jugar a las cartas, ver el fútbol o la tele, discutir, reír o cocinar, según la
  hora; de madrugada, casi todos duermen.
- Te llaman: para pedirte dinero, ayuda con un problema suyo o consejo, para contarte algo o quejarse de otro, o solo
  para charlar. Cada petición dice qué pide, por qué, hasta cuándo y qué puedes contestar (pagar, decir que no y, si es
  dinero, pedir tiempo una vez), y se contesta desde su notificación del móvil o en Lo que te piden los tuyos. Acaba
  siempre: pagada, rechazada, caducada (se lo toma como un no) o cancelada, si quien la pedía ya no está en tu banda o
  su problema se arregla solo; al acabar sale de la lista y su notificación dice cómo terminó.
- Opinan de lo que haces: si matas a gente que no se mete con nadie o si repartes bien el botín. Si les tratas mal,
  se van, y alguno monta su propia banda en tu contra.
- Momentos juntos, desde la sede: una cena, ver el fútbol o una noche de discoteca. Y los de siempre: las fiestas, los
  cumpleaños y los funerales (funeraria.py).

El romance dentro de la banda está en banda_romance.py, las tareas nuevas en banda_tareas.py y quien conduce por ti en
banda_chofer.py. Opción «Una banda viva» (Opciones, Tu banda, tu armero y tu taller de armas), con «Llamadas de los tuyos».
Solo sin conexión. Subsistema p.sis.banda_viva; el estado en j.banda_viva (estado_evolucion.py).
"""
import random

from . import contenido
from .i18n import tr
from . import nucleo_lealtad as NL, modo_banda
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Menu, Opcion
from .formato import euros
from . import gente

AJ = Ajustes("banda_viva", {
    "charla_lealtad": 2, "deriva": 4, "amigos": 60, "pelea_bajo": -60, "pelea_pct": 15, "pareja_alto": 85, "pareja_pct": 4,
    "boda_dias": 2, "boda_regalo": 300, "boda_lealtad": 5, "hijo_dias": 5, "parte_lealtad": 8, "paz_lealtad": 2, "ignorar_lealtad": 6,
    "llamada_pct": 25, "llamadas_dia": 1, "plazo_horas": 24, "dinero_min": 100, "dinero_max": 600, "ayuda_precio": 400,
    "dar_lealtad": 8, "negar_lealtad": 6, "consejo_lealtad": 4, "matar_lealtad": 3, "botin_lealtad": 4,
    "propia_lealtad": 15, "propia_pct": 35, "cena_precio": 40, "futbol_precio": 15, "disco_precio": 60, "momento_lealtad": 4,
    "momento_relacion": 6, "momento_dias": 3, "vida_cada": 25, "tiempo_horas": 24, "tiempo_lealtad": 1, "arregla_pct": 20,
}, {
    "historias": [tr("Creció en el puerto, descargando barcos con su padre desde los catorce."), tr("Se crio con su abuela en un piso de los bloques; no conoció a su madre."),
                  tr("Estuvo a punto de ser boxeador, hasta que una lesión lo dejó todo en nada."), tr("Llegó a la ciudad con una mochila y sin conocer a nadie."),
                  tr("Trabajó en un taller hasta que el dueño lo cerró y se quedó en la calle."), tr("Pasó un año dentro por algo que dice que no hizo."),
                  tr("Estudió algo en la universidad; nunca cuenta por qué lo dejó."), tr("Es de una familia de pescadores de Villaseca; el mar no era lo suyo.")],
    "familias": [tr("Tiene una hermana pequeña que estudia y a la que manda dinero."), tr("Su madre está enferma y la cuida como puede."),
                 tr("Tiene un hijo que vive con su ex y que ve los domingos."), tr("No se habla con su familia desde hace años."),
                 tr("Sus padres creen que trabaja en un almacén."), tr("Tiene un hermano en la policía, y eso le quita el sueño.")],
    "miedos": [tr("Le da miedo acabar dentro otra vez."), tr("Le da miedo que a su familia le pase algo por su culpa."), tr("Le dan miedo los perros desde niño."),
               tr("Le da miedo quedarse solo."), tr("Le da miedo el mar, aunque nunca lo dice."), tr("Le da miedo que le falles.")],
    "suenos": [tr("Sueña con abrir un bar en la playa."), tr("Sueña con comprarle una casa a su madre."), tr("Sueña con dejarlo todo y viajar."),
               tr("Sueña con ser alguien en la ciudad, alguien a quien se respete."), tr("Sueña con tener un barco propio."), tr("Sueña con un taller de coches suyo.")],
    "frases_bien": [tr("«Bien, jefe. Aquí estamos»."), tr("«Contento. Esto marcha»."), tr("«Tirando, como siempre»."), tr("«Mejor desde que estoy contigo»."),
                    tr("«Un poco cansado, pero bien»."), tr("«Con ganas de que pase algo»."), tr("«Bien. Gracias por preguntar, de verdad»."),
                    tr("«Hoy no es mi mejor día, pero tira»."), tr("«Bien. Hoy he llamado a mi familia»."), tr("«Bien. Esperando órdenes»."),
                    tr("«Bien, jefa. Aquí estamos»."), tr("«Contenta. Esto marcha, jefa»."), tr("«Un poco cansada, pero bien, jefa»."),
                    tr("«Mejor desde que estoy contigo, jefa»."), tr("«Bien. Esperando órdenes, jefa»."), tr("«Tranquila, jefa. Todo en orden».")],
    "frases_mal": [tr("«No muy bien. Siento que no cuentas conmigo»."), tr("«Quemado. Muy quemado»."), tr("«Pues mal, la verdad. Y tú lo sabes»."),
                   tr("«Me lo estoy pensando, jefe. Si sigo o no»."), tr("«No me hables ahora».")],
    "frases_pelea": [tr("{a} y {b} se han liado a gritos en la sede y casi llegan a las manos. Esperan que pongas orden. En el móvil, Lo que te piden los tuyos.")],
    "frases_pelea_sola": [tr("Nadie puso orden entre {a} y {b}: {a} le ha partido la cara a {b}, que estará de baja unos días. Los dos te lo echan en cara.")],
    "frases_parte_uno": [tr("Te pones de parte de {a}. {b} se lo toma fatal.")],
    "frases_paz": [tr("Les sientas a los dos y pones paz. No quedan amigos, pero se aguantan.")],
    "frases_amigos": [tr("{a} y {b} se han hecho inseparables.")],
    "frases_pareja": [tr("{a} y {b} están juntos. Se veía venir.")],
    "frases_boda": [tr("{a} y {b} se casan y te piden {d} días libres. Están invitando a toda la banda. En el móvil, Lo que te piden los tuyos.")],
    "frases_boda_vas": [tr("Vas a la boda de {a} y {b} y les regalas {euros}. Toda la banda lo celebra.")],
    "frases_boda_no": [tr("No vas a la boda de {a} y {b}. Lo notan.")],
    "frases_hijo": [tr("{a} y {b} han tenido un bebé. Se toman unos días.")],
    "frases_llama": [tr("Te llama {n}:")],
    "frases_dinero": [tr("«Jefe, necesito {euros}. Es para algo de casa. Te lo devuelvo, de verdad»."), tr("«¿Me podrías adelantar {euros}? Lo estoy pasando mal»."),
                      tr("«Jefa, necesito {euros}. Es para algo de casa. Te lo devuelvo, de verdad»."), tr("«Jefa, ¿me podrías adelantar {euros}? Lo estoy pasando mal».")],
    "frases_ayuda": [tr("«Tengo un problema: {problema} ¿Me echas una mano? Serían {euros}»."), tr("«No sé a quién acudir. {problema} Con {euros} se arregla»."),
                     tr("«Jefa, tengo un problema: {problema} ¿Me echas una mano? Serían {euros}».")],
    "problemas": [tr("a mi madre le han subido el alquiler y la quieren echar."), tr("mi hermano debe dinero a gente peligrosa."), tr("mi hijo necesita unas gafas y un dentista."),
                  tr("me han robado el coche y lo necesito para todo."), tr("tengo que pagar un abogado por una multa vieja.")],
    "arreglos": [tr("a mi madre le han dejado quedarse en el piso."), tr("mi hermano ha llegado a un trato con los que le reclamaban."),
                 tr("la seguridad social le paga las gafas y el dentista al niño."), tr("la policía ha encontrado mi coche y ya lo tengo."),
                 tr("el abogado me ha arreglado lo de la multa sin cobrarme.")],
    "frases_plazo": [tr("Tienes hasta el día {dia} a las {hora} para contestar: {acciones}.")],
    "frases_donde": [tr("Se contesta en el móvil, desde Notificaciones o en Lo que te piden los tuyos.")],
    "frases_sin_dinero": [tr("No tienes {euros}. Puedes pedirle tiempo o decirle que no.")],
    "frases_tiempo": [tr("Le pides unos días a {n}. «Vale, pero no te olvides». Tienes hasta el día {dia} a las {hora}.")],
    "frases_caduca": [tr("No le has contestado a {n} a tiempo: se lo toma como un no.")],
    "frases_cancelada": [tr("{n} ya no está en tu banda: lo que te pedía queda cancelado.")],
    "frases_arreglado": [tr("Te escribe {n}: «Olvídalo, jefe: {arreglo}». Ya no necesita el dinero."),
                         tr("Te escribe {n}: «Olvídalo, jefa: {arreglo}». Ya no necesita el dinero.")],
    "frases_consejo": [tr("«Necesito un consejo. {duda}»"), tr("«Tú que sabes de esto: {duda}»")],
    "dudas": [tr("¿Le digo a mi familia a qué me dedico?"), tr("¿Me compro un coche o ahorro?"), tr("¿Vuelvo con mi ex?"), tr("¿Dejo de fumar de una vez?"),
              tr("¿Me mudo a otro barrio?")],
    "frases_cuenta": [tr("«Te llamo para contarte una cosa: he visto a los de {banda} rondando por {barrio}. Ojo»."), tr("«Solo quería decirte que hoy ha sido un buen día»."),
                      tr("«Me he enterado de que la policía anda preguntando por la banda. Cuidado»."), tr("«Ayer vi a tu ex por el centro. Por si te interesa».")],
    "frases_queja": [tr("«Jefe, tengo que decírtelo: {otro} no da palo al agua y cobra lo mismo que yo»."), tr("«{otro} va diciendo cosas de ti por ahí. Que lo sepas».")],
    "frases_charla": [tr("«Nada, jefe, solo llamaba para saber cómo estás»."), tr("«¿Has visto el partido de ayer? Vaya golazo»."), tr("«Te llamo porque me aburro, para qué te voy a engañar»."),
                      tr("«Jefa, nada, solo llamaba para saber cómo estás».")],
    "frases_dar": [tr("Se lo das. {n} no lo olvidará.")],
    "frases_negar": [tr("Le dices que no. {n} cuelga sin decir nada.")],
    "frases_consejo_si": [tr("Le das tu consejo. Te lo agradece.")],
    "frases_queja_escuchas": [tr("Le escuchas. {n} se queda más tranquilo; {otro}, si se entera, no tanto.")],
    "frases_queja_cortas": [tr("Le cortas: no quieres chismes. {n} se calla.")],
    "frases_matar": [tr("{n} no dice nada, pero no le ha gustado lo que acabas de hacer."), tr("A {n} se le ha quedado mala cara: eso no era necesario.")],
    "frases_matar_le_gusta": [tr("{n} sonríe: así se hacen las cosas.")],
    "frases_botin_bien": [tr("La banda está contenta con el reparto.")],
    "frases_botin_mal": [tr("A los tuyos no les ha gustado el reparto: se lo quedas casi todo.")],
    "frases_se_va_propia": [tr("{n} se ha ido de la banda y se lleva a algunos con él: monta la suya, en tu contra.")],
    "frases_cena": [tr("Cenáis juntos en la sede: risas, historias y algún brindis. La banda sale más unida.")],
    "frases_futbol": [tr("Veis el fútbol juntos en la sede. Gritos, cerveza y un gol en el último minuto.")],
    "frases_disco": [tr("Os vais de discoteca toda la banda. Una noche para recordar.")],
    "frases_momento_pronto": [tr("Hace poco que hicisteis algo juntos. Dentro de unos días.")],
    "frases_vida_noche": [tr("Casi todos duermen. Se oye roncar a {n}."), tr("La sede está en silencio; {n} vela con la tele bajita.")],
    "frases_vida": [tr("{n} y {m} juegan a las cartas."), tr("Están viendo el fútbol: {n} grita al árbitro."), tr("{n} cocina algo que huele de maravilla."),
                    tr("{n} y {m} discuten por una tontería."), tr("{n} cuenta un chiste y se ríen todos."), tr("{n} ve la tele tumbado en el sofá.")],
}, cero=("pelea_pct", "pareja_pct", "boda_regalo", "llamada_pct", "matar_lealtad", "botin_lealtad", "propia_pct", "cena_precio", "futbol_precio", "disco_precio",
         "tiempo_lealtad", "arregla_pct"))

# El sonido de cada escena de la sede (frases_vida, en el mismo orden): los sonidos que ya tiene el juego.
_SONIDOS_VIDA = ["mesa_barajar", "estadio_gol", "cocina_freir", "grito_hombre", "risa", "tele_concurso"]
_AZAR = random.Random()                                         # lo de cada rato no toca el azar del resto del juego
LLAMADAS = ("dinero", "ayuda", "consejo", "cuenta", "queja", "charla")
CON_DINERO = ("dinero", "ayuda")                                  # las peticiones que se pagan, y a las que se les puede pedir tiempo


def uid(x):
    """El identificador de una petición, el mismo en la lista y en su notificación (las de partidas anteriores no lo llevan)."""
    return str(x.get("uid") or "{t}:{i}:{o}:{h}".format(t=x.get("tipo"), i=x.get("id"), o=x.get("otro"), h=x.get("hasta")))


def _hora(minuto):
    m = int(minuto) % 1440
    return "%d:%02d" % (m // 60, m % 60)


def _cfg(p, k, serie):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


def _par(a, b):
    a, b = sorted((int(a), int(b)))
    return "{a}-{b}".format(a=a, b=b)


def _de(lista, f, k):
    """Lo de la lista que le toca a esta persona, siempre lo mismo."""
    return lista[random.Random("{k}:{i}:{n}".format(k=k, i=f.get("id"), n=f.get("n"))).randrange(len(lista))] if lista else ""


@registrar
class BandaViva(Subsistema):
    nombre = "banda_viva"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)
        eventos.escuchar("tiempo", self._al_tiempo)
        self._t_vida = 0.0

    def activo(self):
        p = self.p
        return _cfg(p, "banda_viva", True) is not False and contenido.permite(p, "banda_viva") and hasattr(p, "bp_activa") and p.bp_de_verdad()

    def fichas(self):
        return [f for f in self.p.banda_fichas()]

    def ficha(self, fid):
        return next((f for f in self.p.banda_fichas() if str(f.get("id")) == str(fid)), None)

    # ------------------------------------------------------------------ quién es cada uno
    def historia(self, f):
        return _de(AJ.lista("historias"), f, "historia")

    def familia(self, f):
        return _de(AJ.lista("familias"), f, "familia")

    def miedo(self, f):
        return _de(AJ.lista("miedos"), f, "miedo")

    def sueno(self, f):
        return _de(AJ.lista("suenos"), f, "sueno")

    def como_esta(self, f):
        if int(f.get("lealtad", 50)) < 35:
            return random.choice(AJ.lista("frases_mal"))
        return random.choice([x for x in AJ.lista("frases_bien") if (("jefa" in x) == (self.p.j.genero == "m")) or ("jefe" not in x and "jefa" not in x)]
                             or AJ.lista("frases_bien"))

    def charlar(self, f):
        """Una charla al día le acerca a ti (y cuenta como trato para la lealtad de capo.py)."""
        p = self.p
        trato = f.setdefault("trato", {})
        if trato.get("charla") != p.dia:
            trato["charla"] = p.dia
            NL.poner(self.p, f, min(100, int(f.get("lealtad", 50)) + AJ.entero("charla_lealtad")))

    def opciones_ficha(self, f, hablar):
        """Lo que se puede hablar con alguien de tu banda (en su menú de la banda)."""
        if not self.activo():
            return []

        def decir(fn):
            def g():
                self.charlar(f)
                hablar(fn(f))
            return g
        ops = [Opcion(tr("Preguntarle cómo está"), decir(self.como_esta), ayuda=tr("Una charla al día le acerca a ti.")),
               Opcion(tr("Que te cuente su historia"), decir(self.historia), ayuda=tr("De dónde viene y cómo ha llegado hasta aquí.")),
               Opcion(tr("Preguntarle por su familia"), decir(self.familia), ayuda=tr("Quién le espera en casa, si alguien le espera."))]
        if not self.p.sis.pareja_dia.es_pareja(f):               # con tu pareja, sus sueños y sus miedos son otra conversación (pareja_dia.py)
            ops += [Opcion(tr("Preguntarle qué le da miedo"), decir(self.miedo), ayuda=tr("Lo que no le cuenta a nadie.")),
                    Opcion(tr("Preguntarle con qué sueña"), decir(self.sueno), ayuda=tr("Lo que haría si todo saliera bien."))]
        ops += [Opcion(tr("Cómo se lleva con los demás"), lambda: hablar(self.relaciones_txt(f)), ayuda=tr("Sus amigos y sus roces dentro de la banda."))]
        return ops

    # ------------------------------------------------------------------ entre ellos
    def relacion(self, a, b):
        return float(self.j.banda_viva.relaciones.get(_par(a["id"], b["id"]), 0.0))

    def cambiar_relacion(self, a, b, d):
        st = self.j.banda_viva
        k = _par(a["id"], b["id"])
        st.relaciones[k] = max(-100.0, min(100.0, float(st.relaciones.get(k, 0.0)) + d))
        return st.relaciones[k]

    def pareja_de(self, f):
        for a, b in self.j.banda_viva.parejas:
            if str(a) == str(f.get("id")):
                return self.ficha(b)
            if str(b) == str(f.get("id")):
                return self.ficha(a)
        return None

    def relaciones_txt(self, f):
        amigos, roces = [], []
        for o in self.fichas():
            if o is f:
                continue
            r = self.relacion(f, o)
            if r >= AJ("amigos"):
                amigos.append(o["n"])
            elif r <= AJ("pelea_bajo") / 2.0:
                roces.append(o["n"])
        pareja = self.pareja_de(f)
        partes = []
        if pareja is not None:
            partes.append(tr("Está con {n}.").format(n=pareja["n"]))
        partes.append(tr("Se lleva muy bien con {l}.").format(l=", ".join(amigos)) if amigos else tr("No tiene grandes amigos en la banda."))
        if roces:
            partes.append(tr("No traga a {l}.").format(l=", ".join(roces)))
        return " ".join(partes)

    def _deriva(self, azar):
        """Cada día, la relación entre los tuyos se mueve un poco; lo que pasa juntos la mueve más."""
        st = self.j.banda_viva
        fichas = self.fichas()
        vivos = {_par(a["id"], b["id"]) for i, a in enumerate(fichas) for b in fichas[i + 1:]}
        st.relaciones = {k: v for k, v in st.relaciones.items() if k in vivos}
        st.parejas = [x for x in st.parejas if self.ficha(x[0]) is not None and self.ficha(x[1]) is not None]
        avisos = []
        if len(fichas) < 2:
            return avisos
        for _ in range(min(6, len(fichas))):
            a, b = azar.sample(fichas, 2)
            antes = self.relacion(a, b)
            ahora = self.cambiar_relacion(a, b, azar.uniform(-AJ("deriva"), AJ("deriva") * 1.2))
            if antes < AJ("amigos") <= ahora:
                avisos.append(AJ.frase("frases_amigos", a=a["n"], b=b["n"]))
            if not NL.mutuos(self.p, a, b) and ahora <= AJ("pelea_bajo") and azar.random() * 100 < AJ("pelea_pct") and not self._aviso("pelea", a, b):
                self._nuevo_aviso("pelea", a, otro=b, texto=AJ.frase("frases_pelea", a=a["n"], b=b["n"]))
            if ahora >= AJ("pareja_alto") and self.pareja_de(a) is None and self.pareja_de(b) is None and azar.random() * 100 < AJ("pareja_pct") \
                    and not self.p.sis.banda_romance.es_tuyo(a) and not self.p.sis.banda_romance.es_tuyo(b):
                st.parejas.append([a["id"], b["id"]])
                avisos.append(AJ.frase("frases_pareja", a=a["n"], b=b["n"]))
        for x, y in list(st.parejas):
            a, b = self.ficha(x), self.ficha(y)
            if a is None or b is None:
                continue
            if azar.random() * 100 < AJ("pareja_pct") / 2.0 and not self._aviso("boda", a, b):
                self._nuevo_aviso("boda", a, otro=b, texto=AJ.frase("frases_boda", a=a["n"], b=b["n"], d=AJ.entero("boda_dias")))
            elif azar.random() * 100 < AJ("pareja_pct") / 4.0:
                for z in (a, b):
                    z["baja"] = max(int(z.get("baja", 0) or 0), self.p.dia + AJ.entero("hijo_dias"))
                self.p.son("bebe_llanto", cat="interfaz", vol=0.5)
                avisos.append(AJ.frase("frases_hijo", a=a["n"], b=b["n"]))
        return avisos

    # ------------------------------------------------------------------ lo que te piden
    def _aviso(self, tipo, a, b=None):
        return any(x["tipo"] == tipo and str(x["id"]) == str(a["id"]) and (b is None or str(x.get("otro")) == str(b["id"])) for x in self.j.banda_viva.avisos)

    def _nuevo_aviso(self, tipo, f, otro=None, texto="", **kw):
        """Una petición de uno de los tuyos: se dice entera (qué pide, hasta cuándo y qué puedes contestar) y queda en
        Notificaciones con su acción y en Lo que te piden los tuyos."""
        p = self.p
        if tipo == "romance" and not NL.romance_permitido(p, f):
            return None
        x = {"tipo": tipo, "id": f["id"], "n": f.get("n", ""), "otro": otro["id"] if otro else None, "texto": texto,
             "hasta": p.dia * 1440 + int(p.reloj) + AJ.entero("plazo_horas") * 60}
        x.update(kw)
        x["uid"] = "{d}.{r}.{i}.{t}.{k}".format(d=p.dia, r=int(p.reloj), i=f["id"], t=tipo, k=len(self.j.banda_viva.avisos))
        self.j.banda_viva.avisos.append(x)
        p.son("movil", cat="interfaz", vol=0.7)
        completo = self.texto_peticion(x)
        p.decir(completo)
        p.sis.movil.peticion(completo, self.nombre, x["uid"])
        return x

    def plazo_txt(self, x):
        hasta = int(x.get("hasta", 0))
        return AJ.frase("frases_plazo", dia=hasta // 1440, hora=_hora(hasta), acciones="; ".join(t for t, _ in self.opciones_aviso(x)))

    def texto_peticion(self, x):
        """Lo que se dice y se guarda de una petición: lo que pide, hasta cuándo, qué se puede contestar y dónde."""
        partes = [x.get("texto", ""), self.plazo_txt(x)]
        if x.get("tipo") not in ("pelea", "boda"):              # esas dos ya dicen en su frase dónde se contestan
            partes.append(AJ.frase("frases_donde"))
        return " ".join(t for t in partes if t)

    def quedan_txt(self, x):
        falta = int(x.get("hasta", 0)) - (self.p.dia * 1440 + int(self.p.reloj))
        if falta <= 60:
            return tr("queda menos de una hora")
        return tr("quedan {h} horas").format(h=falta // 60)

    def _acabar(self, x, estado):
        """La petición termina: sale de la lista y su notificación dice cómo acabó."""
        st = self.j.banda_viva
        if x in st.avisos:
            st.avisos.remove(x)
        self.p.sis.movil.resuelta(self.nombre, uid(x), estado)
        return estado

    def peticion(self, ref):
        return next((x for x in self.j.banda_viva.avisos if uid(x) == str(ref)), None)

    def abrir_peticion(self, ref, al_resolver=None):
        """Desde la notificación del móvil: abre lo que se puede contestar. False si ya no espera respuesta."""
        x = self.peticion(ref)
        if x is None:
            return False
        if self.ficha(x["id"]) is None:
            self.p.app.decir(self._acabar(x, AJ.frase("frases_cancelada", n=x.get("n") or tr("Quien te lo pedía"))), True)
            return True
        self.menu_peticion(x, al_resolver)
        return True

    def _llamar(self, azar):
        p, st = self.p, self.j.banda_viva
        modo = _cfg(p, "llamadas_banda", "todas")
        if modo == "no" or st.llamadas_hoy >= AJ.entero("llamadas_dia"):
            return
        if azar.random() * 100 >= AJ("llamada_pct") * (0.5 if modo == "pocas" else 1.0):
            return
        libres = [f for f in self.fichas() if int(f.get("baja", 0) or 0) < p.dia and not f.get("detenido")]
        if not libres:
            return
        f = azar.choice(libres)
        tipo = azar.choice(LLAMADAS)
        st.llamadas_hoy += 1
        cab = AJ.frase("frases_llama", n=f["n"])
        jefa = p.j.genero == "m"

        def frase(clave, **kw):
            lista = [x for x in AJ.lista(clave) if ("Jefa" in x or "jefa" in x) == jefa] or AJ.lista(clave)
            return azar.choice(lista).format(**kw) if lista else ""
        if tipo == "dinero":
            n = azar.randint(*sorted((AJ.entero("dinero_min"), AJ.entero("dinero_max"))))
            return self._nuevo_aviso("dinero", f, texto=cab + " " + frase("frases_dinero", euros=euros(n)), euros=n)
        if tipo == "ayuda":
            problemas = AJ.lista("problemas")
            i = azar.randrange(len(problemas)) if problemas else -1
            n = AJ.entero("ayuda_precio")
            return self._nuevo_aviso("ayuda", f, texto=cab + " " + frase("frases_ayuda", problema=problemas[i] if problemas else "", euros=euros(n)), euros=n, problema=i)
        if tipo == "consejo":
            duda = azar.choice(AJ.lista("dudas")) if AJ.lista("dudas") else ""
            return self._nuevo_aviso("consejo", f, texto=cab + " " + frase("frases_consejo", duda=duda))
        if tipo == "queja":
            otros = [o for o in self.fichas() if o is not f]
            if otros:
                o = azar.choice(otros)
                return self._nuevo_aviso("queja", f, otro=o, texto=cab + " " + frase("frases_queja", otro=o["n"]))
        p.son("movil", cat="interfaz", vol=0.7)
        if tipo == "cuenta":
            barrio = ""
            try:
                barrio = p.mundo.barrio(*p.pos())["nombre"]
            except (AttributeError, KeyError, TypeError, ValueError):
                pass
            bandas = [b for b in gente.nombres_bandas() if b != p.j.banda_nombre]
            p.decir(cab + " " + frase("frases_cuenta", banda=azar.choice(bandas) if bandas else "", barrio=barrio))
        else:
            p.decir(cab + " " + frase("frases_charla"))
        self.charlar(f)

    def opciones_aviso(self, x):
        """Las respuestas posibles a lo que te pide uno de los tuyos: [(texto, cómo)]."""
        t = x["tipo"]
        if t == "romance":
            return self.p.sis.banda_romance.opciones_aviso(x)          # alguien de tu banda se lanza (banda_romance.py)
        if t in CON_DINERO:
            ops = [(tr("Dárselo: {e}").format(e=euros(x.get("euros", 0))), "dar"), (tr("Decirle que no"), "negar")]
            if not x.get("prorroga"):
                ops.append((tr("Pedirle tiempo: {h} horas más").format(h=AJ.entero("tiempo_horas")), "tiempo"))
            return ops
        if t == "consejo":
            return [(tr("Que sí, que lo haga"), "si"), (tr("Que mejor no"), "no"), (tr("Que lo piense con calma"), "calma")]
        if t == "queja":
            return [(tr("Escucharle"), "escuchar"), (tr("Cortarle: nada de chismes"), "cortar")]
        if t == "pelea":
            a, b = self.ficha(x["id"]), self.ficha(x.get("otro"))
            return [(tr("De parte de {n}").format(n=a["n"] if a else ""), "a"), (tr("De parte de {n}").format(n=b["n"] if b else ""), "b"), (tr("Poner paz"), "paz")]
        if t == "boda":
            return [(tr("Ir a la boda y hacerles un regalo: {e}").format(e=euros(AJ.entero("boda_regalo"))), "ir"), (tr("No ir"), "no")]
        return []

    def resolver(self, x, como):
        """Contesta una petición. Lo que la termina la quita de la lista y lo apunta en su notificación; pagar sin dinero
        o pedir tiempo la dejan esperando. Una ya resuelta no se vuelve a pagar."""
        if x not in self.j.banda_viva.avisos:
            return tr("Eso ya está resuelto.")
        texto = self._resolver(x, como)
        if x in self.j.banda_viva.avisos and not (x["tipo"] in CON_DINERO and como in ("dar", "tiempo") and x.get("esperando")):
            self._acabar(x, texto)
        x.pop("esperando", None)
        return texto

    def _resolver(self, x, como):
        p = self.p
        f = self.ficha(x["id"])
        if f is None:
            return AJ.frase("frases_cancelada", n=x.get("n") or tr("Quien te lo pedía"))
        t = x["tipo"]
        if t == "romance":
            return p.sis.banda_romance.resolver(x, como)
        sube = lambda q, n: NL.poner(p, q, max(0, min(100, int(q.get("lealtad", 50)) + n)))
        if t in CON_DINERO:
            if como == "tiempo" and not x.get("prorroga"):
                x["prorroga"], x["esperando"] = True, True
                x["hasta"] = int(x.get("hasta", 0)) + AJ.entero("tiempo_horas") * 60
                sube(f, -AJ.entero("tiempo_lealtad"))
                for n in p.sis.movil.st().notifs:                  # la notificación sigue esperando, con el plazo nuevo
                    if n.get("accion", {}).get("ref") == uid(x):
                        n["t"] = self.texto_peticion(x)
                return AJ.frase("frases_tiempo", n=f["n"], dia=int(x["hasta"]) // 1440, hora=_hora(x["hasta"]))
            if como == "dar":
                n = int(x.get("euros", 0))
                if p.j.dinero + p.j.banco < n:
                    x["esperando"] = True
                    p.app.son("error")
                    return AJ.frase("frases_sin_dinero", euros=euros(n))
                quita = min(p.j.dinero, n)
                p.j.dinero -= quita
                p.j.banco -= n - quita
                sube(f, AJ.entero("dar_lealtad") + (3 if t == "ayuda" else 0))
                p.son("dinero", cat="interfaz", vol=0.5)
                return AJ.frase("frases_dar", n=f["n"])
            sube(f, -AJ.entero("negar_lealtad"))
            return AJ.frase("frases_negar", n=f["n"])
        if t == "consejo":
            sube(f, AJ.entero("consejo_lealtad"))
            self.charlar(f)
            return AJ.frase("frases_consejo_si")
        if t == "queja":
            o = self.ficha(x.get("otro"))
            if como == "escuchar":
                sube(f, 2)
                if o is not None:
                    self.cambiar_relacion(f, o, -10)
                return AJ.frase("frases_queja_escuchas", n=f["n"], otro=o["n"] if o else "")
            sube(f, -2)
            return AJ.frase("frases_queja_cortas", n=f["n"])
        if t == "pelea":
            o = self.ficha(x.get("otro"))
            if o is None:
                return ""
            if como in ("a", "b"):
                gana, pierde = (f, o) if como == "a" else (o, f)
                sube(gana, AJ.entero("parte_lealtad"))
                sube(pierde, -AJ.entero("parte_lealtad"))
                self.cambiar_relacion(f, o, -10)
                return AJ.frase("frases_parte_uno", a=gana["n"], b=pierde["n"])
            sube(f, AJ.entero("paz_lealtad"))
            sube(o, AJ.entero("paz_lealtad"))
            self.cambiar_relacion(f, o, 40)
            return AJ.frase("frases_paz")
        if t == "boda":
            o = self.ficha(x.get("otro"))
            for z in (f, o):
                if z is not None:
                    z["baja"] = max(int(z.get("baja", 0) or 0), p.dia + AJ.entero("boda_dias"))
            if como == "ir" and p.j.dinero + p.j.banco >= AJ.entero("boda_regalo"):
                n = AJ.entero("boda_regalo")
                quita = min(p.j.dinero, n)
                p.j.dinero -= quita
                p.j.banco -= n - quita
                for z in self.fichas():
                    sube(z, AJ.entero("boda_lealtad"))
                p.son("cumple_fiesta", cat="interfaz")
                return AJ.frase("frases_boda_vas", a=f["n"], b=o["n"] if o else "", euros=euros(n))
            for z in (f, o):
                if z is not None:
                    sube(z, -AJ.entero("boda_lealtad"))
            return AJ.frase("frases_boda_no", a=f["n"], b=o["n"] if o else "")
        return ""

    def _caducar(self):
        """Lo que nadie decide a tiempo: una pelea sin parar acaba mal, y lo demás se lo toman como un no. Lo de quien ya
        no está en tu banda se cancela. Cada una lo dice y lo apunta en su notificación."""
        p, st = self.p, self.j.banda_viva
        ahora = p.dia * 1440 + int(p.reloj)
        for x in list(st.avisos):
            f, o = self.ficha(x["id"]), self.ficha(x.get("otro"))
            if f is None:
                p.decir(self._acabar(x, AJ.frase("frases_cancelada", n=x.get("n") or tr("Quien te lo pedía"))))
                continue
            if x["tipo"] == "romance" and not NL.romance_permitido(p, f):
                self._acabar(x, tr("Esa persona no está disponible."))
                continue
            if int(x.get("hasta", 0)) >= ahora:
                continue
            if x["tipo"] == "pelea" and o is not None:
                if NL.mutuos(p, f, o) or NL.protegido(p, o):
                    self._acabar(x, AJ.frase("frases_paz"))
                    continue
                o["baja"] = max(int(o.get("baja", 0) or 0), p.dia + 2)
                for z in (f, o):
                    NL.poner(self.p, z, max(0, int(z.get("lealtad", 50)) - AJ.entero("ignorar_lealtad")))
                p.decir(self._acabar(x, AJ.frase("frases_pelea_sola", a=f["n"], b=o["n"])))
            elif x["tipo"] == "boda":
                p.decir(self.resolver(x, "no"))
            elif x["tipo"] == "romance":
                p.decir(self._acabar(x, p.sis.banda_romance.resolver(x, "no")))
            else:
                NL.poner(self.p, f, max(0, int(f.get("lealtad", 50)) - AJ.entero("ignorar_lealtad") // 2))
                p.decir(self._acabar(x, AJ.frase("frases_caduca", n=f["n"])))

    def _arreglos(self, azar):
        """Cada día, el problema por el que alguien te pedía ayuda puede arreglarse solo: la petición se cancela."""
        p, st = self.p, self.j.banda_viva
        arreglos = AJ.lista("arreglos")
        for x in [x for x in st.avisos if x["tipo"] == "ayuda" and isinstance(x.get("problema"), int)]:
            i = x["problema"]
            if 0 <= i < len(arreglos) and azar.random() * 100 < AJ("arregla_pct"):
                f = self.ficha(x["id"])
                jefa = p.j.genero == "m"
                lista = [y for y in AJ.lista("frases_arreglado") if ("jefa" in y) == jefa] or AJ.lista("frases_arreglado")
                texto = azar.choice(lista).format(n=f["n"] if f else x.get("n", ""), arreglo=arreglos[i]) if lista else ""
                p.son("movil", cat="interfaz", vol=0.5)
                p.decir(self._acabar(x, texto))

    def opciones_movil(self, Opcion_):
        st = self.j.banda_viva
        if not st.avisos:
            return []
        if not self.activo():                                   # en un servidor que no lo tiene: lo dice, y caducan a su hora
            return contenido.opciones_fuera(self.p, "banda_viva", Opcion_, tr("Lo que te piden los tuyos"))
        return [Opcion_(lambda: tr("Lo que te piden los tuyos: {n}").format(n=len(st.avisos)), self.menu_avisos,
                        ayuda=tr("Lo que te han pedido los de tu banda y espera respuesta: dinero, ayuda, consejo, una pelea, una boda. Cada una dice hasta cuándo "
                                 "tienes y qué puedes contestar. Si no contestas a tiempo, se lo toman como un no."))]

    def menu_peticion(self, x, al_resolver=None):
        """Lo que se puede contestar a una petición: su texto entero de título, y cada respuesta."""
        p = self.p

        if x["tipo"] == "romance" and not self.opciones_aviso(x):
            self._acabar(x, tr("Esa persona no está disponible."))
            if al_resolver:
                al_resolver()
            return

        def hacer(como):
            def h():
                p.app.cerrar(mm)
                p.app.decir(self.resolver(x, como), True)
                if al_resolver:
                    al_resolver()
            return h
        ayudas = {"dar": tr("Le das el dinero, de lo que llevas y, si no llega, del banco. Le sube la lealtad."),
                  "negar": tr("Le dices que no. Le baja la lealtad, y la petición se acaba."),
                  "tiempo": tr("Le pides unas horas más para contestar. Solo una vez, y le baja un poco la lealtad.")}
        mm = Menu(p.app, self.texto_peticion(x), [Opcion(t, hacer(c), ayuda=ayudas.get(c, tr("Lo que le contestas. Cuenta para su lealtad.")))
                                                   for t, c in self.opciones_aviso(x)]
                  + [Opcion(tr("Volver"), lambda: p.app.cerrar(mm), ayuda=tr("Sin contestar todavía: la petición sigue esperando hasta su plazo."))])
        p.app.abrir(mm)
        return mm

    def menu_avisos(self):
        p, st = self.p, self.j.banda_viva

        def ops():
            return [Opcion(lambda x=x: "{t}. {q}".format(t=x["texto"], q=self.quedan_txt(x)), (lambda x=x: self.menu_peticion(x, lambda: m.refrescar(False))),
                           ayuda=tr("Intro para contestar.")) for x in st.avisos] + [Opcion(tr("Volver"), lambda: p.app.cerrar(m))]
        m = Menu(p.app, tr("Lo que te piden los tuyos"), ops)
        p.app.abrir(m)

    # ------------------------------------------------------------------ lo que opinan de lo que haces
    def al_matar(self, inocente=True):
        """Has matado a alguien con los tuyos cerca: a los blandos no les gusta matar a quien no se mete con nadie."""
        p, st = self.p, self.j.banda_viva
        if not self.activo() or not inocente or modo_banda.nucleo(p):
            return ""
        cerca = [e for e in p.personas if getattr(e, "de_banda", False) and not getattr(e, "muerto", False)]
        if not cerca:
            return ""
        f = self.ficha(getattr(random.choice(cerca), "bid", None))
        if f is None or modo_banda.esencial(p, f):
            return ""
        if int(f.get("nervios", 50)) >= 70:
            NL.poner(self.p, f, min(100, int(f.get("lealtad", 50)) + 1))
            t = AJ.frase("frases_matar_le_gusta", n=f["n"])
        else:
            NL.poner(self.p, f, max(0, int(f.get("lealtad", 50)) - AJ.entero("matar_lealtad")))
            t = AJ.frase("frases_matar", n=f["n"])
        st.opiniones = (st.opiniones + [t])[-5:]
        return t

    def al_repartir(self, parte_banda_pct):
        """Tras un golpe: un buen reparto les gusta; quedártelo casi todo, no."""
        if not self.activo() or modo_banda.nucleo(self.p):
            return ""
        d = AJ.entero("botin_lealtad") if parte_banda_pct >= 30 else -AJ.entero("botin_lealtad") if parte_banda_pct < 15 else 0
        if not d:
            return ""
        fichas = [f for f in self.fichas() if not modo_banda.esencial(self.p, f)]
        if not fichas:
            return ""
        for f in fichas:
            NL.poner(self.p, f, max(0, min(100, int(f.get("lealtad", 50)) + d)))
        t = AJ.frase("frases_botin_bien" if d > 0 else "frases_botin_mal")
        self.j.banda_viva.opiniones = (self.j.banda_viva.opiniones + [t])[-5:]
        return t

    def _quemados(self, azar):
        """Quien está muy quemado puede irse y montar su propia banda en tu contra."""
        p = self.p
        for f in list(self.fichas()):
            if not NL.sin_presion(p, f) and int(f.get("lealtad", 50)) < AJ("propia_lealtad") and azar.random() * 100 < AJ("propia_pct") / 10.0:
                try:
                    p.sis.negocios.echado(f)                     # puede volver como rival, como quien echas (negocios_vida.py)
                except (AttributeError, TypeError, KeyError):
                    pass
                p.banda_echar(f["id"], callar=True)
                return AJ.frase("frases_se_va_propia", n=f["n"])
        return ""

    # ------------------------------------------------------------------ momentos juntos
    def opciones_sede(self, hablar):
        if not self.activo():
            return []
        return [Opcion(tr("Cenar todos juntos: {e} por cabeza").format(e=euros(AJ.entero("cena_precio"))), lambda: hablar(self.momento("cena")),
                       ayuda=tr("Sube la lealtad de todos y se llevan mejor entre ellos. Pasan dos horas.")),
                Opcion(tr("Ver el fútbol juntos: {e} por cabeza").format(e=euros(AJ.entero("futbol_precio"))), lambda: hablar(self.momento("futbol")),
                       ayuda=tr("Cerveza y gritos. Sube la lealtad de todos. Pasan dos horas.")),
                Opcion(tr("Una noche de discoteca: {e} por cabeza").format(e=euros(AJ.entero("disco_precio"))), lambda: hablar(self.momento("disco")),
                       ayuda=tr("La que más une, y la más cara. Pasan cinco horas."))]

    def momento(self, que):
        p, st = self.p, self.j.banda_viva
        if st.momento >= 0 and p.dia - st.momento < AJ("momento_dias"):
            return AJ.frase("frases_momento_pronto")
        fichas = [f for f in self.fichas() if int(f.get("baja", 0) or 0) < p.dia and not f.get("detenido")]
        precio = AJ.entero(que + "_precio") * max(1, len(fichas))
        if p.j.dinero < precio:
            p.app.son("error")
            return tr("No llevas {e} encima.").format(e=euros(precio))
        p.j.dinero -= precio
        st.momento = p.dia
        extra = 2 if que == "disco" else 0
        for f in fichas:
            NL.poner(self.p, f, min(100, int(f.get("lealtad", 50)) + AJ.entero("momento_lealtad") + extra))
            self.charlar(f)
        for i, a in enumerate(fichas):
            for b in fichas[i + 1:]:
                self.cambiar_relacion(a, b, AJ("momento_relacion"))
        p.son({"cena": "tomar_copa", "futbol": "estadio_gol", "disco": "cumple_fiesta"}[que], cat="interfaz")
        p.pasar_horas(5 if que == "disco" else 2)
        return AJ.frase("frases_" + que)

    # ------------------------------------------------------------------ la sede viva
    def _al_tiempo(self, minutos, dt=0.0):
        if not dt:
            return
        if not self.activo():                                   # sin banda viva aquí, lo que esperaba respuesta acaba igual a su hora
            if self.j.banda_viva.avisos:
                self._t_llamada = getattr(self, "_t_llamada", 0.0) - dt
                if self._t_llamada <= 0:
                    self._t_llamada = 60.0
                    self._caducar()
            return
        p = self.p
        self._t_llamada = getattr(self, "_t_llamada", 0.0) - dt
        if self._t_llamada <= 0:
            self._t_llamada = 60.0                               # cada minuto de juego real: las llamadas y lo que caduca
            self.actualizar()
        l = getattr(p, "_local", None) or getattr(p, "lugar_actual", None)
        try:
            dentro = l is not None and p.sis.sedes.sede_de_lugar(l) is not None
        except (AttributeError, TypeError):
            dentro = False
        if not dentro:
            return
        self._t_vida -= dt
        if self._t_vida > 0:
            return
        self._t_vida = _AZAR.uniform(0.6, 1.4) * AJ("vida_cada")
        p.decir(self.vida_txt(_AZAR))

    def vida_txt(self, azar=_AZAR):
        """Lo que se oye en la sede ahora mismo, con su sonido."""
        p = self.p
        presentes = [f for f in self.fichas() if int(f.get("baja", 0) or 0) < p.dia and not f.get("detenido")]
        if not presentes:
            return ""
        hora = int(p.reloj // 60) % 24
        n = azar.choice(presentes)["n"]
        m = azar.choice([f for f in presentes if f["n"] != n] or presentes)["n"]
        if hora < 7:
            p.son("murmullo", cat="ambiente", vol=0.15)
            return AJ.frase("frases_vida_noche", n=n)
        frases = AJ.lista("frases_vida")
        i = azar.randrange(len(frases)) if frases else 0
        p.son(_SONIDOS_VIDA[i % len(_SONIDOS_VIDA)], cat="ambiente", vol=0.4)
        return frases[i].format(n=n, m=m) if frases else ""

    # ------------------------------------------------------------------ cada día
    def _al_dia(self, dia, azar=_AZAR):
        if not self.activo():
            return
        p, st = self.p, self.j.banda_viva
        st.llamadas_hoy = 0
        self._arreglos(azar)
        avisos = self._deriva(azar)
        t = self._quemados(azar)
        if t:
            avisos.append(t)
        if avisos:
            try:
                p.sis.avisos.agrupar(lambda: [p.decir(x) for x in avisos])
            except (AttributeError, TypeError):
                for x in avisos:
                    p.decir(x)

    def actualizar(self, azar=_AZAR):
        """Cada minuto: lo que caduca y, a horas razonables, alguna llamada (la probabilidad es por hora de juego)."""
        if not self.activo():
            return
        self._caducar()
        hora = int(self.p.reloj // 60) % 24
        if 10 <= hora < 22 and azar.random() < 1 / 12.0:
            self._llamar(azar)


def opciones(lista_p, si_no):
    return [si_no("banda_viva", tr("Una banda viva"),
                  tr("Con sí, que es lo de serie, los de tu banda son personas: hablas con cada uno de su historia, su familia, sus miedos y sus sueños; se llevan "
                     "bien o mal entre ellos, se pelean y a veces acaban juntos; la sede se oye viva; te llaman para pedirte cosas; opinan de lo que haces; y podéis "
                     "cenar, ver el fútbol o salir juntos. Con no, como antes.")),
            lista_p("llamadas_banda", tr("Llamadas de los tuyos"), {"todas": tr("todas"), "pocas": tr("pocas"), "no": tr("no")},
                    tr("Los de tu banda te llaman para pedirte dinero, ayuda o consejo, contarte algo, quejarse de otro o charlar. Con todas, que es lo de serie, "
                       "alguna vez al día; con pocas, la mitad; con no, nunca.")),
            si_no("banda_tareas_mas", tr("Más tareas para tu banda"),
                  tr("Con sí, que es lo de serie, en el menú de tareas de cada uno salen robar coches por encargo, seguir a alguien, cobrar deudas, buscar gente, "
                     "carteles y pintadas, sacar a uno de la cárcel, vengarse de una banda, entrenar, trabajillos para la caja y escoltarte. Con no, solo las de antes."))]
