"""El periódico de cada mañana y la tertulia nocturna de la radio (1.8.3). Opciones, El tiempo, las noticias y las fiestas:
«El periódico de la mañana» y «Tertulia de la radio».

- El registro del día: lo que pasa queda apuntado para el periódico de mañana (tus delitos que alguien ha visto, con tu
  descripción y el barrio; el tiempo que ha hecho; las fiestas), y a medianoche se miran también tus estadísticas: lo que
  ha subido ayer (abatidos, atracos, carreras, bodas, nacimientos...) es noticia.
- El «Diario de Puerto Bravo» sale cada medianoche con titulares hechos con las plantillas de los datos (titulares_diario),
  por secciones (portada, sucesos, sociedad, deportes, economía, el tiempo y lo que se dice en la calle). A veces exagera
  o se equivoca de barrio. Si te vieron, sale tu descripción, nunca tu nombre. Se compra en el quiosco del periódico o en
  el móvil (la edición digital), y se lee por secciones; los últimos se guardan para releerlos.
- Las noticias tienen efecto: «la policía vigilará tal barrio» sube de verdad las patrullas allí unos días; unas rebajas
  o un mercado traen más gente a ese barrio. Si la noticia se equivoca de barrio, el efecto también.
- En la redacción puedes pagar para tapar lo tuyo de mañana o airear algo contra otro (una banda rival, un concejal, un
  empresario), con su efecto; y puedes comprar el periódico: da dinero cada día y entonces tapar y airear no te cuesta.
- La tertulia: de noche, en la emisora de noticias, «llaman oyentes» que opinan de lo que ha pasado, con frases según tu
  fama, tu prestigio, el tiempo, las fiestas y los sucesos. Desde el móvil puedes llamar tú y opinar, una vez por noche.
Igual para protagonistas hombres y mujeres. En un servidor en línea no hay periódico ni tertulia: lo que pasa allí lo
arbitra el servidor. El periódico de los trucos (El Faro) sigue en el quiosco como siempre.

Todo el contenido está en data/datos/mundo_cuenta.json (secciones periodico_diario, titulares_diario, blancos_prensa,
tertulia_radio y llamadas_tertulia).
"""
from . import contenido, prensa_trayectoria
from .i18n import tr
import random

from .ajustes import Ajustes

SECCIONES = ("portada", "sucesos", "sociedad", "deportes", "economia", "tiempo", "calle")

AJ = Ajustes("periodico_diario", {
    "precio": 2, "precio_movil": 1, "guardar_max": 10, "exagera_pct": 25, "error_pct": 10, "titulares_seccion": 4, "azar_n": 2,
    "vigila_dias": 3, "vigila_patrullas": 1, "gente_dias": 2, "gente_factor": 1.4,
    "tapar_precio": 300, "tapar_por_titular": 150, "airear_precio": 500, "comprar_precio": 60000, "ingresos_dia": 250,
    "exagera_min": 2, "exagera_max": 4,
}, {
    "nombre": [tr("Diario de Puerto Bravo")],
    "nombre_portada": [tr("Portada")], "nombre_sucesos": [tr("Sucesos")], "nombre_sociedad": [tr("Sociedad")], "nombre_deportes": [tr("Deportes")],
    "nombre_economia": [tr("Economía")], "nombre_tiempo": [tr("El tiempo")], "nombre_calle": [tr("Lo que se dice en la calle")],
    "descripcion": [tr("[un hombre|una mujer] con {aspecto}")],
    "descripcion_sin": [tr("[un hombre|una mujer] de aspecto corriente"), tr("[un individuo|una mujer] a quien nadie supo describir bien")],
    "frases_comprar": [tr("Compras el {nombre} de hoy. Huele a tinta fresca.")],
    "frases_sin_noticias": [tr("Un día tranquilo en Puerto Bravo: la portada la ocupa el reloj de la plaza, que sigue sin arreglar.")],
    "frases_tiempo_hoy": [tr("Para hoy: {tiempo}.")],
    "frases_tiempo_manana": [tr("Para mañana se espera {tiempo}.")],
    "frases_estacion": [tr("Estamos en {estacion}: quedan {dias} días.")],
    "frases_fiesta": [tr("Agenda: dentro de {dias} días, {fiesta}."), tr("No se lo pierdan: en {dias} días, {fiesta}.")],
    "frases_fiesta_hoy": [tr("Hoy, {fiesta}. La policía refuerza la vigilancia.")],
    "frases_tapar": [tr("El redactor jefe cuenta los billetes sin mirarte: «Mañana no sale nada de eso.»")],
    "frases_airear": [tr("La periodista guarda el sobre: «Mañana, en portada.»")],
    "frases_dueno": [tr("Firmas los papeles: el {nombre} es tuyo. Cada medianoche te deja dinero, y tú decides lo que se tapa y lo que se airea.")],
    "frases_ingresos": [tr("Tu periódico deja {euros} euros.")],
}, cero=("exagera_pct", "error_pct", "vigila_patrullas", "tapar_precio", "tapar_por_titular", "airear_precio", "ingresos_dia", "precio_movil", "azar_n"))

