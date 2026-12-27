"""Los datos de serie y los mods de serie, pasados por el comprobador del editor de mods (issue 127, E7).

El esquema de cada dato vive en editor/esquema*.py, como los formularios del editor. El juego convierte cada valor por su
cuenta y, si falta o viene mal, usa el de serie sin decir nada: una clave mal escrita en data/datos o en un mod no se nota.
Estas pruebas pasan cada archivo por editor.modelo.comprobar y miran que el editor conozca todas sus claves.

Los datos de serie se comprueban todos juntos, como los ve el juego (una referencia de un archivo apunta a lo de otro).
Los servicios que los datos comunes prestan en localidades de los mods de serie se contrastan con esos mapas.
Cada mod por separado sigue pasando el comprobador con el catálogo de la base, sin acceso a ningún otro mod."""
import copy
import glob
import json
import os

import pytest

from editor import modelo
from editor.esquema import ESQUEMAS, SECCIONES
from juego import cifrado, mundo, policia_golpes, robo_vehiculos

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONOCIDOS = os.path.join(RAIZ, "pruebas", "esquemas_errores_conocidos.json")
MODS_DE_SERIE = ["costa_dorada", "oficios_y_recados", "valdeolmos", "motor_y_asfalto", "penas_altas", "isla_de_los_vientos",
                 "noches_de_neon", "bahia_del_ocaso", "el_diablo", "rocaviva", "new_calder", "tierra_mansa",
                 "san_damian", "nadie_salio_del_muelle"]
CLAVES_EDITOR = {c for c, _, _ in SECCIONES}
GRUPOS = sorted(n for n in dir(mundo) if n.startswith("SECCIONES_"))


@pytest.fixture(scope="module")
def catalogo():
    return modelo.Catalogo()


@pytest.fixture(scope="module")
def catalogo_serie(catalogo):
    return catalogo.para_datos_de_serie(
        modelo.Mod.cargar(os.path.join(RAIZ, "data", "mods", nombre + ".json")) for nombre in MODS_DE_SERIE
    )


def _claves_desconocidas(d, donde, out):
    """Las claves que el editor no conoce (las guarda en «_extra» al abrir el archivo), con su sitio: sección.clave."""
    if isinstance(d, dict):
        out.extend(f"{donde}.{k}" for k in d.get("_extra", {}))
        for k, v in d.items():
            if k != "_extra":
                _claves_desconocidas(v, f"{donde}.{k}", out)
    elif isinstance(d, list):
        for x in d:
            _claves_desconocidas(x, donde, out)
    return out


def _datos_de_serie_juntos():
    """Todos los archivos de data/datos en uno, como si fueran un solo mod: las listas de cada sección, seguidas, y los
    mapas de data/datos/mapas (con la ciudad) en la sección de localidades."""
    junto = {}
    for ruta in sorted(glob.glob(os.path.join(RAIZ, "data", "datos", "*.json"))):
        crudo = cifrado.leer_json(ruta)
        if os.path.basename(ruta) == "ciudad.json":
            crudo = {"mapas": [crudo]}
        for k, v in crudo.items():
            if k in CLAVES_EDITOR and isinstance(v, list):
                junto.setdefault(k, []).extend(v)
            elif k in CLAVES_EDITOR and isinstance(v, dict):
                junto.setdefault(k, {}).update(v)
    for ruta in sorted(glob.glob(os.path.join(RAIZ, "data", "datos", "mapas", "*.json"))):
        junto.setdefault("mapas", []).append(cifrado.leer_json(ruta))
    return modelo.Mod.desde_crudo(junto)


@pytest.mark.parametrize("grupo", GRUPOS)
def test_cada_seccion_de_los_datos_tiene_esquema(grupo):
    sin = [k for k in getattr(mundo, grupo) if k not in CLAVES_EDITOR]
    assert not sin, f"mundo.{grupo}: {sin} no tienen esquema en editor/esquema*.py; el editor no puede abrirlas ni comprobarlas"


def test_la_vida_cotidiana_tiene_esquema_entera():
    sin = [k for k in mundo.SECCIONES_VIDA_COTIDIANA if k not in CLAVES_EDITOR]
    assert not sin, sin


