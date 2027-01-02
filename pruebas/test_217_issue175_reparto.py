"""El reparto y el protagonista de una misión o de una escena (issue 175): papeles con su nombre, su género y su voz, un
protagonista fijo que no depende de quien juega, el modo narrador, los huecos {rol} y {nombre}, el comprobador del editor
y del juego, y las misiones de serie, que se leen y suenan como antes."""
import json
import os

import pygame
import pytest

from juego import genero, reparto, voces, vozgen
from juego import mundo as M
from juego.menus import Dialogo
from test_voces import _grabar

LINEAS = [["jefe", "Llegas tarde, {heroina}. Bienvenid[o|a], Dani."],
          ["heroina", "Soy {nombre} {apellido}. [jefe:Jefe|Jefa], no me esperes."],
          ["Dani", "Dani Roca nunca llega tarde."],
          ["narrador", "Fuera llueve sobre el puerto."],
          ["Narrador", "Pasa Dani Ferrer, el del bar."]]
REPARTO = [{"rol": "heroina", "nombre": "Vera", "apellido": "Luz", "genero": "m", "voz": "cris", "actor": "Una actriz"},
           {"rol": "jefe", "nombre": "Marcos", "genero": "h", "voz": "voz_07"},
           {"rol": "camarero", "nombre": "Dani Ferrer"}]
FIJO = ["Marcos: Llegas tarde, Vera. Bienvenida, Vera.", "Vera: Soy Vera Luz. Jefe, no me esperes.", "Vera: Vera Luz nunca llega tarde.",
        "Fuera llueve sobre el puerto.", "Pasa Dani Ferrer, el del bar."]
QUIENES = [("dani", "h", "Dani", "Roca", "dani"), ("cris", "m", "Cris", "Navarro", "cris"), ("propio", "m", "Lola", "Paz", "sam"),
           ("propio", "h", "Héctor", "Lázaro", "alex")]


def _mision(protagonista="heroina", **mas):
    return dict({"id": "x175", "titulo": "La de Vera", "lugar": "hospital", "protagonista": protagonista, "reparto": REPARTO,
                 "pasos": [{"tipo": "dialogo", "lineas": LINEAS}, {"tipo": "ir", "lugar": "hospital", "texto": "Ve al hospital, Dani."}]}, **mas)


def _ser(p, personaje, g, nombre, apellido, voz):
    """Quien juega pasa a ser otro: otro personaje, otro trato, otro nombre y otra voz."""
    p.j.personaje, p.j.genero, p.j.nombre, p.j.apellido, p.j.voz = personaje, g, nombre, apellido, voz
    genero.poner(g)


def _anunciado(robot, dialogo):
    """Lo que dice el lector en cada frase de la escena, como la oye quien juega."""
    app, out = robot.app, []
    app.abrir(dialogo)
    for _ in dialogo.lineas:
        out.append(genero.resolver(app.voz.registro[-1]).replace(" Pulsa Intro para continuar.", ""))
        robot.tecla(pygame.K_RETURN)
    return out


@pytest.fixture
def grabaciones(monkeypatch, tmp_path):
    carpeta = str(tmp_path / "voces")
    monkeypatch.setattr(voces, "carpeta", lambda: carpeta)
    monkeypatch.setattr(vozgen, "carpeta_generadas", lambda: str(tmp_path / "generadas"))
    for n in range(1, 6):                                   # las de la escena, y las de otros protagonistas, que no deben sonar
        for forma in ("", "@m", "@cris_m", "@sam_m", "@alex_h", "@cris"):
            _grabar(carpeta, f"x175_1_{n}{forma}")
    return carpeta


def _bases(lista):
    return [os.path.splitext(os.path.basename(r))[0] if r else None for r in lista or []]


def test_un_protagonista_fijo_se_lee_y_suena_igual_sea_quien_sea_quien_juega(robot, grabaciones):
    p = robot.nueva_partida()
    p.cfg["voces_grabadas"] = True
    m = _mision()
    vistos = set()
    for quien in QUIENES:
        _ser(p, *quien)
        lineas, grabadas = reparto.dialogo(p, m, 0, m["pasos"][0])
        assert [f"{q}: {t}" if q != "Narrador" else t for q, t in lineas] == FIJO, quien
        assert _bases(grabadas) == [f"x175_1_{n}" for n in range(1, 6)], quien          # una grabación por frase, la de la escena
        dichas = _anunciado(robot, Dialogo(robot.app, lineas, voces=None, escena=True))
        assert dichas == FIJO, quien                                                    # el lector anuncia a quien habla de verdad
        vistos.add(json.dumps([lineas, _bases(grabadas), dichas], ensure_ascii=False))
        p.mision = {"def": m, "paso": 1}                                                 # los textos de sus pasos, también
        assert p.txt(m["pasos"][1]["texto"]) == "Ve al hospital, Vera."
        assert p.txt("Hola, Dani.", m) == "Hola, Vera."
        p.mision = None
        assert p.txt("Hola, Dani.") == f"Hola, {quien[2]}."                             # fuera de la misión, quien juega
    assert len(vistos) == 1
    # nada de esta misión hay que generárselo a un personaje propio: nada le nombra
    assert vozgen.pendientes(vozgen.Personaje("Lola", "Paz", "m", "sam"), [m], {"personajes": {"Marcos": "voz_07"}, "protagonista": {"sam_m": "p"}}) == []


