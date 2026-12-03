"""Ceder un negocio y devolverlo a como estaba (issue 74, versión 1.8.2). Opcional: con la opción «Poder ceder tus
negocios» en no, no aparece.

Renuncias a un negocio tuyo sin desmantelarlo: el encargado y los empleados siguen en sus puestos, lo que da el local
sigue igual y las mejoras que hiciste se quedan. Tú dejas de ser el dueño: dejas de cobrar lo que da y Hacienda deja de
cobrarte impuestos por él (los impuestos salen de lo que dan tus negocios, y este ya no te da nada). Vuelves a entrar como
un cliente más. A cambio:

- el barrio está orgulloso de ti (prestigio), las bandas te respetan más (fama en la calle) y la gente lo recuerda: lo
  cuentan el informativo y la red social (sucesos_vida de vida_protagonista.json) y, cuando vuelves al local, su gente;
- y, si lo llevaste el tiempo suficiente, una recompensa por la marca que dejaste: según los días que fue tuyo, su fama
  y lo que daba. Con un tope, para que comprar y ceder no sea un negocio.

Lo que tengas en marcha en ese negocio no lo impide (issue 76, 1.8.3): un encargo, un pedido o una defensa de ese negocio
que estés haciendo, la extorsión de una banda a ese negocio, la defensa o la oferta pendientes de un local tomado, los
coches a medio restaurar o esperando en tu taller, la promoción de tu discoteca o tu oferta de venta en un servidor. Antes
de confirmar se dice qué se cancela, y al ceder se cancela al momento y limpio (la misión se cierra sin contar como fallo,
sin GPS ni pasos colgados; los coches ya restaurados te los quedas en la puerta). Lo que es tuyo y no del negocio no se
cancela: una inspección pendiente sigue siendo tuya. Una misión que no es de ese negocio sí lo impide (si la reintentaras,
el negocio volvería a ser tuyo).

A quién vuelve depende de qué es:
- un negocio comprado (también una discoteca o un taller): queda en manos de su gente, como cooperativa del barrio, y la
  asociación de comerciantes te paga la recompensa. Lo de la caja te lo llevas; lo del sótano de la discoteca vuelve a tu
  almacén o a tu taller si los tienes, y si no se queda allí. No se puede con la hipoteca sin pagar.
- un local tomado (issue 55): vuelve a su dueño de antes, mejor que lo dejó; se acaban el rencor y las represalias. Paga
  menos que la asociación, y te devuelve lo que valen los coches de la exposición o el género, en parte.
- un negocio del crimen (imperio.py): se lo queda la banda de antes, con lo que haya dentro (coches de la nave, cajas,
  armas y material) y su calor: la policía deja de vigilarte por él, pero los antecedentes no se borran. La banda paga
  en efectivo y sin factura, así que lo que te da es dinero negro si el blanqueo pesa en tu partida. No se puede mientras
  esté precintado.

En un servidor en línea los negocios los lleva el servidor (servidor/nucleo.py, _m_prop_ceder): el negocio vuelve a estar
en venta para cualquiera, sin dinero, y el servidor dice cuánto tiempo fue tuyo y si lo pagaste allí; con eso se calcula
el prestigio y la fama (sin trampas: lo que no se pagó en el servidor no da nada). Los números y las frases están en los
datos (mejoras_foro.json: ceder_negocio).
"""
from .i18n import tr

from .ajustes import Ajustes

