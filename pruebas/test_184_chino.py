"""Idiomas (1.8.4): el chino simplificado (PR 95), que llega como componente para la 1.8.3 y viene de serie desde la 1.8.4.

Lo mismo que el ruso y el polaco: el catálogo entero y sin textos que ya no existen, los mismos huecos que el español,
la clave de delante del «=» intacta, las marcas de género con dos formas, «Dani» en latino y con algo que no sea letra a
cada lado (el juego lo busca con \\bDani\\b, y para Python un carácter chino también es letra), las letras de las teclas
en latino, ninguna orden de Windows traducida, el .bat del instalador igual que en español, los mods en chino y las
guías con las mismas etiquetas que las inglesas. La edición comunitaria declara aparte su cobertura parcial,
con inventarios exactos de traducciones pendientes y el manual inglés como referencia para sus funciones nuevas.
"""
from html.parser import HTMLParser
import json
import os
import re
import string
import subprocess
import sys

from juego import i18n

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "herramientas", "i18n"))
MARCA = re.compile(r"\[([^\[\]|]*)\|([^\[\]|]*)\]")
GUIAS = ("manual", "teclas", "cambiar_sonidos", "editor_mods", "servidor")
GENERADOS = re.compile(r"<!-- (TECLAS|ORDENES|OPCIONES):INICIO -->.*?<!-- \1:FIN -->", re.S)       # los rehace la compilación
ENTORNO = dict(os.environ, PUERTOBRAVO_IDIOMA="zh", PYTHONIOENCODING="utf-8", SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
               PYGAME_HIDE_SUPPORT_PROMPT="1")


def _leer(*ruta):
    return json.load(open(os.path.join(RAIZ, *ruta), encoding="utf-8"))


def _catalogo():
    return _leer("data", "idiomas", "zh", "textos.json")["textos"]


def _huecos(t):
    return {f for _, f, _, _ in string.Formatter().parse(t) if f is not None}


def _en_chino(codigo):
    r = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, env=ENTORNO, capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert r.returncode == 0, r.stderr[-3000:]
    return r.stdout.strip().splitlines()


