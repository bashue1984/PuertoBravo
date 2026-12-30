"""Más ciudad (1.8.6, issues 144 y 141): la ciudad que cambia de un día para otro.

- Cruceros y ferias: algunos días atraca un crucero o hay feria, y la ciudad se llena: tus negocios venden más. Se avisa
  por la mañana.
- El barrio de moda: cada semana un barrio se pone de moda y otro decae; los negocios de cada uno lo notan.
- El mercadillo: los domingos, en la plaza, puestos con cosas baratas y algún chollo; también se puede colocar algo robado,
  con su riesgo.
- La contaminación: con mucho tráfico y sin lluvia, el aire se carga; los días malos se avisa y, si sales a correr o pasas
  mucho rato en la calle, se nota en la salud.
- Las compras por internet: desde el móvil pides botiquines, ganzúas, pienso y más; llegan en unas horas a tu portal. A
  veces alguien se lleva el paquete antes que tú: lo reclamas y te devuelven una parte.

Los números y las frases están en los datos (evolucion.json, ajuste_ciudad_mas) y en el editor. Cada parte con su opción
(Opciones, La ciudad y el mundo... en Vida, reputación y consecuencias). Solo sin conexión. Subsistema p.sis.ciudad_mas;
el estado en j.ciudad_mas.
"""
import random

from . import contenido
from . import redes_urbanas as RU
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Menu, Opcion
from .formato import euros
from . import locales
from .mochila import CATALOGO
from .cesta_compras import CestaCompras, MAXIMO_UNIDADES

AJ = Ajustes("ciudad_mas", {
    "crucero_pct": 10, "feria_pct": 5, "gente_extra": 0.25, "moda_extra": 0.15, "decae_resta": 0.1,
    "mercadillo_dia": 6, "chollo_pct": 30, "mercadillo_robado_pct": 50, "mercadillo_pillado_pct": 20,
    "contaminacion_sube": 8, "contaminacion_lluvia": 25, "contaminacion_mala": 70, "contaminacion_salud": 2,
    "envio": 5, "envio_horas": 4, "robado_pct": 12, "reclamar_pct": 50,
}, {
    "frases_crucero": [tr("Hoy ha atracado un crucero: la ciudad está llena de turistas.")],
    "frases_feria": [tr("Hoy hay feria en Puerto Bravo: casetas, música y mucha gente en la calle.")],
    "frases_moda": [tr("Esta semana todo el mundo quiere ir a {moda}. En cambio, {decae} se queda vacío.")],
    "frases_mercadillo": [tr("Hoy es domingo de mercadillo en la plaza.")],
    "frases_chollo": [tr("Entre trastos, encuentras {cosa} por {euros}. Un chollo.")],
    "frases_nada": [tr("Das una vuelta por los puestos y no encuentras nada que valga la pena.")],
    "frases_robado_vendes": [tr("Colocas {cosa} en un puesto amigo por {euros}.")],
    "frases_robado_pillan": [tr("Un agente de paisano te ve vender {cosa}. ¡Corre!")],
    "frases_contaminacion": [tr("Hoy el aire está muy cargado: mejor no hacer deporte en la calle.")],
    "frases_pedido": [tr("Pedido hecho: {cosa}. Llega en unas {h} horas a tu portal.")],
    "frases_llega": [tr("Ha llegado tu paquete: {cosa}.")],
    "frases_robado": [tr("Tu paquete con {cosa} no está: alguien se lo ha llevado del portal. Puedes reclamarlo en el móvil.")],
    "frases_reclamado": [tr("Reclamas el paquete: te devuelven {euros}.")],
    "chollos": ["reloj", "botella_antigua", "libro_firmado", "brujula", "pluma"],
}, cero=("crucero_pct", "feria_pct", "chollo_pct", "robado_pct", "contaminacion_salud", "mercadillo_pillado_pct"))
_AZAR = random.Random()                                         # sus tiradas no tocan el azar del resto del juego


def _cfg(p, k, serie=True):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


