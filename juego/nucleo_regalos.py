"""Regalos consentidos entre cuerpos reales, sin despojar al núcleo leal."""
import copy
import random
import uuid

from . import nucleo_estado as NE, posesion_estado as PE, ciclo_vida as C
from . import inventario_npc as I, necesidades_npc as N, equipo_especial as E
from . import mochila, infancia_pertenencias as IP, espiritu_estado
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar


def menu(p, q):
    return p.sis.nucleo_regalos.menu(q)


def _numero(n):
    return isinstance(n, int) and not isinstance(n, bool) and n >= 0


def _ident(item):
    return item.get("id") if isinstance(item, dict) else item if isinstance(item, str) else None


def _nombre(p, d):
    ident, tipo = d["id"], d["tipo"]
    if tipo == "legado":
        l = p.lugares.get(ident)
        return tr("Su parte de la propiedad de {casa}").format(casa=l.nombre if l else ident)
    if tipo == "objeto":
        return mochila.CATALOGO.get(ident, {}).get("nombre", ident)
    if tipo == "proteccion":
        return E.EQUIPO[ident][0]
    nombre = p.armas_d[ident]["nombre"]
    return tr("Una unidad de munición de {arma}").format(arma=nombre) if tipo in ("municion", "municion_reserva") else nombre


def _edad_permite(p, q, tipo, ident):
    categoria = "armas" if tipo in ("arma", "municion", "arma_reserva", "municion_reserva") else "objetos" if tipo == "proteccion" else "mochila"
    return not IP.restringido(p, categoria, ident) or C.edad(p) >= 18 and C.edad(p, q) >= 18


def _arma_bolsillo(p, item):
    if (not isinstance(item, dict) or item.get("tipo") != "arma"
            or item.get("id") not in p.armas_d or item["id"] in ("punos", "pies")
            or not _numero(item.get("municion")) or not isinstance(item.get("metadatos"), dict)
            or any(k in item["metadatos"] for k in ("cargador", "reserva", "municion"))):
        return None
    metadatos = copy.deepcopy(item["metadatos"])
    if "robado" in item:
        metadatos["robado"] = bool(item["robado"])
    return metadatos


def inventario(p, q, jugador):
    """Cada fila apunta al objeto/depósito original; no crea cantidades nuevas."""
    b = I.preparar(p, q)
    filas = []
    objetos = p.j.mochila if jugador else b.get("objetos", [])
    if isinstance(objetos, list) and isinstance(b.get("objetos"), list):
        for i, item in enumerate(objetos):
            ident = _ident(item)
            if isinstance(item, dict) and item.get("tipo") == "arma":
                metadatos = _arma_bolsillo(p, item)
                if jugador or metadatos is None or not _edad_permite(p, q, "arma_reserva", ident):
                    continue
                propia = p.j.armas.get(ident)
                tipo = "arma_reserva" if propia is None else None
                if (isinstance(propia, dict) and _numero(propia.get("reserva")) and item["municion"] > 1
                        and {k: v for k, v in propia.items() if k not in ("cargador", "reserva")} == metadatos):
                    tipo = "municion_reserva"
                if tipo:
                    filas.append(dict(tipo=tipo, id=ident, indice=i, valor=copy.deepcopy(item), referencia=item))
                continue
            if isinstance(ident, str) and ident and _edad_permite(p, q, "objeto", ident):
                filas.append(dict(tipo="objeto", id=ident, indice=i, valor=copy.deepcopy(item), referencia=item))
    if jugador:
        for ident, arma in p.j.armas.items():
            if (ident not in p.armas_d or ident in ("punos", "pies") or not isinstance(arma, dict)
                    or not all(_numero(arma.get(k)) for k in ("cargador", "reserva"))
                    or not _edad_permite(p, q, "arma", ident)):
                continue
            if q.arma in (None, "punos", "pies") and b["municion"] == 0:
                filas.append(dict(tipo="arma", id=ident, valor=copy.deepcopy(arma), referencia=arma))
            if ident == q.arma and arma["cargador"] + arma["reserva"] > 0:
                filas.append(dict(tipo="municion", id=ident, valor=copy.deepcopy(arma), referencia=arma))
        for ident in E.EQUIPO:
            n = p.j.objetos.get(ident, 0)
            if _numero(n) and n and not E.estado(q).get(ident) and _edad_permite(p, q, "proteccion", ident):
                filas.append(dict(tipo="proteccion", id=ident, valor=n))
    elif (q.arma in p.j.armas and q.arma in p.armas_d and b["municion"] > 1
          and isinstance(p.j.armas[q.arma], dict) and _numero(p.j.armas[q.arma].get("reserva"))
          and _edad_permite(p, q, "municion", q.arma)):
        # La persona conserva el arma equipada y al menos una unidad propia.
        filas.append(dict(tipo="municion", id=q.arma, valor=b["municion"], referencia=b))
    if not jugador:
        filas.extend(p.sis.herencias_hogares.legados(q))
    return filas


