"""Secretos y favores de los poderosos (1.8.3). Opción «Secretos y favores» (Opciones, La calle: gente, policía y
bandas): sí (de serie) o no.

En la ciudad mandan unas cuantas personas con nombre: la alcaldesa, el concejal de urbanismo, el comisario, la jueza,
el inspector de sanidad, la jefa del puerto... Cada una con su precio, su miedo, su carácter y uno o varios secretos.
En el móvil, «Lo que sé de la gente», está lo que sabes de cada una y lo que puedes hacer:

- Descubrir un secreto: seguirla a pie (una misión corta de oído: seguir sus pasos sin que te descubra), grabarla con
  el móvil (vigilar un rato el sitio donde se ve con alguien, quiet[o|a] cuando pasa la ronda) o pagar a un informante
  (al momento, pero a veces no sabe nada).
- Con un secreto: chantajear (te debe un favor que gastas cuando quieras: bajar la búsqueda, cerrar una inspección de
  tus negocios, hacer desaparecer las pruebas, ayudarte en el juicio, una licencia o votos en el pleno), venderlo a la
  prensa (se publica: la persona cae o queda tocada, y tú cobras) o callar para siempre (tu prestigio lo agradece).
  Según su carácter, a quien chantajeas puede denunciarte en el acto o vengarse días después (una multa, una inspección
  o la policía detrás de ti). También se puede comprar un favor sin secreto: un soborno, que no siempre aceptan.
- Al revés: alguien que te vio cometer un delito (o que tiene una prueba que la policía aún no ha encontrado) te llama y
  te pide dinero o un recado. Puedes pagar, hacer el recado, amenazarle o negarte; si no haces nada, te denuncia.
Igual para protagonistas hombres y mujeres, y para cargos de los dos sexos. En un servidor en línea no hay nada de esto.

Todo el contenido (números, frases, personas con sus secretos y relevos, caracteres y favores) está en
data/datos/poder.json (secciones poder, personas_poder, caracteres_poder y favores_poder), que un mod puede cambiar con el
editor. Las elecciones y el pleno están en politica.py; las pantallas del móvil, en menus_poder.py.
"""
from . import contenido, hacienda_local as HL
from .i18n import tr
import random

from .ajustes import Ajustes

AJ = Ajustes("poder", {
    "informante_factor": 0.5, "informante_ok": 70, "grabar_segundos": 40, "denuncia_nivel": 2,
    "denuncia_vigilancia": 15, "venganza_dias_min": 2, "venganza_dias_max": 6, "venganza_multa": 800, "prensa_factor": 1.2,
    "caer_gravedad": 3, "debil_dias": 10, "debil_precio": 0.6, "relevo_dias": 2, "favores_max": 6, "callar_prestigio": 2,
    "prensa_prestigio": 1, "juicio_absolucion": 35, "juicio_pena": 50, "licencia_dias": 30, "pleno_votos": 3,
    "testigo_prob": 20, "testigo_euros_min": 200, "testigo_euros_max": 900, "testigo_dias": 2, "testigo_asustar": 40,
    "testigo_asustar_fama": 30, "chantaje_animo": 2, "soborno_denuncia": 50,
}, {
    "cargo_alcalde_h": [tr("alcalde")], "cargo_alcalde_m": [tr("alcaldesa")],
    "frases_descubre": [tr("Ya lo sabes: {n}, {cargo}, {secreto}. Está apuntado en el móvil, en Lo que sé de la gente."),
                        tr("Lo tienes: {secreto}. {n} no sabe que lo sabes. Lo apuntas en el móvil, en Lo que sé de la gente.")],
    "frases_nada_nuevo": [tr("De {n} ya sabes todo lo que se puede saber.")],
    "frases_informante_ok": [tr("El informante cobra y habla bajito: {n} {secreto}.")],
    "frases_informante_no": [tr("El informante se guarda el dinero y se encoge de hombros: de {n} no ha oído nada que valga la pena."),
                             tr("El informante cobra, pero lo que te cuenta de {n} lo sabe todo el mundo. Dinero tirado.")],
    "frases_seguir": [tr("{n} sale de {lugar}. Síguel{o} a pie, de oído, sin pegarte y sin perderl{o}: la tecla O te dice a cuánto va.")],
    "frases_grabar": [tr("{n} se ve con alguien en {lugar}. Ponte cerca con el móvil grabando. Si oyes pasos que se acercan, quédate quiet[o|a] o agáchate con la X.")],
    "frases_grabar_ok": [tr("Lo tienes grabado. {n} no ha notado nada.")],
    "frases_chantaje_ok": [tr("Le cuentas a {n} lo que sabes. Se queda blanc{o}. «Está bien. Te debo una. Solo una.»"),
                           tr("{n} escucha sin pestañear y al final asiente. «Lo que necesites. Pero esto no ha pasado.»")],
    "frases_chantaje_denuncia": [tr("{n} no se arruga: coge el teléfono delante de ti y llama a la policía. «A ver a quién creen.»")],
    "frases_venganza_multa": [tr("Te llega una multa de {euros} euros por algo que no recuerdas haber hecho. Es cosa de {n}, que no olvida.")],
    "frases_venganza_inspeccion": [tr("Inspección sorpresa en {negocio}. Nadie lo dice, pero todos saben que la manda {n}.")],
    "frases_venganza_busqueda": [tr("Alguien ha dado tu descripción a la policía. Es la forma que tiene {n} de devolvértela.")],
    "frases_prensa": [tr("Le vendes a El Faro lo de {n}: {secreto}. Te pagan {euros} euros y mañana sale en portada.")],
    "frases_cae": [tr("{n} dimite: no aguanta el escándalo. Su cargo, {cargo}, queda vacante unos días.")],
    "frases_debil": [tr("{n} aguanta en el cargo, pero tocad{o}: durante unos días su precio baja y ya no da miedo a nadie.")],
    "frases_relevo": [tr("Hay {cargo} nuev{o}: {n}. Lo que sabías de quien había antes ya no te sirve.")],
    "frases_callar": [tr("Decides que lo de {n} se queda contigo para siempre. Te sientes un poco mejor.")],
    "frases_soborno_ok": [tr("{n} coge el sobre de {euros} euros sin contarlo. «Considéralo hecho cuando lo necesites.»")],
    "frases_soborno_no": [tr("{n} aparta el sobre con dos dedos. «¿Por quién me has tomado?»")],
    "frases_favor_busqueda": [tr("Una llamada de {n} y las patrullas se olvidan de ti. Ya no te buscan.")],
    "frases_favor_inspeccion": [tr("{n} archiva la inspección de {negocio}. Como si no hubiera pasado.")],
    "frases_favor_pruebas": [tr("Las pruebas contra ti se pierden entre los papeles. {n} no pregunta y tú no lo cuentas.")],
    "frases_favor_juicio": [tr("{n} te ayudará en el juicio: absolverte será más fácil y la pena, si la hay, más corta.")],
    "frases_favor_juicio_guardado": [tr("{n} te ayudará en tu próximo juicio, si llega: lo tienes guardado.")],
    "frases_favor_licencia": [tr("{n} firma tus licencias de caza y pesca sin pasar por caja. Valen hasta el día {dia}.")],
    "frases_favor_pleno": [tr("{n} moverá {votos} votos en el próximo pleno, {lado}.")],
    "frases_testigo": [tr("Te llama {quien}: «Te vi en {donde}. No quiero problemas: {euros} euros y me olvido. Tienes {dias} días.» Está en el móvil, en Lo que sé de la gente."),
                       tr("Un mensaje de {quien}: «Lo de {donde} lo vi todo. O me pagas {euros} euros o me haces un recado, tú eliges. Tienes {dias} días.» Está en el móvil, en Lo que sé de la gente.")],
    "frases_testigo_prueba": [tr("Te llama {quien}: «Tengo {prueba}, y la policía todavía no. {euros} euros y es tuya. Tienes {dias} días.» Está en el móvil, en Lo que sé de la gente.")],
    "frases_testigo_paga": [tr("Le das a {quien} sus {euros} euros. Se acabó: no volverás a saber de {el}.")],
    "frases_testigo_recado": [tr("{Quien} quiere que le lleves un paquete a {lugar}. Ni preguntes qué lleva.")],
    "frases_testigo_recado_ok": [tr("Paquete entregado. {Quien} cumple su palabra: se olvida de lo que vio.")],
    "frases_testigo_asusta_ok": [tr("Le explicas a {quien} lo que le pasa a la gente que habla demasiado. Cuelga y no vuelve a llamar.")],
    "frases_testigo_asusta_no": [tr("{Quien} no se asusta: «Muy bien. Tú lo has querido.» Y va directo a la policía.")],
    "frases_testigo_denuncia": [tr("{Quien} ha ido a la policía con lo que vio. Ahora te buscan.")],
    "frases_testigo_prueba_policia": [tr("{Quien} le ha dado a la policía {prueba}.")],
    "quien_testigo_h": [tr("un vecino"), tr("un repartidor"), tr("un camarero")],
    "quien_testigo_m": [tr("una vecina"), tr("una repartidora"), tr("una camarera")],
    "lado_favor": [tr("a favor")], "lado_contra": [tr("en contra")],
}, cero=("informante_ok", "denuncia_nivel", "denuncia_vigilancia", "callar_prestigio", "prensa_prestigio", "juicio_absolucion",
         "testigo_prob", "testigo_asustar", "testigo_asustar_fama", "chantaje_animo", "venganza_multa", "soborno_denuncia"))

