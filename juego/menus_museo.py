"""Las pantallas de los museos y del cementerio (versión 1.8.1): el menú del museo, la visita con la audioguía, el
planetario, la visita con tu pareja, el trabajo de conservador (visitas guiadas, conservación, guardia de noche, tasación,
exposiciones, donaciones y el golpe desde dentro) y la tumba del padre con sus recuerdos.

Las escenas con tiempo son ceremonias (menus_iglesia.Ceremonia): pasan solas, momento a momento, con su sonido; en
algunos momentos se elige con un menú pequeño cuya última opción es no hacer nada, como Escape. Intro adelanta, N repite,
Tabulador dice el momento y F1 las teclas. El contenido sale de museos.py y de los datos (museos.json).
"""
import pygame

from . import pacifismo
from .i18n import tr
import random

from . import museos as MU, padre_vivo
from .museos import AJ, CEM, hueco
from .menus import Dialogo, Menu, Opcion
from .menus_iglesia import Ceremonia, INTRO


def _seg(k):
    return AJ("seg_" + k)


def _may(t):
    return t[:1].upper() + t[1:] if t else t


def _dice(c, seg, parte, texto, son=None, vol=0.8):
    """Un momento que solo cuenta algo, con su sonido."""
    def f():
        if son:
            c.son(son, vol=vol)
        c.decir(texto() if callable(texto) else texto)
    return c.paso(seg, parte, f)


def _euros(n):
    from .iglesias import euros_txt
    return euros_txt(n)


def _hora(m):
    from .iglesias import hora_dicha
    return hora_dicha(m)


# ====================================================================== la visita con la audioguía
def _instrucciones():
    return tr("Intro o Av Pág para escuchar la pieza. La audioguía espera a que pulses Intro para marcarla como leída.")


class _Piezas(Menu):
    """Av Pág solo abre piezas. Nunca cambia de sala ni termina la visita."""
    def __init__(self, app, titulo, opciones, **kw):
        self.piezas = opciones[:-1]
        super().__init__(app, titulo, opciones, **kw)

    def tecla(self, ev):
        if (ev.key == pygame.K_PAGEDOWN and not getattr(ev, "mod", 0) & (pygame.KMOD_SHIFT | pygame.KMOD_CTRL | pygame.KMOD_ALT)
                and self.opciones and self.opciones[self.i] in self.piezas):
            self.opciones[self.i].accion()
            return
        super().tecla(ev)


class _Visita(Ceremonia):
    """La duración de la voz y de la grabación no decide cuándo se ha leído una pieza."""
    pieza = None
    avisada = False

    def menu_piezas(self, app, titulo, opciones, **kw):
        aviso = None
        if len(opciones) > 1 and not self.avisada:
            aviso = _instrucciones()
            self.avisada = True
        return _Piezas(app, titulo, opciones, intro=aviso, **kw)

    def explicar(self, x, al_leer):
        self.pieza = (x, al_leer)
        self.esperando = True
        self._repetir()

    def _repetir(self):
        x, _ = self.pieza
        self.son("audioguia", vol=0.6)
        if x["sonido"]:
            self.son(x["sonido"], vol=0.7)
        self.decir(x["nombre"] + ". " + x["texto"], True)

    def tecla(self, ev):
        if self.acabado or not self.pieza:
            return super().tecla(ev)
        k = ev.key
        if k in INTRO:
            if getattr(ev, "repeat", False):
                return
            x, al_leer = self.pieza
            self.pieza = None
            self.esperando = False
            self.app.son("menu_ok")
            pista = self.p.mus_oir(x)
            al_leer()
            if pista:
                self._lectura = 0.
                self.decir(pista, True)
                self.t = max(self._lectura, self.pasos[0][0] if self.pasos else 1.5)
            else:
                self._siguiente()
        elif k == pygame.K_F1:
            self.app.decir(tr("Av Pág o N para repetir la explicación completa. Intro marca la pieza como leída. Escape sale sin marcarla."), True)
        elif k in (pygame.K_PAGEUP, pygame.K_PAGEDOWN) and getattr(ev, "mod", 0) & pygame.KMOD_CTRL:
            self.app.voz.repasar_extremo(k == pygame.K_PAGEDOWN)
        elif k in (pygame.K_PAGEUP, pygame.K_PAGEDOWN) and getattr(ev, "mod", 0) & pygame.KMOD_SHIFT:
            self.app.voz.repasar_mensajes(-1 if k == pygame.K_PAGEUP else 1)
        elif k in (pygame.K_PAGEDOWN, pygame.K_n):
            self._repetir()
        elif k == pygame.K_PAGEUP:
            self.app.voz.repasar(-1)
        else:
            if k == pygame.K_ESCAPE:
                self.pieza = None
            super().tecla(ev)


def visita(p, m, l, pareja=None, act=None, al_confirmar=None):
    """La visita por salas con la audioguía. Con `pareja` (una persona de tu vida social), es una cita: comentáis las
    piezas, hay un momento para los dos y al acabar cuenta como una cita de verdad (encuentros.vivir_cita)."""
    precio = 0 if p.en_servidor else m["entrada"] * (2 if pareja else 1)
    if precio and not p.pagar(precio):
        return None
    if al_confirmar:
        al_confirmar()
    estado = {"oidas": 0, "afinidad": 0}
    nombre = pareja["nombre"] if pareja else ""

    def fin():
        p.j.stats["visitas_museo"] = p.j.stats.get("visitas_museo", 0) + 1
        if not pareja:
            p.pasar_horas(AJ("visita_horas"))
        if p.mus_una_vez("visita"):
            p.cambiar_animo(AJ("visita_animo"))
        if pareja:
            from . import encuentros
            p.sumar_afinidad(pareja["id"], estado["afinidad"])
            accion = dict(act or {"id": "museo", "nombre": tr("Visitar un museo"), "precio": 0, "horas": AJ("visita_horas")}, precio=0)
            encuentros.vivir_cita(p, pareja, accion, l, cobrar=False, solo_despedida=True)

    titulo = tr("Visita a {museo} con {nombre}").format(museo=m["nombre"], nombre=nombre) if pareja else tr("Visita a {museo}").format(museo=m["nombre"])
    c = _Visita(p, _may(titulo), al_acabar=fin, final=None if pareja else lambda: AJ.frase("frases_fin_visita"))
    c.al_salir = lambda: setattr(c, "final", tr("Sales del museo antes de acabar la visita."))
    c.bucle("museo_sala", 0.25)
    _dice(c, 0.5, tr("la entrada"), " ".join(x for x in (AJ.frase("frases_audioguia", museo=m["nombre"]), m["bienvenida"]) if x), son="audioguia")
    salas = MU.salas_de(m["id"])
    if pareja:
        salas = salas[:2]
    for k, s in enumerate(salas):
        _sala(p, c, s, estado, ultima=k == len(salas) - 1, pareja=pareja)
    if pareja and m["planetario"]:
        _dice(c, _seg("medio"), tr("el planetario"), lambda: random.choice(m["planetario_partes"] or [AJ.frase("frases_planetario")]), son="planetario", vol=0.5)
    p.app.abrir(c)
    return c


