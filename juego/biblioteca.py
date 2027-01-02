"""La Biblioteca Municipal (versión 1.8.1): el carné, la sala de audiolibros, los libros para aprender y los préstamos con
su plazo y su multa.

- Audiolibros (libros_biblioteca, tipo «audiolibro», en estadio_universidad.json): historias escritas para el juego, por
  capítulos. Se escuchan de verdad: el lector de pantalla lee cada parte, con su pausa; Intro pasa a la siguiente, N
  repite y Escape lo deja donde ibas. Cada capítulo pasa un rato y sube el ánimo, con un tope al día.
- Libros para aprender (tipo «estudio»): lecciones que suben un saber con efecto en el juego. Mecánica: el taller te
  cobra menos, porque sabes lo que pides. Cocina: tu mano en la cocina (compra.py). Primeros auxilios: los botiquines te
  curan más. Idiomas: los trabajos pagan algo más, con los turistas. Pesca y conducción: su habilidad, como al
  practicar. Unas pocas lecciones al día; repasar un libro ya leído enseña la mitad.
- En la sala se escucha y se estudia sin carné. Con el carné, gratis, te llevas libros en préstamo y los escuchas o los
  estudias donde quieras, desde el móvil. Hay que devolverlos a tiempo: cada día de retraso, multa, con un tope; con
  una multa sin pagar no se presta nada más.
- Si estudias en la universidad (universidad.py), en la sala también se estudia la asignatura que llevas.

Todo se apaga con la opción «La biblioteca». En un servidor en línea que lleva la ciudad (1.8.1 o posterior) va todo
igual: el carné, los préstamos con su plazo, que corre con los días del servidor, y las multas, que salen de tu
bolsillo. Todo eso va con tu personaje, que se guarda en el servidor. La biblioteca abre a cualquier hora, porque allí
no se puede esperar a que abra. En un servidor anterior se escucha y se estudia en la sala, pero no hay carné, ni
préstamos, ni multas.
"""
from .i18n import tr
from . import hacienda_local as HL
from . import tipos_lugar

from .ajustes import Ajustes
from .formato import euros
from . import registro

AJ = Ajustes("vida_biblioteca", {
    "abre": 9, "cierra": 21, "cierra_domingo": 1, "prestamo_dias": 14, "prestamo_max": 3, "multa_dia": 1, "multa_max": 30, "recordar_cada": 3,
    "capitulo_horas": 0.5, "capitulo_animo": 3, "animo_dia_max": 9, "estudio_horas": 1.5, "lecciones_dia": 2, "repaso_pct": 50,
    "letras_segundo": 15, "seg_min": 4, "seg_max": 20,
    "mecanica_descuento": 30, "auxilios_extra": 30, "idiomas_plus": 8, "xp_por_punto": 12,
}, {
    "lugares": ["biblioteca"],
    "frases_entrar": [tr("Empujas la puerta de cristal de la Biblioteca Municipal. Dentro, silencio, olor a papel viejo y alguien que pasa páginas muy despacio.")],
    "frases_cerrada": [tr("La biblioteca está cerrada. Abre de {abre} a {cierra}, y los domingos cierra.")],
    "frases_carne": [tr("La bibliotecaria te hace una foto con una cámara que ha visto tiempos mejores, sella una cartulina y te la da plastificada: «Tu carné, el número {numero}. Puedes llevarte hasta {max} libros, {dias} días cada uno»."),],
    "frases_prestamo": [tr("La bibliotecaria pasa el lector por el código del libro, que pita, y lo sella: «{titulo}. Hasta el {dia}. Que lo disfrutes»."),],
    "frases_devolver": [tr("Devuelves {titulo}. La bibliotecaria lo comprueba y lo deja en el carro de devoluciones: «Gracias, a tiempo»."),],
    "frases_devolver_tarde": [tr("Devuelves {titulo} con {dias} días de retraso. La bibliotecaria te mira por encima de las gafas: «Son {euros} de multa»."),],
    "frases_vence": [tr("Mañana vence el préstamo de {titulo}. Devuélvelo en la Biblioteca Municipal.")],
    "frases_retraso": [tr("La biblioteca te recuerda que llevas {dias} días de retraso con {titulo}. La multa sube cada día.")],
    "frases_capitulo": [tr("{titulo}. Capítulo {n} de {total}: {capitulo}. Lo lee {lector}.")],
    "frases_leccion": [tr("{titulo}. Lección {n} de {total}: {capitulo}.")],
    "frases_fin_capitulo": [tr("Fin del capítulo {n} de {titulo}."), tr("Aquí acaba el capítulo {n}. Cierras los ojos un momento: qué bien sienta una buena historia.")],
    "frases_fin_libro": [tr("Fin de {titulo}. Te quedas un rato en silencio, con la historia todavía dentro.")],
    "frases_aprendes": [tr("Lección aprendida. Tu saber de {saber}: {nivel} de 100.")],
}, cero=("cierra_domingo", "multa_dia", "multa_max", "capitulo_animo", "animo_dia_max", "repaso_pct", "mecanica_descuento", "auxilios_extra", "idiomas_plus",
         "xp_por_punto", "recordar_cada"))

