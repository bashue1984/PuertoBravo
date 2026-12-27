"""Carnés y licencias (1.8.6, issue 141): el examen de la autoescuela, el carné de moto y la licencia de armas.

- En la Autoescuela Volante (cualquier academia con el curso de conducción): el carné de moto, con su examen teórico de
  tres preguntas, que se contesta en un menú, y su práctico, que sale mejor cuanto mejor conduces. Con la opción «desde
  cero», tampoco empiezas con el de coche: se saca igual.
- En el club de tiro (cualquier academia con el curso de puntería): la licencia de armas, con su psicotécnico y una
  prueba de tiro. Con antecedentes graves no te la dan.
- Lo que cambia: conducir una moto, un scooter o un quad sin carné delante de un agente es un delito, como conducir sin
  carné; y con licencia de armas, en una detención leve no te quitan las armas cortas ni las de caza, que son legales.
  Una vez al día se puede repetir el examen que suspendas.

Opción «Carnés y licencias» (Opciones, Vida, reputación y consecuencias): realista, que es lo de serie (tienes el de coche;
la moto y las armas se sacan), desde cero (también el de coche) o no, como antes. Subsistema p.sis.carnes; el estado en
j.carnes (estado_evolucion.py).
"""
import random

from . import contenido
from .i18n import tr
from . import simulacros
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Menu, Opcion
from .formato import euros
from . import motos

AJ = Ajustes("carnes", {"precio_coche": 450, "precio_moto": 300, "precio_armas": 600, "practico_base": 35, "practico_nivel": 8,
                        "tiro_base": 40, "tiro_nivel": 8, "aciertos": 2, "horas_teorico": 1, "horas_practico": 2},
             {"preguntas_conducir": [tr("En un paso de peatones sin semáforo, ¿quién pasa primero?|El peatón|Quien llegue antes|El vehículo más grande"),
                                     tr("Con lluvia, la distancia de frenado...|Aumenta|Disminuye|No cambia"),
                                     tr("Un semáforo en ámbar fijo significa...|Detenerse si es posible hacerlo con seguridad|Acelerar para pasar|Que puedes girar siempre"),
                                     tr("Para adelantar a una bicicleta hay que dejar...|Al menos un metro y medio|Medio metro|Lo que quepa"),
                                     tr("Si oyes la sirena de una ambulancia detrás...|Te apartas y le dejas paso|Aceleras para no estorbar|Te paras en seco en mitad del carril"),
                                     tr("Antes de cambiar de carril hay que...|Mirar los espejos y poner el intermitente|Tocar el claxon|Frenar"),
                                     tr("Con el casco de la moto mal abrochado...|No protege y es una infracción|No pasa nada|Solo es infracción en carretera")],
              "frases_aprobado_teorico": [tr("Has aprobado el teórico: {n} de 3. Ahora el práctico.")],
              "frases_suspenso_teorico": [tr("Suspendes el teórico: {n} de 3. Puedes repetirlo mañana.")],
              "frases_aprobado": [tr("¡Aprobado! El examinador te da la mano: ya tienes {carne}.")],
              "frases_suspenso": [tr("El examinador niega con la cabeza: suspendes el práctico. Puedes repetirlo mañana.")],
              "frases_licencia": [tr("Pasas el psicotécnico y la prueba de tiro: ya tienes la licencia de armas.")],
              "frases_licencia_no": [tr("Fallas la prueba de tiro. Puedes repetirla mañana.")],
              "frases_licencia_antecedentes": [tr("Con antecedentes graves no te dan la licencia de armas.")],
              "frases_sin_carne_moto": [tr("Un agente te reconoce: conduces una moto sin carné.")],
              "frases_aviso": [tr("Para esto hace falta {carne}, y no lo tienes: si te ve un agente, es un delito. Se saca en la autoescuela.")]},
             cero=("practico_base", "tiro_base", "horas_teorico", "horas_practico"))

LEGALES = ("pistola", "revolver", "escopeta", "rifle", "carabina", "rifle_palanca", "escopeta_corredera")      # las armas que cubre la licencia
_AZAR = random.Random()                                         # sus tiradas no tocan el azar del resto del juego


def _cfg(p, k, serie):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


