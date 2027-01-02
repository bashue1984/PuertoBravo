"""Viajar unos días con los tuyos: tu pareja, tus hijos, o todos.

Se prepara desde el móvil, en Tiempo libre y ciudad, Irte de viaje, o en Tu familia: adónde, cuántos días, en qué vais (tu coche, si
tienes uno en el que quepáis, el tren, el barco o el avión, según el sitio) y quién va. Se paga por persona: los niños, menos, y
los bebés nada. Antes de salir se ve lo que cuesta y lo que te pilla en medio: el trabajo, las clases y lo que tengas en la agenda.

El viaje es una escena: la salida, la llegada, un plan que eliges cada día, lo que surja y la vuelta. Cada plan y cada destino
son de los datos (destinos_familia, planes_viaje, sucesos_viaje y transportes_viaje). Cuenta para todos:

- Tus hijos ganan cariño, cuidado y lo que les deje cada plan, celebráis allí los cumpleaños que caigan, y pierden las clases de
  esos días (cursos_hijos.py). Tu pareja se acerca a ti. A ti te suben el ánimo y la salud.
- En tu contrato fijo puedes pedir esos días de vacaciones antes de salir (vacaciones.py); si no, los turnos siguen corriendo.
- El hijo que no va se queda con tu pareja, si tampoco va, o con la niñera, que se paga por días. A tus animales de casa los cuida el
  vecino de confianza, si lo tienes, o alguien a quien pagas esos días.
- La casa vacía puede tener visita, como en los demás viajes (mundo_vida.py). Volver a irse enseguida hace menos ilusión.

Con la opción «viajes_familia» en tranquilos no hay imprevistos, en movidos los hay siempre, y en no, solo te vas de viaje tú, como
antes. Solo sin conexión. Subsistema p.sis.viaje_familia; el estado, en j.viajes_familia."""
import random

from . import cursos as C
from . import familia as F
from . import familia_vida as FV
from . import mascotas_hogar as MH
from .ajustes import Ajustes, quien_es
from .ciudad_viva import Escena
from .encuentros import dia_semana
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("viaje_familia", {
    "precio_nino_pct": 50, "precio_bebe_pct": 0, "gasolina": 45, "caravana_pct": 50, "ninera_dia": 60, "animales_dia": 12, "dias_max": 7, "planes_max": 5, "suceso_pct": 55,
    "carino": 8, "carino_tope": 30, "cuidado": 85, "afinidad": 6, "afinidad_tope": 18, "animo": 20, "clase_estudios": 1, "pronto_dias": 14, "pronto_pct": 40,
    "afinidad_para_venir": 30, "carino_enfado": 20, "se_queda_carino": 3, "agenda_dice": 3,
}, {
    "coches": ["utilitario|5", "sedan|5", "coche_electrico|5", "todoterreno|5", "furgoneta|7", "pickup|5", "lujo|4", "descapotable|4", "limusina|7", "caravana|7", "taxi|5"],
    "coches_con_cama": ["caravana"],
    "frases_salida": [tr("Maletas, bocadillos y una última vuelta a casa a por lo que se olvidaba. Salís hacia {destino}."),
                      tr("Cerráis la puerta con llave, dos veces. Hacia {destino}."), tr("Por fin: todos dentro y rumbo a {destino}.")],
    "frases_salida_nino": [tr("A los cinco minutos, {n} pregunta: «¿Falta mucho?»."), tr("{n} va pegad{o} a la ventanilla, contándolo todo.")],
    "frases_salida_bebe": [tr("{n} se duerme antes de la primera curva.")],
    "frases_salida_adolescente": [tr("{n} se pone los cascos y mira por la ventanilla. Pero sonríe."), tr("{n} dice que preferiría quedarse. Nadie se lo cree.")],
    "frases_pareja": [tr("{pareja} te aprieta la mano: «Nos hacía falta esto»."), tr("{pareja} apaga el móvil y lo mete en el fondo de la maleta.")],
    "frases_dia": [tr("Día {k}. ¿Qué hacéis?")],
    "frases_nada": [tr("No hacéis nada, y qué bien sienta. Siesta, charla y cena tarde."), tr("Un día sin reloj. Nadie lo echa de menos.")],
    "frases_cumple": [tr("Cumpleaños de {quienes} lejos de casa: soplasteis las velas allí, y eso no se olvida."), tr("El cumpleaños de {quienes} lo celebrasteis allí, con tarta y desconocidos cantando.")],
    "frases_vuelta": [tr("De vuelta en casa. Huele a cerrado y a hogar."), tr("Deshacéis las maletas entre risas. Queda arena, polvo o barro hasta en los bolsillos."), tr("Otra vez en Puerto Bravo, con cara de haber descansado.")],
    "frases_recuerdo": [tr("Lo que más recordaréis: {plan}."), tr("De este viaje os queda sobre todo {plan}.")],
    "frases_pronto": [tr("Ha estado bien, aunque con tantos viajes seguidos ya no hace la misma ilusión.")],
    "frases_antes": [tr("Os volvéis antes de tiempo. Lo pagado, pagado está.")],
    "frases_se_queda": [tr("{n} te esperaba en la puerta. Un poco enfadad{o}, pero te abraza.")],
    "frases_no_viene": [tr("{pareja} niega con la cabeza: «Como estamos, no me apetece irme de viaje contigo».")],
}, cero=("precio_nino_pct", "precio_bebe_pct", "gasolina", "caravana_pct", "ninera_dia", "animales_dia", "suceso_pct", "carino", "afinidad", "animo", "clase_estudios", "pronto_dias",
         "pronto_pct", "afinidad_para_venir", "carino_enfado", "se_queda_carino", "agenda_dice"))

