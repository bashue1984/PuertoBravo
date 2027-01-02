"""De agente, lo que pasa al llegar a comisaría con los detenidos que llevas tú (foro 1657): bajarles del coche, que no se te
vayan y dejarles en la celda.

Con «De agente, los detenidos» en «los llevas tú a comisaría», antes bastaba con parar en la puerta. Ahora, según la opción
«policia_calabozo»:

- entero: paras, te bajas y con Intro junto al coche sacas a cada uno. Cada cual tiene su carácter y sus antecedentes, que te
  dice la central, y según eso puede darte un empujón y echar a correr esposado: le alcanzas y pulsas Intro, o le das el alto
  con la H. Después, con Intro en la puerta, le llevas andando: el mostrador, el pasillo y la celda, que hay que abrir y que
  cerrar con llave. Lo que se hace mal se paga: quien se queda con las esposas puestas, la celda mal cerrada, el empujón que
  no tocaba;
- corto: bajarle y llevarle a la puerta, sin la parte de dentro;
- no: se entregan solos al parar, como antes.

Se puede pedir apoyo, por la emisora de camino o allí mismo: un compañero te espera en la puerta y es mucho más difícil que se
escapen, a cambio de una parte del extra. Con la opción «policia_fugas» se escapan nunca, pocas veces, lo normal o a menudo.

Los números, las frases, los caracteres y los antecedentes, en comisaria.json. No se guarda nada suyo: los detenidos van en el
turno (agente_servicio.py), que es quien cobra la entrega. Solo sin conexión, como el oficio. Subsistema p.sis.calabozo."""
import math
import random

