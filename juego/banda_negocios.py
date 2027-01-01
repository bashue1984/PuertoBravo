"""Los de tu banda llevan tus negocios, de día y de noche (1.8.6, issue 140).

Una tarea más de la banda, «Llevar un negocio»: eliges el negocio y el turno, de día (de 8 a 20) o de noche (de 20 a 8), y
quién. Con uno en cada turno, el negocio no cierra nunca.

- Trabajan de verdad: cuentan como la plantilla del negocio para la clientela (clientela.py), que de noche sigue entrando
  si hay alguien detrás del mostrador; atienden, gastan el género, te llaman cuando pasa algo y, si estás dentro, se les
  oye. Con alguien de los tuyos el negocio no se da por abandonado, como con un encargado.
- Al acabar cada turno dejan lo que han hecho, en tu cuenta o en la caja de la banda según la opción, con un aviso corto.
  De noche entra menos gente, pero se cobra más caro; en bares, discotecas, el casino y el salón recreativo, la noche es
  lo fuerte. Y tiene su riesgo: borrachos, atracos, un control y, a veces, una banda que viene a por el local.
- Cuenta lo que saben hacer: al volante en los taxis, las grúas y el lavado; con las manos en el taller; con la puntería en
  la seguridad; y en todos, el trato y la lealtad. Con la práctica mejoran. Quien tiene poca lealtad puede meter la mano
  en la caja; si le pillan, decides tú en el móvil.
- Más barato que un encargado: cobra la paga de la banda y un poco más por turno, y mientras tanto no está para otras
  tareas. Es una tarea tranquila: da méritos y algo de lealtad, buena para los nuevos, y les sirve de tapadera ante la
  policía.

Opción «Los tuyos llevan tus negocios» (Opciones, Tu banda, tu armero y tu taller de armas): a tu cuenta, que es lo de
serie; a la caja de la banda; o no. Solo sin conexión. Subsistema p.sis.banda_negocios; el estado en j.banda_negocios
(estado_evolucion.py). Los números y las frases, en evolucion.json (ajuste_banda_negocios) y en el editor.
"""
import random

from . import contenido, hacienda_local as HL
from .i18n import tr
from . import nucleo_lealtad as NL
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Menu, Opcion
from .formato import euros
from . import gente, locales, negocios_mas

AJ = Ajustes("banda_negocios", {
    "dia_desde": 8, "noche_desde": 20, "dia_pct": 25, "noche_pct": 30, "noche_fuerte_pct": 60, "noche_precio_pct": 20,
    "noche_clientes_pct": 40, "noche_fuerte_clientes_pct": 120, "paga_extra": 15, "practica_max": 30, "habilidad_peso": 40,
    "lealtad_turno_pct": 30, "sisa_lealtad": 40, "sisa_prob": 30, "sisa_max_pct": 30, "pillar_prob": 40,
    "riesgo_pct": 12, "atraco_lealtad": 3, "herido_dias": 3, "banda_dano": 3, "voz_cada": 40,
}, {
    "frases_cierra": [tr("{n} ha cerrado el turno de {turno} en {local}: {euros} a tu cuenta."),
                      tr("{n} acaba su turno de {turno} en {local} y te ingresa {euros}.")],
    "frases_cierra_caja": [tr("{n} ha cerrado el turno de {turno} en {local}: {euros} a la caja de la banda.")],
    "frases_borracho": [tr("En {local}, de madrugada, un borracho monta un número; {n} lo saca a la calle sin romper nada.")],
    "frases_control": [tr("Un control de la policía pasa por {local} de noche. {n} enseña los papeles y se van.")],
    "frases_atraco_repele": [tr("Intentan atracar {local} de noche, pero {n} les planta cara y se van con las manos vacías.")],
    "frases_atraco": [tr("Atracan {local} de noche: se llevan la caja del turno. {n} está bien, pero asustado.")],
    "frases_atraco_herido": [tr("Atracan {local} de noche y {n} sale herido: estará de baja unos días.")],
    "frases_banda_repele": [tr("Unos de {banda} vienen a por {local} de noche. {n} los echa.")],
    "frases_banda": [tr("Unos de {banda} destrozan {local} de noche. {n} no ha podido pararlos: el local dará menos unos días.")],
    "frases_sisa": [tr("Te llaman de {local}: han pillado a {n} metiendo la mano en la caja, {euros}. En el móvil, Sisas en tus negocios, decides qué hacer.")],
    "frases_mostrador": [tr("{n} atiende detrás del mostrador."), tr("Se oye a {n} cobrar a un cliente."), tr("{n} saluda a alguien que entra.")],
    "frases_perdonar": [tr("Perdonas a {n}. Te lo agradece de verdad.")],
    "frases_descontar": [tr("Le descuentas a {n} lo que se llevó. No le hace ninguna gracia.")],
    "frases_echar": [tr("Echas a {n} de la banda por la sisa.")],
}, cero=("dia_pct", "noche_pct", "noche_fuerte_pct", "noche_precio_pct", "noche_clientes_pct", "noche_fuerte_clientes_pct", "paga_extra",
         "practica_max", "habilidad_peso", "lealtad_turno_pct", "sisa_prob", "sisa_max_pct", "pillar_prob", "riesgo_pct", "atraco_lealtad",
         "herido_dias", "banda_dano", "sisa_lealtad", "dia_desde"))

