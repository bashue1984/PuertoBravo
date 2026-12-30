"""Los juegos de las cuatro comarcas de Aurora. Solo una jugada válida hace avanzar el turno."""
from .i18n import tr


MODALIDADES = ("remo", "concha", "raices", "soles", "eco", "nacar", "riego", "sombras")


def _canal(pos, palada, corriente):
    return max(1, min(3, pos + palada + corriente))


def _boya(e, azar):
    e["corriente"] = azar.randint(-1, 1)
    canales = {_canal(e["pos"], d, e["corriente"]) for d in (-1, 0, 1)}
    e["campana"] = azar.choice(sorted(canales))


def _blanco(e, azar):
    e["lanzamiento"] = 0
    e["marea"] = azar.choice((-1, 1))
    e["blanco"] = azar.randint(3, 7) + e["marea"]


def _regar(flores, i):
    for j in range(max(0, i - 1), min(len(flores), i + 2)):
        flores[j] = not flores[j]


def _voces(e, azar):
    e["voces"] = [azar.randrange(3) for _ in range(e["serie"] + 2)]
    e["devueltas"] = 0


def iniciar(f, azar):
    m = f["modalidad"]
    e = dict(puntos=0, turno=1, fin=None)
    if m == "remo":
        e["pos"] = 2
        _boya(e, azar)
    elif m == "concha":
        _blanco(e, azar)
    elif m == "raices":
        # Entre las dos raíces más fértiles hay espacio para recuperar el impulso.
        a, b = azar.choice([(i, j) for i in range(4) for j in range(i + 2, 6)])
        semillas = [1, 1, 2, 2]
        azar.shuffle(semillas)
        semillas.insert(a, 3)
        semillas.insert(b, 3)
        e.update(cargas=3, semillas=semillas)
    elif m == "soles":
        puertas = [1, 2, 3]
        azar.shuffle(puertas)
        e.update(sol=[p for p in puertas for _ in range(2)], defensa=puertas[-1], curva=True)
    elif m == "eco":
        e["serie"] = 1
        _voces(e, azar)
    elif m == "nacar":
        fila = [1, 2, 3, 4]
        azar.shuffle(fila)
        if fila == sorted(fila):
            fila.reverse()
        inversiones = sum(n > v for i, n in enumerate(fila) for v in fila[i + 1:])
        e.update(fila=fila, quedan=inversiones + 1)
    elif m == "riego":
        flores = [True] * 4
        for i in azar.sample(range(4), azar.randint(2, 4)):
            _regar(flores, i)
        e.update(flores=flores, quedan=4)
    elif m == "sombras":
        a, b = azar.randint(2, 5), azar.randint(2, 5)
        if a % 2 == b % 2 == 0:
            a += 1
        e.update(lunas=[a, b])
    else:
        raise ValueError(m)
    return e


def _lista(t):
    return ", ".join(map(str, t))


def _eco(e):
    tonos = (tr("voz grave"), tr("voz media"), tr("voz aguda"))
    return _lista(tonos[i] for i in e["voces"])


