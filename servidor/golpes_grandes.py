"""Los golpes grandes preparados en grupo, en el servidor (issue 171, apartado 3.4). Es parte de Servidor (nucleo.py), como
mixin, a través de Contenido. Usan el contrato de las escenas privadas (instancias.py): mientras dura, nadie más entra, y
quien está dentro está a salvo de los demás jugadores.

- Quien lo prepara está en la puerta de un local con caja y propone el golpe a los de su grupo o su banda que tiene al
  lado, cada uno con su papel. El servidor comprueba el local, la distancia, cuántos son (la opción golpe_grupo_min y el
  tope de las escenas privadas), la espera desde el último golpe en ese local y de cada uno, y que nadie esté en otra
  escena. Cada uno dice si se apunta; cuando todos dicen que sí, el servidor abre la escena y le da un número.
- El botín lo valora el servidor al abrirla: la caja de ese tipo de local en los datos (techos["golpes"]), por la opción
  golpe_botin_pct. Lo que diga el juego no cuenta.
- El juego de quien lo lleva juega el golpe y va diciendo sus fases (entrada, control, caja, huida), que el servidor guarda
  como puntos de control y cuenta a los demás. Solo da el botín si se ha llegado a la huida y ha pasado el tiempo mínimo
  (golpe_segundos_min): entonces lo reparte a partes iguales, como un ingreso justificado de la fuente «golpes», también a
  quien se ha desconectado por el camino (lo recibe al volver).
- La búsqueda: la del local, con una estrella menos si alguien hacía de vigilante; con la policía del servidor la sube él, y
  si no, se la dice al juego de cada uno. Sale bien o mal, el local y cada uno quedan en espera (golpe_espera_minutos).
- Si sale mal (la policía, el botín perdido, todos caídos, detenido), se acaba sin botín y con la búsqueda. Si quien lo
  lleva se va o se cae el servidor, la escena espera a que vuelva (instancia_minutos); si vuelve con el golpe aún en
  marcha, sigue desde su último punto; si no, se cierra sin botín ni búsqueda, se apunta en la auditoría y se dice a todos,
  también a quien no estaba (al volver). Nunca se queda colgada.

Mensajes {"t": "cn", "que": "golpe", "op": crear | responder | fase | fin | salir}. Solo la biblioteca de serie.
"""
import math
import time

from .idioma import es, tr
from .policia import UMBRAL

FASES = ("entrada", "control", "caja", "huida")
FINALES = ("ok", "policia", "perdido", "caidos", "detenido", "fallo", "cortado")
PAPELES_DE_SERIE = ("conductor", "vigilante", "escolta", "caja", "tirador")
# Si el mundo no trae las cajas de los locales (uno de un juego anterior a la 1.8.7): el banco y poco más.
LOCALES_DE_SERIE = {"banco": {"minimo": 7000, "maximo": 13000, "busqueda": 4}, "joyeria": {"minimo": 1500, "maximo": 4000, "busqueda": 4},
                    "casino": {"minimo": 3000, "maximo": 7000, "busqueda": 4}, "armeria": {"minimo": 900, "maximo": 2600, "busqueda": 3}}
METROS_LOCAL = 40.0               # lo lejos de la puerta del local que se puede estar al prepararlo
METROS_GRUPO = 30.0
PROPUESTA_SEGUNDOS = 90


