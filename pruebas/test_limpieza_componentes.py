"""Los mods publicados conservan sus bytes y no autorizan contenido personal."""
import copy
import hashlib
import json
import os
import shutil

import pytest

from herramientas import comprobar_limpio as L, incluir_componentes_comunidad as I
from juego import cifrado, componentes as C

pytestmark = pytest.mark.unit


def publicado(tmp_path):
    raiz = tmp_path / "PuertoBravo"
    manifiesto = I.leer()
    componente = manifiesto["componentes"]["mod-marisma_negra"]
    relativa = "data/mods/marisma_negra.pbm"
    ficha = componente["archivos"][relativa]
    fuente = I.RAIZ / ficha["fuente"]
    destino = raiz / relativa
    destino.parent.mkdir(parents=True)
    shutil.copyfile(fuente, destino)
    assert componente["version"] == manifiesto["versiones_autor"]["mod-marisma_negra"] == 10
    assert hashlib.sha256(destino.read_bytes()).hexdigest() == ficha["sha256"]
    return raiz, destino


def test_mod_publicado_original_se_admite_sin_confiar_en_el_recibo(tmp_path):
    raiz, mod = publicado(tmp_path)
    assert cifrado.esta_cifrado(str(mod))
    assert cifrado.leer_json(str(mod))["info"]["sin_conexion"] is True
    assert L.mods_incluidos(raiz) == ({"marisma_negra.pbm"}, [])
    assert L.comprobar_mods(raiz) == []
    assert not (raiz / "data" / C.ARCHIVO_SERIE).exists()


def test_mod_alterado_con_cifrado_valido_no_se_admite(tmp_path):
    raiz, mod = publicado(tmp_path)
    datos = cifrado.leer_json(str(mod))
    datos["info"]["sin_conexion"] = False
    cifrado.escribir_json(str(mod), datos, cifrado=True)
    assert cifrado.leer_json(str(mod))["info"]["sin_conexion"] is False
    admitidos, errores = L.mods_incluidos(raiz)
    assert "marisma_negra.pbm" not in admitidos
    assert "Mod incluido modificado: " + os.path.join("data", "mods", mod.name) in errores
    assert L.comprobar_mods(raiz)


@pytest.mark.parametrize("nombre", ["privado.pbm", "marisma_negra_copia.pbm", "marisma_negra.json"])
def test_archivo_no_inventariado_sigue_siendo_personal(tmp_path, nombre):
    raiz, mod = publicado(tmp_path)
    ajeno = mod.with_name(nombre)
    shutil.copyfile(mod, ajeno)
    assert "Mod personal: " + os.path.join("data", "mods", nombre) in L.comprobar_mods(raiz)


def test_recibo_runtime_no_autoriza_otro_mod(tmp_path):
    raiz, mod = publicado(tmp_path)
    personal = mod.with_name("personal.pbm")
    shutil.copyfile(mod, personal)
    recibo = raiz / "data" / C.ARCHIVO_SERIE
    recibo.write_text(json.dumps({"de_serie": {"mod-personal": 10}, "archivos": {
        "mod-personal": ["data/mods/personal.pbm"]}}), encoding="utf-8")
    assert "Mod personal: " + os.path.join("data", "mods", personal.name) in L.comprobar_mods(raiz)


def test_mod_incluido_ausente_es_un_error(tmp_path):
    raiz, mod = publicado(tmp_path)
    mod.unlink()
    assert L.comprobar_mods(raiz) == ["Falta " + os.path.join("data", "mods", mod.name)]


@pytest.mark.parametrize("relativa", ["data/mods/../personal.pbm", "data/mods/sub/marisma_negra.pbm"])
def test_manifiesto_no_puede_ampliar_la_carpeta_de_mods(tmp_path, monkeypatch, relativa):
    raiz, _ = publicado(tmp_path)
    manifiesto = copy.deepcopy(I.leer())
    archivos = manifiesto["componentes"]["mod-marisma_negra"]["archivos"]
    archivos[relativa] = archivos.pop("data/mods/marisma_negra.pbm")
    monkeypatch.setattr(I, "leer", lambda: manifiesto)
    admitidos, errores = L.mods_incluidos(raiz)
    assert not admitidos
    assert errores == ["Ruta de mod incluido no válida: " + relativa]


def test_limpieza_completa_conserva_reglas_personales_y_de_cifrado(tmp_path):
    raiz, mod = publicado(tmp_path)
    guardado = raiz / "data/partidas/privado.json"
    guardado.parent.mkdir()
    guardado.write_text("{}", encoding="utf-8")
    publico = mod.with_name("publico.pbm")
    publico.write_text("{}", encoding="utf-8")
    errores = L.comprobar(raiz)
    assert "Mod personal: " + os.path.join("data", "mods", "publico.pbm") in errores
    assert "Sin proteger: " + os.path.join("data", "mods", "publico.pbm") in errores
    assert "Dato personal: " + os.path.join("data", "partidas", "privado.json") in errores
    assert not any("marisma_negra.pbm" in e for e in errores)
