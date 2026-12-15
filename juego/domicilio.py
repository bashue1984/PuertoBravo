"""Comida y bebida a domicilio (1.7.1): desde una casa tuya, por el móvil o en el menú de la casa.

Eliges de la carta, pagas el pedido y el envío, y al cabo de un rato, que cambia cada vez, llaman al timbre. Si estás en
casa, te lo dan y te lo tomas: quita el hambre y la sed de la vida realista y da algo de salud. Si no estás, el
repartidor te llama, espera un rato en la puerta y se va con el pedido.

La carta está en los datos (vida.json, carta_domicilio), los tiempos y las frases en la sección domicilio, y el envío
en las tarifas (domicilio_envio). Un mod puede cambiarlo todo.

El pedido cuenta con el reloj del juego y también con el tiempo que pasa jugando (1.8.7): si el reloj se para o va hacia
atrás (el truco de la hora, la hora que corrige el servidor, una partida recuperada), llega igual, como mucho un poco más
tarde de lo que le tocaba (margen_reloj), y lo que le faltaba se conserva.
"""
from . import afecto_cotidiano as AC
from . import estres_personas as EP
from .i18n import tr
import math
import random

from . import gente as G
from .ajustes import Ajustes

AJ = Ajustes("domicilio", {"espera_min": 22, "espera_max": 40, "lluvia_extra": 25, "tope_cosas": 4, "espera_puerta": 20, "busqueda_max": 1, "radio_casa": 28, "margen_reloj": 25},
             {"locales": [tr("Casa Paca"), tr("El Fogón de Lola"), tr("Bocatería La Esquina"), tr("Asador El Puerto"), tr("La Cazuela"), tr("Pollos Remigio"), tr("Wok del Muelle")],
              "frases_pedido": [tr("{local}, dígame. Apuntado: {cosas}. En unos {minutos} minutos lo tiene en {casa}."),
                                tr("{local}. Marchando: {cosas}. Tardamos unos {minutos} minutos, que hoy hay faena."),
                                tr("Ha llamado a {local}. Tomo nota: {cosas}. Sale para {casa} en cuanto esté; calcule {minutos} minutos.")],
              "frases_llega": [tr("{nombre}, de {local}: su pedido. Que aproveche."), tr("Buenas, traigo lo de {local}. Aquí tiene. Hasta otra."),
                               tr("{nombre}, de {local}. Todavía quema, tenga cuidado. Buen provecho."), tr("Pedido de {local}. Perdone la espera, que estaba el tráfico imposible.")],
              "frases_espera": [tr("Te llama {nombre}, de {local}: está en la puerta de {casa} con tu pedido y dice que te espera {minutos} minutos."),
                                tr("Suena el móvil: {nombre}, de {local}, ha llamado al timbre de {casa} y no abre nadie. Te espera {minutos} minutos.")],
              "frases_se_va": [tr("{nombre}, de {local}, se ha cansado de esperar en la puerta de {casa} y se ha llevado el pedido. No te devuelven el dinero."),
                               tr("Nadie abrió en {casa}: {nombre} se ha vuelto a {local} con tu pedido. Lo pagado, pagado está.")],
              "frases_come": [tr("Te lo tomas en la cocina, sin prisa."), tr("Cenas en el sofá, con la tele puesta."), tr("Te lo comes de pie, junto a la ventana."), tr("Pones la mesa para ti y das cuenta de todo.")]},
             cero=("lluvia_extra", "busqueda_max", "margen_reloj"))

CARTA = [
    {"id": "bocadillo", "nombre": tr("Bocadillo de calamares"), "tipo": "comida", "precio": 7, "hambre": 40, "sed": 0, "salud": 15},
    {"id": "pizza_casa", "nombre": tr("Pizza familiar"), "tipo": "comida", "precio": 13, "hambre": 70, "sed": 0, "salud": 25},
    {"id": "menu_dia", "nombre": tr("Menú del día, dos platos y postre"), "tipo": "comida", "precio": 16, "hambre": 100, "sed": 20, "salud": 40},
    {"id": "agua_grande", "nombre": tr("Botella grande de agua"), "tipo": "bebida", "precio": 2, "hambre": 0, "sed": 80, "salud": 0},
    {"id": "refresco", "nombre": tr("Refresco de limón"), "tipo": "bebida", "precio": 3, "hambre": 5, "sed": 60, "salud": 3},
]


def carta(p):
    lista = [c for c in p.datos.get("carta_domicilio", []) if isinstance(c, dict) and c.get("nombre")]
    return lista or CARTA


def efecto_txt(c):
    partes = []
    if c.get("hambre"):
        partes.append(tr("quita hambre"))
    if c.get("sed"):
        partes.append(tr("quita sed"))
    if c.get("salud"):
        partes.append(tr('da {int} de salud').format(int=(int(c['salud']))))
    return ", ".join(partes) or tr("sin efecto")


