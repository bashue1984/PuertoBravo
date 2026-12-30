"""Más sonido (1.8.6, issue 144): oír el mundo y que el mundo se oiga.

- La enciclopedia de sonidos: cada sonido del juego que oyes jugando queda apuntado. En el móvil, «Enciclopedia de
  sonidos», cuántos llevas de cuántos, grupo a grupo, con lo que significa cada uno; Intro lo vuelve a poner.
- Subtítulos del entorno (opcional, de serie no): los sonidos del mundo que suenan cerca se dicen por el lector, de uno en
  uno y sin repetirse seguido. Útil con línea braille o si oyes poco.
- Silbar: en el móvil, «Silbar»: llamar a tu perro, parar un taxi o que los tuyos se acerquen.
- La grabadora: con ella grabas el ambiente de cada sitio (de día o de noche, con lluvia o sin ella). Cada grabación
  distinta entra en tu archivo de paisajes sonoros, y Radio Puerto Bravo te compra las que no tiene.
- El sonido de cada negocio: en tus negocios, lo que se oye depende de cómo va: con buena nota, clientes contentos; sucio o
  con mala nota, quejas.
- La pérdida de oído (opcional, de serie no): los disparos y las explosiones muy cerca, sin protección, van gastando el
  oído; el mundo se oye un poco más bajo (la interfaz y la voz, no). Se avisa al empezar a notarse.

Los números y las frases están en los datos (evolucion.json, ajuste_sonido_mas) y en el editor. Cada parte con su opción
(Opciones, Sonido). Subsistema p.sis.sonido_mas; el estado en j.sonido_mas.
"""
import random

from .i18n import tr
from . import acceso_transporte, flota_local, paisajes_sonoros as PS
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Menu, Opcion
from .formato import euros
from . import catalogo_sonidos as CS, menus_juego

AJ = Ajustes("sonido_mas", {
    "subtitulo_metros": 25, "subtitulo_cada": 3, "grabadora_precio": 120, "grabar_minutos": 10, "radio_paga": 40,
    "oido_metros": 8, "oido_por_tiro": 1, "oido_por_explosion": 6, "oido_aviso": 150, "oido_tope": 600, "oido_minimo": 0.6,
}, {
    "frases_grabas": [tr("Un rato en silencio con la grabadora encendida: {que}.")],
    "frases_repetida": [tr("Ya tenías una grabación igual: {que}.")],
    "frases_radio": [tr("Radio Puerto Bravo te compra {n} grabaciones nuevas por {euros}.")],
    "frases_radio_nada": [tr("La radio ya tiene todo lo que le has llevado.")],
    "frases_oido": [tr("Te pitan los oídos más de la cuenta: tantos tiros de cerca te están dejando sord[o|a].")],
    "frases_silbas_perro": [tr("Silbas fuerte con dos dedos.")],
    "frases_silbas_taxi": [tr("Silbas a un taxi.")],
    "frases_silbas_banda": [tr("Un silbido corto: los tuyos se acercan.")],
}, cero=("radio_paga", "oido_por_tiro", "oido_por_explosion"))
_AZAR = random.Random()                                         # sus tiradas no tocan el azar del resto del juego


def _cfg(p, k, serie=True):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


