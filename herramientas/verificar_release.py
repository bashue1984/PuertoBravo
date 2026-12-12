"""Verify a pinned candidate and its exact source checkout before release packaging."""
import ast
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import zipfile

from herramientas import candidato_ci as C
from juego import actualizador as A, componentes_comunidad as CC, edicion_comunidad as E, musica_personal as MP

CODE_PATHS = ("*.py", "*.bat", "*.cs", "requirements*.txt", ".github/workflows/pruebas.yml")
PRIVATE = ("data/partidas", "data/config", "data/mis_opciones", "data/actualizacion",
           "data/recuperacion_actualizaciones", "data/logs", "data/informes_fallo", "data/ia_local",
           "data/voces_generadas", "data/voces/propias", "data/radio/mi_musica",
           "data/comunidad_descargada.json", "data/error.log", "herramientas/claves",
           "datos_servidor", "servidor/datos_servidor")
FORBIDDEN_NAMES = {".git", ".venv", "__pycache__", "firma_ed25519.key", "servidor.conf",
                   "puertobravo.db", "certificado.pem", "llave.pem", "publicar_destino.txt"}
AUDIO = {".mp3", ".ogg", ".wav", ".flac", ".opus", ".m4a", ".aac", ".aiff"}
MINIMUM_RELEASE = "1.8.5.7"
COMPONENT_BASE = "data/" + CC.BASE


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.PIPE)


def member_name(info):
    name = info.filename.rstrip("/")
    parts = name.split("/")
    mode = (info.external_attr >> 16) & 0o170000
    if (not name or "\\" in name or ":" in name or any(p in ("", ".", "..") for p in parts)
            or mode not in (0, stat.S_IFREG, stat.S_IFDIR) or info.flag_bits & 1):
        raise ValueError("Unsafe archive member")
    return name


def members(archive):
    result, seen = {}, set()
    for info in archive.infolist():
        name = member_name(info)
        folded = name.casefold()
        if folded in seen:
            raise ValueError("Duplicate archive member")
        seen.add(folded)
        if not info.is_dir():
            result[name] = info
    folded_files = {name.casefold() for name in result}
    for name in folded_files:
        if any(str(parent) in folded_files for parent in PurePosixPath(name).parents if str(parent) != "."):
            raise ValueError("Archive file conflicts with a directory")
    return result


def private(name):
    low = name.casefold()
    parts = low.split("/")
    return (MP.es_personal(name) or any(p in FORBIDDEN_NAMES or p.startswith("partidas_pruebas") for p in parts)
            or any(low == p or low.startswith(p + "/") for p in PRIVATE)
            or any(p == ".env" or p.startswith(".env.") for p in parts)
            or PurePosixPath(low).suffix in {".key", ".pem", ".log", ".bak", ".tmp"})


def music(name):
    return name.casefold().startswith(("data/musica/", "data/radio/"))


def include_source(name):
    return not (music(name) and PurePosixPath(name).suffix.lower() in AUDIO)


def include_update(name):
    return not music(name) or PurePosixPath(name).name.casefold() == "music_reference.txt"


def read_json(archive, name, limit=16 * 1024 * 1024):
    info = archive.getinfo(name)
    if info.file_size > limit:
        raise ValueError("Oversized candidate receipt")
    value = json.loads(archive.read(info))
    if not isinstance(value, dict):
        raise ValueError("Candidate receipt must be an object")
    return value


