"""Seguridad contratada y almacenes más grandes (1.8.5, del estudio de otros juegos accesibles). Opción
«seguridad_privada» (Opciones, Vida, reputación y consecuencias).

- En cada casa y cada negocio tuyo se puede contratar seguridad, por escalones: una alarma, cámaras o un guardia de noche.
  Se paga al instalarla y una cuota cada medianoche. Una casa con seguridad sufre menos robos; un negocio, menos
  extorsiones de las bandas. Se elige en el menú del sitio.
- El almacén de contrabando y el sótano de la discoteca se amplían por tramos: caben más cajas.
- Las armas del armario de casa se llevan al armero de tu banda, y al revés (arsenal_banda.py).

Subsistema p.sis.seguridad; el estado en j.seguridad (estado_evolucion.py). Los escalones, los precios y las ampliaciones
están en los datos (evolucion.json, secciones seguridad_privada y niveles_seguridad) y en el editor.
"""
import random

from . import contenido, seguridad_titular
from .formato import euros
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Menu, Opcion

AJ = Ajustes("seguridad_privada", {
    "ampliar_paso": 20, "ampliar_precio": 6000, "ampliar_max": 3,
}, {
    "frases_cuota": [tr("Seguridad de tus propiedades: {euros} euros de cuota.")],
    "frases_sin_cuota": [tr("No llega el dinero para la seguridad de {lugar}: la dan de baja.")],
})

NIVELES_SERIE = [
    {"id": "alarma", "nombre": tr("una alarma"), "precio": 800, "cuota": 10, "robo_pct": 40, "extorsion_pct": 15},
    {"id": "camaras", "nombre": tr("alarma y cámaras"), "precio": 2500, "cuota": 25, "robo_pct": 65, "extorsion_pct": 35},
    {"id": "guardia", "nombre": tr("un guardia de noche"), "precio": 4000, "cuota": 90, "robo_pct": 90, "extorsion_pct": 60},
]
_DATOS = {"niveles": [dict(x) for x in NIVELES_SERIE]}


def configurar(d):
    v = [x for x in d.get("niveles_seguridad", []) if isinstance(x, dict) and x.get("id")]
    _DATOS["niveles"] = v or [dict(x) for x in NIVELES_SERIE]


def niveles():
    return _DATOS["niveles"]


def nivel(nid):
    if nid == "integral":
        # El contrato de cámaras ya incluye la alarma. Las dos barreras actúan en serie.
        camaras, guardia = nivel("camaras"), nivel("guardia")
        if camaras and guardia:
            piezas = (camaras, guardia)
            reducciones = {k: round(100 - (100 - camaras.get(k, 0)) * (100 - guardia.get(k, 0)) / 100, 2)
                           for k in ("robo_pct", "extorsion_pct")}
            return {"id": nid, "nombre": tr("alarma, cámaras y guardia de noche"),
                    "precio": sum(int(x["precio"]) for x in piezas), "cuota": sum(int(x["cuota"]) for x in piezas),
                    **reducciones}
    return next((x for x in niveles() if x["id"] == nid), None)


