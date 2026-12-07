"""Más cosas con tu perro, y un gato en casa (1.8.5, del estudio de otros juegos accesibles). Opción «mascotas_mas»
(Opciones, Vida, reputación y consecuencias).

- El perro, en su menú (Mayúsculas Y): «Quédate aquí» (espera en la calle donde está) y «Ven»; «Vigila el coche», junto
  a tu vehículo aparcado: mientras lo vigila, no te lo roban; y llevarlo al veterinario, en la protectora.
- Su salud: de vez en cuando se pone malo (sin vacunar, más a menudo). Enfermo, no busca ni defiende y tiene más
  hambre, hasta que lo lleva el veterinario. La vacuna dura un tiempo.
- Primero su ladrido o su gemido y luego la frase: los avisos del perro no se pisan con su sonido.
- Un gato en casa: se adopta en la protectora y vive en tu vivienda. No sale contigo. Si le das de comer y le haces caso,
  te sube el ánimo cuando llegas a casa; si lo olvidas, se esconde.

Subsistema p.sis.mascotas; el estado en j.mascotas_mas (estado_evolucion.py). Los números y las frases, en los datos
(evolucion.json, sección mascotas_mas) y en el editor.
"""
import random

from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Opcion

AJ = Ajustes("mascotas_mas", {
    "enferma_pct": 2, "enferma_vacunado_pct": 0.5, "vacuna_dias": 60, "vacuna_precio": 60, "veterinario_precio": 90, "vigila_metros": 15,
    "gato_precio": 50, "gato_hambre_dia": 40, "gato_animo": 3, "gato_vinculo_caricia": 6, "gato_vinculo_comida": 4,
}, {
    "nombres_gato": [tr("Mishi"), tr("Canela"), tr("Tizón"), tr("Luna"), tr("Pelusa"), tr("Garbanzo")],
    "frases_espera": [tr("{perro} se sienta y te espera aquí.")],
    "frases_ven": [tr("{perro} vuelve corriendo a tu lado.")],
    "frases_vigila": [tr("{perro} se tumba junto a tu vehículo. Nadie se acercará.")],
    "frases_enferma": [tr("{perro} está decaído y no come bien: necesita el veterinario de la protectora.")],
    "frases_cura": [tr("El veterinario cura a {perro} y le pone la vacuna. Vuelve a mover el rabo.")],
    "frases_gato_casa": [tr("{gato} sale a recibirte y se te enreda en las piernas.")],
    "frases_gato_esconde": [tr("{gato} no sale a recibirte: lleva días sin que le hagas caso.")],
}, cero=("enferma_pct", "enferma_vacunado_pct", "gato_animo"))


def activo(p):
    try:
        return bool(p.cfg["mascotas_mas"])
    except (KeyError, TypeError, AttributeError):
        return True