from . import accesibilidad
from .agente import AJ as AG
from .ajustes import Ajustes, quien_es
from .ciudad_viva import Escena
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("comisaria_calabozo", {
    "puerta_metros": 9, "coche_metros": 8, "agarra_metros": 3.0, "pocas": 0.5, "muchas": 1.8, "huyo_antes": 8, "fuga_tope": 85,
    "fuga_vel": 3.6, "fuga_metros": 55, "fuga_segundos": 45, "alto_pct": 35, "alto_cada": 4, "fuga_apercibe_pct": 50, "peligroso_desde": 20,
    "apoyo_segundos": 12, "apoyo_mult": 0.25, "apoyo_descuento": 20, "apoyo_caza": 8, "companero_mult": 0.6,
    "celda_extra": 20, "otros_pct": 50, "escondido_pct": 30, "pasillo_pct": 45, "mal_cerrada_pct": 50, "empujon_queja_pct": 40, "seg_paso": 1.5,
}, {
    "frases_llegas": [tr("Has llegado a {lugar} con {nombres} en el asiento de atrás. {ficha} Bájate y pulsa Intro junto al coche para sacarle.")],
    "frases_bajas": [tr("Abres la puerta de atrás y sacas a {nombre} del coche. Te sigue, esposado. Llévale hasta la puerta y pulsa Intro."),
                     tr("Agarras a {nombre} del brazo y le ayudas a salir. Camina a tu lado: a la puerta, e Intro.")],
    "frases_fuga": [tr("¡{nombre} te da un empujón al salir y echa a correr con las esposas puestas! Alcánzale y pulsa Intro, o dale el alto con la H."),
                    tr("En cuanto pone un pie en el suelo, {nombre} se te escurre y sale corriendo. ¡Tras él! Intro al alcanzarle, o el alto con la H.")],
    "frases_agarras": [tr("Le alcanzas, le agarras de las esposas y se acabó la carrera. {nombre} vuelve contigo."), tr("Le coges del brazo. Con las manos atadas no iba a llegar muy lejos. {nombre} te sigue otra vez.")],
    "frases_alto_si": [tr("{nombre} se para, resopla y se da la vuelta: «Vale, vale». Vuelve contigo.")],
    "frases_alto_no": [tr("{nombre} ni se gira.")],
    "frases_apoyo_caza": [tr("El compañero que te esperaba le corta el paso a {nombre} y te lo trae de vuelta.")],
    "frases_se_va": [tr("Central: {nombre} se ha escapado en la misma puerta de la comisaría. Queda en busca.")],
    "frases_fuga_apercibe": [tr("Sabías que era peligroso y no pediste apoyo.")],
    "frases_apoyo_pides": [tr("Central: recibido. Un compañero le espera en la puerta en unos {segundos} segundos.")],
    "frases_apoyo_llega": [tr("El compañero que pediste ya está en la puerta: «Cuando quieras».")],
    "frases_lejos": [tr("Llévale hasta la puerta de {lugar}: {situar}.")],
    "frases_puerta": [tr("Empujas la puerta de atrás de la comisaría. Huele a café y a lejía. {nombre} va delante, con tu mano en el brazo."),
                      tr("Entras por la puerta de los detenidos. Suena una máquina de escribir y alguien contesta al teléfono. {nombre} mira al suelo.")],
    "frases_mostrador": [tr("El sargento levanta la vista del parte: «¿Qué me traes?». Antes de seguir, puedes registrarle.")],
    "frases_registro_hay": [tr("Le registras y sale {objeto}. Lo metes en una bolsa: menos mal que has mirado."), tr("En el forro de la chaqueta llevaba {objeto}. Queda apuntado en el parte.")],
    "frases_registro_nada": [tr("Le registras de arriba abajo: las llaves, un mechero y nada más. Todo a la bolsa.")],
    "frases_registro_falta": [tr("El sargento te llama al rato: {nombre} llevaba {objeto} encima, y lo han encontrado dentro de la celda. «Se registra antes, no después.»")],
    "objetos": [tr("una navaja pequeña"), tr("una lima de uñas afilada"), tr("una llave de esposas"), tr("un destornillador"), tr("un teléfono escondido en el calcetín"), tr("una cuchilla envuelta en papel")],
    "frases_pasillo": [tr("El pasillo es largo y tus pasos suenan en el suelo. {nombre} camina delante de ti."), tr("Pasáis por delante de dos celdas ocupadas. Alguien silba. {nombre} sigue andando.")],
    "frases_trato_bien": [tr("Funciona: {nombre} suelta el aire y vuelve a andar."), tr("Con eso basta. {nombre} sigue por el pasillo sin dar más guerra.")],
    "frases_trato_mal": [tr("No era la manera: {nombre} se revuelve y tienen que venir dos compañeros a echarte una mano."), tr("Eso le enciende más. Forcejeáis contra la pared hasta que llega ayuda.")],
    "frases_empujon": [tr("Le empujas contra la pared. Se acaba la tontería, pero el sargento lo ha visto desde el mostrador.")],
    "frases_celda": [tr("La celda número {n}. La puerta está cerrada.")],
    "frases_abre": [tr("Corres el cerrojo y la reja se abre."), tr("Giras la llave y tiras de la reja: abierta.")],
    "frases_dentro": [tr("{nombre} entra y se sienta en el banco."), tr("{nombre} entra arrastrando los pies y se queda de cara a la pared.")],
    "frases_esposas": [tr("Le quitas las esposas. Se frota las muñecas.")],
    "frases_esposas_fuera": [tr("Le quitas las esposas en mitad del pasillo. Mala idea: {nombre} te aparta y corre, y le paran entre dos en el mostrador.")],
    "frases_esposas_suerte": [tr("Le quitas las esposas en el pasillo. {nombre} se frota las muñecas y no hace nada. Has tenido suerte.")],
    "frases_cierra": [tr("Cierras la reja y giras la llave dos veces. Tiras de ella: no se mueve.")],
    "frases_cierra_vacia": [tr("Cierras la reja con la celda vacía y {nombre} a tu lado. Vuelves a abrir.")],
    "frases_cerrada": [tr("La reja está cerrada: primero hay que abrirla.")],
    "frases_ya": [tr("Eso ya está hecho.")],
    "frases_fin_bien": [tr("Todo como es debido. El sargento firma y te apunta el trabajo bien hecho."), tr("«Así da gusto», dice el sargento, y firma el parte.")],
    "frases_fin_esposas": [tr("El sargento te devuelve las esposas: «Se las has dejado puestas. Eso no se hace».")],
    "frases_fin_abierta": [tr("El sargento te alcanza con las llaves en la mano: «La celda estaba abierta». La cierra él.")],
    "frases_fin_abierta_fuga": [tr("Dejaste la reja sin cerrar, y {nombre} ha salido por el patio. En la comisaría no se habla de otra cosa.")],
    "frases_dejas": [tr("Un compañero se hace cargo de {nombre}: tú, a lo tuyo.")],
}, cero=("pocas", "huyo_antes", "alto_pct", "fuga_apercibe_pct", "apoyo_mult", "apoyo_descuento", "companero_mult", "celda_extra", "otros_pct", "escondido_pct", "pasillo_pct",
         "mal_cerrada_pct", "empujon_queja_pct"))

