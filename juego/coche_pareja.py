"""El coche de tu pareja (1.8.3, foro). Opcional: Opciones, Vida, reputación y consecuencias, «Tu pareja te presta su
coche», con el plazo, cuánto se enfada y si te pide el tuyo como subopciones.

Cuando la relación va muy en serio (mucha afinidad y unas cuantas citas), en la ficha de tu pareja, en persona, le
pides su coche. Puede decir que sí o que no: según lo que os queréis, la hora y si la última vez se lo devolviste mal.
Si dice que sí, te da las llaves y su coche está aparcado ahí al lado: es tuyo hasta el plazo, pero no es tuyo (no sale
en Mis vehículos ni se guarda en tus garajes). Se lo devuelves en su ficha, con el coche cerca. Al devolverlo mira si
tiene golpes, si está sin gasolina, si llegas tarde o con la policía detrás: cada cosa la enfada, y la relación baja;
si está como lo dejó, os acerca. Si te lo roban o lo destrozas, se enfada mucho y le pagas buena parte de lo que vale.

Y al revés: a veces te pide uno de los coches de tus garajes unos días. Si se lo dejas, os acerca; si no, le sienta
algo mal. Te lo devuelve al garaje, casi siempre bien.

Los números y las frases están en data/datos/social_foro.json, sección coche_pareja. En un servidor en línea no hay
vida social, así que tampoco esto; en una localidad de otra época, tampoco.
"""
import random

from . import contenido
from .ajustes import Ajustes
from .i18n import tr

AJ = Ajustes("coche_pareja", {
    "afinidad_minima": 65, "citas_minimas": 4, "si_base": 50, "si_afinidad": 40, "noche_resta": 25, "incidente_resta": 20, "espera_dias": 1,
    "plazo_corto": 4, "plazo_normal": 10, "plazo_largo": 24, "metros_devolver": 40,
    "dano_pct": 15, "gasolina_pct": 25, "tarde_minutos": 60,
    "enfado_dano": 8, "enfado_gasolina": 4, "enfado_tarde": 5, "enfado_policia": 12, "enfado_perdido": 40, "suave": 0.5, "fuerte": 1.7,
    "afinidad_bien": 3, "pagar_pct": 60,
    "pide_prob": 6, "pide_pocas": 0.4, "pide_a_menudo": 2.0, "pide_dias_min": 1, "pide_dias_max": 3, "pide_afinidad_si": 4, "pide_afinidad_no": 3,
    "vuelve_dano_pct": 25, "vuelve_dano": 15, "incidentes_dias": 20,
}, {
    "modelos": ["utilitario", "sedan", "todoterreno"],
    "frases_si": [tr("{n} te mira un momento y saca las llaves del bolso: «Toma. Pero me lo devuelves entero, ¿eh?» Lo tienes que devolver {plazo}.")],
    "frases_no": [tr("«Mi coche no, cariño. No es nada personal», te dice {n}.")],
    "frases_no_incidente": [tr("«¿Después de lo de la última vez? Ni hablar», te dice {n}.")],
    "frases_no_policia": [tr("«¿Para que me lo pare la policía? No», te dice {n}.")],
    "frases_esta_aqui": [tr("Su coche, {coche}, está aparcado aquí al lado. {situar}.")],
    "frases_recordar": [tr("{n} te escribe: «Acuérdate de que hoy me devuelves el coche.»")],
    "frases_tarde": [tr("{n} te escribe: «¿Y mi coche? Lo necesitaba hace rato.»")],
    "frases_bien": [tr("{n} da una vuelta alrededor del coche y asiente: «Perfecto. Gracias por cuidarlo.»")],
    "frases_danado": [tr("{n} ve el golpe y se le cambia la cara: «¿Qué le has hecho a mi coche?»")],
    "frases_gasolina": [tr("{n} arranca y mira el indicador: «¿Me lo devuelves en reserva? En serio...»")],
    "frases_retraso": [tr("«Llegas tarde. Te estaba esperando», te dice {n}, seria.")],
    "frases_policia": [tr("«¿Me devuelves el coche con la policía detrás? ¿Tú estás bien de la cabeza?», te suelta {n}.")],
    "frases_perdido": [tr("{n} se queda sin palabras cuando le cuentas lo de su coche. Luego, muchas palabras.")],
    "frases_pagar": [tr("Le pagas {euros} euros para arreglar o reponer el coche.")],
    "frases_pide": [tr("{n} te escribe: «¿Me dejarías tu {coche} unos días? El mío está en el taller.»")],
    "frases_prestas": [tr("Le dejas tu {coche} a {n}: «Eres un sol. Te lo devuelvo en unos días.»")],
    "frases_no_prestas": [tr("Le dices a {n} que no. «Vale, vale. Ya me apaño», contesta, un poco seca.")],
    "frases_vuelve": [tr("{n} te devuelve tu {coche}, limpio y con el depósito lleno. Está en el garaje de {casa}.")],
    "frases_vuelve_dano": [tr("{n} te devuelve tu {coche} con un arañazo en la puerta: «Lo siento muchísimo, de verdad.» Está en el garaje de {casa}.")],
}, cero=("noche_resta", "incidente_resta", "espera_dias", "citas_minimas", "afinidad_bien", "pagar_pct", "pide_prob", "pide_afinidad_si", "pide_afinidad_no",
         "vuelve_dano_pct", "vuelve_dano", "enfado_dano", "enfado_gasolina", "enfado_tarde", "enfado_policia", "enfado_perdido", "tarde_minutos", "si_afinidad"))


