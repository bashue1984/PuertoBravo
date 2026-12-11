"""Build a verified community candidate on an ephemeral GitHub Windows runner.

This tool never publishes a release, changes a version or reads a signing key.
Run prepare, build, smoke and package in that order with the same checkout.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "candidate-evidence"
STATE = EVIDENCE / "state.json"
RUNTIME = ROOT / "dist" / "PuertoBravo"
OUTPUT = ROOT / "candidate-output"
SEED_URL = ("https://github.com/bashue1984/PuertoBravo/releases/download/cheats-v1.8.5.1/"
            "PuertoBravo-cheats-v1.8.5.1-windows-x64.zip")
SEED_SIZE = 1857897769
SEED_SHA256 = "7edded678cc739210898ad87de42441e81e9042dbe5ea2b585e9a458fa78ce95"
MODEL_MEMBER = "data/phonon/model.q8.gguf"
MODEL_LIMIT = 256 * 1024 * 1024
PUBLIC_BINARIES = {
    "terceros/openal_soft/soft_oal.dll": "3963b06e319180700be0bcc0d027336664bb3a4975876b4a5442f10746fab5b4",
    "terceros/numpy_antiguo/numpy-2.5.4-cp315-cp315-win_amd64.whl":
        "18e3e8ae808e5c8f05e7ef61a3d5d3236e9c90e14ca0fb7f797f95146ec295a7",
}


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    temporary.replace(path)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def runner_context():
    sha = os.environ.get("GITHUB_SHA", "")
    run = os.environ.get("GITHUB_RUN_ID", "")
    attempt = os.environ.get("GITHUB_RUN_ATTEMPT", "")
    if (os.name != "nt" or os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("GITHUB_REPOSITORY") != "bashue1984/PuertoBravo"
            or not re.fullmatch(r"[0-9a-f]{40}", sha)
            or not run.isdigit() or not attempt.isdigit()):
        raise RuntimeError("This candidate builder requires the authorised GitHub Windows runner.")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if head != sha:
        raise RuntimeError("The checkout does not match GITHUB_SHA.")
    temporary = Path(os.environ["RUNNER_TEMP"]).resolve()
    work = temporary / ("puertobravo-candidate-" + run + "-" + attempt)
    if not temporary.is_dir() or work.is_symlink() or work.is_junction():
        raise RuntimeError("Invalid candidate temporary directory.")
    work.mkdir(exist_ok=True)
    return {"source_sha": sha, "run_id": run, "run_attempt": attempt}, work


def tracked_code():
    names = subprocess.check_output(
        ["git", "ls-files", "-z", "--", "*.py", "*.bat", "*.cs",
         "requirements*.txt", ".github/workflows/pruebas.yml"], cwd=ROOT).decode("utf-8").split("\0")
    return {name: digest(ROOT / name) for name in names if name}


def check_code(state):
    if tracked_code() != state["tracked_code"]:
        raise RuntimeError("Tracked source code changed during candidate preparation or compilation.")


def command(args, name, timeout=600, cwd=ROOT):
    """Keep a bounded log; terminate the task-owned process tree on a timeout."""
    EVIDENCE.mkdir(exist_ok=True)
    log = EVIDENCE / (name + ".log")
    started = time.monotonic()
    print("Running:", name, flush=True)
    with log.open("wb") as output:
        process = subprocess.Popen(
            [str(a) for a in args], cwd=cwd, stdin=subprocess.DEVNULL,
            stdout=output, stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            code = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, check=False, timeout=30)
            process.wait(timeout=30)
            raise RuntimeError(name + " exceeded its time limit.") from None
    text = log.read_text(encoding="utf-8", errors="replace")
    print(text[-16000:], flush=True)
    result = {"command": [str(a) for a in args], "exit_code": code,
              "seconds": round(time.monotonic() - started, 2),
              "log": log.name, "log_sha256": digest(log)}
    if code:
        raise RuntimeError(name + " failed with exit code " + str(code))
    return result


def verify_archive(path, expected_size, expected_sha256):
    if Path(path).stat().st_size != expected_size or digest(path) != expected_sha256:
        raise ValueError("The seed archive does not match its pinned size and SHA-256.")


def seed_model(path, destination, expected_size, expected_sha256):
    """Read one authenticated member into a fixed path, never extract old runtime files."""
    verify_archive(path, expected_size, expected_sha256)
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError("The model destination must be absent.")
    with zipfile.ZipFile(path) as archive:
        candidates = [info for info in archive.infolist()
                      if info.filename.replace("\\", "/").lower() == MODEL_MEMBER
                      or info.filename.replace("\\", "/").lower().endswith("/" + MODEL_MEMBER)]
        if len(candidates) != 1:
            raise ValueError("The pinned archive must contain exactly one voice model.")
        info = candidates[0]
        name = info.filename.replace("\\", "/")
        parts = name.split("/")
        mode = info.external_attr >> 16
        if (name.startswith("/") or ":" in name or any(p in ("", ".", "..") for p in parts)
                or PurePosixPath(name).is_absolute() or info.is_dir()
                or stat.S_ISLNK(mode) or not 4 <= info.file_size <= MODEL_LIMIT):
            raise ValueError("Unsafe or unexpected model member.")
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_suffix(".candidate.tmp")
        try:
            with archive.open(info) as source, temporary.open("xb") as target:
                first = source.read(4)
                if first != b"GGUF":
                    raise ValueError("The seed member is not a GGUF model.")
                target.write(first)
                shutil.copyfileobj(source, target, length=1024 * 1024)
            if temporary.stat().st_size != info.file_size:
                raise ValueError("The voice model is incomplete.")
            temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)
    return {"archive_sha256": expected_sha256, "archive_bytes": expected_size,
            "member": info.filename, "bytes": destination.stat().st_size,
            "sha256": digest(destination)}


def download_seed(path):
    if shutil.disk_usage(path.parent).free < SEED_SIZE + 512 * 1024 * 1024:
        raise RuntimeError("Insufficient runner disk space for the pinned seed download.")
    request = urllib.request.Request(SEED_URL, headers={"User-Agent": "PuertoBravo-candidate-build"})
    with urllib.request.urlopen(request, timeout=60) as source, path.open("xb") as target:
        parsed = urllib.parse.urlsplit(source.geturl())
        if parsed.scheme != "https" or parsed.hostname not in (
                "github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"):
            raise ValueError("Unexpected seed download destination.")
        received = 0
        while block := source.read(1024 * 1024):
            received += len(block)
            if received > SEED_SIZE:
                raise ValueError("Seed download exceeds its pinned size.")
            target.write(block)
    verify_archive(path, SEED_SIZE, SEED_SHA256)


def translation_pairs(root):
    """Bridge existing translations into the native strict build validator."""
    root = Path(root)
    from herramientas.i18n.fusionar import bordes, problema
    base = read_json(root / "traduccion/en/en.json").get("textos", {})
    pairs = {}

    def add(spanish, english):
        if not isinstance(spanish, str) or not isinstance(english, str):
            raise ValueError("Translation pairs must contain strings.")
        english = bordes(spanish, english)
        error = problema(spanish, english)
        if error:
            raise ValueError("Invalid candidate translation: " + error + ": " + spanish[:100])
        if spanish in base:
            return
        if spanish in pairs and pairs[spanish] != english:
            raise ValueError("Conflicting candidate translation: " + spanish[:100])
        pairs[spanish] = english

    for path in sorted((root / "data/idiomas/en/mods").glob("*.json")):
        texts = read_json(path).get("textos")
        if not isinstance(texts, dict):
            raise ValueError("Invalid English fragment: " + str(path))
        for spanish, english in texts.items():
            add(spanish, english)

    def data_pairs(value):
        if isinstance(value, dict):
            for key, english in value.items():
                if key.endswith("_en") and isinstance(english, str) and isinstance(value.get(key[:-3]), str):
                    add(value[key[:-3]], english)
                    # The native extractor also sees these already-English data values.
                    add(english, english)
                data_pairs(english)
        elif isinstance(value, list):
            for row in value:
                data_pairs(row)

    for path in sorted((root / "data/datos").rglob("*.json")):
        data_pairs(read_json(path))
    return pairs


def prepare(state, work):
    python = ROOT / ".venv/Scripts/python.exe"
    command([python, "herramientas/comprobar_entorno.py"], "environment")
    for relative, expected in PUBLIC_BINARIES.items():
        if digest(ROOT / relative) != expected:
            raise ValueError("Bundled binary differs from its documented hash: " + relative)
    state["tracked_code"] = tracked_code()
    model = ROOT / MODEL_MEMBER
    archive = work / "seed-windows-x64.zip"
    if model.exists() or archive.exists():
        raise RuntimeError("Candidate preparation requires a fresh runner workspace.")
    try:
        download_seed(archive)
        state["seed"] = seed_model(archive, model, SEED_SIZE, SEED_SHA256)
        state["seed"]["url"] = SEED_URL
    finally:
        archive.unlink(missing_ok=True)
    from juego import VERSION, VERSION_BASE
    from juego import edicion_comunidad as edition
    marker = {"formato": 1, "edicion": edition.ID, "repositorio": edition.REPOSITORIO,
              "canal": edition.CANAL, "version": VERSION, "version_base": VERSION_BASE}
    write_json(ROOT / "data" / edition.MARCADOR, marker)
    edition.validar(ROOT)
    state["edition"] = marker
    pairs = translation_pairs(ROOT)
    lot = ROOT / "traduccion/en/hechos/lote_ci_fragmentos.json"
    if lot.exists():
        raise FileExistsError("The temporary candidate translation lot already exists.")
    write_json(lot, pairs)
    state["translations"] = {"pairs": len(pairs), "sha256": digest(lot)}
    command([python, "herramientas/i18n/extraer.py"], "extract-translations")
    command([python, "herramientas/i18n/fusionar.py", "--instalar", "--estricto"],
            "strict-translations")
    check_code(state)
    state["prepared"] = True


def compiler_receipt(log):
    decoder = json.JSONDecoder()
    for match in re.finditer(r"(?m)^\{", log):
        try:
            value, _ = decoder.raw_decode(log[match.start():])
        except ValueError:
            continue
        if isinstance(value, dict) and "compiled_utc" in value and "compiler_sha256" in value:
            if value.get("passed") is not True:
                raise ValueError("Native updater compiler receipt reports failure.")
            return value
    raise ValueError("The native updater compiler receipt was not found in the build log.")


def build(state, work):
    if state.get("prepared") is not True:
        raise RuntimeError("Preparation has not passed.")
    check_code(state)
    state["build"] = command(["cmd", "/d", "/c", "compilar.bat"], "native-build", timeout=5400)
    receipt = compiler_receipt((EVIDENCE / "native-build.log").read_text(encoding="utf-8", errors="replace"))
    if (digest(RUNTIME / "PuertoBravoActualizar.exe") != receipt["output_sha256"]
            or digest(RUNTIME / "PuertoBravoActualizar.exe.config") != receipt["runtime_config_sha256"]):
        raise ValueError("The compiled updater differs from its compiler receipt.")
    write_json(EVIDENCE / "native-updater.json", receipt)
    from juego import edicion_comunidad as edition
    edition.validar(RUNTIME)
    if digest(RUNTIME / MODEL_MEMBER) != state["seed"]["sha256"]:
        raise ValueError("The compiled voice model differs from the authenticated seed.")
    check_code(state)
    state["built"] = True


def remove_smoke(path, work):
    path, work = Path(path), Path(work).resolve()
    if (path.name != "smoke-runtime" or path.parent.resolve() != work
            or path.is_symlink() or path.is_junction()):
        raise ValueError("Refusing cleanup outside the task-owned smoke directory.")
    if path.exists():
        shutil.rmtree(path)


def smoke(state, work):
    if state.get("built") is not True:
        raise RuntimeError("Compilation has not passed.")
    check_code(state)
    copy = work / "smoke-runtime"
    if copy.exists():
        raise FileExistsError("The smoke runtime must be a fresh copy.")
    needed = sum(row["bytes"] for row in runtime_inventory(RUNTIME).values())
    if shutil.disk_usage(work).free < needed + 512 * 1024 * 1024:
        raise RuntimeError("Insufficient runner disk space for the disposable smoke copy.")
    shutil.copytree(RUNTIME, copy)
    try:
        state["native_voice"] = command(
            [copy / "PuertoBravo.exe", "--probar-motor-voz", copy / "data/phonon"],
            "frozen-voice", timeout=300, cwd=copy)
        probe = EVIDENCE / "compiled-smoke.json"
        state["compiled_probe"] = command(
            [ROOT / ".venv/Scripts/python.exe", "-I", "-S",
             ROOT / "herramientas/candidato_smoke.py", copy, probe],
            "compiled-gameplay", timeout=300, cwd=copy)
        report = read_json(probe)
        if (report.get("passed") is not True or report.get("version") != state["edition"]["version"]
                or report.get("version_base") != state["edition"]["version_base"]):
            raise ValueError("The compiled gameplay receipt is incomplete or has the wrong version.")
    finally:
        remove_smoke(copy, work)
    state["smoked"] = True


def runtime_inventory(root):
    root = Path(root).resolve()
    files = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or path.is_junction() or not path.resolve().is_relative_to(root):
            raise ValueError("The runtime contains a link or escaped path.")
        if path.is_file():
            files[path.relative_to(root).as_posix()] = {"bytes": path.stat().st_size, "sha256": digest(path)}
    return files


def package(state, work):
    if state.get("smoked") is not True:
        raise RuntimeError("Native and compiled gameplay smoke checks have not passed.")
    check_code(state)
    state["clean"] = command(
        [ROOT / ".venv/Scripts/python.exe", "herramientas/comprobar_limpio.py", RUNTIME],
        "clean-distribution")
    from juego import edicion_comunidad as edition
    edition.validar(RUNTIME)
    inventory = runtime_inventory(RUNTIME)
    write_json(EVIDENCE / "runtime-files.json", inventory)
    state["runtime_bytes"] = sum(row["bytes"] for row in inventory.values())
    state["runtime_files"] = len(inventory)
    state["candidate_only"] = True
    write_json(STATE, state)
    OUTPUT.mkdir(exist_ok=True)
    target = OUTPUT / ("PuertoBravo-candidate-" + state["source_sha"] + ".zip")
    if target.exists():
        raise FileExistsError("The candidate artifact already exists.")
    with zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as archive:
        for path in sorted(RUNTIME.rglob("*")):
            name = "PuertoBravo/" + path.relative_to(RUNTIME).as_posix()
            if path.is_dir():
                archive.writestr(name + "/", b"")
            else:
                method = zipfile.ZIP_STORED if path.suffix.lower() in (".mp3", ".ogg", ".flac", ".zip", ".png", ".jpg") else zipfile.ZIP_DEFLATED
                archive.write(path, name, compress_type=method)
        for path in sorted(EVIDENCE.glob("*")):
            if path.is_file() and path.suffix in (".json", ".log"):
                archive.write(path, "candidate-evidence/" + path.name)
    with zipfile.ZipFile(target) as archive:
        broken = archive.testzip()
        if broken is not None:
            raise ValueError("Candidate ZIP integrity failed: " + broken)
    state["artifact"] = {"file": target.name, "bytes": target.stat().st_size, "sha256": digest(target)}
    write_json(STATE, state)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as stream:
            stream.write("\nCandidate only; no release or update channel was changed.\n\n"
                         + "- Source: `" + state["source_sha"] + "`\n"
                         + "- Version: " + state["edition"]["version"] + "\n"
                         + "- Artifact bytes: " + str(state["artifact"]["bytes"]) + "\n"
                         + "- SHA-256: `" + state["artifact"]["sha256"] + "`\n")
    print(json.dumps(state["artifact"], indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("prepare", "build", "smoke", "package"))
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT))
    context, work = runner_context()
    state = read_json(STATE) if STATE.exists() else context
    if any(state.get(k) != v for k, v in context.items()):
        raise RuntimeError("The candidate receipt belongs to a different run or commit.")
    EVIDENCE.mkdir(exist_ok=True)
    try:
        {"prepare": prepare, "build": build, "smoke": smoke, "package": package}[args.stage](state, work)
    except Exception as error:
        state["failure"] = {"stage": args.stage, "type": type(error).__name__, "message": str(error)}
        write_json(STATE, state)
        raise
    write_json(STATE, state)


if __name__ == "__main__":
    main()
