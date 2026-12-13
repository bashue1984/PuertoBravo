"""Asignaturas sueltas que enseñan algo (1.8.3). Opción «Asignaturas sueltas en la universidad» (Opciones, Golpes, oficios
y encargos): sí (lo de serie) o no.

En la Universidad de San Lucero, además de las carreras, hay asignaturas sueltas y cortas: se pagan, se va a una sesión y
se aprueba con un juego de oído (un examen de preguntas, repetir una serie de sonidos, seguir un compás o reaccionar a
tiempo). Cada una abre algo de verdad en el juego:

- Retórica: en tu juicio, en la última palabra, puedes hacer un alegato final que rebaja la condena o la multa.
- Derecho práctico: las multas (de tráfico y los tratos con la policía) te salen más baratas.
- Química: en el laboratorio de la universidad puedes preparar un botiquín casero, una vez al día.
- Idiomas para el turismo: en los monumentos puedes hacer de guía de turistas extranjeros, una vez al día.
- Música y ritmo: en bares y tabernas puedes tocar un rato a cambio de las propinas, una vez al día.

Si suspendes, puedes volver a presentarte otro día sin pagar de nuevo. Lo aprobado es tuyo para siempre. Necesita la
universidad encendida (opción «La universidad»). Igual para protagonistas hombres y mujeres. En un servidor en línea no
hay asignaturas sueltas.

Los números y las frases (sección asignaturas_cortas) y las asignaturas (asignaturas_sueltas) están en
data/datos/golpes_oficios.json.
"""
import random

from . import contenido
from .i18n import tr
from .ajustes import Ajustes, quien_es
from . import golpes_comun as C

AJ = Ajustes("asignaturas_cortas", {
    "aprobado_pct": 60, "repetir_dias": 1, "retorica_pct": 30, "derecho_pct": 25, "quimica_coste": 15, "quimica_horas": 1,
    "guia_min": 40, "guia_max": 110, "guia_horas": 2, "musica_min": 15, "musica_max": 70, "musica_horas": 1, "prestigio": 1,
}, {
    "tipos_guia": ["monumento"],
    "tipos_musica": ["taberna", "bar", "comida"],
    "frases_aprueba": [tr("¡Aprobad[o|a]! El profesor firma tu hoja: {nombre} es tuya.")],
    "frases_suspende": [tr("Esta vez no. «Vuelva otro día, que se nota que puede», dice el profesor.")],
    "frases_alegato": [tr("Te levantas y hablas como te enseñaron en Retórica: pausas, mirada al tribunal y una historia que se entiende. La sala se queda en silencio."),
                       tr("Tu alegato empieza flojo y acaba como en las películas. Hasta la fiscal toma notas.")],
    "frases_quimica": [tr("En el laboratorio mezclas alcohol, vendas y una pomada de tu receta. Botiquín casero listo.")],
    "frases_guia": [tr("Un grupo de turistas te sigue de monumento en monumento. Les cuentas la historia de Puerto Bravo en su idioma y te dan {euros} euros de propina.")],
    "frases_musica": [tr("Coges la guitarra del local y tocas un rato. La gente acompaña con palmas y el bote se llena: {euros} euros.")],
}, cero=("prestigio",))

# {"id", "nombre", "profesor", "efecto" (retorica, derecho, quimica, idiomas o musica), "juego" (preguntas, orden, compas o
# senal), "precio", "horas", "intro", "abre" (qué te da), "objetivo", "sonidos" (en orden, los cuatro de las flechas),
# "preguntas" [{"p", "r": [respuestas], "ok": índice de la buena}]}
ASIGNATURAS_SERIE = [
    {"id": "retorica", "nombre": tr("Retórica"), "profesor": tr("la profesora Montalbán"), "efecto": "retorica", "juego": "preguntas", "precio": 180, "horas": 2,
     "intro": tr("Un examen corto sobre cómo convencer a quien te escucha."), "abre": tr("Un alegato final en tu juicio que rebaja la pena."),
     "preguntas": [{"p": tr("¿Qué conviene hacer antes de lo más importante de un discurso?"), "r": [tr("Una pausa"), tr("Gritar"), tr("Cambiar de tema")], "ok": 0}]},
]
ASIGNATURAS = [dict(x) for x in ASIGNATURAS_SERIE]
EFECTOS = ("retorica", "derecho", "quimica", "idiomas", "musica")


