"""Votar y ser miembro de mesa en las elecciones a la alcaldía (1.8.5, issue 114).

Va con la política municipal con efectos (politica.py) y con la opción «elecciones_votar» (Opciones, La calle).

- Votar. El último día de la campaña es la jornada electoral: se vota en persona en el ayuntamiento de Puerto Bravo,
  de nueve de la mañana a ocho de la tarde. Antes de la jornada también se puede votar por correo desde el móvil, en
  Política municipal. Tu voto cuenta poco, pero cuenta: suma un pelín al candidato que elijas, y votar da algo de
  prestigio entre los vecinos. Un voto por elecciones.
- Miembro de mesa. En plena campaña se puede mirar en el móvil (en Política municipal) si te ha tocado en el sorteo.
  Si no, no pasa nada. Si te toca, te toca ir a la formación al ayuntamiento antes de la jornada, y el día de las
  elecciones, a tu puesto en la mesa: todo el día, con una dieta al final. Si no te presentas, multa.
- Hacer trampa en la mesa. Al ocupar tu puesto puedes hacerlo limpio o apuntar votos de más a un candidato. Si te
  pillan (sin la formación, más fácil), multa, sale en la prensa y la policía se fija en ti, como al comprar votos.
- Con «solo votar», sin la mesa. Con «no», nada de esto.

Subsistema p.sis.votar; lo que guarda del protagonista va en j.votar (estado_votar.py). Escucha «dia_nuevo». Los
números y las frases están en los datos (vida_cotidiana.json, sección votar) y en el editor.
"""
import random

from . import contenido, hacienda_local as HL
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar

AJ = Ajustes("votar", {
    "abre": 9, "cierra": 20, "mesa_abre": 8, "voto_puntos": 0.6, "voto_prestigio": 1, "mesa_pct": 25, "formacion_horas": 2,
    "mesa_horas": 10, "mesa_dieta": 65, "mesa_prestigio": 2, "fraude_puntos": 4, "fraude_pillado_pct": 25,
    "sin_formacion_pillado": 1.6, "fraude_multa": 2000, "fraude_pillado_puntos": 6, "falta_multa": 300,
}, {
    "frases_votas": [tr("Metes el sobre en la urna. Ya has votado: {n} tiene un voto más, el tuyo.")],
    "frases_correo": [tr("Rellenas el voto por correo y lo mandas. Cuenta igual que en la urna: tu voto es para {n}.")],
    "frases_ya_votado": [tr("Ya has votado en estas elecciones.")],
    "frases_mesa_toca": [tr("Te ha tocado ser {cargo} de una mesa electoral. Antes de la jornada, ve a la formación al ayuntamiento; el día de las elecciones, a tu puesto, a las ocho de la mañana.")],
    "frases_mesa_no": [tr("Esta vez no te ha tocado ser miembro de mesa.")],
    "frases_formacion": [tr("Dos horas de formación en el ayuntamiento: cómo se abre la mesa, cómo se cuenta y qué se firma. Ya sabes lo que hay que hacer.")],
    "frases_mesa": [tr("Pasas el día entero en la mesa: identificar a la gente, tachar nombres, guardar la urna. Al cerrar, contáis los votos y firmáis el acta. Te pagan {euros} euros de dieta.")],
    "frases_mesa_fraude": [tr("En el recuento, cuando nadie mira, apuntas unos votos de más para {n}. El acta sale con tu firma.")],
    "frases_mesa_pillado": [tr("Un interventor ve cómo apuntas votos de más para {n}. Se anula, te ponen una multa de {euros} euros y sale en todas partes.")],
    "frases_falta": [tr("No te presentaste a tu mesa electoral: multa de {euros} euros.")],
}, cero=("voto_puntos", "voto_prestigio", "mesa_pct", "mesa_dieta", "mesa_prestigio", "fraude_puntos", "fraude_pillado_pct", "fraude_multa",
         "fraude_pillado_puntos", "falta_multa", "formacion_horas"))

MODOS = ("todo", "votar", "no")


def modo(p):
    v = p.cfg["elecciones_votar"]
    return v if v in MODOS else "todo"


def activo(p):
    from . import politica
    return contenido.permite(p, "votar") and modo(p) != "no" and politica.interviene(p)


def con_mesa(p):
    return activo(p) and modo(p) == "todo"


