"""Los estudios por cursos: el colegio, el instituto y el título que se saca al acabarlos.

Aquí está lo común a tus hijos (cursos_hijos.py) y a ti (cursos_adultos.py): los cursos con sus asignaturas, las preguntas de
los exámenes, cómo se pregunta en una escena y para qué sirve después el título de instituto:

- Cada curso (cursos_escuela, en los datos) tiene su número, su etapa y sus asignaturas. Se empieza por el primero y cada
  año toca el siguiente. Al acabar hay un examen; lo que se suspende va a la recuperación, y con demasiado suspendido se repite.
- Las preguntas (preguntas_curso) son de una asignatura y valen para unos cursos. La primera respuesta es la buena; al
  preguntarlas salen en otro orden, y no se repiten las últimas.
- El título abarata la matrícula de la universidad, quita una sesión a los títulos de las academias, da un mérito al firmar
  un contrato fijo y algo más de nómina.

Opciones: «cursos_escolares» (los de tus hijos), «examenes_hijos» (si les ayudas) y «cursos_propios» (los tuyos). En un
servidor en línea no hay cursos. Subsistema p.sis.cursos."""
import random

from . import universidad
from .ajustes import Ajustes
from .i18n import tr
from .subsistemas import Subsistema, registrar

TITULO = "instituto"                                             # su identificador entre tus títulos (j.titulos)
ETAPAS = ("colegio", "instituto", "adultos")

