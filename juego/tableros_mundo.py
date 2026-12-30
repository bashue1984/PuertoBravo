"""Partidas breves de sobremesa. Las claves son internas. Las posiciones se leen por filas y columnas."""
from .i18n import tr


_METAS = {"ur": 15, "senet": 31, "yut": 20, "gyan": 24}
_LADOS = {"go": 4, "gomoku": 5, "molino": 3, "bagh": 5, "damas": 5, "yote": 4}
MODALIDADES = (*_METAS, *_LADOS, "mancala", "mangala", "karuta", "nim")
_SALTOS = {"gyan": {3: 11, 8: 16, 13: 20, 12: 6, 18: 10, 23: 14},
           "yut": {5: 10, 10: 15}, "senet": {27: 15}}
_RECTAS = ((1, 0), (-1, 0), (0, 1), (0, -1))
_DIAG = ((1, 1), (1, -1), (-1, 1), (-1, -1))


def _cartas():
    return [(tr("El faro"), tr("guía al barco")),
            (tr("La boya"), tr("baila con la marea")),
            (tr("El ancla"), tr("descansa en el fondo")),
            (tr("La vela"), tr("atrapa el viento")),
            (tr("La gaviota"), tr("vuela sobre el muelle")),
            (tr("La sirena"), tr("avisa entre la niebla"))]


def _tirada(m, azar):
    if m == "gyan":
        return azar.randint(1, 6)
    caras = sum(azar.randrange(2) for _ in range(4))
    return caras or (1 if m == "ur" else 5)


def iniciar(f, azar):
    m = f["modalidad"]
    e = {"turnos": 0, "fin": None}
    if m in _METAS:
        e.update(fichas=[[0, 0], [0, 0]], tirada=_tirada(m, azar))
    elif m in _LADOS:
        e.update(piezas=[[], []])
        if m == "bagh":
            e.update(piezas=[[0, 4, 20, 24], [12]], tomadas=0)
        if m == "yote":
            e.update(reserva=[4, 4])
        if m == "damas":
            e.update(piezas=[[16, 18, 20, 22, 24], [0, 2, 4, 6, 8]])
    elif m in ("mancala", "mangala"):
        e.update(hoyos=[3] * 8, puntos=[0, 0])
    elif m == "nim":
        e.update(montones=[2, 3, 5])
    elif m == "karuta":
        parejas = azar.sample(range(len(_cartas())), 3)
        e.update(parejas=parejas, orden=[], puntos=[0, 0])
    else:
        raise ValueError(m)
    return e


def _lista(numeros):
    return ", ".join(map(str, numeros))


