"""Los torneos con calendario (1.8.3): de mus, tute, brisca, parchís, ajedrez, billar, dardos y pesca.

Cada torneo tiene su sitio, su hora y cada cuántos días se celebra (más o menos según la opción). Lo anuncia la radio por
la mañana del día que toca, y el tablón de los bares, las tabernas y los casinos dice los próximos, los campeones de las
últimas ediciones y tu mejor puesto. Te inscribes en el tablón (o allí mismo, el día del torneo, mientras esté abierto),
pagando la inscripción; el día y a la hora, en el sitio, juegas las rondas: cada una contra un rival distinto, cada vez
más fuerte, y si pierdes quedas eliminad[o|a]. El campeón y el finalista se llevan su premio. El concurso de pesca es una
sola manga contra los demás pescadores: gana quien más kilos saque.

Opción: torneos (Opciones, Juegos de mesa, karaoke y torneos): no, pocos, normal o muchos. En un servidor en línea no
hay torneos. Lo guardado va en j.mesa["torneos"]. Todo el contenido (los torneos, los números y las frases) está en
data/datos/ocio_mesa.json: ajustes_torneos y torneos.
"""
from . import contenido
from .i18n import tr
import random
import zlib

import pygame

from .ajustes import Ajustes
from . import accesibilidad
from . import ocio
from . import ayuda as AY
from .formato import euros

AJ = Ajustes("ajustes_torneos", {
    "anuncio_hora": 9, "abierto_horas": 3, "factor_pocos": 2.0, "factor_muchos": 0.5, "periodo_minimo": 2, "animo_campeon": 6,
    "historial": 30, "habilidad_facil": 35, "habilidad_normal": 55, "habilidad_dificil": 78, "desempate_pct": 50,
    "pesca_segundos": 60, "pesca_ventana": 1.3, "pesca_espera_min": 2.5, "pesca_espera_max": 7, "pesca_kilos_min": 0.3, "pesca_kilos_max": 4.5,
}, {
    "frases_radio": [tr("Por la radio anuncian: hoy, {torneo}, a las {hora} en {lugar}. Inscripción: {euros}.")],
    "frases_campeon": [tr("¡Eres [el|la] campe[ón|ona] del {torneo}! Te dan el trofeo y {euros}.")],
    "frases_finalista": [tr("Pierdes la final, pero te llevas el premio de finalista: {euros}.")],
    "frases_eliminado": [tr("Quedas eliminad[o|a] en la ronda {ronda}. Otra vez será.")],
    "frases_ronda": [tr("Ronda {ronda} de {rondas}: te toca contra {rival}.")],
    "frases_no_presentado": [tr("Ayer no te presentaste al {torneo}: pierdes la inscripción.")],
}, cero=("animo_campeon", "desempate_pct"))

JUEGOS = ("brisca", "tute", "mus", "parchis", "ajedrez", "billar", "dardos", "pesca")
NOMBRE_RONDA = {1: tr("la final"), 2: tr("la semifinal"), 3: tr("los cuartos de final")}


def activo(p):
    return p.cfg["torneos"] != "no" and contenido.permite(p, "torneos")


def lista(p):
    return [t for t in (p.datos.get("torneos") or []) if isinstance(t, dict) and t.get("id") and t.get("juego") in JUEGOS]


def estado(p):
    d = p.j.__dict__.setdefault("mesa", {})
    if not isinstance(d, dict):
        d = p.j.mesa = {}
    t = d.setdefault("torneos", {})
    for k in ("inscrito", "ganados", "mejor", "jugado"):
        if not isinstance(t.get(k), dict):
            t[k] = {}
    if not isinstance(t.get("campeones"), list):
        t["campeones"] = []
    t.setdefault("anunciado", 0)
    return t


def periodo(p, t):
    f = {"pocos": AJ("factor_pocos"), "muchos": AJ("factor_muchos")}.get(p.cfg["torneos"], 1.0)
    return max(AJ.entero("periodo_minimo"), int(round(float(t.get("cada_dias", 7) or 7) * f)))


def fecha(p, t, desde=None):
    """El próximo día (desde hoy) en que se celebra: cada partida tiene su calendario, siempre el mismo."""
    n = periodo(p, t)
    desfase = zlib.crc32(f"torneo:{p.j.semilla}:{t['id']}".encode("utf-8")) % n
    d = p.dia if desde is None else desde
    while (d + desfase) % n:
        d += 1
    return d


