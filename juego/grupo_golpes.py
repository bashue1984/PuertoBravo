"""Un grupo pequeño para dar golpes, sin barrios ni guerra de bandas (1.8.11, lo pide el foro).

- Se forma desde el móvil, sin conquistar nada. Son unos pocos de confianza, con su nombre y lo que vale cada uno: la misma
  gente que la de una banda (j.banda, j.banda_gente), pero en modo grupo. Mientras lo es, nadie cobra paga cada medianoche, no
  hay rangos, ni tareas, ni sede, ni nadie pide nada de un día para otro: solo cuentan los trabajos que hacéis juntos.
- Los trabajos: los golpes preparados de siempre (golpes.py), que se pueden planear antes desde el móvil, con el sitio y el
  papel de cada uno, y los traslados, encargos cortos que salen de vez en cuando (grupo_traslados.py).
- Se puede ampliar: caben más con cada trabajo que sale bien, o todos desde el principio. Y crecer: si ganas un barrio, se te
  pregunta si os convertís en una banda de verdad o lo dejas. Al revés, una banda puede dejar sus barrios y quedarse en grupo.

Todo se elige en Opciones, Tu banda, tu armero y tu taller de armas: el tamaño, si crece poco a poco, cómo se reparte, qué pasa
con la lealtad y los traslados. Solo sin conexión: en un servidor la gente son los demás jugadores.

Los números y las frases, en grupo_golpes.json y en el editor. Subsistema p.sis.grupo; lo que guarda, en j.grupo. Los menús,
en menus_grupo.py. Se engancha donde el juego decide: banda_propia.cupo (cuántos caben), sistemas.paga (no se cobra),
BandaPropia.bp_de_verdad (lo que es solo de las bandas), golpes.golpe_reparto y golpe_fin."""
import random

import pygame

from . import gente as G, golpes, grupo_traslados, menus_grupo, venta_lugares
from .banda_ajena_datos import y_lista
from .grupo_datos import AJ, CRECER, LEALTADES, MODO, REPARTOS, SIN_BARRIOS, TRASLADOS_MODOS, es_grupo, plazas, tope
from .i18n import tr
from .subsistemas import Subsistema, registrar

_AZAR = random.Random()                                         # sus tiradas no tocan el azar del resto del juego