def situacion(f, estado):
    e = estado
    m = f["modalidad"]
    if e["fin"]:
        return e["relato"]
    if m == "remo":
        corriente = (tr("hacia la izquierda"), tr("en calma"), tr("hacia la derecha"))[e["corriente"] + 1]
        return tr("Palada {t} de cinco. Canal {p}. Corriente {c}. Campana en el {b}. Aciertos, {n}.").format(
            t=e["turno"], p=e["pos"], c=corriente, b=e["campana"], n=e["puntos"])
    if m == "concha":
        marea = tr("suma uno") if e["marea"] > 0 else tr("resta uno")
        return tr("Manga {t} de tres. Blanco en {b}. La marea {m}. Fuerza acumulada, {n}. Puntos, {p}.").format(
            t=e["turno"], b=e["blanco"], m=marea, n=e["lanzamiento"], p=e["puntos"])
    if m == "raices":
        return tr("Plataforma {t} de seis. Impulsos, {c}. Semillas, {n} de diez. Cosechas altas desde aquí, {s}.").format(
            t=e["turno"], c=e["cargas"], n=e["puntos"], s=_lista(e["semillas"]))
    if m == "soles":
        texto = tr("Tiro {t} de seis. Puntos, {n} de diez. Defensa en {d}. Puertas iluminadas desde ahora, {s}.").format(
            t=e["turno"], n=e["puntos"], d=e["defensa"], s=_lista(e["sol"]))
        return texto + " " + (tr("Tiro curvo disponible.") if e["curva"] else tr("Tiro curvo gastado."))
    if m == "eco":
        return tr("Serie {s} de tres. Ganadas, {n}. Devuelve la voz {i} desde el final. Voces, {v}.").format(
            s=e["serie"], n=e["puntos"], i=e["devueltas"] + 1, v=_eco(e))
    if m == "nacar":
        return tr("Perlas de izquierda a derecha, {s}. Movimientos disponibles, {n}.").format(
            s=_lista(e["fila"]), n=e["quedan"])
    if m == "riego":
        cerradas = _lista(i for i, abierta in enumerate(e["flores"], 1) if not abierta)
        return tr("Flores cerradas, {s}. Riegos disponibles, {n}.").format(s=cerradas, n=e["quedan"])
    return tr("Sombras de la primera luna, {a}. De la segunda, {b}.").format(a=e["lunas"][0], b=e["lunas"][1])


def _retiradas(lunas):
    candidatos = (("primera", (1, 0)), ("segunda", (0, 1)), ("ambas", (1, 1)))
    return {k: [lunas[0] - a, lunas[1] - b] for k, (a, b) in candidatos if lunas[0] >= a and lunas[1] >= b}


def acciones(f, estado):
    e = estado
    if e["fin"]:
        return []
    m = f["modalidad"]
    if m == "remo":
        remos = (tr("Palada a la izquierda. Canal final, {n}"),
                 tr("Palada recta. Canal final, {n}"),
                 tr("Palada a la derecha. Canal final, {n}"))
        return [(str(d), remos[d + 1].format(n=_canal(e["pos"], d, e["corriente"]))) for d in (-1, 0, 1)]
    if m == "concha":
        texto = tr("Segundo impulso, fuerza {n}") if e["lanzamiento"] else tr("Lanzar con fuerza {n}")
        return [(str(n), texto.format(n=n)) for n in range(1, 5)]
    if m == "raices":
        ops = [("baja", tr("Raíz baja. Una semilla y recarga"))]
        if e["cargas"] >= 2:
            ops.append(("alta", tr("Raíz alta. Semillas, {n}. Gasta dos impulsos").format(n=e["semillas"][0])))
        return ops
    if m == "soles":
        ops = [(str(n), tr("Tiro directo a la puerta {n}").format(n=n)) for n in (1, 2, 3)]
        if e["curva"]:
            ops.append(("curva", tr("Curvar el balón hacia la puerta defendida, {n}").format(n=e["defensa"])))
        return ops
    if m == "eco":
        return [("0", tr("Devolver la voz grave")), ("1", tr("Devolver la voz media")),
                ("2", tr("Devolver la voz aguda"))]
    if m == "nacar":
        return [(str(i), tr("Intercambiar las perlas {a} y {b}").format(a=a, b=b))
                for i, (a, b) in enumerate(zip(e["fila"], e["fila"][1:]))]
    if m == "riego":
        return [(str(i), tr("Regar la flor {n}").format(n=i + 1)) for i in range(4)]
    nombres = {"primera": tr("Quitar de la primera luna"),
               "segunda": tr("Quitar de la segunda luna"), "ambas": tr("Quitar de ambas lunas")}
    return [(k, nombres[k]) for k in _retiradas(e["lunas"])]


def _puntos(e, meta, rondas):
    if e["turno"] < rondas:
        return None
    return "victoria" if e["puntos"] >= meta else "derrota"


