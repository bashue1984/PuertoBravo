# Prepared cleanup after core-only signed activation — not executed

The latest instruction is to **keep both musica.zip and radio.zip on GitHub**.
Their original-track component updates remain available. Player-directory override
protection is separate future runtime work; this cleanup changes no local music.

The preparation branch is `work/release-cleanup-signed-prep-20261212`.
Its operational workflow responds only to `work/release-cleanup-signed-20261212`,
which has not been created. The original fallback prep branch remains unchanged.
Do not merge the operational workflow into a development or default branch.

## Required evidence before execution

The JSON intentionally leaves final candidate source, publication run, latest
release identity, receipt hashes, new latest asset records, activation workflow
identity, final stable inventory and live manifest hashes unset. The checked-in
configuration fails before any API initialization or deletion.

Only after verified .6 publication and successful signed **core-only** activation
may those facts be filled from fresh evidence. The cleanup checks:

- The exact completed successful publisher and activation runs/jobs/source commits.
- All six .6 assets, package preparation receipt and signed activation receipt.
- The live .6 core manifest matching its versioned copy and verified Windows ZIP.
- The unchanged signed component catalog, asset **865786680**, 1,821 bytes,
  SHA-256 `aa3ccfeb639412c308859ac15e3843e8e31f02870852583d2f4ba64701d2eb05`.
- Both component IDs: `community-music-musica` and `community-music-radio`.
- Exact preserved metadata for music, radio, Phonon model and community manifest.

The activation receipt must report `music_entry_removed:false`,
`ambient_music_zip_retained:true`, `local_music_modified:false`, both native
signature checks successful, and null component backup ID/name. Its component
previous hash must equal the current hash because no component migration occurs.
The release ID accepts a positive integer or canonical decimal string, matching
the coordinator's actual emitted receipt; noncanonical or nonpositive IDs fail.

The cleanup performs no signing and relies on the pinned successful native
activation verification plus the reviewed receipt/hash. It independently checks
the public JSON bytes and hashes. The original package preparation receipt remains
unchanged; its signed/published=false fields describe its preparation stage.

## Proposed removals after successful activation

Delete these complete historical release entries and their attached assets:

| Tag | Release ID |
| --- | ---: |
| cheats-v1.8.5.5 | 478378283 |
| cheats-v1.8.5.4 | 478267942 |
| cheats-v1.8.5.3 | 478134911 |
| cheats-v1.8.5.2 | 477999005 |
| cheats-v1.8.5.1 | 477506958 |
| cheats-v1.8.3.3 | 470209986 |

The .1 historical duplicate music assets disappear with that old release; the
active stable copies remain. Once .6 is the verified live core target, .4's Windows
ZIP is no longer a dependency and its whole release can be removed.

Stable release 469026240 may lose only explicitly inventoried historical backup
manifests. Core activation is expected to rename the former version asset as
`version-backup-1.8.5.4-a601128428240612.json`. Its final ID/hash must match the
receipt and fresh inventory. **No new component backup is expected or required.**

## Protected scope

Preserve all six .6 assets: Windows, portable and source ZIPs,
`release-receipt.json`, `version.json` and `activation-receipt.json`.

Preserve stable `version.json`, `componentes.json`, `comunidad.json`,
the pinned Phonon model, ambient music asset **865784629** and radio asset
**865785485**. Selecting music or the live component catalog for deletion fails.

Preserve all Git tags, branches, refs and history. The script has no ref/content
mutation endpoint. Every DELETE must match the reviewed release/asset allowlist.
Any separately reviewed external author component remains outside deletion scope.

## Preview, guards and tests

The workflow runs a full preview before apply. Before every DELETE it rechecks
the exact publisher/activation success, all refs, latest six-asset identity and
remaining inventories. Each deletion is followed by an absence check. Concurrent
ref, feed or inventory changes stop further work; do not rerun a partial cleanup
without a newly reviewed inventory.

The preparation workflow runs fake-API tests with authenticated network blocked,
including missing/changed evidence, old core targets, retained music/catalog,
canonical receipt IDs, protected assets, default/import safety and exact DELETE
allowlisting. It also loads the exact `receipt_document` implementation from
activation prep `b1ff1ef6d2c59a22b49659ec707d0a4beec8b6d9` and executes it with
mock verified transport to produce the receipt consumed by cleanup. The real
unchanged public component JSON is hash-pinned for this contract test.
Three deliberate regressions, including the receipt ID type mismatch, must produce assertion failures.

Mock success is preparation evidence only. There is no cleanup window yet and
no execution branch has been created.
