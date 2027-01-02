"""Cuando un partido del Atlético se para: la lesión grave de un jugador, y la lluvia o la tormenta.

- La lesión. En algunos partidos alguien se queda en el suelo: el árbitro para el juego, la grada se calla de golpe, entran las
  asistencias con la camilla y a veces la ambulancia, y el estadio entero le despide con un aplauso. Se puede aplaudir, guardar
  silencio o nada. Si es del Atlético, está de baja unos días, no marca mientras tanto y el club cuenta cómo va. Opción
  «estadio_lesiones» (no, pocas, normales o muchas).
- El tiempo. Con lluvia el partido puede empezar tarde o pararse un rato; con un temporal o una gota fría, además, se suspende a
  medias o se aplaza antes de empezar: lo que falta se juega a puerta cerrada, y la entrada vale para el siguiente partido en casa al
  que vayas. Opción «estadio_lluvia» (no, paradas o todo). En un servidor en línea, como mucho, paradas: el partido es de todos.

El resultado no cambia: sale de la semilla de la partida, como siempre (estadio.py), así que la clasificación es la misma se vea
entero o no. Lo que pasa en cada partido también es siempre lo mismo para el mismo partido. Lo que se guarda, en j.grada
(estado_grada.py): los vales, la baja y el partido que se quedó a medias. Los números y las frases, en estadio_universidad.json,
sección partido_parado.
"""
import random

from . import estadio, grada as G
from .ajustes import Ajustes, quien_es
from .i18n import tr
from .menus import Opcion
from .subsistemas import Subsistema, registrar

LESIONES = ("no", "pocas", "normales", "muchas")
LLUVIA = ("no", "paradas", "todo")
AJ = Ajustes("partido_parado", {
    "lesion_pocas": 8, "lesion_normales": 20, "lesion_muchas": 45, "lesion_propio_pct": 60, "ambulancia_pct": 35,
    "baja_min": 6, "baja_max": 20, "seg_silencio": 5, "animo_aplauso": 1,
    "retraso_lluvia": 25, "parada_lluvia": 25, "retraso_tormenta": 30, "parada_tormenta": 40, "suspende_tormenta": 30, "aplaza_tormenta": 20,
    "retraso_min": 15, "retraso_max": 45, "parada_min": 10, "parada_max": 30, "animo_bailar": 2,
}, {
    "frases_lesion": [tr("Minuto {minuto}. {jugador} cae tras un choque y no se levanta. El árbitro para el partido y pide las asistencias con los dos brazos."),
                      tr("Minuto {minuto}. Una entrada muy fea a {jugador}. Se queda en el suelo, sin moverse, y los compañeros llaman al banquillo.")],
    "frases_silencio": [tr("El estadio entero se calla. Solo se oyen las voces de los jugadores y las banderas.")],
    "frases_asistencias": [tr("Entran las asistencias corriendo, con la camilla. Le ponen un collarín y le hablan."), tr("El médico se arrodilla a su lado. Despliegan la camilla.")],
    "frases_ambulancia": [tr("Por el fondo entra una ambulancia, despacio y con la sirena baja, hasta el borde del área.")],
    "frases_sale": [tr("Se lo llevan en la camilla. Levanta una mano, y las dos aficiones le aplauden en pie."), tr("Sale del campo con el pulgar en alto. El estadio, puesto en pie, le despide con un aplauso enorme.")],
    "frases_reanuda": [tr("El árbitro pita y el partido sigue. Habrá que añadir unos minutos.")],
    "frases_aplaudir": [tr("Aplaudes con todos hasta que desaparece por el túnel.")],
    "frases_callar": [tr("Te quedas en silencio, de pie, como los demás.")],
    "frases_parte": [tr("El club da el parte de {jugador}: lesión seria, pero fuera de peligro. Estará de baja unos {dias} días.")],
    "frases_vuelve": [tr("{jugador} vuelve a entrenar con el Atlético. Se le espera en el próximo partido.")],
    "frases_retraso": [tr("Llueve a cántaros y hay charcos en las bandas. Por megafonía: el partido empezará {minutos} minutos más tarde."),
                       tr("El árbitro sale con un balón, lo deja caer y no bota. Hay que esperar {minutos} minutos a que drene el césped.")],
    "frases_parada": [tr("Minuto {minuto}. Ya no se ve ni el balón: el árbitro manda a los equipos al vestuario. {minutos} minutos de espera bajo la lluvia.")],
    "frases_sigue": [tr("Afloja un poco. Los equipos vuelven al campo, entre aplausos, y el partido sigue.")],
    "frases_suspende": [tr("Minuto {minuto}. Un trueno encima del estadio y el árbitro no se lo piensa: partido suspendido. Lo que falta se jugará a puerta cerrada.")],
    "frases_aplaza": [tr("Por megafonía: la tormenta no deja jugar y el partido se aplaza. Se jugará esta noche, cuando pase, a puerta cerrada.")],
    "frases_vale": [tr("Guarda la entrada: te vale para el siguiente partido en casa al que vayas."), tr("En la salida te sellan la entrada: vale para el próximo partido en casa al que vengas.")],
    "frases_visera": [tr("Te apretujas con los demás bajo la visera. Alguien reparte pipas.")],
    "frases_bailar": [tr("Cantas bajo la lluvia con los de la peña, empapad[o|a] hasta los huesos y riéndote.")],
    "frases_comp": [tr("{n} se pega a ti para taparse con tu chaqueta.")],
}, cero=("lesion_pocas", "lesion_normales", "lesion_muchas", "lesion_propio_pct", "ambulancia_pct", "animo_aplauso", "retraso_lluvia", "parada_lluvia", "retraso_tormenta",
         "parada_tormenta", "suspende_tormenta", "aplaza_tormenta", "animo_bailar"))