@pytest.mark.parametrize("nombre", MODS_DE_SERIE)
def test_los_mods_de_serie_pasan_el_comprobador(nombre, catalogo):
    mod = modelo.Mod.cargar(os.path.join(RAIZ, "data", "mods", nombre + ".json"))
    errores, _ = modelo.comprobar(mod, catalogo)
    assert not errores, errores
    desconocidas = [x for k, v in mod.secciones.items() for x in _claves_desconocidas(v, k, [])]
    assert not desconocidas, f"Claves que el editor no conoce (y que el juego quizá tampoco): {desconocidas}"


def test_los_datos_de_serie_no_tienen_errores_nuevos(catalogo_serie):
    errores, _ = modelo.comprobar(_datos_de_serie_juntos(), catalogo_serie)
    with open(CONOCIDOS, encoding="utf-8") as f:
        conocidos = json.load(f)["errores"]
    assert conocidos == []
    nuevos = [e for e in errores if e not in conocidos]
    assert not nuevos, ("Errores nuevos en data/datos según el editor de mods: " + "\n".join(nuevos))
    arreglados = [e for e in conocidos if e not in errores]
    assert not arreglados, f"Ya no salen: quítalos de {os.path.basename(CONOCIDOS)}: {arreglados}"


def test_los_datos_de_serie_pasan_el_comprobador(catalogo_serie):
    errores, _ = modelo.comprobar(_datos_de_serie_juntos(), catalogo_serie)
    assert not errores, errores


def test_el_editor_conoce_todas_las_claves_de_los_datos_de_serie():
    mod = _datos_de_serie_juntos()
    desconocidas = sorted({x for k, v in mod.secciones.items() for x in _claves_desconocidas(v, k, [])})
    assert desconocidas == [], (
        f"Claves de data/datos que el editor no conoce: {desconocidas}. Si es una clave nueva del juego, ponle su campo en "
        "editor/esquema*.py; si está mal escrita, el juego tampoco la lee.")


def test_el_editor_conoce_el_ritmo_del_cuerpo():
    mod = _datos_de_serie_juntos()
    assert not [x for k, v in mod.secciones.items() for x in _claves_desconocidas(v, k, [])]


def test_el_buscador_de_claves_desconocidas_las_ve():
    d = modelo.Mod.desde_crudo({"necesidades": [{"id": "general", "sucio_umbral": 60, "sucio_umbarl": 50}]})
    assert _claves_desconocidas(d.secciones["necesidades"], "necesidades", []) == ["necesidades.sucio_umbarl"]


def test_servicios_de_serie_exigen_mapa_y_lugar_reales_y_no_conectan_mods_ajenos(catalogo, catalogo_serie):
    mod = modelo.Mod.desde_crudo({
        "aguas_limpieza": [{"id": "rio", "nombre": "Río", "sitios": [{"mapa": "valdeolmos", "lugar": "vo_rio"}]}],
        "iglesias": [{"id": "ermita", "lugar": "vo_ermita", "cura": "Fermín"}],
        "localidades_alcaldia": [{"id": "penas_altas", "despacho": "pa_plaza"}],
    })
    assert modelo.comprobar(mod, catalogo_serie)[0] == []
    assert "valdeolmos" not in dict(catalogo.opciones("mapa", mod))
    errores, _ = modelo.comprobar(mod, catalogo)
    for ident in ("valdeolmos", "vo_rio", "vo_ermita", "pa_plaza"):
        assert any(ident in e for e in errores)
    # Una orilla y un despacho existentes, pero en otros pueblos, tampoco sirven.
    mod.secciones["aguas_limpieza"][0]["sitios"][0]["lugar"] = "pa_lago_pesca"
    mod.secciones["localidades_alcaldia"][0]["despacho"] = "vo_plaza"
    mod.secciones["iglesias"][0]["lugar"] = "vo_ermita_inexistente"
    errores, _ = modelo.comprobar(mod, catalogo_serie)
    for ident in ("pa_lago_pesca", "vo_plaza", "vo_ermita_inexistente"):
        assert any(ident in e for e in errores)


def _errores_de(catalogo, esquema, fila, **contexto):
    errores = []
    modelo._recorrer(esquema, fila, catalogo, modelo.Mod(), esquema, errores, [], **contexto)
    return errores


