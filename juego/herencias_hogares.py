"""Títulos familiares reales y legados consentidos, separados de la residencia."""
from . import acceso_vehiculo
import copy
import math
import uuid

from . import ciclo_vida as C, nucleo_estado as NE, mudanza, familia_origen as FO
from .i18n import tr
from .subsistemas import Subsistema, registrar


def _vivo(r):
    c = r.get("cuerpo", {})
    return not any(r.get(k) or c.get(k) for k in ("muerto", "desaparecido", "pendiente"))


@registrar
class HerenciasHogares(Subsistema):
    nombre = "herencias_hogares"

    def __init__(self, p):
        super().__init__(p)
        self._ocupado = False

    def conectar(self, eventos):
        for evento in ("antes_guardar", "mapa_cargado", "dia_nuevo"):
            eventos.escuchar(evento, self.preparar)
        eventos.escuchar("tiempo", self.preparar)

    def estado(self):
        e = self.j.comunidad.herencias_hogares
        if not isinstance(e, dict):
            return None
        if "titulos" not in e:
            e["titulos"] = {}
        return e if isinstance(e["titulos"], dict) else None

    def registros(self):
        e = getattr(self.j, "ciclo_vida", {}) or {}
        for grupo in ("familia", "sociales"):
            for ident, r in e.get(grupo, {}).items():
                if isinstance(r, dict) and r.get("id") == ident and isinstance(r.get("cuerpo"), dict):
                    yield grupo, ident, r

    def familiar(self, grupo, ident, r):
        if grupo == "familia":
            return not r.get("jugador") and not FO.sin_parentesco(self.p, r)
        pid = ident.removeprefix("social:")
        if self.j.relaciones.get(pid, {}).get("compromiso") == "casados":
            return True
        return not FO.sin_parentesco(self.p, r) and any(
            ident in f.get("padres", ()) and not FO.sin_parentesco(self.p, f)
            for g, _, f in self.registros() if g == "familia")

    def _registro(self, d):
        if not isinstance(d, dict) or d.get("grupo") not in ("familia", "sociales") or not all(isinstance(d.get(k), str) for k in ("persona", "cuerpo")):
            return None
        e = getattr(self.j, "ciclo_vida", {}) or {}
        r = e.get(d["grupo"], {}).get(d["persona"])
        if not isinstance(r, dict) or r.get("id") != d["persona"]:
            return None
        c = r.get("cuerpo", {})
        if c.get("id") == d["cuerpo"]:
            return r
        miembro = NE.ficha(self.p, r)
        anterior = NE.historica(self.p, d["cuerpo"])
        return r if miembro and miembro is anterior else None

    def _declaraciones(self):
        """Solo declaraciones de propiedad, nunca el lugar donde se aloja alguien."""
        fichas = {d.get("id"): d for d in self.p.datos.get("infancia_familia", []) if isinstance(d, dict)}
        for grupo, _, r in list(self.registros()):
            if grupo != "familia" or r.get("origen") != "infancia" or r.get("titulos_iniciales_asignados"):
                continue
            d = fichas.get(r.get("parentesco"), {})
            ids = d.get("propiedades_iniciales", [])
            if not isinstance(ids, list) or not all(isinstance(k, str) for k in ids):
                continue
            if not isinstance(r.get("propiedades", []), list):
                continue
            r.setdefault("propiedades", [])
            for lid in ids:
                l = self.p.lugares.get(lid)
                if l is not None and l.tipo == "casa" and lid not in r["propiedades"]:
                    r["propiedades"].append(lid)
            r["titulos_iniciales_asignados"] = True

    def _anotar(self, grupo, ident, r, l, dinamico=None):
        e = self.estado()
        if e is None or l is None or l.tipo not in ("casa", mudanza.TIPO):
            return
        c = r["cuerpo"]
        if not isinstance(c.get("id"), str) or not c["id"] or C.canonico(self.p, c) is not c:
            return
        fila = e["titulos"].get(l.id)
        if fila is None:
            # Una propiedad que ya pertenece al jugador no se confisca a favor de otro.
            if l.id in self.j.propiedades:
                return
            fila = {"id": uuid.uuid4().hex, "lugar": l.id, "mapa": l.mapa, "duenos": {}, "entregado": False}
            e["titulos"][l.id] = fila
        if not isinstance(fila, dict) or fila.get("lugar") != l.id or fila.get("entregado"):
            return
        duenos = fila.get("duenos")
        if not isinstance(duenos, dict):
            return
        clave = grupo + ":" + ident
        if clave not in duenos:
            duenos[clave] = {"grupo": grupo, "persona": ident, "cuerpo": c["id"], "resuelto": None}
        if dinamico is not None and "dinamico" not in fila:
            fila["dinamico"] = copy.deepcopy(dinamico)

    def _conyuges(self):
        p = self.p
        for pid, relacion in list(self.j.relaciones.items()):
            if relacion.get("compromiso") != "casados":
                continue
            pers = next((d for d in p.dato_adulto("personas") if d.get("id") == pid), None)
            if pers is None or not mudanza.vivienda_de(pers)["propia"]:
                continue
            r = C.social(p, pid)
            if r is None or r.get("titulo_conyugal_asignado"):
                continue
            l = p.mud_casa_de(pid) or mudanza.crear_lugar(p, pers, p.mapas)
            if l is None:
                continue
            r.setdefault("propiedades", [])
            if not isinstance(r["propiedades"], list):
                continue
            if l.id not in r["propiedades"]:
                r["propiedades"].append(l.id)
            dl = dict(copy.deepcopy(l.d), xy=[l.x, l.y])
            dl.pop("bloque", None)
            self._anotar("sociales", r["id"], r, l,
                         {"persona": copy.deepcopy(pers), "lugar": dl, "mapa": l.mapa})
            r["titulo_conyugal_asignado"] = True

    def preparar(self, **_):
        if self._ocupado or not NE.local(self.p) or self.estado() is None:
            return
        self._ocupado = True
        try:
            self._declaraciones()
            self._conyuges()
            for grupo, ident, r in list(self.registros()):
                if not self.familiar(grupo, ident, r) or not isinstance(r.get("propiedades"), list):
                    continue
                for lid in r["propiedades"]:
                    if isinstance(lid, str):
                        self._anotar(grupo, ident, r, self.p.lugares.get(lid))
            for fila in list(self.estado()["titulos"].values()):
                if not isinstance(fila, dict) or fila.get("entregado") or not isinstance(fila.get("duenos"), dict):
                    continue
                for d in fila["duenos"].values():
                    r = self._registro(d)
                    if r is None or not self.familiar(d["grupo"], d["persona"], r) or not self.p.cfg["heredar_viviendas_familia"] or d.get("resuelto") or NE.estate(self.p, d["cuerpo"]) or NE.estate(self.p, r):
                        continue
                    c = r["cuerpo"]
                    if (c.get("id") == d["cuerpo"] and C.canonico(self.p, c) is c
                            and c.get("muerto") is True and not any(r.get(k) or c.get(k) for k in ("desaparecido", "pendiente"))):
                        d["resuelto"] = {"motivo": "fallecimiento", "cuerpo": c["id"]}
                self._entregar(fila)
        finally:
            self._ocupado = False

    def fallecimiento(self, c):
        """La entrada nativa rechaza copias o cadáveres de otro cuerpo."""
        if not NE.local(self.p) or not isinstance(c, dict) or not c.get("muerto") or C.canonico(self.p, c) is not c:
            return False
        if not any(r["cuerpo"] is c for _, _, r in self.registros()) or NE.estate(self.p, c):
            return False
        self.preparar()
        return True

    def _entregar(self, fila):
        duenos = fila.get("duenos", {})
        if fila.get("entregado") or not duenos or not all(isinstance(d, dict) and d.get("resuelto") for d in duenos.values()):
            return False
        if any(self._registro(d) is None for d in duenos.values()):
            return False
        lid = fila["lugar"]
        fila["entregado"] = {"recibo": uuid.uuid4().hex, "beneficiario": C.cuerpo(self.p)["id"], "dia": self.p.dia}
        for d in duenos.values():
            r = self._registro(d)
            r["propiedades"][:] = [k for k in r.get("propiedades", []) if k != lid]
        if lid not in self.j.propiedades:
            self.j.propiedades.append(lid)
        self.p.mud_colocar()
        l = self.p.lugares.get(lid)
        self.p.son("llaves_pareja", cat="interfaz")
        self.p.decir(tr("Recibes la propiedad de {casa}. Se conservan sus residentes, mejoras y contratos.").format(casa=l.nombre if l else lid), True)
        return True

    def parejas_conservadas(self, quiere):
        """Incluye la misma puerta heredada aunque ya no sea la pareja actual."""
        e = self.estado()
        if not e:
            return
        for f in e["titulos"].values():
            if not isinstance(f, dict) or not f.get("entregado"):
                continue
            d = f.get("dinamico", {})
            pers = d.get("persona")
            if (isinstance(pers, dict) and isinstance(pers.get("id"), str)
                    and f.get("lugar") == mudanza.PREFIJO + pers["id"] and d.get("mapa") in self.p.mapas):
                quiere.setdefault(pers["id"], copy.deepcopy(pers))
                l = self.p.lugares.get(f["lugar"])
                if l is not None:
                    self.ajustar_lugar(l)

    def ajustar_lugar(self, l):
        e = self.estado()
        fila = e["titulos"].get(l.id) if e else None
        d = fila.get("dinamico", {}) if isinstance(fila, dict) and fila.get("entregado") else {}
        dl = d.get("lugar")
        if not isinstance(dl, dict) or dl.get("id") != l.id or d.get("mapa") != l.mapa:
            return
        l.d = dict(copy.deepcopy(dl), tipo="casa")
        l.tipo, l.x, l.y = "casa", float(dl["xy"][0]), float(dl["xy"][1])
        l.desc = tr("Vivienda transmitida por su titular. Conserva la misma puerta y sus pertenencias.")

    def visita(self, q, l):
        """La visita familiar nativa habla con ese residente, no con otro oculto."""
        f = getattr(self.p, "_familia_actores", {}).get(q)
        return (NE.miembro(self.p, q) and isinstance(f, dict) and _vivo(f)
                and f.get("cuerpo") is getattr(q, "ciclo_vida", None)
                and self.p.lugares.get(l.id) is l and l.tipo == "casa"
                and f.get("lugar") == l.id and not f.get("traslado")
                and q.necesidades_lugar == l.id and q.necesidades_mapa == l.mapa
                and self.p.mundo.id == l.mapa and (self.j.veh is None or self.p.truco_en_vehiculo_al_sitio())
                and math.dist(self.p.pos(), (l.x, l.y)) <= acceso_vehiculo.radio(self.p, l, 16 if self.j.veh else 7))

    def ajena(self, lid):
        """Una compraventa no sustituye el consentimiento de los titulares."""
        l = self.p.lugares.get(lid)
        e = self.estado()
        if l is not None and l.tipo not in ("casa", mudanza.TIPO) and e and lid not in e["titulos"]:
            return False
        self.preparar()
        f = e["titulos"].get(lid) if e else None
        return bool(isinstance(f, dict) and f.get("duenos") and not f.get("entregado"))

    def oferta(self, l):
        """Solo el título inscrito. Un residente o una ausencia no autorizan una venta."""
        self.preparar()
        e = self.estado()
        fila = e["titulos"].get(l.id) if e else None
        if (not NE.local(self.p) or self.p.lugares.get(l.id) is not l or l.id in self.j.propiedades
                or not isinstance(fila, dict) or fila.get("entregado") or not fila.get("duenos")
                or fila.get("mapa") != l.mapa):
            return None
        firmas = []
        for clave, d in sorted(fila["duenos"].items()):
            r = self._registro(d)
            if not r or l.id not in r.get("propiedades", ()):
                return None
            if d.get("resuelto"):
                continue
            c = r["cuerpo"]
            if (NE.estate(self.p, r) or NE.estate(self.p, d["cuerpo"]) or C.canonico(self.p, c) is not c
                    or c.get("id") != d["cuerpo"] or (not _vivo(r) and c.get("muerto") is not True)
                    or any(r.get(k) or c.get(k) for k in ("desaparecido", "pendiente"))):
                return None
            firmas.append((clave, c["id"], bool(c.get("muerto"))))
        return (fila["id"], tuple(firmas)) if firmas else None

    def adquirir(self, l, oferta, precio):
        """La oferta caduca al cambiar de titulares o si la herencia se resuelve antes de pagar."""
        if not oferta or self.oferta(l) != oferta or precio <= 0:
            return False
        fila = self.estado()["titulos"][l.id]
        if not self.p.pagar_sin_fiar(precio):
            return False
        cuota, resto = divmod(precio, len(oferta[1]))
        for i, (clave, cuerpo, fallecido) in enumerate(oferta[1]):
            d = fila["duenos"][clave]
            importe = cuota + int(i < resto)
            d["resuelto"] = {"motivo": "compraventa", "cuerpo": cuerpo, "importe": importe}
            if fallecido:
                continue  # La sucesión vende. No se crea efectivo sobre un cadáver.
            registro = self._registro(d)
            q = next((actor for actor, f in getattr(self.p, "_familia_actores", {}).items()
                      if f is registro and getattr(actor, "ciclo_vida", None) is registro["cuerpo"]), None)
            fisico = registro.setdefault("fisico", {})
            bolsillo = getattr(q, "tr_bolsillo", None) if q is not None else None
            bolsillo = bolsillo if isinstance(bolsillo, dict) else fisico.get("tr_bolsillo")
            if not isinstance(bolsillo, dict):
                bolsillo = {"dinero": fisico.get("dinero", 0), "objetos": [], "municion": 0}
            bolsillo["dinero"] = int(bolsillo.get("dinero", 0)) + importe
            fisico.update(dinero=bolsillo["dinero"], tr_bolsillo=bolsillo)
            if q is not None:
                q.dinero, q.tr_bolsillo = bolsillo["dinero"], bolsillo
        return self._entregar(fila)

    def legados(self, q):
        """El miembro ofrece su interés real, no la parte de sus cotitulares."""
        self.preparar()
        miembro = NE.ficha(self.p, q)
        if miembro is None or C.edad(self.p, q) < 18:
            return []
        e, out = self.estado(), []
        for lid, f in e["titulos"].items() if e else ():
            if not isinstance(f, dict) or f.get("entregado") or not isinstance(f.get("duenos"), dict):
                continue
            propias = [k for k, d in f["duenos"].items() if isinstance(d, dict) and not d.get("resuelto")
                       and (NE.ficha(self.p, d["cuerpo"]) or NE.historica(self.p, d["cuerpo"])) is miembro]
            if len(propias) == 1:
                out.append({"tipo": "legado", "id": lid, "valor": copy.deepcopy(f), "referencia": f, "dueno": propias[0]})
        return out

    def legar(self, q, oferta):
        actual = next((d for d in self.legados(q) if d["id"] == oferta["id"] and d["dueno"] == oferta.get("dueno")
                       and d["referencia"] is oferta.get("referencia") and d["valor"] == oferta.get("valor")), None)
        if actual is None:
            return False
        fila = actual["referencia"]
        fila["duenos"][actual["dueno"]]["resuelto"] = {
            "motivo": "legado_voluntario", "cuerpo": NE.identidad(self.p, q), "recibo": uuid.uuid4().hex}
        self._entregar(fila)
        return True