def _deporte(m, e, clave, azar):
    if m == "remo":
        e["pos"] = _canal(e["pos"], int(clave), e["corriente"])
        acierto = e["pos"] == e["campana"]
        e["puntos"] += int(acierto)
        texto = tr("¡Suena la campana!") if acierto else tr("Pasas de largo.")
        fin = _puntos(e, 4, 5)
        if not fin:
            _boya(e, azar)
    elif m == "concha":
        if not e["lanzamiento"]:
            e["lanzamiento"] = int(clave)
            return tr("La concha se desliza. Elige la fuerza del segundo impulso."), None
        casilla = e["lanzamiento"] + int(clave) + e["marea"]
        suma = max(0, 2 - abs(casilla - e["blanco"]))
        texto = tr("La concha se para en {c}. Puntos de la manga, {n}.").format(c=casilla, n=suma)
        e["puntos"] += suma
        fin = _puntos(e, 5, 3)
        if not fin:
            _blanco(e, azar)
    elif m == "raices":
        semillas = e["semillas"].pop(0)
        if clave == "alta":
            e["cargas"] -= 2
        else:
            e["cargas"] = min(3, e["cargas"] + 1)
            semillas = 1
        e["puntos"] += semillas
        texto = tr("Aterrizas. Semillas recogidas, {n}.").format(n=semillas)
        fin = _puntos(e, 10, 6)
    else:
        curva = clave == "curva"
        puerta = e["defensa"] if curva else int(clave)
        sol = e["sol"].pop(0)
        if curva:
            e["curva"] = False
        if e["defensa"] == puerta and not curva:
            texto = tr("La defensa para el balón.")
        else:
            e["puntos"] += 2 if puerta == sol else 1
            texto = tr("¡Gol solar! Dos puntos.") if puerta == sol else tr("¡Gol! Un punto.")
        e["defensa"] = puerta
        fin = _puntos(e, 10, 6)
    e["turno"] += 1
    return texto + " " + tr("Puntuación acumulada, {n}.").format(n=e["puntos"]), fin


def _ingenio(m, e, clave, azar):
    if m == "eco":
        acierto = int(clave) == e["voces"][-1 - e["devueltas"]]
        e["devueltas"] += 1
        if acierto and e["devueltas"] < len(e["voces"]):
            return tr("El eco responde. Sigue en orden inverso."), None
        e["puntos"] += int(acierto)
        texto = tr("Serie completa.") if acierto else tr("Esa voz rompe el eco.")
        texto += " " + tr("Series ganadas, {n}.").format(n=e["puntos"])
        if e["serie"] == 3:
            return texto, "victoria" if e["puntos"] >= 2 else "derrota"
        e["serie"] += 1
        _voces(e, azar)
        return texto, None
    if m == "sombras":
        lunas = _retiradas(e["lunas"])[clave]
        if not any(lunas):
            e["lunas"] = lunas
            return tr("Te llevas la última sombra del puerto."), "victoria"
        opciones = _retiradas(lunas)
        # Con dos cantidades pares siempre se puede devolver la jugada del rival.
        mejor = next((k for k, v in opciones.items() if not any(n % 2 for n in v)), None)
        jugada = mejor or azar.choice(list(opciones))
        e["lunas"] = opciones[jugada]
        texto = {"primera": tr("El farero quita una de la primera luna."),
                 "segunda": tr("El farero quita una de la segunda luna."),
                 "ambas": tr("El farero quita una de cada luna.")}[jugada]
        return texto, "derrota" if not any(e["lunas"]) else None
    i = int(clave)
    e["quedan"] -= 1
    if m == "nacar":
        fila = e["fila"]
        fila[i], fila[i + 1] = fila[i + 1], fila[i]
        if fila == sorted(fila):
            return tr("Las cuatro perlas forman la escalera."), "victoria"
    else:
        _regar(e["flores"], i)
        if all(e["flores"]):
            return tr("Las cuatro flores se abren a la vez."), "victoria"
    return situacion({"modalidad": m}, e), None if e["quedan"] else "derrota"


def jugar(f, estado, clave, azar):
    if not isinstance(clave, str) or clave not in dict(acciones(f, estado)):
        return "", None
    m = f["modalidad"]
    funcion = _deporte if m in ("remo", "concha", "raices", "soles") else _ingenio
    texto, fin = funcion(m, estado, clave, azar)
    if fin:
        estado.update(fin=fin, relato=texto)
    return texto, fin
