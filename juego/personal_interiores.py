"""Dependientes y vecinos de los interiores, sin duplicar sus cuerpos ni sus empleos."""
import copy
import math

from . import necesidades_npc as N, ciclo_vida as C, inventario_npc as I
from . import nucleo_espiritu as NS, nucleo_estado as NE, personal_retiro
from . import charla, edificios, familia_origen, rehabilitacion, mesa_sedes
from .entidades import Persona
from .i18n import tr

TAG = "interior_tienda"

# Las viviendas con anfitrión de la historia y los recintos sin actividad
# conservan su propio reparto. Una traducción nunca decide quién vive allí.
_RESERVADOS = frozenset({
    "mf_prision", "guarida", "almacen_contrabando", "mf_tunel", "ff_embotelladora", "it_cueva",
    "casa_abuela", "nc_cuarto_ugarte", "pb1929_casa_familiar", "pb1929_casa_soler",
    "rv_fundicion", "rv_mina", "rv_polvorin", "pa_bocamina",
})


def clave(l):
    return l.mapa + "::" + l.id


def _reservado(p, l):
    if l.id in _RESERVADOS or l.tipo in ("prision", "sede_banda", "base_rival"):
        return True
    if rehabilitacion.ficha(l) and not rehabilitacion.restaurado(p, l):
        return True
    if not edificios.es_vivienda(l):
        return False
    return (l.tipo != "casa" or l.id in p.j.propiedades or p.j.convive_casa == l.id
            or familia_origen.es_hogar(p, l) or p.sis.casa_hijos.ocupada(l)
            or p.vp_dueno_casa(l) or p.sis.herencias_hogares.ajena(l.id))