def hoy(p):
    return [t for t in lista(p) if fecha(p, t) == p.dia]


def abierto(p, t):
    """¿Se puede jugar ahora? El día que toca, desde su hora y durante las horas de los datos."""
    h = p.reloj / 60.0
    ini = float(t.get("hora", 18) or 18)
    return fecha(p, t) == p.dia and ini <= h < ini + AJ("abierto_horas")


def en_lugar(t, l):
    return l.id in (t.get("lugares") or []) or l.tipo in (t.get("tipos") or [])


def lugar_txt(p, t):
    for lid in t.get("lugares") or []:
        l = p.lug(lid) if hasattr(p, "lug") else None
        if l is not None:
            return p.nombre_lugar(l) if hasattr(p, "nombre_lugar") else l.nombre
    tipos = t.get("tipos") or []
    return tr("cualquier {t}").format(t=tipos[0]) if tipos else tr("su sitio")


def hora_txt(t):
    h = float(t.get("hora", 18) or 18)
    return f"{int(h):02d}:{int(round((h - int(h)) * 60)):02d}"


def premios(t):
    return [int(x) for x in (t.get("premios") or [0])]


def torneo_txt(p, t):
    d = fecha(p, t)
    cuando = tr("hoy") if d == p.dia else tr("mañana") if d == p.dia + 1 else p.fecha_txt(d)
    insc = estado(p)["inscrito"].get(t["id"]) == d
    pr = premios(t)
    return tr("{n}: {c}, a las {h}, en {l}. Inscripción, {i}; premio, {p}{x}").format(
        n=t["nombre"], c=cuando, h=hora_txt(t), l=lugar_txt(p, t), i=euros(t.get("inscripcion", 0)), p=euros(pr[0] if pr else 0),
        x=tr(". Estás inscrit[o|a]") if insc else "")


# ===================================================================== en los lugares
TABLON = ("bar", "taberna", "casino")


def opciones_lugar(p, l):
    from .menus import Opcion
    if not activo(p) or not lista(p):
        return []
    ops = []
    for t in hoy(p):
        if en_lugar(t, l) and estado(p)["jugado"].get(t["id"]) != p.dia:
            if abierto(p, t):
                ops.append(Opcion(tr("Jugar el torneo: {n}").format(n=t["nombre"]), (lambda t=t: entrar(p, l, t)), callado=True,
                                  ayuda=(t.get("desc", "") + " " + tr("Si no estás inscrit[o|a], te inscribes ahora pagando la inscripción.")).strip()))
            else:
                ops.append(Opcion(tr("{n}: hoy a las {h}").format(n=t["nombre"], h=hora_txt(t)), ayuda=tr("Vuelve a esa hora: está abierto {n} horas.").format(n=AJ.entero("abierto_horas"))))
    if l.tipo in TABLON or any(en_lugar(t, l) for t in lista(p)):
        ops.append(Opcion(tr("El tablón de los torneos"), lambda: menu_tablon(p),
                          ayuda=tr("Los próximos torneos de la ciudad, con su día, su hora y su premio; inscribirte, los últimos campeones y tus récords.")))
    return ops


def menu_tablon(p):
    from .menus import Menu, Opcion
    app = p.app
    e = estado(p)

    def inscribir(t):
        def f():
            d = fecha(p, t)
            if e["inscrito"].get(t["id"]) == d:
                app.decir(tr("Ya estás inscrit[o|a]."), True)
                return
            if not p.pagar(int(t.get("inscripcion", 0) or 0)):
                return
            e["inscrito"][t["id"]] = d
            app.son("menu_ok")
            p.decir(tr("Te inscribes en el {n}. Es {c} a las {h}, en {l}.").format(n=t["nombre"], c=tr("hoy") if d == p.dia else p.fecha_txt(d), h=hora_txt(t), l=lugar_txt(p, t)), True)
            m.refrescar(False)
        return f

    def ops():
        o = []
        for t in sorted(lista(p), key=lambda t: (fecha(p, t), float(t.get("hora", 18) or 18))):
            o.append(Opcion((lambda t=t: torneo_txt(p, t)), inscribir(t), ayuda=(t.get("desc", "") + " " + tr("Intro te inscribe, pagando la inscripción. Rondas: {r}.").format(r=t.get("rondas", 3))).strip()))
        o.append(Opcion(lambda: campeones_txt(p), ayuda=tr("Quién ganó las últimas ediciones.")))
        o.append(Opcion(lambda: records_txt(p), ayuda=tr("Los torneos que has ganado y hasta dónde llegaste en cada uno.")))
        o.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
        return o
    m = Menu(app, tr("El tablón de los torneos"), ops)
    app.abrir(m)
    return m


