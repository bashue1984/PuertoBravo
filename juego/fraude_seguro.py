"""Fraude al seguro (1.8.3). Opción «Fraude al seguro» (Opciones, Golpes, oficios y encargos): normal (lo de serie),
suave (las caídas duelen menos y casi nunca te pillan), realista (duelen de verdad y el perito es más listo) o no.

En el móvil, Encargos y oficios, Fraude al seguro: «buscar un coche al que tirarte». Durante unos minutos, si un coche de la
calle te arrolla a pie, no es un atropello cualquiera: es tu caída. Te guías por el motor (se oye llegar y subir de tono) y
te plantas delante. Llega el perito de la aseguradora, que valora la caída con una nota y alguna frase de las suyas, y
cobras según la nota: ni demasiado despacio (no se lo cree nadie) ni demasiado deprisa (eso ya duele de verdad y te puedes
lesionar). Cada vez que lo haces el mismo día, el perito sospecha más; si te pilla, no cobras, te queda un antecedente y te
busca la policía. Igual para protagonistas hombres y mujeres. En un servidor en línea no hay fraude al seguro.

Los números y las frases, con las del perito, están en data/datos/golpes_oficios.json (sección fraude_seguro).
"""
import random

<<<<<<< 60b3e22df410947b9c5292bc15debb6b3671310a
from . import proteccion_jugador as PJ
=======
from . import contenido
>>>>>>> b1cda596969c685ee1b0a86905c169ebe12ce5fe
from .i18n import tr
from .ajustes import Ajustes, quien_es
from . import golpes_comun as C

AJ = Ajustes("fraude_seguro", {
    "minutos": 30, "vel_min": 3, "vel_buena": 8, "vel_max": 15, "pago_min": 120, "pago_max": 900, "dano_min": 4, "dano_ms": 1.6,
    "lesion_pct": 25, "pillado_pct": 12, "sospecha_pct": 12, "dia_max": 4, "suave_dano": 0.5, "suave_pillado": 0.3, "realista_dano": 1.6,
    "realista_pillado": 1.6, "busqueda": 1,
}, {
    "frases_empezar": [tr("Te pones en el bordillo con cara de despistad[o|a]. Escucha los motores: cuando uno venga hacia ti, plántate en la calzada. Tienes {min} minutos.")],
    "frases_fin": [tr("Lo dejas por hoy: no pasa ningún coche que te convenza.")],
    "frases_caida": [tr("¡Pum! Ruedas por el capó y caes al asfalto con un quejido de película.")],
    "frases_perito_floja": [tr("El perito mira el coche, te mira a ti y suspira: «Si eso es un atropello, yo soy bailarina». Nota: {nota}."),
                            tr("«Le ha rozado el retrovisor y se ha tirado usted solo», dice el perito. Nota: {nota}.")],
    "frases_perito_buena": [tr("El perito apunta en su libreta: «Caída de manual. Tres vueltas y media, aterrizaje limpio». Nota: {nota}."),
                            tr("«Esto es arte», murmura el perito, «el jurado puntúa alto». Nota: {nota}.")],
    "frases_perito_bestia": [tr("El perito se quita las gafas: «Hombre, esto ya no es teatro, esto es medicina». Nota: {nota}."),
                             tr("«Ha volado usted más que el ferry de las diez», dice el perito, impresionado. Nota: {nota}.")],
    "frases_cobras": [tr("La aseguradora te ingresa {euros} euros de indemnización.")],
    "frases_pillado": [tr("El perito saca su carpeta: «Usted ya se tiró ayer en la avenida. Y anteayer en el puerto». Te ha pillado: no cobras y llama a la policía.")],
    "frases_harto": [tr("Hoy ya te has tirado demasiadas veces: en la aseguradora ya conocen tu cara. Mañana será otro día.")],
}, cero=("lesion_pct", "pillado_pct", "sospecha_pct", "busqueda"))


def activo(p):
    return p.cfg["fraude_seguro"] != "no" and contenido.permite(p, "fraude_seguro")


