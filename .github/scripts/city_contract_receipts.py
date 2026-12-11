"""Solo crea los cinco objetos de inventario validados; nunca mueve una referencia."""
import base64
import hashlib
import json
import os
import urllib.request
from pathlib import Path

assert os.environ["GITHUB_REPOSITORY"] == "bashue1984/PuertoBravo"
assert os.environ["GITHUB_REF"] == "refs/heads/work/city-contracts-lf-check"
paths = ("traduccion/origen.json", "pruebas/datos/chino_comunidad_1851.json",
         "pruebas/datos/idiomas_comunidad_1851.json",
         "traduccion/en/en.json", "data/idiomas/en/textos.json")
receipts = []
for path in paths:
    data = Path(path).read_bytes()
    payload = json.dumps({"encoding": "base64", "content": base64.b64encode(data).decode("ascii")}).encode("utf-8")
    request = urllib.request.Request("https://api.github.com/repos/bashue1984/PuertoBravo/git/blobs",
        data=payload, method="POST",
        headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Accept": "application/vnd.github+json", "Content-Type": "application/json",
                 "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(request, timeout=120) as response:
        result = json.load(response)
    expected = hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()
    assert result["sha"] == expected
    receipts.append({"path": path, "sha": expected, "size": len(data),
                     "sha256": hashlib.sha256(data).hexdigest()})
print("VERIFIED_INVENTORY_BLOBS=" + json.dumps(receipts, ensure_ascii=False))
