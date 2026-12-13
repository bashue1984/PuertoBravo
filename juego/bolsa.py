"""La bolsa de la comarca (1.7.2): que se note para qué sirve tener acciones.

En los bancos se compran y se venden acciones de las empresas de la comarca. Hasta ahora los precios se movían cada
medianoche, pero el juego no decía nada: quien compraba no sabía si ganaba o perdía. Ahora:
- Cada medianoche, si tienes acciones, el juego dice cuánto valen y cuánto ganas o pierdes desde que las compraste.
- Algunas empresas reparten dividendos cada pocos días: un tanto por ciento del precio por acción, que llega solo.
- Hay noticias: de vez en cuando una empresa da un salto, arriba o abajo, y se cuenta por qué. Si tienes acciones de
  ella, te enteras al momento; si no, está en el menú de la bolsa.
- El menú dice el precio, cuánto ha cambiado desde ayer, lo que tienes, lo que pagaste y lo que ganas o pierdes.

Desde la 1.8.0 la bolsa reacciona a lo que haces. Cada empresa es dueña de locales, bancos y camiones del mapa (en sus
datos): atracar uno de sus locales, dar un golpe a uno de sus bancos, sabotear sus camiones o destrozar uno de sus locales
hace caer sus acciones, con su noticia, y su rival sube. Comprar acciones del rival antes, o vender en corto las de la que
vas a golpear, es una forma de ganar. La venta en corto deja una garantía en el banco y cuesta un poco cada día; se cierra
cuando quieras, y si la cosa sale muy mal, la cierra el banco.

Las empresas, sus precios de partida, cuánto se mueven, sus dividendos, sus noticias, lo que poseen y cuánto caen están en
los datos (vida.json, secciones bolsa y bolsa_empresas). La historia sigue moviendo algunas, como antes.
"""
from . import contenido
from .i18n import tr
import random

from .ajustes import Ajustes

AJ = Ajustes("bolsa", {
    "dividendo_dias": 7, "noticia_prob": 12, "noticia_min": 8, "noticia_max": 25, "vuelta_al_precio": 3, "aviso_diario": 1,
    # lo que haces mueve la bolsa (1.8.0): cuánto cae cada cosa, por ciento, y cuánto sube el rival de lo que cae la otra
    "caida_atraco_min": 3, "caida_atraco_max": 7, "caida_banco_min": 9, "caida_banco_max": 18,
    "caida_sabotaje_min": 6, "caida_sabotaje_max": 13, "caida_negocio_min": 3, "caida_negocio_max": 8,
    "rival_pct": 40, "golpe_repite_pct": 50,
    # la venta en corto: garantía por ciento de lo vendido, interés por ciento al día, tope de acciones y cuándo la cierra el banco
    "corto_garantia": 50, "corto_interes": 1, "corto_tope": 500, "corto_cierre": 90,
    # el sabotaje de camiones y locales
    "sabotaje_busqueda": 2, "sabotaje_fama": 1, "sabotaje_prestigio": 2, "sabotaje_paga_min": 150, "sabotaje_paga_max": 450, "camion_limite": 150,
}, {
    "frases_informe": [tr("Bolsa: tus acciones valen {valor} euros, {cambio} que ayer. Desde que las compraste, {balance}."),
                       tr("Cierre de la bolsa: tu cartera vale {valor} euros, {cambio} que ayer. En total, {balance}.")],
    "frases_dividendo": [tr("{empresa} reparte dividendos: te llegan {euros} euros por tus {n} acciones."),
                         tr("Dividendos de {empresa}: {euros} euros por tus {n} acciones, ingresados en el banco.")],
    "frases_caida_atraco": [tr("{empresa} cae un {pct} por ciento: han atracado {lugar}, uno de sus locales."), tr("Atraco en {lugar}: las acciones de {empresa} bajan un {pct} por ciento.")],
    "frases_caida_banco": [tr("Golpe en {lugar}: las acciones de {empresa} se desploman un {pct} por ciento."), tr("{empresa} se hunde un {pct} por ciento en bolsa tras el asalto a {lugar}.")],
    "frases_caida_sabotaje": [tr("Sabotean los camiones de {empresa}: sus acciones caen un {pct} por ciento."), tr("Mercancía perdida y entregas retrasadas: {empresa} baja un {pct} por ciento.")],
    "frases_caida_negocio": [tr("Destrozos en {lugar}: {empresa} pierde un {pct} por ciento."), tr("{lugar} amanece con los cristales rotos. {empresa} baja un {pct} por ciento.")],
    "frases_rival": [tr("{empresa} sube un {pct} por ciento: se queda con los clientes de {otra}."), tr("Los inversores huyen de {otra} hacia {empresa}, que sube un {pct} por ciento.")],
    "frases_corto_cierre": [tr("El banco cierra tu venta en corto de {empresa}: has perdido casi toda la garantía."), tr("Tu apuesta contra {empresa} ha salido mal: el banco la cierra y se queda la garantía.")],
}, cero=("noticia_prob", "dividendo_dias", "aviso_diario", "vuelta_al_precio", "caida_atraco_min", "caida_atraco_max", "caida_banco_min", "caida_banco_max",
         "caida_sabotaje_min", "caida_sabotaje_max", "caida_negocio_min", "caida_negocio_max", "rival_pct", "golpe_repite_pct", "corto_interes", "corto_tope",
         "sabotaje_busqueda", "sabotaje_fama", "sabotaje_prestigio", "sabotaje_paga_min", "sabotaje_paga_max"))
