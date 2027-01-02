"""Pasamontañas, máscaras y ropa que tapa la cara, y la doble vida de quien los usa.

Se compran a las claras en una tienda de ropa o en el almacén de contrabando, y se ponen y se quitan desde el móvil, en
Encargos y oficios, Disfraces y uniformes. Con la cara tapada:

- quien ve un delito no sabe decir quién ha sido: muchas veces no hay denuncia que valga, y tu nombre no va de boca en boca;
- las pruebas (huellas, casquillos, cámaras, el coche) se quedan donde estaban: la máscara no las borra;
- un agente que se te acerque sospecha de quien va tapado por la calle, y te pide que te descubras (cara_tapada.py);
- cada delito la desgasta, y al final se rompe.

A cara descubierta, a veces un vecino te reconoce y se lo cuenta al barrio, que te mira peor. Si los tuyos van contigo a
cara descubierta, pueden reconocerles a ellos: se les compra un juego, y se lo ponen cuando te la pones tú.

Opción «mascaras»: no, facil (se gastan la mitad, tapan más y nadie te reconoce de más) o normal. Solo sin conexión. Los
números, las frases y las máscaras, en calle_cielo.json (mascaras y mascaras_tipos). Se guarda en j.mascaras."""
import random

from .ajustes import Ajustes, quien_es
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar
from . import foro_183c, retransmisiones, policia_personal

GRADOS = ("no", "facil", "normal")

AJ = Ajustes("mascaras", {
    "facil_tapa": 15, "facil_gasta": 0.5, "minimo_puntos": 8, "gasta_cada": 20, "reconocen_pct": 25, "reconocen_cada": 180, "opinion": 3, "prestigio": 2,
    "sin_banda_pct": 35, "vigilancia_pct": 50, "agente_metros": 12, "agente_segundos": 5, "agente_busqueda": 1,
    "banda_precio": 90, "banda_usos": 12,
}, {
    "tipos_ropa": ["ropa"], "tipos_contrabando": ["contrabando", "proveedor"],
    "frases_comprar": [tr("Pagas {euros} y te lo guardas doblado en el bolsillo, sin que nadie pregunte.")],
    "frases_poner": [tr("Te tapas la cara con {mascara}. A ver quién te reconoce ahora."), tr("Te pones {mascara}. Solo se te ven los ojos.")],
    "frases_quitar": [tr("Te quitas {mascara} y te la guardas. Vuelves a tener cara.")],
    "frases_rota": [tr("{mascara}: ya no da más de sí. Se ha roto y hay que comprar otra.")],
    "frases_tapado": [tr("Te han visto, pero con la cara tapada nadie sabe decir quién era."), tr("«Llevaba la cara tapada», dirán. Con eso no van a ninguna parte.")],
    "frases_reconocido": [tr("Alguien del barrio te ha reconocido. Esto se va a comentar."), tr("«¡Yo esa cara la conozco!», se oye a tu espalda.")],
    "frases_banda": [tr("A ti no se te ve la cara, pero a los tuyos sí: a uno le han reconocido.")],
    "frases_agente": [tr("Un agente se fija en que vas con la cara tapada. Aléjate o descúbrete.")],
    "frases_agente_busca": [tr("«¡A ver, descúbrase la cara!». Al agente no le has gustado nada.")],
    "frases_banda_poner": [tr("Los tuyos se tapan la cara también.")],
}, cero=("facil_tapa", "reconocen_pct", "opinion", "prestigio", "sin_banda_pct", "vigilancia_pct", "agente_busqueda"))

TIPOS_SERIE = [
    {"id": "pasamontanas", "nombre": tr("un pasamontañas"), "precio": 35, "usos": 10, "tapa": 80, "donde": "todas", "desc": tr("De punto, negro, con tres agujeros. Da calor, pero tapa.")},
]
TIPOS = [dict(x) for x in TIPOS_SERIE]


def configurar(d):
    TIPOS[:] = [x for x in d.get("mascaras_tipos") or [] if isinstance(x, dict) and x.get("id") and x.get("nombre")] or [dict(x) for x in TIPOS_SERIE]


def tipo(ident):
    return next((x for x in TIPOS if x["id"] == ident), None)


def _may(t):
    return t[:1].upper() + t[1:]


