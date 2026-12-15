"""El dinero de lo privado: justificarlo al momento, liquidarlo cada hora del juego y auditarlo (issue 154, apartado 3).
Es parte de Servidor (nucleo.py), como mixin.

- Justificar: el juego dice cada ingreso de una mecánica privada antes de sumarlo ({"t": "cn", "que": "ing", "f": fuente,
  "n": euros}). Si su capacidad está encendida, el servidor lo reconoce hasta dos topes por hora (uno por fuente, que sale
  de los datos del juego, y uno de todo lo privado) por el mismo camino que los encargos repetibles (j.fiado). Lo que pasa
  del tope no se reconoce y suma para la anomalía.
- Liquidar: cada hora del juego, y al salir, el juego manda un resumen ({"t": "liq"}) con un id que no se repite y una
  firma de la sesión. El servidor no da dinero por él: lo contrasta con lo que ha visto (los ingresos justificados, los
  techos, lo gastado, los objetos), lo apunta en la auditoría y lleva la cuenta de las anomalías: con unas cuantas, marca
  la cuenta; con más, lo que reconozca después se queda retenido hasta que quien administra lo libere. Lo que se revierte,
  se revierte a mano y del dinero que lleve, nunca de casas, negocios ni vehículos.
- El azar de las tragaperras y de los caballos: el servidor da una semilla y repite cada tirada premiada, o cada carrera,
  antes de reconocer el premio (los caballos, en arbitro.py).
- La búsqueda de lo privado: el mensaje «delito» puede decir de dónde viene, y entonces tiene un tope por hora.

Solo la biblioteca de serie.
"""
import collections
import hashlib
import hmac
import json
import secrets
import time

from . import azar
from .idioma import es, tr

# De dónde sale el dinero que se justifica, y su capacidad: las mismas que juego/contenido.py.
FUENTES = {"negocios": "negocios", "clientela": "clientela", "banda": "banda", "robo_casas": "delitos", "trabajos_turbios": "delitos",
           "bajos_fondos": "delitos", "joyeria": "delitos", "oficios": "oficios", "deportes": "vida", "vida": "vida", "alquileres": "vida",
           "pesca": "pesca", "historias": "historias", "tragaperras": "azar", "caballos": "azar", "fiestas": "fiestas", "reglas": "reglas",
           "ciudad": "ciudad", "golpes": "delitos"}
# Lo más que da cada fuente en una hora del juego si el mundo del servidor no lo dice (uno de un juego anterior a la 1.8.6).
TECHOS_DE_SERIE = {"negocios": 3000, "clientela": 1000, "banda": 2000, "robo_casas": 3000, "trabajos_turbios": 2500, "bajos_fondos": 3000,
                   "joyeria": 6000, "oficios": 800, "deportes": 1500, "vida": 800, "alquileres": 1000, "pesca": 2000, "historias": 5000,
                   "tragaperras": 6000, "caballos": 4000, "fiestas": 600, "reglas": 600, "ciudad": 600, "golpes": 130000}
# Las fuentes que solo paga el servidor (el botín de un golpe grande, golpes_grandes.py): el juego no las puede justificar él.
SOLO_SERVIDOR = ("golpes",)
DELITO_DE_SERIE = 6.0             # puntos de búsqueda por hora del juego de una fuente privada
OBJETO_DE_SERIE = 12              # unidades de un objeto por hora del juego
HORAS_JUEGO = 30                  # una hora de reloj son treinta horas del juego (un minuto del juego, dos segundos)
MAX_LIQ = 4 * 1024
IDS_GUARDADOS = 64


