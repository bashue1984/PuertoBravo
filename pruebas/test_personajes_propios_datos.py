"""La biblioteca conserva plantillas de creación, nunca partidas ni recursos."""
import copy
import os
from pathlib import Path

import pytest

from juego import cifrado, personajes_propios as P, rutas, vida, vozgen

# Capturada antes de los fixtures que aíslan _ruta: el caso entre formatos
# ejercita el selector de ruta real, dentro de su propio rutas.DATA temporal.
_RUTA_NATIVA = P._ruta


@pytest.fixture
def biblioteca(monkeypatch, tmp_path):
    ruta = tmp_path / "config" / "personajes_propios.json"
    monkeypatch.setattr(P, "_ruta", lambda: str(ruta))
    return ruta


def propio(nombre="Lía", ventaja="fortaleza"):
    return vida.personaje_propio(nombre, "Del Mar", "m",
                                {"conduccion": 2, "punteria": 3, "resistencia": 2, "pesca": 1},
                                ventaja, "sam", "Lía")


def clave(pj):
    return vozgen.Personaje(pj["nombre"], pj["apellido"], pj["genero"], pj["voz"], pj["dicho"]).clave()


@pytest.mark.parametrize("protegido", [False, True])
def test_crear_leer_y_reutilizar_conserva_identidad_y_cache_nativas(biblioteca, monkeypatch, protegido):
    monkeypatch.setattr(cifrado, "COMPILADO", protegido)
    assert P.listar() == [] and not biblioteca.exists()
    entrada = propio()
    antes = copy.deepcopy(entrada)
    registro = P.crear(entrada)
    assert entrada == antes and len(registro["id"]) == 32 and registro["id"] != "propio"
    assert cifrado.esta_cifrado(str(biblioteca)) is protegido
    # Carga de disco: no hay estado global que simule persistencia.
    almacenado = cifrado.leer_json(str(biblioteca))
    assert almacenado == {"version": 1, "personajes": [registro]}
    assert set(registro["creacion"]) == {"nombre", "apellido", "genero", "voz", "dicho", "ventaja", "niveles"}
    assert not ({"dinero", "botiquines", "salud_max", "hab", "stats"} & set(registro["creacion"]))
    seleccionado = P.personaje(P.listar()[0])
    assert seleccionado == antes and seleccionado["id"] == "propio"
    assert clave(seleccionado) == clave(antes)
    registro["creacion"]["niveles"]["pesca"] = 5
    seleccionado["salud_max"] = 999
    assert P.personaje(P.listar()[0]) == antes


@pytest.mark.parametrize("ventaja", [v[0] for v in vida.VENTAJAS])
def test_cada_ventaja_se_deriva_al_seleccionar_sin_guardar_regalos(biblioteca, ventaja):
    entrada = propio(ventaja=ventaja)
    registro = P.crear(entrada)
    assert P.personaje(registro) == entrada
    assert "botiquines" not in registro["creacion"]
    for campo in vida.VENTAJAS[next(i for i, v in enumerate(vida.VENTAJAS) if v[0] == ventaja)][3]:
        assert campo not in registro["creacion"]


def test_mismos_nombres_tienen_ids_distintos_y_borrar_no_borra_sonidos_ni_partidas(biblioteca):
    uno, dos = P.crear(propio()), P.crear(propio())
    assert uno["id"] != dos["id"] and clave(P.personaje(uno)) == clave(P.personaje(dos))
    raiz = biblioteca.parent.parent
    sonido, partida = raiz / "voces_generadas" / "comun.ogg", raiz / "partidas" / "uno.pbs"
    for archivo in (sonido, partida):
        archivo.parent.mkdir(exist_ok=True)
        archivo.write_bytes(b"contenido existente")
    assert P.borrar(uno["id"], expected_record=uno) is True
    assert P.listar() == [dos]
    assert sonido.read_bytes() == partida.read_bytes() == b"contenido existente"
    assert P.borrar(uno["id"]) is False
    with pytest.raises(P.Conflicto):
        P.borrar(uno["id"], expected_record=uno)


