"""Cuidados de mayores y actividades públicas aplicados al jugador actual."""
import math

from . import ciclo_vida as C, equipo_especial as E, familia_cuidados as F, encuentros
from .estado_infancia import activa as infancia_activa
from .subsistemas import Subsistema, registrar


def _n(valor, defecto=0.0):
    try:
        n = float(valor)
        return n if math.isfinite(n) and not isinstance(valor, bool) else defecto
    except (TypeError, ValueError, OverflowError):
        return defecto


@registrar
class CuidadosMayores(Subsistema):
    nombre = "cuidados_mayores"

    def __init__(self, p):
        super().__init__(p)
        self._espera = None

    @property
    def datos(self):
        return self.j.cuidados_mayores.datos

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)
        eventos.escuchar("dia_nuevo", self._al_dia)
        eventos.escuchar("jugador", self._al_jugador)

    def vigente(self, jugador=None, cuerpo=None):
        p = self.p
        if (getattr(p.app, "partida", None) is not p or not F.local(p)
                or jugador is not None and self.j is not jugador):
            return False
        c = getattr(self.j, "ciclo_vida", {}).get("jugador", {})
        return (bool(c) and (cuerpo is None or c.get("id") == cuerpo)
                and not c.get("muerto") and not c.get("desaparecido")
                and not self.j.ciclo_vida.get("muerte_pendiente") and self.j.salud > 0)

    def elegible(self):
        return (self.vigente() and not infancia_activa(self.p)
                and C.edad(self.p) >= F.PROGRAMAS["residencia"]["desde"])

    def _presente(self, l):
        return (l is not None and self.elegible() and (self.j.veh is None or self.p.truco_en_vehiculo_al_sitio())
                and F._aqui(self.p, l))

    def aqui(self, l):
        return self._presente(l) and not E.incapacitado(self.p, self.j)

    def aqui_actividad(self, l):
        """Presencia adulta para ocio público, independiente de los cuidados desde los 65."""
        p = self.p
        if (getattr(p.app, "partida", None) is not p or not F.local(p) or l is None
                or (self.j.veh is not None and not p.truco_en_vehiculo_al_sitio()) or infancia_activa(p) or not F._aqui(p, l)
                or E.incapacitado(p, self.j) or not p.lugar_abierto(l)
                or not encuentros.local_abierto(p, l)[0]):
            return False
        C.cuerpo(p)
        return self.vigente() and C.edad(p) >= 18

    def residencia(self, l):
        return self.aqui(l) and "residencia" in F.programas(l)

    def _vincular(self):
        titular = C.cuerpo(self.p)["id"]
        if self.datos.get("titular") not in (None, titular):
            self.datos.clear()
        self.datos["titular"] = titular

    def _recibos(self):
        recibos = self.datos.setdefault("centros", {})
        if not isinstance(recibos, dict):
            recibos = self.datos["centros"] = {}
        return recibos

    def _recibo(self, l):
        recibos = self._recibos()
        r = recibos.get(l.id)
        if not isinstance(r, dict):
            r = recibos[l.id] = dict(pagado=-1, atendido_dia=-1, atendido=0,
                                    restante=F.PROGRAMAS["residencia"]["horas"] * 60,
                                    pendiente_pago=False)
        return r

    def _sesion(self):
        sesion = self.datos.get("sesion")
        if not isinstance(sesion, dict) or not sesion.get("activa"):
            return None
        l = self.p.lugares.get(sesion.get("lugar"))
        c = getattr(self.j, "ciclo_vida", {}).get("jugador", {})
        if (sesion.get("titular") != c.get("id") or not self._presente(l)
                or "residencia" not in F.programas(l)):
            sesion["activa"] = False
            return None
        return l, self._recibo(l)

    def _personal(self, l):
        return getattr(self.j, "ciclo_vida", {}).get("personal_cuidados", {}).get(l.id)

    def _calidad(self, personal):
        if not F._vivo(personal) or F._incapacitado(self.p, personal):
            return 0.0
        actor = next((q for q, r in getattr(self.p, "_familia_actores", {}).items()
                      if r is personal), None)
        salud = actor.salud if actor is not None else personal.get("salud", 100)
        if actor is not None and getattr(actor, "muerto", False):
            return 0.0
        return max(0.0, min(100.0, _n(personal.get("calidad"), 75) * max(0.0, _n(salud)) / 100))

    def _pagar(self, l, recibo, personal):
        if recibo.get("pagado", -1) >= self.p.dia:
            return True
        if not F._vivo(personal) or not self.p.pagar(F.PROGRAMAS["residencia"]["precio"]):
            recibo["pendiente_pago"] = True
            return False
        personal["ingresos"] = _n(personal.get("ingresos")) + F.PROGRAMAS["residencia"]["precio"]
        personal["suministros"] = _n(personal.get("suministros")) + 1
        recibo.update(pagado=self.p.dia, pendiente_pago=False)
        return True

    def inscribir(self, l):
        if not self.residencia(l):
            return False
        self._vincular()
        anterior = self._sesion()
        if anterior and anterior[0] is not l:
            return False
        personal = F._personal(self.p, l)
        if not F._vivo(personal):
            return False
        recibo = self._recibo(l)
        if not self._pagar(l, recibo, personal):
            return False
        self.datos["sesion"] = dict(lugar=l.id, titular=C.cuerpo(self.p)["id"], activa=True)
        F.entrando_mapa(self.p)
        return True

    def salir(self, l):
        sesion = self._sesion()
        if not sesion or sesion[0] is not l:
            return False
        self.datos["sesion"]["activa"] = False
        return True

    def estado(self, l):
        sesion = self._sesion()
        return self._recibo(l) if sesion and sesion[0] is l else None

    def _al_jugador(self, dt=0.0):
        if getattr(self.p.app, "partida", None) is self.p:
            self._sesion()

    def _al_dia(self, dia):
        if getattr(self.p.app, "partida", None) is not self.p:
            return
        sesion = self._sesion()
        if sesion:
            l, recibo = sesion
            self._pagar(l, recibo, self._personal(l))

    def _al_tiempo(self, minutos, dt=0.0):
        minutos = _n(minutos)
        if minutos <= 0 or getattr(self.p.app, "partida", None) is not self.p:
            return
        espera = self._espera
        if espera:
            if not self.vigente(espera["jugador"], espera["cuerpo"]) or not espera["comprobar"]():
                espera["valida"] = False
            if espera["valida"]:
                espera["minutos"] += minutos
        sesion = self._sesion()
        if not sesion:
            return
        l, recibo = sesion
        personal = self._personal(l)
        if (recibo.get("pagado", -1) < self.p.dia or recibo.get("pendiente_pago")
                or recibo.get("atendido_dia", -1) >= self.p.dia):
            return
        calidad = self._calidad(personal)
        if calidad <= 0 or E.incapacitado(self.p, self.j) or _n(personal.get("suministros")) < 1:
            return
        recibo["restante"] = max(0.0, _n(recibo.get("restante")) - minutos)
        if recibo["restante"] > 0:
            return
        # Misma tarifa, plantilla, calidad y existencias que los cuidados NPC.
        # El beneficiario es j: jamás se clona ni se añade a residentes/familia.
        personal["suministros"] -= 1
        personal["consumidos"] = _n(personal.get("consumidos")) + 1
        recibo["atendido"] = int(_n(recibo.get("atendido"))) + 1
        recibo["atendido_dia"] = self.p.dia
        recibo["restante"] = F.PROGRAMAS["residencia"]["horas"] * 60
        for clave in ("hambre", "sed", "sueno", "suciedad"):
            setattr(self.j, clave, max(0.0, _n(getattr(self.j, clave, 0)) - calidad))
        self.j.animo = min(100.0, max(0.0, _n(self.j.animo)) + calidad / 10.0)

    def _pasar(self, l, minutos, dormir=False, comprobar=None):
        comprobar = comprobar if comprobar is not None else lambda: self.aqui(l)
        if self._espera is not None or not comprobar() or self.p.ritmo_reloj() <= 0:
            return False
        espera = dict(jugador=self.j, cuerpo=C.cuerpo(self.p)["id"], comprobar=comprobar,
                      minutos=0.0, valida=True)
        self._espera = espera
        try:
            self.p.pasar_horas(minutos / 60.0, dormir=dormir)
            return (espera["valida"] and self.vigente(espera["jugador"], espera["cuerpo"]) and comprobar()
                    and espera["minutos"] >= minutos - 1e-7)
        finally:
            self._espera = None

    def usar(self, l):
        sesion = self._sesion()
        if (not sesion or sesion[0] is not l or self.p.ritmo_reloj() <= 0
                or not self.inscribir(l)):
            return False
        if self._calidad(self._personal(l)) <= 0:
            return False
        antes = self._recibo(l)["atendido"]
        completo = self._pasar(l, F.PROGRAMAS["residencia"]["horas"] * 60, dormir=True)
        return completo and self._recibo(l)["atendido"] > antes

    def edad_minima(self, actividad):
        return max(18 if actividad.get("tipo") in ("tertulia", "paseo") else 65,
                   _n(actividad.get("edad_min"), 65))

    def actividades(self, l):
        if not self.aqui_actividad(l):
            return []
        edad = C.edad(self.p)
        return [a for a in self.p.datos.get("actividades_mayores", [])
                if isinstance(a, dict) and a.get("id") and l.id in a.get("lugares", [])
                and a.get("tipo") in ("tertulia", "paseo", "comida", "mesa")
                and edad >= self.edad_minima(a)]

    def actividad(self, l, ident, permiso=None):
        a = next((a for a in self.actividades(l) if a["id"] == ident), None)
        if (a is None or a["tipo"] == "mesa" or self.p.ritmo_reloj() <= 0
                or self._espera is not None or permiso is not None and not permiso()):
            return False
        self._vincular()
        hoy = self.datos.setdefault("actividades", {})
        if hoy.get(ident, -1) >= self.p.dia:
            return False
        minutos = _n(a.get("minutos"))
        if not 1 <= minutos <= 1440:
            return False
        jugador, datos, dia = self.j, self.datos, self.p.dia
        def comprobar():
            return (any(actual is a for actual in self.actividades(l))
                    and (permiso is None or permiso()))
        if not self._pasar(l, minutos, comprobar=comprobar):
            return False
        if self.j is not jugador or self.datos is not datos:
            return False
        hoy[ident] = max(dia, self.p.dia)
        jugador.animo = min(100.0, max(0.0, _n(jugador.animo)) + max(0, min(100, _n(a.get("animo")))))
        for clave in ("hambre", "sed"):
            setattr(jugador, clave, max(0.0, _n(getattr(jugador, clave)) - max(0, min(100, _n(a.get(clave))))))
        if a["tipo"] == "comida":
            self.p.son("comer", cat="interfaz")
        return True