def test_las_tiendas_conocen_el_catalogo_real_y_rechazan_articulos_ajenos(catalogo):
    mod = modelo.Mod()
    mod.secciones["objetos"].append({"id": "bolsa_de_tela", "nombre": "Bolsa de tela"})
    opciones = dict(catalogo.opciones("vendible", mod))
    assert {"escaner", "guantes", "gas_pimienta", "bolsa_de_tela"} <= opciones.keys()
    assert "bolsa_de_tela" not in dict(catalogo.opciones("vendible"))
    mod.secciones["armas"].append({"id": "gas_pimienta", "donde": "farmacia", "tambien_en": ["farmacia"]})
    assert "gas_pimienta" not in dict(catalogo.opciones("vendible", mod))
    lugar = {"id": "mercado", "nombre": "Mercado", "tipo": "tienda", "vende": ["sin_ficha"]}
    assert any("sin_ficha" in e for e in _errores_de(catalogo, "lugar", lugar))


@pytest.mark.parametrize("tipo", ["ring", "galeria"])
def test_marcadores_de_recinto_no_son_sitios_de_calle(catalogo, tipo):
    lugar = {"id": "dentro", "tipo": tipo, "nombre": "Dentro", "bloque": [0, 0], "lado": "S"}
    assert any(tipo in e for e in _errores_de(catalogo, "lugar", lugar))
    assert _errores_de(catalogo, "lugar", lugar, recinto=True) == []
    lugar["tipo"] = "sin_recinto"
    assert any("sin_recinto" in e for e in _errores_de(catalogo, "lugar", lugar, recinto=True))


def test_efectos_del_taller_y_variaciones_del_presupuesto(catalogo):
    efecto = next(c for c in ESQUEMAS["mejora"]["campos"] if c["k"] == "efecto")
    assert set(robo_vehiculos.SEGURIDAD) <= dict(efecto["ops"]).keys()
    mejora = {"id": "prueba", "nombre": "Prueba", "precio": 10, "efecto": "sin_efecto"}
    assert any("sin_efecto" in e for e in _errores_de(catalogo, "mejora", mejora))
    fila = {"clave": "autobus", "valor": -.2}
    assert not _errores_de(catalogo, "tarifa_nivel_alcaldia", fila)
    assert _errores_de(catalogo, "factor_alcaldia", fila)
    for valor in (-1.1, 101, "barato", True):
        assert _errores_de(catalogo, "tarifa_nivel_alcaldia", dict(fila, valor=valor))


@pytest.mark.parametrize("clave", ["atenuante_entrega", "atenuante_rehenes"])
def test_porcentaje_y_frase_independientes_sin_perder_datos_antiguos(catalogo, clave):
    aj = copy.deepcopy(policia_golpes.AJ)
    campo = aj.clave_lista(clave)
    assert campo != clave
    esquema = "ajuste_policia_golpes"
    claves = [c["k"] for c in ESQUEMAS[esquema]["campos"]]
    assert claves.count(campo) == claves.count(clave) == 1
    for original in ({clave: 15}, {clave: ["texto"]}, {clave: 15, campo: ["texto"]}):
        crudo = {"id": "general", **original}
        editable = modelo.desempaquetar(esquema, crudo)
        assert not _errores_de(catalogo, esquema, editable)
        guardado = modelo.empaquetar(esquema, editable)
        assert guardado == crudo
        aj.configurar({"policia_golpes": [guardado]})
        assert aj(clave) == (15 if clave in editable else aj._n[clave])
        assert aj.lista(clave) == (["texto"] if campo in editable else aj._l[clave])
    for erroneo in ({clave: -1}, {clave: 101}, {clave: [20]}, {clave: "texto"}, {clave: 12, campo: 13}):
        editable = modelo.desempaquetar(esquema, {"id": "general", **erroneo})
        assert _errores_de(catalogo, esquema, editable)


def test_perfiles_conservan_sus_planes_reales_y_rechazan_referencias_inventadas(catalogo):
    fichero = os.path.join(RAIZ, "data", "datos", "vida_protagonista.json")
    perfiles = {p["id"]: p["gustos"] for p in cifrado.leer_json(fichero)["perfiles_citas"] if p.get("gustos")}
    for ident in ("diego", "noelia", "tomas"):
        assert perfiles[ident] == ["paseo"]
    for ident in ("amparo", "alvaro", "ernesto"):
        assert perfiles[ident] == ["cena"]
    invalido = {"id": "perfil", "nombre": "Adela", "genero": "m", "gustos": ["plan_sin_ficha"]}
    assert any("plan_sin_ficha" in e for e in _errores_de(catalogo, "perfil_citas", invalido))