def test_edicion_conserva_uuid_y_rechaza_callbacks_obsoletos(biblioteca):
    original = P.crear(propio())
    nuevo = propio("Clara")
    nuevo["dicho"] = "Clara"
    editado = P.editar(original["id"], nuevo, expected_record=original)
    assert editado["id"] == original["id"] and P.personaje(editado) == nuevo
    assert clave(P.personaje(editado)) != clave(P.personaje(original))
    bytes_actuales = biblioteca.read_bytes()
    for accion in (lambda: P.editar(original["id"], propio(), expected_record=original),
                   lambda: P.borrar(original["id"], expected_record=original)):
        with pytest.raises(P.Conflicto):
            accion()
        assert biblioteca.read_bytes() == bytes_actuales


@pytest.mark.parametrize("campo,valor", [
    ("id", "dani"), ("nombre", ""), ("nombre", "x" * 21), ("nombre", "../Ana"),
    ("genero", "otro"), ("voz", "otra"), ("ventaja", []), ("dicho", None),
    ("pesca", True), ("pesca", float("nan")), ("pesca", -1), ("pesca", 6),
    ("conduccion", 5), ("dinero", 1000000), ("salud_max", 999), ("stats", {}),
])
def test_rechaza_plantillas_ajenas_incompletas_o_con_progreso_sin_escribir(biblioteca, campo, valor):
    entrada = propio()
    entrada[campo] = valor
    with pytest.raises(P.Error):
        P.crear(entrada)
    assert not biblioteca.exists()


def test_ceros_de_habilidad_son_validos_pero_no_booleanos(biblioteca):
    entrada = vida.personaje_propio("Ana")
    entrada.update({h: 0 for h in vida.HAB_NOMBRE})
    registro = P.crear(entrada)
    assert registro["creacion"]["niveles"] == {h: 0 for h in vida.HAB_NOMBRE}
    assert P.personaje(registro) == vida.personaje_propio("Ana")


@pytest.mark.parametrize("cambio", ["version", "lista", "duplicado", "campo", "habilidad", "voz", "id", "ventaja"])
def test_archivo_malformado_es_error_y_nunca_se_sobrescribe_como_vacio(biblioteca, cambio):
    registro = P.crear(propio())
    datos = cifrado.leer_json(str(biblioteca))
    if cambio == "version":
        datos["version"] = True
    elif cambio == "lista":
        datos["personajes"] = {}
    elif cambio == "duplicado":
        datos["personajes"].append(copy.deepcopy(registro))
    elif cambio == "campo":
        datos["personajes"][0]["creacion"]["dinero"] = 800
    elif cambio == "habilidad":
        datos["personajes"][0]["creacion"]["niveles"]["pesca"] = True
    elif cambio == "voz":
        datos["personajes"][0]["creacion"]["voz"] = {}
    elif cambio == "id":
        datos["personajes"][0]["id"] = "dani"
    else:
        datos["personajes"][0]["creacion"]["ventaja"] = []
    cifrado.escribir_json(str(biblioteca), datos)
    antes = biblioteca.read_bytes()
    for accion in (P.listar, lambda: P.crear(propio()),
                   lambda: P.editar(registro["id"], propio()), lambda: P.borrar(registro["id"])):
        with pytest.raises(P.Error):
            accion()
        assert biblioteca.read_bytes() == antes


@pytest.mark.parametrize("contenido", [b"{truncado", b"\xff", cifrado.MARCA + b"roto"])
def test_bytes_corruptos_no_se_tratan_como_biblioteca_ausente(biblioteca, contenido):
    biblioteca.parent.mkdir(parents=True)
    biblioteca.write_bytes(contenido)
    with pytest.raises(P.Error):
        P.crear(propio())
    assert biblioteca.read_bytes() == contenido


def test_limites_del_archivo_y_de_registros_son_explicitos(biblioteca, monkeypatch):
    monkeypatch.setattr(P, "MAX_PERFILES", 2)
    P.crear(propio())
    P.crear(propio())
    antes = biblioteca.read_bytes()
    with pytest.raises(P.Error):
        P.crear(propio())
    assert biblioteca.read_bytes() == antes
    monkeypatch.setattr(P, "MAX_ARCHIVO", len(antes) - 1)
    with pytest.raises(P.Error):
        P.listar()
    assert biblioteca.read_bytes() == antes


