"""Issue 167: cada idioma dice quién es y qué versión trae dentro de su carpeta (data/idiomas/<código>/componente.json),
para que la búsqueda de componentes acierte también con un idioma copiado a mano.

La versión instalada sale del recibo, si no del manifiesto de la carpeta, y si no es desconocida (que no es anticuada).
Se compara por id y solo se ofrece una versión mayor que sirva con este juego; la que pide un juego más nuevo se dice
como no compatible. La herramienta de publicar mete el manifiesto en los ZIP de idioma y comprueba los datos."""
import base64
import hashlib
import io
import json
import os
import sys
import zipfile
from types import SimpleNamespace

import pytest

from juego import VERSION, actualizador as A, componentes as C, ed25519, menus_componentes as MC, rutas

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "herramientas"))
import publicar_componentes as PC        # noqa: E402

URL = "https://ejemplo.invalid/componentes/componentes.json"
SEMILLA = bytes(range(32))
PUBLICA = ed25519.publica(SEMILLA).hex()


def aislar(monkeypatch, tmp_path):
    (tmp_path / "data" / "idiomas").mkdir(parents=True)
    monkeypatch.setattr(rutas, "base", lambda: str(tmp_path))
    monkeypatch.setattr(rutas, "DATA", str(tmp_path / "data"))
    monkeypatch.setattr(A, "carpeta_trabajo", lambda: str(tmp_path / "trabajo"))


def idioma(tmp_path, carpeta, manifiesto=None):
    d = tmp_path / "data" / "idiomas" / carpeta
    d.mkdir(parents=True, exist_ok=True)
    (d / "textos.json").write_text('{"textos": {}}', encoding="utf-8")
    if manifiesto is not None:
        (d / C.MANIFIESTO).write_text(json.dumps(manifiesto), encoding="utf-8")
    return d


def publicado(version=6, requiere="1.0", cid="idioma-zz", tipo="idioma"):
    return C.Componente({"id": cid, "tipo": tipo, "nombre": "Zetano", "version": version, "file": f"{cid}_{version}.zip",
                         "sha256": "a" * 64, "size": 1024 * 1024, "url": f"https://ejemplo.invalid/{cid}_{version}.zip",
                         "requiere_juego": requiere}, URL, "servidor")


def recibo(tmp_path, **versiones):
    (tmp_path / "data" / C.ARCHIVO).write_text(json.dumps({"instalados": versiones}), encoding="utf-8")


# ---------- de dónde sale la versión instalada ----------

def test_la_version_sale_del_recibo_del_manifiesto_o_es_desconocida(monkeypatch, tmp_path):
    aislar(monkeypatch, tmp_path)
    assert C.instalada("idioma-zz") == (0, C.NO_ESTA)
    idioma(tmp_path, "zz")                                                    # copiado a mano, de antes: sin manifiesto
    assert C.instalada("idioma-zz") == (None, C.DESCONOCIDA)
    e = C.estado(publicado())
    assert e.motivo == C.SIN_VERSION and e.instalada is None and e.motivo != C.TRADUCCION      # desconocida, no anticuada
    idioma(tmp_path, "zz", {"id": "idioma-zz", "version": 4, "requiere_juego": "1.8.6"})
    assert C.instalada("idioma-zz") == (4, C.DE_LA_CARPETA)
    recibo(tmp_path, **{"idioma-zz": 3})
    assert C.instalada("idioma-zz") == (4, C.DE_LA_CARPETA)                  # la carpeta, copiada encima después, es más nueva
    recibo(tmp_path, **{"idioma-zz": 5})
    assert C.instalada("idioma-zz") == (5, C.RECIBO)                          # primero el recibo


