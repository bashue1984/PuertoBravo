# Verified manual publication

This workflow is pinned to `bashue1984/PuertoBravo`, version `1.8.5.2`, tag `cheats-v1.8.5.2`, and the `community/next-update` branch. It is a reviewed publication mechanism, not a background release watcher.

A push must start its commit message with **[candidate] [release]**. Ordinary pushes, pull requests, workflow-dispatch runs, and candidate-only pushes cannot publish. The existing architecture, unit, gameplay and updater gates are unchanged. Candidate compilation must then pass.

The candidate job exposes the immutable artifact identifier, SHA-256 digest and originating run attempt. The preparation job checks the authenticated GitHub run, repository, branch, source commit and artifact metadata, then independently hashes the downloaded raw candidate ZIP. It runs the separate `preparar_release.py prepare` stage against a fresh exact-commit checkout. Notes and package work stay in the runner's temporary directory, outside the source checkout.

The three manual packages and immutable receipt are retained as separate raw Actions artifacts for five days. They are not wrapped in another large ZIP. The final publication job alone receives `contents: write`. It authenticates these exact artifact identifiers again and checks each file against the trusted preparation receipt. The build source, candidate run/attempt and candidate digest are recorded in that receipt and the release body.

The final job creates a draft versioned release, uploads missing verified assets, downloads and hashes every asset including the receipt, and rechecks that the asset identifiers have not changed. Only then does it publish. Only that final draft-to-published operation marks it as GitHub Latest, followed by verification of the Latest endpoint. The community updater uses its separate fixed cheats-stable URL. A retry using the same verified preparation can complete its existing draft or verify its already-published release without replacing assets. If an already-published retry finds that another release is Latest, it reports the mismatch without moving that other release. A conflicting tag, different preparation, changed upload or unexpected asset stops the operation; it never deletes or overwrites that asset. Failed verification leaves the draft for inspection. A new candidate with different bytes requires review of any previous incomplete draft.

The previous `cheats-v1.8.5.1` release remains available. No release cleanup, component migration, author-repository operation or tag movement occurs here.

## Automatic-update limitation and signing

**Manual publication does not complete automatic-update support.** This workflow never uploads `version.json`, never changes `cheats-stable`, and never rotates the established community public key. The action summary and published release explicitly say that automatic updates cannot yet advertise 1.8.5.2.

The optional credential name for the separately reviewed signing stage is **PUERTOBRAVO_COMMUNITY_SIGNING_SEED**. The packaging helper's `sign` command accepts that environment variable only when its Ed25519 public key matches the existing community key. This first manual-publication workflow deliberately does not read or wire that secret. A valid matching seed, signed-manifest verification, and a separately reviewed updater-channel activation are still required before enabling automatic updates.

Retain old releases until both the candidate seed URL and all component URLs have safely migrated. This workflow does not delete them.

## Validation

`pruebas/test_publicar_release.py` uses a mocked GitHub API and small temporary files. Its cases cover provenance mismatches, altered packages, forbidden manifests, draft ordering, download corruption, conflicting assets/tags, safe retry, and authentication stripping on download redirects. These checks do not create real releases or use real credentials.

The download action is pinned to verified v8 commit `9000827ccba6bdab643e8b6fd33ac0654aef8333`; digest mismatches are fatal and decompression is disabled for the raw ZIP artifacts. Uploads use the existing verified v7 commit.
