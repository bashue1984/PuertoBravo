"""Desafíos breves con señales habladas. El reloj y el historial pertenecen al club."""
from .i18n import tr


_TIRO = ("cuju", "arco_naadam")
_BOTE = ("chinlone", "kemari")
_RED = ("sepak_takraw", "badminton", "tenis_mesa", "voleibol")
_RITMO = ("dragon", "remo", "patinaje")
_MARCA = ("disco", "jabalina", "longitud")
_DUELO = ("sumo", "ssireum", "kurash", "esgrima")
_PISTA = ("baloncesto", "rugby", "hockey_hierba", "hockey_hielo", "balonmano", "waterpolo")
_PUERTAS = ("esqui", "kayak")
_BOLAS = ("curling", "petanca")
_BATE = ("criquet", "beisbol")
MODALIDADES = (_TIRO + _BOTE + _RED + _RITMO + _MARCA + _DUELO + _PISTA + _PUERTAS + _BOLAS + _BATE
               + ("kabaddi", "goalball"))


def _senal(m, e, azar):
    e["senal"] = azar.randrange(3)
    e["desvio"] = azar.randint(-1, 1)
    if m in _RED:
        e["alta"] = azar.choice((True, False))
    if m == "esqui" or (m == "kayak" and abs(e["senal"] - e["calle"] - e["desvio"]) > 2):
        e["desvio"] = 0
    if m == "goalball" and e["turno"] % 2:
        if not 0 <= e["senal"] + e["desvio"] <= 2:
            e["desvio"] = 0


def iniciar(f, azar):
    m = f["modalidad"]
    e = dict(turno=0, puntos=0, rival=0, fin=None)
    if m == "kabaddi":
        e.update(aire=4, toques=0)
    elif m in _RITMO:
        e.update(fuerza=3)
    elif m in _BOTE:
        e.update(racha=0, rival=4 if m == "chinlone" else 3)
    elif m in _BATE:
        e.update(bases=[], bajas=0, rival=azar.randint(8, 13) if m == "criquet" else azar.randint(1, 3))
    elif m in _DUELO:
        e.update(racha=0)
    elif m in _BOLAS:
        e.update(propias=[], ajenas=[azar.randint(2, 12)])
    elif m in _PUERTAS:
        e.update(calle=1)
    _senal(m, e, azar)
    return e


def _lado(n):
    return (tr("izquierda"), tr("centro"), tr("derecha"))[n]


def _aviso(m, e):
    n = e["senal"]
    if m == "kabaddi":
        return tr("Incursión {r} de 3. Aire, {a}. Toques sin cobrar, {t}. Riesgo de captura, {p} por ciento.").format(
            r=e["turno"] + 1, a=e["aire"], t=e["toques"], p=_riesgo(e))
    if m in _TIRO + _PUERTAS + ("goalball",):
        desvio = (tr("sin desvío"), tr("uno a la derecha"), tr("uno a la izquierda"))[e["desvio"]]
        if m == "esqui":
            return tr("Tu calle, {a}. Puerta de esquí, {b}.").format(a=_lado(e["calle"]), b=_lado(n))
        if m in _PUERTAS:
            return tr("Tu calle, {a}. Puerta, {b}. Corriente, {d}.").format(
                a=_lado(e["calle"]), b=_lado(n), d=desvio)
        if m == "goalball":
            if e["turno"] % 2:
                return tr("Defiende. Cascabeles, {a}. Trayectoria, {d}.").format(a=_lado(n), d=desvio)
            return tr("Lanza. Hueco en la defensa, {a}.").format(a=_lado(n))
        if m == "cuju":
            return tr("Abertura, {a}. Desvío del balón, {d}.").format(a=_lado(n), d=desvio)
        return tr("Blanco, {a}. Desvío, {d}.").format(a=_lado(n), d=desvio)
    if m in _BOTE:
        return tr("Altura, {a}. Pases seguidos, {r}.").format(
            a=(tr("baja"), tr("media"), tr("alta"))[n], r=e["racha"])
    if m in _RED:
        return tr("Defensa, {a}. Altura, {h}.").format(
            a=_lado(n), h=tr("alta") if e["alta"] else tr("baja"))
    if m in _RITMO:
        ritmo = (tr("curva"), tr("salida de curva"), tr("recta")) if m == "patinaje" else (
            tr("lento"), tr("medio"), tr("rápido"))
        etiqueta = {
            "patinaje": tr("Tramo, {r}. Energía, {n} de 4."),
            "dragon": tr("Tambor, ritmo {r}. Energía, {n} de 4."),
            "remo": tr("Ritmo de la tripulación, {r}. Energía, {n} de 4."),
        }
        return etiqueta[m].format(r=ritmo[n], n=e["fuerza"])
    if m in _MARCA:
        return (tr("Viento en contra."), tr("Viento en calma."), tr("Viento de cola."))[n]
    if m in _BOLAS:
        pista = (tr("superficie lenta"), tr("superficie normal"), tr("superficie rápida"))[n]
        return tr("{p}. Distancias en centímetros. Tú, {a}. Rival, {b}.").format(
            p=pista, a=_distancias(e["propias"]), b=_distancias(e["ajenas"]))
    if m == "beisbol":
        return tr("Lanzamiento, {l}. Bases ocupadas, {b}. Eliminaciones, {n} de 3.").format(
            l=(tr("bajo"), tr("a media altura"), tr("alto"))[n], b=_distancias(e["bases"]), n=e["bajas"])
    if m == "criquet":
        return tr("Bola, {l}. Wickets perdidos, {n} de 2.").format(
            l=(tr("a los pies"), tr("larga"), tr("corta"))[n], n=e["bajas"])
    if m in _DUELO:
        return (tr("El rival retrocede."), tr("El rival carga."),
                tr("El rival toma el hierro.") if m == "esgrima" else tr("El rival busca el agarre."))[n]
    return (tr("Centro libre."), tr("Presión alta."), tr("Defensa cerrada."))[n]


