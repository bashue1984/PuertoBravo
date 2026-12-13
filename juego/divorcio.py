"""La separación y el divorcio (versión 1.8.2). Opcional: con la opción «Separación y divorcio realistas» en no, una
ruptura de un matrimonio es como antes, como si nunca os hubierais casado.

Con la opción en sí, cuando un matrimonio se rompe (tu pareja descubre que la engañas, lo dejas tú o la relación se
apaga) no se borra la boda:

- Os separáis: se va de casa si vivíais juntos, pero seguís casados. Mientras dure la separación no puedes volver a
  casarte, y podéis reconciliaros: a partir de unos días, en persona o por teléfono, una vez al día, y sale mejor cuanto
  más os hayáis vuelto a acercar.
- Los trámites del divorcio: los empiezas tú con un abogado (de mutuo acuerdo, más barato y rápido, si aún os lleváis
  bien; si no, contencioso), o, si pasan semanas sin que nadie haga nada, los empieza tu pareja.
- Cuando el juzgado lo tiene listo, se firma en los juzgados (en el Ayuntamiento de Puerto Bravo, los de justicia.json),
  aunque el juicio y la cárcel estén apagados. Si no vas en el plazo, se firma sin ti, y sale peor.
- El reparto, según el régimen económico del matrimonio (gananciales de serie; se cambia ante notario mientras estéis
  casados): una parte de lo ganado desde la boda, una compensación por la casa en la que vivíais y, según el régimen y
  el tipo de divorcio, una pensión cada semana durante un tiempo.

En un servidor en línea no hay nada de esto: el dinero lo arbitra el servidor, y una ruptura es como antes. Los números,
las frases, los regímenes y los abogados están en los datos (mejoras_foro.json: separacion, regimenes_matrimonio y
abogados_divorcio).
"""
from . import contenido
from .i18n import tr
import random

from . import contrato_boda
from .ajustes import Ajustes

AJ = Ajustes("separacion", {
    "afinidad_separacion": 20, "animo_separacion": -20, "reconciliar_dias": 3, "reconciliar_afinidad": 45, "reconciliar_prob": 55,
    "infidelidad_pena": 30, "reconciliar_fallo": 3, "reconciliar_queda": 45,
    "abogado_mutuo": 900, "abogado_contencioso": 3500, "tramite_mutuo_dias": 7, "tramite_contencioso_dias": 21, "mutuo_afinidad": 20,
    "abogado_rebaja": 40, "pareja_inicia_dias": 30, "firma_plazo_dias": 7, "rebeldia_pct": 20, "mutuo_reparto_pct": 80,
    "sin_dato_pct": 20, "pension_semana": 150, "pension_semanas": 12, "pension_mutuo": 0, "cuota_dias": 7,
    "capitulaciones_coste": 600, "animo_divorcio": -8, "prestigio_divorcio": 1,
}, {
    "regimen_serie": ["gananciales"],
    "frases_separacion_infidelidad": [tr("{n} se ha enterado de todo. Hace una maleta sin decir palabra y se va. Seguís casados, pero cada uno en su casa: o hay reconciliación, o habrá divorcio.")],
    "frases_separacion_tu": [tr("Le dices a {n} que se acabó. No hay gritos, solo silencio. Os separáis, pero seguís casados hasta que se firme el divorcio.")],
    "frases_separacion_desgaste": [tr("{n} te dice que así no puede seguir y que necesita estar sin ti. Os separáis: seguís casados, cada uno por su lado.")],
    "frases_reconcilia_ok": [tr("{n} se queda un rato en silencio y al final te coge la mano: «Vamos a intentarlo otra vez.» Volvéis a estar juntos.")],
    "frases_reconcilia_mal": [tr("{n} te escucha, pero niega con la cabeza: «Todavía no.»")],
    "frases_tramite": [tr("{abogado} prepara la demanda de divorcio. Estará lista para firmar en unos {dias} días; te avisarán.")],
    "frases_pareja_inicia": [tr("Te llega una carta del juzgado: {n} ha pedido el divorcio. Será contencioso; tendrás que firmar en los juzgados cuando esté listo.")],
    "frases_firma_lista": [tr("El juzgado ha fijado la firma de tu divorcio con {n}. Ve a {juzgado} antes de {dias} días, o se firmará sin ti.")],
    "frases_firma": [tr("En una sala pequeña de {juzgado}, {abogado} lee el convenio en voz baja. {n} firma sin mirarte; luego firmas tú. Un sello, otro, y ya está: estáis divorciados.")],
    "frases_rebeldia": [tr("No fuiste a firmar: el juzgado ha dictado el divorcio con {n} sin ti, y el reparto no te favorece.")],
    "frases_pension": [tr("Pagas {euros} euros de pensión a {n}. Quedan {quedan}.")],
    "frases_pension_fin": [tr("Has pagado la última pensión a {n}. Esa etapa queda cerrada.")],
    "frases_regimen": [tr("Firmáis ante notario: desde hoy vuestro régimen es de {regimen}.")],
}, cero=("pension_mutuo", "pension_semana", "abogado_rebaja", "rebeldia_pct", "sin_dato_pct", "prestigio_divorcio", "animo_divorcio", "infidelidad_pena", "reconciliar_fallo"))

