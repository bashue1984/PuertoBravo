"""El tambor en la grada del Estadio Municipal: comprarlo, pasarlo por la puerta y tocarlo al ritmo de la grada.

- Se compra al vendedor de la puerta del estadio, una vez. Al entrar, seguridad lo mira por dentro y lo deja pasar; si hace
  poco que te echaron por una bronca, se queda en la consigna ese día.
- En el partido, la T empieza una ronda: la grada marca el ritmo con palmas y bombo, y luego lo repites tú con Espacio, golpe a
  golpe. Se juega de oído; la N dice el ritmo con palabras y lo empieza otra vez. Si lo clavas, la grada entera se suma y el equipo lo nota; si vas a destiempo, se ríen.
- En un gol del Atlético, Espacio es un redoble: no hay ritmo que seguir. En silencio por una lesión (partido_parado.py), nadie
  toca: la grada te manda callar.
- La opción «estadio_tambor»: suave (más despacio y con la grada marcando también en tu turno), normal, exigente, solo (suena
  sin que tengas que seguir el ritmo) o no. Con «Los minijuegos de reflejos se resuelven solos», va solo. El tiempo de más y la
  velocidad del juego cuentan.

Los ritmos, en los datos: «nombre=x.x.xxx.», donde cada signo es medio pulso, x un golpe y el punto un silencio. Lo que se guarda,
en j.grada (estado_grada.py). Los números y las frases, en estadio_universidad.json, sección tambor_grada.
"""
import random

import pygame

from . import accesibilidad, grada as G
from .ajustes import Ajustes, quien_es
from .formato import euros
from .i18n import tr
from .mando import PANTALLA
from .menus import Opcion

GRADOS = ("suave", "normal", "exigente", "solo", "no")
AJ = Ajustes("tambor_grada", {
    "precio": 60, "consigna_dias": 30,
    "pulsos_suave": 80, "pulsos_normal": 100, "pulsos_exigente": 124,
    "ventana_suave": 0.22, "ventana_normal": 0.16, "ventana_exigente": 0.10,
    "vueltas": 2, "bien_pct": 75, "mal_pct": 40, "falta_de_mas": 0.5,
    "animo": 3, "apoyo": 0.25, "afinidad": 2, "silencio_afinidad": 3, "silencio_molestia": 2,
}, {
    "ritmos": [tr("Atlético, Atlético=x.x.xxx."), tr("Vamos, equipo=x..xx.x."), tr("la palmada de la peña=x.x.x.xx"), tr("el bombo del puerto=xx.xx.x.")],
    "frases_compra": [tr("El vendedor te cuelga el tambor del hombro: «Con eso se te oye hasta en el campo del rival».")],
    "frases_puerta": [tr("En la puerta, seguridad mira dentro del tambor, le da dos golpes y te deja pasar."), tr("El de seguridad palpa el tambor por dentro: «Adelante, y dale fuerte».")],
    "frases_consigna": [tr("En la puerta se acuerdan de tu última bronca: el tambor se queda hoy en la consigna. Lo recoges al salir.")],
    "frases_escucha": [tr("La grada marca {ritmo}. Escucha, y luego lo tocas tú con Espacio.")],
    "frases_bien": [tr("¡Lo clavas! Toda la grada se suma a tu tambor y los jugadores miran hacia arriba."), tr("Llevas el ritmo como si fueras de la peña de toda la vida. Canta el fondo entero.")],
    "frases_regular": [tr("Más o menos. Los de alrededor dan palmas contigo.")],
    "frases_mal": [tr("Vas a destiempo. La grada se ríe y sigue a lo suyo."), tr("El ritmo se te escapa y un chaval te enseña con las palmas cómo va.")],
    "frases_solo": [tr("Tocas {ritmo} con la grada y las palmas te acompañan.")],
    "frases_gol": [tr("Redoblas el tambor celebrando el gol y todo el fondo salta contigo.")],
    "frases_silencio": [tr("«¡Chsss!» La grada entera está callada por el jugador que está en el suelo. Bajas las baquetas.")],
    "frases_comp": [tr("{n} da palmas a tu lado, sin perder el compás.")],
}, cero=("precio", "consigna_dias", "animo", "apoyo", "afinidad", "silencio_afinidad", "silencio_molestia", "falta_de_mas"))