def _distancias(n):
    return ", ".join(map(str, sorted(n))) or tr("ninguna")


def situacion(f, estado):
    e, m = estado, f["modalidad"]
    if m in _BOTE:
        marcador = tr("Pases logrados, {a}. Objetivo, {b}.").format(a=e["puntos"], b=e["rival"] + 1)
    elif m in _MARCA:
        marcador = tr("Mejor marca en centímetros. Tú, {a}. Rival, {b}.").format(a=e["puntos"], b=e["rival"])
    else:
        marcador = tr("Puntos. Tú, {a}. Rival, {b}.").format(a=e["puntos"], b=e["rival"])
    if e["fin"]:
        return marcador
    return tr("Turno {n}. {marcador} {aviso}").format(n=1 + e["turno"], marcador=marcador, aviso=_aviso(m, e))


def _opciones(m):
    if m in _TIRO + _PUERTAS:
        return tr("Dos a la izquierda"), tr("Una a la izquierda"), tr("Recto al frente"), tr("Una a la derecha"), tr("Dos a la derecha")
    if m == "goalball":
        return tr("Lado izquierdo"), tr("Por el centro"), tr("Lado derecho")
    if m in _BOLAS:
        return tr("Impulso fuerte"), tr("Impulso medio"), tr("Impulso suave"), tr("Desplazar la mejor rival")
    if m in _RITMO:
        acelerar = {"patinaje": tr("Esprintar, dos de energía"),
                    "dragon": tr("Palear a fondo, dos de energía"),
                    "remo": tr("Remada potente, dos de energía")}
        return tr("Aflojar y recuperar"), tr("Mantener el compás"), acelerar[m]
    if m in _RED:
        remate = {"sepak_takraw": tr("Tijera con el pie"), "badminton": tr("Machacar el volante"),
                  "voleibol": tr("Remate en salto"), "tenis_mesa": tr("Remate de derecha")}
        return tr("Colocar a la izquierda"), tr("Colocar a la derecha"), remate[m]
    return {
        "kabaddi": (tr("Tocar y avanzar"), tr("Regresar a tu campo")),
        "chinlone": (tr("Con el empeine"), tr("Con la rodilla"), tr("Con la cabeza")),
        "kemari": (tr("Ajustar con un toque"), tr("Ajustar con dos toques"), tr("Ajustar con tres toques")),
        "sumo": (tr("Empujar al borde"), tr("Esquivar"), tr("Girar con el rival")),
        "ssireum": (tr("Levantar del cinturón"), tr("Barrer la pierna"), tr("Girar de cintura")),
        "kurash": (tr("Avanzar con la chaqueta"), tr("Desviar la carga"), tr("Girar y proyectar")),
        "esgrima": (tr("Ataque a fondo"), tr("Parada y respuesta"), tr("Cambiar de línea")),
        "disco": (tr("Medio giro"), tr("Giro completo"), tr("Giro explosivo")),
        "jabalina": (tr("Trayectoria baja"), tr("Trayectoria media"), tr("Trayectoria alta")),
        "longitud": (tr("Batir antes de la tabla"), tr("Batir en la tabla"), tr("Apurar la línea")),
        "criquet": (tr("Buscar una carrera"), tr("Golpe raso de cuatro"), tr("Volar la pelota a por seis")),
        "beisbol": (tr("Batear un sencillo"), tr("Buscar un doble"), tr("Buscar un jonrón")),
        "baloncesto": (tr("Entrada a canasta"), tr("Pase al pívot"), tr("Intento de triple")),
        "rugby": (tr("Correr hacia la línea"), tr("Pase hacia atrás"), tr("Golpe de bote pronto")),
        "balonmano": (tr("Penetrar al área"), tr("Pase al extremo"), tr("Lanzar en suspensión")),
        "waterpolo": (tr("Nadar hacia la portería"), tr("Pasar a la boya"), tr("Lanzar de lejos")),
        "hockey_hierba": (tr("Conducir con el palo"), tr("Pase al extremo"), tr("Buscar un desvío")),
        "hockey_hielo": (tr("Patinar hacia la portería"), tr("Pasar el disco"), tr("Tirar desde la línea azul")),
    }[m]


