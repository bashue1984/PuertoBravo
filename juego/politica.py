"""Elecciones al ayuntamiento y el pleno (1.8.3). Opción «Política municipal» (Opciones, La calle: gente, policía y
bandas): no, solo noticias, o con efectos (de serie).

- Cada cierto número de días de juego hay elecciones a la alcaldía. Unos días antes empieza la campaña: se presentan
  dos o tres candidatos, cada uno con su programa (mano dura, turismo, el puerto, la continuidad...). Quien gana cambia
  la ciudad de verdad: más o menos patrullas de policía por la calle, lo que se paga de impuestos y facturas, la hora
  de cierre de los bares, cámaras de vigilancia en el puerto, el precio de las licencias y el de las tiendas.
- Durante la campaña (con efectos) puedes financiar a un candidato, comprar votos (puede salir mal: te pillan, el
  candidato se hunde y la policía se fija en ti), destapar un escándalo de otro con un secreto que sepas (poder.py) o
  hacer de interventor (si alguien hace trampa en el recuento, la descubres y se anula). La radio y El Muelle cuentan
  la campaña, y el recuento se oye a medianoche del día de las elecciones; el periódico lo publica.
- Entre elecciones, el pleno vota ordenanzas (con su efecto y sus días). Se anuncia unos días antes; puedes presionar a
  los concejales con un favor (poder.py) o sobornarlos (puede salir mal). El resultado se dice: «catorce a favor, once
  en contra».
- Si cambia el alcalde, algunos cargos cambian de persona y los precios de todos se mueven.
Con «solo noticias» todo esto pasa y cambia la ciudad, pero no puedes intervenir: te enteras por la radio, El Muelle y el
periódico. Con «no», no hay elecciones ni efectos. En un servidor en línea no hay nada de esto.

Todo el contenido (números, frases, programas con sus efectos y ordenanzas) está en data/datos/poder.json (secciones
politica, programas_poder y ordenanzas_poder); los candidatos son las personas con programa de personas_poder (poder.py).
"""
from .i18n import tr
import random

from .ajustes import Ajustes
from . import poder as PO
from .alcaldia import Alcaldia, JUG             # ser alcalde o alcaldesa (1.8.4, issue 87): tú también te presentas y gobiernas

AJP = Ajustes("politica", {
    "dias_elecciones": 30, "primera_min": 10, "primera_max": 20, "campana_dias": 5, "pleno_dias": 7, "pleno_aviso": 2, "concejales": 25,
    "candidatos_max": 3, "apoyo_min": 25, "apoyo_max": 45, "ruido": 6, "financiar_euros": 2000, "financiar_puntos": 4,
    "comprar_euros": 1500, "comprar_puntos": 7, "comprar_pillado": 25, "pillado_puntos": 12, "escandalo_puntos": 15,
    "interventor_paga": 150, "interventor_prestigio": 2, "fraude_prob": 30, "fraude_puntos": 6, "soborno_concejal": 800,
    "soborno_pillado": 15, "soborno_max": 4, "pleno_ruido": 3, "relevo_prob": 50, "precio_min": 0.7, "precio_max": 1.4,
    "noticias_dias": 3, "radio_prob": 50, "muro_n": 2,
}, {
    "alcalde_inicial": ["llanes"],
    "tipos_cierre": ["bar", "taberna", "club", "casino"],
    "tipos_puerto": ["exportacion", "contrabando", "pescaderia", "muelle", "embarcadero"],
    "frases_campana": [tr("Empieza la campaña: elecciones a la alcaldía dentro de {dias} días. Se presentan {lista}.")],
    "frases_encuesta": [tr("Encuesta de El Faro para las municipales: {primero} va por delante, con un {pct} por ciento."),
                        tr("Campaña en Puerto Bravo: {primero} llena la plaza y {segundo} le pisa los talones.")],
    "frases_mitin": [tr("{n}, candidat{o} {programa}: «{lema}»")],
    "frases_recuento": [tr("Recuento de las municipales, con todo escrutado. {lista}. {ganador} será {cargo}.")],
    "frases_recuento_uno": [tr("{n}, {pct} por ciento y {esc} concejales")],
    "frases_nuevo": [tr("Cambio en el ayuntamiento: desde hoy manda {n}, {programa}. Notarás la diferencia en la calle.")],
    "frases_sigue": [tr("{n} repite en la alcaldía: todo sigue como estaba.")],
    "frases_fraude": [tr("En el recuento, alguien intenta colar un paquete de votos para {n}. Nadie lo nota.")],
    "frases_fraude_pillado": [tr("Como interventor[|a], ves cómo alguien intenta colar un paquete de votos para {n}. Lo denuncias y se anula. Te pagan {euros} euros de dieta.")],
    "frases_interventor": [tr("Haces de interventor[|a] en el recuento. Todo limpio. Te pagan {euros} euros de dieta.")],
    "frases_financiar": [tr("Le das {euros} euros a la campaña de {n}. Esta semana habrá más carteles con su cara.")],
    "frases_comprar": [tr("Repartes {euros} euros en sobres por el barrio. Unos cuantos votos más para {n}.")],
    "frases_comprar_pillado": [tr("Te han pillado comprando votos. Sale en todas partes: {n} se hunde en las encuestas y la policía pregunta por ti.")],
    "frases_escandalo": [tr("Sacas a la luz lo de {n}: {secreto}. Se le hunde la campaña.")],
    "frases_pleno_aviso": [tr("El pleno del ayuntamiento vota dentro de {dias} días {ordenanza}.")],
    "frases_pleno": [tr("Pleno del ayuntamiento sobre {ordenanza}: {a} votos a favor y {c} en contra. {resultado}")],
    "frases_pleno_sale": [tr("Sale adelante.")], "frases_pleno_cae": [tr("Se rechaza.")],
    "frases_pleno_fin": [tr("Se acaba {ordenanza}: deja de aplicarse.")],
    "frases_soborno_concejal": [tr("{n} concejales cobran {euros} euros y votarán {lado}.")],
    "frases_soborno_pillado": [tr("Uno de los concejales a los que sobornaste lo ha contado. Escándalo: el pleno anula lo que compraste y la policía se fija en ti.")],
    "radio_campana": [tr("Campaña municipal: {n} promete {lema}."), tr("Faltan {dias} días para las elecciones. {primero} sigue en cabeza.")],
    "muro_campana": [tr("Yo voto a {n}. Lo tengo clarísimo."), tr("¿Otra vez elecciones? Que gane {n} y que nos dejen en paz.")],
    "muro_alcalde": [tr("Desde que manda {n} esto ha cambiado. Para bien o para mal, según a quién preguntes.")],
}, cero=("primera_min", "ruido", "financiar_puntos", "comprar_pillado", "pillado_puntos", "escandalo_puntos", "interventor_paga", "interventor_prestigio",
         "fraude_prob", "fraude_puntos", "soborno_pillado", "pleno_ruido", "relevo_prob", "radio_prob", "muro_n"))