def test_se_casa_por_id_no_por_la_carpeta(monkeypatch, tmp_path):
    aislar(monkeypatch, tmp_path)
    idioma(tmp_path, "zetano_viejo", {"id": "idioma-zz", "version": 7, "requiere_juego": "1.8.6"})
    assert C.instalada("idioma-zz") == (7, C.DE_LA_CARPETA)
    assert C.instalada("idioma-zetano_viejo") == (0, C.NO_ESTA)
    idioma(tmp_path, "yy", {"id": "idioma-otro", "version": 2, "requiere_juego": "1.8.6"})
    assert C.instalada("idioma-yy") == (0, C.NO_ESTA)                         # esa carpeta es de otro id


@pytest.mark.parametrize("malo", [{"id": "idioma-zz", "version": "4", "requiere_juego": "1.8.6"},
                                  {"id": "idioma-zz", "version": 4.0, "requiere_juego": "1.8.6"},
                                  {"id": "idioma-zz", "version": True, "requiere_juego": "1.8.6"},
                                  {"id": "idioma-zz", "version": 4, "requiere_juego": "1.8&x"},
                                  {"id": "mod-zz", "version": 4, "requiere_juego": "1.8.6"},
                                  {"version": 4, "requiere_juego": "1.8.6"}, [1, 2]])
def test_un_manifiesto_que_no_vale_no_dice_ninguna_version(monkeypatch, tmp_path, malo):
    aislar(monkeypatch, tmp_path)
    idioma(tmp_path, "zz", malo)
    assert C.manifiestos() == {}
    assert C.instalada("idioma-zz") == (0, C.NO_ESTA)          # su carpeta tiene un componente.json: no es la copia de antes


def test_un_idioma_sin_manifiesto_sigue_cargando(monkeypatch, tmp_path):
    from juego import i18n
    d = idioma(tmp_path, "zz", {"id": "idioma-zz", "version": 2, "requiere_juego": "1.8.6"})
    (d / "idioma.json").write_text(json.dumps({"codigo": "zz", "nombre": "Zetano"}), encoding="utf-8")
    monkeypatch.setattr(i18n, "carpeta", lambda cod=None: str(tmp_path / "data" / "idiomas" / cod) if cod else str(tmp_path / "data" / "idiomas"))
    assert i18n.disponibles().get("zz") == "Zetano"
    os.remove(d / C.MANIFIESTO)
    assert "zz" in i18n.disponibles()


# ---------- comparar lo comparable ----------

def test_no_ofrece_una_version_menor_ni_igual(monkeypatch, tmp_path):
    aislar(monkeypatch, tmp_path)
    idioma(tmp_path, "zz", {"id": "idioma-zz", "version": 7, "requiere_juego": "1.8.6"})
    for v, motivo in ((7, C.AL_DIA), (6, C.MAS_NUEVA), (1, C.MAS_NUEVA)):
        c = publicado(version=v)
        assert C.estado(c).motivo == motivo
        assert C.novedades({c.id: c}) == []
    viejo = publicado(version=5, requiere="99.0")                             # menor y además incompatible: menor manda
    assert C.estado(viejo).motivo == C.MAS_NUEVA
    assert "tu copia es más nueva" in MC._estado_txt(viejo, C.estado(viejo))
    c = publicado(version=8)
    assert C.novedades({c.id: c}) == [(c, 7)]


def test_traduccion_nueva_o_actualizacion_de_compatibilidad(monkeypatch, tmp_path):
    aislar(monkeypatch, tmp_path)
    idioma(tmp_path, "zz", {"id": "idioma-zz", "version": 7, "requiere_juego": VERSION})
    assert C.estado(publicado(version=8, requiere=VERSION)).motivo == C.TRADUCCION
    idioma(tmp_path, "zz", {"id": "idioma-zz", "version": 7, "requiere_juego": "1.0"})
    e = C.estado(publicado(version=8, requiere=VERSION))
    assert e.motivo == C.COMPATIBILIDAD and e.requiere_tuya == "1.0"
    assert C.estado(publicado(version=8, cid="mod-zz", tipo="mod")).motivo == C.NUEVO