@registrar
class Carnes(Subsistema):
    nombre = "carnes"

    def conectar(self, eventos):
        self._avisado = {}                                      # {carné: día en que se dijo que te falta}

    def modo(self):
        v = _cfg(self.p, "carnes", "realista")
        return v if v in ("realista", "desde_cero", "no") else "realista"

    def activo(self):
        return self.modo() != "no" and contenido.permite(self.p, "carnes")

    def st(self):
        return self.j.carnes

    def tiene(self, que):
        if not self.activo():
            return True
        if que == "coche" and self.modo() == "realista":
            return True
        return que in self.st().tiene

    def nombre_carne(self, que):
        return {"coche": tr("el carné de coche"), "moto": tr("el carné de moto"), "armas": tr("la licencia de armas")}.get(que, que)

    def resumen(self):
        if not self.activo():
            return ""
        partes = [self.nombre_carne(q) for q in ("coche", "moto", "armas") if self.tiene(q)]
        return tr("Tienes {l}.").format(l=", ".join(partes)) if partes else tr("No tienes ningún carné ni licencia.")

    # ------------------------------------------------------------------ lo que cambia
    def sin_carne(self, v):
        """realismo.vigilar_velocidad: ¿conduces sin el carné que pide este vehículo?"""
        return bool(self.falta(v))

    def falta(self, v):
        """El carné que pide este vehículo y no tienes: "moto", "coche" o "". El buggy, de cuatro ruedas, es un coche."""
        if not self.activo() or v is None:
            return ""
        modelo = getattr(v, "modelo", {}) or {}
        if modelo.get("motor") == "motor_bici" or modelo.get("vuela") or modelo.get("barco"):
            return ""
        que = "moto" if motos.dos_ruedas(modelo) and modelo.get("id") not in motos.AJ.lista("excluidos") else "coche"
        return "" if self.tiene(que) else que

    def frase_delito(self, v):
        """Lo que se dice cuando un agente te ve: si es por el de moto, se nota, que los puntos son del de coche."""
        if self.p.j.carne_puntos > 0 and self.falta(v) == "moto":
            return AJ.frase("frases_sin_carne_moto")
        return tr("Un agente te reconoce: conduces sin carné.")

    def avisar(self, v):
        """Al arrancar con lo que no puedes llevar, una vez al día por cada carné: qué te falta y dónde se saca."""
        que = self.falta(v)
        if que and self._avisado.get(que) != self.p.dia:
            self._avisado[que] = self.p.dia
            self.p.decir(AJ.frase("frases_aviso", carne=self.nombre_carne(que)))

    def con_licencia(self, ident, armas_d):
        """combate, al detenerte con poca búsqueda: las armas legales con licencia no te las quitan."""
        if not self.activo() or not self.tiene("armas"):
            return False
        a = armas_d.get(ident) or {}
        return ident in LEGALES or a.get("legal")

    # ------------------------------------------------------------------ los exámenes
    def opciones_academia(self, l):
        if not self.activo():
            return []
        p = self.p
        cursos = l.get("cursos") or []
        ops = []
        hoy = self.st().intento.get

        def motivo(que):
            return tr(" Hoy ya te has examinado: mañana.") if hoy(que) == p.dia else ""
        if "conduccion" in cursos:
            for que in ("coche", "moto"):
                if self.tiene(que):
                    continue
                precio = AJ.entero("precio_" + que)
                ops.append(Opcion(lambda que=que, precio=precio: tr("Sacarte {c}: {e}").format(c=self.nombre_carne(que), e=euros(precio)) + motivo(que),
                                  (lambda que=que: self.examen(que)),
                                  ayuda=tr("Un examen teórico de tres preguntas y un práctico, que sale mejor cuanto mejor conduces. Si suspendes, mañana otra vez.")))
        if "punteria" in cursos and not self.tiene("armas"):
            ops.append(Opcion(lambda: tr("Sacarte la licencia de armas: {e}").format(e=euros(AJ.entero("precio_armas"))) + motivo("armas"), self.licencia,
                              ayuda=tr("Psicotécnico y prueba de tiro, que sale mejor cuanto mejor apuntas. Con antecedentes graves no te la dan. Con ella, "
                                       "en una detención leve no te quitan las armas cortas ni las de caza.")))
        return ops

    def examen(self, que):
        p, st = self.p, self.st()
        if st.intento.get(que) == p.dia:
            return p.app.decir(tr("Hoy ya te has examinado. Vuelve mañana."), True)
        if not p.pagar(AJ.entero("precio_" + que)):
            return None
        st.intento[que] = p.dia
        preguntas = [x.split("|") for x in AJ.lista("preguntas_conducir") if x.count("|") >= 2]
        _AZAR.shuffle(preguntas)
        self._preguntar(que, preguntas[:3], 0, preguntas[:3])

    def _preguntar(self, que, preguntas, aciertos, serie=None):
        p = self.p
        if not preguntas:
            if serie and aciertos < len(serie) and simulacros.activo(p):
                # Se corrige y repite la misma serie sin pagar otra vez ni bloquear el día.
                self.st().intento.pop(que, None)
                def repetir():
                    p.app.cerrar(revision)
                    self.st().intento[que] = p.dia
                    self._preguntar(que, serie, 0, serie)
                revision = Menu(p.app, simulacros.repaso(serie), [
                    Opcion(tr("Repetir el teórico"), repetir, ayuda=tr("Repite estas preguntas sin volver a pagar. Escape vuelve a la autoescuela."))])
                p.app.abrir(revision)
                return
            return self._fin_teorico(que, aciertos)
        texto, buena, *malas = preguntas[0]
        respuestas = [buena] + malas
        _AZAR.shuffle(respuestas)

        def responder(r):
            def f():
                p.app.cerrar(m)
                self._preguntar(que, preguntas[1:], aciertos + (1 if r == buena else 0), serie)
            return f
        m = Menu(p.app, texto, [Opcion(r, responder(r), ayuda=tr("Tu respuesta.")) for r in respuestas], escapable=False)
        p.app.abrir(m)

    def _fin_teorico(self, que, aciertos):
        p = self.p
        p.pasar_horas(AJ.entero("horas_teorico"))
        if aciertos < AJ.entero("aciertos"):
            p.app.son("error")
            return p.app.decir(AJ.frase("frases_suspenso_teorico", n=aciertos), True)
        p.decir(AJ.frase("frases_aprobado_teorico", n=aciertos))
        return self.practico(que)

    def practico(self, que, azar=_AZAR):
        p, st = self.p, self.st()
        p.pasar_horas(AJ.entero("horas_practico"))
        prob = AJ("practico_base") + AJ("practico_nivel") * p.nivel("conduccion")
        if azar.random() * 100 >= prob:
            p.app.son("error")
            return p.app.decir(AJ.frase("frases_suspenso"), True)
        if que not in st.tiene:
            st.tiene.append(que)
        if que == "coche" and p.j.carne_puntos <= 0:
            p.j.carne_puntos = 8
        p.son("nivel", cat="interfaz")
        return p.app.decir(AJ.frase("frases_aprobado", carne=self.nombre_carne(que)), True)

    def licencia(self, azar=_AZAR):
        p, st = self.p, self.st()
        if st.intento.get("armas") == p.dia:
            return p.app.decir(tr("Hoy ya te has examinado. Vuelve mañana."), True)
        graves = [a for a in (p.hon_antecedentes() if hasattr(p, "hon_antecedentes") else []) if int(a.get("g", 1) or 1) >= 3]
        if graves:
            return p.app.decir(AJ.frase("frases_licencia_antecedentes"), True)
        if not p.pagar(AJ.entero("precio_armas")):
            return None
        st.intento["armas"] = p.dia
        p.pasar_horas(2)
        if azar.random() * 100 >= AJ("tiro_base") + AJ("tiro_nivel") * p.nivel("punteria"):
            p.app.son("error")
            return p.app.decir(AJ.frase("frases_licencia_no"), True)
        st.tiene.append("armas")
        p.son("nivel", cat="interfaz")
        return p.app.decir(AJ.frase("frases_licencia"), True)


def opciones(lista_p):
    return [lista_p("carnes", tr("Carnés y licencias"), {"realista": tr("realista"), "desde_cero": tr("desde cero"), "no": tr("no")},
                    tr("Con realista, que es lo de serie, tienes el carné de coche, pero para una moto, un scooter o un quad hace falta el de moto, que se saca en la "
                       "autoescuela con su examen teórico y práctico; conducirla sin él delante de un agente es un delito. La licencia de armas se saca en el club de "
                       "tiro: con ella, en una detención leve no te quitan las armas cortas ni las de caza. Con desde cero, tampoco empiezas con el de coche. Con no, como antes."))]
