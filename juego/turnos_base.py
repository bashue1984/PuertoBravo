"""Lo común a los turnos de cocinero y de camarero que se juegan (turno_cocina.py y turno_sala.py): la carta, la clientela, las
mesas que llegan, lo que esperan y cómo acaban, y las listas en que se eligen. Quién abre cada turno y las opciones, en
turnos_hosteleria.py. La carta, la clientela, los números y las frases están en vida_honrada.json (ajuste_turnos_hosteleria,
carta_turnos y clientes_turnos) y en el editor (esquema_turnos.py)."""
import random

import pygame

from .accesibilidad import factor_tiempo
from .ajustes import Ajustes, quien_es
from .i18n import tr
from .menus import Menu, Opcion

MODOS = ("pasos", "casos")
DIFICULTADES = ("facil", "normal", "dificil")
RELOJES = ("con_tiempo", "mucho", "sin_prisa")

AJ = Ajustes("ajuste_turnos_hosteleria", {
    # por dificultad: cuántas mesas, cuántos platos por comanda, cuánta gente por mesa y cuántas cosas tiene la carta de hoy
    "mesas_facil": 3, "mesas_normal": 4, "mesas_dificil": 6, "platos_facil": 1, "platos_normal": 2, "platos_dificil": 3,
    "personas_facil": 2, "personas_normal": 3, "personas_dificil": 4, "carta_facil": 5, "carta_normal": 8, "carta_dificil": 11,
    # el tiempo, en segundos de verdad
    "paciencia_comanda": 45, "paciencia_plato": 45, "paciencia_mesa": 75, "entra_cada": 45, "tarda_cocina": 12, "tardan_comer": 8,
    "paciencia_facil_pct": 160, "paciencia_dificil_pct": 75, "reloj_mucho_pct": 200, "preguntar_pct": 10,
    # la nota, de 0 a 100
    "sin_sal_pct": 30, "nota_plato_normal": 60, "nota_quemado": 20, "nota_error": 15, "nota_aviso": 15,
    "bien_desde": 80, "regular_desde": 45, "nota_buena": 75, "nota_mala": 40,
    # el turno de camarero
    "propina_pct": 12, "propina_desde": 50, "horas": 8,
}, {
    "tipos_sala": ["comida", "bar", "taberna", "pizzeria"],
    "sonidos_comanda": ["timbre"], "sonidos_mesa": ["campanilla_tienda"], "sonidos_listo": ["timbre"], "sonidos_nota": ["cesta"], "sonidos_cobro": ["dinero"],
    "gente_h": [tr("el hombre de la corbata"), tr("el chico de la gorra"), tr("el señor del bastón"), tr("el hombre de la barba")],
    "gente_m": [tr("la mujer del abrigo rojo"), tr("la chica de las gafas"), tr("la señora del collar"), tr("la mujer de las botas")],
    "frases_cocina": [tr("Te atas el delantal y enciendes los fogones. Por la ventanilla del pase empiezan a llegar comandas.")],
    "frases_comanda": [tr("¡Comanda! Mesa {mesa}, {cliente}: {platos}."), tr("Entra la mesa {mesa}, {cliente}: {platos}.")],
    "frases_sin_sal": [tr("Esta mesa lo quiere sin sal.")],
    "frases_quemado": [tr("Ese plato no se puede servir: hay que repetirlo.")],
    "frases_plato": [tr("Dejas el plato en el pase.")],
    "frases_sale": [tr("¡Sale la mesa {mesa}! {opina}")],
    "frases_sala": [tr("Te pones el delantal largo, coges la libreta y sales a la sala de {lugar}.")],
    "frases_mesa": [tr("Se sientan en la mesa {mesa}: {cliente}. Quieren pedir."), tr("Mesa {mesa} ocupada, {cliente}. Te hacen una seña para pedir.")],
    "frases_lista": [tr("¡Oído, mesa {mesa}! Sus platos están en el pase."), tr("Desde la cocina: «¡Mesa {mesa}, a la voz!».")],
    "frases_cuenta": [tr("La mesa {mesa} pide la cuenta.")],
    "frases_llevas": [tr("Dejas la comanda de la mesa {mesa} en la cocina.")],
    "frases_leer_bien": [tr("«Eso es», asienten.")],
    "frases_leer_mal": [tr("«No, no es eso». Te lo repiten: {pide}")],
    "frases_servido": [tr("«Es para mí, gracias».")],
    "frases_no_mio": [tr("«Eso no es mío», dice {quien}.")],
    "frases_mal_comanda": [tr("En la mesa {mesa} se miran: «Esto no es lo que hemos pedido». En la cocina lo rehacen.")],
    "frases_cobras": [tr("Cobras {euros} a la mesa {mesa}. {opina}")],
    "frases_cobras_mas": [tr("«Está mal sumado», te dicen. Repasas la cuenta.")],
    "frases_cobras_menos": [tr("Pagan sin decir nada. Eran {total}: faltan {falta}, que salen de tu paga.")],
    "frases_aviso": [tr("La mesa {mesa} se impacienta."), tr("En la mesa {mesa} miran el reloj.")],
    "frases_se_van": [tr("La mesa {mesa} se cansa de esperar y se va.")],
    "frases_ultima": [tr("No queda nadie por atender. Ya puedes terminar el turno.")],
    "frases_fin_sala": [tr("Acaba tu turno de camarer[o|a]: {bien} mesas contentas de {total}. Son las {hora}.")],
    "frases_nota_buena": [tr("«Contigo da gusto», te dice el encargado.")],
    "frases_nota_mala": [tr("El encargado suspira: «Mañana, con más calma».")],
}, cero=("preguntar_pct", "sin_sal_pct", "nota_quemado", "nota_error", "nota_aviso", "propina_pct", "tarda_cocina", "tardan_comer"))

