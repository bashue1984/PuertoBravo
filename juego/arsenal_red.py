"""El taller de armas y el armero de tu banda de jugadores en un servidor en línea (issue 171, apartado 3.4): el subsistema
p.sis.arsenal_red. Lo lleva todo el servidor (servidor/arsenal_bandas.py); aquí solo se pide y se dice lo que contesta.

- En En línea, Tu banda: «El armero y el taller de armas de la banda». Lo que hay en el armero, quién lleva qué, la cola del
  banco del taller y lo último que ha pasado, igual para todos los de la banda. El jefe y la mano derecha compran material
  con la caja, encargan modelos (con acabado normal o fino, al armero o para quien lo encarga), vacían la cola, dan un arma
  a cualquiera y recogen la que lleva alguien. Cada uno puede coger una para él y devolverla.
- Las armas llegan como cualquiera que te dan en mano (el mensaje «recibe» de siempre). Si el servidor dice que un arma
  vuelve al armero (la has devuelto, te la recogen o has dejado la banda), tu juego te la quita. Si caes o te detienen,
  tu juego se lo dice al servidor y el arma vuelve al armero.
- Si el servidor no lo tiene, o es de una versión anterior, la entrada dice por qué en vez de no estar.

Lo que sale del taller y cuándo para se dice al momento con la opción «Avisos del taller de la banda en línea». No se
guarda nada en la partida: el armero es del servidor.
"""
from . import contenido
from .formato import euros
from .i18n import tr, tr_servidor
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

MENSAJES = ("arsenal", "arsenal_no", "arsenal_hecho", "arsenal_parado", "arsenal_quita")


def activo(p):
    """La opción del jugador: si se dicen al momento lo que sale del taller y cuándo para."""
    try:
        return p.cfg["avisos_taller_banda"] is not False
    except (KeyError, TypeError, AttributeError):
        return True


def opciones(si_no):
    return [si_no("avisos_taller_banda", tr("Avisos del taller de la banda en línea"),
                  tr("En un servidor en línea, el taller de armas de tu banda de jugadores trabaja aunque no lo mires. Con sí, que es lo de serie, "
                     "te dice al momento cuántas armas ha sacado y cuándo se para por falta de material. Con no, solo lo ves en En línea, Tu banda, "
                     "El armero y el taller de armas de la banda."))]


