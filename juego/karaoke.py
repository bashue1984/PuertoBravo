"""El karaoke (1.8.3): un minijuego de ritmo en los bares que lo tienen.

Suena la base de una canción inventada, sintetizada y sin letra; a cada nota que suena a la izquierda, en el centro o a
la derecha (la de la izquierda más grave y la de la derecha más aguda), pulsas a tiempo la flecha de ese lado: izquierda,
arriba (o abajo) para el centro, y derecha. Al final, según lo que has acertado, aplausos o abucheos; sube el ánimo y la
relación con quien va contigo. Con «Los minijuegos de reflejos se resuelven solos» (Opciones, Combate y dificultad) se
canta sola, con un resultado medio; la velocidad del juego baja el ritmo de la base y el tiempo de más alarga el margen
para acertar.

Opción: karaoke (Opciones, Juegos de mesa, karaoke y torneos). Qué bares lo tienen (su lista o el campo «karaoke» del
lugar), los números y las frases están en data/datos/ocio_mesa.json (karaoke), y las canciones, con su base, su ritmo y
sus notas, en canciones_karaoke.
"""
from .i18n import tr
from . import alivio_actividades as AA
import random

import pygame

from .ajustes import Ajustes

AJ = Ajustes("karaoke", {
    "precio": 2, "ventana": 0.55, "aplausos_pct": 70, "abucheos_pct": 40, "animo": 4, "afinidad": 3, "horas": 0.25, "cuenta": 4,
    "resolver": 1,
}, {
    "lugares": ["bar_gaviota", "taberna_puerto", "sl_taberna", "cb_taberna", "mf_taberna"],
    "tipos": [],
    "frases_bien": [tr("El bar entero aplaude y alguien grita «¡otra!». Bajas del escenario con una sonrisa.")],
    "frases_regular": [tr("Unos cuantos aplauden por educación. No ha estado mal.")],
    "frases_mal": [tr("Se oyen silbidos y algún abucheo. Bajas del escenario muert[o|a] de vergüenza, pero te ríes.")],
    "frases_companero": [tr("{n} te aplaude más fuerte que nadie.")],
    "frases_resuelto": [tr("Cantas sin pensarlo mucho: ni bien ni mal.")],
}, cero=("precio", "animo", "afinidad", "horas", "resolver", "cuenta"))

CANCIONES_SERIE = [{"id": "brisa", "nombre": tr("Brisa del Muelle"), "estilo": tr("rumba"), "base": "karaoke_base_1", "bpm": 100, "pulsos": 32, "patron": "", "densidad": 60}]
LADOS = {"I": (pygame.K_LEFT, "karaoke_izq", -0.8), "C": (pygame.K_UP, "karaoke_centro", 0.0), "D": (pygame.K_RIGHT, "karaoke_der", 0.8)}


def activo(p):
    return bool(p.cfg["karaoke"])


def tiene_karaoke(p, l):
    return activo(p) and (bool(l.get("karaoke")) or l.id in AJ.lista("lugares") or l.tipo in AJ.lista("tipos"))


def canciones(p):
    v = [x for x in (p.datos.get("canciones_karaoke") or []) if isinstance(x, dict) and x.get("id") and x.get("nombre")]
    return v or [dict(x) for x in CANCIONES_SERIE]


def estado(p):
    d = p.j.__dict__.setdefault("mesa", {})
    if not isinstance(d, dict):
        d = p.j.mesa = {}
    d.setdefault("karaoke", {})
    return d


def secuencia(c, rng=random):
    """Las notas de la canción, una por pulso: I, C, D o «-» (silencio). Del patrón de los datos o, sin él, al azar."""
    patron = "".join(x for x in str(c.get("patron") or "").upper() if x in "ICD-")
    if patron:
        return list(patron)
    n = max(8, int(c.get("pulsos", 32) or 32))
    dens = max(10, min(100, int(c.get("densidad", 60) or 60)))
    out = []
    for k in range(n):
        out.append(rng.choice("ICD") if rng.random() * 100 < dens else "-")
    if all(x == "-" for x in out):
        out[0] = "C"
    return out


