# Prepared release cleanup — not executed

This plan is restricted to `bashue1984/PuertoBravo`. The preparation branch is
`work/release-cleanup-prep-20261212`; the workflow only responds to a push on
`work/release-cleanup-20261212`. That execution branch has not been created.

## Required review before execution

Wait for the exact candidate/publication run configured in
`herramientas/limpieza_releases_20261212.json` to finish successfully. Verify the
published .6 packages, source commit and preparation receipt using the completed
publisher evidence. Fill **latest.release_id** and **latest.receipt_sha256** in that
JSON from the verified release. They are deliberately unset: an accidental
trigger fails before any DELETE. Candidate source, run, branch and workflow are
also reviewable in that JSON if a final repair requires a different candidate.

Review the complete JSON asset inventory and the script. The operational workflow first performs a complete preview with no DELETE,
then independently rechecks the same configuration before applying it. Only then may the root
agent create the separate execution branch at the reviewed preparation commit.
Do not merge this operational workflow into a default or development branch.
Neither this document nor creating the preparation branch executes cleanup.

## Exact proposed deletions

Five old release entries and their attached assets:

| Tag | Release ID |
| --- | ---: |
| cheats-v1.8.5.5 | 478378283 |
| cheats-v1.8.5.3 | 478134911 |
| cheats-v1.8.5.2 | 477999005 |
| cheats-v1.8.5.1 | 477506958 |
| cheats-v1.8.3.3 | 470209986 |

Remove these extras from .4 release **478267942**, preserving its Windows ZIP:

- 865646881: `PuertoBravo-cheats-v1.8.5.4-portable.zip`
- 865696878: `PuertoBravo-cheats-v1.8.5.4-source.zip`
- 865721408: `release-receipt.json`
- 865748469: `version.json`

Remove only these historical backup manifests from stable release **469026240**:

- 863045927: `componentes-backup-bf5973baa312c1b7.json`
- 863046071: `version-backup-1.8.5.1-6b23bc0e4a6f8ecd.json`
- 864914102: `version-backup-1.8.5.2-b7e07da4b67f150c.json`
- 865368543: `version-backup-1.8.5.3-d7097bc77f041cfa.json`

The JSON records exact ID, name, size, SHA-256, upload state and URL for every
inventoried asset. The plan comprises 13 DELETE requests affecting 33 assets
(24,993,260,593 bytes of published historical assets).

## Preserved

- Every .6 package and its receipt.
- .4 release **478267942** and Windows ZIP **865602980**, still referenced by the live signed updater.
- Stable release **469026240** and all six active assets: `version.json`,
  `componentes.json`, `comunidad.json`, the pinned Phonon model and the current
  `musica`/`radio` ZIPs.
- All Git refs and history. The script supports no DELETE endpoint for Git refs,
  branches, tags or repository contents.

The candidate reads the standalone stable Phonon archive, not an old game ZIP.
The .6 packaging recipe embeds its model into source, Windows and portable
packages. The separate model archive remains needed to build later candidates.

## Fail-closed checks and evidence

Before every DELETE, the script rechecks the completed successful publisher,
GitHub Latest, .6 source tag, full retained package metadata, all remaining
inventoried releases/assets and the complete Git-ref snapshot. Before any
deletion it also reads and hashes the three live JSON manifests and the trusted
.6 preparation receipt, and checks that every active dependency is protected.
No binary package download or signing operation occurs.

Only exact allowlisted release and release-asset DELETE endpoints are supported.
Each successful deletion is followed by an absence check; final checks reverify
all preserved assets and unchanged refs. API failures, new assets, changed feeds,
an incomplete publisher, a different Latest release or a changed source abort.

This is deliberately not an automatic retry/resume workflow. After any partial
failure, inspect its verified-deletion log and prepare a fresh reviewed inventory;
do not rerun or broaden the allowlist blindly.

Preparation evidence: current live manifest dependencies were verified in
[read-only audit 48969356778](https://github.com/bashue1984/PuertoBravo/actions/runs/48969356778).
The separate read-only preparation-branch workflow runs stdlib unittest simulations
with a fake GitHub API and simulated public JSON responses. Real authenticated
network access is blocked in the tests. The actual cleanup branch remains absent.
Simulation results must be checked before execution; this does not replace the
real publisher, receipt, live-feed and inventory gates.
