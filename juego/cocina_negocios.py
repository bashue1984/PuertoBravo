"""La cocina de tus negocios de comida: cada plato de la carta lleva sus ingredientes, y los ingredientes se acaban (foro).

- Tus bares, tabernas, restaurantes, pizzerías, chiringuitos, panaderías y heladerías guardan en su cocina el género por
  ingredientes, en raciones. Cada plato que se sirve gasta una ración de cada uno de los suyos. Cuando falta uno, los platos
  que lo llevan dejan de servirse: quien los pide elige otro o se va, hay quejas, y esa noche el negocio da menos.
- No hay otro almacén: lo que se ve en la sección de la cocina del mostrador (unidades, como en los demás estantes) sale de
  aquí. Por eso valen los pedidos de siempre, las llamadas, la política de reposición y los almacenes de cada localidad:
  cada unidad que llega se reparte entre los ingredientes que más faltan (_mirar).
- Se compra al proveedor desde el local o por el móvil, con el repartidor de clientela.py. Lo repone tu encargado, tú, o lo
  que digan las Opciones. Lo de tu granja sale de donde ya está (despensa_campo.py), y el pescado, de tu pesca, de tu
  estanque y de lo que has curado (j.pescado).
- Con «completo», además: lo fresco caduca, cada proveedor tiene su precio y su calidad, lo bueno gusta y lo malo se nota en
  las quejas, en lo que da el negocio y en las inspecciones de sanidad de negocios_vivos.py.

Con «no», todo sigue como antes: los estantes de siempre, y los restaurantes sin género. Solo en tu partida, sin conexión.
Los números, las frases, los ingredientes, los platos y los proveedores, en cocina_negocios.json y en el editor.
Subsistema p.sis.cocina_negocios; lo que guarda, en j.cocina_negocios. Los menús, en menus_cocina_negocios.py.
"""
import math
import random

from . import clientela, dependiente, locales
from .ajustes import Ajustes
from .donde_tengo import Sitio
from .formato import euros
from .i18n import tr
from .subsistemas import Subsistema, registrar

GRADOS = ("no", "sencillo", "completo")
AVISOS = ("todos", "platos", "no")
REPONE = ("opciones", "encargado", "tu")

AJ = Ajustes("ajuste_cocina_negocios", {
    "raciones_unidad": 10, "raciones_producto": 6, "mayoreo_pct": 70, "inicio_pct": 75, "poco_pct": 25, "otro_plato_pct": 50,
    "calidad_serie": 60, "calidad_propia": 90, "calidad_compra": 65, "calidad_pct": 15, "buena": 80, "elogio_pct": 4, "queja_caducado_pct": 40,
    "variedad_pct": 30, "precio_varia_pct": 12, "porte_propio": 15, "pesca_valor_racion": 4, "avisa_lista": 4, "multa_caducado": 600, "nota_caducado": 0.4,
}, {
    "clases_local": ["bar", "comida"],
    "especiales_local": ["restaurante=restaurante", "heladeria=heladeria"],
    "frases_poco": [tr("En {local} queda poco de {lista}."), tr("La cocina de {local} avisa: se acaba {lista}.")],
    "frases_plato_cae": [tr("En {local} ya no se puede servir {platos}: falta {lista}.")],
    "frases_repone_caja": [tr("El encargado de {local} pide género para la cocina por {euros}, de la caja del local.")],
    "frases_repone_tuyo": [tr("El encargado de {local} pide género para la cocina por {euros}, de tu dinero: en la caja no había bastante.")],
    "frases_sin_dinero": [tr("La cocina de {local} necesita género por {euros} y no hay con qué pagarlo.")],
    "frases_pedido": [tr("Pedido hecho para {local}: {n} raciones por {euros}. Llega en unas horas."), ],
    "frases_pedido_urgente": [tr("Pedido urgente para {local}: {n} raciones por {euros}. Llega en menos de una hora.")],
    "frases_pedido_ya": [tr("Género para {local}: {n} raciones por {euros}. Ya está en la cocina.")],
    "frases_falta_pedido": [tr("El proveedor no traía todo lo que pediste para {local}: faltan {n} raciones.")],
    "frases_lleno": [tr("La cocina de {local} está llena, o lo que falta ya viene de camino.")],
    "frases_propio": [tr("De tu granja salen {n} raciones para {local}: {lista}.")],
    "frases_propio_nada": [tr("En tu granja no hay nada que le haga falta a esta cocina.")],
    "frases_dejas": [tr("Dejas en la cocina {n} raciones: {lista}.")],
    "frases_dejas_nada": [tr("No llevas nada que le haga falta a esta cocina.")],
    "frases_tirado": [tr("En {local} se tiran {n} raciones caducadas: {lista}.")],
    "frases_inspeccion": [tr("Sanidad encuentra género caducado en la cocina de {local}: {euros} de multa, y se corre la voz.")],
}, cero=("inicio_pct", "poco_pct", "otro_plato_pct", "calidad_pct", "elogio_pct", "queja_caducado_pct", "variedad_pct", "precio_varia_pct", "porte_propio",
         "multa_caducado", "nota_caducado"))