def _entero(v, defecto=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return defecto


def canonico(m):
    """El texto que se firma de una liquidación: todo menos la firma, siempre en el mismo orden."""
    return json.dumps({k: v for k, v in m.items() if k != "mac"}, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def firma_liq(reto, m):
    clave = hashlib.sha256(("puertobravo-liq|" + str(reto or "")).encode("utf-8")).digest()
    return hmac.new(clave, canonico(m).encode("utf-8"), hashlib.sha256).hexdigest()[:16]


class Liquidacion:
    """Mixin de Servidor."""

    def liquidacion_iniciar(self):
        self.cn_cubos = {}                     # por cuenta: {fuente: [[momento, euros]...]}, lo reconocido en la última hora
        self.cn_ing = {}                       # por cuenta: lo reconocido desde su última liquidación, por fuente
        self.cn_ids = {}                       # por cuenta: las últimas liquidaciones y su respuesta, para no contarlas dos veces
        self.cn_delitos = {}                   # por cuenta y fuente: la búsqueda que se le ha subido en la última hora
        self.cn_semana = {"negocios": 0, "pesca": 0, "dia": self.dia}
        self.cn_botes = dict(self.alm.meta("cn_botes", {}) or {})
        secreto = self.alm.meta("cn_azar_secreto", "")
        if not secreto:
            secreto = secrets.token_hex(24)
            self.alm.poner_meta("cn_azar_secreto", secreto)
        self._cn_secreto = str(secreto)

    def cn_techos(self):
        t = self.mundo.get("techos")
        return t if isinstance(t, dict) else {}

    def cn_techo_hora(self, fuente):
        """Lo más que da una fuente en una hora del juego, según los datos del mundo o, si no los trae, lo de serie."""
        suyo = (self.cn_techos().get("fuentes") or {}).get(fuente)
        n = _entero(suyo, None) if suyo is not None else None
        return max(0, n if n is not None else TECHOS_DE_SERIE.get(fuente, 0))

    def _cn_multiplicador(self, j, fuente):
        if fuente in ("negocios", "clientela"):
            libro = self.alm.privado(j.cuenta)
            return max(1, len(libro.get("activos") or {}) + len(self._negocios_de(j.cuenta)))
        return 1

    def _cn_dar_liberado(self, j, n):
        j.credito += n
        self._cn_enviar(j, "liberado", n=int(n))
        self._aviso(j, es("Quien lleva el servidor te ha devuelto %d euros que tenía retenidos.") % n, "dinero")

    # ------------------------------------------------------------------ justificar al momento
    def _cn_m_ing(self, j, m):
        f = str(m.get("f", ""))[:30]
        n = max(0, _entero(m.get("n")))
        cap = FUENTES.get(f)
        if cap is None or f in SOLO_SERVIDOR or n <= 0 or self.cn_modo(j, cap) == "no":
            self.cn_tel["ingresos_no"] += 1
            return
        if j.bot or j.cuenta is None or str(self.cfg["economia"]).lower() not in ("si", "sí"):
            return
        if f == "tragaperras":
            n = self._cn_azar_premio(j, m, n)
            if n <= 0:
                return
        if f == "caballos" and "caballos" in j.cn.repite and self.cn_caballos() is not None:
            n = self._cn_caballo_premio(j, m, n)                # su juego apuesta con la semilla del servidor: se repite la carrera
            if n <= 0:
                return
        if f == "historias" and m.get("mision"):                # la recompensa de cada misión de las historias, una vez por cuenta
            libro = self.alm.privado(j.cuenta)
            hechas = libro.setdefault("historias", [])
            if str(m["mision"])[:40] in hechas:
                self.cn_tel["ingresos_no"] += 1
                return
            hechas.append(str(m["mision"])[:40])
            self.alm.poner_privado(j.cuenta, libro)
        ahora = time.monotonic()
        cubos = self.cn_cubos.setdefault(j.cuenta, {})
        propio = [x for x in cubos.get(f, []) if ahora - x[0] < 3600]
        todo = [x for x in cubos.get("", []) if ahora - x[0] < 3600]
        tope = int(self.cn_techo_hora(f) * HORAS_JUEGO * int(self.cfg["techo_pct"]) / 100.0 * self._cn_multiplicador(j, f))
        acep = max(0, min(n, tope - sum(x[1] for x in propio), int(self.cfg["privado_euros_hora"]) - sum(x[1] for x in todo)))
        if acep > 0:
            propio.append([ahora, acep])
            todo.append([ahora, acep])
            libro = self.alm.privado(j.cuenta)
            if libro.get("retener"):
                libro["retenido"] = int(libro.get("retenido", 0) or 0) + acep
                self.alm.poner_privado(j.cuenta, libro)
                self.cn_tel["retenido"] += acep
            else:
                j.fiado.append([ahora, acep])
            if f in self.cn_semana:
                self.cn_semana[f] += acep
        cubos[f], cubos[""] = propio, todo
        ing = self.cn_ing.setdefault(j.cuenta, {})
        ing[f] = ing.get(f, 0) + acep
        self.cn_tel["ingresos"] += 1
        if n > acep:
            self.cn_tel["recortado"] += n - acep
            ing["_rec"] = ing.get("_rec", 0) + n - acep

    # ------------------------------------------------------------------ la liquidación de cada hora
    def _m_liq(self, j, m):
        if j.cn is None or j.bot or j.cuenta is None:
            return
        ident = str(m.get("id", ""))[:40]
        if len(json.dumps(m, ensure_ascii=False)) > MAX_LIQ or not ident:
            self.cn_tel["rechazadas"] += 1
            self.log(tr("Una liquidación de %s no vale (demasiado grande o sin id): no se atiende.") % j.nombre)
            return self._cn_enviar(j, "liq_no", id=ident, motivo="tamano")
        hechas = self.cn_ids.setdefault(j.cuenta, collections.OrderedDict())
        if ident in hechas:                                  # la misma otra vez (se reenvía al volver): la misma respuesta
            self.cn_tel["duplicadas"] += 1
            return self._enviar(j, hechas[ident])
        if not hmac.compare_digest(str(m.get("mac", "")), firma_liq(getattr(j, "reto", ""), m)):
            self.cn_tel["rechazadas"] += 1
            return self._cn_enviar(j, "liq_no", id=ident, motivo="firma")
        resp = self._cn_liquidar(j, m, ident)
        hechas[ident] = resp
        while len(hechas) > IDS_GUARDADOS:
            hechas.popitem(last=False)
        if m.get("fin"):
            j.cn.fin = True
        self._enviar(j, resp)

    def _cn_liquidar(self, j, m, ident):
        self.cn_tel["liquidaciones"] += 1
        ing = self.cn_ing.pop(j.cuenta, {})
        libro = self.alm.privado(j.cuenta)
        acep, rec, filas, puntos = {}, {}, [], 0
        techo_pasado = False
        declarado = m.get("f") if isinstance(m.get("f"), dict) else {}
        for f, v in list(declarado.items())[:len(FUENTES)]:
            if f not in FUENTES or not isinstance(v, list) or not v:
                continue
            bruto, gastos = max(0, _entero(v[0])), max(0, _entero(v[1]) if len(v) > 1 else 0)
            visto = int(ing.get(f, 0))
            tope = int(self.cn_techo_hora(f) * self._cn_multiplicador(j, f) * int(self.cfg["techo_pct"]) / 100.0)
            a = min(bruto, visto)
            acep[f], rec[f] = a, bruto - a
            techo_pasado = techo_pasado or bruto > tope * 1.5 + 50
            filas.append((f, bruto, gastos, a, tope, bruto - a))
        recortado = sum(rec.values()) + int(ing.get("_rec", 0))
        if recortado > max(100, 0.1 * sum(x[1] for x in filas)):
            puntos += 1
        if techo_pasado:
            puntos += 1
        objetos = m.get("o") if isinstance(m.get("o"), dict) else {}
        tope_obj = self.cn_techos().get("objetos") or {}
        if any(_entero(n) > _entero(tope_obj.get(o), OBJETO_DE_SERIE) for o, n in list(objetos.items())[:40]):
            puntos += 1
        gastado = j.cn.gastado - j.cn.gastado_liq
        j.cn.gastado_liq = j.cn.gastado
        anom = round(float(libro.get("anom", 0.0) or 0.0) * 0.7 + puntos, 3)
        libro["anom"] = anom
        if puntos:
            self.cn_tel["anomalias"] += 1
        marca = anom >= int(self.cfg["anomalias_marca"])
        if marca and not libro.get("marca"):
            self.cn_tel["marcas"] += 1
            self.log(tr("Las ganancias de %s no cuadran con lo que puede dar el juego: la cuenta queda marcada.") % j.nombre)
        libro["marca"] = bool(libro.get("marca")) or marca
        if anom >= int(self.cfg["anomalias_retener"]) and not libro.get("retener"):
            libro["retener"] = True
            self.log(tr("%s sigue con ganancias raras: lo que gane por su cuenta queda retenido hasta que lo liberes.") % j.nombre)
        self.alm.poner_privado(j.cuenta, libro)
        momento = self.ahora()
        for f, bruto, gastos, a, tope, r in filas or [("", 0, 0, 0, 0, 0)]:
            self.alm.apuntar_liquidacion(ident, j.cuenta, momento, f, bruto, gastos if f else gastado, a, tope, r, anom, int(libro["marca"]))
        return {"t": "cn", "que": "liq_ok", "id": ident, "acep": acep, "rec": rec, "marca": int(bool(libro["marca"])),
                "retenido": int(libro.get("retenido", 0) or 0)}

    def liquidacion_podar(self):
        dias = max(1, int(self.cfg["auditoria_dias"]))
        self.alm.podar_liquidaciones(self.ahora() - dias * 86400.0)

    # ------------------------------------------------------------------ lo que hace quien administra
    def liquidacion_texto(self, nombre=""):
        cuenta = None
        if nombre:
            fila = self.alm.cuenta_por_nombre(nombre)
            if fila is None:
                return tr("No hay nadie con ese nombre.")
            cuenta = fila["id"]
        filas = self.alm.liquidaciones(cuenta, 12)
        marcadas = self.alm.marcadas()
        partes = [tr("%s, %s: declara %d, reconocido %d, recortado %d, anomalía %.1f") % (f["nombre"] or "?", f["fuente"] or tr("nada"), f["bruto"], f["aceptado"],
                                                                                          f["recortado"], f["anomalia"]) for f in filas]
        texto = (tr("Últimas liquidaciones: ") + "; ".join(partes) + ".") if partes else tr("Todavía no hay liquidaciones.")
        if marcadas:
            texto += " " + tr("Cuentas marcadas: ") + ", ".join("%s (%s)" % (n, tr("retenido %d euros") % r) for n, r in marcadas) + "."
        return texto

    def liquidacion_liberar(self, nombre):
        fila = self.alm.cuenta_por_nombre(nombre) if nombre else None
        if fila is None:
            return tr("No hay nadie con ese nombre.")
        libro = self.alm.privado(fila["id"])
        n = int(libro.get("retenido", 0) or 0)
        libro.update(retenido=0, retener=False, marca=False, anom=0.0)
        j = next((o for o in self.jugadores.values() if o.dentro and o.cuenta == fila["id"] and not o.bot), None)
        if n > 0 and j is not None and j.cn is not None:
            self._cn_dar_liberado(j, n)
        elif n > 0:
            libro["liberar"] = int(libro.get("liberar", 0) or 0) + n
        self.alm.poner_privado(fila["id"], libro)
        return tr("%s: se le devuelven %d euros retenidos y se le quita la marca.") % (fila["nombre"], n)

    def liquidacion_revertir(self, nombre, n):
        fila = self.alm.cuenta_por_nombre(nombre) if nombre else None
        if fila is None:
            return tr("No hay nadie con ese nombre.")
        if n <= 0:
            return tr("Los euros tienen que ser más de cero.")
        j = next((o for o in self.jugadores.values() if o.dentro and o.cuenta == fila["id"] and not o.bot), None)
        if j is not None:
            quita = min(n, max(0, int(j.dinero)))
            if quita > 0:
                self._cobrar(j, quita, es("lo que el servidor ha revertido de tus ganancias"))
            return tr("A %s se le quitan %d euros de lo que lleva encima.") % (fila["nombre"], quita)
        libro = self.alm.privado(fila["id"])
        libro["revertir"] = int(libro.get("revertir", 0) or 0) + n
        self.alm.poner_privado(fila["id"], libro)
        return tr("%s no está dentro: se le quitarán hasta %d euros de lo que lleve al volver a entrar.") % (fila["nombre"], n)

    # ------------------------------------------------------------------ libro de activos privados
    def _cn_m_activo(self, j, m):
        """Ha comprado un negocio que solo existe en su juego: entra en su libro si el servidor le ha visto pagarlo."""
        lugar = str(m.get("lugar", ""))[:40]
        precio = max(0, _entero(m.get("precio")))
        if not lugar or self.cn_modo(j, "negocios") == "no":
            return
        libro = self.alm.privado(j.cuenta)
        activos = libro.setdefault("activos", {})
        if lugar in activos or len(activos) >= 40:
            return
        ahora = time.monotonic()
        visto = sum(g[1] for g in j.gastos if ahora - g[0] <= 3600)
        if str(self.cfg["economia"]).lower() in ("si", "sí") and precio > 0 and visto < precio * 0.5:
            return
        activos[lugar] = precio
        self.alm.poner_privado(j.cuenta, libro)

    # ------------------------------------------------------------------ la búsqueda que viene de lo privado
    def cn_delito(self, j, de, n):
        """Un delito que dice de dónde viene: tiene un tope de puntos por hora para esa fuente."""
        if not isinstance(de, str) or not de or j.cuenta is None:
            return n
        tope = float((self.cn_techos().get("delitos") or {}).get(de[:30], DELITO_DE_SERIE) or DELITO_DE_SERIE) * HORAS_JUEGO
        ahora = time.monotonic()
        lista = [x for x in self.cn_delitos.setdefault(j.cuenta, {}).get(de[:30], []) if ahora - x[0] < 3600]
        n = max(0.0, min(n, tope - sum(x[1] for x in lista)))
        lista.append([ahora, n])
        self.cn_delitos[j.cuenta][de[:30]] = lista
        return n

    # ------------------------------------------------------------------ el azar con semilla
    def _cn_maquina(self, mid):
        maqs = (self.cn_techos().get("tragaperras") or {}).get("maquinas") or {}
        m = maqs.get(str(mid))
        return m if isinstance(m, dict) and isinstance(m.get("simbolos"), list) and m["simbolos"] else None

    def _cn_m_azar(self, j, m):
        mid = str(m.get("m", ""))[:40]
        conocida = self.cn_caballos() is not None if mid == "caballos" else self._cn_maquina(mid) is not None
        if self.cn_modo(j, "azar") == "no" or not conocida:
            return self._cn_enviar(j, "azar_no", m=mid)
        n = int(self.alm.meta("cn_azar_n", 0) or 0) + 1
        self.alm.poner_meta("cn_azar_n", n)
        semilla = hmac.new(self._cn_secreto.encode("ascii"), ("%s|%d" % (j.cuenta, n)).encode("ascii"), hashlib.sha256).hexdigest()[:32]
        for viejo in sorted(j.cn.azar)[:-3]:                    # se guardan las tres últimas
            j.cn.azar.pop(viejo, None)
        j.cn.azar[n] = {"m": mid, "semilla": semilla, "idx": -1, "gastado": j.cn.gastado, "coste": 0}
        bote = self.cn_botes.get(mid) if self.cn_modo(j, "azar") == "comun" else None
        self._cn_enviar(j, "azar", m=mid, sid=n, semilla=semilla, bote=bote)

    def _cn_azar_premio(self, j, m, n):
        """Repite la tirada con la semilla que se le dio: devuelve lo que pudo cobrar de verdad, o 0."""
        az = m.get("az")
        if not isinstance(az, list) or len(az) < 2:
            self.cn_tel["azar_mal"] += 1
            return 0
        s = j.cn.azar.get(_entero(az[0], -1))
        maq = self._cn_maquina(s["m"]) if s is not None else None
        idx = _entero(az[1], -1)
        if s is None or maq is None or idx <= s["idx"] or idx > s["idx"] + 1000:
            self.cn_tel["azar_mal"] += 1
            return 0
        apuesta, lineas = max(0, _entero(m.get("a"))), max(1, _entero(m.get("l"), 1))
        if apuesta not in [_entero(x) for x in maq.get("apuestas") or []] or (maq.get("modo") == "lineas" and lineas not in [_entero(x) for x in maq.get("lineas") or [1]]):
            self.cn_tel["azar_mal"] += 1
            return 0
        tp = self.cn_techos().get("tragaperras") or {}
        dec = az[2] if len(az) > 2 and isinstance(az[2], list) else None
        r = azar.tirada(s["semilla"], idx, maq, apuesta, lineas, dec, _entero(tp.get("giros_gratis"), 5), _entero(tp.get("doblar_max"), 5))
        if not m.get("gratis"):
            s["coste"] += apuesta * (lineas if maq.get("modo") == "lineas" else 1)
            if j.cn.gastado - s["gastado"] + 1 < s["coste"]:            # no se le ha visto pagar las tiradas que cobra
                self.cn_tel["azar_mal"] += 1
                return 0
        s["idx"] = idx
        if r["bote"]:
            pago = n
            if self.cn_modo(j, "azar") == "comun":
                pago = int(self.cn_botes.get(s["m"], _entero(tp.get("bote_inicial"), 2000)))
                self.cn_botes[s["m"]] = _entero(tp.get("bote_inicial"), 2000)
                self.alm.poner_meta("cn_botes", self.cn_botes)
            pago = min(n, pago, _entero(tp.get("bote_max"), 50000))
        else:
            pago = min(n, int(r["paga"]))
        self.cn_tel["azar_ok" if pago == n else "azar_mal"] += 1
        return pago

    def _cn_m_apuesta(self, j, m):
        """Con el azar en común, cada apuesta a una máquina de bote hace crecer el bote de todos."""
        mid = str(m.get("m", ""))[:40]
        maq = self._cn_maquina(mid)
        if maq is None or maq.get("modo") != "bote" or self.cn_modo(j, "azar") != "comun":
            return
        tp = self.cn_techos().get("tragaperras") or {}
        n = min(max(0, _entero(m.get("n"))), max([_entero(x) for x in maq.get("apuestas") or [0]]))
        self.cn_botes[mid] = min(_entero(tp.get("bote_max"), 50000), float(self.cn_botes.get(mid, _entero(tp.get("bote_inicial"), 2000))) + n * _entero(tp.get("bote_pct"), 5) / 100.0)

    # ------------------------------------------------------------------ lo compartido: agregados y fiestas
    def cn_agregados(self):
        """La demanda de los negocios y el precio del pescado, de 0,8 a 1,2, según lo que han vendido todos esta semana."""
        out = {}
        for f in ("negocios", "pesca"):
            if self.cn_matriz().get(f) != "comun":
                continue
            ref = max(1.0, self.cn_techo_hora(f) * 24 * 7 * max(1, self._cuantos()) * 0.25)
            out[f] = round(max(0.8, min(1.2, 1.2 - 0.4 * self.cn_semana.get(f, 0) / ref)), 3)
        return out

    def cn_fiestas_hoy(self):
        """Con las fiestas en común, el servidor dice a todos qué se celebra hoy (también a un juego anterior, con un aviso)."""
        if self.cn_matriz().get("fiestas") != "comun":
            return
        fi = self.cn_techos().get("fiestas") or {}
        ano = max(1, _entero(fi.get("ano"), 0) or 1)
        nombres = (fi.get("dias") or {}).get(str((self.dia - 1) % ano)) or []
        if not nombres:
            return
        texto = es("Hoy es fiesta en la ciudad: %s.") % ", ".join(str(x)[:60] for x in nombres[:4])
        for j in self.jugadores.values():
            if j.dentro and not j.bot:
                if "contenido" in j.sabe:
                    self._cn_enviar(j, "fiesta", nombres=[str(x)[:60] for x in nombres[:4]])
                self._aviso(j, texto, "notificacion")

    def cn_reglas_hora(self):
        """Con las reglas del mundo en común, el servidor anuncia a todos los sucesos que solo dependen de la hora, la lluvia o
        el día (los mismos para todos): cada juego deja de decirlos por su cuenta."""
        if self.cn_matriz().get("reglas") != "comun":
            return
        hora = int(self.reloj // 60) % 24
        dichas = self.__dict__.setdefault("_cn_reglas_dia", {})
        for r in (self.cn_techos().get("reglas") or [])[:40]:
            if not isinstance(r, dict) or not r.get("texto") or dichas.get(str(r.get("id"))) == self.dia:
                continue
            si = r.get("si") if isinstance(r.get("si"), dict) else {}
            if hora != _entero(si.get("hora"), _entero(r.get("a_las"), 9)):
                continue
            if "lluvia" in si and bool(si["lluvia"]) != bool(self.lluvia):
                continue
            if "noche" in si and bool(si["noche"]) != (hora < 7 or hora >= 21):
                continue
            if "dia_ano" in r and (self.dia - 1) % max(1, _entero(r.get("ano"), 1)) != _entero(r["dia_ano"]):
                continue
            dichas[str(r.get("id"))] = self.dia
            for j in self.jugadores.values():
                if j.dentro and not j.bot and self.cn_modo(j, "reglas") == "comun":
                    self._cn_enviar(j, "suceso", id=str(r.get("id", ""))[:40], texto=str(r["texto"])[:300])
