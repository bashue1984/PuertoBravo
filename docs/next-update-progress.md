# Next-update implementation checkpoint

This branch contains work for the next community update. It is not a new downloadable build; the published baseline remains 1.8.6.1.

## Implemented source awaiting final acceptance

- Cross-era town, property and management labels identify **Present day**, **1929 / Past era**, or another native era, followed by **Remote management**. They do not transport the player or provide physical services remotely.
- Four independent movement preferences cover walking, grounded vehicles, swimming/water travel and flight. Cardinal travel uses the latest genuine direction press, scalar speed, braking before reversal and normal native costs. Controller and ownership handoffs have focused regression coverage.
- Each update download reserves an isolated preparation directory. Old preparation files cannot supply its commands or package. After the new application opens successfully, native inventory and ownership checks allow removal of that attempt's temporary staging and rollback copies. A completion receipt permits safe retry after locked-file cleanup; unknown or failed recovery copies remain protected.

Details: [movement](movement-controls.md), [updater](background-updates.md).

## Validation evidence

The first era-label checkpoint passed architecture and strict English checks. Its initial native run found a mixed-map fixture error; the fixture now uses the native era lookup.

[Windows run 49084056272](https://github.com/bashue1984/PuertoBravo/actions/runs/49084056272) tested commit `333127f70a6013ffa0146c8ad026fa3d54c3d0d7`: architecture and strict English passed; native tests produced **320 passes, 4 failures and 1 pre-existing expected failure**. The era-label and property suites passed all 29 tests. Movement failures concern collision coverage, a jetpack scenario's vehicle list, duplicate swimming pulse costs and a grounded-aircraft scenario. Fixes and additional input-handoff regressions are being reviewed before combined updater/movement acceptance.

[Windows run 49085027200](https://github.com/bashue1984/PuertoBravo/actions/runs/49085027200) tested `24cbc6a504651fc6954e0889b0c33452768fc3ad`: architecture and strict English passed, with **538 native passes, 3 failures and 1 pre-existing expected failure**. The remaining failures concern the native landing/disembarking fixture, explicit indoor target selection and the options fixture's default marriage-contract preference. Their fixture repairs preserve the intended behavior assertions.

[Windows run 49085924831](https://github.com/bashue1984/PuertoBravo/actions/runs/49085924831) tested `94cf3907f5117d9f34208fdfbf2cba5a17841ae2`: architecture and strict English passed; **668 native passes, 16 failures and 1 pre-existing expected failure**. All 16 failures are in manual-shift/local-business cases. The first native clock initialized a previously absent player body ID and invalidated the new shift context. The fix initializes that canonical ID before capturing the context and retains stale-body rejection; existing assertions are unchanged. Earlier movement, indoor-selection and updater-option failures passed in this run.

The next checkpoint combines that fix with canonical ordinary possession, finite equipment, one-time belongings transfer and fresh save/load tests. Core membership, autonomous blessing visits, voluntary gifts and independent NPC spirit/reincarnation remain in implementation.

[Windows run 49087118936](https://github.com/bashue1984/PuertoBravo/actions/runs/49087118936) tested `602d4ece5934a16de316186b58b02a97ca9f1846`: architecture and strict English passed; **790 native passes, 6 failures and 1 pre-existing expected failure**. Manual-shift/clock, ordinary possession damage/death and fresh-save identity checks passed. Remaining failures are in independent possession controls: elapsed playtime must be distinguished from transferred progression, the native attack method is blocked by an earlier spirit-observer wrapper, and two fatal-damage fixtures need the required source argument. Fixes are in progress. Later source commits are not covered by either run. No build, publication or local installation is claimed.

## Remaining work in this update

The [research plan](next-update-research.md) records the larger scope and dependencies.

- Manual shop shifts: Backspace access, world-time-based customer patience, guarded nested work menus and one clock/pay settlement are implemented in source and awaiting native acceptance.
- [Spirit possession](spirit-possession-next-update.md): the accepted Spirit powers requirement is being implemented through a canonical NPC controller. Hosts must remain mortal, use their own finite equipment and release the player unharmed after native death settlement. Vehicle, interior, persistence and transition adapters require their own acceptance.
- Core-gang membership, mutual protection, shared enabled cheats, autonomous blessed possession, unlimited beneficial stats on repossession, voluntary gifts and reschedulable social commitments are newly accepted. Core members retain their own control, belongings and blessings when the spirit leaves. Religious welcome, blessings and believer-only exorcism belong to the reserved religious-faction follow-up.
- Populated interiors, connected NPC journeys and physical buildings across eras remain pending their documented dependencies.

Tests use fresh games. Personal old saves are not needed for this work; release packages exclude saves. New save/load behavior remains part of feature acceptance.

Publication remains one combined update after the implementations and required acceptance checks are complete; these source checkpoints are not separate releases.

[Windows run 49087924093](https://github.com/bashue1984/PuertoBravo/actions/runs/49087924093) tested `42dc39c13b2153b2af3e64d0f38d3b92f8a033af`: architecture, strict English and **796 native tests passed**, with no native failures and one pre-existing expected failure. Era-label, movement, updater and manual-shift deliberate regression controls passed. Four possession controls detected the intended broken behavior; the last control was ineffective because the separate input-owner check still protected the transition. The next checkpoint mutates that actual input filter and requires the unchanged native held-arrow test to detect it. This is a validation-helper correction, not a reported runtime failure.

The following source checkpoint integrates canonical core membership, mutual protection, native needs/ammunition sharing, passive spirit accompaniment, voluntary finite gifts, protected social plans and core spirit/reincarnation. Historical counterpart tests cover both playable ancestor genders and reject self-recruitment. These additions are awaiting their first combined native run; vehicle/interior possession, populated grocery routes and cross-era physical expansion remain unfinished.

[Windows run 49089182394](https://github.com/bashue1984/PuertoBravo/actions/runs/49089182394) checked `3c822872cbedf728c2df311f3850e9a2cfb7644c`: syntax/lint passed; architecture had 26 passes and one missing-event-documentation failure. The native job was correctly skipped. The core spirit event now documents its exact stable member, body, transition receipt and form payload before another run.
