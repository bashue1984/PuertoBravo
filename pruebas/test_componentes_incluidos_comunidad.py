"""La distribución contiene bytes publicados, puente único y recibos nativos veraces."""
import copy
import hashlib
import json
import shutil
from types import SimpleNamespace

import pytest

from herramientas import incluir_componentes_comunidad as I, publicar_componentes as PC, cifrar_datos as CD, exportar_mundo_compilado as EM
from herramientas import candidato_smoke_componentes as smoke
from juego import VERSION_BASE, componentes as C, rutas, voces, packs, cifrado


def mini(tmp_path):
    raiz, destino = tmp_path / "fuente", tmp_path / "compilado"
    rel = "data/sonidos/genny/aviso.flac"
    f = raiz / "componentes_extra/sonidos_genny/pack/aviso.flac"
    f.parent.mkdir(parents=True)
    f.write_bytes(b"audio-verificado")
    fila = {"fuente": f.relative_to(raiz).as_posix(), "sha256": hashlib.sha256(f.read_bytes()).hexdigest()}
    manifest = {"componentes": {"sonidos-genny": {"version": 9, "tipo": "sonidos", "archivos": {rel: fila}}}}
    return raiz, destino, manifest, rel


def test_no_copia_nada_si_un_asset_no_coincide(tmp_path):
    raiz, destino, m, rel = mini(tmp_path)
    m["componentes"]["sonidos-genny"]["archivos"][rel]["sha256"] = "0" * 64
    with pytest.raises(ValueError, match="bytes fuente"):
        I.incluir(destino, raiz, m)
    assert not destino.exists()


def test_no_oculta_una_copia_propia_y_repetir_es_idempotente(tmp_path):
    raiz, destino, m, rel = mini(tmp_path)
    assert I.incluir(destino, raiz, m) == 1
    assert I.incluir(destino, raiz, m) == 1
    (destino / rel).write_bytes(b"propio")
    with pytest.raises(ValueError, match="archivo propio"):
        I.incluir(destino, raiz, m)
    assert (destino / rel).read_bytes() == b"propio"


@pytest.mark.parametrize("ruta", ["data/sonidos/../config/opciones.json", "data/radio/player/a.mp3", "juego/partida.py"])
def test_no_puede_tocar_codigo_musica_ni_configuracion(tmp_path, ruta):
    raiz, destino, m, rel = mini(tmp_path)
    fila = m["componentes"]["sonidos-genny"]["archivos"].pop(rel)
    m["componentes"]["sonidos-genny"]["archivos"][ruta] = fila
    with pytest.raises((ValueError, C.A.ErrorFirma)):
        I.incluir(destino, raiz, m)
    assert not destino.exists()


def test_registro_no_miente_si_falta_un_asset(tmp_path):
    raiz, destino, m, _rel = mini(tmp_path)
    (destino / "data").mkdir(parents=True)
    registro = destino / "data" / C.ARCHIVO_SERIE
    registro.write_text('{"de_serie": {}, "archivos": {}}', encoding="utf-8")
    with pytest.raises(ValueError, match="todos los assets"):
        I.registrar(destino, raiz, m)
    assert json.loads(registro.read_text())["de_serie"] == {}


def test_fuera_de_la_fuente_y_mod_editable_se_conservan(tmp_path):
    raiz, destino, m, rel = mini(tmp_path)
    with pytest.raises(ValueError, match="carpeta fuente"):
        I.incluir(raiz, raiz, m)
    n = copy.deepcopy(m)
    fila = n["componentes"]["sonidos-genny"]["archivos"][rel]
    fila["fuente"] = "../escapado"
    with pytest.raises(ValueError, match="fuera"):
        I.incluir(destino, raiz, n)
    mod = raiz / "componentes_extra/mod_marisma_negra/_paquete/marisma_negra.pbm"
    mod.parent.mkdir(parents=True)
    mod.write_bytes(b"mod-verificado")
    manifest = {"componentes": {"mod-marisma_negra": {"version": 10, "tipo": "mod", "archivos": {
        "data/mods/marisma_negra.pbm": {"fuente": mod.relative_to(raiz).as_posix(),
                                     "sha256": hashlib.sha256(mod.read_bytes()).hexdigest()}}}}}
    editable = destino / "data/mods/marisma_negra.json"
    editable.parent.mkdir(parents=True)
    editable.write_bytes(b"propio")
    with pytest.raises(ValueError, match="mod editable"):
        I.incluir(destino, raiz, manifest)
    assert not editable.with_suffix(".pbm").exists()


