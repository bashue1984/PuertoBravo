"""El reparto conserva nodos, fallos, omisiones y aislamiento de procesos reales."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
import sys
import threading

import pytest

from herramientas import probar_rapido as P, trozos_ciclo as T

ORIGEN = Path(P.RAIZ)
ANUALES = [T.ARCHIVO + "::" + T.ANUAL + v + "]" for v in ("0.1", "1", "12")]
OTRAS = [T.ARCHIVO + "::test_corto_" + str(i) for i in range(45)]


@pytest.mark.parametrize("tiempos", [{}, {"obsoleto::test": 999999},
                                    {"roto": "nan", ANUALES[0]: float("nan"), OTRAS[0]: -4},
                                    {ANUALES[0]: True, OTRAS[0]: None}])
def test_frio_obsoleto_o_malformado_conserva_48_nodos_y_separa_los_tres_anos(tiempos):
    nodos = OTRAS[:2] + ANUALES + OTRAS[2:]
    p = T.repartir(nodos, 4, tiempos)
    assert len(p["grupos"]) == 4
    assert Counter(n for g in p["grupos"] for n in g) == Counter(nodos)
    assert len({i for i, g in enumerate(p["grupos"]) if set(g) & set(ANUALES)}) == 3
    assert all(g == sorted(g, key=nodos.index) for g in p["grupos"])


def test_duraciones_calientes_solo_ponderan_nodos_recogidos():
    p = T.repartir(OTRAS[:8], 4, {n: 1000 if i < 4 else .5 for i, n in enumerate(OTRAS)})
    assert [sum(1000 if n in OTRAS[:4] else .5 for n in g) for g in p["grupos"]] == [1000.5] * 4


@pytest.mark.parametrize("defecto", ["omitida", "duplicada", "ajena", "vacia"])
def test_plan_incompleto_o_duplicado_se_rechaza(defecto):
    p = T.repartir(OTRAS[:8], 4, {})
    if defecto == "omitida":
        p["grupos"][0].pop()
    elif defecto == "duplicada":
        p["grupos"][0].append(p["grupos"][1][0])
    elif defecto == "ajena":
        p["grupos"][0][0] = "pruebas/test_otro.py::test_ajeno"
    else:
        p["grupos"][0] = []
    with pytest.raises(ValueError):
        T.validar(p)


@pytest.mark.parametrize("extra", [["-x"], ["--maxfail=1"], ["--deselect=x"], ["-m"],
                                   ["-m", "slow", "--reverse"], ["-p", "otro"]])
def test_argumentos_desconocidos_no_recogen_ni_reparten(tmp_path, monkeypatch, extra):
    monkeypatch.setattr(P, "_comunicar", lambda *a: pytest.fail("No debe recoger"))
    assert P.plan_ciclo([(T.ARCHIVO, None)], {"pruebas": {}}, 4, extra, None, str(tmp_path)) is None


@pytest.mark.parametrize("valor", [[], {"arranque": "malo", "archivos": [], "pruebas": None},
                                  {"arranque": float("inf"), "pruebas": {"x": float("nan"), "y": -2, "z": True}},
                                  {"arranque": 10 ** 400, "pruebas": {"x": 10 ** 400}}])
def test_archivo_de_tiempos_malformado_es_solo_una_estimacion(tmp_path, monkeypatch, valor):
    ruta = tmp_path / "duraciones.json"
    ruta.write_text(json.dumps(valor), encoding="utf-8")
    monkeypatch.setattr(P, "DURACIONES", str(ruta))
    d = P.leer_duraciones()
    assert d == {"arranque": P.ARRANQUE, "archivos": {}, "pruebas": {}}
    assert P.preparar_trabajos([(T.ARCHIVO, None)], d, 4, True) == [(P.SIN_DATO, T.ARCHIVO, None, None)]


@pytest.fixture(autouse=True)
def _estado_del_lanzador(monkeypatch):
    monkeypatch.setattr(P, "PARADO", threading.Event())
    monkeypatch.setattr(P, "CERROJO_PROCESOS", threading.Lock())
    assert not P.EN_MARCHA
    yield
    assert not P.EN_MARCHA


def _proyecto(tmp_path, monkeypatch, codigo, conftest=""):
    pruebas = tmp_path / "pruebas"
    pruebas.mkdir()
    (pruebas / "test_ciclo_vida.py").write_text(codigo, encoding="utf-8")
    (tmp_path / "conftest.py").write_text(conftest, encoding="utf-8")
    (tmp_path / "pytest.ini").write_text("[pytest]\nmarkers =\n unit: unidad\n slow: lenta\n", encoding="utf-8")
    monkeypatch.setattr(P, "RAIZ", str(tmp_path))
    monkeypatch.setattr(P, "DURACIONES", str(tmp_path / "duraciones.json"))
    monkeypatch.setenv("PYTHONPATH", str(ORIGEN) + os.pathsep + os.environ.get("PYTHONPATH", ""))
    monkeypatch.setenv("ORIGEN_LANZADOR", str(ORIGEN))
    for clave in T.VARIABLES:
        monkeypatch.delenv(clave, raising=False)
    evidencia = tmp_path / "resultados"
    evidencia.mkdir()
    return evidencia


def _plan(evidencia, extra=None, k=None):
    return P.plan_ciclo([(T.ARCHIVO, None)], {"pruebas": {}}, 4,
                       extra or ["-m", "not unit or slow"], k, str(evidencia))


def _ejecutar(plan, evidencia, indice):
    return P.ejecutar((1, T.ARCHIVO, None, f"ciclo:{indice}"), indice + 1,
                      str(evidencia), ["-m", "not unit or slow"], None, "short", plan)


NORMAL = """
import os
from pathlib import Path
import pytest