class Personal:
    def __init__(self, sistema):
        self.sistema = sistema
        self.p = sistema.p
        self.actores = {}

    @property
    def datos(self):
        d = self.p.j.comunidad.interiores
        if not isinstance(d.get("personal"), dict):
            d["personal"] = {}
        return d["personal"]

    def nativos(self, l):
        return [q for q in N.actores(self.p) if getattr(q, "necesidades_lugar", None) == l.id and getattr(q, "necesidades_mapa", None) == l.mapa
                and (getattr(q, "_sucesion_jefe", None) or getattr(q, "_sucesion_empleado", None))]

    def habitante(self, l, q):
        registro = self.p.j.comunidad.interiores.get("habituales")
        ids = registro.get(clave(l)) if isinstance(registro, dict) else None
        ident = NE.identidad(self.p, q)
        return bool(ident and isinstance(ids, list) and ident in ids and N.dentro(self.p, q) is l)

    def _vecino(self, l, pista):
        p = self.p
        q = Persona("civil", l.x, l.y)
        f = charla.ficha(q)
        if pista:
            f["oficio"] = tr("Piloto de lancha") if p.mundo.tipo == "mar" else tr("Piloto de carreras")
        q.nombre, q.estado = f["nombre"], "quieto"
        q.necesidades_lugar, q.necesidades_mapa = l.id, l.mapa
        N._preparar(p, q)
        c = C.cuerpo(p, q)
        c["vecino_recordado"] = True
        I.preparar(p, q)
        p.personas.append(q)
        return q

    def habitar(self, s):
        """Una sola alta por dirección. La población guarda el cuerpo, la sala solo sus identificadores."""
        p, l = self.p, s.l
        if (not s.plano or not s.plano.datos.get("fachada") or getattr(s, "a_bordo", False)
                or not N.local(p) or p.mundo.id != l.mapa or p.mundo.lugares.get(l.id) is not l):
            return
        registro = p.j.comunidad.interiores.setdefault("habituales", {})
        if not isinstance(registro, dict):
            return
        k = clave(l)
        if k in registro:
            # El viaje rápido puede llevarnos a la puerta antes del siguiente repaso de la calle.
            N.restaurar(p, cercanos=True)
        if _reservado(p, l):
            # Al comprar una vivienda se marcha la visita. No se borra al vecino ni su relación.
            for q in N.actores(p):
                if self.habitante(l, q) and not q.tag and not q.necesidades_npc.get("fase"):
                    N.interrumpir(p, q)
            return
        if k not in registro:
            if any(N.dentro(p, q) is l for q in p.personas):
                return
            pista = s.plano.datos.get("pista")
            vecinos = [self._vecino(l, pista) for _ in range(2 if pista else 1)]
            registro[k] = [q.ciclo_vida["id"] for q in vecinos]
            mesa_sedes.primera_visita(p, l, "habituales", vecinos)
        ids = registro[k]
        if isinstance(ids, list):
            for ident, puesto in zip(ids, s.plano.datos["clientes"]):
                if isinstance(ident, str):
                    s._posiciones_guardadas.setdefault(ident, (puesto["x"], puesto["y"]))

    def despedir(self, s, *, guardado=None):
        """Un seguidor sale contigo por la misma puerta. Entrar en el núcleo por sí solo no lo traslada."""
        if not getattr(s, "plano", None) or not s.plano.datos.get("fachada"):
            return
        salen = [q for q in s.gente if q in self.p.personas and N.humano(q) and self.habitante(s.l, q)
                 and (q.estado == "sigue" or getattr(q, "de_banda", False))]
        if guardado is None:
            for q in salen:
                N.interrumpir(self.p, q)
        elif salen:
            # La partida se reanuda en la calle. Solo cambia la copia de quienes saldrán contigo.
            ids = {NE.identidad(self.p, q) for q in salen}
            for fila in (*guardado["mapas"][s.l.mapa], *guardado["miembros"].values()):
                cuerpo = fila.get("cuerpo") if isinstance(fila, dict) else None
                if isinstance(cuerpo, dict) and NE.identidad(self.p, cuerpo.get("ciclo_vida")) in ids:
                    cuerpo.update(necesidades_npc={}, necesidades_lugar=None, necesidades_mapa=None)

    def _guardar(self, l, q):
        r = self.datos.setdefault(clave(l), {})
        r.update({k: copy.deepcopy(getattr(q, k)) for k in N._BASE if hasattr(q, k)})
        x, y = N.posicion_guardada(self.p, q)
        r.update(mapa=l.mapa, lugar=l.id, rol="cajero", origen=TAG, x=x, y=y,
                 muerto=bool(q.muerto), cuerpo=N.guardar_persona(q),
                 ficha=copy.deepcopy(getattr(q, "ficha", None)))
        return r

    def _recuperar(self, l, r):
        p = self.p
        if (r.get("origen") != TAG or r.get("rol") != "cajero" or r.get("mapa") != l.mapa or r.get("lugar") != l.id
                or not isinstance(r.get("cuerpo"), dict)
                or not isinstance(r["cuerpo"].get("ciclo_vida"), dict)
                or not isinstance(r["cuerpo"]["ciclo_vida"].get("id"), str)
                or not all(isinstance(r.get(k), (int, float)) and math.isfinite(r[k]) for k in ("x", "y", "salud"))):
            return None
        if not NS.instantanea(p, r):
            return None
        cuerpo = r.get("cuerpo", {}).get("ciclo_vida", {})
        ident = cuerpo.get("id")
        existentes = [a for a in p.personas if getattr(a, "ciclo_vida", {}).get("id") == ident]
        if len(existentes) > 1:
            return None
        if existentes:
            q = existentes[0]
            if q.tag != TAG and q not in self.nativos(l):
                return None
        elif r.get("muerto") or r.get("salud", 0) <= 0 or cuerpo.get("muerto"):
            return None
        else:
            q = Persona(r.get("tipo", "civil"), r["x"], r["y"], r["nombre"])
            for campo in N._BASE:
                if campo in r:
                    setattr(q, campo, copy.deepcopy(r[campo]))
            N.cargar_persona(q, r.get("cuerpo"))
            q.ficha = copy.deepcopy(r.get("ficha"))
            C.cuerpo(p, q)
            p.personas.append(q)

        return q

    def preparar(self, l, plano):
        p = self.p
        if not N.local(p) or p.mundo.id != l.mapa:
            return None
        k = clave(l)
        nativos = self.nativos(l)
        if nativos:
            q = self.actores.pop(k, None)
            r = self.datos.get(k)
            if q is None and isinstance(r, dict) and r.get("rol") == "cajero":
                q = self._recuperar(l, r)
            if q is not None and not q.muerto and q not in nativos:
                # La persona sigue existiendo y sale por su puerta; no se convierte
                # en otro empleado ni pierde su bolsillo al terminar la asignación.
                q.tag = None
                if isinstance(getattr(q, "ficha", None), dict):
                    q.ficha.pop("empleo", None)
                q.necesidades_npc = {"fase": "salir", "mapa": l.mapa,
                                     "retorno": {"xy": [l.x, l.y], "bloque": q.bloque, "u": q.u, "estado": "paseo"}}
                self.datos[k] = {"mapa": l.mapa, "lugar": l.id, "rol": "cedido", "origen": TAG,
                                  "cuerpo_id": C.cuerpo(p, q)["id"]}
            elif q in nativos:
                self.datos[k] = {"mapa": l.mapa, "lugar": l.id, "rol": "cedido", "origen": TAG,
                                  "cuerpo_id": C.cuerpo(p, q)["id"]}
            return nativos[0]
        r = self.datos.get(k)
        if isinstance(r, dict) and r.get("rol") == "cedido":
            return None
        q = self.actores.get(k)
        if q is not None:
            if q.tag != TAG:
                return None
            self._guardar(l, q)
            return q if q in p.personas and not q.muerto and not NE.espiritual(p, q) else None
        if isinstance(r, dict):
            q = self._recuperar(l, r)
            if q is None:
                return None
        else:
            q = Persona("civil", l.x, l.y, tr(plano.datos["personal"]))
            q.estado, q.arma, q.tag = "quieto", None, TAG
            q.ficha = {"empleo": l.id}
            N._preparar(p, q)
            C.cuerpo(p, q)
            I.preparar(p, q)
            p.personas.append(q)
        q.tag = TAG
        q.necesidades_lugar, q.necesidades_mapa = l.id, l.mapa
        self.actores[k] = q
        if r is None:
            mesa_sedes.primera_visita(p, l, "caja", [q])
        self._guardar(l, q)
        return q if not q.muerto and not NE.espiritual(p, q) else None

    def retirar(self, l):
        return personal_retiro.retirar(self, l)

    def guardar(self):
        for k, q in list(self.actores.items()):
            r = self.datos.get(k, {})
            l = self.p.lugares.get(r.get("lugar"))
            if l is not None and r.get("origen") == TAG and q.tag == TAG:
                self._guardar(l, q)

    def salir_mapa(self):
        self.guardar()
        for q in self.actores.values():
            if q.tag == TAG and q in self.p.personas:
                self.p.personas.remove(q)
        self.actores.clear()