def test_una_incompatible_se_dice_como_incompatible(monkeypatch, tmp_path):
    aislar(monkeypatch, tmp_path)
    idioma(tmp_path, "zz", {"id": "idioma-zz", "version": 3, "requiere_juego": "1.8.6"})
    c = publicado(version=9, requiere="99.0")
    e = C.estado(c)
    assert e.motivo == C.INCOMPATIBLE and not e.ofrecible and C.novedades({c.id: c}) == []
    assert "no es compatible con esta versión del juego: pide el juego 99.0" in MC._estado_txt(c, e)
    assert "no es compatible con esta versión del juego" in MC.detalle_txt(c, e) and "actualización" not in MC._estado_txt(c, e)
    app = SimpleNamespace(cfg={"comp_sin_interes": []})
    assert MC.incompatibles(app, {c.id: c}) == [c]
    assert C.estado(publicado(version=9, requiere="no.es.version")).motivo == C.INCOMPATIBLE      # mal escrita: tampoco


def test_un_idioma_copiado_a_mano_sin_recibo_con_su_manifiesto(monkeypatch, tmp_path):
    aislar(monkeypatch, tmp_path)
    idioma(tmp_path, "zz", {"id": "idioma-zz", "version": 6, "requiere_juego": VERSION})
    app = SimpleNamespace(cfg={"comp_sin_interes": []})
    igual, nuevo = publicado(version=6, requiere=VERSION), publicado(version=7, requiere=VERSION)
    assert MC.pendientes(app, {igual.id: igual}) == []                       # sin recibo, ya no sale como «nuevo»
    assert MC.pendientes(app, {nuevo.id: nuevo}, solo_seguros=True) == [nuevo]
    assert "traducción nueva, versión 7: tienes la 6" in MC._linea(nuevo, C.estado(nuevo))
    # sin manifiesto, sale en la lista con su versión desconocida, pero ni avisa ni se instala solo
    os.remove(tmp_path / "data" / "idiomas" / "zz" / C.MANIFIESTO)
    assert MC.pendientes(app, {nuevo.id: nuevo}) == [nuevo]
    assert MC.pendientes(app, {nuevo.id: nuevo}, solo_seguros=True) == []
    linea = MC._linea(nuevo, C.estado(nuevo))
    assert "versión desconocida" in linea and f"pide el juego {VERSION}" in linea


# ---------- lo que dice el menú ----------

def test_el_menu_dice_las_versiones_el_juego_y_el_motivo(robot, monkeypatch):
    app = robot.app
    zz, yy, xx = publicado(version=8, requiere=VERSION), publicado(version=4, requiere="99.0", cid="idioma-yy"), publicado(version=2, cid="idioma-xx")
    publicados = {c.id: c for c in (zz, yy, xx)}
    monkeypatch.setattr(C, "instalados", lambda: {"idioma-yy": 3})
    monkeypatch.setattr(C, "manifiestos", lambda: {"idioma-zz": {"id": "idioma-zz", "version": 7, "requiere_juego": "1.0", "de_serie": False},
                                                   "idioma-xx": {"id": "idioma-xx", "version": 5, "requiere_juego": "1.0", "de_serie": False}})
    app.cfg["comp_sin_interes"] = []
    m = MC.lista(app, publicados)
    textos = [o.texto for o in m.opciones]
    assert any(t.startswith("Idiomas: 1 para instalar o actualizar") for t in textos), textos
    assert "No compatibles con esta versión del juego: 1" in textos, textos
    mc = MC.categoria(app, publicados, "idioma")
    linea = next(o for o in mc.opciones if "Zetano" in o.texto)
    assert f"actualización de compatibilidad a la versión 8: tienes la 7, pide el juego {VERSION} o posterior" in linea.texto
    assert "hecha para el juego" in linea.ayuda
    app.cerrar(mc)
    h = MC.historial(app, publicados)
    t = [o.texto for o in h.opciones]
    assert any("versión 4, tienes la versión 3, y la nueva no es compatible con esta versión del juego: pide el juego 99.0" in x for x in t), t
    assert any("versión 2, tu copia es más nueva: tienes la versión 5" in x for x in t), t


