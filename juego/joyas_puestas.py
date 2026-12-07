"""Las joyas que llevas puestas y tu elegancia (1.8.5, foro, mensaje 1012). Opción «joyas_puestas» (Opciones, Vida social).

Las joyas del joyero (joyeria.py: lo que compras, encargas o haces tú) se ponen y se quitan, cada una en su sitio del
cuerpo: un anillo en cada mano, el reloj o la pulsera en cada muñeca, el cuello, las orejas y los puños. Los complementos
de la tienda de ropa (vestuario.py) siguen como siempre, y también cuentan.

- La elegancia, de 0 a 100: el estilo de la ropa, ir conjuntado y lo que valen las joyas y los complementos que llevas;
  las que tienen certificado, algo más; demasiadas a la vez, menos; sin ducharte, mucho menos.
- Se nota en la descripción de lo que llevas, en las citas, al vender coches y en los sitios elegantes (el hotel, el
  casino, la joyería, el museo, los restaurantes): una vez al día, si vas muy bien, se fijan en ti y ganas un poco de
  prestigio.
- Lo que regalas a alguien de tu vida social lo lleva puesto: sale en su ficha y a veces te lo recuerda en una cita.
- El riesgo: de noche, a pie, en un barrio de bandas, unas joyas caras atraen un tirón. Si tenían certificado, a veces
  la policía las recupera a los pocos días.

Con «elegancia y riesgo», que es lo de serie, todo; con «solo elegancia», sin tirones; con «adorno», solo se dicen, sin
efectos. Subsistema p.sis.joyas; el estado en j.joyas (estado_evolucion.py). Los números, los sitios del cuerpo y las
frases están en los datos (evolucion.json, sección joyas_puestas) y en el editor.
"""
import random

from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from . import joyeria as J
from . import vestuario
from .menus import Menu, Opcion
from .golpes_comun import en_franja

AJ = Ajustes("joyas_puestas", {
    "estilo_elegante": 40, "estilo_fiesta": 25, "estilo_calle": 10, "estilo_deporte": 5, "estilo_otro": 10, "conjunto": 10,
    "joyas_max": 40, "valor_tope": 15000, "cert": 2, "cert_max": 6, "max_piezas": 6, "sobrecarga": 8, "sucio": 20,
    "cita_div": 25, "cita_frase": 60, "vendedor_pct": 10, "prestigio_umbral": 60, "prestigio": 1,
    "riesgo_pct": 3, "riesgo_valor": 1500, "riesgo_desde": 22, "riesgo_hasta": 6, "recupera_pct": 30, "recupera_dias": 3,
    "recuerda_pct": 40, "recuerda_afinidad": 1,
}, {
    "ranuras": [tr("mano_derecha=en la mano derecha"), tr("mano_izquierda=en la mano izquierda"), tr("muneca_izquierda=en la muñeca izquierda"),
                tr("muneca_derecha=en la muñeca derecha"), tr("cuello=al cuello"), tr("orejas=en las orejas"), tr("punos=en los puños de la camisa")],
    "clases": ["anillo=mano_derecha,mano_izquierda", "reloj=muneca_izquierda,muneca_derecha", "pulsera=muneca_derecha,muneca_izquierda",
               "cadena=cuello", "collar=cuello", "pendiente=orejas", "gemelos=punos"],
    "tipos_elegantes": ["hotel", "casino", "joyeria", "museo", "restaurante", "club", "teatro", "opera", "galeria"],
    "frases_poner": [tr("Te pones {cosa} {donde}.")],
    "frases_quitar": [tr("Te quitas {cosa} y lo guardas en tu joyero.")],
    "frases_cita": [tr("{n} se fija en lo que llevas: vas muy bien.")],
    "frases_prestigio": [tr("La gente se fija en ti al entrar: tu elegancia no pasa desapercibida.")],
    "frases_tiron": [tr("¡Un tirón! Alguien pasa corriendo y te arranca {cosa}. Se pierde entre las calles.")],
    "frases_recupera": [tr("La policía ha recuperado {cosa} que te robaron de un tirón. Te lo devuelven: ya está en tu joyero.")],
    "frases_recuerda": [tr("{n} lleva {cosa} que le regalaste, y te lo hace notar con una sonrisa.")],
    "frases_lleva": [tr("Lleva {cosa} que le regalaste.")],
}, cero=("estilo_deporte", "estilo_calle", "estilo_otro", "conjunto", "cert", "cert_max", "sobrecarga", "sucio", "vendedor_pct", "prestigio",
         "riesgo_pct", "recupera_pct", "recuerda_pct", "recuerda_afinidad"))

