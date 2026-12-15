"""El teatro y los conciertos (versión 1.8.3, lo que pide el foro tras la 1.8.2). Opcional: con la opción «Teatro y
conciertos» en no, los cines ponen su película como siempre y la taberna es la de siempre.

Los sitios ya estaban en el mapa (salas_espectaculo): el Teatro Principal de San Lucero, el Cine Avenida, el Cine de
verano de la playa, el Cine Minero de Monteferro y la Taberna La Sirena. Cada sala tiene su cartelera por días y horas
(funciones): comedia, drama y musical; conciertos de pop, rock, flamenco, música clásica y ópera. Se compra la entrada en
la taquilla, sol[o|a] o con tu pareja, quien va contigo o un amigo, y la función se vive por partes y con sonido, como la
misa o el fútbol: el público, el telón o la afinación, cada parte con su música, las risas o los aplausos, el
intermedio (algo en el bar, comentar o quedarte) y el final, con la ovación y, a veces, el bis. Intro adelanta, N
repite, Tabulador dice el momento y Escape sale. Sube el ánimo una vez al día y acerca a quien va contigo.

Ir al teatro y a un concierto son además planes de Vida social (adultos.json, actividades teatro y concierto): se queda
para una función de la cartelera, en la puerta un rato antes, y al acabar cuenta como una cita, como el fútbol.

En un servidor en línea la entrada es gratis y no hay bar en el intermedio. Los números, las frases, las salas y las
funciones están en los datos (foro_183.json: espectaculos, salas_espectaculo y funciones) y en el editor de mods.
"""
from .i18n import tr
from . import estres_personas as EP
from . import alivio_actividades as AA, contactos_vivos as CV
import random

from .ajustes import Ajustes

AJ = Ajustes("espectaculos", {
    "plan_dias": 7, "cita_antes": 30, "taquilla_antes": 120, "tarde_max": 20, "animo": 8, "afinidad": 6, "amistad": 6, "viene_pct": 70,
    "bar_precio": 6, "bis_pct": 50, "seg_corto": 4, "seg_medio": 7, "seg_largo": 10,
}, {
    "frases_taquilla": [tr("La taquilla de {sala}. Hoy: {funcion}, a las {hora}.")],
    "frases_publico": [tr("Entras en {sala}. El público va ocupando las butacas entre murmullos, toses y algún móvil que alguien se apresura a silenciar."),
                       tr("{sala} está casi llena. Huele a madera vieja y a perfume. Encuentras tu butaca y te sientas.")],
    "frases_aire_libre": [tr("{sala} se llena: sillas de tijera, la brisa del mar y gente con abanicos. Encuentras sitio y te sientas.")],
    "frases_luces": [tr("Las luces de la sala se apagan poco a poco. Se hace el silencio."), tr("Suena el tercer aviso y la sala se queda a oscuras.")],
    "frases_telon": [tr("Se abre el telón."), tr("El telón sube despacio.")],
    "frases_afinan": [tr("Los músicos afinan sus instrumentos. Alguien prueba el micrófono: «Probando, probando»."), tr("Se oye afinar: una nota larga y, encima, todas las demás.")],
    "frases_salen": [tr("{quien} sale al escenario y la sala estalla en aplausos."), tr("Aparece {quien} entre los focos. La gente se pone en pie.")],
    "frases_intermedio": [tr("Se encienden las luces: intermedio de quince minutos. ¿Qué haces?")],
    "frases_bar": [tr("Te tomas algo de pie en el bar del vestíbulo, entre comentarios sobre lo que acabáis de ver.")],
    "frases_vuelve": [tr("Suena el aviso y todo el mundo vuelve a su butaca."), tr("Las luces bajan otra vez: sigue la función.")],
    "frases_final": [tr("Termina {funcion}. ¿Cómo lo celebras?")],
    "frases_ovacion": [tr("Te pones en pie y aplaudes a rabiar. Toda la sala te sigue: una ovación que dura minutos."), tr("Gritas «¡bravo!» con el resto del público mientras saludan una y otra vez.")],
    "frases_aplauso": [tr("Aplaudes con los demás mientras saludan."), tr("Un aplauso largo y cálido. Saludan tres veces antes de que caiga el telón.")],
    "frases_bis": [tr("¡Otra, otra! Vuelven a salir: {bis}")],
    "frases_sales": [tr("Sales de {sala} con la función todavía en la cabeza. Son las {hora}.")],
    "frases_sales_antes": [tr("Te vas antes de que acabe. En la calle todavía se oye algún aplauso.")],
    "frases_comp": [tr("{n} se inclina hacia ti y te susurra: «Esto me está encantando»."), tr("{n} te coge del brazo en el mejor momento y no te suelta hasta el final."),
                    tr("Notas que {n} se ríe a tu lado, igual que tú, en el mismo sitio.")],
    "frases_comp_final": [tr("A la salida, {n} no para de hablar de la función: «Tenemos que repetir»."), tr("{n} sale tarareando y te da las gracias por la tarde.")],
    "frases_comp_no": [tr("{n} no puede venir: le pilla en mal momento.")],
    "frases_comp_viene": [tr("{n} se apunta: «Ahí estaré». Llega con el tiempo justo y os sentáis juntos.")],
    "frases_cita_puerta": [tr("{n} te espera en la puerta de {sala}, con las entradas en la mano: «{funcion}. Empieza a las {hora}»."),
                           tr("En la puerta de {sala} está {n}, que te saluda con la mano: «Venga, que empieza {funcion} a las {hora}».")],
    "frases_sin_funcion": [tr("Hoy no hay ninguna función de ese tipo que podáis ver juntos aquí. La próxima: {cuando}. Quedad para ese día.")],
    "frases_sin_cartelera": [tr("En los próximos días no hay ninguna función de ese tipo en la cartelera.")],
}, cero=("bar_precio", "bis_pct", "afinidad", "amistad", "animo", "tarde_max"))

