"""Armas que piden limpieza, averías de tu coche y de tus locales (1.8.5, del estudio de otros juegos accesibles). Opciones
«desgaste_armas» y «averias_locales» (Opciones, Combate y dificultad; Vida, reputación y consecuencias).

- Cada arma de fuego tuya se ensucia con los disparos. Antes de que dé problemas, se avisa: «tu pistola necesita
  limpieza». Sucia del todo, apunta algo peor; nunca se encasquilla en mitad de un tiroteo. Se limpia en el armario de
  casa o en una armería, y vuelve a estar como nueva.
- Con las averías del vehículo (Opciones, Averías: pinchazos y revisiones), además de pinchar, con los kilómetros puede
  fallar el motor: primero se avisa (un ruido raro), y si no lo llevas al taller, no pasa de tres cuartos de su
  velocidad. Se arregla al pasar la revisión.
- Tus casas y negocios: de tarde en tarde, una gotera o la caldera. Mientras no lo arregles, en casa no descansas igual y
  el negocio da algo menos. Se arregla desde el menú del sitio, pagando. Lo que está por arreglar sale también en el móvil,
  en «Necesitan atención» (menus_movil.py), por si te pierdes el aviso de medianoche: Intro marca el sitio en el GPS.

Subsistema p.sis.desgaste; el estado en j.desgaste (estado_evolucion.py). Los números y las frases, en los datos
(evolucion.json, sección desgaste) y en el editor.
"""
import random

from . import antiguo_dueno, contenido, combustible, formato, nucleo_estado as NE
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Menu, Opcion

AJ = Ajustes("desgaste", {
    "por_disparo_suave": 0.15, "por_disparo_realista": 0.4, "aviso": 30, "punteria_sucia": 0.12, "limpiar_precio": 30,
    "motor_km": 400, "motor_pct": 15, "motor_vel": 0.75,
    "averia_local_pct": 2, "averia_local_ingreso": 80, "averia_local_precio": 250, "averia_local_animo": 2,
}, {
    "frases_aviso_arma": [tr("Tu {arma} necesita limpieza: se ha ensuciado de tanto disparar. Se limpia gratis en el armario de casa o pagando en una armería.")],
    "frases_limpia": [tr("Limpias y engrasas {armas}. Como nuevas.")],
    "frases_motor_aviso": [tr("El motor de {coche} hace un ruido raro. Llévalo al taller antes de que vaya a más: se arregla al repararlo o al pasar la revisión.")],
    "frases_motor": [tr("El motor de {coche} falla: no pasa de tres cuartos de su velocidad hasta que lo arreglen en un taller, al repararlo o al pasar la revisión.")],
    "frases_averia_local": [tr("En {lugar} hay {averia}. Se arregla desde el menú del sitio.")],
    "averias_local": [tr("una gotera"), tr("la caldera rota"), tr("un problema con la luz"), tr("una tubería que pierde")],
}, cero=("por_disparo_suave", "por_disparo_realista", "punteria_sucia", "motor_pct", "averia_local_pct", "averia_local_animo"))


def _cfg(p, k, serie):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