@registrar
class Mascotas(Subsistema):
    nombre = "mascotas"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    # ------------------------------------------------------------------ el perro
    def perro_quieto(self, d, dt):
        """extras3.actualizar_perro: si le has dicho que espere o que vigile el coche, se queda en su sitio. True si se queda."""
        st = self.j.mascotas_mas
        if not activo(self.p) or not st.espera:
            return False
        x, y = st.espera
        if d.dist(x, y) > 1.5:
            self.p._andar_hacia(d, x, y, 3.2, dt)
        return True

    def vigila(self, v):
        """¿Tu perro vigila ese vehículo aparcado? (robo_vehiculos.py: así no te lo roban)."""
        st = self.j.mascotas_mas
        if not activo(self.p) or not st.espera or not st.vigila or v is None:
            return False
        from math import hypot
        return hypot(v.x - st.espera[0], v.y - st.espera[1]) <= AJ("vigila_metros")

    def _frase(self, clave):
        return AJ.frase(clave, perro=self.p.j.perro or tr("Tu perro"), gato=self.j.mascotas_mas.gato.get("nombre", ""))

    def opciones_perro(self, Opcion, refrescar):
        """En el menú del perro (menus_extra.menu_perro)."""
        p, st = self.p, self.j.mascotas_mas
        if not activo(p) or p.j.perro_en_casa or p.perro() is None:
            return []
        d = p.perro()

        def esperar(vigilar=False):
            def g():
                st.espera, st.vigila = [d.x, d.y], vigilar
                p.sis.avisos.sonar_y_decir("ladrido", self._frase("frases_vigila" if vigilar else "frases_espera"), True)
                refrescar()
            return g

        def venir():
            st.espera, st.vigila = None, False
            p.sis.avisos.sonar_y_decir("ladrido", self._frase("frases_ven"), True)
            refrescar()
        ops = []
        if st.espera:
            ops.append(Opcion(tr("Ven"), venir, ayuda=tr("Deja de esperar y vuelve a tu lado.")))
        else:
            ops.append(Opcion(tr("Quédate aquí"), esperar(), ayuda=tr("Se queda en este sitio mientras tú sigues. Ven lo trae de vuelta.")))
            coche = next((v for v in getattr(p, "vehiculos", []) if getattr(v, "propio", False) and v is not p.j.veh and v.dist(*p.pos()) <= AJ("vigila_metros")), None) \
                if hasattr(p, "vehiculos") else None
            if coche is not None:
                ops.append(Opcion(tr("Vigila el coche"), esperar(True), ayuda=tr("Se tumba junto a tu vehículo aparcado: mientras lo vigila, no te lo roban.")))
        if st.enfermo:
            ops.append(Opcion(tr("Está enfermo: llévalo al veterinario de la protectora"), ayuda=tr("Enfermo no busca ni defiende, y tiene más hambre.")))
        return ops

    def enfermo(self):
        return activo(self.p) and self.j.mascotas_mas.enfermo

    def opciones_protectora(self, Opcion):
        """En la protectora: el veterinario, la vacuna y adoptar un gato."""
        p, st = self.p, self.j.mascotas_mas
        if not activo(p):
            return []
        ops = []
        if p.j.perro:
            precio = AJ.entero("veterinario_precio") if st.enfermo else AJ.entero("vacuna_precio")

            def vet():
                if not p.pagar(precio):
                    return
                st.enfermo, st.vacuna = False, p.dia + AJ.entero("vacuna_dias")
                p.sis.avisos.sonar_y_decir("ladrido", self._frase("frases_cura"), True)
            vacunado = st.vacuna >= p.dia
            ops.append(Opcion(tr("Veterinario para {perro}: {e} euros").format(perro=p.j.perro, e=precio) + (tr(". Vacunado hasta el día {d}").format(d=st.vacuna) if vacunado else ""), vet,
                              ayuda=tr("Cura a tu perro si está enfermo y le pone la vacuna, que le protege unos días.")))
        if not st.gato:
            nombre = random.choice(AJ.lista("nombres_gato") or [tr("Mishi")])

            def adoptar():
                if not any(getattr(p.lugares.get(c), "tipo", "") == "casa" for c in p.j.propiedades):
                    p.app.decir(tr("Para un gato hace falta una casa tuya."), True)
                    return
                if not p.pagar(AJ.entero("gato_precio")):
                    return
                st.gato = {"nombre": nombre, "vinculo": 30, "hambre": 0}
                p.son("mascota_gato", cat="interfaz")
                p.app.decir(tr("{n} se viene a tu casa. Le darás de comer y le harás caso en el menú de tu casa.").format(n=nombre), True)
            ops.append(Opcion(tr("Adoptar a {n}, un gato para tu casa: {e} euros").format(n=nombre, e=AJ.entero("gato_precio")), adoptar,
                              ayuda=tr("Vive en tu casa y no sale contigo. Si lo cuidas, te sube el ánimo al llegar a casa.")))
        return ops

    # ------------------------------------------------------------------ el gato
    def opciones_casa(self, Opcion, refrescar=None):
        """En el menú de tu casa: tu gato."""
        p, st = self.p, self.j.mascotas_mas
        g = st.gato
        if not activo(p) or not g:
            return []

        def caricia():
            g["vinculo"] = min(100, int(g.get("vinculo", 0)) + AJ.entero("gato_vinculo_caricia"))
            p.son("mascota_gato", cat="interfaz")
            p.app.decir(tr("{n} ronronea.").format(n=g["nombre"]), True)

        def comida():
            g["hambre"] = 0
            g["vinculo"] = min(100, int(g.get("vinculo", 0)) + AJ.entero("gato_vinculo_comida"))
            p.son("mascota_gato", cat="interfaz")
            p.app.decir(tr("Le pones comida a {n}. Come despacio, mirándote de reojo.").format(n=g["nombre"]), True)
        estado = tr("con hambre") if int(g.get("hambre", 0)) >= 50 else tr("bien")
        return [Opcion(tr("{n}, tu gato: {e}, cariño {v} de 100").format(n=g["nombre"], e=estado, v=g.get("vinculo", 0)),
                       ayuda=tr("Dale de comer cada día y hazle caso: así te recibe al llegar y te sube el ánimo.")),
                Opcion(tr("Acariciar a {n}").format(n=g["nombre"]), caricia, ayuda=tr("Le das cariño a tu mascota: se pone contenta y te hace más caso.")), Opcion(tr("Dar de comer a {n}").format(n=g["nombre"]), comida, ayuda=tr("Le das de comer a tu mascota."))]

    def opciones_lugar(self, l):
        """En tu casa: tu gato, que sale a recibirte una vez al día (golpes_oficios.con_lugar)."""
        p = self.p
        if getattr(l, "tipo", "") != "casa" or getattr(l, "id", None) not in p.j.propiedades or not self.j.mascotas_mas.gato:
            return []
        if getattr(self, "_recibido", None) != p.dia:
            self._recibido = p.dia
            self.al_llegar_a_casa()
        return self.opciones_casa(Opcion)

    def al_llegar_a_casa(self):
        """Al entrar en tu casa: tu gato te recibe (o no)."""
        p, g = self.p, self.j.mascotas_mas.gato
        if not activo(p) or not g:
            return
        if int(g.get("vinculo", 0)) >= 40 and int(g.get("hambre", 0)) < 80:
            p.cambiar_animo(AJ("gato_animo"))
            p.sis.avisos.sonar_y_decir("mascota_gato", self._frase("frases_gato_casa"))
        elif int(g.get("vinculo", 0)) < 20:
            p.decir(self._frase("frases_gato_esconde"))

    # ------------------------------------------------------------------ cada día
    def _al_dia(self, dia):
        p, st = self.p, self.j.mascotas_mas
        if not activo(p):
            return
        if p.j.perro and not st.enfermo:
            prob = AJ("enferma_vacunado_pct") if st.vacuna >= dia else AJ("enferma_pct")
            if random.random() * 100 < prob:
                st.enfermo = True
                p.sis.avisos.sonar_y_decir("mascota_perro", self._frase("frases_enferma"))
        g = st.gato
        if g:
            g["hambre"] = min(100, int(g.get("hambre", 0)) + AJ.entero("gato_hambre_dia"))
            if g["hambre"] >= 80:
                g["vinculo"] = max(0, int(g.get("vinculo", 0)) - 5)


def opciones(si_no):
    return [si_no("mascotas_mas", tr("Más cosas con tu perro, y un gato en casa"),
                  tr("Con sí, que es lo de serie, en el menú del perro, con Mayúsculas Y, está Quédate aquí, Ven y Vigila el coche: mientras vigila tu vehículo aparcado, "
                     "no te lo roban. De vez en cuando se pone malo, menos si está vacunado: enfermo no busca ni defiende hasta que lo lleva el veterinario de la "
                     "protectora. Allí también se adopta un gato, que vive en tu casa y te sube el ánimo al llegar si lo cuidas. Con no, nada de esto."))]
