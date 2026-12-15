"""Pistas adicionales para el motor de mandos. Nunca reemplazan los mapas del jugador."""
import re

# Cuando falta una traducción, i18n entrega el original. No basta con detectar una
# letra o un nombre propio. Solo estas instrucciones permiten usar la gramática española.
_ORIGEN = re.compile(
    r"\b(?:[Pp]ulsa(?:r|ndo)? |[Uu]sa |[Cc]on (?:la |el )?(?:tecla )?|[Ll]a tecla |[Mm]antén )"
    r"(?:Intro|Espacio|Control|Escape|Mayúsculas|F\d+|[A-ZÑ])\b|"
    r"\b(?:[Ff]lechas\b|[Ff]lecha (?:de )?(?:arriba|abajo|izquierda|derecha)\b|"
    r"Intro (?:lo|para|usa|describe|en|abre|cambia|solicita|confirma|pregunta)\b|"
    r"Escape vuelve\b|D (?:sube|despega)\b|Espacio a pie\b|Mayúsculas [A-Z]\b)"
)


def original(texto):
    return _ORIGEN.search(texto) is not None


def reglas(cod, d):
    """Admite también Ctrl+M y Ctrl + M. Conserva las variantes del paquete instalado."""
    if cod in ("en", "pt"):
        d = dict(d)
        d["union"] = r"\s*\+\s*|" + d.get("union", r"\s+")
    if cod == "en":
        d["verbos"] = [*d.get("verbos", ()), {"re": "[Pp]ress of", "caso": "acc"}]
        d["flechas"] = [*d.get("flechas", ()),
                        {"re": r"\bThe (?:{DIRS} )?arrow(?: key)?s\b", "modo": "partida"},
                        {"re": r"\b[Aa]rrows(?= (?:move|drive|adjust|select|choose)\b)", "modo": "partida"}]
        d["ambigua_sigue"] = r"\s+until\b|" + d.get("ambigua_sigue", r"\Z")
    if cod == "pt":
        d["teclas"] = {"Intro": "RETURN", **d.get("teclas", {})}
        d["modificadores"] = {"Maiúsculas": "S", "Maiúscula": "S", **d.get("modificadores", {})}
        d["verbos"] = [*d.get("verbos", ()), {"re": "[Pp]remir", "caso": "acc"}]
        d["ambigua_verbo"] = r"\s+(?:segue|o para)\b|" + d.get("ambigua_verbo", r"\Z")
    if cod == "ru":
        d = dict(d)
        d["verbos"] = [*d.get("verbos", ()), {"re": "[Нн]ажимать|[Нн]ажимайте", "caso": "acc"}]
    return d


# Nombres de tecla como sujeto de una instrucción corta, sin «pulsa».
_SUJETO = {
    "en": re.compile(r"(?:Enter (?:skips|picks|gives|opens|confirms|selects|chooses|on one|near a pier)|"
                     r"Space (?:does|pauses|stops|skips|repeats)|V (?:reports|says)|Tab until)\b"),
    "pt": re.compile(r"(?:Espaço (?:segue|o para|pausa|confirma)|Enter (?:escolhe|abre|confirma)|V diz)\b"),
    "ru": re.compile(r"(?:Enter (?:берёт|открывает|подтверждает|на человеке|на вертодроме|здесь|говорит)|Tab (?:выбирает|меняет)|V говорит|Escape или)\b"),
    "pl": re.compile(r"(?:Enter (?:bierze|przechodzi|otwiera|zmienia|zatwierdza|obok|od razu|mówi|na znajomym|na publikacji)|X pozwala|F wysiadasz|Escape (?:otwiera|albo)|V mówi)\b"),
    "vi": re.compile(r"Enter để\b"),
    "zh": re.compile(r"(?:回车键|空格键)(?:的作用|确认|继续|打开)"),
}

# «La flecha» en mitad de una frase y «Flechas» al inicio se distinguen de
# flechas físicas, armas de juegos y expresiones como las agujas del reloj.
_FLECHAS = {
    "ru": re.compile(r"Стрелки (?:влево и вправо|обходят|переходят|возвращают|перемещают)\b"),
    "pl": re.compile(r"Strzałki (?:w lewo i w prawo|przechodzą|oddają|poruszają)\b"),
}


def direcciones(cod, m):
    if not m.group(0)[:1].isupper():
        return True
    return cod in _FLECHAS and bool(_FLECHAS[cod].match(m.string, m.start()))


