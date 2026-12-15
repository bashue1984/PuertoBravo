"""Lo que publican los tuyos en El Muelle (1.8.5, foro 979). Opción «muelle_gente» (Opciones, Vida, reputación y consecuencias).

Tu pareja, la gente con la que te llevas bien y tus conocidos de la calle también publican en la red social: un plan,
una foto de la playa, una queja del trabajo... Cada día, unas cuantas cosas nuevas. En el móvil, El Muelle, «Lo que
publican los tuyos», y con Intro en una publicación:

- Darle a «Me gusta»: un poco más de confianza.
- Comentar algo bonito: algo más.
- Comentar algo borde: la relación se resiente; con tu pareja, más.

Una vez por publicación. Si tu pareja publica y en todo el día no le haces ni caso, no pasa nada: esto no castiga.

Subsistema p.sis.muelle; lo que has hecho hoy va en j.muelle (estado_muelle.py). Los textos están en los datos
(vida_cotidiana.json, sección muelle_gente) y en el editor.
"""
import random

from . import contenido, contactos_vivos as CV
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar

AJ = Ajustes("muelle_gente", {
    "cada_dia": 4, "pareja_pct": 70, "gusta": 1, "bonito": 2, "borde": -3, "borde_pareja": -6, "conocido_gusta": 2, "conocido_bonito": 4, "conocido_borde": -6,
}, {
    "frases_pareja": [tr("{n}: Hoy me acuerdo de ti a cada rato. ¿Cenamos juntos?"), tr("{n}: Paseo por {barrio} esta tarde. Hace un día precioso."),
                      tr("{n}: Café, sol y una buena canción. Así sí."), tr("{n}: Hay gente que te alegra el día sin hacer nada. Lo sabes.")],
    "frases_amigo": [tr("{n}: Por fin libre. ¿Alguien se apunta a algo esta noche?"), tr("{n}: Lo que hay que aguantar en el trabajo... Mejor no digo nada."),
                     tr("{n}: Foto de {barrio} al atardecer. Esta ciudad tiene algo."), tr("{n}: Recomiéndame una serie, que me aburro.")],
    "frases_conocido": [tr("{n}: Hoy en {barrio} han abierto un sitio nuevo. Ya os contaré."), tr("{n}: Menudo tráfico en {ciudad} esta mañana."),
                        tr("{n}: Quien encuentre unas llaves con un llavero de ancla, que me avise."), tr("{n}: Domingo de mercado. Lo mejor de la semana.")],
    "frases_gusta": [tr("Le das a «Me gusta» a lo de {n}.")],
    "frases_bonito": [tr("Le comentas algo bonito a {n}. Te contesta con un corazón.")],
    "frases_borde": [tr("Le comentas algo borde a {n}. No te contesta.")],
    "frases_borde_pareja": [tr("Le comentas algo borde a {n} delante de todo el mundo. Te escribe por privado: «¿A qué ha venido eso?»")],
    "frases_ya": [tr("Ya has dicho algo en esa publicación.")],
}, cero=("pareja_pct", "gusta", "bonito", "conocido_gusta", "conocido_bonito"))


def activo(p):
    return contenido.permite(p, "muelle_gente") and bool(p.cfg["red_social_movil"]) and bool(p.cfg["muelle_gente"])