@registrar
class CiudadMas(Subsistema):
    nombre = "ciudad_mas"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)
        eventos.escuchar("tiempo", self._al_tiempo)

    def si(self, k):
        return _cfg(self.p, k) is not False and contenido.permite(self.p, "ciudad_mas")

    def st(self):
        return self.j.ciudad_mas

    # ------------------------------------------------------------------ cada día
    def _al_dia(self, dia=None, azar=_AZAR):
        p, st = self.p, self.st()
        st.hoy = ""
        if self.si("ciudad_gente"):
            if azar.random() * 100 < AJ("crucero_pct"):
                st.hoy = "crucero"
            elif azar.random() * 100 < AJ("feria_pct"):
                st.hoy = "feria"
            if st.hoy:
                p.son("sirena_barco" if st.hoy == "crucero" else "musica_local", vol=0.4)
                p.decir(AJ.frase("frases_" + st.hoy, rng=azar))
        if self.si("ciudad_gente") and p.dia % 7 == 1:
            barrios = [b for b in (getattr(p.mundo, "barrios", []) or []) if b.get("id")]
            if len(barrios) >= 2:
                a, b = azar.sample(barrios, 2)
                st.moda, st.decae = a["id"], b["id"]
                p.decir(AJ.frase("frases_moda", rng=azar, moda=a.get("nombre", ""), decae=b.get("nombre", "")))
        if self.si("mercadillo") and p.dia % 7 == AJ.entero("mercadillo_dia") % 7:
            p.decir(AJ.frase("frases_mercadillo", rng=azar))
        if self.si("contaminacion"):
            if getattr(p, "lluvia", False):
                st.aire = max(0.0, st.aire - AJ("contaminacion_lluvia"))
            else:
                st.aire = min(100.0, st.aire + AJ("contaminacion_sube") * azar.uniform(0.3, 1.5))
            if st.aire >= AJ("contaminacion_mala"):
                p.decir(AJ.frase("frases_contaminacion", rng=azar))

    def factor(self, l):
        """clientela.factor (vía negocios_vivos): crucero o feria, y el barrio de moda o el que decae."""
        if not self.si("ciudad_gente"):
            return 1.0
        st, f = self.st(), 1.0
        if st.hoy:
            f *= 1 + AJ("gente_extra")
        b = locales.barrio_de(self.p, l)
        if b and b == st.moda:
            f *= 1 + AJ("moda_extra")
        elif b and b == st.decae:
            f *= 1 - AJ("decae_resta")
        return f

    def _al_tiempo(self, minutos, dt=0.0, azar=_AZAR):
        p, st = self.p, self.st()
        if not dt:
            return
        ahora = p.dia * 1440 + p.reloj
        for x in [x for x in st.pedidos if x["llega"] <= ahora]:
            st.pedidos.remove(x)
            if azar.random() * 100 < AJ("robado_pct"):
                st.robados.append(x)
                p.son("notificacion", cat="interfaz")
                p.decir(AJ.frase("frases_robado", rng=azar, cosa=x["nombre"]))
            else:
                p.j.objetos[x["id"]] = int(p.j.objetos.get(x["id"], 0) or 0) + int(x.get("cantidad", 1))
                p.son("timbre", vol=0.5)
                p.decir(AJ.frase("frases_llega", rng=azar, cosa=x["nombre"]))
        if self.si("contaminacion") and st.aire >= AJ("contaminacion_mala") and p.j.veh is None and p.corriendo_ahora():
            st.t_aire = getattr(st, "t_aire", 0.0) + dt
            if st.t_aire > 60:
                st.t_aire = 0.0
                p.j.salud = max(1.0, float(p.j.salud) - AJ("contaminacion_salud"))

    # ------------------------------------------------------------------ el mercadillo
    def hoy_mercadillo(self):
        return self.si("mercadillo") and self.p.dia % 7 == AJ.entero("mercadillo_dia") % 7

    def rebuscar(self, azar=_AZAR):
        p = self.p
        if azar.random() * 100 >= AJ("chollo_pct"):
            return AJ.frase("frases_nada", rng=azar)
        ident = azar.choice([x for x in AJ.lista("chollos") if x in CATALOGO] or ["reloj"])
        precio = azar.randint(10, 60)
        if p.moc_libre() <= 0 or not p.pagar(precio):
            return tr("No te cabe nada más en la mochila.") if p.moc_libre() <= 0 else ""
        p.moc_meter(ident, callar=True)
        return AJ.frase("frases_chollo", rng=azar, cosa=CATALOGO[ident].get("nombre", ident), euros=euros(precio))

    def vender_robado(self, azar=_AZAR):
        p = self.p
        robados = p.moc_robados() if hasattr(p, "moc_robados") else []
        if not robados:
            return tr("No llevas nada robado.")
        x = robados[0]
        nombre = x.get("nombre") or x.get("id", "")
        if azar.random() * 100 < AJ("mercadillo_pillado_pct"):
            p.delito(2, tr("vender objetos robados en el mercadillo"), siempre=True)
            return AJ.frase("frases_robado_pillan", rng=azar, cosa=nombre)
        precio = int(p.moc_precio(x) * AJ("mercadillo_robado_pct") / 100) if hasattr(p, "moc_precio") else 20
        p.j.mochila.remove(x)
        contenido.ingreso(p, "ciudad", precio)      # en un servidor que lo tiene en privado, se justifica (contenido.py)
        p.dar_dinero(precio)
        return AJ.frase("frases_robado_vendes", rng=azar, cosa=nombre, euros=euros(precio))

    def opciones_lugar(self, l):
        p = self.p
        if l is None or not self.hoy_mercadillo() or "plaza" not in str(getattr(l, "id", "")) + str(getattr(l, "tipo", "")):
            return []
        decir = (lambda fn: (lambda: p.app.decir(fn() or "", True)))
        return [Opcion(tr("Rebuscar en el mercadillo"), decir(self.rebuscar), ayuda=tr("Puestos de trastos: a veces sale un chollo.")),
                Opcion(tr("Colocar algo robado en un puesto"), decir(self.vender_robado), ayuda=tr("Te dan la mitad de lo que vale, y puede verte un agente de paisano."))]

    # ------------------------------------------------------------------ compras por internet
    def catalogo(self):
        return [o for o in self.p.datos.get("objetos", []) if o.get("id") not in ("chaleco",) and int(o.get("precio", 0) or 0) > 0]

    def _ofertas(self):
        # Un paquete por referencia. Los aparatos de uso individual solo se encargan una vez.
        encargados = {x["id"] for x in self.st().pedidos}
        unicos = {"walkman", "escaner", "hiperimpulsor", "jetpack", "casco_moto", "guitarra", "camara_fotos"}
        return {o["id"]: (o["nombre"], int(o["precio"]) + AJ.entero("envio"),
                          int(not self.j.objetos.get(o["id"]) and o["id"] not in encargados)
                          if o["id"] in unicos else MAXIMO_UNIDADES)
                for o in self.catalogo()}

    def _pedido(self, ofertas, cantidades):
        p, st = self.p, self.st()
        if not RU.suministro(p, "internet"):
            p.app.decir(tr("Sin internet. Revisa los servicios urbanos en el inventario."), True)
            return ""
        actuales = self._ofertas()
        paquetes = []
        for ident, n in cantidades.items():
            ficha = ofertas.get(ident)
            if not ficha or ficha != actuales.get(ident) or type(n) is not int or not 1 <= n <= ficha[2]:
                p.app.son("error")
                p.app.decir(tr("Revisa las cantidades y las existencias. No se ha comprado nada."), True)
                return ""
            nombre, precio, _ = ficha
            paquetes.append(dict(id=ident, cantidad=n, nombre=nombre if n == 1 else
                                 tr("{nombre}, {n} unidades").format(nombre=nombre, n=n),
                                 precio=precio * n, llega=p.dia * 1440 + p.reloj + AJ.entero("envio_horas") * 60))
        if not paquetes or not p.pagar(sum(x["precio"] for x in paquetes)):
            return ""
        st.pedidos.extend(paquetes)
        return AJ.frase("frases_pedido", cosa=", ".join(x["nombre"] for x in paquetes), h=AJ.entero("envio_horas"))

    def pedir(self, o):
        return self._pedido(self._ofertas(), {o["id"]: 1})

    def reclamar(self, x):
        p, st = self.p, self.st()
        if not any(paquete is x for paquete in st.robados):
            return ""
        st.robados[:] = [paquete for paquete in st.robados if paquete is not x]
        n = int(x["precio"] * AJ("reclamar_pct") / 100)
        contenido.ingreso(p, "ciudad", n)      # en un servidor que lo tiene en privado, se justifica (contenido.py)
        p.j.banco += n
        return AJ.frase("frases_reclamado", euros=euros(n))

    def opciones_movil(self, Opcion_):
        p, st = self.p, self.st()
        if not self.si("compras_internet"):
            return []

        def menu():
            if not RU.suministro(p, "internet"):
                return p.decir(tr("Sin internet. Revisa los servicios urbanos en el inventario."), True)
            jugador = self.j

            def vigente():
                return (p.app.partida is p and p.j is jugador and self.st() is st and self.si("compras_internet")
                        and p.app.pila and p.app.pila[-1] is m)

            def ops():
                ofertas = self._ofertas()

                def comprar(cantidades):
                    txt = self._pedido(ofertas, cantidades)
                    if txt:
                        m.refrescar(False)
                        p.app.decir(txt, True)
                    return bool(txt)

                cesta = CestaCompras(p.app, comprar, vigente)
                out = []
                for o in self.catalogo():
                    ident = o["id"]
                    nombre, precio, maximo = ofertas[ident]
                    etiqueta = tr("{nombre}: {euros} con el envío").format(nombre=nombre, euros=euros(precio))
                    out.append(cesta.opcion(ident, nombre, precio, maximo, o.get("desc", ""),
                                             etiqueta=lambda n, texto=etiqueta: texto))
                if out:
                    out.append(cesta.todo())
                for x in list(st.robados):
                    out.append(Opcion(tr("Reclamar el paquete robado: {cosa}").format(cosa=x["nombre"]), (lambda x=x: (p.app.decir(self.reclamar(x), True), m.refrescar(False))),
                                      ayuda=tr("Te devuelven una parte de lo que pagaste.")))
                if st.pedidos:
                    out.append(Opcion(tr("En camino: {n}").format(n=", ".join(x["nombre"] for x in st.pedidos)), ayuda=tr("Llegan a tu portal en unas horas.")))
                out.append(Opcion(tr("Volver"), lambda: p.app.cerrar(m)))
                return out
            m = Menu(p.app, tr("Comprar por internet"), ops)
            p.app.abrir(m)
        return [Opcion_(tr("Comprar por internet"), menu, ayuda=tr("Botiquines, ganzúas, pienso y más, con envío a tu portal. A veces el paquete desaparece."))]


def opciones(si_no):
    return [si_no("ciudad_gente", tr("Cruceros, ferias y barrios de moda"),
                  tr("Con sí, que es lo de serie, algunos días atraca un crucero o hay feria y tus negocios venden más; cada semana un barrio se pone de moda y otro "
                     "decae. Con no, todos los días son iguales.")),
            si_no("mercadillo", tr("El mercadillo de los domingos"),
                  tr("Con sí, que es lo de serie, los domingos hay mercadillo en la plaza: chollos y un puesto amigo para colocar algo robado, con riesgo. Con no, no hay.")),
            si_no("contaminacion", tr("La contaminación"),
                  tr("Con sí, que es lo de serie, sin lluvia el aire se va cargando; los días malos se avisa y correr por la calle quita algo de salud. Con no, el aire siempre está limpio.")),
            si_no("compras_internet", tr("Comprar por internet"),
                  tr("Con sí, que es lo de serie, en el móvil puedes pedir botiquines, ganzúas, pienso y más, que llegan en unas horas; a veces alguien se lleva el paquete "
                     "y lo reclamas. Con no, solo se compra en las tiendas."))]