CLASES_GOLPE = ("atraco", "banco", "sabotaje", "negocio")

_SERIE = [
    {"id": "naviera", "nombre": tr("Naviera Poniente"), "base": 40, "volatilidad": 7, "dividendo": 2, "desc": tr("Barcos y mercancías. Estable y aburrida, pero reparte dividendos."),
     "sube": [tr("La Naviera Poniente cierra un contrato con un puerto del norte."), tr("Récord de mercancías en el puerto: la Naviera Poniente sube.")],
     "baja": [tr("Un temporal deja amarrados los barcos de la Naviera Poniente."), tr("La Naviera Poniente pierde a su mejor cliente.")]},
    {"id": "minas", "nombre": tr("Minas de Monteferro"), "base": 60, "volatilidad": 7, "dividendo": 1, "desc": tr("Sube y baja con la huelga minera."),
     "sube": [tr("Encuentran una veta nueva en Monteferro."), tr("Las Minas de Monteferro firman la paz con los mineros.")],
     "baja": [tr("Huelga en las Minas de Monteferro."), tr("Un derrumbe cierra una galería de Monteferro.")]},
    {"id": "belmonte", "nombre": tr("Grupo Belmonte"), "base": 120, "volatilidad": 7, "dividendo": 1, "desc": tr("El imperio de Octavio Belmonte. Cara mientras él mande."),
     "sube": [tr("El Grupo Belmonte compra otro hotel en la costa."), tr("Octavio Belmonte anuncia un puerto deportivo nuevo.")],
     "baja": [tr("Rumores de investigación sobre las cuentas del Grupo Belmonte."), tr("Un socio del Grupo Belmonte se va dando un portazo.")]},
    {"id": "conservas", "nombre": tr("Conservas Cala Brava"), "base": 15, "volatilidad": 22, "dividendo": 0, "desc": tr("Pequeña y muy volátil: puede doblar o hundirse en una semana. No reparte dividendos."),
     "sube": [tr("Las Conservas Cala Brava llegan a los supermercados de la capital."), tr("Una cadena de restaurantes se queda toda la producción de Conservas Cala Brava.")],
     "baja": [tr("Retiran un lote de Conservas Cala Brava por un problema en las latas."), tr("La sardina escasea y Conservas Cala Brava para la fábrica.")]},
    {"id": "lucero", "nombre": tr("Lucero Tecnología"), "base": 85, "volatilidad": 9, "dividendo": 0, "desc": tr("La empresa de moda de San Lucero. No reparte dividendos: lo reinvierte todo."),
     "sube": [tr("Lucero Tecnología presenta un invento que todo el mundo quiere."), tr("Una gran empresa extranjera invierte en Lucero Tecnología.")],
     "baja": [tr("Lucero Tecnología retrasa su producto estrella."), tr("Se va el fundador de Lucero Tecnología.")]},
]
EMPRESAS = {e["id"]: dict(e) for e in _SERIE}