def test_los_recibos_del_candidato_siguen_la_base_verificada():
    m = I.leer()
    assert m["version_base"] == VERSION_BASE
    assert smoke.INCLUIDOS == {cid: comp["version"] for cid, comp in m["componentes"].items()}
    assert all(m["versiones_autor"][cid] == version for cid, version in smoke.INCLUIDOS.items())
    assert smoke.IDIOMA_EN == m["versiones_autor"]["idioma-en"]


def test_assets_reales_puente_packs_y_componentes_nativos(tmp_path, monkeypatch):
    runtime = tmp_path / "PuertoBravo"
    docs = {p["id"]: p for p in I.packs_documentados()}
    manifest = I.leer()
    total = sum(len(x["archivos"]) for x in manifest["componentes"].values())
    assert total > 3000
    assert I.incluir(runtime) == total
    puente = runtime / "data/datos/voces_puente"
    voces_antes = sorted(p.relative_to(puente).as_posix() for p in puente.rglob("*.ogg"))
    assert voces_antes and not (runtime / "data/voces").exists()
    # Se usa el publicador real: la reparación posterior solo fija IDs/versiones
    # de los cuatro componentes cuya lista completa acaba de verificarse.
    assert CD.recorrer(str(runtime / "data")) > 0
    assert not list((runtime / "data/sonidos").rglob("*.json"))
    definir = PC.definir
    monkeypatch.setattr(PC, "DIST", str(runtime))
    monkeypatch.setattr(PC, "definir", lambda: definir(str(runtime)))
    monkeypatch.setattr(PC, "EXTRAS", set())
    monkeypatch.setattr(PC, "ORIGEN", {})
    monkeypatch.setattr(PC, "META", {})
    assert PC.main(["de-serie"]) == 0
    esperado = {cid: c["version"] for cid, c in manifest["componentes"].items()}
    assert I.registrar(runtime) == esperado
    monkeypatch.setattr(rutas, "DATA", str(runtime / "data"))
    monkeypatch.setattr(rutas, "PACKS", str(runtime / "data/sonidos"))
    monkeypatch.setattr(rutas, "base", lambda: str(runtime))
    assert voces.recoger_puente() == len(voces_antes)
    assert not puente.exists()
    assert sorted(p.relative_to(runtime / "data/voces").as_posix()
                  for p in (runtime / "data/voces").rglob("*.ogg")) == voces_antes
    instalados = C.instalados()
    for cid, version in esperado.items():
        assert instalados[cid] == version
    assert "sonidos-modelado_fisico" not in instalados
    publicados = {cid: SimpleNamespace(id=cid, tipo=c["tipo"], nombre=cid, version=c["version"], requiere=VERSION_BASE)
                  for cid, c in manifest["componentes"].items()}
    assert C.novedades(publicados) == []
    for c in publicados.values():
        c.version += 1
    assert {c.id for c, _v in C.novedades(publicados)} == set(esperado)
    presentes = {p["id"]: p for p in packs.listar()}
    assert {"genny", "modelado_fisico", "alquimia"} <= set(presentes)
    for ident in ("genny", "modelado_fisico", "alquimia"):
        assert docs[ident]["n"] == presentes[ident]["n"]
        assert docs[ident]["nombre"] == presentes[ident]["nombre"]
        assert docs[ident]["clase"] == presentes[ident]["clase"]
    assert presentes["alquimia"]["clase"]["tipo"] == "extendido"
    assert presentes["modelado_fisico"]["clase"]["tomas"] > 0
    assert cifrado.leer_json(str(runtime / "data/mods/marisma_negra.pbm"))["mapas"]
    # El recibo detecta después una instalación incompleta, permitiendo repararla.
    roto = next(iter(manifest["componentes"]["sonidos-genny"]["archivos"]))
    (runtime / roto).unlink()
    assert "sonidos-genny" not in C.instalados()


