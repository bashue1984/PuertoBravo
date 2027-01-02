"""La protección por piezas: chalecos, cascos y protecciones de brazos y de piernas, cada prenda con su zona, lo que aguanta,
lo que pesa, si se ve y su precio (issue 312).

- Hay cuatro zonas (cuerpo, cabeza, brazos y piernas) y en cada una se lleva una prenda. El golpe lo para, sobre todo, la de
  la zona en la que cae (heridas.py dice dónde); las demás ayudan algo, con su «resto». El casco quita, además, casi todo el
  daño de más de un golpe en la cabeza, y una protección de brazos o de piernas evita muchas veces la herida.
- Se compran, se reparan, se ponen y se quitan en las armerías; ponérselas y quitárselas, también en el inventario. Lo que
  llevas quitado pesa igual, pero no se ve; en el armario de casa ni pesa ni te lo quitan.
- Reparar cuesta según el daño. Desde la tercera reparación, la prenda aguanta menos cada vez, hasta que conviene otra.
- El peso, a partir de lo que se lleva sin notarlo, frena, cansa y se oye al ir con sigilo.
- Lo que se ve llama la atención: de la policía, que se fija más en ti (vigilancia.py), y de la gente; con «realista», en
  algunos sitios no te dejan pasar. A quien es agente, no.
- Algunos enemigos llevan casco: lo dicen los tipos de enemigo de los datos (gente.json, «casco»).

Opciones, en Dificultad: «proteccion_modo» (por piezas, o sencilla: un solo número que para lo mismo en todas partes),
«proteccion_reparar», «proteccion_peso», «proteccion_vista» y «enemigos_casco». En un servidor, el servidor lleva la cuenta
con j.blindaje, que es la suma; allí no hay miradas de la gente ni enemigos con casco.

Las prendas están en los datos (vida.json, protecciones) y los números y las frases en la sección proteccion_piezas del
mismo archivo; las dos, en el editor. Subsistema p.sis.proteccion; lo que se guarda, en j.proteccion (estado_proteccion.py).
"""
import random

from .ajustes import Ajustes, quien_es
from . import progreso_protegido as PP, retransmisiones, traje_orbital
from .donde_tengo import Sitio
from .estado_proteccion import ZONAS, nueva, leer
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("proteccion_piezas", {
    "para_pct": 80, "resto_cuerpo": 40, "herida_evita_pct": 75, "avisa_pct": 35,
    "reparar_pct": 60, "reparar_min": 10, "reparar_sin_perder": 2, "reparar_pierde_pct": 10, "reparar_suelo_pct": 40, "reparar_conviene_pct": 60,
    "peso_libre": 4, "velocidad_kilo": 2, "velocidad_suelo": 65, "cansancio_kilo": 5, "ruido_kilo": 0.15, "peso_suave_pct": 50,
    "policia_metros": 14, "policia_pct": 10, "policia_espera": 240, "policia_vigila": 5,
    "gente_metros": 7, "gente_pct": 8, "gente_espera": 180, "gente_vigila": 1, "vista_suave_pct": 40,
    "casco_aguanta": 25, "casco_para_pct": 50, "casco_muchos_pct": 30,
}, {
    "frases_rota": [tr("{pieza}: ya no aguanta más.")],
    "frases_queda_poco": [tr("{pieza}: le queda poco.")],
    "frases_conviene": [tr("«Esto ya está muy remendado. Te conviene comprarte otra cosa», te dice el armero.")],
    "frases_policia": [tr("Un agente te mira de arriba abajo y se detiene en lo que llevas puesto: {pieza}. Lo apunta en su libreta."),
                       tr("Desde la acera de enfrente, un agente se fija en lo que llevas puesto: {pieza}. Habla por la emisora sin quitarte ojo.")],
    "frases_gente": [tr("Alguien se cambia de acera al verte así: {pieza}."), tr("Dos personas cuchichean a tu paso: «¿Has visto lo que lleva puesto? ¿Adónde irá así?»."),
                     tr("Una madre coge de la mano a su hijo y aprieta el paso al verte llegar.")],
    "frases_puerta": [tr("En la puerta te paran: «Así no se entra. Quítate eso». Se refiere a esto: {pieza}. Te lo quitas desde el inventario, en el móvil.")],
    "frases_casco": [tr("{nombre} lleva casco: le para una parte de cada golpe.")],
    "frases_casco_roto": [tr("Le has roto el casco: {nombre} ya no lleva protección.")],
    "tipos_puerta": ["banco", "joyeria", "casino", "club", "museo"],
    "sonidos_poner": ["proteccion_poner"], "sonidos_rota": ["proteccion_rota"], "sonidos_reparar": ["chapa_martillo"], "sonidos_casco": ["casco_rebota"],
}, cero=("resto_cuerpo", "herida_evita_pct", "avisa_pct", "reparar_min", "reparar_sin_perder", "reparar_pierde_pct", "peso_libre", "velocidad_kilo", "cansancio_kilo", "ruido_kilo",
         "policia_pct", "policia_vigila", "gente_pct", "gente_vigila", "casco_para_pct", "casco_muchos_pct"))
REFUERZOS = "refuerzos"                                         # los de la ropa: van cosidos, no se quitan ni se reparan
ZONA_DE = {"cabeza": "cabeza", "brazo": "brazos", "pierna": "piernas"}      # la zona de un golpe (heridas.py) y la de la prenda
ZONAS_TXT = {"cuerpo": tr("para el cuerpo"), "cabeza": tr("para la cabeza"), "brazos": tr("para los brazos"), "piernas": tr("para las piernas")}
CADA = 3.0                                                      # cada cuántos segundos se mira si alguien se fija en ti
CERCA = 25.0                                                    # con un enemigo a menos metros no da tiempo a cambiarse
_AZAR = random.Random()                                         # sus tiradas no tocan el azar del resto del juego


def _numero(d, clave, serie):
    """Un número de la ficha de una prenda; lo que falte o venga mal, lo de serie."""
    v = d.get(clave)
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0 else float(serie)