def configurar(datos):
    lista = [e for e in datos.get("bolsa_empresas", []) if isinstance(e, dict) and e.get("id") and e.get("nombre")]
    EMPRESAS.clear()
    for e in (lista or _SERIE):
        try:
            EMPRESAS[str(e["id"])] = {"id": str(e["id"]), "nombre": str(e["nombre"]), "base": max(1.0, float(e.get("base", 50))),
                                      "volatilidad": max(0.0, float(e.get("volatilidad", 7))), "dividendo": max(0.0, float(e.get("dividendo", 0))),
                                      "desc": str(e.get("desc", "")), "sube": [str(x) for x in e.get("sube") or []], "baja": [str(x) for x in e.get("baja") or []],
                                      # lo que es suyo en el mapa (1.8.0): sus locales y bancos, de dónde salen sus camiones, en qué van, y su rival
                                      "locales": [str(x) for x in e.get("locales") or []], "camiones": [str(x) for x in e.get("camiones") or []],
                                      "modelo_camion": str(e.get("modelo_camion") or "camion"), "rival": str(e.get("rival") or "")}
        except (TypeError, ValueError):
            continue
    if not EMPRESAS:
        EMPRESAS.update({e["id"]: dict(e) for e in _SERIE})
    for e in EMPRESAS.values():
        for k, v in (("locales", []), ("camiones", []), ("modelo_camion", "camion"), ("rival", "")):
            e.setdefault(k, v)


def duenas_de(lugar_id):
    """Las empresas que son dueñas de ese local o banco."""
    return [e for e in EMPRESAS.values() if lugar_id in e["locales"]]


def con_camiones_en(lugar_id):
    """Las empresas cuyos camiones salen de ese sitio, o que tienen allí un local: desde ahí se pueden sabotear."""
    return [e for e in EMPRESAS.values() if (lugar_id in e["camiones"] or lugar_id in e["locales"]) and e["camiones"]]


def _euros(n):
    return f"{int(round(n))}"