def campeones_txt(p):
    c = estado(p)["campeones"][-5:]
    if not c:
        return tr("Aún no hay campeones apuntados.")
    nombres = {t["id"]: t["nombre"] for t in lista(p)}
    return tr("Últimos campeones: {v}.").format(v="; ".join(tr("{t}, {d}: {q}").format(t=nombres.get(x["t"], x["t"]), d=p.fecha_txt(x["dia"]), q=x["quien"]) for x in reversed(c)))


def records_txt(p):
    e = estado(p)
    nombres = {t["id"]: t["nombre"] for t in lista(p)}
    if not e["ganados"] and not e["mejor"]:
        return tr("Aún no has jugado ningún torneo.")
    partes = []
    for tid, n in e["ganados"].items():
        partes.append(tr("{t}: campe[ón|ona] {n} veces").format(t=nombres.get(tid, tid), n=n) if n > 1 else tr("{t}: campe[ón|ona] una vez").format(t=nombres.get(tid, tid)))
    for tid, r in e["mejor"].items():
        if tid not in e["ganados"]:
            partes.append(tr("{t}: tu mejor puesto, {r}").format(t=nombres.get(tid, tid), r=r))
    from .ajustes import quien_es
    return quien_es("; ".join(partes) + ".")


# ===================================================================== jugar un torneo
def rival(p, t, ronda, rondas, rng):
    """El rival de esa ronda: cada vez más fuerte, el último el más difícil."""
    if t["juego"] in ("billar", "dardos"):
        cand = [x for x in (p.datos.get("rivales_ocio") or []) if isinstance(x, dict) and x.get("id")]
    else:
        from .ocio_mesa import rivales_para, RIVALES_SERIE
        cand = rivales_para(p, t["juego"]) or list(RIVALES_SERIE)
    r = dict(rng.choice(cand)) if cand else {"id": "rival", "nombre": tr("Un rival")}
    nivel = "facil" if ronda == 1 and rondas > 2 else "dificil" if ronda == rondas else "normal"
    r["nivel"] = nivel
    r["habilidad"] = AJ.entero(f"habilidad_{nivel}")
    r["tipo"] = "rival"
    return r


def entrar(p, l, t):
    app = p.app
    e = estado(p)
    if p.mision or p.trabajo:
        app.son("error")
        p.decir(tr("Termina antes lo que tienes entre manos."), True)
        return
    if e["inscrito"].get(t["id"]) != p.dia:
        if not p.pagar(int(t.get("inscripcion", 0) or 0)):
            return
        e["inscrito"][t["id"]] = p.dia
    e["jugado"][t["id"]] = p.dia
    app.son("torneo_anuncio", vol=0.7)
    if t["juego"] == "pesca":
        pant = ConcursoPesca(p, l, t)
        app.abrir(pant)
        return pant
    rng = random.Random(f"torneo:{p.j.semilla}:{t['id']}:{p.dia}")
    rondas = max(1, int(t.get("rondas", 3) or 3))
    curso = {"t": t, "l": l, "ronda": 1, "rondas": rondas, "rng": rng, "usados": set()}
    p.decir(tr("Empieza el {n}: {r} rondas, a eliminatoria.").format(n=t["nombre"], r=rondas), True)
    _ronda(p, curso)
    return curso