@registrar
class SonidoMas(Subsistema):
    nombre = "sonido_mas"

    def conectar(self, eventos):
        self._t_sub = {}

    def si(self, k):
        return _cfg(self.p, k) not in (False, "no")

    def st(self):
        return self.j.sonido_mas

    # ------------------------------------------------------------------ cada sonido (mente.mv_al_sonar)
    def al_sonar(self, nombre, xy=None, kw=None):
        p, st = self.p, self.st()
        if not nombre or not CS.es_del_juego(nombre) or nombre not in CS.FICHAS:
            return
        if self.si("enciclopedia_sonidos") and nombre not in st.oidos:
            st.oidos.append(nombre)
        kw = kw if kw is not None else {}
        cat = kw.get("cat", "")
        if xy is not None and cat != "interfaz":
            d = ((xy[0] - p.pos()[0]) ** 2 + (xy[1] - p.pos()[1]) ** 2) ** 0.5
            if _cfg(p, "subtitulos_sonidos", False) is True and d < AJ("subtitulo_metros") and p.t - self._t_sub.get(nombre, -99) > AJ("subtitulo_cada"):
                self._t_sub[nombre] = p.t
                p.decir("[" + CS.nombre(nombre).lower() + "]")
            if _cfg(p, "perdida_oido", False) is True and nombre.startswith(("disparo_", "explosion")) and nombre != "disparo_silenciado" and d < AJ("oido_metros"):
                antes = st.oido
                st.oido = min(AJ("oido_tope"), st.oido + (AJ("oido_por_explosion") if nombre.startswith("explosion") else AJ("oido_por_tiro")))
                if antes < AJ("oido_aviso") <= st.oido:
                    p.decir(AJ.frase("frases_oido"))
        if _cfg(p, "perdida_oido", False) is True and cat not in ("interfaz", "voz") and st.oido > 0:
            kw["vol"] = float(kw.get("vol", 1.0)) * self.factor_oido()

    def factor_oido(self):
        st = self.st()
        if st.oido < AJ("oido_aviso"):
            return 1.0
        return max(AJ("oido_minimo"), 1.0 - (1.0 - AJ("oido_minimo")) * (st.oido - AJ("oido_aviso")) / max(1.0, AJ("oido_tope") - AJ("oido_aviso")))

    # ------------------------------------------------------------------ la enciclopedia
    def total(self):
        return sorted(n for n in CS.FICHAS if CS.es_del_juego(n) and not CS.es_de_adultos(n))

    def menu_enciclopedia(self):
        p, st = self.p, self.st()
        todos = self.total()
        oidos = [n for n in todos if n in st.oidos]

        def grupo(k):
            def f():
                lista = [n for n in oidos if CS.grupo_de(n) == k]
                ops = [Opcion(CS.nombre(n), (lambda n=n: p.app.son(n)), ayuda=CS.describir(n)) for n in sorted(lista, key=lambda n: CS.orden(CS.nombre(n)))]
                ops.append(Opcion(tr("Volver"), lambda: p.app.cerrar(mg)))
                mg = Menu(p.app, tr("{g}: {n} de {t}").format(g=CS.GRUPOS[k][0], n=len(lista), t=sum(1 for n in todos if CS.grupo_de(n) == k)), ops)
                p.app.abrir(mg)
            return f
        ops = [Opcion(tr("{g}: {n} de {t}").format(g=g[0], n=sum(1 for n in oidos if CS.grupo_de(n) == k), t=sum(1 for n in todos if CS.grupo_de(n) == k)), grupo(k),
                      ayuda=g[1]) for k, g in enumerate(CS.GRUPOS) if any(CS.grupo_de(n) == k for n in todos)]
        ops.append(Opcion(tr("Volver"), lambda: p.app.cerrar(m)))
        m = Menu(p.app, tr("Enciclopedia de sonidos: {n} de {t}").format(n=len(oidos), t=len(todos)), ops)
        p.app.abrir(m)

    # ------------------------------------------------------------------ la grabadora
    def comprar_grabadora(self):
        p, st = self.p, self.st()
        if st.grabadora:
            return tr("Ya tienes grabadora.")
        if not p.pagar(AJ.entero("grabadora_precio")):
            return ""
        st.grabadora = True
        return tr("Te compras una grabadora de mano.")

    def grabar(self):
        p, st = self.p, self.st()
        if not st.grabadora:
            return tr("Necesitas una grabadora.")
        l = getattr(p, "_local", None) or (p.lugar_al_alcance() if hasattr(p, "lugar_al_alcance") else None)
        sitio = l.nombre if l is not None else (p.barrio_actual_nombre() if hasattr(p, "barrio_actual_nombre") else p.mundo.nombre)
        h = int(p.reloj // 60) % 24
        momento = tr("de noche") if h >= 21 or h < 7 else tr("de día")
        clima = tr("con lluvia") if getattr(p, "lluvia", False) else ""
        que = " ".join(x for x in (sitio, momento, clima) if x)
        if hasattr(p, "pasar_horas"):
            p.pasar_horas(AJ("grabar_minutos") / 60.0)
        if que in st.archivo or PS.incluido(p, l, sitio):
            return AJ.frase("frases_repetida", que=que)
        st.archivo.append(que)
        return AJ.frase("frases_grabas", que=que)

    def global_activa(self):
        return self.si("grabacion_global") and flota_local.local(self.p)

    def grabar_todo(self):
        p, st = self.p, self.st()
        if not st.grabadora:
            return tr("Necesitas una grabadora.")
        if not self.global_activa():
            return tr("La grabación global está desactivada.")
        nuevas = PS.grabar(p, st.archivo)
        if nuevas:
            p.pasar_horas(AJ("grabar_minutos") / 60.0)
            return tr("Se han añadido {n} grabaciones nuevas al archivo.").format(n=nuevas)
        return tr("Ya tienes todos los ambientes disponibles.")

    def vender_radio(self):
        p, st = self.p, self.st()
        vendidas = set(st.vendidas)
        nuevas = [x for x in dict.fromkeys(st.archivo) if x not in vendidas]
        cantidad = len(nuevas) + PS.pendientes(p)
        if not cantidad:
            return AJ.frase("frases_radio_nada")
        st.vendidas += nuevas
        PS.vender(p)
        n = cantidad * AJ.entero("radio_paga")
        p.dar_dinero(n)
        return AJ.frase("frases_radio", n=cantidad, euros=euros(n))

    # ------------------------------------------------------------------ silbar
    def silbar(self, para):
        p = self.p
        p.son("silbato", vol=0.6)
        if para == "perro":
            hecho = p.llamar_perro() if hasattr(p, "llamar_perro") else False
            return AJ.frase("frases_silbas_perro") + ("" if hecho else " " + tr("Nadie viene."))
        if para == "taxi":
            if p.sis.mundo_vida.huelga_transporte() or p.mision or (p.j.estrellas and not acceso_transporte.sede_local(p, "taxi")):
                return AJ.frase("frases_silbas_taxi") + " " + tr("Ninguno para.")
            menus_juego.menu_viaje(p)
            return AJ.frase("frases_silbas_taxi")
        x, y = p.pos()
        for e in p.personas:
            if e.tipo == "aliado" and not e.muerto and e.dist(x, y) > 3:
                e.x, e.y = x + _AZAR.uniform(-2, 2), y + _AZAR.uniform(-2, 2)
        return AJ.frase("frases_silbas_banda")

    # ------------------------------------------------------------------ el móvil
    def opciones_movil(self, Opcion_):
        p, st = self.p, self.st()
        out = []
        if self.si("enciclopedia_sonidos"):
            out.append(Opcion_(lambda: tr("Enciclopedia de sonidos: {n} de {t}").format(n=sum(1 for n in self.total() if n in st.oidos), t=len(self.total())),
                               self.menu_enciclopedia, ayuda=tr("Los sonidos que has oído jugando, grupo a grupo, con lo que significa cada uno.")))
        if self.si("grabadora"):
            def menu():
                def decir(fn):
                    def ejecutar():
                        if p.app.partida is p and st is self.st() and p.app.pila and p.app.pila[-1] is m:
                            p.app.decir(fn() or "", True)
                            m.refrescar(False)
                    return ejecutar

                def ops():
                    lista = []
                    if not st.grabadora:
                        lista.append(Opcion(tr("Comprar una grabadora: {euros}").format(euros=euros(AJ.entero("grabadora_precio"))), decir(self.comprar_grabadora),
                                            ayuda=tr("Para grabar el ambiente de cada sitio.")))
                    else:
                        lista.append(Opcion(tr("Grabar el ambiente de aquí"), decir(self.grabar), ayuda=tr("Unos minutos. Cada sitio suena distinto de día, de noche y con lluvia.")))
                        if self.global_activa():
                            lista.append(Opcion(tr("Grabar en todas partes"), decir(self.grabar_todo),
                                                ayuda=tr("En una sola sesión, graba todos los mapas, barrios, edificios, capítulos y vehículos de día y de noche, con lluvia y sin ella.")))
                        lista.append(Opcion(lambda: tr("Tu archivo: {n} paisajes sonoros").format(n=len(st.archivo) + PS.total(p)),
                                            lambda: PS.abrir(p, st.archivo), ayuda=tr("Consulta las cintas individuales y escucha muestras por grupo.")))
                        lista.append(Opcion(tr("Vender las grabaciones nuevas a Radio Puerto Bravo"), decir(self.vender_radio), ayuda=tr("Te pagan por las que no tienen.")))
                    lista.append(Opcion(tr("Volver"), lambda: p.app.cerrar(m)))
                    return lista
                m = Menu(p.app, tr("La grabadora"), ops)
                p.app.abrir(m)
            out.append(Opcion_(tr("La grabadora"), menu, ayuda=tr("Grabar los paisajes sonoros de la ciudad y venderlos a la radio.")))
        if self.si("silbar") and not getattr(p, "en_servidor", False):
            def menu_s():
                ms = Menu(p.app, tr("Silbar"), [
                    Opcion(tr("Llamar a tu perro"), lambda: (p.app.cerrar(ms), p.app.decir(self.silbar("perro"), True)), ayuda=tr("Si está en casa, viene.")),
                    Opcion(tr("Parar un taxi"), lambda: (p.app.cerrar(ms), p.app.decir(self.silbar("taxi"), True)), ayuda=tr("Como pedirlo por el móvil, pero con estilo.")),
                    Opcion(tr("Que los tuyos se acerquen"), lambda: (p.app.cerrar(ms), p.app.decir(self.silbar("banda"), True)), ayuda=tr("Los de tu banda que van contigo se ponen a tu lado.")),
                    Opcion(tr("Volver"), lambda: p.app.cerrar(ms))])
                p.app.abrir(ms)
            out.append(Opcion_(tr("Silbar"), menu_s, ayuda=tr("Un silbido para tu perro, un taxi o los tuyos.")))
        return out


def opciones(si_no):
    return [si_no("enciclopedia_sonidos", tr("Enciclopedia de sonidos"),
                  tr("Con sí, que es lo de serie, cada sonido que oyes jugando queda apuntado, y en el móvil ves cuántos llevas de cada grupo y qué significa cada uno. Con no, no sale.")),
            si_no("subtitulos_sonidos", tr("Subtítulos de los sonidos del entorno"),
                  tr("Con sí, los sonidos del mundo que suenan cerca se dicen entre corchetes, sin repetirse seguido: útil con línea braille o si oyes poco. Con no, que "
                     "es lo de serie, no se dicen.")),
            si_no("silbar", tr("Silbar"),
                  tr("Con sí, que es lo de serie, en el móvil puedes silbar para llamar a tu perro, parar un taxi o que los tuyos se acerquen. Con no, no sale.")),
            si_no("grabadora", tr("La grabadora y los paisajes sonoros"),
                  tr("Con sí, que es lo de serie, con una grabadora grabas el ambiente de cada sitio, de día, de noche y con lluvia, y la radio te compra las nuevas. Con no, no sale.")),
            si_no("grabacion_global", tr("Grabar en todas partes"),
                  tr("Permite grabar todos los ambientes de una vez en partidas locales. Si lo desactivas, conservas las cintas y la grabación individual.")),
            si_no("perdida_oido", tr("Pérdida de oído"),
                  tr("Con sí, los disparos y las explosiones muy cerca van gastando el oído: el mundo se oye algo más bajo, nunca la voz ni los avisos. Con no, que es lo "
                     "de serie, el oído no se gasta."))]
