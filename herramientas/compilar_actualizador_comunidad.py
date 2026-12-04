"""Compila el verificador nativo sin cambiar políticas de scripts de Windows."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess


def _sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _ordinary(path):
    for item in (path, *path.parents):
        if item.is_symlink() or item.is_junction():
            raise ValueError("No se permiten enlaces: " + str(item))


def compile_helper(source_cs, output_path):
    """Devuelve un recibo de origen, compilador, orden, resultado y huellas."""
    if os.name != "nt":
        raise RuntimeError("El verificador nativo se compila en Windows")
    source, output = Path(source_cs).absolute(), Path(output_path).absolute()
    config, manifest = source.with_suffix(".config"), source.with_suffix(".manifest")
    config_output = Path(str(output) + ".config")
    _ordinary(source)
    _ordinary(output)
    if not source.is_file() or source.suffix.lower() != ".cs" or output.suffix.lower() != ".exe":
        raise ValueError("Origen C# o destino EXE incorrecto")
    for resource in (config, manifest, config_output):
        _ordinary(resource)
    if not config.is_file() or not manifest.is_file():
        raise FileNotFoundError("Falta la configuración o el manifiesto del verificador")
    if output.exists() or config_output.exists():
        raise FileExistsError("El destino debe ser nuevo: " + str(output))
    output.parent.mkdir(parents=True, exist_ok=True)
    windows = Path(os.environ.get("SystemRoot", r"C:\Windows"))
    compiler = next((windows / "Microsoft.NET" / arch / "v4.0.30319" / "csc.exe"
                     for arch in ("Framework64", "Framework")
                     if (windows / "Microsoft.NET" / arch / "v4.0.30319" / "csc.exe").is_file()), None)
    if compiler is None:
        raise FileNotFoundError("No está instalado el compilador de .NET Framework 4")
    _ordinary(compiler)
    flags = subprocess.CREATE_NO_WINDOW
    version = subprocess.run([str(compiler), "/help"], capture_output=True, timeout=30, creationflags=flags)
    if version.returncode:
        raise RuntimeError("El compilador no responde: " + str(version.returncode))
    command = [str(compiler), "/nologo", "/target:exe", "/platform:anycpu", "/optimize+",
               "/r:System.Web.Extensions.dll", "/win32manifest:" + str(manifest), "/out:" + str(output), str(source)]
    source_hash, compiler_hash = _sha(source), _sha(compiler)
    config_hash, manifest_hash = _sha(config), _sha(manifest)
    result = subprocess.run(command, capture_output=True, timeout=90, creationflags=flags)
    if result.returncode == 0 and output.is_file():
        shutil.copy2(config, config_output)
    receipt = dict(schema=1, compiled_utc=datetime.now(timezone.utc).isoformat(),
                   source=str(source), source_sha256=source_hash,
                   compiler=str(compiler), compiler_sha256=compiler_hash,
                   compiler_version_banner=version.stdout.decode("utf-8", errors="replace").splitlines()[:4],
                   tool=str(Path(__file__).absolute()), tool_sha256=_sha(__file__),
                   argv=command, exit_code=result.returncode,
                   stdout=result.stdout.decode("utf-8", errors="replace"),
                   stderr=result.stderr.decode("utf-8", errors="replace"),
                   output=str(output), output_sha256=_sha(output) if output.is_file() else None,
                   runtime_config_source=str(config), runtime_config_source_sha256=config_hash,
                   runtime_config=str(config_output), runtime_config_sha256=_sha(config_output) if config_output.is_file() else None,
                   manifest_source=str(manifest), manifest_source_sha256=manifest_hash,
                   resources_unchanged=_sha(config) == config_hash and _sha(manifest) == manifest_hash,
                   source_unchanged=_sha(source) == source_hash,
                   compiler_unchanged=_sha(compiler) == compiler_hash)
    receipt["passed"] = (receipt["exit_code"] == 0 and bool(receipt["output_sha256"]) and
                         receipt["source_unchanged"] and receipt["compiler_unchanged"] and receipt["resources_unchanged"] and
                         receipt["runtime_config_sha256"] == config_hash)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).with_name("actualizacion_comunidad.cs"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    receipt = compile_helper(args.source, args.output)
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0 if receipt["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