def _ronda(p, curso):
    t = curso["t"]
    r = rival(p, t, curso["ronda"], curso["rondas"], curso["rng"])
    for _ in range(5):
        if r["nombre"] not in curso["usados"]:
            break
        r = rival(p, t, curso["ronda"], curso["rondas"], curso["rng"])
    curso["usados"].add(r["nombre"])
    falta = curso["rondas"] - curso["ronda"] + 1
    que = NOMBRE_RONDA.get(falta, tr("la ronda {n}").format(n=curso["ronda"]))
    p.decir(AJ.frase("frases_ronda", ronda=curso["ronda"], rondas=curso["rondas"], rival=r["nombre"]) + " " + tr("Es {q}.").format(q=que), False)

    def fin(resultado, *_):
        if resultado == "empate":
            gana = curso["rng"].random() * 100 < AJ("desempate_pct")
            p.decir(tr("Empate: se desempata a suertes. ") + (tr("Pasas tú.") if gana else tr("Pasa {r}.").format(r=r["nombre"])), False)
            resultado = "gana" if gana else "pierde"
        resultado_ronda(p, curso, resultado)
    juego = t["juego"]
    if juego in ("billar", "dardos"):
        ctx = {"juego": juego, "rival": r, "apuesta": 0, "lugar": curso["l"].id, "al_terminar": fin, "horas": 0.5}
        ocio.lanzar(p, ctx)
        return
    from . import ocio_mesa
    ctx = {"juego": juego, "rival": r, "rivales": [r], "companero": None, "apuesta": 0, "lugar": curso["l"].id, "en_casa": False,
           "al_terminar": fin, "torneo": t, "color": "azar", "horas": ocio_mesa.AJ(f"horas_{juego}") * 0.5}
    if juego == "mus" or (juego == "brisca" and t.get("parejas")):
        comp = rival(p, t, 1, 3, curso["rng"])
        comp["nivel"] = "normal"
        otro = rival(p, t, curso["ronda"], curso["rondas"], curso["rng"])
        ctx["companero"] = comp
        ctx["rivales"] = [r, comp, otro]
    elif juego == "parchis":
        ctx["rivales"] = [r] + [rival(p, t, curso["ronda"], curso["rondas"], curso["rng"]) for _ in range(max(0, int(t.get("jugadores", 2) or 2) - 2))]
    ocio_mesa.lanzar(p, ctx)


def resultado_ronda(p, curso, resultado):
    t = curso["t"]
    e = estado(p)
    ronda, rondas = curso["ronda"], curso["rondas"]
    pr = premios(t)
    if resultado == "gana" and ronda < rondas:
        curso["ronda"] += 1
        _apuntar_mejor(p, t, rondas - ronda)
        p.app.son("menu_ok")
        _ronda(p, curso)
        return
    if resultado == "gana":
        dinero = pr[0] if pr else 0
        if dinero:
            p.dar_dinero(dinero)
        e["ganados"][t["id"]] = int(e["ganados"].get(t["id"], 0)) + 1
        e["mejor"][t["id"]] = tr("campeón")
        _campeon(p, t, tr("tú"))
        if AJ.entero("animo_campeon"):
            p.cambiar_animo(AJ.entero("animo_campeon"))
        p.app.son("aplausos", vol=0.8)
        from .ajustes import quien_es
        p.decir(quien_es(AJ.frase("frases_campeon", torneo=t["nombre"], euros=euros(dinero))), True)
        return
    if ronda == rondas and len(pr) > 1 and pr[1]:
        p.dar_dinero(pr[1])
        _apuntar_mejor(p, t, 1)
        p.decir(AJ.frase("frases_finalista", euros=euros(pr[1])), True)
    else:
        _apuntar_mejor(p, t, rondas - ronda + 1, eliminado=True)
        from .ajustes import quien_es
        p.decir(quien_es(AJ.frase("frases_eliminado", ronda=ronda)), True)
    _campeon(p, t, curso.get("campeon"), curso["rng"])


def _apuntar_mejor(p, t, faltan, eliminado=False):
    """El mejor puesto que has hecho: finalista, semifinalista... Solo se apunta si mejora."""
    e = estado(p)["mejor"]
    puesto = {1: tr("finalista"), 2: tr("semifinalista")}.get(faltan, tr("cuartos de final") if faltan == 3 else tr("primeras rondas"))
    orden = [tr("primeras rondas"), tr("cuartos de final"), tr("semifinalista"), tr("finalista"), tr("campeón")]
    if eliminado:
        puesto = {1: tr("finalista"), 2: tr("semifinalista"), 3: tr("cuartos de final")}.get(faltan, tr("primeras rondas"))
    antes = e.get(t["id"])
    if antes not in orden or orden.index(puesto) > orden.index(antes):
        e[t["id"]] = puesto