def opciones_lugar(p, l):
    from .menus import Opcion
    if not tiene_karaoke(p, l):
        return []
    precio = AJ.entero("precio")
    return [Opcion(tr("Cantar en el karaoke") + (": " + tr("{n} euros la canción").format(n=precio) if precio else ""), lambda: menu(p, l),
                   ayuda=tr("Eliges una canción y la cantas al ritmo: a cada nota que suena a la izquierda, en el centro o a la derecha, pulsas la flecha de ese lado "
                            "(arriba para el centro). Al final, aplausos o abucheos. Sube el ánimo y la relación con quien va contigo."))]


def menu(p, l):
    from .menus import Menu, Opcion
    app = p.app
    rec = estado(p)["karaoke"]

    def cantar(c):
        def f():
            if AJ.entero("precio") and not p.pagar(AJ.entero("precio")):
                return
            app.cerrar(m)
            empezar(p, l, c)
        return f
    ops = [Opcion(tr("{n}, {e}. Tu mejor marca: {r}").format(n=c["nombre"], e=c.get("estilo", ""), r=tr("{v} por ciento").format(v=rec[c["id"]]) if c["id"] in rec else tr("sin cantar")),
                  cantar(c), ayuda=tr("A {b} pulsos por minuto, con {n} notas más o menos.").format(b=c.get("bpm", 100), n=len([x for x in secuencia(c, random.Random(0)) if x != "-"])))
           for c in canciones(p)]
    m = Menu(app, tr("El karaoke"), ops + [Opcion(tr("Volver"), lambda: app.cerrar(m))], intro=tr("Elige canción"))
    app.abrir(m)
    return m


def empezar(p, l, c, rng=None):
    from . import accesibilidad
    if AJ.entero("resolver") and accesibilidad._cfg(p)["reflejos_solos"]:
        p.decir(AJ.frase("frases_resuelto"), True)
        acabar(p, c, accesibilidad.medio() * 100.0)
        return None
    pant = PantallaKaraoke(p, c, rng)
    p.app.abrir(pant)
    return pant


def acabar(p, c, pct, alivio=AA._NUEVO):
    """Lo que pasa al acabar: aplausos o abucheos, el ánimo, quien va contigo y tu mejor marca."""
    alivio = AA.preparar(p) if alivio is AA._NUEVO else alivio
    pct = int(round(max(0.0, min(100.0, pct))))
    rec = estado(p)["karaoke"]
    partes = [tr("Aciertas el {v} por ciento de las notas.").format(v=pct)]
    if pct >= AJ("aplausos_pct"):
        p.app.son("aplausos", vol=0.8)
        partes.append(AJ.frase("frases_bien"))
    elif pct < AJ("abucheos_pct"):
        p.app.son("abucheos", vol=0.7)
        partes.append(AJ.frase("frases_mal"))
    else:
        p.app.son("aplausos", vol=0.35)
        partes.append(AJ.frase("frases_regular"))
    if pct > int(rec.get(c["id"], -1)):
        if c["id"] in rec:
            partes.append(tr("¡Es tu mejor marca en esta canción!"))
        rec[c["id"]] = pct
    animo = int(round(AJ("animo") * (0.5 + pct / 100.0)))
    if animo:
        p.cambiar_animo(animo)
    a = p.acompanante
    if a:
        if AJ.entero("afinidad"):                                # cantar juntos acerca; si sale bien, más
            a["puntos"] = int(a.get("puntos", 0)) + max(1, int(round(AJ("afinidad") * pct / 100.0)))
        partes.append(AJ.frase("frases_companero", n=a["nombre"]))
    p.j.stats["karaoke"] = p.j.stats.get("karaoke", 0) + 1
    if AJ("horas"):
        alivio = AA.pasar(p, AJ("horas"), alivio)
    from .ajustes import quien_es
    p.decir(quien_es(" ".join(partes)), True)
    AA.terminar(p, alivio)
    return pct


