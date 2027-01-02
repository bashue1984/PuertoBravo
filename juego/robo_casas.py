"""Robar en casas, con sigilo y de oído (1.8.6, issues 143 y 147).

Desde el móvil, en «Robar en una casa», buscas una vivienda en un barrio de la localidad donde estás: el juego te dice
quién vive (una familia, alguien mayor, alguien con dinero...) y te la marca en el GPS. Allí:

- Vigilar la casa: una hora mirando y escuchando. Cada vez sabes algo más: a qué horas está vacía, si hay perro, si tiene
  alarma o cámara. Lo que no sabes, lo descubres dentro, y peor.
- Entrar: por la puerta con ganzúa (callado, si llevas), por una ventana (un cristal que suena) o por la terraza. Dentro,
  habitación a habitación (el salón, la cocina, el dormitorio, el despacho), registras con calma o deprisa. Todo hace ruido,
  y el ruido se suma: el perro ladra, la alarma pita, los vecinos se despiertan. Si los dueños vuelven, te escondes, sales
  por la ventana o te plantas.
- Salir con lo que lleves. Lo de valor se vende solo al perista y es dinero negro. Sin guantes dejas huellas, y la casa lo
  cuenta: un robo en una casa entra en la memoria del crimen (rumores, pruebas, vigilancia del barrio).

Los perfiles de las casas, las habitaciones y lo que hay en ellas están en los datos (evolucion.json, perfiles_casa y
ajuste_robo_casas) y en el editor. Opción «Robar en casas» (Opciones, La calle: gente, policía y bandas): sí o no.
Subsistema p.sis.robo_casas; el estado en j.robo_casas (estado_evolucion.py).
"""
import math
import random

from . import traje_sigilo_estado as TS
from . import contenido, pacifismo
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Menu, Opcion
from .formato import euros
from . import mundo as M

AJ = Ajustes("robo_casas", {
    "ruido_max": 100, "ruido_calma": 8, "ruido_prisa": 22, "ruido_ventana": 30, "ruido_ganzua": 6, "ruido_terraza": 14, "ladrido": 18,
    "alarma_ruido": 35, "vecinos_busqueda": 2, "pillado_busqueda": 3, "vuelven_pct": 12, "vigilar_horas": 1, "metros": 12,
    "botin_calma": 1.0, "botin_prisa": 0.6, "perista_pct": 45, "fama": 1,
}, {
    "frases_busca": [tr("Te marcan una casa en {barrio}: vive {quien}. Ve hasta allí, vigílala y decide.")],
    "frases_vigila": [tr("Una hora mirando la casa desde la acera de enfrente. {pista}")],
    "frases_entras": [tr("Estás dentro. Silencio. El olor de una casa ajena.")],
    "frases_ladra": [tr("¡Un perro! Ladra como loco desde el pasillo.")],
    "frases_alarma": [tr("Un pitido: la alarma cuenta los segundos antes de saltar.")],
    "frases_alarma_corta": [tr("Encuentras el panel y arrancas un cable. El pitido se calla.")],
    "frases_alarma_salta": [tr("La alarma salta: una sirena que se oye en toda la calle.")],
    "frases_vuelven": [tr("Un coche aparca en la puerta y oyes llaves en la cerradura. ¡Vuelven!")],
    "frases_vecinos": [tr("Se enciende una luz en la casa de al lado. Alguien grita que va a llamar a la policía.")],
    "frases_sales": [tr("Sales a la calle con {botin}. Nadie te ha visto, o eso crees.")],
    "frases_nada": [tr("Sales con las manos vacías.")],
    "frases_lejos": [tr("Estás lejos de la casa. Sigue el GPS.")],
}, cero=("ruido_ganzua", "vuelven_pct", "fama"))


def _p(**kw):
    return kw