MODOS = ("cuenta", "caja", "no")
_AZAR = random.Random()                                         # lo de cada rato no toca el azar del resto del juego
TURNOS = ("dia", "noche")
NOCHE_FUERTE = ("casino", "recreativo")                         # los negocios nuevos donde la noche es lo fuerte, además de bares y discotecas


def _cfg(p, k, serie):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


def _minuto(p):
    return int(p.dia) * 1440 + int(p.reloj % 1440)


def turno_txt(t):
    return tr("día") if t == "dia" else tr("noche")


def tarea(lid, turno):
    return "negocio:" + str(lid) + "@" + turno


def leer_tarea(t):
    """(id del negocio, turno) de una tarea «negocio:lugar@turno», o (None, None)."""
    que, _, resto = str(t or "").partition(":")
    if que != "negocio" or "@" not in resto:
        return None, None
    lid, _, turno = resto.rpartition("@")
    return (lid, turno) if turno in TURNOS else (None, None)


@registrar
class BandaNegocios(Subsistema):
    nombre = "banda_negocios"

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)
        eventos.escuchar("dia_nuevo", self._al_dia)
        self._t_voz = 0.0

    # ------------------------------------------------------------------ qué cuenta
    def modo(self):
        v = _cfg(self.p, "banda_negocios", "cuenta")
        return v if v in MODOS else "cuenta"

    def activo(self):
        p = self.p
        return self.modo() != "no" and contenido.permite(p, "banda_negocios") and hasattr(p, "bp_activa") and p.bp_activa() and bool(p.j.banda)

    def negocios(self):
        """Los negocios tuyos que los tuyos pueden llevar."""
        try:
            return list(self.p.negocios_tuyos())
        except (AttributeError, TypeError):
            return []

    def quien(self, l, turno):
        """Quién de los tuyos lleva ese turno en ese negocio y puede trabajar hoy, o None."""
        if l is None or not self.activo():
            return None
        lid = getattr(l, "id", l)
        for f in self.p.banda_fichas():
            if leer_tarea(f.get("tarea")) == (lid, turno) and int(f.get("baja", 0) or 0) < self.p.dia and not f.get("detenido"):
                return f
        return None

    def lleva(self, l):
        """¿Hay alguno de los tuyos llevando este negocio, en cualquier turno?"""
        return any(self.quien(l, t) for t in TURNOS)

    def turno_de_hora(self, hora):
        return "dia" if AJ("dia_desde") <= hora < AJ("noche_desde") else "noche"

    def ahora(self, l):
        """Quién está ahora detrás del mostrador de este negocio, o None."""
        return self.quien(l, self.turno_de_hora(int(self.p.reloj // 60) % 24))

    def noche_fuerte(self, l):
        t = negocios_mas.tipo_de(l)
        if t and t.get("id") in NOCHE_FUERTE:
            return True
        try:
            if self.p.es_discoteca(l):
                return True
        except (AttributeError, TypeError):
            pass
        mo = locales.mostrador_local(self.p, l)
        return isinstance(mo, dict) and mo.get("id") in ("bar", "discoteca", "pub", "taberna")

    def abierto_noche(self, l):
        """Para la clientela: con alguien de los tuyos en el turno de noche, el negocio no cierra."""
        return self.quien(l, "noche") is not None

    def clientes_noche(self, l):
        return (AJ("noche_fuerte_clientes_pct") if self.noche_fuerte(l) else AJ("noche_clientes_pct")) / 100.0

    # ------------------------------------------------------------------ lo que sabe hacer
    def habilidad(self, f, l):
        """De 0 a 100: lo que pesa más en este negocio, con el trato y la lealtad."""
        t = (negocios_mas.tipo_de(l) or {}).get("id", "")
        if t in ("taxis", "gruas", "lavado", "hangar", "puerto_deportivo"):
            base = f.get("conduccion", 50)
        elif t in ("seguridad",):
            base = f.get("punteria", 50)
        elif "taller" in str(getattr(l, "id", "")) or getattr(l, "tipo", "") == "taller":
            base = (f.get("conduccion", 50) + f.get("nervios", 50)) / 2.0
        else:
            base = (f.get("nervios", 50) + f.get("lealtad", 50)) / 2.0
        return max(0.0, min(100.0, float(base)))

    def practica(self, f, l):
        return int((f.get("practica_neg") or {}).get(getattr(l, "id", ""), 0))

    def rinde(self, f, l):
        """Lo que multiplica lo que hace en un turno: su habilidad, su rango y su práctica en ese negocio."""
        h = (self.habilidad(f, l) - 50.0) / 50.0 * AJ("habilidad_peso") / 100.0
        pr = min(self.practica(f, l), AJ.entero("practica_max")) / 100.0
        try:
            rango = self.p.bp_rinde(f)
        except (AttributeError, TypeError, KeyError):
            rango = 1.0
        return max(0.2, (1.0 + h + pr) * rango)

    # ------------------------------------------------------------------ cada hora
    def _al_tiempo(self, minutos, dt=0.0):
        p = self.p
        if not self.activo():
            return
        st = self.j.banda_negocios
        ahora = _minuto(p)
        if not isinstance(st.ultima, (int, float)) or st.ultima > ahora:
            st.ultima = ahora
        while st.ultima + 60 <= ahora:
            st.ultima += 60
            if st.ultima < ahora - 2 * 1440:
                continue
            hora = (st.ultima // 60) % 24
            if hora == AJ.entero("noche_desde") % 24:
                self._cerrar_turnos("dia")
            elif hora == AJ.entero("dia_desde") % 24:
                self._cerrar_turnos("noche")
        if dt:
            self._voz(dt)

    def _voz(self, dt):
        """Si estás dentro de un negocio que lleva uno de los tuyos, se le oye de vez en cuando."""
        p = self.p
        l = getattr(p, "_local", None)
        if l is None:
            return
        self._t_voz -= dt
        if self._t_voz > 0:
            return
        self._t_voz = _AZAR.uniform(0.7, 1.3) * AJ("voz_cada")
        f = self.ahora(l)
        if f is not None:
            p.son("caja", cat="ambiente", vol=0.3)
            p.decir(AJ.frase("frases_mostrador", n=f["n"]))

    def _cerrar_turnos(self, turno):
        p = self.p
        for l in self.negocios():
            f = self.quien(l, turno)
            if f is None:
                continue
            self._turno(l, f, turno)

    def _turno(self, l, f, turno, azar=_AZAR):
        """Lo que deja un turno: lo hecho, la sisa si la hay, lo que pasa de noche, la práctica, los méritos y la lealtad."""
        p, st = self.p, self.j.banda_negocios
        base = int(l.get("ingresos", 0) or 0)
        try:
            base = max(base, int(p.ingreso_negocio(l)))
        except (AttributeError, TypeError, ValueError):
            pass
        if turno == "dia":
            pct = AJ("dia_pct")
        else:
            pct = (AJ("noche_fuerte_pct") if self.noche_fuerte(l) else AJ("noche_pct")) * (1 + AJ("noche_precio_pct") / 100.0)
        try:
            factor = p.sis.clientela.factor(l)
        except (AttributeError, TypeError):
            factor = 1.0
        hecho = int(base * pct / 100.0 * self.rinde(f, l) * factor)
        hecho = max(0, hecho - AJ.entero("paga_extra"))
        texto_riesgo = ""
        if turno == "noche" and azar.random() * 100 < AJ("riesgo_pct"):
            hecho, texto_riesgo = self._riesgo(l, f, hecho, azar)
        sisa = 0
        if not NL.sin_presion(p, f) and hecho > 0 and int(f.get("lealtad", 50)) < AJ("sisa_lealtad") and azar.random() * 100 < AJ("sisa_prob"):
            sisa = max(1, int(hecho * azar.uniform(0.1, AJ("sisa_max_pct") / 100.0)))
            hecho -= sisa
            if azar.random() * 100 < AJ("pillar_prob"):
                st.pillados.append({"id": f["id"], "n": f["n"], "local": l.id, "euros": sisa, "dia": p.dia})
                p.son("movil", cat="interfaz", vol=0.7)
                p.decir(AJ.frase("frases_sisa", n=f["n"], local=l.nombre, euros=euros(sisa)))
        pr = f.setdefault("practica_neg", {})
        pr[l.id] = min(AJ.entero("practica_max"), int(pr.get(l.id, 0)) + 1)
        try:
            p.bp_merito(f, 1)
        except (AttributeError, TypeError, KeyError):
            pass
        if azar.random() * 100 < AJ("lealtad_turno_pct"):
            NL.poner(self.p, f, min(100, int(f.get("lealtad", 50)) + 1))
        if texto_riesgo:
            p.decir(texto_riesgo)
        if hecho <= 0:
            return 0
        self._ingresar(hecho, l.id)
        st.total += hecho
        clave = "frases_cierra_caja" if self.modo() == "caja" else "frases_cierra"
        p.decir(AJ.frase(clave, n=f["n"], turno=turno_txt(turno), local=l.nombre, euros=euros(hecho)))
        return hecho

    def sisa(self, f, l, n, azar=_AZAR):
        """Lo que se queda quien tiene poca lealtad de n euros que pasan por sus manos (un turno, o el género que pides por
        teléfono, llamar_encargado.py). Si le pillan, decides tú en el móvil. Devuelve lo que se ha quedado."""
        if n <= 0 or NL.sin_presion(self.p, f) or int(f.get("lealtad", 50)) >= AJ("sisa_lealtad") or azar.random() * 100 >= AJ("sisa_prob"):
            return 0
        sisa = max(1, int(n * azar.uniform(0.1, AJ("sisa_max_pct") / 100.0)))
        if azar.random() * 100 < AJ("pillar_prob"):
            p = self.p
            self.j.banda_negocios.pillados.append({"id": f["id"], "n": f["n"], "local": l.id, "euros": sisa, "dia": p.dia})
            p.son("movil", cat="interfaz", vol=0.7)
            p.decir(AJ.frase("frases_sisa", n=f["n"], local=l.nombre, euros=euros(sisa)))
        return sisa

    def _ingresar(self, n, lid=None):
        p, j = self.p, self.j
        if self.modo() == "caja":
            p.bp()["caja"] += n
            p.son("banda_caja", cat="interfaz", vol=0.5)
            return
        contenido.ingreso(p, "banda", n)      # en un servidor que lo tiene en privado, se justifica (contenido.py)
        j.banco += n
        j.stats["dinero_ganado"] = j.stats.get("dinero_ganado", 0) + n
        try:
            p.hon()["caja"] = p.hon().get("caja", 0) + HL.gravable(p, n, {lid: n})
        except (AttributeError, TypeError):
            pass
        p.son("dinero", cat="interfaz", vol=0.4)

    def _riesgo(self, l, f, hecho, azar):
        """Lo que pasa algunas noches: un borracho, un control, un atraco o una banda. Devuelve (lo que queda, la frase)."""
        p = self.p
        que = azar.choices(["borracho", "control", "atraco", "banda"], weights=[35, 25, 25, 15])[0]
        armado = False
        try:
            eq = p.sis.arsenal.equipo(f["id"])
            armado = bool(eq.get("pri") or eq.get("sec"))
        except (AttributeError, TypeError, KeyError):
            pass
        planta = (f.get("nervios", 50) + f.get("punteria", 50)) / 2.0 + (25 if armado else 0)
        if que == "borracho":
            return hecho, AJ.frase("frases_borracho", n=f["n"], local=l.nombre)
        if que == "control":
            return hecho, AJ.frase("frases_control", n=f["n"], local=l.nombre)
        if que == "atraco":
            if azar.random() * 100 < planta:
                NL.poner(self.p, f, min(100, int(f.get("lealtad", 50)) + AJ.entero("atraco_lealtad")))
                try:
                    p.bp_merito(f, 2)
                except (AttributeError, TypeError, KeyError):
                    pass
                return hecho, AJ.frase("frases_atraco_repele", n=f["n"], local=l.nombre)
            if azar.random() < 0.35 and not NL.protegido(p, f):
                f["baja"] = p.dia + AJ.entero("herido_dias")
                p.son("dolor", cat="interfaz", vol=0.5)
                return 0, AJ.frase("frases_atraco_herido", n=f["n"], local=l.nombre)
            return 0, AJ.frase("frases_atraco", n=f["n"], local=l.nombre)
        rivales = [b for b in gente.nombres_bandas() if b]
        banda = azar.choice(rivales) if rivales else tr("una banda rival")
        if azar.random() * 100 < planta - 10:
            try:
                p.bp_merito(f, 2)
            except (AttributeError, TypeError, KeyError):
                pass
            return hecho, AJ.frase("frases_banda_repele", n=f["n"], local=l.nombre, banda=banda)
        try:
            e = p.hon_emp(l)
            e["dano"] = max(int(e.get("dano", 0)), AJ.entero("banda_dano"))
        except (AttributeError, TypeError, KeyError):
            pass
        if azar.random() < 0.4 and not NL.protegido(p, f):
            f["baja"] = p.dia + AJ.entero("herido_dias")
        return hecho // 2, AJ.frase("frases_banda", n=f["n"], local=l.nombre, banda=banda)

    # ------------------------------------------------------------------ cada día
    def _al_dia(self, dia):
        """Quien llevaba un negocio que ya no es tuyo se queda sin tarea."""
        p = self.p
        if not contenido.permite(p, "banda_negocios") or not hasattr(p, "banda_fichas"):
            return
        mios = {l.id for l in self.negocios()}
        for f in p.banda_fichas():
            lid, turno = leer_tarea(f.get("tarea"))
            if lid is not None and lid not in mios:
                f["tarea"] = ""
        st = self.j.banda_negocios
        vivos = {f["id"] for f in p.banda_fichas()}
        st.pillados = [x for x in st.pillados if x.get("id") in vivos and p.dia - int(x.get("dia", p.dia)) <= 7]

    # ------------------------------------------------------------------ los textos y los menús
    def tarea_txt(self, resto):
        lid, turno = leer_tarea("negocio:" + str(resto))
        l = self.p.lugares.get(lid) if lid else None
        if l is None:
            return tr("Lleva un negocio")
        return tr("Lleva {local}, turno de {turno}").format(local=l.nombre, turno=turno_txt(turno))

    def turnos_txt(self, l):
        if not self.activo():
            return ""
        partes = []
        for t in TURNOS:
            f = self.quien(l, t)
            if f is not None:
                partes.append(tr("de {turno}, {n}").format(turno=turno_txt(t), n=f["n"]))
        return (tr(". Lo llevan los tuyos: ") + "; ".join(partes)) if partes else ""

    def opciones_tarea(self, f, poner):
        """La opción «Llevar un negocio» del menú de tareas de alguien de tu banda (menus_banda.opciones_tarea)."""
        if not self.activo() or not self.negocios():
            return []
        return [Opcion(tr("Llevar un negocio tuyo, de día o de noche"), lambda: self.menu_llevar(f, poner),
                       ayuda=tr("Atiende el negocio en su turno, de 8 a 20 o de 20 a 8, y deja lo hecho al acabar. Cobra la paga de la banda y {e} más por turno, "
                                "y mientras no está para otras tareas.").format(e=euros(AJ.entero("paga_extra"))))]

    def menu_llevar(self, f, poner):
        p = self.p
        ops = []
        for l in self.negocios():
            for t in TURNOS:
                otro = self.quien(l, t)
                if otro is f:
                    continue
                ocupado = (tr(", ahora lo lleva {n}, que se queda sin tarea").format(n=otro["n"]) if otro else "")
                ops.append(Opcion(tr("{local}, turno de {turno}{ocupado}").format(local=l.nombre, turno=turno_txt(t), ocupado=ocupado),
                                  self._asignar(f, l, t, poner),
                                  ayuda=self._ayuda_turno(f, l, t)))
        ops.append(Opcion(tr("Volver"), lambda: p.app.cerrar(m)))
        m = Menu(p.app, tr("Llevar un negocio: {n}").format(n=f["n"]), ops)
        p.app.abrir(m)

    def _ayuda_turno(self, f, l, t):
        h = self.habilidad(f, l)
        como = tr("se le da bien") if h >= 65 else tr("se le da regular") if h >= 40 else tr("no es lo suyo")
        if t == "noche":
            extra = tr("De noche entra menos gente pero se cobra más; aquí la noche es lo fuerte.") if self.noche_fuerte(l) else \
                tr("De noche entra menos gente, se cobra más y hay más riesgo.")
        else:
            extra = tr("De día, lo normal del negocio.")
        return tr("Este negocio {como}. {extra}").format(como=como, extra=extra)

    def _asignar(self, f, l, t, poner):
        def g():
            otro = self.quien(l, t)
            if otro is not None and otro is not f:
                otro["tarea"] = ""
            self.p.app.cerrar(self.p.app.pila[-1])
            poner(tarea(l.id, t), tr("{n} llevará {local} en el turno de {turno}.").format(n=f["n"], local=l.nombre, turno=turno_txt(t)))()
        return g

    def opciones_movil(self, Opcion_):
        st = self.j.banda_negocios
        if not self.activo() or not st.pillados:
            return []
        return [Opcion_(lambda: tr("Sisas en tus negocios: {n}").format(n=len(st.pillados)), self.menu_pillados,
                        ayuda=tr("Los tuyos que han pillado metiendo la mano en la caja de un negocio. Decides qué hacer con cada uno."))]

    def menu_pillados(self):
        p, st = self.p, self.j.banda_negocios
        ops = []
        for x in list(st.pillados):
            l = p.lugares.get(x["local"])
            ops.append(Opcion(tr("{n}, en {local}: {euros}").format(n=x["n"], local=l.nombre if l else "", euros=euros(x["euros"])),
                              self._decidir(x), ayuda=tr("Perdonarle, descontarle lo que se llevó o echarle de la banda.")))
        ops.append(Opcion(tr("Volver"), lambda: p.app.cerrar(m)))
        m = Menu(p.app, tr("Sisas en tus negocios"), ops)
        p.app.abrir(m)

    def _decidir(self, x):
        p = self.p

        def g():
            def hacer(como):
                def h():
                    p.app.cerrar(mm)
                    p.app.decir(self.resolver(x, como), True)
                return h
            mm = Menu(p.app, x["n"], [Opcion(tr("Perdonarle"), hacer("perdonar"), ayuda=tr("Te lo agradece: gana lealtad. Puede que no vuelva a pasar.")),
                                      Opcion(tr("Descontarle lo que se llevó"), hacer("descontar"), ayuda=tr("Recuperas el dinero, pero pierde lealtad.")),
                                      Opcion(tr("Echarle de la banda"), hacer("echar"), ayuda=tr("Se va. Puede volver como rival.")),
                                      Opcion(tr("Volver"), lambda: p.app.cerrar(mm))])
            p.app.abrir(mm)
        return g

    def resolver(self, x, como):
        p, st = self.p, self.j.banda_negocios
        f = next((y for y in p.banda_fichas() if y.get("id") == x.get("id")), None)
        if f is not None and NL.sin_presion(p, f):
            if NL.leal(p, f) and x in st.pillados:
                st.pillados.remove(x)
            return ""
        if x in st.pillados:
            st.pillados.remove(x)
        if f is None:
            return ""
        if como == "perdonar":
            NL.poner(self.p, f, min(100, int(f.get("lealtad", 50)) + 10))
            return AJ.frase("frases_perdonar", n=f["n"])
        if como == "descontar":
            NL.poner(self.p, f, max(0, int(f.get("lealtad", 50)) - 10))
            self._ingresar(int(x.get("euros", 0)), x.get("local"))
            return AJ.frase("frases_descontar", n=f["n"])
        p.banda_echar(f["id"])
        return AJ.frase("frases_echar", n=f["n"])


def opciones(lista_p):
    return [lista_p("banda_negocios", tr("Los tuyos llevan tus negocios"),
                    {"cuenta": tr("a tu cuenta"), "caja": tr("a la caja de la banda"), "no": tr("no")},
                    tr("Con a tu cuenta, que es lo de serie, en el menú de tareas de cada uno de tu banda sale Llevar un negocio tuyo: eliges el negocio y el turno, "
                       "de día o de noche, y al acabar cada turno te ingresa lo hecho en el banco. Con uno en cada turno el negocio no cierra. Cuenta lo que sabe "
                       "hacer, mejora con la práctica y quien tiene poca lealtad puede sisar. Con a la caja de la banda, lo hecho va a la caja. Con no, no se puede."))]