# Lo que cambia en la ciudad: patrullas (de más o de menos), impuestos (multiplica impuestos y facturas), cierre_bares
# (horas de más o de menos en la hora de cierre de los tipos_cierre), camaras_puerto (los tipos_puerto con cámara, para
# las pruebas del crimen), licencias (multiplica su precio) y precios (multiplica el de las tiendas).
EFECTOS = ("patrullas", "impuestos", "cierre_bares", "camaras_puerto", "licencias", "precios")


def _p(i, n, lema, **ef):
    d = {"id": i, "nombre": n, "lema": lema, "patrullas": 0, "impuestos": 1.0, "cierre_bares": 0, "camaras_puerto": False, "licencias": 1.0, "precios": 1.0}
    d.update(ef)
    return d


PROGRAMAS_SERIE = [
    _p("continuidad", tr("de la continuidad"), tr("Puerto Bravo funciona: no lo toquemos")),
    _p("mano_dura", tr("de la mano dura"), tr("Que se acabe el miedo en la calle"), patrullas=2, impuestos=1.1, cierre_bares=-1, camaras_puerto=True, licencias=1.2),
    _p("turismo", tr("del turismo"), tr("Una ciudad abierta al mar y a quien venga"), patrullas=-1, impuestos=0.9, cierre_bares=2, precios=1.12),
    _p("puerto", tr("del puerto"), tr("El puerto, para los de aquí"), patrullas=-1, impuestos=0.85, licencias=0.7, precios=0.95),
]
PROGRAMAS = [dict(x) for x in PROGRAMAS_SERIE]

# Las ordenanzas que vota el pleno: sus efectos (como los programas), cuántos días duran y cuántos votos ganan o pierden
# según el programa de quien manda («apoyos»: programa=votos).
ORDENANZAS_SERIE = [
    dict(_p("cierre_ocio", tr("la ordenanza del cierre del ocio nocturno"), tr("Los bares cierran una hora antes"), cierre_bares=-1),
         dias=20, apoyos=["mano_dura=5", "turismo=-6", "puerto=-2"]),
    dict(_p("tasa_turistica", tr("la tasa turística"), tr("Más impuestos para pagar la limpieza de la playa"), impuestos=1.1, precios=1.05),
         dias=20, apoyos=["turismo=-4", "continuidad=2", "puerto=1"]),
    dict(_p("plan_seguridad", tr("el plan de seguridad de barrios"), tr("Más patrullas y cámaras en el puerto"), patrullas=1, camaras_puerto=True),
         dias=15, apoyos=["mano_dura=7", "puerto=-5", "turismo=-1"]),
    dict(_p("licencias_rapidas", tr("las licencias rápidas"), tr("Licencias más baratas y sin colas"), licencias=0.75),
         dias=20, apoyos=["puerto=5", "turismo=3", "mano_dura=-4"]),
    dict(_p("feria_verano", tr("la ampliación del horario de verano"), tr("Los bares abren hasta más tarde"), cierre_bares=1),
         dias=15, apoyos=["turismo=6", "mano_dura=-5"]),
]
ORDENANZAS = [dict(x) for x in ORDENANZAS_SERIE]