# Los favores que se pueden pedir (el código sabe hacer estos; los datos dicen su nombre y su explicación)
TIPOS_FAVOR = ("busqueda", "inspeccion", "pruebas", "juicio", "licencia", "pleno")
FAVORES_SERIE = [
    {"id": "busqueda", "nombre": tr("que dejen de buscarte"), "desc": tr("Si te busca la policía, deja de buscarte al momento.")},
    {"id": "inspeccion", "nombre": tr("cerrar una inspección"), "desc": tr("Archiva la inspección con irregularidades de uno de tus negocios, sin sanción.")},
    {"id": "pruebas", "nombre": tr("hacer desaparecer las pruebas"), "desc": tr("Las pruebas que tiene o va a encontrar la policía contra ti se pierden.")},
    {"id": "juicio", "nombre": tr("ayuda en el juicio"), "desc": tr("En tu juicio, el de ahora o el próximo, absolverte es más fácil y la pena es más corta.")},
    {"id": "licencia", "nombre": tr("las licencias en regla"), "desc": tr("Todas tus licencias de caza y pesca en regla durante unos días, sin pagar.")},
    {"id": "pleno", "nombre": tr("votos en el pleno"), "desc": tr("En el próximo pleno del ayuntamiento, unos cuantos concejales votan lo que tú digas.")},
]
FAVORES = [dict(x) for x in FAVORES_SERIE]

# El carácter de cada persona: cuánto denuncia al chantajearla (denuncia), cuánto se venga después (venganza) y cuánto
# acepta un soborno (soborno), por ciento.
CARACTERES_SERIE = [
    {"id": "cobarde", "nombre": tr("cobarde"), "denuncia": 5, "venganza": 10, "soborno": 70},
    {"id": "rencoroso", "nombre": tr("rencoroso"), "denuncia": 10, "venganza": 50, "soborno": 55},
    {"id": "frio", "nombre": tr("frío y calculador"), "denuncia": 20, "venganza": 25, "soborno": 45},
    {"id": "recto", "nombre": tr("recto"), "denuncia": 55, "venganza": 5, "soborno": 10},
]
CARACTERES = [dict(x) for x in CARACTERES_SERIE]


def _s(i, t, g):
    return {"id": i, "texto": t, "gravedad": g}