AJT = Ajustes("tertulia_radio", {
    "hora_desde": 22, "hora_hasta": 2, "fama_alta": 50, "fama_baja": 10, "prestigio_alto": 60,
}, {
    "programa": [tr("La Tertulia del Faro")],
    "oyentes": [tr("Manoli"), tr("Pepe"), tr("Rocío"), tr("Antonio"), tr("Lourdes"), tr("Fermín"), tr("Inma"), tr("Julián"), tr("Charo"),
                tr("Iván"), tr("Maite"), tr("Quique")],    # los nombres, en cada idioma como los escribe (en chino o en ruso, con sus letras)
    "frases_entrada": [tr("Buenas noches, esto es {programa}. Los teléfonos están abiertos: llámennos y cuéntennos qué piensan de lo que pasa en Puerto Bravo.")],
    "frases_presenta": [tr("Llama {nombre}, desde {barrio}. Adelante, {nombre}."), tr("Tenemos en línea a {nombre}, de {barrio}. Te escuchamos.")],
    "frases_delitos": [tr("Yo lo que digo es que ayer, en {barrio}, vi cómo {desc} hacía de las suyas, y nadie hizo nada."),
                       tr("¿Y la policía? Porque en {barrio} ya no se puede ni pasear. Dicen que era {desc}.")],
    "frases_tiroteo": [tr("Ayer hubo tiros otra vez. Mi hija ya no quiere ni salir de casa."), tr("Esto parece el lejano oeste: tiros a plena luz del día.")],
    "frases_tiempo": [tr("Con este tiempo, con {tiempo}, yo no saco ni al perro."), tr("Lo del tiempo es de locos: {tiempo}, y en la tele ni lo avisaron.")],
    "frases_fiesta": [tr("Yo estoy deseando que llegue {fiesta}. Es lo mejor del año."), tr("Todos los años igual con {fiesta}: mucho ruido y luego a limpiar.")],
    "frases_fama_alta": [tr("Todo el mundo habla de {tu}. A mí me da miedo, la verdad."), tr("Dicen que en esta ciudad ya no se mueve nada sin que {tu} lo sepa.")],
    "frases_fama_baja": [tr("En esta ciudad nunca pasa nada interesante. Me aburro."), tr("Yo vivo tranquilo: aquí los malos son cuatro gatos.")],
    "frases_prestigio_alto": [tr("Quiero dar las gracias a {tu}: siempre echa una mano en el barrio. Hace falta más gente así.")],
    "frases_generico": [tr("Yo llamo para quejarme del reloj de la plaza. Otra vez parado."), tr("Lo que hace falta en esta ciudad es más aparcamiento, y menos discursos."),
                        tr("Mi vecino del cuarto pone la música a las tantas. ¿Eso es legal?"), tr("Un saludo a mi madre, que me está escuchando.")],
    "frases_respuesta_delitos": [tr("Gracias, {nombre}. ¿Alguien más del barrio vio lo que pasó?")],
    "frases_respuesta_tiroteo": [tr("Te entiendo, {nombre}. Nadie debería acostumbrarse a oír disparos.")],
    "frases_respuesta_tiempo": [tr("A ver si aciertan con el próximo parte, {nombre}.")],
    "frases_respuesta_fiesta": [tr("La fiesta siempre da que hablar, {nombre}. ¿Quién va este año?")],
    "frases_respuesta_fama_alta": [tr("Corren muchos rumores, {nombre}. ¿Qué sabemos de primera mano?")],
    "frases_respuesta_fama_baja": [tr("Una noche tranquila también es buena noticia, {nombre}.")],
    "frases_respuesta_prestigio_alto": [tr("Gracias por contarlo, {nombre}. Da gusto oír que los vecinos se ayudan.")],
    "frases_respuesta_generico": [tr("Gracias por llamar, {nombre}. ¿Qué opinan los demás?")],
    "frases_tu_llamada": [tr("Tenemos otra llamada. Buenas noches, estás en el aire."), tr("Una llamada más antes de la pausa. Adelante, te escuchamos.")],
    "frases_ya_has_llamado": [tr("Esta noche ya has llamado a la tertulia. Prueba mañana.")],
    "frases_fuera_hora": [tr("La tertulia es de noche, de las {desde} a las {hasta}.")],
}, cero=("fama_baja",))