def _hora(p):
    return (p.reloj // 60) % 24


@registrar
class Votar(Subsistema):
    nombre = "votar"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    # ------------------------------------------------------------------ el estado de estas elecciones
    def _eleccion(self):
        """El día de las elecciones de la campaña en marcha, o None."""
        p = self.p
        if not p.po_en_campana():
            return None
        e = p.poc().get("eleccion")
        return int(e) if e is not None else None

    def _st(self):
        """Lo de estas elecciones; si son otras, se empieza de cero (lo de la mesa pendiente ya se cobró a medianoche)."""
        st, e = self.j.votar, self._eleccion()
        if e is not None and st.eleccion != e:
            st.eleccion, st.votado, st.mesa, st.cargo = e, "", "", ""
        return st

    def jornada(self):
        """¿Es hoy la jornada electoral? El recuento es a medianoche, así que es el último día de la campaña."""
        e = self._eleccion()
        return e is not None and e - self.p.dia == 1

    def _candidatos(self):
        from .politica import JUG
        ca = self.p.poc().get("campana") or {}
        return [c for c in ca.get("cands", []) if c != JUG and self.p.po_persona(c)]

    def _ayuntamiento(self, l):
        p = self.p
        pb = p.alc_pb() if hasattr(p, "alc_pb") else None
        d = p.alc_despacho(pb) if pb else None
        return d is not None and l is not None and getattr(l, "id", None) == d.id

    # ------------------------------------------------------------------ votar
    def votar(self, cid, correo=False):
        p = self.p
        st = self._st()
        if st.votado:
            p.app.son("error")
            return AJ.frase("frases_ya_votado")
        ca = p.poc().get("campana") or {}
        q = p.po_persona(cid)
        if not q or cid not in ca.get("cands", []):
            return ""
        ca["apoyo"][cid] = ca["apoyo"].get(cid, 0) + AJ("voto_puntos")
        st.votado = cid
        if AJ.entero("voto_prestigio"):
            p.cambiar_ciudadania(AJ.entero("voto_prestigio"))
        p.j.stats["votos"] = p.j.stats.get("votos", 0) + 1
        p.son("movil" if correo else "urna", cat="interfaz", vol=0.6)
        return AJ.frase("frases_correo" if correo else "frases_votas", n=q["nombre"])

    # ------------------------------------------------------------------ la mesa
    def mirar_sorteo(self, rng=random):
        p = self.p
        st = self._st()
        if not st.mesa:
            if rng.random() * 100 < AJ("mesa_pct"):
                st.mesa = "toca"
                st.cargo = rng.choice(("presidente", "vocal"))
            else:
                st.mesa = "no"
        p.son("movil", cat="interfaz", vol=0.6)
        if st.mesa == "no":
            return AJ.frase("frases_mesa_no")
        return AJ.frase("frases_mesa_toca", cargo=self.cargo_txt())

    def cargo_txt(self):
        st = self.j.votar
        if st.cargo == "presidente":
            return tr("presidente") if self.j.genero != "m" else tr("presidenta")
        return tr("vocal")

    def formacion(self):
        p = self.p
        st = self._st()
        if st.mesa != "toca":
            return ""
        p.pasar_horas(AJ("formacion_horas"))
        st.mesa = "formado"
        p.son("pasan_horas")
        return AJ.frase("frases_formacion")

    def mesa(self, fraude=None, rng=random):
        """Tu puesto en la mesa, el día entero. fraude: el candidato al que apuntas votos de más, o None."""
        p = self.p
        st = self._st()
        if st.mesa not in ("toca", "formado"):
            return ""
        formado = st.mesa == "formado"
        p.pasar_horas(AJ("mesa_horas"))
        st.mesa = "hecha"
        partes = []
        ca = p.poc().get("campana") or {}
        q = p.po_persona(fraude) if fraude else None
        if q and fraude in ca.get("cands", []):
            riesgo = AJ("fraude_pillado_pct") * (1.0 if formado else AJ("sin_formacion_pillado"))
            if rng.random() * 100 < riesgo:
                ca["apoyo"][fraude] = max(1.0, ca["apoyo"].get(fraude, 0) - AJ("fraude_pillado_puntos"))
                euros = HL.multa(p, AJ.entero("fraude_multa"))
                self._multar(euros)
                p._po_denuncia()
                t = AJ.frase("frases_mesa_pillado", n=q["nombre"], euros=euros)
                p.po_noticia(t, portada=True)
                p.app.son("error")
                return t
            ca["apoyo"][fraude] = ca["apoyo"].get(fraude, 0) + AJ("fraude_puntos")
            partes.append(AJ.frase("frases_mesa_fraude", n=q["nombre"]))
        dieta = AJ.entero("mesa_dieta")
        p.j.dinero += dieta
        if AJ.entero("mesa_prestigio") and not q:
            p.cambiar_ciudadania(AJ.entero("mesa_prestigio"))
        p.j.stats["mesas"] = p.j.stats.get("mesas", 0) + 1
        p.son("pasan_horas")
        return " ".join([AJ.frase("frases_mesa", euros=dieta)] + partes)

    def _multar(self, euros):
        """Se cobra de lo que llevas; lo que falta queda a deber, con las facturas (honrado.py)."""
        j = self.j
        pago = min(max(0, j.dinero), int(euros))
        j.dinero -= pago
        resto = int(euros) - pago
        if resto > 0 and hasattr(self.p, "hon"):
            h = self.p.hon()
            h["deuda"] = int(h.get("deuda", 0)) + resto

    def _al_dia(self, dia):
        """A medianoche: si te tocaba la mesa y no fuiste, la multa."""
        st = self.j.votar
        if st.eleccion and dia >= st.eleccion and st.mesa in ("toca", "formado"):
            st.mesa = "faltado"
            euros = HL.multa(self.p, AJ.entero("falta_multa"))
            if euros and con_mesa(self.p):
                self._multar(euros)
                self.p.decir(AJ.frase("frases_falta", euros=euros))

    # ------------------------------------------------------------------ los menús
    def opciones_movil(self, Opcion, hecho, Menu):
        """En Política municipal, en el móvil, durante la campaña."""
        p = self.p
        if not activo(p) or not p.po_en_campana():
            return []
        st = self._st()
        lista = []
        if st.votado:
            q = p.po_persona(st.votado)
            lista.append(Opcion(tr("Ya has votado, a {n}").format(n=q["nombre"] if q else ""), ayuda=tr("Un voto por elecciones.")))
        elif not self.jornada():
            lista.append(Opcion(tr("Votar por correo"), lambda: self._elegir(Menu, Opcion, hecho, correo=True),
                                ayuda=tr("Antes de la jornada electoral, desde aquí. El día de las elecciones se vota en persona, en el ayuntamiento, de {a} a {c}.").format(
                                    a=AJ.entero("abre"), c=AJ.entero("cierra"))))
        else:
            lista.append(Opcion(tr("Hoy es la jornada electoral: se vota en el ayuntamiento"),
                                ayuda=tr("En persona, en el ayuntamiento de Puerto Bravo, de {a} a {c}. Ya no se puede votar por correo.").format(a=AJ.entero("abre"), c=AJ.entero("cierra"))))
        if con_mesa(p):
            if not st.mesa:
                lista.append(Opcion(tr("Mirar si te ha tocado ser miembro de mesa"), hecho(self.mirar_sorteo),
                                    ayuda=tr("El sorteo de las mesas electorales. Si te toca, hay que ir a la formación y a la mesa el día de las elecciones; si no vas, multa.")))
            elif st.mesa in ("toca", "formado"):
                falta = tr("Ya has hecho la formación.") if st.mesa == "formado" else tr("Te falta la formación, en el ayuntamiento.")
                lista.append(Opcion(tr("Eres {cargo} de una mesa electoral. {falta}").format(cargo=self.cargo_txt(), falta=falta),
                                    ayuda=tr("La formación, antes de la jornada; la mesa, el día de las elecciones desde las {h}. Las dos cosas, en el ayuntamiento.").format(h=AJ.entero("mesa_abre"))))
        return lista

    def _elegir(self, Menu, Opcion, hecho, correo=False, mesa=False):
        p, app = self.p, self.p.app
        ops = []
        for c in self._candidatos():
            q = p.po_persona(c)
            if mesa:
                ops.append(Opcion(tr("Apuntar votos de más a {n}").format(n=q["nombre"]), lambda c=c: (app.cerrar(m), hecho(lambda: self.mesa(c))()),
                                  ayuda=tr("Trampa: sube en el recuento, pero si te pillan, multa, sale en la prensa y la policía se fija en ti. Sin la formación es más fácil que te pillen.")))
            else:
                ops.append(Opcion(q["nombre"], lambda c=c: (app.cerrar(m), hecho(lambda: self.votar(c, correo))()), ayuda=tr("Tu voto, para esta candidatura.")))
        if mesa:
            ops.insert(0, Opcion(tr("Hacerlo limpio"), lambda: (app.cerrar(m), hecho(lambda: self.mesa(None))()),
                                 ayuda=tr("El día entero en la mesa y, al final, la dieta y algo de prestigio.")))
        ops.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
        m = Menu(app, tr("Tu puesto en la mesa") if mesa else tr("¿A quién votas?"), ops)
        app.abrir(m)

    def opciones_lugar(self, l):
        """En el ayuntamiento de Puerto Bravo: votar en la jornada, la formación y la mesa."""
        p = self.p
        if not activo(p) or not p.po_en_campana() or not self._ayuntamiento(l):
            return []
        from .menus import Menu, Opcion
        st = self._st()
        h = _hora(p)

        def hecho(f):
            def g():
                t = f()
                if t:
                    p.decir(t, True)
            return g
        lista = []
        if self.jornada() and not st.votado:
            if AJ("abre") <= h < AJ("cierra"):
                lista.append(Opcion(tr("Votar en las elecciones a la alcaldía"), lambda: self._elegir(Menu, Opcion, hecho),
                                    ayuda=tr("Eliges la papeleta, la metes en el sobre y a la urna. Un voto por elecciones.")))
            else:
                lista.append(Opcion(tr("Los colegios electorales abren de {a} a {c}").format(a=AJ.entero("abre"), c=AJ.entero("cierra")),
                                    ayuda=tr("Vuelve a esas horas para votar.")))
        if con_mesa(p) and st.mesa == "toca" and not self.jornada():
            lista.append(Opcion(tr("Ir a la formación de miembros de mesa: {h} horas").format(h=AJ.entero("formacion_horas")), hecho(self.formacion),
                                ayuda=tr("Cómo se abre la mesa, cómo se cuenta y qué se firma. Sin ella también puedes ir a la mesa, pero te equivocas más y una trampa se nota antes.")))
        if con_mesa(p) and st.mesa in ("toca", "formado") and self.jornada():
            if h >= AJ("mesa_abre") and h < AJ("cierra"):
                lista.append(Opcion(tr("Ocupar tu puesto en la mesa electoral"), lambda: self._elegir(Menu, Opcion, hecho, mesa=True),
                                    ayuda=tr("Pasas el día en la mesa; al cerrar, se cuenta y se firma el acta. Te pagan una dieta.")))
            else:
                lista.append(Opcion(tr("Las mesas se constituyen a las {h} de la mañana").format(h=AJ.entero("mesa_abre")),
                                    ayuda=tr("Ven a esa hora, y no faltes: si no te presentas, multa.")))
        return lista


def opciones(lista_p, D):
    """La opción, en La calle, junto a la política municipal (menus_opciones.py)."""
    return [lista_p("elecciones_votar", tr("Votar y ser miembro de mesa"),
                    {"todo": tr("votar y miembro de mesa"), "votar": tr("solo votar"), "no": tr("no")},
                    tr("En las elecciones a la alcaldía de Puerto Bravo. Votar: el día de las elecciones, en el ayuntamiento, de nueve a ocho; antes, por correo desde el "
                       "móvil, en Política municipal. Tu voto suma un poco al candidato que elijas y da algo de prestigio. Miembro de mesa: en plena campaña miras en el móvil "
                       "si te ha tocado; si te toca, vas a la formación al ayuntamiento y, el día de las elecciones, a tu puesto todo el día, con una dieta. Si no te presentas, "
                       "multa. En la mesa puedes hacer trampa y apuntar votos de más a alguien: si te pillan, multa y la policía se fija en ti. Con votar y miembro de mesa, "
                       "que es lo de serie, todo; con solo votar, sin la mesa; con no, nada de esto. Va con la política municipal con efectos."),
                    depende=D("politica_municipal", cuando=lambda c: c["politica_municipal"] == "efectos"))]
