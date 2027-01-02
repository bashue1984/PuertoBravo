"""Limpiar la casa (opción «limpiar_casa», apagada de serie; solo sin conexión).

Tus casas se ensucian con los días: barrer, fregar, el polvo, la cocina, el baño y la basura. En la casa en la que has
estado se ensucia todo; en la que tienes cerrada, solo se posa el polvo. Se limpia desde el menú de la casa, tarea a
tarea o todo seguido, y cada una lleva sus minutos; o se paga a una empresa de limpieza. Una casa hecha un desastre
quita un poco de ánimo al entrar, una vez al día, y con «realista» se nota también con quien vive contigo; tenerla en
orden sube un poco el ánimo, una vez al día.

Quien vive contigo también limpia (opción «limpieza_convive»: no, normal o mucho): depende de lo ordenada que sea esa persona,
de si es fin de semana y de cómo os llevéis; si lo suyo no es limpiar, a veces paga a la empresa. Los hijos mayores echan
una mano, y una vez al día se le puede pedir.

Las tareas (tiendas_casa.json, tareas_casa), los números y las frases (casa_limpia), en los datos y en el editor. Lo que
se guarda, en j.tiendas_casa (estado_tiendas_casa.py).
"""
import random
import zlib

from .i18n import tr
from . import saneamiento
from .ajustes import Ajustes, quien_es
from .formato import euros
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("casa_limpia", {
    "suave": 0.5, "realista": 1.0, "se_nota": 25, "sucia": 60, "limpio_hasta": 10, "animo_sucia": 1, "animo_limpia": 2,
    "pareja_sucia": 1, "pareja_limpia": 1, "servicio_minimo": 25, "servicio_por_punto": 0.15, "servicio_horas": 2,
    "convive_orden": 0.5, "convive_afinidad": 0.4, "convive_finde": 20, "convive_mucho": 1.6, "convive_tareas": 3, "convive_empresa_pct": 40, "hijo_pct": 30,
}, {
    "frases_sucia": [tr("La casa está hecha un desastre. Da pereza hasta entrar."), tr("Huele a cerrado y hay cosas por el suelo: la casa pide una limpieza.")],
    "frases_ordenada": [tr("La casa reluce. Da gusto estar aquí.")],
    "frases_servicio": [tr("Vienen dos personas con sus cubos y sus trapos, y en un rato la casa parece otra. Pagas {euros}.")],
    "frases_pareja": [tr("{n} se queja de cómo está la casa: «Esto no puede seguir así».")],
    "frases_convive": [tr("{n} ha estado limpiando: {tareas}.")],
    "frases_convive_empresa": [tr("{n} ha llamado a una empresa de limpieza, y paga la cuenta. La casa está como nueva.")],
    "frases_hijo": [tr("{n} echa una mano en casa: {tareas}.")],
    "frases_pedir_si": [tr("«Vale, ya me pongo yo», dice {n}. Se ocupa de esto: {tareas}.")],
    "frases_pedir_no": [tr("«Hoy no tengo el cuerpo para eso», dice {n}. Otro día será.")],
    "frases_pareja_limpia": [tr("{n} se da cuenta de que has limpiado y te lo agradece.")],
}, cero=("animo_sucia", "animo_limpia", "pareja_sucia", "pareja_limpia", "servicio_minimo", "servicio_por_punto", "servicio_horas", "convive_orden", "convive_afinidad", "convive_finde", "convive_empresa_pct", "hijo_pct"))

