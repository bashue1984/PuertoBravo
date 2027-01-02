"""Contratos del tablón con más variedad (1.7.1).

El tablón de las tabernas ya no ofrece siempre lo mismo. Cada día, y cada vez que cumples uno, cuelga tres encargos
distintos, y eliges: el objetivo de siempre con sus guardaespaldas, uno con escolta que llega en vehículo, uno que huye
en coche, uno metido en un local, uno al que hay que seguir antes hasta su guarida, uno al que solo hay que asustar,
algo que recuperar, o alguien a quien proteger y poner a salvo.

Los tipos de contrato están en los datos (vida.json, contratos) y el editor los edita: un mod puede cambiar los que
hay o añadir otros con cualquiera de las situaciones que el juego sabe montar. Desde la 1.7.4, un tipo puede decir en
qué tablones cuelga (tablones: identificadores de lugar o tipos de lugar); sin decirlo, cuelga en todos.
"""
from .i18n import tr
import random

from . import gente as G, venta_lugares
from .menus import Menu, Opcion

SITUACIONES = ("eliminar", "escolta_vehiculo", "huye", "local", "seguir", "intimidar", "recuperar", "proteger", "distraer")

CONTRATOS = [
    {"id": "clasico", "nombre": tr("Quitar de en medio"), "situacion": "eliminar", "peso": 3, "paga": 600, "paga_escolta": 380, "objetivo": "objetivo_contrato", "escolta": "guardaespaldas",
     "resumen": tr("{quien} anda por {lugar} con {n} guardaespaldas. Alguien paga por que no vuelva a casa.")},
    {"id": "motorizada", "nombre": tr("Objetivo con escolta motorizada"), "situacion": "escolta_vehiculo", "peso": 2, "desde": 2, "paga": 800, "paga_escolta": 420,
     "objetivo": "objetivo_contrato", "escolta": "guardaespaldas", "refuerzo": "escolta_motorizada",
     "resumen": tr("{quien} está en {lugar}. Lleva {n} de escolta, y parte ronda la zona en un vehículo: llegarán cuando empiece el jaleo.")},
    {"id": "fuga", "nombre": tr("Objetivo a la fuga"), "situacion": "huye", "peso": 2, "desde": 1, "paga": 900, "paga_escolta": 150, "salud_vehiculo": 130,
     "modelos": ["sedan", "deportivo", "todoterreno", "utilitario"],
     "resumen": tr("{quien} se ha enterado de que le buscan y sale de {lugar} en un {modelo}. Hay que alcanzarle y dejarle sin vehículo: ve con algo que corra.")},
    {"id": "madriguera", "nombre": tr("En su madriguera"), "situacion": "local", "peso": 2, "paga": 700, "paga_escolta": 380, "objetivo": "objetivo_contrato", "escolta": "maton",
     "locales": ["bar", "taberna", "comida", "gimnasio", "casino", "hotel", "club"],
     "resumen": tr("{quien} no sale de {lugar}, y dentro tiene a {n} de los suyos. Hay que entrar a buscarle.")},
    {"id": "sombra", "nombre": tr("Tras el recadero"), "situacion": "seguir", "peso": 2, "desde": 2, "paga": 950, "paga_escolta": 300, "objetivo": "objetivo_contrato", "escolta": "guardaespaldas",
     "resumen": tr("Nadie sabe dónde se esconde {quien}. Su recadero sale de {lugar}: síguele a pie sin que te vea y te llevará hasta él.")},
    {"id": "aviso", "nombre": tr("Un aviso"), "situacion": "intimidar", "peso": 2, "paga": 550, "paga_escolta": 250, "objetivo": "maton", "escolta": "maton",
     "resumen": tr("{quien} debe dinero a quien no debe. Está en {lugar} con {n} más. A él no hay que matarle: dale un escarmiento hasta que se rinda. Mejor con los puños o un arma de mano.")},
    {"id": "recobro", "nombre": tr("Recuperar lo robado"), "situacion": "recuperar", "peso": 2, "desde": 1, "paga": 750, "paga_escolta": 350, "objetivo": "atracador", "escolta": "maton",
     "objetos": [tr("un maletín con documentos"), tr("una bolsa con joyas"), tr("una caja con relojes"), tr("un sobre con fotografías"), tr("un disco duro")],
     "resumen": tr("{quien} se llevó {objeto} que no era suyo. Lo guarda en {lugar}, con {n} hombres. Quítaselo y tráelo.")},
    {"id": "custodia", "nombre": tr("Proteger a un testigo"), "situacion": "proteger", "peso": 2, "desde": 3, "paga": 1000, "paga_escolta": 300, "escolta": "pandillero", "refuerzo": "pandillero_motorizado",
     "personas": [tr("la testigo"), tr("el contable"), tr("el periodista"), tr("la abogada"), tr("el chivato")],
     "resumen": tr("Van a por {persona}, que te espera en {lugar}. Llegan {n} en un vehículo: acaba con ellos y llévale a pie o en coche hasta {destino}.")},
    {"id": "senuelo", "nombre": tr("Hacer de señuelo"), "situacion": "distraer", "peso": 2, "desde": 2, "paga": 950, "paga_escolta": 250, "nivel": 3, "segundos": 45, "radio": 85,
     "personas": [tr("el socio"), tr("la contable"), tr("el correo"), tr("la conductora"), tr("el contacto")],
     "resumen": tr("La policía ha dado con {lugar} y quiere detener a {persona}. Ve allí, llévate a las patrullas lejos de la puerta hasta que escape y despístalas.")},
]