@registrar
class Grupo(Subsistema):
    nombre = "grupo"

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)
        eventos.escuchar("dia_nuevo", self._al_dia)
        self._t = 0.0
        self._encargo = None                                     # el traslado en marcha, para saber si se queda a medias

    # ------------------------------------------------------------------ las opciones
    @property
    def st(self):
        return self.j.grupo

    def _op(self, clave, valores):
        try:
            v = self.p.cfg[clave]
        except (KeyError, TypeError, AttributeError):
            v = valores[0]
        return v if v in valores else valores[0]

    def _modo(self):
        MODO["tamano"] = self._op("grupo_tamano", ("normal", "pequeno", "grande"))
        MODO["crecer"] = self._op("grupo_crecer", CRECER)

    def activo(self):
        """¿Se pueden formar grupos? Con no, el que ya tengas sigue hasta que lo deshagas."""
        try:
            return bool(self.p.cfg["grupo_golpes"]) and not self.p.en_servidor
        except (KeyError, TypeError, AttributeError):
            return False

    def es(self):
        self._modo()
        return not self.p.en_servidor and es_grupo(self.j)

    def tecla_alt(self, k):
        """Alt B, jugando: directo a tu banda, a tu grupo o a la banda en la que estás (menus_grupo.py)."""
        if k != pygame.K_b:
            return False
        menus_grupo.abrir(self.p)
        return True

    def entrada(self):
        return menus_grupo.entrada(self.p)

    def abrir(self):
        """Tu banda, tu grupo o la banda en la que estás, lo que tengas."""
        return menus_grupo.abrir(self.p)

    def menu(self):
        return menus_grupo.menu(self.p)

    def nombre_txt(self):
        return self.j.banda_nombre or tr("tu grupo")

    def plazas(self):
        self._modo()
        return plazas(self.j)

    # ------------------------------------------------------------------ formar y deshacer
    def motivo_formar(self):
        p, j = self.p, self.j
        if p.en_servidor:
            return tr("En un servidor tu gente son los demás jugadores: monta una banda o un grupo con ellos en el menú En línea.")
        if not self.activo():
            return tr("El grupo para dar golpes está apagado en Opciones.")
        if self.es():
            return tr("Ya tienes un grupo.")
        if j.banda or j.territorios:
            return tr("Ya tienes una banda. Para dejar los barrios y quedaros en grupo, entra en Tu banda.")
        return ""

    def formar(self, nombre=""):
        """Devuelve (se ha formado, lo que se dice)."""
        p, j, st = self.p, self.j, self.st
        motivo = self.motivo_formar()
        if motivo:
            p.app.son("error")
            return False, motivo
        st.__init__()
        st.activo, st.desde, st.ultimo = True, p.dia, p.dia
        j.banda_gente = []
        j.banda_nombre = " ".join(str(nombre).split())[:30] or _AZAR.choice(AJ.lista("nombres") or [tr("El equipo")])
        j.stats["grupos_formados"] = j.stats.get("grupos_formados", 0) + 1
        self._modo()
        p.son("pareja", cat="interfaz", vol=0.5)
        return True, AJ.frase("frases_formado", rng=_AZAR, grupo=j.banda_nombre)

    def _fuera_de_la_calle(self, ids=None):
        """Los que se van dejan de estar a tu lado."""
        p = self.p
        for e in [e for e in p.personas if e.tipo == "aliado" and getattr(e, "de_banda", False) and (ids is None or getattr(e, "bid", None) in ids)]:
            p.personas.remove(e)

    def deshacer(self):
        p, j = self.p, self.j
        motivo = p.bp_ocupado_motivo()
        if motivo:
            p.app.son("error")
            return motivo
        partes = [AJ.frase("frases_deshecho", rng=_AZAR, grupo=self.nombre_txt())]
        lo_vuestro = p.sis.banda_romance.al_disolver()           # quien está contigo no se pierde con el grupo
        if lo_vuestro:
            partes.append(lo_vuestro)
        self._fuera_de_la_calle()
        j.banda, j.banda_gente, j.banda_nombre = 0, [], ""
        self.st.__init__()
        p.son("banda_disuelta", cat="interfaz", vol=0.7)
        return " ".join(partes)

    # ------------------------------------------------------------------ la gente
    def ofrecidos(self):
        """Los que se ofrecen estos días: [ficha]. Son los mismos unos días y cambian solos."""
        j = self.j
        tanda = self.p.dia // max(1, AJ.entero("ofrecen_dias"))
        rng = random.Random(f"grupo:{j.semilla}:{tanda}")
        out, usados = [], {f.get("n") for f in j.banda_gente if isinstance(f, dict)}
        for k in range(max(0, AJ.entero("ofrecen"))):
            g = rng.choice("hm")
            x = rng.choice(golpes.PAPELES)
            n = G.con_apellido(rng.choice(G.nombres(g)), clave=f"grupo:{j.semilla}:{tanda}:{k}", usados=usados)
            usados.add(n)
            f = {"ref": f"{tanda}:{k}", "n": n, "g": g, "papel": x["id"], "precio": self.p.precio("recluta_grupo", AJ.entero("precio"))}
            for a in golpes.ATRIBUTOS:
                f[a] = rng.randint(*sorted((AJ.entero("resto_min"), AJ.entero("resto_max"))))
            f[x["atributo"]] = rng.randint(*sorted((AJ.entero("bueno_min"), AJ.entero("bueno_max"))))
            f["lealtad"] = rng.randint(*sorted((AJ.entero("leal_min"), AJ.entero("leal_max"))))
            if f["ref"] not in self.st.vistos:
                out.append(f)
        return out

    def conocidos(self):
        """Tus conocidos de la calle a los que se lo puedes pedir."""
        ya = {f["n"] for f in self.p.banda_fichas()}
        return [k for k in self.j.conocidos if isinstance(k, dict) and k.get("nombre") and k["nombre"] not in self.st.negados and k["nombre"] not in self.st.vistos
                and k["nombre"] not in ya]

    def motivo_sitio(self):
        if self.j.banda >= self.plazas():
            if self.j.banda >= tope(self.j):
                return tr("El grupo está al completo: {n}. El tamaño se cambia en Opciones, Tu banda.").format(n=self.j.banda)
            return tr("Ahora mismo cabéis {n}. Con cada trabajo que salga bien cabrá alguien más.").format(n=self.plazas())
        return ""

    def _alta(self, n, g, lealtad, **dotes):
        p, j = self.p, self.j
        j.banda += 1
        f = p.banda_alta(n, g, nervios=dotes.get("nervios"), lealtad=lealtad)
        f.update({k: v for k, v in dotes.items() if k in ("punteria", "conduccion") and v is not None}, rango="soldado")
        p.son("pareja", cat="interfaz", vol=0.5)
        return AJ.frase("frases_entra", rng=_AZAR, n=f["n"], cuantos=j.banda)

    def fichar(self, f):
        """Entra uno de los que se ofrecen. Devuelve (ha entrado, lo que se dice)."""
        motivo = self.motivo_sitio()
        if motivo:
            self.p.app.son("error")
            return False, motivo
        if f["ref"] in self.st.vistos or not self.p.pagar(f["precio"]):
            return False, ""
        self.st.vistos = (self.st.vistos + [f["ref"]])[-60:]
        return True, self._alta(f["n"], f["g"], f["lealtad"], punteria=f["punteria"], conduccion=f["conduccion"], nervios=f["nervios"])

    def pedir_a_conocido(self, k):
        """Se lo pides a un conocido tuyo: depende de su carácter. Devuelve (ha entrado, lo que se dice)."""
        motivo = self.motivo_sitio()
        if motivo:
            self.p.app.son("error")
            return False, motivo
        if G.caracter(k.get("caracter"))["valor"] * 100 < AJ("conocido_valor"):
            self.st.negados = (self.st.negados + [k["nombre"]])[-60:]
            return False, AJ.frase("frases_no", rng=_AZAR, n=k["nombre"])
        if not self.p.pagar(self.p.precio("recluta_grupo_conocido", AJ.entero("precio_conocido"))):
            return False, ""
        self.st.vistos = (self.st.vistos + [k["nombre"]])[-60:]
        return True, self._alta(k["nombre"], k.get("genero"), AJ.entero("leal_conocido"), nervios=int(30 + 60 * G.caracter(k.get("caracter"))["valor"]))

    # ------------------------------------------------------------------ el reparto y la lealtad
    def reparto(self):
        return self._op("grupo_reparto", REPARTOS)

    def lealtad(self):
        return self._op("grupo_lealtad", LEALTADES)

    def partes(self, partes, tope_):
        """Lo que se lleva cada uno, por ciento, según cómo repartas: de las partes de su papel y el tope de siempre (golpes.py)."""
        modo = self.reparto()
        if modo == "iguales":
            return [100.0 / (len(partes) + 1)] * len(partes)
        if modo == "generoso":
            partes, tope_ = [x * AJ("generoso_pct") / 100.0 for x in partes], max(tope_, AJ("generoso_tope"))
        elif modo == "tacano":
            partes = [x * AJ("tacano_pct") / 100.0 for x in partes]
        total = sum(partes)
        return [x * tope_ / total for x in partes] if total > tope_ else list(partes)

    def tras_trabajo(self, exito, fichas):
        """Ha acabado un golpe o un traslado: la confianza de los que han ido y, si ha salido bien, una plaza más."""
        st, modo = self.st, self.reparto()
        st.ultimo = self.p.dia
        if self.lealtad() != "fija":
            suma = AJ.entero("leal_bien") + {"generoso": AJ.entero("leal_generoso"), "iguales": AJ.entero("leal_iguales"), "tacano": -AJ.entero("leal_tacano")}.get(modo, 0)
            for f in fichas:
                f["lealtad"] = max(0, min(100, int(f["lealtad"]) + (suma if exito else -AJ.entero("leal_mal"))))
        if exito:
            antes = self.plazas()
            st.golpes = int(st.golpes) + 1
            if self.plazas() > antes:
                self.p.decir(AJ.frase("frases_plaza", rng=_AZAR, cuantos=self.plazas()))

    # ------------------------------------------------------------------ de grupo a banda y al revés
    def hacerse_banda(self):
        """Con un barrio, el grupo pasa a ser una banda de verdad. Devuelve lo que se dice."""
        p, j = self.p, self.j
        self.st.__init__()
        bp = p.bp()
        bp["refundar"], bp["calma"] = 0, None
        p.bp_al_crecer()
        p.son("banda_ascenso", cat="interfaz")
        return AJ.frase("frases_banda", rng=_AZAR, grupo=j.banda_nombre or tr("Tu grupo"))

    def dejar_el_barrio(self):
        """Has ganado un barrio y prefieres seguir en grupo. Devuelve lo que se dice."""
        partes = [AJ.frase("frases_cedido", rng=_AZAR, grupo=self.nombre_txt())] + self.p.bp_devolver_barrios()
        self.st.preguntado = False
        return " ".join(partes)

    def los_mejores(self):
        """Los que se quedan si no eliges tú: los más leales y, a igual lealtad, los que más golpes llevan."""
        self._modo()
        return sorted(self.p.banda_fichas(), key=lambda f: (-int(f.get("lealtad", 0)), -int(f.get("exp", 0))))[:tope(self.j)]

    def _pasar_a_grupo(self, quedan):
        """Se quedan esos y los demás se van; sin sede, sin tareas y sin rangos. Devuelve los nombres de los que se van."""
        p, j, st = self.p, self.j, self.st
        ids = {f["id"] for f in quedan}
        fuera = [f for f in p.banda_fichas() if f["id"] not in ids]
        self._fuera_de_la_calle({f["id"] for f in fuera})
        j.banda_gente = [f for f in j.banda_gente if f["id"] in ids]
        j.banda = len(j.banda_gente)
        for f in j.banda_gente:
            f["tarea"] = ""
        bp = p.bp()
        bp.update(sede="", candidatos=[], invertido=0)
        j.sedes.lista = []
        j.banda_paga = "normal"
        nombre = j.banda_nombre
        st.__init__()
        j.banda_nombre = nombre or _AZAR.choice(AJ.lista("nombres") or [tr("El equipo")])
        st.activo, st.desde, st.ultimo = True, p.dia, p.dia
        st.golpes = tope(j)                                      # ya os conocéis: caben todos los del tamaño que hayas elegido
        return [f["n"] for f in fuera]

    def quedarse_en_grupo(self, quedan):
        """Tu banda deja sus barrios y os quedáis unos pocos. Devuelve lo que se dice."""
        p, j, bp = self.p, self.j, self.p.bp()
        self._modo()
        partes, caja, vuelve = p.bp_devolver_barrios(), int(bp["caja"]), p.bp_devolucion()
        fuera = self._pasar_a_grupo(quedan)
        if fuera:
            partes.append(AJ.frase("frases_se_van", rng=_AZAR, quienes=y_lista(fuera)))
        if caja:
            bp["caja"] = 0
            j.dinero += caja
            partes.append(tr("Te quedas con lo que había en la caja: {n} euros.").format(n=caja))
        if vuelve:
            j.dinero += vuelve
            p.hon_negro(vuelve)
            partes.append(tr("De la sede y de lo que metiste en la banda recuperas {n} euros.").format(n=vuelve))
        p.son("banda_disuelta", cat="interfaz", vol=0.7)
        partes.append(AJ.frase("frases_grupo", rng=_AZAR, grupo=j.banda_nombre, quienes=y_lista([f["n"] for f in p.banda_fichas()] + [tr("tú")])))
        return " ".join(partes)

    def al_quedar_sin_barrios(self):
        """sistemas.paga: has perdido todos los barrios. Con la opción, los más leales se quedan en grupo. Devuelve lo que se dice, o vacío."""
        if not self.activo() or self._op("grupo_sin_barrios", SIN_BARRIOS) != "grupo" or not self.j.banda:
            return ""
        fuera = self._pasar_a_grupo(self.los_mejores())
        t = AJ.frase("frases_sin_barrios", rng=_AZAR, quienes=y_lista([f["n"] for f in self.p.banda_fichas()]))
        return t + (" " + AJ.frase("frases_se_van", rng=_AZAR, quienes=y_lista(fuera)) if fuera else "")

    # ------------------------------------------------------------------ el golpe planeado
    def plan_de(self, l):
        """Los papeles que planeaste para ese sitio: {id de quien: papel} (golpes.preparar)."""
        pl = self.st.plan
        if not self.es() or not isinstance(pl, dict) or l is None or pl.get("lugar") != l.id:
            return {}
        out = {}
        for b, x in (pl.get("papeles") or {}).items():
            try:
                out[int(b)] = str(x)
            except (TypeError, ValueError):
                continue
        return out

    def papeles_por_aptitud(self):
        """Quién haría mejor cada papel: {id de quien: papel}, sin los que están de baja."""
        libres, out = [f for f in self.p.banda_fichas() if f.get("baja", 0) < self.p.dia], {}
        for x in golpes.PAPELES:
            if libres:
                f = max(libres, key=lambda f: self.p.aptitud(f, x["atributo"]))
                libres.remove(f)
                out[f["id"]] = x["id"]
        return out

    def sitios_de_golpe(self):
        """Lo que se puede atracar en la localidad donde estás, de más cerca a más lejos."""
        p = self.p
        return sorted((l for l in p.mundo.lugares.values() if "xy" not in l.d and (l.tipo == "banco" or p.local_atracable(l)) and not venta_lugares.lo_tuyo(p, l)
                       and p.caja_de_local(l)), key=p._dist)

    def planear(self, l, papeles):
        self.st.plan = {"lugar": l.id, "papeles": {str(b): x for b, x in papeles.items()}}
        self.p.fijar_gps(l.x, l.y, l.nombre, radio=3, callar=True)
        return AJ.frase("frases_plan", rng=_AZAR, lugar=l.nombre)

    # ------------------------------------------------------------------ el paso del tiempo
    def _al_tiempo(self, minutos=0, dt=0.0):
        self._t -= dt
        if self._t > 0:
            return
        self._t = 1.0
        self._modo()
        p, st = self.p, self.st
        actual = p.mision["def"] if p.mision else None
        en_la_calle = bool(p.app.pila) and p.app.pila[-1] is p
        if actual is not None and actual.get("grupo_traslado"):
            self._encargo = actual
        elif self._encargo is not None and en_la_calle:          # con el menú de la misión fallida delante, aún se puede reintentar
            m, self._encargo = self._encargo, None
            if not m.get("hecho"):
                grupo_traslados.al_fallar(self, m)
        if st.activo and self.j.territorios:
            if not st.preguntado and en_la_calle and not p.mision and not p.guerra and not self.j.estrellas:
                st.preguntado = True
                menus_grupo.menu_barrio(p)
        elif st.preguntado:
            st.preguntado = False

    def _al_dia(self, dia):
        p, st, j = self.p, self.st, self.j
        if not st.activo or p.en_servidor:
            return
        self._modo()
        if j.territorios:                                        # no has contestado: con un barrio, sois una banda
            return p.decir(self.hacerse_banda())
        for f in p.banda_fichas():
            if f.get("baja", 0) < dia and not isinstance(f.get("det"), dict):
                f.pop("detenido", None)
        if self.lealtad() == "enfria":
            self._enfriar(dia)
        if self._op("grupo_traslados", TRASLADOS_MODOS) == "avisan" and j.banda and dia >= int(st.traslado_dia) and int(st.avisado) != int(st.traslado_dia):
            st.avisado = int(st.traslado_dia)
            p.sis.movil.notificar(AJ.frase("frases_traslado_aviso", rng=_AZAR))
            p.decir(AJ.frase("frases_traslado_aviso", rng=_AZAR))

    def _enfriar(self, dia):
        """Con la opción, sin trabajo durante días la gente se va enfriando, y al final se va."""
        p = self.p
        for f in list(p.banda_fichas()):
            parado = dia - max(int(self.st.ultimo), int(f.get("alta", 0)))
            if parado <= AJ("enfria_dias"):
                continue
            f["lealtad"] = max(0, int(f["lealtad"]) - AJ.entero("enfria_resta"))
            if f["lealtad"] <= AJ("enfria_se_va"):
                p.banda_echar(f["id"])
                p.decir(AJ.frase("frases_se_va", rng=_AZAR, n=f["n"]))
            elif parado == int(AJ("enfria_dias")) + 1:
                p.decir(AJ.frase("frases_enfria", rng=_AZAR, n=f["n"]))