def grado(p):
    g = p.cfg["estadio_tambor"]
    return g if g in GRADOS and G.activo(p) else "no"


def tiene(p):
    return grado(p) != "no" and bool(p.j.grada.tambor)


def solo(p):
    return grado(p) == "solo" or accesibilidad.resuelve_solo(p, "tambor")


def ritmos():
    """[(nombre, golpes)] de los datos: golpes es una lista de sí o no, uno por medio pulso. Los que no tengan golpes no valen."""
    out = []
    for linea in AJ.lista("ritmos"):
        nombre, _, signos = str(linea).partition("=")
        golpes = [s in "xX" for s in signos.strip() if s in "xX."]
        if nombre.strip() and any(golpes):
            out.append((nombre.strip(), golpes))
    return out


def en_palabras(golpes):
    """El ritmo dicho: cada golpe es corto si el siguiente va pegado, y largo si hay un silencio detrás."""
    sitios = [k for k, x in enumerate(golpes) if x] + [len(golpes) + next(k for k, x in enumerate(golpes) if x)]
    return ", ".join(tr("corto") if b - a == 1 else tr("largo") if b - a == 2 else tr("muy largo") for a, b in zip(sitios, sitios[1:]))


# ====================================================================== comprarlo y entrarlo
def opciones_estadio(p, refrescar=None):
    """En la puerta del estadio, junto a la vuvuzela: comprar el tambor, o que ya lo tienes."""
    if grado(p) == "no":
        return []
    if tiene(p):
        return [Opcion(tr("Llevas tu tambor"), ayuda=tr("Durante el partido, la T empieza un ritmo con la grada y Espacio da los golpes. También está en el menú de la grada, con la G."))]
    precio = 0 if p.est_gratis() else AJ.entero("precio")

    def comprar():
        if precio and not p.pagar(precio):
            return
        p.j.grada.tambor = True
        p.son("caja", cat="interfaz", vol=0.6)
        p.son("tambor_grada", cat="interfaz", vol=0.7)
        p.decir(quien_es(AJ.frase("frases_compra")), True)
        if refrescar:
            refrescar()
    return [Opcion(tr("Comprar un tambor al vendedor de la puerta: {euros}").format(euros=euros(precio)) if precio else tr("Coger un tambor del vendedor de la puerta"), comprar, callado=True,
                   ayuda=tr("Para tocarlo en la grada siguiendo su ritmo, de oído. Es tuyo para siempre. Si te han echado hace poco del estadio, ese día se queda en la consigna."))]


def entrarlo(p, grada):
    """En la puerta, al empezar el partido: deja en la escena si el tambor está dentro. Devuelve lo que se dice."""
    grada.tambor = False
    if not tiene(p):
        return ""
    ultima = int(p.j.grada.ultima_expulsion)
    if ultima >= 0 and p.dia - ultima < AJ.entero("consigna_dias"):
        return AJ.frase("frases_consigna")
    grada.tambor = True
    return AJ.frase("frases_puerta")


# ====================================================================== tocarlo
def golpe(p, grada):
    """Un golpe suelto, con Espacio y sin ritmo. En un gol del Atlético, un redoble; en silencio, te mandan callar."""
    if grada.silencio:
        return callar(p, grada)
    if grada.ultimo_momento == ("gol", "p") and not grada.redoble:
        grada.redoble = True
        grada.son("tambor_redoble", vol=0.9)
        if p.est_una_vez("tambor_gol"):
            p.cambiar_animo(AJ.entero("animo"))
        return AJ.frase("frases_gol")
    grada.son("tambor_grada", vol=0.9)
    return ""


def callar(p, grada):
    """Tocar mientras atienden a un jugador: molesta a todos, también a quien va contigo, una vez por partido."""
    grada.molestia += AJ("silencio_molestia")
    if grada.n_comp and not grada.mandado_callar:
        G.afecto(p, grada.compania, -AJ.entero("silencio_afinidad"))
    grada.mandado_callar = True
    return AJ.frase("frases_silencio")