def test_la_escena_juega_con_su_reparto(robot, grabaciones):
    p = robot.nueva_partida()
    p.cfg["voces_grabadas"] = True
    _ser(p, "propio", "m", "Lola", "Paz", "sam")
    m = _mision(lugar=next(x for x in p.datos["misiones"] if x["id"] == "m01")["lugar"])
    p.iniciar_mision(m)
    d = robot.app.pila[-1]
    assert isinstance(d, Dialogo) and _bases(d.voces)[0] == "x175_1_1"
    assert robot.app.voz.registro[-1].startswith("Marcos: Llegas tarde, Vera. Bienvenida, Vera.")
    robot.tecla(pygame.K_RETURN)
    assert robot.app.voz.registro[-1] == "Vera: Soy Vera Luz. Jefe, no me esperes."
    robot.saltar_dialogos()
    p.mision = None


def test_con_el_jugador_de_protagonista_los_papeles_llevan_su_nombre_su_genero_y_su_voz(robot, grabaciones, monkeypatch, tmp_path):
    p = robot.nueva_partida()
    p.cfg["voces_grabadas"] = True
    m = _mision("jugador")
    _ser(p, "propio", "m", "Lola", "Paz", "sam")
    lineas, grabadas = reparto.dialogo(p, m, 0, m["pasos"][0])
    textos = [(q, genero.resolver(t)) for q, t in lineas]
    assert textos == [("Marcos", "Llegas tarde, Vera. Bienvenida, Lola."), ("Vera", "Soy Lola Paz. Jefe, no me esperes."),
                      ("Lola", "Lola Paz nunca llega tarde."), ("Narrador", "Fuera llueve sobre el puerto."),
                      ("Narrador", "Pasa Dani Ferrer, el del bar.")]               # el camarero se llama Dani y no se toca
    # lo que nombra a quien juega no viene grabado: lo dirá el lector (o la voz que se le genere); lo demás, una sola grabación
    assert _bases(grabadas) == [None, None, None, "x175_1_4", "x175_1_5"]
    _ser(p, "cris", "m", "Cris", "Navarro", "cris")
    assert _bases(reparto.dialogo(p, m, 0, m["pasos"][0])[1]) == ["x175_1_1@cris_m", "x175_1_2@cris", "x175_1_3@cris_m", "x175_1_4", "x175_1_5"]
    # al generar las voces de un personaje propio, cada papel con la suya
    motor = tmp_path / "motor"
    motor.mkdir()
    (motor / "voz_07.safetensors").write_bytes(b"")
    monkeypatch.setattr(vozgen, "carpeta_voces_motor", lambda: str(motor))
    rep = {"personajes": {"Encarna": "voz_e"}, "protagonista": {"sam_m": "prota_sam_m", "cris_m": "prota_cris_m"}}
    pend = vozgen.pendientes(vozgen.Personaje("Lola", "Paz", "m", "sam"), [m], rep)
    assert [(os.path.basename(a), v, t) for a, v, t, _ in pend] == [
        ("x175_1_1.ogg", "voz_07", "Llegas tarde, Vera. Bienvenida, Lola."),       # el jefe, con la voz de su papel
        ("x175_1_2.ogg", "prota_cris_m", "Soy Lola Paz. Jefe, no me esperes."),    # la heroína, con la de Cris en femenino
        ("x175_1_3.ogg", "prota_sam_m", "Lola Paz nunca llega tarde.")]            # quien juega, con la suya