def opciones(si_no, lista_p, D):
    """Las opciones, en Tu banda, tu armero y tu taller de armas (opciones_mas.py)."""
    con = D("grupo_golpes")
    return [
        si_no("grupo_golpes", tr("Un grupo pequeño para dar golpes, sin barrios"),
              tr("Con sí, que es lo de serie, puedes formar un grupo de unos pocos de confianza sin conquistar ningún barrio: en el móvil, en Tu banda o tu grupo. Dais golpes y traslados "
                 "de vez en cuando, y entre uno y otro nadie cobra paga ni pide nada. Si ganas un barrio, decides si os convertís en una banda; y una banda puede dejar sus barrios y "
                 "quedarse en grupo. Con no, para tener gente hace falta un barrio, como antes; el grupo que ya tengas sigue hasta que lo deshagas. Solo sin conexión.")),
        lista_p("grupo_tamano", tr("Cuántos caben en tu grupo"), {"pequeno": tr("tres"), "normal": tr("cinco"), "grande": tr("ocho")},
                tr("Lo más grande que puede ser tu grupo, sin contarte a ti. De serie, cinco."), depende=con),
        lista_p("grupo_crecer", tr("Cómo crece tu grupo"), {"trabajos": tr("empezáis dos y cabe uno más con cada trabajo"), "directo": tr("caben todos desde el principio")},
                tr("De serie, el grupo empieza con dos plazas y gana una con cada golpe o traslado que sale bien, hasta el tamaño que hayas elegido. Con desde el principio, "
                   "caben todos desde el primer día."), depende=con),
        lista_p("grupo_reparto", tr("El reparto en tu grupo"),
                {"papeles": tr("según el papel de cada uno"), "iguales": tr("a partes iguales, contigo"), "generoso": tr("generoso: se llevan más"), "tacano": tr("el jefe se lleva más")},
                tr("De serie, cada uno cobra lo que dice su papel, como en cualquier golpe preparado. A partes iguales, tú eres uno más. Con generoso cobran más y te son más leales; "
                   "con el jefe se lleva más, te queda más a ti y se fían menos."), depende=con),
        lista_p("grupo_lealtad", tr("La lealtad en tu grupo"),
                {"trabajos": tr("solo cambia con los trabajos"), "fija": tr("no cambia nunca"), "enfria": tr("se enfría si pasan muchos días sin trabajo")},
                tr("De serie, la lealtad sube con cada trabajo que sale bien y baja con los que salen mal; entre uno y otro no se mueve. Con no cambia nunca, no hay que pensar en ella. "
                   "Con se enfría, tras una semana sin trabajo la gente pierde algo cada día, y al final se va."), depende=con),
        lista_p("grupo_traslados", tr("Los traslados de tu grupo"),
                {"avisan": tr("sí, y te avisan cuando hay uno"), "callados": tr("sí, sin avisar"), "no": tr("no hay")},
                tr("Los traslados son encargos cortos: recoger una carga y llevarla, con alguna emboscada o algún control por el camino. Salen cada pocos días y no hay obligación "
                   "de hacerlos. De serie, te llega un aviso cuando hay uno nuevo."), depende=con),
        lista_p("grupo_sin_barrios", tr("Si tu banda pierde todos sus barrios"),
                {"disuelve": tr("se disuelve, como siempre"), "grupo": tr("los más leales se quedan en grupo")},
                tr("De serie, una banda sin barrios se disuelve a medianoche. Con la otra, los más leales, hasta los que quepan en un grupo, se quedan contigo sin cobrar paga."), depende=con),
    ]