AJ = Ajustes("ceder_negocio", {
    # la marca que dejaste: de 0 a 100, con estos pesos
    "dias_minimos": 14, "dias_marca": 120, "peso_dias": 35, "peso_fama": 40, "peso_ingresos": 25, "ingresos_ref": 1500,
    # la recompensa en euros: tantos días de lo que daba, por la marca, con un tope sobre lo que vale
    "dias_recompensa": 20, "tope_pct": 40, "factor_comprado": 100, "factor_tomado": 50, "factor_crimen": 80, "existencias_pct": 50,
    "valor_arma": 250,
    # lo que gana tu nombre
    "prestigio_base": 3, "prestigio_marca": 12, "prestigio_tomado": 4, "prestigio_crimen": 1, "fama_base": 4, "fama_marca": 16, "animo": 10,
    # en un servidor en línea: horas de verdad que tiene que haber sido tuyo, horas para la marca entera, y lo que da
    "servidor_horas_min": 24, "servidor_horas_marca": 240, "servidor_prestigio": 10, "servidor_fama": 12,
}, {
    "bandas_crimen": ["exportacion=Los Tiburones", "contrabando=Los Tiburones", "taller_armas=Los Calaveras"],
    "gente_negocio": [tr("su encargado y sus empleados")],
    "frases_comprado": [tr("Firmas los papeles en la trastienda. {local} queda en manos de {gente}, como cooperativa del barrio: nadie pierde su puesto y todo sigue como lo dejaste. Desde hoy entras como un cliente más.")],
    "frases_tomado": [tr("Le devuelves {local} a {dueno}, tal como está: con su gente, sus mejoras y la caja en orden. {dueno} no se lo esperaba. Desde hoy entras como un cliente más.")],
    "frases_crimen": [tr("Le pasas {local} a {banda} con todo lo que hay dentro. No se habla de papeles: un apretón de manos y las llaves. Desde hoy ese negocio no es asunto tuyo.")],
    "frases_recompensa": [tr("La asociación de comerciantes te entrega {euros} euros por la marca que dejaste: {marca}.")],
    "frases_recompensa_tomado": [tr("{dueno} te da {euros} euros por cómo le devuelves el negocio: {marca}.")],
    "frases_recompensa_crimen": [tr("{banda} te paga {euros} euros en efectivo, sin factura: por la marca que dejaste, {marca}, y por lo que había dentro.")],
    "frases_sin_recompensa": [tr("No ha sido tuyo el tiempo suficiente para dejar marca: {dias} días de {minimo}. Te quedan el agradecimiento del barrio y tu nombre.")],
    "frases_barrio": [tr("En el barrio se habla bien de ti: quien suelta un negocio que va bien, sin desmantelarlo, no es como los demás.")],
    "frases_bandas": [tr("En la calle también se comenta: quien suelta un negocio así no necesita nada de nadie. Las bandas toman nota.")],
    "frases_recuerdo": [tr("{gente} te reconoce al entrar: «Esto sigue en pie gracias a ti.»"), tr("En {local} te saludan como a uno de la casa: aún se acuerdan de cuando era tuyo.")],
    "frases_servidor": [tr("{local} vuelve a estar en venta para cualquiera. Su gente sigue en sus puestos, y en el barrio se acuerdan de quién lo levantó.")],
    "frases_servidor_sin": [tr("{local} vuelve a estar en venta, pero no deja marca: al servidor no le consta que lo pagaras aquí, o no ha sido tuyo el tiempo suficiente.")],
    "frases_tareas": [tr("Lo que tienes en marcha en {local} se cancela al momento si lo cedes: {lista}.")],
    "frases_cancelado": [tr("Al cederlo se cancela lo que tenías en marcha allí: {lista}.")],
    "marcas": [tr("una marca modesta"), tr("una marca conocida"), tr("una marca querida en el barrio"), tr("una marca que ya es de la ciudad")],
}, cero=("prestigio_tomado", "prestigio_crimen", "fama_base", "existencias_pct", "factor_tomado", "factor_crimen", "animo", "prestigio_base"))