def lesiones(p):
    g = p.cfg["estadio_lesiones"]
    return g if g in LESIONES and G.activo(p) else "no"


def lluvia(p):
    g = p.cfg["estadio_lluvia"]
    if g not in LLUVIA or not G.activo(p):
        return "no"
    return "paradas" if g == "todo" and p.en_servidor else g


def cielo(p):
    """Lo que cae sobre el estadio: «tormenta», «lluvia» o nada."""
    t = p.cl_tiempo()
    if t is not None and t["temporal"]:
        return "tormenta"
    return "lluvia" if p.lluvia or t is not None and t["id"] == "lluvia" else ""


def _azar(p, k, que):
    return random.Random(f"parado:{que}:{p.j.semilla}:{p.est()['temporada']}:{k}")


# ====================================================================== lo que va a pasar
def lesion(p, k, jugadores):
    """La lesión grave de este partido, {"minuto", "lado", "jugador", "ambulancia", "dias"}, o None. Siempre la misma para el mismo partido."""
    g = lesiones(p)
    r = _azar(p, k, "lesion")
    if g == "no" or r.random() * 100 >= AJ("lesion_" + g):
        return None
    propio = r.random() * 100 < AJ("lesion_propio_pct")
    return {"minuto": r.randint(8, 84), "lado": "p" if propio else "r", "jugador": r.choice(jugadores) if propio else "", "ambulancia": r.random() * 100 < AJ("ambulancia_pct"),
            "dias": r.randint(*sorted((AJ.entero("baja_min"), AJ.entero("baja_max"))))}


def por_el_tiempo(p, k):
    """Lo que hace la lluvia con este partido, {"que": retraso | parada | suspende | aplaza, "minuto", "minutos"}, o None."""
    g, c = lluvia(p), cielo(p)
    if g == "no" or not c:
        return None
    r = _azar(p, k, "tiempo")
    tiro, acumulado = r.random() * 100, 0.0
    casos = [("aplaza", "aplaza_tormenta"), ("suspende", "suspende_tormenta")] if g == "todo" and c == "tormenta" else []
    for que, clave in casos + [("parada", "parada_" + c), ("retraso", "retraso_" + c)]:
        acumulado += AJ(clave)
        if tiro < acumulado:
            lim = "retraso" if que == "retraso" else "parada"
            return {"que": que, "minuto": r.randint(50, 80), "minutos": r.randint(*sorted((AJ.entero(lim + "_min"), AJ.entero(lim + "_max"))))}
    return None


def disponibles(p, jugadores):
    """Los jugadores del Atlético que pueden marcar hoy: el que está de baja, no."""
    baja = de_baja(p)
    return [x for x in jugadores if x != baja] or list(jugadores)


def de_baja(p):
    """Quién está de baja hoy, o «»."""
    b = p.j.grada.baja
    return b.get("jugador", "") if b and p.dia < int(b.get("hasta", -1)) and lesiones(p) != "no" else ""