def _sala(p, c, s, estado, ultima, pareja=None):
    vistas = []

    def entrar():
        c.son(s["sonido"] or "pasos_nave", vol=0.6)
        c.decir(_may(s["nombre"]) + ". " + s["intro"])
    c.paso(_seg("corto"), s["nombre"], entrar)

    def escuchar(x):
        def leida():
            vistas.append(x["id"])
            estado["oidas"] += 1
            if pareja:
                c.pasos.insert(0, [_seg("medio"), s["nombre"], lambda: c.decir(AJ.frase("frases_cita", n=pareja["nombre"], pieza=x["nombre"].lower()))])
                c.pasos.insert(1, [_seg("corto"), s["nombre"], momento])
                c.total += 2
            elif any(y["id"] not in vistas for y in p.mus_piezas(s["id"])):
                c.pasos.insert(0, [_seg("medio"), s["nombre"], elegir])
                c.total += 1
        return lambda: c.explicar(x, leida)

    def momento():
        n = pareja["nombre"]

        def mas(k):
            def f():
                estado["afinidad"] += AJ("cita_afinidad") * k
            return f
        c.elegir(tr("¿Qué haces con {n}?").format(n=n), [
            (tr("Cogerle de la mano"), tr("Un gesto pequeño, en voz baja, como se está en un museo."), lambda: (mas(1)(), c.decir(tr("Le coges la mano. {n} te la aprieta sin mirarte.").format(n=n)))),
            (tr("Contarle lo que sabes de esta sala"), tr("Lo que acabas de oír, contado a tu manera."), lambda: (mas(1)(), c.decir(tr("Se lo cuentas a tu manera, con más gracia que la audioguía. {n} se ríe.").format(n=n)))),
            (tr("Seguir mirando en silencio"), "", lambda: c.decir(tr("Seguís mirando, cada uno a lo suyo y juntos.")))])

    def elegir():
        quedan = [y for y in p.mus_piezas(s["id"]) if y["id"] not in vistas]
        if pareja:
            quedan = quedan[:1] if quedan else []
            if quedan:
                escuchar(quedan[0])()
            return
        ops = [(x["nombre"], _instrucciones() + (tr(" Ya la has oído en otra visita.") if x["id"] in p.mus()["oidas"] else ""), escuchar(x)) for x in quedan]
        ops.append((tr("Terminar la visita") if ultima else tr("Pasar a la sala siguiente"), "", lambda: None))
        titulo = tr("{sala}: ¿qué escuchas?").format(sala=_may(s["nombre"]))
        c.elegir(titulo, ops, tipo_menu=c.menu_piezas)
    c.paso(_seg("corto"), s["nombre"], elegir)


# ====================================================================== el planetario
def planetario(p, m, l):
    precio = 0 if p.en_servidor else AJ.entero("planetario_precio")
    if precio and not p.pagar(precio):
        return None

    def fin():
        p.j.stats["planetario"] = p.j.stats.get("planetario", 0) + 1
        p.pasar_horas(AJ("planetario_horas"))
        if p.mus_una_vez("planetario"):
            p.cambiar_animo(AJ("planetario_animo"))
    c = Ceremonia(p, tr("Sesión del planetario"), al_acabar=fin, final=lambda: AJ.frase("frases_planetario_fin"))
    c.bucle("planetario", 0.45)
    _dice(c, 0.5, tr("se apagan las luces"), AJ.frase("frases_planetario"))
    partes = m["planetario_partes"]
    for k, t in enumerate(partes):
        _dice(c, _seg("largo"), tr("el cielo"), t)
        if k == 0:
            c.paso(_seg("corto"), tr("el cielo"), lambda: c.elegir(tr("¿Cómo lo escuchas?"), [
                (tr("Recostarte del todo y mirar arriba"), "", lambda: c.decir(tr("Te recuestas del todo. La cúpula parece no tener techo."))),
                (tr("Cerrar los ojos y dejarte llevar por la voz"), "", lambda: c.decir(tr("Cierras los ojos. La voz y la música te llevan lejos."))),
                (tr("Seguir escuchando"), "", lambda: None)]))
    p.app.abrir(c)
    return c


# ====================================================================== el trabajo: la visita guiada
def visita_guiada(p, m, l):
    """Un grupo te sigue de sala en sala: eliges qué pieza les explicas y contestas a sus preguntas."""
    grupo = random.choice(MU.GRUPOS) if MU.GRUPOS else {"nombre": tr("un grupo de visitantes"), "llega": "", "propina": 2, "exigencia": 50, "corrige": "", "n_min": 8, "n_max": 15, "publico": "vecinos"}
    n = random.randint(min(grupo["n_min"], grupo["n_max"]), max(grupo["n_min"], grupo["n_max"]))
    st = {"puntos": 40.0, "explicadas": 0}

    def fin():
        nota = int(max(0, min(100, st["puntos"])))
        p.pasar_horas(AJ("turno_horas"))
        p.j.stats["visitas_guiadas"] = p.j.stats.get("visitas_guiadas", 0) + 1
        p.mus_cambiar_fama(m["id"], AJ("fama_visita") * (nota - 50) / 50.0)
        t = AJ.frase("frases_grupo_fin", nota=nota)
        if grupo["propina"] and not p.mus_motivo() and nota >= 50:            # en un servidor, como lo que ganas por tu cuenta
            euros = int(sum(random.uniform(0, min(grupo["propina"], AJ("propina_max"))) for _ in range(n)) * nota / 100.0)
            if euros > 0:
                p.dar_dinero(euros)
                t += " " + AJ.frase("frases_propinas", euros=euros)
        st["texto"] = t
        p.hon_turno("museo:visita")
        p.mus_calidad(nota)
    c = Ceremonia(p, tr("Visita guiada: {grupo}").format(grupo=grupo["nombre"]), al_acabar=fin, final=lambda: st.get("texto", ""),
                  al_salir=lambda: setattr(c, "final", tr("Dejas al grupo a medias. Tu jefe se enterará.")))
    c.bucle("grupo_visita", 0.2)
    _dice(c, 0.5, tr("la llegada"), " ".join(x for x in (grupo["llega"], tr("Son {n}.").format(n=n)) if x), son="audioguia")
    salas = MU.salas_de(m["id"])[:3]
    for s in salas:
        _sala_guiada(p, c, s, grupo, st)
    p.app.abrir(c)
    return c


def _sala_guiada(p, c, s, grupo, st):
    _dice(c, _seg("corto"), s["nombre"], tr("Llevas al grupo a {sala}.").format(sala=s["nombre"]), son="pasos_nave", vol=0.5)

    def explicar():
        piezas = p.mus_piezas(s["id"])

        def contar(x):
            def f():
                st["puntos"] += 10
                c.decir(tr("Les explicas {pieza}: {texto}").format(pieza=x["nombre"].lower(), texto=x["texto"]))
            return f
        c.elegir(tr("{sala}: ¿qué pieza les explicas?").format(sala=_may(s["nombre"])),
                 [(x["nombre"], tr("Les cuentas lo que sabes de ella."), contar(x)) for x in piezas] +
                 [(tr("Seguir sin explicar nada"), tr("El grupo se aburre."), lambda: st.__setitem__("puntos", st["puntos"] - 10))])
    c.paso(_seg("corto"), s["nombre"], explicar)

    def pregunta():
        con = [x for x in p.mus_piezas(s["id"]) if x["pregunta"] and x["respuesta"]]
        if not con or random.random() * 100 >= grupo["exigencia"] + 30:
            return
        x = random.choice(con)
        otras = [y["respuesta"] for y in MU.PIEZAS if y["respuesta"] and y["id"] != x["id"]]
        mala = random.choice(otras) if otras else tr("No lo sé.")

        def bien():
            st["puntos"] += 15
            c.decir(AJ.frase("frases_respuesta_bien"))

        def mal():
            st["puntos"] -= 10
            c.decir(AJ.frase("frases_respuesta_mal") + (" " + hueco(grupo["corrige"], respuesta=x["respuesta"]) if grupo["corrige"] else ""))
        ops = [(x["respuesta"], "", bien), (mala, "", mal)]
        random.shuffle(ops)
        ops.append((tr("Decir que lo consultas y se lo dices luego"), tr("Ni bien ni mal: queda honrado."),
                    lambda: (st.__setitem__("puntos", st["puntos"] + 3), c.decir(AJ.frase("frases_respuesta_consulta")))))
        c.elegir(tr("Alguien del grupo pregunta: «{pregunta}»").format(pregunta=x["pregunta"]), ops)
    c.paso(_seg("medio"), s["nombre"], pregunta)