def _peso_txt(kilos):
    if kilos < 0.5:
        return tr("no pesa casi nada")
    n = round(kilos, 1)
    return tr("pesa 1 kilo") if n == 1 else tr("pesa {n} kilos").format(n=f"{n:g}".replace(".", ","))


@registrar
class Proteccion(Subsistema):
    nombre = "proteccion"

    def conectar(self, eventos):
        self._t = 0.0
        self._sanas = ()                                         # las zonas que paraban algo antes del último golpe
        self._policia = self._gente = 0.0                        # hasta cuándo no se vuelven a fijar en ti
        eventos.escuchar("tiempo", self._al_tiempo)

    def st(self):
        return self.j.proteccion

    def piezas(self):
        """¿Se juega por piezas? Si no, la protección es un solo número."""
        if self.p.cfg["proteccion_modo"] == "sencilla":
            return False
        self._separar()
        return True

    def _separar(self):
        """Un equipo completo comprado con la protección sencilla es una sola prenda: por piezas, cada una a su zona."""
        st = self.st()
        x = st.puesta.get("cuerpo")
        partes = self.partes(x["id"]) if x is not None else []
        if not partes:
            return
        queda = x["estado"] / x["max"]
        del st.puesta["cuerpo"]
        for ident in partes:
            zona, y = self.zona(ident), self._nueva(ident)
            y["estado"], y["rep"] = y["max"] * queda, x["rep"]
            if zona in st.puesta:
                st.encima.append(st.puesta[zona])
            st.puesta[zona] = y

    # ------------------------------------------------------------------ las prendas
    def catalogo(self):
        """Las que se venden. El chaleco antibalas es también un objeto de tienda: su nombre, su precio y su descripción
        son los de los objetos, y si las protecciones no lo traen, se añade."""
        lista = [x for x in self.p.datos.get("protecciones") or [] if isinstance(x, dict) and x.get("id")]
        o = next((x for x in self.p.datos["objetos"] if x["id"] == "chaleco"), None)
        if o is not None:
            suyo = {k: o[k] for k in ("nombre", "precio", "desc") if k in o}
            if any(x["id"] == "chaleco" for x in lista):
                return [dict(x, **suyo) if x["id"] == "chaleco" else x for x in lista]
            lista.insert(0, dict(suyo, id="chaleco", blindaje=100, peso=3, se_ve=True))
        return lista

    def ficha(self, ident):
        if ident == REFUERZOS:
            return {"id": ident, "nombre": tr("Refuerzos de la ropa"), "peso": 0}
        return next((x for x in self.catalogo() if x["id"] == ident), None) or {"id": ident, "nombre": tr("Protección")}      # de un mod que ya no está

    def nombre_de(self, ident):
        return self.ficha(ident).get("nombre") or tr("Protección")

    def partes(self, ident):
        """Las prendas de un equipo completo; vacía, si es una sola."""
        return [i for i in self.ficha(ident).get("piezas") or [] if any(x["id"] == i and not x.get("piezas") for x in self.catalogo())]

    def zona(self, ident):
        z = self.ficha(ident).get("zona")
        return z if z in ZONAS else "cuerpo"

    def aguanta(self, ident):
        return max(1.0, _numero(self.ficha(ident), "blindaje", 100))

    def _nueva(self, ident):
        return nueva(ident, self.aguanta(ident))

    def nuevas(self, ident):
        """Recién compradas: la prenda o, si es un equipo completo, cada una de las suyas."""
        return [self._nueva(i) for i in (self.partes(ident) if self.piezas() else []) or [ident]]

    def estado_de(self, x):
        return self._estado_de(x)

    def _se_ve(self, ident):
        return bool(self.ficha(ident).get("se_ve"))

    def visibles(self):
        """Las prendas puestas que se ven, si se juega por piezas."""
        return [x for x in self.st().puesta.values() if self._se_ve(x["id"])] if self.piezas() else []

    def _estado_de(self, x):
        if x["estado"] <= 0:
            return tr("ya no para nada")
        if x["estado"] >= x["max"] - 0.5:
            return tr("en perfecto estado, aguanta {n}").format(n=int(round(x["max"])))
        return tr("aguanta {n} de {total}").format(n=max(1, int(x["estado"])), total=int(round(x["max"])))

    def _detalle(self, ident):
        """Lo que hace la prenda, para la tienda y para F1."""
        f = self.ficha(ident)
        partes = self.partes(ident)
        if partes:
            return tr("Son estas prendas, cada una a su zona: {lista}. En total, aguanta {n} y {peso}.").format(
                lista=", ".join(self.nombre_de(i).lower() for i in partes), n=int(sum(self.aguanta(i) for i in partes)), peso=_peso_txt(sum(self._peso(i) for i in partes)))
        t = tr("Es {zona}: aguanta {n}, {peso} y {vista}.").format(zona=ZONAS_TXT[self.zona(ident)], n=int(self.aguanta(ident)), peso=_peso_txt(self._peso(ident)),
                                                                  vista=tr("se ve") if f.get("se_ve") else tr("no se nota que lo llevas"))
        if _numero(f, "cabeza", 0) > 0:
            t += " " + tr("De lo que duele de más un golpe en la cabeza, quita el {n} por ciento.").format(n=int(_numero(f, "cabeza", 0)))
        return t

    # ------------------------------------------------------------------ parar los golpes
    def _absorbe(self, x, en_su_zona):
        """La parte del golpe que para una prenda, de 0 a 1, según caiga o no en su zona."""
        f = self.ficha(x["id"])
        if en_su_zona:
            return min(100.0, _numero(f, "absorbe", AJ("para_pct"))) / 100.0
        return min(100.0, _numero(f, "resto", AJ("resto_cuerpo") if self.zona(x["id"]) == "cuerpo" else 0)) / 100.0

    def parar(self, dano, zona=None):
        """combate.danar_jugador: el golpe cae en «zona» (heridas.zona_golpe; None, en el cuerpo). Devuelve el daño que pasa.
        Nunca se para más de «para_pct» de un golpe, lleves lo que lleves."""
        st = self.st()
        piezas = self.piezas()
        antes = {z: x["estado"] for z, x in st.puesta.items()}
        self._sanas = tuple(z for z, n in antes.items() if n > 0)
        blindaje = self.j.blindaje
        if blindaje <= 0:
            return dano
        tope = dano * AJ("para_pct") / 100.0
        if PP.fusion_actual(self.p) is not None:
            # El blindaje fusionado es del cuerpo y también protege al guardar las prendas.
            return dano - (tope if PP.blindaje_infinito(self.p) else min(blindaje, tope))
        protegido = PP.minimo(self.p, "blindaje") is not None
        conservar = protegido or self.p.truco("proteccion_duradera")
        if not piezas or not self.p.sis.heridas.si("heridas_zonas"):      # sin zonas, todo lo que llevas para en todas partes
            parado = min(st.total(), tope)
            if not conservar:
                st.quitar(parado)
        else:
            suya = ZONA_DE.get(zona, "cuerpo")
            parado = 0.0
            for z in sorted(self._sanas, key=lambda z: z != suya):
                x = st.puesta[z]
                n = min(x["estado"], (dano - parado) * self._absorbe(x, z == suya), tope - parado)
                if not conservar:
                    x["estado"] = x["estado"] - n if x["estado"] - n > 1e-6 else 0.0
                parado += n
        if protegido:
            return dano - min(tope, parado + max(0.0, blindaje - st.total()))
        if piezas:
            self._avisar_gasto(antes)
        elif st.total() <= 0:
            self.p.son(AJ.sonido("sonidos_rota", rng=_AZAR), vol=0.8)
            self.p.decir(tr("El chaleco ya no aguanta más."), canal="combate", prioridad="urgente")
        return dano - parado

    def _avisar_gasto(self, antes):
        p = self.p
        for z, x in self.st().puesta.items():
            poco = x["max"] * AJ("avisa_pct") / 100.0
            if x["estado"] <= 0 < antes[z]:
                p.son(AJ.sonido("sonidos_rota", rng=_AZAR), vol=0.8)
                p.app.vibrar(0.5, 0.5, 200)
                t = AJ.frase("frases_rota", rng=_AZAR, pieza=self.nombre_de(x["id"]))
                if x["id"] != REFUERZOS and p.cfg["proteccion_reparar"] != "no":
                    t += " " + tr("Se repara en una armería.")
                p.decir(t, canal="combate", prioridad="urgente")
            elif 0 < x["estado"] <= poco < antes[z]:
                p.decir(AJ.frase("frases_queda_poco", rng=_AZAR, pieza=self.nombre_de(x["id"])), canal="combate", prioridad="secundario")

    def extra_cabeza(self):
        """Lo que queda del daño de más de un golpe en la cabeza: con un casco que aún para algo, casi nada."""
        x = self.st().puesta.get("cabeza")
        if x is None or not (x["estado"] > 0 or "cabeza" in self._sanas) or not self.piezas():
            return 1.0
        return 1.0 - min(100.0, _numero(self.ficha(x["id"]), "cabeza", 0)) / 100.0

    def evita_herida(self, zona, azar=_AZAR):
        """¿La protección del brazo o de la pierna evita la herida?"""
        z = ZONA_DE.get(zona)
        x = self.st().puesta.get(z)
        if x is None or not (x["estado"] > 0 or z in self._sanas) or not self.piezas():
            return False
        return azar.random() * 100 < AJ("herida_evita_pct")

    # ------------------------------------------------------------------ el peso
    def _peso(self, ident):
        return _numero(self.ficha(ident), "peso", 0)

    def peso(self):
        """Los kilos de lo que llevas, puesto y quitado."""
        st = self.st()
        return sum(self._peso(x["id"]) for x in list(st.puesta.values()) + st.encima)

    def kilos_de_mas(self):
        """Los que se notan, con la opción del peso."""
        st, modo = self.st(), self.p.cfg["proteccion_peso"]
        if not (st.puesta or st.encima) or modo == "no" or not self.piezas():
            return 0.0
        return max(0.0, self.peso() - AJ("peso_libre")) * (AJ("peso_suave_pct") / 100.0 if modo == "suave" else 1.0)

    def factor_velocidad(self):
        peso = max(AJ("velocidad_suelo") / 100.0, 1.0 - AJ("velocidad_kilo") / 100.0 * self.kilos_de_mas())
        return peso * traje_orbital.paso(self.p)

    def factor_cansancio(self):
        return 1.0 + AJ("cansancio_kilo") / 100.0 * self.kilos_de_mas()

    def ruido(self):
        """Los metros de más a los que te oye un vigilante."""
        return AJ("ruido_kilo") * self.kilos_de_mas()

    # ------------------------------------------------------------------ que se fijen en ti
    def _vista(self):
        v = self.p.cfg["proteccion_vista"]
        return "no" if self.p.en_servidor or self.p.sis.heridas.companero() else v

    def _al_tiempo(self, minutos, dt=0.0):
        self._t -= dt
        if not dt or self._t > 0:
            return
        self._t = CADA
        if self.st().puesta:
            self._mirar()

    def _mirar(self, azar=_AZAR):
        """A pie y sin que te busquen: un agente o alguien de la calle se fija en lo que llevas."""
        p, j = self.p, self.j
        modo = self._vista()
        if modo == "no" or j.veh is not None or j.estrellas > 0 or p.mision or retransmisiones.fuera_de_vista(p):
            return
        vistas = self.visibles()
        if not vistas:
            return
        f = len(vistas) * (AJ("vista_suave_pct") / 100.0 if modo == "suave" else 1.0)
        pieza = self.nombre_de(azar.choice(vistas)["id"]).lower()
        x, y = p.pos()
        cerca = {t: next((e for e in p.personas if e.tipo == t and not e.muerto and not e.hostil and e.dist(x, y) < AJ(k)), None)
                 for t, k in (("policia", "policia_metros"), ("civil", "gente_metros"))}
        if cerca["policia"] is not None and p.t >= self._policia and azar.random() * 100 < AJ("policia_pct") * f:
            self._policia = p.t + AJ("policia_espera")
            p.decir(quien_es(AJ.frase("frases_policia", rng=azar, pieza=pieza)))
            p.vg_subir(AJ("policia_vigila"))
        elif cerca["civil"] is not None and p.t >= self._gente and p.cfg["charla_peatones"] != "nada" and azar.random() * 100 < AJ("gente_pct") * f:
            self._gente = p.t + AJ("gente_espera")
            p.decir(quien_es(AJ.frase("frases_gente", rng=azar, pieza=pieza)))
            p.vg_subir(AJ("gente_vigila"))

    def no_deja(self, l):
        """necesidades.portero_no_deja: con «realista», en algunos sitios no se entra con la protección a la vista."""
        p = self.p
        if not self.st().puesta or self._vista() != "realista" or l.tipo not in AJ.lista("tipos_puerta") or p.mision or p.trabajo or l.id in p.j.propiedades \
                or p.mision_en_lugar(l.id) is not None:
            return ""
        vistas = self.visibles()
        return quien_es(AJ.frase("frases_puerta", pieza=self.nombre_de(vistas[0]["id"]).lower())) if vistas else ""

    # ------------------------------------------------------------------ los enemigos con casco
    def _casco(self, e):
        """Lo que le queda al casco de un enemigo; se decide la primera vez que se mira."""
        modo = self.p.cfg["enemigos_casco"]
        if modo == "no" or self.p.en_servidor or e.tipo in ("civil", "aliado", "perro", "jugador", "perro_policia") or getattr(e, "inofensivo", False) or getattr(e, "deportivo", False):
            return 0.0
        if not hasattr(e, "casco"):
            lleva = getattr(e, "de_casco", False)
            if not lleva and modo == "muchos":
                a = self.p.armas_d.get(e.arma or "punos") or {}
                lleva = a.get("tipo") == "fuego" and _AZAR.random() * 100 < AJ("casco_muchos_pct")
            e.casco = AJ("casco_aguanta") if lleva else 0.0
        return e.casco

    def casco_txt(self, e):
        return tr(" con casco") if self._casco(e) > 0 else ""

    def casco_enemigo(self, e, dano, atropello=False):
        """combate.danar_persona: el casco de un enemigo para una parte de cada golpe hasta que se rompe. Devuelve el daño que pasa."""
        if atropello or dano <= 0 or self._casco(e) <= 0:
            return dano
        p = self.p
        para = min(e.casco, dano * AJ("casco_para_pct") / 100.0)
        e.casco -= para
        roto = e.casco <= 1e-6
        p.son(AJ.sonido("sonidos_rota" if roto else "sonidos_casco", rng=_AZAR), xy=(e.x, e.y), ref=8, maxd=90, vol=0.8)
        if roto:
            e.casco = 0.0
        if dano - para < e.salud:                                # si cae, lo que importa es eso
            if roto:
                p.decir(AJ.frase("frases_casco_roto", rng=_AZAR, nombre=e.nombre), canal="combate")
            elif not getattr(e, "casco_dicho", False):
                e.casco_dicho = True
                p.decir(AJ.frase("frases_casco", rng=_AZAR, nombre=e.nombre), canal="combate")
        return dano - para

    # ------------------------------------------------------------------ que te las den o te las quiten
    def fusionar_ropa(self, tipo, ficha):
        clave = str(ficha.get("id") or ficha["nombre"].casefold())
        n = ficha.get("blindaje", 0)
        return PP.aportar(self.p, tipo + ":" + clave, n if PP.numero(n) and n > 0 else 1)

    def fusionar_puesto(self):
        """Recoge el equipo ya puesto, incluso ropa reforzada debajo del chaleco."""
        j = self.j
        anterior = PP.fusion_actual(self.p)
        if anterior and "prendas" not in anterior:
            # Un guardado antiguo solo recuerda el mejor total. No volver a sumar lo que lo produjo.
            anterior["prendas"] = {"armadura:" + x["id"]: x["estado"] for x in self.st().puesta.values()}
        for x in self.st().puesta.values():
            if x["id"] != REFUERZOS:
                PP.aportar(self.p, "armadura:" + x["id"], x["estado"])
        for tipo, tabla, nombres in (("ropa", "prendas", (j.ropa,)), ("calzado", "calzado", (j.calzado,)),
                                     ("accesorio", "complementos", j.accesorios.values())):
            puestos = {n.casefold() for n in nombres if isinstance(n, str)}
            for f in self.p.datos.get(tabla, ()):
                if f.get("id") not in ("calle", "zap_calle") and f.get("nombre", "").casefold() in puestos:
                    self.fusionar_ropa(tipo, f)

    def _equipar(self, x):
        """Pone una prenda en su zona. Devuelve la que había, si te la quedas quitada, o None: una igual se cambia por la
        nueva, y los refuerzos de la ropa quedan debajo."""
        st, zona = self.st(), self.zona(x["id"])
        antes = st.puesta.get(zona)
        PP.aportar(self.p, "armadura:" + x["id"], x["estado"])
        st.puesta[zona] = x
        if antes is None or antes["id"] in (x["id"], REFUERZOS):
            return None
        st.encima.append(antes)
        return antes

    def dar_chaleco(self):
        """Te dan un chaleco (una misión, un suceso): te lo pones, salvo que el tuyo aguante más. Devuelve la frase."""
        if not self.piezas():
            PP.aportar(self.p, "armadura:chaleco", 100.)
            if PP.fusion_actual(self.p):
                self.st().poner_total(max(100., self.st().total()))
            else:
                self.j.blindaje = max(100.0, self.j.blindaje)
            return tr("Te pones un chaleco antibalas.")
        x, mio = self._nueva("chaleco"), self.st().puesta.get("cuerpo")
        if mio is not None and mio["estado"] >= x["max"]:
            self.st().encima.append(x)
            return tr("Te llevas un chaleco antibalas. No te lo pones, porque lo que llevas aguanta lo mismo o más: lo tienes en el inventario, con tu protección.")
        self._equipar(x)
        return tr("Te pones un chaleco antibalas.")

    def chaleco_nuevo(self):
        """El truco del chaleco. Devuelve la frase."""
        if self.piezas():
            self._equipar(self._nueva("chaleco"))
        else:
            self.st().puesta.clear()
            PP.aportar(self.p, "armadura:chaleco", 100.)
            if PP.fusion_actual(self.p):
                self.st().poner_total(100.)
            else:
                self.j.blindaje = 100.0
        return tr("Te pones un chaleco nuevo: blindaje {n}.").format(n=int(self.j.blindaje))

    def como_nueva(self):
        """El truco de curarte del todo: lo que llevas puesto, como recién comprado, y al menos un chaleco."""
        for x in self.st().puesta.values():
            if x["id"] != REFUERZOS:
                x.update(self._nueva(x["id"]))
        self.j.blindaje = max(100.0, self.j.blindaje)

    def refuerzos(self, n):
        """vestuario.poner_prenda: te pones ropa con refuerzos (n, lo que aguantan) o sin ellos (0). ¿Cambia el blindaje?"""
        st = self.st()
        if not self.piezas():
            if PP.fusion_actual(self.p):
                if n <= st.total():
                    return False
                st.puesta = {"cuerpo": nueva(REFUERZOS, n)}
                return True
            if n <= self.j.blindaje:
                return False
            self.j.blindaje = float(n)
            return True
        x = st.puesta.get("cuerpo")
        if x is not None and x["id"] != REFUERZOS:
            return False
        st.puesta.pop("cuerpo", None)
        if n > 0:
            st.puesta["cuerpo"] = nueva(REFUERZOS, n)
        return n > 0

    def perder(self):
        """En el hospital o detenid[o|a]: te quedas sin lo que llevabas encima, puesto o quitado. Lo de casa sigue allí."""
        st = self.st()
        st.puesta, st.encima = {}, []

    # ------------------------------------------------------------------ reparar
    def _tope_reparada(self, x):
        """Lo que aguantará la prenda si se repara ahora."""
        aguanta = self.aguanta(x["id"])
        if self.p.cfg["proteccion_reparar"] != "desgaste" or self.p.truco("proteccion_duradera"):
            return aguanta
        de_mas = max(0, x["rep"] + 1 - AJ.entero("reparar_sin_perder"))
        return aguanta * max(AJ("reparar_suelo_pct"), 100.0 - AJ("reparar_pierde_pct") * de_mas) / 100.0

    def precio_reparar(self, x, factor=1.0):
        """Lo que cuesta, según el daño; 0, si no hay nada que reparar o si reparada aguantaría menos que ahora."""
        if x["id"] == REFUERZOS or self.p.cfg["proteccion_reparar"] == "no":
            return 0
        falta = self._tope_reparada(x) - x["estado"]
        if falta < 1:
            return 0
        entero = _numero(self.ficha(x["id"]), "precio", 0) * factor * AJ("reparar_pct") / 100.0
        return max(1, AJ.entero("reparar_min"), int(round(entero * falta / self.aguanta(x["id"]))))

    def _reparar(self, x):
        x["max"] = x["estado"] = self._tope_reparada(x)
        if not self.p.truco("proteccion_duradera"):
            x["rep"] += 1

    def _muy_remendada(self, x):
        return self.p.cfg["proteccion_reparar"] == "desgaste" and x["max"] <= self.aguanta(x["id"]) * AJ("reparar_conviene_pct") / 100.0

    def _pagar_arreglo(self, lista, precio, refrescar):
        p = self.p
        if not p.pagar(precio):
            return
        for x in lista:
            self._reparar(x)
        p.son(AJ.sonido("sonidos_reparar", rng=_AZAR), cat="interfaz")
        t = tr("Reparado: {lista}.").format(lista="; ".join("%s, %s" % (self.nombre_de(x["id"]).lower(), self._estado_de(x)) for x in lista))
        if any(self._muy_remendada(x) for x in lista):
            t += " " + AJ.frase("frases_conviene", rng=_AZAR)
        refrescar()
        p.app.decir(t, True)

    def opciones_reparar(self, factor, refrescar):
        """Reparar cada prenda que lo necesite, puesta o quitada, y todas a la vez."""
        st = self.st()
        rotas = [(x, self.precio_reparar(x, factor)) for x in [st.puesta[z] for z in ZONAS if z in st.puesta] + st.encima]
        rotas = [(x, n) for x, n in rotas if n]
        out = []
        for x, n in rotas:
            ayuda = tr("Cuesta según el daño: cuanto mejor esté, menos pagas.") + " " + tr("Reparada, aguantará {n} de los {total} de cuando era nueva.").format(
                n=int(round(self._tope_reparada(x))), total=int(self.aguanta(x["id"])))
            if self.p.cfg["proteccion_reparar"] == "desgaste":
                ayuda += " " + tr("Las primeras veces queda como nueva; después, cada reparación le quita algo de aguante, hasta que conviene comprar otra. Esta la has reparado {n} veces.").format(n=x["rep"])
            out.append(Opcion(tr("Reparar {pieza}, {estado}: {euros}").format(pieza=self.nombre_de(x["id"]).lower(), estado=self._estado_de(x), euros=euros(n)),
                              lambda x=x, n=n: self._pagar_arreglo([x], n, refrescar), ayuda=ayuda))
        if len(rotas) > 1:
            total = sum(n for _, n in rotas)
            out.insert(0, Opcion(tr("Reparar todo lo que llevas: {euros}").format(euros=euros(total)), lambda: self._pagar_arreglo([x for x, _ in rotas], total, refrescar),
                                 ayuda=tr("Lo puesto y lo que llevas quitado, de una vez.")))
        return out

    # ------------------------------------------------------------------ comprar
    def _comprar_sencilla(self, f, precio):
        """Un solo número: te deja el blindaje en lo que da, si llevabas menos."""
        p, st = self.p, self.st()
        tope = self.aguanta(f["id"])
        registro = PP.fusion_actual(self.p)
        clave = "armadura:" + f["id"]
        prendas = registro.get("prendas") if registro else None
        pendiente = isinstance(prendas, dict) and PP.numero(prendas.get(clave, 0)) and prendas.get(clave, 0) < tope
        if self.j.blindaje >= tope and not pendiente:
            p.app.decir(tr("Ya llevas una protección igual o mejor, en perfecto estado."), True)
        elif p.pagar(precio):
            PP.aportar(p, clave, tope)
            st.encima += [x for z, x in st.puesta.items() if z != "cuerpo"]      # lo comprado por piezas no se pierde
            st.puesta = {"cuerpo": nueva(f["id"], tope)}
            p.son("dinero", cat="interfaz")
            nombre = f.get("nombre") or tr("Protección")
            p.app.decir(tr('{nombre} puest[o|a]. Blindaje {tope}.').format(nombre=nombre, tope=int(self.j.blindaje)).replace("[o|a]", "a" if nombre.endswith("a") else "o"), True)

    def _comprar_pieza(self, f, precio):
        p, st = self.p, self.st()
        partes = self.partes(f["id"]) or [f["id"]]
        puestas = [st.puesta.get(self.zona(i)) for i in partes]
        if all(x is not None and x["id"] == i and x["estado"] >= self.aguanta(i) - 0.5 for x, i in zip(puestas, partes)):
            p.app.decir(tr("Ya la llevas puesta, en perfecto estado."), True)
        elif p.pagar(precio):
            quitadas = [x for x in (self._equipar(self._nueva(i)) for i in partes) if x is not None]
            p.son("dinero", cat="interfaz")
            p.son(AJ.sonido("sonidos_poner", rng=_AZAR), cat="interfaz")
            t = tr("Te pones: {pieza}. Blindaje {n}.").format(pieza=f.get("nombre") or tr("Protección"), n=int(self.j.blindaje))
            if quitadas:
                t += " " + tr("Lo que llevabas en su sitio lo tienes quitado, y pesa igual: {lista}.").format(lista=", ".join(self.nombre_de(x["id"]).lower() for x in quitadas))
            p.app.decir(t, True)

    def comprar(self, ident, precio):
        """Comprar una prenda, o un equipo completo, y ponérsela."""
        f = self.ficha(ident)
        if self.piezas():
            self._comprar_pieza(f, precio)
        else:
            self._comprar_sencilla(f, precio)

    def opcion_comprar(self, f, factor=1.0, refrescar=None):
        precio = int(_numero(f, "precio", 0) * factor)

        def hacer():
            self.comprar(f["id"], precio)
            if refrescar is not None:
                refrescar()
        t = tr("{nombre}: {euros}").format(nombre=f.get("nombre") or tr("Protección"), euros=euros(precio))
        if not self.piezas():
            return Opcion(t, hacer, ayuda=f.get("desc", ""))
        x = self.st().puesta.get(self.zona(f["id"]))
        if x is not None and x["id"] == f["id"]:
            t += tr(". La llevas puesta: {estado}").format(estado=self._estado_de(x))
        elif not self.partes(f["id"]):
            t += ". " + tr("Aguanta {n}, {zona}").format(n=int(self.aguanta(f["id"])), zona=ZONAS_TXT[self.zona(f["id"])])
        return Opcion(t, hacer, ayuda=" ".join(y for y in (f.get("desc_piezas") or f.get("desc", ""), self._detalle(f["id"])) if y))

    def opcion_chaleco(self):
        """El chaleco antibalas en una tienda que no es una armería (el campo «vende» de los lugares)."""
        return self.opcion_comprar(self.ficha("chaleco"))

    def opciones_armeria(self, factor, refrescar):
        """menus_lugar._armeria: con la protección sencilla, todo en la lista; por piezas, en su propio menú."""
        if not self.piezas():
            return self.opciones_reparar(factor, refrescar) + [self.opcion_comprar(f, factor, refrescar) for f in self.catalogo() if not f.get("solo_piezas")]
        return [Opcion(lambda: tr("Protección: chalecos, cascos y reparaciones. {resumen}").format(resumen=self.resumen()), lambda: self.menu_armeria(factor),
                       ayuda=tr("Comprar chalecos, cascos y protecciones de brazos y de piernas, reparar lo que tengas dañado y ponerte o quitarte lo que llevas."))]

    def lista_armeria(self, factor, refrescar):
        """Por piezas: lo que llevas, reparar y comprar."""
        return [Opcion(self.resumen(), self.menu, ayuda=tr("Lo que llevas puesto y lo que llevas quitado. Intro lo abre, para ponértelo o quitártelo."))] \
            + self.opciones_reparar(factor, refrescar) + [self.opcion_comprar(f, factor, refrescar) for f in self.catalogo()]

    def menu_armeria(self, factor=1.0):
        p, app = self.p, self.p.app

        def refrescar():
            m.refrescar(False)

        def ops():
            return self.lista_armeria(factor, refrescar) + [Opcion(tr("Volver"), lambda: app.cerrar(m))]
        m = Menu(app, lambda: tr("Protección. Tienes {euros}").format(euros=euros(p.j.dinero)), ops, intro=tr("F1 explica cada prenda"))
        app.abrir(m)

    # ------------------------------------------------------------------ ponérsela y quitársela
    def resumen(self):
        st = self.st()
        puestas = [self.nombre_de(st.puesta[z]["id"]).lower() for z in ZONAS if z in st.puesta]
        if not puestas:
            return tr("No llevas ninguna puesta")
        return tr("Llevas {lista}. Blindaje {n}").format(lista=", ".join(puestas), n=int(self.j.blindaje))

    def _sin_tiempo(self):
        """Con un enemigo encima no da tiempo a cambiarse."""
        p = self.p
        x, y = p.pos()
        if not any(e.hostil and not e.muerto and e.dist(x, y) < CERCA for e in p.personas):
            return False
        p.app.son("error")
        p.app.decir(tr("Ahora no: tienes a alguien encima y no te da tiempo a cambiarte."), True)
        return True

    def quitarse(self, zona):
        """Te quitas la prenda de una zona: la llevas encima, sin que se vea."""
        x = self.st().puesta.get(zona)
        if x is None or self._sin_tiempo():
            return
        if x["id"] == REFUERZOS:
            self.p.app.decir(tr("Los refuerzos van cosidos a la ropa: para quitártelos, cámbiate de ropa."), True)
            return
        self.st().encima.append(self.st().puesta.pop(zona))
        self._hecho(tr("Te quitas: {pieza}. La llevas encima, y pesa igual. Blindaje {n}."), x)

    def ponerse(self, x):
        """Te pones una prenda de las que llevas quitadas; la que hubiera en su zona queda quitada."""
        st = self.st()
        if self._sin_tiempo():
            return
        st.encima = [y for y in st.encima if y is not x]
        antes = st.puesta.get(self.zona(x["id"]))
        self._equipar(x)
        if antes is not None and antes["id"] == x["id"]:         # dos iguales: la de antes no se pierde
            st.encima.append(antes)
        self._hecho(tr("Te pones: {pieza}. Blindaje {n}."), x)

    def _hecho(self, frase, x):
        self.p.son(AJ.sonido("sonidos_poner", rng=_AZAR), cat="interfaz")
        self.p.app.decir(frase.format(pieza=self.nombre_de(x["id"]), n=int(self.j.blindaje)), True)

    def _tirar(self, x):
        st = self.st()
        st.encima = [y for y in st.encima if y is not x]
        self.p.son("menu_ok", cat="interfaz")
        self.p.app.decir(tr("Te deshaces de esto: {pieza}.").format(pieza=self.nombre_de(x["id"]).lower()), True)

    def _peso_txt(self):
        t = tr("En total, lo que llevas {peso}").format(peso=_peso_txt(self.peso()))
        return t + (tr(": te frena y te cansa") if self.factor_velocidad() < 1 else tr(": no lo notas"))

    def menu(self):
        """Tu protección: Intro te quita lo puesto y te pone lo quitado."""
        app, j = self.p.app, self.j

        def y_refrescar(f, *a):
            def hacer():
                f(*a)
                m.refrescar(False)
            return hacer

        def sacar_objeto():                                      # un chaleco comprado a otro jugador, que va con los objetos
            j.objetos["chaleco"] -= 1
            self.st().encima.append(self._nueva("chaleco"))
            self.ponerse(self.st().encima[-1])

        def ops():
            st = self.st()
            self.piezas()                                        # un equipo completo, ya repartido en sus prendas
            lista = [Opcion(self.resumen() + ". " + self._peso_txt(), ayuda=tr("El blindaje es lo que aguanta todo lo que llevas puesto. Lo que llevas quitado también pesa: en el armario de casa, no."))]
            for z in ZONAS:
                x = st.puesta.get(z)
                if x is not None:
                    lista.append(Opcion(tr("{pieza}: {estado}. Intro te la quita").format(pieza=self.nombre_de(x["id"]), estado=self._estado_de(x)), y_refrescar(self.quitarse, z), ayuda=self._detalle(x["id"])))
            for x in st.encima:
                lista.append(Opcion(tr("{pieza}, sin poner: {estado}. Intro te la pone").format(pieza=self.nombre_de(x["id"]), estado=self._estado_de(x)), y_refrescar(self.ponerse, x), ayuda=self._detalle(x["id"])))
            if int(j.objetos.get("chaleco", 0) or 0) > 0:
                lista.append(Opcion(tr("Ponerte un chaleco nuevo de los que guardas: {n}").format(n=j.objetos["chaleco"]), y_refrescar(sacar_objeto), ayuda=self._detalle("chaleco")))
            for x in st.encima:
                lista.append(Opcion(tr("Deshacerte de {pieza}, {estado}").format(pieza=self.nombre_de(x["id"]).lower(), estado=self._estado_de(x)), y_refrescar(self._tirar, x),
                                    ayuda=tr("La tiras. No se recupera.")))
            return lista + [Opcion(tr("Volver"), lambda: app.cerrar(m))]
        m = Menu(app, tr("Tu protección"), ops)
        app.abrir(m)

    def opcion_inventario(self):
        ayuda = tr("Lo que aguanta tu chaleco o tu protección antes de que el daño te llegue a la salud. Se repone en la armería.")
        if not self.piezas() and not self.st().encima:
            return Opcion(lambda: tr('Blindaje: {int}').format(int=int(self.j.blindaje)) + PP.sufijo_fusion(self.p), ayuda=ayuda)
        return Opcion(lambda: tr("Blindaje: {n}. Intro abre tu protección").format(n=str(int(self.j.blindaje)) + PP.sufijo_fusion(self.p)), self.menu,
                      ayuda=ayuda + " " + tr("Dentro está cada prenda, con lo que aguanta, y ahí te la pones o te la quitas."))

    def estado_txt(self):
        """Para la V: el blindaje y, por piezas, las prendas que están mal."""
        st = self.st()
        t = tr(', blindaje {int}').format(int=int(self.j.blindaje)) if self.j.blindaje > 0 else ""
        t += PP.sufijo_fusion(self.p)
        if st.puesta and self.piezas():
            for z in ZONAS:
                x = st.puesta.get(z)
                if x is not None and x["estado"] <= x["max"] * AJ("avisa_pct") / 100.0:
                    t += ", " + (tr("{pieza} ya no para nada") if x["estado"] <= 0 else tr("{pieza} con poco aguante")).format(pieza=self.nombre_de(x["id"]).lower())
        return t

    # ------------------------------------------------------------------ el armario de casa
    def guardadas(self, casa):
        """Las prendas del armario de una casa: la lista, con lo que no se entienda fuera."""
        a = self.p.almacen(casa)
        lista = a.get("protecciones")
        if not isinstance(lista, list) or any(leer(x) is None for x in lista):
            lista = a["protecciones"] = [y for y in map(leer, lista) if y is not None] if isinstance(lista, list) else []
        return lista

    def armario_txt(self, casa):
        """Lo que añade al resumen del armario, o cadena vacía."""
        n = len(self.guardadas(casa))
        return "" if not n else tr("una prenda de protección") if n == 1 else tr("{n} prendas de protección").format(n=n)

    def opciones_armario(self, casa, refrescar):
        """mochila.menu_armario: guardar lo que llevas, puesto o quitado, y sacar lo guardado."""
        st, lista = self.st(), self.guardadas(casa)

        def guardar(x, zona=None):
            def hacer():
                if zona is None:
                    st.encima = [y for y in st.encima if y is not x]
                else:
                    st.puesta.pop(zona, None)
                self.guardadas(casa).append(x)
                self._hecho(tr("Guardas en el armario: {pieza}. Blindaje {n}."), x)
                refrescar()
            return hacer

        def sacar(x):
            def hacer():
                a = self.p.almacen(casa)
                a["protecciones"] = [y for y in self.guardadas(casa) if y is not x]
                st.encima.append(x)
                if self.zona(x["id"]) in st.puesta:
                    self._hecho(tr("Sacas del armario: {pieza}. La llevas encima, sin poner. Te la pones en el inventario."), x)
                else:
                    self.ponerse(x)
                refrescar()
            return hacer
        out = []
        if self.piezas():
            out += [Opcion(tr("Quitarte y guardar {pieza}, {estado}").format(pieza=self.nombre_de(st.puesta[z]["id"]).lower(), estado=self._estado_de(st.puesta[z])), guardar(st.puesta[z], z),
                           ayuda=tr("La dejas en el armario: ahí no pesa y no te la quitan.")) for z in ZONAS if z in st.puesta and st.puesta[z]["id"] != REFUERZOS]
        out += [Opcion(tr("Guardar {pieza}, {estado}").format(pieza=self.nombre_de(x["id"]).lower(), estado=self._estado_de(x)), guardar(x),
                       ayuda=tr("La dejas en el armario: ahí no pesa y no te la quitan.")) for x in st.encima]
        return out + [Opcion(tr("Sacar {pieza}, {estado}").format(pieza=self.nombre_de(x["id"]).lower(), estado=self._estado_de(x)), sacar(x),
                             ayuda=tr("Te la pones, si no llevas otra en su sitio; si la llevas, la tienes encima, sin poner.")) for x in lista]

    def donde_tengo(self):
        """Lo que llevas y lo que hay en cada casa, para «Dónde tengo» (donde_tengo.py)."""
        st, p = self.st(), self.p
        out = [Sitio(tr("Tu protección, puesta y quitada"), [tr("{pieza}, lo llevas puesto").format(pieza=self.nombre_de(st.puesta[z]["id"])) for z in ZONAS if z in st.puesta]
                     + [tr("{pieza}, sin poner").format(pieza=self.nombre_de(x["id"])) for x in st.encima])]
        for casa in list(self.j.almacen):
            l = p.lug(casa)
            if l is not None and self.j.almacen[casa].get("protecciones"):
                out.append(Sitio(tr("Tu protección, en el armario de {casa}").format(casa=p.nombre_lugar(l)), [self.nombre_de(x["id"]) for x in self.guardadas(casa)], l))
        return out


