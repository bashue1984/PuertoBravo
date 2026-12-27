"""Cansarse al correr (1.8.3): una reserva de aliento que baja corriendo con Mayúsculas y sube andando o parad[o|a].

- Corriendo, el aliento baja; andando sube, y parad[o|a] o en un vehículo, más deprisa. Por debajo del aviso se oye la
  respiración agitada del personaje, desde donde está, más fuerte cuanto más cansad[o|a], y el juego lo dice una vez.
- Al agotarse pasas a andar sol[o|a], aunque mantengas Mayúsculas o lo tengas puesto con una pulsación, y se dice.
  Cuando el aliento vuelve al punto de recuperación se dice que ya puedes correr, y si seguías con Mayúsculas, corres.
- La habilidad de resistencia da más aguante y una recuperación más rápida. El cuerpo que cambia (vida_protagonista.py:
  con kilos de más te cansas antes; en forma, después) y las lesiones (vehiculos_calle.py) también cuentan. Con la
  policía detrás, la adrenalina hace que aguantes más: huir a pie del perro policía sigue siendo posible.
- Caminar solo (la U) no se para por cansarse: anda en vez de correr y sigue hasta el destino.
- Se ajusta en Opciones, Movimiento y conducción: «Aguante al correr» (normal, poco, mucho o sin cansancio, que es correr
  como siempre, sin límite), y el volumen (normal, baja, alta o apagada) y la frecuencia (normal, lenta o rápida) de la
  respiración agitada.
  En un servidor es igual: solo cuenta tu personaje.

Los números y las frases están en data/datos/aliento_motos.json (sección aliento), que un mod puede cambiar.
"""
from .i18n import tr
from .ajustes import Ajustes, quien_es
from . import trucos_supervivencia as TS

AJ = Ajustes("aliento", {
    "gasto_correr": 1.6, "recupera_andando": 4.0, "recupera_quieto": 7.0, "aviso_pct": 25, "recupera_pct": 40,
    "resistencia_aguante": 0.08, "resistencia_recupera": 0.05, "lesion_gasto": 1.4, "lesion_recupera": 0.7, "adrenalina": 0.6,
    "respira_cada": 1.6, "tono_mujer": 1.15, "poco_gasto": 1.6, "poco_recupera": 0.8, "mucho_gasto": 0.6, "mucho_recupera": 1.3,
    "respira_lenta": 1.6, "respira_rapida": 0.6, "respira_baja": 0.5, "respira_alta": 1.5,
}, {
    "frases_cansado": [tr("Te falta el aliento: si sigues corriendo, tendrás que parar.")],
    "frases_agotado": [tr("Te quedas sin aliento y no puedes correr más: andas hasta recuperarte.")],
    "frases_recuperado": [tr("Recuperas el aliento: ya puedes volver a correr.")],
}, cero=("resistencia_aguante", "resistencia_recupera", "aviso_pct"))