MODOS = ("riesgo", "elegancia", "adorno")


def modo(p):
    try:
        v = p.cfg["joyas_puestas"]
    except (KeyError, TypeError, AttributeError):
        v = "riesgo"
    return v if v in MODOS else "riesgo"


def con_efectos(p):
    return modo(p) != "adorno"


def ranuras():
    """[(id, cómo se dice dónde)] de los sitios del cuerpo."""
    out = []
    for x in AJ.lista("ranuras"):
        rid, _, donde = str(x).partition("=")
        if rid.strip():
            out.append((rid.strip(), donde.strip() or rid.strip()))
    return out


def donde(rid):
    return dict(ranuras()).get(rid, rid)


def ranuras_de_clase(clase):
    for x in AJ.lista("clases"):
        c, _, rs = str(x).partition("=")
        if c.strip() == clase:
            return [r.strip() for r in rs.split(",") if r.strip()]
    return []


def clase_pieza(pz):
    d = J.pieza_def(pz.get("pieza")) or {}
    return d.get("clase") or {"reloj": "reloj"}.get(d.get("regalo"), "anillo")


@registrar
class Joyas(Subsistema):
    nombre = "joyas"

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)
        eventos.escuchar("dia_nuevo", self._al_dia)

    # ------------------------------------------------------------------ lo que llevas
    def piezas(self):
        return J.estado(self.p)["piezas"] if J.activo(self.p) else []

    def puestas(self):
        """[(ranura, pieza)] de lo que llevas del joyero; lo que ya no está en él (vendido, regalado) se quita solo."""
        por_uid = {pz.get("uid"): pz for pz in self.piezas()}
        st = self.j.joyas
        for r in [r for r, uid in st.puestas.items() if uid not in por_uid]:
            st.puestas.pop(r, None)
        orden = [r for r, _ in ranuras()]
        return sorted(((r, por_uid[uid]) for r, uid in st.puestas.items()), key=lambda x: orden.index(x[0]) if x[0] in orden else 99)

    def lleva(self, uid):
        return next((r for r, x in self.puestas() if x.get("uid") == uid), None)

    def complementos(self):
        """[(nombre, precio)] de los complementos de la tienda que llevas y son joyas (anillos, relojes, cadenas...)."""
        out = []
        for clase, nombre in self.j.accesorios.items():
            if ranuras_de_clase(clase):
                co = vestuario.complemento(self.p, nombre) or {}
                out.append((nombre, int(co.get("precio", 0) or 0)))
        return out

    def valor(self):
        return sum(int(pz.get("valor", 0) or 0) for _, pz in self.puestas()) + sum(v for _, v in self.complementos())

    def elegancia(self):
        p = self.p
        est = vestuario.estilo(p)
        e = AJ("estilo_" + est) if est in ("elegante", "fiesta", "calle", "deporte") else AJ("estilo_otro")
        if vestuario.conjuntado(p):
            e += AJ("conjunto")
        return int(max(0, min(100, round(e + self._de_las_joyas()))))

    def _de_las_joyas(self):
        """Lo que suman o restan las joyas a tu elegancia, sin la ropa (la ropa ya cuenta por su lado en las citas)."""
        p = self.p
        e = AJ("joyas_max") * min(1.0, self.valor() / max(1.0, AJ("valor_tope")))
        e += min(AJ("cert_max"), AJ("cert") * sum(1 for _, pz in self.puestas() if pz.get("cert") and not pz.get("robada")))
        n = len(self.puestas()) + len(self.complementos())
        if n > AJ.entero("max_piezas"):
            e -= AJ("sobrecarga") * (n - AJ.entero("max_piezas"))
        if getattr(p, "sucio", None) and p.sucio():
            e -= AJ("sucio")
        return e

    def elegancia_txt(self):
        e = self.elegancia()
        nivel = tr("mucha") if e >= 70 else tr("bastante") if e >= 50 else tr("algo") if e >= 25 else tr("poca")
        return tr("Tu elegancia: {nivel}, {e} de 100.").format(nivel=nivel, e=e)

    def aspecto(self):
        """Lo que se añade a la descripción de lo que llevas (vida.aspecto_txt)."""
        cosas = [J.pieza_txt(pz, corto=True) + " " + donde(r) for r, pz in self.puestas()]
        return (tr(" Joyas: ") + J.lista_txt(cosas) + ".") if cosas else ""

    # ------------------------------------------------------------------ ponerte y quitarte
    def poner(self, uid, ranura=None):
        pz = next((x for x in self.piezas() if x.get("uid") == uid), None)
        if pz is None:
            return ""
        st = self.j.joyas
        sitios = ranuras_de_clase(clase_pieza(pz)) or [r for r, _ in ranuras()][:1]
        if ranura not in sitios:
            libres = [r for r in sitios if r not in st.puestas]
            ranura = libres[0] if libres else sitios[0]
        for r, u in list(st.puestas.items()):
            if u == uid:
                st.puestas.pop(r)
        st.puestas[ranura] = uid
        self.p.son("joya_poner", cat="interfaz", vol=0.7)
        return AJ.frase("frases_poner", cosa=J.pieza_txt(pz, corto=True), donde=donde(ranura))

    def quitar(self, uid):
        st = self.j.joyas
        pz = next((x for x in self.piezas() if x.get("uid") == uid), None)
        for r, u in list(st.puestas.items()):
            if u == uid:
                st.puestas.pop(r)
        if pz is None:
            return ""
        self.p.son("joya_quitar", cat="interfaz", vol=0.7)
        return AJ.frase("frases_quitar", cosa=J.pieza_txt(pz, corto=True))

    # ------------------------------------------------------------------ lo que se nota
    def bono_cita(self, pers):
        """(afinidad de más, frase) por tu elegancia en una cita (vestuario.bono_cita)."""
        if not con_efectos(self.p):
            return 0, ""
        e = self.elegancia()
        extra = int(max(0.0, self._de_las_joyas()) // max(1.0, AJ("cita_div")))      # la ropa ya suma en vestuario.bono_cita
        frase = AJ.frase("frases_cita", n=pers.get("nombre", "")) if e >= AJ("cita_frase") else ""
        return extra, frase

    def con_elegancia(self, umbral):
        """¿Vas por encima de esa elegancia? Con «adorno», nunca (esquiva.py)."""
        return con_efectos(self.p) and self.elegancia() >= umbral

    def bono_vendedor(self):
        return AJ("vendedor_pct") * self.elegancia() / 10000.0 if con_efectos(self.p) else 0.0

    def opciones_lugar(self, l):
        """Al entrar en un sitio elegante, una vez al día: si vas muy bien, un poco de prestigio. No añade opciones."""
        p, st = self.p, self.j.joyas
        if (not con_efectos(p) or p.en_servidor or st.dia_prestigio == p.dia or getattr(l, "tipo", "") not in AJ.lista("tipos_elegantes")
                or not (self.puestas() or self.complementos()) or self.elegancia() < AJ("prestigio_umbral")):
            return []
        st.dia_prestigio = p.dia
        p.cambiar_ciudadania(AJ("prestigio"))
        p.decir(AJ.frase("frases_prestigio"))
        return []

    # ------------------------------------------------------------------ lo que regalas
    def al_regalar(self, pid, pz):
        """joyeria.regalar: la pieza pasa a ser suya y la lleva puesta."""
        self.j.joyas.regaladas.setdefault(str(pid), []).append(dict(pz))

    def suyas(self, pid):
        return list(self.j.joyas.regaladas.get(str(pid), []))

    def lleva_txt(self, pid):
        cosas = [J.pieza_txt(pz, corto=True) for pz in self.suyas(pid)[-3:]]
        return AJ.frase("frases_lleva", cosa=J.lista_txt(cosas)) if cosas else ""

    def opciones_ficha(self, pid):
        """En su ficha de la vida social: lo que lleva tuyo (menus_adultos.py)."""
        t = self.lleva_txt(pid)
        if not t:
            return []
        return [Opcion(t, ayuda=tr("Las joyas que le has regalado: las lleva puestas."))]

    def en_cita(self, pid, pers):
        """En una cita (encuentros.py): a veces lleva lo que le regalaste y te lo hace notar. Devuelve la frase o vacío."""
        suyas = self.suyas(pid)
        if not suyas or not con_efectos(self.p) or random.random() * 100 >= AJ("recuerda_pct"):
            return ""
        pz = random.choice(suyas)
        if AJ("recuerda_afinidad"):
            self.p.sumar_afinidad(pid, AJ.entero("recuerda_afinidad"))
        return AJ.frase("frases_recuerda", n=pers.get("nombre", ""), cosa=J.pieza_txt(pz, corto=True))

    # ------------------------------------------------------------------ el riesgo
    def _al_tiempo(self, minutos, dt=0.0):
        p, st = self.p, self.j.joyas
        if modo(p) != "riesgo" or p.en_servidor or p.j.veh or getattr(p, "transicion", None):
            return
        st.t_robo = float(st.t_robo) - minutos
        if st.t_robo > 0:
            return
        st.t_robo = 60.0                                         # se mira una vez por hora de juego
        if not en_franja(p, AJ("riesgo_desde"), AJ("riesgo_hasta")) or getattr(p.mundo, "tipo", "") in ("mar", "recinto"):
            return
        valor = self.valor()
        if valor < AJ("riesgo_valor"):
            return
        try:
            b = p.mundo.barrio(*p.pos())
        except (AttributeError, KeyError, IndexError, TypeError, ValueError):      # (un mapa sin barrios: no hay riesgo)
            return
        if not (b or {}).get("banda"):
            return
        if random.random() * 100 < AJ("riesgo_pct") * min(3.0, valor / max(1.0, AJ("riesgo_valor"))):
            self.tiron()

    def tiron(self):
        """Te arrancan lo más caro que llevas puesto."""
        p, st = self.p, self.j.joyas
        candidatas = [(int(pz.get("valor", 0) or 0), "joya", pz) for _, pz in self.puestas()]
        candidatas += [(v, "complemento", n) for n, v in self.complementos()]
        if not candidatas:
            return ""
        _, tipo, cosa = max(candidatas, key=lambda x: x[0])
        if tipo == "joya":
            self.quitar(cosa.get("uid"))
            J.estado(p)["piezas"].remove(cosa)
            st.robadas.append({"pieza": cosa, "dia": p.dia})
            nombre = J.pieza_txt(cosa, corto=True)
        else:
            clase = next((c for c, n in self.j.accesorios.items() if n == cosa), None)
            self.j.accesorios.pop(clase, None)
            v = vestuario.vestuario(p)
            if cosa in v.get("complementos", []):
                v["complementos"].remove(cosa)
            nombre = cosa.lower()
        p.son("carterista_tiron", cat="efectos", vol=0.9)
        t = AJ.frase("frases_tiron", cosa=nombre)
        p.decir(t, True)
        return t

    def _al_dia(self, dia):
        """Lo robado con certificado: a veces lo recupera la policía a los pocos días."""
        p, st = self.p, self.j.joyas
        quedan = []
        for x in st.robadas:
            pz = x.get("pieza") or {}
            if dia - int(x.get("dia", dia)) < AJ("recupera_dias"):
                quedan.append(x)
            elif pz.get("cert") and J.activo(p) and random.random() * 100 < AJ("recupera_pct"):
                J.estado(p)["piezas"].append(pz)
                p.son("anillos", cat="interfaz", vol=0.6)
                p.decir(AJ.frase("frases_recupera", cosa=J.pieza_txt(pz, corto=True)))
            # si no aparece, ya no aparecerá
        st.robadas = quedan

    # ------------------------------------------------------------------ menús
    def menu(self):
        """Ponerte y quitarte las joyas del joyero, con tu elegancia arriba."""
        p = self.p
        app = p.app

        def accion(uid, puesta):
            def f():
                app.decir((self.quitar(uid) if puesta else self.poner(uid)) + " " + self.elegancia_txt(), True)
                m.refrescar(False)
            return f

        def ops():
            lista = [Opcion(lambda: self.elegancia_txt() + self.aspecto(),
                            ayuda=tr("Sale del estilo de la ropa, de ir conjuntado y de lo que valen las joyas y los complementos que llevas. "
                                     "Se nota en las citas, al vender y en los sitios elegantes."))]
            for pz in sorted(self.piezas(), key=lambda x: -int(x.get("valor", 0) or 0)):
                r = self.lleva(pz.get("uid"))
                if r:
                    lista.append(Opcion(tr("Quitarte {cosa}, que llevas {donde}").format(cosa=J.pieza_txt(pz, corto=True), donde=donde(r)), accion(pz["uid"], True),
                                        ayuda=tr("Vuelve a tu joyero. Sigue siendo tuya.")))
                else:
                    lista.append(Opcion(tr("Ponerte {cosa}").format(cosa=J.pieza_txt(pz)), accion(pz["uid"], False),
                                        ayuda=tr("Va a su sitio del cuerpo; si estaba ocupado, cambia lo que había. Las robadas también se pueden llevar, pero son de otro.")))
            if len(lista) == 1:
                lista.append(Opcion(tr("No tienes joyas en tu joyero"), ayuda=tr("Se compran o se encargan en la Joyería Brillante, o las haces tú en su taller.")))
            lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve atrás. También sirve Escape.")))
            return lista
        m = Menu(app, tr("Tus joyas puestas"), ops, intro=tr("Intro pone o quita cada joya. Escape, atrás"))
        app.abrir(m)

    def opcion_menu(self, Opcion):
        """La entrada para el menú de vestirte y el inventario del móvil."""
        if not J.activo(self.p):
            return []
        n = len(self.puestas())
        return [Opcion(tr("Tus joyas puestas: {n}").format(n=n), self.menu,
                       ayuda=tr("Ponerte y quitarte las joyas de tu joyero, y tu elegancia."))]


def opciones(lista_p):
    """La opción, en Vida social (menus_opciones.py)."""
    return [lista_p("joyas_puestas", tr("Las joyas que llevas puestas"),
                    {"riesgo": tr("con elegancia y riesgo"), "elegancia": tr("solo elegancia"), "adorno": tr("como adorno, sin efectos")},
                    tr("Las joyas de tu joyero se ponen y se quitan desde el joyero del móvil, en Inventario, o al vestirte en casa: un anillo en cada mano, el reloj "
                       "o la pulsera en cada muñeca, el cuello, las orejas y los puños. Con los complementos de la tienda de ropa y el estilo de lo que llevas, dan tu "
                       "elegancia, de 0 a 100, que se nota en las citas, al vender coches y en los sitios elegantes, donde se fijan en ti y ganas un poco de prestigio "
                       "una vez al día. Lo que regalas lo lleva puesto quien lo recibe, y a veces te lo recuerda. Con elegancia y riesgo, que es lo de serie, además "
                       "unas joyas caras, de noche, a pie y en un barrio de bandas, pueden atraer un tirón; si tenían certificado, a veces la policía las recupera. "
                       "Con solo elegancia, sin tirones; con adorno, las joyas solo se dicen, sin efectos."))]