@registrar
class MuelleGente(Subsistema):
    nombre = "muelle"

    def _autores(self):
        """(clave, nombre, tipo, ref): tu pareja, la gente con la que hay confianza y tus conocidos con amistad."""
        p, j = self.p, self.j
        out = []
        if j.pareja and hasattr(p, "persona_social"):
            q = p.persona_social(j.pareja)
            if q:
                out.append(("s:" + q["id"], q["nombre"], "pareja", q["id"]))
        for pid, r in sorted((getattr(j, "relaciones", None) or {}).items()):
            if pid == j.pareja or not isinstance(r, dict) or int(r.get("afinidad", 0)) < 15:
                continue
            q = p.persona_social(pid) if hasattr(p, "persona_social") else None
            if q:
                out.append(("s:" + pid, q["nombre"], "amigo", pid))
        for k in CV.conocidos(p):
            if k.get("nombre"):
                out.append(("c:" + k["nombre"], k["nombre"], "conocido", k))
        return out

    def publicaciones(self):
        """Las de hoy: siempre las mismas en todo el día."""
        p = self.p
        if not activo(p):
            return []
        rng = random.Random(f"muelle-gente-{getattr(self.j, 'semilla', 0)}-{p.dia}")
        autores = self._autores()
        x, y = p.pos()
        barrio, ciudad = p.mundo.barrio(x, y)["nombre"], p.mundo.nombre
        elegidos = [a for a in autores if a[2] == "pareja" and rng.random() * 100 < AJ("pareja_pct")]
        resto = [a for a in autores if a[2] != "pareja"]
        rng.shuffle(resto)
        elegidos += resto[:max(0, AJ.entero("cada_dia") - len(elegidos))]
        out = []
        for clave, nombre, tipo, ref in elegidos:
            texto = rng.choice(AJ.lista("frases_" + tipo) or [tr("{n}: Buenos días.")])
            out.append({"id": f"{p.dia}:{clave}", "nombre": nombre, "tipo": tipo, "ref": ref,
                        "texto": texto.replace("{n}", nombre).replace("{barrio}", barrio).replace("{ciudad}", ciudad)})
        return out

    def reaccionar(self, pub, que):
        """que: gusta, bonito o borde. Devuelve la frase."""
        p, st = self.p, self.j.muelle
        if (not CV.vigente(p, pub["ref"]) if pub["tipo"] == "conocido" else not CV.social(p, pub["ref"])):
            return tr("Esta persona ha fallecido.")
        if st.dia != p.dia:
            st.dia, st.hechos = p.dia, {}
        if pub["id"] in st.hechos:
            p.app.son("error")
            return AJ.frase("frases_ya")
        st.hechos[pub["id"]] = que
        if pub["tipo"] == "conocido":
            k = pub["ref"]
            k["amistad"] = max(0, min(100, int(k.get("amistad", 0)) + AJ.entero("conocido_" + que)))
        else:
            n = AJ.entero("borde_pareja") if que == "borde" and pub["tipo"] == "pareja" else AJ.entero(que)
            p.sumar_afinidad(pub["ref"], n)
        p.son("red_notificacion", cat="interfaz", vol=0.5)
        clave = "frases_borde_pareja" if que == "borde" and pub["tipo"] == "pareja" else "frases_" + que
        return AJ.frase(clave, n=pub["nombre"])

    def menu(self):
        from .menus import Menu, Opcion
        p, app = self.p, self.p.app

        def abrir(pub):
            def f():
                def hacer(que):
                    def g():
                        app.cerrar(m2)
                        p.decir(self.reaccionar(pub, que), True)
                    return g
                m2 = Menu(app, pub["texto"], [
                    Opcion(tr("Me gusta"), hacer("gusta"), ayuda=tr("Un poco más de confianza.")),
                    Opcion(tr("Comentar algo bonito"), hacer("bonito"), ayuda=tr("Algo más de confianza.")),
                    Opcion(tr("Comentar algo borde"), hacer("borde"), ayuda=tr("La relación se resiente; con tu pareja, más.")),
                    Opcion(tr("Volver"), lambda: app.cerrar(m2))])
                app.abrir(m2)
            return f
        pubs = self.publicaciones()
        ops = [Opcion(pub["texto"], abrir(pub), ayuda=tr("Intro: darle a «Me gusta» o comentar. Una vez por publicación.")) for pub in pubs] or \
            [Opcion(tr("Hoy no ha publicado nadie de los tuyos"), ayuda=tr("Publican tu pareja, la gente con la que te llevas bien y tus conocidos de la calle."))]
        ops.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
        m = Menu(app, tr("Lo que publican los tuyos"), ops)
        app.abrir(m)

    def opcion_menu(self, Opcion):
        if not activo(self.p):
            return []
        return [Opcion(tr("Lo que publican los tuyos"), self.menu,
                       ayuda=tr("Tu pareja, la gente con la que te llevas bien y tus conocidos también publican. Darles a «Me gusta» o comentar cambia la relación."))]


def opciones(si_no, D):
    return [si_no("muelle_gente", tr("Tu gente publica en El Muelle"),
                  tr("Con sí, que es lo de serie, tu pareja, la gente con la que te llevas bien y tus conocidos de la calle también publican en El Muelle, unas "
                     "cuantas cosas al día. En El Muelle, Lo que publican los tuyos, con Intro en una publicación le das a Me gusta, comentas algo bonito, que acerca, "
                     "o algo borde, que aleja; con tu pareja, más. Una vez por publicación. Con no, solo publica la gente de la ciudad, como antes."),
                  depende=D("red_social_movil"))]