INGREDIENTES, PLATOS, PROVEEDORES = {}, {}, []
_PROV_SERIE = {"id": "mayorista", "nombre": tr("el mayorista"), "precio_pct": 100, "calidad": 60, "frescura": 0, "falla_pct": 0}


def num(d, k, serie=0.0):
    try:
        return float((d or {}).get(k, serie))
    except (TypeError, ValueError):
        return float(serie)


def configurar(datos):
    """Los ingredientes, los platos y los proveedores de los datos (la llama mundo.py)."""
    INGREDIENTES.clear()
    INGREDIENTES.update({str(x["id"]): x for x in datos.get("ingredientes_cocina") or [] if isinstance(x, dict) and x.get("id")})
    PLATOS.clear()
    for x in datos.get("platos_cocina") or []:
        if isinstance(x, dict) and x.get("id") and isinstance(x.get("ingredientes"), list) and x["ingredientes"]:
            PLATOS[str(x["id"])] = [str(i) for i in x["ingredientes"]]
    PROVEEDORES[:] = [x for x in datos.get("proveedores_cocina") or [] if isinstance(x, dict) and x.get("id") and x.get("nombre")] or [dict(_PROV_SERIE)]


def proveedor(ident):
    return next((x for x in PROVEEDORES if x["id"] == ident), PROVEEDORES[0] if PROVEEDORES else _PROV_SERIE)


def junta(nombres):
    """«tomates, queso y pan»."""
    return dependiente._junta(list(nombres))


