# Inert activation and cleanup preparation for 1.8.5.7

This prepares the proven signed-update and release-only cleanup mechanisms for a future verified 1.8.5.7 publication. It does not publish a build, change a feed, sign with the real key, remove an asset, create an execution branch or move a Git ref.

Both reviewed configurations start with ready set to false. Future source, run, attempt, artifact, receipt and new-release identities are deliberately empty. The activation helper's independent SOURCE and RUN pins are empty too. Changing ready alone cannot authorize the operation.

## Activation after verified publication

The predecessor is the current signed 1.8.5.6 stable manifest: asset 870495551, 11127 bytes, SHA-256 ad11c167fabdbc6bb64bf9b00bc1023b659cffeb67dfbfb871cc50994b53e860. Its exact bytes and existing signature must verify before replacement. The established signing key remains unchanged.

The exact current component catalog, ambient music ZIP, radio ZIP, voice model and community manifest are protected by their existing identities, lengths and hashes. Historical backups removed after 1.8.5.6 are no longer expected to exist. Activation retains the predecessor as version-backup-1.8.5.6-ad11c167fabdbc6b.json and preserves verified rollback and canonical public-download checks.

Complete the source/run pins and reviewed configuration only from the final successful candidate and publication receipts. Review both stripped manual and activated note hashes independently. The helper replaces exactly one occurrence of the two manual-only sentences in the 1.8.5.7 notes; it does not rewrite the surrounding feature notes. The workflow requires a marked push to release/activate-1.8.5.7. This preparation does not create that branch.

## Cleanup after verified activation

The cleanup scope is exactly the old 1.8.5.6 release 479547659 and the predecessor manifest backup asset 870495551. The checked-in inventory records the old release's existing six assets; all future 1.8.5.7 release and activation identities remain empty.

Before enabling cleanup, refresh the exact reviewed post-activation inventory and receipts. Confirm the new release and signed live feed, both music entries, component bytes, all dependencies and every retained asset. The live stable release must retain its six current-purpose assets. Cleanup never deletes Git tags or branches, and compares all Git refs before and throughout deletion. It requires the separate release/cleanup-1.8.5.7 execution branch, which is not created by this preparation.

## Verification boundary

Tests use simulated GitHub transports and a test-only signing key. The native component resolver and signature paths are exercised without using the operational secret. A bounded public read of the unchanged signed component catalog supplies its verified fixture. Negative controls must detect missing readiness or protection checks and unauthorized deletion endpoints. Passing these tests does not authorize activation or cleanup; final source and artifact pins remain unknown.