def _firma_json(valor):
    import hashlib
    return hashlib.sha256(json.dumps(valor, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode("utf-8")).hexdigest()


def _edicion_comunitaria():
    # En las fuentes no hace falta el marcador del ejecutable. La edición oficial
    # mantiene sus comprobaciones completas, sin esta lista de cobertura parcial.
    import juego
    return getattr(juego, "VERSION_BASE", juego.VERSION) != juego.VERSION


def _contrato_comunidad():
    import juego
    contrato = _leer("pruebas", "datos", "chino_comunidad_18111.json")
    assert contrato["version"] == juego.VERSION
    assert contrato["version_base"] == juego.VERSION_BASE
    return contrato


def _comprobar_catalogo_comunidad(cat, origen, contrato):
    """Cobertura parcial explícita: cualquier cambio necesita otra revisión."""
    añadidas = contrato["adiciones_revisadas"]
    assert {k: cat.get(k) for k in añadidas} == añadidas
    oficial = {k: v for k, v in cat.items() if k not in añadidas}
    assert len(oficial) == contrato["cantidad_oficial"]
    assert _firma_json(oficial) == contrato["firma_catalogo_oficial"]
    assert sorted(set(cat) - set(origen)) == contrato["claves_antiguas_conservadas"]
    assert sorted(k for k in origen if not cat.get(k)) == contrato["comunidad_sin_traducir"]


def _manual_servicios(ingles, chino):
    """Verifica las nuevas secciones por separado sin tocar el inventario de la última publicación."""
    import hashlib
    revisadas = _leer("pruebas", "datos", "manual_servicios_urbanos.json")
    secciones = {
        "viajes-y-reparaciones": set(),
        "nucleo-contactos-turnos": set(),
        "vuelo-viajes-nucleo": set(),
        "festival-mundo": {"patrocinios-juegos"},
        "fauna-y-reciclaje": set(),
        "cuaderno-campo": set(),
        "regreso-aurora": set(),
        "servicios-y-riesgos": set(),
        "ciudad-viva": set(),
        "habitats": set(),
        "industrias-locales": set(),
        "redes-urbanas": set(),
        "maquinas-limpieza": {"turnos-municipales", "galerias-saneamiento"},
        "aparatos-casa": {"productos-casa", "fabricas-alimentos"},
    }
    assert revisadas.keys() == secciones.keys()
    for clave, anclas in secciones.items():
        patron = r'<section id="' + re.escape(clave) + r'">.*?</section>'
        textos = []
        referencia = None
        for idioma, pagina in (("en", ingles), ("zh", chino)):
            bloques = re.findall(patron, pagina, re.S)
            assert len(bloques) == 1, (clave, idioma)
            texto = bloques[0]
            assert hashlib.sha256(texto.encode("utf-8")).hexdigest() == revisadas[clave][idioma]
            doc = _Documento()
            doc.feed(texto)
            assert doc.ids == anclas | {clave}
            if referencia is None:
                referencia = doc.etiquetas
            assert doc.etiquetas == referencia, (clave, idioma)
            textos.append(pagina.replace(texto, "", 1))
        ingles, chino = textos
    return ingles, chino


def _comprobar_manual_comunidad(ingles, chino, contrato):
    """Conserva la base oficial y comprueba aparte cada bloque comunitario revisado."""
    ingles, chino = _manual_servicios(ingles, chino)
    manual = contrato["manual"]
    aviso = manual["aviso_chino_exacto"]
    assert chino.count(aviso) == 1
    base_china = chino.replace(aviso, "", 1)
    parrafos = manual["parrafos_chinos_comunidad_exactos"]
    assert parrafos and len(parrafos) == len(set(parrafos))
    for parrafo in parrafos:
        assert re.fullmatch(r'<p(?: id="[a-z0-9-]+")?>.*</p>', parrafo, re.S)
        assert base_china.count(parrafo) == 1
        base_china = base_china.replace(parrafo, "", 1)
    bloques = manual["bloques_chinos_comunidad_revisados"]
    assert bloques and len({b["id"] for b in bloques}) == len(bloques)
    for bloque in bloques:
        ident, texto = bloque["id"], bloque["html_exacto"]
        assert bloque["revision"].strip()
        assert texto.startswith(f'<section id="{ident}">') and texto.endswith("</section>")
        assert base_china.count(texto) == 1
        patron = r'<section id="' + re.escape(ident) + r'">.*?</section>'
        equivalentes = re.findall(patron, ingles, re.S)
        assert len(equivalentes) == 1
        en, zh = _Documento(), _Documento()
        en.feed(equivalentes[0])
        zh.feed(texto)
        assert en.etiquetas == zh.etiquetas
        ids = {ident}
        if ident == "radar-cesta":
            ids.update(['alienigenas-grupo', 'aseos-contactos', 'atraque', 'inicio-prision', 'inodoro-orbital', 'titulares-negocios', 'vehiculos-inventario', 'vida-espiritual', 'visitas-monteferro'])
        if ident == "community-next-controls":
            ids.update({"community-next-core", "community-next-interiors"})
        assert en.ids == zh.ids == ids
        base_china = base_china.replace(texto, "", 1)
    base = _Documento()
    base.feed(GENERADOS.sub("", base_china))
    assert len(base.etiquetas) == manual["cantidad_etiquetas_oficial"]
    assert _firma_json(base.etiquetas) == manual["firma_etiquetas_oficial"]
    comunidad = _Documento()
    comunidad.feed(GENERADOS.sub("", ingles))
    assert _firma_json(comunidad.etiquetas) == manual["firma_etiquetas_ingles_comunidad"]
    assert sorted(comunidad.ids - set(manual["ids_oficiales"])) == manual["secciones_comunitarias_ingles"]
    import html
    titulos = [[n, html.unescape(re.sub(r"<[^>]+>", "", t)).strip()]
               for n, t in re.findall(r"<(h[1-6])\b[^>]*>(.*?)</\1>", ingles, re.S)]
    assert [t for t in titulos if t not in manual["titulos_oficiales"]] == manual["titulos_comunitarios_ingles"]


def test_las_omisiones_comunitarias_usan_el_texto_original(monkeypatch):
    """No se presenta la cobertura parcial como una traducción completa."""
    if not _edicion_comunitaria():
        import pytest
        pytest.skip("La cobertura parcial solo corresponde a la edición comunitaria")
    contrato = _contrato_comunidad()
    anterior = i18n.actual()
    try:
        with monkeypatch.context() as entorno:
            entorno.setenv("PUERTOBRAVO_IDIOMA", "zh")
            assert i18n.cargar("zh") == "zh"
            for texto in contrato["ejemplos_sin_traducir"]:
                assert texto in contrato["comunidad_sin_traducir"]
                assert texto not in i18n.catalogo("zh")
                assert i18n.tr(texto) == texto
                assert i18n.en_idioma(texto, "zh") == texto
            for texto, traducido in contrato["adiciones_revisadas"].items():
                assert i18n.tr(texto) == traducido
    finally:
        i18n.cargar(anterior)


def test_el_chino_esta_completo_sin_textos_de_mas_y_se_reconoce():
    import fusionar
    cat = _catalogo()
    origen = _leer("traduccion", "origen.json")
    trabajo = _leer("traduccion", "zh", "zh.json")
    assert trabajo["textos"] == cat
    if _edicion_comunitaria():
        _comprobar_catalogo_comunidad(cat, origen, _contrato_comunidad())
    else:
        assert set(cat) <= set(origen), [k for k in cat if k not in origen][:5]
        try:                                                           # lo nuevo de la versión en preparación se traduce al final
            hecho = json.loads(subprocess.run(["git", "show", "HEAD:traduccion/origen.json"], cwd=RAIZ, capture_output=True,
                                              encoding="utf-8", check=True).stdout)
        except (OSError, subprocess.CalledProcessError, ValueError):
            hecho = origen
        faltan = [k for k in origen if k in hecho and not cat.get(k)]
        assert not faltan, f"{len(faltan)} textos sin traducir: {faltan[:10]}"
    assert not [k for k, v in cat.items() if fusionar.problema(k, v)]
    assert _leer("data", "idiomas", "zh", "idioma.json")["variante"] == "zh-CN"
    assert i18n.disponibles().get("zh") == "简体中文"
    assert i18n.nombre_en("zh", "es") == "chino simplificado (简体中文)" and i18n.nombre_en("zh", "zh") == "简体中文"
    if cat.get("chino simplificado") and i18n.catalogo("en").get("chino simplificado"):
        assert i18n.nombre_en("zh", "en") == i18n.catalogo("en")["chino simplificado"] + " (简体中文)"


def test_cada_traduccion_china_vale_en_el_juego():
    malos = []
    for k, v in _catalogo().items():
        if _huecos(v) - _huecos(k) - {"o", "a", "e", "os", "as", "h", "p"}:      # h y p: {h:他|她} y {p:他|她}, de los hijos y la pareja
            malos.append(("hueco", k))
        if re.findall(r"%[sd]", k.replace("%%", "")) != re.findall(r"%[sd]", v.replace("%%", "")):
            malos.append(("%", k))
        m = re.match(r"^([a-z_0-9]+)=", k)
        if m and not v.startswith(m.group(1) + "="):
            malos.append(("clave", k))
        if any("|" in b and not MARCA.fullmatch(b) for b in re.findall(r"\[[^\[\]]*\]", v)):
            malos.append(("género", k))
        if re.search(r"\bDani\b", k) and (not re.search(r"\bDani\b", v) or len(re.findall(r"\bDani\b", v)) != v.count("Dani")):
            malos.append(("Dani", k))
        if "达尼" in v and "达尼亚" not in v:
            malos.append(("Dani transcrito", k))
        if "Dani Roca" in k and "Dani Roca" not in v:
            malos.append(("Dani Roca", k))
    assert not malos, malos[:10]


def test_las_teclas_van_en_latino():
    cat = _catalogo()
    for es, letra in (("Mayúsculas O", "O"), ("Mayúsculas H", "H"), ("Mayúsculas W", "W"), ("F1", "F1"), ("F7 y F8", "F8"), ("A y D", "D"),
                      ("Control G", "G"), ("Escape", "Esc"), ("Inicio", "Home"), ("Fin", "End"), ("Tab", "Tab")):
        assert re.search(r"(?<![A-Za-z])" + letra + r"(?![a-z])", cat[es]), (es, cat[es])
    textos = "".join(v for k, v in cat.items() if re.search(r"\b(Escape|Intro|Espacio|Retroceso)\b", k))
    for mal in ("逃跑键", "介绍键", "太空", "宇宙", "后坐"):          # huida, presentación, espacio exterior, retroceso de un arma
        assert mal not in textos
    assert cat["{v}. {mod}, mantenido, más {nombre_boton}: {v2}."].startswith("{v}. ")        # la guía de teclas parte por «. »


def test_ninguna_orden_de_windows_ni_nombre_de_archivo_se_traduce():
    from marcar import es_orden_windows
    cat = _catalogo()
    assert not [k for k in cat if es_orden_windows(k)]
    archivo = re.compile(r"[\w\-]+\.(?:exe|bat|json|txt|log|zip|conf|pbm)\b")
    assert not [k for k, v in cat.items() if any(a not in v for a in archivo.findall(k))]
    temas = [k for k in cat if "trabajo_duro" in k]                    # los nombres internos de los temas, en latino
    assert temas and all("tiempo" in cat[k] and "trabajo_duro" in cat[k] for k in temas)


def test_el_instalador_no_traduce_nada_de_windows(tmp_path):
    from juego import actualizador as A
    textos = {}
    antiguo = os.environ.get("PUERTOBRAVO_IDIOMA")
    try:
        for cod in ("es", "zh"):
            os.environ["PUERTOBRAVO_IDIOMA"] = cod
            i18n.cargar(cod)
            assert i18n.actual() == cod
            prog, nueva = tmp_path / cod / "prog", tmp_path / cod / "actualizacion" / "nueva"
            prog.mkdir(parents=True)
            nueva.mkdir(parents=True)
            (nueva / "PuertoBravo.exe").write_bytes(b"exe")
            bat = A.escribir_instalador(str(nueva), str(prog), pid=1, version="1.8.4")
            textos[cod] = open(bat, encoding="utf-8").read().replace(str(tmp_path / cod), "<RAIZ>")
    finally:
        if antiguo is None:
            os.environ.pop("PUERTOBRAVO_IDIOMA", None)
        else:
            os.environ["PUERTOBRAVO_IDIOMA"] = antiguo
        i18n.cargar("es")
    assert textos["zh"] == textos["es"]


def test_el_juego_arranca_en_chino_y_abre_sus_guias():
    assert _en_chino(
        "from juego import i18n, mundo\n"
        "d = mundo.cargar_datos()\n"
        "print(i18n.actual()); print(i18n.tr('Opciones')); print(i18n.tr('Dani'))\n"
        "print(all(i18n.doc(g).endswith('_zh.html') for g in " + repr(GUIAS) + "))\n"
        "print(i18n.doc('novedades').endswith('novedades_zh.html'))\n"
        "from juego import menus_juego\n"
        "print('zh' in i18n.disponibles())\n"
    ) == ["zh", "选项", "Dani", "True", "True", "True"]


def test_las_novedades_en_chino_estan_y_al_dia():
    """Desde la 1.8.5 (PR 104) las novedades se escriben también en chino, y el juego en chino las lee en chino. Llevan
    la misma última versión que las españolas, con el mismo número de puntos."""
    zh = open(os.path.join(RAIZ, "data", "docs", "novedades_zh.html"), encoding="utf-8").read()
    es = open(os.path.join(RAIZ, "data", "docs", "novedades_es.html"), encoding="utf-8").read()

    def ultima(t):
        encabezado = t.split("<h2>", 1)[1].split("</h2>", 1)[0]
        return re.search(r"\d+(?:\.\d+){2,3}", encabezado).group(0)

    def puntos(t):
        return t.split("<h2>")[1].count("<li>")
    assert ultima(zh) == ultima(es)
    assert puntos(zh) == puntos(es), "lo nuevo de la última versión, igual en chino que en español"
    if _edicion_comunitaria():
        import juego
        assert ultima(zh) == juego.VERSION
        # La entrada comunitaria no sustituye las novedades completas del autor.
        def puntos_oficiales(t):
            for apartado in t.split("<h2>")[1:]:
                titulo = apartado.split("</h2>", 1)[0]
                version = re.search(r"\d+(?:\.\d+){2,3}", titulo)
                if version and version.group(0) == juego.VERSION_BASE:
                    return apartado.count("<li>")
            return 0
        assert puntos_oficiales(zh) == puntos_oficiales(es) > 20
    assert "达尼" not in zh.replace("达尼亚", "")


def test_la_entrada_comunitaria_actual_conserva_paridad_y_el_historial():
    """Current release, published upstream and every retained entry stay explicit."""
    if not _edicion_comunitaria():
        import pytest
        pytest.skip("La entrada comunitaria solo corresponde a esa edición")
    import hashlib
    import juego
    contract = _contrato_comunidad()
    expected = [juego.VERSION, "1.8.10.18", "1.8.10.17", "1.8.10.16", "1.8.10.15", "1.8.10.14", "1.8.10.13", "1.8.10.12", "1.8.10.11", "1.8.10.10", "1.8.10.9", "1.8.10.8", "1.8.10.7", "1.8.10.6", "1.8.10.5", "1.8.10.4", "1.8.10.3", "1.8.10.2", "1.8.10.1", "1.8.7.3", "1.8.7.2", "1.8.7.1", "1.8.6.1", "1.8.5.8", "1.8.5.7", "1.8.5.6", "1.8.5.5",
                "1.8.5.4", "1.8.5.3", "1.8.5.2", "1.8.5.1", juego.VERSION_BASE, "1.8.10", "1.8.9", "1.8.8", "1.8.7", "1.8.6", "1.8.5"]
    counts = {"1.8.6.1": 18, "1.8.5.8": 2, "1.8.5.7": 6, "1.8.5.6": 25, "1.8.5.5": 4,
              "1.8.5.4": 5, "1.8.5.3": 5, "1.8.5.2": 11}
    actual = contract["novedades_comunidad_actual"]
    assert actual["version"] == juego.VERSION
    publicada = _leer("pruebas", "datos", "chino_comunidad_1871.json")["novedades_comunidad_actual"]
    assert publicada["version"] == "1.8.7.1" and publicada["id"] == "community-next-unreleased"
    publicada_1872 = _leer("pruebas", "datos", "chino_comunidad_1872.json")["novedades_comunidad_actual"]
    assert publicada_1872["version"] == "1.8.7.2" and publicada_1872["id"] == "community-next-unreleased"
    publicada_1873 = _leer("pruebas", "datos", "chino_comunidad_1873.json")["novedades_comunidad_actual"]
    assert publicada_1873["version"] == "1.8.7.3" and publicada_1873["id"] == "community-next-unreleased"
    publicada_181018 = _leer("pruebas", "datos", "chino_comunidad_181018.json")["novedades_comunidad_actual"]
    assert publicada_181018["version"] == "1.8.10.18" and publicada_181018["id"] == "community-next-unreleased"
    publicada_181017 = _leer("pruebas", "datos", "chino_comunidad_181018.json")["novedades_comunidad_actual"]
    assert publicada_181017["version"] == "1.8.10.17" and publicada_181017["id"] == "community-next-unreleased"
    publicada_181016 = _leer("pruebas", "datos", "chino_comunidad_181016.json")["novedades_comunidad_actual"]
    assert publicada_181016["version"] == "1.8.10.16" and publicada_181016["id"] == "community-next-unreleased"
    publicada_181015 = _leer("pruebas", "datos", "chino_comunidad_181015.json")["novedades_comunidad_actual"]
    assert publicada_181015["version"] == "1.8.10.15" and publicada_181015["id"] == "community-next-unreleased"
    publicada_181014 = _leer("pruebas", "datos", "chino_comunidad_181014.json")["novedades_comunidad_actual"]
    assert publicada_181014["version"] == "1.8.10.14" and publicada_181014["id"] == "community-next-unreleased"
    publicada_181013 = _leer("pruebas", "datos", "chino_comunidad_181013.json")["novedades_comunidad_actual"]
    assert publicada_181013["version"] == "1.8.10.13" and publicada_181013["id"] == "community-next-unreleased"
    publicada_181012 = _leer("pruebas", "datos", "chino_comunidad_181012.json")["novedades_comunidad_actual"]
    assert publicada_181012["version"] == "1.8.10.12" and publicada_181012["id"] == "community-next-unreleased"
    publicada_181011 = _leer("pruebas", "datos", "chino_comunidad_181011.json")["novedades_comunidad_actual"]
    assert publicada_181011["version"] == "1.8.10.11" and publicada_181011["id"] == "community-next-unreleased"
    publicada_181010 = _leer("pruebas", "datos", "chino_comunidad_181010.json")["novedades_comunidad_actual"]
    assert publicada_181010["version"] == "1.8.10.10" and publicada_181010["id"] == "community-next-unreleased"
    publicada_18109 = _leer("pruebas", "datos", "chino_comunidad_18109.json")["novedades_comunidad_actual"]
    assert publicada_18109["version"] == "1.8.10.9" and publicada_18109["id"] == "community-next-unreleased"
    publicada_18108 = _leer("pruebas", "datos", "chino_comunidad_18108.json")["novedades_comunidad_actual"]
    assert publicada_18108["version"] == "1.8.10.8" and publicada_18108["id"] == "community-next-unreleased"
    publicada_18107 = _leer("pruebas", "datos", "chino_comunidad_18107.json")["novedades_comunidad_actual"]
    assert publicada_18107["version"] == "1.8.10.7" and publicada_18107["id"] == "community-next-unreleased"
    publicada_18106 = _leer("pruebas", "datos", "chino_comunidad_18106.json")["novedades_comunidad_actual"]
    assert publicada_18106["version"] == "1.8.10.6" and publicada_18106["id"] == "community-next-unreleased"
    publicada_18105 = _leer("pruebas", "datos", "chino_comunidad_18105.json")["novedades_comunidad_actual"]
    assert publicada_18105["version"] == "1.8.10.5" and publicada_18105["id"] == "community-next-unreleased"
    publicada_18104 = _leer("pruebas", "datos", "chino_comunidad_18104.json")["novedades_comunidad_actual"]
    assert publicada_18104["version"] == "1.8.10.4" and publicada_18104["id"] == "community-next-unreleased"
    publicada_18103 = _leer("pruebas", "datos", "chino_comunidad_18103.json")["novedades_comunidad_actual"]
    assert publicada_18103["version"] == "1.8.10.3" and publicada_18103["id"] == "community-next-unreleased"
    publicada_18102 = _leer("pruebas", "datos", "chino_comunidad_18102.json")["novedades_comunidad_actual"]
    assert publicada_18102["version"] == "1.8.10.2" and publicada_18102["id"] == "community-next-unreleased"
    publicada_18101 = _leer("pruebas", "datos", "chino_comunidad_18101.json")["novedades_comunidad_actual"]
    assert publicada_18101["version"] == "1.8.10.1" and publicada_18101["id"] == "community-next-unreleased"
    estructura_1872 = None
    estructura_actual = None
    for idioma in ("en", "es", "zh"):
        text = open(os.path.join(RAIZ, "data", "docs", f"novedades_{idioma}.html"),
                    encoding="utf-8").read()
        assert '<h2 class="development-preview">' not in text
        parts = text.split("<h2>")[1:]
        versions = [re.search(r"\d+(?:\.\d+){2,3}", p.split("</h2>", 1)[0]).group(0)
                    for p in parts[:len(expected)]]
        assert versions == expected
        # Las anclas internas publicadas siguen perteneciendo al bloque de 1.8.7.1.
        assert re.findall(r'\bid="(community-[^"]+)"', text) == [
            "community-next-unreleased", "community-181018", "community-181017", "community-181016", "community-181015", "community-181014", "community-181013", "community-181012", "community-181011", "community-181010", "community-18109", "community-18108", "community-18107", "community-18106", "community-18105", "community-18104", "community-18103", "community-18102", "community-18101", "community-1873", "community-1872", "community-1871", "community-next-core", "community-next-interiors",
            "community-1-8-6-1", "community-1-8-5-8", "community-1-8-5-7", "community-1-8-5-6",
            "community-1-8-5-5", "community-1-8-5-4", "community-1-8-5-3",
        ]
        entrada_181018 = re.findall(r'<section id="community-181018">.*?</section>', text, re.S)
        assert len(entrada_181018) == 1 and entrada_181018[0].count("<p>") == publicada_181018["parrafos"] == 9
        original_181018 = entrada_181018[0].replace(
            '<section id="community-181018">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_181018.encode("utf-8")).hexdigest() == publicada_181018["bloques_revisados"][idioma]
        entrada_181017 = re.findall(r'<section id="community-181017">.*?</section>', text, re.S)
        assert len(entrada_181017) == 1 and entrada_181017[0].count("<p>") == publicada_181017["parrafos"] == 17
        original_181017 = entrada_181017[0].replace(
            '<section id="community-181017">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_181017.encode("utf-8")).hexdigest() == publicada_181017["bloques_revisados"][idioma]
        entrada_181016 = re.findall(r'<section id="community-181016">.*?</section>', text, re.S)
        assert len(entrada_181016) == 1 and entrada_181016[0].count("<p>") == publicada_181016["parrafos"] == 2
        original_181016 = entrada_181016[0].replace(
            '<section id="community-181016">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_181016.encode("utf-8")).hexdigest() == publicada_181016["bloques_revisados"][idioma]
        entrada_181015 = re.findall(r'<section id="community-181015">.*?</section>', text, re.S)
        assert len(entrada_181015) == 1 and entrada_181015[0].count("<p>") == publicada_181015["parrafos"] == 2
        original_181015 = entrada_181015[0].replace(
            '<section id="community-181015">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_181015.encode("utf-8")).hexdigest() == publicada_181015["bloques_revisados"][idioma]
        entrada_181014 = re.findall(r'<section id="community-181014">.*?</section>', text, re.S)
        assert len(entrada_181014) == 1 and entrada_181014[0].count("<p>") == publicada_181014["parrafos"] == 2
        original_181014 = entrada_181014[0].replace(
            '<section id="community-181014">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_181014.encode("utf-8")).hexdigest() == publicada_181014["bloques_revisados"][idioma]
        entrada_181013 = re.findall(r'<section id="community-181013">.*?</section>', text, re.S)
        assert len(entrada_181013) == 1 and entrada_181013[0].count("<p>") == publicada_181013["parrafos"] == 2
        original_181013 = entrada_181013[0].replace(
            '<section id="community-181013">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_181013.encode("utf-8")).hexdigest() == publicada_181013["bloques_revisados"][idioma]
        entrada_181012 = re.findall(r'<section id="community-181012">.*?</section>', text, re.S)
        assert len(entrada_181012) == 1 and entrada_181012[0].count("<p>") == publicada_181012["parrafos"] == 6
        original_181012 = entrada_181012[0].replace(
            '<section id="community-181012">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_181012.encode("utf-8")).hexdigest() == publicada_181012["bloques_revisados"][idioma]
        entrada_181011 = re.findall(r'<section id="community-181011">.*?</section>', text, re.S)
        assert len(entrada_181011) == 1 and entrada_181011[0].count("<p>") == publicada_181011["parrafos"] == 6
        original_181011 = entrada_181011[0].replace(
            '<section id="community-181011">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_181011.encode("utf-8")).hexdigest() == publicada_181011["bloques_revisados"][idioma]
        entrada_181010 = re.findall(r'<section id="community-181010">.*?</section>', text, re.S)
        assert len(entrada_181010) == 1 and entrada_181010[0].count("<p>") == publicada_181010["parrafos"] == 6
        original_181010 = entrada_181010[0].replace(
            '<section id="community-181010">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_181010.encode("utf-8")).hexdigest() == publicada_181010["bloques_revisados"][idioma]
        entrada_18109 = re.findall(r'<section id="community-18109">.*?</section>', text, re.S)
        assert len(entrada_18109) == 1 and entrada_18109[0].count("<p>") == publicada_18109["parrafos"] == 6
        original_18109 = entrada_18109[0].replace(
            '<section id="community-18109">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_18109.encode("utf-8")).hexdigest() == publicada_18109["bloques_revisados"][idioma]
        entrada_18108 = re.findall(r'<section id="community-18108">.*?</section>', text, re.S)
        assert len(entrada_18108) == 1 and entrada_18108[0].count("<p>") == publicada_18108["parrafos"] == 6
        original_18108 = entrada_18108[0].replace(
            '<section id="community-18108">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_18108.encode("utf-8")).hexdigest() == publicada_18108["bloques_revisados"][idioma]
        entrada_18107 = re.findall(r'<section id="community-18107">.*?</section>', text, re.S)
        assert len(entrada_18107) == 1 and entrada_18107[0].count("<p>") == publicada_18107["parrafos"] == 6
        original_18107 = entrada_18107[0].replace(
            '<section id="community-18107">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_18107.encode("utf-8")).hexdigest() == publicada_18107["bloques_revisados"][idioma]
        entrada_18106 = re.findall(r'<section id="community-18106">.*?</section>', text, re.S)
        assert len(entrada_18106) == 1 and entrada_18106[0].count("<p>") == publicada_18106["parrafos"] == 6
        original_18106 = entrada_18106[0].replace(
            '<section id="community-18106">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_18106.encode("utf-8")).hexdigest() == publicada_18106["bloques_revisados"][idioma]
        entrada_18105 = re.findall(r'<section id="community-18105">.*?</section>', text, re.S)
        assert len(entrada_18105) == 1 and entrada_18105[0].count("<p>") == publicada_18105["parrafos"] == 6
        original_18105 = entrada_18105[0].replace(
            '<section id="community-18105">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_18105.encode("utf-8")).hexdigest() == publicada_18105["bloques_revisados"][idioma]
        entrada_18104 = re.findall(r'<section id="community-18104">.*?</section>', text, re.S)
        assert len(entrada_18104) == 1 and entrada_18104[0].count("<p>") == publicada_18104["parrafos"] == 6
        original_18104 = entrada_18104[0].replace(
            '<section id="community-18104">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_18104.encode("utf-8")).hexdigest() == publicada_18104["bloques_revisados"][idioma]
        entrada_18103 = re.findall(r'<section id="community-18103">.*?</section>', text, re.S)
        assert len(entrada_18103) == 1 and entrada_18103[0].count("<p>") == publicada_18103["parrafos"] == 6
        original_18103 = entrada_18103[0].replace(
            '<section id="community-18103">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_18103.encode("utf-8")).hexdigest() == publicada_18103["bloques_revisados"][idioma]
        entrada_18102 = re.findall(r'<section id="community-18102">.*?</section>', text, re.S)
        assert len(entrada_18102) == 1 and entrada_18102[0].count("<p>") == publicada_18102["parrafos"] == 6
        original_18102 = entrada_18102[0].replace(
            '<section id="community-18102">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_18102.encode("utf-8")).hexdigest() == publicada_18102["bloques_revisados"][idioma]
        entrada_18101 = re.findall(r'<section id="community-18101">.*?</section>', text, re.S)
        assert len(entrada_18101) == 1 and entrada_18101[0].count("<p>") == publicada_18101["parrafos"] == 12
        original_18101 = entrada_18101[0].replace(
            '<section id="community-18101">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_18101.encode("utf-8")).hexdigest() == publicada_18101["bloques_revisados"][idioma]
        entrada_1873 = re.findall(r'<section id="community-1873">.*?</section>', text, re.S)
        assert len(entrada_1873) == 1 and entrada_1873[0].count("<p>") == publicada_1873["parrafos"] == 2
        original_1873 = entrada_1873[0].replace(
            '<section id="community-1873">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_1873.encode("utf-8")).hexdigest() == publicada_1873["bloques_revisados"][idioma]
        # La entrada de 1.8.7.2 conserva su contenido y estructura en los tres idiomas.
        entrada_1872 = re.findall(r'<section id="community-1872">.*?</section>', text, re.S)
        assert len(entrada_1872) == 1
        bloque_1872 = entrada_1872[0]
        assert bloque_1872.count("<li>") == publicada_1872["cantidad_puntos"] == 0
        assert bloque_1872.count("<h3>") == publicada_1872["apartados"] == 0
        assert bloque_1872.count("<p>") == publicada_1872["parrafos"] == 5
        historico = _Documento()
        historico.feed(bloque_1872)
        assert historico.ids == {"community-1872"}
        if estructura_1872 is None:
            estructura_1872 = historico.etiquetas
        assert historico.etiquetas == estructura_1872, idioma
        original_1872 = bloque_1872.replace(
            '<section id="community-1872">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original_1872.encode("utf-8")).hexdigest() == publicada_1872["bloques_revisados"][idioma]
        anterior = re.findall(r'<section id="community-1871">.*?</section>', text, re.S)
        assert len(anterior) == 1
        assert re.findall(r'\bid="([^"]+)"', anterior[0]) == [
            "community-1871", "community-next-core", "community-next-interiors",
        ]
        assert anterior[0].count("<li>") == publicada["cantidad_puntos"]
        assert anterior[0].count("<h3>") == publicada["apartados"] == 22
        assert anterior[0].count("<p>") == publicada["parrafos"] == 63
        # Solo cambió el identificador exterior. Se comprueba hasta el último byte
        # contra la edición publicada en 48c04456a2b7121eb837b605d0cbbbebe162923a.
        original = anterior[0].replace('<section id="community-1871">', '<section id="community-next-unreleased">', 1)
        assert hashlib.sha256(original.encode("utf-8")).hexdigest() == publicada["bloques_revisados"][idioma]
        for version, count in counts.items():
            part = parts[versions.index(version)]
            assert part.count("<li>") == count
            if version == "1.8.5.2":
                assert 'href="updater_storage_en.html"' in part
        # Reviewed hashes are anchored in the previously published source, not
        # regenerated from whichever history happens to be in this checkout.
        for entry in contract["historial_conservado_1861"][idioma]:
            blocks = re.findall(entry["patron"], text, re.S)
            assert len(blocks) == 1, entry["id"]
            assert hashlib.sha256(blocks[0].strip().encode("utf-8")).hexdigest() == entry["sha256"], entry["id"]
        previous = re.findall(r'<section id="community-1-8-5-7">.*?</section>', text, re.S)
        assert len(previous) == 1
        assert hashlib.sha256(previous[0].encode("utf-8")).hexdigest() == contract["historial_novedades_1857"][idioma]
        # Se conserva el destino de los enlaces que se publicaron durante el desarrollo.
        assert actual["id"] == "community-next-unreleased"
        block = re.findall(r'<section id="' + re.escape(actual["id"]) + r'">.*?</section>', text, re.S)
        assert len(block) == 1
        assert block[0].count("<li>") == actual["cantidad_puntos"]
        assert block[0].count("<h3>") == actual["apartados"] == 0
        assert block[0].count("<p>") == actual["parrafos"] == 4
        entrada = _Documento()
        entrada.feed(block[0])
        assert entrada.ids == {actual["id"]}
        if estructura_actual is None:
            estructura_actual = entrada.etiquetas
        assert entrada.etiquetas == estructura_actual, idioma
        assert hashlib.sha256(block[0].encode("utf-8")).hexdigest() == actual["bloques_revisados"][idioma]


def test_las_novedades_en_vietnamita_y_en_ingles_van_al_dia():
    """Desde la 1.8.9 (issue 157) las novedades se escriben también en vietnamita: la última versión, con los mismos puntos."""
    import juego

    def primeras(cod):
        entradas = open(os.path.join(RAIZ, "data", "docs", f"novedades_{cod}.html"), encoding="utf-8").read().split("<h2>")[1:]
        versiones = {}
        for apartado in entradas:
            titulo = apartado.split("</h2>", 1)[0]
            numero = re.search(r"\d+(?:\.\d+){2,3}", titulo)
            if numero:
                # El título comunitario también nombra la base. Solo su primera versión identifica la entrada.
                versiones.setdefault(numero.group(), apartado.count("<li>"))
        return versiones[juego.VERSION], versiones[juego.VERSION_BASE]

    for cod in ("en", "vi"):
        assert primeras(cod) == primeras("es"), cod


class _Documento(HTMLParser):
    def __init__(self):
        super().__init__()
        self.etiquetas, self.enlaces, self.ids = [], [], set()

    def handle_starttag(self, tag, attrs):
        self.etiquetas.append(("", tag))
        a = dict(attrs)
        if "href" in a:
            self.enlaces.append(a["href"])
        if "id" in a:
            self.ids.add(a["id"])

    def handle_endtag(self, tag):
        self.etiquetas.append(("/", tag))


def test_las_guias_tienen_las_mismas_etiquetas_que_las_inglesas():
    """Lo escrito a mano, etiqueta por etiqueta; los apartados que se generan (teclas, órdenes y opciones del servidor)
    los rehace la compilación en cada idioma, y se comprueba que estén al día con guia_al_dia."""
    docs = os.path.join(RAIZ, "data", "docs")
    for guia in GUIAS:
        original, traducido = _Documento(), _Documento()
        original.feed(GENERADOS.sub("", open(os.path.join(docs, f"{guia}_en.html"), encoding="utf-8").read()))
        texto = open(os.path.join(docs, f"{guia}_zh.html"), encoding="utf-8").read()
        traducido.feed(GENERADOS.sub("", texto))
        assert 'lang="zh-CN"' in texto
        if _edicion_comunitaria() and guia == "manual":
            ingles = open(os.path.join(docs, "manual_en.html"), encoding="utf-8").read()
            _comprobar_manual_comunidad(ingles, texto, _contrato_comunidad())
        else:
            assert original.etiquetas == traducido.etiquetas, guia
        assert "达尼" not in texto.replace("达尼亚", "")
        for href in traducido.enlaces:
            if ":" in href or href.startswith("//"):
                continue
            archivo, _, fragmento = href.partition("#")
            destino = os.path.join(docs, archivo) if archivo else os.path.join(docs, f"{guia}_zh.html")
            assert os.path.isfile(destino), (guia, href)
            if fragmento:
                d = _Documento()
                d.feed(open(destino, encoding="utf-8").read())
                assert fragmento in d.ids, (guia, href)
    for guia, marca in (("manual", "TECLAS"), ("servidor", "ORDENES"), ("servidor", "OPCIONES")):
        assert f"<!-- {marca}:INICIO -->" in open(os.path.join(docs, f"{guia}_zh.html"), encoding="utf-8").read(), (guia, marca)
    from herramientas import preparar_carpeta_servidor as carpeta
    assert carpeta.guia_al_dia(os.path.join(docs, "servidor_zh.html"))


def test_los_mods_estan_en_chino():
    for mod in ("marisma_negra", "el_diablo", "new_calder", "rocaviva"):
        spec = _leer("componentes_extra", f"mod_{mod}", "componente.json")
        assert spec["nombres"].get("zh") and spec["descripciones"].get("zh")
        assert {"origen": f"../../traduccion/zh/mods/{mod}.json", "destino": f"data/idiomas/zh/mods/{mod}.json"} in spec["archivos"]
        zh = _leer("traduccion", "zh", "mods", f"{mod}.json")["textos"]
        en = _leer("traduccion", "en", "mods", f"{mod}.json")["textos"]
        try:                                                       # lo nuevo de la versión en preparación se traduce al final
            hecho = json.loads(subprocess.run(["git", "show", f"HEAD:traduccion/en/mods/{mod}.json"], cwd=RAIZ, capture_output=True,
                                              encoding="utf-8", check=True).stdout)["textos"]
        except (OSError, subprocess.CalledProcessError, ValueError, KeyError):
            hecho = en
        assert list(zh) == [k for k in en if k in zh] and not [k for k in en if k in hecho and k not in zh]
        for es, v in zh.items():
            assert v.strip() and not (_huecos(v) - _huecos(es) - {"h", "p"}), es
            assert not re.search(r"\bDani\b", es) or len(re.findall(r"\bDani\b", v)) == v.count("Dani") >= 1, es
    for pack in ("sonidos_genny", "sonidos_modelado_fisico", "sonidos_alquimia"):
        spec = _leer("componentes_extra", pack, "componente.json")
        assert spec["nombres"].get("zh") and spec["descripciones"].get("zh")
    carpeta = os.path.join(RAIZ, "data", "idiomas", "zh", "mods")
    for mod in ("marisma_negra", "el_diablo", "new_calder", "rocaviva"):
        assert not os.path.exists(os.path.join(carpeta, mod + ".json"))  # Los mundos opcionales llegan con su componente.
    if _edicion_comunitaria():
        archivos = sorted(os.listdir(carpeta))
        assert {"conversion_prioridad_q.json", "reparaciones_1_8_5_6.json"} <= set(archivos)
        assert all(nombre.endswith(".json") for nombre in archivos)
        catalogo = dict(i18n.catalogo("zh"))
        catalogo.update(i18n._textos_de_mods("zh", catalogo))
        for nombre in archivos:
            fragmento = _leer("data", "idiomas", "zh", "mods", nombre)
            assert set(fragmento) == {"textos"} and fragmento["textos"]
            for fuente, traducido in fragmento["textos"].items():
                assert isinstance(traducido, str) and traducido.strip() and traducido != fuente
                assert re.search(r"[\u3400-\u9fff]", traducido), (nombre, fuente)
                assert not (_huecos(traducido) - _huecos(fuente) - {"h", "p"})
                assert catalogo[fuente] == traducido, (nombre, fuente)
    else:
        assert not os.path.exists(carpeta)


def test_las_palabras_del_editor_estan_todas():
    en = {k for k in _leer("data", "idiomas", "en", "palabras.json") if not k.startswith("_")}
    zh = {k: v for k, v in _leer("data", "idiomas", "zh", "palabras.json").items() if not k.startswith("_")}
    assert set(zh) == en and all(isinstance(v, str) and v.strip() for v in zh.values())


def test_las_secciones_nuevas_de_ciudad_conservan_estructura_y_enlaces():
    """Las seis guías mantienen las mismas opciones y una estructura HTML navegable."""
    import juego
    docs = os.path.join(RAIZ, "data", "docs")
    idiomas = ("en", "es", "zh", "pt", "pl", "vi")
    for prefijo, ident in (("manual", "community-city-life"),
                            ("editor_mods", "community-city-life-data")):
        referencia = None
        for idioma in idiomas:
            ruta = os.path.join(docs, f"{prefijo}_{idioma}.html")
            texto = open(ruta, encoding="utf-8").read()
            bloques = re.findall(r'<section id="' + ident + r'">.*?</section>', texto, re.S)
            assert len(bloques) == 1, (idioma, ident)
            bloque = bloques[0]
            assert "1.8.5.3" in bloque
            documento = _Documento()
            documento.feed(bloque)
            assert documento.ids == {ident}
            if referencia is None:
                referencia = documento.etiquetas
            assert documento.etiquetas == referencia, (idioma, ident)
            if prefijo == "editor_mods":
                for campo in ("infancia_actividades", "lugar", "actividades_mayores",
                              "edad_min", "edad_max", "tertulia_mayores", "parque_mayores",
                              "parque_infantil", "club_juvenil", "carta", "cafeteria"):
                    assert f"<code>{campo}</code>" in bloque, (idioma, campo)
            for href in documento.enlaces:
                if ":" in href or href.startswith("//"):
                    continue
                archivo, _, fragmento = href.partition("#")
                destino = os.path.join(docs, archivo) if archivo else ruta
                assert os.path.isfile(destino), (idioma, href)
                if fragmento:
                    destinos = _Documento()
                    destinos.feed(open(destino, encoding="utf-8").read())
                    assert fragmento in destinos.ids
    for nombre in ("README.md", "README_en.md"):
        texto = open(os.path.join(RAIZ, nombre), encoding="utf-8").read()
        assert "(data/docs/manual_en.html#community-city-life)" in texto


def test_las_secciones_historicas_conservan_estructura_campos_y_enlaces():
    """El contenido nuevo coincide en seis guías; no altera los contratos de las versiones anteriores."""
    import juego
    docs = os.path.join(RAIZ, "data", "docs")
    idiomas = ("en", "es", "zh", "pt", "pl", "vi")
    for prefijo, ident in (("manual", "community-historic-district"),
                            ("editor_mods", "community-historic-data")):
        referencia = None
        for idioma in idiomas:
            ruta = os.path.join(docs, f"{prefijo}_{idioma}.html")
            texto = open(ruta, encoding="utf-8").read()
            bloques = re.findall(r'<section id="' + ident + r'">.*?</section>', texto, re.S)
            assert len(bloques) == 1, (idioma, ident)
            bloque = bloques[0]
            assert "1.8.5.4" in bloque
            documento = _Documento()
            documento.feed(bloque)
            assert documento.ids == {ident}
            if referencia is None:
                referencia = documento.etiquetas
            assert documento.etiquetas == referencia, (idioma, ident)
            if prefijo == "editor_mods":
                for campo in ("interior", "localidad", "edificio_id", "salida", "a_pie", "a_lugar",
                              "puerta_interior: true", "horario_tipo", "sin_conexion: true",
                              "comercios_historicos", "lugar", "negocio", "productos", "modos",
                              "existencias", "reposicion", "comer", "llevar", "estilo: mostrador",
                              "estilo: mesa", "minutos"):
                    assert f"<code>{campo}</code>" in bloque, (idioma, campo)
            for href in documento.enlaces:
                if ":" in href or href.startswith("//"):
                    continue
                archivo, _, fragmento = href.partition("#")
                destino = os.path.join(docs, archivo) if archivo else ruta
                assert os.path.isfile(destino), (idioma, href)
                if fragmento:
                    destinos = _Documento()
                    destinos.feed(open(destino, encoding="utf-8").read())
                    assert fragmento in destinos.ids
    for nombre in ("README.md", "README_en.md"):
        texto = open(os.path.join(RAIZ, nombre), encoding="utf-8").read()
        assert "(data/docs/manual_en.html#community-historic-district)" in texto


def test_las_secciones_de_carretera_conservan_estructura_campos_y_enlaces():
    """Las seis guías documentan los mismos servicios, separados de los negocios de comida."""
    import juego
    docs = os.path.join(RAIZ, "data", "docs")
    idiomas = ("en", "es", "zh", "pt", "pl", "vi")
    for prefijo, ident in (("manual", "community-roadside-services"),
                            ("editor_mods", "community-roadside-data")):
        referencia = None
        for idioma in idiomas:
            ruta = os.path.join(docs, f"{prefijo}_{idioma}.html")
            texto = open(ruta, encoding="utf-8").read()
            bloques = re.findall(r'<section id="' + ident + r'">.*?</section>', texto, re.S)
            assert len(bloques) == 1, (idioma, ident)
            bloque = bloques[0]
            assert "1.8.5.5" in bloque
            documento = _Documento()
            documento.feed(bloque)
            assert documento.ids == {ident}
            if referencia is None:
                referencia = documento.etiquetas
            assert documento.etiquetas == referencia, (idioma, ident)
            if prefijo == "editor_mods":
                for campo in ("servicio_carretera: surtidor", "tienda", "surtidor: true",
                              "servicio_carretera: descanso", "hotel", "precio_noche",
                              "comercios_historicos", "sin_conexion: true"):
                    assert f"<code>{campo}</code>" in bloque, (idioma, campo)
            for href in documento.enlaces:
                if ":" in href or href.startswith("//"):
                    continue
                archivo, _, fragmento = href.partition("#")
                destino = os.path.join(docs, archivo) if archivo else ruta
                assert os.path.isfile(destino), (idioma, href)
                if fragmento:
                    destinos = _Documento()
                    destinos.feed(open(destino, encoding="utf-8").read())
                    assert fragmento in destinos.ids
    for nombre in ("README.md", "README_en.md"):
        texto = open(os.path.join(RAIZ, nombre), encoding="utf-8").read()
        assert "(data/docs/manual_en.html#community-roadside-services)" in texto


def test_las_secciones_de_reparto_y_traperia_conservan_estructura_campos_y_enlaces():
    """Las seis guías conservan la estructura y los campos del reparto y del comercio local."""
    import juego
    docs = os.path.join(RAIZ, "data", "docs")
    idiomas = ("en", "es", "zh", "pt", "pl", "vi")
    for prefijo, ident in (("manual", "community-neighbourhood-services"),
                            ("editor_mods", "community-neighbourhood-data")):
        referencia = None
        for idioma in idiomas:
            ruta = os.path.join(docs, f"{prefijo}_{idioma}.html")
            texto = open(ruta, encoding="utf-8").read()
            bloques = re.findall(r'<section id="' + ident + r'">.*?</section>', texto, re.S)
            assert len(bloques) == 1, (idioma, ident)
            bloque = bloques[0]
            assert "1.8.5.6" in bloque
            documento = _Documento()
            documento.feed(bloque)
            assert bloque.count("<p>") == (5 if prefijo == "manual" else 2)
            assert documento.ids == {ident}
            if referencia is None:
                referencia = documento.etiquetas
            assert documento.etiquetas == referencia, (idioma, ident)
            if prefijo == "editor_mods":
                for campo in ("traperos", "lugar", "efectivo", "capacidad", "componentes",
                              "valores", "iniciales", "tipo: trapero", "edificio_id",
                              "sin_conexion: true", "reparto_leche", "deposito", "producto",
                              "existencias", "fondos", "salario", "clientes", "saldo", "cantidad"):
                    assert f"<code>{campo}</code>" in bloque, (idioma, campo)
            for href in documento.enlaces:
                if ":" in href or href.startswith("//"):
                    continue
                archivo, _, fragmento = href.partition("#")
                destino = os.path.join(docs, archivo) if archivo else ruta
                assert os.path.isfile(destino), (idioma, href)
                if fragmento:
                    destinos = _Documento()
                    destinos.feed(open(destino, encoding="utf-8").read())
                    assert fragmento in destinos.ids
    for nombre in ("README.md", "README_en.md"):
        texto = open(os.path.join(RAIZ, nombre), encoding="utf-8").read()
        assert "(data/docs/manual_en.html#community-neighbourhood-services)" in texto


def test_las_secciones_de_familia_musica_y_expediente_conservan_paridad():
    """Cada guía nueva ofrece los mismos controles y ejemplos, con enlaces válidos."""
    docs = os.path.join(RAIZ, "data", "docs")
    for ident, parrafos in (("community-family-homes", 3), ("community-personal-music", 3),
                            ("community-childhood-record", 4), ("community-player-protection", 4)):
        estructura = None
        for idioma in ("en", "es", "zh", "pt", "pl", "vi"):
            ruta = os.path.join(docs, f"manual_{idioma}.html")
            texto = open(ruta, encoding="utf-8").read()
            bloques = re.findall(r'<section id="' + ident + r'">.*?</section>', texto, re.S)
            assert len(bloques) == 1, (idioma, ident)
            bloque = bloques[0]
            assert "1.8.5.7" in bloque and bloque.count("<p>") == parrafos
            documento = _Documento()
            documento.feed(bloque)
            assert documento.ids == {ident}
            if estructura is None:
                estructura = documento.etiquetas
            assert documento.etiquetas == estructura, (idioma, ident)
            if ident == "community-personal-music":
                for ejemplo in ("data/musica/exploracion/player/exploracion_1.mp3",
                                "data/musica/exploracion/exploracion_1.mp3",
                                "data/radio/player/latina.mp3", "data/radio/latina.mp3",
                                "MUSIC_REFERENCE.txt"):
                    assert f"<code>{ejemplo}</code>" in bloque
            if ident == "community-childhood-record":
                assert "M" in bloque and "Escape" in bloque and "F1" in bloque
            for href in documento.enlaces:
                if ":" in href or href.startswith("//"):
                    continue
                archivo, _, fragmento = href.partition("#")
                destino = os.path.join(docs, archivo) if archivo else ruta
                assert os.path.isfile(destino), (idioma, href)
                if fragmento:
                    d = _Documento()
                    d.feed(open(destino, encoding="utf-8").read())
                    assert fragmento in d.ids, (idioma, href)


def test_la_guia_del_doble_mortal_conserva_controles_y_estructura():
    docs = os.path.join(RAIZ, "data", "docs")
    estructura = None
    for idioma in ("en", "es", "zh", "pt", "pl", "vi"):
        texto = open(os.path.join(docs, f"manual_{idioma}.html"), encoding="utf-8").read()
        bloques = re.findall(r'<section id="community-mortal-double">.*?</section>', texto, re.S)
        assert len(bloques) == 1, idioma
        bloque = bloques[0]
        assert "1.8.5.8" in bloque and bloque.count("<p>") == 4 and "Q" in bloque
        documento = _Documento()
        documento.feed(bloque)
        assert documento.ids == {"community-mortal-double"}
        if estructura is None:
            estructura = documento.etiquetas
        assert documento.etiquetas == estructura, idioma
    for nombre in ("README.md", "README_en.md"):
        texto = open(os.path.join(RAIZ, nombre), encoding="utf-8").read()
        assert "(data/docs/manual_en.html#community-mortal-double)" in texto
