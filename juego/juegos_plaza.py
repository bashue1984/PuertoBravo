"""Juegos de plaza. La voz describe la próxima jugada y la pista que permite decidir."""
from .i18n import tr


MODALIDADES = ("cuerda", "chogan", "tabillas", "aros", "cometa", "piedras", "palmas")


def iniciar(f, azar):
    e = dict(paso=0, puntos=0, reserva=3, fin=False)
    if f["modalidad"] == "palmas":
        e["secuencia"] = [azar.randrange(3) for _ in range(5)]
    _pista(e, azar)
    return e


def _pista(e, azar):
    e["senal"] = azar.randrange(3)
    e["viento"] = azar.randrange(-1, 2)
    e["fuerza"] = azar.randrange(1, 4)


def _ecos():
    return tr("Palmada"), tr("Pisada"), tr("Silbido")


def situacion(f, e):
    m = f["modalidad"]
    if m == "palmas":
        return tr("Repite la serie. {serie}. Vas por el sonido {n}. Aciertos, {p}.").format(
            serie=", ".join(_ecos()[i] for i in e["secuencia"]), n=e["paso"] + 1, p=e["puntos"])
    s = e["senal"]
    if m == "cuerda":
        pista = (tr("El otro equipo recupera fuerzas."), tr("Se afianzan."),
                 tr("Tiran con todo."))[s]
    elif m == "chogan":
        pista = (tr("El defensa se acerca a tu caballo."),
                 tr("Cubren a tu compañero."), tr("Los postes quedan libres."))[s]
    elif m == "cometa":
        pista = (tr("La cuerda cuelga floja."), tr("El viento se mantiene."),
                 tr("La cuerda está muy tensa."))[s]
    elif m == "piedras":
        pista = (tr("Agua en calma."), tr("Ondulaciones cortas."), tr("Olas altas."))[s]
    elif m == "tabillas":
        pista = tr("El blanco está en el carril {n}. La tabla desvía la ficha {v} carriles a la derecha.").format(
            n=s + 2, v=e["viento"] + 1)
    else:
        pista = tr("Estaca a {n} pasos. El viento suma {v} pasos al tiro.").format(
            n=e["fuerza"] + 1, v=e["viento"])
    texto = tr("Turno {n} de cinco. Puntos, {p}.").format(n=e["paso"] + 1, p=e["puntos"])
    if m in ("cuerda", "chogan", "cometa", "piedras"):
        texto += " " + tr("Energía, {n}.").format(n=e["reserva"])
    return texto + " " + pista


def acciones(f, e):
    if e["fin"]:
        return []
    m = f["modalidad"]
    if m == "tabillas":
        return [(str(i), tr("Lanzar por el carril {n}").format(n=i)) for i in range(5)]
    if m == "aros":
        return [(str(i), tr("Apuntar a {n} pasos").format(n=i)) for i in range(1, 6)]
    if m == "palmas":
        return [(str(i), t) for i, t in enumerate(_ecos())]
    titulos = {
        "chogan": (tr("Pasar la bola"), tr("Cabalgar por la banda"), tr("Rematar a caballo")),
        "cuerda": (tr("Tomar aliento"), tr("Clavar los talones"), tr("Tirar en equipo")),
        "cometa": (tr("Recoger hilo"), tr("Cruzar por encima"), tr("Soltar hilo")),
        "piedras": (tr("Lanzar a ras del agua"), tr("Lanzar de lado"), tr("Lanzar con fuerza")),
    }
    costes = (0, 1, 2) if m in ("cuerda", "piedras") else (0, 2, 1)
    return [(str(i), tr("{t}. Gasto, {n}").format(t=t, n=costes[i])) for i, t in enumerate(titulos[m])
            if e["reserva"] >= costes[i]]


def jugar(f, e, clave, azar):
    if clave not in dict(acciones(f, e)):
        return "", None
    m, s, i = f["modalidad"], e["senal"], int(clave)
    if m == "tabillas":
        puntos = int(i + e["viento"] + 1 == s + 2)
    elif m == "aros":
        puntos = int(i + e["viento"] == e["fuerza"] + 1)
    elif m == "palmas":
        puntos = int(i == e["secuencia"][e["paso"]])
    else:
        coste = ((0, 1, 2) if m in ("cuerda", "piedras") else (0, 2, 1))[i]
        e["reserva"] = e["reserva"] - coste if i else min(4, e["reserva"] + 2)
        if m == "cuerda":
            puntos = ((0, 1, -1), (0, 0, 1), (2, 1, 0))[i][s]
        elif m == "chogan":
            puntos = ((1, 0, 0), (0, 2, 1), (0, 0, 2))[i][s]
        elif m == "cometa":
            puntos = ((1, 0, -1), (0, 2, -1), (0, 0, 1))[i][s]
        else:
            puntos = max(0, 3 - 2 * abs(i - s))
    e["puntos"] += puntos
    e["paso"] += 1
    texto = tr("Jugada, {p}. Total, {n}.").format(p=puntos, n=e["puntos"])
    if e["paso"] < 5:
        _pista(e, azar)
        return texto, None
    e["fin"] = True
    meta = {"piedras": 10, "chogan": 5, "cuerda": 4, "cometa": 4}.get(m, 4)
    return texto, "victoria" if e["puntos"] >= meta else "derrota"