GRADOS = ("entero", "corto", "no")
TRATOS = ("hablar", "sujetar", "esperar")        # lo que calma a cada carácter: identificadores de los datos, no se traducen
CARACTERES_SERIE = [{"id": "amable", "pct": 5, "trato": "hablar", "nombre": tr("parece tranquilo"), "frases": [tr("{nombre} se para en seco: «¿Me va a pasar algo?».")]}]
ANTECEDENTES_SERIE = [{"id": "ninguno", "pct": 0, "peso": 1, "nombre": tr("no tiene antecedentes")}]
CARACTERES = [dict(x) for x in CARACTERES_SERIE]
ANTECEDENTES = [dict(x) for x in ANTECEDENTES_SERIE]


def configurar(d):
    """mundo.configurar_modulos: cómo es cada detenido y lo que tiene apuntado."""
    CARACTERES[:] = [x for x in d.get("comisaria_caracteres") or [] if isinstance(x, dict) and x.get("id")] or [dict(x) for x in CARACTERES_SERIE]
    ANTECEDENTES[:] = [x for x in d.get("comisaria_antecedentes") or [] if isinstance(x, dict) and x.get("id")] or [dict(x) for x in ANTECEDENTES_SERIE]


def _num(x, serie=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return float(serie)


def _may(t):
    return t[:1].upper() + t[1:]


@registrar
class Calabozo(Subsistema):
    nombre = "calabozo"

    # ------------------------------------------------------------------ lo que hay
    def grado(self):
        g = self.p.cfg["policia_calabozo"]
        return g if g in GRADOS else "entero"

    def activo(self):
        return self.grado() != "no" and not self.p.en_servidor

    def _serv(self):
        return self.p.sis.policia_servicio

    def _t(self):
        return (self.p.trabajo or {}) if self.p.de_servicio() else {}

    def comisaria(self, x, y):
        """La comisaría que tienes al lado, o None."""
        coms = self._serv()._comisarias()
        l = min(coms, key=lambda q: math.hypot(q.x - x, q.y - y)) if coms else None
        return l if l is not None and math.hypot(l.x - x, l.y - y) < AG("entrega_metros") * 1.5 else None

    def ficha(self, e):
        """Cómo es este detenido y qué tiene apuntado. Se decide la primera vez que hace falta y va con él."""
        f = e.get("ficha")
        if f is None:
            pesos = [max(0.0, _num(x.get("peso"), 1)) for x in ANTECEDENTES]
            a = random.choices(ANTECEDENTES, weights=pesos if sum(pesos) else None)[0]
            f = e["ficha"] = {"c": random.choice(CARACTERES), "a": a, "antes": getattr(e["p"], "plan", "") in ("huye", "pelea"),
                              "objeto": AJ.frase("objetos") if random.random() * 100 < AJ("escondido_pct") else ""}
        return f

    def ficha_txt(self, e):
        f = self.ficha(e)
        return tr("{nombre}: {antecedentes} y {caracter}.").format(nombre=e["nombre"], antecedentes=f["a"].get("nombre", ""), caracter=f["c"].get("nombre", ""))

    def riesgo(self, e):
        """Por ciento de que intente escaparse: su carácter, sus antecedentes y si ya se resistió en la calle."""
        f = self.ficha(e)
        return _num(f["c"].get("pct")) + _num(f["a"].get("pct")) + (AJ("huyo_antes") if f["antes"] else 0.0)

    def prob_fuga(self, e):
        g = self.p.cfg["policia_fugas"]
        if g == "no":
            return 0.0
        r = self.riesgo(e) * {"pocas": AJ("pocas"), "muchas": AJ("muchas")}.get(g, 1.0)
        if self.apoyo_listo():
            r *= AJ("apoyo_mult")
        elif self.p.sis.policia_equipo.comp is not None:         # patrullas con alguien: le sujetáis entre dos
            r *= AJ("companero_mult")
        return min(AJ("fuga_tope"), r)

    # ------------------------------------------------------------------ el apoyo
    def apoyo_pedido(self):
        return self._t().get("apoyo_traslado") is not None

    def apoyo_listo(self):
        cuando = self._t().get("apoyo_traslado")
        return cuando is not None and self.p.t >= cuando

    def pedir_apoyo(self):
        p = self.p
        if self.apoyo_pedido() or not self._serv().custodia():
            p.app.son("error")
            p.decir(tr("Ya lo has pedido.") if self.apoyo_pedido() else tr("No llevas detenidos."), True)
            return False
        t = self._t()
        t["apoyo_traslado"], t["apoyo_dicho"] = p.t + AJ("apoyo_segundos"), False
        p.son("emisora", cat="interfaz")
        p.decir(AJ.frase("frases_apoyo_pides", segundos=AJ.entero("apoyo_segundos")), True)
        return True

    def opciones_emisora(self, Opcion_, cerrar_y):
        """En la emisora (Mayúsculas J), con detenidos a tu cargo: que alguien te espere en la puerta."""
        if not self.activo() or not self._serv().custodia() or self.apoyo_pedido():
            return []
        return [Opcion_(tr("Emisora: pedir apoyo para meter a los detenidos"), cerrar_y(self.pedir_apoyo),
                        ayuda=tr("Un compañero te espera en la puerta de la comisaría: es mucho más difícil que se te escapen al bajarles, y si corren, les corta el paso. "
                                 "El traslado se paga un {n} por ciento menos.").format(n=AJ.entero("apoyo_descuento")))]

    def factor(self):
        return 1.0 - AJ("apoyo_descuento") / 100.0 if self.apoyo_pedido() else 1.0

    # ------------------------------------------------------------------ cada fotograma, con detenidos (agente_servicio)
    def parado(self, e):
        """Ya en la comisaría, el plazo del traslado no corre: lo que queda es meterle."""
        p = self.p
        return self.activo() and (bool(e.get("huye")) or self.comisaria(*p.pos()) is not None)

    def paso(self, dt):
        """Quien corre, corre; y al llegar en el coche se dice qué hacer. Devuelve True si se ocupa de la entrega."""
        if not self.activo():
            return False
        p, t = self.p, self._t()
        c = self._serv().custodia()
        for e in list(c):
            if e.get("huye"):
                self._corre(e, dt)
        if t.get("apoyo_traslado") is not None and not t.get("apoyo_dicho") and self.apoyo_listo() and self.comisaria(*p.pos()):
            t["apoyo_dicho"] = True
            p.decir(AJ.frase("frases_apoyo_llega"))
        v = self._serv().patrulla()
        bordo = [e for e in self._serv().custodia() if e["bordo"]]
        if bordo and v is not None and abs(v.vel) < 2.0 and p.j.veh is v and not t.get("calabozo_dicho"):
            l = self.comisaria(v.x, v.y)
            if l is not None and math.hypot(l.x - v.x, l.y - v.y) < AG("entrega_metros"):
                t["calabozo_dicho"] = True
                p.decir(AJ.frase("frases_llegas", lugar=l.nombre, nombres=", ".join(e["nombre"] for e in bordo), ficha=" ".join(self.ficha_txt(e) for e in bordo)))
        elif t.get("calabozo_dicho") and self.comisaria(*p.pos()) is None:
            t["calabozo_dicho"] = False                          # te has ido sin entregarles: se dirá otra vez al volver
        return True

    def al_vaciar(self, t):
        """Ya no llevas a nadie: el apoyo que pediste se va."""
        for k in ("apoyo_traslado", "apoyo_dicho", "calabozo_dicho"):
            t.pop(k, None)

    def texto(self):
        """Lo que dice la O cuando alguien se te ha escapado o ya estás en la puerta. Cadena vacía si no toca."""
        p = self.p
        huye = next((e for e in self._serv().custodia() if e.get("huye")), None)
        if huye:
            return tr("{nombre} se te escapa esposado: {situar}. Alcánzale y pulsa Intro, o dale el alto con la H.").format(nombre=huye["nombre"], situar=p.situar(huye["p"].x, huye["p"].y, tr("va")))
        l = self.comisaria(*p.pos()) if self.activo() else None
        if l is None:
            return ""
        if any(not e["bordo"] for e in self._serv().custodia()):
            return tr("Tienes a tu lado a {nombres}. Llévale hasta la puerta de {lugar}, {situar}, y pulsa Intro.").format(
                nombres=", ".join(e["nombre"] for e in self._serv().custodia() if not e["bordo"]), lugar=l.nombre, situar=p.situar(l.x, l.y, tr("está")))
        return tr("Has llegado a {lugar}. Bájate y pulsa Intro junto al coche patrulla para sacar a {nombres}.").format(lugar=l.nombre, nombres=", ".join(e["nombre"] for e in self._serv().custodia()))

    # ------------------------------------------------------------------ Intro y la H
    def intro(self):
        """agente_servicio.intro, a pie: agarrar a quien corre, entrar con ellos o sacarles del coche. True si había algo."""
        p = self.p
        c = self._serv().custodia()
        if not self.activo() or not c:
            return False
        x, y = p.pos()
        huye = [e for e in c if e.get("huye")]
        if huye:
            e = min(huye, key=lambda q: q["p"].dist(x, y))
            if e["p"].dist(x, y) <= max(AJ("agarra_metros"), p.alcance_intro()):
                self._vuelve(e, "frases_agarras")
                return True
        l = self.comisaria(x, y)
        if l is None:
            return False
        pie = [e for e in c if not e["bordo"] and not e.get("huye") and not e.get("unidad") and e["p"].dist(x, y) <= AJ("coche_metros")]
        if pie and math.hypot(l.x - x, l.y - y) <= AJ("puerta_metros"):
            self.entrar(pie, l)
            return True
        v = self._serv().patrulla()
        bordo = [e for e in c if e["bordo"]]
        if bordo and v is not None and v.dist(x, y) <= AJ("coche_metros") and math.hypot(l.x - v.x, l.y - v.y) < AG("entrega_metros"):
            self._menu_bajar(l)
            return True
        if pie:
            p.decir(AJ.frase("frases_lejos", lugar=l.nombre, situar=p.situar(l.x, l.y, tr("está"))), True)
            return True
        return False

    def alto(self):
        """La H con alguien corriendo esposado. True si era para él."""
        p = self.p
        huye = [e for e in (self._serv().custodia() if p.de_servicio() else []) if e.get("huye")]
        if not huye:
            return False
        e = min(huye, key=lambda q: q["p"].dist(*p.pos()))
        p.decir(AG.frase("frases_alto"), True)
        if p.t - e.get("t_alto", -99.0) < AJ("alto_cada"):
            return True
        e["t_alto"] = p.t
        if random.random() * 100 < AJ("alto_pct"):
            self._vuelve(e, "frases_alto_si")
        else:
            p.decir(AJ.frase("frases_alto_no", nombre=e["nombre"]))
        return True

    # ------------------------------------------------------------------ sacarle del coche
    def _menu_bajar(self, l):
        p, app = self.p, self.p.app

        def bajar(e):
            app.cerrar(m)
            self.bajar(e)

        def ops():
            bordo = [e for e in self._serv().custodia() if e["bordo"]]
            lista = [Opcion(tr("Sacar a {nombre}").format(nombre=e["nombre"]) + ". " + _may(self.ficha_txt(e).partition(": ")[2]), lambda e=e: bajar(e), callado=True,
                            ayuda=tr("Abres la puerta de atrás y le sacas. Según cómo sea y lo que tenga apuntado, puede echar a correr.")) for e in bordo]
            if not self.apoyo_pedido():
                lista.append(Opcion(tr("Pedir antes que salga un compañero"), lambda: (self.pedir_apoyo(), m.refrescar(False)), callado=True,
                                    ayuda=tr("Tarda unos {s} segundos en salir: espera fuera del menú hasta que te avise. Con él es mucho más difícil que se escapen, y el traslado se paga un {n} por ciento "
                                             "menos.").format(s=AJ.entero("apoyo_segundos"), n=AJ.entero("apoyo_descuento"))))
            elif not self.apoyo_listo():
                lista.append(Opcion(tr("El compañero que has pedido está saliendo"), ayuda=tr("Cierra este menú y espera a que te avise.")))
            lista.append(Opcion(tr("Dejarlo un momento"), lambda: app.cerrar(m), ayuda=tr("Cierras la puerta del coche. También sirve Escape.")))
            return lista
        m = Menu(app, tr("En la puerta de {lugar}, junto al coche patrulla").format(lugar=l.nombre), ops)
        app.abrir(m)

    def bajar(self, e):
        p, v, s = self.p, self._serv().patrulla(), e["p"]
        if v is None or not e["bordo"]:
            return
        e["bordo"] = False
        s.x, s.y = p.mundo.punto_libre(v.x + 1.5, v.y + 1.5)
        if s not in p.personas:
            p.personas.append(s)
        p.son("puerta_coche", xy=(v.x, v.y))
        if not e.get("corrio") and random.random() * 100 < self.prob_fuga(e):
            e["huye"] = e["corrio"] = True
            e["t_huye"] = 0.0
            p.son("golpe", xy=(s.x, s.y), vol=0.7)
            p.decir(AJ.frase("frases_fuga", nombre=e["nombre"]), True)
            return
        p.decir(AJ.frase("frases_bajas", nombre=e["nombre"]), True)

    def _corre(self, e, dt):
        p, s = self.p, e["p"]
        x, y = p.pos()
        d = s.dist(x, y)
        e["t_huye"] += accesibilidad.reloj(p, dt)
        if s.muerto or s not in p.personas:
            e["huye"] = False                                    # lo que pase con él lo ve agente_servicio
            return
        if self.apoyo_listo() and e["t_huye"] >= AJ("apoyo_caza"):
            self._vuelve(e, "frases_apoyo_caza")
            return
        if d > AJ("fuga_metros") or e["t_huye"] > AJ("fuga_segundos"):
            self._se_va(e)
            return
        p._huir(s, x, y, d, dt, vel=AJ("fuga_vel"))
        e["t_paso"] = e.get("t_paso", 0.0) - dt
        if e["t_paso"] <= 0:
            e["t_paso"] = 0.3
            p.son("paso_npc", xy=(s.x, s.y), ref=3, maxd=45, vol=0.9, tono=1.1)
        if p.policia_guia():
            p.rastro_en(s.x, s.y, dt, alcance=AJ("fuga_metros"))

    def _vuelve(self, e, clave):
        p, s = self.p, e["p"]
        e["huye"] = False
        x, y = p.pos()
        s.estado = "quieto"
        s.x, s.y = p.mundo.punto_libre(x + 1.2, y)
        p.son("esposas", xy=(s.x, s.y), vol=0.8)
        p.decir(AJ.frase(clave, nombre=e["nombre"]), True)

    def _se_va(self, e):
        """Se ha escapado en la puerta: cuenta como fuga y, si era peligroso y no pediste apoyo, asuntos internos lo mira."""
        p = self.p
        self._serv()._quitar(e)
        p.j.policia["fugas"] = int(p.j.policia.get("fugas", 0)) + 1
        p.son("emisora", cat="interfaz", vol=0.7)
        p.decir(AJ.frase("frases_se_va", nombre=e["nombre"]), True)
        if self.riesgo(e) >= AJ("peligroso_desde") and not self.apoyo_pedido() and p.cfg["policia_rigor"] != "tolerante" and random.random() * 100 < AJ("fuga_apercibe_pct"):
            p.decir(AJ.frase("frases_fuga_apercibe"))
            p.apercibir(tr("dejar escapar a un detenido"))

    # ------------------------------------------------------------------ dentro
    def entrar(self, lista, l):
        """En la puerta, con ellos al lado. En «corto», el calabozo se hace cargo; en «entero», les llevas tú hasta la celda."""
        if self.grado() == "corto":
            self._serv().entregar(lista, l, self.factor())
            return
        self.p.app.abrir(HastaLaCelda(self, lista, l))

    def dejar_a_otros(self, l):
        """Desde el menú de la comisaría: que les bajen otros. Sin riesgo y por menos dinero."""
        self._serv().entregar([e for e in self._serv().custodia() if e["bordo"]], l, AJ("otros_pct") / 100.0)


class HastaLaCelda(Escena):
    """Del mostrador a la celda, de oído (ciudad_viva.Escena). Al acabar, o al salir antes, entrega a los detenidos una vez."""

    def __init__(self, c, lista, l):
        super().__init__(c.p, tr("Los calabozos de {lugar}").format(lugar=l.nombre), al_acabar=self._fin, al_salir=self._salir)
        self.c, self.lista, self.l = c, list(lista), l
        self.e = max(self.lista, key=c.riesgo)                   # el que más guerra puede dar
        self.nombres = ", ".join(e["nombre"] for e in self.lista)
        self.fallos = 0
        self.registrado = False
        self.abierta = self.dentro = self.sin_esposas = self.cerrada = False
        self.entregado = False
        seg = AJ("seg_paso")
        self.paso(0.3, tr("la puerta"), self._puerta)
        self.paso(seg, tr("el mostrador"), self._mostrador)
        self.paso(seg, tr("el pasillo"), self._pasillo)
        self.paso(seg, tr("la celda"), self._celda)

    def cuenta(self, clave, **kw):
        self.decir(AJ.frase(clave, nombre=self.e["nombre"] if clave not in ("frases_puerta", "frases_dentro", "frases_dejas") else self.nombres, **kw))

    def _puerta(self):
        self.son("puertas_abrir", vol=0.7)
        self.cuenta("frases_puerta")

    # ------------------------------------------------------------------ el registro
    def _mostrador(self):
        self.son("sello_documentos", vol=0.5)

        def registrar():
            self.registrado = True
            con = [e for e in self.lista if self.c.ficha(e)["objeto"]]
            self.son("esposas" if con else "menu_ok", vol=0.5)
            if con:
                self.decir(" ".join(AJ.frase("frases_registro_hay", objeto=self.c.ficha(e)["objeto"]) for e in con))
            else:
                self.cuenta("frases_registro_nada")
        self.elegir(AJ.frase("frases_mostrador"), [
            (tr("Registrarle"), tr("Miras bien lo que lleva encima antes de meterle en la celda."), registrar),
            (tr("Seguir hacia las celdas"), tr("No pierdes tiempo, pero si lleva algo escondido te enterarás después. También con Escape."), lambda: None)])

    # ------------------------------------------------------------------ el pasillo
    def _pasillo(self):
        self.son("pasos_nave", vol=0.7)
        caracter = self.c.ficha(self.e)["c"]
        if random.random() * 100 >= AJ("pasillo_pct"):
            self.cuenta("frases_pasillo")
            return
        frases = caracter.get("frases") or CARACTERES_SERIE[0]["frases"]
        bueno = caracter.get("trato") if caracter.get("trato") in TRATOS else "hablar"

        def trato(cual):
            def f():
                if cual == bueno:
                    self.son("menu_ok", vol=0.5)
                    self.cuenta("frases_trato_bien")
                else:
                    self.fallos += 1
                    self.son("golpe", vol=0.6)
                    self.cuenta("frases_trato_mal")
            return f

        def empujar():
            self.fallos += 1
            self.son("golpe", vol=0.8)
            self.cuenta("frases_empujon")
            if random.random() * 100 < AJ("empujon_queja_pct"):
                self.queja = True
        self.elegir(str(random.choice(frases)).replace("{nombre}", self.e["nombre"]), [
            (tr("Hablarle con calma"), tr("Le explicas lo que va a pasar ahora."), trato("hablar")),
            (tr("Sujetarle del brazo y seguir"), tr("Firme, sin decir nada y sin hacerle daño."), trato("sujetar")),
            (tr("Empujarle"), tr("Se acaba pronto, pero es usar más fuerza de la debida."), empujar),
            (tr("Esperar a que se le pase"), tr("Te paras, le dejas soltarlo todo y luego seguís. También con Escape."), trato("esperar"))])

    queja = False

    # ------------------------------------------------------------------ la celda
    def _celda(self):
        if not hasattr(self, "numero"):
            self.numero = random.randint(1, 8)
        self._elegir_celda(AJ.frase("frases_celda", n=self.numero))

    def _elegir_celda(self, titulo):
        """Cada cosa se hace por su orden, y nadie te lo dice: la reja, el detenido, las esposas y la llave."""
        def sigue(f):
            def g():
                t = f()
                self._elegir_celda(t)
            return g

        def abrir():
            if self.abierta:
                return AJ.frase("frases_ya")
            self.abierta, self.cerrada = True, False
            self.son("calabozo_puerta", vol=0.8)
            return AJ.frase("frases_abre")

        def meter():
            if self.dentro:
                return AJ.frase("frases_ya")
            if not self.abierta:
                self.app.son("error")
                return AJ.frase("frases_cerrada")
            self.dentro = True
            self.son("pasos_nave", vol=0.5)
            return AJ.frase("frases_dentro", nombre=self.nombres)

        def esposas():
            if self.sin_esposas:
                return AJ.frase("frases_ya")
            self.sin_esposas = True
            self.son("esposas", vol=0.8)
            if self.dentro:
                return AJ.frase("frases_esposas")
            self.fallos += 1                                     # sueltas a alguien en mitad del pasillo
            if random.random() * 100 < min(AJ("fuga_tope"), self.c.riesgo(self.e) * 2):
                self.son("golpe", vol=0.7)
                return AJ.frase("frases_esposas_fuera", nombre=self.e["nombre"])
            return AJ.frase("frases_esposas_suerte", nombre=self.e["nombre"])

        def cerrar():
            self.son("celda", vol=0.9)
            if not self.dentro:
                self.abierta = True
                return AJ.frase("frases_cierra_vacia", nombre=self.nombres)
            self.cerrada, self.abierta = True, False
            return AJ.frase("frases_cierra")

        def volver():
            return None
        ops = [(tr("Abrir la reja"), tr("Con la llave que te ha dado el sargento."), sigue(abrir)),
               (tr("Hacerle entrar"), tr("Pasa dentro de la celda."), sigue(meter)),
               (tr("Quitarle las esposas"), tr("Las esposas vuelven a tu cinturón."), sigue(esposas)),
               (tr("Cerrar con llave"), tr("La reja, y dos vueltas de llave."), sigue(cerrar)),
               (tr("Volver al mostrador"), tr("Das el trabajo por hecho, esté como esté. También con Escape."), volver)]
        self.elegir(titulo, ops)

    # ------------------------------------------------------------------ el final
    def _salir(self):
        """Te vas antes de acabar: otro se hace cargo."""
        if not self.entregado:
            self.entregado = True
            self.app.decir(AJ.frase("frases_dejas", nombre=self.nombres))
            self.c._serv().entregar(self.lista, self.l, self.c.factor() * AJ("otros_pct") / 100.0)

    def _fin(self):
        if self.entregado:
            return
        self.entregado = True
        p, c, e = self.p, self.c, self.e
        if not self.dentro:                                      # ni siquiera ha entrado: lo acaba el sargento
            self.entregado = False
            return self._salir()
        dicho, apercibe = [], ""
        if not self.cerrada:
            self.fallos += 1
            if random.random() * 100 < min(100.0, AJ("mal_cerrada_pct") * (0.5 + c.riesgo(e) / 30.0)) and p.cfg["policia_fugas"] != "no":
                dicho.append(AJ.frase("frases_fin_abierta_fuga", nombre=e["nombre"]))
                apercibe = tr("dejar abierta la celda de un detenido")
                p.j.policia["fugas"] = int(p.j.policia.get("fugas", 0)) + 1
            else:
                dicho.append(AJ.frase("frases_fin_abierta"))
        if not self.sin_esposas:
            self.fallos += 1
            dicho.append(AJ.frase("frases_fin_esposas"))
        if not self.registrado:
            con = next((x for x in self.lista if c.ficha(x)["objeto"]), None)
            if con:
                self.fallos += 1
                dicho.append(AJ.frase("frases_registro_falta", nombre=con["nombre"], objeto=c.ficha(con)["objeto"]))
        if self.queja and p.cfg["policia_rigor"] != "tolerante":
            apercibe = apercibe or tr("maltratar a un detenido")
        if not self.fallos:
            dicho.append(AJ.frase("frases_fin_bien"))
        mas = AJ("celda_extra") * len(self.lista) if not self.fallos else 0
        c._serv().entregar(self.lista, self.l, c.factor(), mas)
        for t in dicho:
            p.decir(quien_es(t))
        if apercibe:
            p.apercibir(apercibe)


def opciones(si_no, lista_p, D):
    con = D("policia_traslado", "oficio_policia", cuando=lambda c: c["oficio_policia"] and c["policia_traslado"] == "tu")
    return [
        lista_p("policia_calabozo", tr("De agente, al llegar a comisaría con detenidos"),
                {"entero": tr("les sacas del coche y les llevas a la celda"), "corto": tr("les sacas del coche y les dejas en la puerta"), "no": tr("se entregan solos al parar, como antes")},
                tr("Cuando los detenidos los llevas tú a comisaría. Con «les sacas del coche y les llevas a la celda», que es lo de serie, al parar te bajas y con Intro junto al coche patrulla sacas a cada uno: la "
                   "central te dice si tiene antecedentes y cómo es, y según eso puede echar a correr esposado. Le alcanzas y pulsas Intro, o le das el alto con la H. Con Intro en la puerta entras con él: el "
                   "registro, el pasillo y la celda, que hay que abrir y cerrar con llave. Si lo haces todo bien cobras {n} euros más por cada uno; si te dejas la reja abierta o te pasas con él, puede costarte un "
                   "apercibimiento. Por la emisora, con Mayúsculas J, puedes pedir apoyo. Con «les dejas en la puerta», sin la parte de dentro. Con «se entregan solos», como antes. Cámbialo con las flechas izquierda "
                   "y derecha.").format(n=AJ.entero("celda_extra")), depende=con),
        lista_p("policia_fugas", tr("De agente, los detenidos que se escapan al bajarles"),
                {"normal": tr("a veces"), "pocas": tr("pocas veces"), "muchas": tr("a menudo"), "no": tr("nunca")},
                tr("Lo fácil que es que un detenido eche a correr al sacarle del coche patrulla o que se escape de una celda mal cerrada. Con «a veces», que es lo de serie, depende de su carácter, de sus "
                   "antecedentes y de si ya se resistió en la calle. Cámbialo con las flechas izquierda y derecha."),
                depende=D("policia_calabozo", "policia_traslado", "oficio_policia",
                          cuando=lambda c: c["oficio_policia"] and c["policia_traslado"] == "tu" and c["policia_calabozo"] != "no")),
    ]