# ---------- la herramienta de publicar ----------

def test_la_herramienta_comprueba_los_manifiestos():
    bien = [{"id": "idioma-zz", "version": 3, "requiere_juego": "1.8.6"}, {"id": "mod-x", "version": 1, "requiere_juego": "1.8.6"}]
    assert PC.comprobar_manifiestos(bien, "1.8.7") == []
    fallos = PC.comprobar_manifiestos(bien + [{"id": "idioma-zz", "version": 4, "requiere_juego": "1.8.6"}], "1.8.7")
    assert fallos == ["idioma-zz: id repetido"]
    for v in ("3", 3.0, True, 0, None):
        assert any("no es un entero" in f for f in PC.comprobar_manifiestos([{"id": "idioma-zz", "version": v, "requiere_juego": "1.8.6"}], "1.8.7")), v
    assert any("más nuevo" in f for f in PC.comprobar_manifiestos([{"id": "idioma-zz", "version": 3, "requiere_juego": "1.8.8"}], "1.8.7"))
    assert any("falta requiere_juego" in f for f in PC.comprobar_manifiestos([{"id": "idioma-zz", "version": 3}], "1.8.7"))
    assert any("falta la versión" in f for f in PC.comprobar_manifiestos([{"id": "idioma-zz", "requiere_juego": "1.8.6"}], "1.8.7"))
    assert any("sin id" in f for f in PC.comprobar_manifiestos([{"version": 3, "requiere_juego": "1.8.6"}], "1.8.7"))
    assert any("no es una versión" in f for f in PC.comprobar_manifiestos([{"id": "a", "version": 3, "requiere_juego": "1.x"}], "1.8.7"))


def test_los_datos_del_repositorio_pasan_las_comprobaciones():
    """Lo mismo que hace la herramienta antes de publicar, con lo publicado hasta ahora y los idiomas del repositorio."""
    with open(PC.ESTADO, encoding="utf-8") as f:
        estado = json.load(f)
    ids = set(estado) | {f"idioma-{cod}" for cod in os.listdir(os.path.join(RAIZ, "data", "idiomas"))}
    entradas = [PC.manifiesto_idioma(cid, int(estado.get(cid, {}).get("version", 0)) + 1) for cid in sorted(ids)]
    assert PC.comprobar_manifiestos(entradas) == []
    assert all(isinstance(d.get("version"), int) and not isinstance(d.get("version"), bool) for d in estado.values()), "versiones no enteras"
    with open(PC.REQUIERE, encoding="utf-8") as f:
        requiere = json.load(f)
    for cid, d in requiere.items():
        if not cid.startswith("_"):
            assert A.clave_version(d["requiere_juego"]) <= A.clave_version(VERSION), cid
    # ningún idioma del repositorio lleva un manifiesto escrito a mano: lo pone la herramienta
    assert not [cod for cod in os.listdir(os.path.join(RAIZ, "data", "idiomas"))
                if os.path.exists(os.path.join(RAIZ, "data", "idiomas", cod, C.MANIFIESTO))]