# ====================================================================== el trabajo: la conservación
def conservacion(p, m, l):
    salas = MU.salas_de(m["id"])
    piezas = [x for x in MU.PIEZAS if any(x["sala"] == s["id"] for s in salas) and not x["decision"]]
    if not salas or not piezas:
        return None
    x = random.choice(piezas)
    sala_ok = MU.sala(x["sala"])
    st = {"puntos": 25.0}
    danada = random.random() < 0.3

    def sumar(n, texto):
        def f():
            st["puntos"] += n
            if texto:
                c.decir(texto)
        return f

    def fin():
        nota = int(max(0, min(100, st["puntos"])))
        p.pasar_horas(AJ("turno_horas"))
        p.j.stats["turnos_conservacion"] = p.j.stats.get("turnos_conservacion", 0) + 1
        st["texto"] = AJ.frase("frases_turno_fin", nota=nota)
        p.hon_turno("museo:conservacion")
        p.mus_calidad(nota)
    c = Ceremonia(p, tr("Turno de conservación en {museo}").format(museo=m["nombre"]), al_acabar=fin, final=lambda: st.get("texto", ""),
                  al_salir=lambda: setattr(c, "final", tr("Dejas el turno a medias. Tu jefe se enterará.")))
    c.bucle("museo_sala", 0.15)
    _dice(c, 0.5, tr("la pieza nueva"), AJ.frase("frases_pieza_llega", pieza=x["nombre"].lower()), son="vitrina")
    c.paso(_seg("corto"), tr("la pieza nueva"), lambda: c.elegir(tr("¿Cómo la sacas de la caja?"), [
        (tr("Con guantes de algodón, despacio"), tr("Como se hace."), sumar(15, tr("La sacas con guantes, despacio, sujetándola por la base."))),
        (tr("Pedir a un compañero que te ayude"), tr("Entre dos, sin prisas."), sumar(10, tr("Entre los dos la sacáis sin un rasguño."))),
        (tr("Con las manos, que es un momento"), tr("El sudor de las manos estropea las piezas."), sumar(-10, tr("La sacas a mano. Quedan tus huellas en el metal.")))]))
    _dice(c, _seg("medio"), tr("el estado"), tr("Al girarla notas una grieta fina en la base.") if danada else tr("La recorres con los dedos enguantados: ni una grieta, ni una mancha."))
    c.paso(_seg("corto"), tr("el estado"), lambda: c.elegir(tr("¿Cómo está?"), [
        (tr("Bien: puede ir a su sala"), "", sumar(-15 if danada else 15, "")),
        (tr("Dañada: al taller de restauración"), "", sumar(15 if danada else -10, "")),
        (tr("No decidir nada"), "", lambda: None)]))
    if sala_ok:
        c.paso(_seg("corto"), tr("clasificar"), lambda: c.elegir(tr("¿En qué sala va {pieza}?").format(pieza=x["nombre"].lower()),
                                                              [(_may(s["nombre"]), "", sumar(15 if s["id"] == sala_ok["id"] else -10, "")) for s in salas] +
                                                              [(tr("Dejarla en el almacén"), "", lambda: None)]))
    c.paso(_seg("corto"), tr("la cartela"), lambda: c.elegir(tr("Escribes la cartela. ¿Cómo la haces?"), [
        (tr("Breve y exacta: qué es, de dónde viene y por qué importa"), "", sumar(15, "")),
        (tr("Larguísima, con todo lo que sabes"), tr("Nadie lee tanto de pie."), sumar(0, "")),
        (tr("Con la fecha que te parece, sin comprobarla"), "", sumar(-10, ""))]))
    hum, temp = random.randint(35, 70), random.randint(15, 26)
    hace = "humidificador" if hum < AJ("humedad_min") else "deshumidificador" if hum > AJ("humedad_max") else \
        "temperatura" if not AJ("temp_min") <= temp <= AJ("temp_max") else "nada"
    s_clima = random.choice(salas)
    _dice(c, _seg("medio"), tr("el clima"), AJ.frase("frases_clima", sala=s_clima["nombre"], humedad=hum, temp=temp), son="higrometro")
    c.paso(_seg("corto"), tr("el clima"), lambda: c.elegir(tr("Lo bueno es entre {a} y {b} por ciento de humedad y entre {c} y {d} grados. ¿Qué haces?").format(
        a=AJ.entero("humedad_min"), b=AJ.entero("humedad_max"), c=AJ.entero("temp_min"), d=AJ.entero("temp_max")), [
        (tr("Encender el humidificador"), "", sumar(15 if hace == "humidificador" else -10, "")),
        (tr("Encender el deshumidificador"), "", sumar(15 if hace == "deshumidificador" else -10, "")),
        (tr("Ajustar la temperatura"), "", sumar(15 if hace == "temperatura" else -10, "")),
        (tr("Dejarlo como está"), "", sumar(15 if hace == "nada" else -10, ""))]))
    if random.random() < 0.5:
        _dice(c, _seg("medio"), tr("los daños"), AJ.frase("frases_dano", sala=random.choice(salas)["nombre"]))
        c.paso(_seg("corto"), tr("los daños"), lambda: c.elegir(tr("¿Qué haces?"), [
            (tr("Hacer un parte de daños para tu jefe"), "", sumar(10, tr("Escribes el parte con la hora y una foto."))),
            (tr("Arreglarlo tú con lo que tengas a mano"), "", sumar(-5, tr("Lo apañas con cinta. Aguantará, o no."))),
            (tr("Hacer como que no lo has visto"), "", sumar(-15, ""))]))
    p.app.abrir(c)
    return c