AJ = Ajustes("cursos_escolares", {
    "edad_primero": 7, "nota_aprobado": 5, "base": 3.5, "base_estudios": 5, "aptitud": 1.2, "azar": 0.9, "falta": 0.5, "suave": 1, "exigente": 1,
    "repaso_punto": 1, "repaso_tope": 2.5, "repaso_telefono_pct": 50, "repaso_preguntas": 3, "repaso_minutos": 45, "repaso_carino": 3, "repaso_estudios": 1,
    "recuperacion_mas": 1.5, "pendientes_max": 1, "nota_buena": 7, "buena_estudios": 2, "suspenso_estudios": 1, "repetir_animo": 5, "repetir_carino": 2,
    "titulo_animo": 12, "titulo_carino": 5, "examen_preguntas": 2, "examen_peso_pct": 60,
    "adulto_precio": 600, "adulto_dias": 6, "adulto_estudios": 45,
    "propio_precio": 90, "propio_clases": 5, "clase_horas": 2, "examen_horas": 2, "prep_apuntes": 2, "prep_preguntar": 2.5, "prep_charlar": 0.5, "prep_dormir": 0,
    "prep_pizarra": 1.5, "pizarra_pct": 60, "prep_repaso": 1.5, "prep_repite_pct": 50, "examen_propio_pct": 70, "recuperar_dias": 2, "propio_sueno": 5,
    "propio_animo": 15, "propio_prestigio": 5,
    "uni_descuento": 20, "sesiones_menos": 1, "merito_inicial": 1, "plus_nomina": 5,
}, {
    "ocupaciones_titulo": ["universidad"],
    "nombres_profesores": ["Aurora Ledesma", "Tomás Riquelme", "Elvira Montes", "Gaspar Ochoa", "Nuria Salcedo", "Bruno Escudero"],
    "frases_empieza": [tr("{n} empieza {curso}."), tr("Mochila nueva y nervios: {n} empieza {curso}.")],
    "frases_pasa": [tr("{n} pasa a {curso}, con un {media} de media."), tr("Curso aprobado: {n} tiene un {media} y empieza {curso}.")],
    "frases_pasa_bien": [tr("¡Notazas! {n} acaba con un {media} y pasa a {curso}."), tr("{n} te enseña las notas con orgullo: un {media}. Pasa a {curso}.")],
    "frases_suspende": [tr("{n} suspende {asigs}. Mañana tiene la recuperación."), tr("{n} te enseña las notas mirando al suelo: suspende {asigs}. La recuperación es mañana.")],
    "frases_recupera": [tr("{n} aprueba la recuperación y sigue en {curso}."), tr("¡Recuperado! {n} respira y sigue en {curso}.")],
    "frases_pendiente": [tr("{n} no recupera {asigs}, pero pasa de curso con eso pendiente: sigue en {curso}.")],
    "frases_repite": [tr("{n} no aprueba la recuperación: le toca repetir {curso}."), tr("No ha podido ser: {n} repite {curso}. Necesita que le eches una mano.")],
    "frases_titulo": [tr("¡{n} ha acabado el instituto! Ya tiene su título, con un {media} en el último curso."),
                      tr("{n} cruza la puerta del instituto por última vez, con el título en la mano.")],
    "frases_sin_titulo": [tr("{n} cumple la mayoría de edad y deja el instituto en {curso}, sin el título. Si quieres, puedes pagarle el instituto para adultos.")],
    "frases_examen_hoy": [tr("Hoy tiene los exámenes de fin de curso.")],
    "frases_repaso_entra": [tr("{n} extiende los libros en la mesa. «A ver si me acuerdo de algo»."), tr("Os sentáis juntos con los apuntes. {n} suspira: «Empieza por lo difícil»."),
                            tr("{n} te pasa el cuaderno: «Pregúntame, pero ayúdame si me atasco».")],
    "frases_repaso_telefono": [tr("{n} pone el manos libres y abre el cuaderno: «Venga, pregúntame».")],
    "frases_repaso_bien": [tr("Eso es. {n} lo apunta."), tr("«¡Ah, claro!», dice {n}, y lo escribe."), tr("Correcto. {n} asiente: ya no se le olvida.")],
    "frases_repaso_mal": [tr("No era eso. Lo buscáis en el libro: {buena}."), tr("{n} mira la solución y se ríe: era {buena}.")],
    "frases_repaso_fin": [tr("Cerráis los libros. {n} va más tranquil{o} al examen."), tr("«Gracias», dice {n}. Y lo dice de verdad.")],
    "frases_examen_entra": [tr("Os ponéis con el examen de {n}: folio en blanco, lápiz y silencio.")],
    "frases_examen_fin": [tr("{n} entrega el examen. Mañana, las notas.")],
    "frases_adulto_paga": [tr("Pagas la matrícula. {n} se apunta al instituto para adultos: en {dias} días se examina.")],
    "frases_adulto_titulo": [tr("{n} te llama, content{o}: ¡ha aprobado! Ya tiene el título de instituto.")],
    "frases_clase_entra": [tr("Suena el timbre. {profesor} entra con una carpeta: «Hoy toca {asignatura}»."), tr("Te sientas entre compañeros de todas las edades. {profesor} empieza con {asignatura}."),
                           tr("{profesor} escribe en la pizarra: {asignatura}. Alguien saca un termo de café.")],
    "frases_apuntes": [tr("Lo apuntas todo, con flechas y subrayados."), tr("Llenas dos páginas de apuntes.")],
    "frases_preguntar": [tr("Levantas la mano. {profesor} se alegra: «Muy buena pregunta»."), tr("Preguntas sin vergüenza, y media clase te lo agradece.")],
    "frases_charlar": [tr("Charlas bajito con quien tienes al lado: también trabaja de día y estudia de noche.")],
    "frases_dormir": [tr("Cierras los ojos un segundo. Cuando los abres, la pizarra está llena y no entiendes nada.")],
    "frases_pizarra": [tr("{profesor} te señala: «A la pizarra».")],
    "frases_pizarra_bien": [tr("Lo has clavado. {profesor} asiente y sigue."), tr("Bien. Vuelves a tu sitio con la cabeza alta.")],
    "frases_pizarra_mal": [tr("No era así. {profesor} lo explica: {buena}.")],
    "frases_clase_fin": [tr("Suena el timbre y se recoge el aula.")],
    "frases_propio_examen": [tr("{profesor} reparte los exámenes: «Con calma. Ya habéis hecho lo más difícil, que es venir».")],
    "frases_propio_pasa": [tr("¡Apruebas {curso}! Media: {media}. Ya puedes matricularte en el siguiente.")],
    "frases_propio_suspende": [tr("Te quedan {asigs}. Puedes recuperarlo dentro de {dias} días; lo aprobado se guarda.")],
    "frases_propio_pendiente": [tr("No recuperas {asigs}, pero te dejan pasar con eso pendiente. Curso acabado, con un {media}.")],
    "frases_propio_repite": [tr("La recuperación no sale: te toca repetir {curso}. No empiezas de cero, algo de lo estudiado te queda.")],
    "frases_propio_titulo": [tr("{profesor} te da la mano y un papel con tu nombre: el título de instituto. Te aplaude toda la clase.")],
}, cero=("aptitud", "azar", "falta", "suave", "exigente", "repaso_telefono_pct", "repaso_carino", "repaso_estudios", "recuperacion_mas", "pendientes_max", "buena_estudios",
         "suspenso_estudios", "repetir_animo", "repetir_carino", "titulo_animo", "titulo_carino", "examen_peso_pct", "adulto_precio", "propio_precio", "prep_charlar", "prep_dormir",
         "pizarra_pct", "prep_repite_pct", "recuperar_dias", "propio_sueno", "propio_animo", "propio_prestigio", "uni_descuento", "sesiones_menos", "merito_inicial",
         "plus_nomina", "base", "adulto_estudios"))