def test_el_zip_de_un_idioma_lleva_su_manifiesto_y_el_juego_lo_lee(monkeypatch, tmp_path):
    base = tmp_path / "dist"
    (base / "data" / "idiomas" / "zz").mkdir(parents=True)
    (base / "data" / "idiomas" / "zz" / "textos.json").write_text('{"textos": {}}', encoding="utf-8")
    (base / "data" / "idiomas" / "zz" / C.MANIFIESTO).write_text("{}", encoding="utf-8")       # uno viejo en la compilación
    comps = [x for x in PC.definir(str(base)) if x[0] == "idioma-zz"]
    assert comps and comps[0][3] == ["data/idiomas/zz/textos.json"]           # el manifiesto no cuenta en la huella
    propio = PC.manifiesto_idioma("idioma-zz", 5)
    assert propio == {"id": "idioma-zz", "version": 5, "requiere_juego": VERSION}
    zruta = tmp_path / "idioma-zz_5.zip"
    PC.escribir_zip(str(zruta), comps[0][3], "idioma-zz", propio, base=str(base))
    assert PC._lleva_manifiesto(str(zruta), "idioma-zz", propio)
    assert not PC._lleva_manifiesto(str(zruta), "idioma-zz", dict(propio, version=6))
    # se instala como cualquier componente, y luego, aunque se pierda el recibo, la carpeta dice quién es
    juego = tmp_path / "juego"
    aislar(monkeypatch, juego)
    contenido = zruta.read_bytes()
    entrada = dict(id="idioma-zz", tipo="idioma", nombre="Zetano", version=5, file="idioma-zz_5.zip", size=len(contenido),
                   sha256=hashlib.sha256(contenido).hexdigest(), url="https://ejemplo.invalid/idioma-zz_5.zip", requiere_juego=VERSION)
    m = {"componentes": [entrada]}
    m[A.CAMPO_FIRMA] = base64.b64encode(ed25519.firmar(SEMILLA, A.serializar_canonico(m))).decode()

    def abrir(url, tiempo=0):
        return io.BytesIO(contenido if url.endswith(".zip") else json.dumps(m).encode())
    c = C.consultar("github", abrir=abrir, claves=(PUBLICA,))["idioma-zz"]
    C.instalar(c, abrir=abrir)
    os.remove(juego / "data" / C.ARCHIVO)
    assert C.instalada("idioma-zz") == (5, C.DE_LA_CARPETA)
    assert C.novedades({c.id: c}) == []


def test_de_serie_marca_los_idiomas_que_trae_el_juego(monkeypatch, tmp_path):
    (tmp_path / "data" / "idiomas" / "zz").mkdir(parents=True)
    monkeypatch.setattr(PC, "DIST", str(tmp_path))
    monkeypatch.setattr(PC, "ESTADO", str(tmp_path / "no_hay_estado.json"))
    monkeypatch.setattr(PC, "EXTRAS", set())
    monkeypatch.setattr(PC, "definir", lambda: [("idioma-zz", "idioma", "Zetano", []), ("mod-x", "mod", "X", [])])
    monkeypatch.setattr(PC, "definir_extra", lambda: [])
    monkeypatch.setattr(PC, "huella", lambda base, arch: "h")
    assert PC.main(["de-serie"]) == 0
    d = json.loads((tmp_path / "data" / "idiomas" / "zz" / C.MANIFIESTO).read_text(encoding="utf-8"))
    assert d == {"id": "idioma-zz", "version": 1, "requiere_juego": VERSION, "de_serie": True}
    assert C.leer_manifiesto(str(tmp_path / "data" / "idiomas" / "zz" / C.MANIFIESTO))["de_serie"] is True


def test_la_herramienta_rechaza_publicar_ids_repetidos(monkeypatch, tmp_path):
    monkeypatch.setattr(PC, "DIST", str(tmp_path))
    monkeypatch.setattr(PC, "ESTADO", str(tmp_path / "no_hay_estado.json"))
    monkeypatch.setattr(PC, "definir", lambda: [("idioma-zz", "idioma", "Zetano", []), ("idioma-zz", "idioma", "Zetano otra vez", [])])
    monkeypatch.setattr(PC, "definir_extra", lambda: [])
    monkeypatch.setattr(PC, "huella", lambda base, arch: "h")
    monkeypatch.setattr(PC, "EXTRAS", set())
    with pytest.raises(SystemExit, match="id repetido"):
        PC.main(["lista"])
