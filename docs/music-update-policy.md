# Music update choices

Options → Updates contains independent choices for ambient music and radio:

- **Preserve everything** (default): keep the entire local folder. Music components are not downloaded or recorded as installed.
- **Update while keeping local changes**: update original managed files and add new tracks, retaining edited files and private additions.
- **Replace managed files, with backup**: replace or retire files already managed by the game. Previous files remain in `data/actualizacion/musica_respaldo`.

Unknown files that collide with new package names remain private, including in later versions. `data/radio/mi_musica` is always protected. Missing or invalid choices mean preserve. Main updates filter their verified staged audio before the existing installer is written; the game closes and the native installer replaces only the selected files. Selected files join its rollback list. Components use a transaction and restore previous files if copying fails or installation is cancelled. A changed local file or policy invalidates a prepared plan.

The author’s existing update sources, signature checks, package limits and disabled-mod rules remain unchanged. The initial managed-audio baseline records only hashes of the 53 music/radio files in the signed official 1.8.4 archive. It contains no player music. Future component receipts describe the incoming managed originals separately from local edits.

## Required bootstrap release packaging

The existing BAT runs a generated read-only check using Windows' built-in PowerShell after game processes close. It compares selected local and staged file hashes and aborts before copying if they changed. It downloads no executable and changes no system execution policy. Policy choices are checked immediately before shutdown; unrelated preferences saved during normal shutdown do not invalidate the update. The installer also aborts if its backup step fails. Tests execute the read-only guard against temporary files; they do not execute the installer BAT.

An older updater copies files before new code can enforce these choices. For the first release of this feature, publish an update ZIP **without `data/musica` and `data/radio`**. Point the signed update manifest at that ZIP. Keep the full first-install portable ZIP separately if desired, and provide optional signed music/radio components for explicit updates. Retain these separate update/portable assets for older clients.

Run `python herramientas/verificar_zip_actualizacion_musica.py UPDATE.zip` before signing/publication. This gate checks that both audio trees are absent and the game executable is present; it does not replace the normal signature, hash, path, executable or release tests. The publisher must create and sign the official manifests with the author’s existing keys. This source contribution neither publishes an author release nor changes a player installation.

Manually extracting a full portable ZIP over an existing installation bypasses the game updater. Preserve the two folders during such a manual operation, or use the audio-free update ZIP.

## Validation limits

The focused tests use temporary files and signed synthetic packages through the real native component/update modules. They verify transactions, cancellation, local conflicts, retained backups, prepared main-install scripts and policy changes. They never execute the generated BAT or launch an author game. Native close/copy/reopen and rollback validation remain required before releasing an executable.