# De serie, si faltan en los datos: los cursos sin preguntas no se pueden jugar, pero siguen pasando
_CURSOS = [{"id": "colegio1", "n": 1, "etapa": "colegio", "nombre": tr("primero de colegio"), "asignaturas": [tr("lengua"), tr("matemáticas")]}]
CURSOS = {}                                                      # {número: curso} del colegio y del instituto, seguidos
ADULTOS = []                                                     # los del instituto para adultos, en orden
PREGUNTAS = []


def opciones(si_no, lista_p, D):
    hijos = D("tener_hijos")
    return [
        lista_p("cursos_escolares", tr("El colegio y el instituto de tus hijos, por cursos"),
                {"normal": tr("normal"), "suave": tr("suave"), "exigente": tr("exigente"), "no": tr("no")},
                tr("Cada año tus hijos hacen un curso, con sus asignaturas y sus notas. Al acabar se examinan; lo que suspenden va a la recuperación, y si les queda demasiado, "
                   "repiten. Cuentan sus estudios, las faltas y lo que les ayudas a repasar. Al acabar el instituto tienen un título, que les hace falta para la universidad. Con "
                   "suave, las notas suben y nadie repite. Con exigente, bajan y no se pasa con nada pendiente. Con no, van a clase como antes, sin cursos."), depende=hijos),
        lista_p("examenes_hijos", tr("Ayudar a tus hijos con los exámenes"),
                {"repaso": tr("repasar con ellos"), "jugar": tr("repasar y hacer el examen juntos"), "solos": tr("que se apañen solos")},
                tr("Con repasar con ellos, en el menú de cada hijo le preguntas la lección una vez al día: contestas tú, y cada acierto le sube la nota. Con hacer el examen juntos, "
                   "además contestas las preguntas del examen de fin de curso. Con solos, sus notas no dependen de ti y solo te cuentan cómo ha ido."),
                depende=D("tener_hijos", "cursos_escolares", cuando=lambda c: c["tener_hijos"] and c["cursos_escolares"] != "no")),
        lista_p("cursos_propios", tr("Sacarte tú el título de instituto"),
                {"clases": tr("a tu ritmo"), "ano": tr("un curso cada año"), "no": tr("no")},
                tr("En las academias hay un instituto para adultos: cada curso tiene sus clases, su examen con preguntas y su recuperación. El título abarata la universidad, acorta "
                   "los estudios de las academias y ayuda en los contratos fijos. Con a tu ritmo, te examinas cuando acabas las clases. Con un curso cada año, el examen llega cuando pasa un "
                   "año del juego. Con no, no se ofrece; el título que ya tengas sigue valiendo. En un servidor en línea no está."))]


def configurar(datos):
    """Los cursos y las preguntas de los datos (y de los mods)."""
    CURSOS.clear()
    del ADULTOS[:], PREGUNTAS[:]
    for x in (datos or {}).get("cursos_escuela") or _CURSOS:
        try:
            c = {"id": str(x["id"]), "n": int(x.get("n", 1)), "etapa": x.get("etapa") if x.get("etapa") in ETAPAS else "colegio",
                 "nivel": int(x.get("nivel") or x.get("n", 1)), "nombre": str(x.get("nombre") or x["id"]), "asignaturas": [str(a) for a in x.get("asignaturas") or [] if str(a).strip()]}
        except (KeyError, TypeError, ValueError):
            continue
        if not c["asignaturas"]:
            continue
        if c["etapa"] == "adultos":
            ADULTOS.append(c)
        else:
            CURSOS[c["n"]] = c
    ADULTOS.sort(key=lambda c: c["n"])
    for x in (datos or {}).get("preguntas_curso") or []:
        ops = [str(o) for o in x.get("respuestas") or [] if str(o).strip()]
        if str(x.get("pregunta") or "").strip() and len(ops) >= 2:
            PREGUNTAS.append({"id": str(x.get("id")), "asignatura": str(x.get("asignatura", "")), "desde": _n(x.get("desde"), 1), "hasta": _n(x.get("hasta"), 99),
                              "pregunta": str(x["pregunta"]), "respuestas": ops})