def acciones(f, estado):
    if estado["fin"]:
        return []
    m = f["modalidad"]
    return [(str(i), t) for i, t in enumerate(_opciones(m))
            if not (m in _RITMO and i == 2 and estado["fuerza"] < 2)
            and not (m == "kabaddi" and i == 0 and estado["aire"] <= 1)]


def _riesgo(e):
    return 5 + 10 * e["toques"] + 10 * e["senal"]


def _incursion(e, i, azar):
    if i == 0 and azar.randrange(100) >= _riesgo(e):
        e["aire"] -= 1
        e["toques"] += 1
        return tr("Toque válido. Todavía debes regresar."), False
    if i == 1:
        e["puntos"] += e["toques"]
        texto = tr("Regresas y sumas {n}.").format(n=e["toques"])
    else:
        e["rival"] += 1
        texto = tr("Te han atrapado. Punto rival.")
    e.update(toques=0, aire=4)
    e["turno"] += 1
    return texto, e["turno"] == 3


def _bate(m, e, i, azar):
    falta = azar.randrange(100) >= (92, 76, 63)[i] - abs(i - e["senal"]) * (8, 25, 24)[i]
    if falta:
        e["bajas"] += 1
        texto = tr("Wicket perdido.") if m == "criquet" else tr("Eliminación al bate.")
    else:
        if m == "criquet":
            carreras = (1, 4, 6)[i]
        else:
            avance = (1, 2, 4)[i]
            nuevas = [b + avance for b in [0] + e["bases"]]
            carreras = sum(b >= 4 for b in nuevas)
            e["bases"] = [b for b in nuevas if b < 4]
        e["puntos"] += carreras
        texto = tr("Buen golpe. Carreras, {n}.").format(n=carreras)
    return texto, e["turno"] == 6 or e["bajas"] == (2 if m == "criquet" else 3) or e["puntos"] > e["rival"]


def _duelo(m, e, i, azar):
    acierto = azar.randrange(100) < (88 if i == e["senal"] else 23)
    lado = "puntos" if acierto else "rival"
    e[lado] += 1
    signo = 1 if acierto else -1
    e["racha"] = signo + (e["racha"] if e["racha"] * signo > 0 else 0)
    texto = tr("Ganas el cruce.") if acierto else tr("El rival gana el cruce.")
    if m == "ssireum" and abs(e["racha"]) == 2:
        e[lado] = 5
        return texto + " " + tr("Derribo con el cinturón."), True
    if m == "sumo" and abs(e["puntos"] - e["rival"]) == 2:
        return texto + " " + tr("Salida del círculo."), True
    if m == "kurash" and i == 2 and azar.randrange(2):
        e[lado] = 5
        return texto + " " + tr("Caída de espaldas."), True
    return texto, e["turno"] == 5


def _precision(e, i, azar):
    if i == 3:
        e["ajenas"].remove(min(e["ajenas"]))
        mensaje = tr("Desplazas la mejor rival y tu tiro se sale.")
    else:
        n = abs(e["senal"] - i) * 7 + azar.randint(0, 6)
        e["propias"].append(n)
        mensaje = tr("A {n} centímetros.").format(n=n)
    if e["turno"] < 4:
        e["ajenas"].append(azar.randint(0, 12))
    e["puntos"] = sum(n < min(e["ajenas"], default=100) for n in e["propias"])
    e["rival"] = sum(n < min(e["propias"], default=100) for n in e["ajenas"])
    return mensaje, e["turno"] == 4


def _marca(m, e, i, azar):
    n = e["senal"]
    escala = {"disco": 45, "jabalina": 60, "longitud": 7}[m]
    tabla = 86 + azar.randrange(12) + i * 3 - 4 * abs(i - n)
    medida = tabla * escala
    if i and azar.randrange(100) < 4 + 16 * max(0, i - n):
        medida = 0
    e["puntos"] = max(e["puntos"], medida)
    e["rival"] = max(e["rival"], azar.randint(84, 98) * escala)
    return (tr("Marca de {n} centímetros.").format(n=medida) if medida else tr("Intento nulo.")), e["turno"] == 3


