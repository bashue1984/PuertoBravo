"""La economía de cada jugador en el servidor: cuadrar su saldo con lo que el servidor reconoce, los encargos
repetibles con sus topes, los pagos pendientes y las misiones de la historia. Es parte de Servidor (nucleo.py), como
mixin; se apartó de nucleo.py para que no pasara de su tope de líneas (pruebas/test_arquitectura.py)."""
from .idioma import es, tr
import json
import time

from .seguridad import ident

# Los días sin entrar que cobran sus negocios al volver, como cuenta su juego (enlinea.sv_al_dia).
DIAS_FUERA_MAX = 3

# Lo más que paga cada encargo repetible si el juego no dice otra cosa (opción encargo_max del servidor).
ENCARGOS_DE_SERIE = {"contrato": 4000, "atraco_banco": 15000, "atraco_local": 8000, "asalto_proveedor": 6000, "encargo_coche": 12000,
                     "conquista": 3000, "defensa": 1500, "boxeo": 6000, "mma": 12000}


def si(v):
    return str(v).strip().lower() in ("si", "sí", "1", "true", "yes")


class Economia:
    """Mixin de Servidor."""

    def _cuadrar_saldo(self, j):
        """El dinero de cada jugador lo lleva el servidor. Gastar, siempre. Ganar, lo que el servidor ha dado (botines,
        ventas, pagas, misiones comprobadas) y, por su cuenta, hasta un tanto por hora. Lo que pase de ahí no se reconoce."""
        if not si(self.cfg["economia"]):
            return
        total = j.dinero + j.banco
        if j.saldo is None:                                   # personaje nuevo: con lo que empieza, sin pasarse
            j.saldo = min(total, int(self.cfg["saldo_inicial"]))
        ahora = time.monotonic()
        if j.cobros:
            # Lo que cobra el servidor (fundar una banda, ingresar en la caja, comprarle una casa a otro) se descuenta aquí
            # al momento, pero al juego le llega un instante después: las posiciones que mandó mientras tanto todavía
            # traen ese dinero. No es dinero de más ni hay que quitárselo otra vez: es el mismo cobro, que está de camino.
            if ahora - j.t_cobros > 15:
                j.cobros = []                                 # quien no hace caso de un cobro no se queda con el dinero
            else:
                falta = sum(j.cobros)
                while j.cobros and total - j.saldo < falta:   # los primeros ya los ha restado su juego
                    falta -= j.cobros.pop(0)
                if falta > 0:
                    j.dinero = max(0, j.dinero - falta)
                    total -= falta
        tope = float(self.cfg["ganancia_hora"])
        # El margen que no se usa se guarda, hasta unas horas: así una buena racha cabe entera.
        j.margen = min(tope * self._acumula(), j.margen + (ahora - j.t_margen) * tope / 3600.0)
        j.t_margen = ahora
        delta = total - j.saldo
        if delta <= 0:
            if delta < 0:                                     # ha gastado: se apunta, por si su juego se lo tiene que devolver
                j.gastos.append([ahora, -delta])
                del j.gastos[:-8]
                ajeno = min(-delta, j.descuento)              # lo que le han quitado no es un gasto suyo
                j.descuento -= ajeno
                j.gasto_pend += -delta - ajeno                # y por si se corta la conexión antes de que guarde el personaje
                if getattr(j, "cn", None) is not None:        # lo gastado cuenta para la liquidación de lo privado (contenido.py)
                    j.cn.gastado += -delta - ajeno
            j.saldo = total
            if j.prop_pend:
                self._ver_pagos(j)
            return
        de_credito = min(delta, j.credito)
        j.credito -= de_credito
        de_fiado = 0                                          # la paga de un encargo repetible reconocido: vale un momento
        j.fiado = [f for f in j.fiado if ahora - f[0] <= 30 and f[1] > 0]
        for f in j.fiado:
            parte = min(delta - de_credito - de_fiado, f[1])
            f[1] -= parte
            de_fiado += parte
        de_margen = min(delta - de_credito - de_fiado, int(j.margen))
        j.margen -= de_margen
        j.saldo += de_credito + de_fiado + de_margen
        sobra = total - j.saldo
        if sobra > 0:
            j.dinero = max(0, j.dinero - sobra)               # para el servidor, ese dinero no existe
            if ahora - j.t_saldo > 4:
                j.t_saldo = ahora
                self.log(tr("A %s no se le reconocen %d euros de %d: el tope es de %d por hora.") % (j.nombre, sobra, delta, int(tope)))
                # Con las cifras: cuánto ha ganado, cuánto vale, cuál es el tope y cuándo vuelve a tener margen. Un juego
                # anterior solo mira «quita» y «saldo».
                self._enviar(j, dict(self._economia_datos(j), t="saldo", quita=sobra, saldo=j.saldo, ganado=int(delta), aceptado=int(delta - sobra)))

    def _negocios_fuera(self, cuenta, dias):
        """Lo que han dado sus negocios los días que no ha entrado, hasta tres: en un servidor cada uno da sus ingresos de
        los datos, sin más (honrado.ingreso_negocio). Su juego lo cobra al entrar; el servidor lo reconoce aparte de su
        margen por hora, para que no se le retire (issue 129)."""
        try:
            dias = min(DIAS_FUERA_MAX, max(0, int(dias)))
            return dias * sum(max(0, int((self.lugares.get(f["lugar"]) or {}).get("ingresos", 0) or 0)) for f in self._negocios_de(cuenta))
        except (TypeError, ValueError, AttributeError):
            return 0

    def _acumula(self):
        try:
            return max(1, int(self.cfg.get("ganancia_acumula", 1) or 1))
        except (TypeError, ValueError):
            return 1

    def _economia_datos(self, j):
        """Las cifras del tope de dinero, para decírselas al jugador con claridad. None si aquí el servidor no lleva el dinero."""
        if not si(self.cfg["economia"]):
            return None
        tope = int(self.cfg["ganancia_hora"])
        return {"tope": tope, "acumula": tope * self._acumula(), "horas": self._acumula(), "margen": int(max(0.0, j.margen)),
                "por_minuto": tope // 60, "encargos_hora": int(self.cfg["encargos_hora"]), "encargo_max": int(self.cfg["encargo_max"])}

    def _m_economia(self, j, m):
        """El jugador pregunta cómo va de margen: se le dice el tope, lo que le queda y a qué ritmo vuelve."""
        d = self._economia_datos(j)
        if d is not None:
            ahora = time.monotonic()
            j.margen = min(float(d["acumula"]), j.margen + (ahora - j.t_margen) * d["tope"] / 3600.0)
            j.t_margen = ahora
            d = self._economia_datos(j)
        self._enviar(j, {"t": "economia", "e": d})

    def _margen_de_entrada(self, fila):
        """Con cuánto margen entra: quien es nuevo, con un cuarto de hora; quien vuelve, con el que tenía más lo que se le
        ha ido acumulando mientras estaba fuera, hasta el tope de horas. Entrar y salir no lo rellena."""
        tope = float(self.cfg["ganancia_hora"])
        try:
            guardado = fila["margen"] if "margen" in fila.keys() else None
            cuando = fila["t_margen"] if "t_margen" in fila.keys() else None
            if guardado is None or cuando is None:
                return tope / 4.0
            return max(0.0, min(tope * self._acumula(), float(guardado) + max(0.0, self.ahora() - float(cuando)) * tope / 3600.0))
        except (TypeError, ValueError, IndexError):
            return tope / 4.0

    @staticmethod
    def _dinero_de_partida(p):
        """El dinero (bolsillo más banco) que hay en un personaje guardado, o None si no se puede saber."""
        try:
            jd = p["jugador"]
            return max(0, int(jd.get("dinero", 0) or 0)) + max(0, int(jd.get("banco", 0) or 0))
        except (TypeError, KeyError, ValueError, AttributeError):
            return None

    def _devolver_sin_guardar(self, j):
        """Se va sin que su juego haya guardado lo último (un corte de conexión): lo que gastó por su cuenta desde el último
        guardado se le reconoce otra vez, porque lo que compró no está en el personaje guardado. Nunca más de lo que ese
        personaje tiene: lo que cobró el servidor o le dio a otro jugador no vuelve."""
        if not si(self.cfg["economia"]) or j.bot or j.saldo is None or j.total_guardado is None or j.gasto_pend <= 0:
            return
        vuelve = int(min(j.gasto_pend, max(0, j.total_guardado - j.saldo)))
        j.gasto_pend = 0
        if vuelve > 0:
            j.saldo += vuelve
            self.log(tr("%s se ha ido sin guardar su última compra: se le reconocen otra vez %d euros.") % (j.nombre, vuelve))

    def _encargo_tope(self, tipo):
        """Lo más que paga un encargo repetible de ese tipo, o None si el servidor no lo conoce."""
        try:
            suyo = (self.mundo.get("encargos") or {}).get(tipo)
            n = int(suyo) if suyo is not None else ENCARGOS_DE_SERIE.get(tipo)
        except (TypeError, ValueError, AttributeError):
            n = ENCARGOS_DE_SERIE.get(tipo)
        return None if n is None else max(0, min(int(n), int(self.cfg["encargo_max"])))

    def _encargo(self, j, tipo, paga):
        """Ha cumplido un encargo repetible (un contrato, un combate, un atraco): su paga queda justificada, sin gastar la
        ganancia por hora, hasta un número de veces por hora de cada tipo y con un máximo por encargo."""
        if not si(self.cfg["economia"]) or j.bot or j.cuenta is None:
            return
        tipo = str(tipo)[:40]
        por_hora = int(self.cfg["encargos_hora"])
        tope = self._encargo_tope(tipo)
        try:
            paga = max(0, int(paga))
        except (TypeError, ValueError):
            return
        if por_hora <= 0 or tope is None or paga <= 0:
            return
        ahora = time.monotonic()
        mios = self.encargos.setdefault(j.cuenta, {})
        hechos = [x for x in mios.get(tipo, []) if ahora - x < 3600]
        if len(hechos) >= por_hora:
            mios[tipo] = hechos
            if ahora - j.t_aviso_encargo > 60:
                j.t_aviso_encargo = ahora
                falta = int((3600 - (ahora - hechos[0])) // 60) + 1
                self._aviso(j, es("Ya has cobrado %d encargos de este tipo en la última hora, que es lo que este servidor reconoce: este cuenta "
                                  "contra tu ganancia por hora. Dentro de %d minutos vuelve a reconocerte otro.") % (por_hora, falta))
            return
        paga = self.seg_encargo_euros(j, min(paga, tope))    # y entre todos los tipos, un tope de euros por hora (issue 117, A3c)
        if paga <= 0:
            if ahora - j.t_aviso_encargo > 60:
                j.t_aviso_encargo = ahora
                self._aviso(j, es("Ya has cobrado en la última hora todo lo que este servidor reconoce por encargos repetibles: este cuenta contra tu "
                                  "ganancia por hora."))
            return
        mios[tipo] = hechos + [ahora]
        j.fiado.append([ahora, paga])

    def _ver_pagos(self, j):
        """Casa cada compra de casa o negocio pendiente con un gasto que se le haya visto al jugador en esos segundos. La
        que casa queda como pagada; la que en veinte segundos no ha casado se queda sin pagar: suya, pero sin valor de venta."""
        ahora = time.monotonic()
        for lugar, (cuando, precio) in list(j.prop_pend.items()):
            falta = precio
            usados = []
            for g in j.gastos:
                if g[1] > 0 and cuando - 6 <= g[0] <= cuando + 20:
                    parte = min(falta, g[1])
                    usados.append((g, parte))
                    falta -= parte
                    if falta <= 0:
                        break
            if falta <= 0:
                for g, parte in usados:
                    g[1] -= parte                              # ese gasto ya ha servido para esto: no vale también para otra cosa
                j.gasto_pend = max(0, j.gasto_pend - precio)   # y la casa ya es suya en el servidor: ese dinero no vuelve
                self.alm.marcar_pagada(lugar, j.cuenta)
                del j.prop_pend[lugar]
            elif ahora - cuando > 20:
                del j.prop_pend[lugar]

    def _devolucion(self, j, n):
        """El juego de un jugador le devuelve lo que pagó por algo que al final no es suyo (una casa que otro compró un
        instante antes). Se da por bueno solo lo que el servidor le ha visto gastar hace un momento: quien no pagó nada
        no recibe nada por pedir casas ajenas."""
        if not si(self.cfg["economia"]) or j.bot:
            return
        ahora = time.monotonic()
        for g in reversed(j.gastos):
            if n <= 0:
                break
            if ahora - g[0] <= 20 and g[1] > 0:
                parte = min(n, g[1])
                g[1] -= parte
                n -= parte
                j.credito += parte

    def _m_mision_ok(self, j, m):
        """Ha completado una misión de su historia: su recompensa queda justificada, una vez. El servidor no ve jugar la
        misión: por eso se pagan aparte solo unas pocas por hora, con tiempo entre una y otra, y la paga tiene que aparecer
        en su juego en ese momento (no queda a cuenta para después). Lo demás cuenta contra la ganancia por hora (issue 117, A3a)."""
        mi = self.mundo["misiones"].get(ident(m.get("id"))) if isinstance(m.get("id"), str) else None
        if mi is None:
            # No es de la historia: es un encargo repetible que el juego arma al momento (un contrato, un combate del
            # gimnasio, un atraco, un encargo de coche). El juego dice cuánto ha pagado; el servidor, hasta dónde lo cree.
            if m.get("encargo") and isinstance(m.get("id"), str):
                self._encargo(j, m["id"], m.get("n"))
            return
        if mi["dinero"] <= 0:
            return
        if not mi["repetible"]:
            if m["id"] in j.misiones_pagadas or j.cuenta is None or j.bot:
                return
            j.misiones_pagadas.add(m["id"])
            self.alm.poner(j.cuenta, misiones=json.dumps(sorted(j.misiones_pagadas)))
            if si(self.cfg["economia"]) and self.seg_mision_historia(j, mi):
                j.fiado.append([time.monotonic(), int(mi["dinero"])])
        else:
            self._encargo(j, m["id"], mi["dinero"])