class PantallaKaraoke:
    """La canción: la base en bucle y las notas a tiempo, una por pulso."""
    pausa_mundo = True
    reloj_actividad = True

    def __init__(self, p, c, rng=None):
        from . import accesibilidad
        self.p = p
        self.alivio = AA.preparar(p)
        self.app = p.app
        self.c = c
        self.rng = rng or random.Random()
        self.seq = secuencia(c, self.rng)
        self.f = max(0.4, accesibilidad.factor_mundo(p))         # la velocidad del juego baja el ritmo
        self.pulso = 60.0 / max(30.0, float(c.get("bpm", 100) or 100)) / self.f
        self.ventana = min(self.pulso * 0.9, AJ("ventana") * accesibilidad.factor_tiempo(p))
        self.t = 0.0
        self.k = -AJ.entero("cuenta")                            # unos pulsos de entrada antes de la primera nota
        self.t_pulso = 0.0
        self.nota = None                                         # (lado, hasta)
        self.aciertos = 0
        self.notas = 0
        self.canal = None
        self.acabado = False
        self.entrado = False

    def al_entrar(self):
        if self.entrado:
            return
        self.entrado = True
        self.app.decir(tr("{n}. Escucha la base: tras unos pulsos de entrada empiezan las notas. Izquierda, arriba o derecha, según el lado por el que suenen. F1 dice las teclas.").format(n=self.c["nombre"]), True)
        self.canal = self.app.son(self.c.get("base") or "karaoke_base_1", bucle=True, vol=0.55, tono=self.f)

    def actualizar(self, dt):
        if self.acabado:
            return
        self.t += dt
        if self.nota is not None and self.t > self.nota[1]:
            self.app.son("karaoke_fallo", vol=0.4)
            self.nota = None
        self.t_pulso -= dt
        if self.t_pulso > 0:
            return
        self.t_pulso += self.pulso
        if self.k >= len(self.seq):
            self.terminar()
            return
        if self.k >= 0:
            lado = self.seq[self.k]
            if lado in LADOS:
                _, sonido, pan = LADOS[lado]
                self.app.son(sonido, pan=pan, vol=0.9)
                self.nota = (lado, self.t + self.ventana)
                self.notas += 1
        self.k += 1

    def tecla(self, ev):
        k = ev.key
        if self.acabado:
            return
        if k == pygame.K_ESCAPE:
            self.terminar(salir=True)
        elif k == pygame.K_F1:
            from . import ayuda as AY
            self.app.decir(". ".join(f"{t}: {q}" for t, q in AY.TECLAS_OCIO.get("karaoke", [])) + ".", True)
        elif k == pygame.K_TAB:
            self.app.decir(tr("Llevas {a} de {n}.").format(a=self.aciertos, n=self.notas), True)
        elif k in (pygame.K_LEFT, pygame.K_UP, pygame.K_DOWN, pygame.K_RIGHT):
            lado = "I" if k == pygame.K_LEFT else "D" if k == pygame.K_RIGHT else "C"
            if self.nota is not None and self.nota[0] == lado:
                self.aciertos += 1
                self.app.son("concurso_acierto", vol=0.25, tono=1.6)
            else:
                self.app.son("karaoke_fallo", vol=0.5)
            self.nota = None

    def terminar(self, salir=False):
        if self.acabado:
            return
        self.acabado = True
        if self.canal is not None:
            self.canal.parar()
        self.app.cerrar(self)
        if salir:
            self.app.decir(tr("Dejas la canción a medias y bajas del escenario."), True)
            return
        acabar(self.p, self.c, 100.0 * self.aciertos / max(1, self.notas), self.alivio)

    def cerrado(self):
        if self.canal is not None:
            self.canal.parar()