def empezar(p, grada, azar=random):
    """Una ronda de tambor con la grada. Devuelve la pantalla, o None si se resuelve sin jugarla."""
    lista = ritmos()
    if grada.silencio or not lista:
        grada.decir(quien_es(callar(p, grada) if grada.silencio else tr("La grada no marca ningún ritmo.")), True)
        return None
    nombre, golpes = azar.choice(lista)
    if solo(p):
        grada.son("tambor_ronda", vol=0.9)
        acabar(p, grada, accesibilidad.medio(), AJ.frase("frases_solo", ritmo=nombre))
        return None
    r = Ronda(p, grada, nombre, golpes)
    p.app.abrir(r)
    return r


def acabar(p, grada, nota, dicho=None):
    """Cómo ha salido una ronda: nota de 0 a 1. Las buenas suben el ánimo y el apoyo al equipo, una vez por partido."""
    p.j.stats["rondas_tambor"] = p.j.stats.get("rondas_tambor", 0) + 1
    pct = int(round(nota * 100))
    bien = pct >= AJ("bien_pct")
    partes = [dicho or AJ.frase("frases_bien" if bien else "frases_mal" if pct < AJ("mal_pct") else "frases_regular")]
    if not dicho:
        partes.append(tr("{n} por ciento a tiempo.").format(n=pct))
    if bien:
        grada.son("estadio_canticos", vol=0.8)
        if not grada.tambor_bien:
            grada.tambor_bien = True
            p.cambiar_animo(AJ.entero("animo"))
            p.est()["apoyo"] = float(p.est().get("apoyo", 0.0)) + AJ("apoyo")
            if grada.n_comp:
                G.afecto(p, grada.compania, AJ.entero("afinidad"))
                partes.append(AJ.frase("frases_comp", n=grada.n_comp))
    grada.decir(quien_es(" ".join(partes)), True)
    return bien


