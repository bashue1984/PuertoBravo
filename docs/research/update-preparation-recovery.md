# Update preparation recovery: source diagnosis and next repair

Recorded on 13 December 2026 while researching the next update. The player reports that installed community **1.8.5.4** refuses a new download with a message about an existing preparation folder. The exact local message, installation path, folder contents and logs have not been inspected. The player plans a manual update to 1.8.6.1.

## Verified source diagnosis

The old tag `cheats-v1.8.5.4` resolves to `e0d53a9b5e657c2b1d8d7c52926fb4b091f652dc`. Its `actualizacion_carpetas.py` blob is identical to the current 1.8.6.1 helper.

- [Old actualizador.comprobar_preparacion](https://github.com/bashue1984/PuertoBravo/blob/e0d53a9b5e657c2b1d8d7c52926fb4b091f652dc/juego/actualizador.py#L444) calls the folder helper before downloading and reports that a prior preparation will not be overwritten or deleted.
- [Current folder policy](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/actualizacion_carpetas.py#L32) rejects a nonempty `data/actualizacion/juego`, unexpected entries in `data/actualizacion`, and linked or invalid path types.
- Component siblings `componentes`, `componentes_conflictos`, `musica_respaldo` and `componentes_reinicio` are accepted and preserved. They are not disposable main-game staging.
- Prepared-install reuse checks the current process, installation target and staged file inventory in [actualizacion_preparada.py](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/actualizacion_preparada.py#L79). A restarted session cannot automatically adopt the old prepared installer.
- Manual overwrite installation preserves `data/actualizacion`. Ordinary startup does not necessarily clean it. Thus manually installing the latest executable can bypass this blocked download without resolving the old staging obstruction.
- Success/failure startup cleanup and verified legacy archival are deliberately narrower than deleting the whole staging root. Do not manually invoke installer-completion flags to bypass those checks.

This explains a likely matching message. It is not proof of which local file caused the player's report.

## Required behavior

The player requests automatic progress through recoverable update obstructions. A leftover preparation must not force repeated manual folder work.

The repair should preserve recoverable files, reserve or recover an isolated main-update work area, download and verify the chosen community package, and complete the already-requested installation. Existing automatic foreground/background handoff should close the game, install after file locks are released and reopen it. Do not terminate unrelated processes or silently discard component journals, music backups, rollback copies or unknown user files.

Signature/hash validation, channel identity, valid paths and actual available storage remain required. A storage or verification failure needs an accurate actionable error; it is not solved by installing incomplete or unauthenticated files.

## Design work before changing code

Prefer isolating new verified main-update staging from old preparations rather than deleting an unknown tree. Choose the smallest coherent implementation after tracing every consumer of the work path:

1. `carpeta_preparacion`, preflight and reservation;
2. download, extraction, same-session reuse and cancellation;
3. installer plan, signature/inventory checks and current-target binding;
4. process shutdown, locked-DLL replacement and restart;
5. successful/failing startup cleanup, recovery history and disk accounting.

A per-attempt work directory needs durable ownership and restart cleanup; a process-global random path alone loses that ownership on restart. Archiving a known stale directory needs verified identity, no live worker ownership, bounded path checks, atomic preservation where possible and rollback on failure. Unknown siblings should remain untouched and must never supply executable installer content.

Cross-session reuse, if implemented, must revalidate the signed package and staged files and generate a fresh trusted installer. An old marker or BAT alone is not sufficient authorization to run it.

Keep active-worker serialization and same-session prepared-install reuse. An automated recovery must not repeatedly download an already valid same-session package, start two workers, or delete a worker's active files.

## Acceptance

Extend native updater tests, beginning with `pruebas/test_actualizacion_carpetas.py`, `test_185_actualizacion_preparada.py` and the existing update-menu/installer suites.

- Reproduce a nonempty old main preparation and legacy loose installer metadata; a new verified download can start while original bytes remain preserved.
- Preserve component journals, component restart state, conflicts, music backups and rollback data.
- Preserve separate installation identities and reject linked/escaping paths or an untrusted installer.
- Active worker, cancellation, crash and restart cannot cause overlapping writes or loss of ownership.
- Foreground and background download/install requests both close and reopen through the normal verified handoff.
- Locked files defer copying until the owning game has closed; failure restores a playable prior installation.
- Insufficient space reports the required capacity and preserves recoverable material.
- Invalid signatures or changed package/staged contents do not install.
- Successful cleanup removes only the attempt it owns; repeated launches and later update checks do not recreate the obstruction.
- Deliberately break ownership isolation and verification once to confirm tests detect both faults.

No repair code or new test run is included in this research checkpoint. This is the first implementation priority before the planned movement/interior work.

## Immediate manual path

Use the [1.8.6.1 community Windows update ZIP](https://github.com/bashue1984/PuertoBravo/releases/download/cheats-v1.8.6.1/PuertoBravo-cheats-v1.8.6.1-windows-x64.zip) with the game, editor and related server closed. Extract its contents into the existing community game folder, replacing program files without deleting the folder or personal data. Do not install it over the original author's edition.

After launch, Options → Updates must report 1.8.6.1. This manual route bypasses the current download block; it does not by itself prove that future automatic updates can use the retained staging. Local installation and staging recovery remain unverified until the player confirms them or the actual local state is inspected.
