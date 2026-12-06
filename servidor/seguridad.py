"""Lo que el servidor no se cree sin más de lo que dice el juego de cada uno (issues 117 y 118).

El juego de siempre se porta bien, pero un juego trucado puede mandar estos mensajes a mano. Aquí está lo que el
servidor comprueba por su cuenta, con márgenes holgados para que a quien juega limpio no le cambie nada:

- La salud: el juego puede bajarla siempre; subirla en mitad de una pelea, solo lo que da curarse de verdad (los
  botiquines que gasta, o un poco cada segundo si su juego no los cuenta). El daño de los demás jugadores lo resta
  también el servidor, con la parte más pequeña que llega a quien está mejor protegido (a cubierto, con resistencia y
  con chaleco), y cuando así llega a cero el servidor da la caída por hecha, la avise su juego o no.
- El movimiento: de una posición a la siguiente no se puede ir más deprisa que el vehículo más rápido, con margen.
  Quien aparece de golpe más lejos queda en el registro. El juego de verdad también lo hace (un taxi, el hospital, un
  truco permitido), así que fuera de una pelea se le deja; en plena pelea, durante un momento no puede atacar ni
  atracar a nadie: así no sirve para perseguir a otro a saltos. Sigue donde dice, para que todos le vean en el mismo
  sitio. Cambiar de localidad no cuenta.
- El arma de un ataque tiene que ser la que lleva, o una que llevaba hace un momento.
- Las misiones de la historia cobran aparte de la ganancia por hora solo unas cuantas por hora y con tiempo entre una y
  otra; los encargos repetibles tienen además un tope de euros por hora entre todos los tipos.
- Quitarse la búsqueda, dar cosas a otro y lo demás que el servidor no puede comprobar va con límite por minuto y queda
  en el registro cuando se pasa.
- La recompensa por la cabeza de quien tumba a un inocente no se puede cobrar entre dos que se turnan.
- La contraseña de entrada: un reto con el número del saludo, y un tope de intentos fallidos por dirección.

Solo usa la biblioteca de serie, como el resto del servidor.
"""
import hashlib
import hmac
import math
import time

from .idioma import es, tr

# ------------------------------------------------------------------ la salud (A4a)
COMBATE_SEG = 20.0          # tras un golpe de otro jugador, tantos segundos «en pelea»
PARTE_MIN = 0.24            # la parte del daño que llega, como poco, a quien juega limpio: a cubierto (0,3) y con toda la resistencia (0,8)
BLINDAJE_SUPUESTO = 100.0   # el chaleco que se le supone a un juego que no dice el suyo (uno anterior a la 1.8.5)
BLINDAJE_MAX = 200.0
CURA_BOTIQUIN = 80.0        # lo que puede subir la salud por cada botiquín gastado en plena pelea (50, más lo que sepa de curas)
CURA_SEG = 2.0              # lo que puede subir cada segundo en plena pelea sin gastar nada
CURA_SEG_ANTIGUO = 6.0      # lo mismo para un juego que no cuenta sus botiquines: un botiquín cada ocho segundos, más o menos
# ------------------------------------------------------------------ el movimiento (A4a)
VEL_MAX = 160.0             # metros por segundo: más que el vehículo más rápido del juego con nitro, de sobra
MARGEN_MOV = 25.0           # metros que se admiten siempre de una posición a otra
DT_MAX = 3.0                # el tiempo entre dos posiciones que cuenta, como mucho
SALTO_SEG = 1.0             # lo que tiene que esperar para atacar quien aparece de golpe lejos de donde estaba
ARMA_RECIENTE = 4.0         # segundos que vale todavía el arma que se acaba de guardar
# ------------------------------------------------------------------ dinero y límites (A3, A4b)
MISION_SEG_MIN = 60.0       # entre dos misiones de la historia cobradas aparte, al menos esto
PAGA_DE_HISTORIA = "_historia"     # cómo se apuntan las misiones de la historia entre los encargos de cada cuenta
PAGA_TOTAL = "_euros"              # y los euros de los encargos repetibles reconocidos en la última hora
POR_MINUTO = {"busqueda_fin": 3, "dar": 20, "dar_arma": 6}
# ------------------------------------------------------------------ recompensas (A6c)
RECOMPENSA_HORAS = 24.0     # quien tumba al mismo inocente otra vez en este tiempo no sube su recompensa
# ------------------------------------------------------------------ la contraseña de entrada (A7a)
INTENTOS_MAX = 5            # intentos fallidos de contraseña o invitación por dirección...
INTENTOS_SEG = 600.0        # ...en este tiempo; después, a esperar