# Las personas con poder: {"id", "nombre", "genero" (h o m), "cargo" (con su género), "precio" (euros de un soborno),
# "miedo" (lo que más teme), "caracter", "aguante" (0 a 100: cuanto más, más se resiste), "favores" (los que puede hacer),
# "lugar" (de dónde sale cuando la sigues), "destinos" (adonde va y donde se ve con gente), "secretos" ({"id", "texto",
# "gravedad" de 1 a 3}), "relevos" (quien la sustituye si cae o cambia el alcalde: {"nombre", "genero", "cargo"}) y,
# si se presenta a alcalde, "programa" (el de programas_poder, en politica.py).
PERSONAS_SERIE = [
    {"id": "llanes", "nombre": "Rosario Llanes", "genero": "m", "cargo": tr("alcaldesa"), "precio": 6000, "miedo": tr("perder la vara de mando"),
     "caracter": "frio", "aguante": 60, "favores": ["inspeccion", "licencia", "pleno"], "lugar": "ayuntamiento", "destinos": ["hotel", "casino", "torre"],
     "programa": "continuidad", "relevos": [],
     "secretos": [_s("chalet", tr("tiene un chalet en la costa que figura a nombre de su chófer"), 2),
                  _s("contrato", tr("dio el contrato de la limpieza de la playa a la empresa de su cuñado"), 3)]},
    {"id": "salcedo", "nombre": "Ramiro Salcedo", "genero": "h", "cargo": tr("concejal de urbanismo"), "precio": 2500, "miedo": tr("que se sepa de dónde salen sus votos"),
     "caracter": "rencoroso", "aguante": 45, "favores": ["licencia", "pleno", "inspeccion"], "lugar": "ayuntamiento", "destinos": ["hotel", "bar_puerto", "casino"],
     "programa": "puerto", "relevos": [{"nombre": "Pilar Arcos", "genero": "m", "cargo": tr("concejala de urbanismo")}],
     "secretos": [_s("votos", tr("compra votos por correo en el Barrio Viejo con dinero de las obras del paseo"), 3),
                  _s("recalificacion", tr("recalificó unos terrenos del puerto días después de que los comprara su hermano"), 2)]},
    {"id": "rius", "nombre": "Amparo Rius", "genero": "m", "cargo": tr("concejala de turismo"), "precio": 2200, "miedo": tr("que los hoteleros dejen de invitarla"),
     "caracter": "cobarde", "aguante": 30, "favores": ["licencia", "pleno"], "lugar": "ayuntamiento", "destinos": ["hotel", "chiringuito", "noria"],
     "programa": "turismo", "relevos": [{"nombre": "Joaquín Bernal", "genero": "h", "cargo": tr("concejal de turismo")}],
     "secretos": [_s("viajes", tr("se paga viajes de lujo con la tarjeta de promoción turística"), 2),
                  _s("multas", tr("hace desaparecer las multas de ruido de los hoteles que la invitan"), 1)]},
    {"id": "vidal", "nombre": "Bernardo Vidal", "genero": "h", "cargo": tr("portavoz de la oposición"), "precio": 3000, "miedo": tr("parecer blando"),
     "caracter": "recto", "aguante": 70, "favores": ["busqueda", "pleno"], "lugar": "comisaria", "destinos": ["bar_gaviota", "plaza_mayor", "iglesia"],
     "programa": "mano_dura", "relevos": [{"nombre": "Lucía Prados", "genero": "m", "cargo": tr("portavoz de la oposición")}],
     "secretos": [_s("palizas", tr("tapó, cuando era comisario, las palizas de dos agentes en los calabozos"), 3)]},
    {"id": "ferrer", "nombre": "Julián Ferrer", "genero": "h", "cargo": tr("comisario jefe"), "precio": 3500, "miedo": tr("que lo trasladen lejos del mar"),
     "caracter": "frio", "aguante": 55, "favores": ["busqueda", "pruebas"], "lugar": "comisaria", "destinos": ["casino", "bar_puerto", "lonja"],
     "relevos": [{"nombre": "Marta Esteve", "genero": "m", "cargo": tr("comisaria jefa")}, {"nombre": "Andrés Polo", "genero": "h", "cargo": tr("comisario jefe")}],
     "secretos": [_s("deudas", tr("debe veinte mil euros en el Casino Belmonte y alguien se los está perdonando"), 2),
                  _s("almacen", tr("cobra una parte de lo que entra por el Almacén de la Cofradía Vieja"), 3)]},
    {"id": "robledo", "nombre": "Elena Robledo", "genero": "m", "cargo": tr("jueza de instrucción"), "precio": 5000, "miedo": tr("un expediente del Consejo"),
     "caracter": "recto", "aguante": 75, "favores": ["juicio"], "lugar": "comisaria", "destinos": ["iglesia", "plaza_vieja", "hotel"],
     "relevos": [{"nombre": "Gonzalo Ibarra", "genero": "h", "cargo": tr("juez de instrucción")}],
     "secretos": [_s("hijo", tr("archivó la causa de un atropello en el que iba al volante su hijo"), 3)]},
    {"id": "quiles", "nombre": "Tomás Quiles", "genero": "h", "cargo": tr("inspector de sanidad"), "precio": 1200, "miedo": tr("quedarse sin las comidas gratis"),
     "caracter": "cobarde", "aguante": 25, "favores": ["inspeccion"], "lugar": "ayuntamiento", "destinos": ["pizzeria", "chiringuito", "bar_gaviota"],
     "relevos": [{"nombre": "Nuria Campos", "genero": "m", "cargo": tr("inspectora de sanidad")}],
     "secretos": [_s("sobres", tr("aprueba las cocinas que le dejan un sobre en la nevera"), 2),
                  _s("titulo", tr("nunca terminó la carrera que dice tener"), 1)]},
    {"id": "soler", "nombre": "Marga Soler", "genero": "m", "cargo": tr("jefa del puerto"), "precio": 2800, "miedo": tr("que se abran ciertos contenedores"),
     "caracter": "rencoroso", "aguante": 50, "favores": ["licencia", "pruebas"], "lugar": "ferry", "destinos": ["lonja", "nave_exportacion", "bar_puerto"],
     "relevos": [{"nombre": "Ignacio Ruano", "genero": "h", "cargo": tr("jefe del puerto")}],
     "secretos": [_s("contenedores", tr("deja salir sin abrir los contenedores de una naviera que le paga la hipoteca"), 3),
                  _s("amarres", tr("vende los amarres del puerto deportivo a quien paga en negro"), 2)]},
]
PERSONAS = [dict(x) for x in PERSONAS_SERIE]


def _textos(v):
    return [str(x) for x in v if str(x).strip()] if isinstance(v, list) else []


