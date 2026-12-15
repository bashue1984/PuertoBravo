> This is the original research plan, not the live implementation status. See [the current implementation checkpoint](next-update-progress.md) for source commits, completed native checks and remaining work. The published baseline is still 1.8.6.1; source checkpoints are not releases.

# Next community update: research and resumable work plan

**Research snapshot: 13 December 2026. Research and documentation only; no new gameplay implementation or runtime validation.**

The latest reported updater preparation-folder obstruction is now the first repair priority; see [the source diagnosis and recovery acceptance](research/update-preparation-recovery.md). The player is manually moving from 1.8.5.4 to 1.8.6.1; local completion is not yet verified.

The maintained plan is on `work/next-update-research-20261213`. It starts from the released community source, not the older interior-proposal branch. The [corrected interior and movement requirements](future-building-free-roam.md) and the research notes below are the starting point for the next implementation session.

## Baseline and evidence

- Community baseline: **1.8.6.1**, default source `dfc96be1af243c027a5826c672efd805b697b297`, tree `7f0a05118e496c8ffebf37a84133f699a1385003`. That merge retains the exact tested/published tree from `55b0ace3d5682ee775e0f24da41b03ea5050cf7f`.
- [Published release](https://github.com/bashue1984/PuertoBravo/releases/tag/cheats-v1.8.6.1), [combined verification run](https://github.com/bashue1984/PuertoBravo/actions/runs/49075403510), [signed channel activation](https://github.com/bashue1984/PuertoBravo/actions/runs/49078422996). These are existing release evidence, not tests performed for this research.
- Official baseline: published **1.8.6**, source `b1cda596969c685ee1b0a86905c169ebe12ce5fe`. The original author's releases were checked on 13 December; no later published version was listed. Recheck before future upstream integration.
- Work remains on GitHub and Actions. The player handles local downloads, installation and folders. No local game files or supplied media were changed during this research.
- This is a source audit and dependency plan. It does not prove new runtime behavior or complete the historical/content research for every proposed tradition and story.

## Scope ledger

| Work | Status and next action |
| --- | --- |
| Spirit, reincarnation, heir/hospital continuation, historical families and enterprise | Already implemented in 1.8.6.1. Preserve current rules and regression coverage; do not rebuild them because archived plans use future tense. |
| Welfare, health/therapy, mobility aids, senior services, leisure/cafeterias, heritage and guided shopping | Already implemented. Reuse the existing services, limits, ownership and activity receipts. |
| Milk floats/NPC deliveries, deposits, salvage/repair, service-area work, broadcasts, stress relief, manual narration, era pause, food combat, robbery selection, quiet special grenades | Already implemented. Their existing specialized routines are useful references, not proof of a general NPC routine system. |
| Automatic recovery from stale update preparation | Newly reported against installed 1.8.5.4; source diagnosis complete, repair not implemented. First implementation priority. Preserve old files and component journals while allowing a verified update to proceed. |
| Four movement preferences and corrected cardinal handling | Next update. Small shared input policy plus significant mode/transition coverage; personal swimmers and flyers need new bounded acceleration state. |
| Remote-era labels | Next update; modest independent change to current property menus. |
| Populated interiors and ordinary NPC vehicle/shop routines | Next update; largest foundational work. Requires durable identities, ownership/controller handoffs, real navigation and unified commerce. |
| Manual grocery shift time controls | Next update. Patience is currently action-count based, so an intentional timing conversion is required. |
| Physical counterpart businesses in the other era | Next update after the interior/ownership foundations. A remote menu alone is not a physical counterpart. |
| More realistic weapon audio and corrected historical voices | Optional remaining asset work. Sources and concrete blockers are recorded below; no unlicensed replacements or silent cast changes. |
| Religions, celebrations/diets, supernatural events and optional Testament library | Conditional later phase. The official release condition was met on 14 December. See [the upstream review](upstream-review-1.8.7.md). Track civic conflicts separately from religious observance and from the optional library. |
| City of Division and CrimLife assets/maps | Source-specific redistribution and usable formats remain unresolved. Do not substitute availability, a free game or reported AI generation for asset provenance. |

The [current backlog checklist](backlog-status-1.8.6.1.md) and [1.8.6.1 guide](community-1.8.6.1.md) supersede archived proposals. README.md and README_en.md still have three obsolete future-work statements about continuation and milk deliveries; correct these during the next documentation pass. Other reviewed planning documents already contain supersession banners.

## Research notes

1. [Controls, input timing, movement modes and cross-era buildings](research/next-update-controls-and-eras.md): exact native handlers, existing diagonal behavior, controller input, scalar speed, transition classification, property ledgers and placement.
2. [NPC ownership, interiors, commerce and manual shifts](research/next-update-world-life.md): canonical identity gaps, temporary combat rooms, existing service visits, parking, transaction reconciliation and shift timing.
3. [Remaining content, upstream status, audio, voices and the optional archive](research/next-update-content.md): delivered/deferred scope, primary-source research map, concrete packaging/reader gaps and outstanding casting/asset work.

Each note distinguishes inspected behavior from proposed design. Detailed data schemas, tuning and content authoring remain implementation-preparation tasks.

## Corrected movement contract

Four independently saved choices control **Walking, Driving, Swimming and Flying**. Actual movement state chooses the setting: a landed aircraft uses Driving, and merely enabling flight does not mean it is airborne. Turning preserves native steering and handling.

In cardinal driving, swimming and flying:

| Input | Required result |
| --- | --- |
| Continue pressing the current direction | Accelerate using the applicable rate and maximum speed. |
| Travelling north, hold North and freshly press East | Immediately travel east at the speed already reached; continue normal acceleration. No forced slowdown, diagonal travel or residual northward velocity. |
| Release the active direction without another new press | Keep the current heading and slow through the applicable coasting/drag. |
| Then press a perpendicular direction | Immediately select that heading and accelerate from the speed that remains. |
| Press the opposite direction | Brake to zero before reversing. |
| Genuine release and fresh press | Process its permitted input update immediately; do not wait for the movement-input cooldown. |
| Hold a key or receive OS repeat events | Continue at the normal mode rate, without extra movement/acceleration from event count. |

All directions and ground/water/air forms must follow the same rule. Fresh input does not bypass collisions, fuel, ability, native speed limits or brake-before-reverse. Player movement continues using the existing player clock when the world is slow or stopped.

**Implementation defaults to validate:** the latest genuine direction press wins; releasing it coasts until another fresh press instead of reviving an older still-held direction. Same-frame inputs must have a deterministic order. Controller axis transitions need the same policy; keyboard-only edge tracking is insufficient. These details are documented defaults, not additional choices explicitly made by the player.

Existing vehicle physics can supply acceleration and coasting. Swimmers and personal flyers currently move at fixed speed, so their new rates need data/editor settings and native acceptance. Do not describe that part as merely connecting an existing acceleration system.

## Why the larger world changes need staged work

Current temporary combat interiors do not have obstacle-aware furniture navigation or continuous doorway transfer. Ordinary service-seeking NPCs can walk to venues, pay and receive effects, but a generic vehicle-to-shop round trip is absent. Many passing people and parked cars are temporary population entries; their numeric runtime IDs are unsuitable as permanent ownership keys.

A reliable routine needs one durable actor, one durable vehicle, one location, one controlling activity and one transaction record through every transition. A named contact and an ordinary noncontact must both work. Despawning a distant actor must reconcile its saved state rather than discard ownership or create a replacement on return. Detailed simulation can remain bounded; the requirement is continuity, not physically ticking every NPC everywhere.

The grocery shift currently pauses the world, consumes patience on section changes, and adds hours at shift completion. Its new world-time behavior must replace that accounting deliberately. Simply multiplying a wall-clock timer or adding Backspace would not satisfy the request.

Physical cross-era buildings add another identity layer: a shared enterprise/title may have separate premises in each era. Creating a second premises must not create a second purchase, stock pile, manager, wage, or arrival payout. The inactive era's people remain paused.

## Implementation checkpoints

These are resumable checkpoints within the requested update, not promises of separate public releases or dates.

| ID | Deliverable | Depends on | Completion evidence |
| --- | --- | --- | --- |
| R0 | Scope audit, corrected controls and source-backed research notes | Released baseline | Completed in this research branch; no runtime claim. |
| U1 | Automatic update-preparation recovery | R0 and updater ownership/lifecycle design | Stale staging no longer blocks a new verified attempt; original recovery data remains intact; active workers, signature checks, disk failures, shutdown/install/restart and cleanup pass focused native checks. |
| R1 | Small design contracts: config migration, actual-mode selector, ordered input, durable owner/vehicle/routine IDs, stock and shift-time conversion | R0 | Written schemas/defaults, editor/state owners and finite first-venue choice. Resolve concrete code conflicts before broad edits. |
| I1 | Movement preferences and remote-era labels | Movement part of R1 | Real keyboard/controller handlers, native mode transitions, correct perpendicular redirection/reversal, saved settings, labels and F1 help. |
| I2 | Canonical NPC/vehicle/controller and transaction foundations | Identity/stock part of R1 | One owner per record, interruption and despawn reconciliation, save migration and receipt safety. No visual crowd claim yet. |
| I3 | One complete grocery-and-street route | I2 | Same noncontact owner walks to own car, drives, parks, enters a navigable grocery, pays/acquires/uses goods, exits and returns to the same car. |
| I4 | Real staff/manual orders, world-time patience and Backspace | I3 and shift contract | Same order survives time menu; 0% freezes timers while valid input works; no doubled elapsed shift hours, purchases or wages. |
| I5 | Pursuit, access, presentation and broader venue adapters | I3–I4 | Seen pursuits cross allowed doors; lost trails do not reveal locations; usable tables/shelves/counters, navigation and spatial cues. Expand compatible venues without claiming unsupported interiors are complete. |
| I6 | Physical counterparts in both era directions | I2–I5 plus placement/enterprise contract | One valid historical-to-present and present-to-historical route with actual entry/services, then supported types; unique premises, stable ledgers, safe placement, reload and repeated trips. |
| A1 | Accepted optional recordings and historical cast replacements | Provenance/casting and asset availability | Audition, timing/mix, native playback, cache and credits; working text/reader fallback remains until assets pass. |
| G1 | Combined release acceptance and documentation | Included checkpoints complete | Exact-source source/compiled checks, applicable stress cases, clean verified packages and signed community publication. User installs locally. |
| C1 | Conditional religions/supernatural/library expansion | Another published author update, reviewed first | Factual/content research, institution/calendar design and archive readiness completed before implementation. Remains separately gated. |

I1 can be developed independently while I2's contracts are settled. I3 is the first substantial demonstration of the new living-world behavior. I6 should reuse those foundations. Do not begin all large runtime changes simultaneously or treat a renamed menu as a finished checkpoint.

The exact grocery venue and counterpart placement slots remain to be selected from current data. Prefer an existing grocery with a valid street entrance and reusable business/service records. Record the chosen IDs before implementation, with a fallback for blocked or unavailable placement rather than inventing a location silently.

## Shared implementation rules

- Use registered subsystems and persisted State objects, following AGENTS.md. Do not add Partida base classes or grow oversized modules; extract a narrow adapter where necessary.
- Keep native canonical body records, mission/custody/controller priority, spirit permissions and ordinary player/NPC ownership intact.
- Put tunable mechanics, layouts, service links and texts in data with editor schemas; use Spanish source translation keys and the established English catalogue/manual workflow.
- Preserve Q/Tab/B selection, stale-target rejection, E actions, finite inventories and loaded-context boundaries across doors. Remote management never becomes physical presence.
- Reconcile physical sales with Clientela's abstract sales. A final item can be sold once; a parked or stolen vehicle cannot be recreated to finish an errand.
- Do not clear wanted status just because the player enters an empty building. Detection and evidence determine pursuit.
- Shared era titles, upgrades, sale/restoration/destruction effects and staff need an explicit propagation table. Reuse genuine-arrival receipts and property accounting, not another payout loop.
- Preserve community-only main updates, allowed signed author components, protected player music and the working archive/update recovery paths.

## Validation without repeating expensive work unnecessarily

During implementation, run the architecture/import/order/format/version checks first. Then use focused native robot tests for the changed handlers, old saves, callback ownership, interruptions and menus. Extend existing tests rather than duplicating their implementation.

Important deliberate failure controls include wrong newest-key priority, immediate opposite reversal, duplicate movement credit, duplicate doorway ownership, repeated transactions, unscaled patience and repeated counterpart arrival. A test must fail when the relevant behavior is deliberately broken, then pass with the implementation restored.

Keep source-unit, source-gameplay, compiled-runtime and actual player evidence distinct. Existing automated tests use dummy audio; they do not prove an interior is pleasant or understandable to navigate by ear. New spatial cues need native audio verification when the feature exists.

The current workflow runs on main/community pushes, pull requests and manual dispatch. This research branch is documentation-only and does not need a candidate build. Later focused checks should retain the established runner and exact-case accounting; only the integrated release candidate needs the complete applicable release gate. Re-run broader checks when new changes, failures or unresolved risks justify them.

Never weaken existing tests to hide a regression. The old cardinal diagonal expectation is deliberately superseded by the new user requirement and needs replacement with perpendicular-redirection acceptance, while its speed, collision and ownership protections remain.

## Next session handoff

1. Open this plan and the note for the intended checkpoint; read current AGENTS.md.
2. Read live branch heads and upstream published releases. Preserve the tested baseline and all existing community behavior. Do not merge the old interior-proposal branch's full tree over the release.
3. Check the research branch diff; it should contain only documentation at this checkpoint.
4. Start U1 with the updater recovery contract and focused regression reproduction, then R1 with the movement policy/config migration and remote labels, while defining NPC ownership/transaction contracts for I2. Record any source drift before adapting the inspected function locations.
5. Update the checkpoint record with exact source SHA, changed files, completed acceptance and unresolved cases. A partial session should leave a coherent saved checkpoint.
6. Stop at a coherent boundary if the session ends. No feature is called complete from a plan, a static read or an unverified build. Do not start new owned background jobs without monitoring them to completion.

This scope is large enough to plan across multiple sessions. The completed audit reduces repeated discovery, but it cannot predict account usage, guarantee completion next week, or replace the native acceptance work.


## Political and religious factions

Extend the fictional disputes to political organisations. Coalitions can be religious, secular, or mixed. Groups can disagree with one another even if they share a belief. Use specific civic goals and individual actions to drive rivalry, cooperation and reputation. Political alignment and religious affiliation are separate from each other, age, family ties, and gang status.

Begin in the present with competing petitions over the same public space. Let the player mediate, take a side or decline. Honour the actual local election results, deadlines, budget, local broadcasts and newspaper. No repeated settlement on reload. The paused timeline cannot advance a conflict. For 1929 use historical community petitions and a local chronicle instead of importing the present-day mayor's office. The wider conflict system, celebrations, dietary choices, historical stories and optional unmodified library each need separate checks.