def _n(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float(serie)


def ultimo():
    return max(CURSOS) if CURSOS else 0


def nota_txt(n):
    return ("%.1f" % max(0.0, min(10.0, float(n)))).replace(".0", "").replace(".", ",")


def lista_txt(nombres):
    nombres = [str(n) for n in nombres]
    return "".join(nombres) if len(nombres) < 2 else tr("{a} y {b}").format(a=", ".join(nombres[:-1]), b=nombres[-1])


def media(notas):
    return sum(notas.values()) / len(notas) if notas else 0.0


@registrar
class Cursos(Subsistema):
    nombre = "cursos"

    def __init__(self, p):
        super().__init__(p)
        self.azar = random.Random()
        self._vistas = []                                        # las últimas preguntas hechas, para no repetirlas

    # ------------------------------------------------------------------ las preguntas
    def preguntas(self, asignatura, n, cuantas):
        """Unas cuantas preguntas de esa asignatura que valgan para el curso, sin repetir las últimas mientras haya otras."""
        todas = [q for q in PREGUNTAS if q["asignatura"] == asignatura and q["desde"] <= n <= q["hasta"]]
        nuevas = [q for q in todas if q["id"] not in self._vistas]
        self.azar.shuffle(nuevas)
        if len(nuevas) < cuantas:
            viejas = [q for q in todas if q not in nuevas]
            self.azar.shuffle(viejas)
            nuevas += viejas
        out = nuevas[:cuantas]
        self._vistas = (self._vistas + [q["id"] for q in out])[-60:]
        return out

    def preguntar(self, e, q, titulo, al_responder):
        """Una pregunta dentro de una escena. al_responder(acierto, la respuesta buena)."""
        buena = q["respuestas"][0]
        ops = list(q["respuestas"])
        self.azar.shuffle(ops)
        e.elegir(titulo + " " + q["pregunta"], [(o, None, lambda o=o: al_responder(o == buena, buena)) for o in ops]
                 + [(tr("No lo sé"), tr("La dejas sin contestar."), lambda: al_responder(False, buena))])

    # ------------------------------------------------------------------ para qué sirve tu título
    def tengo_titulo(self):
        """¿Tienes el título de instituto? Con una carrera acabada, se da por hecho."""
        t = self.j.titulos.get(TITULO)
        return bool(isinstance(t, dict) and t.get("ok")) or bool(universidad.graduados(self.p))

    def dar_titulo(self):
        """Apunta el título entre los tuyos."""
        self.j.titulos[TITULO] = {"s": 0, "ok": self.p.dia}

    def heredar_titulo(self, h):
        """Un hijo que pasa a ser tu protagonista trae el título que se sacó (historia_mas.py y vida_sigue.py)."""
        if self.p.sis.cursos_hijos.tiene_titulo(h):
            self.dar_titulo()

    def _vale(self):
        """Lo que da el título es para quien se lo ha sacado: una carrera ya tiene sus propias ventajas (universidad.py)."""
        return not self.p.en_servidor and TITULO in self.j.titulos and self.tengo_titulo()

    def sesiones(self, t):
        """Las sesiones de un título de academia, con las que te ahorra el instituto."""
        n = max(1, int(_n(t.get("sesiones"), 4)))
        return max(1, n - AJ.entero("sesiones_menos")) if self._vale() else n

    def merito_inicial(self):
        return AJ.entero("merito_inicial") if self._vale() else 0

    def plus_nomina(self):
        return AJ("plus_nomina") if self._vale() else 0.0

    def precio_uni(self, precio):
        return int(round(precio * (1.0 - AJ("uni_descuento") / 100.0))) if self._vale() else precio


def titulo():
    """La ficha del título de instituto, para decir su nombre como los demás (honrado.hon_titulo)."""
    return {"id": TITULO, "nombre": tr("Título de instituto"), "sesiones": 1, "precio": 0}