def test_validacion_del_pendiente_falla_antes_de_publicar_y_reintento_no_duplica(biblioteca, monkeypatch):
    original = P.crear(propio())
    antes = biblioteca.read_bytes()
    leer = cifrado.leer_json

    def lectura(ruta):
        return {"version": 1, "personajes": []} if str(ruta).endswith(".pendiente") else leer(ruta)

    with monkeypatch.context() as contexto:
        contexto.setattr(cifrado, "leer_json", lectura)
        with pytest.raises(P.Error):
            P.crear(propio("Clara"))
    assert biblioteca.read_bytes() == antes and P.listar() == [original]
    assert list(biblioteca.parent.iterdir()) == [biblioteca]
    creado = P.crear(propio("Clara"))
    assert P.listar() == [original, creado]


def test_fallo_del_reemplazo_conserva_original_y_limpia_solo_pendientes(biblioteca, monkeypatch):
    registro = P.crear(propio())
    antes, reemplazar = biblioteca.read_bytes(), os.replace

    def fallo(origen, destino):
        if os.fspath(destino) == str(biblioteca):
            raise PermissionError("destino ocupado")
        return reemplazar(origen, destino)

    with monkeypatch.context() as contexto:
        contexto.setattr(os, "replace", fallo)
        with pytest.raises(P.Error):
            P.borrar(registro["id"], expected_record=registro)
    assert biblioteca.read_bytes() == antes and P.listar() == [registro]
    assert list(biblioteca.parent.iterdir()) == [biblioteca]


def test_cambio_observado_durante_escritura_se_conserva_y_rechaza_nuestro_cambio(biblioteca, monkeypatch):
    registro = P.crear(propio())
    escribir = cifrado.escribir_json
    externo = {"version": 1, "personajes": []}

    def cambio(ruta, datos, *args, **kwargs):
        escribir(ruta, datos, *args, **kwargs)
        if str(ruta).endswith(".pendiente"):
            escribir(str(biblioteca), externo)

    with monkeypatch.context() as contexto:
        contexto.setattr(cifrado, "escribir_json", cambio)
        with pytest.raises(P.Conflicto):
            P.editar(registro["id"], propio("Clara"), expected_record=registro)
    assert cifrado.leer_json(str(biblioteca)) == externo


def test_fuente_compilado_fuente_comparte_ruta_y_no_resucita_perfiles_borrados(monkeypatch, tmp_path):
    monkeypatch.setattr(rutas, "DATA", str(tmp_path / "data"))
    monkeypatch.setattr(P, "_ruta", _RUTA_NATIVA)
    monkeypatch.setattr(cifrado, "COMPILADO", False)
    ruta = Path(P._ruta())
    assert ruta == tmp_path / "data" / "config" / "personajes_propios.pbc"
    registro = P.crear(propio())
    assert not cifrado.esta_cifrado(str(ruta))
    monkeypatch.setattr(cifrado, "COMPILADO", True)
    assert Path(P._ruta()) == ruta and P.listar() == [registro]
    assert P.borrar(registro["id"], expected_record=registro)
    assert cifrado.esta_cifrado(str(ruta))
    monkeypatch.setattr(cifrado, "COMPILADO", False)
    assert Path(P._ruta()) == ruta and P.listar() == []
    assert list(ruta.parent.iterdir()) == [ruta]
    # No hay migración ni recuperación desde otro nombre de archivo. Ni una
    # copia antigua legible puede restaurar un perfil eliminado del canónico.
    otra = ruta.with_suffix(".json")
    cifrado.escribir_json(str(otra), {"version": 1, "personajes": [registro]}, cifrado=False)
    copia = otra.read_bytes()
    assert P.listar() == []
    ruta.unlink()
    assert P.listar() == [] and otra.read_bytes() == copia
    ruta.write_bytes(b"roto")
    with pytest.raises(P.Error):
        P.listar()
    assert ruta.read_bytes() == b"roto" and otra.read_bytes() == copia
