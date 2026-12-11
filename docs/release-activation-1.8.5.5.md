# Disabled automatic-update preparation for 1.8.5.5

This activation tree is based on the exact candidate source `e77c766c5d85c7f1423892655e4c0e27471c5372`, with fixed manual release run `48805612116`. It preserves the transaction verified for 1.8.5.4 at activation commit `18bcdbdbf155f03447663573910d72dab6d40659`. The JSON remains `ready: false`; candidate/publication attempts, artifact identifiers and receipt digests are unknown until the complete exact-source publication succeeds. A source or run change requires a reviewed atomic pin update, never a relaxed authenticator.

The verified immediate predecessor is stable asset 865748763, 3,165 bytes, SHA-256 `a6011284282406128d6bbc3166609adbe3dcc31aef84bf0bb732a22139276474`. Its 1.8.5.4 activation completed in run 48801963214, including native signature and exact canonical public-byte verification. The computed retained name is `version-backup-1.8.5.4-a601128428240612.json`.

Dependency migration run 48803560078 completed successfully on 11 December 2026. The fixed protected assets now include:

| Asset | ID | Bytes | SHA-256 |
| --- | --- | --- | --- |
| componentes.json | 865786680 | 1821 | aa3ccfeb639412c308859ac15e3843e8e31f02870852583d2f4ba64701d2eb05 |
| componentes-backup-bf5973baa312c1b7.json | 863045927 | 1829 | bf5973baa312c1b70e4f854e143b84c9d90cf3218b1fef8abd25e6ce74685880 |
| phonon-model-q8-f5b769a942dab2a3.zip | 865785971 | 95185031 | afd3e8d2421e21b59764a08fc068101cf396926da3c4ebbdf43f19d0e13b3329 |
| PuertoBravo-cheats-v1.8.5.1-musica.zip | 865784629 | 121810536 | b3dd06dd91abae76df62e7e6bb15c7a2dba537a73bcb8fe978fb5d45ed3ec088 |
| PuertoBravo-cheats-v1.8.5.1-radio.zip | 865785485 | 51077352 | 49b74799698f545dd8a7c58a62ca8fab52dba7ff7d9546ca9e78d8800bedd220 |

The three earlier signed version backups and `comunidad.json` retain their existing fixed identities. In particular the 1.8.5.3 backup is named `version-backup-1.8.5.3-d7097bc77f041cfa.json` (asset 865368543). All unrelated stable assets remain subject to the unchanged complete before/after snapshot checks. No component, music or model asset is modified by game activation.

The native signature/key, exact source/artifact/attempt authentication, release ownership marker, package-byte checks, staged rename, verified rollback, public failure receipts and visible release-status handling are unchanged. Candidate and publisher attempts remain separately authenticated. A publication-only retry still proves all six original source/build/preparation jobs and the exact successful publisher.

Canonical verification retains a 600-second request-start window, fifteen-second spacing and at most 41 starts, with an independent full rollback window. Other small public checks remain thirty seconds/two seconds/16 starts. No new request starts after its deadline; the existing 300-second per-request transport timeout still applies. Only the exact canonical URL satisfies canonical verification. The ten-minute window is an operational bound, not an asserted CDN TTL.

The workflow requires `release/activate-1.8.5.5` and the explicit `[activate-updater-1.8.5.5]` marker. Preparation creates no production activation branch. Earlier release branches, markers, sources and runs are rejected.

Version-dependent publication/packaging code and fixtures come from the exact 1.8.5.5 source, retaining 1.8.5.4 as predecessor. The only packaging overlay is the already-reviewed optional `reviewed_notes` signing input and signed notes digest; the credential-stripping transport is unchanged from blob `a326e9f45cbdf5300dec0ed4e1c13a8700e1222b`. Focused Windows checks exercise activation, rollback, transport, publication and packaging with synthetic credentials; no production signing seed is provided to these tests. Enabling the JSON still requires final successful publication evidence and a reviewed pin check. This document makes no 1.8.5.5 activation or local-installation claim.