# ====================================================================== el trabajo: la guardia de noche
def guardia(p, m, l):
    salas = MU.salas_de(m["id"])
    st = {"nota": 70, "texto": ""}
    s = random.choice(salas) if salas else {"id": "", "nombre": m["nombre"]}
    piezas = p.mus_piezas(s["id"]) if s["id"] else []
    x = random.choice(piezas) if piezas else {"id": "", "nombre": tr("una pieza")}

    def robar(dias=5):
        if x["id"] and not x["id"].startswith("h:"):
            p.mus()["robadas"][x["id"]] = p.dia + dias
        p.mus_cambiar_fama(m["id"], -3)

    def fin():
        p.pasar_horas(AJ("turno_horas"))
        p.j.stats["guardias_museo"] = p.j.stats.get("guardias_museo", 0) + 1
        p.hon_turno("museo:guardia")
        p.mus_calidad(st["nota"])
    c = Ceremonia(p, tr("Guardia de noche en {museo}").format(museo=m["nombre"]), al_acabar=fin, final=lambda: st["texto"],
                  al_salir=lambda: setattr(c, "final", tr("Te vas antes de que acabe la guardia. Tu jefe se enterará.")))
    c.bucle("museo_sala", 0.15)
    _dice(c, 0.5, tr("la puerta"), AJ.frase("frases_guardia"))
    for q in salas[:2]:
        _dice(c, _seg("medio"), tr("la ronda"), tr("Haces la ronda por {sala}, con la linterna.").format(sala=q["nombre"]), son="pasos_nave", vol=0.5)
    if random.random() * 100 < AJ("ladron_pct"):
        def ruido():
            c.son("vitrina", vol=0.9)
            policia = (tr("Llamar a la policía sin hacer ruido"), tr("Lo que dice el protocolo."), lambda: (c.son("sirena", vol=0.4), set_(90, AJ.frase("frases_policia", sala=s["nombre"]))))
            if p.en_servidor:
                policia = (tr("Llamar a la policía sin hacer ruido"), tr("Lo que dice el protocolo."), lambda: set_(85, AJ.frase("frases_policia", sala=s["nombre"])))

            def gritar():
                if random.random() < 0.6:
                    set_(75, AJ.frase("frases_ladron_huye"))
                else:
                    golpe_()

            def ir():
                if random.random() < 0.5:
                    p.cambiar_ciudadania(1)
                    set_(95, tr("Le sorprendes por la espalda y le reduces hasta que llega la policía. Mañana se hablará de ti en el museo."))
                else:
                    golpe_()
            c.elegir(AJ.frase("frases_ruido", sala=s["nombre"]) + " " + tr("¿Qué haces?"), [
                policia,
                (tr("Encender la linterna y gritar"), tr("Suele bastar para que huya."), gritar),
                (tr("Ir a por él a oscuras"), tr("Arriesgado: puede salir bien o hacerte daño."), ir),
                (tr("Hacer como que no has oído nada"), tr("Se llevará algo."), lambda: (robar(), set_(10, AJ.frase("frases_ladron_roba", pieza=x["nombre"].lower()))))])

        def set_(nota, texto):
            st["nota"] = nota
            st["texto"] = texto
            if nota >= 85:
                p.mus_cambiar_fama(m["id"], 2)
            c.decir(texto)

        def golpe_():
            c.son("golpe", vol=0.7)
            p.j.salud = max(1, p.j.salud - AJ("guardia_dano"))
            robar()
            set_(40, AJ.frase("frases_ladron_golpea", pieza=x["nombre"].lower()))
        c.paso(_seg("medio"), tr("un ruido"), ruido)
    else:
        def tranquila():
            st["texto"] = AJ.frase("frases_guardia_tranquila")
            c.decir(st["texto"])
        c.paso(_seg("medio"), tr("la noche"), tranquila)
    p.app.abrir(c)
    return c


# ====================================================================== el trabajo: la tasación
def tasacion(p, m, l):
    from .mochila import CATALOGO
    objs = [h for h in MU.HALLAZGOS if h["objeto"] in CATALOGO]
    if not objs:
        return None
    h = random.choice(objs)
    o = CATALOGO[h["objeto"]]
    autentico = random.random() * 100 >= AJ("tasar_falso_pct")
    vendedor = random.choice(AJ.lista("vendedores"))
    euros = max(10, int(o["valor"] * 2))
    st = {"nota": 50, "texto": "", "vistas": []}

    def pista(k):
        lista = "pistas_autentico" if autentico else "pistas_falso"
        if random.random() * 100 < AJ("tasar_engano_pct"):
            lista = "pistas_falso" if autentico else "pistas_autentico"
        t = AJ.lista(lista)
        return t[k % len(t)] if t else ""

    def fin():
        p.pasar_horas(AJ("turno_horas") / 2.0)
        p.j.stats["tasaciones"] = p.j.stats.get("tasaciones", 0) + 1
        p.hon_turno("museo:tasacion")
        p.mus_calidad(st["nota"])

    def decidir(compra):
        def f():
            if compra is None:
                st["nota"], st["texto"] = 60, tr("Lo mandas al laboratorio. Cuando llega el informe, el vendedor ya se ha ido a otro museo.")
            elif compra == autentico:
                st["nota"] = 90
                p.mus_cambiar_fama(m["id"], 2)
                st["texto"] = AJ.frase("frases_tasar_bien")
            else:
                st["nota"] = 15 if compra else 40
                p.mus_cambiar_fama(m["id"], -4 if compra else -1)
                st["texto"] = AJ.frase("frases_tasar_mal")
            c.decir(st["texto"])
        return f
    c = Ceremonia(p, tr("Tasación en {museo}").format(museo=m["nombre"]), al_acabar=fin)
    _dice(c, 0.5, tr("el vendedor"), AJ.frase("frases_vendedor", vendedor=vendedor, objeto=o["nombre"], euros=euros), son="vitrina")
    nombres = (tr("Pesarlo"), tr("Mirar la pátina con la lupa"), tr("Buscar las marcas del taller"))

    def examinar(veces):
        def f():
            ops = [(nombres[k], "", (lambda k=k: (st["vistas"].append(k), c.son("higrometro" if k == 0 else "audioguia", vol=0.4), c.decir(pista(k)))))
                   for k in range(3) if k not in st["vistas"]]
            c.elegir(tr("Tienes tiempo para dos comprobaciones. ¿Qué miras?") if veces == 0 else tr("¿Y ahora?"), ops + [(tr("No mirar más"), "", lambda: None)])
        return f
    c.paso(_seg("corto"), tr("examinar"), examinar(0))
    c.paso(_seg("medio"), tr("examinar"), examinar(1))
    c.paso(_seg("medio"), tr("decidir"), lambda: c.elegir(tr("¿Qué decides?"), [
        (tr("Comprarlo para el museo: es auténtico"), "", decidir(True)),
        (tr("Rechazarlo: es falso"), "", decidir(False)),
        (tr("Mandarlo al laboratorio antes de decidir"), tr("Seguro, pero lento: el vendedor no espera."), decidir(None))]))
    p.app.abrir(c)
    return c


# ====================================================================== donar o vender lo encontrado
def ofrecibles(p, m):
    """Lo que llevas en la mochila que este museo quiere: [(hallazgo, posición en la mochila)]."""
    d = p.mus()["donadas"]
    salas = {s["id"] for s in MU.salas_de(m["id"])}
    out = []
    for h in MU.HALLAZGOS:
        if h["sala"] not in salas or h["objeto"] in d:
            continue
        k = next((i for i, x in enumerate(p.j.mochila) if x.get("id") == h["objeto"]), None)
        if k is not None:
            out.append((h, k))
    return out