def sujeto(cod, m):
    return cod in _SUJETO and bool(_SUJETO[cod].match(m.string, m.start("k")))


def despues(cod, m):
    """Listas y nombres con una indicación suficiente para desambiguar el botón."""
    t = m.string[m.start("k"):]
    if cod == "en":
        return bool(re.match(r"Enter at (?:the airfield|this place) (?:gives|goes)\b|Space (?:give|gives|on foot)\b", t))
    if cod == "ru":
        return bool(re.match(r"Enter —", t) or re.search(r"\b(?:или|То же самое —|нажатии) $", m.string[:m.start()])
                    and re.match(r"(?:Enter|Escape)\b", t))
    if cod == "pl":
        return bool(re.search(r"\b(?:po|Także|naciśnij na nim|naciśniesz tu|naciskania) $", m.string[:m.start()], re.I)
                    and re.match(r"(?:Escape|Enter|F1)\b(?! [Cc]entella)", t))
    if cod == "vi":
        return t.startswith("Enter") and re.search(r"\bhoặc $", m.string[:m.start()]) is not None
    return False


def literal(cod, m):
    """Una combinación sin botón no se anuncia como si fuera su última tecla."""
    antes = m.string[:m.start("k")]
    if cod in ("en", "pt") and re.search(r"\b(?:Alt|Ctrl|Shift|Control) (?:and|e) (?:a |the )?$", antes):
        return True
    if cod == "en" and m.group("k") == "Enter" and not antes.strip():
        if re.match(r"Enter (?:at|through|via|from|before|after) (?:the|a|this)\b", m.string.lstrip()):
            return not despues(cod, m)
    if cod == "zh" and re.search(r"(?:手柄|控制器).{0,10}$", antes) and m.group("k") in ("A", "B", "X", "Y"):
        return True
    return False


def destino(cod, frase, previa):
    """«Home» al regresar a casa conserva su sentido narrativo."""
    return (cod == "en" and bool(re.fullmatch(r"Home(?:, (?:\{\w+\}|[A-Z][a-z]+))?[.!]", frase))
            and bool(re.search(r"\b(?:leave|walk|head|go|return|arms|hand)\b", previa, re.I)))


# El stick derecho al volar no es un botón ni la D de una pantalla secundaria.
# La frase completa distingue «A» del artículo inglés y de una letra suelta.
_ALTURA = {
    "en": ((r"D (?:climbs|goes up),? and A (?:descends|goes down)",
            "move the right stick right to climb and left to descend"),
           (r"D (?:starts takeoff|takes off)", "move the right stick right to take off"),
           (r"D climbs", "move the right stick right to climb"),
           (r"A descends", "move the right stick left to descend")),
    "pt": ((r"D sobe e A desce", "mova o analógico direito para a direita para subir e para a esquerda para descer"),),
    "ru": ((r"(?:буква )?D поднимается(?: вверх)?, а (?:буква )?[AА] опускается",
            "отклоните правый стик вправо для подъёма и влево для снижения"),),
    "pl": ((r"D wznosi, a A obniża(?: lot)?",
            "przesuń prawą gałkę w prawo, aby się wznieść, albo w lewo, aby zejść niżej"),),
}


def altura(cod, t):
    if "D " in t or "A " in t:
        for frase, gesto in _ALTURA.get(cod, ()):
            t = re.sub(r"(?<![\w+])" + frase + r"\b",
                       lambda m: gesto if t[:m.start()].strip() else gesto[:1].upper() + gesto[1:], t)
    return t


def concordancia(cod, texto):
    """Las flechas son varias, la palanca es una. No se modifica una lista de controles."""
    if cod == "en" and texto.startswith("The left stick "):
        return re.sub(r"^The left stick( sideways)? (turn|walk|move|drive|adjust|select|choose|give)\b",
                      lambda m: "Use the left stick" + (m.group(1) or "") + " to " + m.group(2), texto)
    if cod == "ru":
        return re.sub(r"^(Левый стик(?: в стороны)?) (обход|переход|возвраща|перемеща)(?:ят|ют)\b",
                      lambda m: m[1] + " " + m[2] + ("ет" if m[2].endswith("а") else "ит"), texto)
    if cod == "pl":
        return re.sub(r"^Lewa gałka (?:przechodzą|oddają|poruszają)\b",
                      lambda m: m[0].replace("przechodzą", "przechodzi").replace("ają", "a"), texto)
    return texto
