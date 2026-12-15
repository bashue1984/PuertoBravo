"""Las escenas privadas (issue 154, apartado 5): un robo en una casa, un trabajo turbio, los bajos fondos o una de las
Historias de la ciudad, solo o con tu grupo, sin que nadie más entre. Es parte de Servidor (nucleo.py), como mixin.

El juego de cada uno pone la escena; el servidor le da un número, la vigila y decide lo que vale lo que sale de ella:
- mientras dura, quien está dentro está a salvo como en una escena por partes (ni hiere ni le hieren) y el servidor no
  pone en ella tráfico, gente ni policía: los demás le ven entrar por una puerta y volver a salir;
- un punto de control por minuto como mucho, con lo que lleva el botín;
- al acabar, el servidor reconoce como mucho el techo de ese tipo de escena por cada uno, lo reparte a partes iguales por el
  mismo camino que los encargos repetibles y aplica la búsqueda, con su tope; si el tipo tiene precios en los datos (los
  bajos fondos), el botín lo valora él con lo que dice el juego que se lleva (arbitro.cn_valorar), no con lo que declara;
- si se cae el servidor o el juego, la escena se guarda y se puede recuperar al volver; si caduca, se reconoce el último
  punto, sin búsqueda, y queda en la auditoría. Si se va quien la empezó, se abandona sin botín.

Mensajes {"t": "cn", "que": "ins", "op": crear | punto | fin | salir}. Solo la biblioteca de serie.
"""
import time

from .idioma import es, tr

# Cada tipo de escena: su capacidad, la fuente con la que se cuenta su dinero y, si el mundo no dice otra cosa, lo más que
# da su botín por persona y los puntos de búsqueda que puede subir.
TIPOS = {"robo_casa": ("delitos", "robo_casas", 6000, 6.0), "turbio": ("delitos", "trabajos_turbios", 5000, 4.0),
         "bajos_fondos": ("delitos", "bajos_fondos", 6000, 5.0), "historia": ("historias", "historias", 8000, 4.0),
         "joyeria": ("delitos", "joyeria", 12000, 8.0)}
METROS_GRUPO = 30.0