def test_exportacion_nativa_usa_mundo_hidratado_y_no_toca_fuentes(tmp_path, monkeypatch):
    fuente = I.RAIZ
    runtime = tmp_path / "PuertoBravo"
    shutil.copytree(fuente / "data/datos", runtime / "data/datos")
    shutil.copytree(fuente / "data/mods", runtime / "data/mods")
    I.incluir(runtime)
    firma = runtime / "data/datos/mundo.firma"
    firma.write_bytes(b"firma antigua")
    # La ausencia de una clave de publicar es el flujo real de una compilación CI.
    monkeypatch.setattr(rutas, "base", lambda: str(tmp_path / "sin-claves"))
    archivos = ("servidor/mundo.json", "data/mods/new_calder.json", "data/datos/ciudad.json")
    antes = {rel: hashlib.sha256((fuente / rel).read_bytes()).hexdigest() for rel in archivos}
    data_antes, mods_antes = rutas.DATA, rutas.MODS
    resultado = EM.exportar(runtime)
    assert rutas.DATA == data_antes and rutas.MODS == mods_antes
    assert not firma.exists() and not resultado["firmado"]
    uno = runtime / "lib/servidor/mundo.json"
    dos = runtime / "servidor/otros_sistemas/servidor/mundo.json"
    assert uno.read_bytes() == dos.read_bytes()
    publicado = json.loads(uno.read_bytes())
    assert resultado["huella"] == publicado["huella"]
    with EM.datos_compilados(runtime):
        datos = EM.mundo.cargar_datos(traducir=False)
        assert "marisma_negra" in {m["id"] for m in datos["mapas"]}
        assert "mn_fisga" in {a["id"] for a in datos["armas"]}
    assert "marisma_negra" not in publicado["mapas"] and "mn_fisga" not in publicado["armas"]
    assert "mn_barca" not in publicado["modelos"] and "mn01" not in publicado["misiones"]
    assert "gas_pimienta" not in publicado["armas"]
    assert "joyeria_pb" not in {l["id"] for m in publicado["mapas"].values() for l in m["lugares"]}
    assert {rel: hashlib.sha256((fuente / rel).read_bytes()).hexdigest() for rel in archivos} == antes
    # Control positivo sobre la copia temporal: la exportación sí responde a
    # permisos distintos; no usa una huella fija ni el mundo fuente sin extras.
    archivo_mod = runtime / "data/mods/marisma_negra.pbm"
    mod = cifrado.leer_json(str(archivo_mod))
    assert mod["info"]["sin_conexion"]
    mod["info"]["sin_conexion"] = False
    cifrado.escribir_json(str(archivo_mod), mod, cifrado=True)
    segundo = EM.exportar(runtime)
    assert segundo["huella"] != resultado["huella"]
    assert "marisma_negra" in json.loads(uno.read_bytes())["mapas"]


def test_cambios_comunitarios_no_ocultan_la_siguiente_version_del_autor(tmp_path, monkeypatch):
    raiz, destino, m, rel = mini(tmp_path)
    I.incluir(destino, raiz, m)
    catalogo = destino / "data/idiomas/en/textos.json"
    catalogo.parent.mkdir(parents=True)
    propio = b'{"textos":{"autor":"author","comunidad":"our added text"}}'
    catalogo.write_bytes(propio)
    recibo = destino / "data" / C.ARCHIVO_SERIE
    datos = {"de_serie": {"idioma-en": 18, "musica-comunidad": 42, "solo-comunidad": 9},
             "archivos": {"idioma-en": ["data/idiomas/en/textos.json"]}}
    recibo.write_text(json.dumps(datos), encoding="utf-8")
    m["versiones_autor"] = {"idioma-en": 17, "idioma-pl": 11, "sonidos-genny": 9}
    I.registrar(destino, raiz, m)
    monkeypatch.setattr(rutas, "DATA", str(destino / "data"))
    monkeypatch.setattr(rutas, "base", lambda: str(destino))
    instalados = C.instalados()
    assert instalados["idioma-en"] == 17
    assert instalados["musica-comunidad"] == 42 and instalados["solo-comunidad"] == 9
    assert "idioma-pl" not in instalados
    nuevo = SimpleNamespace(id="idioma-en", tipo="idioma", nombre="English", version=18, requiere="1.8.6")
    assert C.novedades({nuevo.id: nuevo}) == [(nuevo, 17)]
    assert catalogo.read_bytes() == propio
