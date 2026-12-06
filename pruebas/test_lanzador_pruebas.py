"""El lanzador de la batería (herramientas/probar_rapido.py): un pytest que sale mal cuenta como fallo aunque todas sus
pruebas hayan pasado, y de cada prueba omitida se apunta el nombre y el motivo (issue 125, C6b y C8)."""
from herramientas import probar_rapido as PR

JUNIT = """<?xml version="1.0" encoding="utf-8"?>
<testsuites><testsuite name="pytest">
<testcase classname="pruebas.test_lanzador_pruebas" name="test_bien" time="0.5"/>
<testcase classname="pruebas.test_lanzador_pruebas" name="test_saltada" time="0.0">
  <skipped type="pytest.skip" message="hacen falta las tres simulaciones">razón larga</skipped>
</testcase>
<testcase classname="pruebas.test_lanzador_pruebas" name="test_mal" time="0.1">
  <failure message="assert 1 == 2">traza</failure>
</testcase>
</testsuite></testsuites>
"""


def _resultado(tmp_path, codigo, xml=JUNIT):
    r = PR.Resultado("pruebas/test_lanzador_pruebas.py", None)
    r.codigo, r.salida = codigo, "salida del proceso\núltima línea"
    completo = False
    if xml is not None:
        ruta = tmp_path / "r.xml"
        ruta.write_text(xml, encoding="utf-8")
        PR.leer_junit(str(ruta), r)
        completo = True
    PR.clasificar(r, completo)
    return r


def test_las_omitidas_se_apuntan_con_su_nombre_y_su_motivo(tmp_path):
    r = _resultado(tmp_path, 1)
    assert r.pasadas == 1
    assert r.omitidas == [("pruebas/test_lanzador_pruebas.py::test_saltada", "hacen falta las tres simulaciones")]
    assert [f[0] for f in r.fallidas] == ["pruebas/test_lanzador_pruebas.py::test_mal"]


def test_un_proceso_que_se_cae_al_cerrar_es_un_fallo(tmp_path):
    bien = JUNIT.replace('<failure message="assert 1 == 2">traza</failure>', "")
    r = _resultado(tmp_path, 0, bien)
    assert not r.fallidas
    for codigo in (3221225477, -1073741819, 2, 3, 4):                 # caída del intérprete, interrupción, error interno...
        r = _resultado(tmp_path, codigo, bien)
        assert len(r.fallidas) == 1 and str(codigo) in r.fallidas[0][1] and "última línea" in r.fallidas[0][2], codigo


def test_sin_resultados_o_con_un_uno_sin_fallos_es_un_fallo(tmp_path):
    assert _resultado(tmp_path, 0, None).fallidas                     # salió bien pero no dejó el XML
    vacio = '<?xml version="1.0"?><testsuites><testsuite name="pytest"/></testsuites>'
    assert not _resultado(tmp_path, 5, vacio).fallidas               # ninguna prueba que ejecutar con ese -k: normal
    bien = JUNIT.replace('<failure message="assert 1 == 2">traza</failure>', "")
    assert _resultado(tmp_path, 1, bien).fallidas                    # pytest dice que algo falló y no está apuntado