def _entero(v, defecto=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return defecto


def _si(v):
    return str(v).strip().lower() in ("si", "sí", "1", "true", "yes")


class GolpesGrandes:
    """Mixin de Servidor."""

    def golpes_iniciar(self):
        self.gg_prop = {}                                     # por cuenta de quien lo propone: la propuesta que espera respuesta
        e = self.alm.meta("golpes_espera", {}) or {}
        self.gg_espera = e if isinstance(e, dict) else {}     # "l:<lugar>" o "c:<cuenta>": hasta cuándo (reloj de verdad)
        a = self.alm.meta("golpes_avisos", {}) or {}
        self.gg_avisos = a if isinstance(a, dict) else {}     # por cuenta: lo que se le dirá al volver

    def golpes_activos(self):
        return _si(self.cfg.get("golpes_grandes", "si"))

    def _gg_guardar(self):
        self.alm.poner_meta("golpes_espera", self.gg_espera)
        self.alm.poner_meta("golpes_avisos", self.gg_avisos)
        self.instancias_guardar()
        self.alm.guardar()

    def golpes_publico(self):
        """Lo que va en el perfil del contenido: si hay golpes grandes y el taller de las bandas, y cuántos hacen falta."""
        return {"golpes": self.golpes_activos(), "taller": self.arsenal_activo(), "grupo_min": int(self.cfg.get("golpe_grupo_min", 2)),
                "espera": int(self.cfg.get("golpe_espera_minutos", 60))}

    # ------------------------------------------------------------------ los datos
    def _gg_datos(self):
        g = self.cn_techos().get("golpes") or {}
        locales = g.get("locales") if isinstance(g.get("locales"), dict) and g.get("locales") else LOCALES_DE_SERIE
        papeles = tuple(str(x) for x in (g.get("papeles") or PAPELES_DE_SERIE))[:12]
        return locales, papeles

    def _gg_lugar(self, mapa, lid):
        locales, _ = self._gg_datos()
        for l in (self.mundo.get("mapas") or {}).get(mapa, {}).get("lugares") or []:
            if isinstance(l, dict) and l.get("id") == lid and l.get("tipo") in locales:
                return l
        return None

    def _gg_falta(self, clave):
        """Minutos que faltan para que acabe esa espera, o 0."""
        hasta = float(self.gg_espera.get(clave, 0) or 0)
        return max(0, int(math.ceil((hasta - self.ahora()) / 60.0)))

    def _gg_relacion(self, j, o):
        return (o.grupo is not None and o.grupo == j.grupo) or (o.banda is not None and o.banda == j.banda)

    # ------------------------------------------------------------------ los mensajes
    def _cn_m_golpe(self, j, m):
        op = str(m.get("op", ""))[:12]
        if op == "crear":
            return self._gg_crear(j, m)
        if op == "responder":
            return self._gg_responder(j, m)
        ins = self.cn_ins.get(_entero(m.get("id"), -1))
        if ins is None or ins.get("tipo") != "golpe" or j.cuenta not in ins["miembros"]:
            return self._cn_enviar(j, "golpe_no", id=m.get("id"), motivo=es("Ese golpe ya no está en marcha."))
        if op == "fase":
            return self._gg_fase(ins, j, m)
        if op == "fin":
            if j.cuenta != ins["lider"]:
                return None
            res = m.get("res") if m.get("res") in FINALES else "fallo"
            return self._gg_fin(ins, res)
        if op == "salir":
            return self._gg_salir(ins, j)
        return None

    def _gg_crear(self, j, m):
        def no(motivo, *huecos):
            self._cn_enviar(j, "golpe_no", motivo=motivo % huecos if huecos else motivo)
        if not self.golpes_activos():
            return no(es("En este servidor no hay golpes grandes: quien lo lleva los tiene apagados."))
        if self.cn_modo(j, "delitos") == "no":
            return no(es("En este servidor los delitos por tu cuenta están apagados, y con ellos los golpes grandes."))
        if j.mapa is None:
            return no(es("Ese local no tiene caja que llevarse."))
        l = self._gg_lugar(j.mapa, str(m.get("lugar", ""))[:40])
        if l is None:
            return no(es("Ese local no tiene caja que llevarse."))
        if math.hypot(j.x - float(l.get("x", 0)), j.y - float(l.get("y", 0))) > METROS_LOCAL:
            return no(es("Para preparar el golpe tienes que estar en la puerta del local."))
        if self.instancias_cuantas() >= int(self.cfg["instancias_max"]):
            return no(es("Ahora mismo hay demasiadas escenas privadas en marcha en el servidor. Prueba dentro de un rato."))
        if self.instancia_de(j) is not None or self._gg_prop_de(j.cuenta) is not None:
            return no(es("Ya estás en una escena privada."))
        falta = self._gg_falta("l:" + l["id"])
        if falta:
            return no(es("Este local sigue en alerta por el último golpe: faltan %d minutos."), falta)
        falta = self._gg_falta("c:%d" % j.cuenta)
        if falta:
            return no(es("Aún no ha pasado bastante desde tu último golpe grande: faltan %d minutos."), falta)
        ahora = time.monotonic()
        if any(ahora - t < 30 for t in j.golpeado.values()) or any(ahora - t < 30 for t in j.agredio.values()):
            return no(es("Vienes de una pelea: hasta que pase medio minuto no puedes empezar una escena privada."))
        con = []
        for ident in (m.get("con") or [])[:16]:
            o = self.jugadores.get(_entero(ident, -1))
            if o is None or not o.dentro or o is j or o.cuenta is None or o.cn is None or o.bot or o in con:
                continue
            if not self._gg_relacion(j, o):
                return no(es("%s no va en tu grupo ni en tu banda."), o.nombre)
            if o.mapa != j.mapa or o.dist(j) > METROS_GRUPO:
                return no(es("%s está demasiado lejos para entrar contigo."), o.nombre)
            if self.instancia_de(o) is not None or self._gg_prop_de(o.cuenta) is not None:
                return no(es("%s ya está en otra escena privada."), o.nombre)
            if self.cn_modo(o, "delitos") == "no":
                return no(es("%s no juega los delitos en línea: no puede entrar en un golpe."), o.nombre)
            if self._gg_falta("c:%d" % o.cuenta):
                return no(es("%s dio otro golpe grande hace poco: aún no puede."), o.nombre)
            con.append(o)
        n = len(con) + 1
        minimo = int(self.cfg.get("golpe_grupo_min", 2))
        if n < minimo:
            return no(es("Para un golpe grande hacen falta %d personas como poco, de tu grupo o de tu banda, a tu lado."), minimo)
        if n > int(self.cfg["instancia_grupo_max"]):
            return no(es("En una escena privada caben %d como mucho."), int(self.cfg["instancia_grupo_max"]))
        _, papeles = self._gg_datos()
        pedidos = m.get("papeles") if isinstance(m.get("papeles"), dict) else {}
        reparto, libres = {j.cuenta: "jefe"}, [p for p in papeles]
        for o in con:
            quiere = str(pedidos.get(str(o.id), ""))[:20]
            if quiere in papeles and (quiere in libres or quiere == "escolta"):
                reparto[o.cuenta] = quiere
            else:
                reparto[o.cuenta] = libres[0] if libres else "escolta"
            if reparto[o.cuenta] in libres and reparto[o.cuenta] != "escolta":
                libres.remove(reparto[o.cuenta])
        prop = {"lider": j.cuenta, "cuentas": [j.cuenta] + [o.cuenta for o in con], "si": [j.cuenta], "papeles": reparto, "lugar": l["id"],
                "mapa": j.mapa, "hasta": ahora + PROPUESTA_SEGUNDOS}
        self.gg_prop[j.cuenta] = prop
        nombres = [o.nombre for o in con]
        for o in con:
            self._cn_enviar(o, "golpe_propuesta", lider=j.nombre, lider_id=j.id, lugar=l["id"], nombre=l.get("nombre", ""), papel=reparto[o.cuenta],
                            miembros=[j.nombre] + nombres, segundos=PROPUESTA_SEGUNDOS)
        self._cn_enviar(j, "golpe_espera", faltan=nombres, segundos=PROPUESTA_SEGUNDOS)

    def _gg_prop_de(self, cuenta):
        return next((p for p in self.gg_prop.values() if cuenta in p["cuentas"]), None)

    def _gg_responder(self, j, m):
        prop = self._gg_prop_de(j.cuenta)
        if prop is None or j.cuenta == prop["lider"]:
            return self._cn_enviar(j, "golpe_no", motivo=es("Esa propuesta de golpe ya no vale."))
        if not m.get("si"):
            return self._gg_cancelar(prop, es("%s no se apunta al golpe.") % j.nombre)
        if j.cuenta not in prop["si"]:
            prop["si"].append(j.cuenta)
        if set(prop["si"]) >= set(prop["cuentas"]):
            self._gg_empezar(prop)

    def _gg_cancelar(self, prop, motivo):
        self.gg_prop.pop(prop["lider"], None)
        for o in list(self.jugadores.values()):
            if o.dentro and o.cuenta in prop["cuentas"] and getattr(o, "cn", None) is not None:
                self._cn_enviar(o, "golpe_no", motivo=motivo)

    def _gg_empezar(self, prop):
        """Todos dicen que sí: se comprueba otra vez que siguen ahí y se abre la escena, con el botín ya valorado."""
        self.gg_prop.pop(prop["lider"], None)
        gente = []
        for cuenta in prop["cuentas"]:
            o = next((x for x in self.jugadores.values() if x.dentro and x.cuenta == cuenta), None)
            if o is None:
                return self._gg_cancelar(prop, es("Alguien del golpe se ha ido: se queda en nada."))
            gente.append(o)
        lider = gente[0]
        l = self._gg_lugar(prop["mapa"], prop["lugar"])
        if l is None or lider.mapa != prop["mapa"] or any(o.mapa != lider.mapa or o.dist(lider) > METROS_GRUPO * 1.5 for o in gente[1:]):
            return self._gg_cancelar(prop, es("El grupo se ha separado mientras se decidía: el golpe se queda en nada."))
        locales, _ = self._gg_datos()
        caja = locales.get(l["tipo"]) or {}
        base = self.rng.randint(*sorted((max(0, _entero(caja.get("minimo"), 1000)), max(0, _entero(caja.get("maximo"), 3000)))))
        botin = int(base * int(self.cfg.get("golpe_botin_pct", 150)) / 100)
        estrellas = max(1, min(len(UMBRAL), _entero(caja.get("busqueda"), 3)))
        n = int(self.alm.meta("ins_n", 0) or 0) + 1
        self.alm.poner_meta("ins_n", n)
        ins = {"id": n, "tipo": "golpe", "lider": lider.cuenta, "miembros": [o.cuenta for o in gente], "sesiones": [o.id for o in gente],
               "creada": self.ahora(), "estado": "activa", "techo_botin": botin // len(gente), "delito_max": float(estrellas), "punto": 0, "t_punto": 0,
               "lugar": l["id"], "golpe": {"botin": botin, "estrellas": estrellas, "papeles": {str(k): v for k, v in prop["papeles"].items()}, "fase": -1,
                                           "t_fase": self.ahora(), "nombre": l.get("nombre", ""), "local": l["tipo"]}}
        self.cn_ins[n] = ins
        self.cn_tel["instancias"] += 1
        espera = self.ahora() + 60.0 * int(self.cfg.get("golpe_espera_minutos", 60))
        self.gg_espera["l:" + l["id"]] = espera
        for o in gente:
            self.gg_espera["c:%d" % o.cuenta] = espera
        self._gg_guardar()
        reparto = [[o.nombre, prop["papeles"].get(o.cuenta, "escolta")] for o in gente]
        for o in gente:
            self._cn_enviar(o, "golpe_ok", id=n, lugar=l["id"], nombre=l.get("nombre", ""), lider=lider.nombre, lider_id=lider.id, lo_llevas=o is lider,
                            papel=prop["papeles"].get(o.cuenta, "escolta"), papeles=reparto, estrellas=estrellas,
                            segundos=int(self.cfg.get("golpe_segundos_min", 45)))
        self.log(tr("Golpe grande %d en %s: %d personas, botín valorado en %d euros.") % (n, l["id"], len(gente), botin))

    def _gg_fase(self, ins, j, m):
        """Un punto de control: la fase a la que ha llegado el golpe. Solo hacia delante, y solo quien lo lleva."""
        g = ins["golpe"]
        fase = m.get("fase")
        if j.cuenta != ins["lider"] or fase not in FASES or FASES.index(fase) <= int(g.get("fase", -1)):
            return
        g["fase"], g["t_fase"] = FASES.index(fase), self.ahora()
        self.instancias_guardar()
        for o in self.jugadores.values():
            if o.dentro and o.cuenta in ins["miembros"] and o is not j and getattr(o, "cn", None) is not None:
                self._cn_enviar(o, "golpe_fase", id=ins["id"], fase=fase)

    def _gg_salir(self, ins, j):
        if j.cuenta == ins["lider"]:
            return self._gg_cerrar(ins, "abandonada")
        ins["miembros"] = [c for c in ins["miembros"] if c != j.cuenta]
        ins["sesiones"] = [s for s in ins.get("sesiones", []) if s != j.id]
        self.instancias_guardar()
        self._cn_enviar(j, "golpe_fin", id=ins["id"], res="fuera", reparto=0, estrellas=0)
        return None

    def _gg_fin(self, ins, res):
        """Acaba el golpe: el botín que valoró el servidor, si se ha ganado; la búsqueda, si ha saltado la alarma."""
        g = ins["golpe"]
        if res == "cortado":
            return self._gg_cerrar(ins, "cortado")
        if res == "ok" and (int(g.get("fase", -1)) < FASES.index("huida") or self.ahora() - float(ins["creada"]) < int(self.cfg.get("golpe_segundos_min", 45))):
            res = "no_vale"
            self.log(tr("El golpe grande %d se da por acabado demasiado pronto o sin llegar a la huida: no se paga.") % ins["id"])
        n = max(1, len(ins["miembros"]))
        parte = g["botin"] // n if res == "ok" else 0
        estrellas = int(g.get("estrellas", 3))
        if any(v == "vigilante" for v in (g.get("papeles") or {}).values()):
            estrellas = max(1, estrellas - 1)                 # quien vigila os da ventaja con la policía
        for cuenta in ins["miembros"]:
            o = next((x for x in self.jugadores.values() if x.dentro and x.cuenta == cuenta), None)
            if parte > 0:
                if o is not None:
                    self._ins_pagar(o, "golpes", parte)
                else:                                          # se cayó por el camino: lo recibe al volver
                    libro = self.alm.privado(cuenta)
                    libro["liberar"] = int(libro.get("liberar", 0) or 0) + parte
                    self.alm.poner_privado(cuenta, libro)
            if o is None:
                self._gg_avisar(cuenta, self._gg_texto(res, parte, g))
                continue
            sube = 0
            if self._po_activo() and o.mapa is not None:
                o.puntos = min(60.0, max(o.puntos, float(UMBRAL[estrellas - 1])))
                self._po_nivel(o, "delito")
            else:
                sube = estrellas
            self._cn_enviar(o, "golpe_fin", id=ins["id"], res=res, reparto=parte, estrellas=sube, botin=g["botin"] if res == "ok" else 0)
        self.alm.apuntar_liquidacion("ins:%d" % ins["id"], ins["lider"], self.ahora(), "ins:golpe:" + res, g["botin"], 0, parte * n, g["botin"],
                                     g["botin"] - parte * n, 0.0, 0)
        self.cn_ins.pop(ins["id"], None)
        self._gg_guardar()
        return None

    def _gg_cerrar(self, ins, res):
        """Un golpe que nadie ha acabado (quien lo llevaba se ha ido o se ha cortado): sin botín ni búsqueda, a todos se les
        dice, también a quien no está, y queda apuntado. La espera del local y de cada uno sigue."""
        g = ins.get("golpe") or {}
        for cuenta in ins["miembros"]:
            o = next((x for x in self.jugadores.values() if x.dentro and x.cuenta == cuenta), None)
            if o is not None and getattr(o, "cn", None) is not None:
                self._cn_enviar(o, "golpe_fin", id=ins["id"], res=res, reparto=0, estrellas=0, botin=0)
            elif o is None:
                self._gg_avisar(cuenta, self._gg_texto(res, 0, g))
        self.alm.apuntar_liquidacion("ins:%d" % ins["id"], ins["lider"], self.ahora(), "ins:golpe:" + res, int(g.get("botin", 0)), 0, 0, int(g.get("botin", 0)),
                                     int(g.get("botin", 0)), 0.0, 0)
        self.log(tr("El golpe grande %d (%s) se cierra sin acabar: %s.") % (ins["id"], ins.get("lugar", ""), res))
        self.cn_ins.pop(ins["id"], None)
        self._gg_guardar()

    @staticmethod
    def _gg_texto(res, parte, g):
        nombre = g.get("nombre", "")
        if res == "ok":
            return es("El golpe grande en %s salió bien mientras no estabas: te tocan %d euros.") % (nombre, parte)
        if res in ("caducada", "abandonada", "cortado"):
            return es("El golpe grande en %s se quedó a medias y se ha dado por perdido: sin botín y sin búsqueda.") % nombre
        return es("El golpe grande en %s salió mal mientras no estabas: no hay botín.") % nombre

    def _gg_avisar(self, cuenta, texto):
        self.gg_avisos[str(cuenta)] = (list(self.gg_avisos.get(str(cuenta)) or []) + [texto])[-5:]

    # ------------------------------------------------------------------ entrar, salir y caducar
    def golpes_entra(self, j):
        for texto in self.gg_avisos.pop(str(j.cuenta), None) or []:
            self._aviso(j, texto, "notificacion")
        self.alm.poner_meta("golpes_avisos", self.gg_avisos)

    def golpes_sale(self, j):
        """Se va: si proponía o esperaba un golpe, la propuesta se queda en nada; si llevaba uno en marcha, los demás lo saben."""
        prop = self._gg_prop_de(j.cuenta)
        if prop is not None:
            self._gg_cancelar(prop, es("%s se ha ido: el golpe se queda en nada.") % j.nombre)
        for ins in self.cn_ins.values():
            if ins.get("tipo") == "golpe" and ins["estado"] == "activa" and ins["lider"] == j.cuenta:
                for o in self.jugadores.values():
                    if o.dentro and o is not j and o.cuenta in ins["miembros"] and getattr(o, "cn", None) is not None:
                        self._cn_enviar(o, "golpe_pausa", id=ins["id"], quien=j.nombre, minutos=int(self.cfg["instancia_minutos"]))

    def golpes_paso(self):
        """Cada medio minuto: las propuestas a las que nadie contesta caducan."""
        ahora = time.monotonic()
        for prop in list(self.gg_prop.values()):
            if ahora > prop["hasta"]:
                self._gg_cancelar(prop, es("Nadie ha contestado a tiempo: el golpe se queda en nada."))

    def golpes_texto(self):
        golpes = [i for i in self.cn_ins.values() if i.get("tipo") == "golpe"]
        if not golpes:
            return tr("No hay ningún golpe grande en marcha.")
        return "; ".join(tr("golpe %d en %s, %d personas, fase %s, %s") % (i["id"], i.get("lugar", ""), len(i["miembros"]), FASES[max(0, int(i["golpe"].get("fase", -1)))],
                                                                          {"activa": tr("activa"), "recuperable": tr("por recuperar")}.get(i["estado"], i["estado"]))
                         for i in golpes) + "."