# Cada titular: {"id", "seccion" (una de SECCIONES), "fuente" (stat: lo que subió ayer una estadística; registro: lo
# apuntado ayer, de un «tipo»; azar: noticia de la ciudad que sale a veces, con su «peso» en por ciento), "stat", "tipo",
# "minimo", "frases" y "exagera" ({n}, {barrio}, {desc}, {delito}), "efecto" (patrullas o gente, en {barrio}), "tuyo"
# (habla de ti: se tapa pagando), "portada" (va también en portada)}
TITULARES_SERIE = [
    {"id": "temblor", "seccion": "sucesos", "fuente": "registro", "tipo": "temblor", "minimo": 1, "portada": True,
     "frases": [tr("La tierra tembló ayer en {barrio}: sustos, cristales rotos y toda la gente en la calle."), tr("Un temblor sacude la ciudad. Las cuadrillas repasan las fachadas de {barrio}.")]},
    {"id": "incendio_calle", "seccion": "sucesos", "fuente": "registro", "tipo": "incendio_calle", "minimo": 1,
     "frases": [tr("Un incendio en {barrio} saltó de un sitio a otro antes de que lo apagaran los bomberos."), tr("Los vecinos de {barrio}, tras el incendio: «Aquello corría más que nosotros».")]},
    {"id": "delito_visto", "seccion": "sucesos", "fuente": "registro", "tipo": "delito_visto", "minimo": 1, "tuyo": True, "portada": True, "efecto": "patrullas",
     "frases": [tr("Los vecinos de {barrio} denuncian {delito}. Los testigos describen a {desc}. La policía vigilará la zona."),
                tr("{delito} en {barrio}: buscan a {desc}.")],
     "exagera": [tr("¡Ola de terror en {barrio}! {desc} siembra el pánico. La policía se vuelca en el barrio.")]},
    {"id": "abatidos", "seccion": "sucesos", "fuente": "stat", "stat": "enemigos", "minimo": 2, "tuyo": True, "portada": True, "efecto": "patrullas",
     "frases": [tr("Tiroteo en {barrio}: {n} heridos graves. La policía apunta a un ajuste de cuentas.")],
     "exagera": [tr("Matanza en {barrio}: hablan de {n} víctimas. La policía toma el barrio.")]},
    {"id": "atracos", "seccion": "sucesos", "fuente": "stat", "stat": "atracos", "minimo": 1, "tuyo": True, "portada": True, "efecto": "patrullas",
     "frases": [tr("Golpe en {barrio}: unos atracadores se llevan el dinero de la caja y huyen.")],
     "exagera": [tr("El golpe del siglo en {barrio}: dicen que se llevaron millones.")]},
    {"id": "coches", "seccion": "sucesos", "fuente": "stat", "stat": "vehiculos_robados", "minimo": 2, "tuyo": True,
     "frases": [tr("Ayer robaron {n} vehículos en la ciudad. Los vecinos de {barrio} piden más vigilancia.")],
     "exagera": [tr("Nadie está a salvo: {n} coches robados en un solo día.")]},
    {"id": "detenciones", "seccion": "sucesos", "fuente": "stat", "stat": "detenciones", "minimo": 1, "tuyo": True,
     "frases": [tr("La policía detiene a una persona tras una persecución por {barrio}.")]},
    {"id": "buenas", "seccion": "sociedad", "fuente": "stat", "stat": "buenas_acciones", "minimo": 1,
     "frases": [tr("Un vecino anónimo ayuda a quien lo necesitaba en {barrio}. «Ojalá hubiera más gente así»."), tr("Buenas noticias desde {barrio}: alguien echa una mano sin pedir nada a cambio.")]},
    {"id": "bodas", "seccion": "sociedad", "fuente": "stat", "stat": "bodas", "minimo": 1,
     "frases": [tr("Sociedad: ayer se celebró una boda que dio que hablar en toda la ciudad.")]},
    {"id": "hijos", "seccion": "sociedad", "fuente": "stat", "stat": "hijos", "minimo": 1,
     "frases": [tr("Sociedad: Puerto Bravo da la bienvenida a un nuevo vecino. Enhorabuena a la familia.")]},
    {"id": "fiesta", "seccion": "sociedad", "fuente": "registro", "tipo": "fiesta", "minimo": 1,
     "frases": [tr("Éxito de las fiestas: miles de personas en la calle y ni un incidente grave. O casi.")]},
    {"id": "carreras", "seccion": "deportes", "fuente": "stat", "stat": "carreras", "minimo": 1, "tuyo": True,
     "frases": [tr("Carreras ilegales: alguien vuelve a correr por las calles de {barrio}. La policía pone controles.")], "efecto": "patrullas"},
    {"id": "peces", "seccion": "economia", "fuente": "stat", "stat": "peces", "minimo": 5,
     "frases": [tr("La lonja, contenta: ayer entraron {n} piezas de pescado de la bahía.")]},
    {"id": "tiempo", "seccion": "tiempo", "fuente": "registro", "tipo": "tiempo", "minimo": 1,
     "frases": [tr("El tiempo de ayer sorprendió a muchos: hubo {que}.")]},
    {"id": "vigila_azar", "seccion": "sucesos", "fuente": "azar", "peso": 35, "efecto": "patrullas",
     "frases": [tr("La policía anuncia que vigilará {barrio} los próximos días."), tr("Más patrullas en {barrio}, tras las quejas de los vecinos.")]},
    {"id": "rebajas_azar", "seccion": "economia", "fuente": "azar", "peso": 30, "efecto": "gente",
     "frases": [tr("Rebajas en los comercios de {barrio}: se esperan colas."), tr("Mercadillo en {barrio} este fin de semana: los vecinos, encantados.")]},
    {"id": "obras_azar", "seccion": "sociedad", "fuente": "azar", "peso": 25,
     "frases": [tr("Obras en {barrio}: el Ayuntamiento promete acabar antes del verano. De qué verano, no lo dice."),
                tr("Vecinos de {barrio} protestan por las farolas fundidas.")]},
]
TITULARES = [dict(t) for t in TITULARES_SERIE]