PERFILES_SERIE = [
    _p(id="familia", quien=tr("una familia con dos niños"), ausente=[9, 17], perro=40, alarma=30, camara=10, botin=900),
    _p(id="mayor", quien=tr("un señor mayor que vive solo"), ausente=[10, 13], perro=20, alarma=10, camara=0, botin=600),
    _p(id="rico", quien=tr("alguien con dinero, que viaja mucho"), ausente=[8, 22], perro=30, alarma=90, camara=70, botin=3500),
    _p(id="joven", quien=tr("una pareja joven que trabaja de noche"), ausente=[21, 6], perro=10, alarma=20, camara=10, botin=700),
    _p(id="coleccionista", quien=tr("un coleccionista muy desconfiado"), ausente=[16, 19], perro=60, alarma=80, camara=50, botin=5000),
]
HABITACIONES = [("salon", tr("el salón"), 1.0), ("cocina", tr("la cocina"), 0.4), ("dormitorio", tr("el dormitorio"), 1.4), ("despacho", tr("el despacho"), 1.2)]
COSAS = {"salon": [tr("una tele pequeña"), tr("un reloj de pared antiguo"), tr("un portátil")], "cocina": [tr("un sobre con dinero en un bote de galletas"), tr("una cubertería de plata")],
         "dormitorio": [tr("unas joyas"), tr("un fajo de billetes en un calcetín"), tr("un reloj caro")], "despacho": [tr("una caja con dinero"), tr("una cámara de fotos"), tr("una tableta")]}
_DATOS = {"perfiles": [dict(x) for x in PERFILES_SERIE]}
_AZAR = random.Random()                                         # sus tiradas no tocan el azar del resto del juego


def configurar(d):
    v = [x for x in d.get("perfiles_casa", []) if isinstance(x, dict) and x.get("id") and x.get("quien")]
    _DATOS["perfiles"] = v or [dict(x) for x in PERFILES_SERIE]


def perfiles():
    return _DATOS["perfiles"]


def _cfg(p, k, serie):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


def _en_hora(h, franja):
    a, b = int(franja[0]), int(franja[1])
    return a <= h < b if a <= b else (h >= a or h < b)