@registrar
class CocinaNegocios(Subsistema):
    nombre = "cocina_negocios"

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)
        eventos.escuchar("dia_nuevo", self._al_dia)

    # ------------------------------------------------------------------ qué cuenta
    def st(self):
        return self.j.cocina_negocios

    def grado(self):
        g = self.p.cfg["cocina_negocios"]
        return g if g in GRADOS and not self.p.en_servidor and self.p.sis.clientela.activa() else "no"

    def si(self):
        return self.grado() != "no"

    def completo(self):
        return self.grado() == "completo"

    def _carta(self, l):
        """Lo que pone la carta del local: la suya o, en un negocio especial, la que digan los datos."""
        especial = str(l.get("especial") or "")
        cid = l.get("carta") or next((x.partition("=")[2].strip() for x in AJ.lista("especiales_local") if especial and x.partition("=")[0].strip() == especial), "")
        carta = next((c for c in self.p.datos.get("cartas") or [] if isinstance(c, dict) and c.get("id") == cid), None) if cid else None
        return [x for x in (carta or {}).get("platos", []) if isinstance(x, dict) and x.get("id") and x.get("nombre") and num(x, "precio") > 0]

    def _mostrador_clase(self, l):
        c = locales.clase_de(self.p, l) or {}
        return dependiente.mostrador(self.p, c["mostrador"]) if c.get("mostrador") else None

    def lleva(self, l):
        """¿Es un negocio de comida tuyo, que llevas tú, y con cocina? Cobrando tributo, la cocina es cosa de su dueño."""
        if l is None or not self.si():
            return False
        especial = str(l.get("especial") or "")
        if (locales.clase_de(self.p, l) or {}).get("id") not in AJ.lista("clases_local") and not any(
                especial and x.partition("=")[0].strip() == especial for x in AJ.lista("especiales_local")):
            return False
        if l.id in self.j.propiedades:
            return getattr(l, "tipo", "") == "negocio"
        e = (self.j.locales or {}).get(l.id)
        return isinstance(e, dict) and e.get("modo") == "propio"

    def mostrador(self, l):
        """El mostrador de un negocio de comida tuyo que no tiene otro: su carta, con la cocina y las bebidas aparte."""
        if not self.lleva(l):
            return None
        carta = self._carta(l)
        secs = []
        for sid, nombre, arts in (("cocina", tr("cocina"), [x for x in carta if x.get("tipo") != "bebida"]),
                                  ("bebidas", tr("bebidas"), [x for x in carta if x.get("tipo") == "bebida"])):
            if arts:
                secs.append({"id": sid, "nombre": nombre, "articulos": [{"id": x["id"], "nombre": x["nombre"], "precio": x["precio"]} for x in arts]})
        return {"id": "restaurante", "nombre": tr("camarero o camarera"), "secciones": secs} if secs else None

    def es_cocina(self, l, sec):
        """¿Es esta sección del mostrador la de la cocina? Lo es si todo lo que vende lleva ingredientes."""
        sid = sec["id"] if isinstance(sec, dict) else sec
        return self.lleva(l) and sid in self._secciones(l)

    def _secciones(self, l):
        """{id de la sección de cocina: [ids de sus platos]}."""
        mo = self._mostrador_clase(l) or self.mostrador(l) or {}
        out = {}
        for s in mo.get("secciones") or []:
            arts = [a for a in s.get("articulos") or [] if isinstance(a, dict) and a.get("id")]
            if arts and any(str(a["id"]) in PLATOS for a in arts) and (s["id"] == "cocina" or all(str(a["id"]) in PLATOS for a in arts)):
                out[s["id"]] = arts
        return out

    def platos(self, l, todos=False):
        """Los platos que lleva la cocina de un negocio: los del mostrador y los de la carta, sin los que has quitado."""
        if not self.lleva(l):
            return []
        out, vistos = [], set()
        secs = self._secciones(l)
        for x in [a for arts in secs.values() for a in arts] + ([a for a in self._carta(l) if a.get("tipo") != "bebida"] if secs else []):
            if x["id"] not in vistos and str(x["id"]) in PLATOS and not any(y["nombre"] == x["nombre"] for y in out):
                out.append({"id": str(x["id"]), "nombre": str(x["nombre"]), "precio": num(x, "precio")})
            vistos.add(x["id"])
        fuera = () if todos else self.cocina(l).get("fuera") or ()
        return [x for x in out if x["id"] not in fuera]

    def negocios(self):
        """Tus negocios con cocina: [(lugar, estado de locales.py)]."""
        return [(l, e) for l, e in self.p.sis.clientela.negocios() if self.platos(l, True)] if self.si() else []

    # ------------------------------------------------------------------ los ingredientes
    def producto(self, ing):
        """El producto de la despensa (vida.json) que es este ingrediente, si lo hay."""
        return self.p.producto(str((INGREDIENTES.get(ing) or {}).get("producto") or ing))

    def nombre_ing(self, ing):
        x = INGREDIENTES.get(ing) or {}
        return str(x.get("nombre") or (self.producto(ing) or {}).get("nombre") or ing).lower()

    def raciones_de(self, ing):
        """Las raciones que salen de una unidad comprada."""
        return max(1, int(num(INGREDIENTES.get(ing), "raciones", AJ("raciones_producto"))))

    def caduca(self, ing):
        """Los días que aguanta. Cero, no caduca."""
        x = INGREDIENTES.get(ing) or {}
        return max(0, int(num(x, "caduca") if "caduca" in x else num(self.producto(ing), "caduca")))

    def precio_racion(self, ing, prov=None):
        """Lo que cuesta una ración al por mayor, hoy y con ese proveedor."""
        x = INGREDIENTES.get(ing) or {}
        base = num(x, "precio") or num(self.producto(ing), "precio", 1)
        varia = AJ("precio_varia_pct") if self.completo() else 0
        hoy = 1 + random.Random(f"{self.j.semilla}-{self.p.dia}-{ing}-cocina").uniform(-varia, varia) / 100.0
        pct = num(prov, "precio_pct", 100) / 100.0 if prov and self.completo() else 1.0
        return max(0.01, base * AJ("mayoreo_pct") / 100.0 / self.raciones_de(ing) * hoy * pct)

    def uso(self, l, todos=False):
        """{ingrediente: qué parte de los platos lo lleva}, de 0 a 1."""
        platos = self.platos(l, todos)
        out = {}
        for x in platos:
            for i in PLATOS[x["id"]]:
                out[i] = out.get(i, 0) + 1.0 / len(platos)
        return out

    def tope(self, l, ing, uso=None):
        """Las raciones de un ingrediente que caben en la cocina."""
        return int(math.ceil(dependiente.AJ("genero_tope") * AJ("raciones_unidad") * (self.uso(l) if uso is None else uso).get(ing, 0)))

    # ------------------------------------------------------------------ lo que hay en la cocina
    def cocina(self, l):
        """Lo que guarda la cocina de un negocio tuyo. La primera vez (también en una partida de antes) empieza con género."""
        st = self.st().locales
        c = st.get(l.id)
        if not isinstance(c, dict):
            c = st[l.id] = {"lotes": [], "visto": {}, "fuera": [], "prov": PROVEEDORES[0]["id"] if PROVEEDORES else "", "repone": "opciones", "propio": False}
            for i, parte in self.uso(l).items():
                self._meter(c, i, math.ceil(dependiente.AJ("genero_tope") * AJ("raciones_unidad") * parte * AJ("inicio_pct") / 100.0), AJ("calidad_serie"))
            e = self._estado(l)
            g = e.setdefault("genero", {})
            for s in (self.mostrador(l) or {}).get("secciones") or [] if self._mostrador_clase(l) is None else []:
                g.setdefault(s["id"], dependiente.AJ.entero("genero_tope"))
            self._apuntar(l, e, c)
        return c

    def _estado(self, l):
        return locales.estado(self.p, l) or locales.estado_comprado(self.p, l)

    def _meter(self, c, ing, n, cal, frescura=0, cad=None):
        n = int(n)
        if n <= 0:
            return
        dias = self.caduca(ing)
        cad = int(cad) if cad is not None else self.p.dia + max(1, dias + int(frescura)) if dias else 0
        x = next((x for x in c["lotes"] if (x["id"], x["cad"], x["cal"]) == (ing, cad, int(cal))), None)
        if x is not None:
            x["n"] = int(x["n"]) + n
        else:
            c["lotes"].append({"id": ing, "n": n, "cad": cad, "cal": int(cal)})

    def raciones(self, l, ing):
        return sum(int(x["n"]) for x in self.cocina(l)["lotes"] if x["id"] == ing)

    def caducados(self, l, margen=0):
        """Los lotes que ya no deberían servirse."""
        if not self.completo():
            return []
        return [x for x in self.cocina(l)["lotes"] if x["cad"] and self.p.dia - margen > x["cad"]]

    def falta_para(self, l, plato):
        """Los nombres de los ingredientes que faltan para un plato de un negocio tuyo. Vacío, se puede servir o no es de la cocina."""
        if not self.lleva(l) or str(plato) not in PLATOS or not any(x["id"] == str(plato) for x in self.platos(l, True)):
            return []
        return [self.nombre_ing(i) for i in PLATOS[str(plato)] if self.raciones(l, i) <= 0]

    def se_sirven(self, l):
        return [x for x in self.platos(l) if not self.falta_para(l, x["id"])]

    def unidades(self, l):
        """Lo que hay en la cocina contado como los demás estantes: los platos que salen antes de que falte algo."""
        uso = self.uso(l)
        if not uso or not self.se_sirven(l):
            return 0
        platos = min(self.raciones(l, i) / parte for i, parte in uso.items())
        return max(1, min(dependiente.AJ.entero("genero_tope"), int(platos / AJ("raciones_unidad") + 0.5)))

    def _apuntar(self, l, e, c):
        """Pone en el estante de la cocina lo que dan los ingredientes, y recuerda lo que ha puesto."""
        u = self.unidades(l)
        g = e.setdefault("genero", {})
        for sid in self._secciones(l):
            g[sid] = u
            c["visto"][sid] = u

    def _mirar(self, l, e):
        """Lo que han movido otros en el estante de la cocina desde la última vez: un reparto, un almacén, la política o tú
        detrás del mostrador. Lo que sobra se reparte entre los ingredientes que más faltan; lo que falta, se ha servido."""
        c = self.cocina(l)
        for sid in self._secciones(l):
            hay, visto = int((e.get("genero") or {}).get(sid, 0)), int(c["visto"].get(sid, 0))
            if hay > visto:
                for i, parte in self.uso(l).items():
                    quiere = int(math.ceil(hay * AJ("raciones_unidad") * parte))
                    self._meter(c, i, quiere - self.raciones(l, i), AJ("calidad_serie"))
            for _ in range(visto - hay):
                listos = self.se_sirven(l)
                if listos:
                    self._gastar(l, random.choice(listos)["id"])
        self._apuntar(l, e, c)
        return c

    def _gastar(self, l, plato, n=1):
        return self._gastar_de(self.cocina(l), PLATOS.get(str(plato), ()), n)

    def _gastar_de(self, c, ingredientes, n):
        """Gasta n raciones de cada ingrediente, lo que antes caduca primero. Devuelve (calidad media, si llevaba algo caducado).
        Con n a cero no gasta, pero dice cómo está lo que toca usar."""
        cal, malo, k = 0.0, False, 0
        for i in ingredientes:
            queda = n
            for x in sorted((x for x in c["lotes"] if x["id"] == i), key=lambda x: x["cad"] or 10 ** 9):
                toma = min(queda, int(x["n"]))
                x["n"] = int(x["n"]) - toma
                queda -= toma
                pasado = self.completo() and bool(x["cad"]) and self.p.dia > x["cad"]
                malo = malo or (pasado and (toma > 0 or n == 0))
                peso = toma if n else 1
                cal += 0 if pasado else float(x["cal"]) * peso
                k += peso
                if queda <= 0:
                    break
        c["lotes"] = [x for x in c["lotes"] if int(x["n"]) > 0]
        return (cal / k if k else AJ("calidad_serie")), malo

    def gastar_ingredientes(self, l, ingredientes, n):
        """Gasta n raciones de cada ingrediente para algo que no es de la carta (encargos_comida.py). Devuelve su calidad media."""
        c = self._mirar(l, self._estado(l))
        cal, _ = self._gastar_de(c, ingredientes, n)
        self._apuntar(l, self._estado(l), c)
        return cal

    def calidad_serie(self):
        return AJ("calidad_serie")

    # ------------------------------------------------------------------ servir
    def vender(self, l, e, sec, d, rng=random, unidad=None):
        """Un cliente pide algo de esta sección. None si no es de la cocina; "" si se le ha servido; si no, el plato que faltaba.
        unidad: lo que gasta cada venta con la escala realista (afluencia.py), en unidades del estante; sin ella, una ración."""
        if not self.es_cocina(l, sec):
            return None
        c = self._mirar(l, e)
        platos = self.platos(l)
        if not platos:
            return sec["nombre"]
        x = rng.choice(platos)
        if self.falta_para(l, x["id"]):
            otros = self.se_sirven(l)
            if not otros or rng.random() * 100 >= AJ("otro_plato_pct"):
                return x["nombre"]
            x = rng.choice(otros)
        gasta = 1.0 if unidad is None else unidad * AJ("raciones_unidad") + float(c.get("resto", 0))
        cal, malo = self._gastar(l, x["id"], int(gasta))
        c["resto"] = round(gasta - int(gasta), 4) if unidad is not None else c.get("resto", 0)
        c["n"] = int(c.get("n", 0)) + 1
        c["suma"] = round(float(c.get("suma", 0)) + cal, 1)
        self._stat("platos", 1)
        if malo and rng.random() * 100 < AJ("queja_caducado_pct"):
            d["q"] += 1
        elif self.completo() and cal >= AJ("buena") and rng.random() * 100 < AJ("elogio_pct"):
            d["e"] += 1
        self._apuntar(l, e, c)
        return ""

    def servido_a_ti(self, l, plato):
        """Comes en tu propio negocio: también gasta."""
        if self.lleva(l) and str(plato) in PLATOS and not self.falta_para(l, plato):
            self._mirar(l, self._estado(l))
            self._gastar(l, plato)
            self._apuntar(l, self._estado(l), self.cocina(l))

    def factor(self, l):
        """Lo que multiplica lo que da el negocio: la calidad de lo que se ha servido hoy y una carta a la que le has quitado platos."""
        if not self.lleva(l):
            return 1.0
        f = 1.0
        todos = len(self.platos(l, True))
        if todos:
            f -= AJ("variedad_pct") / 100.0 * (1 - len(self.platos(l)) / float(todos))
        c = self.cocina(l)
        if self.completo() and c.get("n"):
            f += AJ("calidad_pct") / 100.0 * (float(c["suma"]) / c["n"] - AJ("calidad_serie")) / 50.0
        return max(0.0, f)

    def calidad(self, l):
        """La calidad media de lo que hay en la cocina, de 0 a 100."""
        lotes = self.cocina(l)["lotes"]
        n = sum(int(x["n"]) for x in lotes)
        return int(round(sum(int(x["n"]) * (0 if x in self.caducados(l) else x["cal"]) for x in lotes) / n)) if n else 0

    def _stat(self, que, n):
        s = self.st()
        s.stats = dict(s.stats or {}, **{que: int((s.stats or {}).get(que, 0)) + int(n)})

    # ------------------------------------------------------------------ comprar
    def en_camino(self, l, ing=None):
        """Las raciones que ya vienen de camino. Un pedido de toda la sección cuenta como que viene de todo."""
        total = 0
        for r in self.p.sis.clientela.en_camino(l):
            total += sum(int(x[1]) for x in r.get("cocina") or [] if ing is None or x[0] == ing)
            if any(s in (r.get("llenar") or {}) or s in (r.get("sumar") or {}) for s in self._secciones(l)):
                total += int(dependiente.AJ("genero_tope") * AJ("raciones_unidad"))
        return total

    def lo_que_falta(self, l):
        """{ingrediente: raciones} para dejar la cocina llena, sin lo que ya viene."""
        uso = self.uso(l)
        out = {i: self.tope(l, i, uso) - self.raciones(l, i) - self.en_camino(l, i) for i in uso}
        return {i: n for i, n in out.items() if n > 0}

    def coste(self, l, pedido, urgente=False):
        prov = proveedor(self.cocina(l).get("prov"))
        n = sum(k * self.precio_racion(i, prov) for i, k in pedido.items())
        n = max(1, int(round(n))) if pedido else 0
        return self.p.sis.clientela.precio_urgente(n) if urgente else n

    def pedir(self, l, pedido, urgente=False, callado=False, rng=random):
        """Pide {ingrediente: raciones} al proveedor del local. Paga la caja del local y, si no llega, tú. True si se ha pedido."""
        p, cl = self.p, self.p.sis.clientela
        pedido = {i: int(n) for i, n in pedido.items() if int(n) > 0}
        if not pedido:
            if not callado:
                p.app.son("menu_borde")
                p.app.decir(AJ.frase("frases_lleno", local=l.nombre), True)
            return False
        total = self.coste(l, pedido, urgente)
        de = cl._pagar_genero(l, total)
        if not de:
            if not callado:
                p.app.son("error")
            p.decir(AJ.frase("frases_sin_dinero", local=l.nombre, euros=euros(total)), not callado)
            return False
        prov = proveedor(self.cocina(l).get("prov")) if self.completo() else {}
        cosas, perdidas = [], 0
        for i, n in pedido.items():
            llega = n
            if rng.random() * 100 < num(prov, "falla_pct"):
                llega = n // 2
                perdidas += n - llega
            if llega:
                cosas.append([i, llega, int(num(prov, "calidad", AJ("calidad_serie"))), int(num(prov, "frescura"))])
        n = sum(pedido.values())
        devuelto = int(total * perdidas / float(n))               # lo que no traía no se cobra
        if devuelto:
            self.j.banco += devuelto
        if cl.con_repartidor():
            cl.reparto_cocina(l, cosas, urgente, total)
            clave = "frases_pedido_urgente" if urgente else "frases_pedido"
        else:
            self.llega(l, self._estado(l), cosas)
            clave = "frases_pedido_ya"
        if callado:
            p.decir(AJ.frase("frases_repone_caja" if de == "caja" else "frases_repone_tuyo", local=l.nombre, euros=euros(total)))
        else:
            p.son("reponer", cat="interfaz", vol=0.5)
            p.app.decir(AJ.frase(clave, local=l.nombre, n=n, euros=euros(total)), True)
        if perdidas:
            self._avisa(AJ.frase("frases_falta_pedido", local=l.nombre, n=perdidas))
        return True

    def llega(self, l, e, cosas):
        """Llega un reparto con ingredientes: [[id, raciones, calidad, días de más o de menos que aguanta]]."""
        c = self._mirar(l, e)
        for i, n, cal, frescura in cosas:
            self._meter(c, str(i), n, cal, frescura)
        c["caidos"] = [x for x in c.get("caidos") or [] if self.falta_para(l, x)]
        self._apuntar(l, e, c)

    # ------------------------------------------------------------------ lo tuyo: la granja, la pesca y lo que llevas
    def de_granja(self, l, falta=None):
        """[(entrada de la cesta, lotes, ingrediente, raciones)]: lo de tu granja que le hace falta a esta cocina."""
        dc = self.p.sis.despensa_campo
        falta = dict(self.lo_que_falta(l) if falta is None else falta)
        out = []
        for e, hay in dc.entradas():
            pid = str(e.get("producto") or e["id"])
            i = next((i for i in falta if falta[i] > 0 and (self.producto(i) or {}).get("id") == pid), None)
            if i is None:
                continue
            por_lote = max(1, int(num(e, "da", 1))) * self.raciones_de(i)
            n = min(hay, falta[i] // por_lote)
            if n > 0:
                out.append((e, n, i, n * por_lote))
                falta[i] -= n * por_lote
        return out

    def traer_granja(self, l, callado=False):
        """Lo de tu granja que hace falta va a la cocina con el repartidor, pagando solo el porte. Devuelve las raciones."""
        p, dc, cl = self.p, self.p.sis.despensa_campo, self.p.sis.clientela
        lista = self.de_granja(l)
        if not lista:
            if not callado:
                p.app.son("menu_borde")
                p.app.decir(AJ.frase("frases_propio_nada"), True)
            return 0
        porte = AJ.entero("porte_propio") if cl.con_repartidor() else 0
        if porte and not cl._pagar_genero(l, porte):
            if not callado:
                p.app.son("error")
                p.app.decir(AJ.frase("frases_sin_dinero", local=l.nombre, euros=euros(porte)), True)
            return 0
        cosas = []
        for e, n, i, total in lista:
            hechos = dc._tomar(e, n)
            if hechos > 0:
                cosas.append([i, total // n * hechos, AJ.entero("calidad_propia"), 0])
        n = sum(x[1] for x in cosas)
        if not n:
            return 0
        if cl.con_repartidor():
            cl.reparto_cocina(l, cosas, False, 0)
        else:
            self.llega(l, self._estado(l), cosas)
        self._stat("propio", n)
        texto = AJ.frase("frases_propio", local=l.nombre, n=n, lista=junta(self.nombre_ing(x[0]) for x in cosas))
        if callado:
            p.decir(texto)
        else:
            p.son("carga_cajas", cat="interfaz", vol=0.5)
            p.app.decir(texto, True)
        return n

    def _de_pesca(self, i, pez):
        """¿Sirve esta captura para este ingrediente? La fresca para lo que diga «fresca» y cada conserva para lo suyo; la de
        veda, para ninguno."""
        de = (INGREDIENTES.get(i) or {}).get("pesca") or []
        return not pez.get("veda") and num(pez, "valor") > 0 and str(pez.get("conservera") or "fresca") in de

    def de_encima(self, l):
        """[(ingrediente, raciones, lista de donde sale, lo que sale)]: lo que llevas encima y vale para esta cocina."""
        falta = self.lo_que_falta(l)
        out = []
        for pez in list(self.j.pescado):
            i = next((i for i in falta if falta[i] > 0 and isinstance(pez, dict) and self._de_pesca(i, pez)), None)
            if i is not None:
                n = max(1, int(num(pez, "valor") / AJ("pesca_valor_racion")))
                out.append((i, n, self.j.pescado, pez))
                falta[i] -= n
        for lote in list(self.p.encima()):
            i = next((i for i in falta if falta[i] > 0 and not lote.get("plato") and (self.producto(i) or {}).get("id") == lote.get("id")), None)
            if i is not None:
                n = int(lote["n"]) * self.raciones_de(i)
                out.append((i, n, self.j.encima, lote))
                falta[i] -= n
        return out

    def dejar_encima(self, l):
        p = self.p
        lista = self.de_encima(l)
        if not lista:
            p.app.son("menu_borde")
            p.app.decir(AJ.frase("frases_dejas_nada"), True)
            return 0
        c, total = self._mirar(l, self._estado(l)), 0
        for i, n, origen, x in lista:
            origen[:] = [y for y in origen if y is not x]
            self._meter(c, i, n, AJ("calidad_propia" if origen is self.j.pescado else "calidad_compra"), cad=int(x.get("cad") or 0) or None)
            total += n
        self._apuntar(l, self._estado(l), c)
        self._stat("propio", total)
        p.son("carga_cajas", cat="interfaz", vol=0.5)
        p.app.decir(AJ.frase("frases_dejas", n=total, lista=junta(sorted({self.nombre_ing(x[0]) for x in lista}))), True)
        return total

    # ------------------------------------------------------------------ las horas y los días
    def _al_tiempo(self, minutos, dt=0.0):
        """Cada hora, después de los clientes: se mira lo que queda en cada cocina."""
        hora = clientela._minuto(self.p) // 60
        if getattr(self, "_hora", None) == hora or not self.si():
            return
        self._hora = hora
        for l, e in self.negocios():
            if getattr(self.p, "_local", None) is l and len(self.p.app.pila) > 1:
                continue                                       # estás tú en el mostrador o en el menú
            self._mirar(l, e)
            self.repasar(l)

    def escasos(self, l):
        """Los ingredientes de los que queda poco y no vienen de camino."""
        uso = self.uso(l)
        return [i for i in uso if self.raciones(l, i) <= self.tope(l, i, uso) * AJ("poco_pct") / 100.0 and not self.en_camino(l, i)]

    def repone_solo(self, l):
        """¿Repone el encargado esta cocina sin preguntarte? Lo que digas en el local y, si no, lo de Opciones."""
        cl = self.p.sis.clientela
        que = self.cocina(l).get("repone", "opciones")
        if que == "tu" or not cl.atendido(l) or self.p.sis.almacenes.gestionado(l.id):
            return False                                       # con política de reposición, la lleva gestion_locales.py
        return que == "encargado" or self.p.cfg["clientela_repone"] == "solo"

    def repasar(self, l):
        """Lo que se acaba: lo pide el encargado, te llama o se avisa; y los platos que dejan de servirse."""
        c = self.cocina(l)
        escasos = self.escasos(l)
        if escasos and self.repone_solo(l):
            if c.get("propio"):
                self.traer_granja(l, callado=True)
            falta = self.lo_que_falta(l)
            if falta and (c.get("sin_dinero") != self.p.dia) and not self.pedir(l, falta, callado=True):
                c["sin_dinero"] = self.p.dia                   # se dice una vez al día
            escasos = self.escasos(l)
        caidos = [x for x in self.platos(l) if self.falta_para(l, x["id"])]
        nuevos = [x for x in caidos if x["id"] not in (c.get("caidos") or [])]
        c["caidos"] = [x["id"] for x in caidos]
        que = self.p.cfg["cocina_avisos"]
        if nuevos and que != "no":
            falta = sorted({f for x in nuevos for f in self.falta_para(l, x["id"])})
            self._avisa(AJ.frase("frases_plato_cae", local=l.nombre, platos=junta(self._recorta(x["nombre"].lower() for x in nuevos)), lista=junta(self._recorta(falta))))
        elif escasos and que == "todos" and c.get("avisado") != self.p.dia:
            c["avisado"] = self.p.dia
            self._avisa(AJ.frase("frases_poco", local=l.nombre, lista=junta(self._recorta(self.nombre_ing(i) for i in escasos))))
        if nuevos and c.get("repone", "opciones") == "opciones":
            sid = next(iter(self._secciones(l)), None)
            if sid and not self.repone_solo(l):
                self.p.sis.clientela._agotado(l, self._estado(l), {"id": sid, "nombre": tr("la cocina")})      # te llama, si es lo que dicen las Opciones

    def _recorta(self, nombres):
        nombres = list(nombres)
        n = AJ.entero("avisa_lista")
        return nombres if len(nombres) <= n else nombres[:n] + [tr("{n} más").format(n=len(nombres) - n)]

    def _avisa(self, t):
        self.p.sis.movil.notificar(t)
        self.p.decir(t)

    def tirar(self, l, callado=False):
        """Lo caducado, a la basura o a tu compostador. Devuelve las raciones."""
        malos = self.caducados(l)
        if not malos:
            return 0
        c = self.cocina(l)
        c["lotes"] = [x for x in c["lotes"] if x not in malos]
        n = sum(int(x["n"]) for x in malos)
        self._stat("tirado", n)
        self.p.sis.despensa_campo.sobras(max(1, n // max(1, AJ.entero("raciones_producto"))))
        self._apuntar(l, self._estado(l), c)
        t = AJ.frase("frases_tirado", local=l.nombre, n=n, lista=junta(self._recorta(sorted({self.nombre_ing(x["id"]) for x in malos}))))
        if callado:
            self._avisa(t)
        else:
            self.p.app.son("cesta", tono=0.75, vol=0.6)
            self.p.app.decir(t, True)
        return n

    def inspeccion(self, l):
        """Sanidad mira la cocina (negocios_vivos.al_cerrar_dia): con género caducado de más de un día, multa. Devuelve lo que
        baja la nota, o None si está en regla."""
        if not self.lleva(l) or not self.caducados(l, 1):
            return None
        self.j.banco -= AJ.entero("multa_caducado")
        self._avisa(AJ.frase("frases_inspeccion", local=l.nombre, euros=euros(AJ.entero("multa_caducado"))))
        return AJ("nota_caducado")

    def _al_dia(self, dia):
        if not self.si():
            return
        for l, e in self.negocios():
            c = self.cocina(l)
            c.pop("n", None)
            c.pop("suma", None)
            if self.p.sis.clientela.atendido(l):
                self.tirar(l, callado=True)                    # sin nadie que trabaje allí, lo caducado se queda hasta que vayas

    # ------------------------------------------------------------------ lo que ven los demás
    def con_coste(self, l, secs):
        """Las secciones de un mostrador con lo que cuesta su cocina al por mayor: lo que valen sus ingredientes (locales.py)."""
        if not self.lleva(l):
            return secs
        cocinas = self._secciones(l)
        if not cocinas:
            return secs
        uso = self.uso(l, True)
        unidad = AJ("raciones_unidad") * sum(parte * self.precio_racion(i) for i, parte in uso.items())
        return [(s, [dict(a, coste=unidad) for a in arts]) if s["id"] in cocinas else (s, arts) for s, arts in secs]

    def estado_txt(self, l):
        platos, listos = self.platos(l), self.se_sirven(l)
        t = tr("se sirven {a} de {b} platos").format(a=len(listos), b=len(platos))
        escasos = self.escasos(l)
        if escasos:
            t += ". " + tr("Queda poco de {lista}").format(lista=junta(self._recorta(self.nombre_ing(i) for i in escasos)))
        if self.completo():
            t += ". " + tr("Calidad del género, {n} de 100").format(n=self.calidad(l))
            if self.caducados(l):
                t += ". " + tr("Hay género caducado")
        return t


    def donde_tengo(self):
        """Lo que hay en cada cocina, para «Dónde tengo» (donde_tengo.py)."""
        out = []
        for l, _ in self.negocios():
            ids = sorted({x["id"] for x in self.cocina(l)["lotes"]}, key=self.nombre_ing)
            out.append(Sitio(tr("La cocina de {local}").format(local=l.nombre),
                             [tr("{cosa}: {n} raciones").format(cosa=self.nombre_ing(i).capitalize(), n=self.raciones(l, i)) for i in ids], l))
        return out


def opciones(lista_p, D):
    """Las entradas de Opciones, en Vida, reputación y consecuencias."""
    return [
        lista_p("cocina_negocios", tr("El género de tus bares y restaurantes"),
                {"no": tr("como antes, sin ingredientes"), "sencillo": tr("sencillo, por ingredientes"), "completo": tr("completo, con calidad y caducidad")},
                tr("En tus negocios de comida, cada plato de la carta lleva sus ingredientes. Con sencillo, que es lo de serie, cada plato servido los gasta, te avisan cuando "
                   "queda poco, y lo que no se puede hacer deja de servirse: se van clientes y esa noche el negocio da menos. Se repone en el local, por el móvil o lo hace "
                   "tu encargado, según Cuando se acaba el género. Con completo, además, lo fresco caduca, eliges proveedor por precio y calidad, y Sanidad puede multarte "
                   "por lo caducado. Con como antes, los estantes de siempre, y los restaurantes se reponen solos. Hace falta La clientela de tus negocios. Solo jugando sin conexión."),
                depende=D("clientela_negocios", cuando=lambda c: c["clientela_negocios"] != "no")),
        lista_p("cocina_avisos", tr("Avisos de tus cocinas"),
                {"todos": tr("cuando queda poco y cuando cae un plato"), "platos": tr("solo cuando cae un plato"), "no": tr("ninguno")},
                tr("Qué te dice la cocina de tus negocios: que queda poco de algo, una vez al día por negocio, y que un plato deja de servirse. Con ninguno, lo miras tú en el "
                   "local o en el móvil, en Las cocinas de tus negocios."),
                depende=D("cocina_negocios", cuando=lambda c: c["cocina_negocios"] != "no")),
    ]