class Bolsa:
    """Mixin de Partida."""

    def precio_accion(self, ident):
        e = EMPRESAS.get(ident)
        return float(self.j.bolsa.get(ident, e["base"] if e else 1.0))

    def precio_ayer(self, ident):
        return float((getattr(self.j, "bolsa_ayer", None) or {}).get(ident, self.precio_accion(ident)))

    def cartera_valor(self, precios=None):
        return sum(n * (precios or {}).get(i, self.precio_accion(i)) for i, n in self.j.acciones.items() if n and i in EMPRESAS)

    def cartera_coste(self):
        j = self.j
        for i, n in j.acciones.items():                          # de una partida anterior no se sabe: cuenta lo que valen hoy
            if n and i not in j.coste_acciones:
                j.coste_acciones[i] = n * self.precio_accion(i)
        return sum(float(v) for i, v in j.coste_acciones.items() if j.acciones.get(i))

    def balance_txt(self, ganado):
        if abs(ganado) < 1:
            return tr("ni ganas ni pierdes")
        return tr('ganas {_euros} euros').format(_euros=(_euros(ganado))) if ganado > 0 else tr('pierdes {_euros} euros').format(_euros=(_euros(-ganado)))

    def comprar_acciones(self, ident, n):
        precio = int(round(self.precio_accion(ident) * n))
        if not self.pagar(precio):
            return False
        j = self.j
        j.acciones[ident] = j.acciones.get(ident, 0) + n
        j.coste_acciones[ident] = float(j.coste_acciones.get(ident, 0.0)) + precio
        self.sis.mercado.mover_accion(ident, n, True)            # comprar mucho sube la cotización (mercado_vivo.py)
        return precio

    def vender_acciones(self, ident, n=None):
        j = self.j
        tengo = j.acciones.get(ident, 0)
        k = tengo if n is None else min(n, tengo)
        if k <= 0:
            return 0, 0
        cobro = int(self.precio_accion(ident) * k)
        coste = float(j.coste_acciones.get(ident, 0.0))
        parte = coste * k / tengo if tengo else 0.0
        j.coste_acciones[ident] = max(0.0, coste - parte)
        j.acciones[ident] = tengo - k
        self.sis.mercado.mover_accion(ident, k, False)           # vender mucho la baja (mercado_vivo.py)
        self.dar_dinero(cobro)
        return k, cobro - parte

    def mover_bolsa(self):
        """Cada medianoche: los precios se mueven, alguna empresa tiene noticias, reparten dividendos y te cuenta cómo va lo tuyo."""
        j = self.j
        valor_ayer = self.cartera_valor()
        j.bolsa_ayer = {i: self.precio_accion(i) for i in EMPRESAS}
        avisos = []
        for ident, e in EMPRESAS.items():
            p = self.precio_accion(ident)
            vol = e["volatilidad"] / 100.0 * self.sis.mercado.ritmo_bolsa()      # tranquila, normal o loca (mercado_vivo.py)
            p *= 1 + random.uniform(-vol, vol) + (e["base"] - p) / e["base"] * AJ("vuelta_al_precio") / 100.0
            if random.random() * 100 < AJ("noticia_prob") and (e["sube"] or e["baja"]):
                sube = random.random() < 0.5 if (e["sube"] and e["baja"]) else bool(e["sube"])
                salto = random.uniform(AJ("noticia_min"), max(AJ("noticia_min"), AJ("noticia_max"))) / 100.0
                p *= (1 + salto) if sube else (1 - salto)
                texto = random.choice(e["sube"] if sube else e["baja"])
                j.bolsa_noticias = ([{"dia": self.dia, "id": ident, "texto": texto, "sube": sube}] + list(getattr(j, "bolsa_noticias", None) or []))[:8]
                if j.acciones.get(ident):
                    avisos.append(tr('{texto} {v} un {int} por ciento.').format(texto=(texto), v=(tr('Sube') if sube else tr('Baja')), int=(int(salto * 100))))
            # la historia sigue moviendo algunas, como siempre
            if ident == "belmonte":
                if "m20" in self.completadas:
                    p = min(p, random.uniform(3, 8))
                elif "m15" in self.completadas:
                    p = min(p, 70)
            if ident == "minas" and "t06" in self.completadas:
                p = max(p, 90 * random.uniform(0.95, 1.1))
            j.bolsa[ident] = round(max(1.0, p), 2)
        # dividendos
        dias = AJ.entero("dividendo_dias")
        if dias and self.dia % dias == 0:
            for ident, n in list(j.acciones.items()):
                e = EMPRESAS.get(ident)
                if not n or e is None or e["dividendo"] <= 0:
                    continue
                euros = int(n * self.precio_accion(ident) * e["dividendo"] / 100.0)
                if euros > 0:
                    j.banco += euros
                    j.stats["dividendos"] = j.stats.get("dividendos", 0) + euros
                    avisos.append(AJ.frase("frases_dividendo", empresa=e["nombre"], euros=euros, n=n))
        self.revisar_cortos()
        if any(j.acciones.values()):
            for t in avisos:
                self.decir(t)
            if AJ.entero("aviso_diario"):
                valor = self.cartera_valor()
                d = valor - valor_ayer
                cambio = tr("lo mismo") if abs(d) < 1 else (tr('{_euros} euros más').format(_euros=(_euros(d))) if d > 0 else tr('{_euros} euros menos').format(_euros=(_euros(-d))))
                self.decir(AJ.frase("frases_informe", valor=_euros(valor), cambio=cambio, balance=self.balance_txt(valor - self.cartera_coste())))

    # ------------------------------------------------------------------ lo que haces mueve la bolsa (1.8.0)
    def bolsa_golpe(self, lugar_id, clase, empresa=None, callar=False):
        """Algo que has hecho contra una empresa: atracar uno de sus locales («atraco»), un golpe a uno de sus bancos
        («banco»), sabotear sus camiones («sabotaje») o destrozar un local suyo («negocio»). Sus acciones caen, con su
        noticia, y su rival sube. Si tienes acciones o una venta en corto de alguna de las dos, te enteras. Devuelve la
        lista de empresas que han caído. En un servidor en línea la bolsa no reacciona: los precios son de cada partida."""
        if not contenido.permite(self, "bolsa") or clase not in CLASES_GOLPE:
            return []
        j = self.j
        cuales = [EMPRESAS[empresa]] if empresa in EMPRESAS else duenas_de(lugar_id)
        if not cuales:
            return []
        l = self.lugares.get(lugar_id) if lugar_id else None
        nombre_lugar = l.nombre if l is not None else ""
        hoy = getattr(j, "bolsa_golpes", None)
        if not isinstance(hoy, dict):
            hoy = j.bolsa_golpes = {}
        avisos = []
        for e in cuales:
            ident = e["id"]
            dia, veces = hoy.get(ident, [self.dia, 0])
            veces = veces if dia == self.dia else 0
            caida = AJ.entre(f"caida_{clase}_min", f"caida_{clase}_max") / 100.0 * (AJ("golpe_repite_pct") / 100.0) ** veces
            hoy[ident] = [self.dia, veces + 1]
            if caida <= 0:
                continue
            j.bolsa[ident] = round(max(1.0, self.precio_accion(ident) * (1 - caida)), 2)
            pct = max(1, int(round(caida * 100)))
            texto = AJ.frase(f"frases_caida_{clase}", empresa=e["nombre"], lugar=nombre_lugar, pct=pct)
            j.bolsa_noticias = ([{"dia": self.dia, "id": ident, "texto": texto, "sube": False}] + list(getattr(j, "bolsa_noticias", None) or []))[:8]
            j.stats["bolsa_golpes"] = j.stats.get("bolsa_golpes", 0) + 1
            if j.acciones.get(ident) or ident in self.cortos():
                avisos.append(texto)
            r = EMPRESAS.get(e.get("rival"))
            sube = caida * AJ("rival_pct") / 100.0
            if r is not None and sube > 0:
                j.bolsa[r["id"]] = round(self.precio_accion(r["id"]) * (1 + sube), 2)
                texto_r = AJ.frase("frases_rival", empresa=r["nombre"], otra=e["nombre"], pct=max(1, int(round(sube * 100))))
                j.bolsa_noticias = ([{"dia": self.dia, "id": r["id"], "texto": texto_r, "sube": True}] + list(j.bolsa_noticias))[:8]
                if j.acciones.get(r["id"]) or r["id"] in self.cortos():
                    avisos.append(texto_r)
        if avisos and not callar:
            self.son("bolsa", cat="interfaz", vol=0.6)
            for t in avisos:
                self.decir(t)
        return cuales

    def cortos(self):
        """Tus ventas en corto: {empresa: {"n", "precio", "dia", "garantia"}}."""
        c = getattr(self.j, "cortos", None)
        if not isinstance(c, dict):
            c = self.j.cortos = {}
        return c

    def corto_balance(self, ident):
        """Lo que ganas (o pierdes, en negativo) si cierras hoy la venta en corto de esa empresa: lo que ha bajado el precio
        por cada acción, menos el interés de los días que lleva abierta."""
        v = self.cortos().get(ident)
        if not v:
            return 0.0
        n, precio = int(v["n"]), float(v["precio"])
        dias = max(1, self.dia - int(v.get("dia", self.dia)))
        return (precio - self.precio_accion(ident)) * n - precio * n * AJ("corto_interes") / 100.0 * dias

    def abrir_corto(self, ident, n):
        """Vender en corto: apuestas a que la empresa va a bajar. Dejas en el banco una garantía y, al cerrarla, cobras lo
        que haya bajado (o pagas lo que haya subido), menos un interés por cada día. Devuelve (hecho, texto)."""
        if not contenido.permite(self, "bolsa"):
            return False, tr("En un servidor en línea no se vende en corto.")
        e = EMPRESAS.get(ident)
        c = self.cortos()
        if e is None:
            return False, tr("Esa empresa ya no cotiza.")
        tengo = int((c.get(ident) or {}).get("n", 0))
        n = min(int(n), AJ.entero("corto_tope") - tengo)
        if n <= 0:
            return False, tr('Ya tienes vendidas en corto {n} acciones de {empresa}, que es lo más que te deja el banco.').format(n=tengo, empresa=e["nombre"])
        precio = self.precio_accion(ident)
        garantia = int(round(n * precio * AJ("corto_garantia") / 100.0))
        if not self.pagar(garantia):
            return False, ""
        if ident in c:                                           # se suma a la que ya tenías, al precio medio
            v = c[ident]
            total = int(v["n"]) + n
            v["precio"] = (float(v["precio"]) * int(v["n"]) + precio * n) / total
            v["n"], v["garantia"] = total, int(v["garantia"]) + garantia
        else:
            c[ident] = {"n": n, "precio": precio, "dia": self.dia, "garantia": garantia}
        return True, tr('Vendes en corto {n} acciones de {empresa} a {precio:.2f} euros y dejas {garantia} euros de garantía. Si bajan, ganas la diferencia; si suben, la pierdes. Cada día cuesta un {interes:g} por ciento.').format(
            n=n, empresa=e["nombre"], precio=precio, garantia=garantia, interes=AJ("corto_interes"))

    def cerrar_corto(self, ident, forzado=False):
        """Cierra la venta en corto: te devuelven la garantía más lo ganado, o menos lo perdido. Si lo perdido pasa de la
        garantía, el resto sale de lo que llevas o del banco. Devuelve (balance, texto)."""
        c = self.cortos()
        if ident not in c:
            return 0, tr("No tienes ninguna venta en corto de esa empresa.")
        balance = int(round(self.corto_balance(ident)))
        v = c.pop(ident)
        e = EMPRESAS.get(ident, {"nombre": ident})
        vuelve = int(v["garantia"]) + balance
        j = self.j
        if vuelve > 0:
            self.dar_dinero(vuelve)
        elif vuelve < 0:
            deuda = -vuelve
            de_mano = min(j.dinero, deuda)
            j.dinero -= de_mano
            j.banco -= deuda - de_mano                           # el banco se lo cobra, aunque te deje en números rojos
        j.stats["cortos"] = j.stats.get("cortos", 0) + 1
        if forzado:
            return balance, AJ.frase("frases_corto_cierre", empresa=e["nombre"])
        return balance, tr('Cierras la venta en corto de {empresa}: {balance}. Te devuelven {vuelve} euros.').format(
            empresa=e["nombre"], balance=self.balance_txt(balance), vuelve=max(0, vuelve))

    def revisar_cortos(self):
        """Cada medianoche: si una venta en corto ya ha perdido casi toda su garantía, el banco la cierra."""
        for ident, v in list(self.cortos().items()):
            if ident not in EMPRESAS:
                self.cortos().pop(ident, None)
                continue
            if self.corto_balance(ident) <= -int(v["garantia"]) * AJ("corto_cierre") / 100.0:
                _, texto = self.cerrar_corto(ident, forzado=True)
                self.son("error", cat="interfaz")
                self.decir(texto)