def test_un_papel_que_sale_de_un_personaje_toma_su_nombre_su_genero_y_su_voz(robot):
    p = robot.nueva_partida()
    e = reparto.de_partida(p, {"id": "y", "protagonista": "ella", "reparto": [{"rol": "ella", "personaje": "cris", "genero": "m"}], "pasos": []})
    cris = next(x for x in p.datos["personajes"] if x["id"] == "cris")
    assert e.prota["nombre"] == cris["nombre"] and e.prota["apellido"] == cris["apellido"] and e.prota["voz"] == "cris"
    assert e.quien("protagonista") == cris["nombre"] and e.texto("{protagonista}, Dani") == f"{cris['nombre']} {cris['apellido']}, {cris['nombre']}"
    assert e.voz_de("ella") == ("cris", "m")


def test_los_huecos_de_rol_y_de_nombre():
    m = {"id": "z", "protagonista": "yo", "reparto": [{"rol": "yo", "nombre": "Ada", "apellido": "Sol", "genero": "m"},
                                                     {"rol": "socio", "nombre": "Bruno", "genero": "h"}], "pasos": []}
    e = reparto.Escena(m)
    assert e.texto("{socio} saluda a {nombre}, {apellido}: {protagonista}.") == "Bruno saluda a Ada, Sol: Ada Sol."
    assert e.texto("[socio:Él|Ella] está list[socio:o|a]; tú, list[o|a].") == "Él está listo; tú, lista."
    assert e.texto("{otro} y {0}") == "{otro} y {0}"                                   # lo que no es del reparto, tal cual
    # con quien juega de protagonista, sus huecos llevan su nombre
    m["protagonista"] = "jugador"
    e = reparto.Escena(m)
    cambio = lambda t: t.replace("Dani Roca", "Lola Paz").replace("Dani", "Lola")
    assert e.texto("{socio} saluda a {nombre} {apellido}.", cambio) == "Bruno saluda a Lola Paz."
    assert e.quien("socio", cambio) == "Bruno" and e.quien("protagonista", cambio) == "Lola" and e.quien("Dani", cambio) == "Lola"


def test_el_modo_narrador_no_depende_de_quien_juega(robot, grabaciones):
    p = robot.nueva_partida()
    p.cfg["voces_grabadas"] = True
    m = {"id": "x175", "protagonista": "narrador", "reparto": REPARTO[1:],
         "pasos": [{"tipo": "dialogo", "lineas": [["narrador", "Dani entra en el bar."], ["jefe", "[jefe:Cansado|Cansada] estoy."],
                                                  ["Dani", "Hola."], ["camarero", "¿Qué te pongo?"], ["Narrador", "Llueve."]]}]}
    vistos = set()
    for quien in QUIENES:
        _ser(p, *quien)
        lineas, grabadas = reparto.dialogo(p, m, 0, m["pasos"][0])
        vistos.add(json.dumps([lineas, _bases(grabadas)], ensure_ascii=False))
    assert len(vistos) == 1
    lineas, grabadas = json.loads(vistos.pop())
    assert lineas == [["Narrador", "Dani entra en el bar."], ["Marcos", "Cansado estoy."], ["Dani", "Hola."],
                      ["Dani Ferrer", "¿Qué te pongo?"], ["Narrador", "Llueve."]]
    assert grabadas == [f"x175_1_{n}" for n in range(1, 6)]
    assert reparto.Escena(m).quien("narrador") == "Narrador"


