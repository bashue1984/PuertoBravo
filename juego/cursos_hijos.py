"""El colegio y el instituto de tus hijos, curso a curso.

Cada año que cumplen hacen un curso (primero de colegio a los siete años). Al cumplir el siguiente salen las notas de cada
asignatura: cuentan sus estudios (cómo les crías, familia_vida.py), lo que se les da bien, las faltas del año y lo que hayáis repasado. Con
algo suspenso hay recuperación al día siguiente; si siguen quedando demasiadas, repiten. Al acabar el último curso tienen el
título de instituto, que hace falta para ir a la universidad; sin él, de mayores, se les puede pagar el instituto para adultos.

En su menú se ve el curso y las notas, y se repasa con ellos una vez al día: preguntas de verdad, de lo que llevan peor. Con
la opción «examenes_hijos» en jugar, además hacéis juntos el examen de fin de curso.

Lo de cada uno va en su ficha, en h["curso"]. Un hijo de una partida de antes entra en el curso de su edad, y uno que ya era
mayor tiene el título si se le dieron bien los estudios. Subsistema p.sis.cursos_hijos."""
import random
import zlib

from . import cursos as C
from . import familia as F
from . import familia_vida as FV
from .ciudad_viva import Escena
from .cursos import AJ
from .encuentros import dia_semana
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar


def _n(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float(serie)


def _h(clave, h, **kw):
    return F.huecos(AJ.frase(clave), h, **kw)


@registrar
class CursosHijos(Subsistema):
    nombre = "cursos_hijos"

    def __init__(self, p):
        super().__init__(p)
        self.azar = random.Random()

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    # ------------------------------------------------------------------ cuándo vale
    def modo(self):
        return self.p.cfg["cursos_escolares"]

    def activo(self):
        return self.modo() != "no" and bool(C.CURSOS) and F.activo(self.p) and not self.p.en_servidor

    def _limite(self):
        """Lo que puede quedar suspendido y pasar de curso."""
        return {"suave": 99, "exigente": 0}.get(self.modo(), AJ.entero("pendientes_max"))

    # ------------------------------------------------------------------ su curso
    def curso(self, h):
        """Su ficha de estudios, o None si aún no va al colegio (o ya era mayor cuando empezaron los cursos)."""
        c = h.get("curso")
        if isinstance(c, dict) and "n" in c:
            return c
        if self.p.fam_es_adulto(h):
            return None
        edad = self.p.fam_anios(h)
        n = edad - AJ.entero("edad_primero") + 1
        if n < 1:
            return None
        c = h["curso"] = {"n": min(n, C.ultimo()), "edad": edad, "repes": 0, "faltas": 0, "repaso": {}, "hecho": {}, "recu": {}, "historial": [], "titulo": 0}
        return c

    def datos(self, c):
        return C.CURSOS.get(int(c["n"])) or C.CURSOS[C.ultimo()]

    def tiene_titulo(self, h):
        c = h.get("curso")
        if isinstance(c, dict) and "n" in c:
            return bool(c.get("titulo"))
        return self.p.fam_es_adulto(h) and FV.crianza(h)["estudios"] >= AJ("adulto_estudios")

    def permite(self, h, ocupacion):
        """¿Puede dedicarse a eso de mayor? Algunas cosas piden el título (ocupaciones_titulo)."""
        return not self.activo() or ocupacion.get("id") not in AJ.lista("ocupaciones_titulo") or self.tiene_titulo(h)

    def falta(self, h, dias=1):
        """Ha perdido clases (viaje_familia.py)."""
        c = self.curso(h) if self.activo() else None
        if c is not None and not c.get("titulo"):
            c["faltas"] = int(c.get("faltas", 0)) + int(dias)

    # ------------------------------------------------------------------ las notas
    def _aptitud(self, h, asignatura):
        """Lo que se le da bien o mal, fijo para cada hijo."""
        rng = random.Random(zlib.crc32(f"aptitud:{h.get('id')}:{asignatura}".encode("utf-8")))
        return rng.uniform(-AJ("aptitud"), AJ("aptitud"))

    def _previa(self, h, c, asignatura):
        """La nota que sacaría sin contar la suerte del día."""
        n = AJ("base") + FV.crianza(h)["estudios"] / 100.0 * AJ("base_estudios") + self._aptitud(h, asignatura)
        trimestre = h.get("notas")
        if self.p.sis.instituto.activo() and isinstance(trimestre, dict) and self.p.fam_anios(h) >= 13:
            n = n * 0.7 + _n(trimestre.get("nota"), n) * 0.3      # lo que va sacando en el instituto (instituto.py)
        n -= min(3.0, int(c.get("faltas", 0)) * AJ("falta"))
        n += min(AJ("repaso_tope"), _n(c["repaso"].get(asignatura)))
        return n + {"suave": AJ("suave"), "exigente": -AJ("exigente")}.get(self.modo(), 0.0)

    def _nota(self, h, c, asignatura, mas=0.0):
        auto = max(0.0, min(10.0, self._previa(h, c, asignatura) + self.azar.gauss(0, max(1e-6, AJ("azar"))) + mas))
        jugada = c["hecho"].get(asignatura)
        if jugada is None:
            return auto
        peso = AJ("examen_peso_pct") / 100.0
        return max(0.0, min(10.0, _n(jugada) * peso + auto * (1.0 - peso)))

    def _suspensas(self, notas):
        return [a for a, n in notas.items() if n < AJ("nota_aprobado")]

    def _limpiar(self, c):
        c.update(repaso={}, hecho={}, faltas=0)

    def _apuntar(self, c, notas, repe=False):
        c["historial"] = (c["historial"] + [{"n": int(c["n"]), "media": round(C.media(notas), 1), "repe": bool(repe)}])[-14:]

    # ------------------------------------------------------------------ cada medianoche
    def _al_dia(self, dia=None):
        if not self.activo():
            return
        for h in self.p.fam_hijos():
            self._apuntar_falta(h, self.p.dia - 1)
            t = self.avanzar(h)
            if t:
                self.p.sis.movil.notificar(t)
                if self.p.fam_es_adulto(h) or self.p.fam_contigo(h):
                    self.p.decir(t)

    def al_ser_mayor(self, h):
        """Justo antes de decidir a qué se dedica de mayor (familia_vida.vida): salen las notas que falten."""
        t = self.avanzar(h) if self.activo() else ""
        if t:
            self.p.sis.movil.notificar(t)
            self.p.decir(t)

    def _apuntar_falta(self, h, ayer):
        """¿Faltó ayer a clase? Lo dicen el colegio (familia.py) y el instituto (instituto.py)."""
        if self.curso(h) is None or dia_semana(self.p, ayer) >= 5:
            return
        i = h.get("insti") if self.p.sis.instituto.activo() else None
        if (h.get("hoy") or {}).get("sin_colegio") == ayer or (isinstance(i, dict) and i.get("dia") == ayer and i.get("estado") == "novillos"):
            self.falta(h)

    def avanzar(self, h):
        """Pone sus estudios al día con su edad. Devuelve lo que hay que contar, o vacío. Se puede llamar las veces que sea."""
        nuevo = not isinstance(h.get("curso"), dict)
        c = self.curso(h)
        if c is None:
            return ""
        if c.get("adultos"):
            return self._adultos(h, c)
        if c.get("titulo") or c.get("dejado"):
            return ""
        edad = self.p.fam_anios(h)
        if nuevo:
            return _h("frases_empieza", h, curso=self.datos(c)["nombre"]) if c["n"] == 1 else ""
        t = ""
        if c.get("recu") and (self.p.dia > int(c["recu"]["dia"]) or edad >= 18):
            t, pasa = self._recuperar(h, c)
            if not pasa:
                c["edad"] = edad                                 # este año lo pasa repitiendo el que no aprobó
        nota = ""                                                # si han pasado varios años de golpe, solo se cuenta el último
        while c["edad"] < edad and not c.get("titulo"):
            c["edad"] += 1
            nota = self._cerrar_curso(h, c, c["edad"] == edad and edad < 18)
        t = " ".join(x for x in (t, nota) if x)
        if edad >= 18 and not c.get("titulo"):
            c["dejado"] = True
            t = _h("frases_sin_titulo", h, curso=self.datos(c)["nombre"])
        elif t and self.toca_examen(h) and self.p.cfg["examenes_hijos"] == "jugar" and not c.get("recu"):
            t += " " + _h("frases_examen_hoy", h)
        return t

    def _cerrar_curso(self, h, c, con_recuperacion):
        """Salen las notas del curso. Con algo suspenso queda la recuperación para mañana, o se hace ya si no hay tiempo."""
        notas = {a: self._nota(h, c, a) for a in self.datos(c)["asignaturas"]}
        mal = self._suspensas(notas)
        if mal and con_recuperacion:
            FV.sumar(h, {"estudios": -AJ("suspenso_estudios")})
            c["recu"] = {"dia": self.p.dia, "notas": notas, "asigs": mal}
            c["hecho"] = {}
            self.p.son("examen_suspenso", cat="interfaz", vol=0.5)
            return _h("frases_suspende", h, asigs=C.lista_txt(mal))
        if mal:
            notas.update({a: self._nota(h, c, a, AJ("recuperacion_mas")) for a in mal})
            if len(self._suspensas(notas)) > self._limite():
                return self._repetir(h, c, notas)
        return self._pasar(h, c, notas)

    def _recuperar(self, h, c):
        """(lo que se cuenta, si pasa de curso) tras la recuperación."""
        r = c["recu"]
        c["recu"] = {}
        notas = dict(r["notas"])
        notas.update({a: max(_n(notas.get(a)), self._nota(h, c, a, AJ("recuperacion_mas"))) for a in r["asigs"]})
        mal = self._suspensas(notas)
        if len(mal) > self._limite():
            return self._repetir(h, c, notas), False
        t = self._pasar(h, c, notas)
        if c.get("titulo"):
            return t, True
        nombre = self.datos(c)["nombre"]
        return (_h("frases_pendiente", h, curso=nombre, asigs=C.lista_txt(mal)) if mal else _h("frases_recupera", h, curso=nombre)), True

    def _repetir(self, h, c, notas):
        p = self.p
        self._apuntar(c, notas, True)
        self._limpiar(c)
        c["repes"] = int(c.get("repes", 0)) + 1
        h["carino"] = max(0.0, _n(h.get("carino"), 50) - AJ("repetir_carino"))
        p.cambiar_animo(-AJ("repetir_animo"))
        p.son("examen_suspenso", cat="interfaz", vol=0.6)
        return _h("frases_repite", h, curso=self.datos(c)["nombre"])

    def _pasar(self, h, c, notas):
        p = self.p
        self._apuntar(c, notas)
        self._limpiar(c)
        m = C.media(notas)
        bien = m >= AJ("nota_buena")
        if bien:
            FV.sumar(h, {"estudios": AJ("buena_estudios")})
        if c["n"] >= C.ultimo():
            c["titulo"] = p.dia
            h["carino"] = min(100.0, _n(h.get("carino"), 50) + AJ("titulo_carino"))
            p.cambiar_animo(AJ("titulo_animo"))
            self.j.stats["hijos_titulados"] = self.j.stats.get("hijos_titulados", 0) + 1
            p.son("graduacion", cat="interfaz", vol=0.6)
            return _h("frases_titulo", h, media=C.nota_txt(m))
        c["n"] = int(c["n"]) + 1
        p.son("examen_aprobado", cat="interfaz", vol=0.4)
        return _h("frases_pasa_bien" if bien else "frases_pasa", h, curso=self.datos(c)["nombre"], media=C.nota_txt(m))

    def toca_examen(self, h):
        """¿Es el último día del curso? Mañana cumple un año más, o tiene la recuperación pendiente."""
        c = self.curso(h)
        if c is None or c.get("titulo") or c.get("dejado"):
            return False
        manana = self.p.fam_edad_dias(h) + 1.0 / max(0.01, self.p.fam_ritmo())
        return bool(c.get("recu")) or self.p.fam_anios_exactos(h, manana) >= int(c["edad"]) + 1 - 1e-6

    # ------------------------------------------------------------------ de mayor, sin el título
    def _adultos(self, h, c):
        if self.p.dia < int(c["adultos"]):
            return ""
        c.pop("adultos")
        c["titulo"] = self.p.dia
        h["carino"] = min(100.0, _n(h.get("carino"), 50) + AJ("titulo_carino"))
        self.p.son("graduacion", cat="interfaz", vol=0.5)
        return _h("frases_adulto_titulo", h)

    def pagar_adultos(self, h):
        if not self.p.pagar(AJ.entero("adulto_precio")):
            return ""
        c = h.get("curso")
        if not isinstance(c, dict) or "n" not in c:              # ya era mayor cuando empezaron los cursos
            c = h["curso"] = {"n": C.ultimo(), "edad": 18, "repes": 0, "faltas": 0, "repaso": {}, "hecho": {}, "recu": {}, "historial": [], "titulo": 0, "dejado": True}
        c["adultos"] = self.p.dia + AJ.entero("adulto_dias")
        return _h("frases_adulto_paga", h, dias=AJ.entero("adulto_dias"))

    # ------------------------------------------------------------------ repasar y examinarse juntos
    def _pendientes(self, c):
        return list(c["recu"]["asigs"]) if c.get("recu") else list(self.datos(c)["asignaturas"])

    def motivo(self, h, en_casa, que="repaso"):
        """Por qué ahora no se puede, o vacío."""
        p = self.p
        if (h.get("hoy") or {}).get(que) == p.dia:
            return tr("hoy ya habéis repasado") if que == "repaso" else tr("ya está hecho: mañana, las notas")
        if not p.fam_contigo(h):
            return tr("hoy no está contigo")
        hora = p.sis.instituto.ausente(h, p.dia, int(p.reloj // 60) % 24)
        if hora is not None:
            return tr("está fuera hasta las {hora}").format(hora="%d:00" % hora)
        return ""

    def _escena(self, h, titulo, al_acabar, **kw):
        e = Escena(self.p, titulo, al_acabar=al_acabar, **kw)
        e.bucle("aula_clase", 0.06)
        return e

    def _pasa_rato(self, e, minutos):
        self.p.pasar_horas(minutos / 60.0 * max(0.1, e.hechos / max(1, e.total)))

    def repasar(self, h, en_casa=True, al_acabar=None):
        """Le preguntas la lección: contestas tú, y cada acierto se lo lleva aprendido."""
        p, c = self.p, self.curso(h)
        peores = sorted(self._pendientes(c), key=lambda a: self._previa(h, c, a))
        curso = int(c["n"])
        qs = []
        for k in range(AJ.entero("repaso_preguntas")):
            qs += [(peores[k % len(peores)], q) for q in p.sis.cursos.preguntas(peores[k % len(peores)], curso, 1)]
        factor = 1.0 if en_casa else AJ("repaso_telefono_pct") / 100.0
        h.setdefault("hoy", {})["repaso"] = p.dia

        def fin():
            self._pasa_rato(e, AJ("repaso_minutos"))
            h["carino"] = min(100.0, _n(h.get("carino"), 50) + AJ("repaso_carino") * factor)
            FV.sumar(h, {"estudios": AJ("repaso_estudios") * factor})
            h["ultimo"] = p.dia
            e.final = _h("frases_repaso_fin", h)
            if al_acabar:
                al_acabar()
        e = self._escena(h, tr("Repasar con {n}").format(n=h.get("nombre") or ""), fin,
                         al_salir=lambda: (self._pasa_rato(e, AJ("repaso_minutos")), setattr(e, "final", tr("Lo dejáis a medias."))))
        e.paso(0.5, tr("empezáis"), lambda: (e.son("cuento_pagina", vol=0.6), e.decir(_h("frases_repaso_entra" if en_casa else "frases_repaso_telefono", h))))
        for k, (a, q) in enumerate(qs):
            def una(a=a, q=q):
                def responder(bien, buena):
                    if bien:
                        c["repaso"][a] = min(AJ("repaso_tope"), _n(c["repaso"].get(a)) + AJ("repaso_punto") * factor)
                        e.son("pasar_pagina", vol=0.5)
                    e.decir(_h("frases_repaso_bien", h) if bien else _h("frases_repaso_mal", h, buena=buena))
                p.sis.cursos.preguntar(e, q, a[:1].upper() + a[1:] + ".", responder)
            e.paso(2, tr("la pregunta {n}").format(n=k + 1), una)
        p.app.abrir(e)
        return e

    def examinar(self, h, al_acabar=None):
        """El examen de fin de curso (o la recuperación), contestado entre los dos."""
        p, c = self.p, self.curso(h)
        curso, aciertos, hechas = int(c["n"]), {}, {}
        h.setdefault("hoy", {})["examen"] = p.dia

        def fin():
            self._pasa_rato(e, AJ("repaso_minutos") * 2)
            c["hecho"] = {a: 10.0 * aciertos.get(a, 0) / n for a, n in hechas.items()}
            e.final = _h("frases_examen_fin", h)
            if al_acabar:
                al_acabar()
        e = self._escena(h, tr("El examen de {n}").format(n=h.get("nombre") or ""), fin,
                         al_salir=lambda: (self._pasa_rato(e, AJ("repaso_minutos") * 2), setattr(e, "final", tr("Lo dejas a medias: {n} lo acaba por su cuenta.").format(n=h.get("nombre") or ""))))
        e.paso(0.5, tr("el reparto"), lambda: (e.son("pasar_pagina", vol=0.7), e.decir(_h("frases_examen_entra", h))))
        k = 0
        for a in self._pendientes(c):
            for q in p.sis.cursos.preguntas(a, curso, AJ.entero("examen_preguntas")):
                k += 1

                def una(a=a, q=q):
                    def responder(bien, buena):
                        hechas[a] = hechas.get(a, 0) + 1
                        aciertos[a] = aciertos.get(a, 0) + bool(bien)
                        e.son("tiza_pizarra", vol=0.3)
                    p.sis.cursos.preguntar(e, q, a[:1].upper() + a[1:] + ".", responder)
                e.paso(1.5, tr("la pregunta {n}").format(n=k), una)
        p.app.abrir(e)
        return e

    # ------------------------------------------------------------------ los menús
    def resumen(self, h):
        """Su curso, dicho en una frase."""
        c = self.curso(h)
        if c is None:
            return ""
        if c.get("adultos"):
            return F.huecos(tr("{n} estudia en el instituto para adultos."), h)
        if c.get("titulo"):
            return F.huecos(tr("{n} tiene el título de instituto."), h)
        if c.get("dejado"):
            return F.huecos(tr("{n} dejó el instituto sin el título."), h)
        t = tr("Estudia {curso}.").format(curso=self.datos(c)["nombre"])
        if c.get("recu"):
            t += " " + tr("Mañana recupera {asigs}.").format(asigs=C.lista_txt(c["recu"]["asigs"]))
        elif self.toca_examen(h):
            t += " " + tr("Está de exámenes: las notas salen mañana.")
        return t

    def _detalle(self, h):
        """El menú con sus asignaturas y los cursos pasados."""
        p, c = self.p, self.curso(h)
        ops = []
        if not (c.get("titulo") or c.get("dejado")):
            for a in self._pendientes(c):
                n = self._previa(h, c, a)
                como = tr("va muy bien") if n >= AJ("nota_buena") else tr("va bien") if n >= AJ("nota_aprobado") + 0.5 else tr("va justo") if n >= AJ("nota_aprobado") - 0.7 else tr("va mal")
                ops.append(Opcion(tr("{a}: {como}").format(a=a[:1].upper() + a[1:], como=como) + (tr(", con repaso") if c["repaso"].get(a) else ""),
                                  ayuda=tr("Lo que se espera si se examinara hoy. Repasar juntos lo mejora; las faltas lo empeoran.")))
            if c.get("faltas"):
                ops.append(Opcion(tr("Faltas este curso: {n}").format(n=int(c["faltas"])), ayuda=tr("Cada falta baja un poco todas sus notas.")))
        for x in reversed(c["historial"]):
            d = C.CURSOS.get(int(x.get("n", 0)))
            if d:
                ops.append(Opcion(tr("{curso}: {media}").format(curso=d["nombre"][:1].upper() + d["nombre"][1:], media=C.nota_txt(x.get("media", 0))) + (tr(", lo repitió") if x.get("repe") else ""),
                                  ayuda=tr("La nota media de ese curso.")))
        if not ops:
            ops.append(Opcion(tr("Aún no tiene notas"), ayuda=tr("Las primeras salen al acabar el curso.")))
        m = Menu(p.app, tr("Los estudios de {n}").format(n=h.get("nombre") or ""), ops + [Opcion(tr("Volver"), lambda: p.app.cerrar(m))])
        p.app.abrir(m)

    def opciones_hijo(self, h, en_casa, refrescar):
        """Las líneas de su menú (menus_familia.menu_hijo)."""
        if not self.activo():
            return []
        p, c = self.p, self.curso(h)
        ops = []
        if c is not None:
            ops.append(Opcion(lambda: tr("Sus estudios. ") + self.resumen(h), lambda: self._detalle(h), ayuda=tr("Intro abre sus asignaturas, las faltas y las notas de otros cursos.")))
        if p.fam_es_adulto(h):
            if not self.tiene_titulo(h) and not (c or {}).get("adultos"):
                ops.append(Opcion(tr("Pagarle el instituto para adultos: {e}").format(e=euros(AJ.entero("adulto_precio"))),
                                  lambda: (p.app.decir(self.pagar_adultos(h), True), refrescar()), ayuda=F.huecos(tr("En unos días se examina y {n} tendrá el título, que hace falta para la universidad."), h)))
            return ops
        modo = p.cfg["examenes_hijos"]
        if c is None or modo == "solos" or c.get("titulo") or c.get("dejado") or not any(p.sis.cursos.preguntas(a, int(c["n"]), 1) for a in self._pendientes(c)):
            return ops

        def opcion(texto, que, hacer, ayuda):
            motivo = self.motivo(h, en_casa, que)
            ops.append(Opcion(texto + (": " + motivo if motivo else ""), (lambda: p.app.decir(motivo[:1].upper() + motivo[1:] + ".", True)) if motivo else hacer, callado=not motivo, ayuda=ayuda))
        opcion(F.huecos(tr("Repasar con {n}") if en_casa else tr("Repasar con {n} por teléfono"), h), "repaso", lambda: self.repasar(h, en_casa, refrescar),
               tr("Unas preguntas de lo que lleva peor. Cada acierto tuyo le sube la nota, y os acerca. Una vez al día; por teléfono vale la mitad."))
        if modo == "jugar" and self.toca_examen(h):
            opcion(tr("Hacer juntos la recuperación") if c.get("recu") else tr("Hacer juntos el examen de fin de curso"), "examen", lambda: self.examinar(h, refrescar),
                   tr("Contestas las preguntas de cada asignatura. Cuenta más de la mitad de la nota; lo demás lo pone lo que sabe."))
        return ops

    def agenda(self, entrada):
        """Las recuperaciones, en la agenda del móvil."""
        if not self.activo():
            return
        for h in self.p.fam_hijos():
            c = h.get("curso")
            if isinstance(c, dict) and c.get("recu") and not c.get("titulo"):
                entrada(f"recuperacion:{h.get('id')}:{c['recu']['dia']}", int(c["recu"]["dia"]) + 1,
                        F.huecos(tr("Recuperación de {n}: {asigs}"), h, asigs=C.lista_txt(c["recu"]["asigs"])))
