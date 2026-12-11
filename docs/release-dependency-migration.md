# Stable release dependencies

This migration has passed preparation and activation review; its exact identities are recorded in `release-dependency-migration.json`. Live migration is not complete until its own signed canonical verification succeeds. It does not publish a game, change the signing key, delete releases, or install files on a player's computer.

The currently signed component catalog depends on the 1.8.5.1 music and radio assets. Candidate builds extract the Phonon model from the 1.8.5.3 source asset. These references must be migrated before those historical releases can be removed.

## Fixed inputs and retained bytes

The configuration and helper pin the original release/asset IDs, byte counts and SHA-256 hashes. Preparation verifies those identities, streams and hashes the downloads, and verifies the original component signature with the established community public key. No credential follows a GitHub CDN redirect.

Music and radio ZIPs are copied byte for byte to `cheats-stable`, retaining their existing filenames. Both `url` and `espejos.github` change to the stable copies; component IDs, version 1, descriptions, file names, sizes and hashes remain unchanged. Existing local music preservation/replacement choices remain governed by the game. This URL-only migration does not force a music version update. No author feed is changed.

The model seed contains only `data/phonon/model.q8.gguf`, the complete original `data/phonon/LICENCIA.txt`, and `MODEL_SOURCE.json`. The licence identifies Gradium's original model source and terms. The exact existing model and licence bytes are retained; provenance records the source release, source commit, source ZIP size/hash, extracted model size/hash, and licence size/hash/blob identity. The deterministic stored ZIP uses an immutable hash-derived filename. There is no installable model component row.

## Review and execution

1. Use a separately authorized read-only preparation run to call `prepare(api, empty_directory)`. It requires no signing seed and returns three verified ZIPs, the original signed component manifest, and `migration-receipt.json`. The whole source archive is temporary on the Actions runner. Review the resulting receipt and seed identities before enabling production.
2. Fill the completed activation run, attempt, commit, versioned release/source, and canonical game-manifest pins. Fill the exact preparation-receipt SHA and complete seed record. Leave `ready: false` until all evidence has passed review.
3. The only production entry is an explicitly marked `[migrate-release-dependencies]` push to `release/migrate-dependencies` in this repository. The workflow validates the configuration, runs focused checks, prepares the dependencies again with read permissions, and requires identical reviewed bytes before granting the final job write permission.
4. The final job independently rechecks preparation and the successful 1.8.5.4 activation, verifies the current signed game/community manifests, signs with the existing `PUERTOBRAVO_COMMUNITY_SIGNING_SEED`, uploads or verifies the three immutable assets, and verifies each through both authenticated and public downloads. It rechecks activation immediately before the component switch.
5. The original component asset is renamed to a hash-named backup, and the verified pending signed manifest is renamed to `componentes.json` last. Exact public bytes, native signature, original backup, and every unrelated stable asset must verify. Repeated completed migrations make no writes. Fresh preparation after completion reads the preserved original backup.

The public canonical `componentes.json` check permits up to 41 request starts within a ten-minute window at fifteen-second intervals, including restored predecessor checks. Other small public checks use up to 16 starts within thirty seconds at two-second intervals. No new request starts after the deadline. One already-started request can take the transport's maximum 300-second timeout. The ten-minute window is an operational bound, not a claim about GitHub's cache TTL; cache-busted URLs never count as success. The production job reserves 60 minutes for preparation, asset verification, transition and possible rollback.

A failed transition rediscovers actual asset names, moves only its known new asset back to the pending name, restores the exact original asset ID, and verifies the restored signature/API/public bytes and protected assets. It reports rollback success only when every verification passes. Unexpected foreign or conflicting assets are never renamed or deleted. Failure receipts contain bounded phase/type/status/hash evidence, never response bodies, authorization headers, signing seed, or signed redirect queries.

The initial reviewed implementation uses the existing publication helpers plus the reviewed GitHub transport blob `a326e9f45cbdf5300dec0ed4e1c13a8700e1222b` and its transport tests `0270580a3937ed1d23e72acadb8ce9efc3819f60` on the activation branch. It does not inherit that branch's game-version or run constants. Only stateless asset, signature, hash and diagnostic helpers are reused.

## Separate cleanup and build change

Successful migration alone does not make old releases removable. The maintained candidate builder must first pin the new model ZIP URL/size/SHA and prove a fresh seed download with the same raw model hash. Future activation configurations must use the new component-manifest identity. The current game-manifest target release, explicit rollback requirements, and all remaining repository references must be checked before the separately authorized historical-release cleanup. The original signed backup deliberately retains its old music URLs: after those targets are deleted, it is audit evidence, not a working rollback feed. Fresh preparation likewise needs the pinned old source until migration is complete. Retire those recovery paths explicitly during cleanup, or retain their referenced assets. This tool contains no deletion operation.

## Reviewed preparation and predecessor

Read-only Windows preparation run 48802505637 verified the original music archives, source model and complete licence, and proved clean imports without external packages. The prepared receipt SHA-256 is `d9ccff8a0d17924fbccfaca0ac2493dc122fab25c704565d4e6c9482f01ac1dc`. The immutable seed is `phonon-model-q8-f5b769a942dab2a3.zip`, 95185031 bytes, SHA-256 `afd3e8d2421e21b59764a08fc068101cf396926da3c4ebbdf43f19d0e13b3329`.

The completed 1.8.5.4 activation is run 48801963214 at `18bcdbdbf155f03447663573910d72dab6d40659`; canonical version.json is asset 865748763, 3165 bytes, SHA-256 `a6011284282406128d6bbc3166609adbe3dcc31aef84bf0bb732a22139276474`. Native synthetic verification passed 27 architecture and 113 focused tests with both signature and canonical-verification negative controls detected. A separate read-only review found no blocker. No local installation or deletion is claimed.