TAREAS = [
    {"id": "barrer", "nombre": tr("Barrer el suelo"), "por_dia": 14, "minutos": 20, "sonido": "barrer_casa", "frase": tr("Barres de una punta a otra, también debajo del sofá.")},
    {"id": "fregar", "nombre": tr("Fregar el suelo"), "por_dia": 9, "minutos": 25, "sonido": "fregar_suelo", "frase": tr("Friegas el suelo y abres las ventanas para que seque.")},
    {"id": "polvo", "nombre": tr("Quitar el polvo"), "por_dia": 7, "minutos": 15, "sonido": "quitar_polvo", "cerrada": True, "frase": tr("Pasas el trapo por los muebles y las estanterías.")},
    {"id": "cocina", "nombre": tr("Limpiar la cocina y los platos"), "por_dia": 18, "minutos": 20, "sonido": "fregar_platos", "frase": tr("Friegas los platos y dejas la encimera sin una miga.")},
    {"id": "bano", "nombre": tr("Limpiar el baño"), "por_dia": 11, "minutos": 20, "sonido": "cisterna", "frase": tr("Dejas el baño como para una visita.")},
    {"id": "basura", "nombre": tr("Sacar la basura"), "por_dia": 25, "minutos": 5, "sonido": "basura_bolsa", "frase": tr("Cierras la bolsa y la bajas al contenedor.")},
]


def _num(d, k, serie=0.0):
    try:
        return max(0.0, float(d.get(k, serie)))
    except (TypeError, ValueError):
        return float(serie)


