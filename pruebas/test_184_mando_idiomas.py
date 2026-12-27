"""Mando (1.8.4): las teclas que nombra el juego se dicen como botones del mando también en inglés, portugués, ruso,
vietnamita, polaco, chino y alemán (motor de idiomas de juego/mando.py con data/idiomas/<código>/mando_teclas.json).

El idioma se fija al arrancar (los nombres de los botones se traducen al importar mando.py), así que cada idioma va en
su propio proceso. Dos cosas: ejemplos fijos de cada idioma (lo que tiene que cambiar y lo que no: palabras que se
parecen a una tecla, números, nombres) y la cobertura sobre el catálogo real, comparada con lo que hace el español con
los mismos textos: casi todo lo que el español dice con botones también se dice así en el otro idioma, y casi nada
cambia donde el español no cambia nada.
"""
import json
import zlib
import os
import re
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDIOMAS = ("en", "pt", "ru", "vi", "pl", "zh", "de")
# lo que se pide de cobertura (textos que el español cambia y el idioma también, en todos sus contextos), un punto por
# debajo de lo medido en la 1.8.4, con los nombres de las teclas ya corregidos en los catálogos ruso, portugués y
# vietnamita: en 96,7 %, pt 97 %, ru 93,9 %, vi 97,9 %, pl 95 %, zh 96,7 %; el alemán, en la 1.8.9, 91,8 %
COBERTURA = {"en": 0.95, "pt": 0.96, "ru": 0.92, "vi": 0.96, "pl": 0.94, "zh": 0.95, "de": 0.90}
FALSOS = 0.04                       # textos que cambian y en español no (medido: 2,6 % como mucho; casi todos, traducciones que añaden «pulsa»)