def donar(p, m, refrescar):
    from .mochila import CATALOGO
    app = p.app

    def hacer(h, vender):
        def f():
            k = next((i for i, x in enumerate(p.j.mochila) if x.get("id") == h["objeto"]), None)
            if k is None:
                return
            x = p.j.mochila[k]
            nombre = CATALOGO.get(h["objeto"], {"nombre": h["objeto"]})["nombre"]
            if x.get("robado"):
                app.son("error")
                app.decir(tr("El museo no acepta {objeto}: es robado y lo sabe.").format(objeto=nombre), True)
                return
            p.j.mochila.pop(k)
            p.mus()["donadas"][h["objeto"]] = {"modo": "vendido" if vender else "donado", "dia": p.dia}
            p.j.stats["donaciones_museo"] = p.j.stats.get("donaciones_museo", 0) + 1
            p.son("vitrina", cat="interfaz", vol=0.7)
            s = MU.sala(h["sala"])
            if vender:
                p.dar_dinero(h["compra"])
                p.sv_encargo("museo_venta", h["compra"])          # en un servidor: un encargo que reconoce, con su tope
                app.decir(AJ.frase("frases_vendes", objeto=nombre, euros=h["compra"], sala=s["nombre"] if s else ""), True)
            else:
                p.cambiar_ciudadania(h["prestigio"])
                p.mus_cambiar_fama(m["id"], 2)
                app.decir(AJ.frase("frases_donas", objeto=nombre, sala=s["nombre"] if s else ""), True)
            app.cerrar(md)
            refrescar()
        return f
    ops = []
    for h, _ in ofrecibles(p, m):
        nombre = CATALOGO.get(h["objeto"], {"nombre": h["objeto"]})["nombre"]
        ops.append(Opcion(tr("Donar {objeto}").format(objeto=nombre), hacer(h, False), callado=True,
                          ayuda=tr("No cobras nada, pero tu nombre va en la cartela: más prestigio entre los vecinos y más fama para el museo.")))
        ops.append(Opcion(tr("Vender {objeto} al museo por {euros} euros").format(objeto=nombre, euros=h["compra"]), hacer(h, True), callado=True,
                          ayuda=tr("El museo paga más que una casa de empeños por lo que es de verdad historia.")))
    md = Menu(app, tr("Lo que el museo quiere de tu mochila"), ops)
    app.abrir(md)


# ====================================================================== las exposiciones
def preparar_expo(p, m, refrescar):
    app = p.app
    temas = [e for e in MU.EXPOSICIONES if e["museo"] == m["id"]]
    if not temas:
        return
    elegido = {"piezas": []}
    nombres = {"escolares": tr("los colegios"), "turistas": tr("los turistas"), "vecinos": tr("los vecinos")}

    def candidatas(e):
        buenas = [x for x in MU.PIEZAS if x["id"] in e["piezas"] and p.mus_pieza_visible(x)]
        if e["fondo"]:
            buenas += [y for s in MU.salas_de(m["id"]) for y in p.mus_piezas(s["id"]) if y["id"].startswith("h:")]
        otras = [x for x in MU.PIEZAS if x["id"] not in e["piezas"] and p.mus_pieza_visible(x)]
        random.shuffle(otras)
        lista = buenas + otras[:max(3, 8 - len(buenas))]
        random.shuffle(lista)
        return lista

    def tema(e):
        def f():
            elegido["tema"] = e
            elegido["lista"] = candidatas(e)
            app.cerrar(mt)
            piezas()
        return f

    def piezas():
        quedan = 3 - len(elegido["piezas"])
        if quedan <= 0:
            return publico()

        def tomar(x):
            def f():
                elegido["piezas"].append(x["id"])
                app.cerrar(mp)
                piezas()
            return f
        mp = Menu(app, tr("Elige una pieza para «{titulo}»: quedan {n}").format(titulo=elegido["tema"]["titulo"], n=quedan),
                  [Opcion(x["nombre"], tomar(x), ayuda=MU.sala(x["sala"])["nombre"] if MU.sala(x["sala"]) else None) for x in elegido["lista"] if x["id"] not in elegido["piezas"]])
        app.abrir(mp)

    def publico():
        def tomar(k):
            def f():
                elegido["publico"] = k
                app.cerrar(mq)
                fecha()
            return f
        mq = Menu(app, tr("¿Para quién la pensáis?"), [Opcion(_may(nombres[k]), tomar(k), ayuda=tr("La difusión y los horarios se piensan para ese público.")) for k in MU.PUBLICOS])
        app.abrir(mq)

    def fecha():
        def tomar(dia):
            def f():
                e = elegido["tema"]
                p.mus()["expo"] = {"id": e["id"], "museo": m["id"], "titulo": e["titulo"], "dia": dia, "piezas": list(elegido["piezas"]), "publico": elegido["publico"], "hecha": False}
                app.cerrar(mf)
                p.son("inauguracion", cat="interfaz", vol=0.4)
                app.decir(AJ.frase("frases_expo_fijada", titulo=e["titulo"], dia=p.fecha_txt(dia)), True)
                refrescar()
            return f
        mf = Menu(app, tr("¿Qué día se inaugura?"), [Opcion(tr("El {dia}").format(dia=p.fecha_txt(d)), tomar(d), ayuda=tr("Ese día, ven al museo para la inauguración. Si no vienes, se inaugura igual."))
                                                     for d in range(p.dia + AJ.entero("expo_dias_min"), p.dia + AJ.entero("expo_dias_max") + 1)])
        app.abrir(mf)
    mt = Menu(app, tr("Una exposición temporal: ¿de qué?"), [Opcion(e["titulo"], tema(e), ayuda=e["desc"] or None) for e in temas])
    app.abrir(mt)


def resultado_expo(p, e, presente):
    """La inauguración: cuánta gente viene y qué pasa. Devuelve el texto."""
    tema = next((x for x in MU.EXPOSICIONES if x["id"] == e.get("id")), None)
    e["hecha"] = True
    if tema is None:
        return ""
    encajan = sum(1 for x in e.get("piezas", []) if x in tema["piezas"] or (tema["fondo"] and str(x).startswith("h:")))
    acierta = e.get("publico") == tema["publico"]
    mid = e.get("museo")
    fama = p.mus_fama(mid)
    gente = int(AJ("expo_publico") * (0.4 + encajan / 3.0) * (1.3 if acierta else 0.8) * (0.5 + fama / 100.0) * random.uniform(0.85, 1.15) * (1.2 if presente else 1.0))
    m = MU.museo_id(mid) or {"director": tr("el director")}
    t = AJ.frase("frases_expo_inaugura", director=_may(m["director"]), gente=gente, titulo=e["titulo"])
    p.j.stats["exposiciones"] = p.j.stats.get("exposiciones", 0) + 1
    if encajan >= 2 and acierta:
        p.mus_cambiar_fama(mid, AJ("fama_expo"))
        prima = int(AJ("expo_prima") * (1 + 0.5 * max(0, p.mus_puesto())))
        if p.j.contrato and p.j.contrato.get("empleo") == MU.EMPLEO:
            p.j.contrato["meritos"] = int(p.j.contrato.get("meritos", 0)) + 1
            p.sv_encargo("museo_expo", p.hon_ingresar(prima))      # en un servidor: un encargo que reconoce, con su tope
        else:
            prima = 0
        t += " " + AJ.frase("frases_expo_buena", titulo=e["titulo"], euros=prima)
    else:
        p.mus_cambiar_fama(mid, -AJ("fama_expo") / 2.0)
        t += " " + AJ.frase("frases_expo_mala", titulo=e["titulo"])
    return t


def inaugurar(p, m, l):
    e = p.mus().get("expo")
    st = {}

    def fin():
        st["t"] = resultado_expo(p, e, presente=True)
        p.pasar_horas(1)
    c = Ceremonia(p, tr("Inauguración de «{titulo}»").format(titulo=e["titulo"]), al_acabar=fin, final=lambda: st.get("t", ""))
    c.bucle("grupo_visita", 0.3)
    _dice(c, 0.5, tr("la inauguración"), tr("La sala está llena de invitados, copas y periodistas."), son="audioguia")
    c.paso(_seg("medio"), tr("la inauguración"), lambda: c.elegir(tr("{director} te pide unas palabras. ¿Qué dices?").format(director=_may(m["director"])), [
        (tr("Contar por qué elegiste cada pieza"), "", lambda: c.decir(tr("Lo cuentas con cariño y sin papeles. Aplauden."))),
        (tr("Dar las gracias a todo el equipo"), "", lambda: c.decir(tr("Das las gracias a todos, uno por uno. Al equipo le brillan los ojos."))),
        (tr("Ceder la palabra al director"), "", lambda: c.decir(tr("Haces un gesto y habla el director.")))]))
    _dice(c, _seg("medio"), tr("la cinta"), tr("Suenan las tijeras y los aplausos."), son="inauguracion")
    p.app.abrir(c)
    return c