# lo de serie, por si faltan los datos
CARTA = [{"id": "sopa", "nombre": tr("sopa del día"), "fuego": "hervir", "precio": 7}, {"id": "filete", "nombre": tr("filete a la plancha"), "fuego": "freir", "precio": 13},
         {"id": "ensalada", "nombre": tr("ensalada de la casa"), "fuego": "no", "precio": 8}, {"id": "agua", "nombre": tr("agua"), "fuego": "", "precio": 2}]
CLIENTES = [{"id": "normal", "nombre": tr("gente del barrio"), "peso": 1, "paciencia_pct": 100, "propina_pct": 100, "contento": [tr("«Muy rico todo».")], "enfado": [tr("Se van sin despedirse.")]}]
_DATOS = {"carta": CARTA, "clientes": CLIENTES}


def configurar(d):
    _DATOS["carta"] = [x for x in d.get("carta_turnos", []) if isinstance(x, dict) and x.get("id") and x.get("nombre")] or CARTA
    _DATOS["clientes"] = [x for x in d.get("clientes_turnos", []) if isinstance(x, dict) and x.get("id") and x.get("nombre")] or CLIENTES


def carta(bebidas=None):
    """La carta: todo, solo lo que se cocina (bebidas=False) o solo la bebida (True)."""
    return [x for x in _DATOS["carta"] if bebidas is None or (not x.get("fuego")) == bebidas]


def clientes():
    return _DATOS["clientes"]


def frase(lista, rng, **kw):
    """Una de una lista de los datos, con sus huecos y las marcas del protagonista."""
    t = rng.choice(lista) if lista else ""
    for k, v in kw.items():
        t = t.replace("{" + k + "}", str(v))
    return quien_es(t)


def junta(partes):
    """«a, b y c»."""
    partes = list(partes)
    if len(partes) < 2:
        return "".join(partes)
    return tr("{a} y {b}").format(a=", ".join(partes[:-1]), b=partes[-1])


def lista_txt(platos):
    """Una lista de platos de la carta, con las repeticiones contadas: «sopa del día y 2 de filete a la plancha»."""
    cuenta = {}
    for x in platos:
        cuenta.setdefault(x["id"], [x["nombre"], 0])[1] += 1
    return junta(nombre if n == 1 else tr("{n} de {plato}").format(n=n, plato=nombre) for nombre, n in cuenta.values())


