# Inert preparation: signed 1.8.5.6 activation

No production activation workflow is installed by this preparation. The checked-in
configuration is disabled and lacks the publication facts. Only mocked transport
tests and native cryptographic/component-resolver tests run on this branch, without
real signing credentials or GitHub write permissions.

After the successful exact .6 publication, the reviewer must populate every final
artifact, receipt, release identity and hash in release-activation-1.8.5.6.json.
The operational template activar-1.8.5.6.yml is outside .github/workflows.
Only a reviewed marked push on release/activate-1.8.5.6 may activate it.

The core predecessor is signed 1.8.5.4, independently of the manual publisher's
previous release 1.8.5.5. Both transactions stage and verify signed bytes before
renaming their canonical assets, and preserve verified rollback copies. Core and
component transitions have separate rollback boundaries: if the second fails,
the verified .6 core may already be active but no success receipt is published.
Retries reauthenticate the exact published packages and feed states.

The only catalog change removes community-music-musica. The radio entry remains
unchanged. The native resolver continues rejecting author music/radio; existing
player music files and update policies are never read or written by this operation.
The standalone ambient ZIP remains present for separately reviewed cleanup.

Only after both feeds and protected dependencies verify does activation upload
activation-receipt.json as the sixth versioned release asset. It records public
source/run/attempt/manifest/backup/dependency identities and signature results.
An already-existing receipt must match exactly; a different operational attempt
requires explicit recovery review rather than rewriting historical evidence.
No signing secret is logged, stored or put into this receipt.

The published author release is 1.8.6; author main 157eecdc7ca712be27c8e230303af7790bc4be02
is later development source. All reviewed newest sound/voice packages require
1.8.6 and are not installed over this 1.8.5.6 base. No version gate is bypassed.
