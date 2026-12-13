"""Producción abstracta de sustancias: talleres finitos y un boticario real."""
import copy
import math
import uuid

from . import ciclo_vida as C, empresa_temporal as ET, espiritu_estado as E
from . import necesidades_npc as N, familia_cuidados as F
from .entidades import Persona
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar
from .produccion_catalogo import numero, recetas, epoca


@registrar
class ProduccionSustancias(Subsistema):
    nombre = "produccion_sustancias"

    def __init__(self, p):
        super().__init__(p)
        self.actores = {}

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self.tiempo)
        eventos.escuchar("antes_guardar", self.guardar)
        eventos.escuchar("mapa_cargado", self.mapa)

    def activo(self):
        return (E.local(self.p) and self.p.modo_adulto()
                and self.p.cfg["produccion_sustancias_historicas"])

    def estado(self):
        e = self.j.comunidad.produccion_sustancias
        if e == {}:
            e.update(v=1, talleres={})
        if not isinstance(e, dict) or e.get("v") != 1 or not isinstance(e.get("talleres"), dict):
            return None
        return e

    def taller(self, r, crear=False):
        e = self.estado()
        if e is None:
            return None
        clave = str(r.get("epoca")) + ":" + str(r.get("lugar")) + ":" + r["sustancia"]
        t = e["talleres"].get(clave)
        if t is None and crear:
            t = e["talleres"][clave] = {
                "id": clave, "caja": int(numero(r, "caja_inicial")),
                "material": int(numero(r, "material_inicial")), "stock": 0,
                "producciones": 0, "gastado": 0, "ventas": 0, "minutos": 0.,
                "habilitado": True, "cuerpo": C.nuevo_cuerpo(self.p, max(18, numero(r, "edad", 40)),
                    "boticario:" + uuid.uuid4().hex),
                "salud": 100., "nombre": r.get("nombre", ""), "fisico": {},
            }
        if (not isinstance(t, dict) or t.get("id") != clave
                or not isinstance(t.get("cuerpo"), dict) or not t["cuerpo"].get("id")
                or type(t.get("habilitado")) is not bool
                or any(type(t.get(k)) is not int or t[k] < 0 for k in
                       ("caja", "material", "stock", "producciones", "gastado", "ventas"))
                or any(numero(t, k, -1) < 0 for k in ("minutos", "salud"))
                or not isinstance(t.get("fisico"), dict)):
            return None
        return t

    def lugar(self, r):
        l = self.p.lugares.get(r.get("lugar"))
        return l if l is not None and l.mapa == self.p.mundo.id and epoca(self.p) == str(r.get("epoca")) else None

    def trabajador(self, r, crear=False):
        p, l = self.p, self.lugar(r)
        if not self.activo() or l is None:
            return None
        t = self.taller(r, crear)
        if t is None or t["salud"] <= 0 or t["cuerpo"].get("muerto") or t["cuerpo"].get("desaparecido"):
            return None
        q = self.actores.get(t["id"])
        if q is not None and getattr(q, "ciclo_vida", {}).get("id") != t["cuerpo"]["id"]:
            self.actores.pop(t["id"], None)
            if q in p.personas:
                p.personas.remove(q)
            q = None
        if q is not None and (q.muerto or q.salud <= 0):
            t["cuerpo"]["muerto"], t["salud"] = True, 0.
            return None
        if q is not None and q in p.personas:
            return q
        q = next((q for q in p.personas
                  if getattr(q, "ciclo_vida", {}).get("id") == t["cuerpo"]["id"]), None)
        if q is None and crear:
            q = Persona("civil", l.x, l.y, t["nombre"])
            q.ficha = {"nombre": t["nombre"], "edad": max(18, numero(r, "edad", 40)), "genero": "h", "empleo": l.id}
            q.ciclo_vida = copy.deepcopy(t["cuerpo"])
            q.salud, q.salud_max, q.estado, q.tag = t["salud"], 100., "quieto", "produccion_sustancias"
            q.tr_bolsillo = {"dinero": int(numero(r, "bolsillo_inicial"))}
            N.cargar_persona(q, t["fisico"])
            p.personas.append(q)
        if q is not None:
            self.actores[t["id"]] = q
        return q

    def es_trabajador(self, q):
        if getattr(q, "tag", None) != "produccion_sustancias" or q not in self.p.personas:
            return False
        for r in recetas(self.p):
            t = self.taller(r)
            if (t is not None and self.actores.get(t["id"]) is q
                    and getattr(q, "ciclo_vida", {}).get("id") == t["cuerpo"]["id"]):
                return True
        return False

    def guardar(self):
        if not E.local(self.p):
            return
        for r in recetas(self.p):
            t = self.taller(r)
            q = self.actores.get(t["id"]) if t else None
            if q is not None and getattr(q, "ciclo_vida", {}).get("id") == t["cuerpo"]["id"]:
                t.update(cuerpo=copy.deepcopy(C.cuerpo(self.p, q)),
                         salud=max(0., float(q.salud)), fisico=N.guardar_persona(q))
                if q.muerto or q.salud <= 0:
                    t["cuerpo"]["muerto"] = True

    def mapa(self):
        self.guardar()
        self.actores.clear()
        if self.activo():
            for r in recetas(self.p):
                self.trabajador(r, crear=self.lugar(r) is not None)

    def tiempo(self, minutos, dt=0.0):
        p = self.p
        if (not self.activo() or not p.cfg["vida_realista"] or isinstance(minutos, bool)
                or not isinstance(minutos, (int, float)) or not math.isfinite(minutos) or minutos <= 0):
            return
        for r in recetas(p):
            l = self.lugar(r)
            q = self.trabajador(r, crear=l is not None)
            t = self.taller(r)
            plazo = numero(r, "minutos")
            if (l is None or q is None or t is None or not t["habilitado"] or plazo <= 0
                    or not N._abierto(p, l) or not N.disponible_para_servicio(p, q)
                    or q.hostil or q.dist(l.x, l.y) > 3 or C.edad(p, q) < 18):
                continue
            material, coste, unidades = (int(numero(r, k)) for k in ("material", "coste", "unidades"))
            if material <= 0 or unidades <= 0 or t["material"] < material or t["caja"] < coste:
                continue
            capacidad = t["material"] // material
            if coste:
                capacidad = min(capacidad, t["caja"] // coste)
            t["minutos"] = min(plazo * capacidad, t["minutos"] + minutos)
            lotes = min(capacidad, int((t["minutos"] + 1e-7) // plazo))
            if lotes:
                recibo = ET.preparar(p, "sustancia", r["sustancia"], actor=q, lugar=l,
                    evento=t["id"] + ":" + str(t["producciones"] + 1), motivo="produccion")
                if recibo is None:
                    continue
                t["material"] -= material * lotes
                t["caja"] -= coste * lotes
                t["gastado"] += coste * lotes
                t["stock"] += unidades * lotes
                t["producciones"] += lotes
                t["minutos"] = max(0., t["minutos"] - plazo * lotes)
                ET.confirmar(p, recibo, cantidad=unidades * lotes)
            self.guardar()

    def opciones_lugar(self, l):
        r = next((r for r in recetas(self.p) if r.get("lugar") == l.id), None)
        if not self.activo() or r is None or self.lugar(r) is not l:
            return []
        return [Opcion(tr("Taller del boticario"), lambda: self.menu(l, r),
            ayuda=tr("Consulta sus materiales, caja y existencias. El boticario necesita tiempo real del mundo, recursos y estar disponible para terminar cada lote."))]

    def menu(self, l, r):
        p, j, c = self.p, self.j, C.cuerpo(self.p)
        menu = None
        def vigente():
            return (self.activo() and p.j is j and C.cuerpo(p) is c and E.puede_actuar(p)
                    and p.app.pila and p.app.pila[-1] is menu and F._aqui(p, l)
                    and self.lugar(r) is l and C.edad(p) >= 18)
        def comprar():
            if not vigente():
                return
            t, s = self.taller(r, True), p.sustancia(r["sustancia"])
            if t is None or s is None or t["stock"] <= 0 or p.hueco_mercancia(1) < 1:
                return
            precio = max(1, int(s.get("precio", 1)))
            if not p.pagar(precio) or not vigente():
                return
            t["stock"] -= 1
            t["caja"] += precio
            t["ventas"] += precio
            j.sustancias[s["id"]] = j.sustancias.get(s["id"], 0) + 1
            p.son("trato", cat="interfaz")
            menu.refrescar(True)
        def material():
            if not vigente():
                return
            t = self.taller(r, True)
            if t is None or not p.pagar(int(numero(r, "precio_material"))) or not vigente():
                return
            t["material"] += 1
            menu.refrescar(True)
        def alternar():
            if vigente():
                t = self.taller(r, True)
                if t is not None:
                    t["habilitado"] = not t["habilitado"]
                    menu.refrescar(True)
        def filas():
            t = self.taller(r, True)
            if t is None:
                return [Opcion(tr("Los datos de este taller no son válidos."),
                    ayuda=tr("No se reinician sus fondos ni se conceden existencias nuevas."))]
            s = p.sustancia(r["sustancia"])
            return [
                Opcion(tr("Materiales: {material}. Existencias: {stock}. Caja: {caja} euros.").format(**t),
                    ayuda=tr("Son recursos finitos del taller, compartidos por las épocas y conservados al guardar.")),
                Opcion(tr("Comprar una unidad de {nombre}: {precio} euros").format(
                    nombre=s["nombre"] if s else r["sustancia"], precio=s.get("precio", 0) if s else 0), comprar,
                    ayuda=tr("Solo se compra si queda una unidad terminada, tienes espacio y puedes pagar. Comprar no consume la sustancia.")),
                Opcion(tr("Aportar material genérico al taller: {precio} euros").format(precio=int(numero(r, "precio_material"))),
                    material, ayuda=tr("Pagas una unidad de material abstracto. No es una receta ni describe ingredientes reales.")),
                Opcion(tr("Producción del taller: {estado}").format(estado=tr("sí") if t["habilitado"] else tr("no")),
                    alternar, ayuda=tr("Detiene o reanuda los futuros lotes. Las existencias y los descubrimientos terminados se conservan.")),
            ]
        menu = Menu(p.app, tr("Taller del boticario"), filas)
        p.app.abrir(menu)
        return menu