class ConfirmacionRegalo(Menu):
    """La cancelación propia ocurre aunque el guardián general rechace callbacks."""
    def __init__(self, app, sistema, oferta, *args, **kw):
        self.sistema, self.oferta = sistema, oferta
        super().__init__(app, *args, **kw)

    def _vigilar(self):
        if self.sistema._vigente(self.oferta):
            return True
        self.sistema.cancelar_oferta(self.oferta)
        if self.app.pila and self.app.pila[-1] is self:
            self.app.cerrar(self)
        return False

    def tecla(self, ev):
        if self._vigilar():
            super().tecla(ev)

    def actualizar(self, dt):
        if self._vigilar():
            super().actualizar(dt)

    def cerrado(self):
        self.sistema.cancelar_oferta(self.oferta)
        super().cerrado()


@registrar
class RegalosNucleo(Subsistema):
    nombre = "nucleo_regalos"

    def __init__(self, p):
        super().__init__(p)
        self.oferta = None
        self._menu = None
        self.visita = None

    def conectar(self, eventos):
        eventos.escuchar("antes_guardar", self.cancelar)
        eventos.escuchar("antes_cambiar_mapa", self.cancelar)
        eventos.escuchar("espiritu_entrando", self.cancelar)
        eventos.escuchar("espiritu_cambia", self.cancelar)
        eventos.escuchar("nucleo_espiritu_cambia", self._cambio_miembro)

    def _cambio_miembro(self, miembro, **_):
        if self.oferta is not None and self.oferta["miembro"] == miembro:
            self.cancelar()

    def disponible(self, q):
        p = self.p
        return (NE.miembro(p, q) and not PE.activa(p) and not espiritu_estado.observador(p)
                and (self.visita is None or self._visita_valida(q))
                and q in list(N.actores(p)) and not q.muerto and q.salud > 0
                and not C.cuerpo(p, q).get("muerto") and (not N.oculto(p, q) or self._visita_valida(q))
                and not E.incapacitado(p, q) and not getattr(q, "ko", 0)
                and not p.sis.infancia.activa())

    def _visita_valida(self, q):
        return bool(self.visita and self.visita[1] is q and self.p.sis.herencias_hogares.visita(q, self.visita[0]))

    def _contexto(self, q):
        p = self.p
        ficha = NE.ficha(p, q) or {}
        return (p.j, C.cuerpo(p)["id"], q, C.cuerpo(p, q)["id"], p.mundo, PE.firma(p),
                espiritu_estado.en_espiritu(p), NE.espiritual(p, q), ficha.get("generacion_forma", 0), self.visita)

    def cancelar(self, **_):
        o, self.oferta, self._menu = self.oferta, None, None
        if o is not None and o["registro"].get("pendiente", {}).get("id") == o["id"]:
            o["registro"].pop("pendiente", None)

    def cancelar_oferta(self, o):
        if self.oferta is o:
            self.cancelar()

    def _actual(self, q, d, jugador):
        for fila in inventario(self.p, q, jugador):
            if (fila["tipo"], fila["id"], fila.get("indice")) != (d["tipo"], d["id"], d.get("indice")):
                continue
            if fila["valor"] != d["valor"]:
                continue
            if "referencia" in d and fila.get("referencia") is not d["referencia"]:
                continue
            return True
        return False

    def ofrecer(self, q, d, jugador=True):
        self.cancelar()
        if not self.disponible(q) or not self._actual(q, d, jugador):
            self.p.decir(tr("Ese regalo ya no está disponible. Todas las pertenencias siguen con sus dueños."), True)
            return None
        ficha = NE.ficha(self.p, q)
        if not isinstance(ficha.get("regalos"), dict):
            ficha["regalos"] = {}
        registro = ficha["regalos"]
        token = uuid.uuid4().hex
        resumen = {k: copy.deepcopy(v) for k, v in d.items() if k != "referencia"}
        registro["pendiente"] = dict(id=token, jugador=jugador, objeto=resumen,
                                     cuerpo_jugador=C.cuerpo(self.p)["id"], cuerpo_miembro=C.cuerpo(self.p, q)["id"])
        self.oferta = dict(id=token, q=q, miembro=ficha["id"], jugador=jugador, objeto=d, registro=registro,
                           contexto=self._contexto(q))
        return self.oferta

    def solicitar(self, q):
        self.cancelar()
        if not self.disponible(q):
            return None
        candidatos = inventario(self.p, q, False)
        if not candidatos:
            self.p.decir(tr("{nombre} no ofrece ninguna pertenencia ahora. Conserva su equipo personal.").format(nombre=q.nombre), True)
            return None
        return self.ofrecer(q, random.choice(candidatos), False)

    def _vigente(self, o):
        q = o["q"]
        ficha = NE.ficha(self.p, q)
        return (self.oferta is o and self.disponible(q) and self._contexto(q) == o["contexto"]
                and ficha.get("regalos") is o["registro"]
                and o["registro"].get("pendiente", {}).get("id") == o["id"]
                and self._actual(q, o["objeto"], o["jugador"]))

    def aceptar(self, o):
        if self._menu is None or not self.p.app.pila or self.p.app.pila[-1] is not self._menu or not self._vigente(o):
            self.cancelar_oferta(o)
            return False
        p, q, d, jugador = self.p, o["q"], o["objeto"], o["jugador"]
        b = I.preparar(p, q)
        tipo, ident = d["tipo"], d["id"]
        if tipo == "legado":
            if jugador or not p.sis.herencias_hogares.legar(q, d):
                self.cancelar_oferta(o)
                return False
        elif tipo == "objeto":
            origen = p.j.mochila if jugador else b["objetos"]
            destino = b["objetos"] if jugador else p.j.mochila
            destino.append(origen.pop(d["indice"]))
        elif tipo == "arma_reserva":
            arma = b["objetos"].pop(d["indice"])
            p.j.armas[ident] = dict(_arma_bolsillo(p, arma), cargador=0, reserva=arma["municion"])
        elif tipo == "municion_reserva":
            b["objetos"][d["indice"]]["municion"] -= 1
            p.j.armas[ident]["reserva"] += 1
        elif tipo == "arma":
            arma = p.j.armas.pop(ident)
            q.arma = ident
            b["municion"] = arma["cargador"] + arma["reserva"]
            b["arma_metadatos"] = {k: copy.deepcopy(v) for k, v in arma.items() if k not in ("cargador", "reserva")}
            if p.j.arma == ident:
                p.j.arma = "punos"
        elif tipo == "municion":
            arma = p.j.armas[ident]
            if jugador:
                campo = "reserva" if arma["reserva"] else "cargador"
                arma[campo] -= 1
                b["municion"] += 1
            else:
                b["municion"] -= 1
                arma["reserva"] += 1
        elif tipo == "proteccion":
            p.j.objetos[ident] -= 1
            E.estado(q)[ident] = True
        registro = o["registro"]
        registro["entregas"] = I.entero(registro.get("entregas")) + 1
        registro["ultimo"] = copy.deepcopy(registro.pop("pendiente"))
        self.oferta = self._menu = None
        p.decir(tr("Regalo entregado por decisión de su dueño."), True)
        return True

    def _confirmar(self, o):
        if o is None:
            return
        p, q = self.p, o["q"]
        titulo = (tr("¿Entregar {objeto} a {nombre}?") if o["jugador"]
                  else tr("{nombre} ofrece {objeto}. ¿Aceptas el regalo?")).format(objeto=_nombre(p, o["objeto"]), nombre=q.nombre)
        def aceptar():
            if p.app.pila and p.app.pila[-1] is pantalla:
                self.aceptar(o)
                p.app.cerrar(pantalla)
        def rechazar():
            if p.app.pila and p.app.pila[-1] is pantalla:
                self.cancelar_oferta(o)
                p.app.cerrar(pantalla)
        pantalla = ConfirmacionRegalo(p.app, self, o, titulo, [
            Opcion(tr("Aceptar regalo"), aceptar, ayuda=tr("Mueve solamente la pertenencia ofrecida, una vez. No roba ni cambia su procedencia.")),
            Opcion(tr("Rechazar regalo"), rechazar, ayuda=tr("No entrega nada. El objeto sigue con su dueño.")),
        ], al_cerrar=lambda: self.cancelar_oferta(o))
        self._menu = pantalla
        p.app.abrir(pantalla)

    def _elegir(self, q):
        p, contexto = self.p, self._contexto(q)
        def opciones():
            filas = inventario(p, q, True) if self.disponible(q) and self._contexto(q) == contexto else []
            def elegir(d):
                if p.app.pila and p.app.pila[-1] is pantalla and self._contexto(q) == contexto:
                    self._confirmar(self.ofrecer(q, d))
            return [Opcion(_nombre(p, d), lambda d=d: elegir(d),
                           ayuda=tr("Abre una confirmación. No entrega el regalo todavía.")) for d in filas] or [
                Opcion(tr("No tienes un regalo compatible disponible."),
                       ayuda=tr("Se conservan los límites de edad. Un miembro no sustituye su arma ni su protección equipada al recibir regalos."))]
        pantalla = Menu(p.app, tr("Elegir un regalo propio"), opciones)
        p.app.abrir(pantalla)

    def menu(self, q, hogar=None):
        self.cancelar()
        self.visita = (hogar, q) if hogar is not None else None
        if not self.disponible(q):
            self.p.decir(tr("Los regalos requieren un miembro presente y su cuerpo disponible."), True)
            return False
        p, contexto = self.p, self._contexto(q)
        def valido():
            return p.app.pila and p.app.pila[-1] is pantalla and self.disponible(q) and self._contexto(q) == contexto
        def ofrecer():
            if valido():
                self._elegir(q)
        def pedir():
            if valido():
                self._confirmar(self.solicitar(q))
        pantalla = Menu(p.app, tr("Regalos voluntarios con {nombre}").format(nombre=q.nombre), [
            Opcion(tr("Ofrecer un regalo propio"), ofrecer, ayuda=tr("Elige una pertenencia real y confirma su entrega. Nunca reemplaza ni borra equipo ajeno.")),
            Opcion(tr("Preguntar si quiere hacerte un regalo"), pedir,
                   ayuda=tr("El miembro elige un objeto de su bolsillo, munición sobrante o su parte de una vivienda. Tú puedes aceptar o rechazar; conserva su arma y protección. Una vivienda compartida solo pasa a ti cuando todos sus titulares han fallecido o cedido su parte. No obliga a nadie a mudarse.")),
        ])
        p.app.abrir(pantalla)
        return True