def respuesta_clave(clave, reto, pub):
    """La respuesta al reto de la contraseña de entrada: prueba que se sabe sin mandarla, y no vale para otro reto ni
    para otra identidad. La misma cuenta que hace el juego (juego/red.py)."""
    huella = hashlib.sha256(("puerto-bravo|" + str(clave or "")).encode("utf-8")).hexdigest()
    return hmac.new(huella.encode("ascii"), ("puertobravo-clave|%s|%s" % (reto, pub)).encode("ascii"), hashlib.sha256).hexdigest()


def ident(v):
    """Un identificador de los que trae un mensaje (un número entero o un texto), listo para buscarlo; None si es de otro
    tipo. Un juego trucado puede mandar una lista donde va un número: buscarla en un diccionario tumbaría el mensaje
    (issue 124, C4), y un número enorme no cabe en la base de datos."""
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v if -2 ** 62 < v < 2 ** 62 else None
    if isinstance(v, str):
        return v[:80]
    return None


def _numero(v, minimo, maximo):
    """Un número de un mensaje, entre esos límites; None si no es un número de verdad."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    v = float(v)
    if not math.isfinite(v):
        return None
    return max(minimo, min(maximo, v))


class Seguridad:
    """Mixin del servidor."""

    def seguridad_iniciar(self):
        self.ayudas = {}                  # (cuenta del que ayuda, misión) -> cuándo cobró por ayudar en ella (A3b, B8f)
        self.recompensas = {}             # (quien tumba, a quién) -> cuándo le subió la recompensa por ello (A6c)
        self.intentos = {}                # dirección -> momentos de sus intentos fallidos de contraseña o invitación (A7a)
        ahora = time.time()
        for x in self.alm.meta("ayudas", []) or []:
            if not isinstance(x, list) or len(x) != 3 or any(isinstance(v, (list, dict)) for v in x):
                continue
            if isinstance(x[2], (int, float)) and not isinstance(x[2], bool):
                self.ayudas[(x[0], x[1])] = float(x[2])              # (cuenta, misión, momento): lo de ahora
            else:
                self.ayudas[(x[1], x[2])] = ahora                    # (líder, cuenta, misión): lo de antes de la 1.8.5
        for x in self.alm.meta("recompensas", []) or []:
            try:
                self.recompensas[(int(x[0]), int(x[1]))] = float(x[2])
            except (TypeError, ValueError, IndexError, KeyError):
                continue
        self.encargos = {}
        try:                              # los encargos cobrados en la última hora no se olvidan con un reinicio (B5c)
            mono, pared = time.monotonic(), time.time()
            for cuenta, tipos in dict(self.alm.meta("encargos", {}) or {}).items():
                self.encargos[int(cuenta)] = {str(t): [[mono - (pared - float(x[0])), float(x[1])] if isinstance(x, list) else mono - (pared - float(x))
                                                       for x in lista if (pared - float(x[0] if isinstance(x, list) else x)) < 3600]
                                              for t, lista in dict(tipos).items()}
        except (TypeError, ValueError, AttributeError):
            self.encargos = {}

    def seguridad_guardar(self):
        """Lo que se guarda con todo lo demás. Lo más viejo se va primero, no al azar (B8f)."""
        ahora = time.time()
        ayudas = sorted(self.ayudas.items(), key=lambda kv: kv[1])[-4000:]
        self.alm.poner_meta("ayudas", [[k[0], k[1], t] for k, t in ayudas])
        self.alm.poner_meta("recompensas", [[k[0], k[1], t] for k, t in self.recompensas.items() if ahora - t < 3600 * RECOMPENSA_HORAS])
        mono = time.monotonic()
        encargos = {}
        for cuenta, tipos in self.encargos.items():
            vivos = {}
            for t, lista in tipos.items():
                lista = [[ahora - (mono - x[0]), x[1]] if isinstance(x, list) else ahora - (mono - x) for x in lista
                         if mono - (x[0] if isinstance(x, list) else x) < 3600]
                if lista:
                    vivos[t] = lista
            if vivos:
                encargos[str(cuenta)] = vivos
        self.alm.poner_meta("encargos", encargos)

    # ================================================================ límites por minuto (A4b)
    def por_minuto(self, j, clave, tope=None):
        """¿Puede hacer esto otra vez en este minuto? Si no, queda en el registro (una vez por minuto) y devuelve False."""
        tope = POR_MINUTO.get(clave, 10) if tope is None else tope
        ahora = time.monotonic()
        cuenta = getattr(j, "limites", None)
        if cuenta is None:
            cuenta = j.limites = {}
        lista = [t for t in cuenta.get(clave, []) if ahora - t < 60]
        if len(lista) >= tope:
            cuenta[clave] = lista
            avisado = cuenta.setdefault("_avisado", {})
            if ahora - avisado.get(clave, -1e9) > 60:
                avisado[clave] = ahora
                self.log(tr("%s pasa del límite de «%s» (%d por minuto): no se le hace caso hasta dentro de un rato.") % (j.nombre, clave, tope))
            return False
        lista.append(ahora)
        cuenta[clave] = lista
        return True

    # ================================================================ la salud y el movimiento (A4a)
    def en_pelea(self, j, ahora=None):
        ahora = time.monotonic() if ahora is None else ahora
        return any(ahora - t < COMBATE_SEG for t in j.golpeado.values())

    def seg_salud(self, j, e, dt):
        """La salud que manda su juego. Bajar, siempre; subir en plena pelea, solo lo que se justifica."""
        r = _numero(e.get("sa", j.salud), 0.0, 999.0)
        if r is None:
            raise ValueError(tr("no es un número que valga"))
        bl = _numero(e.get("bl"), 0.0, BLINDAJE_MAX)                 # lo de la 1.8.5: su chaleco y sus botiquines
        bq = e.get("bq") if isinstance(e.get("bq"), int) and not isinstance(e.get("bq"), bool) and 0 <= e.get("bq") <= 10000 else None
        if not self.en_pelea(j):
            j.salud, j.blindaje, j.botiquines = r, bl, bq
            return
        if bl is not None:                                          # en plena pelea el chaleco no crece
            j.blindaje = bl if j.blindaje is None else min(j.blindaje, bl)
        cura = 0.0
        if bq is not None:
            if j.botiquines is not None and bq < j.botiquines:
                cura += CURA_BOTIQUIN * (j.botiquines - bq)
            j.botiquines = bq if j.botiquines is None else min(j.botiquines, bq)
            cura += CURA_SEG * dt
        else:
            cura += CURA_SEG_ANTIGUO * dt
        j.salud = r if r <= j.salud else min(r, j.salud + cura)

    def seg_herir(self, o, dano):
        """Resta a la salud que lleva el servidor el daño de otro jugador: la parte que llega como poco, tras el chaleco.
        A quien se ha ido en plena pelea (no está para protegerse) y a los personajes del servidor, el daño entero."""
        if o.bot or not o.dentro:
            o.salud = max(0.0, o.salud - dano)
            return
        parte = dano * PARTE_MIN
        if o.blindaje is None:                                      # su juego no dice su chaleco: se le supone uno
            o.blindaje = BLINDAJE_SUPUESTO
        para = min(o.blindaje, parte * 0.8)
        o.blindaje -= para
        o.salud = max(0.0, o.salud - (parte - para))

    def seg_caida_propia(self, o, por):
        """Si con lo que lleva el servidor ha llegado a cero, ha caído, lo diga su juego o no. Con los trucos de tu
        personaje permitidos (el de ser invencible es uno de ellos) el servidor no la da por hecha."""
        if o.bot or not o.dentro or o.salud > 0 or str(self.cfg.get("permitir_trucos", "no")) == "personaje":
            return False
        if time.monotonic() - getattr(o, "t_caida", -1e9) < 8:         # acaba de caer: hasta que su juego diga cómo está, no cae otra vez
            return False
        self.log(tr("%s cae ante %s: lo dice el servidor, que lleva la cuenta de su salud.") % (o.nombre, por.nombre))
        self._caida(o, por)
        o.t_caida_servidor = time.monotonic()                          # su juego avisará de la misma caída: no cuenta dos veces
        return True

    def seg_mover(self, j, x, y, cambio):
        """Mira si de su posición anterior a esta le daba tiempo a llegar. Si no, ha aparecido de golpe: se apunta, y
        durante un momento no puede atacar a nadie (lo mira _puede_atacar)."""
        ahora = time.monotonic()
        antes, j.t_pos = getattr(j, "t_pos", 0.0), ahora
        if cambio or not antes:
            return
        dt = max(0.05, min(DT_MAX, ahora - antes))
        d = math.hypot(x - j.x, y - j.y)
        if d <= VEL_MAX * dt + MARGEN_MOV:
            return
        if ahora - getattr(j, "t_aviso_mov", -1e9) > 60:
            j.t_aviso_mov = ahora
            self.log(tr("%s aparece de golpe a %d metros de donde estaba.") % (j.nombre, d))
        if self.en_pelea(j, ahora) or any(ahora - t < COMBATE_SEG for t in j.agredio.values()):
            j.t_salto = ahora

    def seg_recien_llegado(self, j):
        """¿Acaba de aparecer de golpe lejos de donde estaba?"""
        return time.monotonic() - getattr(j, "t_salto", -1e9) < SALTO_SEG

    def seg_arma(self, j, pedida):
        """El arma de un ataque: la que dice el mensaje si es la que lleva o la llevaba hace un momento; si no, la que lleva."""
        if pedida == j.arma:
            return pedida
        recientes = getattr(j, "armas_vistas", {})
        if isinstance(pedida, str) and pedida in self.mundo["armas"] and time.monotonic() - recientes.get(pedida, -1e9) <= ARMA_RECIENTE:
            return pedida
        return j.arma

    def seg_ver_arma(self, j):
        """Apunta el arma que lleva, para el ataque que llegue un instante después de cambiarla."""
        vistas = getattr(j, "armas_vistas", None)
        if vistas is None:
            vistas = j.armas_vistas = {}
        vistas[j.arma] = time.monotonic()
        if len(vistas) > 20:
            for k in sorted(vistas, key=vistas.get)[:-10]:
                del vistas[k]

    # ================================================================ dinero (A3)
    def seg_mision_historia(self, j, mi):
        """¿Se paga aparte esta misión de la historia? Unas pocas por hora y con un rato entre una y otra: ninguna misión se
        juega en menos de un minuto. Si no, su paga cuenta contra la ganancia por hora, como cualquier otro dinero."""
        por_hora = int(self.cfg.get("misiones_hora", 6) or 0)
        if por_hora <= 0:
            return False
        ahora = time.monotonic()
        mias = self.encargos.setdefault(j.cuenta, {})
        hechas = [x for x in mias.get(PAGA_DE_HISTORIA, []) if ahora - x < 3600]
        if len(hechas) >= por_hora or (hechas and ahora - hechas[-1] < MISION_SEG_MIN):
            mias[PAGA_DE_HISTORIA] = hechas
            self.log(tr("%s dice que ha completado la misión «%s» demasiado deprisa: su paga cuenta contra la ganancia por hora.") % (j.nombre, mi.get("titulo", "?")))
            return False
        mias[PAGA_DE_HISTORIA] = hechas + [ahora]
        return True

    def seg_encargo_euros(self, j, paga):
        """Cuánto de la paga de un encargo repetible cabe aún en el tope de euros por hora entre todos los tipos (A3c)."""
        tope = int(self.cfg.get("encargos_euros_hora", 0) or 0)
        if tope <= 0:
            return paga
        ahora = time.monotonic()
        mias = self.encargos.setdefault(j.cuenta, {})
        lista = [x for x in mias.get(PAGA_TOTAL, []) if isinstance(x, list) and ahora - x[0] < 3600]
        cabe = max(0, min(paga, tope - int(sum(x[1] for x in lista))))
        if cabe:
            lista.append([ahora, cabe])
        mias[PAGA_TOTAL] = lista
        return cabe

    # ================================================================ recompensas (A6c)
    def seg_sube_recompensa(self, por, caido):
        """¿Le sube la recompensa a quien tumba a este inocente? No si ya se la subió el mismo hace menos de un día."""
        if por.bot or caido.bot or por.cuenta is None or caido.cuenta is None:
            return True
        ahora = time.time()
        clave = (por.cuenta, caido.cuenta)
        if ahora - self.recompensas.get(clave, -1e12) < 3600 * RECOMPENSA_HORAS:
            return False
        self.recompensas[clave] = ahora
        return True

    def seg_cobra_recompensa(self, por, caido):
        """¿Cobra la recompensa por la cabeza de «caido» quien le tumba? No si se la puso él mismo al caer ante él: así dos
        que se turnan para tumbarse no sacan dinero de la nada."""
        return time.time() - self.recompensas.get((caido.cuenta, por.cuenta), -1e12) >= 3600 * RECOMPENSA_HORAS

    # ================================================================ la contraseña de entrada (A7a)
    def seg_intentos_agotados(self, ip):
        if ip is None:
            return False
        ahora = time.monotonic()
        lista = [t for t in self.intentos.get(ip, []) if ahora - t < INTENTOS_SEG]
        if lista:
            self.intentos[ip] = lista
        else:
            self.intentos.pop(ip, None)
        return len(lista) >= INTENTOS_MAX

    def seg_intento_fallido(self, j, que):
        if j.ip is None:
            return
        self.intentos.setdefault(j.ip, []).append(time.monotonic())
        if len(self.intentos) > 5000:                              # no crece sin fin con direcciones que no vuelven
            for ip in list(self.intentos)[:1000]:
                self.intentos.pop(ip, None)
        if len(self.intentos[j.ip]) >= INTENTOS_MAX:
            self.log(tr("Demasiados intentos fallidos de %s desde una misma dirección: no se admiten más durante %d minutos.") % (que, INTENTOS_SEG // 60))

    def seg_clave_valida(self, m, f, reto, pub):
        """¿Sabe la contraseña de entrada? Un juego de la 1.8.5 responde al reto («cr» en la firma) y no la manda; uno
        anterior manda su huella en el saludo, como siempre."""
        clave = str(self.cfg["clave"])
        cr = f.get("cr") if isinstance(f, dict) else None
        if isinstance(cr, str) and cr:
            return hmac.compare_digest(cr.encode("utf-8"), respuesta_clave(clave, reto, pub).encode("ascii"))
        return hmac.compare_digest(str(m.get("clave", "")).encode("utf-8"), hashlib.sha256(("puerto-bravo|" + clave).encode("utf-8")).hexdigest().encode("ascii"))