class Turno:
    """Un turno en marcha: las mesas que van llegando, lo que esperan y cómo acaban. Lo de cada oficio, en su módulo."""
    sonido_llega = "sonidos_comanda"

    def __init__(self, p, l, rng=None):
        self.p, self.app, self.l, self.rng = p, p.app, l, rng or random.Random()
        self.dif = p.cfg["turnos_dificultad"] if p.cfg["turnos_dificultad"] in DIFICULTADES else "normal"
        reloj = p.cfg["turnos_reloj"]
        self.con_tiempo = reloj != "sin_prisa"
        self.factor = (AJ("reloj_mucho_pct") / 100.0 if reloj == "mucho" else 1.0) * factor_tiempo(p) * (1.0 if self.dif == "normal" else AJ("paciencia_" + self.dif + "_pct") / 100.0)
        self.n = AJ.entero("mesas_" + self.dif)
        self.por_venir = self.n
        self.mesas = []                                          # las que hay ahora, en el orden en que llegaron
        self.notas = []                                          # la de cada mesa que se ha ido
        self.t_entra = 0.0
        self.terminado = False
        self.menu = None

    # ------------------------------------------------------------------ las mesas
    def _libre(self):
        usadas = {g["mesa"] for g in self.mesas}
        return self.rng.choice([k for k in range(1, self.n + 5) if k not in usadas])

    def nueva(self):
        """Llega una mesa. Cada turno la llena con lo suyo (_llenar)."""
        c = self.rng.choices(clientes(), weights=[max(0.01, float(x.get("peso", 1) or 0)) for x in clientes()])[0]
        g = {"mesa": self._libre(), "cliente": c, "avisos": 0, "avisada": False, "errores": 0}
        self._llenar(g)
        self._espera_de_nuevo(g)
        self.mesas.append(g)
        self.por_venir -= 1
        self.t_entra = AJ("entra_cada") * self.factor
        self.app.son(AJ.sonido(self.sonido_llega, self.rng), vol=0.6)
        self.app.decir(self._dice_llega(g))
        return g

    def _espera_de_nuevo(self, g):
        """La paciencia de esa mesa, entera otra vez."""
        g["total"] = g["falta"] = self._paciencia(g) * self.factor * float(g["cliente"].get("paciencia_pct", 100) or 100) / 100.0
        g["avisada"] = False

    def esperan(self, g):
        """¿Esa mesa está esperando por ti?"""
        return True

    def pasa(self, dt):
        """Pasa el tiempo, estés en la lista de mesas o con las manos en un plato."""
        if self.terminado:
            return
        self.t_entra -= dt
        if self.por_venir and (not self.mesas or (self.con_tiempo and self.t_entra <= 0)):
            self.nueva()
            self._refrescar()
        for g in list(self.mesas):
            self._avanza(g, dt)
            if not self.con_tiempo or not self.esperan(g):
                continue
            g["falta"] -= dt
            if g["falta"] <= 0:
                self.app.son("cliente_impaciente", vol=0.7)
                ultima = self.acaba(g, 0)
                self.app.decir(" ".join(x for x in (AJ.frase("frases_se_van", self.rng, mesa=g["mesa"]), ultima) if x))
            elif g["falta"] < g["total"] / 2.0 and not g["avisada"]:
                g["avisada"] = True
                g["avisos"] += 1
                self.app.son("cliente_impaciente", vol=0.5)
                self.app.decir(AJ.frase("frases_aviso", self.rng, mesa=g["mesa"]))

    def _avanza(self, g, dt):
        """Lo que le pasa a una mesa sin que hagas nada."""

    def nota_de(self, g):
        """Lo contenta que se va una mesa, de 0 a 100, según los avisos y los errores."""
        return max(0, min(100, int(round(100 - AJ("nota_aviso") * g["avisos"] - AJ("nota_error") * g["errores"]))))

    def opina(self, g, nota):
        return frase(g["cliente"].get("contento" if nota >= AJ("regular_desde") else "enfado") or [], self.rng)

    def acaba(self, g, nota):
        """Una mesa se va, con su nota. Devuelve lo que se dice si era la última."""
        self.mesas.remove(g)
        self.notas.append(nota)
        self._refrescar()
        return "" if self.quedan() else AJ.frase("frases_ultima", self.rng)

    def quedan(self):
        return bool(self.mesas or self.por_venir)

    def cuenta(self):
        """Cómo ha ido: cuántas mesas bien, regular y mal. Las que se quedan sin atender cuentan mal."""
        bien = sum(1 for x in self.notas if x >= AJ("bien_desde"))
        regular = sum(1 for x in self.notas if AJ("regular_desde") <= x < AJ("bien_desde"))
        return {"bien": bien, "regular": regular, "mal": self.n - bien - regular}

    def nota(self):
        return int(round(sum(self.notas) / max(1, self.n)))

    # ------------------------------------------------------------------ la lista de mesas
    def _refrescar(self):
        if self.menu is not None and self.app.pila and self.app.pila[-1] is self.menu:
            self.menu.refrescar(False)

    def espera_txt(self, g):
        if not self.con_tiempo or not self.esperan(g):
            return ""
        return tr(". Aguanta {n} segundos").format(n=max(1, int(g["falta"])))

    def como_va(self):
        return tr("Mesas que se han ido: {a} de {n}. Ahora hay {b}.").format(a=len(self.notas), n=self.n, b=len(self.mesas))

    def opciones(self):
        ops = []
        for g in self.mesas:
            o = self._opcion(g)
            o.mesa = g["mesa"]
            ops.append(o)
        ops.append(Opcion(tr("Cómo va el turno"), lambda: self.app.decir(self.como_va(), True), callado=True, ayuda=tr("Cuántas mesas has atendido y cuántas quedan.")))
        if self.quedan():
            ops.append(Opcion(tr("Terminar antes de tiempo"), self.preguntar, ayuda=tr("Te vas con el turno a medias. Las mesas sin atender cuentan como mal atendidas. Antes se te pregunta.")))
        else:
            ops.append(Opcion(tr("Terminar el turno y cobrar"), self.fin, ayuda=tr("Te quitas el delantal, cobras y te dicen cómo ha ido.")))
        return ops

    def abrir(self, titulo, inicio):
        self.menu = MenuTurno(self, titulo)
        self.menu.antes = inicio.rstrip(".")
        self.app.abrir(self.menu)
        return self.menu

    def preguntar(self):
        if not self.quedan():
            return self.fin()
        m = Menu(self.app, tr("¿Dejas el turno a medias?"), [
            Opcion(tr("No, seguir trabajando"), lambda: self.app.cerrar(m), ayuda=tr("Vuelves a tus mesas.")),
            Opcion(tr("Sí, terminar ya"), lambda: (self.app.cerrar(m), self.fin()), ayuda=tr("Cobras por lo que has hecho."))])
        self.app.abrir(m)
        return None

    def fin(self):
        self.terminado = True
        if self.menu in self.app.pila:
            self.app.cerrar(self.menu)
        self._cobrar_turno()