def _num(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return serie


def _persona(x):
    if not isinstance(x, dict) or not x.get("id") or not x.get("nombre"):
        return None
    p = dict(x)
    p["genero"] = "m" if p.get("genero") == "m" else "h"
    p["precio"] = max(0, int(_num(p.get("precio"), 1000)))
    p["aguante"] = max(0.0, min(100.0, _num(p.get("aguante"), 50)))
    p["favores"] = [f for f in _textos(p.get("favores")) if f in TIPOS_FAVOR]
    p["destinos"] = _textos(p.get("destinos"))
    p["secretos"] = [dict(s, gravedad=max(1, min(3, int(_num(s.get("gravedad"), 1))))) for s in p.get("secretos") or []
                     if isinstance(s, dict) and s.get("id") and s.get("texto")]
    p["relevos"] = [r for r in p.get("relevos") or [] if isinstance(r, dict) and r.get("nombre")]
    return p


def configurar(datos):
    v = datos.get("personas_poder")
    lista = [q for q in (_persona(x) for x in v) if q] if isinstance(v, list) else []
    PERSONAS[:] = lista or [_persona(x) for x in PERSONAS_SERIE]
    v = datos.get("caracteres_poder")
    lista = [dict(x) for x in v if isinstance(x, dict) and x.get("id")] if isinstance(v, list) else []
    CARACTERES[:] = lista or [dict(x) for x in CARACTERES_SERIE]
    v = datos.get("favores_poder")
    lista = [dict(x) for x in v if isinstance(x, dict) and x.get("id") in TIPOS_FAVOR] if isinstance(v, list) else []
    FAVORES[:] = lista or [dict(x) for x in FAVORES_SERIE]


def activo(p):
    return bool(p.cfg["secretos_favores"]) and contenido.permite(p, "poder")


def persona_def(pid):
    return next((x for x in PERSONAS if x["id"] == pid), None)


def caracter_def(cid):
    return next((x for x in CARACTERES if x["id"] == cid), None) or (CARACTERES[0] if CARACTERES else {"denuncia": 10, "venganza": 20, "soborno": 50, "nombre": ""})


def favor_def(fid):
    return next((x for x in FAVORES if x["id"] == fid), None) or {"id": fid, "nombre": fid, "desc": ""}


def huecos(t, g="h", **kw):
    """{n} el nombre, y lo que cambia si es hombre o mujer ({o}, {el}, {h:él|ella}); las marcas del protagonista se resuelven."""
    from .familia import huecos as _huecos
    if "Quien" not in kw and "quien" in kw:
        q = str(kw["quien"])
        kw["Quien"] = q[:1].upper() + q[1:]
    return _huecos(str(t), {"genero": g or "h", "nombre": kw.get("n", "")}, **kw)


def may(t):
    t = str(t)
    return t[:1].upper() + t[1:]


class Poder:
    """Mixin de Partida: lo tuyo (lo que sabes, los favores, las venganzas y quien te chantajea) va con el protagonista
    (Jugador.poder); quién ocupa cada cargo es de la ciudad (Partida.poder_ciudad, politica.py)."""

    def po(self):
        d = getattr(self.j, "poder", None)
        if not isinstance(d, dict):
            d = self.j.poder = {}
        d.setdefault("saber", {})            # {persona: {secreto: "sabido" o "chantajeado"}}
        d.setdefault("favores", [])          # [{"de", "tipo", "dia"}] los favores que te deben
        d.setdefault("juicio", "")           # quien te ayudará en el próximo juicio (un favor guardado)
        d.setdefault("venganzas", [])        # [{"de", "dia"}] quien se la tiene guardada y cuándo
        d.setdefault("testigo", None)        # quien te chantajea a ti
        d.setdefault("recado", None)         # el recado que haces para tu chantajista
        return d

    # ------------------------------------------------------------------ las personas
    def po_estado(self, pid):
        """Lo que ha cambiado de esa persona: relevo, si ha caído, si está tocada, su precio."""
        ps = self.poc().setdefault("personas", {})
        e = ps.get(pid)
        if not isinstance(e, dict):
            e = ps[pid] = {}
        e.setdefault("relevo", -1)           # -1, la de siempre; n, el relevo n de la lista
        e.setdefault("precio_f", 1.0)
        e.setdefault("caido", None)          # el día en que cayó (hasta que llega su relevo)
        e.setdefault("debil_hasta", -1)
        return e

    def po_persona(self, pid):
        """La persona como está hoy: los datos con su relevo, si lo hay. None si no existe."""
        base = persona_def(pid)
        if base is None:
            return self.alc_persona() if pid == "_tu" and hasattr(self, "alc_persona") else None      # tú, de candidat[o|a] o alcalde (alcaldia.py)
        e = self.po_estado(pid)
        q = dict(base)
        rel = base["relevos"]
        if 0 <= int(e["relevo"]) < len(rel):
            r = rel[int(e["relevo"])]
            q.update(nombre=r["nombre"], genero="m" if r.get("genero") == "m" else "h", cargo=r.get("cargo") or base["cargo"])
            q["programa"] = ""                                  # un relevo no se presenta a alcalde
        if self.poc().get("alcalde") == pid:
            q["cargo"] = AJ.frase("cargo_alcalde_m" if q["genero"] == "m" else "cargo_alcalde_h")
        return q

    def po_personas(self):
        return [q for q in (self.po_persona(x["id"]) for x in PERSONAS) if q is not None]

    def po_caida(self, pid):
        return self.po_estado(pid).get("caido") is not None

    def po_debil(self, pid):
        return int(self.po_estado(pid).get("debil_hasta", -1)) >= self.dia

    def po_precio(self, pid):
        q = self.po_persona(pid)
        if q is None:
            return 0
        f = float(self.po_estado(pid).get("precio_f", 1.0) or 1.0) * (AJ("debil_precio") if self.po_debil(pid) else 1.0)
        return max(0, int(round(q["precio"] * f / 10.0)) * 10)

    def po_txt(self, q):
        return f"{q['nombre']}, {q['cargo']}"

    # ------------------------------------------------------------------ lo que sabes
    def po_sabe(self, pid):
        """{secreto: estado} de lo que sabes de esa persona."""
        v = self.po()["saber"].get(pid)
        return v if isinstance(v, dict) else {}

    def po_secreto(self, pid, sid):
        q = persona_def(pid)
        return next((s for s in (q or {}).get("secretos", []) if s["id"] == sid), None)

    def po_por_saber(self, pid):
        q = self.po_persona(pid)
        if q is None or self.po_caida(pid) or int(self.po_estado(pid)["relevo"]) >= 0:
            return []                                           # de un relevo no hay secretos en los datos: se le sabe nada
        sabe = self.po_sabe(pid)
        return [s for s in q["secretos"] if s["id"] not in sabe]

    def po_saber(self, pid, sid, via="", hablar=True):
        """Ya sabes ese secreto. Devuelve la frase (vacía si no hay nada)."""
        s = self.po_secreto(pid, sid)
        q = self.po_persona(pid)
        if s is None or q is None:
            return ""
        self.po()["saber"].setdefault(pid, {})
        if not isinstance(self.po()["saber"][pid], dict):
            self.po()["saber"][pid] = {}
        self.po()["saber"][pid].setdefault(sid, "sabido")
        self.j.stats["secretos"] = self.j.stats.get("secretos", 0) + 1
        t = huecos(AJ.frase("frases_descubre"), q["genero"], n=q["nombre"], cargo=q["cargo"], secreto=s["texto"])
        if hablar:
            self.son("po_secreto", cat="interfaz")
            self.decir(t, True)
        return t

    def po_descubrir(self, pid, via=""):
        pend = self.po_por_saber(pid)
        q = self.po_persona(pid)
        if not pend or q is None:
            t = huecos(AJ.frase("frases_nada_nuevo"), (q or {}).get("genero", "h"), n=(q or {}).get("nombre", ""))
            self.decir(t, True)
            return ""
        return self.po_saber(pid, random.choice(pend)["id"], via)

    def po_saber_mision(self, ref):
        """Un paso «dar» de una misión con «secreto»: «persona:secreto». Se apunta aunque la opción esté apagada (la historia lo cuenta)."""
        pid, _, sid = str(ref or "").partition(":")
        if self.po_secreto(pid.strip(), sid.strip()) is None:
            return
        self.po()["saber"].setdefault(pid.strip(), {})
        if not isinstance(self.po()["saber"][pid.strip()], dict):
            self.po()["saber"][pid.strip()] = {}
        self.po()["saber"][pid.strip()].setdefault(sid.strip(), "sabido")
        if activo(self):
            self.son("po_secreto", cat="interfaz")

    def po_coste_informante(self, pid):
        return max(10, int(round(self.po_precio(pid) * AJ("informante_factor") / 10.0)) * 10)

    def po_informante(self, pid, rng=random):
        """Pagar a un informante: al momento, pero a veces no sabe nada. Devuelve la frase."""
        q = self.po_persona(pid)
        if q is None or not self.po_por_saber(pid):
            return huecos(AJ.frase("frases_nada_nuevo"), (q or {}).get("genero", "h"), n=(q or {}).get("nombre", ""))
        euros = self.po_coste_informante(pid)
        if not self.pagar(euros):
            return ""
        if rng.random() * 100 >= AJ("informante_ok"):
            self.app.son("error")
            return huecos(AJ.frase("frases_informante_no"), q["genero"], n=q["nombre"])
        s = rng.choice(self.po_por_saber(pid))
        self.po_saber(pid, s["id"], "informante", hablar=False)
        self.son("po_secreto", cat="interfaz")
        return huecos(AJ.frase("frases_informante_ok"), q["genero"], n=q["nombre"], secreto=s["texto"])

    def po_motivo_seguir(self, pid):
        """Por qué no se puede seguir o grabar ahora (vacío si se puede)."""
        q = self.po_persona(pid)
        if q is None or not self.po_por_saber(pid):
            return tr("Ya no hay nada más que descubrir.")
        if self.mision or self.trabajo or getattr(self, "guerra", None):
            return tr("Termina antes lo que tienes entre manos.")
        if q.get("lugar") not in self.lugares or not [d for d in q["destinos"] if d in self.lugares]:
            return tr("Ahora no se sabe dónde anda.")
        return ""

    def po_seguir(self, pid, grabar=False):
        """Una misión corta de oído: seguirle (seguir) o grabarle con el móvil (vigilar). Al cumplirla, sabes un secreto."""
        q = self.po_persona(pid)
        if self.po_motivo_seguir(pid):
            self.app.son("error")
            self.decir(self.po_motivo_seguir(pid), True)
            return False
        destinos = [d for d in q["destinos"] if d in self.lugares]
        dest = self.lugares[random.choice(destinos)]
        origen = self.lugares[q["lugar"]]
        kw = dict(n=q["nombre"], lugar=(dest if grabar else origen).nombre)
        if grabar:
            pasos = [{"tipo": "vigilar", "lugar": dest.id, "segundos": max(15, AJ.entero("grabar_segundos")), "radio": 25,
                      "texto": huecos(AJ.frase("frases_grabar"), q["genero"], **kw),
                      "resultado": huecos(AJ.frase("frases_grabar_ok"), q["genero"], **kw)}]
            titulo = tr("Grabar a {n}").format(n=q["nombre"])
        else:
            pasos = [{"tipo": "seguir", "lugar": origen.id, "destino": dest.id, "persona": q["nombre"],
                      "texto": huecos(AJ.frase("frases_seguir"), q["genero"], **kw)}]
            titulo = tr("Seguir a {n}").format(n=q["nombre"])
        self._empezar_repetible({"id": "po_seguir", "titulo": titulo, "lugar": origen.id, "pasos": pasos, "recompensa": {},
                                 "al_completar": lambda: self.po_descubrir(pid, "grabar" if grabar else "seguir")})
        return True

    # ------------------------------------------------------------------ usar lo que sabes
    def po_caracter(self, pid):
        q = self.po_persona(pid) or {}
        return caracter_def(q.get("caracter"))

    def _po_prob(self, pid, clave):
        """La probabilidad (por ciento) de que denuncie o se vengue: su carácter, y más cuanto más aguante tenga."""
        q = self.po_persona(pid) or {}
        return max(0.0, min(100.0, _num(self.po_caracter(pid).get(clave), 10) * (0.5 + float(q.get("aguante", 50)) / 100.0)))

    def po_chantajear(self, pid, sid, tipo, rng=random):
        """Chantajear con un secreto: un favor que guardas, o te denuncia en el acto; y quizá se vengue después. Devuelve la frase."""
        q = self.po_persona(pid)
        sabe = self.po_sabe(pid)
        if q is None or sabe.get(sid) != "sabido" or tipo not in q["favores"]:
            return ""
        self.po()["saber"][pid][sid] = "chantajeado"
        self.cambiar_ciudadania(-1)
        if rng.random() * 100 < self._po_prob(pid, "denuncia"):
            self._po_denuncia()
            return huecos(AJ.frase("frases_chantaje_denuncia"), q["genero"], n=q["nombre"])
        self._po_favor_nuevo(pid, tipo)
        if rng.random() * 100 < self._po_prob(pid, "venganza"):
            dias = rng.randint(*sorted((AJ.entero("venganza_dias_min"), AJ.entero("venganza_dias_max"))))
            self.po()["venganzas"].append({"de": pid, "dia": self.dia + max(1, dias)})
        self.son("po_chantaje", cat="interfaz")
        if AJ("chantaje_animo"):
            self.cambiar_animo(-AJ("chantaje_animo"))
        self.j.stats["chantajes"] = self.j.stats.get("chantajes", 0) + 1
        return huecos(AJ.frase("frases_chantaje_ok"), q["genero"], n=q["nombre"])

    def _po_favor_nuevo(self, pid, tipo):
        fav = self.po()["favores"]
        fav.append({"de": pid, "tipo": tipo, "dia": self.dia})
        del fav[:-max(1, AJ.entero("favores_max"))]

    def _po_denuncia(self):
        if AJ("denuncia_nivel") and not self.cfg["sin_policia"]:
            self.poner_busqueda(max(1, AJ.entero("denuncia_nivel")))
        if hasattr(self, "vg_subir") and AJ("denuncia_vigilancia"):
            self.vg_subir(AJ("denuncia_vigilancia"))

    def po_euros_prensa(self, pid, sid):
        s = self.po_secreto(pid, sid)
        return int(round(self.po_precio(pid) * AJ("prensa_factor") * (s["gravedad"] if s else 1) / 10.0)) * 10

    def po_prensa(self, pid, sid, cobrar=True, prestigio=True):
        """Vender el secreto a la prensa: se publica y la persona cae (si es grave) o queda tocada. Devuelve la frase."""
        q = self.po_persona(pid)
        s = self.po_secreto(pid, sid)
        if q is None or s is None:
            return ""
        euros = self.po_euros_prensa(pid, sid) if cobrar else 0
        self.po()["saber"].get(pid, {}).pop(sid, None)
        if euros:
            self.dar_dinero(euros)
        if prestigio and AJ("prensa_prestigio"):
            self.cambiar_ciudadania(AJ("prensa_prestigio"))
        t = huecos(AJ.frase("frases_prensa"), q["genero"], n=q["nombre"], secreto=s["texto"], euros=euros)
        self.po_noticia(may(q["cargo"]) + ", " + q["nombre"] + ": " + s["texto"] + ".", portada=True)
        if s["gravedad"] >= AJ("caer_gravedad"):
            t += " " + self.po_caer(pid, hablar=False)
        else:
            self.po_estado(pid)["debil_hasta"] = self.dia + AJ.entero("debil_dias")
            t += " " + huecos(AJ.frase("frases_debil"), q["genero"], n=q["nombre"])
        self.son("po_secreto", cat="interfaz")
        return t

    def po_caer(self, pid, hablar=True):
        """La persona deja el cargo: sus favores ya no valen y, si era candidata, ya no se presenta. Su relevo llega en unos días."""
        q = self.po_persona(pid)
        if q is None:
            return ""
        e = self.po_estado(pid)
        e["caido"] = self.dia
        self.po()["favores"] = [f for f in self.po()["favores"] if f.get("de") != pid]
        if self.po().get("juicio") == pid:
            self.po()["juicio"] = ""
        t = huecos(AJ.frase("frases_cae"), q["genero"], n=q["nombre"], cargo=q["cargo"])
        if hasattr(self, "po_al_caer"):
            self.po_al_caer(pid)                                 # si era alcalde o candidato (politica.py)
        if hablar:
            self.decir(t, True)
        return t

    def po_relevo(self, pid, hablar=True):
        """Llega alguien nuevo al cargo: lo que sabías ya no sirve. Devuelve la frase (vacía si no tiene relevo)."""
        base = persona_def(pid)
        e = self.po_estado(pid)
        e["caido"] = None
        e["debil_hasta"] = -1
        if not base or not base["relevos"]:
            return ""
        e["relevo"] = (int(e["relevo"]) + 1) % len(base["relevos"]) if int(e["relevo"]) >= 0 else random.randrange(len(base["relevos"]))
        self.po()["saber"].pop(pid, None)
        self.po()["favores"] = [f for f in self.po()["favores"] if f.get("de") != pid]
        self.po()["venganzas"] = [v for v in self.po()["venganzas"] if v.get("de") != pid]
        q = self.po_persona(pid)
        t = huecos(AJ.frase("frases_relevo"), q["genero"], n=q["nombre"], cargo=q["cargo"])
        if hablar and activo(self):
            self.decir(t)
        return t

    def po_callar(self, pid, sid):
        q = self.po_persona(pid)
        if q is None:
            return ""
        self.po()["saber"].get(pid, {}).pop(sid, None)
        if AJ("callar_prestigio"):
            self.cambiar_ciudadania(AJ("callar_prestigio"))
        return huecos(AJ.frase("frases_callar"), q["genero"], n=q["nombre"])

    def po_sobornar(self, pid, tipo, rng=random):
        """Comprar un favor sin secreto: lo acepta según su carácter; si no, se niega y quizá te denuncie. Devuelve la frase."""
        q = self.po_persona(pid)
        if q is None or tipo not in q["favores"] or self.po_caida(pid):
            return ""
        euros = self.po_precio(pid)
        if not self.sis.pagos.hay(euros):
            self.sis.pagos.pagar(euros)                          # dice que no te llega
            return ""
        prob = _num(self.po_caracter(pid).get("soborno"), 50) * (1.5 if self.po_debil(pid) else 1.0)
        if rng.random() * 100 >= prob:
            self.app.son("error")
            if rng.random() * 100 < self._po_prob(pid, "denuncia") * AJ("soborno_denuncia") / 100.0:
                self._po_denuncia()
            return huecos(AJ.frase("frases_soborno_no"), q["genero"], n=q["nombre"])
        self.sis.pagos.pagar_soborno(euros)
        self._po_favor_nuevo(pid, tipo)
        self.son("po_chantaje", cat="interfaz")
        return huecos(AJ.frase("frases_soborno_ok"), q["genero"], n=q["nombre"], euros=euros)

    def po_mision_uso(self, ref, uso):
        """Lo que decides en una misión con un secreto («persona:secreto»): chantaje (un favor), prensa (cae, y ganas
        prestigio) o vender (cae, sin prestigio). El dinero, si lo hay, lo da la propia opción de la decisión."""
        pid, _, sid = str(ref or "").partition(":")
        pid, sid = pid.strip(), sid.strip()
        q = self.po_persona(pid)
        if q is None or self.po_secreto(pid, sid) is None:
            return
        if uso == "chantaje":
            self.po()["saber"].setdefault(pid, {})[sid] = "chantajeado"
            if q["favores"]:
                self._po_favor_nuevo(pid, q["favores"][0])
            self.son("po_chantaje", cat="interfaz")
        elif uso in ("prensa", "vender"):
            self.po()["saber"].setdefault(pid, {})[sid] = "sabido"
            s = self.po_secreto(pid, sid)
            self.po()["saber"][pid].pop(sid, None)
            if uso == "prensa" and AJ("prensa_prestigio"):
                self.cambiar_ciudadania(AJ("prensa_prestigio"))
            self.po_noticia(may(q["cargo"]) + ", " + q["nombre"] + ": " + s["texto"] + ".", portada=True)
            if s["gravedad"] >= AJ("caer_gravedad"):
                self.po_caer(pid, hablar=False)
            else:
                self.po_estado(pid)["debil_hasta"] = self.dia + AJ.entero("debil_dias")

    # ------------------------------------------------------------------ los favores
    def po_favores(self):
        return [f for f in self.po()["favores"] if isinstance(f, dict) and f.get("tipo") in TIPOS_FAVOR and persona_def(f.get("de"))]

    def po_favor_txt(self, f):
        q = self.po_persona(f["de"]) or {"nombre": "?", "cargo": ""}
        return tr("{favor}, de {n}").format(favor=may(favor_def(f["tipo"])["nombre"]), n=q["nombre"])

    def po_usar(self, f, lado=1):
        """Gasta un favor. Devuelve (gastado, frase): si ahora no sirve, no se gasta."""
        q = self.po_persona(f["de"])
        if q is None or f not in self.po()["favores"]:
            return False, ""
        g, n = q["genero"], q["nombre"]
        tipo = f["tipo"]
        t = ""
        if tipo == "busqueda":
            if not self.j.estrellas and float(getattr(self.j, "puntos_busqueda", 0) or 0) <= 0:
                return False, tr("Ahora no te busca la policía: guárdalo para cuando haga falta.")
            self.limpiar_busqueda(hablar=False)
            t = huecos(AJ.frase("frases_favor_busqueda"), g, n=n)
        elif tipo == "inspeccion":
            h = self.hon() if hasattr(self, "hon") else {}
            a = next((x for x in h.get("asuntos", []) if isinstance(x, dict) and x.get("tipo") == "inspeccion"), None)
            if a is None:
                return False, tr("No tienes ninguna inspección pendiente: guárdalo para cuando haga falta.")
            h["asuntos"].remove(a)
            l = self.lugares.get(a.get("lugar"))
            t = huecos(AJ.frase("frases_favor_inspeccion"), g, n=n, negocio=l.nombre if l else tr("tu negocio"))
        elif tipo == "pruebas":
            lista = self.pc_lista() if hasattr(self, "pc_lista") else []
            if not lista:
                return False, tr("La policía no tiene pruebas contra ti: guárdalo para cuando haga falta.")
            for pr in lista:
                pr["limpia"] = True
            t = huecos(AJ.frase("frases_favor_pruebas"), g, n=n)
        elif tipo == "juicio":
            if not self.cfg["justicia_carcel"]:
                return False, tr("El juicio y la cárcel están apagados en Opciones: no hay juicio en el que ayudarte.")
            c = self.jus_causa() if hasattr(self, "jus_causa") else None
            if c:
                c["po_favor"] = True
                t = huecos(AJ.frase("frases_favor_juicio"), g, n=n)
            else:
                self.po()["juicio"] = f["de"]
                t = huecos(AJ.frase("frases_favor_juicio_guardado"), g, n=n)
        elif tipo == "licencia":
            from . import ocio
            lics = ocio.lista(self, "licencias_ocio")
            if not lics:
                return False, tr("No hay licencias que sacar.")
            hasta = self.dia + AJ.entero("licencia_dias")
            o = ocio.estado(self)
            for lic in lics:
                o["licencias"][lic["id"]] = max(int(o["licencias"].get(lic["id"], 0) or 0), hasta)
            t = huecos(AJ.frase("frases_favor_licencia"), g, n=n, dia=hasta)
        elif tipo == "pleno":
            if not (hasattr(self, "po_pleno_pendiente") and self.po_pleno_pendiente()):
                return False, tr("No hay ningún pleno convocado: guárdalo para el próximo.")
            votos = AJ.entero("pleno_votos")
            self.po_pleno_mover(votos if lado >= 0 else -votos)
            t = huecos(AJ.frase("frases_favor_pleno"), g, n=n, votos=votos, lado=AJ.frase("lado_favor" if lado >= 0 else "lado_contra"))
        self.po()["favores"].remove(f)
        self.son("po_favor", cat="interfaz")
        return True, t

    def po_absolucion(self, c):
        """Lo que suma a la absolución un favor del juicio (justicia.py). Un favor guardado se pone en la causa de ahora."""
        if not isinstance(c, dict):
            return 0.0
        if not c.get("po_favor") and self.po().get("juicio"):
            c["po_favor"] = True
            self.po()["juicio"] = ""
        return AJ("juicio_absolucion") if c.get("po_favor") else 0.0

    def po_factor_pena(self, c):
        return AJ("juicio_pena") / 100.0 if isinstance(c, dict) and c.get("po_favor") else 1.0

    # ------------------------------------------------------------------ alguien te vio
    def po_testigo_txt(self):
        t = self.po().get("testigo")
        if not t:
            return ""
        return tr("{Quien} te pide {euros} euros por callarse lo de {donde}. Quedan {dias} días.").format(
            Quien=may(t["quien"]), euros=t["euros"], donde=t["donde"], dias=max(0, int(t["hasta"]) - self.dia))

    def _po_testigo_nuevo(self, rng=random):
        """A medianoche: si ayer hiciste algo y alguien lo vio (o tiene una prueba que la policía aún no ha encontrado), a veces te llama."""
        if self.po().get("testigo") or rng.random() * 100 >= AJ("testigo_prob"):
            return
        prueba = None
        if hasattr(self, "pc_lista"):
            sin = [x for x in self.pc_lista(sin_hallar=True) if int(x.get("dia", -9)) >= self.dia - 2]
            prueba = rng.choice(sin) if sin else None
        delitos = 0
        if hasattr(self, "cm"):
            delitos = int((self.cm().get("delitos_dia") or {}).get(str(self.dia - 1), 0) or 0)
        if hasattr(self, "pe_registro"):
            delitos += len(self.pe_registro(self.dia - 1, "delito_visto"))
        if prueba is None and delitos <= 0:
            return
        g = rng.choice("hm")
        donde = prueba.get("donde") if prueba else self.mundo.nombre
        if not prueba and hasattr(self, "pe_registro"):
            r = self.pe_registro(self.dia - 1, "delito_visto")
            donde = r[0].get("donde") if r else donde
        euros = int(round(rng.uniform(*sorted((AJ("testigo_euros_min"), AJ("testigo_euros_max")))) / 10.0)) * 10
        t = {"quien": AJ.frase("quien_testigo_" + g, rng=rng), "genero": g, "euros": euros, "hasta": self.dia + max(1, AJ.entero("testigo_dias")),
             "donde": donde or self.mundo.nombre, "prueba": prueba["id"] if prueba else None, "pruebatxt": self.pc_nombre(prueba) if prueba else ""}
        self.po()["testigo"] = t
        clave = "frases_testigo_prueba" if prueba else "frases_testigo"
        self.son("movil", cat="interfaz")
        self.decir(huecos(AJ.frase(clave, rng=rng), g, quien=t["quien"], euros=euros, donde=t["donde"], dias=max(1, AJ.entero("testigo_dias")), prueba=t["pruebatxt"]))

    def _po_testigo_fin(self, hablar=True):
        self.po()["testigo"] = None
        self.po()["recado"] = None

    def po_testigo_pagar(self):
        t = self.po().get("testigo")
        if not t or not self.pagar(int(t["euros"])):
            return ""
        if t.get("prueba") and hasattr(self, "pc_lista"):
            for pr in self.pc_lista():
                if pr.get("id") == t["prueba"]:
                    pr["limpia"] = True
        self._po_testigo_fin()
        return huecos(AJ.frase("frases_testigo_paga"), t["genero"], quien=t["quien"], euros=t["euros"])

    def po_testigo_asustar(self, rng=random):
        t = self.po().get("testigo")
        if not t:
            return ""
        prob = AJ("testigo_asustar") + AJ("testigo_asustar_fama") * max(0.0, min(1.0, float(self.j.reputacion or 0) / 100.0))
        if rng.random() * 100 < prob:
            self._po_testigo_fin()
            return huecos(AJ.frase("frases_testigo_asusta_ok"), t["genero"], quien=t["quien"])
        self._po_testigo_denuncia(hablar=False)
        return huecos(AJ.frase("frases_testigo_asusta_no"), t["genero"], quien=t["quien"])

    def po_testigo_recado(self):
        """El chantajista prefiere un recado: llevar un paquete a un sitio. Al llegar, se olvida de lo que vio."""
        t = self.po().get("testigo")
        if not t:
            return False
        if self.mision or self.trabajo:
            self.app.son("error")
            self.decir(tr("Termina antes lo que tienes entre manos."), True)
            return False
        cand = [l for l in self.lugares.values() if l.mapa == self.mundo.id and not getattr(l, "interior", False) and self.lugar_abierto(l)]
        if not cand or self.mundo.tipo == "mar":
            self.app.son("error")
            self.decir(tr("Aquí no hay adónde llevarlo."), True)
            return False
        l = random.choice(cand)
        texto = huecos(AJ.frase("frases_testigo_recado"), t["genero"], quien=t["quien"], lugar=l.nombre)

        def hecho():
            self.decir(huecos(AJ.frase("frases_testigo_recado_ok"), t["genero"], quien=t["quien"]))
            self.po_testigo_pagado_con_recado()
        self._empezar_repetible({"id": "po_recado", "titulo": tr("El recado de {quien}").format(quien=t["quien"]), "lugar": l.id, "recompensa": {},
                                 "pasos": [{"tipo": "ir", "lugar": l.id, "texto": texto}], "al_completar": hecho})
        return True

    def po_testigo_pagado_con_recado(self):
        t = self.po().get("testigo")
        if t and t.get("prueba") and hasattr(self, "pc_lista"):
            for pr in self.pc_lista():
                if pr.get("id") == t["prueba"]:
                    pr["limpia"] = True
        self._po_testigo_fin()

    def _po_testigo_denuncia(self, hablar=True):
        t = self.po().get("testigo")
        if not t:
            return
        self._po_testigo_fin()
        if t.get("prueba") and hasattr(self, "pc_lista"):
            for pr in self.pc_lista(sin_hallar=True):
                if pr.get("id") == t["prueba"]:
                    pr["hallada"] = True                       # la policía ya la tiene (pruebas_crimen.py)
            if hablar:
                self.decir(huecos(AJ.frase("frases_testigo_prueba_policia"), t["genero"], quien=t["quien"], prueba=t.get("pruebatxt", "")))
            return
        self._po_denuncia()
        if hablar:
            self.decir(huecos(AJ.frase("frases_testigo_denuncia"), t["genero"], quien=t["quien"]))

    def po_testigo_negar(self):
        t = self.po().get("testigo")
        if not t:
            return ""
        self._po_testigo_denuncia(hablar=False)
        if t.get("prueba"):
            return huecos(AJ.frase("frases_testigo_prueba_policia"), t["genero"], quien=t["quien"], prueba=t.get("pruebatxt", ""))
        return huecos(AJ.frase("frases_testigo_denuncia"), t["genero"], quien=t["quien"])

    # ------------------------------------------------------------------ a medianoche
    def _po_venganza(self, v, rng=random):
        q = self.po_persona(v.get("de"))
        if q is None or self.po_caida(v["de"]):
            return
        g, n = q["genero"], q["nombre"]
        opciones = ["multa", "busqueda"]
        negocios = [self.lugares[x] for x in self.j.propiedades if x in self.lugares and self.lugares[x].tipo not in ("casa",)]
        if negocios and hasattr(self, "hon"):
            opciones.append("inspeccion")
        que = rng.choice(opciones)
        if que == "inspeccion":
            l = rng.choice(negocios)
            h = self.hon()
            h.setdefault("asuntos", []).append({"tipo": "inspeccion", "lugar": l.id, "dia": self.dia, "plazo": self.dia + 3,
                                                "euros": int(AJ("venganza_multa"))})
            self.decir(huecos(AJ.frase("frases_venganza_inspeccion"), g, n=n, negocio=l.nombre))
        elif que == "busqueda" and not self.cfg["sin_policia"]:
            self._po_denuncia()
            self.decir(huecos(AJ.frase("frases_venganza_busqueda"), g, n=n))
        else:
            euros = HL.multa(self, int(AJ("venganza_multa")))
            pago = min(self.j.dinero + self.j.banco, euros)
            del_bolsillo = min(self.j.dinero, pago)
            self.j.dinero -= del_bolsillo
            self.j.banco -= pago - del_bolsillo
            self.decir(huecos(AJ.frase("frases_venganza_multa"), g, n=n, euros=euros))

    def dia_poder(self):
        """A medianoche: los relevos de quien cayó, las venganzas que tocan y quien te vio y quiere cobrar."""
        if getattr(self, "en_servidor", False):
            return
        for x in PERSONAS:                                       # el relevo de quien cayó (también sin la opción: la ciudad sigue)
            e = self.po_estado(x["id"])
            if e.get("caido") is not None and self.dia - int(e["caido"]) >= AJ.entero("relevo_dias"):
                if x["relevos"]:
                    self.po_relevo(x["id"])
                else:
                    e["caido"] = None
        if not activo(self):
            return
        d = self.po()
        for v in [v for v in d["venganzas"] if int(v.get("dia", 0)) <= self.dia]:
            d["venganzas"].remove(v)
            self._po_venganza(v)
        t = d.get("testigo")
        if t and int(t.get("hasta", 0)) < self.dia:
            self._po_testigo_denuncia()
        elif not t:
            self._po_testigo_nuevo()