@registrar
class CasaLimpia(Subsistema):
    nombre = "casa_limpia"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    # ------------------------------------------------------------------ el estado
    def modo(self):
        if self.p.truco("casas_limpias"):
            return "no"
        v = self.p.cfg["limpiar_casa"]
        return v if v in ("suave", "realista") and not self.p.en_servidor else "no"

    def activa(self):
        return self.modo() != "no"

    def tareas(self):
        return [t for t in self.p.datos.get("tareas_casa", []) if isinstance(t, dict) and t.get("id") and t.get("nombre")] or TAREAS

    def _casa(self, cid):
        return self.j.tiendas_casa.casas.setdefault(cid, {})

    def suciedad(self, cid, tarea):
        if self.p.truco("casas_limpias"):
            return 0.0
        return min(100.0, _num(self._casa(cid), tarea["id"]))

    def media(self, cid):
        tareas = self.tareas()
        return sum(self.suciedad(cid, t) for t in tareas) / len(tareas)

    def mias(self):
        return [cid for cid in self.j.propiedades if (l := self.p.lug(cid)) is not None and l.tipo == "casa"]

    def estado_txt(self, n):
        return tr("reluciente") if n < AJ("limpio_hasta") else tr("pasable") if n < AJ("se_nota") else tr("algo de suciedad") if n < AJ("sucia") else tr("hecho un desastre")

    # ------------------------------------------------------------------ se ensucia
    def _al_dia(self, dia=0):
        if not self.activa():
            return
        e, f = self.j.tiendas_casa, AJ(self.modo())
        vivida = self.j.convive_casa if self.j.convive else ""
        for cid in self.mias():
            usada = cid == vivida or int(e.casa_usada.get(cid, -99)) >= self.p.dia - 1
            casa = self._casa(cid)
            for t in self.tareas():
                if usada or t.get("cerrada"):
                    casa[t["id"]] = round(min(100.0, self.suciedad(cid, t) + _num(t, "por_dia", 10) * f), 2)
        self._limpian(vivida if vivida in self.mias() else "")
        if self.modo() == "realista" and vivida in self.mias() and self.media(vivida) >= AJ("sucia") and AJ("pareja_sucia"):
            pers = self.p.conviviente()
            if pers is not None:
                self.p.sumar_afinidad(self.j.convive, -AJ.entero("pareja_sucia"))
                self.p.decir(quien_es(AJ.frase("frases_pareja", n=pers["nombre"])))

    # ------------------------------------------------------------------ quien vive contigo
    def orden(self, pers):
        """Lo ordenada que es esa persona, de 0 a 100: siempre lo mismo para cada una."""
        return random.Random(zlib.crc32(("orden:" + str(pers.get("id") or pers.get("nombre"))).encode("utf-8"))).randint(10, 100)

    def ganas(self, pers):
        """Lo que le apetece limpiar hoy, por ciento: su manera de ser, si es fin de semana y cómo os lleváis."""
        modo = self.p.cfg["limpieza_convive"]
        if modo == "no":
            return 0.0
        n = self.orden(pers) * AJ("convive_orden") + self.p.relacion(self.j.convive)["afinidad"] * AJ("convive_afinidad")
        n += AJ("convive_finde") if (self.p.dia - 1) % 7 >= 5 else 0.0
        return max(0.0, min(100.0, n * (AJ("convive_mucho") if modo == "mucho" else 1.0)))

    def _sucias(self, cid, cuantas):
        return sorted((t for t in self.tareas() if self.suciedad(cid, t) >= AJ("se_nota")), key=lambda t: -self.suciedad(cid, t))[:cuantas]

    def _hacen(self, cid, tareas):
        for t in tareas:
            self._casa(cid)[t["id"]] = 0.0
        return ", ".join(t["nombre"][:1].lower() + t["nombre"][1:] for t in tareas)

    def _limpian(self, cid):
        """Al acabar el día, en la casa donde vives con alguien o con tus hijos."""
        p = self.p
        if p.cfg["limpieza_convive"] == "no":
            return
        pers = p.conviviente() if cid else None
        if pers is not None and self._sucias(cid, 1) and not p.sis.pareja_dia.estuvo_fuera(p.j.convive):      # si ha pasado el día contigo, no ha limpiado
            ganas = self.ganas(pers)
            if random.random() * 100 < ganas:
                p.decir(quien_es(AJ.frase("frases_convive", n=pers["nombre"], tareas=self._hacen(cid, self._sucias(cid, AJ.entero("convive_tareas"))))))
            elif self.media(cid) >= AJ("sucia") and random.random() * 100 < AJ("convive_empresa_pct"):
                self._hacen(cid, self.tareas())
                p.decir(quien_es(AJ.frase("frases_convive_empresa", n=pers["nombre"])))
        casa = cid or next((c for c in self.mias() if int(self.j.tiendas_casa.casa_usada.get(c, -99)) >= p.dia - 1), "")
        for h in p.fam_hijos() if casa else []:
            if p.fam_etapa(h)["id"] == "adolescente" and p.fam_contigo(h) and self._sucias(casa, 1) and random.random() * 100 < AJ("hijo_pct"):
                p.decir(quien_es(AJ.frase("frases_hijo", n=h["nombre"], tareas=self._hacen(casa, self._sucias(casa, 1)))))

    def pedir(self, l, pers):
        """Le pides que limpie, una vez al día. Devuelve la frase."""
        self._una_vez("pedir")
        if random.random() * 100 >= min(95.0, self.ganas(pers) + AJ("convive_finde")):
            return quien_es(AJ.frase("frases_pedir_no", n=pers["nombre"]))
        tareas = self._sucias(l.id, AJ.entero("convive_tareas"))
        self._suena(tareas[0])
        return quien_es(AJ.frase("frases_pedir_si", n=pers["nombre"], tareas=self._hacen(l.id, tareas)))

    def _una_vez(self, clave):
        """¿Es la primera vez hoy? Lo del ánimo y lo de la pareja solo cuentan una vez al día."""
        d = self.j.tiendas_casa.casa_dias
        if d.get(clave) == self.p.dia:
            return False
        d[clave] = self.p.dia
        return True

    def al_llegar(self, l):
        """Al abrir el menú de una casa tuya: queda apuntado que la usas. Devuelve la frase si está hecha un desastre."""
        if not self.activa() or l.id not in self.mias():
            return ""
        self.j.tiendas_casa.casa_usada[l.id] = self.p.dia
        if self.media(l.id) < AJ("sucia"):
            return ""
        if self._una_vez("sucia") and AJ("animo_sucia"):
            self.p.cambiar_animo(-AJ.entero("animo_sucia"))
        return quien_es(AJ.frase("frases_sucia"))

    # ------------------------------------------------------------------ limpiar
    def _suena(self, tarea):
        if tarea.get("sonido"):
            self.p.son(tarea["sonido"], cat="interfaz", vol=0.6)

    def _en_orden(self, cid):
        """Lo que gana quien deja la casa en orden: ánimo y, si vive con alguien, que se lo agradezcan. Una vez al día."""
        if self.media(cid) >= AJ("limpio_hasta"):
            return []
        partes = []
        if self._una_vez("limpia"):
            partes.append(quien_es(AJ.frase("frases_ordenada")))
            self.p.cambiar_animo(AJ.entero("animo_limpia"))
        pers = self.p.conviviente() if cid == self.j.convive_casa else None
        if pers is not None and AJ("pareja_limpia") and self._una_vez("pareja"):
            self.p.sumar_afinidad(self.j.convive, AJ.entero("pareja_limpia"))
            partes.append(quien_es(AJ.frase("frases_pareja_limpia", n=pers["nombre"])))
        return partes

    def bolsa_pendiente(self, l):
        if l.tipo == "casa" and self.activa() and l.id in self.mias():
            return next((t for t in self.tareas() if t["id"] == "basura" and self.suciedad(l.id, t) >= AJ("limpio_hasta")), None)

    def limpiar(self, l, tareas, *, rendimiento=1, depositar=None):
        """Haces esas tareas tú: pasan sus minutos. Devuelve la frase."""
        hechas = [t for t in tareas if self.suciedad(l.id, t) >= AJ("limpio_hasta")]
        if not hechas:
            self.p.app.son("menu_borde")
            return tr("Está limpio: no hace falta.")
        self._suena(hechas[0])
        for t in hechas:
            self._casa(l.id)[t["id"]] = 0.0
            if t["id"] == "basura" and not (depositar and depositar()):
                saneamiento.bolsa_casa(self.p)
        minutos = sum(_num(t, "minutos", 15) for t in hechas) / rendimiento
        self.p.pasar_horas(minutos / 60.0)
        partes = [quien_es(str(hechas[0].get("frase") or hechas[0]["nombre"] + "."))] if len(hechas) == 1 else [tr("Limpias la casa entera, sin dejarte nada.")]
        partes.append(tr("{n} minutos. Son las {hora}.").format(n=int(minutos), hora=self.p.hora_txt()))
        return " ".join(partes + self._en_orden(l.id))

    def precio_servicio(self, cid):
        return int(round(AJ("servicio_minimo") + sum(self.suciedad(cid, t) for t in self.tareas()) * AJ("servicio_por_punto")))

    def servicio(self, l):
        """Una empresa de limpieza lo deja todo como nuevo. Devuelve la frase, o "" si no se paga."""
        precio = self.precio_servicio(l.id)
        if not self.p.pagar(precio):
            return ""
        for t in self.tareas():
            self._casa(l.id)[t["id"]] = 0.0
        self._suena(self.tareas()[0])
        if AJ("servicio_horas"):
            self.p.pasar_horas(AJ("servicio_horas"))
        return quien_es(AJ.frase("frases_servicio", euros=euros(precio)))      # sin el ánimo de haberlo hecho tú

    # ------------------------------------------------------------------ el menú
    def opciones_casa(self, l):
        if not self.activa() or l.id not in self.mias():
            return []
        return [Opcion(lambda: tr("Limpiar la casa: {e}").format(e=self.estado_txt(self.media(l.id))), lambda: self.menu(l),
                       ayuda=tr("Barrer, fregar, el polvo, la cocina, el baño y la basura. Se ensucia con los días; cada tarea lleva sus minutos, y también puedes pagar a "
                                "una empresa de limpieza."))]

    def menu(self, l):
        app = self.p.app

        def hacer(tareas):
            def f():
                txt = self.limpiar(l, tareas)
                m.refrescar(False)
                app.decir(txt, True)
            return f

        def pedir(pers):
            txt = self.pedir(l, pers)
            m.refrescar(False)
            app.decir(txt, True)

        def servicio():
            txt = self.servicio(l)
            if txt:
                m.refrescar(False)
                app.decir(txt, True)

        def ops():
            tareas = self.tareas()
            faltan = [t for t in tareas if self.suciedad(l.id, t) >= AJ("limpio_hasta")]
            lista = [Opcion(tr("{t}: {e}, {n} por ciento de suciedad. {m} minutos").format(t=t["nombre"], e=self.estado_txt(self.suciedad(l.id, t)), n=int(self.suciedad(l.id, t)),
                                                                                          m=int(_num(t, "minutos", 15))), hacer([t]), callado=True,
                            ayuda=tr("Intro lo hace. Pasan sus minutos.")) for t in tareas]
            if faltan:
                lista.extend(saneamiento.maquinas_casa(self, l, faltan, lambda: m))
                lista.append(Opcion(tr("Limpiarlo todo: {m} minutos").format(m=int(sum(_num(t, "minutos", 15) for t in faltan))), hacer(tareas), callado=True,
                                    ayuda=tr("Haces seguidas las tareas que hacen falta.")))
                lista.append(Opcion(tr("Llamar a una empresa de limpieza: {e}").format(e=euros(self.precio_servicio(l.id))), servicio, callado=True,
                                    ayuda=tr("Lo dejan todo limpio sin que muevas un dedo. Cuanto más haya que limpiar, más cuesta.")))
            pers = self.p.conviviente() if l.id == self.j.convive_casa and self.p.cfg["limpieza_convive"] != "no" else None
            if pers is not None and self._sucias(l.id, 1) and self.j.tiendas_casa.casa_dias.get("pedir") != self.p.dia:
                lista.append(Opcion(tr("Pedirle a {n} que limpie").format(n=pers["nombre"]), lambda: pedir(pers), callado=True,
                                    ayuda=tr("Una vez al día. Según cómo sea y cómo os llevéis, se pone con lo más sucio o te dice que hoy no.")))
            return lista
        m = Menu(app, lambda: tr("Limpiar la casa. En general, {e}").format(e=self.estado_txt(self.media(l.id))), ops)
        app.abrir(m)