# (texto, contexto, resultado): contexto pie o coche (la partida) o PANTALLA (una pantalla aparte)
EJEMPLOS = {
    "en": [("Press Enter to confirm.", "pie", "Press the A button to confirm."),
           ("Press Q to lock on and Space to shoot.", "pie", "Press the left trigger to lock on and the right trigger to shoot."),
           ("Escape cancels.", "PANTALLA", "The B button cancels."),
           ("Use the arrow keys to move.", "pie", "Use the left stick to move."),
           ("Use the arrow keys to move.", "PANTALLA", "Use the D-pad to move."),
           ("Enter the lab before midnight.", "PANTALLA", None),
           ("Welcome Home", "PANTALLA", None),
           ("A key click sounds.", "PANTALLA", None),
           ("Meet me at 5 Main Street on May 4.", "PANTALLA", None),
           ("Nothing to press here.", "pie", None)],
    "pt": [("Pressione Enter para confirmar.", "pie", "Pressione o botão A para confirmar."),
           ("Pressione Q para travar e Espaço para atirar.", "pie", "Pressione o gatilho esquerdo para travar e o gatilho direito para atirar."),
           ("Escape cancela.", "PANTALLA", "O botão B cancela."),
           ("Use as setas para andar.", "pie", "Use o analógico esquerdo para andar."),
           ("Use as setas para andar.", "PANTALLA", "Use o D-pad para andar."),
           ("E, se alguém perguntar, diga que não.", "PANTALLA", None),
           ("Com espaço de sobra.", "pie", None)],
    "ru": [("Нажмите Enter, чтобы подтвердить.", "pie", "Нажмите кнопку A, чтобы подтвердить."),
           ("Нажмите Q, чтобы зафиксироваться, и пробел, чтобы ударить.", "pie",
            "Нажмите левый триггер, чтобы зафиксироваться, и правый триггер, чтобы ударить."),
           ("Кладётся на землю Пробелом.", "pie", "Кладётся на землю правым триггером."),
           ("Меняйте количество стрелками влево и вправо.", "pie", "Меняйте количество левым стиком в стороны."),
           ("Меняйте количество стрелками влево и вправо.", "PANTALLA", "Меняйте количество крестовиной влево и вправо."),
           ("Повторите фразу с помощью стрелки вверх.", "pie", "Повторите фразу с помощью левого стика вверх."),
           ("Дыхание идёт от 0 до 100.", "PANTALLA", None),
           ("Перечислите через запятую.", "pie", None)],
    "vi": [("Nhấn Enter để xác nhận.", "pie", "Nhấn nút A để xác nhận."),
           ("Nhấn Q để khóa mục tiêu và phím Cách để tấn công.", "pie", "Nhấn cò trái (LT/L2) để khóa mục tiêu và cò phải (RT/R2) để tấn công."),
           ("Thay đổi bằng phím mũi tên trái và phải.", "pie", "Thay đổi bằng cần gạt trái sang hai bên."),
           ("Thay đổi bằng phím mũi tên trái và phải.", "PANTALLA", "Thay đổi bằng D-pad trái và phải."),
           ("Theo cách này thì tốt hơn.", "pie", None),
           ("Xe đua F1 Centella.", "PANTALLA", None),
           ("Escape (ống xả) độ.", "PANTALLA", None)],
    "pl": [("Naciśnij Enter, żeby potwierdzić.", "pie", "Naciśnij przycisk A, żeby potwierdzić."),
           ("Obezwładniasz go Enterem.", "pie", "Obezwładniasz go przyciskiem A."),
           ("Kucnij klawiszem X.", "pie", "Kucnij przyciskiem B."),
           ("Strzałkami w lewo i w prawo zmieniasz wartość.", "pie", "Lewą gałką na boki zmieniasz wartość."),
           ("Strzałkami w lewo i w prawo zmieniasz wartość.", "PANTALLA", "Krzyżakiem w lewo i w prawo zmieniasz wartość."),
           ("Oddzielone przecinkiem.", "pie", None),
           ("Strzałki paralizatora wbijają się w ciebie.", "PANTALLA", None)],
    "zh": [("按回车键确认。", "pie", "按 A 键确认。"),
           ("按 Q 键锁定，按空格键射击。", "pie", "按左扳机锁定，按右扳机射击。"),
           ("用左右方向键调整。", "pie", "用左摇杆左右调整。"),
           ("用左右方向键调整。", "PANTALLA", "用十字键左右调整。"),
           ("可通过“服务”送回车库。", "PANTALLA", None),
           ("每条分支的任务 ID 用空格分隔。", "pie", None),
           ("货真价实的 F1 赛车。", "PANTALLA", None),
           ("A 和二算一。", "PANTALLA", None)],
    "de": [("Drück Enter, um zu bestätigen.", "pie", "Drück Knopf A, um zu bestätigen."),
           ("Drück Q zum Erfassen und die Leertaste zum Schießen.", "pie", "Drück Trigger links zum Erfassen und Trigger rechts zum Schießen."),
           ("Escape bricht ab.", "PANTALLA", "Knopf B bricht ab."),
           ("Mit den Pfeiltasten gehst du.", "pie", "Mit dem linken Stick gehst du."),
           ("Mit Pfeil links und rechts änderst du die Menge.", "PANTALLA", "Mit dem Steuerkreuz links und rechts änderst du die Menge."),
           ("Getrennt durch Komma.", "pie", None),
           ("Treffpunkt: Hauptstraße 5 am 4. Mai.", "PANTALLA", None),
           ("A und B zählen zusammen.", "PANTALLA", None)],
}

# La misma muestra se verifica también tras las mejoras de la edición comunitaria.
EJEMPLOS["en"].extend([
    ("Enter skips ahead.", "pie", "The A button skips ahead."),
    ("The left and right arrows turn it down and up.", "pie", "Use the left stick sideways to turn it down and up."),
    ("D climbs and A descends.", "coche", "Move the right stick right to climb and left to descend."),
    ("D climbs and A descends.", "PANTALLA", "Move the right stick right to climb and left to descend."),
    ("Alt and comma to switch songs.", "pie", None),
    ("You walk away hand in hand. Home.", "PANTALLA", None),
    ("Meet me at the corner. Enter at the back door.", "PANTALLA", None),
    ("Home", "PANTALLA", "The LB button"),
])
EJEMPLOS["pt"].extend([
    ("Premir Espaço.", "pie", "Premir o gatilho direito."),
    ("Alt e a vírgula para ir à anterior.", "pie", None),
])
EJEMPLOS["ru"].extend([
    ("Enter берёт вашу фигуру.", "pie", "Кнопка A берёт вашу фигуру."),
    ("Стрелки переходят к следующему.", "pie", "Левый стик переходит к следующему."),
])
EJEMPLOS["pl"].extend([
    ("Escape otwiera menu.", "pie", "Przycisk Menu otwiera menu."),
    ("Strzałki przechodzą do następnego.", "pie", "Lewa gałka przechodzi do następnego."),
])
EJEMPLOS["vi"].extend([
    ("Enter để xác nhận.", "pie", "Nút A để xác nhận."),
    ("Pulsa Intro para entrar.", "PANTALLA", "Pulsa nút A para entrar."),
])
EJEMPLOS["zh"].extend([
    ("用手柄时按 X 或方块键。", "pie", None),
    ("Pulsa Intro para entrar.", "PANTALLA", "Pulsa A按钮 para entrar."),
])