@registrar
class RoboCasas(Subsistema):
    nombre = "robo_casas"

    def conectar(self, eventos):
        pass

    def activo(self):
        p = self.p
        return _cfg(p, "robo_casas", True) is not False and contenido.permite(p, "robo_casas") and getattr(p.mundo, "tipo", "") not in ("mar", "recinto")

    def st(self):
        return self.j.robo_casas

    # ------------------------------------------------------------------ buscar
    def buscar(self, azar=_AZAR):
        p, st = self.p, self.st()
        if pacifismo.activo(p):
            return tr(pacifismo.MOTIVO)
        barrios = list(getattr(p.mundo, "barrios", []) or [])
        if not barrios:
            return tr("Aquí no hay casas que robar.")
        b = azar.choice(barrios)
        perfil = azar.choice(perfiles())
        x, y = self._punto(b, azar)
        st.casa = {"perfil": perfil["id"], "barrio": b.get("nombre", ""), "x": x, "y": y, "mapa": p.mundo.id, "sabe": [],
                   "perro": azar.random() * 100 < float(perfil.get("perro", 0)), "alarma": azar.random() * 100 < float(perfil.get("alarma", 0)),
                   "camara": azar.random() * 100 < float(perfil.get("camara", 0)), "robada": False}
        p.fijar_gps(x, y, tr("la casa de {b}").format(b=b.get("nombre", "")), callar=True)
        return AJ.frase("frases_busca", barrio=b.get("nombre", ""), quien=perfil["quien"])

    def _punto(self, b, azar):
        """Un portal cualquiera en ese barrio: en la acera de una de sus manzanas."""
        try:
            i0, i1 = (int(v) for v in b.get("i", [0, 0]))
            j0, j1 = (int(v) for v in b.get("j", [0, 0]))
        except (TypeError, ValueError):
            x, y = self.p.pos()
            return x, y
        bi, bj = azar.randint(i0, max(i0, i1 - 1)), azar.randint(j0, max(j0, j1 - 1))
        return bi * M.B + M.ACERA - 1.5, (bj + 0.5) * M.B

    def perfil(self):
        c = self.st().casa
        return next((x for x in perfiles() if x["id"] == c.get("perfil")), perfiles()[0]) if c else None

    def cerca(self):
        p, c = self.p, self.st().casa
        if not c or c.get("mapa") != p.mundo.id:
            return False
        x, y = p.pos()
        return math.hypot(x - c["x"], y - c["y"]) <= AJ("metros")

    # ------------------------------------------------------------------ vigilar
    def vigilar(self, azar=_AZAR):
        p, c = self.p, self.st().casa
        if pacifismo.activo(p):
            return tr(pacifismo.MOTIVO)
        if not self.cerca():
            return AJ.frase("frases_lejos")
        pf = self.perfil()
        p.pasar_horas(AJ.entero("vigilar_horas"))
        pistas = [("horario", tr("Ves salir a quien vive allí: suele estar fuera de las {a} a las {b}.").format(a=pf["ausente"][0], b=pf["ausente"][1])),
                  ("perro", tr("Se oye un perro dentro.") if c["perro"] else tr("No se oye ningún perro.")),
                  ("alarma", tr("Hay una caja de alarma sobre la puerta.") if c["alarma"] else tr("No ves ninguna alarma.")),
                  ("camara", tr("Una cámara pequeña apunta a la entrada.") if c["camara"] else tr("No hay cámaras a la vista."))]
        nuevas = [x for x in pistas if x[0] not in c["sabe"]]
        if not nuevas:
            return tr("Ya sabes todo lo que se puede saber desde fuera.")
        clave, texto = azar.choice(nuevas)
        c["sabe"].append(clave)
        if clave == "perro" and c["perro"]:
            p.son("ladrido", vol=0.4)
        return AJ.frase("frases_vigila", pista=texto)

    def sabido_txt(self):
        c = self.st().casa
        pf = self.perfil()
        if not c:
            return ""
        partes = [tr("Vive {q}").format(q=pf["quien"])]
        if "horario" in c["sabe"]:
            partes.append(tr("vacía de las {a} a las {b}").format(a=pf["ausente"][0], b=pf["ausente"][1]))
        for k, si, no in (("perro", tr("con perro"), tr("sin perro")), ("alarma", tr("con alarma"), tr("sin alarma")), ("camara", tr("con cámara"), tr("sin cámara"))):
            if k in c["sabe"]:
                partes.append(si if c[k] else no)
        return ", ".join(partes) + "."

    # ------------------------------------------------------------------ dentro
    def entrar(self, como, azar=_AZAR):
        p, c = self.p, self.st().casa
        if pacifismo.avisar(p):
            return
        if not self.cerca():
            return p.app.decir(AJ.frase("frases_lejos"), True)
        ruido = {"forzada": AJ("ruido_ganzua") * self.p.sis.oficios_oido.factor_ganzua(), "forzada_ruidosa": AJ("ruido_ventana"), "puerta": AJ("ruido_ganzua") * self.p.sis.oficios_oido.factor_ganzua(),
                 "ventana": AJ("ruido_ventana"), "terraza": AJ("ruido_terraza")}[como]
        if como == "puerta":
            if p.j.objetos.get("ganzua", 0) <= 0:
                return p.app.decir(tr("Sin ganzúas no abres esa cerradura. Se compran en algunas tiendas."), True)
            p.son("ganzua", cat="interfaz")
        elif como in ("forzada", "forzada_ruidosa"):
            p.son("puerta", cat="interfaz")
        elif como == "ventana":
            p.son("cristal", vol=0.7)
        else:
            p.son("caza_crujido", vol=0.6)
        c["dentro"] = {"ruido": 0 if TS.activo(p) else ruido, "botin": 0, "cosas": [], "hechas": [], "alarma": c["alarma"], "ladrado": False}
        p.sis.contenido.instancia_abrir("robo_casa", c.get("barrio", ""), self.grupo_cerca())      # en un servidor, una escena privada
        p.decir(AJ.frase("frases_entras"))
        if c["alarma"] and not TS.activo(p):
            p.son("alarma", vol=0.5)
            p.decir(AJ.frase("frases_alarma"))
        self._casa(azar)

    def _ruido(self, n, azar):
        p, d = self.p, self.st().casa["dentro"]
        if TS.activo(p):
            return
        d["ruido"] += n
        c = self.st().casa
        if c["perro"] and not d["ladrado"] and d["ruido"] >= AJ("ladrido"):
            d["ladrado"] = True
            d["ruido"] += AJ("ladrido")
            p.son("ladrido", vol=0.8)
            p.decir(AJ.frase("frases_ladra"))

    def _casa(self, azar):
        p, c = self.p, self.st().casa
        d = c["dentro"]
        if not TS.activo(p) and d["ruido"] >= AJ("ruido_max"):
            return self._pillado(tr("los vecinos"), azar)
        hora = int(p.reloj // 60) % 24
        pf = self.perfil()
        if not TS.activo(p) and (not _en_hora(hora, pf["ausente"]) and azar.random() * 100 < AJ("vuelven_pct") * 3
                                 or azar.random() * 100 < AJ("vuelven_pct") / 3.0):
            return self._vuelven(azar)
        ops = []
        if d["alarma"] and not TS.activo(p):
            ops.append(Opcion(tr("Buscar el panel de la alarma y cortarla"), lambda: self._cortar(azar), ayuda=tr("Hace algo de ruido, pero si no la cortas, salta.")))
        from . import necesidades_npc
        if necesidades_npc.local(p) and not d.get("caja_abierta"):
            def forzar_caja():
                from . import cerraduras
                con = p.j.objetos.get("ganzua", 0) > 0

                def vigente():
                    return bool(self.st().casa is c and c.get("dentro") is d and m in p.app.pila and not d.get("caja_abierta"))

                def abierta():
                    d["caja_abierta"] = True
                    self._cerrar_y()
                    d["botin"] += int(float(self.perfil().get("botin", 800)) / 8)
                    d["cosas"].append(tr("una caja con dinero"))
                    self._ruido(AJ("ruido_ganzua" if con else "ruido_ventana"), azar)
                    self._casa(azar)

                return cerraduras.ofrecer(p, tr("Caja cerrada"), vigente, abierta)
            ops.append(Opcion(tr("Caja cerrada"), forzar_caja))
        for hid, nombre, valor in HABITACIONES:
            if hid in d["hechas"]:
                continue
            ops.append(Opcion(tr("Registrar {h} con calma").format(h=nombre), (lambda hid=hid, v=valor: self._registrar(hid, v, True, azar)), ayuda=tr("Más tiempo, menos ruido, más botín.")))
            ops.append(Opcion(tr("Registrar {h} deprisa").format(h=nombre), (lambda hid=hid, v=valor: self._registrar(hid, v, False, azar)), ayuda=tr("Rápido, pero hace ruido y se te escapan cosas.")))
        ops.append(Opcion(tr("Salir con lo que llevas"), lambda: self._salir(azar), ayuda=tr("Te vas por donde entraste.")))
        nivel = tr("casi nada") if d["ruido"] < 30 else tr("algo") if d["ruido"] < 60 else tr("demasiado")
        m = Menu(p.app, tr("Dentro de la casa. Ruido: {n}. Llevas {b}.").format(n=nivel, b=euros(d["botin"])), ops, escapable=False)
        p.app.abrir(m)

    def _cerrar_y(self):
        p = self.p
        if isinstance(p.app.pila[-1], Menu) and p.app.pila[-1] is not p:
            p.app.cerrar(p.app.pila[-1])

    def _cortar(self, azar):
        if pacifismo.avisar(self.p):
            return
        self._cerrar_y()
        d = self.st().casa["dentro"]
        d["alarma"] = False
        self._ruido(10, azar)
        self.p.son("caza_crujido", vol=0.4)
        self.p.decir(AJ.frase("frases_alarma_corta"))
        self._casa(azar)

    def _registrar(self, hid, valor, calma, azar):
        p = self.p
        if pacifismo.avisar(p):
            return
        self._cerrar_y()
        c = self.st().casa
        d = c["dentro"]
        d["hechas"].append(hid)
        p.pasar_horas(0.5 if calma else 0.2)
        p.son("caza_pasos", vol=0.4)
        if d["alarma"] and not TS.activo(p):
            d["alarma"] = False
            d["ruido"] += AJ("alarma_ruido")
            p.son("alarma_robo", vol=0.9)
            p.decir(AJ.frase("frases_alarma_salta"))
        self._ruido(AJ("ruido_calma") if calma else AJ("ruido_prisa"), azar)
        pf = self.perfil()
        n = int(float(pf.get("botin", 800)) * valor / 4.0 * (AJ("botin_calma") if calma else AJ("botin_prisa")) * azar.uniform(0.5, 1.5))
        cosa = azar.choice(COSAS.get(hid) or [tr("algo de valor")])
        d["botin"] += n
        d["cosas"].append(cosa)
        p.decir(tr("En {h} encuentras {c}.").format(h=dict((a, b) for a, b, _ in HABITACIONES)[hid], c=cosa) + " " + p.sis.historia_mas.cuarto(azar))      # lo que cuenta el cuarto (historia_mas.py)
        self._casa(azar)

    def _vuelven(self, azar):
        p = self.p
        p.son("llaves_local", vol=0.7)
        p.decir(AJ.frase("frases_vuelven"))

        def esconderte():
            p.app.cerrar(m)
            if azar.random() < 0.5:
                p.decir(tr("Te metes en un armario. Pasan de largo; al rato sales por la ventana del baño."))
                return self._salir(azar)
            return self._pillado(tr("los dueños"), azar)

        def ventana():
            p.app.cerrar(m)
            p.son("cristal", vol=0.6)
            p.decir(tr("Saltas por una ventana y corres. Pierdes parte de lo que llevabas."))
            self.st().casa["dentro"]["botin"] //= 2
            self._salir(azar)

        def plantarte():
            if pacifismo.avisar(p):
                return
            p.app.cerrar(m)
            p.decir(tr("Les plantas cara. Gritan, y tú sales corriendo con lo que llevas; pero te han visto bien."))
            p.delito(3, tr("robo en una casa con los dueños dentro"), siempre=True)
            self._salir(azar, visto=True)
        m = Menu(p.app, tr("¡Vuelven los dueños!"), [Opcion(tr("Esconderte"), esconderte, ayuda=tr("Si no te encuentran, sales luego.")),
                                                    Opcion(tr("Salir por una ventana"), ventana, ayuda=tr("Te vas seguro, pero pierdes la mitad del botín.")),
                                                    Opcion(tr("Plantarte"), plantarte, ayuda=tr("Sales con todo, pero te han visto: la policía te busca."))], escapable=False)
        p.app.abrir(m)

    def _pillado(self, quien, azar):
        p = self.p
        p.son("sirena_lejana", vol=0.6)
        p.decir(AJ.frase("frases_vecinos"))
        p.j.estrellas = max(int(p.j.estrellas or 0), AJ.entero("vecinos_busqueda"))
        self._salir(azar, visto=True)

    def _salir(self, azar, visto=False):
        p, st = self.p, self.st()
        self._cerrar_y()
        c = st.casa
        if pacifismo.activo(p):
            p.sis.contenido.instancia_cerrar(0, 0, "nada")
            st.casa = {}
            p.cancelar_gps()
            return pacifismo.avisar(p)
        d = c.get("dentro") or {}
        botin = int(d.get("botin", 0))
        delito = AJ.entero("pillado_busqueda") if visto else 0
        if botin > 0:
            neto = int(botin * AJ("perista_pct") / 100.0)
            parte = p.sis.contenido.instancia_cerrar(neto, delito)  # en un servidor: su escena privada, a partes con tu grupo
            if parte is None:
                contenido.ingreso(p, "robo_casas", neto)          # o, sin escena, un ingreso que se justifica
            else:
                neto = parte
            p.j.dinero += neto
            if hasattr(p, "hon_negro"):
                p.hon_negro(neto)
            p.j.stats["robos_casa"] = p.j.stats.get("robos_casa", 0) + 1
            if hasattr(p, "cambiar_reputacion"):
                p.cambiar_reputacion(AJ("fama"))
            p.son("dinero", cat="interfaz", vol=0.5)
            p.decir(AJ.frase("frases_sales", botin=", ".join(d.get("cosas", [])) or euros(botin)) + " " + tr("El perista te da {e}.").format(e=euros(neto)))
        else:
            p.sis.contenido.instancia_cerrar(0, delito, "nada")
            p.decir(AJ.frase("frases_nada"))
        try:
            p.cm_suceso("robo_casa", c.get("x"), c.get("y"))              # la casa lo cuenta: pruebas, rumores y vigilancia (crimen_memoria.py)
        except (AttributeError, TypeError, KeyError):
            pass
        if not TS.activo(p) and c.get("camara") and not visto and azar.random() < 0.5:
            p.decir(tr("La cámara de la entrada te ha grabado. Ojo con lo que se sabe de ti."))
        st.casa = {}
        if hasattr(p, "cancelar_gps"):
            p.cancelar_gps()

    def grupo_cerca(self):
        """En un servidor, los de tu grupo que están contigo entran en la escena privada (contenido_red.py)."""
        p = self.p
        sv = getattr(p, "sv", None) or {}
        if not getattr(p, "en_servidor", False) or sv.get("grupo") is None:
            return []
        x, y = p.pos()
        return [m["id"] for m in p.sv.get("miembros") or [] if m.get("id") != p.sv.get("id") and m.get("id") in p.remotos
                and p.remotos[m["id"]].dist(x, y) < 25]

    def marcar(self):
        c = self.st().casa
        self.p.fijar_gps(c["x"], c["y"], tr("la casa de {b}").format(b=c.get("barrio", "")), callar=True)
        return tr("Marcada en el GPS.")

    def olvidar(self):
        self.st().casa = {}
        return tr("Te olvidas de esa casa.")

    # ------------------------------------------------------------------ el móvil
    def opciones_movil(self, Opcion_):
        if not self.activo():
            return contenido.opciones_fuera(self.p, "robo_casas", Opcion_, tr("Robar en una casa"))      # en un servidor que no lo tiene, dice por qué
        return [Opcion_(tr("Robar en una casa"), self.menu, ayuda=tr("Buscar una casa, vigilarla para saber cuándo está vacía y entrar con sigilo. Todo hace ruido."))]

    def menu(self):
        p, st = self.p, self.st()
        if pacifismo.avisar(p):
            return

        def decir(fn):
            def f():
                t = fn()
                if t:
                    p.app.decir(t, True)
                m.refrescar(False)
            return f

        def entrar(como):
            def f():
                if como == "puerta":
                    from . import cerraduras, necesidades_npc
                    if necesidades_npc.local(p):
                        casa = st.casa
                        con = p.j.objetos.get("ganzua", 0) > 0

                        def vigente():
                            return bool(st.casa is casa and m in p.app.pila and self.cerca() and not casa.get("dentro"))
                        def pasar():
                            p.app.cerrar(m)
                            self.entrar("forzada" if con else "forzada_ruidosa")
                        return cerraduras.ofrecer(p, tr("Forzar la cerradura"), vigente, pasar)
                p.app.cerrar(m)
                self.entrar(como)
            return f

        def ops():
            lista = []
            if not st.casa:
                lista.append(Opcion(tr("Buscar una casa en esta localidad"), decir(self.buscar), ayuda=tr("Te la marca en el GPS y te dice quién vive.")))
            else:
                lista.append(Opcion(lambda: tr("Lo que sabes: {t}").format(t=self.sabido_txt()), ayuda=tr("Lo que has visto vigilándola.")))
                if self.cerca():
                    lista.append(Opcion(tr("Vigilar la casa una hora"), decir(self.vigilar), ayuda=tr("Cada vez sabes algo más: el horario, el perro, la alarma, la cámara.")))
                    from . import necesidades_npc
                    if necesidades_npc.local(p):
                        lista.append(Opcion(tr("Forzar la cerradura"), entrar("puerta")))
                    else:
                        lista.append(Opcion(tr("Entrar por la puerta, con ganzúa"), entrar("puerta"), ayuda=tr("Lo más callado. Necesitas ganzúas.")))
                    lista.append(Opcion(tr("Entrar por una ventana"), entrar("ventana"), ayuda=tr("Un cristal roto: hace bastante ruido.")))
                    lista.append(Opcion(tr("Entrar por la terraza"), entrar("terraza"), ayuda=tr("Hay que trepar: algo de ruido.")))
                else:
                    lista.append(Opcion(tr("Marcarla otra vez en el GPS"), decir(self.marcar), ayuda=tr("Para ir hasta ella.")))
                lista.append(Opcion(tr("Olvidarte de esta casa"), decir(self.olvidar), ayuda=tr("Para buscar otra.")))
            lista.append(Opcion(tr("Volver"), lambda: p.app.cerrar(m)))
            return lista
        m = Menu(p.app, tr("Robar en una casa"), ops)
        p.app.abrir(m)


def opciones(si_no):
    return [si_no("robo_casas", tr("Robar en casas"),
                  tr("Con sí, que es lo de serie, en el móvil, en Robar en una casa, buscas una vivienda, la vigilas para saber cuándo está vacía, si hay perro, alarma o "
                     "cámara, y entras a oscuras por la puerta, una ventana o la terraza. Dentro, habitación a habitación, todo hace ruido: el perro ladra, la alarma "
                     "pita, los vecinos llaman a la policía y los dueños pueden volver. Lo que te llevas lo compra el perista. Con no, no sale."))]
