# Preparing a community release in GitHub Actions

`herramientas/preparar_release.py prepare` creates the three manual-download ZIPs without reading a signing credential. A separate `sign` stage creates the automatic-update manifest. It does not upload assets, create a release, move a tag, change the stable update channel or alter a version. Its command-line entry point requires the authorised repository's Windows Actions runner. Tests use disposable fixtures.

A successful candidate is necessary, but a candidate is not itself an update package. The candidate ZIP has a `PuertoBravo/` directory and evidence beside it. Automatic updates require the executable at the archive root and the matching source inside `data/source`.

## Required inputs

Use a **fresh, clean checkout of the exact candidate source commit**, including this helper. Its compiled version must be strictly newer than both 1.8.5.5 and the explicit latest published version. Source constants, the runtime edition marker and the compiled smoke receipt must all agree. A candidate compiled as 1.8.5.5 cannot be relabelled 1.8.5.6.

Supply the candidate ZIP's trusted SHA-256, source commit, successful Actions run ID and attempt. Obtain these from the successful authorised candidate run and its independently verified artifact; do not manufacture trust by hashing an arbitrary downloaded ZIP and supplying its own hash. The helper verifies every runtime member against the pinned candidate inventory, stage log hashes, compiled smoke checks and the native updater receipt.

The signing credential is provided only through the Actions environment variable `PUERTOBRAVO_COMMUNITY_SIGNING_SEED`: exactly 64 hexadecimal characters representing the existing 32-byte Ed25519 seed. The existing matching credential is stored as this repository's Actions secret; only the separately reviewed signing job receives it. The helper checks its derived public key against `juego/edicion_comunidad.py`. It never logs or writes the seed and never creates or rotates a key. Do not put it in command-line arguments, source files, artifacts or release notes.

Read the current published `version.json` and verify its signature before choosing `--previous-version`. English release notes must be reviewed, nonempty and at most 6,000 characters. The notes file must live outside the clean source checkout, for example under `RUNNER_TEMP`.

Example preparation on the authorised runner; no secret is needed:

```powershell
python herramientas/preparar_release.py prepare --candidate "$env:RUNNER_TEMP/candidate.zip" --candidate-sha256 "<trusted artifact SHA-256>" --source-sha "<exact 40-character commit>" --run-id "<successful run>" --run-attempt "<attempt>" --previous-version "1.8.5.5" --notes-file "$env:RUNNER_TEMP/release-notes.txt" --output "$env:RUNNER_TEMP/release-ready"
```

The candidate archive and output folder must also be outside the source checkout. The output must not already exist. A failed preparation leaves the input checkout, candidate and any pre-existing output untouched; temporary output is removed. No personal installation is read.

## Files produced

- `PuertoBravo-cheats-vVERSION-windows-x64.zip`: executable at the root, matching embedded source, and only `MUSIC_REFERENCE.txt` within the runtime music/radio folders. Existing music choices remain protected when older updaters install it.
- `PuertoBravo-cheats-vVERSION-portable.zip`: clean `PuertoBravo/` runtime, its bundled music and matching embedded source. Candidate evidence is not placed in the playable directory.
- `PuertoBravo-cheats-vVERSION-source.zip`: source at the archive root, exported from the exact git commit. Tracked music audio is omitted; format guides, licences and other tracked music metadata remain. The verified voice model, recorded English translation bridge, matching edition marker and `COMMUNITY_SOURCE.json` build identity are added. The embedded `data/source` copies contain these exact same files.
- `release-receipt.json`: explicitly unsigned preparation provenance, package hashes and embedded-source inventory. It contains no signing credential. The command prints its SHA-256 for the next trusted job. Preparation never emits a file named `version.json`.

If the established credential is available, map it to the environment only for signing, then run:

```powershell
python herramientas/preparar_release.py sign --directory "$env:RUNNER_TEMP/release-ready" --receipt-sha256 "<trusted preparation receipt SHA-256>"
```

Signing verifies the receipt and rechecks all three ZIP hashes before creating `version.json` and `signed-receipt.json`. The former points to the versioned core asset under this repository and contains its exact size and SHA-256. Existing signing output is never replaced. A missing, malformed or unrelated key leaves the clean manual-download ZIPs available while blocking the signed manifest and automatic-update publication. The unsigned preparation receipt remains unchanged.

Unexpected personal/private paths, stale embedded source, unsafe ZIP paths, different source/run identities, changed runtime bytes, failed or mismatched receipts, missing build source, native updater size-limit violations reject preparation; missing or wrong keys reject only signing. The helper preserves compiled runtime files byte-for-byte; source additions and archive layout are packaging changes. The native clean-package receipt is trusted only after the complete candidate archive and runtime inventory have been verified.

## Publication remains a separate step

A later reviewed Actions job can have `contents: write` while the build and validation jobs retain read-only permissions. It should accept only the exact successful final-version candidate, create a draft versioned release, upload these verified assets and download-check their hashes. Publish the versioned release before updating `cheats-stable/version.json`; replace that channel pointer last.

Music component ZIPs and `componentes.json` are outside this helper's scope. Retain their established signed assets until a separately verified migration is ready. Before deleting superseded releases, move any required component references and the candidate builder's pinned seed to verified newer assets. Do not delete the stable channel release.

The tests in `pruebas/test_preparar_release.py` exercise actual ZIP creation/extraction, the real signing and verification functions, tampering before and after preparation, source/run/version identity, music policy, source parity, key-free manual packages and refusal to overwrite existing output. They use deliberately small synthetic compiled-runtime fixtures; they do not replace a successful native candidate build, source gates or final update-install acceptance.