# lo que corre en cada proceso: los ejemplos y, para una muestra del catálogo, en qué contextos cambia cada texto
_HIJO = r'''
import json, os, re, sys
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)
from juego import i18n
cod = sys.argv[1]
i18n.cargar(cod)
from juego import mando as M, menus_taller, ferrocarril, menus_constructor
entrada = json.loads(sys.stdin.read())
TAB = {"PANTALLA": M.PANTALLA, "FAENA": M.FAENA, "INTERIOR": M.INTERIOR, "MENU": M.MENU, "TALLER": menus_taller.BOTONES_MANDO,
       "TREN": ferrocarril.BOTONES, "PLANO": menus_constructor.Plano.botones_mando}

def convierte(t, ctx):
    if ctx in ("pie", "coche"):
        return M.textos_mando(t, M.POR_DEFECTO, "xbox", ctx)
    return M.textos_pantalla(t, [TAB[ctx]], "xbox")

ejemplos = [convierte(t, ctx) for t, ctx in entrada["ejemplos"]]
cambian = {}
for k in entrada["claves"]:
    t = k if cod == "es" else i18n.tr(k)
    c = [ctx for ctx in ("pie", "coche", *TAB) if convierte(t, ctx) != t]
    if c:
        cambian[k] = c
print(json.dumps({"motor": M._motor_idioma() is not None, "ejemplos": ejemplos, "cambian": cambian}, ensure_ascii=False))
'''.replace("RAIZ", repr(RAIZ))

_PISTA = re.compile(r"\b(?:Intro|Espacio|Escape|Tabulador|[Ff]lechas?|[Tt]ecla|[Pp]uls[ae]|Control|Mayúsculas|F1|F9|Inicio|Fin|"
                    r"Suprimir|Retroceso|Re Pág|Av Pág|coma)\b|(?<![\w])[A-Z](?![\w])")


def _muestra_actual():
    """Los textos del catálogo que pueden nombrar una tecla, la mitad (para que la prueba vaya rápida). La mitad se elige por
    el propio texto y no por su puesto en el catálogo: así la muestra no cambia entera cada vez que entran textos nuevos."""
    claves = json.load(open(os.path.join(RAIZ, "data", "idiomas", "en", "textos.json"), encoding="utf-8"))["textos"]
    return [k for k in claves if _PISTA.search(k) and zlib.crc32(k.encode("utf-8")) % 2 == 0]


def _muestra():
    from pruebas.idiomas_comunidad import comunitaria, contrato
    if comunitaria():
        return contrato()["mando"]["muestra_oficial"]
    return _muestra_actual()


def _lanzar(cod, claves):
    entorno = dict(os.environ, PUERTOBRAVO_IDIOMA=cod, PYTHONIOENCODING="utf-8", SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
                   PYGAME_HIDE_SUPPORT_PROMPT="1")
    entrada = {"ejemplos": [(t, c) for t, c, _ in EJEMPLOS.get(cod, [])], "claves": claves}
    p = subprocess.Popen([sys.executable, "-c", _HIJO, cod], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         env=entorno, cwd=RAIZ, encoding="utf-8")
    p.stdin.write(json.dumps(entrada, ensure_ascii=False))
    p.stdin.close()
    return p


_RESULTADOS = {}


def _recoger_resultados(claves):
    resultados = {}
    procesos = {cod: _lanzar(cod, claves) for cod in ("es",) + IDIOMAS}
    for cod, p in procesos.items():
        salida = p.stdout.read()
        err = p.stderr.read()
        p.wait(timeout=120)
        assert p.returncode == 0, f"{cod}: {err[-2000:]}"
        resultados[cod] = json.loads(salida.strip().splitlines()[-1])
    return resultados