# ====================================================================== la lesión, en la escena
def montar_lesion(c, p, x, rival, lejos=False):
    """Añade a la escena los momentos de la lesión. `lejos`: por la radio o la tele, sin nada que elegir."""
    vol = 0.5 if lejos else 1.0
    quien = x["jugador"] or tr("un jugador del {rival}").format(rival=rival)
    parte = tr("el partido parado, minuto {m}").format(m=x["minuto"])

    def callada():
        c.ultimo_momento = ("lesion", x["lado"])
        c.silencio = True
        if c.publico is not None:                                # la grada se calla; la lluvia, si la hay, sigue
            c.publico.parar()
            c.bucles = [x for x in c.bucles if x is not c.publico]
        c.publico = c.bucle("estadio_silencio", 0.25 * vol)

    def cae():
        callada()
        c.son("silbato_arbitro", vol=0.8 * vol)
        c.decir(AJ.frase("frases_lesion", minuto=x["minuto"], jugador=quien) + " " + AJ.frase("frases_silencio"))

    def asistencias():
        c.son("camilla_desplegar", vol=0.5 * vol)
        c.decir(AJ.frase("frases_asistencias"))

    def ambulancia():
        c.son("sirena_ambulancia", vol=0.35 * vol)
        c.decir(AJ.frase("frases_ambulancia"))

    def aplauso():
        c.silencio = False
        c.son("aplausos", vol=0.9 * vol)
        if p.est_una_vez("aplauso_lesion"):
            p.cambiar_animo(AJ.entero("animo_aplauso"))

    def sale():
        t = AJ.frase("frases_sale")
        if lejos:
            aplauso()
            return c.decir(t)

        def callar():
            c.silencio = False
            c.decir(AJ.frase("frases_callar"))
        c.elegir(t + " " + tr("¿Qué haces?"), [
            (tr("Aplaudir con todo el estadio"), tr("Las dos aficiones le despiden."), lambda: (aplauso(), c.decir(AJ.frase("frases_aplaudir")))),
            (tr("Quedarte en silencio"), tr("Cada uno a su manera."), callar)])

    def sigue():
        c.silencio = False
        c.ultimo_momento = ("", "")
        if c.publico is not None:
            c.publico.parar()
            c.bucles = [x for x in c.bucles if x is not c.publico]
        c.publico = c.bucle("estadio_publico", 0.12 if lejos else 0.3)
        c.son("silbato_arbitro", vol=0.7 * vol)
        c.decir(AJ.frase("frases_reanuda"))
        if x["jugador"]:
            p.j.grada.baja = {"jugador": x["jugador"], "hasta": p.dia + x["dias"], "dias": x["dias"], "parte": p.dia + 1}
    c.paso(estadio.AJ("seg_medio"), parte, cae)
    c.paso(AJ("seg_silencio"), parte, asistencias)
    if x["ambulancia"]:
        c.paso(AJ("seg_silencio"), parte, ambulancia)
    c.paso(AJ("seg_silencio"), parte, sale)
    c.paso(AJ("seg_silencio"), parte, sigue)


# ====================================================================== la lluvia, en la escena
def _esperar(c, p, texto, extra):
    """Un rato parados bajo la lluvia: qué haces mientras tanto."""
    c.extra_horas += extra / 60.0

    def visera():
        t = AJ.frase("frases_visera")
        if c.n_comp:
            t += " " + AJ.frase("frases_comp", n=c.n_comp)
            if p.est_una_vez("visera"):
                G.afecto(p, c.compania, 1)
        c.decir(quien_es(t))

    def bailar():
        c.son("estadio_canticos", vol=0.7)
        if p.est_una_vez("bailar_lluvia"):
            p.cambiar_animo(AJ.entero("animo_bailar"))
        c.decir(quien_es(AJ.frase("frases_bailar")))
    c.elegir(texto + " " + tr("¿Qué haces mientras?"), [
        (tr("Cantar bajo la lluvia"), tr("Te empapas, pero sube el ánimo."), bailar),
        (tr("Resguardarte bajo la visera"), tr("Seco o casi, y cerca de quien va contigo."), visera)])


def al_empezar(c, p, x, fin):
    """Antes del pitido inicial: la lluvia de fondo, el retraso o el aplazamiento. Devuelve si el partido no se juega."""
    if cielo(p) and lluvia(p) != "no":
        c.bucle("lluvia", 0.25)
    if x is None or x["que"] not in ("retraso", "aplaza"):
        return False
    if x["que"] == "retraso":
        c.paso(estadio.AJ("seg_medio"), tr("el retraso por la lluvia"), lambda: _esperar(c, p, AJ.frase("frases_retraso", minutos=x["minutos"]), x["minutos"]))
        return False
    c.paso(estadio.AJ("seg_medio"), tr("el aplazamiento"), lambda: _se_acaba(c, p, AJ.frase("frases_aplaza"), fin, 0.5))
    return True


def montar_parada(c, p, x, fin):
    """En su minuto, la parada o la suspensión."""
    parte = tr("el partido parado, minuto {m}").format(m=x["minuto"])
    if x["que"] == "suspende":
        c.paso(estadio.AJ("seg_medio"), parte, lambda: _se_acaba(c, p, AJ.frase("frases_suspende", minuto=x["minuto"]), fin, 1.5))
        return
    c.paso(estadio.AJ("seg_medio"), parte, lambda: (c.son("silbato_arbitro", vol=0.7),
                                                    _esperar(c, p, AJ.frase("frases_parada", minuto=x["minuto"], minutos=x["minutos"]), x["minutos"])))
    c.paso(estadio.AJ("seg_medio"), parte, lambda: (c.son("aplausos", vol=0.6), c.decir(AJ.frase("frases_sigue"))))


