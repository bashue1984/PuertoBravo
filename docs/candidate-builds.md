# GitHub candidate builds

A push to a community branch whose commit message starts with `[candidate]` runs the candidate job **after** the ordinary source checks pass. Other pushes, pull requests and manual quick-check runs do not compile a candidate.

The job checks out its exact `GITHUB_SHA`. It has read-only repository permission and never creates a release, changes a tag, writes an update manifest or reads a signing key. The version remains the one in the reviewed source; the artifact name identifies the full source commit.

The workflow runs four stages of `herramientas/candidato_ci.py`:

1. `prepare` checks Python and the documented third-party binary hashes. It verifies the immutable model-only archive on our `cheats-stable` channel and copies its unique Phonon model into checkout. The [dependency verification record](stable-release-dependencies.md) preserves the exact archive/model hashes, original licence and source attribution. It generates the community identity marker from the source constants and a temporary native translation lot from the existing English fragments and bilingual data fields. The normal strict translation validator must pass.
2. `build` runs `compilar.bat`, captures its log, verifies the native updater compiler receipt and checks the edition marker and model hash.
3. `smoke` runs the frozen executable's voice probe and the isolated compiled-library gameplay probe in a disposable copy. The latter verifies module provenance, childhood challenges and save/load, the guided playground and youth memory club, venue and closing-time guards, normal adult entry, inventory kick selection and saved style, an actual adult civic activity, saved daily rewards and a native café purchase. Heritage probes also use real door and service menus, walking, stairs and lifts, takeaway inventory and save/reload, five-minute table service, replay prevention, closed-building exit, and the same engine-off converted flying vehicle through a door. Roadside probes additionally walk to a venue, complete timed breakfast and takeaway purchases, preserve the same vehicle through travel, require its engine off at a real fuel pump, pay for fuel, complete native rest and keep service money separate from restaurant tills. Neighbourhood probes buy and carry real milk lots in the same driven vehicle, make four household transfers, settle the reserved wage once, sell and buy back the selected portable object with its provenance, repair a real vehicle with purchased components, and restore the exact saved ledgers and receipts. It cannot import source test fixtures or fill missing dependencies from the development environment.
4. `package` repeats the clean-package check, records runtime file hashes and verifies the resulting ZIP. The distributable directory is never used for gameplay tests.

Only Actions artifacts are uploaded, with five-day retention: a candidate ZIP after successful verification and a separate evidence artifact containing stage logs and receipts. The candidate ZIP contains the clean `PuertoBravo` folder and its build evidence. Its actual size and SHA-256 appear in the job summary. No release or automatic-update channel is changed.

The native voice probe tests the actual executable bootstrap; the gameplay probe tests the compiled libraries. These are automated checks, not physical player testing.

The seed archive is downloaded only on the ephemeral runner, then deleted after its size and SHA-256 have been verified and the single model copied. Existing code, executables, DLLs, saves, settings and edition markers are never imported from that archive. The model, compiler output and temporary smoke copy do not leave the runner except as part of the validated candidate artifact.

The permanent model asset is independent of versioned game releases. Preserve it during old-build cleanup. Any future model change must first update `SEED_URL`, `SEED_SIZE` and `SEED_SHA256` to independently verified replacement bytes. The job deliberately fails if the pinned archive is unavailable or differs. Do not weaken the pin or substitute assets from the author's build.

A future stable release needs the established community signing credential and a separate publication step. This candidate workflow does neither.

## Acceptance for the next community release

The 1.8.5.7 source adds protected per-directory music replacements, persistent family contacts and homes, and the read-only childhood record. Source tests alone do not establish compiled support. The release candidate must run their real frozen-runtime acceptance probes alongside every existing check; the verifier's required-name set and missing/failed-receipt tests must agree. The candidate receipt, not this document, records the exact checks and source commit that passed. Build and source packages must originate from that same authenticated candidate run and attempt.