def tipos(p):
    lista = [c for c in p.datos.get("contratos", []) if isinstance(c, dict) and c.get("situacion") in SITUACIONES]
    return lista or CONTRATOS


def en_tablon(c, l):
    """Si ese tipo de contrato cuelga del tablón de ese sitio: los que no dicen nada, en todos; los que dicen sus
    tablones, solo en esos, por identificador del lugar o por su tipo."""
    t = c.get("tablones")
    if not isinstance(t, list) or not any(str(x).strip() for x in t):
        return True
    t = {str(x).strip() for x in t}
    return l.id in t or l.tipo in t


def _lista(c, clave, serie):
    v = c.get(clave)
    return [str(x) for x in v if str(x).strip()] if isinstance(v, list) and any(str(x).strip() for x in v) else list(serie)


class Contratos:
    """Mixin de Partida."""

    def ofertas_contrato(self, l, n=3):
        """Los encargos que cuelgan hoy del tablón de ese sitio. Son los mismos todo el día, hasta que cumplas uno."""
        j = self.j
        hechos = j.stats.get("contratos", 0)
        rng = random.Random(f"contratos:{j.semilla}:{self.dia}:{l.id}:{hechos}")
        aqui = [c for c in tipos(self) if en_tablon(c, l)] or tipos(self)
        disponibles = [c for c in aqui if hechos >= int(c.get("desde", 0) or 0)]
        if not disponibles:
            disponibles = aqui[:1]
        elegidos = []
        bolsa = list(disponibles)
        while bolsa and len(elegidos) < n:
            c = rng.choices(bolsa, weights=[max(0.01, float(x.get("peso", 1) or 1)) for x in bolsa])[0]
            bolsa.remove(c)
            o = self._oferta(c, l, rng)
            if o:
                elegidos.append(o)
        return elegidos

    def _oferta(self, c, l, rng):
        """Un encargo concreto de un tipo: quién, dónde, con cuántos y lo que paga."""
        hechos = self.j.stats.get("contratos", 0)
        n = min(5, 1 + hechos // 2)
        sit = c["situacion"]
        lugares = [x for x in self.mundo.lugares.values() if x.tipo not in ("salida", "muelle", "embarcadero") and "xy" not in x.d and x is not l
                   and not venta_lugares.lo_tuyo(self, x)]      # a nadie se le busca en tu casa ni en tus negocios
        if sit == "local":
            de_tipo = [x for x in lugares if x.tipo in _lista(c, "locales", ["bar", "taberna", "comida"])]
            lugares = de_tipo or lugares
        fijo = self.mundo.lugares.get(str(c.get("lugar") or "").strip())
        if fijo is not None and (sit == "distraer" or not venta_lugares.lo_tuyo(self, fijo)):      # de un local tuyo sí se saca a alguien
            dest = fijo
        else:
            cerca = [x for x in lugares if 150 <= self._dist(x) <= 900] or lugares
            if not cerca:
                return None
            dest = rng.choice(cerca)
        o = {"tipo": c, "quien": rng.choice(G.lista("apodos")), "lugar": dest, "n": n,
             "paga": int(c.get("paga", 600)) + int(c.get("paga_escolta", 380)) * n}
        if sit == "huye":
            modelos = [m for m in _lista(c, "modelos", ["sedan"]) if m in self.modelos] or ["sedan"]
            o["modelo"] = rng.choice(modelos)
        if sit == "recuperar":
            o["objeto"] = rng.choice(_lista(c, "objetos", [tr("un maletín")]))
        if sit == "distraer":
            o["persona"] = rng.choice(_lista(c, "personas", [tr("el contacto")]))
        if sit in ("proteger", "seguir"):
            otros = [x for x in lugares if x is not dest and 120 <= ((x.x - dest.x) ** 2 + (x.y - dest.y) ** 2) ** 0.5 <= 450] or [x for x in lugares if x is not dest]
            if not otros:
                return None
            o["destino"] = rng.choice(otros)
            o["persona"] = rng.choice(_lista(c, "personas", [tr("la testigo")])) if sit == "proteger" else tr("el recadero de ") + o["quien"]
        o["resumen"] = self._contrato_txt(c.get("resumen") or tr("{quien}, en {lugar}."), o)
        return o

    def _contrato_txt(self, texto, o):
        cambios = {"quien": o["quien"], "lugar": o["lugar"].nombre, "n": o["n"], "paga": o["paga"], "objeto": o.get("objeto", "algo"), "persona": o.get("persona", "alguien"),
                   "destino": o["destino"].nombre if o.get("destino") else "", "modelo": self.modelos[o["modelo"]]["nombre"] if o.get("modelo") else ""}
        for k, v in cambios.items():
            texto = texto.replace("{" + k + "}", str(v))
        return texto[:1].upper() + texto[1:]

    def empezar_contrato_de(self, l, o):
        """Empieza un encargo del tablón. Cada situación se monta con los pasos de misión que ya sabe jugar el juego."""
        c, sit, quien, dest, n = o["tipo"], o["tipo"]["situacion"], o["quien"], o["lugar"], o["n"]
        clase_obj = c.get("objetivo") or "objetivo_contrato"
        clase_esc = c.get("escolta") or "guardaespaldas"
        armas = ["pistola", "pistola", "subfusil", "escopeta", "navaja"]

        def objetivo(**extra):
            return dict(G.grupo(clase_obj, arma="pistola", salud=95), tipo=tr('Objetivo, {quien}').format(quien=(quien)), **extra)

        def escolta(cuantos, nombre=tr("Guardaespaldas")):
            return [G.grupo(clase_esc, tipo=nombre, arma=random.choice(armas), salud=70) for _ in range(max(0, cuantos))]

        def en_vehiculo(cuantos):
            """Parte de la escolta, en el vehículo del tipo de refuerzo, si lo hay y aquí puede venir."""
            t = G.tipo_enemigo(c.get("refuerzo"))
            if not t or t.get("vehiculo") not in self.modelos or cuantos <= 0:
                return []
            return [{"n": cuantos, "clase": c["refuerzo"]}]
        cobrar = {"tipo": "ir", "lugar": l.id, "texto": tr('Hecho. Vuelve a {nombre} a cobrar.').format(nombre=(l.nombre))}
        if sit == "eliminar":
            pasos = [{"tipo": "eliminar", "lugar": dest.id, "texto": tr('El objetivo, {quien}, está en {nombre} con {n} guardaespaldas. Ve allí y cumple el contrato.').format(quien=(quien), nombre=(dest.nombre), n=(n)),
                      "enemigos": [objetivo()] + escolta(n)}]
        elif sit == "escolta_vehiculo":
            coche = en_vehiculo(max(1, min(n, 3)))
            llegan = sum(g["n"] for g in coche)
            pasos = [{"tipo": "eliminar", "lugar": dest.id,
                      "texto": tr('El objetivo, {quien}, está en {nombre} con {n} de escolta.').format(quien=(quien), nombre=(dest.nombre), n=(n)) + (tr(' {llegan} de ellos rondan la zona en un vehículo y llegarán en cuanto empiece.').format(llegan=(llegan)) if llegan else ""),
                      "enemigos": [objetivo()] + escolta(n - llegan) + coche}]
        elif sit == "huye":
            mo = self.modelos[o["modelo"]]
            pasos = [{"tipo": "perseguir", "lugar": dest.id, "modelo": mo["id"], "nombre": tr('{nombre} de {quien}').format(nombre=(mo['nombre']), quien=(quien)), "salud": int(c.get("salud_vehiculo", 130)),
                      "texto": tr('{quien} huye en un {nombre} desde {nombre2}. Alcánzale con un vehículo y destrózaselo: embístele, o fíjalo con la Q y dispara con Control.').format(quien=(quien), nombre=(mo['nombre']), nombre2=(dest.nombre))}]
        elif sit == "local":
            pasos = [{"tipo": "ir", "lugar": dest.id, "radio": 9, "texto": tr('{quien} está dentro de {nombre}, con {n} de los suyos. Llega hasta la puerta, a pie.').format(quien=(quien), nombre=(dest.nombre), n=(n))},
                     {"tipo": "eliminar", "lugar": dest.id, "ya": True, "texto": tr('Empujas la puerta de {nombre} y se acaba la música. {quien} te ha reconocido.').format(nombre=(dest.nombre), quien=(quien)),
                      "enemigos": [objetivo()] + escolta(n, tr("Hombre de ") + quien)}]
        elif sit == "seguir":
            guarida = o["destino"]
            pasos = [{"tipo": "seguir", "lugar": dest.id, "destino": guarida.id, "persona": o["persona"],
                      "texto": tr('El recadero de {quien} sale de {nombre}. Ve allí y síguele a pie, de oído, sin pegarte a él y sin perderle: te llevará a la guarida.').format(quien=(quien), nombre=(dest.nombre))},
                     {"tipo": "eliminar", "lugar": guarida.id, "ya": True, "texto": tr('El recadero entra en {nombre}: ahí se esconde {quien}, con {n} guardaespaldas. Ahora, a por él.').format(nombre=(guarida.nombre), quien=(quien), n=(n)),
                      "enemigos": [objetivo()] + escolta(n)}]
        elif sit == "intimidar":
            pasos = [{"tipo": "eliminar", "lugar": dest.id,
                      "texto": tr('{quien} está en {nombre} con {n} más. A él no le mates: pégale hasta que se rinda. A los demás, como veas.').format(quien=(quien), nombre=(dest.nombre), n=(n)),
                      "enemigos": [dict(G.grupo(clase_obj, arma="bate", salud=120), tipo=tr('Moroso, {quien}').format(quien=(quien)), intimidar=True, salud=120, arma="bate")] + escolta(n, tr("Amigo de ") + quien)}]
        elif sit == "recuperar":
            pasos = [{"tipo": "eliminar", "lugar": dest.id, "texto": tr('{quien} guarda {objeto} en {nombre}, con {n} hombres. Acaba con ellos.').format(quien=(quien), objeto=(o['objeto']), nombre=(dest.nombre), n=(n)),
                      "enemigos": [dict(G.grupo(clase_obj, arma="pistola", salud=85), tipo=tr("Ladrón, {quien}").format(quien=quien))] + escolta(n, tr("Hombre de ") + quien)},
                     {"tipo": "recoger", "lugar": dest.id, "objeto": o["objeto"][:1].upper() + o["objeto"][1:], "texto": tr('Ya no lo guarda nadie. Busca {objeto} y cógelo.').format(objeto=(o['objeto']))}]
            cobrar = {"tipo": "ir", "lugar": l.id, "texto": tr('Lo tienes. Llévalo a {nombre} y cobra.').format(nombre=(l.nombre))}
        elif sit == "distraer":
            persona = o["persona"]
            nivel = max(1, min(5, int(c.get("nivel") or min(4, 2 + (n + 1) // 2))))
            segundos = min(120, max(15, int(c.get("segundos") or 45) + max(0, n - 1) * 5))
            radio = max(30, int(c.get("radio") or 85))
            texto = (tr("¡La policía ha encontrado {nombre} y viene a detener a {persona}! Aléjate a más de {radio} metros para llevarte a las patrullas detrás y aguanta {segundos} segundos mientras escapa.").format(
                     nombre=dest.nombre, persona=persona, radio=radio, segundos=segundos) if dest is l else
                     tr("La policía rodea a {persona} en {nombre}. Ve allí, aléjate a más de {radio} metros con las patrullas detrás y aguanta {segundos} segundos hasta que escape.").format(
                     persona=persona, nombre=dest.nombre, radio=radio, segundos=segundos))
            pasos = [{"tipo": "distraer", "lugar": dest.id, "persona": persona, "nivel": nivel, "segundos": segundos, "radio": radio,
                      "texto": texto, "resultado": tr("¡{capitalize} ya ha puesto tierra de por medio! Ahora despista a la policía.").format(capitalize=persona.capitalize())}]
            cobrar = {"tipo": "ir", "lugar": l.id, "texto": tr("La calle está limpia. Vuelve a {nombre} a cobrar.").format(nombre=l.nombre)}
        else:                                                    # proteger
            refugio = o["destino"]
            atacan = en_vehiculo(max(1, min(n + 1, 4))) or escolta(n + 1, tr("Sicario"))
            pasos = [{"tipo": "ir", "lugar": dest.id, "texto": tr('{capitalize} te espera en {nombre}. Llega antes que quienes van a por {v}.').format(capitalize=(o['persona'].capitalize()), nombre=(dest.nombre), v=(o['persona'].split()[0]))},
                     {"tipo": "eliminar", "lugar": dest.id, "ya": True, "texto": tr('Ya están aquí: vienen a por {persona}. Que no pasen.').format(persona=(o['persona'])), "enemigos": atacan},
                     {"tipo": "escoltar", "lugar": dest.id, "destino": refugio.id, "persona": o["persona"],
                      "texto": tr('Despejado. Acércate a {persona}, que sigue en {nombre}, y llévale hasta {nombre2}: te sigue a pie y sube al vehículo que cojas.').format(persona=(o['persona']), nombre=(dest.nombre), nombre2=(refugio.nombre))}]
        nombre_c = c.get("nombre", tr("Contrato"))
        sujeto = o["persona"] if sit == "distraer" else quien
        titulo = nombre_c if sujeto.lower() in nombre_c.lower() else f"{nombre_c}: {sujeto}"
        self._empezar_repetible({"id": "contrato", "titulo": titulo, "lugar": l.id, "contador": "contratos", "clase_contrato": c.get("id"),
                                 "pasos": pasos + [cobrar], "recompensa": {"dinero": int(o["paga"])}})
        return True


def opciones_redada(p, l):
    """Si hoy toca una redada policial contra este local (como El Purgatorio), ofrece hacer de señuelo nada más entrar."""
    modo = p.cfg["redadas_agencia"]
    if modo == "nunca" or p.cfg["sin_policia"] or p.mision or p.trabajo or p.guerra or p.de_servicio():
        return []
    locales = [c for c in tipos(p) if c.get("situacion") == "distraer" and c.get("lugar") == l.id and en_tablon(c, l)]
    if not locales:
        return []
    hechas = p.mcj().setdefault("redadas_dia", {})
    if hechas.get(l.id) == p.dia:
        return []
    conocido = p.j.stats.get("contratos", 0) >= 1 or any(m.get("lugar") == l.id and m.get("id") in p.completadas for m in p.datos.get("misiones", []))
    if not conocido and modo != "frecuentes":
        return []
    rng = random.Random(f"redada:{p.j.semilla}:{p.dia}:{l.id}")
    if rng.random() >= (0.85 if modo == "frecuentes" else 0.35):
        return []
    o = p._oferta(rng.choice(locales), l, rng)
    if not o:
        return []

    def salir_de_senuelo():
        if p.mision or p.trabajo or p.guerra:
            p.app.son("error")
            return p.app.decir(tr("Termina antes lo que tienes entre manos."), True)
        if p.de_servicio():
            p.app.son("error")
            return p.app.decir(tr("Estás de servicio. Estos encargos no son para quien lleva placa."), True)
        hechas[l.id] = p.dia
        p.empezar_contrato_de(l, o)
    return [Opcion(tr("¡Redada policial! Distraer a la policía para que escape {persona}: {paga} euros").format(persona=o["persona"], paga=o["paga"]),
                   salir_de_senuelo,
                   ayuda=tr("La policía ha encontrado {lugar} y quiere detener a {persona}. Pulsa Intro para salir haciendo de señuelo, llevarte a las patrullas lejos de la puerta hasta que escape y despistarlas después.").format(
                       lugar=l.nombre, persona=o["persona"]))]


def opciones(lista_p, depende=None):
    """Opción en Opciones, Policía y ley, para las redadas sorpresa contra locales con tablón propio."""
    return [lista_p("redadas_agencia", tr("Redadas sorpresa de la policía en agencias clandestinas"),
                    {"normal": tr("a veces, cuando ya te conocen"), "frecuentes": tr("a menudo"), "nunca": tr("nunca: solo desde el tablón de encargos")},
                    tr("Cuándo puede presentarse la policía a la puerta de un local clandestino con encargos propios, como El Purgatorio, para detener a quien lo lleva. "
                       "Cuando ocurre, al entrar sale arriba del menú la urgencia para salir haciendo de señuelo y llevarte a las patrullas lejos hasta que escape. "
                       "Con nunca, no hay redadas sorpresa al entrar, aunque el encargo sigue saliendo en su tablón. Cámbialo con las flechas izquierda y derecha."),
                    depende=depende)]


def menu_contratos(p, l):
    """El tablón de encargos de una taberna: tres contratos para elegir."""
    app = p.app

    def aceptar(o):
        def f():
            if p.mision or p.trabajo or p.guerra:
                app.son("error")
                return app.decir(tr("Termina antes lo que tienes entre manos."), True)
            if p.de_servicio():
                app.son("error")
                return app.decir(tr("Estás de servicio. Estos encargos no son para quien lleva placa."), True)
            p.empezar_contrato_de(l, o)
        return f

    def ops():
        lista = [Opcion(tr('{get}, {paga} euros. {resumen}').format(get=(o['tipo'].get('nombre', tr('Contrato'))), paga=(o['paga']), resumen=(o['resumen'])), aceptar(o),
                        ayuda=tr("Intro acepta este encargo. Al cumplirlo se cobra aquí mismo, y el tablón cambia. Cada contrato cumplido hace los siguientes más difíciles y mejor pagados."))
                 for o in p.ofertas_contrato(l)]
        return (lista or [Opcion(tr("Hoy el tablón está vacío"), ayuda=tr("Cada día cuelgan encargos nuevos. Vuelve mañana."))]) + [Opcion(tr("Volver"), lambda: app.cerrar(m))]
    m = Menu(app, tr('Tablón de encargos de {nombre}. Llevas {get} contratos cumplidos').format(nombre=(l.nombre), get=(p.j.stats.get('contratos', 0))), ops,
             intro=tr("Hay varios encargos, cada uno de una manera. Elige uno con Intro"))
    app.abrir(m)