@registrar
class Mascaras(Subsistema):
    nombre = "mascaras"

    def __init__(self, p):
        super().__init__(p)
        self.t_agente = 0.0                      # segundos que lleva un agente mirándote con la cara tapada
        self.t_gasto = -999.0
        self.t_reconocido = -9999.0

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)

    # ------------------------------------------------------------------ lo que preguntan los demás
    def grado(self):
        g = self.p.cfg["mascaras"]
        return "no" if self.p.en_servidor else g if g in GRADOS else "normal"

    def activa(self):
        return self.grado() != "no"

    def puesta(self):
        """La máscara que llevas, o None."""
        st = self.j.mascaras
        return tipo(st.puesta) if self.activa() and st.puesta in st.tienes else None

    def _banda_descubierta(self):
        return self.j.mascaras.banda <= 0 and bool(foro_183c.aliados_contigo(self.p))

    def nombre_callado(self):
        """¿Pasa lo que has hecho sin que nadie diga tu nombre? (los rumores, crimen_memoria.cm_suceso)"""
        return self.puesta() is not None

    def factor_vigilancia(self):
        return AJ("vigilancia_pct") / 100.0 if self.puesta() else 1.0

    # ------------------------------------------------------------------ cuando alguien ve un delito
    def te_tapa(self, puntos):
        """Desde combate.delito, cuando lo ha visto un vecino y ningún agente: True si con la cara tapada no cuenta."""
        m = self.puesta()
        if m is None:
            if self.activa():
                self._a_cara_descubierta(puntos)
            return False
        if self._banda_descubierta() and random.random() * 100 < AJ("sin_banda_pct"):
            self.p.decir(quien_es(AJ.frase("frases_banda")))
            self._gastar(puntos)
            return False
        tapa = float(m.get("tapa", 70)) + (AJ("facil_tapa") if self.grado() == "facil" else 0.0)
        self._gastar(puntos)
        if random.random() * 100 >= tapa:
            return False
        if self.p.t - self.t_reconocido >= AJ("gasta_cada"):
            self.t_reconocido = self.p.t
            self.p.decir(quien_es(AJ.frase("frases_tapado")))
        return True

    def _gastar(self, puntos):
        p, st = self.p, self.j.mascaras
        if puntos < AJ("minimo_puntos") or p.t - self.t_gasto < AJ("gasta_cada"):
            return                                               # una pelea seguida cuenta como una vez
        self.t_gasto = p.t
        if st.banda > 0 and foro_183c.aliados_contigo(p):
            st.banda -= 1
        if p.truco("disfraces_duraderos"):
            return
        st.tienes[st.puesta] = round(st.tienes[st.puesta] - (AJ("facil_gasta") if self.grado() == "facil" else 1.0), 2)
        if st.tienes[st.puesta] <= 0:
            m = tipo(st.puesta)
            del st.tienes[st.puesta]
            st.puesta = ""
            p.decir(_may(quien_es(AJ.frase("frases_rota", mascara=m["nombre"]))))

    def _a_cara_descubierta(self, puntos):
        """Sin nada que te tape, a veces un vecino te reconoce: el barrio te mira peor."""
        p = self.p
        if self.grado() != "normal" or puntos < AJ("minimo_puntos") or p.t - self.t_reconocido < AJ("reconocen_cada") or random.random() * 100 >= AJ("reconocen_pct"):
            return
        self.t_reconocido = p.t
        for g in p.gr_de_barrio(p.cm_barrio()):
            p.gr_cambiar(g["id"], -AJ("opinion"))
        p.cambiar_ciudadania(-AJ("prestigio"))
        p.decir(quien_es(AJ.frase("frases_reconocido")))

    # ------------------------------------------------------------------ un agente que te ve tapado
    def _al_tiempo(self, minutos=0, dt=0.0):
        p = self.p
        if not self.puesta() or p.j.veh is not None or p.j.estrellas > 0 or p.cfg["sin_policia"] or p.transicion or retransmisiones.fuera_de_vista(p):
            self.t_agente = 0.0
            return
        if p.sis.cara_tapada.en_tregua() or p.app.pila[-1] is not p:      # ya has hablado con uno, o estás en un menú (cara_tapada.py)
            return
        x, y = p.pos()
        if not any(policia_personal.en_servicio(p, q) and q.dist(x, y) <= AJ("agente_metros") for q in p.personas):
            self.t_agente = 0.0
            return
        if self.t_agente == 0.0:
            p.decir(quien_es(AJ.frase("frases_agente")), prioridad="urgente")
        self.t_agente += dt
        if self.t_agente >= AJ("agente_segundos"):
            self.t_agente = 0.0
            if not p.sis.cara_tapada.agente_pide():              # por las buenas, con un menú (cara_tapada.py)
                p.decir(quien_es(AJ.frase("frases_agente_busca")), True)
                self.te_busca()

    def te_busca(self):
        """No te has descubierto: la policía va a por ti."""
        if AJ.entero("agente_busqueda"):
            self.p.poner_busqueda(AJ.entero("agente_busqueda"))

    # ------------------------------------------------------------------ ponérsela y quitársela
    def poner(self, ident):
        st, p = self.j.mascaras, self.p
        if ident not in st.tienes or tipo(ident) is None:
            return
        st.puesta = ident
        p.son("go_uniforme", cat="interfaz")
        p.decir(quien_es(AJ.frase("frases_poner", mascara=tipo(ident)["nombre"])) + (" " + AJ.frase("frases_banda_poner") if st.banda > 0 and foro_183c.aliados_contigo(p) else ""), True)

    def quitar(self):
        m, p = self.puesta(), self.p
        self.j.mascaras.puesta = ""
        if m:
            p.son("go_uniforme", cat="interfaz", tono=0.85)
            p.decir(quien_es(AJ.frase("frases_quitar", mascara=m["nombre"])), True)

    def opciones_movil(self, refrescar):
        """Dentro de Disfraces y uniformes (disfraces.menu_movil)."""
        if not self.activa():
            return []

        def y_leer(f):
            return lambda: (f(), refrescar())
        st, m = self.j.mascaras, self.puesta()
        ops = [Opcion(tr("Quitarte {u}").format(u=m["nombre"]), y_leer(self.quitar), callado=True, ayuda=tr("Vuelves a llevar la cara descubierta."))] if m else []
        for i in list(st.tienes):
            t = tipo(i)
            if t and i != st.puesta:
                ops.append(Opcion(tr("Ponerte {u}. Aguanta {n} veces más").format(u=t["nombre"], n=int(st.tienes[i] + 0.99)), y_leer(lambda i=i: self.poner(i)), callado=True,
                                  ayuda=quien_es(str(t.get("desc", ""))) + " " + tr("Con la cara tapada, a quien vea lo que haces le cuesta decir quién ha sido, pero las pruebas que dejes siguen ahí, y a un agente "
                                                                         "que se te acerque no le gustará.")))
        if not st.tienes:
            ops.append(Opcion(tr("No tienes nada con lo que taparte la cara"), ayuda=tr("Pasamontañas, bragas de cuello y máscaras se compran en las tiendas de ropa y, sin preguntas, en el almacén de contrabando.")))
        if st.banda > 0:
            ops.append(Opcion(tr("Los tuyos tienen con qué taparse: les aguanta {n} veces más").format(n=st.banda), ayuda=tr("Se tapan cuando te tapas tú.")))
        return ops

    # ------------------------------------------------------------------ comprarlas
    def opciones_lugar(self, l):
        """En una tienda de ropa o en el contrabando (golpes_oficios.con_lugar)."""
        if not self.activa():
            return []
        donde = "ropa" if l.tipo in AJ.lista("tipos_ropa") else "contrabando" if l.tipo in AJ.lista("tipos_contrabando") else ""
        return [Opcion(tr("Pasamontañas y máscaras"), lambda: self.menu_compra(donde),
                       ayuda=tr("Para que no se te vea la cara: cuánto tapan, cuánto aguantan y un juego para los tuyos. Después, se ponen desde el móvil, en Encargos y oficios."))] if donde else []

    def comprar(self, t):
        st = self.j.mascaras
        if not self.p.pagar(int(t.get("precio", 30))):
            return
        st.tienes[t["id"]] = float(t.get("usos", 8))
        self.p.decir(quien_es(AJ.frase("frases_comprar", euros=euros(int(t.get("precio", 30))))), True)

    def comprar_banda(self):
        if self.p.pagar(AJ.entero("banda_precio")):
            self.j.mascaras.banda = AJ.entero("banda_usos")
            self.p.decir(quien_es(AJ.frase("frases_comprar", euros=euros(AJ.entero("banda_precio")))), True)

    def menu_compra(self, donde):
        app = self.p.app

        def y_leer(f):
            return lambda: (f(), m.refrescar(False))

        def ops():
            lista = []
            for t in TIPOS:
                if t.get("donde", "todas") not in ("todas", donde):
                    continue
                queda = self.j.mascaras.tienes.get(t["id"])
                lista.append(Opcion(tr("{u}: {e}. Tapa un {t} por ciento y aguanta {n} veces").format(u=_may(t["nombre"]), e=euros(int(t.get("precio", 30))), t=int(t.get("tapa", 70)), n=int(t.get("usos", 8)))
                                    + ("" if queda is None else tr(". Ya tienes: comprar otra la deja como nueva")), y_leer(lambda t=t: self.comprar(t)), callado=True, ayuda=quien_es(str(t.get("desc", "")))))
            if self.j.banda > 0:
                lista.append(Opcion(tr("Un juego de pasamontañas para los tuyos: {e}").format(e=euros(AJ.entero("banda_precio"))), y_leer(self.comprar_banda), callado=True,
                                    ayuda=tr("Se tapan la cara cuando te la tapas tú. Sin él, si van contigo, pueden reconocerles a ellos. Aguanta {n} veces.").format(n=AJ.entero("banda_usos"))))
            return lista
        m = Menu(app, tr("Pasamontañas y máscaras"), ops)
        app.abrir(m)


def opciones(si_no, lista_p, D):
    return [lista_p("mascaras", tr("Pasamontañas y máscaras"), {"no": tr("no"), "facil": tr("fácil"), "normal": tr("normal")},
                    tr("Con normal, que es lo de serie, puedes taparte la cara: se compran en las tiendas de ropa y en el almacén de contrabando, y se ponen desde el móvil, en Encargos y oficios, Disfraces y "
                       "uniformes. Con la cara tapada, muchas veces quien te ve no sabe decir quién eras, y no se habla de ti por la calle; pero las pruebas que dejas siguen ahí, un agente que se te acerque "
                       "sospecha, y se gastan con el uso. A cara descubierta, a veces te reconoce un vecino y el barrio te mira peor. A los de tu banda se les compra un juego aparte. Con fácil, tapan más, duran "
                       "el doble y nadie te reconoce de más. Con no, no hay máscaras. Solo sin conexión."))]