def opciones(lista_p, D):
    con_piezas = D("proteccion_modo", cuando=lambda c: c["proteccion_modo"] == "piezas")
    return [
        lista_p("proteccion_modo", tr("Chalecos y protecciones"), {"piezas": tr("por piezas"), "sencilla": tr("sencilla, un solo número")},
                tr("Con por piezas, que es lo de serie, en la armería hay chalecos ligeros, pesados y discretos, cascos y protecciones de brazos y de piernas. Cada prenda para sobre todo los "
                   "golpes que caen en su zona, y tiene lo que aguanta, su peso y si se ve. Te las pones y te las quitas en el inventario, y las guardas en el armario de casa. Si has quitado "
                   "«Dónde te dan», todo lo que lleves para en todas partes. Con sencilla, compras un chaleco, una pechera o un equipo completo, que ponen tu blindaje en un número y paran lo "
                   "mismo en todo el cuerpo. Puedes cambiar cuando quieras: lo que tienes no se pierde.")),
        lista_p("proteccion_reparar", tr("Reparar tu protección en la armería"), {"desgaste": tr("sí, y se desgasta"), "sin_desgaste": tr("sí, sin desgaste"), "no": tr("no")},
                tr("Reparar el chaleco o la prenda que tengas dañada, pagando según el daño, en vez de comprarla nueva. Con sí, y se desgasta, que es lo de serie, las dos primeras reparaciones la "
                   "dejan como nueva; desde la tercera, cada una le quita algo de aguante, hasta que un día conviene comprar otra. Con sí, sin desgaste, queda siempre como nueva. Con no, no se repara: se compra.")),
        lista_p("proteccion_peso", tr("El peso de tu protección"), {"normal": tr("normal"), "suave": tr("suave"), "no": tr("no se nota")},
                tr("Con la protección por piezas. Con normal, que es lo de serie, un chaleco corriente no se nota, pero lo pesado te frena, te cansa al correr y se oye más cuando vas con sigilo. "
                   "Con suave, la mitad. Con no se nota, puedes llevar lo que quieras."), depende=con_piezas),
        lista_p("proteccion_vista", tr("Que se fijen en tu protección"), {"normal": tr("normal"), "suave": tr("suave"), "realista": tr("realista"), "no": tr("no")},
                tr("Con la protección por piezas. Con normal, que es lo de serie, si paseas con un casco o un chaleco a la vista, a veces un agente se fija en ti y la vigilancia de fondo sube, y la "
                   "gente cuchichea. Con suave, pasa menos. Con realista, además, en los bancos, las joyerías, el casino y otros sitios no te dejan entrar así. Con no, a nadie le importa. Lo "
                   "discreto no se ve nunca. A quien es agente no le dicen nada. En un servidor en línea no cuenta."), depende=con_piezas),
        lista_p("enemigos_casco", tr("Enemigos con casco"), {"algunos": tr("algunos"), "muchos": tr("muchos"), "no": tr("ninguno")},
                tr("Con algunos, que es lo de serie, los agentes de las unidades de asalto llevan casco: para la mitad de cada golpe hasta que se lo rompes. Se dice al verte y suena a metal. "
                   "Con muchos, también una parte de los que van con un arma de fuego. Con ninguno, nadie. En un servidor en línea no cuenta."))]