TIPOS = ("teatro", "concierto")
GENEROS = ("comedia", "drama", "musical", "pop", "rock", "flamenco", "clasica", "opera")
# El sonido de cada género mientras suena la función, y el del público al acabar cada parte.
SONIDO_GENERO = {"comedia": "risas_publico", "drama": "telon", "musical": "concierto_pop", "pop": "concierto_pop", "rock": "concierto_rock",
                 "flamenco": "flamenco_palmas", "clasica": "musica_clasica", "opera": "opera_aria"}
SALAS = []          # [{"id", "lugar", "nombre", "aire_libre"}]
FUNCIONES = []      # [{"id", "sala", "tipo", "genero", "titulo", "quien", "dias", "hora", "horas", "precio", "animo", "desc", "partes", "bis"}]


def _num(v, serie, minimo=0.0):
    try:
        return max(minimo, float(v))
    except (TypeError, ValueError):
        return serie


def _textos(v):
    return [str(x) for x in (v or []) if str(x).strip()] if isinstance(v, list) else []


DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")


def _dia(x):
    """Un día de la semana: su nombre (lunes...) o su número (0 es lunes)."""
    if isinstance(x, int) or str(x).strip().isdigit():
        return int(x) % 7
    from . import i18n
    t = i18n.original(str(x).strip()).lower()                     # los datos traducidos traen el nombre en el idioma del juego
    return DIAS.index(t) if t in DIAS else next((k for k, d in enumerate(DIAS) if tr(d).lower() == t), None)


def _hora(x):
    """Una hora: «20:30» o los minutos desde medianoche. De serie, las nueve de la noche."""
    try:
        if isinstance(x, str) and ":" in x:
            h, m = x.split(":", 1)
            return (int(h) * 60 + int(m)) % 1440
        return int(float(x)) % 1440
    except (TypeError, ValueError):
        return 1260


def configurar(datos):
    SALAS.clear()
    for d in datos.get("salas_espectaculo") or []:
        if isinstance(d, dict) and d.get("id") and d.get("lugar"):
            SALAS.append({"id": str(d["id"]), "lugar": str(d["lugar"]), "nombre": str(d.get("nombre") or ""), "aire_libre": bool(d.get("aire_libre"))})
    FUNCIONES.clear()
    ids = {s["id"] for s in SALAS}
    for d in datos.get("funciones") or []:
        if not isinstance(d, dict) or not d.get("id") or d.get("sala") not in ids or not d.get("titulo"):
            continue
        dias = [_dia(x) for x in (d.get("dias") or [])]
        dias = [x for x in dias if x is not None] or list(range(7))
        partes = _textos(d.get("partes"))
        if not partes:
            continue
        FUNCIONES.append({"id": str(d["id"]), "sala": str(d["sala"]), "tipo": d.get("tipo") if d.get("tipo") in TIPOS else "teatro",
                          "genero": d.get("genero") if d.get("genero") in GENEROS else "comedia", "titulo": str(d["titulo"]), "quien": str(d.get("quien") or ""),
                          "dias": sorted(set(dias)), "hora": _hora(d.get("hora")), "horas": _num(d.get("horas"), 2, 0.5),
                          "precio": int(_num(d.get("precio"), 20)), "animo": _num(d.get("animo"), AJ("animo")), "desc": str(d.get("desc") or ""),
                          "partes": partes, "intermedio": bool(d.get("intermedio", len(partes) >= 4)), "bis": str(d.get("bis") or "")})