def test_el_comprobador_avisa_de_lo_que_falta(robot, monkeypatch, tmp_path, datos_de_serie):
    malo = {"id": "mal", "titulo": "Mal", "lugar": "hospital", "protagonista": "heroe", "reparto": [
        {"rol": "jefe", "nombre": "Marcos", "genero": "x"}, {"nombre": "Sin rol"}, {"rol": "jefe", "nombre": "Otro"},
        {"rol": "Con Espacios", "nombre": "A"}, {"rol": "mudo"}, {"rol": "jugador", "nombre": "B"}, {"rol": "hijo", "personaje": "no_existe"}],
        "pasos": [{"tipo": "dialogo", "lineas": [["villano", "Hola, {jefe} y {fantasma}."], ["jefe", "[nadie:o|a]"], ["Encarna", "Esto vale."]]}]}
    errores, _ = reparto.problemas(malo, robot.app.datos)
    texto = " | ".join(errores)
    for esperado in ("protagonista «heroe» no está en el reparto", "el género tiene que ser h", "papel 2 del reparto no tiene identificador",
                     "dos papeles con el mismo identificador", "solo puede llevar minúsculas", "«mudo»: falta el nombre",
                     "está reservado", "no existe el personaje", "la dice «villano», que no está en el reparto",
                     "el hueco {fantasma} no es ningún papel", "la marca de género de «nadie»"):
        assert esperado in texto, (esperado, texto)
    assert "Encarna" not in texto and "{jefe}" not in texto                          # un nombre suelto y un papel declarado, bien
    bueno = _mision()
    assert reparto.problemas(bueno) == ([], [])
    # una escena con narrador no tiene protagonista
    errores, avisos = reparto.problemas(dict(bueno, protagonista="narrador"))
    assert any("{nombre} es el protagonista" in e for e in errores) and any("[rol:o|a]" in a for a in avisos)
    narrada = dict(bueno, protagonista="narrador", pasos=[{"tipo": "dialogo", "lineas": [["protagonista", "Hola."]]}])
    assert any("la dice el protagonista" in e for e in reparto.problemas(narrada)[0])
    # el editor lo dice al comprobar el mod (con las frases y los papeles como los edita)
    from editor import modelo
    mod = modelo.Mod()
    mod.info = {"nombre": "Reparto", "autor": "Yo"}
    mod.secciones["misiones"].append(modelo.desempaquetar("mision", malo))
    errores_editor, _ = modelo.comprobar(mod, modelo.Catalogo())
    assert any("«villano», que no está en el reparto" in e for e in errores_editor)
    # y el juego, al cargar el mod: lo apunta entre los problemas de los mods, y lo carga igual
    with open(tmp_path / "reparto.json", "w", encoding="utf-8") as f:
        json.dump({"info": {"nombre": "Reparto"}, "misiones": [malo]}, f, ensure_ascii=False)
    from juego import rutas
    monkeypatch.setattr(rutas, "MODS", str(tmp_path))
    datos = M.cargar_datos()
    assert any(e.startswith("reparto.json: ") and "«villano»" in e for e in datos["errores_mods"])
    assert any(x["id"] == "mal" for x in datos["misiones"])


def test_el_editor_acepta_elenco_y_punto_de_vista():
    from editor import modelo
    d = modelo.desempaquetar("mision", {"id": "a", "punto_de_vista": "ella", "elenco": [{"rol": "ella", "nombre": "Ada"}], "pasos": []})
    assert d["protagonista"] == "ella" and d["reparto"] == [{"rol": "ella", "nombre": "Ada"}] and "_extra" not in d
    assert modelo.empaquetar("mision", d)["reparto"] == [{"rol": "ella", "nombre": "Ada"}]
    e = reparto.Escena({"id": "a", "punto_de_vista": "ella", "elenco": [{"rol": "ella", "nombre": "Ada", "genero": "m"}]})
    assert e.vista == "ella" and e.texto("Hola, Dani, list[o|a].") == "Hola, Ada, lista."


@pytest.fixture(scope="module")
def wxapp():
    wx = pytest.importorskip("wx")
    app = wx.App.Get() or wx.App(False)
    wx.HelpProvider.Set(wx.SimpleHelpProvider())
    yield app


def test_el_formulario_ofrece_los_papeles_declarados(wxapp):
    import wx
    from editor import modelo
    from editor.accesibilidad.revision_teclado import informe, revisar_teclado
    from editor.formulario import DialogoFormulario
    cat, mod = modelo.Catalogo(), modelo.Mod()
    marco = wx.Frame(None)
    mision = modelo.desempaquetar("mision", _mision())
    dm = DialogoFormulario(marco, "mision", mision, cat, mod)
    assert [v for v, _ in dm._opciones(dict(t="papel"))] == ["jugador", "narrador", "heroina", "jefe", "camarero"]
    assert not [x for x in revisar_teclado(dm) if not x.aviso], informe(revisar_teclado(dm))
    dp = DialogoFormulario(dm, "paso", mision["pasos"][0], cat, mod)
    dl = DialogoFormulario(dp, "linea", {"quien": "jefe", "texto": "Hola."}, cat, mod)
    combo = dl.controles["quien"]
    assert isinstance(combo, wx.ComboBox) and combo.GetValue() == "Marcos, papel jefe"
    assert "Vera, papel heroina" in combo.GetStrings() and "Narrador" in combo.GetStrings()
    combo.SetValue("Vera, papel heroina")
    assert dl._recoger(True) is None and dl.datos["quien"] == "heroina"          # se guarda el rol
    combo.SetValue("La tía Encarna")
    assert dl._recoger(True) is None and dl.datos["quien"] == "La tía Encarna"   # y un nombre suelto, como siempre
    assert "Papeles de esta misión" in combo.GetHelpText()
    for d in (dl, dp, dm):
        d.Destroy()
    dpapel = DialogoFormulario(marco, "papel", {}, cat, mod)
    assert dpapel._recoger(True)[0] == "rol" and all(dpapel.controles[k].GetHelpText() for k in dpapel.controles)
    dpapel.Destroy()
    marco.Destroy()