def opciones(si_no, lista_p, D):
    return [lista_p("limpiar_casa", tr("Limpiar la casa"),
                    {"no": tr("no"), "suave": tr("suave"), "realista": tr("realista")},
                    tr("Con no, que es lo de serie, tus casas están siempre limpias. Con suave o realista se ensucian con los días, y en el menú de la casa sale Limpiar la casa: "
                       "barrer, fregar, el polvo, la cocina, el baño y la basura, cada cosa con sus minutos, o pagar a una empresa. Una casa hecha un desastre quita algo de ánimo "
                       "al entrar, y dejarla en orden lo sube. Con realista se ensucia el doble de deprisa, y quien vive contigo se queja. Solo sin conexión: en un servidor "
                       "en línea las casas no se ensucian.")),
            lista_p("limpieza_convive", tr("Que limpien también quienes viven contigo"), {"no": tr("no"), "normal": tr("según cada cual"), "mucho": tr("casi siempre")},
                    tr("Con según cada cual, que es lo de serie, quien vive contigo limpia unos días sí y otros no: depende de lo ordenada que sea esa persona, de si es fin de semana y de cómo os llevéis. Si la casa "
                       "está hecha un desastre, puede pagar a una empresa. Los hijos adolescentes también ayudan, y en Limpiar la casa puedes pedirlo una vez al día. Con casi siempre, limpian mucho más a menudo. "
                       "Con no, te toca todo a ti."), depende=D("limpiar_casa", cuando=lambda c: c["limpiar_casa"] != "no"))]