def _casilla(i, lado):
    return tr("fila {f}, columna {c}").format(f=i // lado + 1, c=i % lado + 1)


def _puntos(e):
    return tr("Tú, {a}. Rival, {b}.").format(a=e["puntos"][0], b=e["puntos"][1])


def situacion(f, e):
    m = f["modalidad"]
    if m in _METAS:
        a, b = e["fichas"]
        return tr("Tirada, {n}. Tus fichas, {a}. Las del rival, {b}. Meta, {meta}.").format(
            n=e["tirada"], a=_lista(a), b=_lista(b), meta=_METAS[m])
    if m in _LADOS:
        a, b = (". ".join(_casilla(i, _LADOS[m]) for i in sorted(lado)) or tr("ninguna") for lado in e["piezas"])
        texto = tr("Tus fichas, {a}. Fichas rivales, {b}.").format(a=a, b=b)
        if m == "bagh":
            texto += " " + tr("Cabras capturadas, {n} de 5.").format(n=e["tomadas"])
        if m == "yote":
            texto += " " + tr("En reserva, tú {a} y tu rival {b}.").format(a=e["reserva"][0], b=e["reserva"][1])
        return texto
    if m == "nim":
        return tr("Piedras en los montones, {lista}.").format(lista=_lista(e["montones"]))
    if m == "karuta":
        cartas = _cartas()
        if not e["orden"]:
            return ". ".join(" ".join(cartas[i]) for i in e["parejas"]) + "."
        if e["fin"]:
            return _puntos(e)
        return tr("{puntos} Busca el final de esta carta. {inicio}.").format(
            puntos=_puntos(e), inicio=cartas[e["orden"][e["turnos"]]][0])
    return tr("Tus hoyos del 1 al 4, {a}. Los del rival, {b}. {puntos}").format(
        a=_lista(e["hoyos"][:4]), b=_lista(e["hoyos"][4:]), puntos=_puntos(e))


def _avance(m, origen, paso):
    llegada = min(_METAS[m], origen + paso)
    return _SALTOS.get(m, {}).get(llegada, llegada)


def _carrera(m, e, lado):
    for i, pos in enumerate(e["fichas"][lado]):
        if pos != _METAS[m]:
            destino = _avance(m, pos, e["tirada"])
            yield str(i), tr("Ficha {n}, de {a} a {b}").format(n=i + 1, a=pos, b=destino)


def _comparar(a, b):
    return "victoria" if a > b else "derrota" if a < b else "empate"


def _mover(m, e, lado, i, azar):
    turno, otro = e["fichas"][lado], e["fichas"][1 - lado]
    origen = turno[i]
    paso = e["tirada"]
    destino = turno[i] = _avance(m, origen, paso)
    texto = tr("El rival avanza a {n}.").format(n=destino) if lado else tr("Llegas a {n}.").format(n=destino)
    captura = destino in otro and destino < _METAS[m] and (
        m in ("senet", "yut") or m == "ur" and 5 <= destino <= 12 and destino != 8)
    if captura:
        otro[otro.index(destino)] = origen if m == "senet" else 0
        texto += " " + (tr("Intercambio de casas.") if m == "senet" else tr("La ficha alcanzada vuelve al inicio."))
    e["turnos"] += 1
    if min(turno) == _METAS[m] or e["turnos"] >= 40:
        e["fin"] = _comparar(*map(sum, e["fichas"]))
        return texto, False
    e["tirada"] = _tirada(m, azar)
    repite = m == "ur" and destino in (4, 8, 14) or m == "yut" and (captura or paso >= 4)
    return texto, repite


def _correr(m, e, clave, azar):
    texto, repite = _mover(m, e, 0, int(clave), azar)
    if repite:
        return texto + " " + tr("Tiras otra vez.")
    while not e["fin"]:
        opciones = list(_carrera(m, e, 1))
        i = max((int(k) for k, _ in opciones), key=lambda k: _avance(m, e["fichas"][1][k], e["tirada"]) - e["fichas"][1][k])
        respuesta, repite = _mover(m, e, 1, i, azar)
        texto += " " + respuesta
        if not repite:
            break
    return texto


def _sembrar(m, e, lado, indice):
    # El granero se visita al cruzar de la propia hilera a la contraria.
    h, puntos = e["hoyos"], e["puntos"]
    inicio = lado * 4
    i = inicio + indice
    semillas, h[i] = h[i], 0
    for _ in range(semillas):
        if m == "mancala" and i == inicio + 3:
            puntos[lado] += 1
            i = None
            continue
        i = (inicio + 4) % 8 if i is None else (i + 1) % 8
        h[i] += 1
    if i is None:
        return
    if m == "mangala" and i // 4 != lado and h[i] % 2 == 0:
        puntos[lado] += h[i]
        h[i] = 0
    if m == "mancala" and i // 4 == lado and h[i] == 1 and h[7 - i]:
        puntos[lado] += 1 + h[7 - i]
        h[i] = h[7 - i] = 0


def _siembra(m, e, clave, azar):
    texto = []
    e["turnos"] += 1
    for lado in (0, 1):
        if lado:
            i = azar.choice([k for k in range(4) if e["hoyos"][4 + k]])
            texto.append(tr("El rival siembra desde el hoyo {n}.").format(n=i + 1))
        else:
            i = int(clave)
        _sembrar(m, e, lado, i)
        h = e["hoyos"]
        if not any(h[:4]) or not any(h[4:]) or (lado and e["turnos"] >= 12):
            e["puntos"][0] += sum(h[:4])
            e["puntos"][1] += sum(h[4:])
            h[:] = [0] * 8
            e["fin"] = _comparar(*e["puntos"])
            break
    return " ".join([*texto, _puntos(e)])


def _vecinas(i, lado, direcciones):
    y, x = divmod(i, lado)
    for dy, dx in direcciones:
        if 0 <= y + dy < lado and 0 <= x + dx < lado:
            yield i + dy * lado + dx


def _captura_go(i, propias, otras):
    """Un grupo respira si hay alguna intersección libre contigua a cualquiera de sus piedras."""
    ocupadas = propias | otras | {i}

    def cercado(origen, grupo):
        vistas, cola = {origen}, [origen]
        while cola:
            for vecina in _vecinas(cola.pop(), 4, _RECTAS):
                if vecina not in ocupadas:
                    return False
                if vecina in grupo and vecina not in vistas:
                    cola.append(vecina)
                    vistas.add(vecina)
        return True

    if any(cercado(v, otras) for v in _vecinas(i, 4, _RECTAS) if v in otras):
        return True
    return None if cercado(i, propias | {i}) else False


def _linea(fichas, lado):
    return (any(all(f * lado + c in fichas for c in range(lado)) for f in range(lado))
            or any(all(f * lado + c in fichas for f in range(lado)) for c in range(lado))
            or all(i * lado + i in fichas for i in range(lado))
            or all(i * lado + lado - 1 - i in fichas for i in range(lado)))


def _jugadas(m, e, lado):
    """Cada jugada contiene origen, destino y las fichas que se retiran."""
    n = _LADOS[m]
    propias, otras = set(e["piezas"][lado]), set(e["piezas"][1 - lado])
    libres = sorted(set(range(n * n)) - propias - otras)
    if (m in ("go", "gomoku") or m == "molino" and len(propias) < 3
            or m == "yote" and e["reserva"][lado] or m == "bagh" and lado):
        for i in libres:
            captura = _captura_go(i, propias, otras) if m == "go" else False
            if captura is not None:
                yield -1, i, (i,) if captura else ()
        if m != "yote":
            return
    pasos = []
    salto = False
    for i in sorted(propias):
        direcciones = _RECTAS
        if m == "damas":
            direcciones = tuple((y, x) for y, x in _DIAG if y == 2 * lado - 1)
        elif m == "bagh" and sum(divmod(i, n)) % 2 == 0:
            direcciones += _DIAG
        for vecino in _vecinas(i, n, direcciones):
            if vecino in libres:
                pasos.append((i, vecino, ()))
            elif vecino in otras and m != "molino":
                destino = vecino + vecino - i
                if destino in libres and destino in _vecinas(vecino, n, direcciones):
                    salto = True
                    yield i, destino, (vecino,)
    if m != "damas" or not salto:
        yield from pasos


def _clave(jugada):
    return str(jugada[0]) + "/" + str(jugada[1])


def _nombre(jugada, n):
    i, j, capturas = jugada
    sitio = _casilla(j, n)
    if i == -1:
        return tr("Colocar en {sitio}").format(sitio=sitio)
    origen = _casilla(i, n)
    if capturas:
        return tr("Saltar de {a} a {b}").format(a=origen, b=sitio)
    return tr("De {a} a {b}").format(a=origen, b=sitio)


def _rival(m, e, posibles, azar):
    azar.shuffle(posibles)
    for j in posibles:
        i, destino, capturas = j
        if capturas or m == "damas" and destino // 5 == 4:
            return j
        if m in ("molino", "gomoku"):
            fichas = set(e["piezas"][1])
            fichas.discard(i)
            if _linea(fichas | {destino}, _LADOS[m]):
                return j
    if m in ("molino", "gomoku") and azar.randrange(3):
        for j in posibles:
            if _linea(set(e["piezas"][0]) | {j[1]}, _LADOS[m]):
                return j
    return posibles[0]


def _aplicar(m, e, lado, jugada):
    i, destino, capturas = jugada
    propias = e["piezas"][lado]
    otras = e["piezas"][1 - lado]
    if i != -1:
        propias.remove(i)
    elif m == "yote":
        e["reserva"][lado] -= 1
    propias.append(destino)
    if m == "go":
        return bool(capturas)
    if m == "bagh":
        e["tomadas"] += len(capturas)
    for k in capturas:
        otras.remove(k)
        if m == "yote" and otras:
            otras.remove(min(otras))
    if m in ("molino", "gomoku"):
        return _linea(propias, _LADOS[m])
    if m == "bagh":
        return e["tomadas"] == 5
    if m == "damas":
        return destino // 5 == 4 * lado or not otras
    return not otras and not e["reserva"][1 - lado]


def _cuadricula(m, e, clave, azar):
    n = _LADOS[m]
    j = next(t for t in _jugadas(m, e, 0) if _clave(t) == clave)
    e["turnos"] += 1
    texto = []
    for lado in (0, 1):
        if lado:
            texto.append(tr("Rival. {accion}.").format(accion=_nombre(j, n)))
        if j[2]:
            texto.append(tr("Captura."))
        gana = _aplicar(m, e, lado, j)
        if gana:
            e["fin"] = "derrota" if lado else "victoria"
            break
        if m == "bagh" and not lado and e["turnos"] >= 20:
            e["fin"] = "derrota"
            break
        posibles = list(_jugadas(m, e, 1 - lado))
        if not posibles or lado and m in ("yote", "molino") and e["turnos"] >= 16:
            if m == "damas":
                e["fin"] = "derrota" if lado else "victoria"
            elif m == "bagh":
                e["fin"] = "derrota"
            elif m == "yote":
                e["fin"] = _comparar(*(len(t) + r for t, r in zip(e["piezas"], e["reserva"])))
            else:
                e["fin"] = "empate"
            break
        if not lado:
            j = _rival(m, e, posibles, azar)
    return " ".join(texto) or tr("Jugada realizada.")


def acciones(f, e):
    if e["fin"]:
        return []
    m = f["modalidad"]
    if m in _METAS:
        return list(_carrera(m, e, 0))
    if m in _LADOS:
        return [(_clave(j), _nombre(j, _LADOS[m])) for j in _jugadas(m, e, 0)]
    if m == "nim":
        return [(str(i) + "/" + str(n), tr("Montón {i}. Retirar {n}").format(i=i + 1, n=n))
                for i, total in enumerate(e["montones"]) for n in range(1, total + 1)]
    if m == "karuta":
        if not e["orden"]:
            return [("barajar", tr("Barajar las cartas"))]
        cartas = _cartas()
        return [(str(i), cartas[i][1]) for i in e["parejas"]]
    return [(str(i), tr("Hoyo {i}. Semillas, {n}").format(i=i + 1, n=n)) for i, n in enumerate(e["hoyos"][:4]) if n]


def _nim(e, clave, azar):
    h = e["montones"]
    i, n = map(int, clave.split("/"))
    h[i] -= n
    if not any(h):
        e["fin"] = "victoria"
        return tr("Te llevas la última piedra.")
    i = azar.choice([k for k, v in enumerate(h) if v])
    n = azar.randint(1, h[i])
    h[i] -= n
    if not any(h):
        e["fin"] = "derrota"
    return tr("El rival retira {n} del montón {i}.").format(i=i + 1, n=n)


def _karuta(e, clave, azar):
    if clave == "barajar":
        e["orden"] = azar.sample(e["parejas"], 3)
        azar.shuffle(e["parejas"])
        return tr("Cartas barajadas.")
    correcta = e["orden"][e["turnos"]]
    acierto = int(clave) == correcta
    e["puntos"][0 if acierto else 1] += 1
    e["turnos"] += 1
    if max(e["puntos"]) >= 2:
        e["fin"] = _comparar(*e["puntos"])
    pista = tr("Pareja correcta.") if acierto else tr("El rival encuentra la pareja.")
    return " ".join([pista, " ".join(_cartas()[correcta]) + ".", _puntos(e)])


def jugar(f, e, clave, azar):
    """Una elección válida resuelve también la respuesta del rival. No se repite el cierre."""
    if not any(k == clave for k, _ in acciones(f, e)):
        return "", None
    m = f["modalidad"]
    if m in _METAS:
        texto = _correr(m, e, clave, azar)
    elif m in _LADOS:
        texto = _cuadricula(m, e, clave, azar)
    elif m == "karuta":
        texto = _karuta(e, clave, azar)
    elif m == "nim":
        texto = _nim(e, clave, azar)
    else:
        texto = _siembra(m, e, clave, azar)
    return texto, e["fin"]