def checkout(root, expected_sha):
    root = Path(root).resolve()
    if not re.fullmatch(r"[0-9a-f]{40}", expected_sha):
        raise ValueError("Invalid source commit")
    if git(root, "rev-parse", "HEAD").decode().strip() != expected_sha:
        raise ValueError("Source commit mismatch")
    if git(root, "status", "--porcelain", "--untracked-files=all").strip():
        raise ValueError("Release source checkout must be clean")
    constants = {}
    for node in ast.parse((root / "juego/__init__.py").read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in ("VERSION", "VERSION_BASE"):
                    constants[target.id] = node.value.value
    if any(not isinstance(constants.get(k), str) or not A.version_valida(constants[k])
           for k in ("VERSION", "VERSION_BASE")):
        raise ValueError("Invalid source version")
    paths = git(root, "ls-files", "-z", "--", *CODE_PATHS).decode("utf-8").split("\0")
    hashes = {name: C.digest(root / name) for name in paths if name}
    return constants, hashes


def marker(version, base):
    return {"formato": 1, "edicion": E.ID, "repositorio": E.REPOSITORIO, "canal": E.CANAL,
            "version": version, "version_base": base}


def verify(archive, root, source_sha, run_id, run_attempt, previous_version):
    constants, code = checkout(root, source_sha)
    version, base = constants["VERSION"], constants["VERSION_BASE"]
    if (not A.version_valida(previous_version) or not A.es_mas_nueva(version, MINIMUM_RELEASE)
            or not A.es_mas_nueva(version, previous_version)):
        raise ValueError("Compiled version must be newer than the published version")
    all_files = members(archive)
    if any(not n.startswith(("PuertoBravo/", "candidate-evidence/")) for n in all_files):
        raise ValueError("Unexpected candidate layout")
    state = read_json(archive, "candidate-evidence/state.json")
    if (state.get("source_sha") != source_sha or state.get("run_id") != str(run_id)
            or state.get("run_attempt") != str(run_attempt) or not str(run_id).isdigit()
            or not str(run_attempt).isdigit() or state.get("tracked_code") != code):
        raise ValueError("Candidate source or run identity mismatch")
    if (state.get("failure") or any(state.get(k) is not True for k in
                                  ("prepared", "built", "smoked", "candidate_only"))):
        raise ValueError("Candidate stages have not passed")
    expected_marker = marker(version, base)
    if state.get("edition") != expected_marker:
        raise ValueError("Candidate edition or version mismatch")
    inventory = read_json(archive, "candidate-evidence/runtime-files.json")
    actual = {n[len("PuertoBravo/"):]: info for n, info in all_files.items() if n.startswith("PuertoBravo/")}
    required = {"PuertoBravo.exe", "PuertoBravoActualizar.exe", "PuertoBravoActualizar.exe.config",
                "lib/juego/__init__.pyc", "data/" + E.MARCADOR, C.MODEL_MEMBER, COMPONENT_BASE,
                "data/musica/MUSIC_REFERENCE.txt", "data/radio/MUSIC_REFERENCE.txt"}
    if not isinstance(inventory, dict) or set(inventory) != set(actual) or not required <= set(actual):
        raise ValueError("Candidate runtime inventory mismatch")
    for name, info in actual.items():
        if private(name) or name.casefold().startswith("data/source/"):
            raise ValueError("Candidate contains personal files or a stale source copy")
        with archive.open(info) as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if inventory[name] != {"bytes": info.file_size, "sha256": digest}:
            raise ValueError("Candidate runtime file changed: " + name)
    if read_json(archive, "PuertoBravo/data/" + E.MARCADOR) != expected_marker:
        raise ValueError("Runtime edition marker mismatch")
    baseline = Path(root) / COMPONENT_BASE
    if not baseline.is_file() or C.digest(baseline) != inventory[COMPONENT_BASE]["sha256"]:
        raise ValueError("Runtime component baseline differs from the committed source")
    for key in ("build", "native_voice", "compiled_probe", "clean"):
        receipt = state.get(key, {})
        log = receipt.get("log", "")
        if (receipt.get("exit_code") != 0 or "/" in log or "\\" in log or not log.endswith(".log")
                or sha(archive.read("candidate-evidence/" + log)) != receipt.get("log_sha256")):
            raise ValueError("Candidate stage evidence mismatch: " + key)
    compiled = read_json(archive, "candidate-evidence/compiled-smoke.json")
    checks = compiled.get("checks", [])
    if (compiled.get("passed") is not True or compiled.get("schema") != 1
            or compiled.get("kind") != "compiled-library-smoke"
            or compiled.get("version") != version or compiled.get("version_base") != base
            or not isinstance(checks, list) or not checks
            or any(not isinstance(c, dict) or c.get("passed") is not True for c in checks)
            or not {"compiled_module_provenance", "community_identity", "game_workers_closed",
                        "childhood_public_venue_binding",
                        "childhood_playground_native_reward",
                        "youth_club_closing_guard",
                        "youth_memory_native_practice",
                        "youth_memory_native_reward",
                        "youth_memory_save_reload",
                        "adult_public_native_reward",
                        "adult_public_saved_receipt",
                        "civic_cafe_native_purchase",
                        "heritage_native_entry",
                        "heritage_native_floor_movement",
                        "heritage_takeaway_native_purchase",
                        "heritage_takeaway_replay",
                        "heritage_floor_save_reload",
                        "heritage_native_stairs",
                        "heritage_table_service_native_purchase",
                        "heritage_table_service_replay",
                        "heritage_closed_native_lift_exit",
                        "heritage_vehicle_engine_off_flight_preserved",
                        "roadside_native_arrival",
                        "roadside_breakfast_native_table",
                        "roadside_takeaway_nonfood_lot",
                        "roadside_same_vehicle_route",
                        "roadside_pump_engine_off",
                        "roadside_pump_native_payment",
                        "roadside_rest_native_effects",
                        "roadside_services_separate_till",
                        "milk_native_cargo_purchase",
                        "milk_native_vehicle_cargo",
                        "milk_native_household_transfers",
                        "milk_reserved_wage_once",
                        "collector_native_exact_sale",
                        "collector_native_buyback_provenance",
                        "collector_native_component_repair",
                        "neighbourhood_saved_ledgers_receipts",
                        "q_conversion_selected_vehicle",
                        "q_conversion_stale_selection",
                        "q_conversion_occupied_fallback",
                        "q_conversion_cruise_preserved",
                        "q_conversion_gps_item",
                        "english_options_native_f1",
                        "vehicle_explicit_takeoff",
                        "vehicle_cardinal_native_controls",
                        "private_ambient_native_decode",
                        "private_radio_native_decode",
                        "private_music_update_extraction",
                        "family_birth_named_identity",
                        "childhood_journal_native_results",
                        "childhood_record_native_readonly",
                        "family_adult_phone_identity",
                        "family_journal_prison_save_reload",
                        "family_journal_release_phone",
                        "family_native_adjacent_home_visits",
                        "family_dead_contact_save_reload",
                        "protected_progress_native_lifecycle",
                        "immortal_native_damage_and_vehicle",
                        "mortal_double_native_handoff_save",
                        "mortal_double_native_reward_once",
                        "mortal_double_native_retirement_guards"}
            <= {c.get("name") for c in checks}):
        raise ValueError("Compiled version or smoke receipt mismatch")
    updater = read_json(archive, "candidate-evidence/native-updater.json")
    build_log = archive.read("candidate-evidence/" + state["build"]["log"]).decode("utf-8", errors="replace")
    if (updater != C.compiler_receipt(build_log) or updater.get("passed") is not True
            or updater.get("output_sha256") != inventory["PuertoBravoActualizar.exe"]["sha256"]
            or updater.get("runtime_config_sha256") != inventory["PuertoBravoActualizar.exe.config"]["sha256"]):
        raise ValueError("Native updater receipt mismatch")
    if state.get("seed", {}).get("sha256") != inventory[C.MODEL_MEMBER]["sha256"]:
        raise ValueError("Voice model receipt mismatch")
    pairs = C.translation_pairs(root)
    bridge = json_bytes(pairs)
    if state.get("translations") != {"pairs": len(pairs), "sha256": sha(bridge)}:
        raise ValueError("Source translation bridge differs from the compiled candidate")
    return state, inventory, actual, bridge
