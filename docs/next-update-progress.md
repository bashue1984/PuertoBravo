# Next-update implementation checkpoint

The branch contains the next combined community update. It is not a new downloadable build; the published baseline remains 1.8.6.1. Work and validation use GitHub; no local installation is claimed.

## Implemented source

- Cross-era remote town, property and management labels identify Present day or 1929 / Past era. Physical counterparts remain a separate implementation.
- Four independent movement preferences cover walking, grounded vehicles, swimming/water travel and flight. Cardinal travel uses the latest genuine direction press, native costs, preserved speed on perpendicular changes and braking before reversal.
- Update attempts use isolated preparation directories, native package/owner verification and a durable completion receipt. Cleanup follows verified successful startup; unknown or failed recovery copies remain protected.
- Manual shop shifts support Backspace, world-time customer patience, guarded nested menus and one clock/pay settlement.
- Ordinary spirit possession controls the canonical NPC, preserving its finite equipment, health and money. Native death or release transfers remaining belongings once; source player resources and cheats remain separate.
- Core membership uses stable identity, voluntary eligibility, mutual protection, native shared needs/ammunition, protected social plans, passive spirit accompaniment, voluntary gifts and spirit/reincarnation. Historical counterpart coverage includes both ancestor genders and rejects self-recruitment.
- The current checkpoint extends core loyalty and enabled protection through ordinary gang jobs, loans, wages, heists, off-map risks and consent-preserving relationship outcomes. Recycled roster IDs cannot inherit membership.
- Paco's Groceries now has a data-defined solid floor plan, physical shelf orders and native counter payment, canonical staff persistence and native customer entrance/exit routes. Scoped schema and transaction/collision fault controls are included. Newly admitted NPC customers now walk to the counter before native payment. Broader building plans and complete vehicle journeys remain in progress.
- Ordinary possessed bodies can enter supported nearby public customer interiors on foot, with their own pose, finite equipment and permissions. Save/load preserves the source and host separately; stale scene callbacks cannot control either body. Ordinary hosts can now drive nearby free ground cars through shared native physics while keeping source resources separate. Motorcycles, water/air/rail controllers, hidden-actor entry and service-wallet adapters remain pending.

Details: [movement](movement-controls.md), [updater](background-updates.md), [core gang](core-gang.md), [possession interiors](possession-interiors.md).

## Validation evidence

| Tested commit / Windows run | Observed outcome |
| --- | --- |
| `42dc39c13b2153b2af3e64d0f38d3b92f8a033af` / [49087924093](https://github.com/bashue1984/PuertoBravo/actions/runs/49087924093) | Architecture and strict English passed. 796 native passes, no failures, one pre-existing expected failure. Era-label, movement, updater and shift fault controls passed. The last possession mutation was ineffective because a separate input filter still protected the transition; the helper now mutates that actual filter. |
| `3c822872cbedf728c2df311f3850e9a2cfb7644c` / [49089182394](https://github.com/bashue1984/PuertoBravo/actions/runs/49089182394) | Syntax passed; architecture found one undocumented core spirit event. Native tests were correctly skipped. The exact event payload is now documented. |
| `4b5caa7f7c28fae24a01def28e33bd79416b4eec` / [49089501440](https://github.com/bashue1984/PuertoBravo/actions/runs/49089501440) | Architecture and strict English passed. 926 native passes, three failures and one pre-existing expected failure. Both historical-partner genders passed. Two spirit fixtures accessed an uninitialized native equipment dictionary; they now use its real accessor. A stale gift menu left a pending offer after control changed; cancellation is now bound to that exact offer. |

The new loyalty/risk/interior checkpoint at `c0b4dfebd2df0ebe89e5340967209f81cbae7df0` passed 26 architecture checks but exceeded the existing function-scope import allowance by one in [run 49090775359](https://github.com/bashue1984/PuertoBravo/actions/runs/49090775359). The new lifecycle module reference is now imported at module scope. Native tests were correctly skipped and await the repaired run. Source edits after a listed commit are not covered by that run. Automated native tests are distinct from physical manual play.

The repaired architecture gate at `e65538064cd50a5b86ca06aa4820b66d7ee41056` passed architecture and strict English. [Run 49091276520](https://github.com/bashue1984/PuertoBravo/actions/runs/49091276520) then recorded **1,118 native passes, 21 failures and one pre-existing expected failure**: 13 grocery-menu lookups expecting the generic room label instead of the native grocery label, six disabled-cheat risk fixtures, one changing-market loan expectation and one list/set fixture mismatch. The next checkpoint repairs these causes while retaining their assertions and adds actual NPC combat, counter and ground-car acceptance. Its results are not covered by that earlier run.

The checkpoint at `984a147836127c5264e4a2fdfb1bae6d3ff0d57c`, [run 49092828512](https://github.com/bashue1984/PuertoBravo/actions/runs/49092828512), passed syntax but stopped while loading architecture tests: eager vehicle/NPC imports reached `compra.Tienda` before `sistemas.Local` existed. Native tests were skipped. Explicit runtime dependency loaders now break that real cycle, and repeated imports of the existing vehicle class have been consolidated without increasing architecture limits.

The expected failure is the existing stock-data editor report recorded in `esquemas_errores_conocidos.json`; new schema sections still require their own passing validation.

## Remaining combined-update work

The [research plan](next-update-research.md) records the dependencies. Populated shops, connected NPC customer/staff/vehicle journeys, possession vehicle/water/air adapters and physical cross-era premises are still in progress. The new actual-NPC combat adapters share enabled return/rob-before-damage, contact kills and map-wide range; finite spare weapons can be given voluntarily. These and possessed-car controls await native acceptance. Canonical ordinary-gang rematerialization remains in progress. Religious factions remain in the separately reserved follow-up.

Tests use fresh games. Old personal saves are not needed; release packages exclude saves. Native save/load behavior is still tested. Publication remains one combined update after implementations and required checks pass; source checkpoints are not separate releases.