def activo(p):
    return bool(p.cfg["espectaculos"])


def sala_de(l):
    lid = getattr(l, "id", l)
    return next((s for s in SALAS if s["lugar"] == lid), None)


def es_sala(p, l):
    return l is not None and activo(p) and sala_de(l) is not None and any(f["sala"] == sala_de(l)["id"] for f in FUNCIONES)


def lugares(tipo=None):
    """Los lugares de las salas que tienen funciones (de un tipo)."""
    out = []
    for s in SALAS:
        if any(f["sala"] == s["id"] and (tipo is None or f["tipo"] == tipo) for f in FUNCIONES) and s["lugar"] not in out:
            out.append(s["lugar"])
    return out


def tipo_plan(act):
    """El tipo de función de un plan de Vida social (teatro o concierto), o None si no es de estos."""
    t = (act or {}).get("espectaculo") or ((act or {}).get("id") if (act or {}).get("id") in TIPOS else None)
    return t if t in TIPOS else None


def es_plan(act):
    return tipo_plan(act) is not None


def nombre_sala(p, s):
    l = p.lug(s["lugar"])
    return s["nombre"] or (l.nombre if l is not None else s["id"])


def euros_txt(n):
    return tr("1 euro") if int(n) == 1 else tr("{n} euros").format(n=int(n))