class Domicilio:
    """Mixin de Partida."""

    def _ahora(self):
        return self.dia * 1440.0 + self.reloj

    def casa_aqui(self, radio=None):
        """La casa tuya en la que estás o que tienes al lado, o None."""
        if self.mundo.tipo == "mar":
            return None
        x, y = self.pos()
        radio = AJ("radio_casa") if radio is None else radio
        from .mudanza import es_hogar                       # o la de tu pareja, si vives allí (mudanza.py)
        casas = [l for l in self.mundo.lugares.values() if es_hogar(self, l) and math.hypot(l.x - x, l.y - y) <= radio]
        return min(casas, key=lambda l: math.hypot(l.x - x, l.y - y)) if casas else None

    def domicilio_motivo(self):
        """Por qué no se puede pedir ahora, o cadena vacía si se puede."""
        j = self.j
        if self.casa_aqui() is None:
            return tr("Para pedir comida a domicilio tienes que estar en una casa tuya, o en su puerta.")
        if j.pedido:
            return tr("Ya tienes un pedido en camino. ") + self.pedido_txt()
        if j.estrellas > AJ("busqueda_max"):
            return tr("Con la policía buscándote así, ningún repartidor se acerca a tu puerta.")
        return ""

    def pedido_txt(self):
        d = self.j.pedido
        if not d:
            return tr("No has pedido nada.")
        casa = self.lug(d.get("casa"))
        donde = self.nombre_lugar(casa) if casa else tr("tu casa")
        if d.get("estado") == "puerta":
            return tr('{nombre}, de {local}, espera en la puerta de {donde} con tu pedido.').format(nombre=(d['nombre']), local=(d['local']), donde=(donde))
        falta = int(round(d["llega"] - self._ahora()))
        if falta <= 1:
            return tr('Tu pedido de {local} está a punto de llegar a {donde}.').format(local=(d['local']), donde=(donde))
        return tr('Tu pedido de {local} llega a {donde} en unos {falta} minutos.').format(local=(d['local']), donde=(donde), falta=(falta))

    def pedir_domicilio(self, cosas, rng=random):
        """Hace el pedido: lo cobra y deja en camino al repartidor. Devuelve True si se ha hecho."""
        j = self.j
        motivo = self.domicilio_motivo()
        if motivo or not cosas:
            self.app.son("error")
            self.decir(motivo or tr("No has elegido nada de la carta."), True)
            return False
        casa = self.casa_aqui()
        total = sum(int(c.get("precio", 0)) for c in cosas) + self.precio("domicilio_envio", 3)
        if not self.pagar(total):
            return False
        minutos = AJ.entre("espera_min", "espera_max", rng) * (1.0 + AJ("lluvia_extra") / 100.0 if self.lluvia else 1.0)
        local = rng.choice(AJ.lista("locales"))
        nombre = rng.choice(G.nombres(rng.choice("hm")))
        j.pedido = {"casa": casa.id, "cosas": [dict(c) for c in cosas], "llega": self._ahora() + minutos, "estado": "camino", "local": local, "nombre": nombre, "total": total,
                    "minutos": minutos, "t_real": 0.0, "ult": self._ahora()}
        j.stats["pedidos"] = j.stats.get("pedidos", 0) + 1
        self.son("movil", cat="interfaz", vol=0.6)
        lista = ", ".join(c["nombre"].lower() for c in cosas)
        self.decir(AJ.frase("frases_pedido", rng, local=local, cosas=lista, minutos=int(round(minutos / 5.0)) * 5 or 5, casa=casa.nombre) + tr(' Pagas {total} euros, con el envío.').format(total=(total)), True)
        return True

    def _en_esa_casa(self, d):
        casa = self.lug(d.get("casa"))
        if casa is None or casa.mapa != self.mundo.id:
            return None
        x, y = self.pos()
        return casa if math.hypot(casa.x - x, casa.y - y) <= AJ("radio_casa") + 6 else None

    def actualizar_domicilio(self, dt):
        d = self.j.pedido
        if not d or self.transicion:
            return
        if self.lug(d.get("casa")) is None or (d.get("casa") not in self.j.propiedades and d.get("casa") != self.j.convive_casa):      # la casa ya no es tuya, o era de un mod que no está
            self.j.pedido = None
            return
        ahora = self._ahora()
        ult = d.get("ult")
        if ult is not None and ahora < ult - 0.01:               # el reloj ha ido hacia atrás: lo que faltaba se conserva
            atras = ult - ahora
            d["llega"] -= atras
            if "hasta" in d:
                d["hasta"] -= atras
        d["ult"] = ahora
        d["t_real"] = d.get("t_real", 0.0) + dt                  # y el tiempo jugando, por si el reloj se para
        margen = (1.0 + AJ("margen_reloj") / 100.0) * self.segundos_por_minuto()
        if ahora < d["llega"] and d["t_real"] < float(d.get("minutos", AJ("espera_max"))) * margen:
            return
        casa = self._en_esa_casa(d)
        if casa is not None:
            self._entregar_pedido(d, casa)
        elif d.get("estado") == "camino":
            d["estado"] = "puerta"
            d["hasta"] = ahora + AJ("espera_puerta")
            d["t_puerta"] = d["t_real"]
            lugar = self.lug(d["casa"])
            self.son("movil", cat="interfaz")
            self.decir(AJ.frase("frases_espera", nombre=d["nombre"], local=d["local"], casa=self.nombre_lugar(lugar), minutos=AJ.entero("espera_puerta")))
        elif ahora > d.get("hasta", ahora) or d["t_real"] - d.get("t_puerta", d["t_real"]) >= AJ("espera_puerta") * margen:
            lugar = self.lug(d["casa"])
            self.j.pedido = None
            self.son("animo_baja", cat="interfaz", vol=0.6)
            self.decir(AJ.frase("frases_se_va", nombre=d["nombre"], local=d["local"], casa=self.nombre_lugar(lugar)))

    def _entregar_pedido(self, d, casa):
        j = self.j
        if j.pedido is not d:
            return
        alivio = EP.preparar_alivio(self)
        j.pedido = None
        self.son("timbre", xy=(casa.x, casa.y), ref=12, maxd=90)
        self.son("puerta_entrar", xy=(casa.x, casa.y), ref=8, maxd=60, vol=0.6)
        comida = sum(float(c.get("hambre", 0)) for c in d["cosas"])
        bebida = sum(float(c.get("sed", 0)) for c in d["cosas"])
        salud = sum(float(c.get("salud", 0)) for c in d["cosas"])
        if comida:
            self.ha_comido(comida)
            self.mez.sonar("comer", cat="interfaz")
        if bebida:
            self.ha_bebido(bebida)
            if not comida:
                self.mez.sonar("beber", cat="interfaz")
        j.salud = min(j.salud_max, j.salud + salud)
        if comida or bebida:
            EP.aliviar_actividad(self, alivio)
        if comida:
            AC.comida(self, alivio, lugar=casa)
        self.cambiar_animo(2)
        if casa.id == j.convive_casa and j.convive:              # era lo que te había pedido quien vive contigo
            self.peticion_cumplida("cena")
        self.decir(tr("Llaman al timbre. ") + AJ.frase("frases_llega", nombre=d["nombre"], local=d["local"]) + " " + AJ.frase("frases_come")
                   + tr(' Salud {int}.{necesidades_txt}').format(int=(int(j.salud)), necesidades_txt=(self.necesidades_txt())))