@registrar
class Desgaste(Subsistema):
    nombre = "desgaste"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)
        eventos.escuchar("tiempo", self._al_tiempo)

    def _al_tiempo(self, minutos, dt=0.0):
        if self.j.desgaste.avisar and not self.p.truco("armas_limpias"):
            self.aviso_pendiente()

    # ------------------------------------------------------------------ las armas
    def modo_armas(self, actor=None):
        if actor is None:
            if self.p.truco("armas_limpias"):
                return "no"
        elif not NE.local(self.p) or NE.compartido(self.p, actor, "armas_limpias"):
            return "no"
        v = _cfg(self.p, "desgaste_armas", "suave")
        return v if v in ("suave", "realista", "no") else "suave"

    def disparo(self, ident, actor=None):
        """Una vez por disparo, aunque falle. Cada tirador conserva sus propias armas."""
        p = self.p
        if (p.armas_d.get(ident) or {}).get("tipo") != "fuego":
            return 0.0
        m = self.modo_armas(actor)
        if m == "no" or not contenido.permite(p, "desgaste"):
            return 0.0
        if actor is None:
            armas = self.j.desgaste.armas
        else:
            armas = getattr(actor, "desgaste_armas", None)
            if not isinstance(armas, dict):
                armas = actor.desgaste_armas = {}
        try:
            antes = min(100.0, max(0.0, float(armas.get(ident, 100.0))))
        except (TypeError, ValueError, OverflowError):
            antes = 100.0
        ahora = max(0.0, antes - AJ("por_disparo_" + m))
        armas[ident] = round(ahora, 2)
        if actor is None and antes > AJ("aviso") >= ahora:
            self.j.desgaste.avisar = ident                                     # se dice al acabar la pelea, no en medio
        return -AJ("punteria_sucia") if ahora <= 0 else 0.0

    def estado_arma(self, ident):
        if self.p.truco("armas_limpias"):
            return 100.0
        return float(self.j.desgaste.armas.get(ident, 100.0))

    def sucias(self):
        if self.p.truco("armas_limpias"):
            return []
        return [i for i, v in self.j.desgaste.armas.items() if float(v) < 100 and i in self.p.j.armas]

    def limpiar(self, cobrar=False):
        p = self.p
        sucias = self.sucias()
        if not sucias:
            return tr("Tus armas están limpias.")
        if cobrar and not p.pagar(AJ.entero("limpiar_precio") * len(sucias)):
            return ""
        for i in sucias:
            self.j.desgaste.armas[i] = 100.0
        p.son("recarga", cat="interfaz")
        nombres = [(p.armas_d.get(i) or {}).get("nombre", i).lower() for i in sucias]
        return AJ.frase("frases_limpia", armas=", ".join(nombres))

    def aviso_pendiente(self):
        """Lo que se dice tras la pelea (cuando no hay nadie que vaya a por ti cerca)."""
        st = self.j.desgaste
        p = self.p
        if st.avisar and not any(getattr(q, "hostil", False) and not q.muerto for q in p.personas):
            nombre = (p.armas_d.get(st.avisar) or {}).get("nombre", st.avisar).lower()
            st.avisar = ""
            p.decir(AJ.frase("frases_aviso_arma", arma=nombre))

    def opciones_limpiar(self, Opcion, cobrar, refrescar=None):
        """En el armario de casa (gratis) y en una armería (pagando)."""
        if self.modo_armas() == "no" or not self.sucias():
            return []
        n = len(self.sucias())
        texto = tr("Limpiar tus armas: {n}").format(n=n) + (tr(", {e} euros").format(e=AJ.entero("limpiar_precio") * n) if cobrar else "")
        return [Opcion(texto, lambda: (self.p.app.decir(self.limpiar(cobrar), True), refrescar() if refrescar else None),
                       ayuda=tr("Quedan como nuevas: las armas de fuego se ensucian con los disparos y, sucias del todo, apuntan algo peor."))]

    # ------------------------------------------------------------------ el motor
    def rodar(self, v, metros):
        """realismo.rodar, con las averías: con los kilómetros, el motor puede avisar y fallar."""
        if getattr(v, "motor_roto", False) or combustible.deposito(v.modelo) <= 0:      # la bici no tiene motor que falle
            return
        km = float(getattr(v, "km", 0.0))
        tramo = AJ("motor_km")
        if int((km - metros / 1000.0) // tramo) < int(km // tramo):
            if getattr(v, "motor_aviso", False):
                if random.random() * 100 < AJ("motor_pct") * 3:
                    v.motor_roto = True
                    self.p.son("averia", xy=(v.x, v.y))
                    self.p.decir(AJ.frase("frases_motor", coche=v.nombre))
            elif random.random() * 100 < AJ("motor_pct"):
                v.motor_aviso = True
                self.p.son("reserva", cat="interfaz")
                self.p.decir(AJ.frase("frases_motor_aviso", coche=v.nombre))

    def factor_vel(self, v):
        return AJ("motor_vel") if getattr(v, "motor_roto", False) else 1.0

    def reparar_motor(self, v):
        v.motor_roto = False
        v.motor_aviso = False

    # ------------------------------------------------------------------ casas y negocios
    def averia_de(self, lid):
        if self.p.truco("sin_averias_locales"):
            return ""
        return self.j.desgaste.locales.get(str(lid), "")

    def factor_negocio(self, l):
        return AJ("averia_local_ingreso") / 100.0 if self.averia_de(getattr(l, "id", "")) else 1.0

    def _al_dia(self, dia):
        p, st = self.p, self.j.desgaste
        if not _cfg(p, "averias_locales", True) or not contenido.permite(p, "desgaste"):
            return
        for lid in [k for k in st.locales if k not in p.j.propiedades]:
            st.locales.pop(lid)
        if p.truco("sin_averias_locales"):
            return
        negocios = {l.id for l in p.negocios_tuyos()}
        for lid in p.j.propiedades:
            l = p.lugares.get(lid)
            if l is None or (l.tipo != "casa" and lid not in negocios) or lid in st.locales:
                continue
            if random.random() * 100 < AJ("averia_local_pct"):
                st.locales[lid] = random.choice(AJ.lista("averias_local") or [tr("una avería")])
                p.decir(AJ.frase("frases_averia_local", lugar=l.nombre, averia=st.locales[lid]))
        if any(p.lugares.get(k) is not None and p.lugares[k].tipo == "casa" for k in st.locales) and AJ("averia_local_animo"):
            p.cambiar_animo(-AJ("averia_local_animo"))

    def pendientes(self):
        """Tus casas y negocios con una avería por arreglar: [(lugar, avería)]."""
        p = self.p
        return [(p.lugares[lid], av) for lid, av in self.j.desgaste.locales.items() if lid in p.j.propiedades and p.lugares.get(lid) is not None]

    def opciones_movil(self, Opcion_):
        """En el móvil, solo si hay algo por arreglar: el aviso de medianoche se pierde fácil, y aquí se vuelve a ver."""
        if not self.pendientes():
            return []
        return [Opcion_(lambda: tr("Necesitan atención: {n}").format(n=len(self.pendientes())), self.menu_atencion,
                        ayuda=tr("Tus casas y negocios con una avería por arreglar: la gotera, la caldera, la luz... Se arreglan yendo allí."))]

    def menu_atencion(self):
        p, app = self.p, self.p.app
        seguro = p.sis.vida_mas.seguro("hogar")

        def ops():
            out = [Opcion(tr("{lugar}: {a}. Arreglarlo, gratis con tu seguro de hogar").format(lugar=p.nombre_lugar(l), a=av) if seguro else
                          tr("{lugar}: {a}. Arreglarlo, {precio}").format(lugar=p.nombre_lugar(l), a=av, precio=formato.euros(AJ.entero("averia_local_precio"))),
                          (lambda l=l: antiguo_dueno.ir_con_gps(p, l)),
                          ayuda=tr("Se arregla allí, desde el menú del sitio. Intro lo marca en el GPS. Mientras no se arregle, en casa no descansas igual y un negocio da algo menos."))
                   for l, av in self.pendientes()]
            return (out or [Opcion(tr("Todo está en orden"), ayuda=tr("No hay ninguna avería por arreglar en tus casas y negocios."))]) + [
                Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve atrás."))]
        m = Menu(app, tr("Necesitan atención"), ops)
        app.abrir(m)
        return m

    def opciones_lugar(self, l):
        p = self.p
        if getattr(l, "tipo", "") == "armeria":
            return self.opciones_limpiar(Opcion, True)            # en una armería, pagando
        av = self.averia_de(getattr(l, "id", ""))
        if not av or getattr(l, "id", None) not in p.j.propiedades:
            return []

        def arreglar():
            if not self.averia_de(l.id):                          # ya arreglado: no se cobra otra vez (foro 1066)
                p.app.son("menu_borde")
                return p.app.decir(tr("Ya está arreglado."), True)
            if not p.sis.vida_mas.seguro("hogar") and not p.pagar(AJ.entero("averia_local_precio")):      # con el seguro de hogar, gratis (vida_mas.py)
                return
            self.j.desgaste.locales.pop(l.id, None)
            p.son("taller_golpe", cat="interfaz")
            p.app.decir(tr("Arreglado: {a}.").format(a=av), True)
        seguro = p.sis.vida_mas.seguro("hogar")
        of = p.sis.oficios_oido                                   # la luz la arregla quien es electricista (oficios_oido.py)
        return (of.opciones_arreglo(av, lambda: self.j.desgaste.locales.pop(l.id, None)) if of.es_de_luz(av) else []) + [Opcion(tr("Arreglar {a}: gratis, con tu seguro de hogar").format(a=av) if seguro else tr("Arreglar {a}: {precio}").format(a=av, precio=formato.euros(AJ.entero("averia_local_precio"))), arreglar,
                       ayuda=tr("Mientras no se arregle, en casa no descansas igual y un negocio da algo menos."))]


def opciones(lista_p, si_no):
    return [
        lista_p("desgaste_armas", tr("Las armas se ensucian"),
                {"suave": tr("suave"), "realista": tr("realista"), "no": tr("no")},
                tr("Las armas de fuego se ensucian con los disparos. Antes de que dé problemas se avisa, siempre al acabar la pelea; sucias del todo apuntan algo peor, pero "
                   "nunca se encasquillan en mitad de un tiroteo. Se limpian gratis en el armario de casa o pagando en una armería. Con suave, que es lo de serie, se "
                   "ensucian despacio; con realista, mucho antes; con no, nunca.") + " " +
                tr("Sin conexión se aplica a todo el mundo. El truco de armas limpias te protege a ti y a tu núcleo.")),
        si_no("averias_locales", tr("Averías en tus casas y negocios"),
              tr("Con sí, que es lo de serie, de tarde en tarde hay una gotera, la caldera rota o un problema con la luz en una casa o un negocio tuyo. Mientras no lo "
                 "arregles desde el menú del sitio, en casa no descansas igual y el negocio da algo menos. Con no, nunca. En un servidor en línea no hay.")),
    ]
