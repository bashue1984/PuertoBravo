"""Una casa para tus hijos mayores: regalarles una de las tuyas o comprarles una, e ir a verles.

Cuando una hija o un hijo tiene la edad de los datos (edad_min; con la opción en «adulto», o si nadie envejece, basta ser
mayor de edad), desde su menú, tu pareja y tú, o tú si no tienes, le dais una casa: una tuya, y tus cosas se van a otra
como al venderla (venta_casa.mudarse), o una en venta, que pagas tú. También desde la puerta de una casa en venta.

- La casa es suya: sale de tus propiedades, no se vende, no se alquila y no está en venta para nadie. Se apunta en
  j.casa_hijos.casas, un libro aparte de la ficha del hijo, para que siga siendo suya cuando la historia pasa a otra
  persona y para que tus otros protagonistas la vean ocupada.
- En su puerta se le visita, a horas razonables: una escena corta y luego su menú de siempre (menus_familia.menu_hijo),
  con la conversación, los consejos y la ayuda con sus problemas (familia_vida.py).
- Darle otra casa es mudarse: la que deja vuelve a ser tuya.
- Si te quiere muy poco, no abre: se habla por el telefonillo, una vez al día, hasta hacer las paces. Tras muchos días
  así, se va a vivir por su cuenta y te devuelve las llaves; se avisa antes. La opción del enfado lo suaviza o lo quita.
- Si sigues la historia como ese hijo, su casa es la tuya; sus hermanos conservan la suya y se les visita como al resto
  de la familia (familia_prota.opciones_lugar).

Igual para hijas e hijos y para protagonistas de los dos sexos. En un servidor no hay hijos, así que tampoco esto. Los
números y las frases, en evolucion.json (sección casa_hijos) y en el editor.
"""
from .i18n import tr
from .ajustes import Ajustes, quien_es
from .formato import euros
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar
from . import nucleo_estado
from . import constructor, epocas, familia as F, menus_familia, venta_casa, venta_lugares
from .menus_iglesia import Ceremonia

AJ = Ajustes("casa_hijos", {
    "edad_min": 20, "regalo_carino": 20, "regalo_animo": 6, "pareja_afinidad": 3, "mudanza_dias": 7,
    "visita_desde": 9, "visita_hasta": 23, "visita_minutos": 60, "visita_carino": 3, "visita_animo": 3, "visita_pareja_afinidad": 2,
    "echa_dias": 10, "enfado_carino": 15, "paces_carino": 6, "enfado_dias": 14, "enfado_aviso": 5,
}, {
    "problemas_casa": ["piso"],
    "frases_casa_regalada": [tr("Le das a {n} las llaves de {casa}. Se queda mirándolas, sin saber qué decir, y te abraza. Desde hoy es suya."),
                             tr("{n} recorre {casa} como si no la hubiera visto nunca. «¿De verdad es para mí?» Desde hoy es suya.")],
    "frases_casa_regalada_dos": [tr("{pareja} y tú le dais a {n} las llaves de {casa}. Se queda mirándolas, sin saber qué decir, y os abraza a los dos. Desde hoy es suya."),
                                 tr("{pareja} abre la puerta y tú le das las llaves a {n}. «¿De verdad es para mí?» Desde hoy, {casa} es suya.")],
    "frases_casa_mudanza": [tr("{n} deja {antes}, que vuelve a ser tuya, y se muda a {casa}.")],
    "frases_casa_problema": [tr("Y ya no tiene que buscar piso.")],
    "frases_casa_abre": [tr("{n} te abre en zapatillas. «¡Pasa, pasa! No mires el desorden»."),
                         tr("{n} te abre con un trapo en la mano. «Estaba cocinando. ¿Te quedas?»"),
                         tr("Te abre {n}, que te esperaba con la mesa puesta.")],
    "frases_casa_abre_dos": [tr("{n} os abre en zapatillas. «¡Los dos! Pasad, no miréis el desorden»."),
                             tr("{n} os abre y {pareja} le da un abrazo antes de cruzar la puerta.")],
    "frases_casa_dentro": [tr("Te enseña lo que ha cambiado: una estantería, unas plantas y una lámpara que ha montado sol{o}."),
                           tr("Os sentáis en la cocina. Huele a café y hay fotos vuestras en la nevera."),
                           tr("Pone algo de picar y os ponéis al día sin prisa.")],
    "frases_casa_no_horas": [tr("Llamas y no contesta nadie. A estas horas no se va de visita: ven entre las {desde} y las {hasta}.")],
    "frases_casa_no_abre": [tr("Llamas al timbre. Oyes pasos, la mirilla y nada más: {n} no te abre.")],
    "frases_casa_paces": [tr("«No quiero verte», dice {n} por el telefonillo. Pero no cuelga, y le dices lo que venías a decirle.")],
    "frases_casa_paces_hechas": [tr("Hay un silencio largo en el telefonillo. Luego suena el portero automático: {n} te abre. Habéis hecho las paces.")],
    "frases_casa_enfado": [tr("{n} no quiere saber nada de ti. Mientras siga así, no te abrirá la puerta de su casa. Ve a verl{lo} y haced las paces.")],
    "frases_casa_aviso": [tr("{n} lleva días sin querer verte y habla de irse a vivir por su cuenta. Quedan {dias} días: ve a su casa, {casa}, y haced las paces.")],
    "frases_casa_se_va": [tr("{n} se ha ido de {casa}. Ha dejado las llaves en tu buzón, con una nota: «No quiero nada tuyo». La casa vuelve a ser tuya; {el} vive por su cuenta.")],
    "frases_casa_echa": [tr("{n} te escribe: «Hace mucho que no vienes a verme a casa. ¿Te pasas un día de estos?»")],
}, cero=("edad_min", "regalo_carino", "regalo_animo", "pareja_afinidad", "mudanza_dias", "visita_desde", "visita_minutos", "visita_carino", "visita_animo",
         "visita_pareja_afinidad", "echa_dias", "enfado_carino", "paces_carino", "enfado_dias", "enfado_aviso"))