def _entero(v, defecto=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return defecto


class Instancias:
    """Mixin de Servidor."""

    def instancias_iniciar(self):
        self.cn_ins = {}
        ahora = self.ahora()
        try:
            for ins in list(self.alm.meta("instancias", []) or []):
                if isinstance(ins, dict) and ins.get("id") is not None:
                    ins["estado"] = "recuperable"                 # el servidor se paró con ella a medias
                    ins["plazo"] = ahora + 60.0 * int(self.cfg["instancia_minutos"])
                    ins["sesiones"] = []
                    self.cn_ins[int(ins["id"])] = ins
        except (TypeError, ValueError, KeyError):
            self.cn_ins = {}

    def instancias_guardar(self):
        self.alm.poner_meta("instancias", list(self.cn_ins.values()))

    def instancias_cuantas(self):
        return sum(1 for i in self.cn_ins.values() if i["estado"] == "activa")

    def instancia_de(self, j):
        """El número de la escena privada en la que está ahora, o None."""
        if j.cuenta is None or not self.cn_ins:
            return None
        for ins in self.cn_ins.values():
            if ins["estado"] == "activa" and j.cuenta in ins["miembros"] and j.id in ins.get("sesiones", ()):
                return ins["id"]
        return None

    def _ins_techo(self, tipo):
        suyo = ((self.cn_techos().get("instancias") or {}).get(tipo) or {})
        base = TIPOS[tipo]
        return max(0, _entero(suyo.get("botin"), base[2])), max(0.0, float(suyo.get("delito", base[3]) or base[3]))

    def _ins_aviso(self, ins, que, **mas):
        for j in self.jugadores.values():
            if j.dentro and j.cuenta in ins["miembros"] and j.cn is not None:
                self._cn_enviar(j, que, id=ins["id"], tipo=ins["tipo"], **mas)

    # ------------------------------------------------------------------ mensajes
    def _cn_m_ins(self, j, m):
        op = m.get("op")
        if op == "crear":
            return self._ins_crear(j, m)
        ins = self.cn_ins.get(_entero(m.get("id"), -1))
        if ins is None or j.cuenta not in ins["miembros"]:
            return self._cn_enviar(j, "ins_no", id=m.get("id"), motivo=es("Esa escena ya no existe."))
        if ins["tipo"] not in TIPOS:                            # un golpe grande va por sus mensajes (golpes_grandes.py)
            return self._cn_m_golpe(j, dict(m, op="salir")) if op in ("salir", "abandonar") else None
        if op == "punto":
            if self.ahora() - ins.get("t_punto", 0) >= 60:
                ins["t_punto"] = self.ahora()
                ins["punto"] = max(0, min(_entero(m.get("valor")), ins["techo_botin"] * len(ins["miembros"])))
        elif op == "fin":
            self._ins_fin(ins, j, m)
        elif op in ("salir", "abandonar"):
            if j.cuenta == ins["lider"]:
                self._ins_quitar(ins, "abandonada")
            else:
                ins["miembros"] = [c for c in ins["miembros"] if c != j.cuenta]
                ins["sesiones"] = [s for s in ins.get("sesiones", []) if s != j.id]
                self._cn_enviar(j, "ins_fin", id=ins["id"], tipo=ins["tipo"], res="fuera", reparto=0)

    def _ins_crear(self, j, m):
        tipo = str(m.get("tipo", ""))[:30]

        def no(motivo):
            self._cn_enviar(j, "ins_no", tipo=tipo, motivo=motivo)
        if tipo not in TIPOS or self.cn_modo(j, TIPOS[tipo][0]) == "no":
            return no(es("En este servidor no se hacen escenas privadas de ese tipo."))
        if self.instancias_cuantas() >= int(self.cfg["instancias_max"]):
            return no(es("Ahora mismo hay demasiadas escenas privadas en marcha en el servidor. Prueba dentro de un rato."))
        if self.instancia_de(j) is not None:
            return no(es("Ya estás en una escena privada."))
        ahora = time.monotonic()
        if any(ahora - t < 30 for t in j.golpeado.values()) or any(ahora - t < 30 for t in j.agredio.values()):
            return no(es("Vienes de una pelea: hasta que pase medio minuto no puedes empezar una escena privada."))
        con = []
        for ident in (m.get("con") or [])[:16]:
            o = self.jugadores.get(_entero(ident, -1))
            if o is None or not o.dentro or o is j or o.cuenta is None or o.cn is None:
                continue
            if o.grupo is None or o.grupo != j.grupo:
                return no(es("%s no va en tu grupo.") % o.nombre)
            if o.mapa != j.mapa or o.dist(j) > METROS_GRUPO:
                return no(es("%s está demasiado lejos para entrar contigo.") % o.nombre)
            if self.instancia_de(o) is not None:
                return no(es("%s ya está en otra escena privada.") % o.nombre)
            con.append(o)
        if len(con) + 1 > int(self.cfg["instancia_grupo_max"]):
            return no(es("En una escena privada caben %d como mucho.") % int(self.cfg["instancia_grupo_max"]))
        n = int(self.alm.meta("ins_n", 0) or 0) + 1
        self.alm.poner_meta("ins_n", n)
        techo, delito = self._ins_techo(tipo)
        ins = {"id": n, "tipo": tipo, "lider": j.cuenta, "miembros": [j.cuenta] + [o.cuenta for o in con], "sesiones": [j.id] + [o.id for o in con],
               "creada": self.ahora(), "estado": "activa", "techo_botin": techo, "delito_max": delito, "punto": 0, "t_punto": 0,
               "lugar": str(m.get("lugar", ""))[:40]}
        self.cn_ins[n] = ins
        self.cn_tel["instancias"] += 1
        self.instancias_guardar()
        self._ins_aviso(ins, "ins_ok", techo=techo, miembros=[o.nombre for o in [j] + con])

    def _ins_fin(self, ins, j, m):
        """Acaba la escena: el botín, con su techo, a partes iguales; y la búsqueda, con la suya."""
        valor = max(0, _entero(m.get("valor")))
        valorado = self.cn_valorar(ins["tipo"], m.get("botin"))
        if valorado is not None:
            valor = min(valor, valorado)
            self.cn_tel["botin_valorado"] += 1
        n = max(1, len(ins["miembros"]))
        reconoce = min(valor, ins["techo_botin"] * n)
        parte = reconoce // n
        fuente = TIPOS[ins["tipo"]][1]
        try:
            delito = max(0.0, min(float(m.get("delito", 0) or 0), ins["delito_max"]))
        except (TypeError, ValueError):
            delito = 0.0
        for o in list(self.jugadores.values()):
            if not o.dentro or o.cuenta not in ins["miembros"]:
                continue
            if parte > 0:
                self._ins_pagar(o, fuente, parte)
            if delito > 0 and self._po_activo() and o.mapa is not None:
                o.puntos = min(60.0, o.puntos + self.cn_delito(o, fuente, delito))
                self._po_nivel(o, "delito")
        self.alm.apuntar_liquidacion("ins:%d" % ins["id"], ins["lider"], self.ahora(), "ins:" + ins["tipo"], valor, 0, reconoce,
                                     ins["techo_botin"] * n, valor - reconoce, 0.0, 0)
        self._ins_aviso(ins, "ins_fin", res=str(m.get("res", "ok"))[:20], reparto=parte, delito=delito)
        self._ins_quitar(ins, None)

    def _ins_pagar(self, o, fuente, euros):
        """Lo que le toca a cada uno entra como un ingreso justificado (y, si está retenido, a depósito)."""
        if str(self.cfg["economia"]).lower() not in ("si", "sí") or o.bot:
            return
        libro = self.alm.privado(o.cuenta)
        if libro.get("retener"):
            libro["retenido"] = int(libro.get("retenido", 0) or 0) + euros
            self.alm.poner_privado(o.cuenta, libro)
            return
        o.fiado.append([time.monotonic(), euros])
        ing = self.cn_ing.setdefault(o.cuenta, {})
        ing[fuente] = ing.get(fuente, 0) + euros

    def _ins_quitar(self, ins, res):
        self.cn_ins.pop(ins["id"], None)
        if res is not None:
            self._ins_aviso(ins, "ins_fin", res=res, reparto=0)
        self.instancias_guardar()

    # ------------------------------------------------------------------ entrar, salir y caducar
    def instancias_entra(self, j):
        for ins in self.cn_ins.values():
            if ins["estado"] == "recuperable" and j.cuenta in ins["miembros"]:
                ins["sesiones"] = [s for s in ins.get("sesiones", []) if s in self.jugadores] + [j.id]
                if j.cuenta == ins["lider"]:
                    ins["estado"] = "activa"
                    ins["creada"] = self.ahora()
                self._cn_enviar(j, "recuperar", id=ins["id"], tipo=ins["tipo"], punto=ins.get("punto", 0), lider=j.cuenta == ins["lider"])

    def instancias_sale(self, j):
        for ins in self.cn_ins.values():
            if ins["estado"] == "activa" and j.cuenta in ins["miembros"] and j.id in ins.get("sesiones", ()):
                ins["sesiones"] = [s for s in ins["sesiones"] if s != j.id]
                if j.cuenta == ins["lider"]:
                    ins["estado"] = "recuperable"
                    ins["plazo"] = self.ahora() + 60.0 * int(self.cfg["instancia_minutos"])
        self.instancias_guardar()

    def instancias_paso(self):
        ahora = self.ahora()
        dura = 60.0 * int(self.cfg["instancia_minutos"])
        for ins in list(self.cn_ins.values()):
            caduca = (ins["estado"] == "activa" and ahora - ins["creada"] > dura) or (ins["estado"] == "recuperable" and ahora > ins.get("plazo", 0))
            if caduca:
                self._ins_caducar(ins)

    def _ins_caducar(self, ins):
        """Una escena que nadie ha acabado: se reconoce su último punto de control, sin búsqueda, y queda apuntado."""
        if ins["tipo"] not in TIPOS:                            # un golpe grande se cierra sin botín (golpes_grandes.py)
            return self._gg_cerrar(ins, "caducada")
        n = max(1, len(ins["miembros"]))
        parte = min(int(ins.get("punto", 0)), ins["techo_botin"] * n) // n
        fuente = TIPOS[ins["tipo"]][1]
        for cuenta in ins["miembros"]:
            o = next((x for x in self.jugadores.values() if x.dentro and x.cuenta == cuenta), None)
            if parte <= 0:
                continue
            libro = self.alm.privado(cuenta)
            if o is not None and not libro.get("retener"):
                self._cn_dar_liberado(o, parte)              # se le da ya, como algo que le da el servidor
                ing = self.cn_ing.setdefault(cuenta, {})
                ing[fuente] = ing.get(fuente, 0) + parte
            elif o is not None:
                self._ins_pagar(o, fuente, parte)            # retenido: va a depósito
            else:
                libro["liberar"] = int(libro.get("liberar", 0) or 0) + parte
                self.alm.poner_privado(cuenta, libro)
        self.alm.apuntar_liquidacion("ins:%d" % ins["id"], ins["lider"], self.ahora(), "ins:" + ins["tipo"], int(ins.get("punto", 0)), 0, parte * n,
                                     ins["techo_botin"] * n, 0, 0.0, 0)
        self.log(tr("La escena privada %d (%s) ha caducado: se reconoce su último punto, %d euros.") % (ins["id"], ins["tipo"], parte * n))
        self._ins_quitar(ins, "caducada")

    def instancias_texto(self):
        if not self.cn_ins:
            return tr("No hay ninguna escena privada en marcha.")
        return "; ".join(tr("%d, %s, %s, de %d personas, punto %d euros") % (i["id"], i["tipo"], {"activa": tr("activa"), "recuperable": tr("por recuperar")}.get(i["estado"], i["estado"]),
                                                                            len(i["miembros"]), int(i.get("punto", 0))) for i in self.cn_ins.values()) + "."