# Contra quién se puede airear algo: {"id", "nombre", "frases" ({barrio}, {banda}), "efecto", "dias", "precio" (0: el de
# los datos generales), "ciudadania" (lo que cambia tu prestigio), "fama"}
BLANCOS_SERIE = [
    {"id": "banda", "nombre": tr("una banda rival"), "efecto": "patrullas", "dias": 4, "precio": 0, "ciudadania": 0, "fama": 1,
     "frases": [tr("Exclusiva: {banda} controla el trapicheo de {barrio}. La policía promete mano dura en el barrio.")]},
    {"id": "concejal", "nombre": tr("un concejal"), "efecto": "", "dias": 0, "precio": 700, "ciudadania": 2, "fama": 0,
     "frases": [tr("Escándalo en el Ayuntamiento: un concejal cobraba comisiones por las licencias de obra. La oposición pide su dimisión.")]},
    {"id": "empresario", "nombre": tr("un empresario del puerto"), "efecto": "gente", "dias": 2, "precio": 0, "ciudadania": 1, "fama": 0,
     "frases": [tr("Un empresario del puerto, investigado por pagar en negro a sus trabajadores. Los vecinos de {barrio} salen a la calle.")]},
    {"id": "comisaria", "nombre": tr("la comisaría"), "efecto": "patrullas", "dias": 3, "precio": 900, "ciudadania": 0, "fama": 2,
     "frases": [tr("Denuncian que la policía mira hacia otro lado en {barrio}. El comisario responde con más patrullas.")]},
]
BLANCOS = [dict(b) for b in BLANCOS_SERIE]

# Lo que puedes decir tú cuando llamas a la tertulia: {"id", "texto", "respuesta" (lo que contesta el presentador),
# "fama" y "prestigio" (lo que cambian)}
LLAMADAS_SERIE = [
    {"id": "vecinos", "texto": tr("Que los vecinos tenemos que cuidarnos entre nosotros."), "fama": 0, "prestigio": 1,
     "respuesta": [tr("Bien dicho. Ojalá todos pensaran así. Gracias por llamar.")]},
    {"id": "policia", "texto": tr("Que la policía no se entera de nada."), "fama": 1, "prestigio": -1,
     "respuesta": [tr("Hombre, tampoco hay que exagerar... Bueno, gracias por la llamada.")]},
    {"id": "miedo", "texto": tr("Que quien manda en la calle soy yo, y que se vayan enterando."), "fama": 3, "prestigio": -3,
     "respuesta": [tr("¿Perdón? ... Vale, cortamos la llamada. Vamos con la publicidad.")]},
    {"id": "saludo", "texto": tr("Solo quería saludar a mi gente. ¡Un abrazo, Puerto Bravo!"), "fama": 0, "prestigio": 0,
     "respuesta": [tr("¡Un abrazo para ti también! Esto es lo que nos gusta.")]},
]
LLAMADAS = [dict(x) for x in LLAMADAS_SERIE]