def _h(t, pers, **kw):
    from .familia import huecos
    return huecos(t, pers, **kw)


def frase(k, pers, **kw):
    return _h(AJ.frase(k), pers, **kw)


def activo(p):
    from .mudanza import en_otra_epoca
    return bool(p.cfg["prestar_coche"]) and contenido.permite(p, "coche_pareja") and p.vida_sentimental() and not en_otra_epoca(p)


def ahora(p):
    return p.dia * 1440 + p.reloj


def factor_enfado(p):
    return {"suave": AJ("suave"), "fuerte": AJ("fuerte")}.get(p.cfg["prestar_coche_enfado"], 1.0)


def plazo_horas(p):
    return AJ({"corto": "plazo_corto", "largo": "plazo_largo"}.get(p.cfg["prestar_coche_plazo"], "plazo_normal"))


def hora_txt(minuto):
    m = int(minuto) % 1440
    return "%d:%02d" % (m // 60, m % 60)


class CochePareja:
    """Mixin de Partida."""

    def cp(self):
        d = self.sf().setdefault("coche", {})
        d.setdefault("prestamo", None)       # {"pid", "nombre", "modelo", "hasta", "salud0", "litros0", "mapa", "x", "y", "salud", "litros", "recordado", "avisado"}
        d.setdefault("incidentes", {})       # {pid: día del último lío con su coche}
        d.setdefault("pedido", {})           # {pid: día en que se lo pediste por última vez}
        d.setdefault("peticion", None)       # {"pid", "garaje", "i", "dia"}: te ha pedido uno de los tuyos
        d.setdefault("suyo", None)           # {"pid", "nombre", "garaje", "ficha", "vuelve"}: uno de los tuyos, prestado
        return d

    # ------------------------------------------------------------------ pedírselo
    def cp_puede(self, pers):
        """Cadena vacía si se lo puedes pedir; si no, por qué."""
        if not activo(self):
            return tr("Pedirle el coche a tu pareja está desactivado en Opciones.")
        pid = pers["id"]
        if self.j.pareja != pid:
            return tr("Solo a tu pareja.")
        d = self.cp()
        if d["prestamo"]:
            return tr("Ya llevas su coche: devuélveselo antes.")
        r = self.relacion(pid)
        if int(r.get("afinidad", 0)) < AJ("afinidad_minima") or int(r.get("citas", 0)) < AJ.entero("citas_minimas"):
            return tr("Aún no lleváis tanto tiempo ni hay tanta confianza como para pedirle su coche.")
        if self.dia - int(d["pedido"].get(pid, -999)) < AJ.entero("espera_dias") and AJ.entero("espera_dias"):
            return tr("Ya se lo has pedido hace nada. Deja pasar unos días.")
        if self.j.veh is not None:
            return tr("Bájate antes del vehículo.")
        if self.mundo.tipo in ("mar", "recinto"):
            return tr("Aquí no hay dónde dejarte un coche.")
        return ""

    def cp_prob(self, pid):
        r = self.relacion(pid)
        prob = AJ("si_base") + AJ("si_afinidad") * int(r.get("afinidad", 0)) / 100.0
        from .llevar_conocido import de_noche
        if de_noche(self):
            prob -= AJ("noche_resta")
        if self.dia - int(self.cp()["incidentes"].get(pid, -999)) < AJ("incidentes_dias"):
            prob -= AJ("incidente_resta")
        return max(0.0, min(100.0, prob))

    def cp_pedir(self, pers):
        """Le pides su coche, en persona. Devuelve (hecho, frase)."""
        motivo = self.cp_puede(pers)
        if motivo:
            return False, motivo
        pid = pers["id"]
        d = self.cp()
        d["pedido"][pid] = self.dia
        if self.j.estrellas:
            return False, frase("frases_no_policia", pers)
        reciente = self.dia - int(d["incidentes"].get(pid, -999)) < AJ("incidentes_dias")
        if random.random() * 100 >= self.cp_prob(pid):
            return False, frase("frases_no_incidente" if reciente else "frases_no", pers)
        from .llevar_conocido import modelo_de, nombre_coche
        x, y, di = self.plaza_cercana()
        v = self._cp_crear(modelo_de(self, pers), x, y, di, nombre_coche(self, pers), pid)
        hasta = ahora(self) + plazo_horas(self) * 60
        d["prestamo"] = {"pid": pid, "nombre": pers["nombre"], "modelo": v.modelo.get("id", modelo_de(self, pers)), "coche": v.nombre, "hasta": hasta,
                         "salud0": float(v.salud), "litros0": float(self.litros(v)), "mapa": self.mundo.id, "x": v.x, "y": v.y,
                         "salud": float(v.salud), "litros": float(self.litros(v)), "recordado": False, "avisado": False}
        self.son("coche_prestado", cat="interfaz")
        cuando = tr("hoy antes de las {hora}").format(hora=hora_txt(hasta)) if hasta // 1440 == self.dia else tr("mañana antes de las {hora}").format(hora=hora_txt(hasta)) \
            if hasta // 1440 == self.dia + 1 else tr("dentro de {n} días").format(n=hasta // 1440 - self.dia)
        return True, frase("frases_si", pers, plazo=cuando) + " " + frase("frases_esta_aqui", pers, coche=v.nombre, situar=self.situar(v.x, v.y, tr("Está")))

    def _cp_crear(self, modelo, x, y, di, nombre, pid):
        v = self.crear_vehiculo(modelo, x, y, di, None, nombre)
        v.propio = True                                          # tienes las llaves
        v.traido = True                                          # no desaparece al alejarte
        v.prestado_de = pid
        self.litros(v)
        self._cp_veh = v
        return v

    def cp_vehiculo(self):
        v = getattr(self, "_cp_veh", None)
        return v if v is not None and v in self.vehiculos and not v.muerto else None

    # ------------------------------------------------------------------ devolverlo
    def cp_devolver(self, pers):
        """Le devuelves su coche: tiene que estar cerca. Devuelve (hecho, frase)."""
        d = self.cp()
        pr = d["prestamo"]
        if not pr or pr["pid"] != pers["id"]:
            return False, tr("No llevas su coche.")
        v = self.cp_vehiculo()
        if v is None:
            return False, tr("Su coche no está aquí: tráelo antes.")
        if v.dist(*self.pos()) > AJ("metros_devolver") and self.j.veh is not v:
            return False, tr("Su coche está lejos: tráelo hasta aquí antes. {situar}.").format(situar=self.situar(v.x, v.y, tr("Está")))
        if self.j.veh is v:
            self.salir_vehiculo(forzado=True)
        enfado, partes = 0.0, []
        if v.salud < pr["salud0"] * (1 - AJ("dano_pct") / 100.0):
            enfado += AJ("enfado_dano")
            partes.append(frase("frases_danado", pers))
        from .combustible import capacidad
        cap = capacidad(v)
        if self.gasta(v) and cap > 0 and self.litros(v) < min(pr["litros0"], cap) * AJ("gasolina_pct") / 100.0:
            enfado += AJ("enfado_gasolina")
            partes.append(frase("frases_gasolina", pers))
        if ahora(self) > pr["hasta"] + AJ("tarde_minutos"):
            enfado += AJ("enfado_tarde")
            partes.append(frase("frases_retraso", pers))
        if self.j.estrellas:
            enfado += AJ("enfado_policia")
            partes.append(frase("frases_policia", pers))
        self._cp_quitar(v)
        d["prestamo"] = None
        self.son("coche_devuelto", cat="interfaz")
        if enfado <= 0:
            if AJ("afinidad_bien"):
                self.sumar_afinidad(pers["id"], AJ.entero("afinidad_bien"))
            return True, frase("frases_bien", pers)
        d["incidentes"][pers["id"]] = self.dia
        self.sumar_afinidad(pers["id"], -max(1, int(round(enfado * factor_enfado(self)))))
        return True, " ".join(partes)

    def _cp_quitar(self, v):
        if v is not None:
            if self.ultimo_veh is v:
                self.ultimo_veh = None
            if v.sirena is not None:
                v.sirena.parar()
                v.sirena = None
            self.quitar_vehiculo(v)
        self._cp_veh = None

    def _cp_perdido(self, pr):
        """Te lo han robado o lo has destrozado: se enfada mucho y le pagas buena parte de lo que vale."""
        pers = self.persona_social(pr["pid"]) or {"id": pr["pid"], "nombre": pr["nombre"], "genero": "m"}
        d = self.cp()
        d["prestamo"] = None
        self._cp_veh = None
        d["incidentes"][pr["pid"]] = self.dia
        if pr["pid"] in self.j.relaciones:
            self.sumar_afinidad(pr["pid"], -max(1, int(round(AJ("enfado_perdido") * factor_enfado(self)))))
        valor = int(self.modelos.get(pr.get("modelo"), {}).get("precio", 3000) * AJ("pagar_pct") / 100.0)
        de_mano = min(self.j.dinero, valor)
        self.j.dinero -= de_mano
        del_banco = min(self.j.banco, valor - de_mano)
        self.j.banco -= del_banco
        self.son("coche_devuelto", cat="interfaz", tono=0.8)
        t = frase("frases_perdido", pers)
        if de_mano + del_banco:
            t += " " + frase("frases_pagar", pers, euros=de_mano + del_banco)
        self.decir(t, True)

    # ------------------------------------------------------------------ cada segundo y cada día
    def cp_actualizar(self):
        d = self.sf().get("coche")
        pr = (d or {}).get("prestamo")
        if not pr:
            return
        v = getattr(self, "_cp_veh", None)
        if v is not None and (v.muerto or v not in self.vehiculos):
            if v.muerto and (v.salud <= 0 or v.ardiendo >= 0):
                self._cp_perdido(pr)
                return
            self._cp_veh = v = None                              # se ha quedado en otra localidad: vuelve a salir al volver
        if v is None and pr.get("mapa") == self.mundo.id and self.mundo.tipo not in ("mar", "recinto"):
            from . import mundo as M
            v = self._cp_crear(pr["modelo"], float(pr["x"]), float(pr["y"]), M.dir_de_rumbo(0), pr.get("coche"), pr["pid"])
            v.salud = min(v.salud_max, float(pr.get("salud", v.salud_max)))
            v.litros = float(pr.get("litros", self.litros(v)))
        if v is not None:
            pr.update(x=v.x, y=v.y, mapa=self.mundo.id, salud=float(v.salud), litros=float(self.litros(v)))
        pers = self.persona_social(pr["pid"]) or {"nombre": pr["nombre"], "genero": "m"}
        t = ahora(self)
        if not pr["recordado"] and pr["hasta"] - 120 <= t < pr["hasta"]:
            pr["recordado"] = True
            self.son("movil", cat="interfaz", vol=0.5)
            self.decir(frase("frases_recordar", pers))
        if not pr["avisado"] and t > pr["hasta"] + AJ("tarde_minutos"):
            pr["avisado"] = True
            self.son("movil", cat="interfaz", vol=0.5)
            self.decir(frase("frases_tarde", pers))

    def cp_dia(self):
        """A medianoche: te devuelve el tuyo, o a veces te pide uno."""
        if not activo(self):
            return
        d = self.cp()
        s = d["suyo"]
        if s and self.dia >= int(s.get("vuelve", 0)):
            self._cp_vuelve_tuyo(s)
        d["peticion"] = None
        if d["suyo"] or d["prestamo"] or not self.j.pareja or self.cfg["prestar_coche_pide"] == "nunca":
            return
        pers = self.persona_social(self.j.pareja)
        r = self.j.relaciones.get(self.j.pareja) or {}
        if pers is None or int(r.get("afinidad", 0)) < AJ("afinidad_minima"):
            return
        mios = self.cp_tus_coches()
        if not mios:
            return
        prob = AJ("pide_prob") * {"pocas": AJ("pide_pocas"), "a_menudo": AJ("pide_a_menudo")}.get(self.cfg["prestar_coche_pide"], 1.0)
        if random.random() * 100 >= prob:
            return
        garaje, i, f = random.choice(mios)
        d["peticion"] = {"pid": pers["id"], "garaje": garaje, "i": i, "dia": self.dia}
        self.son("movil", cat="interfaz", vol=0.5)
        self.decir(frase("frases_pide", pers, coche=self.cp_nombre_ficha(f)) + " " + tr("Contéstale en su ficha, en Vida social."))

    def cp_tus_coches(self):
        """[(garaje, índice, ficha)] de los coches de tus garajes que se pueden prestar (ni barcos ni lo que vuela)."""
        out = []
        for g, fichas in self.j.garajes.items():
            for i, f in enumerate(fichas):
                m = self.modelos.get(f.get("modelo"))
                if m and not m.get("barco") and not m.get("vuela"):
                    out.append((g, i, f))
        return out

    def cp_nombre_ficha(self, f):
        from .misvehiculos import nombre_completo
        return nombre_completo(self, f.get("nombre"), f["modelo"])

    def cp_peticion(self):
        d = self.cp()
        pe = d["peticion"]
        if not pe or pe.get("dia") != self.dia or pe["pid"] != self.j.pareja:
            return None
        fichas = self.j.garajes.get(pe["garaje"], [])
        if pe["i"] >= len(fichas):
            return None
        return pe, fichas[pe["i"]]

    def cp_responder(self, pers, si):
        """Le dejas tu coche, o no. Devuelve la frase."""
        x = self.cp_peticion()
        d = self.cp()
        d["peticion"] = None
        if x is None:
            return tr("Ya no hace falta: se ha apañado.")
        pe, f = x
        nombre = self.cp_nombre_ficha(f)
        if not si:
            if AJ("pide_afinidad_no"):
                self.sumar_afinidad(pers["id"], -AJ.entero("pide_afinidad_no"))
            return frase("frases_no_prestas", pers, coche=nombre)
        self.j.garajes[pe["garaje"]].remove(f)
        a, b = sorted((AJ.entero("pide_dias_min"), AJ.entero("pide_dias_max")))
        d["suyo"] = {"pid": pers["id"], "nombre": pers["nombre"], "garaje": pe["garaje"], "ficha": f, "vuelve": self.dia + random.randint(max(1, a), max(1, b))}
        if AJ("pide_afinidad_si"):
            self.sumar_afinidad(pers["id"], AJ.entero("pide_afinidad_si"))
        self.son("coche_prestado", cat="interfaz")
        return frase("frases_prestas", pers, coche=nombre)

    def _cp_vuelve_tuyo(self, s):
        d = self.cp()
        d["suyo"] = None
        f = s["ficha"]
        dano = random.random() * 100 < AJ("vuelve_dano_pct")
        if dano:
            m = self.modelos.get(f.get("modelo"), {})
            f["salud"] = max(1.0, float(f.get("salud", m.get("salud", 100))) - AJ("vuelve_dano"))
        self.j.garajes.setdefault(s["garaje"], []).append(f)
        pers = self.persona_social(s["pid"]) or {"nombre": s["nombre"], "genero": "m"}
        l = self.lug(s["garaje"])
        self.son("coche_devuelto", cat="interfaz")
        self.decir(frase("frases_vuelve_dano" if dano else "frases_vuelve", pers, coche=self.cp_nombre_ficha(f), casa=self.nombre_lugar(l) if l else tr("tu casa")))

    def cp_estado_txt(self):
        """Para la ficha: lo que hay ahora con el coche, o cadena vacía."""
        d = self.cp()
        pr = d["prestamo"]
        if pr:
            return tr("Llevas el coche de {n}: devuélveselo antes de las {hora}{dia}.").format(
                n=pr["nombre"], hora=hora_txt(pr["hasta"]), dia="" if pr["hasta"] // 1440 == self.dia else tr(" del día {d}").format(d=pr["hasta"] // 1440))
        s = d["suyo"]
        if s:
            return tr("{n} tiene tu {coche}: te lo devuelve el día {d}.").format(n=s["nombre"], coche=self.cp_nombre_ficha(s["ficha"]), d=s["vuelve"])
        return ""