def _se_acaba(c, p, texto, fin, horas):
    """El partido se queda ahí: la entrada vale para otro día. `fin(horas)`, lo que pasa al salir."""
    n = 1 + len(c.compania)
    c.son("trueno", vol=0.8)
    c.son("megafonia_estadio", vol=0.6)
    p.j.grada.vales = int(p.j.grada.vales) + (0 if p.est_gratis() else n)
    p.j.grada.a_medias = f"{p.est()['temporada']}:{p.dia}"
    p.j.stats["partidos_a_medias"] = p.j.stats.get("partidos_a_medias", 0) + 1
    c.pasos = []                                                 # ya no pasa nada más
    c.total = c.hechos
    c.al_acabar = lambda: fin(horas)
    c.decir(texto + ("" if p.est_gratis() else " " + AJ.frase("frases_vale")))


# ====================================================================== la taquilla
def a_medias_hoy(p):
    """¿Se ha suspendido o aplazado hoy el partido al que fuiste?"""
    return p.j.grada.a_medias == f"{p.est()['temporada']}:{p.dia}"


def a_pagar(p, precio, n):
    """Lo que cuestan n entradas con los vales que tengas."""
    return precio * max(0, n - int(p.j.grada.vales))


def gastar_vales(p, n):
    p.j.grada.vales = max(0, int(p.j.grada.vales) - n)


def opciones_estadio(p):
    """En el menú del estadio: el vale que tienes y quién está de baja, para consultarlo."""
    ops = []
    if int(p.j.grada.vales) > 0:
        ops.append(Opcion(tr("Entradas que te valen de un partido que no se acabó: {n}").format(n=int(p.j.grada.vales)),
                          ayuda=tr("Se usan solas la próxima vez que entres a un partido en casa.")))
    if de_baja(p):
        ops.append(Opcion(tr("De baja en el Atlético: {jugador}, hasta el día {dia}").format(jugador=de_baja(p), dia=int(p.j.grada.baja["hasta"])),
                          ayuda=tr("Se lesionó en un partido. Mientras tanto no juega.")))
    return ops


@registrar
class PartidoParado(Subsistema):
    """El parte del jugador lesionado al día siguiente, y su vuelta."""
    nombre = "partido_parado"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    def _al_dia(self, dia, **_):
        p = self.p
        b = p.j.grada.baja
        if not b:
            return
        if lesiones(p) != "no" and dia == int(b.get("parte", -1)):
            self._contar(AJ.frase("frases_parte", jugador=b["jugador"], dias=b["dias"]))
        if dia >= int(b.get("hasta", -1)):
            p.j.grada.baja = {}
            if lesiones(p) != "no":
                self._contar(AJ.frase("frases_vuelve", jugador=b["jugador"]))

    def _contar(self, texto):
        self.p.sis.movil.notificar(texto)
        self.p.decir(texto, prioridad="secundario")


def opciones(lista_p, D):
    """Las opciones, junto a las demás del estadio (grada.opciones)."""
    dep = D("vida_estadio")
    return [
        lista_p("estadio_lesiones", tr("Estadio: lesiones graves que paran el partido"),
                {"no": tr("no"), "pocas": tr("pocas"), "normales": tr("normales"), "muchas": tr("muchas")},
                tr("En algunos partidos un jugador se queda en el suelo: el árbitro para el juego, la grada se calla, entran las asistencias con la camilla y a veces la ambulancia, y todo el "
                   "estadio le aplaude al salir. Nadie muere. Si es del Atlético, está de baja unos días y el club te cuenta cómo va. Con normales, que es lo de serie, pasa en uno de cada "
                   "cinco partidos; con pocas, en uno de cada doce; con muchas, casi en la mitad. Con no, nunca, como antes. El resultado del partido no cambia."), depende=dep),
        lista_p("estadio_lluvia", tr("Estadio: la lluvia y la tormenta"),
                {"no": tr("no afectan"), "paradas": tr("solo retrasos y paradas"), "todo": tr("también suspenden o aplazan")},
                tr("Con también suspenden o aplazan, que es lo de serie, si llueve el partido puede empezar tarde o pararse un rato, y con un temporal o una gota fría, suspenderse a medias o aplazarse. "
                   "Lo que falta se juega a puerta cerrada, el resultado se oye por la radio y tu entrada vale para el siguiente partido en casa al que vayas. Con solo retrasos y paradas, siempre "
                   "se acaba. Con no afectan, se juega igual haga el tiempo que haga, como antes. Las tormentas vienen con el tiempo variado, que se elige en la opción del tiempo. En un servidor en línea, como mucho, hay retrasos y paradas."), depende=dep),
    ]
