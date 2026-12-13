"""Fondo público finito, atención y ayuda de desempleo en el mundo local."""
import math

from . import ciclo_vida as C, espiritu_estado as E, familia_cuidados as F
from . import necesidades_npc as N, pensiones, trucos_robo, reloj_epocas as RE, ciclo_epocas as CE
from .ajustes import Ajustes
from .i18n import tr
from .menus import Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("bienestar", {"reserva_inicial": 20000, "paro_diario": 35,
    "patrimonio_maximo": 1000, "impuesto_npc": 2, "consulta_capacidad": 1,
    "comida_mayor_capacidad": 1, "transporte_mayor_capacidad": 2},
    cero=("reserva_inicial", "impuesto_npc"))
SERVICIOS = ("consulta", "comida_mayor", "transporte_mayor", "paro")


def entero(v, defecto=0):
    try:
        n = float(v)
        return max(0, int(n)) if math.isfinite(n) and not isinstance(v, bool) else defecto
    except (TypeError, ValueError, OverflowError):
        return defecto


@registrar
class Bienestar(Subsistema):
    nombre = "bienestar"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)
        eventos.escuchar("tiempo", self._al_tiempo)

    def activo(self):
        p = self.p
        return C.local(p) and p.app.partida is p

    def estado(self):
        s = self.j.comunidad.bienestar
        if not isinstance(s, dict):
            s = self.j.comunidad.bienestar = {}
        if not s.get("v"):
            s.update(v=1, saldo=max(0, AJ.entero("reserva_inicial")), recaudado=0,
                     gastado=0, ultimo=self.p.dia)
        if not isinstance(s.get("ultimos_epoca"), dict):
            s["ultimos_epoca"] = {RE.epoca(self.p): entero(s.get("ultimo"), self.p.dia)}
        for clave in ("saldo", "recaudado", "gastado"):
            s[clave] = entero(s.get(clave))
        return s

    def _persona(self, q=None):
        c = C.cuerpo(self.p, q)
        d = c.get("bienestar")
        if not isinstance(d, dict):
            d = c["bienestar"] = {"servicios": {}, "paro": False, "pendiente": 0}
        if not isinstance(d.get("servicios"), dict):
            d["servicios"] = {}
        era = RE.epoca(self.p)
        if not isinstance(d.get("servicios_epoca"), dict):
            d["servicios_epoca"] = {c.get("epoca_vida", era): d["servicios"]}
        if not isinstance(d["servicios_epoca"].get(era), dict):
            d["servicios_epoca"][era] = {}
        d["servicios"] = d["servicios_epoca"][era]
        return c, d

    def _jugador(self, q):
        return q is None or q is self.j or C.cuerpo(self.p, q).get("id") == C.cuerpo(self.p).get("id")

    def recibir_impuestos(self, importe):
        if not self.activo():
            return 0
        importe = entero(importe)
        e = self.estado()
        e["saldo"] = entero(e.get("saldo")) + importe
        e["recaudado"] = entero(e.get("recaudado")) + importe
        return importe

    def financiar(self, servicio, coste, beneficiario=None):
        p = self.p
        if not self.activo() or servicio not in SERVICIOS:
            return False
        if isinstance(coste, bool) or not isinstance(coste, (int, float)) or not math.isfinite(coste) or coste < 0:
            return False
        c = C.cuerpo(p, beneficiario)
        if (c.get("muerto") or c.get("desaparecido") or not CE.vigente(p, cuerpo=c)
                or self._jugador(beneficiario) and not E.puede_actuar(p)):
            return False
        if servicio in ("comida_mayor", "transporte_mayor") and C.edad(p, c) < F.PROGRAMAS["residencia"]["desde"]:
            return False
        _, d = self._persona(beneficiario)
        servicios = d.setdefault("servicios", {})
        recibo = servicios.get(servicio, {})
        recibo = recibo if isinstance(recibo, dict) else {}
        fecha = entero(recibo.get("dia"), -1)
        if fecha > p.dia:
            return False
        usados = entero(recibo.get("n")) if fecha == p.dia else 0
        capacidad = 1 if servicio == "paro" else max(0, AJ.entero(servicio + "_capacidad"))
        e, coste = self.estado(), int(math.ceil(coste))
        if usados >= capacidad or entero(e.get("saldo")) < coste:
            return False
        e["saldo"] = entero(e.get("saldo")) - coste
        e["gastado"] = entero(e.get("gastado")) + coste
        servicios[servicio] = {"dia": p.dia, "n": usados + 1, "coste": coste}
        return True

    def empleado(self, q=None, registro=None):
        p = self.p
        if self._jugador(q):
            return bool(p.j.contrato or p.trabajo or p.j.policia)
        c = C.cuerpo(p, q)
        ficha = getattr(q, "ficha", {})
        ficha = ficha if isinstance(ficha, dict) else {}
        return (str(c.get("id", "")).startswith("laboral:") or bool((registro or {}).get("empleo"))
                or getattr(q, "tipo", "") in ("policia", "medico", "bombero")
                or bool(ficha.get("empleo") or ficha.get("profesion")))

    def elegible_paro(self, q=None, registro=None):
        p = self.p
        if not self.activo() or self.empleado(q, registro):
            return False
        c = C.cuerpo(p, q)
        if c.get("muerto") or c.get("desaparecido") or not 18 <= C.edad(p, c) < 65:
            return False
        if self._jugador(q):
            return (not E.en_espiritu(p) and p.j.dinero + p.j.banco <= AJ("patrimonio_maximo")
                    and not pensiones._libro(p))
        _, d = self._persona(q)
        if q is not None and not isinstance(q, dict):
            d["patrimonio"] = entero(trucos_robo._bolsillo(p, q).get("dinero")) + entero(d.get("pendiente"))
        return entero(d.get("patrimonio")) <= AJ("patrimonio_maximo")

    def inscribir_paro(self, lugar, q=None):
        p = self.p
        if not self.elegible_paro(q) or lugar.tipo != "empleo" or p.lugares.get(lugar.id) is not lugar:
            return False
        if self._jugador(q):
            if not E.puede_actuar(p) or not F._aqui(p, lugar):
                return False
        elif q not in list(N.actores(p)) or q.dist(lugar.x, lugar.y) > 3 or lugar.mapa != p.mundo.id:
            return False
        _, d = self._persona(q)
        if d.get("paro"):
            return False
        d.update(paro=True, desde=p.dia, ultimo=p.dia, oficina=lugar.id)
        return True

    def cancelar_paro(self):
        if not self.activo() or not E.puede_actuar(self.p):
            return False
        _, d = self._persona()
        d["paro"] = False
        return True

    def _entregar_npc(self, q, d):
        pendiente = entero(d.get("pendiente"))
        if pendiente and not q.muerto:
            bolsillo = trucos_robo._bolsillo(self.p, q)
            d["pendiente"] = 0
            bolsillo["dinero"] = entero(bolsillo.get("dinero")) + pendiente
            if hasattr(q, "dinero"):
                q.dinero = entero(q.dinero) + pendiente

    def _al_dia(self, dia):
        p = self.p
        if not self.activo() or p.truco("dia_marmota"):
            return
        e = self.estado()
        era = RE.epoca(p)
        ultimo = e["ultimos_epoca"].get(era, dia - 1)
        if dia <= entero(ultimo, dia):
            return
        e["ultimo"] = e["ultimos_epoca"][era] = dia
        for q, c, r in list(C._registros(p)):
            if c.get("muerto") or c.get("desaparecido"):
                continue
            jugador = c is C.estado(p)["jugador"]
            sujeto = None if jugador else q if q is not None else c
            _, d = self._persona(sujeto)
            if not jugador and q is not None and self.empleado(q, r):
                bolsillo = trucos_robo._bolsillo(p, q)
                impuesto = min(entero(bolsillo.get("dinero")), max(0, AJ.entero("impuesto_npc")))
                bolsillo["dinero"] = entero(bolsillo.get("dinero")) - impuesto
                if hasattr(q, "dinero"):
                    q.dinero = max(0, entero(q.dinero) - impuesto)
                self.recibir_impuestos(impuesto)
            if not d.get("paro"):
                continue
            antes = entero(d.get("ultimo"), dia)
            if dia <= antes:
                continue
            d["ultimo"] = dia
            if not self.elegible_paro(sujeto, r):
                d["paro"] = False
                continue
            pago = max(0, AJ.entero("paro_diario")) * (dia - antes)
            if not self.financiar("paro", pago, beneficiario=sujeto):
                continue
            if jugador:
                p.hon_ingresar(pago, tr("La ayuda de desempleo ingresa {euros} euros.").format(euros=pago))
            else:
                d["pendiente"] = entero(d.get("pendiente")) + pago
                if q is not None:
                    self._entregar_npc(q, d)

    def _al_tiempo(self, minutos, dt=0.0):
        p = self.p
        if not self.activo() or not p.cfg["vida_realista"] or minutos <= 0:
            return
        for q in N.actores(p):
            if q.muerto:
                continue
            _, d = self._persona(q)
            self._entregar_npc(q, d)
            if (d.get("paro") or not self.elegible_paro(q) or q.hostil or not N.disponible_para_servicio(p, q)
                    or p.sis.salud_social.afecciones(q)):
                continue
            bolsillo = trucos_robo._bolsillo(p, q)
            if entero(bolsillo.get("dinero")) > AJ("patrimonio_maximo"):
                continue
            lugares = [l for l in p.mundo.lugares.values() if l.tipo == "empleo" and p.lugar_abierto(l)]
            if not lugares:
                continue
            l = min(lugares, key=lambda x: q.dist(x.x, x.y))
            if q.dist(l.x, l.y) <= 3:
                self.inscribir_paro(l, q)
            else:
                p._andar_hacia(q, l.x, l.y, max(.1, q.vel) * N.paso_total(p, q), min(10., dt or minutos * 60.))

    def opciones_empleo(self, lugar):
        p, j, ident = self.p, self.j, C.cuerpo(self.p)["id"]
        if not self.activo() or lugar.tipo != "empleo":
            return []
        origen = p.app.pila[-1] if p.app.pila else None
        def hacer(inscribir):
            if (p.app.partida is p and p.j is j and C.cuerpo(p)["id"] == ident
                    and p.app.pila and p.app.pila[-1] is origen and F._aqui(p, lugar)):
                ok = self.inscribir_paro(lugar) if inscribir else self.cancelar_paro()
                p.decir(tr("Solicitud de desempleo actualizada.") if ok else tr("No cumples las condiciones actuales."), True)
        _, d = self._persona()
        return [Opcion(tr("Darme de baja de la ayuda de desempleo") if d.get("paro") else tr("Solicitar ayuda de desempleo"),
                lambda: hacer(not d.get("paro")),
                ayuda=tr("Para adultos sin trabajo ni pensión y con pocos ahorros. Se paga cada fecha real mientras sigas cumpliendo los requisitos y haya fondos públicos.")),
                Opcion(tr("Reserva pública disponible: {euros} euros").format(euros=entero(self.estado().get("saldo"))),
                    ayuda=tr("Financia sanidad y servicios sociales. Los impuestos cobrados reponen esta reserva; cada servicio consume fondos reales."))]