class Ronda:
    """La ronda: la grada marca el ritmo una vez y tú lo repites las vueltas que toquen, con Espacio."""
    pausa_mundo = True
    a_salvo = True

    def __init__(self, p, grada, nombre, golpes):
        self.p, self.app, self.grada, self.nombre, self.golpes = p, p.app, grada, nombre, golpes
        g = grado(p) if grado(p) in ("suave", "normal", "exigente") else "normal"
        f = max(0.4, accesibilidad.factor_mundo(p))
        self.medio = 30.0 / AJ("pulsos_" + g) / f                # lo que dura medio pulso
        self.ventana = min(self.medio * 0.95, AJ("ventana_" + g) * accesibilidad.factor_tiempo(p))
        self.guia = g == "suave"                                 # la grada sigue marcando en tu turno
        largo = len(golpes) * self.medio
        self.escuchas = [(k * self.medio, "golpe") for k, x in enumerate(golpes) if x]
        inicio = largo + 2 * self.medio                          # un pulso de respiro antes de tu turno
        vueltas = max(1, AJ.entero("vueltas"))
        self.dianas = [inicio + v * largo + k * self.medio for v in range(vueltas) for k, x in enumerate(golpes) if x]
        self.todos = sorted(self.escuchas + [(inicio - 2 * self.medio, "turno")] + ([(t, "guia") for t in self.dianas] if self.guia else []))
        self.fin = inicio + vueltas * largo + self.ventana
        self.acabado = False
        self.de_cero()

    def de_cero(self):
        self.avisos = list(self.todos)
        self.dados = set()                                       # las dianas acertadas
        self.de_mas = 0
        self.t = None                                            # no corre hasta que se ha leído la explicación
        self.espera = 0.0

    def explicar(self, texto):
        self.espera = 0.8 + len(texto) / 14.0
        self.app.decir(texto, True)

    def al_entrar(self):
        if self.t is None and not self.espera:
            self.explicar(AJ.frase("frases_escucha", ritmo=self.nombre))

    def actualizar(self, dt):
        if self.acabado:
            return
        if self.t is None:
            self.espera -= dt
            if self.espera <= 0:
                self.t = -self.medio
            return
        self.t += dt
        while self.avisos and self.avisos[0][0] <= self.t:
            _, que = self.avisos.pop(0)
            if que == "turno":
                self.app.son("tambor_turno", vol=0.7)
            else:
                self.app.son("tambor_guia", vol=0.8 if que == "golpe" else 0.35)
        if self.t >= self.fin:
            self.terminar()

    def tecla(self, ev):
        k = ev.key
        if self.acabado:
            return
        if k == pygame.K_SPACE:
            self.golpe()
        elif k == pygame.K_ESCAPE:
            self.app.son("menu_atras")
            self.cerrar()
            self.app.decir(tr("Dejas el ritmo y vuelves al partido."), True)
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.t is None:
            self.espera = 0.0                                    # sin esperar a que se lea
        elif k == pygame.K_n:
            self.de_cero()
            self.explicar(tr("El ritmo, con palabras: {golpes}. Escúchalo otra vez.").format(golpes=en_palabras(self.golpes)))
        elif k == pygame.K_TAB:
            self.app.decir(tr("{a} golpes a tiempo de {n}.").format(a=len(self.dados), n=len(self.dianas)), True)
        elif k == pygame.K_F1:
            teclas = [(tr("Espacio"), tr("un golpe de tambor, cuando sea tu turno: repite lo que ha marcado la grada")), (tr("Tabulador"), tr("los golpes que llevas a tiempo")),
                      ("N", tr("el ritmo con palabras, golpes cortos y largos, y empezar otra vez")), (tr("Escape"), tr("dejar el ritmo y volver al partido"))]
            md = getattr(self.app, "mando", None)
            self.app.decir(md.lineas_teclas(teclas, PANTALLA) if md is not None else ". ".join(f"{t}: {q}" for t, q in teclas) + ".", True)

    def golpe(self):
        """Tu golpe: suena siempre, y cuenta si cae cerca de uno de los que tocan. Mientras escuchas, no cuenta."""
        self.app.son("tambor_grada", vol=0.9)
        if self.t is None or self.t < self.dianas[0] - self.ventana:
            return False
        cerca = [(abs(d - self.t), k) for k, d in enumerate(self.dianas) if k not in self.dados and abs(d - self.t) <= self.ventana]
        if not cerca:
            self.de_mas += 1
            return False
        self.dados.add(min(cerca)[1])
        return True

    def nota(self):
        """De 0 a 1: los golpes a tiempo, menos parte de los que sobran."""
        return max(0.0, min(1.0, (len(self.dados) - AJ("falta_de_mas") * self.de_mas) / len(self.dianas)))

    def cerrar(self):
        self.acabado = True
        self.app.cerrar(self)

    def terminar(self):
        self.cerrar()
        acabar(self.p, self.grada, self.nota())


def opciones(lista_p, D):
    """La opción del tambor, junto a la vuvuzela (grada.opciones)."""
    return [lista_p("estadio_tambor", tr("Estadio: el tambor"),
                    {"suave": tr("ritmo suave"), "normal": tr("ritmo normal"), "exigente": tr("ritmo exigente"), "solo": tr("suena solo, sin seguir el ritmo"), "no": tr("no se vende")},
                    tr("En la puerta del Estadio Municipal se vende un tambor. En la grada, la T empieza un ritmo: primero lo marca la grada y luego lo repites tú con Espacio, de oído. Si te sale "
                       "bien, toda la grada se suma, sube el ánimo y el equipo lo nota la temporada siguiente. En un gol del Atlético, Espacio es un redoble. Con ritmo suave va más despacio, "
                       "hay más margen y la grada sigue marcándolo en tu turno; con normal, que es lo de serie, hay que recordarlo; con exigente va deprisa y se afina más. Con suena solo, la T "
                       "toca el ritmo por ti. El tiempo de más de Accesibilidad también da más margen. Con no, no se vende, y el que tengas se queda en casa."), depende=D("vida_estadio"))]