def configurar(d):
    v = [x for x in d.get("asignaturas_sueltas", []) if isinstance(x, dict) and x.get("id") and x.get("juego") in ("preguntas", "orden", "compas", "senal")]
    ASIGNATURAS[:] = v or [dict(x) for x in ASIGNATURAS_SERIE]


def activo(p):
    return bool(p.cfg["asignaturas_sueltas"]) and bool(p.cfg["vida_universidad"]) and contenido.permite(p, "asignaturas")


class Asignaturas:
    """Mixin de Partida."""

    def asig(self):
        return C.estado(self, "asignaturas", aprobadas=[], pagadas=[], intento={}, hoy={})

    def asig_tiene(self, efecto):
        """¿Tienes aprobada una asignatura con ese efecto? (aunque luego apagues la opción, lo aprobado se queda)."""
        if self.en_servidor:
            return False
        ap = self.asig()["aprobadas"]
        return any(a.get("efecto") == efecto and a["id"] in ap for a in ASIGNATURAS)

    def asig_factor_multas(self):
        """Con Derecho práctico, las multas cuestan menos (combate.coste_multa y realismo.multar)."""
        return 1.0 - AJ("derecho_pct") / 100.0 if self.asig_tiene("derecho") else 1.0

    def asig_hoy(self, que):
        return self.asig()["hoy"].get(que) == self.dia

    def asig_marcar_hoy(self, que):
        self.asig()["hoy"][que] = self.dia

    def asig_presentarse(self, a):
        d = self.asig()
        if a["id"] not in d["pagadas"]:
            precio = int(C.num(a.get("precio"), 0))
            if precio and not self.pagar(precio):
                return
            d["pagadas"].append(a["id"])
        if d["intento"].get(a["id"], -99) + AJ.entero("repetir_dias") > self.dia:
            self.app.son("error")
            return self.decir(tr("Ya te has presentado hace poco. Vuelve otro día."), True)
        d["intento"][a["id"]] = self.dia
        while self.app.pila and self.app.pila[-1] is not self:
            self.app.cerrar(self.app.pila[-1])
        self.pasar_horas(C.num(a.get("horas"), 2))
        titulo = tr("{a}, con {prof}").format(a=a.get("nombre", ""), prof=a.get("profesor", ""))
        if a["juego"] == "preguntas":
            return self.asig_examen(a, titulo)
        from . import rituales
        rituales.jugar(self, titulo, a["juego"], lambda gana, _p: self.asig_nota(a, gana), intro=quien_es(a.get("intro", "")),
                       sonido=a.get("sonido", "") or "go_moneda", objetivo=int(C.num(a.get("objetivo"), 0)), sonidos_orden=C.textos(a.get("sonidos")) or None)

    def asig_examen(self, a, titulo):
        from .menus import Menu, Opcion
        app = self.app
        preguntas = [q for q in a.get("preguntas", []) if isinstance(q, dict) and q.get("r")]
        random.shuffle(preguntas)
        preguntas = preguntas[:5]
        if not preguntas:
            return self.asig_nota(a, True)
        estado = {"i": 0, "bien": 0}

        def siguiente():
            if estado["i"] >= len(preguntas):
                return self.asig_nota(a, estado["bien"] * 100 >= AJ("aprobado_pct") * len(preguntas))
            q = preguntas[estado["i"]]
            orden = list(enumerate(C.textos(q.get("r"))))
            random.shuffle(orden)

            def responder(k):
                def f():
                    app.cerrar(m)
                    if k == int(C.num(q.get("ok"), 0)):
                        estado["bien"] += 1
                        app.son("menu_ok")
                    else:
                        app.son("error")
                    estado["i"] += 1
                    siguiente()
                return f
            m = Menu(app, tr("{t}. Pregunta {n} de {de}: {p}").format(t=titulo, n=estado["i"] + 1, de=len(preguntas), p=q.get("p", "")),
                     [Opcion(t, responder(k), callado=True, ayuda=tr("Intro para elegir esta respuesta y pasar a la siguiente pregunta.")) for k, t in orden], escapable=False)
            app.abrir(m)
        siguiente()

    def asig_nota(self, a, aprueba):
        d = self.asig()
        if aprueba:
            if a["id"] not in d["aprobadas"]:
                d["aprobadas"].append(a["id"])
            self.son("diploma", cat="interfaz")
            if AJ("prestigio"):
                self.cambiar_ciudadania(AJ("prestigio"))
            self.j.stats["asignaturas_sueltas"] = self.j.stats.get("asignaturas_sueltas", 0) + 1
            return self.decir(quien_es(AJ.frase("frases_aprueba", nombre=a.get("nombre", ""))) + " " + quien_es(a.get("abre", "")), True)
        self.app.son("error")
        self.decir(AJ.frase("frases_suspende"), True)