def _num(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return serie


def _textos(v):
    return [str(x) for x in v if str(x).strip()] if isinstance(v, list) else []


def configurar(datos):
    lista = []
    for t in datos.get("titulares_diario") or []:
        if isinstance(t, dict) and t.get("id") and t.get("seccion") in SECCIONES and t.get("fuente") in ("stat", "registro", "azar") and _textos(t.get("frases")):
            lista.append({"id": str(t["id"]), "seccion": t["seccion"], "fuente": t["fuente"], "stat": str(t.get("stat") or ""), "tipo": str(t.get("tipo") or ""),
                          "minimo": max(0.0, _num(t.get("minimo"), 1)), "peso": max(0.0, _num(t.get("peso"), 0)), "efecto": str(t.get("efecto") or ""),
                          "tuyo": bool(t.get("tuyo")), "portada": bool(t.get("portada")), "frases": _textos(t.get("frases")), "exagera": _textos(t.get("exagera"))})
    TITULARES[:] = lista or [dict(t) for t in TITULARES_SERIE]
    lista = []
    for b in datos.get("blancos_prensa") or []:
        if isinstance(b, dict) and b.get("id") and _textos(b.get("frases")):
            lista.append({"id": str(b["id"]), "nombre": str(b.get("nombre") or b["id"]), "frases": _textos(b.get("frases")), "efecto": str(b.get("efecto") or ""),
                          "dias": max(0.0, _num(b.get("dias"), 0)), "precio": max(0.0, _num(b.get("precio"), 0)),
                          "ciudadania": _num(b.get("ciudadania"), 0), "fama": _num(b.get("fama"), 0)})
    BLANCOS[:] = lista or [dict(b) for b in BLANCOS_SERIE]
    lista = []
    for x in datos.get("llamadas_tertulia") or []:
        if isinstance(x, dict) and x.get("id") and x.get("texto"):
            lista.append({"id": str(x["id"]), "texto": str(x["texto"]), "respuesta": _textos(x.get("respuesta")), "fama": _num(x.get("fama"), 0), "prestigio": _num(x.get("prestigio"), 0)})
    LLAMADAS[:] = lista or [dict(x) for x in LLAMADAS_SERIE]


def nombre_seccion(s):
    return AJ.frase("nombre_" + s)


def _may(t):
    t = str(t)
    return t[:1].upper() + t[1:]


def _rellenar(t, **kw):
    for k, v in kw.items():
        t = t.replace("{" + k + "}", str(v))
    return _may(t)


class Periodico:
    """Mixin de Partida."""

    def pe_activo(self):
        return bool(self.cfg["periodico_manana"]) and contenido.permite(self, "periodico")

    def pe_nombre(self):
        return AJ.frase("nombre")

    # ------------------------------------------------------------------ el registro del día
    def pe_apuntar(self, tipo, **kw):
        """Apunta algo que ha pasado hoy, para el periódico de mañana y la tertulia."""
        if self.en_servidor:
            return
        x, y = self.pos()
        barrio = None
        if self.mundo.tipo not in ("mar", "recinto"):
            try:
                barrio = self.mundo.barrio(x, y)
            except Exception:
                barrio = None
        r = {"dia": self.dia, "tipo": tipo, "mapa": self.mundo.id, "barrio": barrio["id"] if barrio else "", "donde": barrio["nombre"] if barrio else self.mundo.nombre}
        if tipo == "delito_visto":
            r["desc"] = self.pe_descripcion()
        r.update({k: v for k, v in kw.items() if isinstance(v, (str, int, float, bool))})
        lista = self.mc().setdefault("registro", [])
        for viejo in lista:                                      # lo mismo, en el mismo sitio y el mismo día: se cuenta una vez más
            if all(viejo.get(k) == r.get(k) for k in ("dia", "tipo", "barrio", "texto", "que")):
                viejo["n"] = int(viejo.get("n", 1)) + 1
                return
        r["n"] = 1
        lista.append(r)
        del lista[:-60]

    def pe_registro(self, dia, tipo=None):
        return [r for r in self.mc().get("registro") or [] if isinstance(r, dict) and r.get("dia") == dia and (tipo is None or r.get("tipo") == tipo)]

    def pe_descripcion(self):
        """Cómo te describen los testigos: lo que llevas puesto, nunca tu nombre."""
        aspecto = ""
        try:
            aspecto = self.aspecto_corto()
        except Exception:
            aspecto = ""
        from . import genero                                     # se resuelve ya: es quien eres hoy, aunque mañana lleves a otro protagonista
        if aspecto:
            return genero.resolver(AJ.frase("descripcion", aspecto=aspecto.split(";")[0].strip().lower()))
        return genero.resolver(AJ.frase("descripcion_sin"))

    # ------------------------------------------------------------------ el periódico de cada mañana
    def pe_barrio(self, mapa=None, rng=random):
        """Un barrio al azar de la localidad (o de Puerto Bravo si estás en el mar): {"id", "nombre", "mapa"}."""
        m = self.mapas.get(mapa) if mapa else None
        if m is None or not getattr(m, "barrios", None) or m.tipo in ("mar", "recinto"):
            m = self.mundo if self.mundo.tipo not in ("mar", "recinto") and not getattr(self.mundo, "epoca", None) else (self.mapas.get("puerto_bravo") or self.app.mundo)      # el periódico es de hoy (1.8.4)
        b = rng.choice(m.barrios) if m.barrios else {"id": "", "nombre": m.nombre}
        return {"id": b["id"], "nombre": b["nombre"], "mapa": m.id}

    def pe_hacer(self, ayer=None, deltas=None):
        """Escribe el periódico de hoy con lo que pasó ayer (deltas: lo que subió cada estadística ayer). Devuelve
        {"dia", "secciones": {sección: [titulares]}}."""
        ayer = self.dia - 1 if ayer is None else ayer
        d = self.mc()
        dj = self.mcj()
        rng = random.Random(f"{getattr(self.j, 'semilla', 0)}-diario-{self.dia}")
        secs = {s: [] for s in SECCIONES}
        tapado = dj.get("tapar") is not None and int(dj.get("tapar")) >= ayer
        efectos = []
        deltas = deltas or {}

        def poner(t, texto, barrio=None):
            if not texto:
                return
            secs[t["seccion"]].append(texto)
            if t.get("portada") and texto not in secs["portada"]:
                secs["portada"].append(texto)
            if t.get("efecto") and barrio:
                efectos.append((t["efecto"], barrio))

        for t in TITULARES:
            if t.get("tuyo") and tapado:
                continue
            exagera = t["exagera"] and rng.random() * 100 < AJ("exagera_pct")
            frase = rng.choice(t["exagera"] if exagera else t["frases"])
            if t["fuente"] == "stat":
                n = deltas.get(t["stat"], 0)
                if n < max(1, t["minimo"]):
                    continue
                if exagera:
                    n = max(n + 1, n * rng.randint(*sorted((AJ.entero("exagera_min"), AJ.entero("exagera_max")))))
                b = self.pe_barrio(rng=rng)
                b = self._pe_error(b, rng)
                poner(t, _rellenar(frase, n=n, barrio=b["nombre"]), b)
            elif t["fuente"] == "registro":
                rs = self.pe_registro(ayer, t["tipo"])
                if sum(int(r.get("n", 1)) for r in rs) < max(1, t["minimo"]):
                    continue
                r = max(rs, key=lambda r: int(r.get("n", 1)))
                b = {"id": r.get("barrio", ""), "nombre": r.get("donde", ""), "mapa": r.get("mapa", "")}
                b = self._pe_error(b, rng)
                que = r.get("que", "")
                if t["tipo"] == "tiempo" and hasattr(self, "cl_nombre"):
                    que = self.cl_nombre(que)
                delito = r.get("texto") or tr("un delito")
                poner(t, _rellenar(frase, barrio=b["nombre"], desc=r.get("desc") or AJ.frase("descripcion_sin"), delito=delito,
                                   n=sum(int(x.get("n", 1)) for x in rs), que=que), b)
        azar = [t for t in TITULARES if t["fuente"] == "azar" and rng.random() * 100 < t["peso"]]
        rng.shuffle(azar)
        for t in azar[:AJ.entero("azar_n")]:
            b = self.pe_barrio(rng=rng)
            poner(t, _rellenar(rng.choice(t["frases"]), barrio=b["nombre"]), b)
        airea = dj.get("airear")
        if isinstance(airea, dict) and int(airea.get("dia", -9)) >= ayer:
            bl = next((x for x in BLANCOS if x["id"] == airea.get("id")), None)
            if bl:
                b = self.pe_barrio(rng=rng)
                from . import gente as G
                bandas = [x for x in G.nombres_bandas(None) if x != getattr(self.j, "banda_nombre", "")] or [tr("una banda")]      # el periódico es de hoy (1.8.4)
                texto = _rellenar(rng.choice(bl["frases"]), barrio=b["nombre"], banda=rng.choice(bandas))
                secs["portada"].insert(0, texto)
                secs["sucesos"].append(texto)
                if bl["efecto"]:
                    efectos.append((bl["efecto"], b, bl["dias"]))
                if bl["ciudadania"]:
                    self.cambiar_ciudadania(bl["ciudadania"])
                if bl["fama"]:
                    self.cambiar_reputacion(bl["fama"])
            dj["airear"] = None
        self._pe_otras(secs, rng)
        for e in efectos:
            self.pe_efecto(e[0], e[1], e[2] if len(e) > 2 else None)
        tope = max(1, AJ.entero("titulares_seccion"))
        secs = {s: lista[:tope] for s, lista in secs.items()}
        if not secs["portada"]:
            secs["portada"] = [x for s in ("sucesos", "sociedad", "economia", "deportes") for x in secs[s]][:2] or [AJ.frase("frases_sin_noticias")]
        diario = {"dia": self.dia, "secciones": secs}
        d["diario"] = diario
        if hasattr(self, "cr_apuntar") and secs["portada"]:
            self.cr_apuntar("portada", titular=secs["portada"][0])
        return diario

    def _pe_error(self, b, rng):
        """A veces el periódico se equivoca de barrio (y el efecto de la noticia, también)."""
        if rng.random() * 100 >= AJ("error_pct"):
            return b
        otro = self.pe_barrio(b.get("mapa") or None, rng)
        return otro if otro["id"] != b.get("id") else b

    def _pe_otras(self, secs, rng):
        """El deporte, la economía del día, el tiempo, las fiestas y lo que se dice en la calle, de los demás sistemas."""
        secs["deportes"] += [x for x in self.est_noticias() if x][:2]      # partes del juego que siempre están: sin red (issue 123, B9b)
        if self.dia_txt():
            secs["economia"].append(self.dia_txt())
        if hasattr(self, "cl_activo") and self.cl_activo():
            hoy, manana = self.cl_prevision(self.dia), self.cl_prevision(self.dia + 1)
            secs["tiempo"].append(AJ.frase("frases_tiempo_hoy", tiempo=self.cl_nombre(hoy)))
            secs["tiempo"].append(AJ.frase("frases_tiempo_manana", tiempo=self.cl_nombre(manana)))
        e = self.cl_estacion() if hasattr(self, "cl_estacion") else None
        if e is not None:
            from . import ocio
            nombre, dia, n = ocio.estacion(self)
            secs["tiempo"].append(AJ.frase("frases_estacion", estacion=e["nombre"], dias=n - dia + 1))
        if hasattr(self, "fi_activo") and self.fi_activo():
            from .fiestas import FIESTAS
            prox = []
            for f in FIESTAS:
                k = self.fi_proximo(f, 7)
                if k is not None:
                    prox.append((k, f))
            for k, f in sorted(prox, key=lambda x: x[0])[:2]:
                secs["sociedad"].append(AJ.frase("frases_fiesta_hoy", fiesta=f["nombre"]) if k == self.dia else AJ.frase("frases_fiesta", dias=k - self.dia, fiesta=f["nombre"]))
        if hasattr(self, "ru_lista") and hasattr(self, "ru_texto"):
            for r in self.ru_lista()[-2:]:
                t = self.ru_texto(r)
                if t:
                    secs["calle"].append(t)
        for nombre in ("limpieza_noticias", "trucos_noticias"):
            secs["calle"] += [x for x in getattr(self, nombre)() if x][:1]

    def pe_deltas(self):
        """Lo que ha subido cada estadística desde la medianoche anterior. Deja la foto de ahora para la próxima."""
        dj = self.mcj()
        antes = dj.get("stats0")
        ahora = {}
        for k, v in self.j.stats.items():
            if isinstance(v, bool):
                continue
            if isinstance(v, (int, float)):
                ahora[k] = v
            elif isinstance(v, list):
                ahora[k] = len(v)
        dj["stats0"] = ahora
        if not isinstance(antes, dict):
            return {}
        return {k: v - antes.get(k, 0) for k, v in ahora.items() if v - antes.get(k, 0) > 0}

    # ------------------------------------------------------------------ los efectos de las noticias
    def pe_efecto(self, tipo, b, dias=None):
        if tipo not in ("patrullas", "gente") or not b or not b.get("id"):
            return
        if dias is None:
            dias = AJ("vigila_dias" if tipo == "patrullas" else "gente_dias")
        valor = AJ("vigila_patrullas") if tipo == "patrullas" else AJ("gente_factor")
        lista = self.mc().setdefault("efectos", [])
        lista.append({"tipo": tipo, "mapa": b.get("mapa", ""), "barrio": b["id"], "nombre": b.get("nombre", ""), "hasta": self.dia + int(dias), "valor": valor})
        del lista[:-30]

    def pe_efectos_aqui(self, tipo):
        if not self.pe_activo() or self.mundo.tipo in ("mar", "recinto"):
            return []
        try:
            b = self.mundo.barrio(*self.pos())["id"]
        except Exception:
            return []
        return [e for e in self.mc().get("efectos") or [] if isinstance(e, dict) and e.get("tipo") == tipo and e.get("barrio") == b
                and e.get("mapa") in ("", self.mundo.id) and int(e.get("hasta", 0)) >= self.dia]

    def pe_patrullas(self):
        return int(sum(e.get("valor", 0) for e in self.pe_efectos_aqui("patrullas")))

    def pe_factor(self, que):
        f = 1.0
        if que == "peatones":
            for e in self.pe_efectos_aqui("gente"):
                f *= float(e.get("valor", 1.0) or 1.0)
        return f

    # ------------------------------------------------------------------ medianoche
    def pe_dia(self):
        deltas = self.pe_deltas()
        if not self.pe_activo():
            return
        d = self.mc()
        d["efectos"] = [e for e in d.get("efectos") or [] if isinstance(e, dict) and int(e.get("hasta", 0)) >= self.dia]
        self.pe_hacer(deltas=deltas)
        d["registro"] = [r for r in d.get("registro") or [] if isinstance(r, dict) and int(r.get("dia", 0)) >= self.dia - 1]
        dj = self.mcj()
        if dj.get("dueno") and AJ.entero("ingresos_dia") > 0:
            self.dar_dinero(AJ.entero("ingresos_dia"))
            self.decir(AJ.frase("frases_ingresos", euros=AJ.entero("ingresos_dia")))
            self.j.stats["periodico_ingresos"] = self.j.stats.get("periodico_ingresos", 0) + AJ.entero("ingresos_dia")

    def pe_diario(self):
        """El periódico de hoy (si aún no se ha hecho, se hace ahora)."""
        dd = self.mc().get("diario")
        if not isinstance(dd, dict) or dd.get("dia") != self.dia:
            dd = self.pe_hacer()
        return prensa_trayectoria.portada(self, dd, AJ.entero("titulares_seccion"))

    def pe_comprado_hoy(self):
        return any(isinstance(x, dict) and x.get("dia") == self.dia for x in self.mcj().get("comprados") or [])

    def pe_comprar(self, movil=False):
        """Compras el periódico de hoy. Devuelve el periódico, o None si no tienes dinero."""
        if self.pe_comprado_hoy() or self.mcj().get("dueno"):
            return self.pe_guardar()
        precio = AJ.entero("precio_movil" if movil else "precio")
        if precio > 0 and not self.pagar(precio):
            return None
        self.son("periodico_diario", cat="interfaz", vol=0.7)
        self.j.stats["periodicos"] = self.j.stats.get("periodicos", 0) + 1
        return self.pe_guardar()

    def pe_guardar(self):
        dd = self.pe_diario()
        lista = self.mcj().setdefault("comprados", [])
        if not any(isinstance(x, dict) and x.get("dia") == dd["dia"] for x in lista):
            lista.append({"dia": dd["dia"], "secciones": {k: list(v) for k, v in dd["secciones"].items()}})
            del lista[:-max(1, AJ.entero("guardar_max"))]
        return dd

    # ------------------------------------------------------------------ la redacción: tapar, airear y comprar el periódico
    def pe_precio_tapar(self):
        if self.mcj().get("dueno"):
            return 0
        n = len(self.pe_registro(self.dia, "delito_visto"))
        return AJ.entero("tapar_precio") + AJ.entero("tapar_por_titular") * n

    def pe_tapar(self):
        if self.mcj().get("tapar") == self.dia:                  # ya está pagado por hoy: otra pulsación no vuelve a cobrar
            return AJ.frase("frases_tapar")
        precio = self.pe_precio_tapar()
        if precio > 0 and not self.pagar(precio):
            return ""
        self.mcj()["tapar"] = self.dia
        self.j.stats["sobornos_prensa"] = self.j.stats.get("sobornos_prensa", 0) + 1
        self.son("dinero", cat="interfaz")
        return AJ.frase("frases_tapar")

    def pe_precio_airear(self, bl):
        if self.mcj().get("dueno"):
            return 0
        return int(bl.get("precio") or AJ.entero("airear_precio"))

    def pe_airear(self, bl):
        if self.mcj().get("airear") == {"id": bl["id"], "dia": self.dia}:
            return AJ.frase("frases_airear")
        precio = self.pe_precio_airear(bl)
        if precio > 0 and not self.pagar(precio):
            return ""
        self.mcj()["airear"] = {"id": bl["id"], "dia": self.dia}
        self.j.stats["sobornos_prensa"] = self.j.stats.get("sobornos_prensa", 0) + 1
        self.son("dinero", cat="interfaz")
        return AJ.frase("frases_airear")

    def pe_comprar_negocio(self):
        if self.mcj().get("dueno"):
            return tr("El periódico ya es tuyo.")
        if not self.pagar(AJ.entero("comprar_precio")):
            return ""
        self.mcj()["dueno"] = True
        self.son("mision_ok", cat="interfaz")
        if hasattr(self, "cr_apuntar"):
            self.cr_apuntar("periodico_dueno")
        return AJ.frase("frases_dueno", nombre=self.pe_nombre())

    # ------------------------------------------------------------------ la tertulia
    def pe_tertulia_activa(self):
        return bool(self.cfg["tertulia_radio"]) and contenido.permite(self, "periodico")

    def pe_tertulia_ahora(self):
        if not self.pe_tertulia_activa():
            return False
        h = self.reloj / 60.0
        a, b = AJT("hora_desde"), AJT("hora_hasta")
        return (a <= h < b) if b > a else (h >= a or h < b)

    def _pe_noche(self):
        return self.dia if self.reloj / 60.0 >= AJT("hora_desde") else self.dia - 1

    def _pe_tu(self):
        j = self.j
        return getattr(j, "alias", "") or f"{j.nombre} {getattr(j, 'apellido', '')}".strip()

    def pe_tertulia_linea(self):
        """Una llamada de un oyente: quién llama y lo que opina de lo que ha pasado."""
        d = self.mc()
        entrada = ""
        if d.get("tertulia_noche") != self._pe_noche():
            d["tertulia_noche"] = self._pe_noche()
            entrada = AJT.frase("frases_entrada", programa=AJT.frase("programa")) + " "
            self.son("tertulia_sintonia", cat="interfaz", vol=0.5)
        temas = ["frases_generico"]
        reg = self.pe_registro(self.dia) + self.pe_registro(self.dia - 1)
        delitos = [r for r in reg if r.get("tipo") == "delito_visto"]
        if delitos:
            temas += ["frases_delitos"] * 2
        if int(self.j.stats.get("enemigos", 0) or 0) - int((self.mcj().get("stats0") or {}).get("enemigos", 0) or 0) >= 2:
            temas.append("frases_tiroteo")
        t = self.cl_tiempo() if hasattr(self, "cl_tiempo") else None
        if t is not None:
            temas.append("frases_tiempo")
        fiesta = None
        if hasattr(self, "fi_activo") and self.fi_activo():
            from .fiestas import FIESTAS
            fiesta = next((f for f in FIESTAS if self.fi_proximo(f, 5) is not None), None)
            if fiesta:
                temas.append("frases_fiesta")
        rep = float(self.j.reputacion or 0)
        if rep >= AJT("fama_alta"):
            temas += ["frases_fama_alta"] * 2
        elif rep <= AJT("fama_baja"):
            temas.append("frases_fama_baja")
        if float(getattr(self.j, "ciudadania", 0) or 0) >= AJT("prestigio_alto"):
            temas.append("frases_prestigio_alto")
        tema = random.choice(temas)
        b = self.pe_barrio()
        r = random.choice(delitos) if delitos else {}
        opinion = AJT.frase(tema, barrio=r.get("donde") or b["nombre"], desc=r.get("desc") or AJ.frase("descripcion_sin"), tu=self._pe_tu(),
                            tiempo=t["nombre"] if t else "", fiesta=fiesta["nombre"] if fiesta else "")
        nombre = random.choice(AJT.lista("oyentes"))
        quien = AJT.frase("frases_presenta", nombre=nombre, barrio=b["nombre"])
        respuesta = AJT.frase("frases_respuesta_" + tema.removeprefix("frases_"), nombre=nombre)
        # Una sola locución conserva el turno de palabra incluso con el lector de pantalla.
        return entrada + AJT.frase("programa") + ". " + quien + " " + _may(opinion) + " " + tr("El presentador responde «{respuesta}»").format(respuesta=respuesta)

    def pe_llamada_motivo(self):
        if not self.pe_tertulia_activa():
            return tr("La tertulia de la radio está desactivada en Opciones.")
        if not self.pe_tertulia_ahora():
            return AJT.frase("frases_fuera_hora", desde=AJT.entero("hora_desde"), hasta=AJT.entero("hora_hasta"))
        if self.mcj().get("llamada") == self._pe_noche():
            return AJT.frase("frases_ya_has_llamado")
        return ""

    def pe_llamar(self, x):
        """Llamas a la tertulia y dices tu frase: el presentador contesta, y la ciudad te escucha."""
        mot = self.pe_llamada_motivo()
        if mot:
            return mot
        self.mcj()["llamada"] = self._pe_noche()
        self.son("tertulia_llamada", cat="interfaz", vol=0.6)
        if x.get("fama"):
            self.cambiar_reputacion(x["fama"])
        if x.get("prestigio"):
            self.cambiar_ciudadania(x["prestigio"])
        self.j.stats["llamadas_radio"] = self.j.stats.get("llamadas_radio", 0) + 1
        resp = random.choice(x["respuesta"]) if x.get("respuesta") else AJT.frase("frases_respuesta_generico", nombre=self._pe_tu())
        return (AJT.frase("frases_tu_llamada") + " " + tr("Dices: «{texto}»").format(texto=x["texto"]) + " "
                + tr("El presentador responde «{respuesta}»").format(respuesta=resp)).strip()