class FraudeSeguro:
    """Mixin de Partida."""

    def fs(self):
        return C.estado(self, "fraude", hasta=0, hoy=-1, veces=0, total=0)

    def fs_buscando(self):
        return activo(self) and C.ahora(self) < self.fs().get("hasta", 0)

    def fs_empezar(self):
        d = self.fs()
        if d["hoy"] == self.dia and d["veces"] >= AJ.entero("dia_max"):
            self.app.son("error")
            return self.decir(AJ.frase("frases_harto"), True)
        d["hasta"] = C.ahora(self) + AJ("minutos")
        self.son("go_grabar", cat="interfaz", tono=0.8)
        self.decir(quien_es(AJ.frase("frases_empezar", min=AJ.entero("minutos"))), True)

    def fs_dejar(self):
        self.fs()["hasta"] = 0
        self.decir(AJ.frase("frases_fin"), True)

    def _fs_grado(self, k):
        g = self.cfg["fraude_seguro"]
        return AJ(g + "_" + k) if g in ("suave", "realista") else 1.0

    def fs_atropello(self, v):
        """Un coche de la calle te arrolla a pie mientras buscas tu caída: es fraude, no un atropello. True si lo lleva esto."""
        if not self.fs_buscando() or self.j.veh is not None or getattr(v, "ia", None) == "policia":
            return False
        d = self.fs()
        d["hasta"] = 0
        if d["hoy"] != self.dia:
            d["hoy"], d["veces"] = self.dia, 0
        d["veces"] += 1
        d["total"] += 1
        vel = abs(getattr(v, "vel", 0.0))
        v.vel *= 0.3
        self.son("go_caida_capo", xy=(v.x, v.y), vol=1.0)
        self.app.vibrar(0.9, 0.9, 400)
        dano = (AJ("dano_min") + vel * AJ("dano_ms")) * self._fs_grado("dano")
        from . import guerras_persistentes, trucos_contacto
        causa = guerras_persistentes.causa(self, v)
        protegida = self.cfg["invulnerable"] or self.truco("invencible") or trucos_contacto.protegido(self, self.j)
        if not protegida and not self.transicion:
            antes = self.j.salud
            self.j.salud = PJ.limitar_salud(self, max(1.0 if self.cfg["fraude_seguro"] != "realista" else 0.0, antes - dano))
            from . import vehiculos_delincuentes
            vehiculos_delincuentes.dano_jugador(self, antes, self.j.salud)
        texto = [quien_es(AJ.frase("frases_caida"))]
        if self.j.salud <= 0:
            self.decir(" ".join(texto), True)
            self.morir(causa=causa)
            return True
        if not protegida and vel > AJ("vel_buena") and random.random() * 100 < AJ("lesion_pct") * (vel - AJ("vel_buena")) / max(1.0, AJ("vel_max") - AJ("vel_buena")) * self._fs_grado("dano"):
            try:
                self.vc_lesionar("herida", causa=causa)
            except Exception:
                pass
        nota = self.fs_nota(vel)
        clave = "frases_perito_floja" if vel < AJ("vel_buena") * 0.7 else "frases_perito_bestia" if vel > AJ("vel_max") else "frases_perito_buena"
        texto.append(AJ.frase(clave, nota=nota))
        pillado = (AJ("pillado_pct") + AJ("sospecha_pct") * (d["veces"] - 1)) * self._fs_grado("pillado")
        if random.random() * 100 < pillado:
            texto.append(AJ.frase("frases_pillado"))
            self.decir(" ".join(texto), True)
            self.j.stats["fraudes_pillado"] = self.j.stats.get("fraudes_pillado", 0) + 1
            if hasattr(self, "hon_antecedente"):
                self.hon_antecedente(1, tr("Estafa a una aseguradora"))
            if AJ.entero("busqueda"):
                self.poner_busqueda(max(self.j.estrellas, AJ.entero("busqueda")))
            return True
        euros = int(round(AJ("pago_min") + (AJ("pago_max") - AJ("pago_min")) * nota / 10.0))
        self.dar_dinero(euros)
        self.j.stats["fraudes_seguro"] = self.j.stats.get("fraudes_seguro", 0) + 1
        texto.append(AJ.frase("frases_cobras", euros=euros))
        self.decir(" ".join(texto), True)
        return True

    def fs_nota(self, vel):
        """La nota del perito, de 0 a 10: alta cerca de la velocidad buena, baja si es poca o demasiada."""
        if vel < AJ("vel_min"):
            return 0
        if vel <= AJ("vel_buena"):
            n = 10.0 * (vel - AJ("vel_min")) / max(0.1, AJ("vel_buena") - AJ("vel_min"))
        else:
            n = 10.0 - 6.0 * (vel - AJ("vel_buena")) / max(0.1, AJ("vel_max") - AJ("vel_buena"))
        return int(max(0, min(10, round(n + random.uniform(-1, 1)))))


def opciones_movil(p, Opcion):
    if not activo(p):
        return []
    if p.fs_buscando():
        return [Opcion(tr("Fraude al seguro: dejar de buscar un coche"), lambda: p.fs_dejar(), ayuda=tr("Dejas de buscar el coche para el fraude al seguro."))]

    def empezar():
        while p.app.pila and p.app.pila[-1] is not p:
            p.app.cerrar(p.app.pila[-1])
        p.fs_empezar()
    return [Opcion(tr("Fraude al seguro: buscar un coche al que tirarte"), empezar, callado=True,
                   ayuda=tr("Durante unos minutos, si un coche te arrolla a pie, es tu caída y el perito la valora: ni muy despacio ni muy deprisa. Si te pilla, no cobras y te busca la policía."))]