@registrar
class ArsenalRed(Subsistema):
    nombre = "arsenal_red"

    def conectar(self, eventos):
        self.datos = None                    # lo último que ha dicho el servidor del armero de tu banda
        self.menu = None

    # ------------------------------------------------------------------ cuándo se puede
    def motivo(self):
        """Por qué el armero de la banda no se juega en este servidor, o cadena vacía."""
        p = self.p
        if not getattr(p, "en_servidor", False):
            return tr("El armero y el taller de la banda de jugadores son de los servidores en línea. Sin conexión, tu banda tiene su armero en el móvil, en Tu banda.")
        if not contenido.sabe(p) or "bandas" not in (contenido.perfil(p) or {}):
            return tr("Este servidor es de una versión anterior: el taller de armas y el armero de las bandas se juegan en servidores de la 1.8.7 o posteriores.")
        if not (contenido.perfil(p) or {}).get("bandas", {}).get("taller"):
            return tr("Quien lleva este servidor tiene apagados el taller de armas y el armero de las bandas.")
        return ""

    def nombre_arma(self, ident):
        return str((self.p.armas_d.get(ident) or {}).get("nombre", ident)).lower()

    def enviar(self, op, **mas):
        return self.p.sis.contenido.enviar("arsenal", op=op, **mas)

    # ------------------------------------------------------------------ la entrada del menú de la banda
    def opciones_banda(self, Opcion_):
        texto = self.motivo()
        if texto:
            return [Opcion_(tr("El armero y el taller de armas de la banda: no se juegan en este servidor"), lambda: self._no(texto), ayuda=texto)]
        return [Opcion_(tr("El armero y el taller de armas de la banda"), self.abrir,
                        ayuda=tr("Las armas y la munición de la banda, quién lleva cada una y el banco del taller. Todos los de la banda ven lo mismo. "
                                 "El jefe y la mano derecha compran el material con la caja, encargan modelos y reparten; cada uno puede coger una para él."))]

    def _no(self, texto):
        self.p.app.son("error")
        self.p.decir(texto, True)

    # ------------------------------------------------------------------ lo que se dice
    def resumen(self):
        d = self.datos
        if not d:
            return tr("Preguntando al servidor por el armero de la banda...")
        if not d.get("ok"):
            return tr_servidor(str(d.get("motivo", "")))
        partes = [tr("{n} de {arma}").format(n=n, arma=self.nombre_arma(a)) for a, n in sorted(d["armas"].items())]
        balas = [tr("{n} balas de {arma}").format(n=n, arma=self.nombre_arma(a)) for a, n in sorted(d["balas"].items())]
        t = tr("En el armero: ") + (", ".join(partes) if partes else tr("ninguna arma")) + ". "
        t += (tr("Munición: ") + ", ".join(balas) + ". ") if balas else tr("Sin munición. ")
        return t + tr("Material del taller: {m} lotes. Caja de la banda: {c}.").format(m=d["material"], c=euros(d["caja"]))

    def tuya_txt(self):
        e = (self.datos or {}).get("tuya")
        if not e:
            return tr("No llevas ningún arma del armero.")
        return tr("Llevas del armero {arma}, que salió con {b} balas.").format(arma=self.nombre_arma(e["arma"]), b=int(e.get("balas", 0)))

    def cola_txt(self):
        d = self.datos or {}
        if not d.get("cola"):
            return tr("El banco del taller no tiene nada encargado. Trabaja {h} horas al día.").format(h=d.get("horas_dia", 0))
        partes = []
        for x in d["cola"]:
            t = tr("{m}, {c}: {h} de {n}, la siguiente al {pct} por ciento").format(m=self.nombre_arma(x["modelo"]), c=tr("acabado fino") if x["calidad"] == "fina" else tr("acabado normal"),
                                                                                   h=x["hechas"], n=x["n"], pct=x["pct"])
            t += tr(", para {quien}").format(quien=x["de"]) if x.get("destino") == "yo" else tr(", al armero")
            if x.get("parada") == "material":
                t += tr(", parado por falta de material")
            elif x.get("parada") == "lleno":
                t += tr(", parado porque el armero está lleno")
            partes.append(t)
        return tr("En el banco, por orden: ") + "; ".join(partes) + tr(". Trabaja {h} horas al día.").format(h=d.get("horas_dia", 0))

    def llevan_txt(self):
        ll = (self.datos or {}).get("llevan") or []
        if not ll:
            return tr("Nadie de la banda lleva armas del armero.")
        return tr("Llevan armas del armero: ") + ", ".join(tr("{q}, {arma}").format(q=x["nombre"], arma=self.nombre_arma(x["arma"])) for x in ll) + "."

    # ------------------------------------------------------------------ el menú
    def abrir(self):
        if self.motivo():
            return self._no(self.motivo())
        self.datos = None
        self.enviar("ver")
        app = self.p.app
        self.menu = Menu(app, tr("El armero y el taller de armas de la banda"), self._ops, al_cerrar=self._cerrado,
                         intro=tr("Lo que hay se pone al día solo cuando cambia algo"))
        app.abrir(self.menu)

    def _cerrado(self):
        self.menu = None

    def _manda(self):
        return (self.datos or {}).get("rango") in ("jefe", "mano")

    def _ops(self):
        d = self.datos
        out = [Opcion(lambda: self.resumen(), ayuda=tr("Las armas y las balas del armero, el material del taller y el dinero de la caja, que es lo que paga el material."))]
        if not d or not d.get("ok"):
            return out
        out.append(Opcion(lambda: self.tuya_txt(), self._menu_tuya, ayuda=tr("Intro para coger una del armero o devolver la que llevas. Si caes o te detienen, vuelve sola al armero.")))
        out.append(Opcion(lambda: self.llevan_txt(), self._menu_retirar if self._manda() else None,
                          ayuda=tr("Quién de la banda lleva un arma del armero.") + (tr(" Intro para recoger la de alguien: vuelve al armero.") if self._manda() else "")))
        if self._manda():
            out.append(Opcion(tr("Dar un arma del armero a alguien de la banda"), self._menu_dar,
                              ayuda=tr("Eliges a quién y qué arma. Le llega con su munición, si la hay; si no está conectado, al volver.")))
        out.append(Opcion(lambda: self.cola_txt(), ayuda=tr("Lo que tiene encargado el banco del taller, por orden. Cada modelo pide su material y sus horas.")))
        if self._manda():
            out += [Opcion(tr("Encargar armas al banco del taller"), self._menu_encargar,
                           ayuda=tr("Eliges el modelo, el acabado, cuántas y adónde van. El material se gasta al empezar cada una.")),
                    Opcion(tr("Comprar material para el taller con la caja"), self._menu_material,
                           ayuda=tr("Cada lote cuesta {e}. Caben {t} lotes como mucho.").format(e=euros(d["precio_material"]), t=d["material_tope"])),
                    Opcion(tr("Vaciar la cola del banco"), lambda: self.enviar("cancelar"),
                           ayuda=tr("Se quita todo lo encargado. El material de la que estaba a medias se pierde."))]
        out.append(Opcion(tr("Lo último que ha pasado en el armero"), self._menu_historial, ayuda=tr("Quién ha cogido, devuelto, encargado o comprado, con el día.")))
        return out

    def _sub(self, titulo, fabrica):
        """Abre un submenú. fabrica(cerrar) da sus opciones; cerrar() cierra este submenú y los de encima hasta el armero."""
        app = self.p.app
        m = None

        def cerrar():
            while m in app.pila and app.pila[-1] is not self.menu:
                app.cerrar(app.pila[-1])
        m = Menu(app, titulo, fabrica(cerrar))
        app.abrir(m)
        return m

    def _hacer(self, cerrar, op, **mas):
        def f():
            cerrar()
            self.enviar(op, **mas)
        return f

    def _menu_tuya(self):
        d = self.datos or {}
        if d.get("tuya"):
            a = d["tuya"]["arma"]
            balas = int(((self.j.armas.get(a) or {}).get("reserva", 0)))
            self._sub(tr("¿Devuelves {arma} al armero?").format(arma=self.nombre_arma(a)), lambda cerrar: [
                Opcion(tr("Sí, la devuelvo"), self._hacer(cerrar, "devolver", balas=balas), ayuda=tr("Sale de tus armas y vuelve al armero, con las balas de reserva que te queden.")),
                Opcion(tr("No"), cerrar, ayuda=tr("Te la quedas."))])
            return None
        hay = [a for a, n in sorted(d.get("armas", {}).items()) if n > 0]
        if not hay:
            return self._no(tr("En el armero no queda ningún arma."))
        self._sub(tr("Qué arma coges del armero"), lambda cerrar: [
            Opcion(tr("{arma}: quedan {n}").format(arma=self.nombre_arma(a), n=d["armas"][a]), self._hacer(cerrar, "coger", arma=a),
                   ayuda=tr("Te la llevas con su munición, si la hay. Solo se lleva una a la vez.")) for a in hay])
        return None

    def _menu_dar(self):
        d = self.datos or {}
        hay = [a for a, n in sorted(d.get("armas", {}).items()) if n > 0]
        if not hay:
            return self._no(tr("En el armero no queda ningún arma."))
        llevan = {x["cuenta"] for x in d.get("llevan") or []}
        gente = [q for q in d.get("miembros") or [] if q["cuenta"] not in llevan]
        if not gente:
            return self._no(tr("Todos los de la banda llevan ya un arma del armero."))

        def a_quien(q):
            return lambda: self._sub(tr("Qué arma le das a {q}").format(q=q["nombre"]), lambda cerrar: [
                Opcion(tr("{arma}: quedan {n}").format(arma=self.nombre_arma(a), n=d["armas"][a]), self._hacer(cerrar, "asignar", a=q["cuenta"], arma=a),
                       ayuda=tr("Le llega con su munición, si la hay.")) for a in hay])
        self._sub(tr("A quién de la banda"), lambda cerrar: [Opcion(q["nombre"], a_quien(q), ayuda=tr("Intro para elegir el arma.")) for q in gente])
        return None

    def _menu_retirar(self):
        ll = (self.datos or {}).get("llevan") or []
        if not ll:
            return self._no(tr("Nadie de la banda lleva armas del armero."))
        self._sub(tr("A quién le recoges el arma"), lambda cerrar: [
            Opcion(tr("{q}: {arma}").format(q=x["nombre"], arma=self.nombre_arma(x["arma"])), self._hacer(cerrar, "retirar", a=x["cuenta"]),
                   ayuda=tr("Su juego se la quita y vuelve al armero, sin sus balas.")) for x in ll])
        return None

    def _menu_encargar(self):
        d = self.datos or {}
        modelos = [x for x in d.get("modelos") or [] if x["id"] in self.p.armas_d]
        if not modelos:
            return self._no(tr("El taller no sabe hacer ningún modelo que tenga tu juego."))

        def destinos(mo, c, n):
            return lambda: self._sub(tr("Adónde van"), lambda cerrar: [
                Opcion(tr("Al armero de la banda"), self._hacer(cerrar, "encargar", modelo=mo["id"], n=n, calidad=c, destino="armero"),
                       ayuda=tr("Las podrá coger o repartir quien quiera.")),
                Opcion(tr("Para ti"), self._hacer(cerrar, "encargar", modelo=mo["id"], n=n, calidad=c, destino="yo"),
                       ayuda=tr("Te llegan a ti al salir del banco, con su munición."))])

        def cuantas(mo, c):
            return lambda: self._sub(tr("¿Cuántas de {m}?").format(m=self.nombre_arma(mo["id"])), lambda cerrar: [
                Opcion(str(n), destinos(mo, c, n), ayuda=tr("Cuántas armas de este modelo encargas al banco del taller.")) for n in (1, 2, 3, 5, 10)])

        def acabado(mo):
            return lambda: self._sub(tr("Qué acabado"), lambda cerrar: [
                Opcion(tr("Normal: {mat} lotes y {h} horas cada una").format(mat=mo["material"], h=mo["horas"]), cuantas(mo, "normal"),
                       ayuda=tr("Sale con su munición de siempre.")),
                Opcion(tr("Fino: {mat} lotes y {h} horas cada una").format(mat=mo["material"] + 1, h=-(-mo["horas"] * 3 // 2)), cuantas(mo, "fina"),
                       ayuda=tr("Tarda la mitad más y gasta un lote más, pero sale con el doble de munición."))])
        self._sub(tr("Qué modelo encargas"), lambda cerrar: [
            Opcion(tr("{m}: {mat} lotes de material y {h} horas de banco cada una").format(m=self.nombre_arma(mo["id"]), mat=mo["material"], h=mo["horas"]),
                   acabado(mo), ayuda=tr("Se pone al final de la cola del banco.")) for mo in modelos])
        return None

    def _menu_material(self):
        precio = int((self.datos or {}).get("precio_material", 0))
        self._sub(tr("Cuántos lotes compras con la caja"), lambda cerrar: [
            Opcion(tr("{n} lotes: {e}").format(n=n, e=euros(n * precio)), self._hacer(cerrar, "material", n=n), ayuda=tr("Sale de la caja de la banda."))
            for n in (1, 5, 10, 20)])

    def _menu_historial(self):
        hist = (self.datos or {}).get("hist") or []
        ops = [Opcion(tr("Día {d}: {t}").format(d=h[0], t=tr_servidor(str(h[1]))), ayuda=tr("Lo que pasó ese día en el armero.")) for h in reversed(hist)]
        self._sub(tr("Lo último que ha pasado en el armero"), lambda cerrar: ops or [Opcion(tr("Todavía no ha pasado nada en el armero."),
                                                                                            ayuda=tr("Aquí se apunta quién coge, devuelve, encarga o compra."))])

    # ------------------------------------------------------------------ lo que contesta el servidor
    def mensaje(self, m):
        """Lo que dice el servidor del armero. Devuelve si era suyo."""
        que = m.get("que")
        if que not in MENSAJES:
            return False
        p = self.p
        if que == "arsenal":
            self.datos = dict(m)
            if self.menu is not None and self.menu in p.app.pila:
                self.menu.refrescar(False)
                if not m.get("ok"):
                    p.decir(tr_servidor(str(m.get("motivo", ""))), True)
        elif que == "arsenal_no":
            self._no(tr_servidor(str(m.get("motivo", ""))))
        elif que == "arsenal_hecho" and activo(p):
            cosas = ", ".join(tr("{n} de {arma}").format(n=n, arma=self.nombre_arma(a)) for a, n in sorted((m.get("hechas") or {}).items()))
            p.son("taller_armas_listo", cat="interfaz")
            p.decir(tr("El taller de tu banda ha sacado {cosas}.").format(cosas=cosas))
        elif que == "arsenal_parado" and activo(p):
            p.decir(tr("El banco del taller de tu banda se ha parado: para {arma} faltan {n} lotes de material.").format(arma=self.nombre_arma(m.get("modelo")), n=m.get("falta", 0)))
        elif que == "arsenal_quita":
            self.quitar(str(m.get("arma", "")), m.get("por"))
        return True

    def quitar(self, arma, por=None):
        """El arma del armero que llevabas vuelve al armero: sale de tus armas."""
        j = self.j
        if arma not in j.armas:
            return
        j.armas.pop(arma, None)
        if j.arma == arma:
            j.arma = "punos"
        if por == "devuelta":
            self.p.son("recoger", cat="interfaz", vol=0.5)
            self.p.decir(tr("Devuelves {arma} al armero de la banda.").format(arma=self.nombre_arma(arma)))
        elif por == "retirada":
            self.p.decir(tr("Te recogen {arma}: vuelve al armero de la banda.").format(arma=self.nombre_arma(arma)))
        else:
            self.p.decir(tr("Ya no eres de esa banda: {arma} vuelve a su armero.").format(arma=self.nombre_arma(arma)))

    def al_caer(self, por):
        """Has caído o te han detenido: el arma del armero que llevabas vuelve al armero, y la pierdes."""
        e = (self.datos or {}).get("tuya")
        if not getattr(self.p, "en_servidor", False) or not e:
            return
        if self.enviar("devolver", por=por):
            self.j.armas.pop(e["arma"], None)
            if self.j.arma == e["arma"]:
                self.j.arma = "punos"
            self.datos["tuya"] = None
