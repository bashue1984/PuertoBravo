# Conditional cleanup after signed 1.8.5.6 activation — not executed

This variant is isolated on `work/release-cleanup-signed-prep-20261212`.
Its execution workflow responds only to `work/release-cleanup-signed-20261212`,
which has not been created. The original manual-feed preparation branch
`work/release-cleanup-prep-20261212` remains unchanged as a fallback.

## Conditions before any deletion

The existing community signing credential was confirmed present, correctly
formatted and matching the unchanged trusted public key by read-only probe
[48981146261](https://github.com/bashue1984/PuertoBravo/actions/runs/48981146261).
That probe signed or uploaded nothing; it is not publication or activation evidence.

The JSON configuration deliberately leaves candidate source, publication run,
latest release identity, receipt hashes, both new latest asset records,
activation workflow/run identity, live manifest hashes, final stable inventory
and dependency lists unset. The checked-in configuration fails before API
initialization. Fill them only from a completed successful .6 publication and
subsequent successful signed activation, then review the entire inventory.

The separate activation must first verify the unchanged trusted signatures,
publish an identical `version.json` on .6 and stable pointing to the verified
.6 Windows package, remove only the musica component entry from signed
`componentes.json`, preserve radio/model/community metadata, verify public
canonical bytes and upload `activation-receipt.json` on .6.

The cleanup consumes that activation receipt; it performs no signing. It verifies
the exact successful activation run/source/branch/workflow/job, externally pinned
receipt metadata/hash, native signature-verification results, both live manifest
IDs/sizes/hashes, versioned core asset, predecessor backup identities and preserved
stable assets. It separately checks the original package preparation receipt and
its publisher evidence. The preparation receipt's signed/published=false fields
describe package preparation and remain unchanged after activation.

## Proposed scope, subject to fresh final inventory

Delete the complete older release entries, including all their attached assets:

| Tag | Release ID |
| --- | ---: |
| cheats-v1.8.5.5 | 478378283 |
| cheats-v1.8.5.4 | 478267942 |
| cheats-v1.8.5.3 | 478134911 |
| cheats-v1.8.5.2 | 477999005 |
| cheats-v1.8.5.1 | 477506958 |
| cheats-v1.8.3.3 | 470209986 |

On stable release 469026240, remove standalone
`PuertoBravo-cheats-v1.8.5.1-musica.zip`, asset 865784629, only after no live
manifest references it. Its reviewed original metadata remains in
`music_to_remove`; the final live stable inventory is intentionally absent.

Historical backup manifests may also be selected by exact reviewed IDs/metadata.
The activation is expected to rename the former core/component assets as:

- `version-backup-1.8.5.4-a601128428240612.json`
- `componentes-backup-aa3ccfeb639412c3.json`

These are planned names, not a claim that activation happened. Their final IDs and
hashes must match both the activation receipt and the fresh inventory. Existing
older backups remain individually allowlisted after review. No wildcard deletion
is available.

## Preserved

- All six .6 release assets: Windows, portable and source ZIPs;
  `release-receipt.json`; `version.json`; `activation-receipt.json`.
- Stable `version.json`, `componentes.json`, `comunidad.json`,
  `PuertoBravo-cheats-v1.8.5.1-radio.zip` and the pinned Phonon model.
- All Git branches, tags, refs and history. A release DELETE does not delete its
  tag, and the script has no Git-ref mutation endpoint.
- Any reviewed external author component URL; cleanup can only delete from this
  repository's explicit release/asset allowlist.

The latest Windows ZIP must be the active core dependency. An old .4 core feed,
any live musica reference, an unsigned manifest, an unexpected component, missing
new .6 metadata or unsuccessful activation blocks cleanup.

## Execution and validation

The operational workflow first runs a complete preview, then independently
revalidates before applying. It snapshots all refs and inventories, rechecks
publisher/activation status, latest six-asset identity and exact remaining asset
metadata before each DELETE, then verifies absence. Any concurrent source/ref,
feed, inventory or package change stops further deletion.

The preparation workflow uses only fake API objects and synthetic receipts.
Authenticated network access is blocked during the tests. It tests missing
publication and activation gates, mismatched packages/receipts/feeds, stale .4
references, lingering musica, unsigned manifests, changed new versioned asset,
changed protected assets/backups/refs, exact DELETE allowlisting, import/preview
safety and successful simulated cleanup. Two deliberate code regressions must be
detected as assertion failures.

Do not create the execution branch, merge its workflow into a development/default
branch, or retry a partially applied cleanup without a newly reviewed inventory.
Preparation and simulated success authorize no live deletion by themselves.