# ====================================================================== el golpe desde dentro
def golpe_cumple(p, m):
    """¿Se dan las condiciones del golpe (el puesto, la fama en la calle, la joya en su sitio)? Sin mirar si es un servidor."""
    return (p.mus_puesto() >= 1 and p.j.reputacion >= AJ("golpe_fama") and m["golpe_pieza"]
            and m["id"] not in p.mus().get("golpes", []) and MU.pieza(m["golpe_pieza"]) is not None
            and p.mus_pieza_visible(MU.pieza(m["golpe_pieza"])))


def golpe_posible(p, m):
    return not p.mus_golpe_motivo() and golpe_cumple(p, m)


def golpe(p, m, l):
    """El Tasador quiere la joya del museo y tú sabes las alarmas: lo preparas y lo vives esa noche."""
    if pacifismo.avisar(p):
        return
    x = MU.pieza(m["golpe_pieza"])
    st = {"exito": 55, "sospecha": 20, "texto": ""}

    def plan(exito, sospecha, texto):
        def f():
            st["exito"] += exito
            st["sospecha"] += sospecha
            c.decir(texto)
        return f

    def noche():
        c.son("pasos_nave", vol=0.5)
        if random.random() * 100 < st["exito"]:
            euros = int(m["golpe_valor"] * AJ("golpe_parte") / 100.0)
            p.mus()["robadas"][x["id"]] = 0                   # vendida: ya no vuelve
            p.j.dinero += euros
            p.hon_negro(euros)
            p.j.stats["golpes_museo"] = p.j.stats.get("golpes_museo", 0) + 1
            p.mus_cambiar_fama(m["id"], -15)
            st["texto"] = AJ.frase("frases_golpe_bien", pieza=x["nombre"], euros=euros)
            c.son("dinero", vol=0.6)
        else:
            st["sospecha"] += 30
            c.son("alarma_museo", vol=0.9)
            st["texto"] = AJ.frase("frases_golpe_alarma")
        c.decir(st["texto"])

    def fin():
        d = p.mus()
        d.setdefault("golpes", []).append(m["id"])
        d["golpe"] = {"museo": m["id"], "hecho": True, "sospecha": st["sospecha"], "dia": p.dia, "investigado": False}
        p.pasar_horas(2)
    c = Ceremonia(p, tr("El golpe a {museo}").format(museo=m["nombre"]), al_acabar=fin,
                  al_salir=lambda: setattr(c, "final", tr("Te echas atrás. El Tasador se encoge de hombros: «Otra vez será»."
                                                          )))
    _dice(c, 0.5, tr("el trato"), AJ.frase("frases_tasador") + " " + tr("Quiere {pieza}.").format(pieza=x["nombre"].lower()))
    c.paso(_seg("medio"), tr("la alarma"), lambda: c.elegir(tr("¿Qué haces con la alarma?"), [
        (tr("Desconectar la alarma de la sala con tu código"), tr("Seguro para ellos; tu código queda registrado."), plan(30, 30, tr("Apuntas la hora a la que desconectarás la sala."))),
        (tr("Dejar abierta la ventana del patio"), tr("Algo más arriesgado, y menos rastro."), plan(10, 10, tr("Esa tarde dejas la ventana del patio sin el pestillo."))),
        (tr("Darles una copia de las llaves y que se apañen"), "", plan(-5, 5, tr("Les das la copia en un sobre, sin más.")))]))
    c.paso(_seg("medio"), tr("tu coartada"), lambda: c.elegir(tr("¿Dónde estás esa noche?"), [
        (tr("De guardia, para abrirles tú"), tr("Todo más fácil, y todos los ojos en ti."), plan(20, 25, tr("Te apuntas a la guardia de esa noche."))),
        (tr("En casa, con la luz encendida"), "", plan(0, -10, tr("Esa noche te quedas en casa."))),
        (tr("Cenando en La Gaviota, donde te ve todo el mundo"), tr("La mejor coartada, y sin control de nada."), plan(-10, -20, tr("Cenas en La Gaviota y te aseguras de que te vean.")))]))
    _dice(c, _seg("medio"), tr("la noche"), AJ.frase("frases_golpe_noche"), son="museo_sala", vol=0.4)
    c.paso(_seg("largo"), tr("la noche"), noche)
    p.app.abrir(c)
    return c


def investigacion(p, g):
    """La mañana después del golpe: la policía repasa quién sabía las alarmas."""
    g["investigado"] = True
    if random.random() * 100 < AJ("golpe_pillado_pct") + g.get("sospecha", 0) * 0.5:
        p.decir(AJ.frase("frases_golpe_pillado"))
        p.j.stats["golpes_museo_pillado"] = p.j.stats.get("golpes_museo_pillado", 0) + 1
        if p.j.contrato and p.j.contrato.get("empleo") == MU.EMPLEO:
            p.hon_despedir(tr("el robo del museo"))
        p.hon_antecedente(3, tr("robo en un museo con ayuda desde dentro"))
        p.delito(AJ("golpe_puntos"), tr("robo en un museo"), siempre=True)
    else:
        p.decir(AJ.frase("frases_golpe_limpio"))