# ====================================================================== en la universidad
def opciones_universidad(p, l, refrescar=None):
    from .menus import Opcion
    if not activo(p) or not ASIGNATURAS:
        return []
    d = p.asig()
    ops = []
    for a in ASIGNATURAS:
        if a["id"] in d["aprobadas"]:
            ops.append(Opcion(tr("Asignatura suelta de {a}: aprobada").format(a=a.get("nombre", "")), ayuda=quien_es(a.get("abre", ""))))
            continue
        pagada = a["id"] in d["pagadas"]
        precio = int(C.num(a.get("precio"), 0))
        ops.append(Opcion(tr("Asignatura suelta de {a}, con {prof}: {precio}").format(a=a.get("nombre", ""), prof=a.get("profesor", ""),
                                                                                    precio=tr("ya pagada") if pagada else C.euros(precio)),
                          lambda a=a: p.asig_presentarse(a), callado=True,
                          ayuda=quien_es(a.get("intro", "")) + " " + tr("Si apruebas: {abre}").format(abre=quien_es(a.get("abre", "")))))
    if p.asig_tiene("quimica") and not p.asig_hoy("quimica"):
        def fabricar():
            if not p.pagar(AJ.entero("quimica_coste")):
                return
            p.asig_marcar_hoy("quimica")
            p.pasar_horas(AJ("quimica_horas"))
            p.j.objetos["botiquin"] = p.j.objetos.get("botiquin", 0) + 1
            p.son("recoger", cat="interfaz")
            p.decir(AJ.frase("frases_quimica") + " " + tr("Llevas {n} botiquines.").format(n=p.j.objetos["botiquin"]), True)
            if refrescar:
                refrescar()
        ops.append(Opcion(tr("Laboratorio: preparar un botiquín casero, {e} de material").format(e=C.euros(AJ.entero("quimica_coste"))), fabricar,
                          ayuda=tr("Lo que aprendiste en Química. Una vez al día.")))
    return ops


def opciones_lugar(p, l):
    """Fuera de la universidad: de guía en los monumentos (Idiomas) y tocar en los bares (Música)."""
    from .menus import Opcion
    if p.en_servidor or not p.cfg["asignaturas_sueltas"]:
        return []
    ops = []

    def trabajo(que, horas, a, b, frase):
        def f():
            p.asig_marcar_hoy(que)
            p.pasar_horas(horas)
            euros = int(round(random.uniform(*sorted((a, b)))))
            p.dar_dinero(euros)
            p.son("multitud" if que == "idiomas" else "musica_local", cat="interfaz", vol=0.5)
            p.decir(AJ.frase(frase, euros=euros), True)
        return f
    if l.tipo in AJ.lista("tipos_guia") and p.asig_tiene("idiomas") and not p.asig_hoy("idiomas"):
        ops.append(Opcion(tr("Hacer de guía para turistas extranjeros"), trabajo("idiomas", AJ("guia_horas"), AJ("guia_min"), AJ("guia_max"), "frases_guia"),
                          ayuda=tr("Lo que aprendiste en Idiomas para el turismo. Una vez al día; pasan unas horas.")))
    if l.tipo in AJ.lista("tipos_musica") and p.asig_tiene("musica") and not p.asig_hoy("musica"):
        ops.append(Opcion(tr("Tocar un rato a cambio de las propinas"), trabajo("musica", AJ("musica_horas"), AJ("musica_min"), AJ("musica_max"), "frases_musica"),
                          ayuda=tr("Lo que aprendiste en Música y ritmo. Una vez al día.")))
    return ops


# ====================================================================== en el juicio
def opcion_alegato(p, e, estado):
    """En la última palabra del juicio, con Retórica: (texto, ayuda, acción) para Escena.elegir, o None."""
    if not p.asig_tiene("retorica"):
        return None
    return (tr("Un alegato final, como en Retórica"), tr("Si te condenan, la pena baja un {n} por ciento.").format(n=AJ.entero("retorica_pct")),
            lambda: (estado.update(retorica=True), e.decir(quien_es(AJ.frase("frases_alegato")))))


def rebaja_sentencia(estado, ver, n):
    """La pena tras un alegato: días o euros, rebajados."""
    if not estado.get("retorica") or ver == "absuelto":
        return n
    return max(1, int(round(n * (1.0 - AJ("retorica_pct") / 100.0))))