@pytest.mark.parametrize("numero", range(8))
def test_seleccionado(numero, data_aislada):
    marca = data_aislada / "config/marca"
    if marca.exists():
        assert marca.read_text() == os.environ["PUERTOBRAVO_PRUEBAS_ID"]
    marca.write_text(os.environ["PUERTOBRAVO_PRUEBAS_ID"])

@pytest.mark.skip(reason="omisión conocida de la muestra")
def test_omitido():
    pass

@pytest.mark.unit
def test_no_elegido():
    raise AssertionError("El filtro de marcas se perdió")
"""

AISLAMIENTO = """
import json
import os
from pathlib import Path
import pytest
from pruebas import datos_por_proceso as D

@pytest.fixture(scope="session")
def data_aislada():
    raiz = Path(__file__).parent
    D.RAIZ_TEMPORAL = str(raiz / "aisladas")
    destino = Path(D.montar(str(raiz / "data")))
    assert not (destino / "config/marca").exists()
    registro = dict(pid=os.getpid(), ident=os.environ["PUERTOBRAVO_PRUEBAS_ID"], data=str(destino))
    (raiz / ("proceso-" + str(os.getpid()) + ".json")).write_text(json.dumps(registro))
    return destino
"""


def test_pytest_real_filtra_marcas_reparte_una_vez_y_conserva_omision_y_data_propia(tmp_path, monkeypatch):
    evidencia = _proyecto(tmp_path, monkeypatch, NORMAL, AISLAMIENTO)
    (tmp_path / "data/config").mkdir(parents=True)
    (tmp_path / "data/config/original").write_text("intacto")
    plan = _plan(evidencia)
    assert len(plan["seleccion"]) == 9 and not any("no_elegido" in n for n in plan["seleccion"])
    trabajos = P.aplicar_plan([(20, T.ARCHIVO, None, None), (20, "otro.py", None, None)], plan, 4)
    assert len(trabajos) == 5 and sum(t[1] == "otro.py" for t in trabajos) == 1
    with ThreadPoolExecutor(max_workers=4) as pool:
        resultados = list(pool.map(lambda i: _ejecutar(plan, evidencia, i), range(4)))
    assert not [f for r in resultados for f in r.fallidas]
    assert sum(r.pasadas for r in resultados) == 8
    assert [o for r in resultados for o in r.omitidas] == [
        (T.ARCHIVO + "::test_omitido", "omisión conocida de la muestra")]
    assert Counter(n for r in resultados for n in r.casos_junit) == Counter(plan["seleccion"])
    registros = [json.loads(p.read_text()) for p in tmp_path.glob("proceso-*.json")]
    assert len(registros) == 4
    assert all(len({r[k] for r in registros}) == 4 for k in ("pid", "ident", "data"))
    assert (tmp_path / "data/config/original").read_text() == "intacto"
    assert not (tmp_path / "data/config/marca").exists()


@pytest.mark.parametrize("codigo", ["raise RuntimeError('recogida rota')",
                                    "def test_a(): pass\ndef test_b(): pass"])
def test_recogida_rota_o_seleccion_cambiada_no_se_convierte_en_exito(tmp_path, monkeypatch, codigo):
    evidencia = _proyecto(tmp_path, monkeypatch, codigo)
    if "RuntimeError" in codigo:
        with pytest.raises(ValueError, match="recogida"):
            _plan(evidencia)
    else:
        plan = _plan(evidencia)
        (tmp_path / T.ARCHIVO).write_text(codigo + "\ndef test_c(): pass\n")
        r = _ejecutar(plan, evidencia, 0)
        assert r.codigo != 0 and r.fallidas and "recogida ha cambiado" in r.salida


@pytest.mark.parametrize("modo", ["asercion", "preparacion", "caida", "cierre"])
def test_fallo_preparacion_caida_y_codigo_final_no_cero_son_fallos(tmp_path, monkeypatch, modo):
    acciones = {"asercion": "assert False", "preparacion": "pass",
                "caida": "os._exit(37)", "cierre": "pass"}
    fixture = "@pytest.fixture\ndef roto():\n    raise RuntimeError('preparación rota')\n" if modo == "preparacion" else ""
    argumento = "roto" if modo == "preparacion" else ""
    codigo = "import os\nimport pytest\n" + fixture + f"def test_mal({argumento}):\n    {acciones[modo]}\ndef test_bien(): pass\n"
    cierre = "def pytest_sessionfinish(session, exitstatus):\n    session.exitstatus = 42\n" if modo == "cierre" else ""
    evidencia = _proyecto(tmp_path, monkeypatch, codigo)
    plan = _plan(evidencia)
    if cierre:
        (tmp_path / "conftest.py").write_text(cierre)
    indice = next(i for i, g in enumerate(plan["grupos"]) if any("test_mal" in n for n in g))
    r = _ejecutar(plan, evidencia, indice)
    assert r.codigo != 0 and r.fallidas


@pytest.mark.parametrize("roto", ["xml_ausente", "xml_malformado", "xml_duplicado", "recibo_ausente", "recibo_duplicado"])
def test_resultados_ausentes_o_duplicados_no_se_acreditan(tmp_path, monkeypatch, roto):
    evidencia = _proyecto(tmp_path, monkeypatch, "def test_a(): pass\ndef test_b(): pass\n")
    plan = _plan(evidencia)
    comunicar = P._comunicar
    def mutilar(orden, entorno):
        salida = comunicar(orden, entorno)
        xml = Path(next(x.split("=", 1)[1] for x in orden if x.startswith("--junitxml=")))
        recibo = Path(entorno[T.VAR_RECIBO])
        if roto == "xml_ausente":
            xml.unlink()
        elif roto == "xml_malformado":
            xml.write_text("<roto")
        elif roto == "xml_duplicado":
            arbol = ET.parse(xml)
            suite = next(arbol.iter("testsuite"))
            caso = next(suite.iter("testcase"))
            suite.append(ET.fromstring(ET.tostring(caso)))
            arbol.write(xml, encoding="utf-8", xml_declaration=True)
        elif roto == "recibo_ausente":
            recibo.unlink()
        else:
            r = T.leer(recibo)
            r["empezadas"] *= 2
            T.escribir(recibo, r)
        return salida
    monkeypatch.setattr(P, "_comunicar", mutilar)
    r = _ejecutar(plan, evidencia, 0)
    assert r.codigo == 0 and r.fallidas


def test_interruptor_detiene_y_recoge_el_subproceso_real(tmp_path, monkeypatch):
    crear = subprocess.Popen
    procesos = []
    class Interrumpido:
        def __init__(self, *a, **k):
            self.real = crear(*a, **k)
            self.primera = True
            procesos.append(self.real)
        def __getattr__(self, nombre):
            return getattr(self.real, nombre)
        def communicate(self, *a, **k):
            if self.primera:
                self.primera = False
                raise KeyboardInterrupt
            return self.real.communicate(*a, **k)
    # taskkill usa subprocess.run; solo envolver el primer proceso, no el ayudante.
    primera = True
    def fabrica(*a, **k):
        nonlocal primera
        if primera:
            primera = False
            return Interrumpido(*a, **k)
        return crear(*a, **k)
    monkeypatch.setattr(P.subprocess, "Popen", fabrica)
    with pytest.raises(KeyboardInterrupt):
        P._comunicar([sys.executable, "-c", "import time; time.sleep(30)"], P.entorno_proceso("interrumpir"))
    assert len(procesos) == 1 and procesos[0].poll() is not None and not P.EN_MARCHA


def test_excepcion_al_lanzar_no_desaparece_del_resultado_total(tmp_path, monkeypatch):
    _proyecto(tmp_path, monkeypatch, "def test_a(): pass\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(P, "preparar", lambda: None)
    monkeypatch.setattr(P, "limpiar_datos", lambda prefijo: None)
    def roto(*a, **k):
        raise OSError("No se pudo crear el proceso")
    monkeypatch.setattr(P, "ejecutar", roto)
    assert P.main([T.ARCHIVO, "-n", "4"]) == 1


def test_interrupcion_antes_de_lanzar_devuelve_130_y_no_guarda_exito(tmp_path, monkeypatch):
    _proyecto(tmp_path, monkeypatch, "def test_a(): pass\n")
    monkeypatch.chdir(tmp_path)
    def interrumpir():
        raise KeyboardInterrupt
    monkeypatch.setattr(P, "preparar", interrumpir)
    monkeypatch.setattr(P, "limpiar_datos", lambda prefijo: None)
    assert P.main([T.ARCHIVO, "-n", "4", "--fragmentar-ciclo"]) == 130
    assert not (tmp_path / "duraciones.json").exists()


def test_cancelar_antes_de_la_creacion_impide_el_lanzamiento_tardio(monkeypatch):
    listo, continuar = threading.Event(), threading.Event()
    errores, creados = [], []
    def prohibido(*args, **kwargs):
        creados.append(args)
        raise AssertionError("Se lanzó un proceso después de cancelar")
    monkeypatch.setattr(P.subprocess, "Popen", prohibido)
    def trabajador():
        listo.set()
        continuar.wait(5)
        try:
            P._comunicar(["no debe arrancar"], P.entorno_proceso("tardio"))
        except Exception as exc:
            errores.append(exc)
    hilo = threading.Thread(target=trabajador, daemon=True)
    hilo.start()
    assert listo.wait(5)
    P.parar_todos()
    continuar.set()
    hilo.join(5)
    assert not hilo.is_alive() and not creados
    assert len(errores) == 1 and isinstance(errores[0], RuntimeError)


def test_cancelar_durante_popen_espera_al_registro_y_recoge_el_hijo_real(monkeypatch):
    crear = subprocess.Popen
    dentro, continuar, cancelando = threading.Event(), threading.Event(), threading.Event()
    procesos, errores, resultados = [], [], []
    primera = True
    def fabrica(*args, **kwargs):
        nonlocal primera
        if primera:
            primera = False
            dentro.set()
            if not continuar.wait(5):
                raise RuntimeError("No llegó la sincronización del test")
            real = crear(*args, **kwargs)
            procesos.append(real)
            return real
        return crear(*args, **kwargs)
    monkeypatch.setattr(P.subprocess, "Popen", fabrica)
    def trabajador():
        try:
            resultados.append(P._comunicar([sys.executable, "-c", "import time; time.sleep(30)"],
                                          P.entorno_proceso("registro")))
        except Exception as exc:
            errores.append(exc)
    def cancelar():
        cancelando.set()
        P.parar_todos()
    hilo = threading.Thread(target=trabajador, daemon=True)
    fin = threading.Thread(target=cancelar, daemon=True)
    hilo.start()
    try:
        assert dentro.wait(5)
        fin.start()
        assert cancelando.wait(5)
    finally:
        continuar.set()
    fin.join(10)
    hilo.join(10)
    assert not fin.is_alive() and not hilo.is_alive() and not errores
    assert len(procesos) == 1 and procesos[0].poll() is not None
    assert len(resultados) == 1 and resultados[0][1] != 0
    assert P.PARADO.is_set() and not P.EN_MARCHA