def sesiones(p, sala=None, tipo=None, desde=None, dias=None):
    """Las funciones de la cartelera a partir de un minuto: [(minuto absoluto, función)], en orden."""
    from .encuentros import ahora, dia_semana
    desde = ahora(p) if desde is None else desde
    dias = AJ.entero("plan_dias") if dias is None else dias
    out = []
    for d in range(int(desde) // 1440, int(desde) // 1440 + dias + 1):
        ds = dia_semana(p, d)
        for f in FUNCIONES:
            if (sala is None or f["sala"] == sala["id"]) and (tipo is None or f["tipo"] == tipo) and ds in f["dias"]:
                m = d * 1440 + f["hora"]
                if m + AJ.entero("tarde_max") >= desde:
                    out.append((m, f))
    out.sort(key=lambda x: x[0])
    return out


def cuando_txt(p, m):
    from .iglesias import hora_dicha
    d = int(m) // 1440
    cuando = tr("hoy") if d == p.dia else tr("mañana") if d == p.dia + 1 else tr("el {dia}").format(dia=p.fecha_txt(d))
    return tr("{cuando} a las {hora}").format(cuando=cuando, hora=hora_dicha(m % 1440))


def genero_txt(g):
    return {"comedia": tr("comedia"), "drama": tr("drama"), "musical": tr("musical"), "pop": tr("concierto de pop"), "rock": tr("concierto de rock"),
            "flamenco": tr("flamenco"), "clasica": tr("música clásica"), "opera": tr("ópera")}.get(g, g)


def funcion_txt(f):
    return tr("{titulo}, {genero}").format(titulo=f["titulo"], genero=genero_txt(f["genero"])) + (tr(", con {quien}").format(quien=f["quien"]) if f["quien"] else "")


def precio(p, f):
    return 0 if getattr(p, "en_servidor", False) else int(f["precio"])


# ====================================================================== la función, por partes
def funcion(p, l, f, compania=None, cita=None):
    """Una función de teatro o un concierto, por partes y con sonido. compania: [{"tipo", "nombre", "pid" o "ficha"}].
    cita: (persona, plan) si es un plan de Vida social: al acabar cuenta como una cita (encuentros.vivir_cita)."""
    from .ciudad_viva import Escena
    from .iglesias import hora_dicha
    compania = compania or []
    s = sala_de(l) or {"id": "", "lugar": l.id, "nombre": "", "aire_libre": False}
    sala = nombre_sala(p, s)
    n_comp = compania[0]["nombre"] if compania else ""
    concierto = f["tipo"] == "concierto"
    musica = SONIDO_GENERO.get(f["genero"], "aplausos_teatro")
    estado = {"bis": False, "ovacion": False}
    recibo = AA.preparar(p)
    titulo = (tr("Concierto en {sala}: {funcion}") if concierto else tr("Función en {sala}: {funcion}")).format(sala=sala, funcion=f["titulo"])

    def fin():
        j = p.j
        alivio = AA.pasar(p, f["horas"], recibo)
        AA.terminar(p, alivio)
        clave = "conciertos_vistos" if concierto else "funciones_teatro"
        j.stats[clave] = j.stats.get(clave, 0) + 1
        hoy = p.esp().setdefault("hoy", {})
        if hoy.get("animo") != p.dia:
            hoy["animo"] = p.dia
            p.cambiar_animo(f["animo"] + (2 if estado["ovacion"] else 0))
        vistas = p.esp().setdefault("vistas", [])
        if f["id"] not in vistas:
            vistas.append(f["id"])
        for cp in compania:
            if not CV.invitado(p, cp):
                continue
            if cp["tipo"] == "pareja" and cp.get("pid"):
                p.sumar_afinidad(cp["pid"], AJ.entero("afinidad"))
            elif cp["tipo"] == "acompanante" and p.acompanante:
                p.acompanante["puntos"] = int(p.acompanante.get("puntos", 0)) + AJ.entero("afinidad")
            elif cp["tipo"] == "amigo" and cp.get("ficha") is not None:
                cp["ficha"]["amistad"] = min(100, int(cp["ficha"].get("amistad", 0) or 0) + AJ.entero("amistad"))
                cp["ficha"]["ultimo"] = p.dia
        partes = [AJ.frase("frases_sales", sala=sala, hora=hora_dicha(p.reloj))]
        if n_comp and CV.invitado(p, compania[0]):
            partes.insert(0, AJ.frase("frases_comp_final", n=n_comp))
        c.final = " ".join(x for x in partes if x)
        if cita is not None and CV.social(p, cita[0]["id"]):
            from . import encuentros
            pers, act = cita
            texto, c.final = c.final, None
            encuentros.vivir_cita(p, pers, dict(act, precio=0, horas=0), l, cobrar=False, solo_despedida=True, previo=[texto])

    def antes():
        p.pasar_horas(f["horas"] * max(0.1, c.hechos / max(1, c.total)))
    c = Escena(p, titulo, al_acabar=fin)
    c.al_salir = lambda: (antes(), setattr(c, "final", AJ.frase("frases_sales_antes")))
    c.bucle("publico_sala", 0.25)

    def seg(k):
        return AJ("seg_" + k)
    c.paso(0.5, tr("la entrada"), lambda: c.decir(AJ.frase("frases_aire_libre" if s.get("aire_libre") else "frases_publico", sala=sala)))
    c.paso(seg("medio"), tr("se apagan las luces"), lambda: (c.son("afinar_orquesta" if concierto or f["genero"] == "musical" else "telon", vol=0.7),
                                                            c.decir(AJ.frase("frases_luces") + " " + AJ.frase("frases_afinan" if concierto else "frases_telon"))))
    if f["quien"]:
        c.paso(seg("corto"), tr("empieza"), lambda: (c.son("aplausos_teatro", vol=0.7), c.decir(AJ.frase("frases_salen", quien=f["quien"]))))
    mitad = len(f["partes"]) // 2 if f["intermedio"] and len(f["partes"]) >= 2 else -1
    for k, texto in enumerate(f["partes"]):
        if k == mitad:
            c.paso(seg("medio"), tr("el intermedio"), lambda: intermedio())
            c.paso(seg("corto"), tr("la segunda parte"), lambda: (c.son("telon", vol=0.5), c.decir(AJ.frase("frases_vuelve"))))
        parte = tr("la función") if not concierto else tr("el concierto")

        def momento(t=texto, k=k):
            c.son(musica, vol=0.8)
            dicho = t
            if n_comp and k == 1:
                dicho += " " + AJ.frase("frases_comp", n=n_comp)
            c.decir(dicho)
        c.paso(seg("largo") if k else seg("medio"), parte, momento)
        if f["genero"] in ("drama", "clasica", "opera") and k == len(f["partes"]) - 1:
            continue
        if k % 2 == 1:
            c.paso(seg("corto"), parte, lambda: c.son("aplausos_teatro" if f["genero"] != "comedia" else "risas_publico", vol=0.6))

    def intermedio():
        c.son("publico_sala", vol=0.5)
        ops = []
        bar = AJ.entero("bar_precio")
        if not getattr(p, "en_servidor", False) and bar:
            def tomar():
                alivio = EP.preparar_alivio(p)
                if p.j.dinero >= bar:
                    p.j.dinero -= bar
                    p.son("caja", cat="interfaz", vol=0.5)
                    if hasattr(p, "ha_bebido"):
                        p.ha_bebido(30)
                    EP.aliviar_actividad(p, alivio)
                    c.decir(AJ.frase("frases_bar"))
                else:
                    c.decir(tr("No llevas suelto para el bar: te quedas en tu butaca."))
            ops.append((tr("Tomar algo en el bar: {e}").format(e=euros_txt(bar)), tr("Un refresco o una copa de pie en el vestíbulo. Quita la sed."), tomar))
        if n_comp:
            ops.append((tr("Comentar la función con {n}").format(n=n_comp), tr("Lo que os está pareciendo. Os acerca."),
                        lambda: c.decir(AJ.frase("frases_comp", n=n_comp))))
        ops.append((tr("Quedarte en tu butaca"), tr("Esperas a que siga."), lambda: c.decir(tr("Te quedas en tu butaca, escuchando lo que comenta la gente a tu alrededor."))))
        c.elegir(AJ.frase("frases_intermedio"), ops)

    def final():
        def ovacion():
            estado["ovacion"] = True
            c.son("aplausos_teatro", vol=1.0)
            c.decir(AJ.frase("frases_ovacion"))
            if f["bis"] and random.random() * 100 < AJ("bis_pct") * 2:
                estado["bis"] = True
                c.paso(seg("medio"), tr("el bis"), lambda: (c.son(musica, vol=0.8), c.decir(AJ.frase("frases_bis", bis=f["bis"]))))

        def aplaudir():
            c.son("aplausos_teatro", vol=0.7)
            c.decir(AJ.frase("frases_aplauso"))
            if f["bis"] and random.random() * 100 < AJ("bis_pct"):
                estado["bis"] = True
                c.paso(seg("medio"), tr("el bis"), lambda: (c.son(musica, vol=0.8), c.decir(AJ.frase("frases_bis", bis=f["bis"]))))
        c.elegir(AJ.frase("frases_final", funcion=f["titulo"]), [
            (tr("Ponerte en pie y aplaudir a rabiar"), tr("Una ovación. Si piden otra, puede que salgan a hacer un bis. Sube algo más el ánimo."), ovacion),
            (tr("Aplaudir con los demás"), tr("Un aplauso como el de todos."), aplaudir),
            (tr("Salir sin aplaudir"), tr("No te ha gustado tanto, o tienes prisa."), lambda: c.decir(tr("Te levantas mientras los demás aplauden.")))])
    c.paso(seg("medio"), tr("el final"), final)
    p.app.abrir(c)
    return c


# ====================================================================== la taquilla
def _hoy(p, s):
    """La función de hoy de esta sala a la que aún se llega: (minuto, función) o None."""
    from .encuentros import ahora
    t = ahora(p)
    for m, f in sesiones(p, s, desde=t, dias=0):
        if m - AJ.entero("taquilla_antes") <= t <= m + AJ.entero("tarde_max"):
            return m, f
    return None


def opciones_lugar(p, l, Menu, Opcion, cerrar=None):
    """Lo que se añade al menú de una sala: la taquilla de hoy y la cartelera."""
    if not es_sala(p, l):
        return []
    s = sala_de(l)
    ops = []
    hoy = _hoy(p, s)
    if hoy is not None:
        m, f = hoy
        ops.append(Opcion(tr("Taquilla: {funcion}, {cuando}. {e}").format(funcion=funcion_txt(f), cuando=cuando_txt(p, m), e=euros_txt(precio(p, f)) if precio(p, f) else tr("gratis")),
                          lambda: taquilla(p, l, m, f, cerrar), callado=True,
                          ayuda=(f["desc"] + " " if f["desc"] else "") + tr("Compras la entrada y eliges con quién vas. Si falta un rato, esperas en la sala.")))
    ops.append(Opcion(tr("La cartelera de {sala}").format(sala=nombre_sala(p, s)), lambda: cartelera(p, s, Menu, Opcion),
                      ayuda=tr("Las funciones de los próximos días, con su hora y su precio. Se compra la entrada aquí mismo, el día de la función.")))
    return ops


def cartelera(p, s, Menu, Opcion):
    app = p.app
    lista = [Opcion(tr("{cuando}: {funcion}. {e}").format(cuando=cuando_txt(p, m)[:1].upper() + cuando_txt(p, m)[1:], funcion=funcion_txt(f),
                                                          e=euros_txt(precio(p, f)) if precio(p, f) else tr("gratis")), ayuda=f["desc"] or None)
             for m, f in sesiones(p, s)]
    if not lista:
        lista.append(Opcion(tr("No hay funciones en los próximos días"), ayuda=tr("Vuelve a mirar más adelante.")))
    m = Menu(app, tr("Cartelera de {sala}").format(sala=nombre_sala(p, s)), lista + [Opcion(tr("Volver"), lambda: app.cerrar(m))])
    app.abrir(m)


def taquilla(p, l, minuto, f, cerrar=None):
    """Con quién vas, pagar y, si es pronto, esperar en la sala."""
    from .menus import Menu, Opcion
    from .menus_estadio import _candidatos
    app = p.app
    pr = precio(p, f)

    def ir(cand):
        def g():
            from . import encuentros
            if app.partida is not p or not app.pila or app.pila[-1] is not m:
                return
            if cand is not None:
                if not CV.invitado(p, cand):
                    app.son("error")
                    return app.decir(AJ.frase("frases_comp_no", n=cand["nombre"]), True)
                if cand["tipo"] == "pareja" and encuentros.rechaza_por_planton(p, cand["nombre"], p.relacion(cand["pid"])):
                    return
                if cand["tipo"] == "amigo":
                    if encuentros.rechaza_por_planton(p, cand["nombre"], cand["ficha"]):
                        return
                    if random.random() * 100 >= AJ("viene_pct"):
                        app.son("error")
                        return app.decir(AJ.frase("frases_comp_no", n=cand["nombre"]), True)
            n = 1 + (1 if cand is not None else 0)
            if pr and not p.pagar(pr * n):
                return
            app.cerrar(m)
            if cerrar:
                cerrar()
            p.j.stats["entradas_espectaculo"] = p.j.stats.get("entradas_espectaculo", 0) + n
            espera = minuto - (p.dia * 1440 + p.reloj)
            if espera > 0:
                p.son("pasan_horas", cat="interfaz")
                p.pasar_horas(espera / 60.0)
            invitados = [cand] if cand is not None and CV.invitado(p, cand) else []
            if invitados and cand["tipo"] != "acompanante":
                p.decir(AJ.frase("frases_comp_viene", n=cand["nombre"]))
            funcion(p, l, f, invitados)
        return g
    ops = [Opcion(tr("Ir sol[o|a]: una entrada, {e}").format(e=euros_txt(pr)) if pr else tr("Ir sol[o|a]"), ir(None), callado=True,
                  ayuda=tr("Una butaca. Si falta un rato, esperas sentad[o|a] en la sala."))]
    for cand in _candidatos(p):
        texto = {"pareja": tr("Con tu pareja, {n}: dos entradas, {e}"), "acompanante": tr("Con {n}, que va contigo: dos entradas, {e}"),
                 "amigo": tr("Llamar a {n} para que venga: dos entradas, {e}")}[cand["tipo"]]
        ops.append(Opcion(texto.format(n=cand["nombre"], e=euros_txt(pr * 2)), ir(cand), callado=True,
                          ayuda=tr("Ir juntos os acerca, y lo vivís a tu lado: lo que os susurráis, el intermedio y la salida. Un amigo puede estar ocupado; tu pareja viene si no está dolida contigo.")))
    m = Menu(app, tr("Taquilla: {funcion}. ¿Con quién vas?").format(funcion=funcion_txt(f)), ops)
    app.abrir(m)
    return m


# ====================================================================== el plan de Vida social
def plan_disponible(p, act):
    return not es_plan(act) or (activo(p) and bool(lugares(tipo_plan(act))))


def huecos_plan(p, pers, act):
    """Las horas a las que se puede quedar para este plan: antes de una función de la cartelera, en la puerta."""
    from .encuentros import _trabaja, ahora
    from .iglesias import hora_dicha
    t = ahora(p)
    out = []
    for m, f in sesiones(p, tipo=tipo_plan(act)):
        cita = m - AJ.entero("cita_antes")
        if cita <= t + 15 or _trabaja(p, pers, cita):
            continue
        s = next((x for x in SALAS if x["id"] == f["sala"]), None)
        cuando = cuando_txt(p, m)
        out.append((tr("{cuando}, {funcion} en {sala}: quedáis a las {hora} en la puerta").format(
            cuando=cuando[:1].upper() + cuando[1:], funcion=f["titulo"], sala=nombre_sala(p, s) if s else "", hora=hora_dicha(cita % 1440)), cita))
        if len(out) >= 8:
            break
    return out


def precio_plan(p, act):
    if getattr(p, "en_servidor", False):
        return 0
    lista = sesiones(p, tipo=tipo_plan(act))
    return int(lista[0][1]["precio"]) * 2 if lista else int(act.get("precio", 0) or 0)


def cita(p, pers, act, lugar=None, al_confirmar=None):
    """Al llegar a la sala con la cita en curso: te espera en la puerta y, al entrar, la función se vive juntos y cuenta
    como una cita. False si no es una sala o la opción está apagada; si hoy no hay función, lo dice y no pasa nada."""
    if not activo(p) or not es_plan(act):
        return False
    tipo = tipo_plan(act)
    if lugar is None or sala_de(lugar) is None:
        cand = [p.lug(x) for x in lugares(tipo) if p.lug(x) is not None]
        lugar = next((x for x in cand if x.mapa == p.mundo.id), cand[0] if cand else None)
    if lugar is None or sala_de(lugar) is None:
        return False
    app = p.app
    if not CV.social(p, pers["id"]):
        app.decir(tr("Esta persona ha fallecido."), True)
        return True
    s = sala_de(lugar)
    hoy = _hoy(p, s)
    if hoy is None or hoy[1]["tipo"] != tipo:
        prox = sesiones(p, tipo=tipo)
        app.son("error")
        app.decir(AJ.frase("frases_sin_funcion", cuando=cuando_txt(p, prox[0][0]) + ", " + funcion_txt(prox[0][1])) if prox else AJ.frase("frases_sin_cartelera"), True)
        return True
    minuto, f = hoy
    from .iglesias import hora_dicha
    pr = precio(p, f) * 2
    nombre = pers["nombre"]

    def entrar():
        if app.partida is not p or not app.pila or app.pila[-1] is not m:
            return
        if not CV.social(p, pers["id"]):
            app.decir(tr("Esta persona ha fallecido."), True)
            return
        if pr and not p.pagar(pr):
            return
        app.cerrar(m)
        if al_confirmar:
            al_confirmar()
        p.j.stats["entradas_espectaculo"] = p.j.stats.get("entradas_espectaculo", 0) + 2
        espera = minuto - (p.dia * 1440 + p.reloj)
        if espera > 0:
            p.son("pasan_horas", cat="interfaz")
            p.pasar_horas(espera / 60.0)
        if not CV.social(p, pers["id"]):
            return funcion(p, lugar, f, [])
        funcion(p, lugar, f, [{"tipo": "pareja", "nombre": nombre, "pid": pers["id"]}], cita=(pers, act))
    texto = tr("Entrar juntos: dos entradas, {e}").format(e=euros_txt(pr)) if pr else tr("Entrar juntos")
    ayuda = tr("Veis la función juntos: lo que os susurráis, el intermedio y la salida. Al acabar cuenta como una cita y os acerca. Si os vais antes, no cuenta.")
    m = Menu_(app, AJ.frase("frases_cita_puerta", n=nombre, sala=nombre_sala(p, s), funcion=f["titulo"], hora=hora_dicha(minuto % 1440)),
              [Opcion_(texto, entrar, callado=True, ayuda=ayuda), Opcion_(tr("Ahora no"), lambda: app.cerrar(m), ayuda=tr("Os vais sin entrar y sin gastar nada. Como Escape."))])
    app.abrir(m)
    return True


def Menu_(*a, **k):
    from .menus import Menu
    return Menu(*a, **k)


def Opcion_(*a, **k):
    from .menus import Opcion
    return Opcion(*a, **k)


class Espectaculos:
    """Mixin de Partida: el estado (vistas y lo de hoy) va en j.espectaculos."""

    def esp(self):
        d = getattr(self.j, "espectaculos", None)
        if not isinstance(d, dict):
            d = self.j.espectaculos = {}
        return d

    def es_sala_activa(self, l):
        return es_sala(self, l)