def _campeon(p, t, quien, rng=None):
    e = estado(p)
    if quien is None:
        rng = rng or random
        from .ocio_mesa import rivales_para, RIVALES_SERIE
        cand = rivales_para(p, t["juego"]) if t["juego"] not in ("billar", "dardos", "pesca") else [x for x in (p.datos.get("rivales_ocio") or []) if isinstance(x, dict)]
        cand = cand or list(RIVALES_SERIE)
        quien = rng.choice(cand)["nombre"]
    e["campeones"].append({"t": t["id"], "dia": p.dia, "quien": quien})
    del e["campeones"][:-max(1, AJ.entero("historial"))]


# ===================================================================== el calendario
class Torneos:
    """Mixin de Partida: el anuncio por la radio de la mañana y lo de medianoche."""

    def dia_torneos(self):
        """A medianoche: quien se inscribió y no fue pierde la inscripción, y se apunta quién ganó lo de ayer."""
        if not activo(self):
            return
        e = estado(self)
        ayer = self.dia - 1
        for t in lista(self):
            if fecha(self, t, ayer) != ayer:
                continue
            if e["inscrito"].get(t["id"]) == ayer and e["jugado"].get(t["id"]) != ayer:
                self.decir(AJ.frase("frases_no_presentado", torneo=t["nombre"]))
            if e["jugado"].get(t["id"]) != ayer:
                _campeon(self, t, None, random.Random(f"campeon:{self.j.semilla}:{t['id']}:{ayer}"))

    def actualizar_torneos(self, dt):
        """Por la mañana, una vez al día, la radio anuncia los torneos de hoy."""
        if self.reloj < AJ("anuncio_hora") * 60 or not activo(self):
            return
        e = estado(self)
        if e["anunciado"] == self.dia or self.mision:
            return
        oye = (self.j.veh or (hasattr(self, "walkman_puesto") and self.walkman_puesto())) and self.app.radio.id_actual() != "apagada"
        if not oye:                                              # solo lo oye quien lleva la radio puesta: en el vehículo o con los auriculares
            return
        e["anunciado"] = self.dia
        de_hoy = hoy(self)
        if not de_hoy:
            return
        t = random.choice(de_hoy)
        self.son("torneo_anuncio", cat="interfaz", vol=0.6)
        self.decir(AJ.frase("frases_radio", torneo=t["nombre"], hora=hora_txt(t), lugar=lugar_txt(self, t), euros=euros(t.get("inscripcion", 0))))