def menu_domicilio(p):
    """La carta: Intro añade o quita cada cosa del pedido, y la última opción lo encarga."""
    from .menus import Menu, Opcion
    app = p.app
    motivo = p.domicilio_motivo()
    if motivo:
        app.son("error" if not p.j.pedido else "notificacion")
        app.decir(motivo, True)
        return
    casa = p.casa_aqui()
    elegidas = []
    tope = AJ.entero("tope_cosas")
    envio = p.precio("domicilio_envio", 3)

    def total():
        return sum(int(c.get("precio", 0)) for c in elegidas)

    def alternar(c):
        def f():
            if c in elegidas:
                elegidas.remove(c)
                app.decir(tr('Quitas {lower} del pedido. Llevas {len}.').format(lower=(c['nombre'].lower()), len=(len(elegidas))), True)
            elif len(elegidas) >= tope:
                app.son("error")
                app.decir(tr('En un pedido caben {tope} cosas como mucho.').format(tope=(tope)), True)
            else:
                elegidas.append(c)
                app.decir(tr('Añades {lower}. Llevas {len}: {total} euros, más {envio} de envío.').format(lower=(c['nombre'].lower()), len=(len(elegidas)), total=(total()), envio=(envio)), True)
            m.refrescar(False)
        return f

    def encargar():
        if p.pedir_domicilio(list(elegidas)):
            app.cerrar(m)

    def ops():
        lista = [Opcion((lambda c=c: tr('{nombre}: {int} euros, {efecto_txt}').format(nombre=(c['nombre']), int=(int(c.get('precio', 0))), efecto_txt=(efecto_txt(c))) + (tr(". En el pedido") if c in elegidas else "")), alternar(c),
                        ayuda=(c.get("desc") or "") + tr(" Intro lo añade al pedido, y otra vez lo quita. El hambre y la sed solo cuentan con la vida realista activada; la salud, siempre."))
                 for c in carta(p)]
        lista.append(Opcion(lambda: tr('Hacer el pedido: {len} cosas, {v} euros con el envío').format(len=(len(elegidas)), v=(total() + envio)) if elegidas else tr("Hacer el pedido: todavía no has elegido nada"), encargar,
                            ayuda=tr('Lo traen a {nombre} en unos {entero} a {entero2} minutos del juego, más si llueve. Cuando llegue, llaman al timbre: si estás en casa, te lo tomas en el acto. Si no estás, el repartidor te llama, espera un rato en la puerta y se va.').format(nombre=(casa.nombre), entero=(AJ.entero('espera_min')), entero2=(AJ.entero('espera_max')))))
        return lista
    m = Menu(app, lambda: tr('Comida a domicilio en {nombre}. Tienes {dinero} euros').format(nombre=(casa.nombre), dinero=(p.j.dinero)), ops, intro=tr("Intro añade cada cosa al pedido. Al final, Hacer el pedido"))
    app.abrir(m)