DESTINOS, TRANSPORTES, PLANES, SUCESOS = [], [], [], []


def opciones(si_no, lista_p, D):
    return [lista_p("viajes_familia", tr("Viajes con tu pareja y tus hijos"),
                    {"normal": tr("normales"), "tranquilos": tr("tranquilos"), "movidos": tr("movidos"), "no": tr("no")},
                    tr("Al irte de viaje puedes llevarte a los tuyos: eliges el sitio, los días, en qué vais y quién viene, y se paga por persona. Allí cada día hacéis un plan, y a la vuelta "
                       "cuenta para todos. Con normales, a veces surge algo que hay que resolver. Con tranquilos, nunca. Con movidos, siempre. Con no, los viajes son como antes, solo "
                       "para ti. En un servidor en línea no están."), depende=D("viajes"))]


def _n(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float(serie)


def _textos(v):
    return [str(x) for x in v or [] if str(x).strip()]


def configurar(datos):
    """Los destinos, los transportes, los planes y los imprevistos de los datos (y de los mods)."""
    datos = datos or {}
    for lista, clave in ((DESTINOS, "destinos_familia"), (TRANSPORTES, "transportes_viaje"), (PLANES, "planes_viaje"), (SUCESOS, "sucesos_viaje")):
        del lista[:]
        for x in datos.get(clave) or []:
            if not x.get("id"):
                continue
            x = dict(x)
            for k in ("transportes", "etapas", "destinos", "frases", "llegada"):
                x[k] = _textos(x.get(k))
            x["opciones"] = [o for o in x.get("opciones") or [] if isinstance(o, dict) and o.get("texto")]
            lista.append(x)


def _por_id(lista, ident):
    return next((x for x in lista if x["id"] == ident), None)


def _sirven(frases, con_hijo, con_pareja):
    """Las frases que se pueden decir con quien va: las que nombran a un hijo o a tu pareja, solo si vienen."""
    return [f for f in frases if (con_hijo or not any(x in f for x in ("{n}", "{o}", "{el}", "{lo}", "{h:"))) and (con_pareja or not any(x in f for x in ("{pareja}", "{p:")))]


@registrar
class ViajeFamilia(Subsistema):
    nombre = "viaje_familia"

    def __init__(self, p):
        super().__init__(p)
        self.azar = random.Random()
        self.fuera = ()                                          # los hijos que están ahora de viaje contigo

    # ------------------------------------------------------------------ cuándo vale y quién puede ir
    @property
    def st(self):
        return self.j.viajes_familia

    def modo(self):
        return self.p.cfg["viajes_familia"]

    def activo(self):
        return self.modo() != "no" and self.p.sis.mundo_vida.si("viajes") and not self.p.en_servidor and bool(DESTINOS and TRANSPORTES)

    def pareja(self):
        """Tu pareja, la persona, o None si no tienes o no está para viajes (secuestrada o en la cárcel)."""
        p = self.p
        pid = p.j.pareja
        if not pid or not p.vida_sentimental() or p.fp_retenido("pareja", pid):
            return None
        return p.persona_social(pid)

    def hijos(self):
        """Los menores que están hoy contigo."""
        p = self.p
        if not F.activo(p):
            return []
        return [h for h in p.fam_hijos() if not p.fam_es_adulto(h) and p.fam_contigo(h) and not p.fp_retenido("hijo", h.get("id"))]

    def hay_con_quien(self):
        return self.activo() and bool(self.pareja() or self.hijos())

    def motivo(self):
        """Por qué ahora no te puedes ir, o vacío."""
        p = self.p
        if p.j.estrellas:
            return tr("Con la policía detrás no podéis iros a ningún sitio.")
        if p.mision or p.trabajo:
            return tr("Termina antes lo que tienes entre manos.")
        if p.jus_preso():
            return tr("Desde la cárcel no se va de viaje nadie.")
        if p.mundo.tipo in ("recinto", "mar"):
            return tr("Desde aquí no: vuelve antes a la ciudad.")
        return ""

    def parto(self, dias):
        """¿Nace el bebé en esos días? Entonces no hay viaje que valga."""
        e = self.p.fam().get("embarazo")
        return isinstance(e, dict) and (e.get("rompe") is not None or _n(e.get("parto"), 9e9) <= self.p.dia + dias)

    # ------------------------------------------------------------------ el plan y lo que cuesta
    def coche(self, personas):
        """(modelo, plazas) del coche tuyo en el que mejor cabéis, o None."""
        p = self.p
        plazas = {}
        for x in AJ.lista("coches"):
            k, _, n = x.partition("|")
            plazas[k.strip()] = int(_n(n, 5))
        mios = [f.get("modelo") for g in p.j.garajes.values() for f in g if isinstance(f, dict)]
        mios += [v.modelo.get("id") for v in p.mis_vivos()] + [f.get("modelo") for f in p.mis_lejos]
        caben = [m for m in dict.fromkeys(mios) if plazas.get(m, 0) >= personas and m in p.modelos]
        return max(caben, key=lambda m: (m in AJ.lista("coches_con_cama"), plazas[m])) if caben else None

    def transportes(self, v):
        """[(transporte, motivo por el que no, o vacío)] de los que llegan al destino."""
        d, out = _por_id(DESTINOS, v["destino"]), []
        for t in TRANSPORTES:
            if d["transportes"] and t["id"] not in d["transportes"]:
                continue
            motivo = ""
            if t.get("propio"):
                motivo = "" if self.coche(self.personas(v)) else tr("no tienes un coche en el que quepáis")
            elif self.p.sis.mundo_vida.huelga_transporte():
                motivo = tr("hoy hay huelga")
            out.append((t, motivo))
        return out

    def personas(self, v):
        return 1 + bool(v["pareja"]) + len(v["hijos"])

    def _van(self, v):
        """(pareja o None, hijos que van, hijos que se quedan)."""
        hijos = self.hijos()
        return (self.pareja() if v["pareja"] else None), [h for h in hijos if h["id"] in v["hijos"]], [h for h in hijos if h["id"] not in v["hijos"]]

    def _animales(self):
        """Los de casa, si no los cuida ya el vecino de confianza (mascotas_hogar.py)."""
        p = self.p
        if not MH.activo(p) or MH.vecino_cuida(p):
            return []
        g = p.j.mascotas_mas.gato
        return [x for x in ((g or {}).get("nombre"), p.j.perro) if x]

    def factura(self, v):
        """[(concepto, euros)] de lo que se paga al salir."""
        p = self.p
        d, t = _por_id(DESTINOS, v["destino"]), _por_id(TRANSPORTES, v["transporte"])
        pareja, van, quedan = self._van(v)
        parte = 1.0 + bool(pareja) + sum(AJ("precio_bebe_pct" if p.fam_etapa(h)["id"] == "bebe" else "precio_nino_pct") / 100.0 for h in van)
        cama = _n(d.get("precio_dia"), 60) * v["dias"]
        if t and t.get("propio"):
            if self.coche(self.personas(v)) in AJ.lista("coches_con_cama"):
                cama *= AJ("caravana_pct") / 100.0
            viaje = AJ("gasolina")
        else:
            viaje = _n((t or {}).get("precio")) * parte
        out = [(tr("alojamiento y comidas"), int(round(cama * parte))), (tr("el viaje"), int(round(viaje)))]
        if quedan and not (self.pareja() and not pareja):
            out.append((tr("la niñera, para quien se queda"), AJ.entero("ninera_dia") * v["dias"]))
        if self._animales():
            out.append((tr("quien cuide de {animales}").format(animales=C.lista_txt(self._animales())), AJ.entero("animales_dia") * v["dias"]))
        return [x for x in out if x[1]]

    def nuevo(self):
        """Un viaje por preparar: todos, al primer sitio y en lo primero que se pueda."""
        v = {"destino": DESTINOS[0]["id"], "dias": 0, "transporte": "", "pareja": bool(self.pareja()), "hijos": [h["id"] for h in self.hijos()]}
        self._poner_destino(v, DESTINOS[0])
        return v

    def _poner_destino(self, v, d):
        v["destino"] = d["id"]
        v["dias"] = max(1, min(AJ.entero("dias_max"), int(_n(d.get("dias"), 3))))
        self._ajustar(v)

    def _ajustar(self, v):
        """Que el transporte elegido siga valiendo con quien va y adonde se va."""
        vale = [t["id"] for t, motivo in self.transportes(v) if not motivo]
        if v["transporte"] not in vale:
            v["transporte"] = vale[0] if vale else ""

    def trabajo_txt(self, v):
        """Lo que pasa con tu contrato fijo mientras estás fuera."""
        vac = self.p.sis.vacaciones
        if not self.j.contrato:
            return ""
        if not vac.contrato():
            return tr("En el trabajo, los turnos de esos días cuentan igual.")
        n = vac.cubre(self.p.dia, v["dias"])
        if n >= v["dias"]:
            return tr("En el trabajo estás de vacaciones.")
        return tr("En el trabajo te pillan {n} sin vacaciones.").format(n=tr("1 día") if v["dias"] - n == 1 else tr("{n} días").format(n=v["dias"] - n))

    def lectivos(self, dias):
        return sum(1 for d in range(self.p.dia, self.p.dia + dias) if dia_semana(self.p, d) < 5)

    def _estudian(self, hijos):
        """Los que van a clase."""
        return [h for h in hijos if self.p.fam_etapa(h)["id"] in ("nino", "adolescente")]

    def agenda_txt(self, v):
        """Lo que tienes apuntado para esos días."""
        p = self.p
        ahora = p.dia * 1440 + int(p.reloj)
        es = [e for e in p.agenda_entradas(hasta=ahora + v["dias"] * 1440, desde=ahora) if e["hora"] or e["tipo"] == "mio"][:AJ.entero("agenda_dice")]
        return "; ".join(str(e["texto"]).rstrip(".") for e in es)

    # ------------------------------------------------------------------ prepararlo
    def opciones_menu(self, refrescar=None):
        """La línea para irte con los tuyos (mundo_vida.menu y menus_familia.menu_familia)."""
        if not self.hay_con_quien():
            return []
        return [Opcion(tr("Irte de viaje con los tuyos"), lambda: self.preparar(refrescar),
                       ayuda=tr("Con tu pareja, con tus hijos o con todos: eliges el sitio, los días, en qué vais y quién viene. Se ve lo que cuesta antes de salir."))]

    def preparar(self, al_acabar=None):
        p, app = self.p, self.p.app
        motivo = self.motivo()
        if motivo:
            app.son("error")
            return app.decir(motivo, True)
        v = self.nuevo()

        def cambio(fn):
            def f(d=1):
                fn(d)
                self._ajustar(v)
                m.refrescar(True)
            return f

        def girar(lista, ahora, d):
            return lista[(lista.index(ahora) + d) % len(lista)] if ahora in lista else lista[0]

        def destino(d):
            self._poner_destino(v, _por_id(DESTINOS, girar([x["id"] for x in DESTINOS], v["destino"], d)))

        def dias(d):
            v["dias"] = (v["dias"] - 1 + d) % AJ.entero("dias_max") + 1

        def transporte(d):
            vale = [t["id"] for t, no in self.transportes(v) if not no]
            if vale:
                v["transporte"] = girar(vale, v["transporte"], d)
            else:
                app.son("error")

        def quien(h):
            def f(d):
                if h["id"] in v["hijos"]:
                    v["hijos"].remove(h["id"])
                else:
                    v["hijos"].append(h["id"])
            return f

        def con_pareja(d):
            v["pareja"] = not v["pareja"]

        def linea(texto, fn, ayuda):
            g = cambio(fn)
            return Opcion(texto, lambda: g(1), ajuste=g, ayuda=ayuda + " " + tr("Izquierda y derecha, o Intro, para cambiar."))

        def ops():
            d, t = _por_id(DESTINOS, v["destino"]), _por_id(TRANSPORTES, v["transporte"])
            pareja, van, quedan = self._van(v)
            lista = [linea(tr("Adónde: {d}").format(d=d["nombre"]), destino, str(d.get("desc") or "")),
                     linea(tr("Cuántos días: {n}").format(n=v["dias"]), dias, tr("Hasta {n}.").format(n=AJ.entero("dias_max")))]
            nota = "; ".join(tr("{t}: {motivo}").format(t=x["nombre"], motivo=no) for x, no in self.transportes(v) if no)
            lista.append(linea(tr("En qué vais: {t}").format(t=self._transporte_txt(v, t) if t else tr("no hay manera de ir")), transporte,
                               tr("En tu coche solo se paga la gasolina; en lo demás, un billete por persona.") + (" " + nota[:1].upper() + nota[1:] + "." if nota else "")))
            pers = self.pareja()
            if pers:
                lista.append(linea(tr("{n}: viene").format(n=pers["nombre"]) if v["pareja"] else tr("{n}: se queda").format(n=pers["nombre"]), con_pareja, tr("Tu pareja.")))
            for h in self.hijos():
                lista.append(linea(F.huecos(tr("{n}: viene") if h["id"] in v["hijos"] else tr("{n}: se queda"), h), quien(h), tr("Los niños pagan menos, y los bebés nada. Quien se queda está con tu pareja o con la niñera.")))
            factura = self.factura(v)
            lista.append(Opcion(tr("Cuesta {total}").format(total=euros(sum(x[1] for x in factura))), ayuda=self._detalle_txt(factura)))
            lectivos = self.lectivos(v["dias"])
            if self._estudian(van) and lectivos:
                lista.append(Opcion(tr("Pierden {n} días de clase").format(n=lectivos) if lectivos > 1 else tr("Pierden un día de clase"), ayuda=tr("Cuentan como faltas de este curso. En fin de semana no hay clase.")))
            trabajo = self.trabajo_txt(v)
            if trabajo:
                vac = p.sis.vacaciones
                puede = vac.contrato() and vac.cubre(p.dia, v["dias"]) < v["dias"] and not vac.motivo(v["dias"])
                lista.append(Opcion(trabajo + (" " + tr("Pedírselas a tu jefe") if puede else ""), (lambda: pedir()) if puede else None,
                                    ayuda=tr("Con vacaciones concedidas no faltas a los turnos y cobras igual.") + (" " + vac.motivo(v["dias"]) if vac.contrato() and not puede else "")))
            agenda = self.agenda_txt(v)
            if agenda:
                lista.append(Opcion(tr("En esos días tienes: {que}").format(que=agenda), ayuda=tr("Lo de tu agenda no espera: si te vas, te lo pierdes.")))
            if t and self.personas(v) > 1:
                lista.append(Opcion(tr("Salir ahora"), salir, ayuda=tr("Se paga y empieza el viaje.")))
            return lista + [Opcion(tr("Volver"), lambda: app.cerrar(m))]

        def pedir():
            bien, texto = p.sis.vacaciones.pedir(p.dia, v["dias"])
            app.son("sello_documentos" if bien else "error")
            app.decir(texto, True)
            m.refrescar(False)

        def salir():
            e = self.salir(v, al_acabar)
            if isinstance(e, str):
                if e:
                    app.son("error")
                    app.decir(e, True)
        m = Menu(app, tr("Un viaje con los tuyos"), ops, intro=tr("Cambia lo que quieras y, al final, Salir ahora"))
        app.abrir(m)
        self._menu = m

    @staticmethod
    def _detalle_txt(factura):
        t = "; ".join(tr("{que}, {e}").format(que=q, e=euros(n)) for q, n in factura) + "."
        return t[:1].upper() + t[1:]

    def _transporte_txt(self, v, t):
        if t.get("propio"):
            m = self.coche(self.personas(v))
            return tr("en tu {coche}").format(coche=self.p.modelos[m]["nombre"]) if m else t["nombre"]
        return t["nombre"]

    # ------------------------------------------------------------------ el viaje
    def planes(self, v, hijos):
        """Los planes de allí que valen para quien va."""
        etapas = {self.p.fam_etapa(h)["id"] for h in hijos}
        return [x for x in PLANES if (not x["destinos"] or v["destino"] in x["destinos"]) and (not etapas or not x["etapas"] or etapas <= set(x["etapas"])) and (etapas or not x.get("con_hijos"))]

    def _suceso(self, v, t, hijos, pareja):
        prob = {"tranquilos": 0.0, "movidos": 100.0}.get(self.modo(), AJ("suceso_pct"))
        if self.azar.random() * 100 >= prob:
            return None, None
        cand = []
        for s in SUCESOS:
            if s["destinos"] and v["destino"] not in s["destinos"] or s["transportes"] and t["id"] not in s["transportes"] or s.get("con_pareja") and not pareja:
                continue
            quienes = [h for h in hijos if not s["etapas"] or self.p.fam_etapa(h)["id"] in s["etapas"]]
            if s["etapas"] and not quienes:
                continue
            cand.append((s, self.azar.choice(quienes) if quienes else None))
        return self.azar.choice(cand) if cand else (None, None)

    def salir(self, v, al_acabar=None):
        """Empieza el viaje. Devuelve la escena, o un texto si no se puede (vacío si ya se ha dicho)."""
        p = self.p
        motivo = self.motivo()
        if motivo:
            return motivo
        d, t = _por_id(DESTINOS, v["destino"]), _por_id(TRANSPORTES, v["transporte"])
        pareja, van, quedan = self._van(v)
        if t is None or (not pareja and not van):
            return tr("Elige antes en qué vais y quién viene.")
        if self.parto(v["dias"]):
            return tr("El bebé está a punto de llegar: no es momento de irse lejos del hospital.")
        if pareja and _n(p.relacion(pareja["id"]).get("afinidad")) < AJ("afinidad_para_venir"):
            return F.huecos(AJ.frase("frases_no_viene", rng=self.azar), pareja=pareja["nombre"])
        total = sum(x[1] for x in self.factura(v))
        if total and not p.pagar_sin_fiar(total):
            return ""
        animales = self._animales()
        if getattr(self, "_menu", None) in p.app.pila:
            p.app.cerrar(self._menu)
        estado = {"carino": 0.0, "afinidad": 0.0, "animo": 0.0, "salud": 0.0, "desarrollo": {}, "planes": [], "dias": 0, "coste": 0}
        planes = self.planes(v, van)
        self.azar.shuffle(planes)
        suceso, de_quien = self._suceso(v, t, van, pareja)

        def sumar(x):
            estado["carino"] += _n(x.get("carino"))
            estado["afinidad"] += _n(x.get("afinidad"))
            estado["animo"] += _n(x.get("animo"))
            estado["salud"] += _n(x.get("salud"))
            for k in FV.RASGOS:
                if x.get(k):
                    estado["desarrollo"][k] = estado["desarrollo"].get(k, 0) + _n(x[k])

        def fin(antes=False):
            dias = v["dias"] if not antes else max(1, estado["dias"])
            e.final = self.volver(v, d, dias, pareja, van, quedan, animales, estado, antes)
        e = Escena(p, tr("De viaje a {destino}").format(destino=d["nombre"]), al_acabar=lambda: (fin(), al_acabar() if al_acabar else None), al_salir=lambda: fin(True))
        kw = {"destino": d["nombre"], "pareja": pareja["nombre"] if pareja else ""}

        def hueco(texto, h=None):
            return F.huecos(texto, h, pa="a" if pareja and pareja.get("genero") == "m" else "o", **kw)
        e.paso(0.5, tr("la salida"), lambda: (e.son(t.get("sonido") or "puerta_coche", vol=0.6), e.decir(hueco(AJ.frase("frases_salida", rng=self.azar)))))
        if van:
            h = self.azar.choice(van)
            e.paso(3, tr("el camino"), lambda: e.decir(hueco(AJ.frase("frases_salida_" + p.fam_etapa(h)["id"], rng=self.azar), h)))
        elif pareja:
            e.paso(3, tr("el camino"), lambda: e.decir(hueco(AJ.frase("frases_pareja", rng=self.azar))))

        def llegada():
            if d.get("ambiente"):
                e.bucle(d["ambiente"], 0.3)
            e.decir(hueco(self.azar.choice(d["llegada"]) if d["llegada"] else tr("Llegáis a {destino}.")))
        e.paso(3, tr("la llegada"), llegada)
        cuantos = max(1, min(v["dias"], AJ.entero("planes_max")))
        cuando = self.azar.randrange(cuantos)
        for k in range(cuantos):
            e.paso(3, tr("el día {k}").format(k=k + 1), lambda k=k: self._dia(e, v, k, planes, hueco, sumar, estado, van, pareja))
            if suceso is not None and k == cuando:
                e.paso(3, tr("un imprevisto"), lambda: self._imprevisto(e, suceso, de_quien, hueco, sumar, estado))
        e.paso(3, tr("la vuelta"), lambda: (e.son(t.get("sonido") or "puerta_coche", vol=0.5), e.decir(hueco(AJ.frase("frases_vuelta", rng=self.azar)))))
        p.app.abrir(e)
        return e

    def _dia(self, e, v, k, planes, hueco, sumar, estado, van, pareja):
        """Un día allí: eliges entre unos cuantos planes que no hayáis hecho."""
        p = self.p
        estado["dias"] = k + 1
        quedan = [x for x in planes if x["id"] not in [y["id"] for y in estado["planes"]]][:3]
        personas = 1 + bool(pareja) + len([h for h in van if p.fam_etapa(h)["id"] != "bebe"])

        def nada():
            estado["animo"] += 2
            e.decir(hueco(AJ.frase("frases_nada", rng=self.azar)))

        def hacer(x, coste):
            def f():
                if coste and not p.pagar_sin_fiar(coste):
                    return nada()
                estado["planes"].append(x)
                sumar(x)
                if x.get("sonido"):
                    e.son(x["sonido"], vol=0.6)
                frases = _sirven(x["frases"], van, pareja)
                e.decir(hueco(self.azar.choice(frases) if frases else x["nombre"][:1].upper() + x["nombre"][1:] + ".", self.azar.choice(van) if van else None))
            return f
        ops = []
        for x in quedan:
            coste = int(round(_n(x.get("precio")) * personas))
            ops.append((x["nombre"][:1].upper() + x["nombre"][1:] + (": " + euros(coste) if coste else ""), str(x.get("ayuda") or "") or None, hacer(x, coste)))
        e.elegir(hueco(AJ.frase("frases_dia", rng=self.azar).replace("{k}", str(k + 1))), ops + [(tr("No hacer nada, que para eso estáis de viaje"), tr("Descansar también cuenta."), nada)])

    def _imprevisto(self, e, s, h, hueco, sumar, estado):
        p = self.p
        if s.get("sonido"):
            e.son(s["sonido"], vol=0.6)
        texto = hueco(str(s.get("texto") or ""), h)

        def hacer(o):
            def f():
                coste = int(_n(o.get("coste")))
                if coste and not p.pagar_sin_fiar(coste):
                    return
                sumar(o)
                e.decir(hueco(str(o.get("dice") or ""), h))
            return f
        if not s["opciones"]:
            sumar(s)
            return e.decir(texto)
        e.elegir(texto.rstrip("."), [(hueco(o["texto"], h) + (": " + euros(int(_n(o["coste"]))) if _n(o.get("coste")) else ""), str(o.get("ayuda") or "") or None, hacer(o)) for o in s["opciones"]])

    # ------------------------------------------------------------------ la vuelta
    def _pasar_dias(self, dias, hijos, van, pareja=None):
        """Pasan los días con los tuyos atendidos: nadie falta a comer ni se queda sin celebrar su cumpleaños. Devuelve a
        quién le ha cumplido allí."""
        p, cumplen = self.p, []
        j = p.j
        self.fuera = tuple(h["id"] for h in van)
        for _ in range(int(dias)):
            clase = dia_semana(p, p.dia) < 5
            for h in hijos:
                h["cuidado"] = max(_n(h.get("cuidado"), 50), AJ("cuidado"))
                h["ultimo"] = p.dia
                if clase and h in van and h in self._estudian([h]):
                    p.sis.cursos_hijos.falta(h)
                    FV.sumar(h, {"estudios": -AJ("clase_estudios")})
            for _ in range(3):
                if pareja:
                    p.visto_con_pareja(pareja["id"])             # está contigo: no te echa de menos
                p.pasar_horas(8)
                j.hambre, j.sed, j.sueno, j.suciedad = min(j.hambre, 10.0), min(j.sed, 10.0), min(j.sueno, 10.0), min(j.suciedad, 10.0)
            for h in hijos:
                if h.get("cumple_hoy") is not None:
                    h.pop("cumple_hoy")
                    h["cumple"] = p.fam_anios(h)
                    if h in van and h not in cumplen:
                        cumplen.append(h)
        self.fuera = ()
        f = p.fam()
        ahora = p.dia * 24 + int(p.reloj // 60) % 24
        f["hora_abs"] = f["insti_hora"] = f["ninera_hora"] = ahora      # el colegio y la niñera de esos días ya están resueltos
        f["hora"] = ahora % 24
        return cumplen

    def volver(self, v, d, dias, pareja, van, quedan, animales, estado, antes=False):
        """Las consecuencias del viaje, ya de vuelta. Devuelve lo que se dice."""
        p, j, st = self.p, self.p.j, self.st
        pronto = p.dia - int(st.ultimo) < AJ.entero("pronto_dias")
        factor = (AJ("pronto_pct") / 100.0 if pronto else 1.0) * (dias / float(v["dias"]))
        hijos = van + quedan
        previos = {h["id"]: _n(h.get("carino"), 50) for h in hijos}
        afinidad = _n(p.relacion(pareja["id"]).get("afinidad")) if pareja else 0
        gato = p.j.mascotas_mas.gato
        cumplen = self._pasar_dias(dias, hijos, van, pareja)
        for h in van:
            gana = min(AJ("carino_tope"), max(-AJ("carino_enfado"), AJ("carino") + estado["carino"])) * factor
            h["carino"] = max(0.0, min(100.0, previos[h["id"]] + gana))
            h["cuidado"] = max(_n(h.get("cuidado"), 50), AJ("cuidado"))
            FV.sumar(h, {k: n * factor for k, n in estado["desarrollo"].items()})
        for h in quedan:
            h["carino"] = max(0.0, previos[h["id"]] - AJ("se_queda_carino"))
        if pareja:
            r = p.relacion(pareja["id"])
            r["afinidad"] = max(_n(r.get("afinidad")), afinidad)      # esos días los ha pasado contigo: no se enfría
            p.sumar_afinidad(pareja["id"], int(round(min(AJ("afinidad_tope"), AJ("afinidad") + estado["afinidad"]) * factor)))
        if animales:                                             # alguien ha pasado a cuidarlos
            if gato:
                gato["hambre"] = 0
            if j.perro:
                j.perro_hambre = 0.0
        p.cambiar_animo((AJ("animo") + estado["animo"]) * factor)
        j.salud = max(1.0, float(j.salud_max) + min(0.0, estado["salud"]))      # descansas, salvo lo que te hayas hecho allí
        p.sis.vacaciones.descansar()
        t = [AJ.frase("frases_antes", rng=self.azar)] if antes else []
        if cumplen:
            t.append(AJ.frase("frases_cumple", rng=self.azar, quienes=C.lista_txt(h.get("nombre") or tr("el bebé") for h in cumplen)))
        mejor = max(estado["planes"], key=lambda x: _n(x.get("carino")) + _n(x.get("animo")) + _n(x.get("afinidad")), default=None)
        if mejor:
            t.append(AJ.frase("frases_recuerdo", rng=self.azar, plan=str(mejor.get("recuerdo") or mejor["nombre"])))
        if quedan:
            t.append(F.huecos(AJ.frase("frases_se_queda", rng=self.azar), quedan[0]))
        if pronto:
            t.append(AJ.frase("frases_pronto", rng=self.azar))
        if not quedan and not (self.pareja() and not pareja):
            t.append(p.sis.mundo_vida.robo_casa(self.azar))      # la casa se ha quedado vacía
        st.ultimo = p.dia
        quienes = C.lista_txt(([pareja["nombre"]] if pareja else []) + [h.get("nombre") or tr("el bebé") for h in van])
        st.hechos = (st.hechos + [{"dia": p.dia, "destino": d["nombre"], "quienes": quienes, "recuerdo": str((mejor or {}).get("recuerdo") or (mejor or {}).get("nombre") or "")}])[-12:]
        j.mundo_vida.viajes += 1
        j.stats["viajes_familia"] = j.stats.get("viajes_familia", 0) + 1
        p.mv_apuntar_diario(quien_es(tr("Viaje a {destino} con {quienes}.").format(destino=d["nombre"], quienes=quienes)))
        return quien_es(" ".join(x for x in t if x))

    def opciones_recuerdos(self):
        """Los viajes ya hechos, en Tu familia."""
        if not self.st.hechos or not self.activo():
            return []

        def f():
            p = self.p
            m = Menu(p.app, tr("Viajes con los tuyos"), [Opcion(tr("{destino}, con {quienes}").format(destino=x["destino"], quienes=x["quienes"]) + (": " + x["recuerdo"] if x.get("recuerdo") else ""),
                                                                ayuda=tr("Volvisteis el {dia}.").format(dia=p.fecha_txt(x["dia"]))) for x in reversed(self.st.hechos)] + [Opcion(tr("Volver"), lambda: p.app.cerrar(m))])
            p.app.abrir(m)
        return [Opcion(tr("Recuerdos de vuestros viajes"), f, ayuda=tr("Adónde habéis ido, con quién y lo que más os gustó."))]