_REGIMENES_SERIE = [
    {"id": "gananciales", "nombre": tr("bienes gananciales"), "reparto_pct": 50, "casa_pct": 25, "pension": True,
     "desc": tr("Lo ganado durante el matrimonio es de los dos: al divorciaros se reparte a medias, y la casa en la que vivíais se compensa.")},
    {"id": "separacion_bienes", "nombre": tr("separación de bienes"), "reparto_pct": 0, "casa_pct": 0, "pension": False,
     "desc": tr("Lo de cada uno es de cada uno: no se reparte nada ni hay pensión.")},
]
_ABOGADOS_SERIE = [{"id": "oficio", "nombre": tr("un abogado de oficio"), "coste_pct": 40, "dias_pct": 150, "reparto_pct": 10, "pension_pct": 100,
                    "desc": tr("Barato y lento, y no se pelea mucho el reparto.")}]
REGIMENES, ABOGADOS = [], []
FASES = ("separados", "tramite", "firma")


def _n(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float(serie)


def configurar(datos):
    REGIMENES.clear()
    for d in datos.get("regimenes_matrimonio") or []:
        if isinstance(d, dict) and d.get("id") and d.get("nombre"):
            REGIMENES.append({"id": str(d["id"]), "nombre": str(d["nombre"]), "reparto_pct": max(0.0, min(100.0, _n(d.get("reparto_pct"), 0))),
                              "casa_pct": max(0.0, min(100.0, _n(d.get("casa_pct"), 0))), "pension": bool(d.get("pension")), "desc": str(d.get("desc") or "")})
    if not REGIMENES:
        REGIMENES.extend(dict(x) for x in _REGIMENES_SERIE)
    ABOGADOS.clear()
    for d in datos.get("abogados_divorcio") or []:
        if isinstance(d, dict) and d.get("id") and d.get("nombre"):
            ABOGADOS.append({"id": str(d["id"]), "nombre": str(d["nombre"]), "coste_pct": max(0.0, _n(d.get("coste_pct"), 100)),
                             "dias_pct": max(10.0, _n(d.get("dias_pct"), 100)), "reparto_pct": max(-90.0, min(200.0, _n(d.get("reparto_pct"), 0))),
                             "pension_pct": max(0.0, _n(d.get("pension_pct"), 100)), "desc": str(d.get("desc") or "")})
    if not ABOGADOS:
        ABOGADOS.extend(dict(x) for x in _ABOGADOS_SERIE)


def regimen(ident):
    return next((x for x in REGIMENES if x["id"] == ident), None) or (REGIMENES[0] if REGIMENES else dict(_REGIMENES_SERIE[0]))


def abogado(ident):
    return next((x for x in ABOGADOS if x["id"] == ident), None) or (ABOGADOS[0] if ABOGADOS else dict(_ABOGADOS_SERIE[0]))


def regimen_serie():
    ident = (AJ.lista("regimen_serie") or ["gananciales"])[0]
    return regimen(ident)["id"]


def activo(p):
    return bool(p.cfg["separacion_divorcio"]) and contenido.permite(p, "divorcio") and p.vida_sentimental()


def _dias_txt(n):
    n = int(n)
    return tr("un día") if n == 1 else tr("{n} días").format(n=n)


class Divorcio:
    """Mixin de Partida."""

    def sep_rel(self):
        """(id, relación) del matrimonio separado que aún no se ha divorciado, o (None, None)."""
        for pid, r in self.j.relaciones.items():
            if isinstance(r, dict) and isinstance(r.get("sep"), dict) and r.get("compromiso") == "casados":
                return pid, r
        return None, None

    def sep_casad_con(self):
        """Con quién sigues casado aunque estéis separados: la persona, o None."""
        pid, _ = self.sep_rel()
        return self.persona_social(pid) if pid else None

    def sep_separar(self, pid, motivo="infidelidad"):
        """Se rompe un matrimonio: con la opción, os separáis y seguís casados. Devuelve True si lo ha llevado esto (y quien
        llama no tiene que hacer la ruptura de siempre)."""
        r = self.j.relaciones.get(pid)
        if not activo(self) or not isinstance(r, dict) or r.get("compromiso") != "casados" or isinstance(r.get("sep"), dict):
            return False
        j = self.j
        pers = self.persona_social(pid) or {"nombre": tr("tu pareja")}
        casa = j.convive_casa if j.convive == pid else ""
        self.marcar_ruptura(r)
        r["afinidad"] = min(int(r.get("afinidad", 0)), AJ.entero("afinidad_separacion"))
        r.setdefault("regimen", regimen_serie())
        r["sep"] = {"dia": self.dia, "fase": "separados", "motivo": motivo, "casa": casa}
        if j.pareja == pid:
            j.pareja = ""
        if j.convive == pid:
            self.fin_convivencia("sola", callar=True)
        j.stats["separaciones"] = j.stats.get("separaciones", 0) + 1
        self.son("separacion_maleta", cat="interfaz")
        self.cambiar_animo(AJ("animo_separacion"))
        clave = {"infidelidad": "frases_separacion_infidelidad", "tu": "frases_separacion_tu"}.get(motivo, "frases_separacion_desgaste")
        self.decir(AJ.frase(clave, n=pers["nombre"]))
        return True

    def sep_estado_txt(self, r):
        s = r.get("sep") if isinstance(r, dict) else None
        if not isinstance(s, dict):
            return ""
        dias = max(0, self.dia - int(_n(s.get("dia"), self.dia)))
        if s.get("fase") == "tramite":
            return tr("Estáis separados y el divorcio está en trámite: listo para firmar en {d}").format(d=_dias_txt(max(0, int(_n(s.get("listo"), self.dia)) - self.dia)))
        if s.get("fase") == "firma":
            return tr("Estáis separados y el divorcio está listo para firmar en los juzgados: quedan {d} de plazo").format(d=_dias_txt(max(0, int(_n(s.get("plazo"), self.dia)) - self.dia + 1)))
        return tr("Estáis separados desde hace {d}, pero seguís casados hasta que se firme el divorcio").format(d=_dias_txt(dias))

    # ------------------------------------------------------------------ reconciliarse
    def sep_reconciliar(self, pid):
        """Intentar volver. Devuelve (hecho, texto)."""
        j = self.j
        r = j.relaciones.get(pid)
        pers = self.persona_social(pid)
        if not activo(self) or not isinstance(r, dict) or not isinstance(r.get("sep"), dict) or pers is None:
            return False, tr("No estáis separados.")
        s = r["sep"]
        if j.pareja and j.pareja != pid:
            return False, tr("Ahora estás con otra persona: primero tendrías que dejarlo.")
        falta = int(_n(s.get("dia"), self.dia)) + AJ.entero("reconciliar_dias") - self.dia
        if falta > 0:
            return False, tr("Aún es pronto: {n} necesita tiempo. Inténtalo dentro de {d}.").format(n=pers["nombre"], d=_dias_txt(falta))
        if s.get("intento") == self.dia:
            return False, tr("Hoy ya lo has intentado. Mañana será otro día.")
        s["intento"] = self.dia
        prob = AJ("reconciliar_prob") * min(1.5, _n(r.get("afinidad"), 0) / max(1.0, AJ("reconciliar_afinidad")))
        if s.get("motivo") == "infidelidad":
            prob *= 1.0 - AJ("infidelidad_pena") / 100.0
        if random.random() * 100 < prob:
            r["estado"] = "pareja"
            r.pop("sep", None)
            r.pop("ruptura_dia", None)
            r["afinidad"] = max(int(r.get("afinidad", 0)), AJ.entero("reconciliar_queda"))
            r["ultimo"] = self.dia
            j.pareja = pid
            j.stats["reconciliaciones"] = j.stats.get("reconciliaciones", 0) + 1
            self.son("pareja", cat="interfaz")
            self.cambiar_animo(15)
            return True, AJ.frase("frases_reconcilia_ok", n=pers["nombre"])
        r["afinidad"] = max(0, int(r.get("afinidad", 0)) - AJ.entero("reconciliar_fallo"))
        self.son("afinidad_baja", cat="interfaz")
        return False, AJ.frase("frases_reconcilia_mal", n=pers["nombre"])

    # ------------------------------------------------------------------ los trámites
    def sep_coste(self, tipo, ab):
        base = AJ("abogado_mutuo" if tipo == "mutuo" else "abogado_contencioso") * ab["coste_pct"] / 100.0
        if self.hon().get("abogado"):                            # tu abogado de confianza de la vida honrada te lo deja más barato
            base *= 1.0 - AJ("abogado_rebaja") / 100.0
        return max(0, int(base))

    def sep_dias(self, tipo, ab):
        return max(1, int(round(AJ("tramite_mutuo_dias" if tipo == "mutuo" else "tramite_contencioso_dias") * ab["dias_pct"] / 100.0)))

    def sep_mutuo_posible(self, r):
        return _n(r.get("afinidad"), 0) >= AJ("mutuo_afinidad")

    def sep_pedir_divorcio(self, pid, tipo, ab_id):
        """Empiezas los trámites con un abogado. Devuelve (hecho, texto)."""
        r = self.j.relaciones.get(pid)
        pers = self.persona_social(pid)
        if not activo(self) or not isinstance(r, dict) or not isinstance(r.get("sep"), dict) or pers is None:
            return False, tr("No estáis separados.")
        s = r["sep"]
        if s.get("fase") != "separados":
            return False, tr("Los trámites ya están en marcha.")
        if tipo == "mutuo" and not self.sep_mutuo_posible(r):
            return False, tr("{n} no quiere ponerse de acuerdo contigo en nada: tendrá que ser contencioso.").format(n=pers["nombre"])
        ab = abogado(ab_id)
        coste = self.sep_coste(tipo, ab)
        if not self.pagar_sin_fiar(coste):
            return False, ""
        dias = self.sep_dias(tipo, ab)
        s.update({"fase": "tramite", "tipo": tipo, "abogado": ab["id"], "listo": self.dia + dias, "coste": coste, "inicia": "tu"})
        self.j.stats["divorcios_pedidos"] = self.j.stats.get("divorcios_pedidos", 0) + 1
        self.son("firma_divorcio", cat="interfaz", vol=0.6)
        return True, AJ.frase("frases_tramite", abogado=ab["nombre"][:1].upper() + ab["nombre"][1:], dias=dias)

    def sep_juzgado(self):
        """(nombre, lugar) de los juzgados donde se firma: los de la localidad o los primeros."""
        from . import justicia
        for z in justicia.JUZGADOS:
            l = self.lug(z["lugar"])
            if l is not None and l.mapa == self.mundo.id:
                return z["nombre"], l
        for z in justicia.JUZGADOS:
            l = self.lug(z["lugar"])
            if l is not None:
                return z["nombre"], l
        l = self.lug("ayuntamiento")
        return (l.nombre if l else tr("los juzgados")), l

    def sep_es_juzgado(self, l):
        from . import justicia
        return l is not None and (any(z["lugar"] == l.id for z in justicia.JUZGADOS) or (not justicia.JUZGADOS and l.id == "ayuntamiento"))

    def sep_reparto(self, r, presente=True):
        """Lo que se lleva tu pareja: (euros de lo ganado, euros por la casa, pensión semanal o 0, semanas)."""
        j = self.j
        s = r.get("sep") or {}
        reg = regimen(r.get("regimen") or regimen_serie())
        ab = abogado(s.get("abogado"))
        if "ganado_boda" in r:
            bienes = max(0.0, _n(j.stats.get("dinero_ganado"), 0) - _n(r.get("ganado_boda"), 0))
        else:                                                    # un matrimonio de antes de esta versión: no se sabe cuánto se ganó desde la boda
            bienes = max(0.0, (j.dinero + j.banco) * AJ("sin_dato_pct") / 100.0)
        factor = reg["reparto_pct"] / 100.0 * (1.0 + ab["reparto_pct"] / 100.0)
        if s.get("tipo") == "mutuo":
            factor *= AJ("mutuo_reparto_pct") / 100.0
        if not presente:
            factor *= 1.0 + AJ("rebeldia_pct") / 100.0
        tope = max(0, j.dinero + j.banco)
        suma, infiel, con_pension = contrato_boda.extra_contrato(self, r, tope)      # lo que dice el contrato prematrimonial (foro 1112)
        mult = contrato_boda.juicio_mult(_n(s.get("juicio"), 1.0)) if "juicio" in s else 1.0      # lo que salió del juicio
        parte = (bienes * factor + suma + infiel) * mult
        casa = self.lug(s.get("casa")) if s.get("casa") else None
        comp = _n(casa.get("precio"), 0) * reg["casa_pct"] / 100.0 * mult if casa is not None else 0.0
        parte = int(min(parte, tope))
        comp = int(min(comp, tope - parte))
        pension = 0
        if reg["pension"] and (s.get("tipo") != "mutuo" or AJ("pension_mutuo")) and con_pension is not False:
            pension = int(AJ("pension_semana") * ab["pension_pct"] / 100.0 * mult)
        return parte, comp, pension, AJ.entero("pension_semanas") if pension else 0

    def _sep_cobrar(self, euros):
        """Se paga sí o sí: de lo que llevas y, lo que falte, del banco."""
        j = self.j
        de_mano = min(j.dinero, int(euros))
        j.dinero -= de_mano
        j.banco -= int(euros) - de_mano

    def sep_firmar(self, pid, presente=True):
        """Se firma el divorcio: el reparto, la pensión y se acaba el matrimonio. Devuelve el texto."""
        j = self.j
        r = j.relaciones.get(pid)
        pers = self.persona_social(pid) or {"nombre": tr("tu pareja")}
        if not isinstance(r, dict) or not isinstance(r.get("sep"), dict):
            return ""
        s = r["sep"]
        parte, comp, pension, semanas = self.sep_reparto(r, presente)
        nombre_z, _ = self.sep_juzgado()
        ab = abogado(s.get("abogado"))
        textos = [AJ.frase("frases_firma", juzgado=nombre_z, abogado=ab["nombre"][:1].upper() + ab["nombre"][1:], n=pers["nombre"]) if presente
                  else AJ.frase("frases_rebeldia", n=pers["nombre"])]
        reg = regimen(r.get("regimen") or regimen_serie())
        if parte or comp:
            self._sep_cobrar(parte + comp)
            textos.append(tr("Con el régimen de {regimen}, {n} se lleva {euros} euros de lo ganado durante el matrimonio").format(regimen=reg["nombre"], n=pers["nombre"], euros=parte)
                          + (tr(" y {casa} euros por la casa en la que vivíais").format(casa=comp) if comp else "") + ".")
        else:
            textos.append(tr("Con el régimen de {regimen}, no hay nada que repartir.").format(regimen=reg["nombre"]))
        if contrato_boda.firmado(r):
            textos.append(tr("Así lo dice vuestro contrato prematrimonial."))
        if pension:
            r["pension"] = {"cuota": pension, "quedan": semanas, "prox": self.dia + AJ.entero("cuota_dias")}
            textos.append(tr("Además, le pasarás una pensión de {euros} euros cada {dias} días, {n} veces.").format(euros=pension, dias=AJ.entero("cuota_dias"), n=semanas))
        hijos = self.fam_custodia_final(pid)                     # la custodia de vuestros hijos y la pensión de alimentos (familia.py)
        if hijos:
            textos.append(hijos)
        r.pop("sep", None)
        r.pop("compromiso", None)
        r.pop("contrato", None)
        r["divorcio_dia"] = self.dia
        j.stats["divorcios"] = j.stats.get("divorcios", 0) + 1
        self.son("firma_divorcio", cat="interfaz")
        self.cambiar_animo(AJ("animo_divorcio"))
        if AJ("prestigio_divorcio"):
            self.cambiar_ciudadania(-AJ("prestigio_divorcio") if not presente else 0.0)
        return " ".join(textos)

    def sep_cambiar_regimen(self, pid, ident):
        """Capitulaciones ante notario: cambiar el régimen mientras estéis casados y juntos. Devuelve (hecho, texto)."""
        r = self.j.relaciones.get(pid)
        if not activo(self) or not isinstance(r, dict) or r.get("compromiso") != "casados" or isinstance(r.get("sep"), dict) or self.j.pareja != pid:
            return False, tr("Solo se puede mientras estéis casados y juntos.")
        reg = regimen(ident)
        if r.get("regimen", regimen_serie()) == reg["id"]:
            return False, tr("Ya es vuestro régimen.")
        if not self.pagar_sin_fiar(AJ.entero("capitulaciones_coste")):
            return False, ""
        r["regimen"] = reg["id"]
        self.son("firma_divorcio", cat="interfaz", vol=0.5)
        return True, AJ.frase("frases_regimen", regimen=reg["nombre"])

    def sep_al_casarse(self, r):
        """Al casarse: se apunta lo ganado hasta hoy (para el reparto) y el régimen de serie."""
        r["ganado_boda"] = int(_n(self.j.stats.get("dinero_ganado"), 0))
        r.setdefault("regimen", regimen_serie())
        contrato_boda.al_casarse(r)                              # con contrato prematrimonial firmado, su régimen (foro 1112)

    def sep_motivo_boda(self, pid):
        """Si sigues casado con otra persona (separados, sin divorcio), no hay boda. Cadena vacía si se puede."""
        otro, r = self.sep_rel()
        if otro and otro != pid:
            pers = self.persona_social(otro) or {"nombre": tr("tu pareja")}
            return tr("Sigues casad[o|a] con {n}: hasta que firméis el divorcio no puedes volver a casarte.").format(n=pers["nombre"])
        return contrato_boda.motivo_boda(self, pid) if self.j.pareja == pid else ""      # el contrato prematrimonial (foro 1112)

    # ------------------------------------------------------------------ cada medianoche
    def dia_divorcio(self):
        j = self.j
        for pid, r in list(j.relaciones.items()):
            if not isinstance(r, dict):
                continue
            if r.get("compromiso") == "prometidos" and pid == j.pareja:
                contrato_boda.contrato(self, pid)                # la noche después de prometeros, a veces sale lo del contrato (foro 1112)
            pe = r.get("pension")
            if isinstance(pe, dict) and self.dia >= int(_n(pe.get("prox"), self.dia)):
                pers = self.persona_social(pid) or {"nombre": tr("tu ex")}
                cuota = int(_n(pe.get("cuota"), 0))
                self._sep_cobrar(cuota)
                pe["quedan"] = int(_n(pe.get("quedan"), 1)) - 1
                pe["prox"] = self.dia + AJ.entero("cuota_dias")
                if pe["quedan"] <= 0:
                    r.pop("pension", None)
                    self.decir(AJ.frase("frases_pension", euros=cuota, n=pers["nombre"], quedan=0) + " " + AJ.frase("frases_pension_fin", n=pers["nombre"]))
                else:
                    self.decir(AJ.frase("frases_pension", euros=cuota, n=pers["nombre"], quedan=pe["quedan"]))
            s = r.get("sep")
            if not isinstance(s, dict) or not activo(self):
                continue
            pers = self.persona_social(pid) or {"nombre": tr("tu pareja")}
            if s.get("fase") == "separados" and self.dia - int(_n(s.get("dia"), self.dia)) >= AJ("pareja_inicia_dias"):
                ab = abogado(ABOGADOS[0]["id"] if ABOGADOS else "oficio")
                s.update({"fase": "tramite", "tipo": "contencioso", "abogado": ab["id"], "listo": self.dia + self.sep_dias("contencioso", ab), "coste": 0, "inicia": "pareja"})
                self.son("firma_divorcio", cat="interfaz", vol=0.6)
                self.decir(AJ.frase("frases_pareja_inicia", n=pers["nombre"]))
            elif s.get("fase") == "tramite" and self.dia >= int(_n(s.get("listo"), self.dia)):
                s["fase"], s["plazo"] = "firma", self.dia + AJ.entero("firma_plazo_dias")
                self.son("notificacion", cat="interfaz")
                impugna = contrato_boda.al_listo(self, pid, r)           # con contrato, a veces lo impugna (foro 1112)
                if contrato_boda.necesita_juicio(self, r):
                    self.decir((impugna + " " if impugna else "") + contrato_boda.AJ.frase(
                        "frases_juicio_listo", n=pers["nombre"], juzgado=self.sep_juzgado()[0], dias=AJ.entero("firma_plazo_dias")))
                else:
                    self.decir(AJ.frase("frases_firma_lista", n=pers["nombre"], juzgado=self.sep_juzgado()[0], dias=AJ.entero("firma_plazo_dias")))
            elif s.get("fase") == "firma" and self.dia > int(_n(s.get("plazo"), self.dia)):
                self.decir(self.sep_firmar(pid, presente=False))