# ====================================================================== el menú del museo
def menu_lugar(p, l):
    if MU.museo(l) is None:
        return menu_cementerio(p, l)
    m = MU.museo(l)
    app = p.app
    if p.j.veh and not p.truco_en_vehiculo_al_sitio():
        app.decir(tr("{nombre}. Bájate del vehículo con F para entrar.").format(nombre=l.nombre), True)
        return None
    puesto = p.mus_puesto()
    abierto = p.mus_abierto(m)
    if not abierto and not (puesto >= 0 and p.mus_de_noche() and not p.en_servidor):
        app.son("error")
        from .encuentros import dia_semana
        if m["descanso"] and MU.DIAS[dia_semana(p)] == m["descanso"]:
            app.decir(AJ.frase("frases_descanso", dia=tr(m["descanso"]), museo=_may(m["nombre"])), True)
        else:
            app.decir(AJ.frase("frases_cerrado", museo=_may(m["nombre"]), abre=_hora(m["abre"] * 60)), True)
        return None
    servidor = p.mus_motivo()

    def refrescar():
        mm.refrescar(False)

    def titulo():
        t = l.nombre + ". " + (tr("Abierto hasta las {hora}").format(hora=_hora(m["cierra"] * 60)) if abierto else tr("Cerrado al público: es de noche"))
        return t + ". " + tr("Tienes {dinero} euros").format(dinero=p.j.dinero)

    def opciones():
        ops = []
        if abierto:
            entrada = tr("Visitar con la audioguía") if servidor or not m["entrada"] else tr("Visitar con la audioguía: {euros}").format(euros=_euros(m["entrada"]))
            ops.append(Opcion(entrada, lambda: visita(p, m, l), callado=True,
                              ayuda=tr("Sala por sala, con su sonido: en cada una eliges qué pieza escuchar. Escape para salir antes. Sube el ánimo, una vez al día.")))
            pers = _acompanante(p)
            if pers:
                ops.append(Opcion(tr("Hacer la visita con {nombre}").format(nombre=pers["nombre"]), lambda: visita(p, m, l, pareja=pers, act=_plan(p)), callado=True,
                                  ayuda=tr("Una cita en el museo: pagas las dos entradas, comentáis las piezas y hay momentos para los dos. Cuenta como una cita.")))
            if m["planetario"]:
                hora, ahora = p.mus_proximo_planetario(m)
                if ahora:
                    ops.append(Opcion(tr("Entrar en el planetario") + ("" if servidor else ": " + _euros(AJ.entero("planetario_precio"))), lambda: planetario(p, m, l), callado=True,
                                      ayuda=tr("Una sesión bajo la cúpula, por partes, con su música.")))
                else:
                    sesiones = ", ".join(_hora(x) for x in m["planetario"])
                    ops.append(Opcion(tr("Planetario: sesiones a las {horas}").format(horas=sesiones) + (". " + tr("La próxima, a las {hora}").format(hora=_hora(hora)) if hora is not None else ""),
                                      ayuda=tr("Se puede entrar un rato antes de cada sesión.")))
            if ofrecibles(p, m):
                if servidor:
                    ops.append(Opcion(tr("Donar o vender lo que has encontrado: ") + servidor, ayuda=tr("En un servidor en línea el museo no compra.")))
                else:
                    ops.append(Opcion(tr("Donar o vender lo que has encontrado"), lambda: donar(p, m, refrescar),
                                      ayuda=tr("Lo que sacas buceando o con el detector: el museo lo compra o lo recibe como donación, con tu nombre en la cartela.")))
        ops.append(Opcion(lambda: tr("{museo}: {fama}").format(museo=_may(m["nombre"]), fama=p.mus_fama_txt(m["id"])),
                          ayuda=tr("La fama del museo sube con las buenas visitas, las exposiciones y las donaciones, y baja con los robos.")))
        ops += _ops_trabajo(p, m, l, abierto, refrescar)
        if abierto:
            ops += __import__("juego.menus_mundo_cuenta", fromlist=["x"]).opciones_cronica(p)      # la crónica de Puerto Bravo (cronica.py, 1.8.3)
        return ops
    intro = AJ.frase("frases_entrar", museo=m["nombre"]) if p.mus_una_vez("entrar:" + m["id"]) and abierto else None
    mm = Menu(app, titulo, opciones, intro=intro)
    app.abrir(mm)
    return mm


def _acompanante(p):
    a = getattr(p, "acompanante", None)
    if not a or not a.get("pid"):
        return None
    return p.persona_social(a["pid"])


def _plan(p):
    """El plan de cita «visitar un museo» de los datos (adultos.json, actividades), si está."""
    return next((a for a in p.dato_adulto("actividades") if a.get("id") == "museo"), None)


def _ops_trabajo(p, m, l, abierto, refrescar):
    from .honrado import _n
    ops = []
    puesto = p.mus_puesto()
    c = p.hon_empleo(MU.EMPLEO)
    if c is None:
        return ops
    if puesto < 0:
        if abierto:
            motivo = p.hon_firma_motivo(c)
            pu = c["puestos"][0]
            ops.append(Opcion(tr("Pedir trabajo en el museo: {puesto}, {euros} euros de nómina").format(puesto=pu["nombre"], euros=int(_n(pu, "sueldo")))
                              + (tr('. Ahora no puedes: {motivo}').format(motivo=motivo) if motivo else ""),
                              lambda: p.hon_firmar(c) and refrescar(),
                              ayuda=tr("Un contrato fijo de los museos: visitas guiadas, conservación y guardias de noche. Se asciende a conservador, conservador jefe y director, con buenas evaluaciones y prestigio.")))
        return ops
    servidor = p.mus_motivo()
    if servidor:
        return [Opcion(tr("Trabajar en el museo: ") + servidor, ayuda=tr("En un servidor en línea anterior a la 1.8.1 no hay trabajo en el museo."))]
    # En un servidor el museo no cierra (allí no se puede esperar a que abra): de noche toca la guardia, como sin conexión.
    de_noche = p.en_servidor and p.mus_de_noche()
    if abierto and not de_noche:
        ops.append(Opcion(tr("Hacer una visita guiada"), lambda: visita_guiada(p, m, l), callado=True,
                          ayuda=tr("Un grupo te sigue de sala en sala: eliges qué les explicas y contestas a sus preguntas. Cuenta como turno, y su nota, en tu evaluación.")))
        ops.append(Opcion(tr("Hacer un turno de conservación"), lambda: conservacion(p, m, l), callado=True,
                          ayuda=tr("Recibir una pieza, ver su estado, darle sala, escribir la cartela, vigilar la humedad y la temperatura e informar de los daños. Cuenta como turno.")))
        if puesto >= 1:
            ops.append(Opcion(tr("Tasar lo que traen a vender"), lambda: tasacion(p, m, l), callado=True,
                              ayuda=tr("Alguien trae una pieza: la examinas y decides si es auténtica o falsa. Cuenta como turno.")))
            e = p.mus().get("expo")
            if isinstance(e, dict) and not e.get("hecha"):
                if e.get("museo") == m["id"] and int(e.get("dia", 0)) == p.dia:
                    ops.append(Opcion(tr("Inaugurar «{titulo}»").format(titulo=e["titulo"]), lambda: inaugurar(p, m, l), callado=True,
                                      ayuda=tr("La exposición abre hoy: la cinta, unas palabras y cuánta gente viene.")))
                else:
                    ops.append(Opcion(tr("Tu exposición «{titulo}»: se inaugura el {dia}").format(titulo=e["titulo"], dia=p.fecha_txt(int(e.get("dia", p.dia)))),
                                      ayuda=tr("Ese día, ven al museo donde se hace.")))
            elif any(x["museo"] == m["id"] for x in MU.EXPOSICIONES):
                ops.append(Opcion(tr("Organizar una exposición temporal"), lambda: preparar_expo(p, m, refrescar),
                                  ayuda=tr("Eliges el tema, tres piezas, el público y el día. Si las piezas encajan con el tema y aciertas con el público, el museo gana fama y tú, una prima y un mérito.")))
    elif p.mus_de_noche():
        ops.append(Opcion(tr("Hacer la guardia de noche"), lambda: guardia(p, m, l), callado=True,
                          ayuda=tr("El museo a oscuras, de ronda en ronda. Si alguien entra a robar, tú decides: la policía, la linterna o ir a por él. Cuenta como turno.")))
    if golpe_posible(p, m):
        ops.append(Opcion(tr("Escuchar al Tasador"), lambda: golpe(p, m, l), callado=True,
                          ayuda=tr("Un perista quiere la joya del museo, y tú sabes las alarmas. Es un delito grave: dinero que no puedes justificar, y si la policía tira del hilo, despido y antecedentes.")))
    elif p.mus_golpe_motivo() and golpe_cumple(p, m):
        ops.append(Opcion(tr("El Tasador: ") + p.mus_golpe_motivo(),
                          ayuda=tr("El golpe al museo con ayuda de dentro solo se puede jugar sin conexión.")))
    ops.append(Opcion(lambda: p.hon_contrato_txt(), ayuda=tr("Tu contrato en los museos: ayudante, conservador, conservador jefe y director.")))
    return ops


def cita(p, pers, act, lugar, al_confirmar=None):
    """Una cita con plan que llega a un museo (encuentros.iniciar_cita): la visita juntos. False si este lugar no es un museo."""
    if not MU.es_museo(p, lugar) or not p.mus_abierto(MU.museo(lugar)):
        return False
    return visita(p, MU.museo(lugar), lugar, pareja=pers, act=act, al_confirmar=al_confirmar) is not None