LIBROS = []
_POR_ID = {}
TIPOS = ("audiolibro", "estudio")
SABERES = {"mecanica": tr("mecánica"), "cocina": tr("cocina"), "auxilios": tr("primeros auxilios"), "idiomas": tr("idiomas"),
           "pesca": tr("pesca"), "conduccion": tr("conducción")}
HABILIDADES = ("pesca", "conduccion")      # estos suben la habilidad de siempre (extras2.py)


def _num(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return serie


def _textos(v):
    return [str(x) for x in v if str(x).strip()] if isinstance(v, list) else []


def configurar(datos):
    LIBROS.clear()
    _POR_ID.clear()
    for d in datos.get("libros_biblioteca") or []:
        if not isinstance(d, dict) or not d.get("id"):
            continue
        caps = [{"titulo": str(c.get("titulo") or ""), "partes": _textos(c.get("partes"))} for c in (d.get("capitulos") or []) if isinstance(c, dict) and _textos(c.get("partes"))]
        if not caps:                     # sin capítulos no se carga: bib_capitulo divide entre su número (issue 122, B8k)
            registro.una_vez("biblioteca", "Libro sin capítulos con texto: no se carga", libro=str(d["id"]))
            continue
        b = {"id": str(d["id"]), "titulo": str(d.get("titulo") or d["id"]), "autor": str(d.get("autor") or ""), "lector": str(d.get("lector") or tr("una voz pausada")),
             "tipo": d.get("tipo") if d.get("tipo") in TIPOS else "audiolibro", "desc": str(d.get("desc") or ""),
             "saber": d.get("saber") if d.get("saber") in SABERES else "", "puntos": max(0.0, _num(d.get("puntos"), 10)), "capitulos": caps}
        LIBROS.append(b)
        _POR_ID[b["id"]] = b


def activo(p):
    return bool(p.cfg["vida_biblioteca"]) and bool(LIBROS)


def es_biblioteca(p, l):
    """¿Abre este lugar el menú? Si está en la lista de los datos, o si su tipo dice que es este servicio (tipos_lugar.py)."""
    return l is not None and activo(p) and (getattr(l, "id", l) in AJ.lista("lugares") or tipos_lugar.servicio(l) == "biblioteca")


def libro(ident):
    return _POR_ID.get(ident)


# ---------------------------------------------------------------------- lo que se aprende, con efecto en el juego
def saber(p, que):
    if not activo(p):
        return 0.0
    return max(0.0, min(100.0, _num(p.bib()["saber"].get(que), 0.0)))


def factor_taller(p):
    """Lo que te cobran en el taller: con saber de mecánica, menos. Desde la issue 72 también cuenta la mano que da trabajar
    de mecánico (talleres.py), aunque la biblioteca esté apagada."""
    mecanica = saber(p, "mecanica")
    try:
        from . import talleres
        if talleres.activo(p):
            mecanica = p.tal_mecanica()
    except (AttributeError, KeyError):
        pass
    return 1.0 - min(100.0, mecanica) / 100.0 * AJ("mecanica_descuento") / 100.0


def extra_botiquin(p):
    """La salud de más que cura un botiquín si sabes primeros auxilios."""
    return int(round(saber(p, "auxilios") / 100.0 * AJ("auxilios_extra")))


def plus_idiomas(p):
    """Lo que se suma a la paga de los trabajos si sabes idiomas (los turistas), en tanto por uno."""
    return saber(p, "idiomas") / 100.0 * AJ("idiomas_plus") / 100.0


class Biblioteca:
    """Mixin de Partida."""

    def bib(self):
        d = self.j.biblioteca
        if not isinstance(d, dict):
            d = self.j.biblioteca = {}
        d.setdefault("carne", "")
        d.setdefault("prestados", [])
        d.setdefault("multa", 0)
        d.setdefault("progreso", {})
        d.setdefault("leidos", {})
        d.setdefault("saber", {})
        d.setdefault("hoy", {})
        return d

    def bib_una_vez(self, que):
        hoy = self.bib()["hoy"]
        if hoy.get(que) == self.dia:
            return False
        hoy[que] = self.dia
        return True

    def bib_motivo(self):
        if self.en_servidor and not self.sv_ciudad():
            return tr("En un servidor en línea no hay carné ni préstamos: se escucha y se estudia en la sala.")
        return ""

    def bib_abierta(self):
        from .encuentros import dia_semana
        if self.en_servidor:
            return True
        if AJ("cierra_domingo") and dia_semana(self) == 6:
            return False
        return AJ("abre") <= self.reloj / 60.0 < AJ("cierra")

    def bib_prestado(self, ident):
        return next((x for x in self.bib()["prestados"] if x.get("libro") == ident), None)

    def bib_resumen(self):
        d = self.bib()
        partes = []
        if d["prestados"]:
            partes.append(tr("Tienes {n} en préstamo: {lista}").format(n=len(d["prestados"]), lista="; ".join(
                tr("{titulo}, hasta el {dia}").format(titulo=libro(x["libro"])["titulo"], dia=self.fecha_txt(x["hasta"])) for x in d["prestados"] if libro(x["libro"]))))
        if d["multa"]:
            partes.append(tr("Multa sin pagar: {euros}").format(euros=euros(d["multa"])))
        if not partes:
            partes.append(tr("Con carné") if d["carne"] else tr("Sin carné"))
        return ". ".join(partes)

    def bib_saber_txt(self):
        d = self.bib()["saber"]
        partes = [tr("{saber}, {n} de 100").format(saber=SABERES[k], n=int(saber(self, k))) for k in ("mecanica", "auxilios", "idiomas") if _num(d.get(k), 0) > 0]
        return (tr("Lo que has aprendido en los libros: ") + "; ".join(partes)) if partes else tr("Aún no has estudiado ningún libro de mecánica, primeros auxilios o idiomas")

    # ------------------------------------------------------------------ el carné y los préstamos
    def bib_sacar_carne(self):
        if self.bib_motivo():
            self.app.son("error")
            return self.decir(self.bib_motivo(), True)
        d = self.bib()
        if d["carne"]:
            return self.decir(tr("Ya tienes carné: el número {n}.").format(n=d["carne"]), True)
        import random
        d["carne"] = str(random.Random(f"carne:{self.j.semilla}").randint(1000, 9999))
        self.son("sello_biblioteca", cat="interfaz")
        self.decir(AJ.frase("frases_carne", numero=d["carne"], max=AJ.entero("prestamo_max"), dias=AJ.entero("prestamo_dias")), True)
        return True

    def bib_motivo_prestamo(self, b):
        d = self.bib()
        if self.bib_motivo():
            return self.bib_motivo()
        if not d["carne"]:
            return tr("Para llevarte libros hace falta el carné de la biblioteca. Es gratis.")
        if d["multa"]:
            return tr("Tienes una multa sin pagar de {euros}. Hasta que la pagues no te prestan nada.").format(euros=euros(d["multa"]))
        if self.bib_prestado(b["id"]):
            return tr("Ese ya lo tienes en préstamo.")
        if len(d["prestados"]) >= AJ.entero("prestamo_max"):
            return tr("Ya tienes {n} libros en préstamo, el máximo. Devuelve alguno.").format(n=len(d["prestados"]))
        return ""

    def bib_prestar(self, b):
        motivo = self.bib_motivo_prestamo(b)
        if motivo:
            self.app.son("error")
            self.decir(motivo, True)
            return False
        hasta = self.dia + AJ.entero("prestamo_dias")
        self.bib()["prestados"].append({"libro": b["id"], "hasta": hasta})
        self.j.stats["libros_prestados"] = self.j.stats.get("libros_prestados", 0) + 1
        self.son("sello_biblioteca", cat="interfaz")
        self.decir(AJ.frase("frases_prestamo", titulo=b["titulo"], dia=self.fecha_txt(hasta)) + " " + tr("Lo tienes en el móvil, en Biblioteca."), True)
        return True

    def bib_multa_de(self, x):
        tarde = max(0, self.dia - int(x.get("hasta", self.dia)))
        return HL.multa(self, int(min(AJ("multa_max"), tarde * AJ("multa_dia")))), tarde

    def bib_devolver(self, ident):
        d = self.bib()
        x = self.bib_prestado(ident)
        if x is None:
            return False
        b = libro(ident)
        titulo = b["titulo"] if b else ident
        d["prestados"].remove(x)
        multa, tarde = self.bib_multa_de(x)
        self.son("sello_biblioteca", cat="interfaz", vol=0.6)
        if multa:
            if self.j.dinero >= multa:
                self.j.dinero -= multa
                self.son("caja", cat="interfaz", vol=0.6)
                extra = tr(" La pagas en el mostrador.")
            else:
                d["multa"] = int(d["multa"]) + multa
                extra = tr(" No llevas bastante: queda apuntada. Hasta que la pagues no te prestan nada.")
            self.j.stats["multas_biblioteca"] = self.j.stats.get("multas_biblioteca", 0) + 1
            self.decir(AJ.frase("frases_devolver_tarde", titulo=titulo, dias=tarde, euros=euros(multa)) + extra, True)
        else:
            self.decir(AJ.frase("frases_devolver", titulo=titulo), True)
        return True

    def bib_pagar_multa(self):
        d = self.bib()
        if not d["multa"]:
            return False
        if not self.pagar_sin_fiar(int(d["multa"])):
            return False
        self.decir(tr("Pagas la multa de {euros}. Ya puedes volver a llevarte libros.").format(euros=euros(d["multa"])), True)
        d["multa"] = 0
        return True

    # ------------------------------------------------------------------ escuchar y estudiar
    def bib_capitulo(self, b):
        return int(self.bib()["progreso"].get(b["id"], 0)) % len(b["capitulos"])

    def bib_lecciones_hoy(self):
        h = self.bib()["hoy"].get("lecciones")
        return int(h[1]) if isinstance(h, list) and len(h) == 2 and h[0] == self.dia else 0

    def bib_motivo_leer(self, b):
        if b["tipo"] == "estudio" and self.bib_lecciones_hoy() >= AJ.entero("lecciones_dia") and not self.truco_estudiar():
            return tr("Hoy ya has estudiado {n} lecciones. La cabeza no da para más: mañana sigues.").format(n=AJ.entero("lecciones_dia"))
        return ""

    def bib_terminar_capitulo(self, b):
        """Has escuchado o estudiado un capítulo entero: lo que pasa. Devuelve lo dicho."""
        d = self.bib()
        n = self.bib_capitulo(b)
        partes = []
        horas = AJ("capitulo_horas") if b["tipo"] == "audiolibro" else AJ("estudio_horas")
        self.pasar_horas(horas)
        repaso = int(d["leidos"].get(b["id"], 0)) > 0
        if b["tipo"] == "audiolibro":
            self.j.stats["capitulos_escuchados"] = self.j.stats.get("capitulos_escuchados", 0) + 1
            hoy = d["hoy"].get("animo")
            hoy = hoy if isinstance(hoy, list) and len(hoy) == 2 and hoy[0] == self.dia else [self.dia, 0.0]
            sube = min(AJ("capitulo_animo"), AJ("animo_dia_max") - hoy[1])
            if sube > 0:
                hoy[1] += sube
                self.cambiar_animo(sube)
            d["hoy"]["animo"] = hoy
            partes.append(AJ.frase("frases_fin_capitulo", n=n + 1, titulo=b["titulo"]))
        else:
            h = d["hoy"].get("lecciones")
            d["hoy"]["lecciones"] = [self.dia, (int(h[1]) if isinstance(h, list) and len(h) == 2 and h[0] == self.dia else 0) + 1]
            self.j.stats["lecciones_estudiadas"] = self.j.stats.get("lecciones_estudiadas", 0) + 1
            self.j.stats["horas_estudio"] = self.j.stats.get("horas_estudio", 0) + horas
            puntos = b["puntos"] * (AJ("repaso_pct") / 100.0 if repaso else 1.0)
            partes.append(self.bib_aprender(b["saber"], puntos))
        if n + 1 >= len(b["capitulos"]):
            d["progreso"][b["id"]] = 0
            d["leidos"][b["id"]] = int(d["leidos"].get(b["id"], 0)) + 1
            self.j.stats["libros_terminados"] = self.j.stats.get("libros_terminados", 0) + 1
            if b["tipo"] == "audiolibro":
                partes.append(AJ.frase("frases_fin_libro", titulo=b["titulo"]))
            else:
                partes.append(tr("Has terminado {titulo}. Repasarlo enseña la mitad.").format(titulo=b["titulo"]))
        else:
            d["progreso"][b["id"]] = n + 1
        partes.append(tr("Son las {hora}.").format(hora=self.hora_txt()))
        return " ".join(x for x in partes if x)

    def bib_aprender(self, que, puntos):
        """Lo que enseña una lección, con su efecto en el juego. Devuelve lo dicho."""
        if not que or puntos <= 0:
            return ""
        if que == "cocina":
            self.j.cocina_practica = min(100.0, float(self.j.cocina_practica or 0.0) + puntos)
            return tr("Tu mano en la cocina mejora: {n} de 100.").format(n=int(self.j.cocina_practica))
        if que in HABILIDADES:
            self.ganar_xp(que, puntos * AJ("xp_por_punto"))
            return tr("Has aprendido algo de {saber}: tu habilidad lo nota.").format(saber=SABERES[que]) + " " + self.sis.habilidades.falta_txt(que)
        s = self.bib()["saber"]
        s[que] = round(min(100.0, _num(s.get(que), 0.0) + puntos), 1)
        return AJ.frase("frases_aprendes", saber=SABERES.get(que, que), nivel=int(s[que]))

    # ------------------------------------------------------------------ cada día
    def dia_biblioteca(self):
        if not activo(self) or (self.en_servidor and not self.sv_ciudad()):
            return
        for x in self.bib()["prestados"]:
            b = libro(x.get("libro"))
            if b is None:
                continue
            quedan = int(x.get("hasta", self.dia)) - self.dia
            if quedan == 1:
                self.decir(AJ.frase("frases_vence", titulo=b["titulo"]))
            elif quedan < 0 and AJ.entero("recordar_cada") and (-quedan) % max(1, AJ.entero("recordar_cada")) == 1:
                self.decir(AJ.frase("frases_retraso", titulo=b["titulo"], dias=-quedan))


# ====================================================================== las pantallas
def _segundos(texto):
    return max(AJ("seg_min"), min(AJ("seg_max"), len(texto) / max(1.0, AJ("letras_segundo"))))


def leer(p, b, en_sala=True):
    """Escuchar un capítulo de un audiolibro o estudiar una lección: el lector lee cada parte, con su pausa."""
    from .ciudad_viva import Escena
    motivo = p.bib_motivo_leer(b)
    if motivo:
        p.app.son("error")
        return p.decir(motivo, True)
    n = p.bib_capitulo(b)
    cap = b["capitulos"][n]
    audio = b["tipo"] == "audiolibro"
    e = Escena(p, (tr("Audiolibro: {titulo}") if audio else tr("Estudiando: {titulo}")).format(titulo=b["titulo"]))

    def fin():
        e.final = p.bib_terminar_capitulo(b)
    e.al_acabar = fin

    def salir():
        horas = AJ("capitulo_horas") if audio else AJ("estudio_horas")
        p.pasar_horas(horas * max(0.1, e.hechos / max(1, e.total)))
        e.final = tr("Lo dejas aquí. La próxima vez vuelves a empezar este capítulo.") if audio else tr("Lo dejas a medias. Esta lección no cuenta.")
    e.al_salir = salir
    if not en_sala:
        e.bucle("biblioteca_sala", 0.1)
    cabecera = AJ.frase("frases_capitulo" if audio else "frases_leccion", titulo=b["titulo"], n=n + 1, total=len(b["capitulos"]), capitulo=cap["titulo"], lector=b["lector"])
    e.paso(0.5, cap["titulo"] or tr("el principio"), lambda: (e.son("audiolibro" if audio else "pasar_pagina", vol=0.7), e.decir(cabecera)))
    espera = _segundos(cabecera)
    for k, t in enumerate(cap["partes"]):
        def parte(t=t, k=k):
            if not audio and k:
                e.son("pasar_pagina", vol=0.4)
            e.decir(t)
        e.paso(espera, cap["titulo"] or tr("el capítulo"), parte)
        espera = _segundos(t)
    e.paso(espera, tr("el final"), lambda: e.son("audiolibro" if audio else "pasar_pagina", vol=0.5))
    p.app.abrir(e)
    return e


def menu_libro(p, b, en_sala, refrescar=None):
    from .menus import Menu, Opcion
    app = p.app
    audio = b["tipo"] == "audiolibro"

    def capitulo_txt():
        n = p.bib_capitulo(b)
        cap = b["capitulos"][n]
        return (tr("Escuchar el capítulo {n} de {total}: {titulo}") if audio else tr("Estudiar la lección {n} de {total}: {titulo}")).format(
            n=n + 1, total=len(b["capitulos"]), titulo=cap["titulo"])

    def ref():
        m.refrescar(False)
        if refrescar:
            refrescar()
    ops = [Opcion(capitulo_txt, lambda: leer(p, b, en_sala), callado=True,
                  ayuda=(tr("El lector de pantalla lo lee parte a parte. Intro pasa a la siguiente, N repite, Escape lo deja. Pasa media hora y sube el ánimo.") if audio else
                         tr("La lección, parte a parte. Al acabarla aprendes algo que se nota en el juego. Unas pocas lecciones al día.")))]
    if p.bib()["progreso"].get(b["id"]):
        ops.append(Opcion(tr("Volver a empezar desde el principio"), lambda: (p.bib()["progreso"].pop(b["id"], None), app.decir(tr("Vuelves al principio del libro."), True), ref()),
                          ayuda=tr("La próxima vez empieza por el capítulo uno.")))
    if b["desc"]:
        ops.append(Opcion(b["desc"], ayuda=tr("De qué va el libro.") + (" " + tr("Escrito por {autor}.").format(autor=b["autor"]) if b["autor"] else "")))
    if en_sala:
        x = p.bib_prestado(b["id"])
        if x is not None:
            ops.append(Opcion(tr("Devolverlo"), lambda: (p.bib_devolver(b["id"]), app.cerrar(m), refrescar() if refrescar else None),
                              ayuda=tr("Lo devuelves en el mostrador.")))
        else:
            ops.append(Opcion(tr("Llevártelo en préstamo, {dias} días").format(dias=AJ.entero("prestamo_dias")), lambda: p.bib_prestar(b) and ref(),
                              ayuda=tr("Con el carné. Lo escuchas o lo estudias donde quieras, desde el móvil, y lo devuelves aquí a tiempo; si no, multa.")))
    m = Menu(app, b["titulo"] + ((". " + tr("De {autor}").format(autor=b["autor"])) if b["autor"] else ""), ops)
    app.abrir(m)
    return m


def menu_estantes(p, tipo, refrescar):
    from .menus import Menu, Opcion
    ops = []
    for b in LIBROS:
        if b["tipo"] != tipo:
            continue
        extra = ""
        if p.bib_prestado(b["id"]):
            extra = tr(". Lo tienes en préstamo")
        if b["tipo"] == "estudio" and b["saber"]:
            extra = tr(". Para aprender {saber}").format(saber=SABERES[b["saber"]]) + extra
        if p.bib()["leidos"].get(b["id"]):
            extra += tr(". Ya lo has terminado")
        ops.append(Opcion(lambda b=b, extra=extra: b["titulo"] + extra, lambda b=b: menu_libro(p, b, True, refrescar), ayuda=b["desc"] or None))
    titulo = tr("La sala de audiolibros") if tipo == "audiolibro" else tr("Libros para aprender")
    p.app.abrir(Menu(p.app, titulo, ops or [Opcion(tr("No hay ninguno"))]))


def menu_lugar(p, l):
    from .menus import Menu, Opcion
    app = p.app
    if p.j.veh and not p.truco_en_vehiculo_al_sitio():
        app.decir(tr("{nombre}. Bájate del vehículo con F para entrar.").format(nombre=l.nombre), True)
        return None
    if not p.bib_abierta():
        app.son("error")
        app.decir(AJ.frase("frases_cerrada", abre=f"{AJ.entero('abre')}:00", cierra=f"{AJ.entero('cierra')}:00"), True)
        return None

    def refrescar():
        m.refrescar(False)

    def titulo():
        return l.nombre + ". " + p.bib_resumen()

    def opciones():
        d = p.bib()
        ops = []
        servidor = p.bib_motivo()
        if not d["carne"]:
            ops.append(Opcion(tr("Sacar el carné de la biblioteca: gratis") if not servidor else tr("Carné: ") + servidor,
                              (lambda: (p.bib_sacar_carne(), refrescar())) if not servidor else None,
                              ayuda=tr("Con el carné te llevas libros en préstamo: hasta {max}, {dias} días cada uno.").format(max=AJ.entero("prestamo_max"), dias=AJ.entero("prestamo_dias"))))
        ops.append(Opcion(tr("La sala de audiolibros"), lambda: menu_estantes(p, "audiolibro", refrescar),
                          ayuda=tr("Historias leídas en voz alta, por capítulos. Se escuchan aquí con unos cascos, sin carné. Pasan el rato y suben el ánimo.")))
        ops.append(Opcion(tr("Libros para aprender: mecánica, cocina, primeros auxilios, idiomas y más"), lambda: menu_estantes(p, "estudio", refrescar),
                          ayuda=tr("Lecciones que se notan en el juego: el taller te cobra menos, cocinas mejor, los botiquines curan más, los trabajos pagan algo más o sube una habilidad.")))
        from . import universidad
        c = p.uni_actual() if universidad.activo(p) else None
        if c is not None and not p.uni_acabada(c):
            ops.append(Opcion(tr("Estudiar {asignatura} para la universidad").format(asignatura=p.uni_asignatura(c)), lambda: (p.uni_estudiar(), refrescar()), callado=True,
                              ayuda=tr("Una hora y media con tus apuntes: prepara el examen. Una vez al día.")))
        for x in list(d["prestados"]):
            b = libro(x.get("libro"))
            if b is None:
                continue
            multa, tarde = p.bib_multa_de(x)
            t = tr("Devolver {titulo}").format(titulo=b["titulo"]) + (tr(", con {dias} días de retraso: {euros} de multa").format(dias=tarde, euros=euros(multa)) if tarde else
                                                                      tr(": vence el {dia}").format(dia=p.fecha_txt(x["hasta"])))
            ops.append(Opcion(t, lambda b=b: (p.bib_devolver(b["id"]), refrescar()), callado=True, ayuda=tr("Lo dejas en el mostrador.")))
        if d["multa"]:
            ops.append(Opcion(tr("Pagar la multa: {euros}").format(euros=euros(d["multa"])), lambda: (p.bib_pagar_multa(), refrescar()), ayuda=tr("Hasta que la pagues no te prestan nada.")))
        ops += __import__("juego.menus_mundo_cuenta", fromlist=["x"]).opciones_cronica(p)      # la crónica de Puerto Bravo (cronica.py, 1.8.3)
        ops.append(Opcion(lambda: p.bib_saber_txt(), ayuda=tr("Mecánica: el taller te cobra menos. Primeros auxilios: los botiquines curan más. Idiomas: los trabajos pagan algo más. Lo de cocina va a tu mano en la cocina, y lo de pesca y conducción, a su habilidad.")))
        return ops
    m = Menu(app, titulo, opciones, intro=AJ.frase("frases_entrar") if p.bib_una_vez("entrar") else None)
    app.abrir(m)
    return m


def menu_movil(p):
    """En el móvil: los libros que tienes en préstamo, para escucharlos o estudiarlos donde estés."""
    from .menus import Menu, Opcion

    def ops():
        lista = []
        for x in p.bib()["prestados"]:
            b = libro(x.get("libro"))
            if b is None:
                continue
            multa, tarde = p.bib_multa_de(x)
            t = b["titulo"] + (tr(". Con {dias} días de retraso").format(dias=tarde) if tarde else tr(". Hasta el {dia}").format(dia=p.fecha_txt(x["hasta"])))
            lista.append(Opcion(t, lambda b=b: menu_libro(p, b, False, lambda: m.refrescar(False)), ayuda=b["desc"] or None))
        if p.bib()["multa"]:
            lista.append(Opcion(tr("Multa sin pagar: {euros}. Se paga en la biblioteca").format(euros=euros(p.bib()["multa"])),
                                ayuda=tr("Por devolver libros tarde. Hasta pagarla en el mostrador de la biblioteca, no te prestan más.")))
        lista.append(Opcion(lambda: p.bib_saber_txt(), ayuda=tr("Lo que has aprendido estudiando libros de la biblioteca, y lo que se nota en el juego.")))
        return lista
    m = Menu(p.app, tr("Biblioteca: tus libros"), ops)
    p.app.abrir(m)
    return m