def _n(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float(serie)


def activo(p):
    return bool(p.cfg["ceder_negocios"])


def marca_txt(marca):
    lista = AJ.lista("marcas") or [""]
    k = min(len(lista) - 1, int(max(0.0, min(99.9, marca)) / 100.0 * len(lista)))
    return lista[k]


def banda_crimen(p, tipo):
    for x in AJ.lista("bandas_crimen"):
        k, _, v = str(x).partition("=")
        if k.strip() == tipo and v.strip():
            return v.strip()
    return tr("la banda de antes")


class Ceder:
    """Mixin de Partida."""

    def ced(self):
        d = self.j.cesiones
        if not isinstance(d, dict):
            d = self.j.cesiones = {}
        d.setdefault("adquirido", {})       # {lugar: día desde el que lo cuenta}: los comprados y los del crimen
        d.setdefault("cedidos", {})         # {lugar: {"dia", "marca", "a", "tipo"}}
        d.setdefault("saludo", {})          # {lugar: día en que su gente te saludó por última vez}
        return d

    def ced_tipo(self, l):
        """«comprado», «tomado», «crimen» o «servidor» si es un negocio tuyo que se puede ceder; None si no."""
        if l is None:
            return None
        if self.en_servidor:
            return "servidor" if l.id in self.j.propiedades and l.tipo == "negocio" else None
        if l.id in self.j.propiedades and l.tipo == "negocio":
            return "comprado"
        from . import locales
        if locales.es_tomado(self, l):
            return "tomado"
        if self.imp_tuyo(l):
            return "crimen"
        return None

    def ced_registrar(self):
        """Apunta desde qué día es tuyo cada negocio comprado o del crimen. Uno que ya tenías al llegar a esta versión
        cuenta desde hoy: no se sabe desde cuándo era tuyo."""
        if self.en_servidor:
            return
        d = self.ced()["adquirido"]
        mios = [lid for lid in self.j.propiedades if (self.lug(lid) is not None and self.lug(lid).tipo == "negocio")] + list(self.imp()["locales"])
        for lid in mios:
            d.setdefault(lid, self.dia)
        for lid in [k for k in d if k not in mios]:
            del d[lid]

    # ------------------------------------------------------------------ lo que vale tu marca
    def ced_dias(self, l, tipo):
        if tipo == "tomado":
            from . import locales
            return max(0, self.dia - int(_n((locales.estado(self, l) or {}).get("dia"), self.dia)))
        self.ced_registrar()
        return max(0, self.dia - int(_n(self.ced()["adquirido"].get(l.id), self.dia)))

    def ced_fama(self, l, tipo):
        """Lo bien que va el negocio, de 0 a 100: su nombre entre la clientela, la fama de la discoteca o la del taller."""
        if tipo == "comprado":
            valores = []
            if l.id in self.j.empresa:
                valores.append(_n(self.hon_emp(l).get("rep"), 50))
            if self.es_discoteca(l) and l.id in self.imp()["disco"]:
                valores.append(_n(self.disco(l).get("fama"), 50))
            mio = self.tal()["mios"].get(l.id) if hasattr(self, "tal") else None
            if isinstance(mio, dict) and "fama" in mio:
                valores.append(_n(mio.get("fama"), 50))
            return max(valores) if valores else 50.0
        if tipo == "tomado":
            from . import locales
            e = locales.estado(self, l) or {}
            if e.get("modo") == "tributo":
                return 40.0
            return min(100.0, 40.0 + 15.0 * (int(_n(e.get("nivel"), 1)) - 1) + (10.0 if e.get("encargado") else 0.0) + 3.0 * int(_n(e.get("emp"), 0)))
        if tipo == "crimen":
            calor = {"exportacion": self.exp()["calor"], "contrabando": self.con()["calor"], "taller_armas": self.arm()["calor"]}.get(l.tipo, 0.0)
            return max(10.0, min(100.0, 60.0 + _n(self.j.reputacion) / 5.0 - _n(calor) * 2.0))
        return 50.0

    def ced_ingresos(self, l, tipo):
        if tipo == "comprado":
            return int(self.ingreso_negocio(l))
        if tipo == "tomado":
            from . import locales
            return int(locales.ingreso(self, l))
        return int(_n(l.get("ingresos"), 0) or _n(l.get("precio"), 0) / 40.0)

    def ced_existencias(self, l, tipo):
        """Lo que se queda dentro y se paga en parte: (euros, texto). Los coches de la exposición (de un local tomado o de
        un concesionario comprado) y los coches a medio restaurar de tu taller (issue 76)."""
        if tipo in ("tomado", "comprado"):
            from . import locales
            e = locales.estado(self, l) or {}
            euros, partes = 0, []
            coches = e.get("coches") or []
            if coches:
                euros += sum(int(_n(c.get("coste"), 0)) for c in coches)
                partes.append(tr("los {n} coches de la exposición").format(n=len(coches)))
            medias = self._ced_restauraciones(l)[1]
            if medias:
                from . import menus_taller
                euros += sum(menus_taller.precio_chatarra(self.modelos.get(r.get("modelo")) or {"valor": 1000}) for r in medias)
                partes.append(tr("los {n} coches a medio restaurar").format(n=len(medias)) if len(medias) != 1 else tr("el coche a medio restaurar"))
            return euros, tr(" y ").join(partes)
        if tipo == "crimen" and not [x for x in self.imp_tuyos(l.tipo) if x.id != l.id]:      # el último de su clase se lleva lo que hay
            if l.tipo == "exportacion" and self.exp()["coches"]:
                return int(self.exp_valor_carga()), tr("los {n} coches de la nave").format(n=len(self.exp()["coches"]))
            if l.tipo == "contrabando" and int(self.con()["cajas"]):
                c = self.con()
                return int(int(c["cajas"]) * _n(c.get("valor"), 0)), tr("las {n} cajas del almacén").format(n=int(c["cajas"]))
            if l.tipo == "taller_armas" and (int(self.arm()["armas"]) or int(self.arm()["material"])):
                a = self.arm()
                return int(int(a["armas"]) * AJ("valor_arma")), tr("{n} armas y el material del taller").format(n=int(a["armas"]))
        return 0, ""

    def ced_destino(self, l, tipo):
        if tipo == "tomado":
            from . import locales
            return (locales.estado(self, l) or {}).get("dueno") or tr("su dueño")
        if tipo == "crimen":
            return banda_crimen(self, l.tipo)
        return AJ.frase("gente_negocio")

    def ced_motivo(self, l, tipo=None):
        """Por qué no se puede ceder ahora, o cadena vacía."""
        tipo = tipo or self.ced_tipo(l)
        if not activo(self):
            return tr("Ceder negocios está desactivado. Se activa en Opciones, Vida, reputación y consecuencias.")
        if tipo is None:
            return tr("Esto no es un negocio tuyo.")
        if self.mision and not self.ced_mision_ligada(l, tipo):
            return tr("Ahora estás con «{titulo}», que no es de este negocio: termínala o abandónala antes. Si la reintentaras, el negocio volvería a ser tuyo.").format(
                titulo=((self.mision.get("def") or {}).get("titulo") or tr("una misión")))
        if tipo == "servidor":
            if not ((getattr(self, "sv", None) or {}).get("info") or {}).get("ceder"):
                return tr("Este servidor es de una versión anterior y no sabe ceder negocios. Puedes venderlo al mercado.")
            return ""
        if tipo == "comprado" and any(c.get("tipo") == "hipoteca" and c.get("lugar") == l.id for c in self.j.creditos):
            return tr("Antes tienes que terminar de pagar su hipoteca: hasta entonces es del banco tanto como tuyo.")
        if tipo == "crimen" and self.imp_precintado(l):
            return tr("La policía lo tiene precintado: hasta que lo abran no se puede traspasar.")
        if tipo in ("comprado", "tomado") and self._ced_taller(l) and self.tal_precintado(l):
            return tr("La policía tiene precintado tu taller: hasta que lo abran, dentro de {n} días, no se puede traspasar.").format(n=self.tal_precintado(l))
        if tipo == "tomado":
            from . import locales
            if sum(((locales.estado(self, l) or {}).get("alijo") or {}).values()):
                return tr("Antes saca la mercancía que escondiste en la trastienda.")
        return ""

    # ------------------------------------------------------------------ lo que tienes en marcha allí (issue 76)
    def ced_mision_ligada(self, l, tipo=None):
        """¿La misión en curso es de este negocio? Un encargo, un pedido, una entrega o una defensa que empezó en él (o,
        en un negocio del crimen, uno de su clase si es el último que tienes). Las de la historia nunca lo son."""
        ms = self.mision
        if not ms or l is None:
            return False
        m = ms.get("def") or {}
        if not m.get("repetible"):
            return False
        if m.get("lugar") == l.id:
            return True
        tipo = tipo or self.ced_tipo(l)
        return bool(tipo == "crimen" and m.get("imperio") == l.tipo and not [x for x in self.imp_tuyos(l.tipo) if x.id != l.id])

    def _ced_taller(self, l):
        """¿Es un taller que llevas tú (talleres.py)?"""
        if not hasattr(self, "tal") or l is None:
            return False
        from . import talleres
        return talleres.es_mio(self, l) or isinstance(self.tal()["mios"].get(l.id), dict)

    def _ced_restauraciones(self, l):
        """Los coches de tu taller en restauración: (restaurados, a medias)."""
        if not self._ced_taller(l):
            return [], []
        e = self.tal()["mios"].get(l.id)
        rs = [r for r in ((e or {}).get("restauraciones") or []) if isinstance(r, dict)]
        return [r for r in rs if not r.get("fases")], [r for r in rs if r.get("fases")]

    def ced_tareas(self, l, tipo=None):
        """Lo que tienes en marcha en este negocio y se cancela al cederlo: [(texto, función que lo cancela o None si se
        cancela solo al dejar de ser tuyo)]."""
        tipo = tipo or self.ced_tipo(l)
        out = []
        if l is None or tipo is None:
            return out
        if self.ced_mision_ligada(l, tipo):
            titulo = (self.mision.get("def") or {}).get("titulo") or tr("la misión")
            out.append((tr("«{titulo}», que estás haciendo ahora").format(titulo=titulo), self._ced_cancelar_mision))
        if tipo == "servidor":
            if hasattr(self, "sv_oferta") and self.sv_oferta(l):
                out.append((tr("tu oferta de venta a otros jugadores por {euros} euros").format(euros=self.sv_oferta(l)), None))
            return out
        h = self.hon() if hasattr(self, "hon") else {}
        for a in [a for a in (h.get("asuntos") or []) if isinstance(a, dict) and a.get("tipo") == "extorsion" and a.get("lugar") == l.id]:
            out.append((tr("lo que te pide {banda} por «proteger» el negocio").format(banda=a.get("banda") or tr("la banda")),
                        lambda a=a: a in h["asuntos"] and h["asuntos"].remove(a)))
        if isinstance(h.get("extorsion"), dict) and int(_n(h["extorsion"].get("quedan"), 0)) > 0 and tipo == "comprado" and \
                not [x for x in self.negocios_tuyos() if x.id != l.id]:
            out.append((tr("los pagos a {banda}: era tu último negocio").format(banda=h["extorsion"].get("banda") or tr("la banda")),
                        lambda: h.pop("extorsion", None)))
        if tipo == "tomado":
            from . import locales
            e = locales.estado(self, l) or {}
            if e.get("amenaza"):
                banda = e["amenaza"].get("banda") if isinstance(e["amenaza"], dict) else ""
                out.append((tr("la defensa del local contra {banda}").format(banda=banda or tr("la banda")), None))
            if e.get("oferta"):
                out.append((tr("la oferta de {dueno} para recuperarlo").format(dueno=e.get("dueno") or tr("su dueño")), None))
        if tipo == "comprado" and self.es_discoteca(l) and l.id in self.imp()["disco"] and int(_n(self.disco(l).get("promo_hasta"), -1)) >= self.dia:
            out.append((tr("la promoción que pagaste para la discoteca"), None))
        listos, medias = self._ced_restauraciones(l)
        if listos:
            out.append((tr("los coches ya restaurados: te los quedas, aparcados en la puerta") if len(listos) != 1
                        else tr("el coche ya restaurado: te lo quedas, aparcado en la puerta"), lambda: self._ced_sacar_restaurados(l)))
        if medias:
            out.append((tr("las restauraciones a medias: los coches se quedan en el taller y te pagan parte de lo que costaron"), None))
        if self._ced_taller(l):
            cola = (self.tal()["mios"].get(l.id) or {}).get("cola") or []
            if cola:
                out.append((tr("los {n} coches remolcados que esperan: los arregla su gente").format(n=len(cola)) if len(cola) != 1
                            else tr("el coche remolcado que espera: lo arregla su gente"), None))
        t = self.trabajo or {}
        if t.get("lugar") is l and t.get("tipo") == "grua":
            out.append((tr("cobrar como dueño el remolque que llevas: se cobra como en cualquier taller"), None))
        return out

    def ced_tareas_txt(self, l, tipo=None):
        return ", ".join(t for t, _ in self.ced_tareas(l, tipo))

    def _ced_cancelar_mision(self):
        """La misión del negocio se cierra al momento, sin contar como fallo: sin GPS, enemigos, vehículos ni pasos colgados."""
        if not self.mision:
            return
        self._limpiar_mision()
        self.sv_mision_fin(False)

    def _ced_sacar_restaurados(self, l):
        from . import menus_taller
        for r in self._ced_restauraciones(l)[0]:
            menus_taller.quedar_restaurado(self, l, r)

    def ced_calculo(self, l, tipo=None):
        tipo = tipo or self.ced_tipo(l)
        dias = self.ced_dias(l, tipo)
        fama = self.ced_fama(l, tipo)
        ingresos = self.ced_ingresos(l, tipo)
        marca = (min(1.0, dias / max(1.0, AJ("dias_marca"))) * AJ("peso_dias") + fama / 100.0 * AJ("peso_fama")
                 + min(1.0, ingresos / max(1.0, AJ("ingresos_ref"))) * AJ("peso_ingresos"))
        marca = max(0.0, min(100.0, marca * 100.0 / max(1.0, AJ("peso_dias") + AJ("peso_fama") + AJ("peso_ingresos"))))
        basta = dias >= AJ("dias_minimos")
        factor = AJ({"comprado": "factor_comprado", "tomado": "factor_tomado", "crimen": "factor_crimen"}.get(tipo, "factor_comprado")) / 100.0
        euros = int(ingresos * AJ("dias_recompensa") * marca / 100.0 * factor) if basta else 0
        euros = min(euros, int(_n(l.get("precio"), 0) * AJ("tope_pct") / 100.0)) if _n(l.get("precio"), 0) > 0 else euros
        exist, exist_txt = self.ced_existencias(l, tipo)
        exist = int(exist * AJ("existencias_pct") / 100.0)
        prestigio = AJ("prestigio_base") + (marca / 100.0 * AJ("prestigio_marca") if basta else 0.0)
        if tipo == "tomado":
            prestigio += AJ("prestigio_tomado")
        if tipo == "crimen":
            prestigio = AJ("prestigio_crimen")                   # los vecinos no saben qué era: solo que se fue
        fama_calle = AJ("fama_base") + (marca / 100.0 * AJ("fama_marca") if basta else 0.0)
        return {"tipo": tipo, "dias": dias, "fama": fama, "ingresos": ingresos, "marca": marca, "basta": basta, "euros": max(0, euros),
                "existencias": exist, "existencias_txt": exist_txt, "prestigio": round(prestigio, 1), "fama_calle": round(fama_calle, 1),
                "destino": self.ced_destino(l, tipo), "negro": tipo == "crimen" and self.blanqueo_activo()}

    def ced_resumen(self, l):
        """Lo que se dice antes de confirmar: qué pierdes, a quién va y qué ganas."""
        c = self.ced_calculo(l)
        tipo = c["tipo"]
        partes = [tr("Ceder {local}: pasa a {destino} tal como está, con su gente, sus mejoras y lo que da.").format(local=l.nombre, destino=c["destino"])]
        lista = self.ced_tareas_txt(l, tipo)
        if lista:
            partes.append(AJ.frase("frases_tareas", local=l.nombre, lista=lista))
        if tipo != "servidor" and hasattr(self, "hon") and any(isinstance(a, dict) and a.get("tipo") == "inspeccion" and a.get("lugar") == l.id
                                                              for a in self.hon().get("asuntos") or []):
            partes.append(tr("La inspección pendiente no se cancela: la sanción es tuya, no del negocio."))
        if tipo == "servidor":
            partes.append(tr("Vuelve a estar en venta para cualquiera, sin dinero para ti. El servidor dirá cuánto tiempo fue tuyo: de eso salen el prestigio y la fama."))
            return " ".join(partes)
        partes.append(tr("Dejas de cobrar sus {euros} euros al día y de pagar impuestos por él.").format(euros=c["ingresos"]))
        if c["basta"]:
            partes.append(tr("Ha sido tuyo {dias} días y deja {marca}: te darían unos {euros} euros.").format(dias=c["dias"], marca=marca_txt(c["marca"]), euros=c["euros"]))
        else:
            partes.append(tr("Solo ha sido tuyo {dias} días: hacen falta {minimo} para que haya recompensa por la marca.").format(dias=c["dias"], minimo=AJ.entero("dias_minimos")))
        if c["existencias"]:
            partes.append(tr("Se queda dentro {que}, y por eso te pagan {euros} euros.").format(que=c["existencias_txt"], euros=c["existencias"]))
        elif c["existencias_txt"]:
            partes.append(tr("Se queda dentro {que}.").format(que=c["existencias_txt"]))
        if tipo == "comprado" and self.es_discoteca(l) and l.id in self.imp()["disco"] and (int(self.disco(l)["cajas"]) or int(self.disco(l)["armas"])):
            partes.append(tr("Lo del sótano vuelve a tu almacén o a tu taller, si los tienes; si no, se queda allí."))
        if c["negro"] and (c["euros"] or c["existencias"]):
            partes.append(tr("Lo que te paguen será dinero negro."))
        partes.append(tr("Ganas prestigio entre los vecinos y fama en la calle. No se puede deshacer."))
        return " ".join(partes)

    # ------------------------------------------------------------------ ceder
    def ced_ceder(self, l):
        """Cedes el negocio. Devuelve (hecho, texto)."""
        tipo = self.ced_tipo(l)
        motivo = self.ced_motivo(l, tipo)
        if motivo:
            return False, motivo
        c = self.ced_calculo(l, tipo) if tipo != "servidor" else None     # antes de cancelar nada: lo de dentro se paga
        tareas = self.ced_tareas(l, tipo)
        for _, cancelar in tareas:                               # lo que tenías en marcha allí, cancelado antes de nada (issue 76)
            if cancelar is not None:
                cancelar()
        aviso = AJ.frase("frases_cancelado", local=l.nombre, lista=", ".join(t for t, _ in tareas)) if tareas else ""
        if tareas:
            self.son("tarea_cancelada", cat="interfaz")
        if tipo == "servidor":
            self.red.enviar({"t": "prop_ceder", "lugar": l.id})
            return True, " ".join(x for x in (aviso, tr("Se lo dices al servidor.")) if x)
        j = self.j
        textos = [aviso]
        if tipo == "comprado":
            textos.append(self._ced_comprado(l))
            textos.append(AJ.frase("frases_comprado", local=l.nombre, gente=c["destino"]))
        elif tipo == "tomado":
            j.locales.pop(l.id, None)
            if hasattr(self, "tal"):
                self.tal()["mios"].pop(l.id, None)                # un taller tomado: lo suyo se queda con el taller
            textos.append(AJ.frase("frases_tomado", local=l.nombre, dueno=c["destino"]))
        else:
            self._ced_crimen(l)
            textos.append(AJ.frase("frases_crimen", local=l.nombre, banda=c["destino"]))
        self.son("ceder_llaves", cat="interfaz")
        pago = c["euros"] + c["existencias"]
        if pago:
            clave = {"comprado": "frases_recompensa", "tomado": "frases_recompensa_tomado", "crimen": "frases_recompensa_crimen"}[tipo]
            textos.append(AJ.frase(clave, euros=pago, marca=marca_txt(c["marca"]), dueno=c["destino"], banda=c["destino"]))
            self.dar_dinero(pago)
            if c["negro"]:
                h = self.hon()
                h["negro"] = h.get("negro", 0.0) + pago
        if not c["basta"]:
            textos.append(AJ.frase("frases_sin_recompensa", dias=c["dias"], minimo=AJ.entero("dias_minimos")))
        if c["prestigio"] >= 1:
            textos.append(AJ.frase("frases_barrio"))
        textos.append(AJ.frase("frases_bandas"))
        self.ced()["cedidos"][l.id] = {"dia": self.dia, "marca": round(c["marca"], 1), "a": c["destino"], "tipo": tipo}
        self.ced()["adquirido"].pop(l.id, None)
        j.stats["negocios_cedidos"] = j.stats.get("negocios_cedidos", 0) + 1
        self.decir(" ".join(t for t in textos if t), True)
        self.cambiar_animo(AJ("animo"))
        self.cambiar_ciudadania(c["prestigio"])
        self.cambiar_reputacion(c["fama_calle"])
        return True, ""

    def _ced_comprado(self, l):
        """Lo tuyo de un negocio comprado se deshace; lo del local se queda. Devuelve lo que se dice de la caja."""
        j = self.j
        texto = ""
        caja = int(_n(j.cajas.pop(l.id, 0), 0))
        if caja > 0:
            self.dar_dinero(caja)
            texto = tr("Te llevas lo que había en la caja: {euros} euros.").format(euros=caja)
        if l.id in j.propiedades:
            j.propiedades.remove(l.id)
        j.empresa.pop(l.id, None)
        if (j.locales.get(l.id) or {}).get("modo") == "comprado":
            j.locales.pop(l.id, None)
        d = self.imp()["disco"].pop(l.id, None)
        if isinstance(d, dict):                                  # lo del sótano, a tu almacén o a tu taller si los tienes
            if int(_n(d.get("cajas"), 0)) and self.imp_tuyos("contrabando"):
                self.con()["cajas"] = int(self.con()["cajas"]) + int(_n(d.get("cajas"), 0))
            if int(_n(d.get("armas"), 0)) and self.imp_tuyos("taller_armas"):
                self.arm()["armas"] = int(self.arm()["armas"]) + int(_n(d.get("armas"), 0))
        if hasattr(self, "tal"):
            self.tal()["mios"].pop(l.id, None)
        return texto

    def _ced_crimen(self, l):
        """El negocio del crimen pasa a la banda con lo que hay dentro y su calor, si era el último de su clase."""
        im = self.imp()
        if l.id in im["locales"]:
            im["locales"].remove(l.id)
        im["precinto"].pop(l.id, None)
        im["blanqueo"].pop(l.id, None)
        if self.imp_tuyos(l.tipo):                               # te queda otro de la misma clase: lo de dentro sigue contigo
            return
        if l.tipo == "exportacion":
            im["export"].update({"coches": [], "pedidos": [], "calor": 0.0})
        elif l.tipo == "contrabando":
            im["contra"].update({"cajas": 0, "valor": 0.0, "calor": 0.0})
        elif l.tipo == "taller_armas":
            im["armas"].update({"material": 0, "armas": 0, "calor": 0.0, "pedidos": []})

    # ------------------------------------------------------------------ después
    def ced_saludo(self, l):
        """Al entrar en un local que cediste: su gente te saluda, una vez al día. Cadena vacía si no toca."""
        if l is None or not activo(self) or self.en_servidor:
            return ""
        d = self.ced()
        x = d["cedidos"].get(l.id)
        if not isinstance(x, dict) or self.ced_tipo(l) is not None or d["saludo"].get(l.id) == self.dia:
            return ""
        d["saludo"][l.id] = self.dia
        if x.get("tipo") == "sueno" and hasattr(self, "sn_saludo"):       # se lo regalaste a alguien para su sueño (suenos.py): te invita
            return self.sn_saludo(l, x)
        return AJ.frase("frases_recuerdo", local=l.nombre, gente=x.get("a") or AJ.frase("gente_negocio")).capitalize()

    def ced_txt(self):
        """Para el móvil: cuántos has cedido."""
        n = len(self.ced()["cedidos"])
        return tr("Has cedido {n} negocios").format(n=n) if n != 1 else tr("Has cedido un negocio")

    def dia_ceder(self):
        if activo(self) and not self.en_servidor:
            self.ced_registrar()

    # ------------------------------------------------------------------ en un servidor
    def _svm_cedido(self, m):
        """El servidor ha devuelto tu negocio al mercado: cuántas horas fue tuyo y si lo pagaste allí. El prestigio y la fama
        salen de eso, no de lo que diga el juego."""
        l = self.lugares.get(m.get("lugar"))
        if l is None:
            return
        if l.id in self.j.propiedades:
            self.j.propiedades.remove(l.id)
        horas = max(0.0, _n(m.get("horas"), 0))
        vale = bool(m.get("pagada")) and horas >= AJ("servidor_horas_min")
        self.son("ceder_llaves", cat="interfaz")
        if not vale:
            self.decir(AJ.frase("frases_servidor_sin", local=l.nombre), True)
            return
        k = min(1.0, horas / max(1.0, AJ("servidor_horas_marca")))
        self.j.stats["negocios_cedidos"] = self.j.stats.get("negocios_cedidos", 0) + 1
        self.decir(AJ.frase("frases_servidor", local=l.nombre) + " " + AJ.frase("frases_barrio"), True)
        self.cambiar_ciudadania(1.0 + AJ("servidor_prestigio") * k)
        self.cambiar_reputacion(1.0 + AJ("servidor_fama") * k)