# ===================================================================== el concurso de pesca
class ConcursoPesca:
    """Una manga de pesca de oído: esperas a que piquen y tiras a tiempo con Intro. Gana quien más kilos saca."""
    pausa_mundo = True
    reloj_actividad = True

    def __init__(self, p, l, t, rng=None):
        self.p, self.app, self.l, self.t = p, p.app, l, t
        self.rng = rng or random.Random()
        self.duracion = AJ("pesca_segundos")
        self.ventana = AJ("pesca_ventana") * accesibilidad.factor_tiempo(p)
        self.reloj = 0.0
        self.espera = self._espera()
        self.pica = None
        self.kilos = 0.0
        self.piezas = 0
        self.acabado = False
        self.entrado = False
        n = max(1, int(t.get("rivales", 4) or 4))
        from .ocio_mesa import rivales_para, RIVALES_SERIE
        cand = [x for x in (p.datos.get("rivales_ocio") or []) if isinstance(x, dict)] or rivales_para(p, "pesca") or list(RIVALES_SERIE)
        self.rivales = [{"nombre": x["nombre"], "kilos": 0.0, "hab": float(x.get("habilidad", 50) or 50)} for x in self.rng.sample(cand, min(n, len(cand)))]
        self.resuelto = accesibilidad._cfg(p)["reflejos_solos"]

    def _espera(self):
        a, b = sorted((AJ("pesca_espera_min"), AJ("pesca_espera_max")))
        return self.rng.uniform(a, b)

    def _pez(self):
        a, b = sorted((AJ("pesca_kilos_min"), AJ("pesca_kilos_max")))
        return round(self.rng.uniform(a, b), 1)

    def al_entrar(self):
        if self.entrado:
            return
        self.entrado = True
        if self.resuelto:
            medio = accesibilidad.medio()
            capturas = int(round(self.duracion / ((AJ("pesca_espera_min") + AJ("pesca_espera_max")) / 2 + 1) * medio))
            for _ in range(capturas):
                self.kilos += self._pez()
                self.piezas += 1
            self.reloj = self.duracion
            self.app.decir(tr("Pescas sin pensarlo mucho: ni bien ni mal."), True)
            self._rivales(self.duracion)
            self.terminar()
            return
        self.app.son("pesca_lanzar", vol=0.7)
        self.app.decir(tr("{n}: tienes {s} segundos. Cuando oigas que pican, pulsa Intro enseguida. Tabulador, cómo vas; F1, las teclas.").format(n=self.t["nombre"], s=int(self.duracion)), True)

    def _rivales(self, dt):
        for r in self.rivales:
            ritmo = 0.07 + 0.1 * r["hab"] / 100.0                # capturas por segundo, más o menos
            if self.rng.random() < ritmo * dt:
                r["kilos"] += self._pez() * (0.7 + 0.5 * r["hab"] / 100.0)

    def actualizar(self, dt):
        if self.acabado:
            return
        self.reloj += dt
        self._rivales(dt)
        if self.reloj >= self.duracion:
            self.terminar()
            return
        if self.pica is not None:
            self.pica -= dt
            if self.pica <= 0:
                self.pica = None
                self.app.son("salpicadura", vol=0.5)
                self.espera = self._espera()
            return
        self.espera -= dt
        if self.espera <= 0:
            self.pica = self.ventana
            self.app.son("pez_pica", vol=0.9)
            self.p.sis.capturas.pican()                          # también se dice, no solo suena (pesca_capturas.py)

    def tecla(self, ev):
        k = ev.key
        if self.acabado:
            return
        if k == pygame.K_ESCAPE:
            self.acabado = True
            self.app.cerrar(self)
            self.app.decir(tr("Recoges y te vas del concurso."), True)
        elif k == pygame.K_F1:
            self.app.decir(". ".join(f"{a}: {b}" for a, b in AY.TECLAS_OCIO.get("pesca", [])) + ".", True)
        elif k == pygame.K_TAB:
            self.app.decir(self.marcador(), True)
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if self.pica is None:
                self.app.son("carrete", vol=0.4)
                self.espera = self._espera()
                return
            self.pica = None
            kg = self._pez()
            self.kilos += kg
            self.piezas += 1
            self.app.son("carrete", vol=0.6)
            self.app.decir(self.p.sis.capturas.de_concurso(kg), True)      # la especie y los kilos (pesca_capturas.py)
            self.espera = self._espera()

    def clasificacion(self):
        todos = [(tr("tú"), self.kilos)] + [(r["nombre"], r["kilos"]) for r in self.rivales]
        return sorted(todos, key=lambda x: -x[1])

    def marcador(self):
        c = self.clasificacion()
        pos = next(k for k, x in enumerate(c) if x[0] == tr("tú")) + 1
        return tr("Llevas {k} kilos en {n} piezas: vas {p} de {t}. Quedan {s} segundos.").format(k=str(round(self.kilos, 1)).replace(".", ","), n=self.piezas, p=pos, t=len(c),
                                                                                              s=max(0, int(self.duracion - self.reloj)))

    def terminar(self):
        if self.acabado:
            return
        self.acabado = True
        self.app.cerrar(self)
        c = self.clasificacion()
        pos = next(k for k, x in enumerate(c) if x[0] == tr("tú")) + 1
        partes = [tr("¡Se acabó! Sacas {k} kilos.").format(k=str(round(self.kilos, 1)).replace(".", ",")),
                  tr("Clasificación: {v}.").format(v=", ".join(tr("{q}, {k} kilos").format(q=q, k=str(round(k, 1)).replace(".", ",")) for q, k in c[:4]))]
        self.app.decir(" ".join(partes), True)
        curso = {"t": self.t, "l": self.l, "ronda": 1, "rondas": 1, "rng": self.rng, "usados": set(), "campeon": c[0][0]}
        if pos == 1:
            resultado_ronda(self.p, curso, "gana")
        elif pos == 2:
            resultado_ronda(self.p, curso, "pierde")              # la final perdida: premio de finalista
        else:
            _apuntar_mejor(self.p, self.t, pos, eliminado=True)
            self.p.decir(tr("Quedas en el puesto {p}.").format(p=pos), False)
            _campeon(self.p, self.t, c[0][0])
