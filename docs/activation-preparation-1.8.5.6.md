# Inert preparation: signed 1.8.5.6 core activation

No production activation workflow is installed by this preparation. The checked-in
configuration is disabled and lacks the final publication facts. Only mocked
transport tests and native cryptographic/component-resolver tests run on this
branch, without real signing credentials or GitHub write permissions.

After successful exact .6 publication, the reviewer must populate every final
artifact, receipt, release identity and hash, including the separately reviewed
manual and active-release-notes SHA-256 values in release-activation-1.8.5.6.json.
The operational template activar-1.8.5.6.yml is outside .github/workflows.
Only a reviewed marked push on release/activate-1.8.5.6 may activate it.

The core predecessor is signed 1.8.5.4, independently of the manual publisher's
previous release 1.8.5.5. The transaction stages and verifies signed bytes before
renaming the canonical asset, and preserves a verified rollback copy. Retries
reauthenticate the exact published packages and feed states.

The final user choice is to keep both hosted music packages. Configuration must
explicitly contain remove_ambient_music:false. The exact signed componentes.json,
both its music/radio entries and both ZIPs remain unchanged. No component backup
is created. The native resolver continues rejecting author music/radio; existing
player files and saved update policies are never changed by activation. Protected
player/ overrides are a separate future build, not a feature of this release.

Only after the core feed and unchanged signed component catalog verify does the
operation upload activation-receipt.json as the sixth versioned release asset.
It records public source/run/attempt/manifest/backup/dependency identities, both
signature results, music_entry_removed:false and null component-backup fields.
An existing receipt must match exactly; different operational provenance requires
recovery review rather than rewriting historical evidence. No signing secret is
logged, stored or placed in a receipt.

The published author release is 1.8.6; author main
157eecdc7ca712be27c8e230303af7790bc4be02 is later development source. All reviewed
newest sound/voice packages require 1.8.6 and are not installed over this 1.8.5.6
base. No version gate is bypassed.

## Late failure recovery

The coordinator re-reads and natively verifies the canonical feed after a late
release-body or receipt failure. It reports the effective version, canonical
asset/hash and whether unauthenticated public bytes agree. Unknown/unverifiable
state is reported as unknown. It never treats a failed late step as proof that
the feed was rolled back, and it never silently retries a partial commit.

After review, an active core feed with the original release body can resume the
body update. An absent activation receipt can be created in a new reviewed run.
If an immutable receipt already exists, verify its exact bytes and original
operational provenance first; differing attempt/source fields stop automatic
replacement. Preserve that evidence and use an explicit reviewed recovery.

The activation-only signing and manifest transport leaves retain the proven
historical implementations. The candidate's original preparation/signing and
publication transport files are unchanged. Focused tests cover bounded reads,
redirect credential stripping, malformed/signature failures and late state reporting.