def _antes(p, m, k, paso):
    """Lo que hacía el juego con un paso de diálogo antes del reparto: el nombre de quien juega en lo escrito para Dani, y
    la grabación de cada frase según su personaje, su trato y su voz."""
    return ([(p.txt_jugador(q), p.txt_jugador(tx)) for q, tx in paso["lineas"]],
            voces.de_dialogo(m["id"], k, paso["lineas"], p.j, p=p) if p.voces_activas() else None)


def _dialogo_comparable(dialogo):
    """Las frases diferidas se envuelven en una instancia distinta en cada lectura.
    Compara la petición completa (voz, idioma, texto, ruta y caché) sin esperar a la síntesis."""
    from juego.voces_protagonista import Frase
    texto, grabaciones = dialogo
    if grabaciones is None:
        return texto, None
    return texto, [(Frase, f.peticion.frase) if isinstance(f, Frase) else f for f in grabaciones]


def _escena_del_anillo(base, paso, trato):
    """El texto de serie ya incluye el anillo. Se silencian las tres voces de la versión del pagaré."""
    texto, audio = base
    if paso == 4:
        assert len(texto) == 5 and "anillo" in texto[2][1]
        return texto, (audio[:2] + [None] * 3 if audio else None)
    # Encarna da una instrucción nueva antes de la última frase de Pilar, que conserva su voz.
    assert paso == 5 and [quien for quien, _ in texto] == ["Pilar", "Encarna", "Pilar"]
    familiar = "abuelo" if trato == "h" else "abuela"
    aviso = f"Tu {familiar} te dejó el anillo. Cuando termines aquí, busca el anillo rúnico del tiempo en el móvil."
    return texto[:2] + [("Encarna", aviso)] + texto[2:], (audio[:2] + [None] + audio[2:] if audio else None)


def test_las_misiones_de_serie_y_los_mods_de_serie_se_leen_y_suenan_como_antes(robot):
    p = robot.nueva_partida()
    p.cfg["voces_grabadas"] = True
    misiones = p.datos["misiones"]
    assert not [m["id"] for m in misiones if reparto.declara(m) or any(reparto.declara(m, x) for x in m.get("pasos", []))]
    assert not [e for m in misiones for e in reparto.problemas(m, p.datos)[0]]
    elegidas = [m for m in misiones if m["id"] in ("m01", "m02", "m05", "m10", "oc01", "rv01", "rv02", "nc00", "nc01", "di01", "di02", "pa01")]
    assert {"m01", "oc01", "rv01", "nc00", "nc01", "di01"} <= {m["id"] for m in elegidas}
    comparadas = 0
    for quien in QUIENES:
        _ser(p, *quien)
        for m in elegidas:
            for k, paso in enumerate(m.get("pasos", [])):
                if paso.get("tipo") != "dialogo":
                    continue
                esperado = _dialogo_comparable(_antes(p, m, k, paso))
                if m["id"] == "nc00" and k in (4, 5):
                    assert _dialogo_comparable(reparto._dialogo_base(p, m, k, paso)) == esperado, (quien, m["id"], k)
                    esperado = _escena_del_anillo(esperado, k, p.j.genero)
                assert _dialogo_comparable(reparto.dialogo(p, m, k, paso)) == esperado, (quien, m["id"], k)
                p.mision = {"def": m, "paso": k}
                assert [p.txt(t) for _, t in paso["lineas"]] == [p.txt_jugador(t) for _, t in paso["lineas"]]
                p.mision = None
                comparadas += 1
    assert comparadas >= 20
    # y el guion de voces no cambia: ni reparto en la cabecera ni otras formas
    g = voces.guion([m for m in elegidas if m["id"] == "m01"], "Serie")
    assert "Protagonista" not in g and "Reparto" not in g and "Esta frase cambia con el protagonista" in g


def test_el_guion_presenta_el_reparto(monkeypatch, tmp_path):
    monkeypatch.setattr(voces, "carpeta", lambda: str(tmp_path / "voces"))
    g = voces.guion([_mision()], "Mod")
    assert "Protagonista fijo: Vera." in g and "  heroina: Vera Luz, en femenino, lo graba Una actriz." in g
    assert "x175_1_1\nMarcos: Llegas tarde, Vera. Bienvenida, Vera.\n\n" in g             # como se oye, y sin otras formas
    assert "Esta frase cambia con el protagonista" not in g
    g = voces.guion([_mision("jugador")], "Mod")
    assert "Protagonista: quien juega." in g and "Esta frase cambia con el protagonista" in g