@registrar
class Seguridad(Subsistema):
    nombre = "seguridad"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    def activo(self):
        try:
            return bool(self.p.cfg["seguridad_privada"]) and contenido.permite(self.p, "seguridad_privada")
        except (KeyError, TypeError, AttributeError):
            return True

    def de(self, lid):
        if not self.activo():
            return None
        lid = str(lid)
        contratos = self.j.seguridad.contratos
        if lid not in contratos and (l := self.p.lugares.get(lid)) is not None and l.tipo != "casa":
            lid = seguridad_titular.sede_contrato(self.p, l).id
        return nivel(contratos.get(lid))

    def reduce_robo(self, casa_id):
        """Lo que baja la probabilidad de un robo en casa, de 0 a 1 (capo.py)."""
        n = self.de(casa_id)
        return float(n.get("robo_pct", 0)) / 100.0 if n else 0.0

    def riesgo_casa(self, cid):
        """La misma protección del inmueble durante un viaje y en el recuento diario."""
        return (1 - self.p._mueble(cid, "contra_robos") / 100) * (1 - self.reduce_robo(cid)) * self.p.sis.marli.hogar() * self.p.sis.oficios_oido.factor_robo(cid)

    def disuade_extorsion(self):
        """¿La seguridad de tus negocios aleja hoy a la banda que iba a extorsionarte? (honrado.py)"""
        if not self.activo():
            return False
        propios = seguridad_titular.titulos(self.j)
        niveles_activos = (nivel(nid) for lid, nid in self.j.seguridad.contratos.items()
                           if lid in propios and lid in self.p.lugares and self.p.lugares[lid].tipo != "casa")
        mejor = max((float(n.get("extorsion_pct", 0)) for n in niveles_activos if n), default=0.0)
        if mejor and random.random() * 100 < mejor:
            return True
        return False

    def tope(self, que, base):
        """El tope de un almacén con sus ampliaciones (imperio.py)."""
        return int(base) + int(self.j.seguridad.ampliado.get(que, 0)) * AJ.entero("ampliar_paso")

    # ------------------------------------------------------------------ cada medianoche
    def _al_dia(self, dia):
        p, st = self.p, self.j.seguridad
        if not self.activo() or not st.contratos:
            return
        propios = seguridad_titular.titulos(p.j)
        total = 0
        for lid, nid in list(st.contratos.items()):
            if lid not in propios:
                st.contratos.pop(lid)
                continue
            n = nivel(nid) or {}
            cuota = int(n.get("cuota", 0))
            if cuota and p.j.dinero + p.j.banco < total + cuota:
                st.contratos.pop(lid)
                l = p.lugares.get(lid)
                p.decir(AJ.frase("frases_sin_cuota", lugar=l.nombre if l else lid))
                continue
            total += cuota
        if total:
            if p.sis.pagos.modo_medianoche() == "antes":
                pagado = min(p.j.dinero, total)
                p.j.dinero -= pagado
                p.j.banco -= total - pagado
            else:
                p.sis.pagos.cobrar_noche(total)
            p.decir(AJ.frase("frases_cuota", euros=total))

    # ------------------------------------------------------------------ menús
    def opciones_lugar(self, l):
        """En una casa o un negocio tuyo: la seguridad contratada (golpes_oficios.con_lugar)."""
        p = self.p
        if not self.activo() or getattr(l, "id", None) not in seguridad_titular.titulos(p.j):
            return []
        if p.en_servidor:
            if l.tipo not in ("casa", "negocio") or l.id not in p.j.propiedades:
                return []
        elif not seguridad_titular.asegurable(p, l):
            return []
        return [Opcion(lambda: tr("Seguridad: {n}. Intro para cambiarla").format(n=(self.de(l.id) or {}).get("nombre", tr("ninguna"))), lambda: self.menu(l),
                       ayuda=tr("Una alarma, cámaras o un guardia de noche: menos robos en casa y menos extorsiones a tus negocios, con una cuota cada medianoche."))]

    def presupuesto_integral(self, l):
        p = self.p
        n = nivel("integral")
        if not n or p.en_servidor or not self.activo() or not seguridad_titular.asegurable(p, l):
            return None
        # Son los mismos muebles que en Amueblar. Si se venden, se pueden reponer sin contratar otra vez.
        instalados = p.j.muebles.get(l.id, [])
        muebles = p.datos.get("muebles", []) if l.tipo == "casa" else ()
        faltan = {x["id"]: int(x["precio"]) for x in muebles if (x.get("contra_robos") or x.get("caja_fuerte")) and x["id"] not in instalados}
        actual = self.de(l.id) or {}
        credito = int(actual.get("precio", 0)) if actual.get("id") in ("alarma", "camaras", "guardia", "integral") else 0
        return max(0, n["precio"] - credito) + sum(faltan.values()), n["cuota"], tuple(faltan)

    def instalar_integral(self, lid, faltan):
        """Registra el paquete ya pagado, tanto en el menú como en la contratación automática."""
        self.j.seguridad.contratos[lid] = "integral"
        if faltan:
            self.j.muebles.setdefault(lid, []).extend(faltan)

    def _opcion_integral(self, l, cerrar):
        p, j = self.p, self.j
        cuenta = self.presupuesto_integral(l)
        if cuenta is None:
            return []
        precio, cuota, faltan = cuenta
        instalada = j.seguridad.contratos.get(l.id) == "integral" and not faltan

        def poner():
            if p.j is not j or cuenta != self.presupuesto_integral(l):
                return p.app.decir(tr("La oferta ha cambiado. Vuelve a abrir Seguridad."), True)
            if instalada:
                return p.app.decir(tr("Ya tienes toda la seguridad instalada."), True)
            if not p.pagar_sin_fiar(precio):
                return
            self.instalar_integral(l.id, faltan)
            p.son("alarma_robo", cat="interfaz", vol=0.4)
            cerrar()
            p.app.decir(tr("Seguridad completa en {l}. Pagas {p} y luego {c} cada medianoche.").format(l=l.nombre, p=euros(precio), c=euros(cuota)), True)

        if l.tipo == "casa":
            oferta = tr("Seguridad completa con guardia de noche, alarma, cámaras y caja fuerte. {p} y {c} al día")
            ayuda = tr("Combina la vigilancia y las cámaras con alarma. Instala también la alarma de la puerta y la caja fuerte del armario. "
                       "Se descuenta lo que ya tienes. Si cancelas o no puedes pagar la cuota, los dos muebles se quedan.")
        else:
            oferta = tr("Seguridad completa con guardia de noche, alarma y cámaras. {p} y {c} al día")
            ayuda = tr("El guardia y las cámaras con alarma reducen las extorsiones. Se descuenta lo que ya tienes.")
        texto = tr("Seguridad completa instalada. {c} al día").format(c=euros(cuota)) if instalada else oferta.format(p=euros(precio), c=euros(cuota))
        return [Opcion(texto, poner, ayuda=ayuda)]

    def menu(self, l):
        p, app, st = self.p, self.p.app, self.j.seguridad

        def poner(n):
            def g():
                if n is None:
                    st.contratos.pop(l.id, None)
                    app.cerrar(m)
                    app.decir(tr("Das de baja la seguridad de {l}.").format(l=l.nombre), True)
                    return
                if st.contratos.get(l.id) == n["id"]:              # la que ya tienes: se dice, y no se cobra otra vez
                    app.son("error")
                    app.decir(tr("{l} ya tiene {n}: no se te cobra nada.").format(l=l.nombre, n=n["nombre"]), True)
                    return
                if not p.pagar(int(n.get("precio", 0))):
                    return
                st.contratos[l.id] = n["id"]
                p.son("alarma_robo", cat="interfaz", vol=0.4)
                app.cerrar(m)
                app.decir(tr("Instalan {n} en {l}. Cuota: {c} euros cada medianoche.").format(n=n["nombre"], l=l.nombre, c=n.get("cuota", 0)), True)
            return g
        ops = [Opcion(tr("{n}: la que tienes, {c} euros al día").format(n=str(n["nombre"]).capitalize(), c=n.get("cuota", 0)) if st.contratos.get(l.id) == n["id"] else
                      tr("{n}: {p} euros y {c} al día. Robos, {r} por ciento menos; extorsiones, {e} por ciento menos").format(
            n=str(n["nombre"]).capitalize(), p=n.get("precio", 0), c=n.get("cuota", 0), r=n.get("robo_pct", 0), e=n.get("extorsion_pct", 0)), poner(n),
                      ayuda=tr("Contratas esta seguridad: lo que cuesta al principio, lo que pagas cada día y cuánto bajan los robos. La que ya tienes no se vuelve a cobrar; "
                               "cambiar a otra cuesta lo de la nueva.")) for n in niveles()]
        ops += self._opcion_integral(l, lambda: app.cerrar(m))
        if st.contratos.get(l.id):
            ops.append(Opcion(tr("Dar de baja la seguridad"), poner(None), ayuda=tr("Dejas de pagar la seguridad de este sitio.")))
        ops.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve atrás. También sirve Escape.")))
        m = Menu(app, tr("Seguridad de {l}").format(l=l.nombre), ops)
        app.abrir(m)

    def opcion_ampliar(self, que, base, Opcion, refrescar=None):
        """Ampliar el almacén de contrabando o el sótano (menus_imperio.py)."""
        p, st = self.p, self.j.seguridad
        if not self.activo():
            return []
        hechas = int(st.ampliado.get(que, 0))
        if hechas >= AJ.entero("ampliar_max"):
            return []
        precio = AJ.entero("ampliar_precio") * (hechas + 1)

        def ampliar():
            if not p.pagar(precio):
                return
            st.ampliado[que] = hechas + 1
            p.son("taller_golpe", cat="interfaz")
            p.app.decir(tr("Ampliado: ahora caben {n}.").format(n=self.tope(que, base)), True)
            if refrescar:
                refrescar()
        return [Opcion(tr("Ampliarlo: {e} euros, caben {n} más").format(e=precio, n=AJ.entero("ampliar_paso")), ampliar,
                       ayuda=tr("Estanterías, otro cuarto: más sitio. Se puede ampliar {k} veces.").format(k=AJ.entero("ampliar_max")))]


def opciones(si_no):
    return [si_no("seguridad_privada", tr("Seguridad contratada y almacenes más grandes"),
                  tr("Con sí, que es lo de serie, en el menú de cada casa y cada negocio tuyo puedes contratar una alarma, cámaras o un guardia de noche: se paga al "
                     "instalarla y una cuota cada medianoche, y hay menos robos en tus casas y menos extorsiones a tus negocios. El almacén de contrabando y el sótano de "
                     "la discoteca se pueden ampliar. Con no, nada de esto. En un servidor en línea no cuenta."))]