class MenuTurno(Menu):
    """La lista de mesas. El tiempo corre también aquí, y al cambiar la lista se sigue en la misma mesa."""

    def __init__(self, turno, titulo):
        self.turno = turno
        super().__init__(turno.app, titulo, turno.opciones, escapable=False,
                         intro=tr("Flechas para elegir mesa, Intro para atenderla, F1 para la ayuda y Escape para terminar"))

    def refrescar(self, hablar=True):
        actual = self.opciones[self.i] if self.opciones else None
        habia = any(getattr(o, "mesa", None) is not None for o in self.opciones)
        mesa, texto = getattr(actual, "mesa", None), actual.texto if actual else ""
        super().refrescar(False)
        for k, o in enumerate(self.opciones):
            if (mesa is not None and getattr(o, "mesa", None) == mesa) or (mesa is None and o.texto == texto):
                self.i = k
                break
        if any(getattr(o, "mesa", None) is not None for o in self.opciones) and not habia:
            self.i = 0                                           # la primera mesa que llega: Intro ya la atiende
        if hablar:
            self.leer()

    def tecla(self, ev):
        if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self.app.son("menu_atras")
            self.turno.preguntar()
            return
        super().tecla(ev)

    def actualizar(self, dt):
        super().actualizar(dt)
        self.turno.pasa(dt)


class MenuMesa(Menu):
    """Un menú abierto sobre una mesa: el tiempo del turno sigue corriendo. Si la mesa se va, el menú se cierra."""

    def __init__(self, turno, g, *a, **kw):
        self.turno, self.g = turno, g
        super().__init__(turno.app, *a, **kw)

    def tecla(self, ev):
        if ev.key in (pygame.K_LEFT, pygame.K_RIGHT) and self.opciones and self.opciones[self.i].ajuste:
            self.opciones[self.i].ajuste(1 if ev.key == pygame.K_RIGHT else -1)      # se oye lo que queda apuntado, sin releer la opción
        else:
            super().tecla(ev)

    def actualizar(self, dt):
        super().actualizar(dt)
        self.turno.pasa(dt)
        if self.g not in self.turno.mesas and self in self.app.pila:
            self.app.cerrar(self)
