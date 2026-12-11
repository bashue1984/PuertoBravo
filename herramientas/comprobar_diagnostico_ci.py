"""Control negativo aislado con credenciales y URLs ficticias."""
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

source = Path("herramientas/publicar_release.py")
original = source.read_text(encoding="utf-8")
old = "    return result\n\n\ndef publication_progress"
assert original.count(old) == 1
try:
    source.write_text(original.replace(old, '    result["private_error"] = str(error)\n' + old), encoding="utf-8")
    with tempfile.TemporaryDirectory() as temp:
        report = Path(temp) / "negative.xml"
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "pruebas/test_publicar_release.py", "-q",
             "-k", "diagnostics_identify_failure and downloaded", "--junitxml=" + str(report)],
            check=False)
        assert result.returncode == 1 and report.is_file()
        cases = list(ET.parse(report).getroot().iter("testcase"))
        assert len(cases) == 1
        assert "test_diagnostics_identify_failure" in cases[0].attrib["name"]
        assert cases[0].find("failure") is not None and cases[0].find("error") is None
        print("CONTROL NEGATIVO DETECTADO: no se permite filtrar secretos ni URLs firmadas")
finally:
    source.write_text(original, encoding="utf-8")