def _num(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return serie


def _programa(x, ordenanza=False):
    if not isinstance(x, dict) or not x.get("id"):
        return None
    d = dict(x)
    d["nombre"] = str(d.get("nombre") or d["id"])
    d["lema"] = str(d.get("lema") or "")
    d["patrullas"] = int(_num(d.get("patrullas"), 0))
    d["cierre_bares"] = int(_num(d.get("cierre_bares"), 0))
    d["camaras_puerto"] = bool(d.get("camaras_puerto"))
    for k in ("impuestos", "licencias", "precios"):
        d[k] = max(0.0, _num(d.get(k), 1.0)) or 1.0
    if ordenanza:
        d["dias"] = max(1, int(_num(d.get("dias"), 20)))
        d["apoyos"] = [str(a) for a in d.get("apoyos") or [] if "=" in str(a)]
    return d


def configurar(datos):
    v = datos.get("programas_poder")
    lista = [q for q in (_programa(x) for x in v) if q] if isinstance(v, list) else []
    PROGRAMAS[:] = lista or [_programa(x) for x in PROGRAMAS_SERIE]
    v = datos.get("ordenanzas_poder")
    lista = [q for q in (_programa(x, True) for x in v) if q] if isinstance(v, list) else []
    ORDENANZAS[:] = lista or [_programa(x, True) for x in ORDENANZAS_SERIE]


def nivel(p):
    """«no», «noticias» o «efectos». En un servidor en línea, siempre «no»."""
    if getattr(p, "en_servidor", False):
        return "no"
    return p.cfg["politica_municipal"]


def interviene(p):
    return nivel(p) == "efectos"


def programa_def(pid):
    return next((x for x in PROGRAMAS if x["id"] == pid), None)


def ordenanza_def(oid):
    """Las del pleno de siempre, y las que propones tú siendo alcalde (alcaldia.py)."""
    from . import alcaldia
    return next((x for x in ORDENANZAS if x["id"] == oid), None) or alcaldia.ordenanza_def(oid)


def apoyos(o):
    out = {}
    for a in o.get("apoyos") or []:
        k, _, v = str(a).partition("=")
        try:
            out[k.strip()] = float(v.strip().replace(",", "."))
        except ValueError:
            continue
    return out


def escanos(votos, n):
    """Reparto de concejales por el método de D'Hondt: {candidato: concejales}."""
    out = {k: 0 for k in votos}
    for _ in range(max(0, int(n))):
        k = max(votos, key=lambda c: (votos[c] / (out[c] + 1), votos[c]))
        out[k] += 1
    return out


class Politica(Alcaldia):
    """Mixin de Partida: el estado es de la ciudad (Partida.poder_ciudad) y sigue aunque cambies de protagonista."""

    def poc(self):
        d = getattr(self, "poder_ciudad", None)
        if not isinstance(d, dict):
            d = self.poder_ciudad = {}
        d.setdefault("personas", {})         # poder.py: el relevo, si ha caído, si está tocada y su precio de cada persona
        d.setdefault("alcalde", None)        # la persona que manda
        d.setdefault("eleccion", None)       # el día de las próximas elecciones
        d.setdefault("campana", None)        # {"cands", "apoyo": {cand: puntos}, "fraude", "interventor", "anunciada"}
        d.setdefault("pleno", None)          # {"dia", "ordenanza", "votos"} el próximo pleno convocado
        d.setdefault("pleno_dia", None)      # el día en que se convoca el siguiente
        d.setdefault("ordenanzas", [])       # [{"id", "hasta"}] las que están en vigor
        d.setdefault("noticias", [])         # [{"dia", "texto", "portada"}] lo que cuentan la radio, El Muelle y el periódico
        d.setdefault("resultados", [])       # [{"dia", "ganador", "votos"}] las elecciones pasadas
        return d

    # ------------------------------------------------------------------ quién manda
    def po_candidatos_posibles(self):
        return [q for q in self.po_personas() if q.get("programa") and programa_def(q["programa"]) and not self.po_caida(q["id"])]

    def po_alcalde(self):
        """La persona que manda (con su relevo), o None. La primera vez, la de los datos."""
        d = self.poc()
        if d["alcalde"] == JUG and self.alc_persona():          # mandas tú (alcaldia.py)
            return self.po_persona(JUG)
        if d["alcalde"] is None or PO.persona_def(d["alcalde"]) is None:
            ini = next((x for x in AJP.lista("alcalde_inicial") if PO.persona_def(x)), None)
            if ini is None:
                c = self.po_candidatos_posibles()
                ini = c[0]["id"] if c else None
            d["alcalde"] = ini
        return self.po_persona(d["alcalde"]) if d["alcalde"] else None

    def po_programa(self):
        a = self.po_alcalde()
        return self._po_prog(a["id"]) if a else None

    def _po_prog(self, cid):
        """El programa de un candidato: el de sus datos o, si eres tú, el tuyo (alcaldia.py)."""
        if cid == JUG:
            return self.alc_programa(self.alc_pb()) if self.alc_pb() and self.alc_persona() else None
        return programa_def((PO.persona_def(cid) or {}).get("programa"))

    def po_al_caer(self, pid):
        """poder.py: cae alguien. Si era candidato, sale de la campaña; si era el alcalde, elecciones anticipadas."""
        d = self.poc()
        ca = d.get("campana")
        if ca and pid in ca["cands"] and len(ca["cands"]) > 1:
            ca["cands"].remove(pid)
            ca["apoyo"].pop(pid, None)
        if d.get("alcalde") == pid and nivel(self) != "no":
            d["eleccion"] = min(int(d.get("eleccion") or self.dia + 99), self.dia + AJP.entero("campana_dias"))

    # ------------------------------------------------------------------ los efectos en la ciudad
    def po_efectos(self):
        """Lo que cambia en la ciudad ahora: el programa de quien manda y las ordenanzas en vigor."""
        ef = {"patrullas": 0, "impuestos": 1.0, "cierre_bares": 0, "camaras_puerto": False, "licencias": 1.0, "precios": 1.0}
        if nivel(self) == "no":
            return ef
        fuentes = [self.po_programa()] + [ordenanza_def(o.get("id")) for o in self.poc()["ordenanzas"] if int(o.get("hasta", 0)) >= self.dia]
        fuentes += self.alc_efectos_extra()                      # las obras, el presupuesto y lo demás de la alcaldía (alcaldia.py, 1.8.4)
        for f in [f for f in fuentes if f]:
            ef["patrullas"] += int(f.get("patrullas", 0))
            ef["cierre_bares"] += int(f.get("cierre_bares", 0))
            ef["camaras_puerto"] = ef["camaras_puerto"] or bool(f.get("camaras_puerto"))
            for k in ("impuestos", "licencias", "precios"):
                ef[k] *= float(f.get(k, 1.0) or 1.0)
        return ef

    def po_patrullas(self):
        """Patrullas de más (o de menos) por la calle (calle.py)."""
        return int(self.po_efectos()["patrullas"])

    def po_factor(self, que):
        """impuestos, licencias o precios: lo que multiplica (honrado.py, ocio.py, azar.py)."""
        return float(self.po_efectos().get(que, 1.0) or 1.0)

    def po_cierre(self, l):
        """Horas de más o de menos en el cierre de ese local (encuentros.py)."""
        return int(self.po_efectos()["cierre_bares"]) if l is not None and l.tipo in AJP.lista("tipos_cierre") else 0

    def _po_camaras(self):
        """Las cámaras del puerto: los lugares de tipos_puerto dicen que tienen cámara (para pruebas_crimen.py) mientras dure."""
        con = bool(self.po_efectos()["camaras_puerto"])
        tipos = set(AJP.lista("tipos_puerto"))
        for l in self.lugares.values():
            d = getattr(l, "d", None)
            if not isinstance(d, dict):
                continue
            if con and l.tipo in tipos and "camara" not in d:
                d["camara"] = "si"
                d["_po_camara"] = True
            elif not con and d.get("_po_camara"):
                d.pop("camara", None)
                d.pop("_po_camara", None)

    def actualizar_politica(self, dt):
        self._po_t = getattr(self, "_po_t", 0.0) - dt
        if self._po_t > 0:
            return
        self._po_t = 5.0
        self._po_camaras()
        self.alc_actualizar_mundo()                              # el tráfico, los peatones, las cámaras y las tarifas de tu localidad (alcaldia.py)

    # ------------------------------------------------------------------ las noticias
    def po_noticia(self, texto, portada=False):
        if not texto:
            return
        lista = self.poc()["noticias"]
        lista.append({"dia": self.dia, "texto": str(texto), "portada": bool(portada)})
        del lista[:-30]

    def po_noticias(self, rng=random):
        """Lo que cuenta la radio de noticias (extras2.py): lo de estos días y la campaña."""
        if nivel(self) == "no":
            return []
        out = [n["texto"] for n in self.poc()["noticias"] if int(n.get("dia", -99)) >= self.dia - AJP.entero("noticias_dias")]
        ca = self.poc().get("campana")
        if ca and ca["cands"] and rng.random() * 100 < AJP("radio_prob"):
            q = self.po_persona(rng.choice(ca["cands"]))
            pr = self._po_prog(q["id"]) if q else None
            primero = self.po_persona(max(ca["apoyo"], key=ca["apoyo"].get)) if ca["apoyo"] else q
            if q and pr:
                out.append(AJP.frase("radio_campana", rng=rng, n=q["nombre"], lema=pr["lema"], dias=max(0, int(self.poc()["eleccion"] or self.dia) - self.dia),
                                     primero=primero["nombre"] if primero else q["nombre"]))
        return out

    def po_muro(self, rng=random):
        """Lo que se dice en El Muelle (vida_protagonista.py)."""
        if nivel(self) == "no":
            return []
        out = [n["texto"] for n in self.poc()["noticias"] if int(n.get("dia", -99)) >= self.dia - 1][-AJP.entero("muro_n"):] if AJP.entero("muro_n") else []
        ca = self.poc().get("campana")
        if ca and ca["cands"]:
            q = self.po_persona(rng.choice(ca["cands"]))
            if q:
                out.append(AJP.frase("muro_campana", rng=rng, n=q["nombre"]))
        else:
            a = self.po_alcalde()
            if a and rng.random() < 0.3:
                out.append(AJP.frase("muro_alcalde", rng=rng, n=a["nombre"]))
        return out

    def _po_al_periodico(self):
        """Lo de ayer y hoy, en el periódico de esta mañana (periodico.py)."""
        if not (hasattr(self, "pe_activo") and self.pe_activo()):
            return
        diario = self.mc().get("diario") if hasattr(self, "mc") else None
        if not isinstance(diario, dict) or diario.get("dia") != self.dia:
            return
        secs = diario.get("secciones") or {}
        for n in self.poc()["noticias"]:
            if int(n.get("dia", -99)) not in (self.dia, self.dia - 1) or n.get("periodico"):
                continue
            n["periodico"] = True
            secs.setdefault("sociedad", []).append(n["texto"])
            if n.get("portada"):
                secs.setdefault("portada", []).insert(0, n["texto"])

    # ------------------------------------------------------------------ la campaña
    def po_en_campana(self):
        return bool(self.poc().get("campana")) and nivel(self) != "no"

    def _po_campana(self, rng=random, forzado=None):
        d = self.poc()
        posibles = self.po_candidatos_posibles()
        if not posibles:
            return None
        alc = d.get("alcalde")
        cands = [q["id"] for q in posibles if q["id"] == alc]
        resto = [q["id"] for q in posibles if q["id"] != alc]
        rng.shuffle(resto)
        if forzado and forzado not in cands and forzado in resto:
            resto.remove(forzado)
            cands.append(forzado)
        cands += resto[:max(2, AJP.entero("candidatos_max")) - len(cands)]
        ca = {"cands": cands, "apoyo": {c: rng.uniform(*sorted((AJP("apoyo_min"), AJP("apoyo_max")))) for c in cands},
              "fraude": rng.choice(cands) if rng.random() * 100 < AJP("fraude_prob") and len(cands) > 1 else None, "interventor": False}
        d["campana"] = ca
        self.alc_en_campana_pb(ca, rng)                          # si te presentas, o vas a la reelección (alcaldia.py)
        return ca

    def _po_anunciar_campana(self, ca):
        nombres = [self.po_persona(c) for c in ca["cands"]]
        lista = ", ".join(f"{q['nombre']} ({(self._po_prog(q['id']) or {}).get('nombre', '')})" for q in nombres if q)
        t = AJP.frase("frases_campana", dias=max(0, int(self.poc()["eleccion"]) - self.dia), lista=lista)
        self.po_noticia(t, portada=True)
        self.son("po_recuento", cat="interfaz", vol=0.5)
        self.decir(t)

    def po_campana_txt(self):
        ca = self.poc().get("campana")
        if not ca:
            return ""
        orden = sorted(ca["cands"], key=lambda c: -ca["apoyo"].get(c, 0))
        tot = sum(ca["apoyo"].values()) or 1
        partes = []
        for c in orden:
            q = self.po_persona(c)
            if q:
                partes.append(tr("{n}, {pct} por ciento").format(n=q["nombre"], pct=int(round(100 * ca["apoyo"][c] / tot))))
        return tr("Elecciones dentro de {dias} días. Encuesta: {lista}.").format(dias=max(0, int(self.poc()["eleccion"]) - self.dia), lista="; ".join(partes))

    def po_motivo_campana(self):
        if not interviene(self):
            return tr("Con la política municipal en solo noticias, no puedes intervenir.")
        if not self.po_en_campana():
            return tr("Ahora no hay campaña.")
        return ""

    def po_financiar(self, cid):
        ca = self.poc().get("campana")
        q = self.po_persona(cid)
        if self.po_motivo_campana() or not q or cid not in ca["cands"]:
            return ""
        euros = AJP.entero("financiar_euros")
        if not self.pagar(euros):
            return ""
        ca["apoyo"][cid] += AJP("financiar_puntos")
        return PO.huecos(AJP.frase("frases_financiar"), q["genero"], n=q["nombre"], euros=euros)

    def po_comprar_votos(self, cid, rng=random):
        ca = self.poc().get("campana")
        q = self.po_persona(cid)
        if self.po_motivo_campana() or not q or cid not in ca["cands"]:
            return ""
        euros = AJP.entero("comprar_euros")
        if not self.pagar(euros):
            return ""
        if rng.random() * 100 < AJP("comprar_pillado"):
            ca["apoyo"][cid] = max(1.0, ca["apoyo"][cid] - AJP("pillado_puntos"))
            self._po_denuncia()
            t = PO.huecos(AJP.frase("frases_comprar_pillado"), q["genero"], n=q["nombre"])
            self.po_noticia(t, portada=True)
            self.app.son("error")
            return t
        ca["apoyo"][cid] += AJP("comprar_puntos")
        return PO.huecos(AJP.frase("frases_comprar"), q["genero"], n=q["nombre"], euros=euros)

    def po_escandalo(self, cid, sid):
        """Destapar un escándalo de un candidato con un secreto que sabes: se le hunde la campaña (y cae o queda tocado)."""
        ca = self.poc().get("campana")
        q = self.po_persona(cid)
        s = self.po_secreto(cid, sid)
        if self.po_motivo_campana() or not q or not s or cid not in ca["cands"] or sid not in self.po_sabe(cid):
            return ""
        ca["apoyo"][cid] = max(1.0, ca["apoyo"][cid] - AJP("escandalo_puntos") * s["gravedad"] / 2.0)
        t = PO.huecos(AJP.frase("frases_escandalo"), q["genero"], n=q["nombre"], secreto=s["texto"])
        self.po_prensa(cid, sid, cobrar=False, prestigio=False)
        self.son("po_secreto", cat="interfaz")
        return t

    def po_interventor(self):
        ca = self.poc().get("campana")
        if self.po_motivo_campana():
            return ""
        ca["interventor"] = True
        return tr("Te apuntas como interventor[|a] para la noche del recuento. Te avisarán si ves algo raro.")

    # ------------------------------------------------------------------ el recuento
    def po_elecciones(self, forzado=None, rng=random, hablar=True):
        """El recuento: quién gana, con su reparto de concejales. «forzado» (una misión) decide quién gana. Devuelve el ganador."""
        d = self.poc()
        if forzado and (PO.persona_def(forzado) is None):
            forzado = None
        ca = d.get("campana")
        if not ca or (forzado and forzado not in ca["cands"]):
            ca = self._po_campana(rng, forzado)
        if not ca:
            return None
        avisos = []
        votos = {c: max(1.0, ca["apoyo"].get(c, 30) + rng.uniform(-AJP("ruido"), AJP("ruido"))) for c in ca["cands"]}
        fr = ca.get("fraude")
        if fr in votos:
            q = self.po_persona(fr)
            if ca.get("interventor"):
                paga = AJP.entero("interventor_paga")
                if paga:
                    self.j.dinero += paga
                if AJP("interventor_prestigio"):
                    self.cambiar_ciudadania(AJP("interventor_prestigio"))
                avisos.append(PO.huecos(AJP.frase("frases_fraude_pillado"), q["genero"] if q else "h", n=q["nombre"] if q else "", euros=paga))
            else:
                votos[fr] += AJP("fraude_puntos")
        elif ca.get("interventor"):
            paga = AJP.entero("interventor_paga")
            if paga:
                self.j.dinero += paga
            avisos.append(AJP.frase("frases_interventor", euros=paga))
        if forzado in votos:                                     # lo que cuenta una historia: gana quien dice
            tope = max(v for c, v in votos.items() if c != forzado) if len(votos) > 1 else 0
            votos[forzado] = max(votos[forzado], tope + rng.uniform(3, 9))
        tot = sum(votos.values())
        pct = {c: int(round(100 * v / tot)) for c, v in votos.items()}
        esc = escanos(votos, AJP.entero("concejales"))
        ganador = max(votos, key=votos.get)
        q = self.po_persona(ganador)
        partes = []
        for c in sorted(votos, key=lambda c: -votos[c]):
            x = self.po_persona(c)
            partes.append(AJP.frase("frases_recuento_uno", n=x["nombre"], pct=pct[c], esc=esc[c]))
        cargo = PO.AJ.frase("cargo_alcalde_m" if q["genero"] == "m" else "cargo_alcalde_h")
        pr = self._po_prog(ganador)
        t = AJP.frase("frases_recuento", lista="; ".join(partes), ganador=q["nombre"], cargo=cargo)
        d["resultados"].append({"dia": self.dia, "ganador": ganador, "pct": pct, "esc": esc})
        del d["resultados"][:-10]
        d["campana"] = None
        d["eleccion"] = self.dia + max(AJP.entero("campana_dias") + 1, AJP.entero("dias_elecciones"))
        if nivel(self) != "no":
            self.po_noticia(t, portada=True)
        cambio = self._po_nuevo_alcalde(ganador, rng)
        pb = self.alc_pb()
        if pb:
            self.alc_tras_recuento(pb, ganador, votos, esc, pct, hablar=hablar and JUG in votos)      # si te presentabas, tu resultado (alcaldia.py)
        if hablar and nivel(self) != "no":
            self.son("po_recuento", cat="interfaz")
            extra = PO.huecos(AJP.frase("frases_nuevo"), q["genero"], n=q["nombre"], programa=tr("la alcaldía {v}").format(v=pr["nombre"]) if pr else "") if cambio else \
                PO.huecos(AJP.frase("frases_sigue"), q["genero"], n=q["nombre"])
            self.decir(" ".join([t] + avisos + [extra] + cambio_txt(self, cambio)))
        self.j.stats["elecciones"] = self.j.stats.get("elecciones", 0) + 1
        return ganador

    def _po_nuevo_alcalde(self, cid, rng=random):
        """Cambia quien manda: algunos cargos cambian de persona y los precios de todos se mueven. Devuelve las frases de los relevos, o None si no cambia."""
        d = self.poc()
        if d.get("alcalde") == cid:
            return None
        d["alcalde"] = cid
        frases = []
        for x in PO.PERSONAS:
            if x.get("programa"):
                continue
            e = self.po_estado(x["id"])
            e["precio_f"] = round(rng.uniform(*sorted((AJP("precio_min"), AJP("precio_max")))), 2)
            if x["relevos"] and rng.random() * 100 < AJP("relevo_prob"):
                t = self.po_relevo(x["id"], hablar=False)
                if t and PO.activo(self):
                    frases.append(t)
        return frases

    # ------------------------------------------------------------------ el pleno
    def po_pleno_pendiente(self):
        return self.poc().get("pleno") if nivel(self) != "no" else None

    def po_pleno_mover(self, votos):
        pl = self.poc().get("pleno")
        if pl:
            pl["votos"] = int(pl.get("votos", 0)) + int(votos)

    def po_pleno_txt(self):
        pl = self.poc().get("pleno")
        o = ordenanza_def(pl["ordenanza"]) if pl else None
        if not o:
            return ""
        return tr("Pleno dentro de {dias} días: {ordenanza}. {lema}.").format(dias=max(0, int(pl["dia"]) - self.dia), ordenanza=o["nombre"], lema=o["lema"])

    def po_coste_soborno_pleno(self):
        return AJP.entero("soborno_concejal")

    def po_sobornar_pleno(self, n, lado=1, rng=random):
        pl = self.poc().get("pleno")
        if not interviene(self) or not pl:
            return ""
        n = max(0, min(AJP.entero("soborno_max") - int(pl.get("comprados", 0)), int(n)))
        if n <= 0:
            return tr("Ya no quedan concejales dispuestos a venderse.")
        euros = n * self.po_coste_soborno_pleno()
        if not self.sis.pagos.pagar_soborno(euros):
            return ""
        pl["comprados"] = int(pl.get("comprados", 0)) + n
        if rng.random() * 100 < AJP("soborno_pillado"):
            pl["votos"] = 0
            pl["comprados"] = AJP.entero("soborno_max")
            self._po_denuncia()
            t = AJP.frase("frases_soborno_pillado")
            self.po_noticia(t, portada=True)
            self.app.son("error")
            return t
        self.po_pleno_mover(n if lado >= 0 else -n)
        self.son("po_chantaje", cat="interfaz")
        return AJP.frase("frases_soborno_concejal", n=n, euros=euros, lado=PO.AJ.frase("lado_favor" if lado >= 0 else "lado_contra"))

    def _po_convocar_pleno(self, rng=random):
        d = self.poc()
        vigor = {o.get("id") for o in d["ordenanzas"] if int(o.get("hasta", 0)) >= self.dia}
        cand = [o for o in ORDENANZAS if o["id"] not in vigor]
        if not cand:
            return
        o = rng.choice(cand)
        dias = max(1, AJP.entero("pleno_aviso"))
        d["pleno"] = {"dia": self.dia + dias, "ordenanza": o["id"], "votos": 0, "comprados": 0}
        t = AJP.frase("frases_pleno_aviso", dias=dias, ordenanza=o["nombre"])
        self.po_noticia(t)
        self.decir(t)

    def po_votar_pleno(self, rng=random, hablar=True):
        """La votación del pleno: los votos a favor según el programa de quien manda, el azar y lo que hayas movido tú."""
        d = self.poc()
        pl = d.get("pleno")
        o = ordenanza_def(pl["ordenanza"]) if pl else None
        d["pleno"] = None
        d["pleno_dia"] = self.dia + max(1, AJP.entero("pleno_dias"))
        if not o:
            return None
        n = AJP.entero("concejales")
        prog = (PO.persona_def(d.get("alcalde")) or {}).get("programa", "")
        base = n / 2.0 + apoyos(o).get(prog, 0) + rng.uniform(-AJP("pleno_ruido"), AJP("pleno_ruido"))
        pb = self.alc_pb() if pl.get("alc") else None
        if pb:                                                   # la propones tú: tus concejales y lo que guste (alcaldia.py)
            base = self.alc_base_pleno(pb, o, rng)
        a = max(0, min(n, int(round(base)) + int(pl.get("votos", 0))))
        c = n - a
        sale = a > c
        if sale:
            d["ordenanzas"] = [x for x in d["ordenanzas"] if x.get("id") != o["id"]] + [{"id": o["id"], "hasta": self.dia + o["dias"]}]
        t = AJP.frase("frases_pleno", ordenanza=o["nombre"], a=a, c=c, resultado=AJP.frase("frases_pleno_sale" if sale else "frases_pleno_cae"))
        self.po_noticia(t)
        if pb:
            self.alc_tras_pleno(pb, o, sale)
        if hablar:
            self.son("po_mazo", cat="interfaz")
            self.decir(t)
        return sale

    # ------------------------------------------------------------------ a medianoche
    def dia_politica(self, rng=random):
        """A medianoche: la campaña, el recuento, el pleno, las ordenanzas que se acaban y lo de hoy en el periódico."""
        if nivel(self) == "no":
            return
        self.dia_alcaldia(rng)                                   # las demás localidades, tu gobierno, las obras y tu juicio (alcaldia.py, 1.8.4)
        d = self.poc()
        self.po_alcalde()
        if d["eleccion"] is None:
            d["eleccion"] = self.dia + rng.randint(*sorted((AJP.entero("primera_min"), AJP.entero("primera_max")))) + AJP.entero("campana_dias")
        if d["pleno_dia"] is None:
            d["pleno_dia"] = self.dia + max(1, AJP.entero("pleno_dias"))
        for o in [o for o in d["ordenanzas"] if int(o.get("hasta", 0)) < self.dia]:
            d["ordenanzas"].remove(o)
            od = ordenanza_def(o.get("id"))
            if od:
                self.po_noticia(AJP.frase("frases_pleno_fin", ordenanza=od["nombre"]))
        if self.dia >= int(d["eleccion"]):
            self.po_elecciones(rng=rng)
        elif int(d["eleccion"]) - self.dia <= AJP.entero("campana_dias"):
            if not d.get("campana"):
                ca = self._po_campana(rng)
                if ca:
                    self._po_anunciar_campana(ca)
            else:
                ca = d["campana"]
                orden = sorted(ca["cands"], key=lambda c: -ca["apoyo"].get(c, 0))
                if orden:
                    q1, q2 = self.po_persona(orden[0]), self.po_persona(orden[-1])
                    tot = sum(ca["apoyo"].values()) or 1
                    self.po_noticia(AJP.frase("frases_encuesta", rng=rng, primero=q1["nombre"], segundo=q2["nombre"], pct=int(round(100 * ca["apoyo"][orden[0]] / tot))))
        elif d.get("pleno") and self.dia >= int(d["pleno"]["dia"]):
            self.po_votar_pleno(rng)
        elif not d.get("pleno") and self.dia >= int(d["pleno_dia"]) - AJP.entero("pleno_aviso") and d.get("alcalde") != JUG:      # si mandas tú, los plenos los convocas tú
            self._po_convocar_pleno(rng)
        self._po_al_periodico()
        self._po_camaras()


def cambio_txt(p, cambio):
    return list(cambio or [])