class Aliento:
    """Mixin de Partida."""

    def al_activo(self):
        return self.cfg["aguante_correr"] != "sin" and not TS.activo(self, "reservas_fisicas")

    def al_sin_aliento(self):
        """¿Agotad[o|a]? Mientras lo estás no se corre."""
        return self.al_activo() and bool(getattr(self, "al_agotado", False))

    def al_marcar(self, correr):
        """Caminar avisa de cada fotograma en que te has movido, corriendo o andando."""
        self.al_marca = (self.t, bool(correr))

    def al_valor(self):
        return float(getattr(self, "aliento", 100.0))

    def _al_factores(self):
        """Lo que cambia el gasto y la recuperación: la resistencia, el cuerpo, una lesión y la adrenalina."""
        nivel = self.nivel("resistencia")
        gasto = 1.0 / (1.0 + AJ("resistencia_aguante") * nivel)
        recupera = 1.0 + AJ("resistencia_recupera") * nivel
        cuerpo = max(0.3, float(self.vp_factor_aguante()))      # con kilos de más te cansas antes; en forma, después
        gasto *= cuerpo * self.sis.proteccion.factor_cansancio()      # una protección pesada cansa (proteccion_piezas.py)
        recupera /= cuerpo
        if self.vc_lesion() is not None:
            gasto *= AJ("lesion_gasto")
            recupera *= AJ("lesion_recupera")
        if self.j.estrellas > 0 or getattr(self, "pol_perro", None) is not None:
            gasto *= AJ("adrenalina")                            # huyendo, la adrenalina te hace aguantar más
        nivel_op = self.cfg["aguante_correr"]                    # Opciones: poco, normal o mucho aguante
        if nivel_op in ("poco", "mucho"):
            gasto *= AJ(nivel_op + "_gasto")
            recupera *= AJ(nivel_op + "_recupera")
        return gasto, recupera

    def actualizar_aliento(self, dt):
        if not self.al_activo():
            self.aliento, self.al_agotado, self.al_avisado = 100.0, False, False
            return
        a = self.al_valor()
        marca = getattr(self, "al_marca", None)
        ahora = marca is not None and abs(marca[0] - self.t) < 1e-9
        corre = ahora and marca[1] and not self.j.veh
        anda = ahora and not marca[1] and not self.j.veh
        gasto, recupera = self._al_factores()
        if corre:
            a -= AJ("gasto_correr") * gasto * dt
        else:
            a += (AJ("recupera_andando") if anda else AJ("recupera_quieto")) * recupera * dt
        a = max(0.0, min(100.0, a))
        self.aliento = a
        agotado = bool(getattr(self, "al_agotado", False))
        if not agotado and a <= 0.0:
            self.al_agotado = agotado = True
            self.al_t_resp = 0.0
            self.decir(quien_es(AJ.frase("frases_agotado")), True)
        elif agotado and a >= AJ("recupera_pct"):
            self.al_agotado = agotado = False
            self.al_avisado = False
            if self.cfg["respiracion_volumen"] != "apagada":
                self.son("respiracion_agitada", xy=(self.j.x, self.j.y), ref=2, maxd=20, vol=0.25 * self._al_vol(), tono=self._al_tono() * 0.9)      # un último resoplido
            self.decir(quien_es(AJ.frase("frases_recuperado")))
        elif not agotado and corre and a <= AJ("aviso_pct") and not getattr(self, "al_avisado", False):
            self.al_avisado = True
            self.decir(quien_es(AJ.frase("frases_cansado")))
        if a > AJ("aviso_pct") + 10:
            self.al_avisado = False
        if agotado or a < AJ("aviso_pct"):                      # la respiración agitada, desde el personaje
            self.al_t_resp = getattr(self, "al_t_resp", 0.0) - dt
            vol_op = self.cfg["respiracion_volumen"]
            if self.al_t_resp <= 0 and vol_op != "apagada":
                frec = self.cfg["respiracion_frecuencia"]
                self.al_t_resp = AJ("respira_cada") * (AJ("respira_" + frec) if frec in ("lenta", "rapida") else 1.0)
                umbral = max(1.0, AJ("aviso_pct"))
                fuerza = 1.0 if agotado else max(0.0, 1.0 - a / umbral)
                x, y = self.pos()
                self.son("respiracion_agitada", xy=(x, y), ref=2, maxd=20, vol=min(1.0, (0.3 + 0.55 * fuerza) * self._al_vol()), tono=self._al_tono())
        else:
            self.al_t_resp = 0.0

    def _al_vol(self):
        v = self.cfg["respiracion_volumen"]
        return AJ("respira_" + v) if v in ("baja", "alta") else 1.0

    def _al_tono(self):
        return AJ("tono_mujer") if getattr(self.j, "genero", "h") == "m" else 1.0

    def al_estado_txt(self):
        """Para la V: el aliento, si te falta."""
        if not self.al_activo() or self.al_valor() >= 99.5:
            return ""
        if self.al_sin_aliento():
            return " " + tr('Sin aliento: {n} por ciento, andas hasta recuperarte.').format(n=int(self.al_valor()))
        return " " + tr('Aliento {n} por ciento.').format(n=int(self.al_valor()))