# ====================================================================== el cementerio
def menu_cementerio(p, l):
    app = p.app
    if MU.cementerio(l) is None:
        return None
    if not p.en_servidor and not (CEM("abre") <= p.reloj / 60.0 < CEM("cierra")):
        noche = p.sis.sepulturero.opciones_cementerio(l, abierto=False)     # con la verja cerrada, el turno de noche (sepulturero.py)
        if noche:
            mn = Menu(app, CEM.frase("frases_cerrado", abre=_hora(CEM.entero("abre") * 60)), noche)
            app.abrir(mn)
            return mn
        app.son("error")
        app.decir(CEM.frase("frases_cerrado", abre=_hora(CEM.entero("abre") * 60)), True)
        return None
    d = p.cem()

    def ops():
        lista = [Opcion(tr("Ir a la tumba de tu abuelo") if padre_vivo.vivo(p.j) else tr("Ir a la tumba de tu padre"), lambda: tumba(p, l), callado=True,
                        ayuda=tr("Le dejas flores, limpias la lápida, le hablas y escuchas sus recuerdos. Los recuerdos nuevos llegan según avanza la historia.")),
                 Opcion(tr("Sentarte en un banco"), lambda: banco(p), callado=True, ayuda=tr("Un rato en silencio. Te tranquiliza."))]
        from . import funeraria
        lista += funeraria.opciones_cementerio(p, l, Menu, Opcion)       # despedir a los tuyos que han caído (1.8.3)
        lista += p.sis.sepulturero.opciones_cementerio(l)                  # el turno de sepulturero (sepulturero.py)
        return lista
    intro = CEM.frase("frases_entrar") if p.mus_una_vez("cementerio", d) else None
    mc = Menu(app, l.nombre, ops, intro=intro)
    app.abrir(mc)
    return mc


def banco(p):
    p.son("cementerio", cat="interfaz", vol=0.3)
    p.pasar_horas(0.25)
    p.app.decir(hueco(CEM.frase("frases_banco")), True)
    if p.mus_una_vez("banco", p.cem()):
        p.cambiar_animo(CEM("banco_animo"))


def tumba(p, l):
    app = p.app
    d = p.cem()
    d["visitas"] = int(d.get("visitas", 0)) + 1
    p.j.stats["visitas_tumba"] = d["visitas"]
    p.son("grava_pasos", cat="interfaz", vol=0.7)
    p.pasar_horas(CEM("tumba_horas") / 2.0)                       # el paseo hasta la tumba
    nuevos = p.cem_nuevos()

    def flores():
        precio = 0 if p.en_servidor else CEM.entero("flores_precio")
        if d["hoy"].get("flores") == p.dia:
            app.decir(tr("Ya le has dejado flores hoy. Siguen frescas en el jarrón."), True)
            return
        if precio and not p.pagar_sin_fiar(precio):
            return
        d["hoy"]["flores"] = p.dia
        p.j.stats["flores_tumba"] = p.j.stats.get("flores_tumba", 0) + 1
        p.son("flores_tumba", cat="interfaz", vol=0.8)
        app.decir(CEM.frase("frases_flores"), True)
        p.cambiar_animo(CEM("flores_animo"))

    def limpiar():
        p.son("flores_tumba", cat="interfaz", vol=0.4)
        p.pasar_horas(0.25)
        app.decir(CEM.frase("frases_limpiar"), True)
        if p.mus_una_vez("limpiar", d):
            p.cambiar_animo(CEM("tumba_animo"))

    def hablar():
        hechas = set(getattr(p, "completadas", []) or [])
        final = "m20" in hechas and CEM.lista("frases_hablar_final")
        p.son("cementerio", cat="interfaz", vol=0.3)
        app.decir(CEM.frase("frases_hablar_final") if final and random.random() < 0.5 else CEM.frase("frases_hablar"), True)
        if p.mus_una_vez("hablar", d):
            p.cambiar_animo(CEM("tumba_animo"))

    def ops():
        precio = 0 if p.en_servidor else CEM.entero("flores_precio")
        lista = [Opcion(tr("Dejarle flores") + (": " + _euros(precio) if precio else ""), flores, callado=True, ayuda=tr("Del puesto de la puerta. Sube el ánimo, una vez al día.")),
                 Opcion(tr("Limpiar la lápida"), limpiar, callado=True, ayuda=tr("Quitar las hojas y pasar un trapo.")),
                 Opcion(tr("Hablarle"), hablar, callado=True, ayuda=tr("Contarle cómo te va. Nadie te mete prisa."))]
        rec = p.cem_recuerdos()
        if rec:
            lista.append(Opcion(lambda: tr("Recordarle: {n} recuerdos").format(n=len(p.cem_recuerdos())) + (tr(", {n} nuevos").format(n=len(p.cem_nuevos())) if p.cem_nuevos() else ""),
                                lambda: recuerdos(p), ayuda=tr("Los recuerdos que tienes. Llegan más según avanza tu historia.")))
        lista.append(Opcion(tr("Despedirte"), lambda: app.cerrar(mt), ayuda=tr("Vuelves a la entrada del cementerio.")))
        return lista
    intro = padre_vivo.frase(p.j, CEM, "frases_tumba", padre=p.cem_padre()) + " " + (padre_vivo.frase(p.j, CEM, "frases_recuerdo_nuevo") if nuevos else "")
    mt = Menu(app, tr("La tumba de {padre}").format(padre=p.cem_padre()), ops, intro=intro.strip())
    app.abrir(mt)
    return mt


def recuerdos(p):
    app = p.app

    def oir(r):
        def f():
            escuchar_recuerdo(p, r)
        return f
    oidos = set(p.cem()["oidos"])
    ops = [Opcion(padre_vivo.texto(p.j, r["titulo"]) + ("" if r["id"] in oidos else tr(", nuevo")), oir(r), callado=True,
                  ayuda=tr("Intro pasa a la frase siguiente; Escape lo termina.")) for r in p.cem_recuerdos()]
    if not p.cem_nuevos():
        ops.append(Opcion(CEM.frase("frases_sin_recuerdo"), ayuda=tr("Los recuerdos llegan según avanza tu historia.")))
    app.abrir(Menu(app, tr("Los recuerdos de tu abuelo") if padre_vivo.vivo(p.j) else tr("Los recuerdos de tu padre"), ops))


def escuchar_recuerdo(p, r):
    """Un recuerdo del padre: se lee por el lector como una escena de la historia. Si tiene voz grabada, suena."""
    d = p.cem()
    nuevo = r["id"] not in d["oidos"]
    if nuevo:
        d["oidos"].append(r["id"])
        p.j.stats["recuerdos_padre"] = len(d["oidos"])
    lineas = [(p.txt(q), hueco(p.txt(t), apellido=p.j.apellido or "")) for q, t in r["lineas"]]
    grabadas = [None if padre_vivo.cambia(p.j, r["lineas"][n][1]) else MU.voz_de(r, n) for n in range(len(lineas))] if p.voces_activas() else []

    def fin():
        if nuevo and p.mus_una_vez("recuerdo", d):
            p.cambiar_animo(CEM("tumba_animo"))
    p.son("cementerio", cat="interfaz", vol=0.25)
    p.app.abrir(Dialogo(p.app, [(tr("Narrador"), padre_vivo.texto(p.j, r["titulo"]) + ".")] + lineas, fin, voces=([None] + grabadas) if any(grabadas) else None))