def como_funciona():
    return (tr('En la bolsa compras acciones de las empresas de la comarca. Ganas si las vendes más caras de lo que te costaron, y pierdes si las vendes más baratas. Los precios se mueven cada medianoche: unas empresas poco, otras mucho, y de vez en cuando una noticia las hace dar un salto. Algunas reparten dividendos cada {entero} días: un tanto por ciento de lo que vale cada acción, que te llega al banco sin vender nada. Lo que pasa en la historia también las mueve. Mientras tengas acciones, cada medianoche el juego te dice cuánto valen y cuánto ganas o pierdes.').format(entero=(AJ.entero('dividendo_dias')))
            + " " + tr('Y lo que haces también las mueve: cada empresa es dueña de locales, bancos y camiones. Atracar uno de sus locales, dar un golpe a uno de sus bancos, sabotear sus camiones o destrozar uno de sus locales hace caer sus acciones, y su rival sube. Puedes ganar comprando antes las del rival o vendiendo en corto las de la que vas a golpear: dejas una garantía del {garantia} por ciento, cada día cuesta un {interes:g} por ciento, y al cerrarla cobras lo que haya bajado. Si sube mucho, el banco la cierra y se queda la garantía. Para sabotear sus camiones o su local, ve a uno de sus locales.').format(
                garantia=AJ.entero("corto_garantia"), interes=AJ("corto_interes")))