def _resultados():
    if not _RESULTADOS:
        _RESULTADOS.update(_recoger_resultados(_muestra()))
    return _RESULTADOS


def test_cada_idioma_tiene_sus_datos():
    for cod in IDIOMAS:
        ruta = os.path.join(RAIZ, "data", "idiomas", cod, "mando_teclas.json")
        assert os.path.isfile(ruta), ruta
        json.load(open(ruta, encoding="utf-8"))
        assert _resultados()[cod]["motor"], f"{cod}: el motor no ha cargado sus datos"
    assert not _resultados()["es"]["motor"], "el español sigue con su conversor de siempre"


def test_ejemplos_fijos():
    fallos = []
    for cod in IDIOMAS:
        for (texto, ctx, esperado), sale in zip(EJEMPLOS[cod], _resultados()[cod]["ejemplos"]):
            if sale != (texto if esperado is None else esperado):
                fallos.append(f"{cod} [{ctx}] {texto!r}\n   sale:     {sale!r}\n   esperado: {(texto if esperado is None else esperado)!r}")
    assert not fallos, "\n".join(fallos)


def test_cobertura_y_falsos_positivos():
    r = _resultados()
    es = r["es"]["cambian"]
    assert len(es) > 300, "la muestra del catálogo es demasiado pequeña"
    malos = []
    for cod in IDIOMAS:
        xx = r[cod]["cambian"]
        bien = sum(all(c in xx.get(k, ()) for c in ctx) for k, ctx in es.items())
        falsos = sum(k not in es for k in xx)
        if bien / len(es) < COBERTURA[cod]:
            malos.append(f"{cod}: cobertura {bien}/{len(es)} = {100 * bien / len(es):.1f} % (mínimo {100 * COBERTURA[cod]:.0f} %)")
        if falsos / len(es) > FALSOS:
            malos.append(f"{cod}: {falsos} textos cambian donde el español no ({100 * falsos / len(es):.1f} %)")
    assert not malos, "\n".join(malos)


def test_la_cobertura_comunitaria_parcial_es_explicita():
    from pruebas.idiomas_comunidad import comunitaria, contrato, firma
    if not comunitaria():
        import pytest
        pytest.skip("Solo la edición comunitaria tiene esta muestra adicional")
    declarado = contrato()["mando"]
    muestra = _muestra_actual()
    assert len(muestra) == declarado["cantidad_muestra_comunidad"]
    assert firma(muestra) == declarado["firma_muestra_comunidad"]
    # El contrato nuevo incluye el alemán y un catálogo ampliado. La muestra de 1.8.7
    # solo es comparable con su revisión, no con textos incorporados después.
    with open(os.path.join(RAIZ, "pruebas", "datos", "idiomas_comunidad_1873.json"), encoding="utf-8") as f:
        historico = json.load(f)["mando"]
    with open(os.path.join(RAIZ, "pruebas", "datos", "mandos_comunidad_1872.json"), encoding="utf-8") as f:
        revision = json.load(f)
    assert revision["firma_muestra_comunidad"] == historico["firma_muestra_comunidad"]
    for cod, anterior in historico["cobertura_comunidad"].items():
        mejorado = revision["cobertura_comunidad"][cod]
        assert mejorado["total"] == anterior["total"], cod
        assert mejorado["correct"] > anterior["correct"], cod
        for grupo in ("missing", "false_positive"):
            assert set(mejorado[grupo]) <= set(anterior[grupo]), cod
    assert set(declarado["cobertura_comunidad"]) == set(IDIOMAS)
    resultados = _recoger_resultados(muestra)
    es = resultados["es"]["cambian"]
    for cod in IDIOMAS:
        xx = resultados[cod]["cambian"]
        esperado = declarado["cobertura_comunidad"][cod]
        if cod in revision["cobertura_comunidad"]:
            assert esperado["correct"] >= revision["cobertura_comunidad"][cod]["correct"], cod
        faltan = sorted(k for k, ctx in es.items() if not all(c in xx.get(k, ()) for c in ctx))
        falsos = sorted(k for k in xx if k not in es)
        assert len(es) == esperado["total"]
        assert faltan == esperado["missing"], cod
        assert falsos == esperado["false_positive"], cod
        assert len(es) - len(faltan) == esperado["correct"]
