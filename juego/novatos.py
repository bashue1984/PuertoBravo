"""Ayudas para quien empieza (1.8.5, foro, mensaje 1023). Opciones «confirmar_robo» y «pregunta_ayuda» (Opciones,
Orientación y avisos).

- Preguntar antes de robar un vehículo. La F sube al vehículo más cercano, y si no es tuyo lo roba: le hace el puente,
  fuerza la cerradura o saca a su conductor. Quien quiere llevar una vida honrada podía robar sin querer, una bici o un
  coche, solo por probar la tecla. Ahora, si lo que vas a hacer es un delito, primero se pregunta: «Ese vehículo no es
  tuyo. ¿Robarlo?». En una misión, con la policía detrás o si ya has dicho que sí a ese vehículo, no pregunta. Con «no
  preguntar», como antes.
- Caminar solo no sigue de largo: si se abre un menú o una conversación (un suceso, llamar a emergencias, ayudar a
  alguien), el paseo se para mientras tanto, y si salta un suceso cerca, se deja de caminar solo.
- Pregúntale al juego (opción «pregunta_ayuda»): Mayúsculas F1 abre un cuadro para escribir lo que quieres saber («entrar en un vehículo», «cómo
  se pesca»). El juego busca en la ayuda de teclas y en el manual lo que más se parece y te lo dice. Si tienes la IA del
  juego activada (el modo IA al hablar con la gente, con un modelo local u otro servicio), la IA lo resume en una o dos frases, solo con lo que
  dice la ayuda; si no, se dicen las líneas de la ayuda que más se parecen. Nada sale del juego si no usas un servicio
  de fuera.

Subsistema p.sis.novatos. Los números y las frases, en los datos (evolucion.json, sección novatos) y en el editor.
"""
import html
import os
import re
import threading
import unicodedata

from . import registro
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import EntradaTexto, Menu, Opcion
from . import ayuda, i18n, ia, rutas

AJ = Ajustes("novatos", {"fragmentos": 6, "respuestas_sin_ia": 2, "minimo": 1}, {
    "frases_llave_negocio": [tr("Es de tu negocio, {lugar}: tienes la llave.")],
    "frases_llave_servicio": [tr("En {lugar} ya te conocen y te lo dejan para trabajar. Pulsa J para empezar el turno.")],
    "frases_llave_pregunta": [tr("{vehiculo}, de {lugar}: ¿quieres empezar un turno de {oficio}?")],
    "frases_llave_dejar": [tr("Lo dejas donde está.")],
    "frases_robo": [tr("{v} no es tuyo. Si te lo llevas, es un delito.")],
    "frases_no_robo": [tr("Lo dejas estar.")],
    "frases_pensando": [tr("Buscando en la ayuda...")],
    "frases_nada": [tr("No he encontrado nada sobre eso en la ayuda. Prueba con otras palabras, o pulsa F1 para ver las teclas por categorías.")],
    "vacias": [tr("el"), tr("la"), tr("los"), tr("las"), tr("un"), tr("una"), tr("de"), tr("del"), tr("en"), tr("a"), tr("al"), tr("y"), tr("o"), tr("que"),
               tr("como"), tr("cómo"), tr("se"), tr("me"), tr("mi"), tr("para"), tr("por"), tr("con"), tr("qué"), tr("quiero"), tr("puedo"), tr("hacer"), tr("es")],
    "sinonimos": [tr("entrar: subir,montar"), tr("meterme: subir"), tr("coche: vehiculo"), tr("carro: vehiculo"), tr("auto: vehiculo"), tr("moto: vehiculo"),
                  tr("bici: bicicleta"), tr("salir: bajar"), tr("guardar: guardado"), tr("robar: forzar"), tr("dinero: euros"), tr("ayuda: teclas")],
})

SISTEMA = tr("""Eres la ayuda de un audiojuego para personas ciegas. Te paso unos fragmentos de la ayuda del juego y una pregunta del jugador. Contesta en una o dos frases cortas, en el idioma de la pregunta, usando SOLO lo que dicen los fragmentos: qué tecla pulsar o dónde está la opción. Si los fragmentos no lo dicen, contesta que no lo sabes y que mire la ayuda con F1. Sin listas, sin asteriscos y sin inventar teclas.""")