MODOS = ("normal", "adulto", "no")
MODOS_ENFADO = ("normal", "suave", "no")


def opciones(lista_p, D):
    """Las dos opciones, con las de la vida de los hijos (menus_opciones)."""
    return [lista_p("casa_hijos", tr("Dar una casa a tus hijos mayores"),
                    {"normal": tr("desde los {n} años").format(n=AJ.entero("edad_min")), "adulto": tr("en cuanto son mayores de edad"), "no": tr("no")},
                    tr("Desde el menú de una hija o un hijo mayor, en Tu familia, le regaláis una de tus casas o le compráis una; también desde la puerta de una casa en venta. "
                       "La casa pasa a ser suya: ya no la puedes vender ni alquilar. Vive allí, y en su puerta se le visita, se habla, se le aconseja y se le ayuda. "
                       "Con «desde los {n} años», que es lo de serie, hay que esperar a que los cumpla; si en la opción Envejecer has puesto que nadie cumpla años, basta con que sea mayor de edad. "
                       "Con «en cuanto son mayores de edad», sin esperar más. Con no, no se dan casas; las que ya les diste siguen siendo suyas. "
                       "Cámbialo con las flechas izquierda y derecha.").format(n=AJ.entero("edad_min")),
                    depende=D("tener_hijos")),
            lista_p("casa_hijos_enfado", tr("Si tu hija o tu hijo se enfada contigo, en su casa"),
                    {"normal": tr("no te abre, y con el tiempo se va"), "suave": tr("no te abre, pero no se va"), "no": tr("te abre siempre")},
                    tr("Qué pasa con la casa que le diste cuando te quiere muy poco. Con lo de serie, no te abre hasta que hacéis las paces por el telefonillo, y si pasan "
                       "muchos días, avisa, se va a vivir por su cuenta y te devuelve la casa. Con no te abre, pero no se va, hay que hacer las paces, sin prisa. "
                       "Con te abre siempre, le visitas aunque esté enfadado."),
                    depende=D("tener_hijos", "casa_hijos", cuando=lambda c: c["tener_hijos"] and c["casa_hijos"] != "no"))]


