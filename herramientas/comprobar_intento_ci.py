"""Control negativo aislado: jamás conecta con GitHub ni firma con una clave real."""
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

source = Path("herramientas/activar_actualizacion.py")
original = source.read_text(encoding="utf-8")
old = "        successful_jobs(api, ctx, CANDIDATE_JOBS)"
assert original.count(old) == 1
try:
    source.write_text(original.replace(old, "        pass"), encoding="utf-8")
    with tempfile.TemporaryDirectory() as temp:
        report = Path(temp) / "negative.xml"
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "pruebas/test_activar_actualizacion.py", "-q",
             "-k", "every_original_source_gate and missing", "--junitxml=" + str(report)],
            check=False)
        assert result.returncode == 1 and report.is_file()
        cases = list(ET.parse(report).getroot().iter("testcase"))
        assert len(cases) == 6
        assert all("test_every_original_source_gate" in case.attrib["name"] for case in cases)
        assert all(case.find("failure") is not None and case.find("error") is None for case in cases)
        print("CONTROL NEGATIVO DETECTADO: seis pruebas rechazan omitir las puertas originales")
finally:
    source.write_text(original, encoding="utf-8")