def _cfg(p, k, serie):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


def _plano(t):
    t = unicodedata.normalize("NFD", str(t).lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _palabras(t):
    """Las palabras que cuentan de la pregunta, con sus sinónimos: [[palabra, sinónimo...], ...]."""
    vacias = {_plano(x) for x in AJ.lista("vacias")}
    sin = {}
    for x in AJ.lista("sinonimos"):
        k, _, otros = _plano(x).partition(":")
        sin[k.strip()] = [o.strip() for o in otros.split(",") if o.strip()]
    out = []
    for w in re.findall(r"\w+", _plano(t)):
        if re.search(r"[぀-ヿ一-鿿]", w) and len(w) > 2:
            out += [[w[k:k + 2]] for k in range(len(w) - 1)]       # el chino no separa palabras: se busca por pares de caracteres
        elif len(w) > 1 and w not in vacias:
            out.append([w] + sin.get(w, []))
    return out


@registrar
class Novatos(Subsistema):
    nombre = "novatos"

    def __init__(self, p):
        super().__init__(p)
        self._ok = set()                                         # los vehículos a los que ya has dicho que sí
        self._manual = None

    # ------------------------------------------------------------------ robar sin querer
    def es_robo(self, v):
        p = self.p
        if p.es_mio(v) or getattr(v, "tag", None) == "mision" or getattr(v, "traido", False) or getattr(v, "red_dueno", False):
            return False
        if v.ia in ("trafico", "huida") and v.ocupado:
            return True
        return bool(v.cerrado) or v.ia == "policia" or (v.ia == "aparcado" and not getattr(v, "propio", False))

    def preguntar_robo(self, v, seguir):
        """Antes de robar (conduccion._entrar_salir): True si se ha abierto la pregunta y hay que esperar la respuesta."""
        p = self.p
        if (_cfg(p, "confirmar_robo", "preguntar") != "preguntar" or id(v) in self._ok or p.mision or p.j.estrellas or getattr(p, "trabajo", None)
                or not self.es_robo(v)):
            return False
        app = p.app

        def si():
            app.cerrar(m)
            self._ok.add(id(v))
            seguir()

        def no():
            app.cerrar(m)
            p.decir(AJ.frase("frases_no_robo"), True)
        m = Menu(app, AJ.frase("frases_robo", v=str(getattr(v, "nombre", tr("Ese vehículo"))).capitalize()),
                 [Opcion(tr("No, dejarlo"), no, ayuda=tr("No haces nada.")),
                  Opcion(tr("Sí, robarlo"), si, ayuda=tr("Le haces el puente, fuerzas la cerradura o sacas a quien lo conduce. La policía puede buscarte."))])
        app.abrir(m)
        return True

    # ------------------------------------------------------------------ pregúntale al juego
    def _fragmentos_manual(self):
        """Los párrafos del manual de tu idioma, con su apartado, para buscar en ellos. Se leen una vez."""
        if self._manual is not None:
            return self._manual
        idioma = getattr(i18n, "IDIOMA", None) or "es"
        out = []
        for L in (idioma, "es"):
            ruta = os.path.join(rutas.DATA, "docs", f"manual_{L}.html")
            if not os.path.exists(ruta):
                continue
            try:
                texto = open(ruta, encoding="utf-8").read()
            except OSError:
                continue
            titulo = ""
            for m in re.finditer(r"<(h[23])[^>]*>(.*?)</\1>|<(p|li)[^>]*>(.*?)</\3>", texto, re.S):
                limpio = html.unescape(re.sub(r"<[^>]+>", "", m.group(2) or m.group(4) or "")).strip()
                if m.group(1):
                    titulo = limpio
                elif limpio:
                    out.append((titulo, limpio))
            break
        self._manual = out
        return out

    def _fragmentos_teclas(self):
        out = []
        for g, lista in ayuda.TECLAS.items():
            for tecla, que in lista:
                out.append((tr("Tecla"), f"{tecla}: {que}."))
        return out

    def buscar(self, pregunta):
        """[(puntos, apartado, texto)] de la ayuda que más se parece a la pregunta, lo mejor primero."""
        claves = _palabras(pregunta)
        if not claves:
            return []
        res = []
        for titulo, texto in self._fragmentos_teclas() + self._fragmentos_manual():
            plano = _plano(titulo + " " + texto)
            dan = sum(1 for grupo in claves if any((w in plano) if re.search(r"[぀-ヿ一-鿿]", w)
                                                   else re.search(r"\b" + re.escape(w[:max(4, len(w) - 2)]), plano) for w in grupo))
            if dan >= AJ("minimo"):
                # las líneas de teclas, cortas y directas, primero; lo largo del manual, después
                puntos = 3.0 * dan / len(claves) + (1.5 if titulo == tr("Tecla") else 0) - len(texto) / 800.0
                res.append((puntos, titulo, texto))
        res.sort(key=lambda x: -x[0])
        return res

    def responder(self, pregunta):
        """Lo que se dice: con IA, su resumen (en un hilo, para no parar el juego); sin IA, las mejores líneas de la ayuda."""
        p = self.p
        hallado = self.buscar(pregunta)[:AJ.entero("fragmentos")]
        if not hallado:
            p.decir(AJ.frase("frases_nada"), True)
            return
        directo = " ".join(t for _, _, t in hallado[:AJ.entero("respuestas_sin_ia")])
        if not _cfg(p, "ia_activa", False) or not ia.disponible(p.cfg):
            p.decir(directo, True)
            return
        p.decir(AJ.frase("frases_pensando"), True)
        contexto = "\n".join(f"- {t}" for _, _, t in hallado)
        turnos = [("user", tr("Fragmentos de la ayuda:\n{c}\n\nPregunta: {q}").format(c=contexto, q=pregunta[:300]))]

        def trabajo():
            texto = ""
            for servicio in ia.orden(p.cfg):
                try:
                    bruto, _ = ia._intentar(servicio, p.cfg, SISTEMA, turnos)
                    texto = str(bruto or "").strip()
                    if texto:
                        break
                except Exception:      # noqa: BLE001  (frontera: se registra y se sigue)
                    registro.excepcion("novatos", "Fallo de la IA en pregúntale al juego")
                    continue
            self._respuesta = texto or directo
        self._respuesta = None
        threading.Thread(target=trabajo, daemon=True).start()

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)

    def _al_tiempo(self, minutos, dt=0.0):
        r = getattr(self, "_respuesta", None)
        if r:
            self._respuesta = None
            self.p.decir(r, True)

    def abrir(self):
        """Mayúsculas F1: el cuadro para escribir la pregunta."""
        app = self.p.app
        app.abrir(EntradaTexto(app, tr("¿Qué quieres saber? Escríbelo y pulsa Intro. Por ejemplo: entrar en un vehículo"),
                               lambda texto: self.responder(texto) if str(texto).strip() else None))


def opciones(lista_p, si_no):
    return [
        lista_p("confirmar_robo", tr("Preguntar antes de robar un vehículo"),
                {"preguntar": tr("preguntar"), "no": tr("no preguntar")},
                tr("Con preguntar, que es lo de serie, si la F te va a subir a un vehículo que no es tuyo y eso es un delito (hacerle el puente, forzar la cerradura "
                   "o sacar a su conductor), primero te pregunta si quieres robarlo. En una misión, con la policía detrás o si ya has dicho que sí a ese vehículo, no "
                   "pregunta. Con no preguntar, la F lo roba sin más, como antes.")),
        si_no("pregunta_ayuda", tr("Pregúntale al juego con Mayúsculas F1"),
              tr("Con sí, que es lo de serie, Mayúsculas F1 abre un cuadro para escribir lo que quieres saber, como entrar en un vehículo o cómo se pesca, y el juego "
                 "busca en la ayuda de teclas y en el manual. Si tienes la IA del juego activada, te lo resume en una o dos frases, solo con lo que dice la ayuda; "
                 "si no, te dice las líneas que más se parecen. Con no, Mayúsculas F1 no hace nada.")),
    ]