@registrar
class CasaHijos(Subsistema):
    nombre = "casa_hijos"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    # ------------------------------------------------------------------ qué hay
    @property
    def casas(self):
        """{id de la casa: su ficha}: {"hijo", "nombre", "genero", "desde", "visita", "enfado", "paces", "muebles", "que"}."""
        st = self.j.casa_hijos
        if not isinstance(st.casas, dict):
            st.casas = {}
        return st.casas

    def modo(self):
        v = self.p.cfg["casa_hijos"]
        return v if v in MODOS else "normal"

    def modo_enfado(self):
        v = self.p.cfg["casa_hijos_enfado"]
        return v if v in MODOS_ENFADO else "normal"

    def vigente(self):
        """¿Cuentan los hijos ahora? (la opción de tener hijos, y sin servidor)"""
        return F.activo(self.p) and not self.p.en_servidor

    def ficha(self, l):
        """La ficha de la casa `l` si vive en ella un hijo tuyo, o alguien que lo era de quien llevabas; si no, None."""
        if l is None or self.p.en_servidor or l.id in self.j.propiedades:
            return None
        f = self.casas.get(l.id)
        return f if isinstance(f, dict) else None

    def hijo(self, f):
        """El hijo de una ficha, o None si ya no es hijo tuyo (la historia pasó a otra persona)."""
        return next((h for h in self.p.fam_hijos() if h.get("id") == f.get("hijo")), None) if f.get("hijo") else None

    def casa_de(self, h):
        """La casa que le diste y donde vive, o None."""
        for lid, f in self.casas.items():
            l = self.p.lug(lid)
            if l is not None and self.ficha(l) is not None and f.get("hijo") == h.get("id"):
                return l
        return None

    def dueno_otro(self, l):
        """La ficha de esa casa si se la dio a un hijo suyo otro de tus protagonistas."""
        for o in self.p.vp_otros:
            f = ((o.get("jugador") or {}).get("ch_casas") or {}).get(l.id)
            if isinstance(f, dict):
                return f
        return None

    def ocupada(self, l):
        """¿Es de un hijo tuyo o de otro de tus protagonistas? Entonces no está en venta."""
        return self.ficha(l) is not None or (not self.p.en_servidor and self.dueno_otro(l) is not None)

    def ocupadas(self):
        """Los identificadores de todas esas casas."""
        return set(self.casas) | {lid for o in self.p.vp_otros for lid in ((o.get("jugador") or {}).get("ch_casas") or {})}

    def _pareja(self):
        return self.p.persona_social(self.j.pareja) if self.j.pareja else None

    def _frase(self, clave, h, **kw):
        return quien_es(F.huecos(AJ.frase(clave, **kw), h))

    def _nombre(self, h):
        return h.get("nombre") or F.huecos("{n}", h)

    # ------------------------------------------------------------------ a quién y por qué no
    def _mayor(self, h):
        p = self.p
        if not p.fam_es_adulto(h):
            return False
        return self.modo() == "adulto" or p.cfg["envejecer"] == "no" or p.vs_anios_hijo(h) >= AJ.entero("edad_min")

    def _puede_tener(self, h):
        """¿Es un hijo tuyo que hace su vida? Quien es otra de tus vidas ya tiene la suya, y un hermano a tu cargo no es un hijo."""
        return not h.get("tutela") and not self.p.sis.historia_mas._vida_de(h)

    def candidatos(self):
        """Los hijos a los que se les puede dar una casa ahora."""
        if not self.vigente() or self.modo() == "no":
            return []
        return [h for h in self.p.fam_hijos() if self._puede_tener(h) and self._mayor(h)]

    def motivo(self, h):
        """Por qué no se le puede dar una casa ahora, aunque tenga la edad; cadena vacía si se puede."""
        p = self.p
        if p.mision:
            return tr("Durante una misión no se firman casas.")
        if p.fp_retenido("hijo", h.get("id")):
            return p.fp_retenido_txt()
        l = self.casa_de(h)
        if l is not None:
            quedan = int(self.casas[l.id].get("desde", 0)) + AJ.entero("mudanza_dias") - p.dia
            if quedan > 0:
                return F.huecos(tr("Acaba de mudarse a {casa}. Espera {dias} días para darle otra."), h, casa=l.nombre, dias=quedan)
        if self._enfadado(h):
            return F.huecos(tr("Está enfadad{o} contigo y no quiere nada tuyo. Haced las paces antes."), h)
        return ""

    def _enfadado(self, h):
        return self.modo_enfado() != "no" and F._n(h.get("carino"), 50) < AJ("enfado_carino")

    # ------------------------------------------------------------------ qué casas
    def tuyas(self):
        """Las casas tuyas que se pueden regalar: las mismas que se podrían vender; lo construido y las que no tienen precio, no."""
        casas = [self.p.lug(i) for i in self.j.propiedades]
        return [l for l in casas if l is not None and l.tipo == "casa" and venta_lugares.entero(l, "precio") > 0 and constructor.pid_de(l.id) is None
                and epocas.del_presente(self.p, l)]

    def en_venta(self):
        """Las casas en venta que se le pueden comprar, de la más barata a la más cara."""
        p = self.p
        ls = [l for l in p.lugares.values() if self.se_compra(l)]
        return sorted(ls, key=lambda l: (p.sis.mercado_precios.precio_lugar(l), l.nombre))

    def se_compra(self, l):
        p = self.p
        return (l.tipo == "casa" and l.id not in self.j.propiedades and venta_lugares.se_vende(l) and epocas.del_presente(p, l)
                and not self.ocupada(l) and not p.vp_dueno_casa(l))

    def _destino(self, l):
        """La otra casa tuya adonde van tus cosas: la primera donde caben los vehículos."""
        casas = venta_casa.otras_casas(self.p, l)
        return next((c for c in casas if venta_casa.caben(self.p, l, c)), casas[0] if casas else None)

    def motivo_regalo(self, l):
        """Por qué no se puede regalar esa casa tuya; cadena vacía si se puede."""
        p = self.p
        if p.alquilada(l.id):
            return tr("Está alquilada: recupérala antes.")
        if venta_casa.hipoteca(p, l)[1]:
            return tr("Aún debes la hipoteca de esta casa: págala antes, en el banco.")
        otra = self._destino(l)
        if otra is None and not venta_casa.vives_con_pareja_fuera(p) and not p.truco_ultima_casa():
            return tr("Es la única casa que te queda para vivir. Compra otra antes, o cómprale una.")
        if self.j.convive and self.j.convive_casa == l.id and otra is None:
            return tr("Vives aquí con tu pareja y no tienes otra casa adonde mudaros. Compra otra antes.")
        if self.j.garajes.get(l.id) and (otra is None or not venta_casa.caben(p, l, otra)):
            return tr("En el garaje hay {n} vehículos y en la otra casa no caben: saca antes alguno a la calle.").format(n=len(self.j.garajes[l.id]))
        return ""

    # ------------------------------------------------------------------ dar la casa
    def regalar(self, h, l):
        """Le regalas una casa tuya. Devuelve la frase, o None si no se puede."""
        if self.motivo(h) or self.motivo_regalo(l) or l.id not in self.j.propiedades:
            return None
        muebles = list(self.j.muebles.get(l.id) or [])           # la casa va amueblada
        partes = venta_casa.mudarse(self.p, l, self._destino(l))
        self.j.propiedades.remove(l.id)
        return " ".join([self._dar(h, l, muebles)] + partes)

    def comprar(self, h, l):
        """Le compras una casa en venta. Devuelve la frase, o None si no se puede o no llega el dinero (que ya se ha dicho)."""
        p = self.p
        if self.motivo(h) or not self.se_compra(l):
            return None
        n, cual = self._precio(l)
        if not p.sis.mercado_precios.confirmar(cual, n) or not p.pagar(n):
            return None
        p.sis.mercado_precios.pagado(l, n)
        return self._dar(h, l, [])

    def _precio(self, l):
        return self.p.sis.mercado_precios.precio_compra("casa", l, l.id, venta_lugares.precio_valido(l))

    def _dar(self, h, l, muebles):
        p, j = self.p, self.j
        antes = self.casa_de(h)
        if antes is not None:
            self.devolver(antes.id)
        self.casas[l.id] = {"hijo": h.get("id"), "nombre": h.get("nombre", ""), "genero": h.get("genero", "h"), "desde": p.dia, "visita": p.dia,
                            "enfado": 0, "paces": -1, "muebles": muebles}
        pers = self._pareja()
        nombre = p.nombre_lugar(l)
        if pers:
            partes = [self._frase("frases_casa_regalada_dos", h, casa=nombre, pareja=pers["nombre"])]
            p.sumar_afinidad(pers["id"], AJ.entero("pareja_afinidad"))
        else:
            partes = [self._frase("frases_casa_regalada", h, casa=nombre)]
        if antes is not None:
            partes.append(self._frase("frases_casa_mudanza", h, antes=p.nombre_lugar(antes), casa=nombre))
        vida = h.get("vida")
        if isinstance(vida, dict) and vida.get("problema") in AJ.lista("problemas_casa"):
            vida["problema"] = ""
            partes.append(self._frase("frases_casa_problema", h))
        self._carino(h, AJ("regalo_carino"))
        p.cambiar_animo(AJ("regalo_animo"))
        j.stats["casas_hijos"] = j.stats.get("casas_hijos", 0) + 1
        return " ".join(partes)

    def _carino(self, h, n):
        h["carino"] = max(0.0, min(100.0, F._n(h.get("carino"), 50) + n))
        h["ultimo"] = self.p.dia

    def devolver(self, lid):
        """La casa vuelve a ser tuya, con lo que tenía dentro."""
        f = self.casas.pop(lid, None)
        if f is None:
            return
        if lid not in self.j.propiedades:
            self.j.propiedades.append(lid)
        if f.get("muebles"):
            self.j.muebles[lid] = list(f["muebles"])

    # ------------------------------------------------------------------ cuando la historia pasa a otra persona
    def heredar(self, ident):
        """Sigues la historia como ese hijo: su casa es la tuya."""
        for lid in [k for k, f in self.casas.items() if f.get("hijo") and str(f["hijo"]) == str(ident)]:
            self.devolver(lid)

    def pasa_a_pariente(self, h, que):
        """Deja de ser hijo tuyo y pasa a ser tu hermano o lo que sea (`que`): sigue en su casa. Devuelve su lugar, o vacío."""
        l = self.casa_de(h)
        if l is None:
            return ""
        self.casas[l.id].update(hijo=0, que=que)
        return l.id

    def pasa_a_vida(self, h, jugador):
        """Ese hijo es ahora otro de tus protagonistas (`jugador`, lo que guarda su vida): vive en la casa que le diste."""
        l = self.casa_de(h)
        if l is None:
            return ""
        f = self.casas.pop(l.id)
        jugador["propiedades"] = [l.id]
        if f.get("muebles"):
            jugador.setdefault("muebles", {})[l.id] = list(f["muebles"])
        mapa = self.p.mapas.get(l.mapa) or self.p.mundo
        jugador["x"], jugador["y"] = mapa.punto_libre(l.x, l.y)
        jugador["mapa"] = mapa.id
        return tr("Vive en {casa}, la casa que le diste.").format(casa=self.p.nombre_lugar(l))

    # ------------------------------------------------------------------ cada día
    def _al_dia(self, dia=None):
        for lid in [k for k in self.casas if k in self.j.propiedades]:       # la has recuperado por otro camino (un truco): manda lo tuyo
            del self.casas[lid]
        if not self.vigente():
            return
        for lid, f in list(self.casas.items()):
            l = self.p.lug(lid)
            h = self.hijo(f)
            if l is not None and h is not None and not self.p.fp_retenido("hijo", h.get("id")):
                self._dia_de(l, f, h)

    def _dia_de(self, l, f, h):
        p = self.p
        if not self._enfadado(h):
            f["enfado"] = 0
            cada = AJ.entero("echa_dias")
            sin_ir = p.dia - int(f.get("visita", p.dia))
            if cada and sin_ir > 0 and sin_ir % cada == 0:
                p.sis.avisos.sonar_y_decir("movil", self._frase("frases_casa_echa", h))
            return
        if not f.get("enfado"):
            f["enfado"] = p.dia
            p.sis.avisos.sonar_y_decir("notificacion", self._frase("frases_casa_enfado", h))
            return
        limite = AJ.entero("enfado_dias")
        if self.modo_enfado() != "normal" or not limite:
            return
        quedan = int(f["enfado"]) + limite - p.dia
        if quedan <= 0:
            self.devolver(l.id)
            p.sis.avisos.sonar_y_decir("llaves_local", self._frase("frases_casa_se_va", h, casa=p.nombre_lugar(l)))
        elif quedan == AJ.entero("enfado_aviso"):
            p.sis.avisos.sonar_y_decir("notificacion", self._frase("frases_casa_aviso", h, dias=quedan, casa=p.nombre_lugar(l)))

    # ------------------------------------------------------------------ en su puerta
    def menu_puerta(self, l, menu_lugar):
        """El menú de una casa que es de un hijo. True si lo es (menus_lugar._casa)."""
        app = self.p.app
        desc = Opcion(tr("Descripción"), lambda: app.decir(l.desc, True), ayuda=tr("Dice cómo es este sitio."))
        f = self.ficha(l)
        if f is None:
            otra = None if self.p.en_servidor else self.dueno_otro(l)
            if otra is None:
                return False
            menu_lugar(self.p, l, [Opcion(tr("Aquí vive {n}, de la familia de otro de tus protagonistas. No está en venta.").format(n=otra.get("nombre") or tr("alguien")),
                                          ayuda=tr("Para visitarle, cambia de vida desde el móvil, en Protagonistas.")), desc])
            return True

        def ops():
            h = self.hijo(f)
            if h is None:
                return [Opcion(tr("Aquí vive {n}, {que}. No está en venta.").format(n=f.get("nombre") or tr("alguien"), que=f.get("que") or tr("de tu familia")),
                               ayuda=tr("La casa es suya.")), desc]
            lista = [Opcion(F.huecos(tr("Esta casa es de {n}, tu {h:hijo|hija}. No está en venta"), h),
                            ayuda=F.huecos(tr("Se la diste tú, y es suya: no puedes venderla ni alquilarla. Si le das otra desde su menú, en Tu familia, esta vuelve a ser tuya."), h))]
            return lista + (self._visitas(l, f, h, lambda: m.refrescar(False)) if self.vigente() else []) + [desc]
        m = menu_lugar(self.p, l, ops)
        return True

    def _visitas(self, l, f, h, refrescar):
        if self._enfadado(h):
            hoy = f.get("paces") == self.p.dia
            return [Opcion(tr("Llamar al telefonillo para hacer las paces") + (tr(": hoy ya habéis hablado") if hoy else ""), lambda: self.paces(l, f, h, refrescar),
                           ayuda=F.huecos(tr("{n} está enfadad{o} contigo y no te abre. Una vez al día, por el telefonillo, le dices lo que tengas que decirle. "
                                             "También cuentan los consejos y la ayuda que le das desde Tu familia."), h))]
        ayuda = F.huecos(tr("Llamas al timbre y pasas un rato en su casa. Después puedes hablar con {el}, aconsejarl{lo} o ayudarl{lo} con lo que le preocupa. La primera visita de cada día os acerca."), h)
        ops = [Opcion(tr("Visitar a {n}").format(n=self._nombre(h)), lambda: self.visitar(l, f, h), callado=True, ayuda=ayuda)]
        pers = self._pareja()
        if pers:
            ops.append(Opcion(tr("Visitar a {n} con {pareja}").format(n=self._nombre(h), pareja=pers["nombre"]), lambda: self.visitar(l, f, h, pers), callado=True, ayuda=ayuda))
        return ops

    def visitar(self, l, f, h, pers=None):
        """Llamar a su puerta: la escena y, al acabar, su menú."""
        p = self.p
        desde, hasta = AJ.entero("visita_desde"), AJ.entero("visita_hasta")
        hora = int(p.reloj // 60) % 24
        if p.fp_retenido("hijo", h.get("id")):
            p.app.decir(p.fp_retenido_txt(), True)
            return None
        if self.j.estrellas and not nucleo_estado.miembro(p, "hogar:hijo:" + str(h["id"])):
            p.app.son("error")
            p.app.decir(F.huecos(tr("Te busca la policía: no la lleves hasta la puerta de {n}."), h), True)
            return None
        if not desde <= hora < hasta:
            p.son("timbre", cat="interfaz")
            p.app.decir(self._frase("frases_casa_no_horas", h, desde=desde, hasta=hasta), True)
            return None
        e = Ceremonia(p, tr("En casa de {n}").format(n=self._nombre(h)), al_acabar=lambda: menus_familia.menu_hijo(p, h, l))
        e.paso(0.3, tr("el timbre"), lambda: e.son("timbre"))

        def abre():
            e.son("puerta_entrar")
            e.decir(self._frase("frases_casa_abre_dos" if pers else "frases_casa_abre", h, pareja=pers["nombre"] if pers else ""))
            self._visitado(f, h, pers)
        e.paso(1.5, tr("te abre"), abre)
        e.paso(2.0, tr("dentro"), lambda: e.decir(self._frase("frases_casa_dentro", h)))
        p.app.abrir(e)
        return e

    def _visitado(self, f, h, pers=None):
        """Lo que deja la visita, una vez al día."""
        p = self.p
        hoy = h.setdefault("hoy", {})
        if hoy.get("en_su_casa") == p.dia:
            return
        hoy["en_su_casa"] = f["visita"] = p.dia
        self._carino(h, AJ("visita_carino"))
        p.cambiar_animo(AJ("visita_animo"))
        if pers:
            p.sumar_afinidad(pers["id"], AJ.entero("visita_pareja_afinidad"))
        p.pasar_horas(AJ("visita_minutos") / 60.0)

    def paces(self, l, f, h, refrescar=None):
        """Hablar por el telefonillo con quien no te abre. Devuelve si habéis hecho las paces."""
        p = self.p
        if f.get("paces") == p.dia:
            p.app.decir(self._frase("frases_casa_no_abre", h), True)
            return False
        f["paces"] = p.dia
        self._carino(h, AJ("paces_carino"))
        hechas = not self._enfadado(h)
        if hechas:
            f["enfado"] = 0
        p.son("puerta_entrar" if hechas else "timbre", cat="interfaz")
        p.app.decir(self._frase("frases_casa_paces_hechas" if hechas else "frases_casa_paces", h), True)
        if refrescar:
            refrescar()
        return hechas

    # ------------------------------------------------------------------ en su menú y en las casas en venta
    def donde_vive(self, h):
        """«vive en {casa}», para su ficha; vacío si no le has dado casa."""
        l = self.casa_de(h)
        return tr("vive en {casa}").format(casa=self.p.nombre_lugar(l)) if l is not None else ""

    def opciones_hijo(self, h, l=None, refrescar=None):
        """En el menú de un hijo (menus_familia.menu_hijo): ir a su casa y darle una."""
        p = self.p
        if not self.vigente() or not p.fam_es_adulto(h):
            return []
        ops = []
        casa = self.casa_de(h)
        if casa is not None and (l is None or l.id != casa.id):
            ops.append(Opcion(tr("Ir a su casa, {casa}: Intro la marca en el GPS").format(casa=p.nombre_lugar(casa)), lambda: menus_familia._gps(p, casa),
                              ayuda=tr("En su puerta se le visita.")))
        if self.modo() == "no" or not self._puede_tener(h):
            return ops
        if not self._mayor(h):
            return ops + [Opcion(F.huecos(tr("Darle una casa: cuando cumpla {anios} años"), h, anios=AJ.entero("edad_min")),
                                 ayuda=tr("Entonces podréis regalarle una de tus casas o comprarle una. En Opciones se puede cambiar para no esperar."))]
        ops.append(Opcion((tr("Darle otra casa a {n}") if casa is not None else tr("Darle una casa a {n}")).format(n=self._nombre(h)), lambda: self.menu_dar(h, refrescar),
                          ayuda=F.huecos(tr("Le regalas una de las tuyas o le compras una, y se va a vivir allí. Será suya: no podrás venderla ni alquilarla. "
                                            "Si ya le habías dado una, vuelve a ser tuya."), h)))
        return ops

    def menu_dar(self, h, refrescar=None):
        """Las casas que se le pueden dar: las tuyas y las que están en venta."""
        p, app = self.p, self.p.app
        no = self.motivo(h)
        if no:
            app.son("error")
            app.decir(no, True)
            return

        def ops():
            lista = [Opcion(tr("Regalarle {casa}, que es tuya").format(casa=p.nombre_lugar(l)), lambda l=l: self._preguntar_regalo(h, l, hecho), ayuda=l.desc) for l in self.tuyas()]
            for l in self.en_venta():
                n, cual = self._precio(l)
                p.sis.mercado_precios.visto(cual, n)
                lista.append(Opcion(tr("Comprarle {casa}, por {euros}").format(casa=p.nombre_lugar(l), euros=euros(n)), lambda l=l: self._preguntar_compra(h, l, hecho), ayuda=l.desc))
            return lista + [Opcion(tr("Volver"), lambda: app.cerrar(m))]

        def hecho():
            app.cerrar(m)
            if refrescar:
                refrescar()
        m = Menu(app, tr("Una casa para {n}. Tienes {euros}").format(n=self._nombre(h), euros=euros(self.j.dinero)), ops,
                 intro=tr("Primero, las tuyas; después, las que están en venta. F1 dice cómo es cada una"))
        app.abrir(m)

    def _preguntar_regalo(self, h, l, hecho):
        app = self.p.app
        no = self.motivo(h) or self.motivo_regalo(l)
        if no:
            app.son("error")
            app.decir(no, True)
            return
        otra = self._destino(l)
        aviso = tr("Será suya de verdad: no podrás venderla, alquilarla ni usarla.")
        if otra is not None:
            aviso += " " + tr("Tus cosas se van a {otra}; los muebles se quedan.").format(otra=self.p.nombre_lugar(otra))
        self._confirmar(tr("¿Le regalas {casa} a {n}?").format(casa=self.p.nombre_lugar(l), n=self._nombre(h)), aviso, tr("Sí, regalársela"), lambda: self.regalar(h, l), hecho)

    def _preguntar_compra(self, h, l, hecho):
        no = self.motivo(h)
        if no:
            self.p.app.son("error")
            self.p.app.decir(no, True)
            return
        self._confirmar(tr("¿Le compras {casa} a {n} por {euros}?").format(casa=self.p.nombre_lugar(l), n=self._nombre(h), euros=euros(self._precio(l)[0])),
                        tr("La pagas tú, y será suya de verdad: no podrás venderla ni alquilarla."), tr("Sí, comprársela"), lambda: self.comprar(h, l), hecho)

    def _confirmar(self, titulo, aviso, texto_si, dar, hecho):
        app = self.p.app

        def si():
            app.cerrar(m)
            t = dar()
            if t is None:                                        # no llega el dinero o ha cambiado el precio: ya se ha dicho
                return
            hecho()
            app.son("ceder_llaves")
            app.decir(t, True)
        m = Menu(app, titulo, [Opcion(tr("No, por ahora no"), lambda: app.cerrar(m), ayuda=aviso), Opcion(texto_si, si, callado=True, ayuda=aviso)], intro=aviso.rstrip("."))
        app.abrir(m)

    def opciones_compra(self, l, cerrar):
        """En la puerta de una casa en venta: comprarla para uno de tus hijos mayores."""
        if not self.se_compra(l):
            return []
        return [Opcion(F.huecos(tr("Comprarla para {n}, tu {h:hijo|hija}"), h), lambda h=h: self._preguntar_compra(h, l, cerrar),
                       ayuda=F.huecos(tr("La pagas tú y será suya: se va a vivir allí y le visitas en esta puerta."), h)) for h in self.candidatos()]