def _ronda(m, e, i, azar):
    if m == "kabaddi":
        return _incursion(e, i, azar)
    n = e["senal"]
    e["turno"] += 1
    if m in _BATE:
        return _bate(m, e, i, azar)
    if m in _DUELO:
        return _duelo(m, e, i, azar)
    if m in _BOLAS:
        return _precision(e, i, azar)
    if m in _MARCA:
        return _marca(m, e, i, azar)
    if m in _BOTE:
        e["racha"] = e["racha"] + 1 if i == n else 0
        if m == "kemari":
            e["puntos"] = max(e["puntos"], e["racha"])
        else:
            e["puntos"] += int(i == n)
        return (tr("Sigue en el aire.") if i == n else tr("La pelota cae.")), e["turno"] == 6 or e["puntos"] > e["rival"]
    if m in _RED:
        # Las voleas se resuelven en el golpe decisivo del intercambio.
        corto, largo, remate = {"sepak_takraw": (44, 80, 97), "badminton": (64, 92, 86),
                                 "tenis_mesa": (55, 79, 94), "voleibol": (50, 92, 95)}[m]
        prob = (remate if e["alta"] else 12) if i == 2 else (18, corto, largo)[abs(2 * i - n)]
        bien = azar.randrange(100) < prob
        e["puntos" if bien else "rival"] += 1
        return (tr("Punto para ti.") if bien else tr("Punto rival.")), max(e["puntos"], e["rival"]) == 3
    if m == "goalball":
        if e["turno"] % 2:
            acierto = i == n or azar.randrange(4) == 0
            e["puntos"] += int(acierto)
            texto = tr("Tu lanzamiento entra.") if acierto else tr("Parada rival.")
        else:
            parada = i == n + e["desvio"]
            e["rival"] += int(not parada)
            texto = tr("Detienes el balón.") if parada else tr("Gol en contra.")
        return texto, e["turno"] == 6
    if m in _TIRO:
        error = abs(i - 1 + e["desvio"] - n)
        if m == "cuju":
            puntos = (3, 1, 0)[min(2, error)]
            rival = azar.choice((0, 1, 3))
        else:
            puntos, rival = int(error == 0), int(azar.random() < .65)
        fin = e["turno"] == 4
    elif m in _PUERTAS:
        nueva = e["calle"] + i - 2 + e["desvio"]
        e["calle"] = min(2, max(0, nueva))
        puntos = 5 - int(abs(i - 2) == 2) - 4 * int(nueva != n)
        rival = azar.choice((3, 4, 5, 5))
        fin = e["turno"] == 6
    elif m in _RITMO:
        e["fuerza"] = min(4, e["fuerza"] + (1, 0, -2)[i])
        puntos = 1 + i + ((3 if m == "dragon" else 2) if i == n else 0)
        if m == "patinaje" and i == 2 and n == 0:
            puntos = 0
        rival = azar.randint(2, 5)
        fin = e["turno"] == 6
    else:
        valor = {"rugby": (5, 5, 3), "baloncesto": (2, 2, 3)}.get(m, (1, 1, 1))
        eficacia, presion = {
            "rugby": ((75, 83, 94), 50), "baloncesto": ((96, 90, 71), 55),
            "hockey_hierba": ((79, 83, 64), 45), "hockey_hielo": ((68, 80, 60), 40),
            "balonmano": ((93, 87, 78), 62), "waterpolo": ((78, 92, 70), 53),
        }[m]
        puntos = valor[i] if azar.randrange(100) < (eficacia[i] if i == n else eficacia[i] // 3) else 0
        rival = azar.choice(valor) if azar.randrange(100) < presion else 0
        fin = e["turno"] == 5
    e["puntos"] += puntos
    e["rival"] += rival
    return tr("En esta ronda sumas {a}. El rival suma {b}.").format(a=puntos, b=rival), fin


def jugar(f, estado, clave, azar):
    if not isinstance(clave, str) or clave not in dict(acciones(f, estado)):
        return "", None
    m = f["modalidad"]
    texto, fin = _ronda(m, estado, int(clave), azar)
    if fin:
        diferencia = estado["puntos"] - estado["rival"]
        if m in _BOTE:
            estado["fin"] = "victoria" if diferencia > 0 else "derrota"
        else:
            estado["fin"] = "victoria" if diferencia > 0 else "derrota" if diferencia < 0 else "empate"
    else:
        _senal(m, estado, azar)
    return texto, estado["fin"]
